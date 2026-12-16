# Aquaterra Pilot

[![Tests](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/tests.yml/badge.svg)](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/tests.yml) [![Validate](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/validate.yml/badge.svg)](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/validate.yml)

![Aquaterra Pilot card, day](docs/img/scene-day.png)

Home Assistant integration (Marketplace, formerly HACS) that bundles the automations for a tank in one place:
light (day, sunrise, sunset), pumps/filter, fan, heater, mister and sensors,
plus tracking of feeding, water changes, additives and water values.

You set up a **virtual tank** (aquarium, paludarium or terrarium), pick the modules you have,
and assign your own entities. Works with any switchable or measuring sockets, no specific brands.

**Status:** early development (v0.3.6). Setup dialog, options dialog, dashboard card with night mode and logbook, control (light, heater, pumps, mister, fan, watchdogs, warnings) and reminders exist. Control is **off by default**, see below.
See [CHANGELOG.md](CHANGELOG.md) for what each version added and what is planned.

## Setup and changing settings
Add the integration and answer the questions for the modules you have. A readable summary is shown before anything is saved. Later, open **Configure** on the integration to redo a single module (or the warnings), switch modules on or off, or start over, without losing the rest.

## Dashboard card
The integration ships the card `aquaterra-pilot-card` and loads it automatically (no resource entry needed).
Add it to a dashboard via *Add card -> Aquaterra Pilot*. **No entity input needed:** the card takes light, pumps, fan, heater, mister and sensors from the setup of your tank automatically. Anything you fill in by hand overrides the setup. With several tanks add `tank: <name>` (default is the first one). A **visual editor** lets you pick the entities from drop-down lists, no YAML needed.

The scene shows only the parts you set up (filter and pipes, air pump with hose and bubbles, fan, heater, mister). Below the picture are buttons for the control switch, light, pump, air pump, fan, heater and mister, and a **Logbook** button.

![Aquaterra Pilot card, night](docs/img/scene-night.png)

**Night mode:** when the sun is down (`sun.sun`) the card shows a night sky and dims the scene. Set `night: on` or `night: off` to force it.

```yaml
# The entity names below are only examples. Replace every one with your own entities.
type: custom:aquaterra-pilot-card
light: light.my_light            # CHANGE ME: your own entity, on = lamp glows
pump: switch.my_pump             # optional, off = water stops flowing
heater: switch.my_heater         # optional, on = heater shimmers
mister: switch.my_mister         # optional, on = mist
water_temp: sensor.water_temperature
air_temp: sensor.air_temperature
humidity: sensor.air_humidity
tap_toggle: false                # true = tapping lamp/pump/heater/mister toggles it
show_controls: true              # buttons below the picture
night: auto                      # auto | on | off
```

On Home Assistant 2026.11 or newer the card is also offered as an automatic section (*Add section -> Automatic section -> Community sections -> Aquaterra Pilot*). If it does not fill the whole width there, add the card with *Add card* instead.

The scene is generated from `docs/preview/paludarium.html` with `python3 tools/build_card.py`.

## Control and warnings
Each tank has a switch **Control**. It is off after setup, so nothing is switched until you turn it on. Warnings and the status sensors (Problem, Light phase, Heater state, Water temperature) work while it is off. Do not run old automations and this control on the same device at the same time.

**Comparing with existing automations:** while Control is off, the integration still decides what it would do. The **Logbook** dialog on the card lists what it would have switched (each change once, not every 30 seconds). Let your old automations run, watch the list for a few days, then switch them off and turn Control on. See [docs/MIGRATION.md](docs/MIGRATION.md).

Warnings go to the phones chosen in the setup, after the alarm delay (default 15 minutes):
- water temperature too low or too high (heater stage 3), sensors that are gone or silent, water sensors that disagree,
- air temperature too low or too high and air humidity too low (module Sensors, limits set there, 0 = no warning),
- a pump, the light's socket or lamp, the heater, mister or fan that is unavailable, so it cannot be switched,
- pumps, heater or fan that are on but draw no power, a mister that does not reach the humidity.

**Light settings while running:** every tank with a light gets the entities **Light on** and **Light off** (times) and, for lamps that Home Assistant can dim, **Day brightness**. Change them on a dashboard or in an automation; the change applies at once, without restarting the tank, and the options dialog shows the new values. Helpers such as `input_datetime` for the light times are no longer needed.

**Day colour** (colour lamps, stages 3 and 4): either a colour temperature (default 4500 K) or an own colour, for example a mix of red and blue with the white channel for plants. Lamps with a white channel (RGBW) get it, other colour lamps the plain RGB colour.

**Light socket** (lamps that Home Assistant can dim, with a socket in front): the socket goes on a little before the light (lead, default 1 minute for new setups) and off a little after it (lag). If the lamp does not answer for a while although its socket is on (default 5 minutes), the socket is switched off for about 30 seconds and on again, once per outage; if the lamp still does not answer, the warning for unavailable devices follows. Existing tanks: set it under Configure, Light.

**Overheat protection** (light, needs an air temperature sensor): above the set air temperature for 2 minutes the light goes off, also if it was switched on by hand; it comes back when the air is 1 °C cooler. Off by default (0).

The entities of the integration carry an entity category, so Home Assistant does not offer them to Alexa, Google or Assist automatically.

## Tracking and logbook
Reminders go to the phones chosen in the setup, once per day until done: feeding at the set times (from the weekly plan), water change after the interval (with litres when the tank volume is known), additives and water value tests per their interval. The **Logbook** button on the card opens a dialog to log feeding, water change, additives, water values (GH/KH in degrees dH) and notes.

- **Delete and correct.** Every entry has a delete button (tap twice). Water value tests can be corrected with the pencil button; an empty field removes that value.
- **Water value history.** Each measured value gets a sensor (for example `sensor.my_tank_gh`) with the newest value. Tap a value in the card's info box (or **Water values: History** in the logbook) to see a chart of all tests. The history comes from the logbook, so a corrected or deleted value disappears from it at once. These sensors deliberately have no Home Assistant long-term statistics, because those cannot be corrected afterwards; when a value is corrected or deleted, the recorded state history of the water value sensors is cleared.
- **Temperature and humidity.** Tap the water temperature, air humidity or air temperature in the card's info box to open Home Assistant's own dialog for that sensor with its history. Long-term statistics show there when the sensor has a state class (most temperature and humidity sensors do).

## Heater stages
1. On/off only
2. With power measurement (watchdog)
3. With temperature sensor and hard cut-off

## Made with AI
This project is vibe-coded: the author (Teschler193) describes what is wanted and tests it on a real tank; the code is written by the AI assistant Claude (Anthropic). Treat it as early software: keep Control off at first and compare its logbook with what your tank does.

## Installation (Marketplace, formerly HACS)
Since Home Assistant 2026.11 HACS is built in and is called **Marketplace** (German: Marktplatz; Settings -> Marketplace).
Open **Custom repositories**, choose **Add from link** and enter `https://github.com/Teschler193/aquaterra-pilot`.
Then install **Aquaterra Pilot** from the Marketplace and restart Home Assistant.
With older Home Assistant versions use HACS: three dots -> Custom repositories -> type "Integration".

## License
MIT

## More in 0.3.0

- **Self-test** (`aquaterra_pilot.self_test`): checks that all entities of the setup exist and answer. It also runs by itself 2 minutes after start and only writes to the logbook when the result changed.
- **Pump programs and feeding mode**: pumps run always or in an interval cycle; the "Feeding mode" switch pauses them for a few minutes.
- **More watchdogs**: stale sensors and fan power.
- **Strip tests** in the logbook (colour field to value, approximate).
- Replacing existing automations: see [docs/MIGRATION.md](docs/MIGRATION.md).
