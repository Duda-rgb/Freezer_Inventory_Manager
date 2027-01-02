"""On-demand Gemini recipe generation with strict inventory validation."""
from __future__ import annotations

import asyncio
import json
import math
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from aiohttp import ClientError, ClientTimeout, ContentTypeError, web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import API_BASE, DOMAIN, UNITS
from .storage import InventoryStore

GEMINI_MODEL = "gemini-3.8-flash"
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)
_MAX_RECIPES = 5
_MAX_OUTPUT_TOKENS = 8192
# "liter" is the only volume unit supported by the inventory application.
# Recipe amounts in ml are therefore not silently converted or accepted.


def _normalize_name(value: str) -> str:
    """Normalize case and whitespace without treating different foods as synonyms."""
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _base_quantity(quantity: float, unit: str) -> tuple[str, float] | None:
    if unit == "g":
        return "mass", quantity
    if unit == "kg":
        return "mass", quantity * 1000.0
    if unit == "liter":
        return "volume", quantity * 1000.0
    if unit in {"db", "csomag", "adag"}:
        return unit, quantity
    return None


def _display_quantity(base_value: float, unit: str) -> float:
    if unit == "kg":
        return base_value / 1000.0
    if unit == "liter":
        return base_value / 1000.0
    return base_value


def _recipe_schema() -> dict[str, Any]:
    ingredient = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "qty": {"type": "number"},
            "unit": {"type": "string", "enum": list(UNITS)},
        },
        "required": ["name", "qty", "unit"],
    }
    recipe = {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "description": {"type": "string"},
            "prep_minutes": {"type": "integer"},
            "servings": {"type": "integer"},
            "difficulty": {
                "type": "string",
                "enum": ["Könnyű", "Közepes", "Haladó"],
            },
            "nutrition": {
                "type": "object",
                "properties": {
                    "kcal_per_serving": {"type": "number"},
                    "kcal_total": {"type": "number"},
                    "protein_g_per_serving": {"type": "number"},
                    "carbs_g_per_serving": {"type": "number"},
                    "fat_g_per_serving": {"type": "number"},
                    "fiber_g_per_serving": {"type": "number"},
                },
                "required": [
                    "kcal_per_serving", "kcal_total", "protein_g_per_serving",
                    "carbs_g_per_serving", "fat_g_per_serving", "fiber_g_per_serving",
                ],
            },
            "ingredients": {
                "type": "array",
                "items": ingredient,
            },
            "steps": {
                "type": "array",
                "items": {"type": "string"},
            },
        },
        "required": [
            "title", "description", "prep_minutes", "servings",
            "difficulty", "nutrition", "ingredients", "steps",
        ],
    }
    return {
        "type": "object",
        "properties": {
            "recipes": {
                "type": "array",
                "items": recipe,
            }
        },
        "required": ["recipes"],
    }


def _inventory_prompt(snapshot: dict[str, Any]) -> str:
    freezer_names = {
        freezer["id"]: freezer["name"]
        for freezer in snapshot.get("freezers", [])
        if isinstance(freezer, dict)
        and isinstance(freezer.get("id"), str)
        and isinstance(freezer.get("name"), str)
    }
    stock = []
    for item in snapshot.get("items", []):
        if not isinstance(item, dict):
            continue
        try:
            qty = float(item.get("qty", 0))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(qty) or qty <= 0:
            continue
        stock.append({
            "name": item.get("name", ""),
            "quantity": qty,
            "unit": item.get("unit", ""),
            "category": item.get("category", "Egyéb"),
            "freezer": freezer_names.get(item.get("freezer_id"), "Ismeretlen fagyasztó"),
        })

    return (
        "A megadott fagyasztókészlet alapján tervezz recepteket. Minden szükséges "
        "hozzávalót pontosan nevezz meg. Ne feltételezz otthon meglévő sót, olajat, "
        "vizet, fűszert, lisztet vagy más kamra-alapanyagot. Ne használj szinonimát, "
        "és nevezd meg az összes szükséges összetevőt. "
        "Az ingredient name mezőbe a készletben szereplő pontos terméknevet írd. "
        "Az ingredient unit csak a megadott mértékegységek egyike lehet: "
        + ", ".join(UNITS)
        + ". A gramm és kilogramm, illetve azonos mértékegységű tételek "
        "összeadhatók; más mértékegységek között ne végezz átváltást. "
        "Legfeljebb 5 változatos, valóban elkészíthető magyar receptet adj. "
        "Minden recept legyen részletes: rövid leírás, elkészítési idő, adag, "
        "nehézség, az összes hozzávaló pontos mennyisége és legalább 3 világos "
        "elkészítési lépés. Minden recepthez adj becsült tápértéket is: kcal/adag, "
        "kcal/teljes recept, fehérje g/adag, szénhidrát g/adag, zsír g/adag és "
        "rost g/adag. A becslés a hozzávalók és mennyiségek alapján készüljön, "
        "ne állítsd laboratóriumi pontosságúnak. A teljes recept kcal-értéke "
        "legyen összhangban az adagok számával és a kcal/adag értékkel. "
        "Legfeljebb KÉT különböző hozzávaló hiányozhat vagy lehet hiányos egy "
        "receptben. Ezeket is tüntesd fel a hozzávalók között a teljes szükséges "
        "mennyiséggel; a szerver ellenőrzi és kiszámítja a hiányzó részt. Három "
        "vagy több hiányzó összetevő esetén ne adj receptet. A hiányzó tételeket "
        "ne rejtsd el és ne helyettesítsd más alapanyaggal. Ha nincs megfelelő "
        "recept, üres recipes tömböt adj.\n\n"
        "A készlet JSON formátumban:\n"
        + json.dumps(stock, ensure_ascii=False)
    )


def _validate_recipe(
    recipe: Any,
    snapshot: dict[str, Any],
    freezer_names: dict[str, str],
) -> dict[str, Any] | None:
    """Validate recipe data and allow at most two missing ingredients."""
    if not isinstance(recipe, dict):
        return None
    title, description = recipe.get("title"), recipe.get("description")
    difficulty, prep_minutes = recipe.get("difficulty"), recipe.get("prep_minutes")
    servings, ingredients, steps = recipe.get("servings"), recipe.get("ingredients"), recipe.get("steps")
    nutrition = recipe.get("nutrition")
    nutrition_limits = {
        "kcal_per_serving": 20000, "kcal_total": 100000,
        "protein_g_per_serving": 2000, "carbs_g_per_serving": 2000,
        "fat_g_per_serving": 2000, "fiber_g_per_serving": 2000,
    }
    if (
        not isinstance(nutrition, dict)
        or any(isinstance(nutrition.get(field), bool)
            or not isinstance(nutrition.get(field), (int, float))
            or not math.isfinite(nutrition[field])
            or not 0 <= nutrition[field] <= limit
            for field, limit in nutrition_limits.items())
        or not isinstance(title, str) or not title.strip() or len(title) > 120
        or not isinstance(description, str) or not description.strip() or len(description) > 500
        or difficulty not in {"Könnyű", "Közepes", "Haladó"}
        or isinstance(prep_minutes, bool) or not isinstance(prep_minutes, int) or not 1 <= prep_minutes <= 600
        or isinstance(servings, bool) or not isinstance(servings, int) or not 1 <= servings <= 20
        or not isinstance(ingredients, list) or not 1 <= len(ingredients) <= 40
        or not isinstance(steps, list) or not 3 <= len(steps) <= 20
        or any(not isinstance(step, str) or not step.strip() or len(step) > 1000 for step in steps)
    ):
        return None

    inventory: dict[str, list[dict[str, Any]]] = {}
    for item in snapshot.get("items", []):
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        try:
            quantity = float(item.get("qty", 0))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(quantity) or quantity <= 0:
            continue
        unit = item.get("unit")
        base = _base_quantity(quantity, unit) if isinstance(unit, str) else None
        if base is None:
            continue
        inventory.setdefault(_normalize_name(item["name"]), []).append({
            "name": item["name"], "unit": unit, "base_type": base[0],
            "base_qty": base[1], "original_qty": quantity,
            "freezer": freezer_names.get(item.get("freezer_id"), "Ismeretlen fagyasztó"),
        })

    verified_ingredients = []
    missing_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    consumed: dict[tuple[str, str], float] = {}
    for ingredient in ingredients:
        if not isinstance(ingredient, dict):
            return None
        name, unit, qty = ingredient.get("name"), ingredient.get("unit"), ingredient.get("qty")
        if (
            not isinstance(name, str) or not name.strip() or len(name) > 70
            or unit not in UNITS
            or isinstance(qty, bool) or not isinstance(qty, (int, float))
            or not math.isfinite(qty) or qty <= 0 or qty > 1_000_000
        ):
            return None
        requested_base = _base_quantity(float(qty), unit)
        if requested_base is None:
            return None

        key = (_normalize_name(name), requested_base[0])
        matches = inventory.get(key[0], [])
        compatible = [row for row in matches if row["base_type"] == requested_base[0]]
        available_base = sum(row["base_qty"] for row in compatible)
        remaining_base = max(0.0, available_base - consumed.get(key, 0.0))
        missing_base = max(0.0, requested_base[1] - remaining_base)
        consumed[key] = consumed.get(key, 0.0) + min(requested_base[1], remaining_base)

        missing_qty = round(_display_quantity(missing_base, unit), 3)
        if missing_qty > 0:
            missing_key = (_normalize_name(name), unit)
            existing = missing_by_key.get(missing_key)
            if existing:
                existing["qty"] = round(existing["qty"] + missing_qty, 3)
            else:
                missing_by_key[missing_key] = {"name": name.strip(), "qty": missing_qty, "unit": unit}

        verified_ingredients.append({
            "name": name.strip(), "qty": round(float(qty), 3), "unit": unit,
            "available_qty": round(_display_quantity(available_base, unit), 3),
            "missing_qty": missing_qty,
            "sources": [
                {"freezer": row["freezer"], "qty": row["original_qty"], "unit": row["unit"]}
                for row in compatible
            ],
        })

    missing = list(missing_by_key.values())
    if len(missing) > 2:
        return None
    return {
        "title": title.strip(), "description": description.strip(),
        "prep_minutes": prep_minutes, "servings": servings, "difficulty": difficulty,
        "nutrition": {field: round(float(nutrition[field]), 1) for field in nutrition_limits},
        "ingredients": verified_ingredients, "missing_ingredients": missing,
        "steps": [step.strip() for step in steps],
    }


class FagyasztoRecipesView(HomeAssistantView):
    """Generate recipes only after an authenticated, explicit user request."""

    url = f"{API_BASE}/recipes"
    name = "api:fagyaszto:recipes"
    requires_auth = True

    def __init__(self, hass: HomeAssistant, store: InventoryStore) -> None:
        self.hass = hass
        self.store = store

    async def post(self, request):
        entries = self.hass.config_entries.async_entries(DOMAIN)
        api_key = next(
            (
                entry.options.get("gemini_api_key", "").strip()
                for entry in entries
                if entry.options.get("gemini_api_key", "").strip()
            ),
            "",
        )
        if not api_key:
            return web.json_response(
                {"error": "A Gemini API-kulcs még nincs beállítva. Nyisd meg a Freezer Inventory Manager integráció beállításait."},
                status=409,
            )

        snapshot = await self.store.async_snapshot()
        active_items = [
            item for item in snapshot.get("items", [])
            if isinstance(item, dict)
            and isinstance(item.get("qty"), (int, float))
            and not isinstance(item.get("qty"), bool)
            and math.isfinite(item["qty"])
            and item["qty"] > 0
        ]
        if not active_items:
            return web.json_response(
                {"error": "A fagyasztókészlet üres. Először vegyél fel aktív készlettételeket."},
                status=409,
            )

        prompt = _inventory_prompt(snapshot)
        payload = {
            "systemInstruction": {
                "parts": [{
                    "text": (
                        "Te egy precíz, magyar nyelvű szakács és recepttervező vagy. "
                        "A felhasználó készletalapú, rugalmas receptmódot választott. "
                        "Legfeljebb két hiányzó összetevő engedélyezett, ezeket pontosan "
                        "sorold fel, és ne feltételezz kamra-alapanyagokat."
                    )
                }]
            },
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": _MAX_OUTPUT_TOKENS,
                "responseMimeType": "application/json",
                "responseJsonSchema": _recipe_schema(),
            },
        }

        session = async_get_clientsession(self.hass)
        result = None
        transient_statuses = {429, 500, 502, 503, 504}
        for attempt in range(3):
            try:
                async with session.post(
                    GEMINI_URL,
                    headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                    json=payload,
                    timeout=ClientTimeout(total=90),
                ) as response:
                    try:
                        result = await response.json(content_type=None)
                    except (ValueError, ContentTypeError):
                        result = {}
                    if response.status >= 400:
                        provider_error = result.get("error", {}) if isinstance(result, dict) else {}
                        provider_message = (
                            provider_error.get("message", "")
                            if isinstance(provider_error, dict)
                            else ""
                        )
                        if response.status in transient_statuses and attempt < 2:
                            await asyncio.sleep(2 ** attempt)
                            continue
                        if response.status in {401, 403}:
                            message = "A Gemini API-kulcs érvénytelen vagy nincs jogosultsága a Gemini API használatához."
                        elif response.status == 429:
                            message = "A Gemini API használati korlátja vagy kvótája elfogyott. Ellenőrizd a Google AI Studio projekt kvótáját."
                        elif response.status in {500, 502, 503, 504}:
                            message = "A Google Gemini szolgáltatás átmenetileg túlterhelt vagy nem elérhető. A rendszer két automatikus újrapróbálkozást is végrehajtott."
                        elif response.status == 400:
                            message = "A Google Gemini elutasította a kérést (HTTP 400)."
                        else:
                            message = f"A Google Gemini API hibát adott (HTTP {response.status})."
                        if provider_message:
                            message += " Részletek: " + provider_message[:500]
                        return web.json_response(
                            {"error": message, "provider_status": response.status},
                            status=502,
                        )
                    break
            except (TimeoutError, ClientError):
                if attempt < 2:
                    await asyncio.sleep(2 ** attempt)
                    continue
                return web.json_response(
                    {"error": "A Gemini szolgáltatás három próbálkozás után sem volt elérhető. Ellenőrizd a Home Assistant internetkapcsolatát, majd próbáld újra."},
                    status=504,
                )

        try:
            parts = result["candidates"][0]["content"]["parts"]
            text = "".join(
                part.get("text", "")
                for part in parts
                if isinstance(part, dict) and not part.get("thought")
            )
            text = re.sub(r"^\s*```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
            generated = json.loads(text)
            raw_recipes = generated.get("recipes", [])
            if not isinstance(raw_recipes, list):
                raise ValueError("Invalid recipe list")
        except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError):
            return web.json_response(
                {"error": "A Gemini nem adott értelmezhető receptválaszt. Próbáld meg újra."},
                status=502,
            )

        freezer_names = {
            freezer["id"]: freezer["name"]
            for freezer in snapshot.get("freezers", [])
            if isinstance(freezer, dict)
            and isinstance(freezer.get("id"), str)
            and isinstance(freezer.get("name"), str)
        }
        accepted = []
        rejected = 0
        seen_titles = set()
        for recipe in raw_recipes[:_MAX_RECIPES * 3]:
            verified = _validate_recipe(recipe, snapshot, freezer_names)
            if verified is None:
                rejected += 1
                continue
            title_key = _normalize_name(verified["title"])
            if title_key in seen_titles:
                continue
            seen_titles.add(title_key)
            accepted.append(verified)
            if len(accepted) >= _MAX_RECIPES:
                break

        missing_rows = [item for recipe in accepted for item in recipe.get("missing_ingredients", [])]
        if missing_rows:
            def save_missing(data: dict[str, Any]) -> None:
                rows = data.setdefault("shopping_list", [])
                for missing in missing_rows:
                    key = (_normalize_name(missing["name"]), missing["unit"])
                    existing = next((row for row in rows
                        if _normalize_name(str(row.get("name", ""))) == key[0]
                        and row.get("unit") == key[1] and not row.get("checked")), None)
                    if existing:
                        # Suggested recipes are alternatives: keep the larger quantity, not their sum.
                        existing["qty"] = round(max(float(existing.get("qty", 0)), missing["qty"]), 3)
                    elif len(rows) < 200:
                        rows.append({
                            "id": str(uuid.uuid4()), "name": missing["name"],
                            "qty": missing["qty"], "unit": missing["unit"],
                            "checked": False, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        })
            await self.store.async_mutate(save_missing)

        return web.json_response({
            "recipes": accepted,
            "rejected_count": rejected,
            "shopping_list": (await self.store.async_snapshot()).get("shopping_list", []),
            "model": GEMINI_MODEL,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
