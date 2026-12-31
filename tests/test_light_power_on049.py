"""0.4.9: the light's socket goes off and on again (button on the power strip, short power cut). The lamp gets its
scheduled state again, day and night, although Home Assistant never saw it as unavailable."""
import asyncio
import importlib
import types
from datetime import datetime, timedelta

import pytest

from tests.test_glue import State, _setup
from tests.test_moon import BERLIN, SEGS

SOCK, MAIN, MOON = "switch.sock", "light.lamp", "light.moon"
DAY0 = datetime(2026, 12, 14)
NIGHT = DAY0 + timedelta(hours=20, minutes=40)
NOON = DAY0 + timedelta(hours=12)


class Tank:
    """The runtime with a lamp controller like WLED behind a socket. `real` is what the lamps do, hass only knows what
    was reported. A command to a controller without power (or still starting) fails."""

    def __init__(self, monkeypatch, start, segs=SEGS, **light):
        _setup()
        self.mod = importlib.import_module("aquaterra_pilot.runtime")
        self.now = start
        clock = types.SimpleNamespace(now=lambda: self.now, utcnow=lambda: self.now,
                                      parse_datetime=datetime.fromisoformat)
        monkeypatch.setattr(self.mod, "dt_util", clock)
        self.known, self.real, self.calls, self.seen = {}, {}, [], []
        self.up = True
        self.segs = list(segs)
        self.hass = types.SimpleNamespace(
            config=types.SimpleNamespace(language="de", latitude=BERLIN[0], longitude=BERLIN[1]),
            services=types.SimpleNamespace(async_call=self._call),
            states=types.SimpleNamespace(get=self.known.get), async_create_task=lambda coro: self.tasks.append(coro), sent=[])
        self.tasks = []
        cfg = {"stage": "3", "entity": MAIN, "socket": SOCK, "on_time": "08:00:00", "off_time": "20:00:00", "ramp_min": 30,
               "moon_on_time": "20:30:00", "moon_off_time": "23:00:00", "moon_brightness_pct": 5, **light}
        if segs:
            cfg.update(wave_lights=self.segs, moon_wander=True)
        entry = types.SimpleNamespace(entry_id="e1", title="P", data={
            "name": "P", "modules": ["light"], "light": cfg, "notifications": {}})
        for e in (MAIN, MOON, *self.segs):
            self.known[e] = self.real[e] = self._state("off")
        self.known[SOCK] = State("on")
        self.rt = self.mod.TankRuntime(self.hass, entry)
        asyncio.run(self.rt.async_start())
        self.rt.controller.set_enabled(True)
        self.wait(120)

    @staticmethod
    def _state(state, bri=None):
        a = {"supported_color_modes": ["rgb"]}
        if state == "on":
            a["brightness"] = bri
        return State(state, a)

    def report(self, eid, new, ctx="lamp", user=None):
        old, self.known[eid] = self.known[eid], new
        if old.state != new.state or old.attributes != new.attributes:
            self.rt._state_changed(types.SimpleNamespace(
                data={"entity_id": eid, "old_state": old, "new_state": new},
                context=types.SimpleNamespace(id=ctx, user_id=user, parent_id=None)))

    async def _call(self, domain, service, data, blocking=False, context=None):
        eid = data.get("entity_id")
        if eid is None:
            return
        self.calls.append((service, dict(data)))
        if eid.startswith("light."):
            if not self.up:
                raise RuntimeError("no answer")
            on = service == "turn_on"
            self.real[eid] = self._state("on" if on else "off", round(data.get("brightness_pct", 100) * 2.55) if on else None)
            self.seen.append(self.bright())
            self.report(eid, self.real[eid], context.id)
        else:
            self.report(eid, State("on" if service == "turn_on" else "off"), context.id)

    def drain(self):
        async def go():
            while self.tasks:
                await self.tasks.pop(0)
        asyncio.run(go())

    def wait(self, seconds):
        """Time passes, with the regular tick every 30 seconds."""
        end = self.now + timedelta(seconds=seconds)
        while self.now + timedelta(seconds=30) <= end:
            self.now += timedelta(seconds=30)
            asyncio.run(self.rt.tick())
            self.drain()
        self.now = end

    def bright(self):
        """Lamps that really shine brighter than moonlight."""
        if self.segs and self.real[MAIN].state != "on":
            return []
        return [e for e in (self.segs or [MAIN, MOON]) if self.real[e].state == "on" and self.real[e].attributes["brightness"] > 20]

    def lit(self):
        return {e: round(o.attributes["brightness"] / 2.55) for e, o in self.real.items() if o.state == "on"}

    def off(self, user=None):
        self.up = False
        self.report(SOCK, State("off"), "strip", user)
        self.drain()

    def on(self, boot, order=None, after=4, user=None):
        """The socket comes on; the controller is there `after` seconds later with the state `boot` {entity: percent}."""
        self.report(SOCK, State("on"), "strip", user)
        self.drain()
        self.now += timedelta(seconds=after)
        self.up = True
        for e in (MAIN, *self.segs):
            self.real[e] = self._state("on", round(boot[e] * 2.55)) if e in boot else self._state("off")
        self.calls.clear()
        self.seen.clear()
        for e in order or (*self.segs, MAIN):
            self.report(e, self.real[e])
            self.drain()  # the first report already starts a tick, the others are still unknown then

    def blink(self, boot, **kw):
        self.off()
        self.now += timedelta(seconds=2)
        self.on(boot, **kw)


ALL_ON = {e: 100 for e in SEGS}  # main light off, every segment at full brightness


@pytest.mark.parametrize("order", [None, (MAIN, *SEGS)])
@pytest.mark.parametrize("user", [None, "somebody"])
def test_moon_comes_back_after_a_short_off_and_on(monkeypatch, order, user):
    t = Tank(monkeypatch, NIGHT)
    moon = t.lit()
    assert set(moon) == {MAIN, "light.seg1"} and moon["light.seg1"] == 5
    t.off(user)
    t.now += timedelta(seconds=2)
    t.on(ALL_ON, order, user=user)
    t.wait(30)
    assert t.lit() == moon and not any(t.seen)
    assert t.rt.controller.snapshot.light_manual is None
    assert not [c for c in t.calls if c[1]["entity_id"] == SOCK]  # the integration leaves the socket alone
    t.wait(120)
    t.calls.clear()
    t.wait(300)
    assert not t.calls and t.lit() == moon  # and then it is quiet again


def test_nothing_is_sent_while_the_controller_starts(monkeypatch):
    t = Tank(monkeypatch, NIGHT)
    t.off()
    t.calls.clear()
    t.report(SOCK, State("on"), "strip")
    t.drain()
    assert not t.calls


def test_controller_that_starts_bright_is_dimmed_at_once(monkeypatch):
    t = Tank(monkeypatch, NIGHT)
    moon = t.lit()
    t.blink({MAIN: 50, **ALL_ON})
    assert t.lit() == moon  # without waiting for the next regular tick


def test_lamp_that_never_reports_its_new_state(monkeypatch):
    t = Tank(monkeypatch, NIGHT)
    moon = t.lit()
    t.blink({MAIN: 100, **ALL_ON}, order=("light.seg1",))  # the others are still taken for dark
    t.wait(30)
    assert t.lit() == moon


def test_moonrise_right_after_the_interruption(monkeypatch):
    t = Tank(monkeypatch, DAY0 + timedelta(hours=20, minutes=20))
    t.now = DAY0 + timedelta(hours=20, minutes=29, seconds=40)
    assert not t.lit()
    t.blink(ALL_ON)
    assert MAIN not in t.lit()
    t.wait(60)
    assert set(t.lit()) == {MAIN, "light.seg1"} and not any(t.seen)


def test_daylight_comes_back_too(monkeypatch):
    t = Tank(monkeypatch, NOON)
    day = t.lit()
    t.blink({"light.seg1": 50, "light.seg2": 50})
    t.wait(30)
    assert t.lit() == day == {MAIN: 100, **ALL_ON}


@pytest.mark.parametrize("moon", [MAIN, MOON])
def test_moon_on_the_main_lamp_or_on_its_own_lamp(monkeypatch, moon):
    t = Tank(monkeypatch, NIGHT, segs=(), moon_entity=moon)
    assert t.lit() == {moon: 5}
    t.off()
    t.report(moon, t._state("off"))  # it loses its power and says so
    t.drain()
    t.now += timedelta(seconds=2)
    t.on({})
    if moon == MOON:
        t.real[MOON] = t._state("off")
        t.report(MOON, t.real[MOON])
    t.wait(60)
    assert t.lit() == {moon: 5}


def test_lamp_switched_by_hand_still_pauses(monkeypatch):
    t = Tank(monkeypatch, NIGHT)
    t.real[MAIN] = t._state("off")
    t.now += timedelta(minutes=5)
    t.report(MAIN, t.real[MAIN], "remote")  # no start before it: somebody's hand
    t.wait(600)
    assert MAIN not in t.lit()


def test_hand_during_the_start_wins(monkeypatch):
    t = Tank(monkeypatch, NIGHT)
    t.blink(ALL_ON)
    t.now += timedelta(seconds=5)
    t.real[MAIN] = t._state("off")
    t.report(MAIN, t.real[MAIN], "app", user="somebody")
    t.wait(600)
    assert MAIN not in t.lit()


def test_light_off_by_button_stays_off(monkeypatch):
    t = Tank(monkeypatch, NOON)
    asyncio.run(t.rt.async_toggle_light())
    t.drain()
    assert MAIN not in t.lit()
    t.blink({MAIN: 100, **ALL_ON})
    t.wait(300)
    assert MAIN not in t.lit()


def test_socket_off_by_hand_stays_off_in_the_dark(monkeypatch):
    t = Tank(monkeypatch, NIGHT)
    t.off()
    for e in (MAIN, *SEGS):
        t.report(e, State("unavailable"))
    t.calls.clear()
    t.wait(3 * 3600)
    assert t.known[SOCK].state == "off" and not t.calls


def test_socket_that_did_not_answer_keeps_a_pause(monkeypatch):
    t = Tank(monkeypatch, NIGHT)
    t.rt.controller.light_ctl.paused = True
    t.report(SOCK, State("unavailable"), "strip")
    t.report(SOCK, State("on"), "strip")
    t.drain()
    assert t.rt.controller.light_ctl.paused  # only the radio was gone, the lamp still has what was set by hand
