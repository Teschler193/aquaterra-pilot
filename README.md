# Aquaterra Pilot

[![Release](https://img.shields.io/github/v/release/Teschler193/aquaterra-pilot?include_prereleases&label=release)](https://github.com/Teschler193/aquaterra-pilot/releases) [![Tests](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/tests.yml/badge.svg)](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/tests.yml) [![Validate](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/validate.yml/badge.svg)](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/validate.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Teschler193/aquaterra-pilot/blob/main/LICENSE)

**English** · [Deutsch](https://github.com/Teschler193/aquaterra-pilot/blob/main/README.de.md)

**One place in Home Assistant for everything your aquarium, paludarium or terrarium needs:** light with sunrise and sunset, pumps and filter, fan, heater, mister, sensors, warnings to your phone, and a logbook for feeding, water changes, additives and water values. Comes with an animated dashboard card.

![Aquaterra Pilot card in daylight](https://raw.githubusercontent.com/Teschler193/aquaterra-pilot/main/docs/img/scene-day.png)

You set up a **virtual tank**, pick the modules you have and assign your own entities. Any switchable or measuring socket, any lamp Home Assistant knows: no specific brands, no extra hardware.

> **Status: early development (0.3.x).** Everything below works today, but treat it as young software. After setup the **Control** switch is off, so nothing is switched until you turn it on. While it is off, the logbook shows what the integration *would* have switched, so you can compare it with your existing automations first.

## Contents
- [Features](#features)
- [Installation](#installation)
- [Getting started](#getting-started)
- [Which lamp can do what](#which-lamp-can-do-what)
- [Dashboard card](#dashboard-card)
- [Control and warnings](#control-and-warnings)
- [Heater stages](#heater-stages)
- [Logbook, reminders and water values](#logbook-reminders-and-water-values)
- [Actions](#actions)
- [Roadmap](#roadmap)
- [Made with AI](#made-with-ai)
- [Help and feedback](#help-and-feedback)

## Features
- **Light:** on/off times, sunrise and sunset by dimming, a colour wave from red to white, own day colour (also RGBW plant mixes), day brightness and times as entities you can change on a dashboard.
- **Light socket:** socket on before and off after the light, automatic restart of a lamp controller that stops answering, overheat protection (light off when the air gets too warm).
- **Pumps and filter:** any number of pumps, always on or in an interval cycle, feeding mode that pauses them, power watchdog with automatic restart.
- **Heater:** three stages from a plain switch up to temperature control with a hard cut-off.
- **Mister and fan:** humidity windows for day and night, maximum run time and pause; fan by humidity or temperature. Both can also run at **fixed times** for a few minutes (for example to keep moss on the land part damp and give all plants enough water, plus regular fresh air against mould), whatever the sensor says.
- **Warnings:** water and air temperature, humidity, sensors that fail or go silent, water sensors that disagree, devices that are unavailable or draw no power. Sent to the phones you choose, after a delay you set.
- **Logbook and reminders:** feeding plan, water changes, additives, filter care, water value tests with a chart; entries can be deleted and corrected.
- **Self-test:** checks that every entity of the setup exists and answers.
- **Dashboard card:** animated tank scene with night mode, buttons and the logbook, set up automatically.

## Installation
Since Home Assistant 2026.11, HACS is built in and called **Marketplace** (Settings → Marketplace).

1. In the Marketplace open **Custom repositories**, choose **Add from link** and enter `https://github.com/Teschler193/aquaterra-pilot`.
2. Install **Aquaterra Pilot** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and pick **Aquaterra Pilot**.

On Home Assistant versions before 2026.11, use HACS instead: three dots → Custom repositories → type "Integration". The oldest supported version is 2024.12.

**Manual installation:** copy `custom_components/aquaterra_pilot` into the `custom_components` folder of your Home Assistant configuration and restart.

## Getting started
1. **Add the integration** and answer the questions for the modules you have (light, pumps/filter, heater, mister, fan, sensors, feeding plan, water changes, additives, water values, filter care). Each form only asks for what fits your devices. A readable summary is shown before anything is saved.
2. **Add the card** to a dashboard: *Add card → Aquaterra Pilot*. It finds your tank by itself.
3. **Run the self-test** (`aquaterra_pilot.self_test`) and fix any entity it reports as missing or unavailable. It also runs by itself 2 minutes after every start.
4. **Compare for a few days.** Control is off, your old automations keep running. The card's **Logbook** lists what Aquaterra Pilot would have switched, each change once.
5. **Switch over.** Turn your old automations off, then turn **Control** on. Never let both switch the same device.

The step-by-step guide with a table of typical automation values is in [docs/MIGRATION.md](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/MIGRATION.md).

To change something later, open **Configure** on the integration. You can redo a single module (or the warnings), switch modules on or off, or start over, without losing the rest. **Schedule** in the same menu shows every time of the tank in one form: light on and off, sunrise/sunset duration, mister day and night, pump intervals, feeding times and the water change reminder.

## Which lamp can do what
The light module works in stages, so it fits whatever lamp you have. You pick the light type during setup; only what your lamp can do is offered.

| Light type | Example | What you get |
|---|---|---|
| **1 – On/off** | Smart plug, any switch | Light on and off at set times |
| **2 – Dimmable** | Dimmable LED, any `light` entity with brightness | Plus sunrise and sunset as a brightness ramp, day brightness |
| **3 – Colour / white** | RGB, RGBW, tunable white | Plus a colour wave at sunrise and sunset (red → orange → white), day colour as colour temperature or an own mix (for example red and blue with the white channel for plants) |
| **4 – Segmented** | WLED with several segments | Like stage 3, and with a light wave the sunrise runs across the segments in colours |

**Options for every light type:**
- **Socket in front of the lamp** (optional): goes on a little before the light (default 1 minute) and off a little after it, so the lamp's controller can start and finish fading out. With a power sensor the socket is measured as well.
- **Restart a lamp that does not answer:** if the lamp stays unavailable although its socket is on (default 5 minutes), the socket is switched off for about 30 seconds and on again, once per outage.
- **Overheat protection** (needs an air temperature sensor): above the set air temperature for 2 minutes the light goes off, also if it was switched on by hand, and comes back 1 °C below. Off by default.

**Light wave (optional, every light type):** pick several lamps or segments under **Light wave**, in order from left to right. They then come on and go off one after another instead of all at once:
- **On/off** (type 1): the lamps switch on one after another during the sunrise and off one after another during the sunset (set the duration under "Sunrise/sunset").
- **Dimmable** (type 2): three waves of brightness run across the lamps (low, half, day brightness).
- **Colour/white and segmented** (types 3 and 4): three waves of colour run across the lamps or segments: red, then warm orange, then the day colour. Each wave takes a third of the sunrise; the sunset runs back from right to left (switchable).

For WLED, choose the main light as **Light** and the segments under **Light wave**; the main light is switched on at full brightness and the segments carry the colours. For several single lamps, choose the first one as **Light** and all of them under **Light wave**. Without a light wave, several lamps can still be combined in a Home Assistant light group.

Example: a paludarium with a WLED strip of 8 segments behind a smart socket, light type 4, light wave over segments 1 to 8, 60 minutes sunrise and sunset, a plant mix of red, blue and 70 % white as day colour.

**While running:** every tank with a light gets the entities **Light on** and **Light off** (times) and, for dimmable lamps, **Day brightness**. Change them on a dashboard or in an automation; the change applies at once. Helpers such as `input_datetime` or `input_number` for the light are no longer needed.

**Light by hand:** tap the lamp in the card (or press **Toggle light**, or call `aquaterra_pilot.light_toggle`). If the light is on, it goes off and stays off until the next "light on" of the schedule. If it is off during the light period, it jumps back to where the schedule is now, for example the right point of the sunrise. Outside the light period it comes on with the day colour and brightness until the next phase. **Light: back to schedule** (button, card or `aquaterra_pilot.light_resume`) ends a hand toggle at once, also after the light was changed in another app. The buttons and services work even while Control is off, because you asked for it; tapping in the card is locked then (see below).

**White light and plant light:** colour lamps (light type 3 or 4) with an own day colour get two extra lights, **White light** (the white channel of RGBW lamps) and **Plant light** (the colour channels, for example red and blue). Each can be switched, dimmed and, for the plant light, given another colour on its own, on a dashboard, in an automation or by voice, also while Control is off. With a light wave all lamps or segments follow. A change counts as switching by hand: it lasts until the next phase of the schedule or until **Light: back to schedule**. While the schedule runs, both lights show the share of white and colour the lamp has right now.

No extra hardware such as an ESP32 is needed: Aquaterra Pilot only uses entities that Home Assistant already has.

## Dashboard card
The integration ships the card `aquaterra-pilot-card` and loads it automatically (no resource entry needed). Add it via *Add card → Aquaterra Pilot*.

**No entity input needed:** the card takes light, pumps, fan, heater, mister and sensors from the setup of your tank. Anything you fill in by hand overrides the setup. With several tanks add `tank: <name>` (default is the first one). A visual editor lets you pick entities from drop-down lists.

The scene shows only the parts you set up (filter and pipes, air pump with bubbles, fan, heater, mister). **Tap a device in the scene** to switch it: the lamp (see "Light by hand" above), the filter and pipes, the air pump, fan, heater and mister. Each device has a finger-sized tap area around it, so this also works on wall tablets and phones. While **Control** is off, tapping the scene and the device buttons of the card switch nothing; a short note says so. Switch Control on first. Below the picture are the buttons **Control**, **Logbook** and, while the light is switched by hand, **Light: schedule**. With `buttons: all` you get a button for every device as before. The info box shows water and air temperature, humidity and, in a smaller line, the latest water values; tap a value to see its history. `water_values` picks which values show there; the others stay in the logbook.

![Aquaterra Pilot card at night](https://raw.githubusercontent.com/Teschler193/aquaterra-pilot/main/docs/img/scene-night.png)

**Night mode:** when the sun is down (`sun.sun`) the card shows a night sky and dims the scene. Set `night: on` or `night: off` to force it.

**Scene and look:** the card draws the scene that fits the tank type from the setup: paludarium (land and water), aquarium (water up to the top, LED bar, driftwood) or terrarium (no water, basking spot with UVB tube, mesh lid, front doors, heat mat). In a terrarium without a water sensor the water line of the info box is left out. The look can be changed in the visual editor or with these options; they only change the picture, nothing is switched:
- `scene`: `auto` (by tank type), `paludarium`, `aquarium`, `terrarium`
- `lamp`: `auto`, `arch` (arch lamp), `bar` (LED bar), `pendant` (three pendant lights), `spot` (basking spot + UVB tube)
- `fish`: any of `orange`, `yellow`, `neon` (a small school), `angel`, `betta`, `shrimp`, or `none`; not set = fish to suit the scene
- `animal`: `auto`, `none`, `gecko`, `frog` (terrarium and the land part of a paludarium; a terrarium shows a gecko by default)
- `tank_style`: `wood`, `white`, `black` (colour of the cabinet and frame)

![Aquarium scene](https://raw.githubusercontent.com/Teschler193/aquaterra-pilot/main/docs/img/scene-aquarium.png)
![Terrarium scene](https://raw.githubusercontent.com/Teschler193/aquaterra-pilot/main/docs/img/scene-terrarium.png)

Optional settings (all entity names are examples, replace them with your own):

```yaml
type: custom:aquaterra-pilot-card
tank: My tank                    # only needed with several tanks
light: light.my_light            # overrides the light from the setup
pump: switch.my_pump
heater: switch.my_heater
mister: switch.my_mister
water_temp: sensor.my_water_temperature
air_temp: sensor.my_air_temperature
humidity: sensor.my_air_humidity
tap: true                        # false = tapping the scene does not switch anything
buttons: compact                 # compact | all | none (buttons below the picture)
water_values: [gh, kh, no3]      # values in the info box (not set = all)
night: auto                      # auto | on | off
scene: auto                      # auto | paludarium | aquarium | terrarium
lamp: auto                       # auto | arch | bar | pendant | spot
fish: [neon, angel, shrimp]      # orange | yellow | neon | angel | betta | shrimp | none
animal: auto                     # auto | none | gecko | frog
tank_style: wood                 # wood | white | black
```

On Home Assistant 2026.11 or newer the card is also offered as an automatic section (*Add section → Automatic section → Community sections → Aquaterra Pilot*). If it does not fill the whole width there, add it with *Add card* instead.

## Control and warnings
Each tank has a switch **Control**. It is off after setup. Warnings and the status sensors (Problem, Light phase, Heater state, Water temperature) work while it is off.

Warnings go to the phones chosen in the setup, after the alarm delay (default 15 minutes):
- water temperature too low or too high, water sensors that fail, go silent, report an impossible value or disagree,
- air temperature too low or too high, air humidity too low (limits in the Sensors module, 0 = no warning),
- water temperature above a limit you set (Sensors module, separate from the heater's hard cut-off),
- a pump, the light's socket or lamp, the heater, mister or fan that is unavailable and cannot be switched,
- pumps, heater or fan that are on but draw no power (a fan only counts once its power was measured above the limit, so small fans that a socket cannot measure never cause a false alarm), a mister that does not reach the humidity.

**Slow sensors:** a sensor that only reports on a change (often nothing for hours) is not a fault. After a day of watching, each sensor gets its own limit for the "no readings" warning: three times its longest pause of the last 7 days (30 minutes to 24 hours). Until then the limit from the Warnings module applies.

**Fixed times for mister and fan:** in the setup of the mister and the fan, enter times such as `08:00, 12:00, 16:00` and a run time. At these times the device runs, even when the sensor says the air is fine. The fan waits while the mister runs, and a fixed run is not cut short by the humidity target or the run-time limit.

**While Control is off,** the integration only writes what it would have switched (list in the card's logbook dialog, kept over restarts, up to 2000 entries). Switching by other automations does not pause anything then, so the list can be compared with an existing automation.

**Switched by hand:** if you (or another app) switch a pump, the heater, fan, mister or the light's socket, the integration leaves that device alone for a while (**Switch a device back on after…**, module Warnings, default 30 minutes). A device that was switched off then comes back on, and the phones get a message such as *"Pump" was off for 30 minutes and was switched back on.* For a water change, use feeding mode or turn Control off. The lamp itself is different: see "Light by hand".

The entities of the integration carry an entity category, so Home Assistant does not offer them to Alexa, Google or Assist automatically.

## Heater stages
1. **On/off only.** A plain switch; with a temperature sensor it switches by on/off thresholds.
2. **With power measurement.** Also detects a heater that is on but draws no power (defect or tripped thermostat).
3. **With temperature sensor and hard cut-off.** Switches on the water temperature (several sensors are averaged), hard off above a limit, warnings below and above. If one of several sensors fails or reports an impossible value (below 0 or above 50 °C, such as the 85 °C or -127 °C that some sensors send on a fault), it is left out: the heater keeps regulating on the remaining sensors and you get a warning. Only when no sensor delivers a usable value for longer than the alarm delay does the heater go off, with an alarm to check the water at once. A slow sensor that only reports on a change never counts as failed. The heater's own thermostat stays the last line of defence.

## Logbook, reminders and water values
The **Logbook** button on the card opens a dialog to log feeding, water changes, additives, water values and notes.

- **Reminders** go to the chosen phones once per day until done: feeding at the set times (weekly plan), water change after the interval (with litres when the tank volume is known), additives and water tests per their interval.
- **Filter care:** name each filter (for example canister filter, stream filter) with a cleaning interval. A reminder comes when one is due; **Filter cleaned: <name>** in the Logbook dialog starts the interval again.
- **Water values:** GH, KH, pH, nitrite, nitrate, ammonium and more, entered as numbers or from the colour fields of a typical test strip (approximate; the colour chart of your pack is what counts).
- **History:** each measured value gets a sensor (for example `sensor.my_tank_gh`). Tap a value on the card to see a chart of all tests. These sensors have no Home Assistant long-term statistics on purpose, because those cannot be corrected later; the chart always matches the logbook.
- **Delete and correct:** every entry has a delete button (tap twice). Water tests can be corrected with the pencil button; an empty field removes that value.
- **Temperature and humidity:** tap them in the card's info box to open Home Assistant's own dialog with the sensor's history.
- **Compare mode:** while Control is off, the logbook also lists what would have been switched.

## Actions
| Action | What it does |
|---|---|
| `aquaterra_pilot.self_test` | Checks every entity of the setup and writes the result to the logbook |
| `aquaterra_pilot.feeding_mode` | Pauses the pumps marked for it (default 10 minutes); they start again by themselves |
| `aquaterra_pilot.light_toggle` | Light by hand: off if it is on; if it is off, back to the schedule (in the light period) or on (outside it) |
| `aquaterra_pilot.light_resume` | Light back to the schedule now |

## Roadmap
The current focus is reliability: Aquaterra Pilot should run a tank at least as dependably as well-tested hand-made automations before new features follow. Each planned feature is an [issue with the label roadmap](https://github.com/Teschler193/aquaterra-pilot/issues?q=is%3Aissue+is%3Aopen+label%3Aroadmap), marked with the tank type and a priority (P2 = next, P3 = later). Comments and votes there help to choose what comes first.

- **Every tank:** [tank type shapes the setup](https://github.com/Teschler193/aquaterra-pilot/issues/11), [light preview in time-lapse](https://github.com/Teschler193/aquaterra-pilot/issues/13), [own dashboard page](https://github.com/Teschler193/aquaterra-pilot/issues/14), [more languages and the default Marketplace](https://github.com/Teschler193/aquaterra-pilot/issues/27).
- **Aquarium:** [CO2 valve tied to the light](https://github.com/Teschler193/aquaterra-pilot/issues/16), [water level and top-up with leak alarm](https://github.com/Teschler193/aquaterra-pilot/issues/17), [automatic feeder](https://github.com/Teschler193/aquaterra-pilot/issues/18), [moonlight](https://github.com/Teschler193/aquaterra-pilot/issues/19).
- **Terrarium and paludarium with land animals:** [daylight, basking spot and UVB](https://github.com/Teschler193/aquaterra-pilot/issues/20), [UVB lamp hours](https://github.com/Teschler193/aquaterra-pilot/issues/21), [warm and cool side](https://github.com/Teschler193/aquaterra-pilot/issues/22), [night setback](https://github.com/Teschler193/aquaterra-pilot/issues/23), [rain on a schedule](https://github.com/Teschler193/aquaterra-pilot/issues/24), [feeder insects, moults, weight](https://github.com/Teschler193/aquaterra-pilot/issues/25), [winter rest](https://github.com/Teschler193/aquaterra-pilot/issues/26), [several heaters](https://github.com/Teschler193/aquaterra-pilot/issues/15).

What each version changed is in the [CHANGELOG](https://github.com/Teschler193/aquaterra-pilot/blob/main/CHANGELOG.md). Ideas and wishes are welcome as [issues](https://github.com/Teschler193/aquaterra-pilot/issues).

## Made with AI
This project is vibe-coded: the maintainer describes what is wanted and tests it on a real paludarium; the code is written by the AI assistant Claude (Anthropic). Every change runs through automatic tests and the Home Assistant and Marketplace checks before release. Still, keep Control off at first and compare the logbook with what your tank does.

## Help and feedback
- Found a bug or have a wish? Open an [issue](https://github.com/Teschler193/aquaterra-pilot/issues). Please leave out personal data such as real entity ids or phone names.
- How it is built: [docs/architecture.md](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/architecture.md).

## License
[MIT](https://github.com/Teschler193/aquaterra-pilot/blob/main/LICENSE)
