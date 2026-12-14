"""Simulated tank for the test mode (pure Python): virtual sensors that react to the simulated devices.

The simulation only ever writes virtual values, never real entities.
"""
from __future__ import annotations

from typing import Any, Callable

AMBIENT_C = 21.0  # room temperature the water cools down to
HEAT_C_PER_H = 0.9  # water warms up this much per hour with the heater on
COOL_PER_H = 0.08  # share of the difference to the room that is lost per hour
MIST_PCT_PER_H = 25.0  # humidity gain per hour with the mister on
HUM_REST_PCT = 60.0  # humidity the air relaxes to without mister
HUM_RELAX_PER_H = 0.25
POWER_W = {"heater": 150.0, "pump": 12.0, "light": 20.0, "fan": 3.0, "mister": 15.0}


def _list(v: Any) -> list[str]:
    if isinstance(v, (list, tuple)):
        return [x for x in v if x]
    return [v] if v else []


def _num(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class Simulator:
    def __init__(self, data: dict[str, Any]) -> None:
        d = data
        self.heater = (d.get("heater") or {}).get("entity")
        self.mister = (d.get("mister") or {}).get("entity")
        self.fan = (d.get("fan") or {}).get("entity")
        light = d.get("light") or {}
        self.light = light.get("entity")
        self.socket = light.get("socket")
        self.pumps = [p.get("pump_entity") for p in d.get("pumps") or [] if p.get("pump_entity")]
        s = d.get("sensors") or {}
        self.water = _list(s.get("water_temp_sensors")) + _list((d.get("heater") or {}).get("temp_sensors"))
        self.water = list(dict.fromkeys(self.water))
        self.air = _list(s.get("air_temp_sensor"))
        self.hum = list(dict.fromkeys(_list(s.get("air_humidity_sensor")) + _list((d.get("mister") or {}).get("humidity_sensor"))))
        # power sensor -> (watched switch(es), watts when on)
        self.power: dict[str, tuple[list[str], float]] = {}
        if (d.get("heater") or {}).get("power_sensor") and self.heater:
            self.power[d["heater"]["power_sensor"]] = ([self.heater], POWER_W["heater"])
        for p in d.get("pumps") or []:
            if p.get("pump_power_sensor") and p.get("pump_entity"):
                self.power[p["pump_power_sensor"]] = ([p["pump_entity"]], POWER_W["pump"])
        if light.get("power_sensor"):
            self.power[light["power_sensor"]] = ([x for x in (self.socket, self.light) if x], POWER_W["light"])
        if (d.get("fan") or {}).get("power_sensor") and self.fan:
            self.power[d["fan"]["power_sensor"]] = ([self.fan], POWER_W["fan"])
        if (d.get("mister") or {}).get("power_sensor") and self.mister:
            self.power[d["mister"]["power_sensor"]] = ([self.mister], POWER_W["mister"])

    def devices(self) -> list[str]:
        ids = [self.heater, self.mister, self.fan, self.light, self.socket, *self.pumps]
        return [i for i in ids if i]

    def sensors(self) -> list[str]:
        return [*self.water, *self.air, *self.hum, *self.power]

    def seed(self, get: Callable[[str], Any], put: Callable[[str, str, dict], None]) -> None:
        """Copy the current real values into the simulation, so it starts where the tank is now."""
        for eid in self.devices():
            o = get(eid)
            put(eid, o.state if o and o.state in ("on", "off") else "off", dict(o.attrs) if o else {})
        for eid in self.water:
            o = get(eid)
            put(eid, _fmt(_num(o.state if o else None, 23.5)), {})
        for eid in self.air:
            o = get(eid)
            put(eid, _fmt(_num(o.state if o else None, AMBIENT_C)), {})
        for eid in self.hum:
            o = get(eid)
            put(eid, _fmt(_num(o.state if o else None, 70.0)), {})
        for eid in self.power:
            put(eid, "0.0", {})

    def step(self, get: Callable[[str], Any], put: Callable[[str, str, dict], None], dt_s: float) -> None:
        """Advance the simulated sensors by dt_s seconds of simulated time."""
        if dt_s <= 0:
            return
        parts = max(1, int(dt_s // 300) + 1)  # sub-steps of at most 5 minutes keep fast forward accurate
        for _ in range(parts):
            self._step(get, put, dt_s / parts)

    def _step(self, get: Callable[[str], Any], put: Callable[[str, str, dict], None], dt_s: float) -> None:
        h = dt_s / 3600.0
        on = lambda eid: bool(eid) and (o := get(eid)) is not None and o.state == "on"  # noqa: E731
        heating = on(self.heater)
        misting = on(self.mister)
        lamp = on(self.light) or on(self.socket)
        for eid in self.water:
            t = _num((get(eid) or None) and get(eid).state, 23.5)
            t += (HEAT_C_PER_H if heating else 0.0) * h - (t - AMBIENT_C) * COOL_PER_H * h
            put(eid, _fmt(t), {})
        for eid in self.air:
            t = _num((get(eid) or None) and get(eid).state, AMBIENT_C)
            target = AMBIENT_C + (1.0 if lamp else 0.0)
            t += (target - t) * min(1.0, 0.5 * h)
            put(eid, _fmt(t), {})
        for eid in self.hum:
            v = _num((get(eid) or None) and get(eid).state, 70.0)
            v += (MIST_PCT_PER_H if misting else 0.0) * h + (HUM_REST_PCT - v) * HUM_RELAX_PER_H * h
            put(eid, _fmt(max(0.0, min(100.0, v))), {})
        for eid, (switches, watts) in self.power.items():
            put(eid, _fmt(watts if any(on(s) for s in switches) else 0.0), {})


def _fmt(v: float) -> str:
    return f"{v:.4f}"
