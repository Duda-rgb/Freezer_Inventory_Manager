"""Authenticated HTTP API with server-side validation."""
from __future__ import annotations

import math
import re
import uuid
from datetime import date, datetime
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView

from .const import API_BASE, CATEGORIES, DEFAULT_FREEZERS, LEGACY_FREEZERS, UNITS
from .storage import InventoryStore, utc_now

_ID_RE = re.compile(r"^[A-Za-z0-9-]{1,80}$")


class InputError(ValueError):
    """Invalid client input."""


def _date_value(value: Any, field: str, *, optional: bool = True) -> str:
    if value in (None, "") and optional:
        return ""
    if not isinstance(value, str):
        raise InputError(f"A(z) {field} dátuma érvénytelen.")
    try:
        date.fromisoformat(value)
    except ValueError as err:
        raise InputError(f"A(z) {field} dátuma érvénytelen.") from err
    return value


def _number(value: Any, field: str, *, allow_zero: bool = False) -> float:
    if isinstance(value, bool):
        raise InputError(f"A(z) {field} csak szám lehet.")
    try:
        number = float(value)
    except (TypeError, ValueError) as err:
        raise InputError(f"A(z) {field} csak szám lehet.") from err
    if not math.isfinite(number) or number < 0 or (number == 0 and not allow_zero):
        raise InputError(f"A(z) {field} értékének nullánál nagyobbnak kell lennie.")
    if number > 1_000_000_000:
        raise InputError(f"A(z) {field} túl nagy.")
    rounded = round(number, 3)
    if rounded == 0 and not allow_zero:
        raise InputError(f"A(z) {field} legalább 0,001 legyen.")
    return rounded


def _validate_item(payload: Any, *, allow_zero: bool = False, keep_id: bool = False, freezer_ids: set[str] | None = None, drawer_ids: set[str] | None = None) -> dict:
    if not isinstance(payload, dict):
        raise InputError("A termék adatai hibásak.")
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 70:
        raise InputError("A termék neve kötelező, legfeljebb 70 karakter lehet.")
    unit = payload.get("unit", "csomag")
    category = payload.get("category", "Egyéb")
    if unit not in UNITS:
        raise InputError("Ismeretlen mértékegység.")
    if category not in CATEGORIES:
        raise InputError("Ismeretlen kategória.")
    item_id = payload.get("id") if keep_id else str(uuid.uuid4())
    if not isinstance(item_id, str) or not _ID_RE.fullmatch(item_id):
        raise InputError("A termékazonosító hibás.")
    freezer_id = payload.get("freezer_id")
    if not isinstance(freezer_id, str) or (freezer_ids is not None and freezer_id not in freezer_ids):
        raise InputError("Válassz egy létező fagyasztót.")
    drawer_id = payload.get("drawer_id") or ""
    if not isinstance(drawer_id, str) or len(drawer_id) > 80:
        raise InputError("A szekció-azonosító hibás.")
    if drawer_id and drawer_ids is not None and drawer_id not in drawer_ids:
        raise InputError("A kiválasztott szekció nem ehhez a fagyasztóhoz tartozik.")
    package_text = payload.get("package_text", "")
    if not isinstance(package_text, str) or len(package_text) > 80:
        raise InputError("A kiszerelés legfeljebb 80 karakter lehet.")
    barcode = payload.get("barcode", "")
    if not isinstance(barcode, str) or (barcode and not re.fullmatch(r"[0-9]{8,14}", barcode)):
        raise InputError("A vonalkód formátuma hibás.")
    return {
        "id": item_id, "name": name.strip(), "freezer_id": freezer_id, "drawer_id": drawer_id,
        "qty": _number(payload.get("qty"), "Mennyiség", allow_zero=allow_zero),
        "unit": unit,
        "stored": _date_value(payload.get("stored", ""), "betárolás"),
        "bestBefore": _date_value(payload.get("bestBefore", ""), "minőségmegőrzés"),
        "category": category,
        "package_text": package_text.strip(),
        "barcode": barcode,
    }


def _validate_log_event(event: Any) -> dict:
    """Validate and normalize one imported inventory log event."""
    if not isinstance(event, dict):
        raise InputError("A mentés naplója hibás adatot tartalmaz.")
    action = event.get("action")
    if not isinstance(action, str) or action not in {"added", "updated", "taken", "deleted"}:
        raise InputError("A mentés naplója ismeretlen műveletet tartalmaz.")
    at = event.get("at")
    if not isinstance(at, str) or len(at) > 40:
        raise InputError("A mentés naplójában érvénytelen időpont szerepel.")
    try:
        datetime.fromisoformat(at.replace("Z", "+00:00"))
    except ValueError as err:
        raise InputError("A mentés naplójában érvénytelen időpont szerepel.") from err
    normalized = {"action": action, "at": at}
    for key in ("id", "item_id"):
        value = event.get(key)
        if value is not None:
            if not isinstance(value, str) or not _ID_RE.fullmatch(value):
                raise InputError("A mentés naplója hibás azonosítót tartalmaz.")
            normalized[key] = value
    name = event.get("name")
    if name is not None:
        if not isinstance(name, str) or len(name) > 70:
            raise InputError("A mentés naplója hibás terméknevet tartalmaz.")
        normalized["name"] = name
    unit = event.get("unit")
    if unit is not None:
        if unit not in UNITS:
            raise InputError("A mentés naplója ismeretlen mértékegységet tartalmaz.")
        normalized["unit"] = unit
    for key in ("qty", "remaining"):
        if key in event:
            normalized[key] = _number(event[key], key, allow_zero=True)
    return normalized


def _json_error(message: str, status: int = 400) -> web.Response:
    return web.json_response({"error": message}, status=status)


class BaseFagyasztoView(HomeAssistantView):
    requires_auth = True

    def __init__(self, store: InventoryStore) -> None:
        self.store = store

    async def _body(self, request: web.Request) -> dict:
        try:
            body = await request.json()
        except (ValueError, web.HTTPBadRequest) as err:
            raise InputError("Érvénytelen JSON-adat.") from err
        if not isinstance(body, dict):
            raise InputError("A kérés törzsének JSON-objektumnak kell lennie.")
        return body


class FagyasztoCollectionView(BaseFagyasztoView):
    url = f"{API_BASE}/items"
    name = "api:fagyaszto:items"

    async def get(self, request: web.Request) -> web.Response:
        return web.json_response(await self.store.async_snapshot())

    async def post(self, request: web.Request) -> web.Response:
        try:
            payload = await self._body(request)
            snapshot = await self.store.async_snapshot()
            item = _validate_item(payload, freezer_ids={f["id"] for f in snapshot.get("freezers", DEFAULT_FREEZERS)}, drawer_ids={d["id"] for f in snapshot.get("freezers", []) if f["id"] == payload.get("freezer_id") for d in f.get("drawers", [])})
        except InputError as err:
            return _json_error(str(err))
        def mutate(data: dict) -> None:
            if any(existing["id"] == item["id"] for existing in data["items"]):
                raise InputError("Azonosítóütközés történt. Próbáld újra.")
            data["items"].append(item)
            data["log"].append({"id": str(uuid.uuid4()), "action": "added", "item_id": item["id"], "name": item["name"], "qty": item["qty"], "unit": item["unit"], "at": utc_now()})
        try:
            result = await self.store.async_mutate(mutate)
        except InputError as err:
            return _json_error(str(err), 409)
        return web.json_response(result, status=201)


class FagyasztoItemView(BaseFagyasztoView):
    url = f"{API_BASE}/items/{{item_id}}"
    name = "api:fagyaszto:item"

    async def patch(self, request: web.Request, item_id: str) -> web.Response:
        try:
            payload = await self._body(request)
            snapshot = await self.store.async_snapshot()
            item = _validate_item(
                {**payload, "id": item_id}, keep_id=True,
                freezer_ids={f["id"] for f in snapshot.get("freezers", DEFAULT_FREEZERS)},
                drawer_ids={d["id"] for f in snapshot.get("freezers", []) if f["id"] == payload.get("freezer_id") for d in f.get("drawers", [])},
            )
        except InputError as err:
            return _json_error(str(err))
        def mutate(data: dict) -> None:
            for index, existing in enumerate(data["items"]):
                if existing["id"] == item_id:
                    data["items"][index] = item
                    data["log"].append({"id": str(uuid.uuid4()), "action": "updated", "item_id": item_id, "name": item["name"], "qty": item["qty"], "unit": item["unit"], "at": utc_now()})
                    return
            raise KeyError(item_id)
        try:
            result = await self.store.async_mutate(mutate)
        except KeyError:
            return _json_error("A termék nem található.", 404)
        return web.json_response(result)

    async def delete(self, request: web.Request, item_id: str) -> web.Response:
        def mutate(data: dict) -> None:
            for index, item in enumerate(data["items"]):
                if item["id"] == item_id:
                    data["log"].append({"id": str(uuid.uuid4()), "action": "deleted", "item_id": item_id, "name": item["name"], "qty": item["qty"], "unit": item["unit"], "at": utc_now()})
                    del data["items"][index]
                    return
            raise KeyError(item_id)
        try:
            result = await self.store.async_mutate(mutate)
        except KeyError:
            return _json_error("A termék nem található.", 404)
        return web.json_response(result)


class FagyasztoTakeView(BaseFagyasztoView):
    url = f"{API_BASE}/items/{{item_id}}/take"
    name = "api:fagyaszto:take"

    async def post(self, request: web.Request, item_id: str) -> web.Response:
        try:
            payload = await self._body(request)
            quantity = _number(payload.get("qty"), "Kivétel")
        except InputError as err:
            return _json_error(str(err))
        def mutate(data: dict) -> None:
            for item in data["items"]:
                if item["id"] == item_id:
                    if quantity > item["qty"]:
                        raise InputError("A megadott mennyiség nincs készleten.")
                    item["qty"] = round(item["qty"] - quantity, 3)
                    data["log"].append({"id": str(uuid.uuid4()), "action": "taken", "item_id": item_id, "name": item["name"], "qty": quantity, "unit": item["unit"], "remaining": item["qty"], "at": utc_now()})
                    return
            raise KeyError(item_id)
        try:
            result = await self.store.async_mutate(mutate)
        except InputError as err:
            return _json_error(str(err))
        except KeyError:
            return _json_error("A termék nem található.", 404)
        return web.json_response(result)



class FagyasztoFreezersView(BaseFagyasztoView):
    """List and create freezer locations."""

    url = f"{API_BASE}/freezers"
    name = "api:fagyaszto:freezers"

    async def get(self, request: web.Request) -> web.Response:
        snapshot = await self.store.async_snapshot()
        return web.json_response({"freezers": snapshot.get("freezers", DEFAULT_FREEZERS)})

    async def post(self, request: web.Request) -> web.Response:
        try:
            payload = await self._body(request)
            name = payload.get("name")
            if not isinstance(name, str) or not name.strip() or len(name.strip()) > 40:
                raise InputError("A fagyasztó neve kötelező, legfeljebb 40 karakter lehet.")
            name = name.strip()
        except InputError as err:
            return _json_error(str(err))
        freezer = {"id": "freezer-" + str(uuid.uuid4()), "name": name}

        def mutate(data: dict) -> None:
            data.setdefault("freezers", [])
            if not any(not f.get("legacy") for f in data["freezers"]):
                legacy_ids = {f["id"] for f in data["freezers"] if f.get("legacy") or f["id"] in {"freezer-1", "freezer-2"}}
                for item in data["items"]:
                    if item.get("freezer_id") in legacy_ids:
                        item["freezer_id"] = freezer["id"]
                data["freezers"] = [f for f in data["freezers"] if f["id"] not in legacy_ids]
            if len(data["freezers"]) >= 20:
                raise InputError("Legfeljebb 20 fagyasztó vehető fel.")
            if any(f["name"].casefold() == name.casefold() for f in data["freezers"]):
                raise InputError("Már létezik ilyen nevű fagyasztó.")
            data["freezers"].append(freezer)

        try:
            result = await self.store.async_mutate(mutate)
        except InputError as err:
            return _json_error(str(err), 409)
        return web.json_response({"freezer": freezer, "freezers": result["freezers"]}, status=201)


class FagyasztoDrawersView(BaseFagyasztoView):
    """List and create sections belonging to one freezer."""

    url = f"{API_BASE}/freezers/{{freezer_id}}/drawers"
    name = "api:fagyaszto:drawers"

    async def get(self, request: web.Request, freezer_id: str) -> web.Response:
        snapshot = await self.store.async_snapshot()
        freezer = next((f for f in snapshot.get("freezers", []) if f["id"] == freezer_id), None)
        if freezer is None:
            return _json_error("A fagyasztó nem található.", 404)
        return web.json_response({"drawers": freezer.get("drawers", [])})

    async def post(self, request: web.Request, freezer_id: str) -> web.Response:
        try:
            payload = await self._body(request)
            name = payload.get("name")
            if not isinstance(name, str) or not name.strip() or len(name.strip()) > 40:
                raise InputError("A szekció neve kötelező, legfeljebb 40 karakter lehet.")
            name = name.strip()
        except InputError as err:
            return _json_error(str(err))
        drawer = {"id": "drawer-" + str(uuid.uuid4()), "name": name}

        def mutate(data: dict) -> None:
            freezer = next((f for f in data.get("freezers", []) if f["id"] == freezer_id), None)
            if freezer is None:
                raise KeyError("freezer")
            freezer.setdefault("drawers", [])
            if len(freezer["drawers"]) >= 50:
                raise InputError("Egy fagyasztóhoz legfeljebb 50 szekció vehető fel.")
            if any(d["name"].casefold() == name.casefold() for d in freezer["drawers"]):
                raise InputError("Ebben a fagyasztóban már létezik ilyen nevű szekció.")
            freezer["drawers"].append(drawer)

        try:
            result = await self.store.async_mutate(mutate)
        except InputError as err:
            return _json_error(str(err), 409)
        except KeyError:
            return _json_error("A fagyasztó nem található.", 404)
        updated = next(f for f in result["freezers"] if f["id"] == freezer_id)
        return web.json_response({"drawer": drawer, "drawers": updated["drawers"]}, status=201)


class FagyasztoDrawerView(BaseFagyasztoView):
    """Rename or delete a section without deleting inventory items."""

    url = f"{API_BASE}/freezers/{{freezer_id}}/drawers/{{drawer_id}}"
    name = "api:fagyaszto:drawer"

    async def patch(self, request: web.Request, freezer_id: str, drawer_id: str) -> web.Response:
        try:
            payload = await self._body(request)
            name = payload.get("name")
            if not isinstance(name, str) or not name.strip() or len(name.strip()) > 40:
                raise InputError("A szekció neve kötelező, legfeljebb 40 karakter lehet.")
            name = name.strip()
        except InputError as err:
            return _json_error(str(err))

        def mutate(data: dict) -> None:
            freezer = next((f for f in data.get("freezers", []) if f["id"] == freezer_id), None)
            if freezer is None:
                raise KeyError("freezer")
            drawers = freezer.setdefault("drawers", [])
            if any(d["id"] != drawer_id and d["name"].casefold() == name.casefold() for d in drawers):
                raise InputError("Ebben a fagyasztóban már létezik ilyen nevű szekció.")
            drawer = next((d for d in drawers if d["id"] == drawer_id), None)
            if drawer is None:
                raise KeyError("drawer")
            drawer["name"] = name

        try:
            result = await self.store.async_mutate(mutate)
        except InputError as err:
            return _json_error(str(err), 409)
        except KeyError as err:
            return _json_error("A fagyasztó nem található." if err.args[0] == "freezer" else "A szekció nem található.", 404)
        freezer = next(f for f in result["freezers"] if f["id"] == freezer_id)
        return web.json_response({"drawers": freezer.get("drawers", [])})

    async def delete(self, request: web.Request, freezer_id: str, drawer_id: str) -> web.Response:
        moved_count = 0

        def mutate(data: dict) -> None:
            nonlocal moved_count
            freezer = next((f for f in data.get("freezers", []) if f["id"] == freezer_id), None)
            if freezer is None:
                raise KeyError("freezer")
            drawers = freezer.setdefault("drawers", [])
            if not any(d["id"] == drawer_id for d in drawers):
                raise KeyError("drawer")
            for item in data["items"]:
                if item.get("freezer_id") == freezer_id and item.get("drawer_id") == drawer_id:
                    item["drawer_id"] = ""
                    moved_count += 1
            freezer["drawers"] = [d for d in drawers if d["id"] != drawer_id]

        try:
            result = await self.store.async_mutate(mutate)
        except KeyError as err:
            return _json_error("A fagyasztó nem található." if err.args[0] == "freezer" else "A szekció nem található.", 404)
        freezer = next(f for f in result["freezers"] if f["id"] == freezer_id)
        return web.json_response({"drawers": freezer.get("drawers", []), "unassigned_items": moved_count})


class FagyasztoFreezerView(BaseFagyasztoView):
    """Rename or safely delete a freezer location."""

    url = f"{API_BASE}/freezers/{{freezer_id}}"
    name = "api:fagyaszto:freezer"

    async def patch(self, request: web.Request, freezer_id: str) -> web.Response:
        try:
            payload = await self._body(request)
            name = payload.get("name")
            if not isinstance(name, str) or not name.strip() or len(name.strip()) > 40:
                raise InputError("A fagyasztó neve kötelező, legfeljebb 40 karakter lehet.")
            name = name.strip()
        except InputError as err:
            return _json_error(str(err))

        def mutate(data: dict) -> None:
            if any(f["id"] != freezer_id and f["name"].casefold() == name.casefold() for f in data["freezers"]):
                raise InputError("Már létezik ilyen nevű fagyasztó.")
            for freezer in data["freezers"]:
                if freezer["id"] == freezer_id:
                    freezer["name"] = name
                    return
            raise KeyError(freezer_id)

        try:
            result = await self.store.async_mutate(mutate)
        except InputError as err:
            return _json_error(str(err), 409)
        except KeyError:
            return _json_error("A fagyasztó nem található.", 404)
        return web.json_response({"freezers": result["freezers"]})

    async def delete(self, request: web.Request, freezer_id: str) -> web.Response:
        try:
            payload = await self._body(request)
            target_freezer_id = payload.get("target_freezer_id", "")
            if not isinstance(target_freezer_id, str):
                raise InputError("A célfagyasztó azonosítója hibás.")
        except InputError as err:
            return _json_error(str(err))

        moved_count = 0

        def mutate(data: dict) -> None:
            nonlocal moved_count
            freezers = data.get("freezers", [])
            if len(freezers) <= 1:
                raise InputError("Legalább egy fagyasztónak maradnia kell.")
            source = next((f for f in freezers if f["id"] == freezer_id), None)
            if source is None:
                raise KeyError(freezer_id)
            target = None
            if target_freezer_id:
                target = next((f for f in freezers if f["id"] == target_freezer_id and f["id"] != freezer_id and not f.get("legacy")), None)
                if target is None:
                    raise InputError("Válassz egy másik, létező fagyasztót a termékek áthelyezéséhez.")
            assigned = [item for item in data["items"] if item.get("freezer_id") == freezer_id]
            if assigned and target is None:
                raise InputError("A fagyasztóban még termékek vannak. A törléshez válassz célfagyasztót.")
            if assigned:
                for item in assigned:
                    item["freezer_id"] = target["id"]
                    item["drawer_id"] = ""
                    moved_count += 1
            data["freezers"] = [f for f in freezers if f["id"] != freezer_id]

        try:
            result = await self.store.async_mutate(mutate)
        except InputError as err:
            return _json_error(str(err), 409)
        except KeyError:
            return _json_error("A fagyasztó nem található.", 404)
        return web.json_response({"freezers": result["freezers"], "moved_items": moved_count})


class FagyasztoImportView(BaseFagyasztoView):
    url = f"{API_BASE}/import"
    name = "api:fagyaszto:import"

    async def post(self, request: web.Request) -> web.Response:
        try:
            payload = await self._body(request)
            raw_items = payload.get("items")
            raw_log = payload.get("log", [])
            if not isinstance(raw_items, list) or len(raw_items) > 10000:
                raise InputError("A mentés terméklistája hibás vagy túl nagy.")
            if not isinstance(raw_log, list) or len(raw_log) > 5000:
                raise InputError("A napló hibás vagy túl nagy (legfeljebb 5000 esemény lehet).")
            raw_freezers = payload.get("freezers", DEFAULT_FREEZERS)
            if not isinstance(raw_freezers, list):
                raise InputError("A mentés fagyasztólistája hibás.")
            # Older standalone-app backups may have no freezer metadata.
            if not raw_freezers and any(not isinstance(item, dict) or not isinstance(item.get("freezer_id"), str) for item in raw_items):
                raw_freezers = [{**LEGACY_FREEZERS[0], "legacy": True}]
                raw_items = [({**item, "freezer_id": "freezer-1"} if isinstance(item, dict) and not isinstance(item.get("freezer_id"), str) else item) for item in raw_items]
            freezers = []
            for freezer in raw_freezers:
                if not isinstance(freezer, dict) or not isinstance(freezer.get("id"), str) or not isinstance(freezer.get("name"), str) or not freezer["name"].strip():
                    raise InputError("A mentés fagyasztólistája hibás.")
                is_legacy = freezer.get("legacy") is True or freezer["id"] in {"freezer-1", "freezer-2"} or freezer["name"].strip().casefold() in {"1. fagyasztó", "2. fagyasztó"}
                freezers.append({"id": freezer["id"], "name": freezer["name"][:40], "drawers": freezer.get("drawers", []) if isinstance(freezer.get("drawers", []), list) else [], **({"legacy": True} if is_legacy else {})})
            freezer_ids = {f["id"] for f in freezers}
            items = [_validate_item(item, allow_zero=True, keep_id=True, freezer_ids=freezer_ids, drawer_ids={d["id"] for freezer in freezers if freezer["id"] == item.get("freezer_id") for d in freezer.get("drawers", [])}) for item in raw_items]
            ids = [item["id"] for item in items]
            if len(ids) != len(set(ids)):
                raise InputError("A mentésben ismétlődő termékazonosító található.")
            log = [_validate_log_event(event) for event in raw_log]
            raw_shopping = payload.get("shopping_list", [])
            if not isinstance(raw_shopping, list) or len(raw_shopping) > 200:
                raise InputError("A bevásárlólista hibás vagy túl nagy.")
            shopping_list = []
            for row in raw_shopping:
                if (not isinstance(row, dict) or not isinstance(row.get("id"), str)
                        or not isinstance(row.get("name"), str) or not row["name"].strip()
                        or len(row["name"]) > 70 or row.get("unit") not in UNITS
                        or isinstance(row.get("qty"), bool) or not isinstance(row.get("qty"), (int, float))
                        or not math.isfinite(row["qty"]) or not 0 < row["qty"] <= 1_000_000
                        or not isinstance(row.get("checked", False), bool)):
                    raise InputError("A bevásárlólista egyik tétele érvénytelen.")
                shopping_list.append({
                    "id": row["id"], "name": row["name"].strip(),
                    "qty": round(float(row["qty"]), 3), "unit": row["unit"],
                    "checked": row.get("checked", False), "created_at": row.get("created_at", utc_now()),
                })
            custom_freezers = [freezer for freezer in freezers if not freezer.get("legacy")]
            legacy_ids = {freezer["id"] for freezer in freezers if freezer.get("legacy")}
            if custom_freezers and legacy_ids:
                target_id = custom_freezers[0]["id"]
                for item in items:
                    if item.get("freezer_id") in legacy_ids:
                        item["freezer_id"] = target_id
                freezers = custom_freezers
        except InputError as err:
            return _json_error(str(err))
        data = {"schema_version": 2, "freezers": freezers, "items": items, "log": log, "shopping_list": shopping_list}
        return web.json_response(await self.store.async_replace(data))
