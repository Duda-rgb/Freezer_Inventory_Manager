# Freezer Inventory Manager

A small, self-contained freezer inventory manager for Home Assistant. The interface is added to the Home Assistant sidebar. Inventory data is stored locally by Home Assistant; GitHub is used only to distribute the integration's source code.

[Magyar leírás](#magyar-leírás)

## Interface preview

The image below is an illustrative preview of the Home Assistant panel and its main controls.

![Freezer Inventory Manager – Home Assistant interface preview](docs/freezer-inventory-preview.svg)

## Features

- Add, edit, and delete products.
- Create freezer locations with your own names and filter the inventory by freezer.
- Existing inventory is preserved during migration. Legacy default locations are hidden and their products are assigned to the first user-named freezer.
- Track quantity, unit, storage date, best-before date, and category.
- Record partial or full withdrawals; the server rejects quantities larger than the current stock.
- Search and filter the inventory.
- Highlight expired items.
- Keep an inventory movement log (up to 5,000 events).
- Export and restore a JSON backup.
- Synchronize multiple signed-in Home Assistant clients through the Home Assistant API.
- No external database, cloud storage, API key, helper entity, or `configuration.yaml` entry.

## Data and security

The integration stores inventory in Home Assistant's versioned `.storage` store at `/config/.storage/fagyaszto_inventory`. The browser uses device-local `localStorage` only to preserve an unfinished form draft; inventory data itself remains exclusively in Home Assistant storage. All API views require Home Assistant authentication. No inventory data is sent to GitHub or any third-party service.

The repository must be public for installation as a custom Marketplace repository. This exposes the source code, not the contents of your freezer. The Marketplace's GitHub connection reads the public repository; it does not receive access to the Home Assistant inventory.

## Install from Home Assistant Marketplace

Requirements: Home Assistant 2026.11 or newer (the built-in Marketplace is available from that release) and a public GitHub repository.

1. In Home Assistant, open **Settings → Marketplace**.
2. Select **Add from link**.
3. Enter `https://github.com/Duda-rgb/Freezer_Inventory_Manager` and select **Add**.
4. Open the repository entry in Marketplace and install the integration.
5. Open **Settings → Devices & services → Add integration**.
6. Search for **Freezer Inventory Manager** and complete the one-step setup.
7. Open **Freezer Inventory Manager** from the Home Assistant sidebar.

## Manual installation

1. Make a full Home Assistant backup.
2. Copy `custom_components/fagyaszto/` into `/config/custom_components/`.
3. Restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration**.
5. Search for **Freezer Inventory Manager**.

No YAML configuration is required.

## Backup and restore

Use **Export data (JSON)** in the panel to download a portable backup. **Restore backup** replaces the current inventory and movement log with the validated contents of the selected file. The original standalone HTML app's JSON export (an array of items) is also accepted.

A full Home Assistant backup should also be kept. The JSON export is an additional, portable inventory backup.

## Development checks

The repository runs Home Assistant `hassfest` and Marketplace validation on pushes and pull requests. The integration also uses a versioned static asset URL to avoid stale browser caches after updates.

---

## Magyar leírás

A Freezer Inventory Manager egy egyszerű, saját Home Assistant-példányon futó fagyasztó-készletnyilvántartó. A kezelőfelület külön menüpontként jelenik meg a Home Assistant oldalsávjában.

### A kezelőfelület előnézete

Az alábbi kép a Home Assistantban megjelenő kezelőfelületet és annak fő funkcióit mutatja be.

![Freezer Inventory Manager – kezelőfelület előnézete](docs/freezer-inventory-preview.svg)

### Funkciók

- Termékek felvétele, szerkesztése és törlése.
- Saját nevű fagyasztók létrehozása, termékek hozzárendelése és készletszűrés fagyasztónként.
- A korábbi készletadatok megmaradnak; a régi alapértelmezett fagyasztók rejtve maradnak, termékeik az első saját nevű fagyasztóhoz kerülnek.
- Mennyiség, mértékegység, betárolási dátum, minőségmegőrzési dátum és kategória nyilvántartása.
- Részleges vagy teljes kivétel rögzítése; a szerver nem enged a készletnél nagyobb mennyiséget kivenni.
- Keresés és kategóriaszűrés.
- Lejárt tételek kiemelése.
- Készletmozgási napló, legfeljebb 5000 eseménnyel.
- JSON-export és ellenőrzött visszatöltés.
- Több, Home Assistantba bejelentkezett eszköz közös készletet lát.
- Nincs külső adatbázis, felhőtárhely, API-kulcs, segédentitás vagy `configuration.yaml`-módosítás.

### Adattárolás és biztonság

A készlet a Home Assistant saját, verziózott `.storage` adattárolójába kerül: `/config/.storage/fagyaszto_inventory`. A böngésző `localStorage`-ot kizárólag a félbehagyott űrlap piszkozatának megőrzésére használja; a készletadatok továbbra is kizárólag a Home Assistant tárhelyére kerülnek. Minden API-végpont Home Assistant-hitelesítést követel. Készletadat nem kerül a GitHubra vagy külső szolgáltatóhoz.

A Marketplace egyedi repozitóriumként nyilvános GitHub-tárolót igényel. Ez a program forráskódját teszi nyilvánossá, nem a fagyasztó tartalmát.

### Telepítés

Feltétel: Home Assistant 2026.11 vagy újabb, ha a beépített Marketplace-et használod.

1. Home Assistant: **Beállítások → Marketplace**.
2. Válaszd az **Add from link** lehetőséget.
3. Add meg ezt a címet: `https://github.com/Duda-rgb/Freezer_Inventory_Manager`.
4. Telepítsd az integrációt a Marketplace felületén.
5. Menj a **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása** menübe.
6. Keresd meg a **Freezer Inventory Manager** integrációt, és fejezd be az egyszeri beállítást.
7. A bal oldali oldalsávban nyisd meg a **Freezer Inventory Manager** menüpontot.

### Kézi telepítés

1. Készíts teljes Home Assistant biztonsági mentést.
2. Másold a `custom_components/fagyaszto/` könyvtárat a `/config/custom_components/` mappába.
3. Indítsd újra a Home Assistantot.
4. Nyisd meg a **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása** menüt.
5. Keresd meg a **Freezer Inventory Manager** integrációt.

YAML-bejegyzés nem szükséges.

### Mentés és visszatöltés

A felületen az **Adatok exportálása (JSON)** lehetőséggel hordozható mentés készíthető. A **Mentés visszatöltése** a kiválasztott fájl ellenőrzött tartalmával lecseréli a jelenlegi készletet és naplót. Az eredeti önálló HTML-alkalmazásból származó JSON-export (termékeket tartalmazó tömb) is visszatölthető.

A JSON-export mellett rendszeresen készíts teljes Home Assistant biztonsági mentést is.


## Version 1.2.12

- Mobile form events update only the control that actually changed; other controls are not reread during native picker changes.
- Background freezer-selector synchronization is locked from the first user interaction.
- Form draft persistence is centralized and preserves the newly selected freezer after creating a location.

## Version 1.2.11

- Reconnecting the panel no longer rebuilds an existing form.
- No panel DOM region or form selector is updated while any form input or native selector is active.
- Deferred freezer-option synchronization and data-view updates run only after focus has left the entire form.
- Form drafts are saved to both local storage and session storage for improved resilience in embedded mobile browsers.

## Version 1.2.10

- Background data refreshes no longer modify any product form control or native selector.
- Freezer options are synchronized separately and only when the freezer selector is not active.
- Input and change events are captured in the capture phase; the changed control's value is explicitly preserved in the complete local draft.
- Changing the freezer or category no longer triggers form replacement or a background form-select refresh.

## Version 1.2.8

- Defers all UI updates while a form input or native selector is focused; field values are captured directly from input events without constructing `FormData` during typing.

- Fixed mobile keyboard dismissal and freezer selector instability by updating data regions without replacing the active form DOM.

- Added custom freezer inventory hero artwork to the Home Assistant panel.
- Added a freezer-specific sidebar icon.

## Version 1.2.2

- Removed automatic default freezer locations. Users create and name their own freezers with the plus button.
- Preserved legacy inventory and automatically reassigned it to the first user-created freezer.

## Version 1.2.1

- Fixed duplicated `/api/` prefix in frontend requests, which caused API requests to return 404.
- Updated the frontend asset version to invalidate cached JavaScript.

## Version 1.2.0

- Added a plus button next to the product freezer selector to create a freezer with a custom name.
- Added authenticated API endpoints for listing, creating, renaming, and deleting freezer locations.
- New freezer names are saved in Home Assistant local storage and immediately appear in the selector.
