"""Tests for server-side recipe and missing-ingredient validation."""
from custom_components.fagyaszto.recipes import _validate_recipe


def stock_snapshot():
    return {
        "freezers": [
            {"id": "f1", "name": "Nagy fagyasztó"},
            {"id": "f2", "name": "Konyhai fagyasztó"},
        ],
        "items": [
            {"id": "i1", "name": "Csirkemell", "qty": 500, "unit": "g", "freezer_id": "f1"},
            {"id": "i2", "name": "Csirkemell", "qty": 0.5, "unit": "kg", "freezer_id": "f2"},
            {"id": "i3", "name": "Brokkoli", "qty": 300, "unit": "g", "freezer_id": "f1"},
        ],
    }


def recipe(ingredients):
    return {
        "title": "Csirkés brokkolis étel",
        "description": "Egyszerű, sütőben készülő étel.",
        "prep_minutes": 40,
        "servings": 4,
        "difficulty": "Közepes",
        "nutrition": {
            "kcal_per_serving": 520,
            "kcal_total": 2080,
            "protein_g_per_serving": 38,
            "carbs_g_per_serving": 52,
            "fat_g_per_serving": 18,
            "fiber_g_per_serving": 6,
        },
        "ingredients": ingredients,
        "steps": ["Első lépés.", "Második lépés.", "Harmadik lépés."],
    }


def validate(candidate):
    return _validate_recipe(
        candidate,
        stock_snapshot(),
        {"f1": "Nagy fagyasztó", "f2": "Konyhai fagyasztó"},
    )


def test_accepts_stock_combined_across_all_freezers_and_converts_units():
    result = validate(recipe([
        {"name": "Csirkemell", "qty": 0.8, "unit": "kg"},
        {"name": "Brokkoli", "qty": 250, "unit": "g"},
    ]))
    assert result is not None
    chicken = result["ingredients"][0]
    assert chicken["available_qty"] == 1.0
    assert chicken["missing_qty"] == 0
    assert {source["freezer"] for source in chicken["sources"]} == {
        "Nagy fagyasztó", "Konyhai fagyasztó"
    }
    assert result["missing_ingredients"] == []


def test_reports_missing_pantry_ingredient_instead_of_assuming_it_exists():
    result = validate(recipe([
        {"name": "Csirkemell", "qty": 0.5, "unit": "kg"},
        {"name": "Só", "qty": 1, "unit": "db"},
    ]))
    assert result is not None
    assert result["missing_ingredients"] == [{"name": "Só", "qty": 1.0, "unit": "db"}]
    assert result["ingredients"][1]["missing_qty"] == 1.0


def test_reports_exact_shortfall_when_stock_is_insufficient():
    result = validate(recipe([{"name": "Brokkoli", "qty": 0.5, "unit": "kg"}]))
    assert result is not None
    assert result["missing_ingredients"] == [{"name": "Brokkoli", "qty": 0.2, "unit": "kg"}]
    assert result["ingredients"][0]["available_qty"] == 0.3


def test_accepts_at_most_two_distinct_missing_ingredients():
    candidate = recipe([
        {"name": "Csirkemell", "qty": 0.5, "unit": "kg"},
        {"name": "Tojás", "qty": 2, "unit": "db"},
        {"name": "Tejföl", "qty": 1, "unit": "csomag"},
    ])
    result = validate(candidate)
    assert result is not None
    assert len(result["missing_ingredients"]) == 2


def test_rejects_three_or_more_distinct_missing_ingredients():
    candidate = recipe([
        {"name": "Csirkemell", "qty": 0.5, "unit": "kg"},
        {"name": "Tojás", "qty": 2, "unit": "db"},
        {"name": "Tejföl", "qty": 1, "unit": "csomag"},
        {"name": "Só", "qty": 1, "unit": "db"},
    ])
    assert validate(candidate) is None


def test_rejects_duplicate_ingredient_lines_that_exceed_total_stock_when_shortfall_limit_exceeded():
    candidate = recipe([
        {"name": "Brokkoli", "qty": 200, "unit": "g"},
        {"name": "Brokkoli", "qty": 200, "unit": "g"},
        {"name": "Só", "qty": 1, "unit": "db"},
        {"name": "Tojás", "qty": 1, "unit": "db"},
    ])
    assert validate(candidate) is None


def test_returns_estimated_nutrition_values():
    result = validate(recipe([{"name": "Csirkemell", "qty": 0.5, "unit": "kg"}]))
    assert result is not None
    assert result["nutrition"] == {
        "kcal_per_serving": 520.0,
        "kcal_total": 2080.0,
        "protein_g_per_serving": 38.0,
        "carbs_g_per_serving": 52.0,
        "fat_g_per_serving": 18.0,
        "fiber_g_per_serving": 6.0,
    }


def test_rejects_missing_or_invalid_nutrition_values():
    candidate = recipe([{"name": "Csirkemell", "qty": 0.5, "unit": "kg"}])
    del candidate["nutrition"]["fiber_g_per_serving"]
    assert validate(candidate) is None

    candidate = recipe([{"name": "Csirkemell", "qty": 0.5, "unit": "kg"}])
    candidate["nutrition"]["kcal_per_serving"] = float("nan")
    assert validate(candidate) is None
