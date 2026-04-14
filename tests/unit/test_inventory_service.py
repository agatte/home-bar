"""Tests for inventory service — stock management."""
import pytest

from backend.models import Bottle
from backend.services import inventory_service


class TestAdjustStock:

    async def test_absolute(self, db_session, ingredient_tree, sample_bottles):
        bottle = await inventory_service.adjust_stock(
            db_session, sample_bottles["makers"].id, amount_pct=50
        )
        assert bottle.current_amount_pct == 50

    async def test_delta_positive(self, db_session, ingredient_tree, sample_bottles):
        bottle = await inventory_service.adjust_stock(
            db_session, sample_bottles["makers"].id, delta_pct=10
        )
        assert bottle.current_amount_pct == 90  # was 80

    async def test_delta_negative(self, db_session, ingredient_tree, sample_bottles):
        bottle = await inventory_service.adjust_stock(
            db_session, sample_bottles["makers"].id, delta_pct=-30
        )
        assert bottle.current_amount_pct == 50  # was 80

    async def test_clamp_at_zero(self, db_session, ingredient_tree, sample_bottles):
        bottle = await inventory_service.adjust_stock(
            db_session, sample_bottles["makers"].id, delta_pct=-200
        )
        assert bottle.current_amount_pct == 0

    async def test_clamp_at_hundred(self, db_session, ingredient_tree, sample_bottles):
        bottle = await inventory_service.adjust_stock(
            db_session, sample_bottles["makers"].id, amount_pct=150
        )
        assert bottle.current_amount_pct == 100

    async def test_nonexistent_bottle(self, db_session):
        result = await inventory_service.adjust_stock(db_session, 9999, amount_pct=50)
        assert result is None


class TestGetLowStock:

    async def test_below_threshold(self, db_session, ingredient_tree, sample_bottles):
        sample_bottles["makers"].current_amount_pct = 15
        sample_bottles["makers"].low_stock_threshold = 20
        await db_session.commit()
        low = await inventory_service.get_low_stock(db_session)
        ids = [b.id for b in low]
        assert sample_bottles["makers"].id in ids

    async def test_at_threshold(self, db_session, ingredient_tree, sample_bottles):
        sample_bottles["makers"].current_amount_pct = 20
        sample_bottles["makers"].low_stock_threshold = 20
        await db_session.commit()
        low = await inventory_service.get_low_stock(db_session)
        ids = [b.id for b in low]
        assert sample_bottles["makers"].id in ids

    async def test_above_threshold(self, db_session, ingredient_tree, sample_bottles):
        sample_bottles["makers"].current_amount_pct = 80
        sample_bottles["makers"].low_stock_threshold = 20
        await db_session.commit()
        low = await inventory_service.get_low_stock(db_session)
        ids = [b.id for b in low]
        assert sample_bottles["makers"].id not in ids

    async def test_inactive_excluded(self, db_session, ingredient_tree, sample_bottles):
        sample_bottles["makers"].current_amount_pct = 5
        sample_bottles["makers"].is_active = False
        await db_session.commit()
        low = await inventory_service.get_low_stock(db_session)
        ids = [b.id for b in low]
        assert sample_bottles["makers"].id not in ids


class TestGetBottlesForIngredient:

    async def test_direct_match(self, db_session, ingredient_tree, sample_bottles):
        bottles = await inventory_service.get_bottles_for_ingredient(
            db_session, ingredient_tree["bourbon"].id
        )
        assert len(bottles) == 1
        assert bottles[0].name == "Maker's Mark"

    async def test_parent_finds_descendants(self, db_session, ingredient_tree, sample_bottles):
        bottles = await inventory_service.get_bottles_for_ingredient(
            db_session, ingredient_tree["whiskey"].id
        )
        assert len(bottles) == 1
        assert bottles[0].name == "Maker's Mark"

    async def test_inactive_excluded(self, db_session, ingredient_tree, sample_bottles):
        sample_bottles["makers"].is_active = False
        await db_session.commit()
        bottles = await inventory_service.get_bottles_for_ingredient(
            db_session, ingredient_tree["bourbon"].id
        )
        assert len(bottles) == 0
