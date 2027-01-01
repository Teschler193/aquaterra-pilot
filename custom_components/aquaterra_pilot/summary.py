"""Readable setup summary shown before saving (pure Python, in all languages of i18n.LANGS)."""
from __future__ import annotations

from typing import Any

from .i18n import lang_index, pick as _pick
from .messages import water_change_liters

_TANK = {"aquarium": "Aquarium", "paludarium": "Paludarium", "terrarium": "Terrarium"}
_LIGHT = {
    "1": ("nur An/Aus", "on/off only", "marche/arrêt seulement", "alleen aan/uit"), "2": ("dimmbar", "dimmable", "variable", "dimbaar"),
    "3": ("Farbe/Weiß", "colour/white", "couleur/blanc", "kleur/wit"), "4": ("Segmente", "segmented", "par segments", "met segmenten"),
}
_PUMP = {
    "water": ("Wasserpumpe", "water pump", "pompe à eau", "waterpomp"), "air": ("Luftpumpe", "air pump", "pompe à air", "luchtpomp"),
    "filter_internal": ("Innenfilter", "internal filter", "filtre interne", "binnenfilter"), "filter_external": ("Außenfilter", "external filter", "filtre externe", "buitenfilter"),
    "other": ("andere", "other", "autre", "anders"),
}
_HEATER = {"1": ("nur An/Aus", "on/off only", "marche/arrêt seulement", "alleen aan/uit"), "2": ("mit Strommessung", "with power measurement", "avec mesure de puissance", "met vermogensmeting"), "3": ("mit Temperatursensor", "with temperature sensor", "avec capteur de température", "met temperatuursensor")}
_METHOD = {"drops": ("Tropfentest", "drop test", "test en gouttes", "druppeltest"), "strips": ("Teststreifen", "strips", "bandelettes", "teststrips"), "both": ("beides", "both", "les deux", "beide")}
_VALUES = {
    "gh": "GH", "kh": "KH", "ph": "pH", "no2": "NO2", "no3": "NO3", "nh4": "NH4/NH3", "po4": "PO4",
    "fe": "Fe", "co2": "CO2", "conductivity": ("Leitwert", "conductivity", "conductivité", "geleidbaarheid"),
}
_DAYS = {
    "mon": ("Mo", "Mon", "Lu", "ma"), "tue": ("Di", "Tue", "Ma", "di"), "wed": ("Mi", "Wed", "Me", "wo"), "thu": ("Do", "Thu", "Je", "do"),
    "fri": ("Fr", "Fri", "Ve", "vr"), "sat": ("Sa", "Sat", "Sa", "za"), "sun": ("So", "Sun", "Di", "zo"),
}
_MODULE = {
    "light": ("Licht", "Light", "Éclairage", "Licht"), "pumps": ("Pumpen", "Pumps", "Pompes", "Pompen"), "fan": ("Lüfter", "Fan", "Ventilateur", "Ventilator"),
    "heater": ("Heizung", "Heater", "Chauffage", "Verwarming"), "mister": ("Nebler", "Mister", "Brumisateur", "Vernevelaar"), "sensors": ("Sensoren", "Sensors", "Capteurs", "Sensoren"),
    "feeding": ("Futterplan", "Feeding plan", "Plan de nourrissage", "Voerschema"), "water_changes": ("Wasserwechsel", "Water changes", "Changements d'eau", "Waterwissels"),
    "additives": ("Zusätze", "Additives", "Additifs", "Toevoegingen"), "filters": ("Filterpflege", "Filter care", "Entretien du filtre", "Filteronderhoud"), "water_values": ("Wasserwerte", "Water values", "Paramètres de l'eau", "Waterwaarden"),
    "topup": ("Wasserstand", "Water level", "Niveau d'eau", "Waterniveau"), "co2": "CO2", "uvb": ("UVB-Lampe", "UVB lamp", "Lampe UVB", "UVB-lamp"),
}


def _hm(t: Any) -> str:
    return str(t)[:5]


def _num(v: Any) -> str:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    return str(int(f)) if f == int(f) else f"{f:.1f}"


def build_summary(d: dict[str, Any], lang: str) -> str:
    i = lang_index(lang)
    tr = lambda *texts: _pick(texts, i)  # noqa: E731
    lines: list[str] = []

    tank = _pick(_TANK.get(d.get("tank_type"), d.get("tank_type", "")), i)
    lines.append(f"**{d.get('name', '')}** ({tank})")

    def add(module: str, text: str) -> None:
        lines.append(f"- **{_pick(_MODULE[module], i)}:** {text}")

    mods = d.get("modules") or []
    if "light" in mods and (x := d.get("light")):
        stage = str(x.get("stage", "1"))
        t = [f"{_pick(_LIGHT.get(stage, stage), i)}, {x.get('entity')}"]
        if x.get("socket"):
            t.append(tr(f"Steckdose {x['socket']} (bleibt immer an)", f"socket {x['socket']} (always stays on)",
                        f"prise {x['socket']} (toujours allumée)",
                        f"stopcontact {x['socket']} (blijft altijd aan)"))
        if x.get("power_sensor"):
            t.append(tr(f"Strom {x['power_sensor']}", f"power {x['power_sensor']}",
                        f"puissance {x['power_sensor']}",
                        f"vermogen {x['power_sensor']}"))
        t.append(tr(f"{_hm(x.get('on_time'))} bis {_hm(x.get('off_time'))} Uhr", f"{_hm(x.get('on_time'))} to {_hm(x.get('off_time'))}",
                        f"de {_hm(x.get('on_time'))} à {_hm(x.get('off_time'))}",
                        f"{_hm(x.get('on_time'))} tot {_hm(x.get('off_time'))}"))
        if stage != "1" and x.get("ramp_min") is not None:
            t.append(tr(f"Verlauf {_num(x['ramp_min'])} min", f"ramp {_num(x['ramp_min'])} min",
                        f"transition {_num(x['ramp_min'])} min",
                        f"verloop {_num(x['ramp_min'])} min"))
        if stage != "1" and x.get("brightness_pct") is not None:
            t.append(tr(f"Tag {_num(x['brightness_pct'])} %", f"day {_num(x['brightness_pct'])} %",
                        f"jour {_num(x['brightness_pct'])} %",
                        f"dag {_num(x['brightness_pct'])} %"))
        if stage in ("3", "4") and x.get("day_color_mode") == "color" and x.get("day_rgb"):
            rgb = "/".join(str(int(v)) for v in x["day_rgb"])
            w = x.get("day_white_pct") or 0
            t.append(tr(f"Tagesfarbe RGB {rgb}" + (f" + {_num(w)} % Weiß" if w else ""), f"day colour RGB {rgb}" + (f" + {_num(w)} % white" if w else ""),
                        f"couleur du jour RGB {rgb}" + (f" + {_num(w)} % blanc" if w else ""),
                        f"dagkleur RGB {rgb}" + (f" + {_num(w)} % wit" if w else "")))
        elif stage in ("3", "4") and x.get("day_kelvin"):
            t.append(tr(f"Tag {_num(x['day_kelvin'])} K", f"day {_num(x['day_kelvin'])} K",
                        f"jour {_num(x['day_kelvin'])} K",
                        f"dag {_num(x['day_kelvin'])} K"))
        if x.get("overheat_above"):
            t.append(tr(f"aus bei Luft über {_num(x['overheat_above'])} °C", f"off when the air is above {_num(x['overheat_above'])} °C",
                        f"éteint si l'air dépasse {_num(x['overheat_above'])} °C",
                        f"uit als de lucht warmer is dan {_num(x['overheat_above'])} °C"))
        if x.get("moon_wander") and x.get("wave_lights") and (x.get("moon_mode") or "schedule") != "off":
            t.append(tr("Mond wandert über die Lichtwelle", "moon wanders over the light wave",
                        "la lune se déplace sur la vague de lumière",
                        "maan wandelt over de lichtgolf"))
        if x.get("moon_entity") and not (x.get("moon_wander") and x.get("wave_lights")):
            mode, pct = x.get("moon_mode") or "schedule", _num(x.get("moon_brightness_pct") or 5)
            if mode == "real":
                t.append(tr(f"Mondlicht {x['moon_entity']} nach echtem Mond, Vollmond {pct} %",
                            f"moonlight {x['moon_entity']} by the real moon, full moon {pct} %",
                        f"clair de lune {x['moon_entity']} selon la vraie lune, pleine lune {pct} %",
                        f"maanlicht {x['moon_entity']} volgens de echte maan, volle maan {pct} %"))
            elif mode != "off":
                t.append(tr(f"Mondlicht {x['moon_entity']} {_hm(x.get('moon_on_time'))}-{_hm(x.get('moon_off_time'))} Uhr, {pct} %",
                            f"moonlight {x['moon_entity']} {_hm(x.get('moon_on_time'))}-{_hm(x.get('moon_off_time'))}, {pct} %",
                        f"clair de lune {x['moon_entity']} {_hm(x.get('moon_on_time'))}-{_hm(x.get('moon_off_time'))}, {pct} %",
                        f"maanlicht {x['moon_entity']} {_hm(x.get('moon_on_time'))}-{_hm(x.get('moon_off_time'))}, {pct} %"))
        add("light", "; ".join(t))
    if "pumps" in mods and (x := d.get("pumps")):
        add("pumps", "; ".join(
            f"{p.get('pump_name')} ({_pick(_PUMP.get(p.get('pump_type'), p.get('pump_type', '')), i)})"
            + (tr(", mit Strommessung", ", with power sensor",
                        ", avec capteur de puissance",
                        ", met vermogenssensor") if p.get("pump_power_sensor") else "")
            for p in x
        ))
    if "fan" in mods and (x := d.get("fan")):
        t = [str(x.get("entity"))]
        if x.get("trigger_sensor"):
            t.append(tr(f"an ab {_num(x.get('on_above'))}, aus unter {_num(x.get('off_below'))} ({x['trigger_sensor']})",
                        f"on above {_num(x.get('on_above'))}, off below {_num(x.get('off_below'))} ({x['trigger_sensor']})",
                        f"marche au-dessus de {_num(x.get('on_above'))}, arrêt en dessous de {_num(x.get('off_below'))} ({x['trigger_sensor']})",
                        f"aan boven {_num(x.get('on_above'))}, uit onder {_num(x.get('off_below'))} ({x['trigger_sensor']})"))
        if x.get("run_min"):
            r, w = _num(x["run_min"]), _num(x.get("min_pause_min", 10))
            t.append(tr(f"je {r} min, dann mindestens {w} min aus", f"{r} min each, then off for at least {w} min",
                        f"{r} min à chaque fois, puis arrêt d'au moins {w} min",
                        f"telkens {r} min, dan minstens {w} min uit"))
        if x.get("trigger_sensor") or x.get("run_min"):
            if x.get("pause_after_mister_min"):
                w = _num(x["pause_after_mister_min"])
                t.append(tr(f"nicht während und {w} min nach dem Nebler", f"not during and {w} min after the mister",
                        f"pas pendant le brumisateur ni {w} min après",
                        f"niet tijdens en {w} min na de vernevelaar"))
        if x.get("fixed_times"):
            t.append(tr(f"zusätzlich um {x['fixed_times']} Uhr je {_num(x.get('fixed_run_min') or 0)} min",
                        f"also at {x['fixed_times']} for {_num(x.get('fixed_run_min') or 0)} min each",
                        f"aussi à {x['fixed_times']} pendant {_num(x.get('fixed_run_min') or 0)} min",
                        f"ook om {x['fixed_times']}, telkens {_num(x.get('fixed_run_min') or 0)} min"))
        add("fan", "; ".join(t))
    if "heater" in mods and (x := d.get("heater")):
        stage = str(x.get("stage", "1"))
        t = [f"{_pick(_HEATER.get(stage, stage), i)}, {x.get('entity')}"]
        if stage == "3":
            t.append(tr(
                f"an unter {_num(x.get('on_below'))} °C, aus ab {_num(x.get('off_above'))} °C, "
                f"Notaus {_num(x.get('hard_off_above'))} °C, Alarm unter {_num(x.get('alarm_below'))} °C",
                f"on below {_num(x.get('on_below'))} °C, off above {_num(x.get('off_above'))} °C, "
                f"cut-off {_num(x.get('hard_off_above'))} °C, alarm below {_num(x.get('alarm_below'))} °C",
                        f"marche en dessous de {_num(x.get('on_below'))} °C, arrêt à partir de {_num(x.get('off_above'))} °C, arrêt d'urgence {_num(x.get('hard_off_above'))} °C, alarme en dessous de {_num(x.get('alarm_below'))} °C",
                        f"aan onder {_num(x.get('on_below'))} °C, uit vanaf {_num(x.get('off_above'))} °C, harde uitschakeling {_num(x.get('hard_off_above'))} °C, alarm onder {_num(x.get('alarm_below'))} °C"))
            if x.get("night_setback"):
                t.append(tr(f"nachts {_hm(x.get('setback_from') or '22:00')}-{_hm(x.get('setback_to') or '07:00')} Uhr {_num(x['night_setback'])} °C tiefer",
                            f"at night {_hm(x.get('setback_from') or '22:00')}-{_hm(x.get('setback_to') or '07:00')} {_num(x['night_setback'])} °C lower",
                        f"la nuit {_hm(x.get('setback_from') or '22:00')}-{_hm(x.get('setback_to') or '07:00')} {_num(x['night_setback'])} °C de moins",
                        f"'s nachts {_hm(x.get('setback_from') or '22:00')}-{_hm(x.get('setback_to') or '07:00')} {_num(x['night_setback'])} °C lager"))
        add("heater", "; ".join(t))
    if "mister" in mods and (x := d.get("mister")):
        add("mister", tr(
            f"{x.get('entity')}; Tag {_num(x.get('day_on_below'))}-{_num(x.get('day_off_above'))} %, "
            f"Nacht {_num(x.get('night_on_below'))}-{_num(x.get('night_off_above'))} %; "
            f"max. {_num(x.get('max_runtime_min'))} min, Pause {_num(x.get('min_pause_min'))} min",
            f"{x.get('entity')}; day {_num(x.get('day_on_below'))}-{_num(x.get('day_off_above'))} %, "
            f"night {_num(x.get('night_on_below'))}-{_num(x.get('night_off_above'))} %; "
            f"max {_num(x.get('max_runtime_min'))} min, pause {_num(x.get('min_pause_min'))} min",
                        f"{x.get('entity')}; jour {_num(x.get('day_on_below'))}-{_num(x.get('day_off_above'))} %, nuit {_num(x.get('night_on_below'))}-{_num(x.get('night_off_above'))} %; max. {_num(x.get('max_runtime_min'))} min, pause {_num(x.get('min_pause_min'))} min",
                        f"{x.get('entity')}; dag {_num(x.get('day_on_below'))}-{_num(x.get('day_off_above'))} %, nacht {_num(x.get('night_on_below'))}-{_num(x.get('night_off_above'))} %; max. {_num(x.get('max_runtime_min'))} min, pauze {_num(x.get('min_pause_min'))} min")
            + ((tr(f"; zusätzlich um {x['fixed_times']} Uhr je {_num(x.get('fixed_run_min') or 0)} min",
                    f"; also at {x['fixed_times']} for {_num(x.get('fixed_run_min') or 0)} min each",
                        f"; aussi à {x['fixed_times']} pendant {_num(x.get('fixed_run_min') or 0)} min",
                        f"; ook om {x['fixed_times']}, telkens {_num(x.get('fixed_run_min') or 0)} min")) if x.get("fixed_times") else "")
            + (tr(f"; Wasservorrat {x['reservoir_sensor']}", f"; reservoir {x['reservoir_sensor']}",
                        f"; réservoir {x['reservoir_sensor']}",
                        f"; reservoir {x['reservoir_sensor']}") if x.get("reservoir_sensor") else ""))
    if "sensors" in mods and (x := d.get("sensors")):
        t = []
        if x.get("water_temp_sensors"):
            t.append(tr(f"{len(x['water_temp_sensors'])} Wassertemperatur-Sensor(en)", f"{len(x['water_temp_sensors'])} water temperature sensor(s)",
                        f"{len(x['water_temp_sensors'])} capteur(s) de température de l'eau",
                        f"{len(x['water_temp_sensors'])} watertemperatuursensor(en)"))
        if x.get("water_temp_alarm_above"):
            t.append(tr(f"Warnung Wasser über {_num(x['water_temp_alarm_above'])} °C", f"warning water above {_num(x['water_temp_alarm_above'])} °C",
                        f"avertissement eau au-dessus de {_num(x['water_temp_alarm_above'])} °C",
                        f"waarschuwing water boven {_num(x['water_temp_alarm_above'])} °C"))
        if x.get("air_temp_sensor"):
            lo, hi = x.get("air_temp_alarm_below"), x.get("air_temp_alarm_above")
            lim = " (" + ", ".join(
                ([tr(f"Warnung unter {_num(lo)} °C", f"warning below {_num(lo)} °C",
                        f"avertissement en dessous de {_num(lo)} °C",
                        f"waarschuwing onder {_num(lo)} °C")] if lo else [])
                + ([tr(f"über {_num(hi)} °C", f"above {_num(hi)} °C",
                        f"au-dessus de {_num(hi)} °C",
                        f"boven {_num(hi)} °C")] if hi else [])
            ) + ")" if (lo or hi) else ""
            t.append(tr("Lufttemperatur", "air temperature", "température de l'air", "luchttemperatuur") + lim)
        if x.get("air_humidity_sensor"):
            h = x.get("humidity_alarm_below")
            t.append(tr("Luftfeuchtigkeit", "air humidity", "humidité de l'air", "luchtvochtigheid") + (tr(f" (Warnung unter {_num(h)} %)", f" (warning below {_num(h)} %)",
                        f" (avertissement en dessous de {_num(h)} %)",
                        f" (waarschuwing onder {_num(h)} %)") if h else ""))
        for key, lim, name in (
            ("land_warm_sensor", "land_warm_alarm_below", tr("warme Seite", "warm side", "côté chaud", "warme kant")),
            ("land_cool_sensor", "land_cool_alarm_above", tr("kühle Seite", "cool side", "côté frais", "koele kant")),
        ):
            if x.get(key):
                g = x.get(lim)
                word = (tr("unter", "below", "en dessous de", "onder") if lim.endswith("below")
                        else tr("über", "above", "au-dessus de", "boven"))
                t.append(name + (tr(f" (Warnung {word} {_num(g)} °C)", f" (warning {word} {_num(g)} °C)",
                                    f" (avertissement {word} {_num(g)} °C)", f" (waarschuwing {word} {_num(g)} °C)") if g else ""))
        add("sensors", ", ".join(t) or "-")
    if "feeding" in mods and (x := d.get("feeding")):
        times = [_hm(x[k]) for k in ("feed_time_1", "feed_time_2", "feed_time_3") if x.get(k)]
        t = [tr("um ", "at ", "à ", "om ") + ", ".join(times)]
        if x.get("foods"):
            t.append(tr("Sorten: ", "foods: ", "aliments : ", "voer: ") + ", ".join(x["foods"]))
        plan = x.get("plan") or {}
        if plan:
            t.append(tr("Woche: ", "week: ", "semaine : ", "week: ") + "; ".join(
                f"{_pick(_DAYS[k], i)} {', '.join(plan.get(k) or []) or tr('Fasten', 'fasting', 'jeûne', 'vasten')}" for k in _DAYS if k in plan
            ))
        t.append(tr("Erinnerung an", "reminder on", "rappel activé", "herinnering aan") if x.get("feed_reminder")
                 else tr("keine Erinnerung", "no reminder", "pas de rappel", "geen herinnering"))
        if x.get("feeder_entity"):
            pause = x.get("feeder_feeding_mode", True) and "pumps" in mods
            t.append(tr("Futterautomat ", "automatic feeder ", "distributeur automatique ", "voerautomaat ") + str(x["feeder_entity"])
                     + (tr(" mit Pumpenpause", " with pump pause", " avec pause des pompes", " met pomppauze") if pause else ""))
        add("feeding", "; ".join(t))
    if "water_changes" in mods and (x := d.get("water_changes")):
        liters = water_change_liters(x.get("volume_l"), x.get("percent"))
        t = tr(f"alle {_num(x.get('interval_days'))} Tage {_num(x.get('percent'))} %", f"every {_num(x.get('interval_days'))} days {_num(x.get('percent'))} %",
                        f"tous les {_num(x.get('interval_days'))} jours {_num(x.get('percent'))} %",
                        f"om de {_num(x.get('interval_days'))} dagen {_num(x.get('percent'))} %")
        if liters:
            t += tr(f" von {_num(x['volume_l'])} l = {liters} Liter", f" of {_num(x['volume_l'])} l = {liters} litres",
                        f" de {_num(x['volume_l'])} l = {liters} litres",
                        f" van {_num(x['volume_l'])} l = {liters} liter")
        if x.get("reminder"):
            t += tr(f"; Erinnerung {_hm(x.get('reminder_time'))} Uhr", f"; reminder at {_hm(x.get('reminder_time'))}",
                        f"; rappel à {_hm(x.get('reminder_time'))}",
                        f"; herinnering om {_hm(x.get('reminder_time'))}")
        add("water_changes", t)
    if "additives" in mods and (x := d.get("additives")):
        add("additives", "; ".join(
            f"{a.get('additive_name')}" + (f" {a['additive_dose']}" if a.get("additive_dose") else "")
            + tr(f" alle {_num(a.get('additive_interval_days'))} Tage", f" every {_num(a.get('additive_interval_days'))} days",
                        f" tous les {_num(a.get('additive_interval_days'))} jours",
                        f" om de {_num(a.get('additive_interval_days'))} dagen")
            for a in x
        ))
    if "filters" in mods and (x := d.get("filters")):
        add("filters", "; ".join(
            f"{f.get('filter_name')}"
            + tr(f" alle {_num(f.get('filter_interval_days'))} Tage", f" every {_num(f.get('filter_interval_days'))} days",
                        f" tous les {_num(f.get('filter_interval_days'))} jours",
                        f" om de {_num(f.get('filter_interval_days'))} dagen")
            for f in x
        ))
    if "water_values" in mods and (x := d.get("water_values")):
        names = ", ".join(_pick(_VALUES.get(v, v), i) for v in x.get("values") or [])
        add("water_values", tr(
            f"{names}; {_pick(_METHOD.get(x.get('test_method'), x.get('test_method', '')), i)}; alle {_num(x.get('interval_days'))} Tage",
            f"{names}; {_pick(_METHOD.get(x.get('test_method'), x.get('test_method', '')), i)}; every {_num(x.get('interval_days'))} days",
                        f"{names}; {_pick(_METHOD.get(x.get('test_method'), x.get('test_method', '')), i)}; tous les {_num(x.get('interval_days'))} jours",
                        f"{names}; {_pick(_METHOD.get(x.get('test_method'), x.get('test_method', '')), i)}; om de {_num(x.get('interval_days'))} dagen"))
    if "uvb" in mods and (x := d.get("uvb")):
        add("uvb", tr(f"{x.get('uvb_entity')}, tauschen nach {_num(x.get('uvb_replace_hours') or 3000)} h",
                      f"{x.get('uvb_entity')}, replace after {_num(x.get('uvb_replace_hours') or 3000)} h",
                        f"{x.get('uvb_entity')}, à remplacer après {_num(x.get('uvb_replace_hours') or 3000)} h",
                        f"{x.get('uvb_entity')}, vervangen na {_num(x.get('uvb_replace_hours') or 3000)} uur"))
    if "topup" in mods and (x := d.get("topup")):
        t = [str(x.get("topup_level_sensor") or "-")]
        if x.get("topup_pump"):
            t.append(tr(f"Pumpe {x['topup_pump']} höchstens {_num(x.get('topup_max_run_s'))} s je Füllung, "
                        f"{_num(x.get('topup_max_day_s'))} s am Tag, {_num(x.get('topup_min_pause_min'))} min Pause",
                        f"pump {x['topup_pump']} at most {_num(x.get('topup_max_run_s'))} s per fill, "
                        f"{_num(x.get('topup_max_day_s'))} s a day, {_num(x.get('topup_min_pause_min'))} min pause",
                        f"pompe {x['topup_pump']} au plus {_num(x.get('topup_max_run_s'))} s par remplissage, {_num(x.get('topup_max_day_s'))} s par jour, {_num(x.get('topup_min_pause_min'))} min de pause",
                        f"pomp {x['topup_pump']} hoogstens {_num(x.get('topup_max_run_s'))} s per keer, {_num(x.get('topup_max_day_s'))} s per dag, {_num(x.get('topup_min_pause_min'))} min pauze"))
        else:
            t.append(tr("ohne Pumpe, nur Warnungen", "no pump, warnings only",
                        "sans pompe, avertissements seulement",
                        "zonder pomp, alleen waarschuwingen"))
        if x.get("topup_overflow_sensor"):
            t.append(tr("Überlauf ", "overflow ", "trop-plein ", "overloop ") + str(x["topup_overflow_sensor"]))
        if x.get("topup_leak_sensors"):
            t.append(tr("Leck ", "leak ", "fuite ", "lek ") + ", ".join(x["topup_leak_sensors"]))
        add("topup", "; ".join(t))
    if "co2" in mods and (x := d.get("co2")):
        t = [tr(f"Ventil {x.get('co2_valve')} ab {_num(x.get('co2_lead_min'))} min vor Licht an bis "
                f"{_num(x.get('co2_early_off_min'))} min vor Licht aus",
                f"valve {x.get('co2_valve')} from {_num(x.get('co2_lead_min'))} min before light on until "
                f"{_num(x.get('co2_early_off_min'))} min before light off",
                        f"vanne {x.get('co2_valve')} de {_num(x.get('co2_lead_min'))} min avant l'allumage à {_num(x.get('co2_early_off_min'))} min avant l'extinction",
                        f"ventiel {x.get('co2_valve')} van {_num(x.get('co2_lead_min'))} min voor licht aan tot {_num(x.get('co2_early_off_min'))} min voor licht uit")]
        if x.get("co2_on_time") and "light" not in mods:
            t.append(tr("Licht ", "light ", "éclairage ", "licht ") + f"{_hm(x['co2_on_time'])}-{_hm(x.get('co2_off_time'))}")
        if x.get("co2_ph_sensor"):
            t.append(tr(f"zu unter pH {_num(x.get('co2_ph_min'))}", f"closed below pH {_num(x.get('co2_ph_min'))}",
                        f"fermée en dessous de pH {_num(x.get('co2_ph_min'))}",
                        f"dicht onder pH {_num(x.get('co2_ph_min'))}"))
        add("co2", "; ".join(t))
    n = d.get("notifications") or {}
    phones = ", ".join(n.get("notify_services") or []) or tr("keine Handys", "no phones", "aucun téléphone", "geen telefoons")
    delay = _num(n.get("alarm_delay_min", 15))
    lines.append(tr(
        f"- **Warnungen:** {phones}; Alarm nach {delay} min",
        f"- **Warnings:** {phones}; alarm after {delay} min",
        f"- **Avertissements :** {phones} ; alarme après {delay} min",
        f"- **Waarschuwingen:** {phones}; alarm na {delay} min"))
    return "\n".join(lines)
