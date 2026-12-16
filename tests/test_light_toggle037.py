"""0.3.7: light by hand (toggle) and back to the schedule."""
import copy

from tests._load import load
from tests.test_controller import D, FULL, FakeIo, run

ctl = load("controller")


def make(enabled=True, stage="2"):
    c = copy.deepcopy(FULL)
    c["modules"] = ["light"]
    c["light"]["stage"] = stage
    io = FakeIo()
    t = ctl.TankController(c, io, "Palu", "de")
    t.set_enabled(enabled)
    io.set("light.lamp", "off")
    io.set("switch.sock", "off")
    return t, io


def lamp_on(io):
    return io.states["light.lamp"].is_on


def test_hand_off_during_day_lasts_until_next_light_on():
    t, io = make()
    run(t, D(12), D(12, 1))
    assert lamp_on(io)
    assert t.toggle_light() == "off"
    run(t, D(12, 2))
    assert not lamp_on(io) and io.states["switch.sock"].is_on  # lamp off, socket stays for a quick "on"
    assert t.snapshot.light_manual == "off"
    run(t, D(15, 30), D(16, 30), D(23))  # sunset and night: stays off
    assert not lamp_on(io)
    run(t, D(8, 0, day=15), D(8, 1, day=15))  # next sunrise: schedule again
    assert lamp_on(io) and t.light_manual is None


def test_toggle_on_during_light_period_jumps_to_schedule():
    t, io = make()
    run(t, D(8, 30))
    t.toggle_light()  # off
    run(t, D(8, 31))
    assert not lamp_on(io)
    assert t.toggle_light() == "schedule"
    run(t, D(8, 32), D(8, 33))
    assert lamp_on(io)
    pct = round(io.states["light.lamp"].attrs["brightness"] / 2.55)
    assert 50 <= pct <= 60  # mid-sunrise, not full day brightness
    assert t.light_manual is None


def test_hand_on_at_night_until_next_phase():
    t, io = make()
    run(t, D(22))
    assert t.toggle_light() == "on"
    run(t, D(22, 1), D(22, 2))
    assert io.states["switch.sock"].is_on and lamp_on(io)
    assert round(io.states["light.lamp"].attrs["brightness"] / 2.55) == 100
    run(t, D(23))
    assert lamp_on(io)
    t.resume_light()
    run(t, D(23, 1), D(23, 2))
    assert not lamp_on(io)


def test_hand_on_ends_with_next_phase():
    t, io = make()
    run(t, D(12))
    t.toggle_light()  # off
    run(t, D(12, 1))
    t.toggle_light()  # back to schedule (day)
    run(t, D(12, 2))
    run(t, D(5, 0, day=15))
    assert not lamp_on(io)
    t.toggle_light()  # on at night
    run(t, D(5, 1, day=15), D(5, 2, day=15))
    assert lamp_on(io)
    run(t, D(8, 0, day=15))  # sunrise begins: schedule takes over
    assert t.light_manual is None


def test_toggle_switches_even_while_control_is_off():
    t, io = make(enabled=False)
    run(t, D(22))
    t.toggle_light()
    run(t, D(22, 1), D(22, 2))
    assert lamp_on(io)
    t.toggle_light()
    run(t, D(22, 3))
    assert not lamp_on(io)


def test_toggle_on_in_light_period_while_control_is_off():
    t, io = make(enabled=False)
    io.set("switch.sock", "on")
    run(t, D(12))
    assert not lamp_on(io)  # control off: nothing switched by the schedule
    assert t.toggle_light() == "schedule"
    run(t, D(12, 1))
    assert lamp_on(io)


def test_resume_after_change_outside():
    t, io = make()
    run(t, D(12), D(12, 1))
    io.set("light.lamp", "off")
    t.note_external("light.lamp", D(12, 2))
    run(t, D(12, 2))
    assert not lamp_on(io) and t.snapshot.light_manual == "hand"
    t.resume_light()
    run(t, D(12, 3))
    assert lamp_on(io) and t.snapshot.light_manual is None


def test_stage_1_toggle():
    t, io = make(stage="1")
    run(t, D(12))
    assert lamp_on(io)
    t.toggle_light()
    run(t, D(12, 1))
    assert not lamp_on(io)
    t.toggle_light()
    run(t, D(12, 2))
    assert lamp_on(io)
