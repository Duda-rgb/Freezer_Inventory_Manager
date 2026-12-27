"""Tests for exact-mode Gemini recipe validation."""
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
        "ingredients": ingredients,
        "steps": ["Első lépés.", "Második lépés.", "Harmadik lépés."],
    }


def test_accepts_stock_combined_across_all_freezers_and_converts_units():
    result = _validate_recipe(
        recipe([
            {"name": "Csirkemell", "qty": 0.8, "unit": "kg"},
            {"name": "Brokkoli", "qty": 250, "unit": "g"},
        ]),
        stock_snapshot(),
        {"f1": "Nagy fagyasztó", "f2": "Konyhai fagyasztó"},
    )
    assert result is not None
    chicken = result["ingredients"][0]
    assert chicken["available_qty"] == 1.0
    assert {source["freezer"] for source in chicken["sources"]} == {
        "Nagy fagyasztó", "Konyhai fagyasztó"
    }


def test_rejects_missing_ingredient_even_if_it_is_a_common_pantry_item():
    result = _validate_recipe(
        recipe([
            {"name": "Csirkemell", "qty": 0.5, "unit": "kg"},
            {"name": "Só", "qty": 1, "unit": "db"},
        ]),
        stock_snapshot(),
        {"f1": "Nagy fagyasztó", "f2": "Konyhai fagyasztó"},
    )
    assert result is None


def test_rejects_insufficient_quantity():
    result = _validate_recipe(
        recipe([{"name": "Brokkoli", "qty": 0.5, "unit": "kg"}]),
        stock_snapshot(),
        {"f1": "Nagy fagyasztó", "f2": "Konyhai fagyasztó"},
    )
    assert result is None


def test_rejects_duplicate_ingredient_lines_that_exceed_total_stock():
    result = _validate_recipe(
        recipe([
            {"name": "Brokkoli", "qty": 200, "unit": "g"},
            {"name": "Brokkoli", "qty": 200, "unit": "g"},
        ]),
        stock_snapshot(),
        {"f1": "Nagy fagyasztó", "f2": "Konyhai fagyasztó"},
    )
    assert result is None


def test_rejects_synonyms_instead_of_exact_inventory_names():
    result = _validate_recipe(
        recipe([{"name": "Csirkehús", "qty": 0.5, "unit": "kg"}]),
        stock_snapshot(),
        {"f1": "Nagy fagyasztó", "f2": "Konyhai fagyasztó"},
    )
    assert result is None
