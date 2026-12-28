"""Unit tests for server-side inventory input validation."""

import pytest

from custom_components.fagyaszto.http import InputError, _validate_item, _validate_log_event


def valid_item(**overrides):
    item = {
        "id": "f19b8b68-95c3-4f2d-91e1-4f9d1cdb54f2",
        "name": "Csirkemell", "qty": 1.25, "unit": "kg",
        "stored": "2026-12-27", "bestBefore": "2027-06-30",
        "category": "Húsfélék", "freezer_id": "freezer-test",
    }
    item.update(overrides)
    return item


def test_valid_item_is_normalized():
    result = _validate_item(valid_item(), keep_id=True)
    assert result["name"] == "Csirkemell"
    assert result["qty"] == 1.25
    assert result["unit"] == "kg"


@pytest.mark.parametrize("overrides", [
    {"name": "  "}, {"name": "x" * 71}, {"qty": 0}, {"qty": -1},
    {"qty": 0.0001}, {"qty": float("nan")}, {"qty": True},
    {"unit": "pound"}, {"category": "Ismeretlen"},
    {"stored": "2026-02-30"}, {"bestBefore": 123},
])
def test_invalid_item_is_rejected(overrides):
    with pytest.raises(InputError):
        _validate_item(valid_item(**overrides), keep_id=True)


def test_legacy_html_export_item_is_accepted():
    legacy_item = {
        "id": "f19b8b68-95c3-4f2d-91e1-4f9d1cdb54f2",
        "name": "Fagyasztott borsó", "qty": 2, "unit": "csomag",
        "stored": "2026-12-20", "bestBefore": "2027-12-20",
        "category": "Zöldségek", "freezer_id": "freezer-1",
    }
    assert _validate_item(legacy_item, keep_id=True)["name"] == "Fagyasztott borsó"


def test_valid_log_event_is_normalized():
    event = {
        "id": "f19b8b68-95c3-4f2d-91e1-4f9d1cdb54f2",
        "item_id": "f19b8b68-95c3-4f2d-91e1-4f9d1cdb54f2",
        "action": "taken", "name": "Csirkemell", "qty": 0.5,
        "unit": "kg", "remaining": 0.75,
        "at": "2026-12-27T09:30:00+00:00",
    }
    result = _validate_log_event(event)
    assert result["action"] == "taken"
    assert result["remaining"] == 0.75


@pytest.mark.parametrize("event", [
    None,
    {"action": [], "at": "2026-12-27T09:30:00+00:00"},
    {"action": "unknown", "at": "2026-12-27T09:30:00+00:00"},
    {"action": "taken", "at": "not-a-date"},
    {"action": "taken", "at": "2026-12-27T09:30:00+00:00", "qty": -1},
    {"action": "taken", "at": "2026-12-27T09:30:00+00:00", "unit": "unknown"},
])
def test_invalid_log_event_is_rejected(event):
    with pytest.raises(InputError):
        _validate_log_event(event)



def test_drawer_id_is_preserved_and_validated():
    item = valid_item(drawer_id="drawer-test")
    result = _validate_item(item, keep_id=True, drawer_ids={"drawer-test"})
    assert result["drawer_id"] == "drawer-test"

    with pytest.raises(InputError, match="nem ehhez a fagyasztóhoz"):
        _validate_item(item, keep_id=True, drawer_ids={"another-drawer"})


def test_missing_drawer_remains_backward_compatible():
    result = _validate_item(valid_item(), keep_id=True, drawer_ids=set())
    assert result["drawer_id"] == ""
