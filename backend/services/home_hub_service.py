"""Home Hub integration — controls Hue lights and Sonos via Home Hub REST API."""
import asyncio
import colorsys
import logging

import httpx

from backend.config import settings

logger = logging.getLogger("home_bar.home_hub")


def hex_to_hue_state(hex_color: str, brightness: int = 180) -> dict:
    """Convert a hex color to Hue API light state.

    Hue uses: hue (0-65535), sat (0-254), bri (1-254).
    """
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    return {
        "on": True,
        "bri": min(254, max(1, brightness)),
        "hue": int(h * 65535),
        "sat": int(s * 254),
        "transitiontime": 20,  # 2 second fade
    }


async def _post(path: str, json: dict | None = None) -> bool:
    """Call the configured HomeHub only. Never forward service credentials."""
    url = settings.HOME_HUB_URL
    if not url or not settings.HOME_HUB_API_KEY:
        return False
    headers = {"X-API-Key": settings.HOME_HUB_API_KEY.get_secret_value()}
    try:
        async with httpx.AsyncClient(timeout=5, trust_env=False, follow_redirects=False) as client:
            resp = await client.post(f"{url.rstrip('/')}{path}", json=json, headers=headers)
            resp.raise_for_status()
            body = resp.json()
            if isinstance(body, dict) and body.get("status") in ("ok", "success"):
                return True
            logger.warning("HomeHub did not confirm %s", path)
    except httpx.HTTPStatusError as exc:
        logger.warning("HomeHub %s returned %s", path, exc.response.status_code)
    except (httpx.RequestError, ValueError) as exc:
        logger.warning("HomeHub %s failed (%s)", path, type(exc).__name__)
    return False


async def room_snapshot() -> dict:
    """Project only guest-safe room fields. No credentials or device identifiers."""
    if not settings.HOME_HUB_URL:
        return {}
    try:
        async with httpx.AsyncClient(timeout=4, trust_env=False, follow_redirects=False) as client:
            response = await client.get(settings.HOME_HUB_URL.rstrip("/") + "/api/guest/state")
            response.raise_for_status()
            data = response.json()
        lights = data.get("lights")
        music = data.get("sonos") or {}
        volume = music.get("volume")
        return {
            "mode": data.get("mode") if isinstance(data.get("mode"), str) else None,
            "lights_on": sum(light.get("on") is True for light in lights) if lights else None,
            "state": music.get("state") if isinstance(music.get("state"), str) else None,
            "track": music.get("track") if isinstance(music.get("track"), str) else None,
            "artist": music.get("artist") if isinstance(music.get("artist"), str) else None,
            "volume": volume if type(volume) is int and 0 <= volume <= 100 else None,
            "muted": music.get("mute") is True,
        }
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        return {}


async def set_cocktail_lights(hex_color: str, brightness: int = 180) -> bool:
    """Set all Hue lights to a cocktail's color."""
    if not hex_color or not settings.HOME_HUB_URL:
        return False
    state = hex_to_hue_state(hex_color, brightness)
    logger.info("Setting lights to %s (hue=%d, sat=%d)", hex_color, state["hue"], state["sat"])
    return await _post("/api/lights/all", state)


async def play_playlist(title: str, volume: int = 35) -> bool:
    """Play a Sonos favorite/playlist by name and set volume."""
    if not settings.HOME_HUB_URL:
        return False
    logger.info("Playing playlist: %s at volume %d", title, volume)
    played = await _post(f"/api/sonos/favorites/{title}/play")
    if played and volume:
        return await set_volume(volume)
    return played


async def set_volume(volume: int) -> bool:
    """Set Sonos volume."""
    return await _post("/api/sonos/volume", {"volume": volume})


async def dim_lights(brightness: int, transition: int = 20) -> bool:
    """Dim all lights to a specific brightness with transition."""
    return await _post("/api/lights/all", {
        "on": brightness > 0,
        "bri": max(1, min(254, brightness)),
        "transitiontime": transition,
    })


async def trigger_mode(mode: str) -> bool:
    """Set Home Hub automation mode (e.g., 'social')."""
    return await _post("/api/automation/override", {"mode": mode})


async def activate_scene(scene_name: str) -> bool:
    """Activate a Hue scene by name."""
    return await _post(f"/api/scenes/{scene_name}/activate")


async def run_last_call(duration_minutes: int = 15) -> None:
    """Gradually dim lights and lower volume over the specified duration.

    Runs as a background task — called via asyncio.create_task().
    """
    if not settings.HOME_HUB_URL or not settings.HOME_HUB_API_KEY:
        await asyncio.sleep(duration_minutes * 60)
        return

    steps = 15
    step_duration = (duration_minutes * 60) / steps
    start_brightness = 180
    start_volume = (await room_snapshot()).get("volume")
    previous_volume = start_volume

    logger.info("Last call started — %d minute fade", duration_minutes)

    loop = asyncio.get_running_loop()
    start = loop.time()
    for step in range(steps):
        progress = (step + 1) / steps

        # Fade lights (warm up color temperature as we dim)
        new_bri = int(start_brightness * (1 - progress))
        await _post("/api/lights/all", {
            "on": True,
            "bri": max(1, new_bri),
            "ct": int(350 + progress * 150),  # Warm up from 350 to 500 mirek
            "transitiontime": 50,  # 5 second transition per step
        })

        # Fade volume
        if previous_volume:
            observed = await room_snapshot()
            if observed.get("volume") != previous_volume or observed.get("muted"):
                previous_volume = None  # Respect manual changes and unavailable state.
            else:
                previous_volume = int(start_volume * (1 - progress))
                if not await set_volume(previous_volume):
                    previous_volume = None

        await asyncio.sleep(max(0, start + (step + 1) * step_duration - loop.time()))

    # Final: lights very dim and warm
    await _post("/api/lights/all", {
        "on": True,
        "bri": 10,
        "ct": 500,  # Very warm
        "transitiontime": 30,
    })

    logger.info("Last call complete — fade finished")
