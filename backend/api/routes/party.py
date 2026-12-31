"""Party mode endpoints."""
import asyncio

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas.party import PartyActivate, PartyPlan, VenmoUpdate
from backend.database import get_session
from backend.models import AppSetting, Recipe
from backend.services import (
    home_hub_service,
    party_planner,
    party_service,
    suggestion_engine,
)

router = APIRouter(prefix="/api/party", tags=["party"])


@router.get("")
async def get_party_state(session: AsyncSession = Depends(get_session)) -> dict:
    """Get current party mode state."""
    current = await party_service.get_current(session)
    if not current["active"]:
        tip = await session.get(AppSetting, "venmo_username")
        current["venmo_username"] = tip.value.get("value") if tip else None
    return current


@router.post("/activate")
async def activate_party(
    body: PartyActivate | None = None,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Enter party mode and create a new session."""
    async with party_service.lifecycle_lock:
        current = await party_service.get_current(session)
        if current["active"]:
            return current
        ids = body.menu_recipe_ids if body else None
        if ids is None:
            # HomeHub Social and Quick Start share the same inventory snapshot.
            ids = sorted(await suggestion_engine.get_makeable_recipe_ids(session, strict=True))
        elif ids:
            found = await session.scalars(select(Recipe.id).where(Recipe.id.in_(ids)))
            if set(found) != set(ids):
                raise HTTPException(409, "A drink is no longer available. Refresh your menu.")
        if not ids:
            raise HTTPException(409, "No drinks selected. Check My Bar or choose a custom menu.")
        return await party_service.activate(
            session,
            name=body.name if body else None,
            menu_recipe_ids=ids,
        )


@router.post("/deactivate")
async def deactivate_party(session: AsyncSession = Depends(get_session), session_id: int | None = None) -> dict:
    """Exit party mode, close session, compute stats."""
    async with party_service.lifecycle_lock:
        if session_id is not None:
            party = (await party_service.get_current(session))["session"]
            if not party or party["id"] != session_id:
                raise HTTPException(409, "The party changed. Check the current party before ending it.")
        return await party_service.deactivate(session)


@router.get("/plan")
async def get_plan(session: AsyncSession = Depends(get_session)):
    return {"plan": await party_planner.saved(session)}


@router.post("/plan/preview")
async def preview_plan(body: PartyPlan, session: AsyncSession = Depends(get_session)):
    return await party_planner.preview(session, body)


@router.put("/plan")
async def save_plan(body: PartyPlan, session: AsyncSession = Depends(get_session)):
    async with party_service.lifecycle_lock:
        await party_planner.check_version(session, body.version)
        await party_planner.preview(session, body)
        body.version += 1
        body.name = body.name.strip()
        await session.merge(AppSetting(key=party_planner.KEY, value=body.model_dump()))
        await session.commit()
        return body


@router.post("/plan/start")
async def start_plan(version: int, session: AsyncSession = Depends(get_session)):
    async with party_service.lifecycle_lock:
        saved = await party_planner.check_version(session, version)
        if not saved:
            raise HTTPException(409, "Save your menu first.")
        if (await party_service.get_current(session))["active"]:
            raise HTTPException(409, "A party is already open. Check Settings before starting another.")
        plan = PartyPlan.model_validate(saved)
        await party_planner.preview(session, plan)
        return await party_service.activate(session, plan.name, [d.id for d in plan.drinks])


@router.get("/history")
async def get_history(session: AsyncSession = Depends(get_session)) -> dict:
    """Get past party sessions with stats."""
    sessions = await party_service.get_history(session)
    return {"sessions": sessions, "count": len(sessions)}


@router.get("/room")
async def room_status(session: AsyncSession = Depends(get_session)) -> dict:
    current = await party_service.get_current(session)
    if not current["active"]:
        return {}
    return {"session_id": current["session"]["id"], **await home_hub_service.room_snapshot()}


@router.get("/stats")
async def get_live_stats(session: AsyncSession = Depends(get_session)) -> dict:
    """Get live analytics for current party session."""
    current = await party_service.get_current(session)
    if not current or not current.get("active"):
        raise HTTPException(status_code=404, detail="No active party")

    session_id = current["session"]["id"]
    stats = await party_service.compute_stats(session, session_id)
    stats["order_counts"] = current["session"]["order_counts"]
    return stats


@router.get("/options")
async def menu_options(session: AsyncSession = Depends(get_session)) -> dict:
    """Show the full catalogue for planning and mark single-serving options."""
    suggestions = await suggestion_engine.get_suggestions(session, max_missing=None)
    checks = {s["recipe"]["id"]: (s["availability"], s["reasons"], s["one_away"]) for s in suggestions}
    rows = await session.execute(select(Recipe.id, Recipe.name, Recipe.category).order_by(Recipe.name))
    recipes = []
    for row in rows:
        kind, reasons, gap = checks.get(row.id, ("review", ["No required ingredients listed"], None))
        recipes.append(dict(row._mapping, ready=kind == "ready", availability=kind, reasons=reasons, one_away=gap))
    return {"recipes": recipes}


@router.get("/guest-menu")
async def guest_menu(session: AsyncSession = Depends(get_session)) -> dict:
    """One consistent menu for HomeHub, without host settings or order counts."""
    async with party_service.lifecycle_lock:
        current = await party_service.get_current(session)
        party = current["session"] or {}
        recipes = await party_service.get_party_menu(session, current)
        return {
            "active": current["active"],
            "session_id": party.get("id"),
            "name": party.get("name"),
            "last_call": current.get("last_call", False),
            "recipes": [
                {key: recipe[key] for key in ("id", "name", "category", "glass_type")}
                for recipe in recipes
            ],
        }


@router.get("/menu")
async def get_party_menu(session: AsyncSession = Depends(get_session)) -> dict:
    """Get recipes available on the current party menu."""
    async with party_service.lifecycle_lock:
        current = await party_service.get_current(session)
        party = current["session"] or {}
        recipes = await party_service.get_party_menu(session, current)
        return {
            "active": current["active"],
            "session_id": party.get("id"),
            "name": party.get("name"),
            "last_call": current.get("last_call", False),
            "venmo_username": current.get("venmo_username"),
            "recipes": recipes,
            "count": len(recipes),
        }


@router.put("/venmo")
async def update_venmo(
    body: VenmoUpdate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Update Venmo username for tip jar."""
    result = await session.execute(
        select(AppSetting).where(AppSetting.key == "venmo_username")
    )
    existing = result.scalars().first()
    if existing:
        existing.value = {"value": body.username.strip()}
    else:
        session.add(AppSetting(
            key="venmo_username",
            value={"value": body.username.strip()},
        ))
    await session.commit()
    return {"status": "ok", "username": body.username.strip()}


@router.post("/last-call")
async def last_call(session: AsyncSession = Depends(get_session), session_id: int | None = None) -> dict:
    """Trigger Last Call — gradually dims lights and lowers music over 15 minutes."""
    async with party_service.lifecycle_lock:
        current = await party_service.get_current(session)
        if not current["active"]:
            raise HTTPException(status_code=400, detail="No active party")
        if session_id is not None and session_id != current["session"]["id"]:
            raise HTTPException(409, "The party changed. Check the current party before Last Call.")
        session_id = current["session"]["id"]
        if session_id not in party_service.last_calls:
            await party_service.set_last_call(session, True)
            party_service.last_calls[session_id] = asyncio.create_task(_last_call_sequence(session_id))
        return {"status": "ok", "message": "Last call in progress"}


async def _last_call_sequence(session_id: int) -> None:
    """Never close a later party, or reuse the request's DB connection."""
    from backend.database import async_session
    try:
        await home_hub_service.run_last_call(duration_minutes=15)
        async with party_service.lifecycle_lock, async_session() as session:
            current = await party_service.get_current(session)
            if current["active"] and current["session"]["id"] == session_id and current["last_call"]:
                await party_service.deactivate(session)
    finally:
        party_service.last_calls.pop(session_id, None)
