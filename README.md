# Freezer Inventory Manager

🌐 **[Projekt weboldala – Freezer Inventory Manager](https://duda-rgb.github.io/Freezer_Inventory_Manager/)**

A small, self-contained freezer inventory manager for Home Assistant. The interface is added to the Home Assistant sidebar. Inventory data is stored locally by Home Assistant; GitHub is used only to distribute the integration's source code.

[Magyar leírás](#magyar-leírás)

## Interface preview

The image below is an illustrative preview of the Home Assistant panel and its main controls.

![Freezer Inventory Manager – Home Assistant interface preview](docs/freezer-inventory-preview.svg)

## Releases

Published versions and release notes are available on the [GitHub Releases page](https://github.com/Duda-rgb/Freezer_Inventory_Manager/releases). The canonical project version is stored in `VERSION` and checked against the Home Assistant manifest and frontend asset version by automated tests.

**Latest published release: 1.7.4.** Version 1.7.5 is currently on the `main` branch and has passed the unit tests and Home Assistant `hassfest` validation, but it has not yet been published as a GitHub Release. Version 1.7.5 fixes the Premium license-check API path: Home Assistant `hass.callApi()` adds the `/api/` prefix automatically, so the panel passes only `fagyaszto_premium/license` and no longer requests the invalid duplicated `/api//api/...` URL. The frontend cache version is updated so browsers load the corrected code. Release notes will be linked here after publication.

## Features

- Add, edit, and delete products.
- Re-add an existing product with one click: the new-item form is prefilled with its details and storage location; quantity and dates can be adjusted before saving.
- Create, rename, and delete freezer locations with your own names; when deleting a non-empty freezer, move its products to another selected freezer without losing stock.
- Each inventory item displays its freezer and section names; sections can be named freely, renamed, and deleted. Deleting a section keeps its products and removes only the section assignment.
- Existing inventory is preserved during migration. Legacy default locations are hidden and their products are assigned to the first user-named freezer.
- Track quantity, unit, optional package/net-weight declaration and barcode, storage date, best-before date, and category.
- Record partial or full withdrawals; the server rejects quantities larger than the current stock.
- Search and filter the inventory.
- Highlight expired items.
- Keep an inventory movement log (up to 5,000 events).
- Export and restore a JSON backup.
- Synchronize multiple signed-in Home Assistant clients through the Home Assistant API; open panels automatically refresh shared data every five seconds.
- Optional, manually triggered Gemini AI recipe recommendations using all active freezer stock, including recipes with up to two missing ingredients.
- A shared, Home Assistant-local shopping list where missing ingredients can be marked as purchased or deleted.
- Server-side recipe validation allows up to two missing or insufficient ingredients, calculates the exact shortfall, and adds missing quantities to a shared shopping list.
- Recipe cards show estimated kcal per serving and complete recipe, plus protein, carbohydrates, fat, and fiber per serving.
- Temporary Gemini overload and network failures are retried automatically up to two times. No calorie goals, meal logs, or personal nutrition profiles are included.
- No external inventory database, cloud storage, helper entity, or `configuration.yaml` entry; a Gemini API key is needed only for the optional recipe feature.

## Data and security

The integration stores inventory, optional package declarations, barcodes, and the shared shopping list in Home Assistant's versioned `.storage` store at `/config/.storage/fagyaszto_inventory`. The browser uses device-local `localStorage` only to preserve an unfinished form draft; inventory data itself remains exclusively in Home Assistant storage. All API views require Home Assistant authentication. Inventory data is not sent anywhere during normal use. Only when the user explicitly presses **Generate recipes** does the integration send active stock item names, quantities, units, categories, and freezer names to the Google Gemini API. The movement log and item identifiers are not sent. The Gemini API key is stored in the Home Assistant config-entry options and is used only by the backend; it is never exposed to the browser. The key is masked in the options form, but the integration does not provide application-level encryption for Home Assistant's local config-entry storage.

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

Use **Export data (JSON)** in the panel to download a portable backup. **Restore backup** replaces the current inventory and movement log and restores the shopping list when the backup includes it. The original standalone HTML app's JSON export (an array of items) is also accepted.

A full Home Assistant backup should also be kept. The JSON export is an additional, portable inventory backup.

## What belongs in the version history?

The `CHANGELOG.md` and GitHub Release notes describe changes that matter to users. Add an entry for every published version, grouped under these headings where relevant:

- **Added:** new features or new choices users can access.
- **Changed:** changes to existing behavior, screens, labels, defaults, or workflows.
- **Fixed:** bugs that users may have encountered and what now works correctly.
- **Removed:** features or options that are no longer available, including the reason when useful.
- **Security and privacy:** changes to permissions, authentication, data handling, or external data sharing.
- **Compatibility and migration:** supported Home Assistant versions, preserved data, migration behavior, and backup/restore effects.
- **Known limitations / action required:** anything users must configure, refresh, or do manually after updating.

Write each entry in plain language: explain what changed, where the user will notice it, and whether the user needs to do anything. Avoid internal commit details, vague phrases such as “minor improvements,” personal data, and secrets. Do not add a date to version headings; use the version number only.

Example:

```markdown
## 1.6.5
- Open panels used by multiple signed-in Home Assistant users automatically refresh shared inventory and section data every five seconds.
- Background refresh does not overwrite an active product form or its selectors.

## 1.6.4
- The product form field label is exactly “Sections”.
- Existing section names, product assignments, and inventory data are preserved.
```

## Development checks

The repository runs Home Assistant `hassfest`, Marketplace validation, unit tests, version-consistency checks (including CHANGELOG and README), and a frontend JavaScript syntax check on pushes and pull requests. Regression tests cover safe freezer and section deletion without inventory loss. The release version is recorded in the root `VERSION` file and must match the first `CHANGELOG.md` heading, both README latest-release labels, the integration manifest, Python panel version, and frontend asset cache version. Update all of these together for every release. The integration also uses a versioned static asset URL to avoid stale browser caches after updates.

---

## Magyar leírás

A Freezer Inventory Manager egy egyszerű, saját Home Assistant-példányon futó fagyasztó-készletnyilvántartó. A kezelőfelület külön menüpontként jelenik meg a Home Assistant oldalsávjában.

### A kezelőfelület előnézete

Az alábbi kép a Home Assistantban megjelenő kezelőfelületet és annak fő funkcióit mutatja be.

![Freezer Inventory Manager – kezelőfelület előnézete](docs/freezer-inventory-preview.svg)

### Mit kell feltüntetni a verziókövetésben?

A `CHANGELOG.md` és a GitHub Release leírása a felhasználók számára fontos változásokat mutatja be. Minden kiadásnál az alábbi típusok közül kell feltüntetni azokat, amelyek az adott verzióra igazak:

- **Hozzáadva:** új funkciók, új választható lehetőségek.
- **Módosítva:** meglévő működés, felület, megnevezés, alapértelmezés vagy munkafolyamat változása.
- **Javítva:** korábban tapasztalható hiba és annak javítása.
- **Eltávolítva:** megszűnő funkció vagy lehetőség, szükség esetén az okával.
- **Biztonság és adatvédelem:** jogosultság, hitelesítés, adattárolás vagy külső adattovábbítás változása.
- **Kompatibilitás és adatmegőrzés:** támogatott Home Assistant-verziók, adatátállítás, régi adatok és mentések kezelése.
- **Ismert korlátozás / felhasználói teendő:** ha frissítés után valamit be kell állítani, újra kell tölteni vagy kézzel el kell végezni.

A bejegyzés közérthetően írja le, mi változott, hol találkozik vele a felhasználó, és szükséges-e bármilyen teendő. Kerülni kell a belső programozási részleteket, az olyan homályos megfogalmazásokat, mint a „kisebb javítások”, valamint a személyes adatokat és titkokat. A verziócímekben csak a verziószám szerepeljen, dátum ne.

Példa:

```markdown
## 1.6.2

### Hozzáadva
- A termékekhez szabadon elnevezhető tárolóhely rendelhető, például polc vagy fiók.

### Módosítva
- A készletlista külön sorban mutatja a fagyasztót és a tárolóhelyet.

### Kompatibilitás
- A korábbi termék-hozzárendelések és készletmennyiségek megmaradnak.
```

### Legfrissebb közzétett kiadás: 1.7.4

Az 1.7.5 verzió jelenleg a `main` fejlesztői ágon található, de még nem jelent meg GitHub Release-ként, ezért a Home Assistant Marketplace-ben sem jelenik meg frissítésként. A kiadásra szánt változat javítja a Premium licencellenőrzés hibás API-útvonalát: a Home Assistant `hass.callApi()` automatikusan hozzáadja az `/api/` előtagot, ezért a panel csak a `fagyaszto_premium/license` relatív útvonalat használja. A frontend gyorsítótár-verziója is frissült.

Az 1.7.0 verzióban megjelent a termékek gyors újbóli felvétele, a legfeljebb két hiányzó hozzávalóval is működő receptajánló és a közös, helyben tárolt bevásárlólista. A részletes változáslista a [CHANGELOG.md](CHANGELOG.md) fájlban olvasható.

### Korábbi kiadás: 1.6.7

A fagyasztók és a szekciók átnevezhetők és törölhetők. A szekció törlésekor a termékek a fagyasztóban maradnak, csak a szekció-hozzárendelésük szűnik meg. Nem üres fagyasztó törlésekor a felhasználó választ célfagyasztót; a termékek oda kerülnek át, készletveszteség nélkül. A teljes verziónkénti változáslista a [GitHub Releases oldalon](https://github.com/Duda-rgb/Freezer_Inventory_Manager/releases) található; a [korábbi 1.6.7-es kiadás részletei közvetlenül is megnyithatók](https://github.com/Duda-rgb/Freezer_Inventory_Manager/releases/tag/v1.6.7).

### Verzióváltozások – legutóbbi kiadások

- **1.6.7:** A fagyasztók és szekciók átnevezhetők és törölhetők; a termékek minden esetben megmaradnak, a fagyasztó törlésekor célfagyasztó választható.
- **1.6.6:** Új „Halak” kategória a termékfelvételi és -szerkesztési űrlapon; a szerveroldali ellenőrzés is támogatja a mentést és a szűrést. A korábbi adatok megmaradnak.
- **1.6.5:** Javult a többfelhasználós szinkronizáció: a megnyitott panelek öt másodpercenként frissítik a közös készlet- és szekcióadatokat. A háttérfrissítés nem írja felül az aktív űrlapot.
- **1.6.4:** A termékűrlap mezőfelirata egységesen „Szekciók” lett; a meglévő szekciónevek és hozzárendelések megmaradnak.
- **1.6.3:** A tárolási hely megnevezése „Szekciók” lett; a szekciók fagyasztónként külön kezelhetők és szabadon elnevezhetők.
- **1.6.2:** A „Fiók” helyett általános „Tárolóhely” megnevezés került be, így polc, rekesz vagy fiók is megadható.
- **1.6.1:** A készletlistában külön, jól látható sorban jelenik meg a fagyasztó és a tárolási hely neve; automatizálódott a GitHub Release-ek és verziótagek közzététele.
- **1.6.0:** Bevezetésre került a központi verziófájl és a verziókonzisztencia automatikus ellenőrzése; a termékeknél megjelenik a fagyasztó és a tárolási hely.
- **1.5.0:** Termékenként külön tárolási hely rendelhető a fagyasztón belül; a régi, tárolási hely nélküli tételek továbbra is használhatók.
- **1.4.0–1.4.2:** Bekerültek a receptek becsült tápértékadatai és az átmeneti Gemini-hibák automatikus újrapróbálkozásai; a receptkártyák külön bezárhatók, a tápértékblokk láthatósága javult.
- **1.3.0–1.3.2:** Megjelent a kézzel indítható Gemini receptajánló, a szerveroldali hozzávaló- és mennyiségellenőrzés, valamint a részletesebb API-hibakezelés.
- **1.2.1–1.2.12:** Több javítás készült az API-elérési út, a fagyasztóválasztás, az űrlapadatok megőrzése és a mobilos/tabletes billentyűzetkezelés területén.

A teljes, kiadásonkénti változáslista a [CHANGELOG.md](https://github.com/Duda-rgb/Freezer_Inventory_Manager/blob/main/CHANGELOG.md) fájlban és a [GitHub Releases oldalon](https://github.com/Duda-rgb/Freezer_Inventory_Manager/releases) olvasható.

### Funkciók

- A termékek külön „Halak” kategóriába sorolhatók.
- A több bejelentkezett Home Assistant-felhasználó által használt panelek 5 másodpercenként automatikusan frissítik a közös készlet- és szekcióadatokat; az aktív űrlapmezőket a háttérfrissítés nem írja felül.
- Termékek felvétele, szerkesztése és törlése.
- Egy meglévő termék egy gombnyomással újra felvehető az előtöltött adataival; a mennyiség és dátumok mentés előtt módosíthatók.
- Saját nevű fagyasztók létrehozása, termékek hozzárendelése és készletszűrés fagyasztónként.
- A készletlistában minden terméknél látható a fagyasztó és a szekció neve; szekció hiányában a „Nincs megadva” felirat jelenik meg.
- A korábbi készletadatok megmaradnak; a régi alapértelmezett fagyasztók rejtve maradnak, termékeik az első saját nevű fagyasztóhoz kerülnek.
- Mennyiség, mértékegység, betárolási dátum, minőségmegőrzési dátum és kategória nyilvántartása.
- Részleges vagy teljes kivétel rögzítése; a szerver nem enged a készletnél nagyobb mennyiséget kivenni.
- Keresés és kategóriaszűrés.
- Lejárt tételek kiemelése.
- Készletmozgási napló, legfeljebb 5000 eseménnyel.
- JSON-export és ellenőrzött visszatöltés.
- Több, Home Assistantba bejelentkezett eszköz közös készletet lát.
- Opcionális, kizárólag kézzel indítható Gemini AI receptajánló az összes fagyasztó aktív készlete alapján; legfeljebb két hiányzó hozzávalóval is ajánlhat receptet.
- Közös, Home Assistant-helyi bevásárlólista, amelyen a hiányzó hozzávalók beszerzettként megjelölhetők vagy törölhetők.
- Szerveroldali receptellenőrzés: legfeljebb két hiányzó vagy elégtelen mennyiségű hozzávalót enged, ezek pontos hiánya megjelenik és a közös bevásárlólistára kerül.
- A receptkártyákon megjelennek a becsült energiaértékek adagonként és a teljes receptre, valamint a fehérje, szénhidrát, zsír és rost adagonként.
- Átmeneti Gemini-túlterhelés vagy hálózati hiba esetén a rendszer legfeljebb két automatikus újrapróbálkozást végez. Nincs kalóriacél, étkezési napló vagy személyes táplálkozási profil.
- Nincs külső adatbázis, felhőtárhely, segédentitás vagy `configuration.yaml`-módosítás; Gemini API-kulcs csak az opcionális receptfunkcióhoz szükséges.

### Adattárolás és biztonság

A készlet és a közös bevásárlólista a Home Assistant saját, verziózott `.storage` adattárolójába kerül: `/config/.storage/fagyaszto_inventory`. A böngésző `localStorage`-ot kizárólag a félbehagyott űrlap piszkozatának megőrzésére használja; a készletadatok továbbra is kizárólag a Home Assistant tárhelyére kerülnek. Minden API-végpont Home Assistant-hitelesítést követel. Normál használatkor a készletadatok nem hagyják el a Home Assistantot. Kizárólag a **Receptek generálása** gomb kézi megnyomásakor küldi el az integráció az aktív készlettételek nevét, mennyiségét, mértékegységét, kategóriáját és a fagyasztó nevét a Google Gemini API-nak. A készletmozgási napló és a termékazonosítók nem kerülnek továbbításra. A Gemini API-kulcs a Home Assistant integráció beállításai között tárolódik, és kizárólag a szerveroldali kód használja; a böngésző nem kapja meg. A beállítási felületen a kulcs maszkolt, de az integráció nem biztosít külön alkalmazásszintű titkosítást a Home Assistant helyi konfigurációs tárhelyén.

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

A felületen az **Adatok exportálása (JSON)** lehetőséggel hordozható mentés készíthető. A **Mentés visszatöltése** a kiválasztott fájl ellenőrzött tartalmával lecseréli a jelenlegi készletet, naplót és – ha a mentés tartalmazza – a bevásárlólistát. Az eredeti önálló HTML-alkalmazásból származó JSON-export (termékeket tartalmazó tömb) is visszatölthető.

A JSON-export mellett rendszeresen készíts teljes Home Assistant biztonsági mentést is.


## Version 1.6.7

- Added **Rename** and **Delete** controls next to the freezer and section selectors in the product form.
- Freezers can be renamed without changing their products. When deleting a non-empty freezer, the user selects a destination freezer; all products are moved there and their section assignments are cleared. No inventory item is deleted.
- Sections can be renamed. Deleting a section keeps all assigned products in the same freezer and clears only their section assignment (“No section specified”).
- Deletion requires confirmation, duplicate names are rejected, and the final remaining freezer cannot be deleted.

## Version 1.6.6

- Added a dedicated “Halak” (Fish) category to the product creation and editing forms.
- Added server-side validation for the new category; saving and filtering fish products is supported.
- Existing categories and inventory data are preserved.

## Version 1.6.5

- Fixed multi-user synchronization: open Home Assistant panels automatically refresh shared inventory and section data every five seconds.
- Freezers and sections created by another signed-in user appear automatically for other users.
- Background refresh is paused in hidden tabs and does not overwrite an active product form or its selectors.
- Synchronization uses Home Assistant's shared local storage; existing inventory data is preserved.

## Version 1.6.4

- Corrected the product-form field label to exactly “Szekciók” (“Sections”).
- Existing section names, product assignments, and inventory data are preserved.

## Version 1.6.3

- Renamed the product-form storage-location selector to “Szekciók” (“Sections”).
- Sections can be named freely (for example, shelf, compartment, or drawer) and are managed separately for each freezer.
- The selected section is displayed in the inventory list.
- Existing data and assignments are preserved; internal storage fields remain backward-compatible.

## Version 1.6.2

- Replaced the generic “Fiók” (“Drawer”) label with “Tárolóhely” (“Storage location”), allowing shelves, compartments, and drawers to be named.
- Storage locations can be created directly from the product form.
- The inventory list displays the freezer and storage-location names.
- Existing drawer assignments and inventory data are preserved; internal storage and API fields remain backward-compatible.

## Version 1.6.1 

- The inventory list now displays the storage location in a dedicated, clearly visible line: freezer name and drawer name.
- The Home Assistant panel is re-registered during integration setup so the updated, versioned frontend asset is loaded.
- GitHub Releases and version tags are now published automatically from the canonical `VERSION` and `CHANGELOG.md` files.

## Version 1.6.0 

- Added the canonical `VERSION` file and automated version-consistency checks.
- Added storage-location information to inventory item metadata; the dedicated visible location row was refined in 1.6.1.

## Version 1.5.0 

- Added per-freezer drawer lists with user-defined drawer names.
- Products can be assigned to a drawer when created or edited; legacy items without a drawer remain supported.
- Drawer assignments are preserved in local storage and JSON backups, with server-side freezer/drawer validation.

## Version 1.4.2 

- Added a close button to each generated recipe card so individual recipes can be dismissed without changing inventory.

## Version 1.4.1 

- Improved visibility and contrast of the estimated nutrition information on recipe cards.

## Version 1.4.0

- Added estimated nutrition values to each recipe card: kcal per serving and complete recipe, plus protein, carbohydrates, fat, and fiber per serving.
- Added up to two automatic retries for temporary Gemini overload and network failures.
- No calorie targets, meal logging, personal nutrition profiles, or consumed-serving tracking.

## Version 1.3.0

- Added an optional Gemini AI recipe recommender, triggered only by the user's explicit button press; no scheduled or background generation occurs.
- Sends active inventory data from all freezers to Gemini only for a manual recipe request; movement logs and item IDs are excluded.
- Added strict server-side ingredient-name, unit, and quantity validation; recipes with missing or insufficient stock are rejected.
- Added a password-masked Gemini API key options flow; the key remains server-side and is never sent to the frontend.
- Recipe cards show full Hungarian instructions, quantities, preparation time, servings, difficulty, and freezer sources.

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
