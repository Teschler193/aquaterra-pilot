"""Readable setup summary shown before saving (pure Python, German and English)."""
from __future__ import annotations

from typing import Any

from .messages import water_change_liters

_TANK = {"aquarium": ("Aquarium", "Aquarium"), "paludarium": ("Paludarium", "Paludarium"), "terrarium": ("Terrarium", "Terrarium")}
_LIGHT = {
    "1": ("nur An/Aus", "on/off only"), "2": ("dimmbar", "dimmable"),
    "3": ("Farbe/Weiß", "colour/white"), "4": ("Segmente", "segmented"),
}
_PUMP = {
    "water": ("Wasserpumpe", "water pump"), "air": ("Luftpumpe", "air pump"),
    "filter_internal": ("Innenfilter", "internal filter"), "filter_external": ("Außenfilter", "external filter"),
    "other": ("andere", "other"),
}
_HEATER = {"1": ("nur An/Aus", "on/off only"), "2": ("mit Strommessung", "with power measurement"), "3": ("mit Temperatursensor", "with temperature sensor")}
_METHOD = {"drops": ("Tropfentest", "drop test"), "strips": ("Teststreifen", "strips"), "both": ("beides", "both")}
_VALUES = {
    "gh": "GH", "kh": "KH", "ph": "pH", "no2": "NO2", "no3": "NO3", "nh4": "NH4/NH3", "po4": "PO4",
    "fe": "Fe", "co2": "CO2", "conductivity": ("Leitwert", "conductivity"),
}
_DAYS = {
    "mon": ("Mo", "Mon"), "tue": ("Di", "Tue"), "wed": ("Mi", "Wed"), "thu": ("Do", "Thu"),
    "fri": ("Fr", "Fri"), "sat": ("Sa", "Sat"), "sun": ("So", "Sun"),
}
_MODULE = {
    "light": ("Licht", "Light"), "pumps": ("Pumpen", "Pumps"), "fan": ("Lüfter", "Fan"),
    "heater": ("Heizung", "Heater"), "mister": ("Nebler", "Mister"), "sensors": ("Sensoren", "Sensors"),
    "feeding": ("Futterplan", "Feeding plan"), "water_changes": ("Wasserwechsel", "Water changes"),
    "additives": ("Zusätze", "Additives"), "filters": ("Filterpflege", "Filter care"), "water_values": ("Wasserwerte", "Water values"),
    "topup": ("Wasserstand", "Water level"), "co2": ("CO2", "CO2"), "uvb": ("UVB-Lampe", "UVB lamp"),
}


def _pick(v: Any, i: int) -> str:
    return v[i] if isinstance(v, tuple) else str(v)


def _hm(t: Any) -> str:
    return str(t)[:5]


def _num(v: Any) -> str:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    return str(int(f)) if f == int(f) else f"{f:.1f}"


def build_summary(d: dict[str, Any], lang: str) -> str:
    i = 0 if (lang or "").lower().startswith("de") else 1
    de = i == 0
    tr = lambda a, b: a if de else b  # noqa: E731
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
            t.append(tr(f"Steckdose {x['socket']}", f"socket {x['socket']}"))
        if x.get("power_sensor"):
            t.append(tr(f"Strom {x['power_sensor']}", f"power {x['power_sensor']}"))
        t.append(tr(f"{_hm(x.get('on_time'))} bis {_hm(x.get('off_time'))} Uhr", f"{_hm(x.get('on_time'))} to {_hm(x.get('off_time'))}"))
        if stage != "1" and x.get("ramp_min") is not None:
            t.append(tr(f"Verlauf {_num(x['ramp_min'])} min", f"ramp {_num(x['ramp_min'])} min"))
        if stage != "1" and x.get("brightness_pct") is not None:
            t.append(tr(f"Tag {_num(x['brightness_pct'])} %", f"day {_num(x['brightness_pct'])} %"))
        if x.get("socket") and (x.get("socket_lead_min") or x.get("socket_lag_min")):
            t.append(tr(f"Steckdose {_num(x.get('socket_lead_min') or 0)} min vorher an, {_num(x.get('socket_lag_min') or 0)} min danach aus",
                        f"socket on {_num(x.get('socket_lead_min') or 0)} min before, off {_num(x.get('socket_lag_min') or 0)} min after"))
        if x.get("socket") and x.get("controller_restart_min"):
            t.append(tr(f"Neustart nach {_num(x['controller_restart_min'])} min ohne Antwort",
                        f"restart after {_num(x['controller_restart_min'])} min without answer"))
        if stage in ("3", "4") and x.get("day_color_mode") == "color" and x.get("day_rgb"):
            rgb = "/".join(str(int(v)) for v in x["day_rgb"])
            w = x.get("day_white_pct") or 0
            t.append(tr(f"Tagesfarbe RGB {rgb}" + (f" + {_num(w)} % Weiß" if w else ""), f"day colour RGB {rgb}" + (f" + {_num(w)} % white" if w else "")))
        elif stage in ("3", "4") and x.get("day_kelvin"):
            t.append(tr(f"Tag {_num(x['day_kelvin'])} K", f"day {_num(x['day_kelvin'])} K"))
        if x.get("overheat_above"):
            t.append(tr(f"aus bei Luft über {_num(x['overheat_above'])} °C", f"off when the air is above {_num(x['overheat_above'])} °C"))
        if x.get("moon_wander") and x.get("wave_lights") and (x.get("moon_mode") or "schedule") != "off":
            t.append(tr("Mond wandert über die Lichtwelle", "moon wanders over the light wave"))
        if x.get("moon_entity") and not (x.get("moon_wander") and x.get("wave_lights")):
            mode, pct = x.get("moon_mode") or "schedule", _num(x.get("moon_brightness_pct") or 5)
            if mode == "real":
                t.append(tr(f"Mondlicht {x['moon_entity']} nach echtem Mond, Vollmond {pct} %",
                            f"moonlight {x['moon_entity']} by the real moon, full moon {pct} %"))
            elif mode != "off":
                t.append(tr(f"Mondlicht {x['moon_entity']} {_hm(x.get('moon_on_time'))}-{_hm(x.get('moon_off_time'))} Uhr, {pct} %",
                            f"moonlight {x['moon_entity']} {_hm(x.get('moon_on_time'))}-{_hm(x.get('moon_off_time'))}, {pct} %"))
        add("light", "; ".join(t))
    if "pumps" in mods and (x := d.get("pumps")):
        add("pumps", "; ".join(
            f"{p.get('pump_name')} ({_pick(_PUMP.get(p.get('pump_type'), p.get('pump_type', '')), i)})"
            + (tr(", mit Strommessung", ", with power sensor") if p.get("pump_power_sensor") else "")
            for p in x
        ))
    if "fan" in mods and (x := d.get("fan")):
        t = [str(x.get("entity"))]
        if x.get("trigger_sensor"):
            t.append(tr(f"an ab {_num(x.get('on_above'))}, aus unter {_num(x.get('off_below'))} ({x['trigger_sensor']})",
                        f"on above {_num(x.get('on_above'))}, off below {_num(x.get('off_below'))} ({x['trigger_sensor']})"))
            if x.get("pause_after_mister_min"):
                w = _num(x["pause_after_mister_min"])
                t.append(tr(f"nicht während und {w} min nach dem Nebler", f"not during and {w} min after the mister"))
        if x.get("fixed_times"):
            t.append(tr(f"zusätzlich um {x['fixed_times']} Uhr je {_num(x.get('fixed_run_min') or 0)} min",
                        f"also at {x['fixed_times']} for {_num(x.get('fixed_run_min') or 0)} min each"))
        add("fan", "; ".join(t))
    if "heater" in mods and (x := d.get("heater")):
        stage = str(x.get("stage", "1"))
        t = [f"{_pick(_HEATER.get(stage, stage), i)}, {x.get('entity')}"]
        if stage == "3":
            t.append(tr(
                f"an unter {_num(x.get('on_below'))} °C, aus ab {_num(x.get('off_above'))} °C, "
                f"Notaus {_num(x.get('hard_off_above'))} °C, Alarm unter {_num(x.get('alarm_below'))} °C",
                f"on below {_num(x.get('on_below'))} °C, off above {_num(x.get('off_above'))} °C, "
                f"cut-off {_num(x.get('hard_off_above'))} °C, alarm below {_num(x.get('alarm_below'))} °C"))
            if x.get("night_setback"):
                t.append(tr(f"nachts {_hm(x.get('setback_from') or '22:00')}-{_hm(x.get('setback_to') or '07:00')} Uhr {_num(x['night_setback'])} °C tiefer",
                            f"at night {_hm(x.get('setback_from') or '22:00')}-{_hm(x.get('setback_to') or '07:00')} {_num(x['night_setback'])} °C lower"))
        add("heater", "; ".join(t))
    if "mister" in mods and (x := d.get("mister")):
        add("mister", tr(
            f"{x.get('entity')}; Tag {_num(x.get('day_on_below'))}-{_num(x.get('day_off_above'))} %, "
            f"Nacht {_num(x.get('night_on_below'))}-{_num(x.get('night_off_above'))} %; "
            f"max. {_num(x.get('max_runtime_min'))} min, Pause {_num(x.get('min_pause_min'))} min",
            f"{x.get('entity')}; day {_num(x.get('day_on_below'))}-{_num(x.get('day_off_above'))} %, "
            f"night {_num(x.get('night_on_below'))}-{_num(x.get('night_off_above'))} %; "
            f"max {_num(x.get('max_runtime_min'))} min, pause {_num(x.get('min_pause_min'))} min")
            + ((tr(f"; zusätzlich um {x['fixed_times']} Uhr je {_num(x.get('fixed_run_min') or 0)} min",
                    f"; also at {x['fixed_times']} for {_num(x.get('fixed_run_min') or 0)} min each")) if x.get("fixed_times") else "")
            + (tr(f"; Wasservorrat {x['reservoir_sensor']}", f"; reservoir {x['reservoir_sensor']}") if x.get("reservoir_sensor") else ""))
    if "sensors" in mods and (x := d.get("sensors")):
        t = []
        if x.get("water_temp_sensors"):
            t.append(tr(f"{len(x['water_temp_sensors'])} Wassertemperatur-Sensor(en)", f"{len(x['water_temp_sensors'])} water temperature sensor(s)"))
        if x.get("water_temp_alarm_above"):
            t.append(tr(f"Warnung Wasser über {_num(x['water_temp_alarm_above'])} °C", f"warning water above {_num(x['water_temp_alarm_above'])} °C"))
        if x.get("air_temp_sensor"):
            lo, hi = x.get("air_temp_alarm_below"), x.get("air_temp_alarm_above")
            lim = " (" + ", ".join(
                ([tr(f"Warnung unter {_num(lo)} °C", f"warning below {_num(lo)} °C")] if lo else [])
                + ([tr(f"über {_num(hi)} °C", f"above {_num(hi)} °C")] if hi else [])
            ) + ")" if (lo or hi) else ""
            t.append(tr("Lufttemperatur", "air temperature") + lim)
        if x.get("air_humidity_sensor"):
            h = x.get("humidity_alarm_below")
            t.append(tr("Luftfeuchtigkeit", "air humidity") + (tr(f" (Warnung unter {_num(h)} %)", f" (warning below {_num(h)} %)") if h else ""))
        add("sensors", ", ".join(t) or "-")
    if "feeding" in mods and (x := d.get("feeding")):
        times = [_hm(x[k]) for k in ("feed_time_1", "feed_time_2", "feed_time_3") if x.get(k)]
        t = [tr("um ", "at ") + ", ".join(times)]
        if x.get("foods"):
            t.append(tr("Sorten: ", "foods: ") + ", ".join(x["foods"]))
        plan = x.get("plan") or {}
        if plan:
            t.append(tr("Woche: ", "week: ") + "; ".join(
                f"{_pick(_DAYS[k], i)} {', '.join(plan.get(k) or []) or tr('Fasten', 'fasting')}" for k in _DAYS if k in plan
            ))
        t.append(tr("Erinnerung an" if x.get("feed_reminder") else "keine Erinnerung", "reminder on" if x.get("feed_reminder") else "no reminder"))
        if x.get("feeder_entity"):
            pause = x.get("feeder_feeding_mode", True) and "pumps" in mods
            t.append(tr("Futterautomat ", "automatic feeder ") + str(x["feeder_entity"])
                     + (tr(" mit Pumpenpause", " with pump pause") if pause else ""))
        add("feeding", "; ".join(t))
    if "water_changes" in mods and (x := d.get("water_changes")):
        liters = water_change_liters(x.get("volume_l"), x.get("percent"))
        t = tr(f"alle {_num(x.get('interval_days'))} Tage {_num(x.get('percent'))} %", f"every {_num(x.get('interval_days'))} days {_num(x.get('percent'))} %")
        if liters:
            t += tr(f" von {_num(x['volume_l'])} l = {liters} Liter", f" of {_num(x['volume_l'])} l = {liters} litres")
        if x.get("reminder"):
            t += tr(f"; Erinnerung {_hm(x.get('reminder_time'))} Uhr", f"; reminder at {_hm(x.get('reminder_time'))}")
        add("water_changes", t)
    if "additives" in mods and (x := d.get("additives")):
        add("additives", "; ".join(
            f"{a.get('additive_name')}" + (f" {a['additive_dose']}" if a.get("additive_dose") else "")
            + tr(f" alle {_num(a.get('additive_interval_days'))} Tage", f" every {_num(a.get('additive_interval_days'))} days")
            for a in x
        ))
    if "filters" in mods and (x := d.get("filters")):
        add("filters", "; ".join(
            f"{f.get('filter_name')}"
            + tr(f" alle {_num(f.get('filter_interval_days'))} Tage", f" every {_num(f.get('filter_interval_days'))} days")
            for f in x
        ))
    if "water_values" in mods and (x := d.get("water_values")):
        names = ", ".join(_pick(_VALUES.get(v, v), i) for v in x.get("values") or [])
        add("water_values", tr(
            f"{names}; {_pick(_METHOD.get(x.get('test_method'), x.get('test_method', '')), i)}; alle {_num(x.get('interval_days'))} Tage",
            f"{names}; {_pick(_METHOD.get(x.get('test_method'), x.get('test_method', '')), i)}; every {_num(x.get('interval_days'))} days"))
    if "uvb" in mods and (x := d.get("uvb")):
        add("uvb", tr(f"{x.get('uvb_entity')}, tauschen nach {_num(x.get('uvb_replace_hours') or 3000)} h",
                      f"{x.get('uvb_entity')}, replace after {_num(x.get('uvb_replace_hours') or 3000)} h"))
    if "topup" in mods and (x := d.get("topup")):
        t = [str(x.get("topup_level_sensor") or "-")]
        if x.get("topup_pump"):
            t.append(tr(f"Pumpe {x['topup_pump']} höchstens {_num(x.get('topup_max_run_s'))} s je Füllung, "
                        f"{_num(x.get('topup_max_day_s'))} s am Tag, {_num(x.get('topup_min_pause_min'))} min Pause",
                        f"pump {x['topup_pump']} at most {_num(x.get('topup_max_run_s'))} s per fill, "
                        f"{_num(x.get('topup_max_day_s'))} s a day, {_num(x.get('topup_min_pause_min'))} min pause"))
        else:
            t.append(tr("ohne Pumpe, nur Warnungen", "no pump, warnings only"))
        if x.get("topup_overflow_sensor"):
            t.append(tr("Überlauf ", "overflow ") + str(x["topup_overflow_sensor"]))
        if x.get("topup_leak_sensors"):
            t.append(tr("Leck ", "leak ") + ", ".join(x["topup_leak_sensors"]))
        add("topup", "; ".join(t))
    if "co2" in mods and (x := d.get("co2")):
        t = [tr(f"Ventil {x.get('co2_valve')} ab {_num(x.get('co2_lead_min'))} min vor Licht an bis "
                f"{_num(x.get('co2_early_off_min'))} min vor Licht aus",
                f"valve {x.get('co2_valve')} from {_num(x.get('co2_lead_min'))} min before light on until "
                f"{_num(x.get('co2_early_off_min'))} min before light off")]
        if x.get("co2_on_time") and "light" not in mods:
            t.append(tr("Licht ", "light ") + f"{_hm(x['co2_on_time'])}-{_hm(x.get('co2_off_time'))}")
        if x.get("co2_ph_sensor"):
            t.append(tr(f"zu unter pH {_num(x.get('co2_ph_min'))}", f"closed below pH {_num(x.get('co2_ph_min'))}"))
        add("co2", "; ".join(t))
    n = d.get("notifications") or {}
    services = n.get("notify_services") or []
    lines.append(tr(
        f"- **Warnungen:** {', '.join(services) if services else 'keine Handys'}; Alarm nach {_num(n.get('alarm_delay_min', 15))} min",
        f"- **Warnings:** {', '.join(services) if services else 'no phones'}; alarm after {_num(n.get('alarm_delay_min', 15))} min"))
    return "\n".join(lines)
