// Aquaterra Pilot: the page in the sidebar as a normal, editable dashboard.
// - dashboard strategy: builds one view per tank (animated card, warnings, logbook) until somebody takes control
// - two cards for it, which also work on every other dashboard: warnings and latest logbook entries

const DASH_TEXT = {
  de: { warnings: "Warnungen", none: "Keine Warnungen.", log: "Logbuch", empty: "Noch keine Einträge.", would: "Steuerung aus: das hätte sie geschaltet", control_off: "Die Steuerung ist aus.", noTank: "Noch kein Becken eingerichtet. Einstellungen → Geräte & Dienste → Integration hinzufügen → Aquaterra Pilot.", missing: "Becken nicht gefunden. Bitte in der Karte neu auswählen.", tank: "Becken", title: "Titel (leer = automatisch)", count: "Anzahl Einträge", warnName: "Aquaterra Warnungen", warnDesc: "Aktuelle Warnungen eines Beckens.", logName: "Aquaterra Logbuch", logDesc: "Neueste Logbuch-Einträge eines Beckens." },
  en: { warnings: "Warnings", none: "No warnings.", log: "Logbook", empty: "No entries yet.", would: "Control off: what it would have switched", control_off: "Control is off.", noTank: "No tank set up yet. Settings → Devices & services → Add integration → Aquaterra Pilot.", missing: "Tank not found. Please choose it again in the card.", tank: "Tank", title: "Title (empty = automatic)", count: "Number of entries", warnName: "Aquaterra warnings", warnDesc: "Current warnings of a tank.", logName: "Aquaterra logbook", logDesc: "Latest logbook entries of a tank." },
  fr: { warnings: "Avertissements", none: "Aucun avertissement.", log: "Journal", empty: "Aucune entrée.", would: "Pilotage désactivé : ce qu'il aurait commandé", control_off: "Le pilotage est désactivé.", noTank: "Aucun bac configuré. Paramètres → Appareils et services → Ajouter une intégration → Aquaterra Pilot.", missing: "Bac introuvable. Veuillez le choisir de nouveau dans la carte.", tank: "Bac", title: "Titre (vide = automatique)", count: "Nombre d'entrées", warnName: "Avertissements Aquaterra", warnDesc: "Avertissements actuels d'un bac.", logName: "Journal Aquaterra", logDesc: "Dernières entrées du journal d'un bac." },
  nl: { warnings: "Waarschuwingen", none: "Geen waarschuwingen.", log: "Logboek", empty: "Nog geen vermeldingen.", would: "Besturing uit: dit zou er zijn geschakeld", control_off: "De besturing is uit.", noTank: "Nog geen bak ingesteld. Instellingen → Apparaten & diensten → Integratie toevoegen → Aquaterra Pilot.", missing: "Bak niet gevonden. Kies hem opnieuw in de kaart.", tank: "Bak", title: "Titel (leeg = automatisch)", count: "Aantal vermeldingen", warnName: "Aquaterra waarschuwingen", warnDesc: "Actuele waarschuwingen van een bak.", logName: "Aquaterra logboek", logDesc: "Laatste logboekvermeldingen van een bak." },
};
const dashText = (hass) => DASH_TEXT[(hass?.language || navigator.language || "en").toLowerCase().split("-")[0]] || DASH_TEXT.en;

const REFRESH_MS = 5000;
const fetchTanks = (hass) => hass.callWS({ type: "aquaterra_pilot/tanks" });

// Both cards of a tank show parts of the same answer: ask once per refresh, not once per card.
const overviews = new Map();
function fetchOverview(hass, entryId) {
  const hit = overviews.get(entryId);
  if (hit && Date.now() - hit.at < REFRESH_MS - 500) return hit.answer;
  const answer = hass.callWS({ type: "aquaterra_pilot/overview", entry_id: entryId });
  overviews.set(entryId, { at: Date.now(), answer });
  answer.catch(() => overviews.delete(entryId));
  return answer;
}

class AquaterraOverviewCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._entryId = null;
    this._last = 0;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" }).innerHTML = `
        <style>
          :host{display:block}
          ha-card{padding:12px 16px;height:100%;box-sizing:border-box;overflow:auto}
          h2{font-size:16px;font-weight:500;margin:0 0 8px}
          ul{margin:0;padding-left:18px;color:var(--error-color,#c00)}
          li{margin:2px 0}
          .muted{color:var(--secondary-text-color)}
          .entry{display:flex;gap:8px;margin:2px 0}
          .entry time{color:var(--secondary-text-color);white-space:nowrap;font-variant-numeric:tabular-nums}
        </style>
        <ha-card><h2></h2><div id="body"></div></ha-card>`;
    }
    if (this._hass) this._refresh();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._config && Date.now() - (this._last || 0) >= REFRESH_MS) this._refresh();
  }

  async _refresh() {
    this._last = Date.now();
    const config = this._config;
    let overview = null;
    try {
      if (!this._entryId) {
        const tanks = await fetchTanks(this._hass);
        const want = config.tank;
        const tank = want ? tanks.find((t) => t.entry_id === want || t.name === want) : tanks[0];
        if (config !== this._config) return;
        if (!tank) {
          this._draw(null, want ? dashText(this._hass).missing : dashText(this._hass).noTank);
          return;
        }
        this._entryId = tank.entry_id;
      }
      overview = await fetchOverview(this._hass, this._entryId);
    } catch (e) {
      return; // connection lost or the tank is restarting: keep what is shown, the next refresh tries again
    }
    if (config === this._config) this._draw(overview);
  }

  _draw(overview, message) {
    const T = dashText(this._hass);
    this.shadowRoot.querySelector("h2").textContent = this._config.title || this._title(T, overview);
    const body = this.shadowRoot.getElementById("body");
    body.textContent = "";
    if (message) body.append(this._muted(message));
    else body.append(...this._rows(T, overview));
  }

  _muted(text) {
    const div = document.createElement("div");
    div.className = "muted";
    div.textContent = text;
    return div;
  }

  getCardSize() {
    return 3;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }
}

class AquaterraWarningsCard extends AquaterraOverviewCard {
  static getStubConfig() {
    return {};
  }

  static getConfigElement() {
    return document.createElement("aquaterra-pilot-overview-editor");
  }

  _title(T) {
    return T.warnings;
  }

  _rows(T, o) {
    const rows = [];
    if (o.warnings.length) {
      const ul = document.createElement("ul");
      for (const w of o.warnings) ul.appendChild(document.createElement("li")).textContent = w;
      rows.push(ul);
    } else rows.push(this._muted(T.none));
    if (!o.control) rows.push(this._muted(T.control_off));
    return rows;
  }
}

class AquaterraLogbookCard extends AquaterraOverviewCard {
  static getStubConfig() {
    return { count: 20 };
  }

  static getConfigElement() {
    const editor = document.createElement("aquaterra-pilot-overview-editor");
    editor.withCount = true;
    return editor;
  }

  _title(T, o) {
    return o && !o.control ? T.would : T.log;
  }

  _rows(T, o) {
    const entries = (o.control ? o.entries : o.preview_log).slice(0, Number(this._config.count) || 20);
    if (!entries.length) return [this._muted(T.empty)];
    return entries.map((e) => {
      const row = document.createElement("div");
      row.className = "entry";
      const when = new Date(e.ts);
      const time = document.createElement("time");
      time.textContent = isNaN(when) ? "" : when.toLocaleString(this._hass.language || undefined, { dateStyle: "short", timeStyle: "short" });
      const text = document.createElement("span");
      text.textContent = o.control && e.label ? (e.text ? `${e.label}: ${e.text}` : e.label) : e.text;
      row.append(time, text);
      return row;
    });
  }
}

class AquaterraOverviewEditor extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._draw();
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._asked) {
      this._asked = true;
      fetchTanks(hass).then((tanks) => {
        this._tanks = tanks;
        this._draw();
      }, () => {});
    }
    this._draw();
  }

  _draw() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (item) => dashText(this._hass)[item.name] || item.name;
      this._form.addEventListener("value-changed", (ev) => {
        const config = { ...this._config, ...ev.detail.value };
        for (const k of Object.keys(config)) if (config[k] === "" || config[k] == null) delete config[k];
        this._config = config;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = [
      { name: "tank", selector: { select: { mode: "dropdown", options: (this._tanks || []).map((t) => ({ value: t.entry_id, label: t.name })) } } },
      { name: "title", selector: { text: {} } },
      ...(this.withCount ? [{ name: "count", selector: { number: { min: 1, max: 20, mode: "box" } } }] : []),
    ];
    this._form.data = this._config;
  }
}

const slug = (s) => s.toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

class AquaterraDashboardStrategy extends HTMLElement {
  static noEditor = true;

  static async generate(config, hass) {
    const tanks = await fetchTanks(hass);
    if (!tanks.length) {
      return { views: [{ title: "Aquaterra", cards: [{ type: "markdown", content: dashText(hass).noTank }] }] };
    }
    const used = new Set();
    return {
      views: tanks.map((t) => {
        // a path of digits only would be read as the position of the view
        let path = slug(t.name);
        if (!path || /^\d+$/.test(path) || used.has(path)) path = `tank-${t.entry_id.toLowerCase()}`;
        used.add(path);
        const full = { grid_options: { columns: "full" } };
        return {
          type: "sections",
          title: t.name,
          path,
          max_columns: 3,
          sections: [
            { type: "grid", column_span: 2, cards: [{ type: "custom:aquaterra-pilot-card", tank: t.entry_id, buttons: "all", ...full }] },
            { type: "grid", cards: [
              { type: "custom:aquaterra-pilot-warnings-card", tank: t.entry_id, ...full },
              { type: "custom:aquaterra-pilot-logbook-card", tank: t.entry_id, count: 20, ...full },
            ] },
          ],
        };
      }),
    };
  }
}

const define = (tag, cls) => customElements.get(tag) || customElements.define(tag, cls);
define("aquaterra-pilot-overview-editor", AquaterraOverviewEditor);
define("aquaterra-pilot-warnings-card", AquaterraWarningsCard);
define("aquaterra-pilot-logbook-card", AquaterraLogbookCard);
define("ll-strategy-dashboard-aquaterra-pilot", AquaterraDashboardStrategy);

window.customCards = window.customCards || [];
window.customCards.push(
  { type: "aquaterra-pilot-warnings-card", name: dashText().warnName, description: dashText().warnDesc },
  { type: "aquaterra-pilot-logbook-card", name: dashText().logName, description: dashText().logDesc },
);
