"""Build the Lovelace card from the preview scene (docs/preview/paludarium.html).

Usage: python3 tools/build_card.py
The scene SVG and its CSS are taken from the preview so design and card never drift apart.
"""
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
src = (root / "docs/preview/paludarium.html").read_text()

svg = src[src.index('<svg id="s"'):src.index("</svg>") + 6]
svg = svg.replace('<svg id="s"', '<svg id="scene"', 1)
# wider invisible tap areas: the lamp is a thin line, the pump includes the filter box
_lamp = '<path id="lampy" d="M144 208 C146 98 244 88 440 80 C636 76 796 108 816 208"'
assert _lamp in svg
svg = svg.replace(_lamp, '<path id="lamphit" d="M144 208 C146 98 244 88 440 80 C636 76 796 108 816 208" fill="none" stroke="#000" stroke-opacity="0" stroke-width="70" stroke-linecap="round" pointer-events="stroke"/>' + _lamp, 1)
# finger-sized tap areas (touch panels, tablets): invisible rects inside the device groups
_HIT = '<rect x="%d" y="%d" width="%d" height="%d" fill="#000" fill-opacity="0"/>'
for _g, _box in (('<g id="heaterg">', (774, 312, 100, 128)), ('<g id="filterbox">', (384, 468, 124, 92)),
                 ('<g id="airunit">', (548, 430, 104, 104)), ('<g id="fanunit">', (676, 224, 78, 78))):
    assert _g in svg
    svg = svg.replace(_g, _g + _HIT % _box, 1)
for _d in ('<rect x="100" y="228" width="760" height="212" rx="4" fill="none"',):
    assert _d in svg
    svg = svg.replace(_d, _d.replace('<rect ', '<rect pointer-events="none" '))
# glass reflections and lid lie over the fan and the tank: let taps pass through them
for _d in ('<path d="M130 240 ', '<path d="M205 240 ', '<path d="M700 240 ', '<path d="M84 222 '):
    assert _d in svg
    svg = svg.replace(_d, _d.replace('<path ', '<path pointer-events="none" '), 1)
svg = svg.replace('<text x="32" y="44" fill="#9fe0d0">Wasser 23,8 °C</text>', '<text id="tw" x="32" y="44" fill="#9fe0d0"></text>')
svg = svg.replace('<text x="32" y="68" fill="#ffc890">Luft 83 % · 21,5 °C</text>',
                  '<text id="th" x="32" y="68" fill="#ffc890"><tspan id="thh" class="val"></tspan><tspan id="thsep"> · </tspan><tspan id="tha" class="val"></tspan></text>'
                  '<text id="twv" x="32" y="86" fill="#c8e6a0" font-size="11" font-weight="500" opacity=".85"></text>')
svg = svg.replace('<rect x="20" y="20" width="160" height="62" rx="8"', '<rect id="infobox" x="20" y="20" width="160" height="62" rx="8"', 1)
svg = svg.replace('<text id="tw" x="32" y="44"', '<text id="tw" class="val" x="32" y="44"', 1)
assert 'id="tw"' in svg and 'id="thh"' in svg and 'id="infobox"' in svg

css = src[src.index("<style>") + 7:src.index("</style>")]
# keep only scene related rules (drop page/body/buttons)
keep = []
for rule in re.findall(r"[^{}]+\{[^{}]*\}|@keyframes[^{]+\{(?:[^{}]*\{[^{}]*\})+[^{}]*\}|@media[^{]+\{(?:[^{}]*\{[^{}]*\})+\}", css):
    r = rule.strip()
    if r.startswith((":root", "*", "body", "h1", "p{", ".wrap", ".ctl")):
        continue
    keep.append(r)
css = "\n".join(keep)
css += "\nsvg{width:100%;height:auto;display:block}\nha-card{overflow:hidden}\n.tap{cursor:pointer}\n#nightsky,#nightdim,#lampglow,#lampbeam,#heatwave,#airinside{pointer-events:none}\n.ctl{display:flex;flex-wrap:wrap;gap:8px;padding:12px}\n.ctl button{border:0;border-radius:999px;padding:9px 16px;background:var(--secondary-background-color,#333);color:var(--primary-text-color,#eee);font:inherit;cursor:pointer}\n.ctl button[aria-pressed=true]{background:var(--primary-color,#f4a);color:var(--text-primary-color,#222);font-weight:700}\n.ctl button.ctrl{outline:2px solid var(--primary-color,#f4a)}\n.hint{padding:0 14px 12px;font-size:13px;opacity:.75}\n.hint:empty{display:none}\n.lbmask{position:absolute;inset:0;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;z-index:5}\n.lb{width:min(560px,94%);max-height:90%;overflow:auto;background:var(--card-background-color,#222);color:var(--primary-text-color,#eee);border-radius:12px;padding:14px}\n.lb h3{margin:0 0 8px;display:flex;justify-content:space-between;align-items:center}\n.lb .row{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}\n.lb button{border:0;border-radius:999px;padding:8px 14px;background:var(--secondary-background-color,#333);color:inherit;font:inherit;cursor:pointer}\n.lb input{font:inherit;padding:6px 8px;border-radius:8px;border:1px solid var(--divider-color,#555);background:transparent;color:inherit;width:90px}\n.lb input.txt{width:100%;box-sizing:border-box}\n.lb ul{list-style:none;margin:8px 0 0;padding:0}\n.lb li{padding:6px 0;border-top:1px solid var(--divider-color,#444);font-size:14px}\n.lb li small{opacity:.7;display:block}\n.lb select{font:inherit;padding:6px 8px;border-radius:8px;border:1px solid var(--divider-color,#555);background:transparent;color:inherit;max-width:100%}\n.val{cursor:pointer}\n.val:hover{text-decoration:underline}\n.lb li{display:flex;gap:8px;align-items:flex-start}\n.lb li .tx{flex:1}\n.lb li .act{display:flex;gap:4px}\n.lb li .act button{padding:4px 10px;font-size:13px}\n.lb li .act button.warn{background:var(--error-color,#c33);color:#fff}\n.lb .chart{width:100%;height:auto;display:block;margin:6px 0;background:none}\n.lb label{display:flex;flex-direction:column;font-size:12px;opacity:.9}\n.lb button.warn{background:var(--error-color,#c33);color:#fff}\n.lb.confirm{max-width:360px}\n.lb .chips button[aria-pressed=true]{background:var(--primary-color,#f4a);color:var(--text-primary-color,#222);font-weight:700}\n"

js = r"""/* Aquaterra Pilot card - generated by tools/build_card.py, do not edit by hand. */
const CSS = `__CSS__`;
const SVG = `__SVG__`;

const WV_LABEL = { gh: "GH", kh: "KH", ph: "pH", no2: "NO\u2082", no3: "NO\u2083", nh4: "NH\u2084", po4: "PO\u2084", fe: "Fe", co2: "CO\u2082", conductivity: "\u00b5S" };

const ON = (s) => s === "on" || s === "heat" || s === "heating" || s === "playing";

class AquaterraPilotCard extends HTMLElement {
  // Effective config: what was set up in the integration, overridden by anything typed into the card.
  _cfg() {
    const explicit = {};
    for (const [k, v] of Object.entries(this._config || {})) if (v !== "" && v != null) explicit[k] = v;
    return { ...(this._auto || {}), ...explicit };
  }

  async _loadAuto() {
    if (this._autoRequested || !this._hass?.callWS) return;
    this._autoRequested = true;
    try {
      window.__aquaterraTanks = window.__aquaterraTanks || this._hass.callWS({ type: "aquaterra_pilot/tanks" });
      const tanks = await window.__aquaterraTanks;
      const want = this._config.tank;
      const tank = (want && tanks.find((t) => t.name === want || t.entry_id === want)) || tanks[0];
      this._auto = tank ? tank.entities : {};
      this._autoTank = !!tank;
      this._entryId = tank ? tank.entry_id : null;
      if (this.shadowRoot) this._render();
    } catch (e) {
      window.__aquaterraTanks = undefined;
      this._auto = {};
    }
  }

  setConfig(config) {
    this._config = { night: "auto", ...config };
    this.style.display = "block";
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card>${SVG}<div class="ctl" id="ctl"></div><div class="hint" id="hint"></div></ha-card>`;
      this._bindTaps();
    }
  }

  static getStubConfig() {
    return { type: "custom:aquaterra-pilot-card" };
  }

  static getConfigElement() {
    return document.createElement("aquaterra-pilot-editor");
  }

  getCardSize() {
    return 6;
  }

  // Sections view: fill the whole section width, height follows the picture.
  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  set hass(hass) {
    this._hass = hass;
    this._loadAuto();
    if (this.shadowRoot) this._render();
  }

  _state(key) {
    const id = this._cfg()[key];
    if (!id || !this._hass) return undefined;
    const st = this._hass.states[id];
    return st ? st.state : undefined;
  }

  _num(key) {
    const v = parseFloat(this._state(key));
    return Number.isFinite(v) ? v : null;
  }

  _fmt(v, digits = 1) {
    if (v === null) return "–";
    return v.toLocaleString(this._hass?.language || "de", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  }

  _q(id) {
    return this.shadowRoot.getElementById(id);
  }

  _render() {
    const c = this._cfg();
    const configured = (k) => !!c[k];
    const ls = this._state("light");
    // a lamp that is unreachable because its own socket is off counts as off, unless the socket itself is on
    const lamp = ON(ls) || ((ls === undefined || ls === "unavailable" || ls === "unknown") && ON(this._state("light_socket")));
    const pump = configured("pump") ? ON(this._state("pump")) : true;
    const heat = ON(this._state("heater"));
    const fog = ON(this._state("mister"));

    this._q("lampglow").style.opacity = lamp ? 1 : 0;
    this._q("lampbeam").style.opacity = lamp ? 1 : 0;
    this._q("lampy").setAttribute("stroke", lamp ? "#fff3d0" : "#6b4a3a");
    this._q("heat").style.opacity = heat ? 1 : 0.2;
    this._q("heatwave").style.opacity = heat ? 0.7 : 0;
    this._q("fogs").style.opacity = fog ? 1 : 0;
    this._q("pipes").classList.toggle("off", !pump);

    // Show only what was set up. Without any configuration (demo / stub preview) show everything.
    const anyCfg = !!this._autoTank || ["light", "pump", "heater", "mister", "fan", "air_pump"].some(configured);
    const show = (k) => !anyCfg || configured(k);
    const vis = (id, on) => {
      const el = this._q(id);
      if (el) el.style.display = on ? "" : "none";
    };
    const air = configured("air_pump") ? ON(this._state("air_pump")) : true;
    const fan = configured("fan") ? ON(this._state("fan")) : true;
    vis("filterbox", show("pump"));
    vis("pipes", show("pump"));
    vis("heaterg", show("heater"));
    vis("fogs", show("mister"));
    vis("airunit", show("air_pump"));
    vis("airinside", show("air_pump"));
    vis("fanunit", show("fan"));
    this._q("airunit").classList.toggle("off", !air);
    this._q("airinside").classList.toggle("off", !air);
    this._q("airled").setAttribute("fill", air ? "#7fe8a8" : "#6a6a78");
    this._q("fanunit").classList.toggle("off", !fan);

    this._controls();
    const nightOpt = this._config.night || "auto";
    const sunState = this._hass?.states?.["sun.sun"]?.state;
    const h = new Date().getHours();
    const night = nightOpt === "on" || (nightOpt === "auto" && (sunState ? sunState === "below_horizon" : h >= 21 || h < 6));
    this._q("nightsky").style.opacity = night ? 1 : 0;
    this._q("nightdim").style.opacity = night ? 0.5 : 0;

    const tw = this._num("water_temp");
    const ta = this._num("air_temp");
    const hu = this._num("humidity");
    const de = (this._hass?.language || "en").startsWith("de");
    this._q("tw").textContent = `${de ? "Wasser" : "Water"} ${this._fmt(tw)} °C`;
    this._q("thh").textContent = `${de ? "Luft" : "Air"} ${this._fmt(hu, 0)} %`;
    this._q("tha").textContent = `${this._fmt(ta)} °C`;
    this._renderWaterValues();
  }

  // Water values (GH, KH, pH, ...) from the integration's sensors: third line of the info box.
  _renderWaterValues() {
    const c = this._cfg();
    // water_values in the card config: which values show here (the rest only in the logbook); not set = all
    const pick = Array.isArray(this._config.water_values) ? this._config.water_values : null;
    const keys = Object.keys(c).filter((k) => k.startsWith("wv_") && (!pick || pick.includes(k.slice(3))));
    const line = this._q("twv");
    const box = this._q("infobox");
    if (!line || !box) return;
    const parts = keys.map((k) => {
      const v = this._num(k);
      const key = k.slice(3);
      return [key, `${WV_LABEL[key] || key.toUpperCase()} ${v === null ? "\u2013" : v.toLocaleString(this._hass?.language || "de", { maximumFractionDigits: 2 })}`];
    });
    const sig = JSON.stringify(parts);
    if (sig !== this._wvSig) {
      this._wvSig = sig;
      line.textContent = "";
      const NS = "http://www.w3.org/2000/svg";
      parts.forEach(([key, text], i) => {
        if (i) {
          const sep = document.createElementNS(NS, "tspan");
          sep.textContent = " \u00b7 ";
          line.append(sep);
        }
        const t = document.createElementNS(NS, "tspan");
        t.textContent = text;
        t.setAttribute("class", "val");
        t.addEventListener("click", (ev) => {
          ev.stopPropagation();
          this._openHistory(key);
        });
        line.append(t);
      });
    }
    line.style.display = parts.length ? "" : "none";
    box.setAttribute("height", parts.length ? "76" : "62");
    let w = 160;
    for (const id of ["tw", "th", "twv"]) {
      const n = this._q(id);
      try {
        if (n && n.style.display !== "none" && n.getComputedTextLength) w = Math.max(w, n.getComputedTextLength() + 26);
      } catch (e) {
        /* not rendered yet */
      }
    }
    box.setAttribute("width", String(Math.ceil(w)));
  }

  // Home Assistant's own dialog for an entity: history and, for sensors with a state class, long-term statistics.
  _moreInfo(key) {
    const id = this._cfg()[key];
    if (!id) return;
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: id }, bubbles: true, composed: true }));
  }

  // buttons below the scene: compact (default), all, none; show_controls: false from older versions = none
  _buttons() {
    const b = this._config.buttons;
    if (b === "all" || b === "none" || b === "compact") return b;
    return this._config.show_controls === false ? "none" : "compact";
  }

  // tapping a device in the scene switches it (default on; tap: false turns it off)
  _tapOn() {
    return this._config.tap !== false;
  }

  // the light comes from the tank's setup (not overridden in the card): the tank switches it
  _lightByTank() {
    if (!this._entryId || !this._auto?.light) return false;
    const own = this._config?.light;
    return !own || own === this._auto.light;
  }

  // the light is switched by hand ("on" / "off") or was changed outside the integration ("hand")
  _lightManual() {
    const id = this._cfg().light_phase;
    const st = id && this._hass ? this._hass.states[id] : null;
    return st?.attributes?.manual || null;
  }

  _toggle(key, id) {
    if (!this._hass) return;
    const st = this._hass.states[id]?.state;
    // life support (filter pump, heater, air pump): ask before switching off, a stray tap must not stop them
    if (["pump", "heater", "air_pump"].includes(key) && st && !["off", "unavailable", "unknown"].includes(st) && this._config.confirm_off !== false) {
      this._confirmOff(key, id);
      return;
    }
    this._hass.callService("homeassistant", "toggle", { entity_id: id });
  }

  _confirmOff(key, id) {
    const de = (this._hass?.language || "en").startsWith("de");
    const name = (de ? { pump: "die Filterpumpe", heater: "die Heizung", air_pump: "die Luftpumpe" } : { pump: "the filter pump", heater: "the heater", air_pump: "the air pump" })[key];
    const mask = this._mask();
    mask.textContent = "";
    const panel = document.createElement("div");
    panel.className = "lb confirm";
    const h = document.createElement("h3");
    h.textContent = de ? `${name.charAt(0).toUpperCase() + name.slice(1)} ausschalten?` : `Switch off ${name}?`;
    const p = document.createElement("p");
    p.textContent = de ? "Sie bleibt aus, bis sie wieder eingeschaltet wird oder der Zeitplan sie einschaltet." : "It stays off until it is switched on again or the schedule switches it on.";
    const row = document.createElement("div");
    row.className = "row";
    const no = document.createElement("button");
    no.textContent = de ? "Abbrechen" : "Cancel";
    no.addEventListener("click", () => mask.remove());
    const yes = document.createElement("button");
    yes.className = "warn";
    yes.textContent = de ? "Ausschalten" : "Switch off";
    yes.addEventListener("click", () => {
      mask.remove();
      this._hass.callService("homeassistant", "turn_off", { entity_id: id });
    });
    row.append(no, yes);
    panel.append(h, p, row);
    mask.append(panel);
  }

  _controls() {
    const box = this._q("ctl");
    if (!box) return;
    const c = this._cfg();
    const de = (this._hass?.language || "en").startsWith("de");
    const names = de
      ? { control: "Steuerung", light: "Licht", pump: "Pumpe", air_pump: "Luftpumpe", fan: "L\u00fcfter", heater: "Heizung", mister: "Nebler" }
      : { control: "Automation", light: "Light", pump: "Pump", air_pump: "Air pump", fan: "Fan", heater: "Heater", mister: "Mister" };
    const mode = this._buttons();
    const has = (k) => c[k] || (k === "light" && c.light_socket);
    // compact: the scene is tapped to switch; below it only Control, the way back to the schedule and the logbook
    const keys = (mode === "all" ? ["control", "light", "pump", "air_pump", "fan", "heater", "mister"] : mode === "compact" ? ["control"] : []).filter(has);
    const sig = keys.join(",") + mode + (this._entryId || "");
    if (this._ctlSig !== sig) {
      this._ctlSig = sig;
      box.textContent = "";
      box.style.display = mode === "none" ? "none" : "";
      for (const k of keys) {
        const b = document.createElement("button");
        b.dataset.k = k;
        b.textContent = names[k];
        if (k === "control") b.className = "ctrl";
        b.addEventListener("click", () => {
          let id = this._cfg()[k];
          if (k === "light" && this._lightByTank()) {
            // the tank switches its light itself: day colour, socket first, and back to the schedule later
            this._hass.callService("aquaterra_pilot", "light_toggle", { entry_id: this._entryId });
            return;
          }
          if (k === "light") {
            const ls = this._hass.states[c.light]?.state;
            id = c.light && ls && ls !== "unavailable" && ls !== "unknown" ? c.light : c.light_socket || c.light;
          }
          if (id) this._toggle(k, id);
        });
        box.appendChild(b);
      }
      if (mode !== "none" && has("light") && this._entryId) {
        const rb = document.createElement("button");
        rb.dataset.k = "resume";
        rb.textContent = de ? "Licht: Zeitplan" : "Light: schedule";
        rb.title = de ? "Licht wieder nach Zeitplan" : "Light back to the schedule";
        rb.style.display = "none";
        rb.addEventListener("click", () => this._hass.callService("aquaterra_pilot", "light_resume", { entry_id: this._entryId }));
        box.appendChild(rb);
      }
      if (this._entryId && mode !== "none") {
        const lb = document.createElement("button");
        lb.dataset.k = "logbook";
        lb.textContent = de ? "Logbuch" : "Logbook";
        lb.addEventListener("click", () => this._openLog());
        box.appendChild(lb);
        box.style.display = "";
      }
    }
    const manual = this._lightManual();
    const hint = this._q("hint");
    if (hint) {
      const cs = this._state("control");
      hint.textContent = mode === "none" ? ""
        : c.control && this._state("control") === "off"
          ? (de ? "Die Steuerung ist aus \u2013 es wird nichts automatisch geschaltet. Das Logbuch zeigt, was sie geschaltet h\u00e4tte." : "Control is off \u2013 nothing is switched automatically. The logbook shows what it would have switched.")
          : manual
            ? (de ? "Licht von Hand geschaltet \u2013 \u201eLicht: Zeitplan\u201c folgt wieder dem Zeitplan." : "Light switched by hand \u2013 \u201cLight: schedule\u201d follows the schedule again.")
            : "";
    }
    for (const b of box.querySelectorAll("button")) {
      const k = b.dataset.k;
      if (k === "logbook") continue;
      if (k === "resume") {
        b.style.display = manual ? "" : "none";
        continue;
      }
      const st = k === "light" ? (this._state("light") !== undefined ? this._state("light") : this._state("light_socket")) : this._state(k);
      b.setAttribute("aria-pressed", ON(st) ? "true" : "false");
    }
  }

  async _openLog() {
    if (!this._entryId || !this._hass) return;
    this._mask();
    await this._logLoad();
  }

  _mask() {
    let mask = this._q("lbmask");
    if (!mask) {
      mask = document.createElement("div");
      mask.className = "lbmask";
      mask.id = "lbmask";
      mask.addEventListener("click", (e) => {
        if (e.target === mask) mask.remove();
      });
      this.shadowRoot.querySelector("ha-card").appendChild(mask);
    }
    return mask;
  }

  async _openHistory(key) {
    if (!this._entryId || !this._hass) return;
    this._histKey = key;
    this._mask();
    await this._histLoad();
  }

  // Long-term history of the water values, drawn from the logbook (all tests, corrected values only).
  async _histLoad() {
    const mask = this._q("lbmask");
    if (!mask) return;
    const lang = this._hass?.language || "de";
    const de = lang.startsWith("de");
    let info;
    try {
      info = await this._hass.callWS({ type: "aquaterra_pilot/water_history", entry_id: this._entryId });
    } catch (e) {
      info = { values: [], units: {}, tests: [] };
    }
    const values = info.values || [];
    const key = values.includes(this._histKey) ? this._histKey : values[0];
    const unit = (info.units || {})[key] || "";
    const lab = (k) => WV_LABEL[k] || k.toUpperCase();
    const el = (tag, props = {}, kids = []) => {
      const n = document.createElement(tag);
      Object.assign(n, props);
      for (const k of kids) n.append(k);
      return n;
    };
    const num = (v) => v.toLocaleString(lang, { maximumFractionDigits: 2 });
    const day = (iso) => new Date(iso).toLocaleDateString(lang, { dateStyle: "short" });
    const panel = el("div", { className: "lb" });
    const close = el("button", { textContent: "\u2715" });
    close.addEventListener("click", () => mask.remove());
    panel.append(el("h3", {}, [el("span", { textContent: de ? "Wasserwerte \u2013 Verlauf" : "Water values \u2013 history" }), close]));
    const chips = el("div", { className: "row chips" });
    for (const v of values) {
      const b = el("button", { textContent: lab(v) });
      b.setAttribute("aria-pressed", v === key ? "true" : "false");
      b.addEventListener("click", () => {
        this._histKey = v;
        this._histLoad();
      });
      chips.append(b);
    }
    panel.append(chips);
    const pts = (info.tests || [])
      .filter((t) => typeof (t.data || {})[key] === "number")
      .map((t) => ({ t: new Date(t.ts).getTime(), v: t.data[key], ts: t.ts }));
    if (!pts.length) {
      panel.append(el("p", { textContent: de ? "Noch keine Messungen f\u00fcr diesen Wert. Eintragen im Logbuch." : "No tests for this value yet. Enter them in the logbook." }));
    } else {
      const NS = "http://www.w3.org/2000/svg";
      const W = 520, H = 200, L = 46, R = 14, TOP = 12, B = 26;
      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
      svg.setAttribute("class", "chart");
      const mk = (tag, attrs, text) => {
        const n = document.createElementNS(NS, tag);
        for (const [a, v] of Object.entries(attrs)) n.setAttribute(a, String(v));
        if (text !== undefined) n.textContent = text;
        svg.append(n);
        return n;
      };
      let lo = Math.min(...pts.map((p) => p.v)), hi = Math.max(...pts.map((p) => p.v));
      if (hi === lo) {
        lo -= 1;
        hi += 1;
      } else {
        const pad = (hi - lo) * 0.12;
        lo -= pad;
        hi += pad;
      }
      if (lo < 0 && Math.min(...pts.map((p) => p.v)) >= 0) lo = 0;
      const t0 = pts[0].t, t1 = pts[pts.length - 1].t;
      const x = (t) => (t1 === t0 ? (L + W - R) / 2 : L + ((t - t0) / (t1 - t0)) * (W - L - R));
      const y = (v) => TOP + (1 - (v - lo) / (hi - lo)) * (H - TOP - B);
      const fg = "currentColor";
      for (const v of [lo, (lo + hi) / 2, hi]) {
        mk("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: fg, "stroke-opacity": 0.15 });
        mk("text", { x: L - 6, y: y(v) + 4, "text-anchor": "end", "font-size": 11, fill: fg, "fill-opacity": 0.7 }, num(Math.round(v * 100) / 100));
      }
      mk("text", { x: L, y: H - 6, "font-size": 11, fill: fg, "fill-opacity": 0.7 }, day(pts[0].ts));
      if (t1 !== t0) mk("text", { x: W - R, y: H - 6, "text-anchor": "end", "font-size": 11, fill: fg, "fill-opacity": 0.7 }, day(pts[pts.length - 1].ts));
      if (pts.length > 1) mk("polyline", { points: pts.map((p) => `${x(p.t)},${y(p.v)}`).join(" "), fill: "none", stroke: "var(--primary-color,#f4a)", "stroke-width": 2.5, "stroke-linejoin": "round" });
      for (const p of pts) {
        const c = mk("circle", { cx: x(p.t), cy: y(p.v), r: 4, fill: "var(--primary-color,#f4a)" });
        const tt = document.createElementNS(NS, "title");
        tt.textContent = `${day(p.ts)}: ${num(p.v)} ${unit}`;
        c.append(tt);
      }
      panel.append(svg);
      const vs = pts.map((p) => p.v);
      const last = pts[pts.length - 1];
      panel.append(el("small", { textContent: de
        ? `Zuletzt ${num(last.v)} ${unit} (${day(last.ts)}) \u00b7 min ${num(Math.min(...vs))} \u00b7 max ${num(Math.max(...vs))} \u00b7 ${pts.length} Messungen`
        : `Last ${num(last.v)} ${unit} (${day(last.ts)}) \u00b7 min ${num(Math.min(...vs))} \u00b7 max ${num(Math.max(...vs))} \u00b7 ${pts.length} tests` }));
      const ul = el("ul");
      for (const p of [...pts].reverse()) ul.append(el("li", { textContent: `${day(p.ts)}: ${lab(key)} ${num(p.v)} ${unit}` }));
      panel.append(ul);
    }
    const row = el("div", { className: "row" });
    const lb = el("button", { textContent: de ? "Im Logbuch korrigieren" : "Correct in the logbook" });
    lb.addEventListener("click", () => this._logLoad());
    row.append(lb);
    panel.append(row);
    mask.textContent = "";
    mask.append(panel);
  }

  async _logLoad() {
    const mask = this._q("lbmask");
    if (!mask) return;
    const de = (this._hass?.language || "en").startsWith("de");
    let info;
    try {
      info = await this._hass.callWS({ type: "aquaterra_pilot/logbook", entry_id: this._entryId });
    } catch (e) {
      info = { entries: [], modules: [], additives: [], filters: [], values: [] };
    }
    const T = de
      ? { title: "Logbuch", flt: "Filter gereinigt", fed: "Gef\u00fcttert", wc: "Wasserwechsel", add: "Zusatz", wv: "Wasserwerte", save: "Speichern", note: "Notiz", noteph: "Notiz schreiben \u2026", empty: "Noch keine Eintr\u00e4ge.", edit: "Werte korrigieren", del: "Eintrag l\u00f6schen", delq: "L\u00f6schen?", edithint: "Leeres Feld = Wert entfernen. Korrigierte oder gel\u00f6schte Werte verschwinden auch aus dem Verlauf.", hist: "Verlauf", drops: "Bei Tropfentests: 1 Tropfen = 1 \u00b0dH (\u00fcbliche Sets).", unit: { gh: "\u00b0dH", kh: "\u00b0dH" } }
      : { title: "Logbook", flt: "Filter cleaned", fed: "Fed", wc: "Water change", add: "Additive", wv: "Water values", save: "Save", note: "Note", noteph: "Write a note \u2026", empty: "No entries yet.", edit: "Correct values", del: "Delete entry", delq: "Delete?", edithint: "Empty field = remove the value. Corrected or deleted values also disappear from the history.", hist: "History", drops: "Drop tests: 1 drop = 1 \u00b0dH (usual kits).", unit: { gh: "\u00b0dH", kh: "\u00b0dH" } };
    const kinds = { feeding: T.fed, water_change: T.wc, additive: T.add, water_values: T.wv, filter: T.flt, note: T.note };
    const mods = info.modules || [];
    const el = (tag, props = {}, kids = []) => {
      const n = document.createElement(tag);
      Object.assign(n, props);
      for (const k of kids) n.append(k);
      return n;
    };
    const add = async (kind, extra = {}) => {
      try {
        await this._hass.callWS({ type: "aquaterra_pilot/log_add", entry_id: this._entryId, kind, ...extra });
      } finally {
        await this._logLoad();
      }
    };
    const panel = el("div", { className: "lb" });
    const close = el("button", { textContent: "\u2715" });
    close.addEventListener("click", () => mask.remove());
    panel.append(el("h3", {}, [el("span", { textContent: T.title }), close]));
    const row = el("div", { className: "row" });
    const btn = (label, fn) => {
      const b = el("button", { textContent: label });
      b.addEventListener("click", fn);
      row.append(b);
    };
    if (mods.includes("feeding")) btn(T.fed, () => add("feeding"));
    if (mods.includes("water_changes")) {
      const l = info.volume_l && info.percent ? Math.round((info.volume_l * info.percent) / 100) : null;
      btn(T.wc + (l ? ` (${l} l)` : ""), () => add("water_change", l ? { text: `${l} l` } : {}));
    }
    for (const a of info.additives || []) btn(`${T.add}: ${a}`, () => add("additive", { name: a }));
    for (const f of info.filters || []) btn(`${T.flt}: ${f}`, () => add("filter", { name: f }));
    if (mods.includes("water_values") && (info.values || []).length) btn(`${T.wv}: ${T.hist}`, () => this._openHistory(this._histKey));
    panel.append(row);
    if (info.preview) {
      const box = el("div", { className: "row" });
      box.style.flexDirection = "column";
      box.append(el("b", { textContent: de ? "Steuerung aus \u2013 das h\u00e4tte sie geschaltet" : "Control off \u2013 what it would have switched" }));
      const tl = el("ul");
      for (const t of info.preview_log || []) tl.append(el("li", { textContent: `${new Date(t.ts).toLocaleTimeString(this._hass?.language || "de")}  ${t.text}` }));
      if (!(info.preview_log || []).length) tl.append(el("li", { textContent: de ? "Noch nichts." : "Nothing yet." }));
      box.append(tl);
      panel.append(box);
    }
    if (mods.includes("water_values") && (info.values || []).length) {
      const vrow = el("div", { className: "row" });
      const inputs = {};
      const scales = info.strip_scales || {};
      const selects = {};
      for (const v of info.values) {
        const sc = scales[v];
        if (sc && info.test_method === "strips") {
          // strip test: pick the colour field, the value is converted from the scale of a typical strip
        } else {
          const inp = el("input", { type: "number", step: "any", placeholder: v.toUpperCase() + (T.unit[v] ? " " + T.unit[v] : "") });
          inputs[v] = inp;
          vrow.append(inp);
        }
        if (sc) {
          const sel = el("select", { className: "txt" });
          sel.append(el("option", { value: "", textContent: (de ? "Streifen " : "Strip ") + v.toUpperCase() + " \u2026" }));
          sc.forEach((val, i) => sel.append(el("option", { value: String(i), textContent: `${de ? "Feld" : "Field"} ${i + 1} \u2248 ${val}${T.unit[v] ? " " + T.unit[v] : ""}` })));
          selects[v] = sel;
          vrow.append(sel);
        }
      }
      const sv = el("button", { textContent: T.wv + " " + T.save.toLowerCase() });
      sv.addEventListener("click", () => {
        const data = {};
        for (const [k, sel] of Object.entries(selects)) if (sel.value !== "") data[k] = scales[k][parseInt(sel.value, 10)];
        for (const [k, i] of Object.entries(inputs)) if (i.value !== "") data[k] = parseFloat(i.value);
        if (Object.keys(data).length) add("water_values", { data });
      });
      vrow.append(sv);
      panel.append(vrow);
      if (info.test_method === "drops" || info.test_method === "both") panel.append(el("small", { textContent: T.drops }));
      if (Object.keys(scales).length) panel.append(el("small", { textContent: de ? "Streifentest: Werte sind ungef\u00e4hr (typischer 6-in-1-Streifen), ma\u00dfgeblich ist die Farbtafel deiner Packung." : "Strip test: values are approximate (typical 6-in-1 strip); your pack's colour chart is what counts." }));
    }
    const note = el("input", { className: "txt", type: "text", placeholder: T.noteph });
    note.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && note.value.trim()) add("note", { text: note.value.trim() });
    });
    panel.append(el("div", { className: "row" }, [note]));
    const ul = el("ul");
    const fmt = (iso) => {
      try {
        return new Date(iso).toLocaleString(this._hass?.language || "de", { dateStyle: "short", timeStyle: "short" });
      } catch (e) {
        return iso;
      }
    };
    const reload = async (call) => {
      try {
        await this._hass.callWS({ entry_id: this._entryId, ...call });
      } finally {
        this._lbEdit = null;
        await this._logLoad();
      }
    };
    for (const e of info.entries || []) {
      let text = e.name ? `${kinds[e.kind] || e.kind}: ${e.name}` : kinds[e.kind] || e.kind;
      if (e.text) text += ` \u2013 ${e.text}`;
      if (e.data) text += ` \u2013 ${Object.entries(e.data).map(([k, v]) => `${WV_LABEL[k] || k.toUpperCase()} ${v}`).join(" \u00b7 ")}`;
      const tx = el("div", { className: "tx" }, [document.createTextNode(text), el("small", { textContent: fmt(e.ts) })]);
      const act = el("div", { className: "act" });
      if (e.id && e.kind === "water_values") {
        const ed = el("button", { textContent: "\u270e", title: T.edit });
        ed.addEventListener("click", () => {
          this._lbEdit = this._lbEdit === e.id ? null : e.id;
          this._logLoad();
        });
        act.append(ed);
      }
      if (e.id) {
        // two taps: the first one asks, the second one deletes (no browser dialog)
        const del = el("button", { textContent: "\u2715", title: T.del });
        del.addEventListener("click", () => {
          if (del.dataset.armed) return reload({ type: "aquaterra_pilot/log_delete", log_id: e.id });
          del.dataset.armed = "1";
          del.textContent = T.delq;
          del.className = "warn";
          setTimeout(() => {
            if (!del.isConnected) return;
            delete del.dataset.armed;
            del.textContent = "\u2715";
            del.className = "";
          }, 4000);
        });
        act.append(del);
      }
      if (this._lbEdit === e.id) {
        // correct the values of this test: an empty field removes that value
        const form = el("div", { className: "row" });
        const fields = {};
        const keys = [...new Set([...(info.values || []), ...Object.keys(e.data || {})])];
        for (const k of keys) {
          const lab = (WV_LABEL[k] || k.toUpperCase()) + (T.unit[k] ? " " + T.unit[k] : "");
          const inp = el("input", { type: "number", step: "any", placeholder: lab, title: lab });
          if (e.data && e.data[k] !== undefined) inp.value = String(e.data[k]);
          fields[k] = inp;
          form.append(el("label", {}, [document.createTextNode(lab), inp]));
        }
        const ok = el("button", { textContent: T.save });
        ok.addEventListener("click", () => {
          const data = {};
          for (const [k, i] of Object.entries(fields)) if (i.value !== "") data[k] = parseFloat(i.value);
          reload({ type: "aquaterra_pilot/log_update", log_id: e.id, data });
        });
        form.append(ok);
        tx.append(form, el("small", { textContent: T.edithint }));
      }
      ul.append(el("li", {}, [tx, act]));
    }
    if (!(info.entries || []).length) ul.append(el("li", { textContent: T.empty }));
    panel.append(ul);
    mask.textContent = "";
    mask.append(panel);
  }

  _bindTaps() {
    for (const [id, key] of [["tw", "water_temp"], ["thh", "humidity"], ["tha", "air_temp"]]) {
      const n = this._q(id);
      if (n) n.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._moreInfo(key);
      });
    }
    const map = [["lampy", "light"], ["lamphit", "light"], ["pipes", "pump"], ["filterbox", "pump"], ["heaterg", "heater"], ["fogs", "mister"], ["airunit", "air_pump"], ["fanunit", "fan"]];
    for (const [id, key] of map) {
      const el = this._q(id);
      if (!el) continue;
      el.classList.add("tap");
      el.addEventListener("click", () => {
        if (!this._tapOn()) return;
        if (key === "light" && this._lightByTank()) {
          this._hass.callService("aquaterra_pilot", "light_toggle", { entry_id: this._entryId });
          return;
        }
        let id = this._cfg()[key];
        if (key === "light") {
          const c = this._cfg();
          const ls = this._hass?.states[c.light]?.state;
          id = c.light && ls && ls !== "unavailable" && ls !== "unknown" ? c.light : c.light_socket || c.light;
        }
        if (!id) return;
        this._toggle(key, id);
      });
    }
  }
}

const LABELS = {
  de: { light: "Licht", pump: "Wasser-/Filterpumpe", air_pump: "Luftpumpe", fan: "L\u00fcfter", heater: "Heizung", mister: "Nebler", water_temp: "Wassertemperatur", air_temp: "Lufttemperatur", humidity: "Luftfeuchtigkeit", tap: "Antippen in der Szene schaltet Lampe, Pumpe, L\u00fcfter, Heizung und Nebler", confirm_off: "R\u00fcckfrage vor dem Ausschalten von Filterpumpe, Heizung und Luftpumpe", buttons: "Kn\u00f6pfe unter dem Bild", water_values: "Wasserwerte im Infokasten (leer = alle)", night: "Nachtmodus (auto = folgt Sonnenstand)", control: "Steuerung (Automatik-Schalter)" },
  en: { light: "Light", pump: "Water / filter pump", air_pump: "Air pump", fan: "Fan", heater: "Heater", mister: "Mister", water_temp: "Water temperature", air_temp: "Air temperature", humidity: "Air humidity", tap: "Tapping the scene switches lamp, pump, fan, heater and mister", confirm_off: "Ask before switching off filter pump, heater and air pump", buttons: "Buttons below the picture", water_values: "Water values in the info box (empty = all)", night: "Night mode (auto = follows the sun)", control: "Control switch" },
};

const SCHEMA = [
  // all fields are optional: empty = taken from the integration setup
  { name: "light", selector: { entity: { domain: ["light", "switch"] } } },
  { name: "pump", selector: { entity: { domain: ["switch", "light"] } } },
  { name: "air_pump", selector: { entity: { domain: ["switch", "light"] } } },
  { name: "fan", selector: { entity: { domain: ["switch", "fan"] } } },
  { name: "heater", selector: { entity: { domain: ["switch", "climate"] } } },
  { name: "mister", selector: { entity: { domain: ["switch", "humidifier"] } } },
  { name: "water_temp", selector: { entity: { domain: "sensor", device_class: "temperature" } } },
  { name: "air_temp", selector: { entity: { domain: "sensor", device_class: "temperature" } } },
  { name: "humidity", selector: { entity: { domain: "sensor", device_class: "humidity" } } },
  { name: "night", selector: { select: { mode: "dropdown", options: [{ value: "auto", label: "auto" }, { value: "on", label: "an / on" }, { value: "off", label: "aus / off" }] } } },
  { name: "tap", selector: { boolean: {} } },
  { name: "confirm_off", selector: { boolean: {} } },
  { name: "buttons", selector: { select: { mode: "dropdown", options: [{ value: "compact", label: "kompakt / compact" }, { value: "all", label: "alle / all" }, { value: "none", label: "keine / none" }] } } },
  { name: "water_values", selector: { select: { multiple: true, mode: "list", options: Object.entries(WV_LABEL).map(([value, label]) => ({ value, label })) } } },
];

// Visual editor, used by the card and by the section strategy.
class AquaterraPilotEditor extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._draw();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._form) this._form.hass = hass;
    this._loadAuto();
  }

  async _loadAuto() {
    if (this._autoRequested || !this._hass?.callWS) return;
    this._autoRequested = true;
    try {
      window.__aquaterraTanks = window.__aquaterraTanks || this._hass.callWS({ type: "aquaterra_pilot/tanks" });
      const tanks = await window.__aquaterraTanks;
      const want = this._config?.tank;
      const tank = (want && tanks.find((t) => t.name === want || t.entry_id === want)) || tanks[0];
      this._auto = tank ? tank.entities : null;
    } catch (e) {
      window.__aquaterraTanks = undefined;
      this._auto = null;
    }
    this._note();
  }

  _note() {
    if (!this._alert) return;
    const de = (this._hass?.language || "en").startsWith("de");
    const lab = LABELS[de ? "de" : "en"];
    const auto = this._auto || {};
    const keys = Object.keys(auto).filter((k) => lab[k] && k !== "light_socket");
    const head = de
      ? "Du musst hier nichts ausf\u00fcllen. Leere Felder werden automatisch aus der Einrichtung deines Beckens \u00fcbernommen. F\u00fclle ein Feld nur aus, wenn du etwas anderes anzeigen willst."
      : "You do not have to fill in anything. Empty fields are taken from your tank setup automatically. Fill a field only to show something else.";
    const list = keys.length ? keys.map((k) => `${lab[k]}: ${auto[k]}`).join(" \u00b7 ") : (de ? "Noch kein Becken eingerichtet." : "No tank set up yet.");
    this._alert.textContent = `${head}\n${list}`;
    this._alert.style.whiteSpace = "pre-line";
  }

  _draw() {
    if (!this._alert) {
      this._alert = document.createElement("ha-alert");
      this._alert.setAttribute("alert-type", "info");
      this.appendChild(this._alert);
      this._note();
    }
    if (!this._form) {
      const form = document.createElement("ha-form");
      form.computeLabel = (item) => {
        const lang = (this._hass?.language || "en").startsWith("de") ? "de" : "en";
        return LABELS[lang][item.name] || item.name;
      };
      form.addEventListener("value-changed", (ev) => {
        const cfg = { ...this._config, ...ev.detail.value };
        delete cfg.tap_toggle; // replaced by tap and buttons in 0.3.7
        delete cfg.show_controls;
        for (const k of Object.keys(cfg)) {
          if (cfg[k] === "" || cfg[k] === undefined || cfg[k] === null) delete cfg[k];
        }
        this._config = cfg;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: cfg }, bubbles: true, composed: true }));
      });
      this._form = form;
      this.appendChild(form);
    }
    this._form.schema = SCHEMA;
    const { tap_toggle, show_controls, ...rest } = this._config;
    this._form.data = { tap: true, confirm_off: true, buttons: this._config.show_controls === false ? "none" : "compact", night: "auto", ...rest };
    if (this._hass) this._form.hass = this._hass;
  }
}
customElements.define("aquaterra-pilot-editor", AquaterraPilotEditor);

customElements.define("aquaterra-pilot-card", AquaterraPilotCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "aquaterra-pilot-card",
  name: "Aquaterra Pilot",
  description: "Animated tank scene with live light, pump, heater, mister and climate values.",
});

// Section strategy: shows up under "Community sections" when adding an automatic section (HA 2026.11+).
class AquaterraPilotSectionStrategy extends HTMLElement {
  static getStubConfig() {
    return { type: "custom:aquaterra-pilot" };
  }

  static getConfigElement() {
    return document.createElement("aquaterra-pilot-editor");
  }

  static async generate(config) {
    const { type, strategy, ...card } = config || {};
    return {
      type: "grid",
      column_span: 4,
      cards: [{ ...card, type: "custom:aquaterra-pilot-card", grid_options: { columns: "full" } }],
    };
  }
}

customElements.define("ll-strategy-section-aquaterra-pilot", AquaterraPilotSectionStrategy);
window.customStrategies = window.customStrategies || [];
window.customStrategies.push({
  type: "aquaterra-pilot",
  strategyType: "section",
  name: "Aquaterra Pilot",
  description: "Animated tank scene with live light, pump, heater, mister and climate values.",
});
"""
js = js.replace("__CSS__", css.replace("`", "\\`")).replace("__SVG__", svg.replace("`", "\\`"))
out = root / "custom_components/aquaterra_pilot/frontend/aquaterra-pilot-card.js"
js = "".join(c if ord(c) < 128 else "\\u%04x" % ord(c) for c in js)  # ASCII only: safe without charset header
out.write_text(js)
print("wrote", out, len(js), "bytes")
