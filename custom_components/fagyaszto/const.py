"""Constants for Freezer Inventory Manager."""

DOMAIN = "fagyaszto"
TITLE = "Freezer Inventory Manager"
STORAGE_VERSION = 1
STORAGE_KEY = "fagyaszto_inventory"
DEFAULT_FREEZERS = [
    {"id": "freezer-1", "name": "1. fagyasztó"},
    {"id": "freezer-2", "name": "2. fagyasztó"},
]
PANEL_URL_PATH = "fagyaszto"
PANEL_NAME = "ha-panel-fagyaszto"
PANEL_TITLE = "Freezer Inventory Manager"
PANEL_ICON = "mdi:snowflake"
PANEL_VERSION = "1.2.1"
PANEL_MODULE_URL = f"/fagyaszto/fagyaszto-panel.js?v={PANEL_VERSION}"
API_BASE = "/api/fagyaszto"
CATEGORIES = (
    "Húsfélék",
    "Zöldségek",
    "Gyümölcsök",
    "Pékáru",
    "Készételek",
    "Tejtermékek",
    "Egyéb",
)
UNITS = ("csomag", "db", "kg", "g", "liter", "adag")
