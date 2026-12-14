"""Texts of warnings (German and English), pure Python."""
from __future__ import annotations

from typing import Any

_ALARMS: dict[str, tuple[str, str]] = {
    "heater_temp_low": (
        "Wassertemperatur {value:.1f} °C ist unter {limit:.1f} °C.",
        "Water temperature {value:.1f} °C is below {limit:.1f} °C.",
    ),
    "heater_temp_high": (
        "Wassertemperatur {value:.1f} °C ist zu hoch, die Heizung wurde hart abgeschaltet (Grenze {limit:.1f} °C).",
        "Water temperature {value:.1f} °C is too high, the heater was cut off (limit {limit:.1f} °C).",
    ),
    "heater_sensor_lost": (
        "Kein Temperatursensor für die Heizung erreichbar, Heizung aus Sicherheitsgründen abgeschaltet.",
        "No temperature sensor reachable for the heater, heater switched off for safety.",
    ),
    "heater_no_power": (
        "Heizung ist an, nimmt aber keinen Strom auf (defekt, Thermostat oder Stecker?).",
        "Heater is on but draws no power (defective, thermostat or plug?).",
    ),
    "pump_no_power": (
        "Pumpe »{name}« ist an, läuft aber nicht (zu wenig Leistung: {power:.1f} W).",
        "Pump \"{name}\" is on but not running (too little power: {power:.1f} W).",
    ),
    "mister_runtime": (
        "Nebler lief {minutes} Minuten ohne die Luftfeuchtigkeit zu erreichen (Wasser leer?). Er wurde abgeschaltet.",
        "Mister ran {minutes} minutes without reaching the humidity target (out of water?). It was switched off.",
    ),
    "sensor_unavailable": (
        "Sensor {entity} ist seit {minutes} Minuten nicht erreichbar.",
        "Sensor {entity} has been unavailable for {minutes} minutes.",
    ),
    "sensor_diff": (
        "Die Wassertemperatursensoren weichen um {diff:.1f} °C voneinander ab.",
        "The water temperature sensors differ by {diff:.1f} °C.",
    ),
}

_TITLE = {
    "raised": ("{tank}: Warnung", "{tank}: Warning"),
    "repeat": ("{tank}: Warnung besteht weiter", "{tank}: Warning still active"),
    "cleared": ("{tank}: behoben", "{tank}: resolved"),
}


def _lang(lang: str) -> int:
    return 0 if (lang or "").lower().startswith("de") else 1


def alarm_text(key: str, params: dict[str, Any], lang: str) -> str:
    pair = _ALARMS.get(key.split(":")[0])
    if pair is None:
        return key
    try:
        return pair[_lang(lang)].format(**params)
    except (KeyError, ValueError):
        return pair[_lang(lang)]


def notification(kind: str, key: str, params: dict[str, Any], tank: str, lang: str) -> tuple[str, str]:
    """Return (title, message) for a notification event."""
    title = _TITLE[kind][_lang(lang)].format(tank=tank)
    return title, alarm_text(key, params, lang)
