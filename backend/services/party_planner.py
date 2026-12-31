"""One host draft. Preview all drinks against the same bottle balances."""
from collections import defaultdict
from math import ceil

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
    if not plan.estimate:
        return {d.id: 1 for d in plan.drinks}
    counts = {d.id: d.servings for d in plan.drinks if d.servings is not None}
    auto = [d.id for d in plan.drinks if d.servings is None]
    if auto:
        left = max(len(auto), plan.guests * plan.rounds - sum(counts.values()))
        base, extra = divmod(left, len(auto))
        counts.update({rid: base + int(i < extra) for i, rid in enumerate(auto)})
    return counts


def package_size(ingredient, unit, index):
    """Suggested retail size only. Never round recipe quantities or deductions."""
    if unit == "count":
        return 1
    for bottle in reversed(index.get(ingredient.id, [])):
        if bottle.ingredient_id == ingredient.id and bottle.stock_unit == unit == "ml":
            return bottle.volume_ml
    if unit == "g":
        return 500 if "sugar" in ingredient.name.casefold() else None
    if unit != "ml":
        return None
    if "vermouth" in ingredient.name.casefold():
        return 750
    return {"spirit": 750, "liqueur": 750, "wine": 750, "juice": 500,
            "syrup": 375, "bitters": 100}.get(ingredient.category)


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
    names = {r.id: r.name for r in recipes}
    sources = defaultdict(set)
    packages = {}
    manual = defaultdict(float)
    for line in lines:
        iid = line.ingredient_id
        if iid in index.staples:
            continue
        pour = pours.get(line.id)
        source = pour.swap if pour and pour.swap else line.ingredient
        iid, name = source.id, source.name
        if pour and pour.required is not None:
            sources[iid, pour.unit, "measured"].add(names[line.recipe_id])
            item = measured.setdefault((iid, pour.unit), {"unit": pour.unit, "id": iid, "name": name, "need": 0, "short": 0})
            item["need"] += pour.required
            item["short"] += pour.short
            if item["short"] > 0:
                size = package_size(source, pour.unit, index)
                if size:
                    packages[iid, pour.unit] = {"size": size, "count": max(1, ceil(item["short"] / size - 1e-10))}
        else:
            kind = "Garnish" if line.is_garnish else "Optional" if line.is_optional else "Check"
            unit = (line.unit or "").strip().lower()
            sources[iid, unit, kind].add(names[line.recipe_id])
            known = bool(line.amount and line.amount > 0)
            manual[iid, name, unit, kind, known] += line.amount * counts[line.recipe_id] if known else 0
    return {
        "servings": counts,
        "total": sum(counts.values()),
        "ingredients": [
            dict(item, drinks=sorted(sources[item["id"], item["unit"], "measured"]),
                 package=packages.get((item["id"], item["unit"])))
            for item in sorted(measured.values(), key=lambda i: (not i["short"], i["name"]))
        ],
        "manual": [
            {"id": iid, "name": name, "kind": kind, "amount": amount if known else None,
             "unit": unit, "drinks": sorted(sources[iid, unit, kind]), "stocked": bool(index.get(iid))}
            for (iid, name, unit, kind, known), amount in manual.items()
        ],
        "incomplete": [r.name for r in recipes if not r.ingredients],
    }
