from app.services.ingredients import aggregate_ingredients, convert, normalize_name, pantry_match
from app.services.dataset import map_row, parse_quantity, read_csv
from app.schemas import GeneratedRecipe, GenerateRequest
from app.services.ai import validate_restrictions
from pydantic import ValidationError
import pytest


def test_units_convert_only_within_dimensions():
    assert convert(1, "kg", "g") == 1000
    assert convert(1, "cup", "ml") == 236.588
    assert convert(1, "cup", "g") is None


def test_pantry_subtracts_partial_quantity_and_does_not_guess_units():
    ingredients = [{"name": "tomato", "quantity": 3, "unit": "item"}]
    pantry = [{"name": "tomatoes", "quantity": 1, "unit": "item"}]
    result = pantry_match(ingredients, pantry)[0]
    assert result["available"] is False
    assert result["missing_quantity"] == 2
    assert pantry_match([{"name": "flour", "quantity": 1, "unit": "cup"}],
                        [{"name": "flour", "quantity": 100, "unit": "g"}])[0]["missing_quantity"] == 1


def test_normalization_and_aggregation_preserve_incompatible_units():
    assert normalize_name("Scallions") == "green onion"
    assert normalize_name("Chopped onions") == "onion"
    assert normalize_name("cilantro") == "coriander"
    assert normalize_name("curd") == "yogurt"
    result = aggregate_ingredients([
        {"name": "tomatoes", "quantity": 2, "unit": "item"},
        {"name": "tomato", "quantity": 1, "unit": "item"},
        {"name": "tomato", "quantity": 1, "unit": "cup"},
    ])
    assert len(result) == 2
    assert next(x for x in result if x["unit"] == "item")["quantity"] == 3


def test_aggregation_converts_compatible_units_and_matching_does_not_mutate_input():
    result = aggregate_ingredients([
        {"name": "rice", "quantity": 1, "unit": "kg"},
        {"name": "rice", "quantity": 250, "unit": "g"},
    ])
    assert result == [{"name": "rice", "unit": "kg", "quantity": 1.25}]

    pantry = [{"name": "rice", "quantity": 100, "unit": "g"}]
    pantry_match([{"name": "rice", "quantity": 300, "unit": "g"}], pantry)
    assert pantry == [{"name": "rice", "quantity": 100, "unit": "g"}]


def test_dataset_normalizes_recipe_nlg_style_row():
    row = map_row({"title": "Simple dish", "ingredients": "['1 cup rice', 'salt']",
                   "NER": "['rice', 'salt']", "directions": "['Boil.', 'Serve.']"})
    assert row["title"] == "Simple dish"
    assert row["ingredients"][0]["name"] == "rice"
    assert row["instructions"] == ["Boil.", "Serve."]
    assert row["is_sample"] is False
    assert row["ingredients"][0] == {"name": "rice", "quantity": 1.0, "unit": "cup"}


def test_dataset_normalizes_indian_csv_style_row():
    row = map_row({
        "RecipeName": "Indian dish",
        "TranslatedRecipeName": "Simple Indian dish",
        "TranslatedIngredients": "1 cup rice,2 eggs,1 Onion",
        "TranslatedInstructions": "Cook rice. Fry eggs.",
        "PrepTimeInMins": "10",
        "Servings": "2",
        "Cuisine": "Indian",
        "URL": "https://example.com/recipe",
    })
    assert row["title"] == "Simple Indian dish"
    assert row["instructions"] == ["Cook rice. Fry eggs."]
    assert row["prep_minutes"] == 10
    assert row["servings"] == 2
    assert row["cuisine"] == "Indian"
    assert row["source"] == "https://example.com/recipe"


def test_dataset_parses_common_units_and_unicode_fractions():
    assert parse_quantity("2½ tsp. kosher salt") == (2.5, "tsp", "kosher salt")
    assert parse_quantity("1 1/2 pounds potatoes") == (1.5, "lb", "potatoes")
    assert parse_quantity("¾ cup flour") == (0.75, "cup", "flour")
    assert parse_quantity("salt to taste") == (None, "item", "salt to taste")


def test_ai_output_schema_and_allergy_validation():
    with pytest.raises(ValidationError):
        GeneratedRecipe.model_validate_json('{"title":"broken"}')

    request = GenerateRequest(ingredients=["rice"], allergies=["peanuts"])
    recipe = GeneratedRecipe(
        title="Rice bowl",
        ingredients=[{"name": "rice", "quantity": 1, "unit": "cup"}],
        instructions=["Cook rice."],
        servings=2,
    )
    result = validate_restrictions(recipe, request)
    assert any("cannot guarantee allergy safety" in warning for warning in result.warnings)

    unsafe_data = recipe.model_dump()
    unsafe_data["ingredients"] = [{"name": "peanut butter", "quantity": 1, "unit": "tbsp"}]
    unsafe_recipe = GeneratedRecipe.model_validate(unsafe_data)
    with pytest.raises(ValueError, match="conflict"):
        validate_restrictions(unsafe_recipe, request)


def test_dataset_sample_import_is_explicit(tmp_path):
    source = tmp_path / "sample.csv"
    source.write_text(
        'title,ingredients,directions\n'
        'Sample dish,rice,Boil rice\n'
        'Sample dish,rice,Boil rice\n'
        ',beans,Boil beans\n',
        encoding="utf-8",
    )
    production_rows = list(read_csv(source))
    sample_rows = list(read_csv(source, is_sample=True))
    assert len(production_rows) == 1
    assert production_rows[0]["is_sample"] is False
    assert len(sample_rows) == 1
    assert sample_rows[0]["is_sample"] is True
