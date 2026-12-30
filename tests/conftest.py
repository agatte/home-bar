"""Shared test fixtures — async DB engine, session, and data factories."""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.config import settings
from backend.database import Base
from backend.models import (
    AppSetting,
    Bottle,
    Ingredient,
    IngredientSubstitution,
    PartySession,
    Recipe,
    RecipeIngredient,
)


@pytest.fixture
async def engine():
    """Create a fresh in-memory SQLite engine for each test."""
    eng = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
async def db_session(engine):
    """Provide an async session that rolls back after each test."""
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def ingredient_tree(db_session):
    """Create a realistic 3-level ingredient hierarchy.

    Structure:
        Spirits (root)          ← excluded from inventory set
        ├── Whiskey             ← second-level, included
        │   ├── Bourbon
        │   └── Rye Whiskey
        └── Rum
            └── Light Rum
        Mixers (root)           ← excluded from inventory set
        ├── Juices
        │   ├── Lemon Juice
        │   └── Fresh Lemon Juice   ← name-variant of Lemon Juice
        │   └── Lime Juice
        └── Syrups
            └── Simple Syrup
        Liqueurs (root)         ← excluded from inventory set
        └── Orange Liqueur
            └── Triple Sec
        Bitters (root)          ← excluded from inventory set
        └── Angostura Bitters
    """
    # Roots
    spirits = Ingredient(name="Spirits", category="spirit", parent_id=None)
    mixers = Ingredient(name="Mixers", category="mixer", parent_id=None)
    liqueurs = Ingredient(name="Liqueurs", category="liqueur", parent_id=None)
    bitters_root = Ingredient(name="Bitters", category="bitter", parent_id=None)
    db_session.add_all([spirits, mixers, liqueurs, bitters_root])
    await db_session.flush()

    # Second level
    whiskey = Ingredient(name="Whiskey", category="spirit", parent_id=spirits.id)
    rum = Ingredient(name="Rum", category="spirit", parent_id=spirits.id)
    juices = Ingredient(name="Juices", category="mixer", parent_id=mixers.id)
    syrups = Ingredient(name="Syrups", category="mixer", parent_id=mixers.id)
    orange_liqueur = Ingredient(
        name="Orange Liqueur", category="liqueur", parent_id=liqueurs.id
    )
    db_session.add_all([whiskey, rum, juices, syrups, orange_liqueur])
    await db_session.flush()

    # Third level
    bourbon = Ingredient(name="Bourbon", category="spirit", parent_id=whiskey.id)
    rye = Ingredient(name="Rye Whiskey", category="spirit", parent_id=whiskey.id)
    light_rum = Ingredient(name="Light Rum", category="spirit", parent_id=rum.id)
    lemon_juice = Ingredient(
        name="Lemon Juice", category="mixer", parent_id=juices.id
    )
    fresh_lemon = Ingredient(
        name="Fresh Lemon Juice", category="mixer", parent_id=juices.id
    )
    lime_juice = Ingredient(
        name="Lime Juice", category="mixer", parent_id=juices.id
    )
    simple_syrup = Ingredient(
        name="Simple Syrup", category="mixer", parent_id=syrups.id
    )
    triple_sec = Ingredient(
        name="Triple Sec", category="liqueur", parent_id=orange_liqueur.id
    )
    angostura = Ingredient(
        name="Angostura Bitters", category="bitter", parent_id=bitters_root.id
    )
    db_session.add_all([
        bourbon, rye, light_rum, lemon_juice, fresh_lemon,
        lime_juice, simple_syrup, triple_sec, angostura,
    ])
    await db_session.flush()
    await db_session.commit()

    return {
        # Roots
        "spirits": spirits,
        "mixers": mixers,
        "liqueurs": liqueurs,
        "bitters_root": bitters_root,
        # Second level
        "whiskey": whiskey,
        "rum": rum,
        "juices": juices,
        "syrups": syrups,
        "orange_liqueur": orange_liqueur,
        # Leaves
        "bourbon": bourbon,
        "rye": rye,
        "light_rum": light_rum,
        "lemon_juice": lemon_juice,
        "fresh_lemon": fresh_lemon,
        "lime_juice": lime_juice,
        "simple_syrup": simple_syrup,
        "triple_sec": triple_sec,
        "angostura": angostura,
    }


@pytest.fixture
async def sample_bottles(db_session, ingredient_tree):
    """Create bottles: Maker's Mark (Bourbon, 80%), Fresh Lemons (Lemon Juice, 100%)."""
    makers = Bottle(
        name="Maker's Mark",
        ingredient_id=ingredient_tree["bourbon"].id,
        brand="Maker's Mark",
        volume_ml=750,
        current_amount_pct=80,
        is_active=True,
    )
    lemons = Bottle(
        name="Fresh Lemons",
        ingredient_id=ingredient_tree["lemon_juice"].id,
        volume_ml=500,
        current_amount_pct=100,
        is_active=True,
    )
    db_session.add_all([makers, lemons])
    await db_session.flush()
    await db_session.commit()
    return {"makers": makers, "lemons": lemons}


@pytest.fixture
async def sample_recipes(db_session, ingredient_tree):
    """Create 3 recipes with varying makeability.

    - Old Fashioned: bourbon + angostura + simple syrup → makeable with bourbon+lemons+syrup+bitters
    - Whiskey Sour: bourbon + lemon juice + simple syrup → partially makeable
    - Daiquiri: light rum + lime juice + simple syrup → not makeable (no rum)
    """
    tree = ingredient_tree

    old_fashioned = Recipe(
        name="Old Fashioned",
        slug="old-fashioned",
        category="classic",
        instructions="Stir with ice, strain.",
        color_hex="#c77d2a",
    )
    whiskey_sour = Recipe(
        name="Whiskey Sour",
        slug="whiskey-sour",
        category="classic",
        instructions="Shake with ice, strain.",
    )
    daiquiri = Recipe(
        name="Daiquiri",
        slug="daiquiri",
        category="classic",
        instructions="Shake with ice, strain.",
    )
    db_session.add_all([old_fashioned, whiskey_sour, daiquiri])
    await db_session.flush()

    # Old Fashioned ingredients
    db_session.add_all([
        RecipeIngredient(
            recipe_id=old_fashioned.id,
            ingredient_id=tree["bourbon"].id,
            amount=2.0, unit="oz", sort_order=0,
        ),
        RecipeIngredient(
            recipe_id=old_fashioned.id,
            ingredient_id=tree["angostura"].id,
            amount=2.0, unit="dash", sort_order=1,
        ),
        RecipeIngredient(
            recipe_id=old_fashioned.id,
            ingredient_id=tree["simple_syrup"].id,
            amount=0.25, unit="oz", sort_order=2,
        ),
    ])

    # Whiskey Sour ingredients
    db_session.add_all([
        RecipeIngredient(
            recipe_id=whiskey_sour.id,
            ingredient_id=tree["bourbon"].id,
            amount=2.0, unit="oz", sort_order=0,
        ),
        RecipeIngredient(
            recipe_id=whiskey_sour.id,
            ingredient_id=tree["lemon_juice"].id,
            amount=1.0, unit="oz", sort_order=1,
        ),
        RecipeIngredient(
            recipe_id=whiskey_sour.id,
            ingredient_id=tree["simple_syrup"].id,
            amount=0.75, unit="oz", sort_order=2,
        ),
    ])

    # Daiquiri ingredients
    db_session.add_all([
        RecipeIngredient(
            recipe_id=daiquiri.id,
            ingredient_id=tree["light_rum"].id,
            amount=2.0, unit="oz", sort_order=0,
        ),
        RecipeIngredient(
            recipe_id=daiquiri.id,
            ingredient_id=tree["lime_juice"].id,
            amount=1.0, unit="oz", sort_order=1,
        ),
        RecipeIngredient(
            recipe_id=daiquiri.id,
            ingredient_id=tree["simple_syrup"].id,
            amount=0.75, unit="oz", sort_order=2,
        ),
    ])

    await db_session.flush()
    await db_session.commit()

    return {
        "old_fashioned": old_fashioned,
        "whiskey_sour": whiskey_sour,
        "daiquiri": daiquiri,
    }


@pytest.fixture
async def sample_substitutions(db_session, ingredient_tree):
    """Create substitution: Rye Whiskey ↔ Bourbon."""
    sub = IngredientSubstitution(
        ingredient_id=ingredient_tree["bourbon"].id,
        substitute_id=ingredient_tree["rye"].id,
        notes="Similar flavor profile",
    )
    db_session.add(sub)
    await db_session.flush()
    await db_session.commit()
    return [sub]


@pytest.fixture
async def active_party(db_session, sample_recipes):
    """Create an active party session."""
    party = PartySession(name="Test Party")
    db_session.add(party)
    await db_session.flush()

    setting = AppSetting(
        key="party_mode",
        value={"active": True, "session_id": party.id},
    )
    db_session.add(setting)
    await db_session.flush()
    await db_session.commit()

    return party


@pytest.fixture(autouse=True)
def offline_home_hub(monkeypatch):
    """Tests must never actuate devices, even with a production-like .env."""
    monkeypatch.setattr(settings, "HOME_HUB_URL", None)
    monkeypatch.setattr(settings, "HOME_HUB_API_KEY", None)
