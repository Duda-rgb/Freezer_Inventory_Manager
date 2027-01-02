"""Versioned persistent storage and serialized writes."""
from __future__ import annotations
import asyncio
import math
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Callable
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from .const import LEGACY_FREEZERS, STORAGE_KEY, STORAGE_VERSION, UNITS

def utc_now() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

class InventoryStore:
    """Single-writer store backed by Home Assistant storage."""
    def __init__(self, hass: HomeAssistant) -> None:
        self._store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._lock = asyncio.Lock()
        self._data: dict[str, Any] = {"schema_version": 2, "freezers": [], "items": [], "log": [], "shopping_list": [], "updated_at": None}

    async def async_load(self) -> None:
        """Load data and preserve old stock without exposing default locations."""
        loaded = await self._store.async_load()
        if loaded is None:
            return
        if (not isinstance(loaded, dict) or not isinstance(loaded.get("items"), list)
                or not isinstance(loaded.get("log", []), list)
                or not isinstance(loaded.get("shopping_list", []), list)
                or len(loaded.get("shopping_list", [])) > 200
                or len(loaded.get("items", [])) > 10000 or len(loaded.get("log", [])) > 5000):
            raise HomeAssistantError("A Freezer Inventory Manager tárolt adatai hibásak; az eredeti fájl megőrzése érdekében a betöltés leállt.")
        for item in loaded["items"]:
            if (not isinstance(item, dict) or not isinstance(item.get("id"), str)
                    or not isinstance(item.get("name"), str) or isinstance(item.get("qty"), bool)
                    or not isinstance(item.get("qty"), (int, float)) or not math.isfinite(item["qty"])
                    or not isinstance(item.get("unit"), str) or not isinstance(item.get("category"), str)):
                raise HomeAssistantError("A Freezer Inventory Manager készletében hibás tétel található; az eredeti adatok megőrzése érdekében a betöltés leállt.")
        for row in loaded.get("shopping_list", []):
            if (not isinstance(row, dict) or not isinstance(row.get("id"), str)
                    or not isinstance(row.get("name"), str) or not row["name"].strip()
                    or len(row["name"]) > 70 or row.get("unit") not in UNITS
                    or isinstance(row.get("qty"), bool) or not isinstance(row.get("qty"), (int, float))
                    or not math.isfinite(row["qty"]) or not 0 < row["qty"] <= 1_000_000
                    or not isinstance(row.get("checked", False), bool)):
                raise HomeAssistantError("A Freezer Inventory Manager bevásárlólistája hibás; az eredeti adatok megőrzése érdekében a betöltés leállt.")
        raw_freezers = loaded.get("freezers", [])
        if not isinstance(raw_freezers, list):
            raise HomeAssistantError("A Freezer Inventory Manager fagyasztólistája hibás.")
        freezers = []
        for freezer in raw_freezers:
            if isinstance(freezer, dict) and isinstance(freezer.get("id"), str) and isinstance(freezer.get("name"), str) and freezer["name"].strip():
                legacy = freezer.get("legacy") is True or freezer["id"] in {"freezer-1", "freezer-2"} or freezer["name"].strip().casefold() in {"1. fagyasztó", "2. fagyasztó"}
                entry = {"id": freezer["id"], "name": freezer["name"][:40], "drawers": [d for d in freezer.get("drawers", []) if isinstance(d, dict) and isinstance(d.get("id"), str) and isinstance(d.get("name"), str) and d["name"].strip()][:50]}
                if legacy: entry["legacy"] = True
                freezers.append(entry)
        known_ids = {f["id"] for f in freezers}
        referenced_ids = {item.get("freezer_id") for item in loaded["items"] if isinstance(item.get("freezer_id"), str)}
        for legacy in LEGACY_FREEZERS:
            if legacy["id"] in referenced_ids - known_ids:
                freezers.append({**legacy, "legacy": True})
                known_ids.add(legacy["id"])
        for item in loaded["items"]:
            if not isinstance(item.get("freezer_id"), str):
                item["freezer_id"] = "freezer-1"
                if "freezer-1" not in known_ids:
                    freezers.append({**LEGACY_FREEZERS[0], "legacy": True})
                    known_ids.add("freezer-1")
        custom = [f for f in freezers if not f.get("legacy")]
        legacy_ids = {f["id"] for f in freezers if f.get("legacy")}
        if custom and legacy_ids:
            target_id = custom[0]["id"]
            for item in loaded["items"]:
                if item.get("freezer_id") in legacy_ids: item["freezer_id"] = target_id
            freezers = custom
        self._data = {"schema_version": 2, "freezers": freezers, "items": loaded["items"], "log": loaded.get("log", [])[-5000:], "shopping_list": loaded.get("shopping_list", [])[-200:], "updated_at": loaded.get("updated_at")}

    async def async_snapshot(self) -> dict[str, Any]:
        async with self._lock: return deepcopy(self._data)

    async def async_replace(self, data: dict[str, Any]) -> dict[str, Any]:
        async with self._lock:
            candidate = deepcopy(data)
            candidate["schema_version"] = 2
            candidate["log"] = candidate.get("log", [])[-5000:]
            candidate["shopping_list"] = candidate.get("shopping_list", [])[-200:]
            candidate["updated_at"] = utc_now()
            await self._store.async_save(candidate)
            self._data = candidate
            return deepcopy(self._data)

    async def async_mutate(self, mutator: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
        async with self._lock:
            candidate = deepcopy(self._data)
            mutator(candidate)
            candidate["schema_version"] = 2
            candidate["log"] = candidate.get("log", [])[-5000:]
            candidate["shopping_list"] = candidate.get("shopping_list", [])[-200:]
            candidate["updated_at"] = utc_now()
            await self._store.async_save(candidate)
            self._data = candidate
            return deepcopy(self._data)
