import ast
import csv
import json
import re
from pathlib import Path

from app.services.ingredients import normalize_name

FRACTIONS = {
    "¼": 0.25,
    "½": 0.5,
    "¾": 0.75,
    "⅓": 1 / 3,
    "⅔": 2 / 3,
    "⅛": 0.125,
    "⅜": 0.375,
    "⅝": 0.625,
    "⅞": 0.875,
}
QUANTITY_PATTERN = re.compile(
    r"^\s*(?P<quantity>(?:\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?[¼½¾⅓⅔⅛⅜⅝⅞]?|[¼½¾⅓⅔⅛⅜⅝⅞]))\s*(?P<rest>.*)$"
)
UNIT_ALIASES = {
    "g": "g", "gram": "g", "grams": "g",
    "kg": "kg", "kilogram": "kg", "kilograms": "kg",
    "oz": "oz", "ounce": "oz", "ounces": "oz",
    "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb",
    "ml": "ml", "milliliter": "ml", "milliliters": "ml",
    "l": "l", "liter": "l", "liters": "l",
    "tsp": "tsp", "teaspoon": "tsp", "teaspoons": "tsp",
    "tbsp": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp",
    "c": "cup", "cup": "cup", "cups": "cup",
    "clove": "clove", "cloves": "clove",
    "piece": "piece", "pieces": "piece",
    "pinch": "pinch", "pinches": "pinch",
}


def parse_quantity(value: str) -> tuple[float | None, str, str]:
    """Extract a leading amount and recognized unit without guessing conversions."""
    match = QUANTITY_PATTERN.match(value)
    if not match:
        return None, "item", value.strip()

    quantity_text = match.group("quantity").strip()
    rest = match.group("rest").strip()
    try:
        if " " in quantity_text and "/" in quantity_text:
            whole, fraction = quantity_text.split(maxsplit=1)
            quantity = float(whole) + float(fraction.split("/")[0]) / float(fraction.split("/")[1])
        elif "/" in quantity_text:
            numerator, denominator = quantity_text.split("/", maxsplit=1)
            quantity = float(numerator) / float(denominator)
        else:
            fraction = next((char for char in FRACTIONS if char in quantity_text), None)
            if fraction:
                whole = quantity_text.replace(fraction, "")
                quantity = (float(whole) if whole else 0) + FRACTIONS[fraction]
            else:
                quantity = float(quantity_text)
    except (ValueError, ZeroDivisionError):
        return None, "item", value.strip()

    unit_match = re.match(r"^(?P<unit>[A-Za-z]+)\.?(?:\s+|$)(?P<name>.*)$", rest)
    if unit_match and unit_match.group("unit").lower() in UNIT_ALIASES:
        return quantity, UNIT_ALIASES[unit_match.group("unit").lower()], unit_match.group("name").strip()
    return quantity, "item", rest


def parse_list(value: str) -> list:
    value = (value or "").strip()
    if not value:
        return []
    try:
        parsed = ast.literal_eval(value)
        return parsed if isinstance(parsed, list) else [str(parsed)]
    except (ValueError, SyntaxError):
        return [part.strip() for part in re.split(r"\s*\|\s*|\s*;\s*|\s*,\s*", value) if part.strip()]


def map_row(row: dict) -> dict:
    lowered = {str(k).strip().lower(): v for k, v in row.items()}
    title = (
        lowered.get("title")
        or lowered.get("translatedrecipename")
        or lowered.get("recipename")
        or lowered.get("name")
        or lowered.get("recipe")
    )
    if not title:
        raise ValueError("CSV needs a title/name/recipe column")
    raw_ingredients = parse_list(
        lowered.get("translatedingredients")
        or lowered.get("ingredients")
        or lowered.get("ingredient")
        or ""
    )
    names = parse_list(lowered.get("ner") or lowered.get("cleaned_ingredients") or "")
    ingredients = []
    for idx, raw in enumerate(raw_ingredients):
        if isinstance(raw, dict):
            ingredients.append({"name": raw.get("name", ""), "quantity": raw.get("quantity"), "unit": raw.get("unit", "item")})
        else:
            raw_name = str(raw).strip()
            name = names[idx] if idx < len(names) else raw_name
            quantity, unit, parsed_name = parse_quantity(raw_name)
            ingredients.append({
                "name": parsed_name or str(name).strip(),
                "quantity": quantity,
                "unit": unit,
            })
    instructions_value = (
        lowered.get("translatedinstructions")
        or lowered.get("instructions")
        or lowered.get("directions")
        or ""
    )
    instructions = (
        [str(instructions_value).strip()]
        if lowered.get("translatedinstructions") or lowered.get("instructions")
        else parse_list(instructions_value)
    )
    serving = lowered.get("servings")
    try:
        serving = int(float(serving)) if serving else 4
    except (TypeError, ValueError):
        serving = 4
    prep_minutes = lowered.get("preptimeinmins")
    try:
        prep_minutes = int(float(prep_minutes)) if prep_minutes else None
    except (TypeError, ValueError):
        prep_minutes = None
    source = lowered.get("url") or lowered.get("source")
    return {"title": str(title).strip(), "ingredients": ingredients, "instructions": instructions,
            "servings": max(1, serving), "prep_minutes": prep_minutes, "cuisine": lowered.get("cuisine"),
            "source": str(source).strip() if source else "6000+ Indian Food Recipes Dataset",
            "is_sample": False, "nutrition": None}


def read_csv(path: str | Path, is_sample: bool = False):
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row")
        seen_recipes = set()
        for row in reader:
            title = next(
                (str(value).strip() for key, value in row.items()
                 if str(key).strip().lower() in {
                     "title", "name", "recipe", "recipename", "translatedrecipename"
                 } and value),
                "",
            )
            if not title:
                continue
            recipe = map_row(row)
            recipe_key = (
                re.sub(r"\s+", " ", recipe["title"]).casefold(),
                tuple(normalize_name(item["name"]) for item in recipe["ingredients"]),
            )
            if recipe_key in seen_recipes:
                continue
            seen_recipes.add(recipe_key)
            recipe["is_sample"] = is_sample
            yield recipe
