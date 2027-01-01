# Aquaterra Pilot

[![Release](https://img.shields.io/github/v/release/Teschler193/aquaterra-pilot?label=release)](https://github.com/Teschler193/aquaterra-pilot/releases) [![Tests](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/tests.yml/badge.svg)](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/tests.yml) [![Validate](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/validate.yml/badge.svg)](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/validate.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Teschler193/aquaterra-pilot/blob/main/LICENSE)

**English** · [Deutsch](https://github.com/Teschler193/aquaterra-pilot/blob/main/README.de.md)

**One place in Home Assistant for everything your aquarium, paludarium or terrarium needs:** light with sunrise and sunset, pumps and filter, fan, heater, mister, sensors, warnings to your phone, and a logbook for feeding, water changes, additives and water values. Comes with an animated dashboard card.

![Aquaterra Pilot card in daylight](https://raw.githubusercontent.com/Teschler193/aquaterra-pilot/main/docs/img/scene-day.png)

You set up a **virtual tank**, pick the modules you have and assign your own entities. Any switchable or measuring socket, any lamp Home Assistant knows: no specific brands, no extra hardware.

> **Status: early development (0.5.x).** Everything below works today, but treat it as young software. After setup the **Control** switch is off, so nothing is switched until you turn it on. While it is off, the logbook shows what the integration *would* have switched, so you can compare it with your existing automations first.

📖 **[User guide](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/GUIDE.md):** where to find things, click paths with pictures and every field of the setup explained.

## Contents
- [Features](#features)
- [Installation](#installation)
- [Getting started](#getting-started)
- [Which lamp can do what](#which-lamp-can-do-what)
- [Dashboard card](#dashboard-card)
- [Control and warnings](#control-and-warnings)
- [New in 0.4](#new-in-04-feeder-water-level-co2-moonlight-preview)
- [Heater stages](#heater-stages)
- [Logbook, reminders and water values](#logbook-reminders-and-water-values)
- [Actions](#actions)
- [Roadmap](#roadmap)
- [Made with AI](#made-with-ai)
- [Help and feedback](#help-and-feedback)

## Features
- **Light:** on/off times, sunrise and sunset by dimming, a colour wave from red to white, own day colour (also RGBW plant mixes), day brightness and times as entities you can change on a dashboard.
- **Light socket:** always stays on, so a lamp that starts bright never floods the tank in the dark; night and moonlight are made with the lamp alone *(0.4.5)*. A lamp or controller that restarts gets its scheduled state sent again *(0.4.4)*. Overheat protection (light off when the air gets too warm).
- **Pumps and filter:** any number of pumps, always on or in an interval cycle, feeding mode that pauses them, power watchdog with automatic restart.
- **Heater:** three stages from a plain switch up to temperature control with a hard cut-off; night setback for terrariums *(0.4.1)*.
- **Mister and fan:** humidity windows for day and night, maximum run time and pause; fan by humidity or temperature, with minimum times so it does not switch every minute *(0.5.2)* or with a **fixed run length** such as 20 minutes on and 60 off, also without a sensor *(0.5.3)*. While the mister runs, the fan is off *(0.4.7)*. Both can also run at **fixed times** for a few minutes (for example to keep moss on the land part damp and give all plants enough water, plus regular fresh air against mould), whatever the sensor says. Optional reservoir sensor: warning and no misting while it is empty *(0.4.1)*. The fan can wait after misting so it does not blow the fresh mist away *(0.4.2)*.
- **Maintenance** *(0.4.3)*: one tap before cleaning or a water change, and pumps, heater, mister and fan do not come on by themselves for 30 minutes to 4 hours; it always ends by itself.
- **Warnings:** water and air temperature, humidity, sensors that fail or go silent, water sensors that disagree, a humidity that does not move *(0.5.3)*, devices that are unavailable, stay off or draw no power. Sent to the phones you choose, after a delay you set.
- **Carries on when something fails** *(0.5.0)*: one wrong water sensor neither overheats nor cools the tank, and an error in one part does not stop the others.
- **Rights of users** *(0.5.1)*: who may only look in Home Assistant cannot switch the tank or change its logbook.
- **Logbook and reminders:** feeding plan, water changes, additives, filter care, water value tests with a chart; entries can be deleted and corrected.
- **Self-test:** checks that every entity of the setup exists and answers. After a restart it waits until the devices are back *(0.4.10)*.
- **Dashboard card:** animated tank scene with night mode, buttons and the logbook, set up automatically.
- **Tank page in the sidebar** *(0.4)*: every tank on its own page with the card, the warnings and the latest logbook entries; editable like any other dashboard since 0.4.2.
- **Setup by tank type** *(0.4)*: aquarium, paludarium and terrarium tick the modules that usually fit, leave out the ones that do not and suggest matching starting values.
- **Light preview in time-lapse** *(0.4)*: the whole light day on the real lamps in one minute.
- **Moonlight** *(0.4)*: a dim colour at night, on its own lamp or the main lamp, in own times or following the real moon.
- **Automatic feeder** *(0.4)*: triggered at the feeding times of the plan, pumps pause, entry in the logbook.
- **Water level and top-up** *(0.4)*: float switch or level sensor, top-up pump with hard limits, overflow and leak alarm.
- **CO2 valve** *(0.4)*: open with the light period, never at night, optional pH limit.
- **Four languages:** English, German, French and Dutch *(0.4.8)*. Corrections to the new translations are welcome as an [issue](https://github.com/Teschler193/aquaterra-pilot/issues).
- **UVB lamp** *(0.4.1)*: counts its hours and reminds you when it should be replaced.
- **Warm and cool side** *(0.4.6)*: for land animals, a warning when they can no longer warm up or cool down, and a sensor for the temperature gradient.

## Installation
Since Home Assistant 2026.11, HACS is built in and called **Marketplace** (Settings → Marketplace).

1. In the Marketplace open **Custom repositories**, choose **Add from link** and enter `https://github.com/Teschler193/aquaterra-pilot`.
2. Install **Aquaterra Pilot** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and pick **Aquaterra Pilot**.

**Beta versions** (such as 0.4.0b2) are only offered when beta versions are switched on for Aquaterra Pilot in the Marketplace (in HACS: *Redownload → Show beta versions*). Beta versions are for testing; keep Control off at first.

On Home Assistant versions before 2026.11, use HACS instead: three dots → Custom repositories → type "Integration". The oldest supported version is 2024.12.

**Manual installation:** copy `custom_components/aquaterra_pilot` into the `custom_components` folder of your Home Assistant configuration and restart.

## Getting started
1. **Add the integration** and answer the questions for the modules you have (light, pumps/filter, fan, heater, mister, sensors, feeding plan, water changes, additives, water values, filter care, water level / top-up, CO2, UVB lamp). Each form only asks for what fits your devices. A readable summary is shown before anything is saved.
2. **Add the card** to a dashboard: *Add card → Aquaterra Pilot*. It finds your tank by itself.
3. **Run the self-test** (`aquaterra_pilot.self_test`) and fix any entity it reports as missing or unavailable. It also runs by itself after every start, as soon as all devices answer, at the latest 15 minutes after Home Assistant has started.
4. **Compare for a few days.** Control is off, your old automations keep running. The card's **Logbook** lists what Aquaterra Pilot would have switched, each change once.
5. **Switch over.** Turn your old automations off, then turn **Control** on. Never let both switch the same device.

All steps, fields and click paths are explained in the [user guide](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/GUIDE.md). How to replace existing automations, with a table of typical values, is in [docs/MIGRATION.md](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/MIGRATION.md).

To change something later, open **Configure** on the integration. You can redo a single module (or the warnings), switch modules on or off, or start over, without losing the rest. **Schedule** in the same menu shows every time of the tank in one form: light on and off, sunrise/sunset duration, mister day and night, pump intervals, feeding times and the water change reminder.

## Which lamp can do what
The light module works in stages, so it fits whatever lamp you have. You pick the light type during setup; only what your lamp can do is offered.

| Light type | Example | What you get |
|---|---|---|
| **1 – On/off** | Smart plug, any switch | Light on and off at set times |
| **2 – Dimmable** | Dimmable LED, any `light` entity with brightness | Plus sunrise and sunset as a brightness ramp, day brightness |
| **3 – Colour / white** | RGB, RGBW, tunable white | Plus a colour wave at sunrise and sunset (red → orange → white), day colour as colour temperature or an own mix (for example red and blue with the white channel for plants) |
| **4 – Segmented** | WLED with several segments | Like stage 3, and with a light wave the sunrise runs across the segments in colours |

**More options:**
- **Socket in front of the lamp** (optional, light types 2 to 4; with type 1 the socket or switch itself is the light and is switched at the set times): the integration never switches it off (since 0.4.5), because many lamps and controllers start at full brightness when they get power. Darkness and moonlight are made with the lamp alone. If the socket is off (switched by hand, power cut), it comes on again with the light, never in the dark; until then there is no moonlight. If the socket goes off and on again (button on the power strip, short power cut), the lamp gets its scheduled state again as soon as it answers, moonlight included *(0.4.9)*. A lamp that does not answer although its socket is on is reported.
- **After a power cut:** set the socket's own *power-on behaviour* to *on* or *previous*, and let the lamp start dark if it can (WLED: Config → LED Preferences, switch off *Turn LEDs on after power up/reset*). The integration then sets every segment first and switches the main light on last. A lamp that starts bright is dimmed at once, without a fade, as soon as Home Assistant reaches it. Every lamp and segment that answers again after a restart or update of its controller gets its scheduled state sent again (since 0.4.4).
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

The scene shows only the parts you set up (filter and pipes, air pump with bubbles, fan, heater, mister). **Tap a device in the scene** to switch it: the lamp (see "Light by hand" above), the filter and pipes, the air pump, fan, heater and mister. Each device has a finger-sized tap area around it, so this also works on wall tablets and phones. While **Control** is off, tapping the scene and the device buttons of the card switch nothing; a short note says so. Switch Control on first, or start **Maintenance**. Below the picture are the buttons **Automation** (the switch Control), **Maintenance**, **Logbook** and, while the light is switched by hand, **Light: schedule**. With `buttons: all` you get a button for every device as before. The info box shows water and air temperature, humidity and, in a smaller line, the latest water values; tap a value to see its history. `water_values` picks which values show there; the others stay in the logbook.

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
preview_button: true             # show the light preview button (default: hidden)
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
- warm side on land too cold by day, or cool side too warm *(0.4.6, not yet tested on real hardware)*. Both sensors and limits are in the Sensors module, 0 = no warning; the warm side counts from one hour after the sunrise is complete until the sunset begins. It only warns and switches nothing,
- water temperature above a limit you set (Sensors module, separate from the heater's hard cut-off),
- a pump, the light's socket or lamp, the heater, mister or fan that is unavailable and cannot be switched,
- pumps, heater or fan that are on but draw no power (a fan only counts once its power was measured above the limit for a few minutes in a row, so small fans (and the short spike when they start) that a socket cannot measure never cause a false alarm), a mister that does not reach the humidity,
- a pump that should run but stays off although it was switched on *(0.5.0)*,
- a mister that runs several times without the humidity rising *(0.5.0)*: it pauses and tries again every 3 hours,
- an internal error in one part of the integration *(0.5.0)*: all other devices go on working,
- an air humidity that has not changed for 4 hours *(0.5.3)*: the sensor is probably wet or stuck. The time is set in the module Warnings, 0 = off,
- a fan that has run for 30 minutes while the humidity does not fall *(0.4.7)*: the humidity sensor is probably wet or broken. The fan stops instead of cooling the tank down on a wrong reading, and tries again after 3 hours. The time is set in the fan setup, 0 = off.

**Water sensors that disagree** *(0.5.0)*: If they differ by 2 °C or more, the heater (type 3) no longer uses the average. With three or more sensors the majority counts. With two, it follows the colder one and goes off at the hard cut-off of the warmer one, so a single wrong sensor neither overheats the tank nor lets it get cold.

**After a restart of Home Assistant** *(0.4.10)*: other systems such as Zigbee2MQTT often need a few minutes longer than Home Assistant. Until every device of the tank answers, for at most 15 minutes after Home Assistant has started, warnings that something is not reachable wait. The time without an answer counts on, so a real failure is reported right after that. The control does not wait, and dangers such as too warm or too cold water or a leak are reported at once.

**Slow sensors:** a sensor that only reports on a change (often nothing for hours) is not a fault. After a day of watching, each sensor gets its own limit for the "no readings" warning: three times its longest pause of the last 7 days (30 minutes to 24 hours). Until then the limit from the Warnings module applies.

**Fixed times for mister and fan:** in the setup of the mister and the fan, enter times such as `08:00, 12:00, 16:00` and a run time. At these times the device runs, even when the sensor says the air is fine. The fan waits while the mister runs, and a fixed run is not cut short by the humidity target or the run-time limit.

**The mister has priority over the fan** *(0.4.7)*: as soon as the mister runs, the fan goes off and stays off until the mister is done, whatever the fan's sensor or a fixed time says. A fan switched on by hand goes off again at once, too. It does not matter who switched the mister on. The rest of a fixed fan run follows after the misting. Only a fan without a sensor, without fixed times and without a fixed run length is never switched.

**Fan: fixed run length, minimum run time and pause** *(0.5.2, fan setup)*: a fan that blows on its own sensor makes the reading swing within a minute or two. So that the socket does not switch all the time, the sensor rule lets the fan run at least 5 minutes and then keeps it off at least 10. Both can be changed, 0 = none. With a **fixed run length** *(0.5.3)* (for example 20 minutes on, then off for at least 60) the sensor only starts the fan and the clock alone ends the run, even when the humidity has fallen far. This also works without any sensor: run and pause then take turns. During such a run and for 5 minutes after it, the humidity does not start the mister *(0.5.4)*. A running mister, fixed times and safety switch-offs do not wait.

**Fan waits after the mister** *(0.4.2, fan setup)*: the mister itself pushes the humidity over the fan's *on above*, so without a wait the fan starts right after each misting and blows the fresh mist away. With *Sensor rule waits after the mister* (minutes, 0 = off) the fan's sensor rule only applies again that long after the mister switched off. Since 0.4.5 the wait goes on after a restart of Home Assistant. Fixed fan times are not affected.

**While Control is off,** the integration only writes what it would have switched (list in the card's logbook dialog, kept over restarts, up to 2000 entries). Switching by other automations does not pause anything then, so the list can be compared with an existing automation.

**Switched by hand:** if you (or another app) switch a pump, the heater, fan, mister or the light's socket, the integration leaves that device alone for a while (**Switch a device back on after…**, module Warnings, default 30 minutes). Exception: while the mister runs, the fan goes off again at once. A device that was switched off then comes back on, and the phones get a message such as *"Pump" was off for 30 minutes and was switched back on.* For a water change or cleaning, use **Maintenance** (below). The lamp itself is different: see "Light by hand".

**Maintenance** *(0.4.3)*: for cleaning the filter, a water change or any other work on the tank. Tap **Maintenance** on the card and choose 30 minutes, 60 minutes, 2 hours or 4 hours (or use the switch *Maintenance mode* or the action `aquaterra_pilot.maintenance`).
- Until the end **pumps, heater, mister and fan do not come on by themselves**, nor do top-up, CO2 and the automatic feeder. What you switch off stays off. **The light is not affected:** it follows its schedule. The dialog lists every device with a switch, and tapping the scene works too, even while Control is off.
- **Switching off goes on:** hard cut-off and target of the heater, limits of the mister, top-up and CO2.
- **It always ends by itself,** also after a restart of Home Assistant. Five minutes before, the phones get a message, so you can check that the heater is under water again or extend. Then everything follows the setup again.
- **Warnings** about devices or sensors that are off or unplugged pause, and for the alarm delay afterwards. Leaks, too much heat and a low pH are still reported.
- **With Control off** nobody would switch anything back on. Therefore the pumps that ran at the start come back on at the end; everything else stays as it is.

The entities of the integration carry an entity category, so Home Assistant does not offer them to Alexa, Google or Assist automatically.

## New in 0.4: feeder, water level, CO2, moonlight, preview
All of these are off until you set them up. A tank that does not use them behaves exactly as before.

> **Not yet tested on real hardware:** water level / top-up / leak alarm, the CO2 valve, the mister's reservoir sensor, the UVB lamp hours and the terrarium night setback were built and tested with simulations (sensor failures, nonsense readings, a restart in the middle of a fill), but not yet with a real top-up pump, leak sensor or CO2 system. If you have one, please try it with care and tell us how it went in an [issue](https://github.com/Teschler193/aquaterra-pilot/issues).

- **Tank type** decides what the setup offers: no mister for an aquarium, no water changes, water values or CO2 for a terrarium, air humidity only where it fits. Starting values follow the type (a terrarium heater, for example, starts at 25 to 27 °C). Modules and fields you already set up always stay. Change the type later under **Configure → Change tank type**.
- **Automatic feeder** (module Feeding plan, optional field): a `switch`, `button`, `input_button` or `script`. At each feeding time it is triggered at most once, only in the 15 minutes after the time, never on a fasting day of the plan and not when somebody already fed by hand in the hour before. A switch goes off again after the set seconds (default 3). The pumps marked for it pause (feeding mode), and the logbook gets an entry. If the feeder does not answer, the phones get a warning and the normal feeding reminder follows. With Control off the logbook only notes that it would have fed.
- **Water level and top-up** (module *Water level / top-up*): a float switch (choose which state means "low") or a level sensor with a number (*fill below*, *full from*). The top-up pump only runs while the level sensor answers and says low, after the level was low for a minute, at most the set seconds per fill (default 60) and per day (default 300), with a pause between fills (default 30 minutes). A fill that reaches its maximum without the level rising, an overflow sensor or a wet leak sensor switch the pump off at once and lock the top-up until you press **Release top-up**. These limits also apply when the pump was switched on by hand. Without a pump you only get the warnings.
- **CO2 valve** (module *CO2*): opens the set minutes before light on (default 60) and closes the set minutes before light off (default 60), never at night. It follows the light times, also when you change them on the dashboard. With a pH sensor it also closes below the pH limit (default 6.6) and opens again from 0.2 above it; a pH sensor without a valid reading keeps it closed.
- **Moonlight** (light setup, optional): a separate lamp or switch, a WLED segment that is not part of the wave, or the main lamp itself when it is dimmable and has no light wave. **Moonlight runs** picks how: *own times* (default 20:30 to 23:00), *real moon* (on while the real moon is above the horizon at the Home Assistant home location; the set brightness at full moon, dimmer for a thinner moon, dark at new moon) or *off*. **Moon wanders over the light wave** (needs a light wave) lets one lamp or segment of the wave show the moon, moving from the first to the last between moonrise and moonset (or through the own times); on WLED the main switch stays on for it. Own brightness (default 5 %) and colour, fades in and out, only while the day light is off, and goes off with the overheat protection or when the light was switched off by hand.
- **Light preview in time-lapse:** the button entity *Light preview (time-lapse)* or the action `aquaterra_pilot.light_preview` play dark, sunrise with the wave, day, sunset and dark on the real lamps (default 60 seconds, 20 to 600). With moonlight set up, the preview ends with the moon: it wanders once over the wave, or the moon lamp shines briefly. The card shows a **Preview** button only with the card option `preview_button: true`. It also works while Control is off: the lamps are saved first and put back afterwards. **Stop** or **Light: back to schedule** ends it; overheat protection always wins.
- **Mister reservoir** *(0.4.1, mister setup, optional)*: a float switch (choose which state means empty) or a level sensor with a number (*empty below*). Empty for a minute: a warning, the mister switches off and stays off, also at its fixed times and when switched on by hand, until there is water again.
- **UVB lamp** *(0.4.1, module UVB lamp; not offered for aquariums)*: a switch or light. Counts the hours it is on (kept over restarts) and warns when the set limit is reached (default 3000 hours; UVB lamps lose most of their UVB long before they stop shining, check the maker's advice). For a lamp that is not new, enter the hours it already ran. **UVB lamp replaced** starts the count again and writes it to the logbook. The sensor *UVB lamp hours* shows the count.
- **Night setback** *(0.4.1, heater stage 3, terrariums only)*: in the set night window (default 22:00 to 07:00) *on below*, *off from* and *alarm below* are lower by the set degrees (at most 5 °C, default off). The hard cut-off stays. Never used for water: aquariums and paludariums keep their water temperature constant.
- **Tank page:** *Aquaterra* in the sidebar shows every tank with its card (all buttons), the current warnings, the latest 20 logbook entries (with Control off: what it would have switched). Several tanks get tabs.
- **Edit the tank page** *(0.4.2)*: the pencil at the top right, then **Take control**. From then on it is your own dashboard: add any card, move or remove the existing ones, add views. The boxes are normal cards (*Aquaterra Pilot*, *Aquaterra warnings*, *Aquaterra logbook*) and work on every other dashboard too. Editing needs an administrator account. After taking control, tanks set up later do not appear by themselves. To return to the automatic page, open *Edit → ⋮ → Raw configuration editor* and replace everything with:

  ```yaml
  strategy:
    type: custom:aquaterra-pilot
  ```

## Heater stages
1. **On/off only.** Keeps the socket on all the time; the heater regulates with its own thermostat.
2. **With power measurement.** Also detects a heater that is on but draws no power (defect or tripped thermostat).
3. **With temperature sensor and hard cut-off.** Switches on the water temperature (several sensors are averaged as long as they agree, see [Control and warnings](#control-and-warnings)), hard off above a limit, warnings below and above. If one of several sensors fails or reports an impossible value (below 0 or above 50 °C, such as the 85 °C or -127 °C that some sensors send on a fault), it is left out: the heater keeps regulating on the remaining sensors and you get a warning. Only when no sensor delivers a usable value for longer than the alarm delay does the heater go off, with an alarm to check the water at once. A slow sensor that only reports on a change never counts as failed. The heater's own thermostat stays the last line of defence.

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
| `aquaterra_pilot.maintenance` | Pumps, heater, mister and fan are not switched on for `minutes` (5 to 240, default 60); `enabled: false` ends it now |
| `aquaterra_pilot.light_toggle` | Light by hand: off if it is on; if it is off, back to the schedule (in the light period) or on (outside it) |
| `aquaterra_pilot.light_resume` | Light back to the schedule now (also ends a light preview) |
| `aquaterra_pilot.light_preview` | Light day in time-lapse on the real lamps (`seconds`, 20 to 600, default 60) |

**Who may use them** *(0.5.1)*: everybody who may control the tank's **Control** switch. Users in the *Read only* group can look, but not switch anything or change the logbook. Setting up needs an administrator.

## Roadmap
The current focus is reliability: Aquaterra Pilot should run a tank at least as dependably as well-tested hand-made automations before new features follow. Each planned feature is an [issue with the label roadmap](https://github.com/Teschler193/aquaterra-pilot/issues?q=is%3Aissue+is%3Aopen+label%3Aroadmap), marked with the tank type and a priority (P2 = next, P3 = later). Comments and votes there help to choose what comes first.

- **Planned for [0.6.0](https://github.com/Teschler193/aquaterra-pilot/milestone/2), land part and terrarium:** [several heaters](https://github.com/Teschler193/aquaterra-pilot/issues/15), [separate lamps for daylight, basking spot and UVB](https://github.com/Teschler193/aquaterra-pilot/issues/20).
- **[Later](https://github.com/Teschler193/aquaterra-pilot/milestone/3), for land animals:** [feeder insects, moults, weight](https://github.com/Teschler193/aquaterra-pilot/issues/25), [winter rest](https://github.com/Teschler193/aquaterra-pilot/issues/26).
- **Done in 0.5.4:** the humidity rule of the mister waits for a fan run of a fixed length.
- **Done in 0.5.3:** fixed run length for the fan, also without a sensor, and a warning when the humidity has not moved for hours.
- **Done in 0.5.2:** the fan no longer switches on and off every minute.
- **Done in 0.5.1:** security check: rights of users and limits for all input.
- **Done in 0.5.0:** safer when a sensor, a device or a part of the integration fails.
- **Done in 0.4.10:** self-test and warnings wait after a restart until the devices answer.
- **Done in 0.4.9:** moonlight and daylight come back after the light's socket was off for a moment.
- **Done in 0.4.8:** [French and Dutch](https://github.com/Teschler193/aquaterra-pilot/issues/27).
- **Done in 0.4.7:** the mister has priority over the fan, and the fan stops when its humidity sensor is wet.
- **Done in 0.4.6:** [warm and cool side](https://github.com/Teschler193/aquaterra-pilot/issues/22).
- **Done in 0.4.2 to 0.4.5:** editable tank page, maintenance, and a light that finds its way back after a restart of its controller and never floods the tank in the dark.
- **Done in 0.4.1:** [UVB lamp hours](https://github.com/Teschler193/aquaterra-pilot/issues/21), [night setback for terrariums](https://github.com/Teschler193/aquaterra-pilot/issues/23), [misting at fixed times with a reservoir warning](https://github.com/Teschler193/aquaterra-pilot/issues/24), [tank type shapes the setup](https://github.com/Teschler193/aquaterra-pilot/issues/11), [light preview in time-lapse](https://github.com/Teschler193/aquaterra-pilot/issues/13), [own dashboard page](https://github.com/Teschler193/aquaterra-pilot/issues/14), [CO2 valve tied to the light](https://github.com/Teschler193/aquaterra-pilot/issues/16), [water level and top-up with leak alarm](https://github.com/Teschler193/aquaterra-pilot/issues/17), [automatic feeder](https://github.com/Teschler193/aquaterra-pilot/issues/18), [moonlight](https://github.com/Teschler193/aquaterra-pilot/issues/19).

What each version changed is in the [CHANGELOG](https://github.com/Teschler193/aquaterra-pilot/blob/main/CHANGELOG.md). Ideas and wishes are welcome as [issues](https://github.com/Teschler193/aquaterra-pilot/issues).

## Made with AI
This project is vibe-coded: the maintainer describes what is wanted and tests it on a real paludarium; the code is written by the AI assistant Claude (Anthropic). Every change runs through automatic tests and the Home Assistant and Marketplace checks before release. Still, keep Control off at first and compare the logbook with what your tank does.

## Help and feedback
- Cannot find something, or something does not work? Look in the [user guide](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/GUIDE.md#when-something-does-not-work) first.
- Found a bug or have a wish? Open an [issue](https://github.com/Teschler193/aquaterra-pilot/issues). Please leave out personal data such as real entity ids or phone names.
- Found a security problem? Please report it privately, see [SECURITY.md](https://github.com/Teschler193/aquaterra-pilot/blob/main/SECURITY.md).
- How it is built: [docs/architecture.md](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/architecture.md).

## License
[MIT](https://github.com/Teschler193/aquaterra-pilot/blob/main/LICENSE)
