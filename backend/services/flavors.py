"""Ingredient-derived taste labels shared by host search and recommendations."""
import re
from collections.abc import Iterable

_RULES = {
    "Citrus": "lemon lime grapefruit orange yuzu citrus",
    "Sour": "lemon lime grapefruit yuzu sour tart",
    "Sweet": "syrup sugar grenadine liqueur honey agave orgeat",
    "Bitter": "bitters campari fernet cynar aperol amaro",
    "Refreshing": "soda tonic sparkling ginger mint cucumber seltzer",
    "Herbal": "mint basil rosemary thyme chartreuse sage",
    "Tropical": "pineapple coconut passionfruit mango guava banana",
    "Fruity": "strawberry blueberry raspberry cherry cranberry peach apple melon",
    "Creamy": "cream milk egg baileys",
    "Coffee": "coffee espresso kahlua",
    "Spicy": "ginger chili jalapeno jalapeño pepper cayenne",
    "Smoky": "mezcal smoked peated",
}
_SPIRITS = set("vodka gin rum tequila whiskey whisky bourbon scotch brandy cognac mezcal absinthe".split())


def profile(names: Iterable[str]) -> list[str]:
    """Use whole words so ginger never counts as gin."""
    lines = [set(re.findall(r"\w+", name.casefold())) for name in names]
    words = set().union(*lines)
    tags = [tag for tag, hints in _RULES.items() if words.intersection(hints.split())]
    if lines and sum(bool(line & _SPIRITS) for line in lines) / len(lines) > 0.4:
        tags.append("Strong")
    return tags
