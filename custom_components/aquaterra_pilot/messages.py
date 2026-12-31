"""Texts of warnings (German and English), pure Python."""
from __future__ import annotations

from datetime import datetime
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
        "Kein Temperatursensor der Heizung liefert einen brauchbaren Wert, Heizung aus Sicherheitsgründen abgeschaltet. Bitte sofort die Wassertemperatur prüfen!",
        "No temperature sensor of the heater delivers a usable value, heater switched off for safety. Check the water temperature now!",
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
    "uvb_replace": (
        "Die UVB-Lampe war {hours} Stunden an (Grenze {limit} h). Sie gibt jetzt deutlich weniger UVB ab, auch wenn sie noch leuchtet: bitte tauschen und danach „UVB-Lampe getauscht“ drücken.",
        "The UVB lamp has been on for {hours} hours (limit {limit} h). It now gives much less UVB even though it still shines: please replace it and press \"UVB lamp replaced\" afterwards.",
    ),
    "mister_reservoir_empty": (
        "Der Wasservorrat des Neblers ist leer. Der Nebler bleibt aus, bis wieder Wasser drin ist.",
        "The mister's water reservoir is empty. The mister stays off until it has water again.",
    ),
    "sensor_unavailable": (
        "Sensor {entity} ist seit {minutes} Minuten nicht erreichbar.",
        "Sensor {entity} has been unavailable for {minutes} minutes.",
    ),
    "sensor_stale": (
        "Sensor {entity} meldet seit {minutes} Minuten keine Werte mehr (Batterie leer oder Verbindung weg?).",
        "Sensor {entity} has not reported for {minutes} minutes (battery empty or connection lost?).",
    ),
    "fan_no_power": (
        "L\u00fcfter »{name}« ist an, l\u00e4uft aber nicht (zu wenig Leistung: {power:.1f} W).",
        "Fan \"{name}\" is on but not running (too little power: {power:.1f} W).",
    ),
    "fan_no_effect": (
        "Der Lüfter lief {minutes} Minuten, aber die Luftfeuchtigkeit sinkt nicht ({value:.0f} %). Er wurde angehalten. Ist der Sensor {entity} nass geworden oder defekt, oder ist der Lüfter blockiert?",
        "The fan ran for {minutes} minutes but the air humidity does not fall ({value:.0f} %). It was stopped. Is the sensor {entity} wet or broken, or is the fan blocked?",
    ),
    "air_temp_low": (
        "Lufttemperatur {value:.1f} °C ist unter {limit:.1f} °C.",
        "Air temperature {value:.1f} °C is below {limit:.1f} °C.",
    ),
    "air_temp_high": (
        "Lufttemperatur {value:.1f} °C ist über {limit:.1f} °C.",
        "Air temperature {value:.1f} °C is above {limit:.1f} °C.",
    ),
    "humidity_low": (
        "Luftfeuchtigkeit {value:.0f} % ist unter {limit:.0f} % (Nebler oder Wassertank prüfen).",
        "Air humidity {value:.0f} % is below {limit:.0f} % (check the mister or its water tank).",
    ),
    # a terrarium heats air or ground, not water: used instead of the text above when params has "land"
    "heater_temp_low_land": (
        "Temperatur an der Heizung {value:.1f} °C ist unter {limit:.1f} °C.",
        "Temperature at the heater {value:.1f} °C is below {limit:.1f} °C.",
    ),
    "heater_temp_high_land": (
        "Temperatur an der Heizung {value:.1f} °C ist zu hoch, die Heizung wurde hart abgeschaltet (Grenze {limit:.1f} °C).",
        "Temperature at the heater {value:.1f} °C is too high, the heater was cut off (limit {limit:.1f} °C).",
    ),
    "heater_sensor_lost_land": (
        "Kein Temperatursensor der Heizung liefert einen brauchbaren Wert, Heizung aus Sicherheitsgründen abgeschaltet. Bitte sofort die Temperatur im Terrarium prüfen!",
        "No temperature sensor of the heater delivers a usable value, heater switched off for safety. Check the temperature in the terrarium now!",
    ),
    "land_warm_low": (
        "Die warme Seite hat nur {value:.1f} °C (Grenze {limit:.1f} °C). Die Tiere können sich nicht mehr aufwärmen: Wärmelampe oder Heizmatte prüfen.",
        "The warm side has only {value:.1f} °C (limit {limit:.1f} °C). The animals cannot warm up any more: check the heat lamp or heat mat.",
    ),
    "land_cool_high": (
        "Die kühle Seite hat {value:.1f} °C (Grenze {limit:.1f} °C). Die Tiere können sich nicht mehr abkühlen: Wärmequellen und Lüftung prüfen.",
        "The cool side has {value:.1f} °C (limit {limit:.1f} °C). The animals cannot cool down any more: check the heat sources and the ventilation.",
    ),
    "land_sensor_implausible": (
        "Sensor {entity} meldet {value:.1f} °C, das ist ein Sensorfehler. Der Wert wird ignoriert.",
        "Sensor {entity} reports {value:.1f} °C, which is a sensor fault. The value is ignored.",
    ),
    "light_overheat": (
        "Lufttemperatur {value:.1f} °C ist über {limit:.1f} °C, das Licht wurde ausgeschaltet. Es geht wieder an, wenn es kühler ist.",
        "Air temperature {value:.1f} °C is above {limit:.1f} °C, the light was switched off. It comes back on when it is cooler.",
    ),
    "water_temp_high": (
        "Wassertemperatur {value:.1f} °C ist über {limit:.1f} °C.",
        "Water temperature {value:.1f} °C is above {limit:.1f} °C.",
    ),
    "device_unavailable": (
        "Gerät »{name}« ist seit {minutes} Minuten nicht erreichbar und kann nicht geschaltet werden.",
        "Device \"{name}\" has been unavailable for {minutes} minutes and cannot be switched.",
    ),
    "pump_unavailable": (
        "Pumpe »{name}« ist seit {minutes} Minuten nicht erreichbar. Wasserumwälzung und Sauerstoff prüfen!",
        "Pump \"{name}\" has been unavailable for {minutes} minutes. Check water flow and oxygen!",
    ),
    "sensor_implausible": (
        "Sensor {entity} meldet {value:.1f} °C, das kann kein Wasser sein (Sensorfehler). Der Wert wird ignoriert, die übrigen Sensoren regeln weiter.",
        "Sensor {entity} reports {value:.1f} °C, which cannot be the water (sensor fault). The value is ignored, the other sensors keep control.",
    ),
    "sensor_diff": (
        "Die Wassertemperatursensoren weichen um {diff:.1f} °C voneinander ab.",
        "The water temperature sensors differ by {diff:.1f} °C.",
    ),
    "leak": (
        "Lecksensor {entity} meldet Wasser! Die Nachfüllpumpe ist aus und gesperrt.",
        "Leak sensor {entity} reports water! The top-up pump is off and locked.",
    ),
    "topup_overflow": (
        "Der Wasserstand ist zu hoch (Überlaufsensor). Die Nachfüllpumpe ist aus und gesperrt.",
        "The water level is too high (overflow sensor). The top-up pump is off and locked.",
    ),
    "topup_no_rise": (
        "Die Nachfüllpumpe lief {seconds} Sekunden, aber der Wasserstand stieg nicht (Vorrat leer, Schlauch ab, Pumpe defekt?). Nachfüllen ist gesperrt, bis du es freigibst.",
        "The top-up pump ran for {seconds} seconds but the water level did not rise (reservoir empty, hose off, pump broken?). Top-up is locked until you release it.",
    ),
    "topup_locked": (
        "Nachfüllen ist nach einem Leck oder Überlauf gesperrt. Bitte prüfen und dann freigeben.",
        "Top-up is locked after a leak or overflow. Please check, then release it.",
    ),
    "topup_day_limit": (
        "Die Nachfüllpumpe hat ihre Tageshöchstzeit ({seconds} Sekunden) erreicht und wartet bis morgen. Wasser verliert sich ungewöhnlich schnell?",
        "The top-up pump reached its daily maximum ({seconds} seconds) and waits until tomorrow. Is the tank losing water unusually fast?",
    ),
    "co2_ph_low": (
        "pH {value:.2f} ist unter {limit:.2f} (zu viel CO2?). Das CO2-Ventil ist zu, bis der pH wieder steigt.",
        "pH {value:.2f} is below {limit:.2f} (too much CO2?). The CO2 valve is closed until the pH rises again.",
    ),
    "co2_ph_lost": (
        "pH-Sensor {entity} liefert keinen gültigen Wert. Das CO2-Ventil bleibt zu.",
        "pH sensor {entity} gives no valid reading. The CO2 valve stays closed.",
    ),
    "level_sensor_lost": (
        "Wasserstandssensor {entity} liefert keinen Wert. Die Nachfüllpumpe bleibt aus.",
        "Water level sensor {entity} gives no reading. The top-up pump stays off.",
    ),
}

_TITLE = {
    "raised": ("{tank}: Warnung", "{tank}: Warning"),
    "repeat": ("{tank}: Warnung besteht weiter", "{tank}: Warning still active"),
    "cleared": ("{tank}: behoben", "{tank}: resolved"),
}


def _lang(lang: str) -> int:
    return 0 if (lang or "").lower().startswith("de") else 1


def restored(name: str, minutes: int, tank: str, lang: str) -> tuple[str, str]:
    """(title, message): a device switched off by hand was switched back on by the integration."""
    if _lang(lang) == 0:
        return f"{tank}: wieder eingeschaltet", f"»{name}« war {minutes} Minuten aus und wurde wieder eingeschaltet."
    return f"{tank}: switched back on", f"\"{name}\" was off for {minutes} minutes and was switched back on."


_MAINTENANCE = {
    "title": ("{tank}: Wartung", "{tank}: Maintenance"),
    "start": ("Bis {until} Uhr. So lange gehen Pumpe, Heizung, Nebler und Lüfter nicht von selbst an.",
              "Until {until}. Pump, heater, mister and fan do not come on by themselves until then."),
    "soon": ("Die Wartung endet um {until} Uhr. Danach gehen Pumpe, Heizung und die anderen Geräte wieder an. Ist die Heizung unter Wasser und alles angeschlossen? Mehr Zeit gibt es über „Wartung“ in der Karte.",
             "Maintenance ends at {until}. Then the pump, heater and other devices come back on. Is the heater under water and everything connected? For more time use \"Maintenance\" on the card."),
    "soon_control_off": ("Die Wartung endet um {until} Uhr. Danach gehen die Pumpen wieder an, die vorher liefen. Alles andere bleibt, wie es ist, weil die Steuerung aus ist.",
                         "Maintenance ends at {until}. Then the pumps that ran before come back on. Everything else stays as it is, because Control is off."),
    "end": ("Beendet. Alle Geräte laufen wieder nach deinen Einstellungen.",
            "Over. All devices follow your settings again."),
    "end_control_off": ("Beendet. Die Pumpen, die vorher liefen, sind wieder an. Die Steuerung ist aus: Bitte prüfe Heizung und die anderen Geräte selbst.",
                        "Over. The pumps that ran before are on again. Control is off: please check the heater and the other devices yourself."),
}


def maintenance_text(key: str, lang: str, until: datetime | None = None, tank: str = "") -> str:
    return _MAINTENANCE[key][_lang(lang)].format(until=until.strftime("%H:%M") if until else "", tank=tank)


def alarm_text(key: str, params: dict[str, Any], lang: str) -> str:
    kind = key.split(":")[0]
    pair = (_ALARMS.get(f"{kind}_land") if params.get("land") else None) or _ALARMS.get(kind)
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


def water_change_liters(volume: float | None, percent: float | None) -> int | None:
    """Litres to change for a tank volume and a percentage (None without a volume)."""
    if not volume or not percent:
        return None
    return round(float(volume) * float(percent) / 100)


def water_change_text(percent: float, volume: float | None, lang: str) -> str:
    """Reminder text for a due water change, with the amount in litres when the volume is known."""
    liters = water_change_liters(volume, percent)
    p = round(float(percent))
    if liters:
        return (
            f"Wasserwechsel f\u00e4llig: {p} % von {round(float(volume))} l = {liters} Liter wechseln."
            if _lang(lang) == 0
            else f"Water change due: {p} % of {round(float(volume))} l = change {liters} litres."
        )
    return f"Wasserwechsel f\u00e4llig: {p} % des Wassers wechseln." if _lang(lang) == 0 else f"Water change due: change {p} % of the water."
