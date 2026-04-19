"""Tests for party service — session lifecycle, stats, history."""
from unittest.mock import AsyncMock, patch

import pytest

from backend.models import AppSetting, Order, PartySession, Recipe
from backend.services import party_service


class TestGetCurrent:

    async def test_no_party(self, db_session):
        result = await party_service.get_current(db_session)
        assert result["active"] is False
        assert result["session"] is None

    async def test_active_party(self, db_session, ingredient_tree, sample_recipes, active_party):
        result = await party_service.get_current(db_session)
        assert result["active"] is True
        assert result["session"]["id"] == active_party.id
        assert result["session"]["name"] == "Test Party"


class TestActivate:

    @patch("backend.services.home_hub_service.trigger_mode", new_callable=AsyncMock)
    @patch("backend.services.home_hub_service.play_playlist", new_callable=AsyncMock)
    async def test_creates_session(self, mock_mode, mock_play, db_session, ingredient_tree, sample_recipes):
        result = await party_service.activate(db_session, name="Friday Night")
        assert result["active"] is True
        assert result["session"]["name"] == "Friday Night"

    @patch("backend.services.home_hub_service.trigger_mode", new_callable=AsyncMock)
    @patch("backend.services.home_hub_service.play_playlist", new_callable=AsyncMock)
    async def test_idempotent(self, mock_mode, mock_play, db_session, ingredient_tree, sample_recipes, active_party):
        result = await party_service.activate(db_session, name="Another Party")
        assert result["session"]["id"] == active_party.id

    @patch("backend.services.home_hub_service.trigger_mode", new_callable=AsyncMock)
    @patch("backend.services.home_hub_service.play_playlist", new_callable=AsyncMock)
    async def test_with_menu_ids(self, mock_mode, mock_play, db_session, ingredient_tree, sample_recipes):
        recipe_ids = [sample_recipes["old_fashioned"].id]
        result = await party_service.activate(
            db_session, menu_recipe_ids=recipe_ids
        )
        assert result["session"]["menu_recipe_ids"] == recipe_ids

    @patch("backend.services.home_hub_service.trigger_mode", new_callable=AsyncMock)
    @patch("backend.services.home_hub_service.play_playlist", new_callable=AsyncMock)
    async def test_clears_stuck_last_call(
        self, mock_mode, mock_play, db_session, ingredient_tree, sample_recipes,
    ):
        # Simulate the scenario where a prior party triggered last_call but the
        # 15-minute fade never cleared the flag (crash, restart, manual deactivate).
        db_session.add(AppSetting(key="last_call", value={"active": True}))
        await db_session.commit()

        result = await party_service.activate(db_session, name="Fresh Party")
        assert result["active"] is True
        assert result["last_call"] is False


class TestDeactivate:

    async def test_deactivate_closes_session(self, db_session, ingredient_tree, sample_recipes, active_party):
        result = await party_service.deactivate(db_session)
        assert result["active"] is False

    async def test_deactivate_cancels_pending_orders(
        self, db_session, ingredient_tree, sample_recipes, active_party
    ):
        order = Order(
            session_id=active_party.id,
            recipe_id=sample_recipes["old_fashioned"].id,
            guest_name="Alice",
            status="pending",
        )
        db_session.add(order)
        await db_session.commit()

        await party_service.deactivate(db_session)
        await db_session.refresh(order)
        assert order.status == "cancelled"

    async def test_deactivate_no_active_party(self, db_session):
        result = await party_service.deactivate(db_session)
        assert result["active"] is False

    async def test_deactivate_clears_last_call(
        self, db_session, ingredient_tree, sample_recipes, active_party,
    ):
        # Seed last_call as stuck-on (simulating a running fade sequence)
        db_session.add(AppSetting(key="last_call", value={"active": True}))
        await db_session.commit()

        await party_service.deactivate(db_session)

        from sqlalchemy import select
        result = await db_session.execute(
            select(AppSetting).where(AppSetting.key == "last_call")
        )
        setting = result.scalars().first()
        assert setting is not None
        assert setting.value == {"active": False}


class TestComputeStats:

    async def test_counts(self, db_session, ingredient_tree, sample_recipes, active_party):
        for name in ["Alice", "Bob", "Alice"]:
            order = Order(
                session_id=active_party.id,
                recipe_id=sample_recipes["old_fashioned"].id,
                guest_name=name,
                status="delivered",
            )
            db_session.add(order)
        await db_session.commit()

        stats = await party_service.compute_stats(db_session, active_party.id)
        assert stats["total_orders"] == 3
        assert stats["unique_guests"] == 2
        assert stats["most_popular"] == "Old Fashioned"

    async def test_empty_session(self, db_session, ingredient_tree, sample_recipes, active_party):
        stats = await party_service.compute_stats(db_session, active_party.id)
        assert stats["total_orders"] == 0
        assert stats["unique_guests"] == 0


class TestGetHistory:

    async def test_returns_past_sessions(self, db_session):
        from datetime import datetime, timezone
        party = PartySession(
            name="Past Party",
            ended_at=datetime.now(timezone.utc),
            stats={"total_orders": 5},
        )
        db_session.add(party)
        await db_session.commit()

        history = await party_service.get_history(db_session)
        assert len(history) >= 1
        assert history[0]["name"] == "Past Party"
        assert history[0]["stats"]["total_orders"] == 5


class TestGetPartyMenu:

    async def test_no_active_party(self, db_session):
        menu = await party_service.get_party_menu(db_session)
        assert menu == []

    @patch("backend.services.home_hub_service.trigger_mode", new_callable=AsyncMock)
    @patch("backend.services.home_hub_service.play_playlist", new_callable=AsyncMock)
    async def test_with_menu_ids(self, mock_mode, mock_play, db_session, ingredient_tree, sample_recipes):
        recipe_ids = [sample_recipes["old_fashioned"].id]
        await party_service.activate(db_session, menu_recipe_ids=recipe_ids)
        menu = await party_service.get_party_menu(db_session)
        assert len(menu) == 1
        assert menu[0]["name"] == "Old Fashioned"

    async def test_no_filter_returns_all(self, db_session, ingredient_tree, sample_recipes, active_party):
        menu = await party_service.get_party_menu(db_session)
        assert len(menu) == 3
