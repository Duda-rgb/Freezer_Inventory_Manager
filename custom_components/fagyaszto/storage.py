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

from .const import DEFAULT_FREEZERS, STORAGE_KEY, STORAGE_VERSION


def utc_now() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class InventoryStore:
    """Single-writer store backed by Home Assistant's .storage mechanism."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._lock = asyncio.Lock()
        self._data: dict[str, Any] = {
            "schema_version": 2, "freezers": deepcopy(DEFAULT_FREEZERS), "items": [], "log": [], "updated_at": None
        }

    async def async_load(self) -> None:
        """Load stored data without silently replacing malformed data."""
        loaded = await self._store.async_load()
        if loaded is None:
            return
        if (
            not isinstance(loaded, dict)
            or not isinstance(loaded.get("items"), list)
            or not isinstance(loaded.get("log", []), list)
            or len(loaded.get("items", [])) > 10000
            or len(loaded.get("log", [])) > 5000
        ):
            raise HomeAssistantError(
                "A Freezer Inventory Manager tárolt adatai hibásak; "
                "az eredeti fájl megőrzése érdekében a betöltés leállt."
            )
        for item in loaded["items"]:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("id"), str)
                or not isinstance(item.get("name"), str)
                or isinstance(item.get("qty"), bool)
                or not isinstance(item.get("qty"), (int, float))
                or not math.isfinite(item["qty"])
                or not isinstance(item.get("unit"), str)
                or not isinstance(item.get("category"), str)
            ):
                raise HomeAssistantError(
                    "A Freezer Inventory Manager készletében hibás tétel található; "
                    "az eredeti adatok megőrzése érdekében a betöltés leállt."
                )
        # Backward-compatible migration: legacy products move to freezer 1.
        freezers = loaded.get("freezers")
        if not isinstance(freezers, list) or not freezers:
            freezers = deepcopy(DEFAULT_FREEZERS)
        freezers = [
            {"id": f["id"], "name": f["name"][:40]}
            for f in freezers
            if isinstance(f, dict) and isinstance(f.get("id"), str)
            and isinstance(f.get("name"), str) and f["name"].strip()
        ] or deepcopy(DEFAULT_FREEZERS)
        valid_ids = {f["id"] for f in freezers}
        for item in loaded["items"]:
            if item.get("freezer_id") not in valid_ids:
                item["freezer_id"] = freezers[0]["id"]
        self._data = {
            "schema_version": 2, "freezers": freezers,
            "items": loaded["items"],
            "log": loaded.get("log", [])[-5000:],
            "updated_at": loaded.get("updated_at"),
        }

    async def async_snapshot(self) -> dict[str, Any]:
        """Return an isolated copy of the current inventory."""
        async with self._lock:
            return deepcopy(self._data)

    async def async_replace(self, data: dict[str, Any]) -> dict[str, Any]:
        """Atomically replace the inventory after a successful disk write."""
        async with self._lock:
            candidate = deepcopy(data)
            candidate["schema_version"] = 2
            candidate["log"] = candidate.get("log", [])[-5000:]
            candidate["updated_at"] = utc_now()
            await self._store.async_save(candidate)
            self._data = candidate
            return deepcopy(self._data)

    async def async_mutate(
        self, mutator: Callable[[dict[str, Any]], None]
    ) -> dict[str, Any]:
        """Serialize a mutation and persist it before publishing the result."""
        async with self._lock:
            candidate = deepcopy(self._data)
            mutator(candidate)
            candidate["schema_version"] = 2
            candidate["log"] = candidate.get("log", [])[-5000:]
            candidate["updated_at"] = utc_now()
            await self._store.async_save(candidate)
            self._data = candidate
            return deepcopy(self._data)
