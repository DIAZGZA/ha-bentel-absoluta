/*
 * Bentel side panel.
 *
 * One sidebar entry, "Bentel", with three sub-screens as tabs:
 *   - Bentel Absoluta (the main one): the integration's own card.
 *   - CRA: the CRA Receptora add-on, embedded through its ingress.
 *   - ABS: the BOSS ABS Install add-on, embedded through its ingress.
 *
 * The add-ons are found by themselves (their slug ends in a known suffix), so
 * nothing has to be configured by hand. Keeping all three here means the
 * sidebar is not cluttered with one entry each.
 */
const PANEL_VERSION = "0.11.3";
const LANG = (document.documentElement.lang || "es").slice(0, 2);
const T = {
  es: { main: "Bentel Absoluta", cra: "CRA", abs: "ABS", menu: "Menú",
        noHassio: "Esta pantalla necesita Home Assistant con Supervisor (HAOS).",
        notFound: (n) => `No se encuentra el add-on «${n}». Instálalo desde la tienda.`,
        loading: "Cargando…",
        cardError: "No se pudo cargar la tarjeta de la alarma. Recarga la página.",
        backup: "💾 Copia de seguridad", restore: "♻️ Restaurar",
        backupHint: "Guarda o restaura el plano y los ajustes. Contiene contraseñas de cámaras: guárdalo en lugar seguro.",
        restored: (n) => `Restaurado en ${n} central(es).`, noData: "No hay nada que restaurar aquí." },
  en: { main: "Bentel Absoluta", cra: "CRA", abs: "ABS", menu: "Menu",
        noHassio: "This screen needs Home Assistant with Supervisor (HAOS).",
        notFound: (n) => `The “${n}” add-on could not be found. Install it from the store.`,
        loading: "Loading…",
        cardError: "Could not load the alarm card. Reload the page.",
        backup: "💾 Backup", restore: "♻️ Restore",
        backupHint: "Save or restore the floor plan and settings. It holds camera passwords: keep it safe.",
        restored: (n) => `Restored onto ${n} panel(s).`, noData: "Nothing to restore here." },
}[["es", "en"].includes(LANG) ? LANG : "en"];

// Which add-on each tab embeds, matched by the end of its slug.
const TABS = [
  { id: "main", label: T.main },
  { id: "cra", label: T.cra, suffix: "cra_receptora" },
  { id: "abs", label: T.abs, suffix: "boss_abs_install" },
];

const STYLE = `
:host { display: block; height: 100%; background: var(--primary-background-color); color: var(--primary-text-color); }
.bar { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 8px;
  background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
.bar .title { font-size: 20px; font-weight: 500; margin-right: 8px; }
.bar ha-icon-button { --mdc-icon-button-size: 40px; color: inherit; }
.tabs { display: flex; gap: 4px; flex: 1; overflow-x: auto; }
.tab { font: inherit; color: inherit; background: none; border: 0; cursor: pointer; padding: 0 16px; height: 56px;
  opacity: .8; border-bottom: 3px solid transparent; white-space: nowrap; }
.tab[aria-selected="true"] { opacity: 1; border-bottom-color: currentColor; font-weight: 600; }
.body { position: relative; height: calc(100% - 56px); overflow: auto; }
.screen { position: absolute; inset: 0; overflow: auto; }
.screen[hidden] { display: none; }
.screen.main { padding: 12px; }
iframe { border: 0; width: 100%; height: 100%; display: block; background: #fff; }
.note { padding: 32px; text-align: center; color: var(--secondary-text-color); }
.stamp { text-align: center; padding: 6px; opacity: .45; font-size: 11px; }
.foot { margin-top: 16px; padding: 12px; border-top: 1px solid var(--divider-color);
  display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.foot .hint { flex: 1; min-width: 200px; color: var(--secondary-text-color); font-size: 13px; }
.foot button { font: inherit; cursor: pointer; padding: 8px 14px; border-radius: 10px;
  border: 1px solid var(--divider-color); background: var(--card-background-color); color: inherit; }
`;

class BentelPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._active = "main";
    this._screens = {};
    this._ready = {};
    this._built = false;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._built) this._build();
    const card = this._screens.main && this._screens.main._card;
    if (card) card.hass = this._cardHass(hass);
  }
  get hass() { return this._hass; }

  set narrow(v) { this._narrow = v; this._syncMenu(); }

  _build() {
    this._built = true;
    const root = this.shadowRoot;
    root.innerHTML = "";
    root.append(Object.assign(document.createElement("style"), { textContent: STYLE }));

    const bar = el("div", "bar");
    this._menuBtn = document.createElement("ha-icon-button");
    this._menuBtn.label = T.menu;
    this._menuBtn.addEventListener("click", () =>
      this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true })));
    const ic = document.createElement("ha-icon");
    ic.icon = "mdi:menu";
    this._menuBtn.append(ic);
    bar.append(this._menuBtn, Object.assign(el("div", "title"), { textContent: "Bentel" }));

    const tabs = el("div", "tabs");
    this._tabBtns = {};
    for (const tab of TABS) {
      const b = el("button", "tab");
      b.textContent = tab.label;
      b.setAttribute("role", "tab");
      b.addEventListener("click", () => this._select(tab.id));
      this._tabBtns[tab.id] = b;
      tabs.append(b);
    }
    bar.append(tabs);
    root.append(bar);

    const body = el("div", "body");
    for (const tab of TABS) {
      const s = el("div", "screen" + (tab.id === "main" ? " main" : ""));
      s.hidden = tab.id !== this._active;
      this._screens[tab.id] = s;
      body.append(s);
    }
    root.append(body);

    // The main screen is the integration's own card. Build it asynchronously so
    // a card that is not yet defined never breaks the whole panel.
    this._buildMain(this._screens.main);

    this._select(this._active);
    this._syncMenu();
  }

  // ---- main screen: the integration's own card ----

  // Paint the backup footer and a version stamp SYNCHRONOUSLY first, so the
  // screen can never end up blank even if the card mount hangs or throws. The
  // card is mounted afterwards into its own host, in isolation.
  _buildMain(screen) {
    screen.innerHTML = "";
    const host = el("div", "cardhost");
    host.append(Object.assign(el("div", "note"), { textContent: T.loading }));
    screen.append(host);
    screen.append(this._buildBackup());
    screen.append(Object.assign(el("div", "stamp"), { textContent: "Bentel panel v" + PANEL_VERSION }));
    this._mountCard(host);
  }

  async _mountCard(host) {
    try {
      await this._ensureCard();
      await this._loadRegistries();
      const card = document.createElement("bentel-absoluta-card");
      this._screens.main._card = card;
      try { if (card.setConfig) card.setConfig({}); } catch (e) { /* card picks its own default */ }
      host.innerHTML = "";
      host.append(card);
      if (this._hass) card.hass = this._cardHass(this._hass);
    } catch (err) {
      host.innerHTML = "";
      host.append(Object.assign(el("div", "note"), {
        textContent: T.cardError + " [" + ((err && err.message) || err) + "]",
      }));
      // eslint-disable-next-line no-console
      console.error("Bentel panel: card not available", err);
    }
  }

  // The card finds its entities through hass.entities / hass.devices. A custom
  // panel may be handed a hass where those registries are not populated yet, so
  // the card would show "no panel configured". Load them once and inject them.
  async _loadRegistries() {
    if (this._reg) return;
    const hass = this._hass;
    const has = (o) => o && Object.keys(o).length > 0;
    if (has(hass && hass.entities) && has(hass && hass.devices)) {
      this._reg = { entities: hass.entities, devices: hass.devices };
      return;
    }
    try {
      const [ents, devs] = await Promise.all([
        hass.callWS({ type: "config/entity_registry/list" }),
        hass.callWS({ type: "config/device_registry/list" }),
      ]);
      const entities = {};
      for (const e of ents || []) entities[e.entity_id] = e;
      const devices = {};
      for (const d of devs || []) devices[d.id] = d;
      this._reg = { entities, devices };
    } catch (err) {
      this._reg = null; // fall back to whatever hass carries
    }
  }

  // Give the card a hass that always has the registries, without touching the
  // real hass (which the rest of Home Assistant shares).
  _cardHass(hass) {
    const has = (o) => o && Object.keys(o).length > 0;
    if (!this._reg || (has(hass.entities) && has(hass.devices))) return hass;
    const reg = this._reg;
    return new Proxy(hass, {
      get(target, prop) {
        if (prop === "entities") return reg.entities;
        if (prop === "devices") return reg.devices;
        const value = target[prop];
        return typeof value === "function" ? value.bind(target) : value;
      },
    });
  }

  // Make sure the card element is defined; it is normally loaded on every
  // dashboard, but a custom panel may render before that, so inject it here too.
  _ensureCard() {
    if (customElements.get("bentel-absoluta-card")) return Promise.resolve();
    if (!this._cardInjected) {
      this._cardInjected = true;
      const s = document.createElement("script");
      s.src = "/bentel_absoluta/bentel-absoluta-card.js";
      document.head.append(s);
    }
    return Promise.race([
      customElements.whenDefined("bentel-absoluta-card"),
      new Promise((_, rej) => setTimeout(() => rej(new Error("card timeout")), 8000)),
    ]);
  }

  _syncMenu() {
    if (this._menuBtn) this._menuBtn.style.display = this._narrow ? "" : "none";
  }

  // ---- backup / restore of the plan and options ----

  _buildBackup() {
    const foot = el("div", "foot");
    const save = el("button");
    save.textContent = T.backup;
    save.addEventListener("click", () => this._exportBackup());
    const file = document.createElement("input");
    file.type = "file";
    file.accept = "application/json,.json";
    file.style.display = "none";
    file.addEventListener("change", () => this._importBackup(file));
    const restore = el("button");
    restore.textContent = T.restore;
    restore.addEventListener("click", () => file.click());
    foot.append(save, restore, file, Object.assign(el("div", "hint"), { textContent: T.backupHint }));
    return foot;
  }

  async _exportBackup() {
    try {
      const data = await this._hass.connection.sendMessagePromise({ type: "bentel_absoluta/backup/export" });
      if (!data || !(data.panels || []).length) return alert(T.noData);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `bentel_absoluta_backup_${stamp}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(a.href);
    } catch (err) {
      alert(String(err && err.message ? err.message : err));
    }
  }

  async _importBackup(file) {
    const f = file.files[0];
    file.value = "";
    if (!f) return;
    try {
      const data = JSON.parse(await f.text());
      const res = await this._hass.connection.sendMessagePromise({
        type: "bentel_absoluta/backup/import",
        data,
      });
      alert(T.restored(res ? res.restored : 0));
    } catch (err) {
      alert(String(err && err.message ? err.message : err));
    }
  }

  _select(id) {
    this._active = id;
    for (const tab of TABS) {
      this._screens[tab.id].hidden = tab.id !== id;
      this._tabBtns[tab.id].setAttribute("aria-selected", String(tab.id === id));
    }
    const tab = TABS.find((t) => t.id === id);
    if (tab && tab.suffix && !this._ready[id]) {
      this._ready[id] = true;
      this._embedAddon(this._screens[id], tab);
    }
  }

  // ---- embed an add-on through its ingress ----

  async _embedAddon(screen, tab) {
    screen.innerHTML = "";
    screen.append(Object.assign(el("div", "note"), { textContent: T.loading }));
    const hass = this._hass;
    if (!hass || !hass.callWS) return this._fail(screen, T.noHassio);
    try {
      // Discover the add-on through the Supervisor proxy over the websocket.
      // This works even where the REST /api/hassio path is not reachable
      // (behind a proxy, or with a long-lived token), unlike callApi.
      const list = await this._sup("/addons");
      const addons = (list && list.addons) || [];
      const found = addons.find((a) => String(a.slug || "").endsWith(tab.suffix));
      if (!found) return this._fail(screen, T.notFound(tab.label));
      const info = await this._sup(`/addons/${found.slug}/info`);
      const url = info && info.ingress_url;
      if (!url) return this._fail(screen, T.notFound(tab.label));
      // Create the ingress session over the websocket and set the cookie by
      // hand. Home Assistant's own ingress view uses the REST endpoint
      // /api/hassio/ingress/session, but that path is not reachable behind some
      // reverse proxies (it returns 401), while the websocket Supervisor proxy
      // is. The iframe then carries the ingress_session cookie we set here.
      await this._newSession();
      const frame = document.createElement("iframe");
      frame.src = url;
      frame.setAttribute("allow", "fullscreen; microphone; camera");
      screen.innerHTML = "";
      screen.append(frame);
    } catch (err) {
      this._fail(screen, T.noHassio);
      // eslint-disable-next-line no-console
      console.error("Bentel panel: could not embed", tab.suffix, err);
    }
  }

  // Call a Supervisor endpoint over the websocket, falling back to the REST
  // proxy if the websocket command is not available.
  async _sup(endpoint, method = "get", data) {
    try {
      const msg = { type: "supervisor/api", endpoint, method };
      if (data !== undefined) msg.data = data;
      return await this._hass.callWS(msg);
    } catch (err) {
      const r = await this._hass.callApi(method.toUpperCase() === "GET" ? "GET" : "POST", "hassio" + endpoint, data);
      return r && r.data;
    }
  }

  async _newSession() {
    try {
      const r = await this._sup("/ingress/session", "post");
      const session = r && r.session;
      if (session) {
        // Set the cookie the iframe needs ourselves (the REST response would
        // normally set it, but that path is blocked behind the proxy).
        document.cookie = "ingress_session=" + session + "; path=/; SameSite=Lax; Secure";
        this._keepAlive(session);
      }
    } catch (err) {
      // The add-on may already have a live session; the iframe will still load.
    }
  }

  _keepAlive(session) {
    if (this._alive) return;
    this._alive = setInterval(() => {
      if (!this.isConnected) { clearInterval(this._alive); this._alive = null; return; }
      this._sup("/ingress/validate_session", "post", { session }).catch(() => {});
    }, 60000);
  }

  _fail(screen, text) {
    screen.innerHTML = "";
    screen.append(Object.assign(el("div", "note"), { textContent: text }));
  }

  disconnectedCallback() {
    if (this._alive) { clearInterval(this._alive); this._alive = null; }
  }
}

function el(tag, cls) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  return e;
}

if (!customElements.get("bentel-panel")) customElements.define("bentel-panel", BentelPanel);
