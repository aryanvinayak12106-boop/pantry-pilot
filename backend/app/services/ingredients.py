"""Conservative ingredient matching and dimensional unit conversions."""
import re
from collections import defaultdict

ALIASES = {
    "aubergine": "eggplant",
    "bell pepper": "capsicum",
    "chickpeas": "chickpea",
    "cilantro": "coriander",
    "coriander leaves": "coriander",
    "curd": "yogurt",
    "eggs": "egg",
    "garbanzo beans": "chickpea",
    "green onions": "green onion",
    "onions": "onion",
    "peanuts": "peanut",
    "scallion": "green onion",
    "scallions": "green onion",
    "spring onion": "green onion",
    "spring onions": "green onion",
    "tomatoes": "tomato",
}
UNIT_GROUPS = {
    "mass": {"g": 1.0, "gram": 1.0, "grams": 1.0, "kg": 1000.0, "oz": 28.3495, "lb": 453.592},
    "volume": {"ml": 1.0, "milliliter": 1.0, "l": 1000.0, "tsp": 4.92892, "tbsp": 14.7868, "cup": 236.588},
    "count": {"item": 1.0, "piece": 1.0, "pieces": 1.0, "clove": 1.0, "cloves": 1.0},
}
UNIT_MAP = {u: (group, scale) for group, units in UNIT_GROUPS.items() for u, scale in units.items()}


def normalize_name(name: str) -> str:
    value = re.sub(r"[^a-z0-9 ]", "", name.lower())
    value = re.sub(r"\b(chopped|crushed|diced|grated|minced|peeled|sliced)\b", "", value)
    value = re.sub(r"\s+", " ", value).strip()
    return ALIASES.get(value, value)


def convert(quantity: float, source: str, target: str) -> float | None:
    source, target = source.lower().strip(), target.lower().strip()
    if source == target:
        return quantity
    a, b = UNIT_MAP.get(source), UNIT_MAP.get(target)
    if not a or not b or a[0] != b[0]:
        return None
    return quantity * a[1] / b[1]


def pantry_match(ingredients: list[dict], pantry: list[dict]) -> list[dict]:
    available = defaultdict(list)
    for item in pantry:
        available[normalize_name(item["name"])].append(dict(item))
    result = []
    for ingredient in ingredients:
        name, needed, unit = normalize_name(ingredient["name"]), ingredient.get("quantity"), ingredient.get("unit", "item")
        remaining = needed
        matching = available.get(name, [])
        if remaining is None:
            has_item = bool(matching)
            missing = None if has_item else None
        else:
            for item in matching:
                qty = convert(item["quantity"], item["unit"], unit)
                if qty is None:
                    continue
                used = min(remaining, qty)
                remaining -= used
                item["quantity"] = max(0, item["quantity"] - (convert(used, unit, item["unit"]) or 0))
            has_item = remaining <= 1e-8
            missing = max(remaining, 0)
        result.append({"name": ingredient["name"], "unit": unit, "needed": needed,
                       "available": has_item, "missing_quantity": missing})
    return result


def aggregate_ingredients(ingredients: list[dict]) -> list[dict]:
    merged = []
    for item in ingredients:
        name, unit = normalize_name(item["name"]), item.get("unit", "item")
        qty = item.get("quantity")
        existing = next(
            (row for row in merged if row["name"] == name and convert(1, unit, row["unit"]) is not None),
            None,
        )
        if existing is None:
            merged.append({"name": name, "unit": unit, "quantity": qty})
        elif qty is not None and existing["quantity"] is not None:
            existing["quantity"] += convert(qty, unit, existing["unit"])
        else:
            existing["quantity"] = None
    return merged
