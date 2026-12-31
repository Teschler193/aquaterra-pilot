// Aquaterra Pilot: own page in the sidebar. One tab per tank: the animated card with all buttons, the warnings
// and the latest logbook entries. Uses the card that the integration already loads.

const PANEL_TEXT = {
  de: { warnings: "Warnungen", none: "Keine Warnungen.", log: "Logbuch (neueste 20)", empty: "Noch keine Einträge.", would: "Steuerung aus: das hätte sie geschaltet", noTank: "Noch kein Becken eingerichtet. Einstellungen → Geräte & Dienste → Integration hinzufügen → Aquaterra Pilot.", control_off: "Die Steuerung ist aus." },
  en: { warnings: "Warnings", none: "No warnings.", log: "Logbook (latest 20)", empty: "No entries yet.", would: "Control off: what it would have switched", noTank: "No tank set up yet. Settings → Devices & services → Add integration → Aquaterra Pilot.", control_off: "Control is off." },
  fr: { warnings: "Avertissements", none: "Aucun avertissement.", log: "Journal (20 derniers)", empty: "Aucune entrée.", would: "Pilotage désactivé : ce qu'il aurait commandé", noTank: "Aucun bac configuré. Paramètres → Appareils et services → Ajouter une intégration → Aquaterra Pilot.", control_off: "Le pilotage est désactivé." },
  nl: { warnings: "Waarschuwingen", none: "Geen waarschuwingen.", log: "Logboek (laatste 20)", empty: "Nog geen vermeldingen.", would: "Besturing uit: dit zou er zijn geschakeld", noTank: "Nog geen bak ingesteld. Instellingen → Apparaten & diensten → Integratie toevoegen → Aquaterra Pilot.", control_off: "De besturing is uit." },
};

class AquaterraPilotPanel extends HTMLElement {
  set hass(hass) {
    this._hass = hass;
    if (!this._started) {
      this._started = true;
      this._build();
      this._loadTanks();
    }
    if (this._card) this._card.hass = hass;
    const mb = this.shadowRoot?.querySelector("ha-menu-button");
    if (mb) mb.hass = hass;
    // the warnings follow the tank's warning sensor, so refresh the side boxes when something changes
    const now = Date.now();
    if (this._tank && now - (this._last || 0) > 5000) {
      this._last = now;
      this._loadOverview();
    }
  }

  set narrow(v) {
    this._narrow = v;
    this.toggleAttribute("narrow", !!v);
    const mb = this.shadowRoot?.querySelector("ha-menu-button");
    if (mb) mb.narrow = v;
  }

  set panel(p) {
    this._panel = p;
  }

  _t() {
    return PANEL_TEXT[(this._hass?.language || "en").toLowerCase().split("-")[0]] || PANEL_TEXT.en;
  }

  _build() {
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        :host{display:block;min-height:100vh;background:var(--primary-background-color);color:var(--primary-text-color);font-family:var(--paper-font-body1_-_font-family, system-ui, sans-serif)}
        header{display:flex;align-items:center;gap:12px;padding:0 16px;height:56px;background:var(--app-header-background-color, var(--primary-color));color:var(--app-header-text-color, #fff)}
        header h1{font-size:20px;font-weight:400;margin:0;flex:1}
        .tabs{display:flex;gap:4px;flex-wrap:wrap}
        .tabs button{background:transparent;border:0;border-bottom:2px solid transparent;color:inherit;font:inherit;padding:16px 10px 14px;cursor:pointer;opacity:.75}
        .tabs button[aria-selected=true]{border-bottom-color:currentColor;opacity:1}
        main{display:grid;grid-template-columns:minmax(0,2fr) minmax(260px,1fr);gap:16px;padding:16px;max-width:1400px;margin:auto}
        :host([narrow]) main{grid-template-columns:1fr}
        .side{display:flex;flex-direction:column;gap:16px}
        .box{background:var(--card-background-color, #fff);border-radius:var(--ha-card-border-radius, 12px);box-shadow:var(--ha-card-box-shadow, none);border:1px solid var(--divider-color, #ddd);padding:12px 16px}
        .box h2{font-size:16px;margin:0 0 8px}
        ul{margin:0;padding-left:18px}
        li{margin:2px 0}
        .muted{color:var(--secondary-text-color)}
        .warn li{color:var(--error-color, #c00)}
        .entry{display:flex;gap:8px}
        .entry time{color:var(--secondary-text-color);white-space:nowrap;font-variant-numeric:tabular-nums}
      </style>
      <header><ha-menu-button></ha-menu-button><h1>Aquaterra</h1><div class="tabs" id="tabs"></div></header>
      <main id="main"></main>`;
    const mb = root.querySelector("ha-menu-button");
    if (mb) {
      mb.hass = this._hass;
      mb.narrow = this._narrow;
    }
  }

  async _loadTanks() {
    try {
      this._tanks = await this._hass.callWS({ type: "aquaterra_pilot/tanks" });
    } catch (e) {
      this._tanks = [];
    }
    const tabs = this.shadowRoot.getElementById("tabs");
    tabs.textContent = "";
    if (!this._tanks.length) {
      this.shadowRoot.getElementById("main").innerHTML = `<div class="box">${this._t().noTank}</div>`;
      return;
    }
    const wanted = new URLSearchParams(location.search).get("tank");
    for (const t of this._tanks) {
      const b = document.createElement("button");
      b.textContent = t.name;
      b.addEventListener("click", () => this._show(t));
      b.dataset.id = t.entry_id;
      tabs.appendChild(b);
    }
    tabs.style.display = this._tanks.length > 1 ? "" : "none";
    this._show(this._tanks.find((t) => t.entry_id === wanted || t.name === wanted) || this._tanks[0]);
  }

  _show(tank) {
    this._tank = tank;
    for (const b of this.shadowRoot.querySelectorAll("#tabs button")) b.setAttribute("aria-selected", b.dataset.id === tank.entry_id ? "true" : "false");
    const main = this.shadowRoot.getElementById("main");
    main.textContent = "";
    const left = document.createElement("div");
    const card = document.createElement("aquaterra-pilot-card");
    try {
      card.setConfig({ tank: tank.entry_id, buttons: "all" });
    } catch (e) {
      /* the card is loaded by the integration; without it only the side boxes show */
    }
    card.hass = this._hass;
    this._card = card;
    left.appendChild(card);
    const side = document.createElement("div");
    side.className = "side";
    side.innerHTML = `<div class="box warn" id="warn"></div><div class="box" id="log"></div>`;
    main.append(left, side);
    this._last = 0;
    this._loadOverview();
  }

  async _loadOverview() {
    const tank = this._tank;
    if (!tank || !this._hass) return;
    let o;
    try {
      o = await this._hass.callWS({ type: "aquaterra_pilot/overview", entry_id: tank.entry_id });
    } catch (e) {
      return;
    }
    if (tank !== this._tank) return;
    const T = this._t();
    const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
    const fmt = (ts) => {
      const d = new Date(ts);
      return isNaN(d) ? "" : d.toLocaleString(this._hass.language || undefined, { dateStyle: "short", timeStyle: "short" });
    };
    const warn = this.shadowRoot.getElementById("warn");
    if (warn) {
      warn.innerHTML = `<h2>${T.warnings}</h2>` + (o.warnings.length ? `<ul>${o.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>` : `<div class="muted">${T.none}</div>`)
        + (o.control ? "" : `<div class="muted">${T.control_off}</div>`);
    }
    const log = this.shadowRoot.getElementById("log");
    if (log) {
      const rows = o.control ? o.entries.map((e) => ({ ts: e.ts, text: e.text ? `${e.label}: ${e.text}` : e.label })) : o.preview_log.map((e) => ({ ts: e.ts, text: e.text }));
      log.innerHTML = `<h2>${o.control ? T.log : T.would}</h2>` + (rows.length
        ? rows.map((r) => `<div class="entry"><time>${esc(fmt(r.ts))}</time><span>${esc(r.text)}</span></div>`).join("")
        : `<div class="muted">${T.empty}</div>`);
    }
  }
}

if (!customElements.get("aquaterra-pilot-panel")) customElements.define("aquaterra-pilot-panel", AquaterraPilotPanel);
