"""One host draft. Preview all drinks against the same bottle balances."""
from collections import defaultdict

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.api.schemas.party import PartyPlan
from backend.models import AppSetting, Recipe, RecipeIngredient
from backend.services.inventory_service import plan_pours, stock_index

KEY = "party_plan"


async def saved(session: AsyncSession):
    row = await session.get(AppSetting, KEY)
    return row.value if row else None


async def check_version(session: AsyncSession, version: int):
    current = await saved(session)
    if version != (current or {}).get("version", 0):
        raise HTTPException(409, "This plan changed on another device. Reload to see the saved plan.")
    return current


def portions(plan: PartyPlan) -> dict[int, int]:
    counts = {d.id: d.servings for d in plan.drinks if d.servings is not None}
    auto = [d.id for d in plan.drinks if d.servings is None]
    if auto:
        left = max(len(auto), plan.guests * plan.rounds - sum(counts.values()))
        base, extra = divmod(left, len(auto))
        counts.update({rid: base + int(i < extra) for i, rid in enumerate(auto)})
    return counts


async def preview(session: AsyncSession, plan: PartyPlan):
    counts = portions(plan)
    recipes = list(await session.scalars(
        select(Recipe).where(Recipe.id.in_(counts))
        .options(selectinload(Recipe.ingredients).selectinload(RecipeIngredient.ingredient))
        .order_by(Recipe.name)
    ))
    if len(recipes) != len(counts):
        raise HTTPException(409, "A drink is no longer available. Remove it from your plan.")
    lines = [line for recipe in recipes for line in recipe.ingredients]
    index = await stock_index(session)
    pours, _ = plan_pours(index, lines, counts)
    measured = {}
    manual = defaultdict(float)
    for line in lines:
        iid = line.ingredient_id
        if iid in index.staples:
            continue
        pour = pours.get(line.id)
        source = pour.swap if pour and pour.swap else line.ingredient
        iid, name = source.id, source.name
        if pour and pour.required is not None:
            item = measured.setdefault((iid, pour.unit), {"unit": pour.unit, "id": iid, "name": name, "need": 0, "short": 0})
            item["need"] += pour.required
            item["short"] += pour.short
        else:
            kind = "Garnish" if line.is_garnish else "Optional" if line.is_optional else "Check"
            unit = (line.unit or "").strip().lower()
            known = bool(line.amount and line.amount > 0)
            manual[iid, name, unit, kind, known] += line.amount * counts[line.recipe_id] if known else 0
    return {
        "servings": counts,
        "total": sum(counts.values()),
        "ingredients": sorted(measured.values(), key=lambda item: (not item["short"], item["name"])),
        "manual": [
            {"id": iid, "name": name, "kind": kind, "amount": amount if known else None,
             "unit": unit, "stocked": bool(index.get(iid))}
            for (iid, name, unit, kind, known), amount in manual.items()
        ],
        "incomplete": [r.name for r in recipes if not r.ingredients],
    }
