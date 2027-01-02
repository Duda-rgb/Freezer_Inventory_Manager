"""Freezer Inventory Manager integration for Home Assistant."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import (
    DOMAIN,
    PANEL_ICON,
    PANEL_MODULE_URL,
    PANEL_NAME,
    PANEL_TITLE,
    PANEL_URL_PATH,
)
from .http import (
    FagyasztoCollectionView,
    FagyasztoFreezerView,
    FagyasztoDrawersView,
    FagyasztoDrawerView,
    FagyasztoFreezersView,
    FagyasztoImportView,
    FagyasztoItemView,
    FagyasztoTakeView,
)
from .storage import InventoryStore
from .recipes import FagyasztoRecipesView
from .shopping import ShoppingListItemView, ShoppingListView

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the static frontend file and authenticated API views."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if domain_data.get("views_registered"):
        return True

    www_dir = Path(__file__).parent / "www"
    panel_file = www_dir / "fagyaszto-panel.js"
    hero_file = www_dir / "freezer-inventory-hero.svg"
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/fagyaszto/fagyaszto-panel.js",
                str(panel_file),
                cache_headers=False,
            ),
            StaticPathConfig(
                "/fagyaszto/freezer-inventory-hero.svg",
                str(hero_file),
                cache_headers=False,
            ),
        ]
    )

    store = InventoryStore(hass)
    await store.async_load()
    domain_data["store"] = store

    for view in (
        FagyasztoCollectionView(store),
        FagyasztoFreezersView(store),
        FagyasztoFreezerView(store),
        FagyasztoDrawersView(store),
        FagyasztoDrawerView(store),
        FagyasztoItemView(store),
        FagyasztoTakeView(store),
        FagyasztoImportView(store),
        FagyasztoRecipesView(hass, store),
        ShoppingListView(store),
        ShoppingListItemView(store),
    ):
        hass.http.register_view(view)

    domain_data["views_registered"] = True
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Register the sidebar panel for the configured integration."""
    # Ensure API views are registered even if an earlier partial setup left a store
    # in hass.data without completing route registration.
    if not hass.data.get(DOMAIN, {}).get("views_registered"):
        await async_setup(hass, {})

    # Re-register the panel on every config-entry setup so an updated module URL
    # (versioned cache key) is applied even when the panel was already registered.
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    await panel_custom.async_register_panel(
            hass,
            webcomponent_name=PANEL_NAME,
            frontend_url_path=PANEL_URL_PATH,
            sidebar_title=PANEL_TITLE,
            sidebar_icon=PANEL_ICON,
            module_url=PANEL_MODULE_URL,
            config={},
            require_admin=False,
            trust_external=False,
            handle_safe_area=True,
        )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the sidebar panel when the integration is unloaded."""
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    return True
