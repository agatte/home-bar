"""Tests for order service — state machine, stock deduction."""
from unittest.mock import AsyncMock, patch

import pytest

from backend.models import Recipe, RecipeIngredient
from backend.services import order_service


@pytest.fixture
async def recipe_with_bottle(db_session, ingredient_tree, sample_bottles):
    """Create a recipe whose ingredients match sample_bottles."""
    recipe = Recipe(
        name="Test Cocktail",
        slug="test-cocktail",
        category="classic",
        instructions="Stir.",
        color_hex="#c77d2a",
    )
    db_session.add(recipe)
    await db_session.flush()

    db_session.add(RecipeIngredient(
        recipe_id=recipe.id,
        ingredient_id=ingredient_tree["bourbon"].id,
        amount=2.0, unit="oz", sort_order=0,
    ))
    await db_session.flush()
    await db_session.commit()
    return recipe


class TestCreateOrder:

    async def test_success(self, db_session, recipe_with_bottle):
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "Alice"
        )
        assert result["status"] == "pending"
        assert result["guest_name"] == "Alice"
        assert result["recipe_name"] == "Test Cocktail"

    async def test_invalid_recipe_raises(self, db_session):
        with pytest.raises(ValueError, match="Recipe not found"):
            await order_service.create_order(db_session, 9999, "Alice")

    async def test_whitespace_stripped(self, db_session, recipe_with_bottle):
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "  Alice  "
        )
        assert result["guest_name"] == "Alice"

    async def test_notes_stripped(self, db_session, recipe_with_bottle):
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "Alice", notes="  no ice  "
        )
        assert result["notes"] == "no ice"

    async def test_with_session_id(self, db_session, recipe_with_bottle, active_party):
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "Alice",
            session_id=active_party.id,
        )
        assert result["session_id"] == active_party.id


class TestUpdateStatus:

    async def _create_pending(self, db_session, recipe_with_bottle):
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "Alice"
        )
        return result["id"]

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_pending_to_making(self, mock_lights, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        result = await order_service.update_status(db_session, oid, "making")
        assert result["status"] == "making"
        assert result["started_at"] is not None

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_making_triggers_lights(self, mock_lights, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        await order_service.update_status(db_session, oid, "making")
        mock_lights.assert_called_once_with("#c77d2a")

    async def test_pending_to_cancelled(self, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        result = await order_service.update_status(db_session, oid, "cancelled")
        assert result["status"] == "cancelled"

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_making_to_ready(self, mock_lights, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        await order_service.update_status(db_session, oid, "making")
        result = await order_service.update_status(db_session, oid, "ready")
        assert result["status"] == "ready"

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_ready_to_delivered(self, mock_lights, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        await order_service.update_status(db_session, oid, "making")
        result = await order_service.update_status(db_session, oid, "ready")
        result = await order_service.update_status(db_session, oid, "delivered")
        assert result["status"] == "delivered"
        assert result["completed_at"] is not None

    async def test_pending_to_ready_rejected(self, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        with pytest.raises(ValueError, match="Cannot transition"):
            await order_service.update_status(db_session, oid, "ready")

    async def test_pending_to_delivered_rejected(self, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        with pytest.raises(ValueError, match="Cannot transition"):
            await order_service.update_status(db_session, oid, "delivered")

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_making_to_pending_rejected(self, mock_lights, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        await order_service.update_status(db_session, oid, "making")
        with pytest.raises(ValueError, match="Cannot transition"):
            await order_service.update_status(db_session, oid, "pending")

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_delivered_is_terminal(self, mock_lights, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        await order_service.update_status(db_session, oid, "making")
        await order_service.update_status(db_session, oid, "ready")
        await order_service.update_status(db_session, oid, "delivered")
        with pytest.raises(ValueError, match="Cannot transition"):
            await order_service.update_status(db_session, oid, "making")

    async def test_cancelled_is_terminal(self, db_session, recipe_with_bottle):
        oid = await self._create_pending(db_session, recipe_with_bottle)
        await order_service.update_status(db_session, oid, "cancelled")
        with pytest.raises(ValueError, match="Cannot transition"):
            await order_service.update_status(db_session, oid, "pending")

    async def test_nonexistent_order(self, db_session):
        result = await order_service.update_status(db_session, 9999, "making")
        assert result is None


class TestCompleteOrder:

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_without_stock_deduction(self, mock_lights, db_session, recipe_with_bottle, sample_bottles):
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "Alice"
        )
        oid = result["id"]
        await order_service.update_status(db_session, oid, "making")
        await order_service.update_status(db_session, oid, "ready")
        result = await order_service.complete_order(db_session, oid, deduct_stock=False)
        assert result["status"] == "delivered"
        # Bottle unchanged
        await db_session.refresh(sample_bottles["makers"])
        assert sample_bottles["makers"].current_amount_pct == 80

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_with_stock_deduction(self, mock_lights, db_session, recipe_with_bottle, sample_bottles):
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "Alice"
        )
        oid = result["id"]
        await order_service.update_status(db_session, oid, "making")
        await order_service.update_status(db_session, oid, "ready")
        await order_service.complete_order(db_session, oid, deduct_stock=True)
        await db_session.refresh(sample_bottles["makers"])
        assert sample_bottles["makers"].current_amount_pct == 72  # 2 oz of 750 ml

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_deduction_clamps_at_zero(self, mock_lights, db_session, recipe_with_bottle, sample_bottles):
        # Set bottle to 2%
        sample_bottles["makers"].current_amount_pct = 2
        await db_session.commit()
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "Alice"
        )
        oid = result["id"]
        await order_service.update_status(db_session, oid, "making")
        await order_service.update_status(db_session, oid, "ready")
        await order_service.complete_order(db_session, oid, deduct_stock=True)
        await db_session.refresh(sample_bottles["makers"])
        assert sample_bottles["makers"].current_amount_pct == 0

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_increments_recipe_times_made(self, mock_lights, db_session, recipe_with_bottle):
        assert recipe_with_bottle.times_made == 0
        oid = (await order_service.create_order(db_session, recipe_with_bottle.id, "Alice"))["id"]
        await order_service.update_status(db_session, oid, "making")
        await order_service.update_status(db_session, oid, "ready")
        await order_service.update_status(db_session, oid, "delivered")
        await db_session.refresh(recipe_with_bottle)
        assert recipe_with_bottle.times_made == 1

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_cancelled_does_not_increment(self, mock_lights, db_session, recipe_with_bottle):
        oid = (await order_service.create_order(db_session, recipe_with_bottle.id, "Alice"))["id"]
        await order_service.update_status(db_session, oid, "cancelled")
        await db_session.refresh(recipe_with_bottle)
        assert recipe_with_bottle.times_made == 0

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_deduction_matches_descendant_bottle(
        self, mock_lights, db_session, ingredient_tree, sample_bottles
    ):
        """Recipe calls for a parent ingredient (Whiskey) — bottle tagged with a
        descendant (Bourbon via Maker's Mark) should still be deducted.
        This is the common real-world case: recipes use generic ingredients,
        inventory has specific brands."""
        recipe = Recipe(
            name="Generic Whiskey Drink",
            slug="generic-whiskey-drink",
            category="classic",
            instructions="Stir.",
        )
        db_session.add(recipe)
        await db_session.flush()
        db_session.add(RecipeIngredient(
            recipe_id=recipe.id,
            ingredient_id=ingredient_tree["whiskey"].id,  # parent of Bourbon
            amount=2.0, unit="oz", sort_order=0,
        ))
        await db_session.commit()

        oid = (await order_service.create_order(db_session, recipe.id, "Alice"))["id"]
        await order_service.update_status(db_session, oid, "making")
        await order_service.update_status(db_session, oid, "ready")
        await order_service.complete_order(db_session, oid, deduct_stock=True)

        await db_session.refresh(sample_bottles["makers"])
        assert sample_bottles["makers"].current_amount_pct == 72  # 2 oz of 750 ml


class TestGetQueue:

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_returns_pending_and_making(self, mock_lights, db_session, recipe_with_bottle):
        r1 = await order_service.create_order(db_session, recipe_with_bottle.id, "Alice")
        r2 = await order_service.create_order(db_session, recipe_with_bottle.id, "Bob")
        await order_service.update_status(db_session, r2["id"], "making")
        queue = await order_service.get_queue(db_session)
        assert {o["id"] for o in queue} == {r1["id"], r2["id"]}
        statuses = {o["status"] for o in queue}
        assert statuses == {"pending", "making"}

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_excludes_delivered_and_cancelled(self, mock_lights, db_session, recipe_with_bottle):
        r1 = await order_service.create_order(db_session, recipe_with_bottle.id, "Alice")
        r2 = await order_service.create_order(db_session, recipe_with_bottle.id, "Bob")
        await order_service.update_status(db_session, r1["id"], "cancelled")
        await order_service.update_status(db_session, r2["id"], "making")
        await order_service.update_status(db_session, r2["id"], "ready")
        await order_service.update_status(db_session, r2["id"], "delivered")
        queue = await order_service.get_queue(db_session)
        assert len(queue) == 0


class TestCancelOrder:

    async def test_cancel_from_pending(self, db_session, recipe_with_bottle):
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "Alice"
        )
        cancelled = await order_service.cancel_order(db_session, result["id"])
        assert cancelled["status"] == "cancelled"

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_cancel_from_making(self, mock_lights, db_session, recipe_with_bottle):
        result = await order_service.create_order(
            db_session, recipe_with_bottle.id, "Alice"
        )
        await order_service.update_status(db_session, result["id"], "making")
        cancelled = await order_service.cancel_order(db_session, result["id"])
        assert cancelled["status"] == "cancelled"
