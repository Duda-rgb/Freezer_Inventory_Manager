## 1.7.5

### Javítva
- Javítva a Premium licencellenőrzés API-útvonala: a Home Assistant `hass.callApi()` függvénye automatikusan hozzáadja az `/api/` előtagot, ezért a panel mostantól csak az útvonal relatív részét adja át.
- A Premium licencellenőrzése így a helyes `/api/fagyaszto_premium/license` címet hívja meg, nem a hibás, duplán előtagolt `/api//api/...` útvonalat.
- A frontend gyorsítótár-verziója 1.7.5-re emelkedett, hogy a böngészők biztosan az új javított panelkódot töltsék be.

### Frissítés után
- Frissítsd az integráció fájljait, majd indítsd újra a Home Assistantot. A meglévő készletadatok és a Premium licencbeállításai változatlanul megmaradnak.

## 1.7.4

### Javítva
- A Premium kiegészítő mostantól újrapróbálja a csatlakozást, ha a Home Assistant a fő készletpanelt a Premium API indulása előtt tölti be.
- A Premium felület csak akkor jelzi a csatlakozást késznek, ha ténylegesen beillesztette a kezelőelemeket a meglévő termékfelvételi űrlapba.
- A sikertelen első betöltés többé nem tiltja le végleg a Premium funkciókat; az integráció 5 másodpercenként újrapróbálkozik.

### Frissítés után
- A verzió frissítése és a Home Assistant újraindítása szükséges; a meglévő készletadatok és licencbeállítások megmaradnak.

## 1.7.3

### Hozzáadva
- Opcionális kiszerelési / nettó tömeg mező a termékadatokhoz (például 450 g), a készleten lévő csomagok számától elkülönítve.
- Opcionális vonalkód tárolása a terméktételhez; a korábban beolvasott termékek később saját készletadatbázisból is felismerhetők.
- Beépítési pont a külön licenccel aktiválható Premium funkciók számára: a kiegészítő a meglévő termékfelvételi űrlapba illeszthet kamerás vonalkódolvasást, termékkatalógus-keresést és lejáratidátum-OCR-t, külön oldalsávpanel nélkül.

### Kompatibilitás
- A korábbi készletadatok és JSON-mentések továbbra is használhatók; a régi tételek kiszerelési mezője üres marad.
- A Premium kiegészítő nélkül a meglévő ingyenes felület és készletkezelés változatlanul működik.

## 1.7.2

### Módosítva
- Az összesített készletmennyiség megszűnt egyetlen, félrevezető számként megjelenni.
- A készletösszesítés külön mutatja az aktív termékek mennyiségét mértékegységenként (csomag, db, kg, g, liter, adag).
- Csak azok a mértékegységek jelennek meg, amelyekhez van pozitív készletmennyiségű termék; az üres egységkártyák automatikusan eltűnnek.
- A mennyiségek nem kerülnek különböző mértékegységek között összeadásra.

## 1.7.1

### Verziókövetés
- A kiadás verziója továbbra is a gyökérkönyvtárban található `VERSION` fájlban az egyetlen kanonikus verziószám.
- A verziókonzisztencia-ellenőrzés most már a `CHANGELOG.md` első verziófejlécét és a README magyar és angol „legfrissebb kiadás” jelölését is összeveti a `VERSION` értékével.
- A teszt hibával leáll, ha a verziószám eltér a CHANGELOG-ban, a README-ben, a Home Assistant manifestben, a panel Python-konstansában vagy a frontend gyorsítótár-verziójában.
- A README kiadási útmutatója rögzíti, hogy minden új kiadásnál a verziószámot, a változásnaplót, a README-t és a GitHub Release-t együtt kell frissíteni.

## 1.7.0

### Hozzáadva
- A készletlistában az **Újra felvesz** gomb a kiválasztott termék adataival előtölti az új termék űrlapját. A mennyiség 1-re, a betárolás dátuma a mai napra áll; a lejárati dátum üresen marad, minden mező módosítható mentés előtt.
- A Gemini receptajánló legfeljebb két hiányzó vagy részben hiányzó hozzávalót is tartalmazó receptet javasolhat. A szerveroldali ellenőrzés kiszámítja a hiányzó mennyiséget; három vagy több hiányzó összetevő esetén a receptet elutasítja.
- A hiányzó hozzávalók automatikusan bekerülnek a Home Assistantban tárolt, több felhasználó között szinkronizált bevásárlólistára. A tételek megjelölhetők beszerzettként vagy törölhetők.
- A JSON-mentés és -visszatöltés a bevásárlólistát is kezeli; régebbi mentések továbbra is visszatölthetők.

### Módosítva
- A receptkártyák külön jelzik, hogy minden hozzávaló rendelkezésre áll-e, vagy melyik mennyiség hiányzik.
- Több recept ugyanazon hiányzó alapanyagát a bevásárlólista alternatív receptekhez tartozó mennyiségek közül a nagyobb értékkel tartja nyilván, nem adja össze az alternatív receptek mennyiségeit.

### Adatvédelem és kompatibilitás
- A bevásárlólista a Home Assistant helyi, meglévő integrációs tárhelyén tárolódik; nincs új külső szolgáltatás vagy adatbázis.
- A korábbi készletadatok megmaradnak. A bevásárlólista új mezőként, üres alapértelmezett értékkel kerül a meglévő tárolt adatok mellé.
- A Gemini továbbra is csak a felhasználó kézi kérésére kapja meg a receptgeneráláshoz szükséges aktív készletadatokat.

## 1.6.7
- A GitHub-kiadás verziótagje a ténylegesen közzétett forráskód- és dokumentációs commitra mutat.
- A kiadási ellenőrzések kiegészültek a helykezelési adatvesztést vizsgáló regressziós tesztekkel és a frontend JavaScript szintaktikai ellenőrzésével.
- Ha a felhasználó megszakítja a törlést, vagy a szerver elutasítja a műveletet, a meglévő fagyasztó-, szekció- és termék-hozzárendelések változatlanok maradnak.
- A termékűrlapon külön „Átnevezés” és „Törlés” művelet került a fagyasztó- és szekcióválasztó mellé.
- A fagyasztók neve közvetlenül javítható; az átnevezés nem módosítja a termékeket és a készletmennyiségeket.
- Nem üres fagyasztó törlésekor a felhasználó célfagyasztót választ. A termékek átkerülnek a kiválasztott fagyasztóba, a szekció-hozzárendelésük törlődik; készletadat nem vész el.
- A szekciók átnevezhetők. Szekció törlésekor a termékek az eredeti fagyasztóban maradnak, csak a szekció-hozzárendelésük szűnik meg („Nincs megadva”).
- Minden törlés megerősítést igényel; az utolsó fagyasztó nem törölhető, az azonos nevű fagyasztó- és szekcióneveket a szerver elutasítja.
- A szerveroldali API külön ellenőrzi a fagyasztó- és szekcióműveleteket; a készletadatok törlése egyik helykezelési műveletnek sem része.

## 1.6.6
- Új „Halak” kategória került a termékfelvételi és -szerkesztési űrlapra.
- A „Halak” kategória szerveroldali ellenőrzése is engedélyezett, így a kategória mentése, szűrése és a meglévő adatokkal való együttműködése működik.
- A korábbi kategóriák és készletadatok változatlanul megmaradnak.

## 1.6.5
- Javítva a többfelhasználós szinkronizáció: a megnyitott Home Assistant-panelek 5 másodpercenként automatikusan lekérik a közös készlet- és szekcióadatokat.
- A másik felhasználó által létrehozott fagyasztók és szekciók automatikusan megjelennek a többi bejelentkezett felhasználó felületén.
- A háttérfrissítés nem fut rejtett böngészőfülön, és nem írja felül az éppen használt termékűrlap mezőit vagy legördülőit.
- A szinkronizáció a Home Assistant közös helyi tárolóját használja; meglévő készletadat nem kerül törlésre vagy átalakításra.

## 1.6.4
- Javítva a termékfelvételi űrlap megnevezése: a mező felirata mostantól pontosan „Szekciók”.
- A korábbi „Fiók” vagy „Szekció” felirat helyett minden újonnan betöltött felületen a „Szekciók” jelenik meg.
- A meglévő szekciónevek, termékhozzárendelések és készletadatok változatlanul megmaradnak.

## 1.6.3
- A termékűrlapon a „Fiók” és „Tárolóhely” helyett a „Szekciók” megnevezés jelenik meg.
- Az új szekciók szabadon elnevezhetők, például polc, rekesz vagy fiók; a kiválasztás továbbra is fagyasztónként külön történik.
- A készletlistában a kiválasztott szekció neve jelenik meg.
- A korábbi adatok és hozzárendelések változatlanul megmaradnak; a belső adattárolási mezők kompatibilitási okból nem változnak.

## 1.6.2
- A „Fiók” megnevezés helyett általános „Tárolóhely” szerepel; így polcok, rekeszek és fiókok egyaránt felvehetők.
- Új tárolóhely neve közvetlenül a termék űrlapjáról adható meg, például „1. polc” vagy „Felső fiók”.
- A készletlistában a fagyasztó neve mellett a tárolóhely neve jelenik meg.
- A korábbi fiók-hozzárendelések és készletadatok változatlanul megmaradnak; az adattárolási/API-mezők kompatibilitási okból nem változnak.
- A verziókövetési útmutató bővült a rögzítendő változástípusokkal és a felhasználói szempontú megfogalmazás szabályaival.

## 1.6.1
- A készletlistában a tárolási hely külön, jól látható sorban jelenik meg: fagyasztó neve és fiók neve.
- A panel újraregisztrálja magát integrációbetöltéskor, így az új verziójú frontend modul és cache-kulcs érvényesül.
- A GitHub Releases közzététele automatizált: a CHANGELOG frissítésekor a rendszer a VERSION alapján verziótaget és kiadást készít.
- A verziókonzisztencia automatikus tesztje ellenőrzi a VERSION, manifest, panel és frontend cache-verzió egyezését.

## 1.6.0 
- A készletlistában minden terméknél megjelenik a fagyasztó neve és a fiók neve; fiók nélküli terméknél a „Nincs megadva” felirat látható.
- A meglévő fiók-hozzárendelések, termékadatok és készletmennyiségek változatlanok maradnak.
- Bevezetve a központi VERSION fájl; a kiadás verziója egyezik az integráció, a panel és a manifest verziójával.
- A verziókonzisztencia automatikus tesztet kapott.

## 1.5.0 
- Termékenként megadható a tárolási fiók; a fióklista fagyasztónként külön kezelhető.
- Új, szabadon elnevezhető fiók közvetlenül a termékűrlapról felvehető; a kiválasztott fiók szerkesztéskor módosítható.
- A régi vagy fiók nélküli tételek „Nincs megadva” értékkel működnek tovább.
- A fiókadatok a Home Assistant helyi tárolójában és a JSON-mentésben is megőrződnek.
- Frontend cache-verzió frissítve 1.5.0-ra.

## 1.4.2 
- A generált receptek külön-külön bezárhatók a receptkártyán megjelenő „× Bezárás” gombbal.
- A bezárás csak az adott receptet távolítja el az aktuális felületről; a fagyasztókészletet és a készletnaplót nem módosítja.
- A frontend gyorsítótár-verziója 1.4.2-re emelve.

## 1.4.1 
- Javítva a receptkártyák tápértékblokkjának láthatósága: hangsúlyosabb keret, kontrasztosabb energiaértékek és kényszerített láthatóság.
- A frontend gyorsítótár-verziója 1.4.1-re emelve, hogy a Home Assistant új JavaScript-fájlt töltsön be.

## 1.4.0 
- A Gemini receptajánló átmeneti túlterhelés vagy hálózati hiba esetén legfeljebb két automatikus újrapróbálkozást végez, rövid várakozással.
- A receptkártyákon megjelennek a Gemini által becsült tápértékek: kcal/adag, kcal/teljes recept, fehérje, szénhidrát, zsír és rost adagonként.
- A tápértékek szerveroldali ellenőrzést kapnak; hiányzó, nem véges vagy életszerűtlenül nagy érték esetén a recept nem jelenik meg.
- Nincs napi kalóriacél, étkezési napló, személyenkénti profil vagy elfogyasztott adagok rögzítése.
- Frissítve az integráció és a frontend gyorsítótár-verziója 1.4.0-ra.

## 1.3.2 
- A Gemini API hibaválaszai mostantól részletesebben jelennek meg, beleértve a Google által visszaadott HTTP-státuszt és hibaüzenetet.
- Javítva a nem JSON formátumú Gemini-válasz hibakezelése.
- A Gemini 3.8 Flash kérésből eltávolítva a már nem használandó `temperature` paraméter.

## 1.3.1 
- Javítva a Gemini API-kulcs beállítási felületének 500-as hibája: az OptionsFlow már a Home Assistant által biztosított `config_entry` tulajdonságot használja, a régi konstruktoros hozzárendelés nélkül.

## 1.3.0 
- Új, opcionális Gemini AI receptajánló, amely kizárólag a felhasználó kézi gombnyomására indul el; nincs automatikus vagy időzített generálás.
- A Gemini csak kézi kéréskor kapja meg az összes fagyasztó aktív készlettételeinek nevét, mennyiségét, mértékegységét, kategóriáját és a fagyasztó nevét.
- A készletmozgási napló és a termékazonosítók nem kerülnek továbbításra.
- Szerveroldali ellenőrzés utasítja el a hiányzó hozzávalót vagy elégtelen készletmennyiséget tartalmazó recepteket.
- Teljes, magyar nyelvű receptkártyák mennyiségekkel, elkészítési lépésekkel, idővel, adaggal és a hozzávalók fagyasztóhelyével.
- Jelszóként maszkolt Gemini API-kulcs beállítási lehetőség az integráció opcióiban; a kulcsot csak a backend használja.

## 1.2.12 
- A mobilos űrlapmezők változásakor már kizárólag a ténylegesen módosított mező kerül mentésre; a többi mező értékét nem olvassa vissza a program a natív választó bezárásakor.
- Az első felhasználói interakciótól kezdve a háttérfrissítés nem szinkronizálja újra az űrlap fagyasztóválasztóját.
- A piszkozat mentése külön metódusba került, így az új fagyasztó kiválasztása is következetesen megőrződik.

## 1.2.11 
- A panel újracsatlakozásakor nem épül újra a már létező űrlap.
- Amíg bármelyik űrlapmező aktív, semmilyen panelrész és legördülő lista nem módosul háttérfrissítésből.
- A függőben lévő fagyasztólista- és nézetfrissítés csak az űrlap teljes elhagyása után fut le.
- A piszkozat helyi és munkamenet-tárhelyre is mentődik a mobilos beágyazott böngészők jobb támogatásához.

## 1.2.10 
- A háttérből érkező készletfrissítés többé semmilyen termékűrlap-mezőt vagy natív legördülőt nem módosít.
- A fagyasztóválasztó opciói külön szinkronizálódnak, és csak akkor, ha a legördülő nincs használatban.
- Az input/change eseményeket capture fázisban rögzíti; a módosított mező aktuális értékét külön is megőrzi a teljes piszkozatban.
- A fagyasztó vagy kategória kiválasztása nem indít űrlap-újraépítést vagy háttérből történő űrlapmező-frissítést.

## 1.2.9 
- A mezők közötti fókuszváltáskor már nem indul függőben lévő nézetfrissítés; mobilos WebView esetén ez korábban váratlan újrarenderelést válthatott ki.
- A teljes, félbehagyott űrlap tartalma az adott eszköz böngészőjében megőrződik, és panel-újrabetöltés után visszaáll.
- A piszkozat csak sikeres mentés vagy a Mégse gomb megnyomása után törlődik.

## 1.2.8 
- Mobilon és tableten a felület adatfrissítései elhalasztódnak, amíg egy űrlapmező vagy natív legördülő lista fókuszban van.
- A mezők értékét közvetlenül az eseményből menti a program; gépelés közben nem hoz létre `FormData` objektumot.
- A függőben lévő nézetfrissítés csak az űrlap elhagyása után fut le.

## 1.2.7 
- A frissítés már nem építi újra a teljes felületet háttéradat-frissítéskor vagy mentési állapotváltáskor; a fókuszban lévő űrlapmező és natív legördülő lista DOM-eleme változatlan marad.
- A fagyasztóválasztók adatai helyben frissülnek, a kiválasztott érték megőrzésével.
- Mentés után csak a sikeres beküldést követően épül újra az űrlap.

## 1.2.6 
- A 10 másodperces automatikus teljes panelfrissítés kikapcsolva; mobilon nem zárja be gépelés közben a billentyűzetet vagy a fagyasztóválasztót.
- A készletműveletek után továbbra is automatikus frissítés történik.

## 1.2.5 
- Javítva a háttérfrissítés miatti fókuszvesztés és a fagyasztóválasztó megszakadása.
- A termékűrlap mezői gépelés közben is megőrzik az aktuális értéküket.

## 1.2.3 

- Added a custom freezer inventory hero illustration to the Home Assistant panel.
- Changed the sidebar icon to `mdi:fridge-outline`.

## 1.2.2 

- Removed the two automatically created default freezer locations; users now create their own named locations.
- Preserved products assigned to legacy default freezers and move them to the first user-created freezer.
- Updated storage migration and frontend cache version.

## 1.2.1 

- Fixed the frontend API path: Home Assistant `hass.callApi()` already adds the `/api/` prefix, so the panel now passes `fagyaszto/...` rather than `/api/fagyaszto/...`.
- Bumped the panel asset cache version to 1.2.1 so browsers load the corrected JavaScript.

# Changelog

## 1.1.0 

- Added two separate freezer locations: 1. fagyasztó and 2. fagyasztó.
- Added a freezer selector when adding or editing a product.
- Added an inventory filter for viewing all freezers or one selected freezer.
- Added backward-compatible storage migration: existing items are assigned to freezer 1.
- Kept the existing Home Assistant storage key and Store version to preserve installed data.
- Bumped the integration and frontend cache versions to 1.1.0.
