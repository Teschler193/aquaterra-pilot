# Aquaterra Pilot

![Aquaterra Pilot card, day](docs/img/scene-day.png)

Home Assistant integration (HACS) that bundles the automations for a tank in one place:
light (day, sunrise, sunset), pumps/filter, fan, heater, mister and sensors,
plus tracking of feeding, water changes, additives and water values.

You set up a **virtual tank** (aquarium, paludarium or terrarium), pick the modules you have,
and assign your own entities. Works with any switchable or measuring sockets, no specific brands.

**Status:** early development (v0.2.1). Setup dialog, options dialog, dashboard card with night mode and logbook, control (light, heater, pumps, mister, fan, watchdogs, warnings) and reminders exist. Control is **off by default**, see below.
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

The entities of the integration carry an entity category, so Home Assistant does not offer them to Alexa, Google or Assist automatically.

## Test mode (safe development)
Every tank has a switch **Test mode**, **on by default**. While it is on, nothing reaches real devices or phones. The controller reads the real sensors but only simulates its switching and logs what it *would* do (card -> Logbook, section "Testmodus"). To try situations, use the services `aquaterra_pilot.set_virtual` (for example `entity_id: sensor.my_water_temperature`, `state: "17"`) and `aquaterra_pilot.clear_virtual`. Real entities are never changed. Turn test mode off only when you want the tank to be really controlled (and the Control switch on).

## Tracking and logbook
Reminders go to the phones chosen in the setup, once per day until done: feeding at the set times (from the weekly plan), water change after the interval (with litres when the tank volume is known), additives and water value tests per their interval. The **Logbook** button on the card opens a dialog to log feeding, water change, additives, water values (GH/KH in degrees dH) and notes.

## Heater stages
1. On/off only
2. With power measurement (watchdog)
3. With temperature sensor and hard cut-off

## Installation (HACS, custom repository)
HACS -> three dots -> Custom repositories -> add this repo as type "Integration".

## License
MIT
