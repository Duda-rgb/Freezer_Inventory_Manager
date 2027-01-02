/* Freezer Inventory Manager - Home Assistant panel. */
(() => {
  "use strict";
  const categories = ["Húsfélék", "Halak", "Zöldségek", "Gyümölcsök", "Pékáru", "Készételek", "Tejtermékek", "Egyéb"];
  const units = ["csomag", "db", "kg", "g", "liter", "adag"];

  // Home Assistant may reject callApi() with a structured error object,
  // not a native Error. Convert its common response shapes into readable text.
  const errorMessage = (error) => {
    const seen = new Set();
    const extract = (value, depth = 0) => {
      if (value == null || depth > 4) return "";
      if (typeof value === "string") {
        const trimmed = value.trim();
        if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
          try {
            const parsed = JSON.parse(trimmed);
            const nested = extract(parsed, depth + 1);
            if (nested) return nested;
          } catch (_) {}
        }
        return trimmed;
      }
      if (typeof value === "number") return String(value);
      if (typeof value !== "object" || seen.has(value)) return "";
      seen.add(value);

      // Prefer the structured response body over Home Assistant's generic
      // "Response error: 502" message so upstream API diagnostics stay visible.
      for (const key of ["body", "data", "response", "error", "detail", "reason"]) {
        const result = extract(value[key], depth + 1);
        if (result) return result;
      }
      if (typeof value.message === "string" && value.message.trim()) return value.message.trim();
      if (typeof value.status === "number" || typeof value.status_code === "number") {
        return "Home Assistant API-hiba (HTTP " + (value.status || value.status_code) + ").";
      }
      return "";
    };

    return extract(error) || "Ismeretlen hiba történt. Ellenőrizd a Home Assistant naplóját.";
  };
  const today = () => {
    const d = new Date();
    d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
    return d.toISOString().slice(0, 10);
  };
  class FreezerInventoryPanel extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"});
      this.items = [];
      this.shoppingList = [];
      this.freezers = [];
      this.freezerFilter = "";
      this.selectedFreezerId = "";
      this.log = [];
      this.recipes = [];
      this.recipesBusy = false;
      this.recipesError = "";
      this.recipesNotice = "";
      this.recipesGeneratedAt = null;
      this.hass = null;
      this.editing = null;
      this.busy = false;
      // Keep an unfinished form draft across Home Assistant panel remounts
      // and browser WebView reloads. The draft stays on this device only.
      try {
        let rawDraft = null;
        try { rawDraft = localStorage.getItem("fagyaszto_inventory_form_draft_v1"); } catch (_) {}
        if (!rawDraft) {
          try { rawDraft = sessionStorage.getItem("fagyaszto_inventory_form_draft_v1"); } catch (_) {}
        }
        const draft = JSON.parse(rawDraft || "null");
        if (draft && typeof draft === "object" && draft.form && typeof draft.form === "object") {
          this.form = draft.form;
          this.editing = typeof draft.editing === "string" ? draft.editing : null;
          this.selectedFreezerId = typeof draft.selectedFreezerId === "string" ? draft.selectedFreezerId : "";
        }
      } catch (_) { /* Ignore unavailable or malformed local draft storage. */ }
    }
    set hass(value) {
      this._hass = value;
      if (value && !this.loaded) { this.loaded = true; this.refresh(); }
      // The Premium config entry may finish loading after this panel receives
      // its first hass object. Retry until the authenticated endpoint is ready.
      if (value && !this.premiumAttached) this.attachPremiumFeatures();
    }
    get hass() { return this._hass; }
    connectedCallback() {
      // Reconnection must not rebuild the form or discard live control state.
      if (!this.shadowRoot.querySelector(".wrap")) this.render();
      this.attachPremiumFeatures();
      // Keep every signed-in Home Assistant client in sync with shared server data.
      if (!this.refreshTimer) {
        this.refreshTimer = window.setInterval(() => {
          if (document.visibilityState === "visible" && this.hass && !this.busy && !this.refreshing) {
            this.refresh();
          }
        }, 5000);
      }
    }
    disconnectedCallback() {
      if (this.refreshTimer) {
        window.clearInterval(this.refreshTimer);
        this.refreshTimer = null;
      }
    }
    async attachPremiumFeatures() {
      if (!this.hass || this.premiumAttached || this.premiumAttachPromise) return;
      this.premiumAttachPromise = (async () => {
        try {
          const entitlement = await this.hass.callApi("GET", "/api/fagyaszto_premium/license");
          if (!entitlement?.valid) {
            this.premiumLicenseInvalid = true;
            return;
          }
          if (!window.FagyasztoPremiumEnhancer) {
            await new Promise((resolve, reject) => {
              const script = document.createElement("script");
              script.src = "/fagyaszto_premium/premium-enhancer.js?v=0.4.1-dev";
              script.async = true;
              script.onload = resolve;
              script.onerror = () => reject(new Error("A Premium kiegészítő felülete nem tölthető be."));
              document.head.appendChild(script);
            });
          }
          if (!this.shadowRoot.querySelector("#form")) {
            await new Promise(resolve => window.requestAnimationFrame(() => window.requestAnimationFrame(resolve)));
          }
          if (!this.shadowRoot.querySelector("#form")) throw new Error("A termékfelvételi űrlap még nem áll készen.");
          const attached = window.FagyasztoPremiumEnhancer?.attach(this, entitlement);
          if (!attached) throw new Error("A Premium felület nem tudott csatlakozni a termékfelvételi űrlaphoz.");
          this.premiumAttached = true;
        } catch (error) {
          if (!this.premiumLicenseInvalid && this.isConnected && !this.premiumRetryTimer) {
            this.premiumRetryTimer = window.setTimeout(() => {
              this.premiumRetryTimer = null;
              this.attachPremiumFeatures();
            }, 5000);
          }
          console.warn("[Freezer Inventory Manager] Premium betöltése még nem sikerült; újrapróbálkozás 5 másodperc múlva.", error);
        } finally {
          this.premiumAttachPromise = null;
        }
      })();
      return this.premiumAttachPromise;
    }
    async api(method, path, body) {
      if (!this.hass) throw new Error("A Home Assistant kapcsolat nem érhető el.");
      return this.hass.callApi(method, "fagyaszto" + path, body);
    }
    async refresh() {
      if (this.refreshing || !this.hass) return;
      this.refreshing = true;
      try {
        const data = await this.api("GET", "/items");
        this.items = data.items || [];
        this.shoppingList = Array.isArray(data.shopping_list) ? data.shopping_list : [];
        this.freezers = Array.isArray(data.freezers) ? data.freezers : [];
        this.log = data.log || [];
        this.error = "";
      } catch (e) { this.error = errorMessage(e); }
      finally { this.refreshing = false; }
      // Refresh both selectors from the shared server snapshot. Their own guards
      // prevent option replacement after the user starts interacting with a form.
      this.syncFreezerOptions();
      this.syncDrawerOptions();
      this.updateView();
    }
    async run(fn) {
      if (this.busy) return false;
      this.busy = true;
      this.updateView();
      let succeeded = false;
      try { await fn(); await this.refresh(); succeeded = true; }
      catch (e) { this.error = errorMessage(e); this.updateView(); }
      finally { this.busy = false; this.updateView(); }
      return succeeded;
    }
    updateView(force = false) {
      if (!this.shadowRoot.querySelector(".wrap")) return;

      // Do not mutate ANY part of the panel while a form control is active.
      // Mobile WebViews can dismiss native pickers or lose form state even when
      // a different select in the same form is changed.
      if (this.isFormControlFocused()) {
        this.pendingViewUpdate = true;
        return;
      }
      this.pendingViewUpdate = false;
      this.updateStats();
      this.renderList();
      this.renderShoppingList();
      this.renderLog();
      const status = this.shadowRoot.querySelector("header .muted:last-child");
      if (status) status.textContent = this.busy ? "Mentés…" : "Szinkronizálva";
      let error = this.shadowRoot.querySelector(".error");
      if (this.error) {
        if (!error) {
          error = document.createElement("div");
          error.className = "error";
          const layout = this.shadowRoot.querySelector(".layout");
          if (layout) layout.before(error);
        }
        if (error) error.textContent = this.error;
      } else if (error) error.remove();

      const filter = this.shadowRoot.querySelector("#freezerFilter");
      if (filter) {
        const current = this.freezerFilter;
        const expected = this.freezers.filter(x => !x.legacy);
        if (filter.options.length !== expected.length + 1 ||
            expected.some((x, i) => filter.options[i + 1]?.value !== x.id || filter.options[i + 1]?.textContent !== x.name)) {
          const first = document.createElement("option");
          first.value = ""; first.textContent = "Minden fagyasztó";
          const fragment = document.createDocumentFragment(); fragment.append(first);
          for (const freezer of expected) {
            const option = document.createElement("option");
            option.value = freezer.id; option.textContent = freezer.name; fragment.append(option);
          }
          filter.replaceChildren(fragment);
        }
        filter.value = current;
      }
    }
    isFormControlFocused() {
      const form = this.shadowRoot.querySelector("#form");
      const focused = this.shadowRoot.activeElement;
      return Boolean(form && focused && form.contains(focused) &&
        ["INPUT", "SELECT", "TEXTAREA"].includes(focused.tagName));
    }
    syncFreezerOptions(force = false) {
      const select = this.shadowRoot.querySelector('#form [name="freezer_id"]');
      if (!select || (!force && this.formInteractionStarted)) return;
      // Native mobile pickers do not reliably expose focus through shadowRoot.activeElement.
      // Once the user has opened any form selector, never replace its options in a background refresh.
      this.pendingFreezerSync = false;
      const options = this.freezers.filter(x => !x.legacy);
      const current = this.form?.freezer_id || this.selectedFreezerId || select.value || "";
      const validCurrent = options.some(x => x.id === current) ? current : (options[0]?.id || "");
      const matches = select.options.length === options.length &&
        options.every((x, i) => select.options[i]?.value === x.id && select.options[i]?.textContent === x.name);
      if (!matches) {
        const fragment = document.createDocumentFragment();
        for (const freezer of options) {
          const option = document.createElement("option");
          option.value = freezer.id;
          option.textContent = freezer.name;
          fragment.append(option);
        }
        select.replaceChildren(fragment);
      }
      select.value = validCurrent;
      this.selectedFreezerId = validCurrent;
      if (this.form) this.form.freezer_id = validCurrent;
    }
    updateStats() {
      const active = this.items.filter(item => Number(item.qty) > 0);
      const totals = new Map();
      for (const item of active) {
        const unit = String(item.unit || "").trim();
        if (!unit) continue;
        totals.set(unit, (totals.get(unit) || 0) + Number(item.qty));
      }
      const expired = active.filter(item => item.bestBefore && item.bestBefore < today()).length;
      const root = this.shadowRoot.querySelector(".stats");
      if (!root) return;

      const addStat = (value, label) => {
        const card = document.createElement("div");
        card.className = "stat";
        const amount = document.createElement("b");
        amount.textContent = value;
        const caption = document.createElement("span");
        caption.className = "muted";
        caption.textContent = label;
        card.append(amount, caption);
        root.append(card);
      };

      root.replaceChildren();
      addStat(String(active.length), "Aktív termék");
      for (const unit of units) {
        if (totals.has(unit)) {
          addStat(totals.get(unit).toLocaleString("hu-HU", {maximumFractionDigits: 3}), "Összes " + unit);
        }
      }
      addStat(String(expired), "Lejárt tétel");
    }
    captureForm(event) {
      const form = this.shadowRoot.querySelector("#form");
      const changed = event?.target;
      if (!form || !changed?.name || changed.form !== form ||
          changed.type === "submit" || changed.type === "button") return;

      // Update ONLY the control that actually changed. Reading every form
      // element during a mobile native-select change can return stale values
      // for other controls and overwrite the user's previously entered data.
      this.form = {...(this.form || {}), [changed.name]: changed.value};
      if (changed.name === "freezer_id") {
        this.selectedFreezerId = changed.value || "";
        this.form.drawer_id = "";
        this.syncDrawerOptions(true);
      }
      this.persistFormDraft();
    }
    persistFormDraft() {
      const draft = JSON.stringify({
        form: this.form || {},
        editing: this.editing,
        selectedFreezerId: this.selectedFreezerId
      });
      try { localStorage.setItem("fagyaszto_inventory_form_draft_v1", draft); } catch (_) {}
      try { sessionStorage.setItem("fagyaszto_inventory_form_draft_v1", draft); } catch (_) {}
    }
    clearFormDraft() {
      try { localStorage.removeItem("fagyaszto_inventory_form_draft_v1"); } catch (_) {}
      try { sessionStorage.removeItem("fagyaszto_inventory_form_draft_v1"); } catch (_) {}
    }
    render() {
      // A new form is created only after an explicit save/edit/cancel action.
      this.formInteractionStarted = false;
      const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
      this.shadowRoot.innerHTML = `
        <style>
          :host{display:block;color:var(--primary-text-color);font-family:var(--paper-font-body1_-_font-family,Roboto,Arial,sans-serif)}
          *{box-sizing:border-box}.wrap{max-width:1100px;margin:auto;padding:22px 16px 48px}
          header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
          h1{font-size:28px;margin:0}.muted{color:var(--secondary-text-color);font-size:13px}.hero{width:100%;height:clamp(145px,20vw,220px);object-fit:cover;object-position:center 52%;display:block;border-radius:16px;margin:18px 0 20px;border:1px solid var(--divider-color)}
          .stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin:18px 0}
          .stat,.panel,.item{background:var(--ha-card-background,var(--card-background-color));border:1px solid var(--divider-color);border-radius:14px}
          .stat{padding:14px}.stat b{display:block;font-size:23px;color:var(--primary-color)}
          .layout{display:grid;grid-template-columns:minmax(260px,340px) minmax(0,1fr);gap:14px;align-items:start}
          .panel{padding:16px;min-width:0}.panel h2{font-size:18px;margin:0 0 12px}
          label{display:block;font-size:13px;color:var(--secondary-text-color);margin:10px 0 5px}
          .freezer-label{display:flex;align-items:center;justify-content:space-between;margin-top:10px;gap:8px}.freezer-label label{margin:0 0 5px}.location-tools{display:flex;align-items:center;gap:5px}.add-freezer{width:30px;height:30px;padding:0;border-radius:50%;font-size:22px;line-height:1;background:var(--primary-color);color:white;margin-bottom:4px}.manage-location{padding:7px 9px;font-size:11px;min-height:30px;margin-bottom:4px}
          input,select{width:100%;min-height:42px;padding:9px 10px;border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);color:var(--primary-text-color);font:inherit}
          .grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
          button{border:0;border-radius:8px;padding:10px 12px;background:var(--secondary-background-color);color:var(--primary-text-color);font:600 13px inherit;cursor:pointer}
          button.primary{background:var(--primary-color);color:white}.danger{color:var(--error-color)}
          button:disabled{opacity:.5;cursor:wait}.toolbar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
          .toolbar input{flex:1;min-width:140px}.list{display:grid;gap:8px}
          .item{padding:12px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;align-items:center}
          .name{font-weight:700;font-size:16px;overflow-wrap:anywhere}.meta{font-size:12px;color:var(--secondary-text-color);margin-top:5px;line-height:1.5}.location{font-size:13px;font-weight:700;color:var(--primary-text-color);margin-top:6px;padding:6px 9px;border-left:3px solid var(--primary-color);background:var(--secondary-background-color);border-radius:4px;line-height:1.4}
          .qty{font-size:18px;font-weight:700;color:var(--primary-color);white-space:nowrap;text-align:right}
          .actions{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end;margin-top:8px}
          .error{background:color-mix(in srgb,var(--error-color) 12%,transparent);border:1px solid var(--error-color);padding:10px;border-radius:8px;margin:12px 0}
          .empty{padding:22px;text-align:center;border:1px dashed var(--divider-color);border-radius:10px;color:var(--secondary-text-color)}
          .expired{color:var(--error-color);font-weight:600}.log{margin-top:14px}.logrow{font-size:12px;color:var(--secondary-text-color);padding:7px 0;border-bottom:1px solid var(--divider-color)}
          .recipe-panel{margin:0 0 14px}.recipe-head{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}.recipe-card{border:1px solid var(--divider-color);border-radius:12px;padding:14px;margin-top:12px;background:var(--card-background-color)}.recipe-card h3{margin:0;font-size:17px}.recipe-card-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}.recipe-dismiss{flex:0 0 auto;padding:6px 10px;color:var(--secondary-text-color);border:1px solid var(--divider-color);background:var(--secondary-background-color)}.recipe-meta{display:flex;gap:12px;flex-wrap:wrap;color:var(--secondary-text-color);font-size:12px;margin:9px 0}.recipe-card h4{font-size:13px;margin:14px 0 6px}.recipe-card ul,.recipe-card ol{margin:5px 0 0;padding-left:22px}.recipe-card li{margin:4px 0;line-height:1.45}.recipe-source{display:block;color:var(--secondary-text-color);font-size:11px}.recipe-status{margin-top:10px}.nutrition{display:block!important;visibility:visible!important;opacity:1!important;margin-top:14px;padding:14px;border:2px solid var(--primary-color);border-radius:12px;background:var(--secondary-background-color);color:var(--primary-text-color)}.nutrition-title{font-size:15px;font-weight:800;margin-bottom:12px;color:var(--primary-text-color)}.nutrition-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}.nutrition-item{min-width:0}.nutrition-item strong{display:block;font-size:16px;color:var(--primary-text-color)}.nutrition-item span{display:block;font-size:11px;color:var(--secondary-text-color);line-height:1.35}.nutrition-energy{display:flex;gap:18px;flex-wrap:wrap;margin-bottom:10px}.nutrition-energy strong{font-size:21px;color:var(--primary-color)}.nutrition-note{font-size:11px;color:var(--secondary-text-color);margin-top:8px}@media(max-width:520px){.nutrition-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}.recipe-empty{padding:14px;border:1px dashed var(--divider-color);border-radius:9px;color:var(--secondary-text-color);margin-top:10px}
          @media(max-width:720px){.layout{grid-template-columns:1fr}.stats{gap:6px}.stat{padding:10px}.stat b{font-size:19px}.wrap{padding:16px 12px 32px}}
        </style>
        <main class="wrap">
          <header><div><h1>Freezer Inventory Manager</h1><div class="muted">Helyi fagyasztókészlet · Home Assistant</div></div><div class="muted">${this.busy?"Mentés…":"Szinkronizálva"}</div></header><img class="hero" src="/fagyaszto/freezer-inventory-hero.svg?v=1.7.4" alt="Fagyasztó készletkezelő illusztráció" loading="eager">
          <section class="stats" aria-label="Készletösszesítés"></section>
          ${this.error?'<div class="error">'+esc(this.error)+'</div>':""}
          <section class="layout">
            <form class="panel" id="form">
              <input type="hidden" name="barcode" value="${esc(this.form?.barcode||"")}">
              <h2 id="formTitle">${this.editing?"Termék szerkesztése":"Új termék felvétele"}</h2>
              <label>Termék neve</label><input name="name" maxlength="70" required placeholder="pl. Csirkemell" value="${esc(this.form?.name||"")}" />
              <div class="grid"><div><label>Mennyiség</label><input name="qty" type="number" min="0.001" max="1000000000" step="0.001" required value="${esc(this.form?.qty ?? 1)}"></div>
              <div><label>Mértékegység</label><select name="unit">${units.map(x=>'<option '+((this.form?.unit||"csomag")===x?"selected":"")+'>'+x+'</option>').join("")}</select></div></div>
              <label>Kiszerelés / nettó tömeg (opcionális)</label><input name="package_text" maxlength="80" placeholder="pl. 450 g vagy 1 kg" value="${esc(this.form?.package_text||"")}">
              <div class="freezer-label"><label>Fagyasztó</label><div class="location-tools"><button type="button" class="add-freezer" id="addFreezer" title="Új fagyasztó felvétele" aria-label="Új fagyasztó felvétele">+</button><button type="button" class="manage-location" id="renameFreezer" title="Fagyasztó átnevezése">Átnevezés</button><button type="button" class="manage-location danger" id="deleteFreezer" title="Fagyasztó törlése">Törlés</button></div></div><select name="freezer_id">${this.freezers.filter(x=>!x.legacy).map(x=>'<option value="'+esc(x.id)+'" '+((((this.form?.freezer_id && this.freezers.some(x=>x.id===this.form.freezer_id&&!x.legacy))?this.form.freezer_id:(this.selectedFreezerId||this.freezerFilter||this.freezers.find(x=>!x.legacy)?.id)))===x.id?"selected":"")+'>'+esc(x.name)+'</option>').join("")}</select>
              <div class="freezer-label"><label>Szekciók</label><div class="location-tools"><button type="button" class="add-freezer" id="addDrawer" title="Új szekció felvétele" aria-label="Új szekció felvétele">+</button><button type="button" class="manage-location" id="renameDrawer" title="Szekció átnevezése">Átnevezés</button><button type="button" class="manage-location danger" id="deleteDrawer" title="Szekció törlése">Törlés</button></div></div><select name="drawer_id"><option value="">Nincs megadva</option>${(this.freezers.find(x=>x.id===(this.form?.freezer_id||this.selectedFreezerId||this.freezerFilter||this.freezers.find(f=>!f.legacy)?.id))?.drawers||[]).map(d=>'<option value="'+esc(d.id)+'" '+((this.form?.drawer_id||"")===d.id?"selected":"")+'>'+esc(d.name)+'</option>').join("")}</select>
              <label>Kategória</label><select name="category">${categories.map(x=>'<option '+((this.form?.category||"Egyéb")===x?"selected":"")+'>'+x+'</option>').join("")}</select>
              <div class="grid"><div><label>Betárolás dátuma</label><input name="stored" type="date" value="${esc(this.form?.stored||today())}"></div>
              <div><label>Minőségmegőrzés</label><input name="bestBefore" type="date" value="${esc(this.form?.bestBefore||"")}"></div></div>
              <div class="toolbar" style="margin-top:14px"><button class="primary" type="submit" ${this.busy?"disabled":""}>${this.editing?"Módosítás mentése":"Termék felvétele"}</button>${this.editing?'<button type="button" id="cancel">Mégse</button>':""}</div>
              <div class="muted">Az adatok a Home Assistant saját tárhelyére kerülnek.</div>
            </form>
            <section class="panel">
              <h2>Fagyasztó készlete</h2>
              <div class="toolbar"><select id="freezerFilter"><option value="">Minden fagyasztó</option>${this.freezers.filter(x=>!x.legacy).map(x=>'<option value="'+esc(x.id)+'" '+(this.freezerFilter===x.id?"selected":"")+'>'+esc(x.name)+'</option>').join("")}</select><input id="search" placeholder="Keresés a termékek között…" value="${esc(this.search||"")}"><select id="filter"><option value="">Minden kategória</option>${categories.map(x=>'<option '+(this.filter===x?"selected":"")+'>'+x+'</option>').join("")}</select></div>
              <div class="list" id="list"></div>
              <div class="toolbar" style="margin-top:14px"><button id="export">JSON mentés</button><button id="import">Mentés visszatöltése</button><input id="file" type="file" accept="application/json,.json" hidden></div>
              <div class="muted">A visszatöltés a jelenlegi készletet lecseréli.</div>
            </section>
          </section>
          <section class="panel recipe-panel">
            <div class="recipe-head"><div><h2 style="margin:0">Gemini AI receptajánló</h2><div class="muted">Legfeljebb két hiányzó hozzávalóval is ajánl receptet; a hiányzó tételek a közös bevásárlólistára kerülnek.</div></div><button class="primary" id="generateRecipes" type="button" ${this.recipesBusy?"disabled":""}>${this.recipesBusy?"Receptek készülnek…":"Receptek generálása"}</button></div>
            <div class="muted recipe-status" id="recipeStatus">A receptgenerálás nem automatikus. Csak a gomb megnyomásakor indul el.</div>
            <div id="recipeResults"></div>
          </section>
          <section class="panel log"><h2>Bevásárlólista</h2><div class="muted">A hiányzó recept-hozzávalók itt jelennek meg, és minden bejelentkezett felhasználóval szinkronizálódnak.</div><div id="shoppingList"></div></section>
          <section class="panel log"><h2>Legutóbbi készletmozgások</h2><div id="logs"></div></section>
        </main>`;
      const $ = s => this.shadowRoot.querySelector(s);
      // Lock background form synchronization on the FIRST user interaction.
      // Some mobile WebViews hide the native picker from shadowRoot.activeElement.
      const markFormInteraction = () => { this.formInteractionStarted = true; };
      for (const eventName of ["pointerdown", "mousedown", "touchstart", "focusin", "click", "keydown"]) {
        $("#form").addEventListener(eventName, markFormInteraction, {capture:true, passive:eventName==="touchstart"});
      }
      // Persist only the field that emitted the event; never reread other
      // controls while a native mobile picker is committing its selection.
      $("#form").addEventListener("input", e => { markFormInteraction(); this.captureForm(e); }, true);
      $("#form").addEventListener("change", e => { markFormInteraction(); this.captureForm(e); }, true);
      $("#form").addEventListener("submit", e => this.save(e));
      $("#cancel")?.addEventListener("click", () => {
        this.editing = null;
        this.form = null;
        this.clearFormDraft();
        this.render();
      });
      $("#freezerFilter").addEventListener("change", e => {this.freezerFilter=e.target.value;this.renderList();});
      $("#addFreezer").addEventListener("click", () => this.addFreezer());
      $("#addDrawer").addEventListener("click", () => this.addDrawer());
      $("#renameFreezer").addEventListener("click", () => this.renameFreezer());
      $("#deleteFreezer").addEventListener("click", () => this.deleteFreezer());
      $("#renameDrawer").addEventListener("click", () => this.renameDrawer());
      $("#deleteDrawer").addEventListener("click", () => this.deleteDrawer());
      $("#search").addEventListener("input", e => {this.search=e.target.value;this.renderList();});
      $("#filter").addEventListener("change", e => {this.filter=e.target.value;this.renderList();});
      $("#generateRecipes").addEventListener("click", () => this.generateRecipes());
      $("#export").addEventListener("click", () => this.exportData());
      $("#import").addEventListener("click", () => $("#file").click());
      $("#file").addEventListener("change", e => this.importData(e));
      this.updateStats(); this.renderList(); this.renderShoppingList(); this.renderLog(); this.renderRecipes();
      this.attachPremiumFeatures();
    }
    renderRecipes() {
      const root = this.shadowRoot.querySelector("#recipeResults");
      const status = this.shadowRoot.querySelector("#recipeStatus");
      const button = this.shadowRoot.querySelector("#generateRecipes");
      if (!root || !status || !button) return;
      const esc = value => String(value ?? "").replace(/[&<>\"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'\"':"&quot;","'":"&#39;"}[c]));
      const fmt = value => Number(value).toLocaleString("hu-HU", {maximumFractionDigits: 1});
      button.disabled = this.recipesBusy;
      button.textContent = this.recipesBusy ? "Receptek készülnek…" : "Receptek generálása";
      if (this.recipesBusy) {
        status.textContent = "A Gemini most a teljes fagyasztókészletet vizsgálja. Ez eltarthat egy percig.";
        root.innerHTML = '<div class="recipe-empty">Receptötletek készítése…</div>';
        return;
      }
      if (this.recipesError) {
        status.textContent = "A receptgenerálás nem sikerült.";
        root.innerHTML = '<div class="error">' + esc(this.recipesError) + '</div>';
        return;
      }
      if (!this.recipes.length) {
        status.textContent = this.recipesNotice || "A receptgenerálás nem automatikus. Csak a gomb megnyomásakor indul el.";
        root.innerHTML = '<div class="recipe-empty">Még nincs generált recept. Nyomd meg a „Receptek generálása” gombot, amikor ötletet szeretnél.</div>';
        return;
      }
      const stamp = this.recipesGeneratedAt ? new Date(this.recipesGeneratedAt).toLocaleString("hu-HU") : "";
      status.textContent = "Készletellenőrzött receptek · Generálva: " + stamp + (this.recipesNotice ? " · " + this.recipesNotice : "");
      root.innerHTML = this.recipes.map((recipe, index) => '<article class="recipe-card"><div class="recipe-card-head"><h3>' + esc(recipe.title) + '</h3><button type="button" class="recipe-dismiss" data-dismiss-recipe="' + index + '" aria-label="Recept bezárása">× Bezárás</button></div><div>' + esc(recipe.description) + '</div><div class="recipe-meta"><span>◷ ' + esc(recipe.prep_minutes) + ' perc</span><span>♙ ' + esc(recipe.servings) + ' adag</span><span>' + esc(recipe.difficulty) + '</span><span>' + (recipe.missing_ingredients?.length ? '🛒 ' + recipe.missing_ingredients.length + ' hiányzó hozzávaló' : '✓ Minden hozzávaló készleten') + '</span></div><section class="nutrition"><div class="nutrition-title">Tápértékadatok – becsült értékek</div><div class="nutrition-energy"><div><strong>' + fmt(recipe.nutrition.kcal_per_serving) + ' kcal</strong><span>Energia / adag</span></div><div><strong>' + fmt(recipe.nutrition.kcal_total) + ' kcal</strong><span>Energia / teljes recept</span></div></div><div class="nutrition-grid"><div class="nutrition-item"><strong>' + fmt(recipe.nutrition.protein_g_per_serving) + ' g</strong><span>Fehérje / adag</span></div><div class="nutrition-item"><strong>' + fmt(recipe.nutrition.carbs_g_per_serving) + ' g</strong><span>Szénhidrát / adag</span></div><div class="nutrition-item"><strong>' + fmt(recipe.nutrition.fat_g_per_serving) + ' g</strong><span>Zsír / adag</span></div><div class="nutrition-item"><strong>' + fmt(recipe.nutrition.fiber_g_per_serving) + ' g</strong><span>Rost / adag</span></div></div><div class="nutrition-note">Tájékoztató jellegű becslés, nem személyre szabott táplálkozási ajánlás.</div></section><h4>Hozzávalók</h4><ul>' + recipe.ingredients.map(item => '<li><strong>' + esc(item.name) + '</strong> – ' + esc(item.qty) + ' ' + esc(item.unit) + '<span class="recipe-source">Elérhető: ' + esc(item.available_qty) + ' ' + esc(item.unit) + (item.missing_qty > 0 ? ' · Hiányzik: ' + esc(item.missing_qty) + ' ' + esc(item.unit) : '') + ' · ' + item.sources.map(source => esc(source.freezer) + ': ' + esc(source.qty) + ' ' + esc(source.unit)).join(', ') + '</span></li>').join('') + '</ul><h4>Elkészítés</h4><ol>' + recipe.steps.map(step => '<li>' + esc(step) + '</li>').join('') + '</ol></article>').join('');
      root.querySelectorAll('[data-dismiss-recipe]').forEach(button => {
        button.addEventListener('click', () => this.dismissRecipe(Number(button.dataset.dismissRecipe)));
      });
    }
    dismissRecipe(index) {
      if (!Number.isInteger(index) || index < 0 || index >= this.recipes.length) return;
      this.recipes.splice(index, 1);
      this.renderRecipes();
    }
    async generateRecipes() {
      if (this.recipesBusy) return;
      this.recipesBusy = true;
      this.recipesError = "";
      this.recipesNotice = "";
      this.renderRecipes();
      try {
        const result = await this.api("POST", "/recipes", {});
        this.recipes = Array.isArray(result.recipes) ? result.recipes : [];
        this.shoppingList = Array.isArray(result.shopping_list) ? result.shopping_list : this.shoppingList;
        this.recipesGeneratedAt = result.generated_at || null;
        if (result.rejected_count > 0) {
          this.recipesNotice = result.rejected_count + " nem megfelelő receptjavaslatot a készletellenőrzés automatikusan kiszűrt.";
        } else if (!this.recipes.length) {
          this.recipesNotice = "A jelenlegi készletből most nem találtam teljesen elkészíthető receptet.";
        }
      } catch (error) {
        this.recipesError = errorMessage(error);
      } finally {
        this.recipesBusy = false;
        this.renderRecipes();
        this.renderShoppingList();
      }
    }
    renderShoppingList() {
      const root = this.shadowRoot.querySelector("#shoppingList");
      if (!root) return;
      const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
      const rows = Array.isArray(this.shoppingList) ? this.shoppingList : [];
      root.innerHTML = rows.length ? rows.map(item => '<div class="logrow" style="display:flex;align-items:center;gap:10px"><input type="checkbox" data-shop-check="' + esc(item.id) + '" ' + (item.checked ? "checked" : "") + ' style="width:auto;min-height:0"><span style="flex:1;' + (item.checked ? "text-decoration:line-through;opacity:.6" : "") + '">' + esc(item.name) + ' – ' + esc(item.qty) + ' ' + esc(item.unit) + '</span><button type="button" data-shop-delete="' + esc(item.id) + '">Törlés</button></div>').join("") : '<div class="muted" style="padding:10px 0">Még nincs hiányzó hozzávaló a bevásárlólistán.</div>';
      root.querySelectorAll("[data-shop-check]").forEach(input => input.addEventListener("change", async () => {
        await this.run(async () => { const result = await this.api("PATCH", "/shopping-list/" + encodeURIComponent(input.dataset.shopCheck), {checked: input.checked}); this.shoppingList = result.shopping_list || []; });
      }));
      root.querySelectorAll("[data-shop-delete]").forEach(button => button.addEventListener("click", async () => {
        await this.run(async () => { const result = await this.api("DELETE", "/shopping-list/" + encodeURIComponent(button.dataset.shopDelete)); this.shoppingList = result.shopping_list || []; });
      }));
    }
    renderList() {
      const root=this.shadowRoot.querySelector("#list"); if(!root)return;
      const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
      const rows=this.items.filter(x=>Number(x.qty)>0 && (!this.freezerFilter||x.freezer_id===this.freezerFilter) && (x.name.toLocaleLowerCase("hu-HU").includes((this.search||"").toLocaleLowerCase("hu-HU"))) && (!this.filter||x.category===this.filter)).sort((a,b)=>a.name.localeCompare(b.name,"hu"));
      root.innerHTML=rows.length?rows.map(x=>'<article class="item"><div><div class="name">'+esc(x.name)+'</div><div class="location">Tárolási hely: '+esc(this.freezers.find(f=>f.id===x.freezer_id)?.name||"Ismeretlen fagyasztó")+' · Szekció: '+esc((this.freezers.find(f=>f.id===x.freezer_id)?.drawers||[]).find(d=>d.id===x.drawer_id)?.name||"Nincs megadva")+'</div><div class="meta">'+esc(x.category)+(x.package_text?' · Kiszerelés: '+esc(x.package_text):'')+' · Betárolva: '+esc(x.stored||"—")+' · Minőségmegőrzés: <span class="'+(x.bestBefore&&x.bestBefore<today()?"expired":"")+'">'+esc(x.bestBefore||"—")+'</span></div><div class="actions"><button data-take="'+esc(x.id)+'">Kivétel</button><button data-readd="'+esc(x.id)+'">Újra felvesz</button><button data-edit="'+esc(x.id)+'">Szerkesztés</button><button class="danger" data-del="'+esc(x.id)+'">Törlés</button></div></div><div class="qty">'+esc(Number(x.qty).toLocaleString("hu-HU"))+' '+esc(x.unit)+'</div></article>').join(""):'<div class="empty">Nincs megjeleníthető termék. Vedd fel az első tételt az űrlapon.</div>';
      root.querySelectorAll("[data-edit]").forEach(b=>b.onclick=()=>this.edit(b.dataset.edit));
      root.querySelectorAll("[data-readd]").forEach(b=>b.onclick=()=>this.readd(b.dataset.readd));
      root.querySelectorAll("[data-del]").forEach(b=>b.onclick=()=>this.remove(b.dataset.del));
      root.querySelectorAll("[data-take]").forEach(b=>b.onclick=()=>this.take(b.dataset.take));
    }
    renderLog() {
      const root=this.shadowRoot.querySelector("#logs"); if(!root)return;
      const labels={added:"Felvéve",updated:"Módosítva",taken:"Kivéve",deleted:"Törölve"};
      const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
      const rows=[...this.log].slice(-30).reverse();
      root.innerHTML=rows.length?rows.map(x=>'<div class="logrow">'+esc(x.at?new Date(x.at).toLocaleString("hu-HU"):"")+' · '+esc(labels[x.action]||"Művelet")+' · '+esc(x.name||"Termék")+(x.qty!==undefined?' · '+esc(x.qty)+' '+esc(x.unit||""):"")+'</div>').join(""):'<div class="muted">Még nincs naplózott készletmozgás.</div>';
    }
    async addFreezer() {
      const raw = prompt("Add meg az új fagyasztó nevét (legfeljebb 40 karakter):");
      if (raw === null) return;
      const name = raw.trim();
      if (!name) { alert("A fagyasztó neve nem lehet üres."); return; }
      if (name.length > 40) { alert("A fagyasztó neve legfeljebb 40 karakter lehet."); return; }
      await this.run(async () => {
        const result = await this.api("POST", "/freezers", {name});
        this.selectedFreezerId = result.freezer.id;
        this.freezerFilter = "";
      });
      this.syncFreezerOptions(true);
      this.form = {...(this.form || {}), freezer_id: this.selectedFreezerId, drawer_id: ""};
      this.persistFormDraft();
    }
    async renameFreezer() {
      const select = this.shadowRoot.querySelector('#form [name="freezer_id"]');
      const freezerId = select?.value || "";
      const freezer = this.freezers.find(x => x.id === freezerId && !x.legacy);
      if (!freezer) { alert("Előbb válassz egy fagyasztót."); return; }
      const raw = prompt("Fagyasztó új neve (legfeljebb 40 karakter):", freezer.name);
      if (raw === null) return;
      const name = raw.trim();
      if (!name || name.length > 40) { alert("A fagyasztó neve kötelező, legfeljebb 40 karakter lehet."); return; }
      if (name === freezer.name) return;
      await this.run(() => this.api("PATCH", "/freezers/" + encodeURIComponent(freezerId), {name}));
      this.syncFreezerOptions(true);
    }
    async deleteFreezer() {
      const select = this.shadowRoot.querySelector('#form [name="freezer_id"]');
      const freezerId = select?.value || "";
      const freezer = this.freezers.find(x => x.id === freezerId && !x.legacy);
      if (!freezer) { alert("Előbb válassz egy fagyasztót."); return; }
      const targets = this.freezers.filter(x => x.id !== freezerId && !x.legacy);
      if (!targets.length) { alert("Az utolsó fagyasztó nem törölhető. Előbb hozz létre egy másikat."); return; }
      const assigned = this.items.filter(x => x.freezer_id === freezerId);
      let targetId = "";
      if (assigned.length) {
        const choices = targets.map((x, i) => (i + 1) + ". " + x.name).join("\n");
        const answer = prompt("A(z) „" + freezer.name + "” fagyasztóban " + assigned.length + " termék van.\n\nMelyik fagyasztóba kerüljenek át? A termékek megmaradnak, a szekció-hozzárendelésük törlődik.\n" + choices + "\n\nÍrd be a célfagyasztó sorszámát:");
        if (answer === null) return;
        const index = Number(answer.trim()) - 1;
        if (!Number.isInteger(index) || index < 0 || index >= targets.length) { alert("Érvénytelen célfagyasztó-sorszám. A törlés nem történt meg."); return; }
        targetId = targets[index].id;
      }
      const consequence = assigned.length
        ? assigned.length + " termék átkerül ide: „" + targets.find(x => x.id === targetId).name + "”. A termékek megmaradnak, a szekció-hozzárendelések törlődnek."
        : "A fagyasztó üres, termék nem fog elveszni.";
      if (!confirm("Biztosan törlöd a(z) „" + freezer.name + "” fagyasztót?\n\n" + consequence)) return;
      const deleted = await this.run(() => this.api("DELETE", "/freezers/" + encodeURIComponent(freezerId), {target_freezer_id: targetId}));
      if (!deleted) return;
      const fallbackId = targetId || targets[0].id;
      this.selectedFreezerId = fallbackId;
      this.form = {...(this.form || {}), freezer_id: fallbackId, drawer_id: ""};
      this.persistFormDraft();
      this.syncFreezerOptions(true);
      this.syncDrawerOptions(true);
    }
    async renameDrawer() {
      const freezerId = this.shadowRoot.querySelector('#form [name="freezer_id"]')?.value || "";
      const drawerId = this.shadowRoot.querySelector('#form [name="drawer_id"]')?.value || "";
      const freezer = this.freezers.find(x => x.id === freezerId);
      const drawer = freezer?.drawers?.find(x => x.id === drawerId);
      if (!drawer) { alert("Előbb válassz egy szekciót."); return; }
      const raw = prompt("A szekció új neve (legfeljebb 40 karakter):", drawer.name);
      if (raw === null) return;
      const name = raw.trim();
      if (!name || name.length > 40) { alert("A szekció neve kötelező, legfeljebb 40 karakter lehet."); return; }
      if (name === drawer.name) return;
      await this.run(() => this.api("PATCH", "/freezers/" + encodeURIComponent(freezerId) + "/drawers/" + encodeURIComponent(drawerId), {name}));
      this.syncDrawerOptions(true);
    }
    async deleteDrawer() {
      const freezerId = this.shadowRoot.querySelector('#form [name="freezer_id"]')?.value || "";
      const drawerId = this.shadowRoot.querySelector('#form [name="drawer_id"]')?.value || "";
      const freezer = this.freezers.find(x => x.id === freezerId);
      const drawer = freezer?.drawers?.find(x => x.id === drawerId);
      if (!drawer) { alert("Előbb válassz egy szekciót."); return; }
      const assigned = this.items.filter(x => x.freezer_id === freezerId && x.drawer_id === drawerId).length;
      const consequence = assigned
        ? assigned + " termék marad a fagyasztóban, de a szekció-hozzárendelésük megszűnik („Nincs megadva”)."
        : "A szekcióhoz nem tartozik termék.";
      if (!confirm("Biztosan törlöd a(z) „" + drawer.name + "” szekciót?\n\n" + consequence)) return;
      const deleted = await this.run(() => this.api("DELETE", "/freezers/" + encodeURIComponent(freezerId) + "/drawers/" + encodeURIComponent(drawerId)));
      if (!deleted) return;
      this.form = {...(this.form || {}), freezer_id: freezerId, drawer_id: ""};
      this.persistFormDraft();
      this.syncDrawerOptions(true);
    }
    syncDrawerOptions(force = false) {
      const select = this.shadowRoot.querySelector('#form [name="drawer_id"]');
      if (!select || (!force && this.formInteractionStarted)) return;
      const freezerId = this.form?.freezer_id || this.selectedFreezerId || this.freezerFilter || this.freezers.find(f=>!f.legacy)?.id || "";
      const drawers = this.freezers.find(f=>f.id===freezerId)?.drawers || [];
      const current = this.form?.drawer_id || select.value || "";
      const fragment = document.createDocumentFragment();
      const none = document.createElement("option"); none.value=""; none.textContent="Nincs megadva"; fragment.append(none);
      for (const drawer of drawers) { const option=document.createElement("option"); option.value=drawer.id; option.textContent=drawer.name; fragment.append(option); }
      select.replaceChildren(fragment);
      select.value = drawers.some(d=>d.id===current) ? current : "";
      this.form = {...(this.form||{}), drawer_id:select.value};
    }
    async addDrawer() {
      const freezerId = this.form?.freezer_id || this.selectedFreezerId || this.freezers.find(f=>!f.legacy)?.id || "";
      if (!freezerId) { alert("Előbb hozz létre vagy válassz egy fagyasztót."); return; }
      const raw = prompt("Add meg az új szekció nevét (pl. 1. polc vagy felső fiók; legfeljebb 40 karakter):");
      if (raw === null) return;
      const name = raw.trim();
      if (!name || name.length > 40) { alert("A szekció neve kötelező, legfeljebb 40 karakter lehet."); return; }
      await this.run(async () => {
        const result = await this.api("POST", "/freezers/"+encodeURIComponent(freezerId)+"/drawers", {name});
        const freezer = this.freezers.find(f=>f.id===freezerId);
        if (freezer) freezer.drawers = result.drawers;
        this.form = {...(this.form||{}), freezer_id:freezerId, drawer_id:result.drawer.id};
      });
      this.syncDrawerOptions(true);
      this.persistFormDraft();
    }
    async save(e) {
      e.preventDefault(); const f=new FormData(e.target);
      const data={name:f.get("name").trim(),qty:Number(f.get("qty")),unit:f.get("unit"),category:f.get("category"),freezer_id:f.get("freezer_id"),drawer_id:f.get("drawer_id")||"",stored:f.get("stored"),bestBefore:f.get("bestBefore"),package_text:f.get("package_text")||"",barcode:f.get("barcode")||""};
      await this.run(async()=>{
        if(this.editing) await this.api("PATCH","/items/"+encodeURIComponent(this.editing),data);
        else await this.api("POST","/items",data);
        this.editing = null;
        this.form = null;
        this.clearFormDraft();
      });
      // Submission is an explicit user action; reset only after a successful save.
      if (!this.error) this.render();
    }
    edit(id) {
      const x=this.items.find(i=>i.id===id); if(!x)return;
      this.editing=id; this.form={...x}; this.render(); this.shadowRoot.querySelector("form").scrollIntoView({behavior:"smooth",block:"start"});
    }
    readd(id) {
      const x = this.items.find(item => item.id === id);
      if (!x) return;
      this.editing = null;
      this.form = {...x, qty: 1, stored: today(), bestBefore: ""};
      this.selectedFreezerId = x.freezer_id || "";
      this.render();
      this.syncFreezerOptions(true);
      this.syncDrawerOptions(true);
      this.persistFormDraft();
      this.shadowRoot.querySelector("#form")?.scrollIntoView({behavior:"smooth", block:"start"});
      this.shadowRoot.querySelector('#form [name="qty"]')?.focus();
    }
    async remove(id) {
      const x=this.items.find(i=>i.id===id); if(!x||!confirm("Biztosan törlöd: "+x.name+"?"))return;
      await this.run(()=>this.api("DELETE","/items/"+encodeURIComponent(id)));
    }
    async take(id) {
      const x=this.items.find(i=>i.id===id); if(!x)return;
      const raw=prompt("Mennyit veszel ki? (Készlet: "+x.qty+" "+x.unit+")"); if(raw===null)return;
      const qty=Number(raw.replace(",",".")); if(!Number.isFinite(qty)||qty<=0||qty>Number(x.qty)){alert("Adj meg érvényes, a készletnél nem nagyobb mennyiséget.");return;}
      await this.run(()=>this.api("POST","/items/"+encodeURIComponent(id)+"/take",{qty}));
    }
    exportData() {
      const blob=new Blob([JSON.stringify({schema_version:2,freezers:this.freezers,items:this.items,log:this.log,shopping_list:this.shoppingList},null,2)],{type:"application/json"});
      const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="fagyaszto-mentes-"+today()+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    }
    async importData(e) {
      const file=e.target.files?.[0]; if(!file)return;
      try {
        const raw=JSON.parse(await file.text()),items=Array.isArray(raw)?raw:raw.items,log=Array.isArray(raw)?[]:(raw.log||[]),shopping_list=Array.isArray(raw)?this.shoppingList:(raw.shopping_list||this.shoppingList);
        if(!Array.isArray(items)||!Array.isArray(log))throw new Error("A fájl nem megfelelő fagyasztómentés.");
        if(!confirm("A jelenlegi készlet és napló lecserélődik. Folytatod?"))return;
        const freezers=Array.isArray(raw)?this.freezers:(raw.freezers||this.freezers);
        await this.run(()=>this.api("POST","/import",{freezers,items,log,shopping_list}));
      } catch(err) {alert("Nem sikerült visszatölteni: " + errorMessage(err));}
      finally {e.target.value="";}
    }
  }
  if(!customElements.get("ha-panel-fagyaszto"))customElements.define("ha-panel-fagyaszto",FreezerInventoryPanel);
})();