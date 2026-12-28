"""Regression tests for safe freezer and section management."""

import asyncio
import json
from copy import deepcopy

from custom_components.fagyaszto.http import (
    FagyasztoDrawerView,
    FagyasztoFreezerView,
)


class FakeRequest:
    def __init__(self, payload=None):
        self.payload = payload or {}

    async def json(self):
        return self.payload


class FakeStore:
    def __init__(self, data):
        self.data = deepcopy(data)

    async def async_snapshot(self):
        return deepcopy(self.data)

    async def async_mutate(self, mutator):
        candidate = deepcopy(self.data)
        mutator(candidate)
        self.data = candidate
        return deepcopy(self.data)


def sample_data():
    return {
        "freezers": [
            {"id": "freezer-a", "name": "Fagyasztó A", "drawers": [
                {"id": "drawer-a", "name": "Felső szekció"},
            ]},
            {"id": "freezer-b", "name": "Fagyasztó B", "drawers": []},
        ],
        "items": [
            {"id": "item-1", "name": "Csirke", "freezer_id": "freezer-a", "drawer_id": "drawer-a", "qty": 2},
            {"id": "item-2", "name": "Borsó", "freezer_id": "freezer-b", "drawer_id": "", "qty": 1},
        ],
        "log": [],
    }


def response_data(response):
    return json.loads(response.text)


def test_delete_section_keeps_items_and_clears_only_section_assignment():
    async def run():
        store = FakeStore(sample_data())
        view = FagyasztoDrawerView(store)

        response = await view.delete(FakeRequest(), "freezer-a", "drawer-a")

        assert response.status == 200
        assert response_data(response)["unassigned_items"] == 1
        assert len(store.data["items"]) == 2
        item = next(x for x in store.data["items"] if x["id"] == "item-1")
        assert item["freezer_id"] == "freezer-a"
        assert item["drawer_id"] == ""
        assert store.data["freezers"][0]["drawers"] == []

    asyncio.run(run())


def test_delete_nonempty_freezer_requires_destination():
    async def run():
        store = FakeStore(sample_data())
        view = FagyasztoFreezerView(store)

        response = await view.delete(FakeRequest(), "freezer-a")

        assert response.status == 409
        assert len(store.data["items"]) == 2
        assert any(x["id"] == "freezer-a" for x in store.data["freezers"])

    asyncio.run(run())


def test_delete_nonempty_freezer_moves_items_without_stock_loss():
    async def run():
        store = FakeStore(sample_data())
        view = FagyasztoFreezerView(store)

        response = await view.delete(
            FakeRequest({"target_freezer_id": "freezer-b"}),
            "freezer-a",
        )

        assert response.status == 200
        assert response_data(response)["moved_items"] == 1
        assert [x["id"] for x in store.data["freezers"]] == ["freezer-b"]
        item = next(x for x in store.data["items"] if x["id"] == "item-1")
        assert item["freezer_id"] == "freezer-b"
        assert item["drawer_id"] == ""
        assert item["qty"] == 2
        assert len(store.data["items"]) == 2

    asyncio.run(run())
