"""Authenticated, shared shopping-list API."""
from __future__ import annotations

import math
import uuid
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView

from .const import API_BASE, UNITS
from .storage import InventoryStore, utc_now


class ShoppingListView(HomeAssistantView):
    """Read and add shared shopping-list entries."""

    url = f"{API_BASE}/shopping-list"
    name = "api:fagyaszto:shopping-list"
    requires_auth = True

    def __init__(self, store: InventoryStore) -> None:
        self.store = store

    async def get(self, request: web.Request) -> web.Response:
        snapshot = await self.store.async_snapshot()
        return web.json_response({"shopping_list": snapshot.get("shopping_list", [])})

    async def post(self, request: web.Request) -> web.Response:
        try:
            payload = await request.json()
        except (ValueError, web.HTTPBadRequest):
            return web.json_response({"error": "Érvénytelen JSON-adat."}, status=400)
        name = payload.get("name") if isinstance(payload, dict) else None
        qty = payload.get("qty") if isinstance(payload, dict) else None
        unit = payload.get("unit") if isinstance(payload, dict) else None
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 70:
            return web.json_response({"error": "A bevásárlólista tételneve kötelező (legfeljebb 70 karakter)."}, status=400)
        if unit not in UNITS or isinstance(qty, bool) or not isinstance(qty, (int, float)) or not math.isfinite(qty) or not 0 < qty <= 1_000_000:
            return web.json_response({"error": "A mennyiség vagy a mértékegység érvénytelen."}, status=400)
        item = {"id": str(uuid.uuid4()), "name": name.strip(), "qty": round(float(qty), 3), "unit": unit, "checked": False, "created_at": utc_now()}

        def mutate(data: dict[str, Any]) -> None:
            rows = data.setdefault("shopping_list", [])
            key = (item["name"].casefold(), item["unit"])
            for row in rows:
                if isinstance(row, dict) and (str(row.get("name", "")).casefold(), row.get("unit")) == key and not row.get("checked"):
                    row["qty"] = round(max(float(row.get("qty", 0)), item["qty"]), 3)
                    return
            if len(rows) >= 200:
                raise ValueError("A bevásárlólista legfeljebb 200 tételt tartalmazhat.")
            rows.append(item)

        try:
            snapshot = await self.store.async_mutate(mutate)
        except ValueError as err:
            return web.json_response({"error": str(err)}, status=409)
        return web.json_response({"shopping_list": snapshot.get("shopping_list", [])}, status=201)


class ShoppingListItemView(HomeAssistantView):
    """Mark a shopping-list entry as purchased or remove it."""

    url = f"{API_BASE}/shopping-list/{{item_id}}"
    name = "api:fagyaszto:shopping-list-item"
    requires_auth = True

    def __init__(self, store: InventoryStore) -> None:
        self.store = store

    async def patch(self, request: web.Request, item_id: str) -> web.Response:
        try:
            payload = await request.json()
        except (ValueError, web.HTTPBadRequest):
            return web.json_response({"error": "Érvénytelen JSON-adat."}, status=400)
        checked = payload.get("checked") if isinstance(payload, dict) else None
        if not isinstance(checked, bool):
            return web.json_response({"error": "A beszerzési állapot érvénytelen."}, status=400)

        def mutate(data: dict[str, Any]) -> None:
            for row in data.setdefault("shopping_list", []):
                if row.get("id") == item_id:
                    row["checked"] = checked
                    return
            raise KeyError(item_id)

        try:
            snapshot = await self.store.async_mutate(mutate)
        except KeyError:
            return web.json_response({"error": "A bevásárlólista tétele nem található."}, status=404)
        return web.json_response({"shopping_list": snapshot.get("shopping_list", [])})

    async def delete(self, request: web.Request, item_id: str) -> web.Response:
        def mutate(data: dict[str, Any]) -> None:
            rows = data.setdefault("shopping_list", [])
            for index, row in enumerate(rows):
                if row.get("id") == item_id:
                    del rows[index]
                    return
            raise KeyError(item_id)

        try:
            snapshot = await self.store.async_mutate(mutate)
        except KeyError:
            return web.json_response({"error": "A bevásárlólista tétele nem található."}, status=404)
        return web.json_response({"shopping_list": snapshot.get("shopping_list", [])})
