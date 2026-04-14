"""Tests for home hub service — color conversion, mocked HTTP."""
from unittest.mock import AsyncMock, patch

import pytest

from backend.services import home_hub_service


class TestHexToHueState:

    def test_red(self):
        state = home_hub_service.hex_to_hue_state("#FF0000")
        assert state["on"] is True
        assert state["hue"] == 0
        assert state["sat"] == 254

    def test_blue(self):
        state = home_hub_service.hex_to_hue_state("#0000FF")
        assert state["hue"] == pytest.approx(43690, abs=10)
        assert state["sat"] == 254

    def test_green(self):
        state = home_hub_service.hex_to_hue_state("#00FF00")
        assert state["hue"] == pytest.approx(21845, abs=10)

    def test_white(self):
        state = home_hub_service.hex_to_hue_state("#FFFFFF")
        assert state["sat"] == 0

    def test_brightness_default(self):
        state = home_hub_service.hex_to_hue_state("#FF0000")
        assert state["bri"] == 180

    def test_brightness_custom(self):
        state = home_hub_service.hex_to_hue_state("#FF0000", brightness=100)
        assert state["bri"] == 100

    def test_brightness_clamped_high(self):
        state = home_hub_service.hex_to_hue_state("#FF0000", brightness=300)
        assert state["bri"] == 254

    def test_brightness_clamped_low(self):
        state = home_hub_service.hex_to_hue_state("#FF0000", brightness=0)
        assert state["bri"] == 1

    def test_transition_time(self):
        state = home_hub_service.hex_to_hue_state("#FF0000")
        assert state["transitiontime"] == 20

    def test_strips_hash(self):
        state1 = home_hub_service.hex_to_hue_state("#FF0000")
        state2 = home_hub_service.hex_to_hue_state("FF0000")
        assert state1["hue"] == state2["hue"]


class TestSetCocktailLights:

    @patch("backend.services.home_hub_service.settings")
    async def test_no_url_returns_false(self, mock_settings):
        mock_settings.HOME_HUB_URL = None
        result = await home_hub_service.set_cocktail_lights("#FF0000")
        assert result is False

    @patch("backend.services.home_hub_service.settings")
    async def test_no_color_returns_false(self, mock_settings):
        mock_settings.HOME_HUB_URL = "http://test:8000"
        result = await home_hub_service.set_cocktail_lights("")
        assert result is False

    @patch("backend.services.home_hub_service._post", new_callable=AsyncMock, return_value=True)
    @patch("backend.services.home_hub_service.settings")
    async def test_success(self, mock_settings, mock_post):
        mock_settings.HOME_HUB_URL = "http://test:8000"
        result = await home_hub_service.set_cocktail_lights("#FF0000")
        assert result is True
        mock_post.assert_called_once()

    @patch("backend.services.home_hub_service._post", new_callable=AsyncMock, return_value=False)
    @patch("backend.services.home_hub_service.settings")
    async def test_failure(self, mock_settings, mock_post):
        mock_settings.HOME_HUB_URL = "http://test:8000"
        result = await home_hub_service.set_cocktail_lights("#FF0000")
        assert result is False
