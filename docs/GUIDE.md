# User guide

**English** · [Deutsch](GUIDE.de.md) · [Back to the README](../README.md)

This guide walks through the whole integration: where to find things, how to change them and what every field does. You do not have to read it from start to finish. If you are looking for something specific, start with [Where do I find what?](#where-do-i-find-what) or [How do I …?](#how-do-i-)

Names in bold appear exactly like this in Home Assistant. Setting up and changing things needs an administrator account. Written for version 0.5.4.

## Contents
- [Where do I find what?](#where-do-i-find-what)
- [How do I …?](#how-do-i-)
- [First setup](#first-setup)
- [Changing settings later](#changing-settings-later)
- [Switching Control on and off](#switching-control-on-and-off)
- [The modules and their fields](#the-modules-and-their-fields): [Light](#light) · [Pumps](#pumps) · [Fan](#fan) · [Heater](#heater) · [Mister](#mister) · [Sensors](#sensors) · [Feeding plan](#feeding-plan) · [Water changes](#water-changes) · [Additives](#additives) · [Water values](#water-values) · [Filter care](#filter-care) · [Water level](#water-level-and-top-up) · [CO2](#co2) · [UVB lamp](#uvb-lamp) · [Warnings](#warnings)
- [The Aquaterra page and the card](#the-aquaterra-page-and-the-card)
- [The logbook](#the-logbook)
- [Entities and actions](#entities-and-actions)
- [When something does not work](#when-something-does-not-work)

## Where do I find what?
| Place | How to get there | What for |
|---|---|---|
| **Aquaterra page** | Sidebar → **Aquaterra** | The daily look: tank, buttons, warnings, logbook |
| **Setup** | Settings → Devices & services → **Aquaterra Pilot** → gear next to the tank (**Configure**) | All settings: devices, limits, times, phones |
| **Entities** | Same page → tap the tank's name below the gear | Single switches, times and sensors for your own dashboards and automations |
| **Logbook** | **Logbook** button on the card | Enter and correct feedings, water changes and water values |

## How do I …?
"Module X" here means: gear → **Redo one module** → X. [Changing settings later](#changing-settings-later) shows the whole way with pictures.

| I want to … | Way |
|---|---|
| change the light times | Gear → **Schedule (on and off times)**, or directly the entities **Light on** and **Light off** |
| make the light brighter or dimmer | Entity **Day brightness**, or module Light → **Brightness during the day** |
| stop the fan from blowing fresh mist away | Module Fan → scroll down → **Sensor rule waits after the mister** |
| mist or air the tank at fixed times | Module Mister or Fan → scroll down → enter times and run time |
| change the water temperature | Module Heater → confirm the heater type → **Heater on below** and **Heater off from** |
| send messages to another phone | Module Warnings / notifications → **Phones (notify services)** |
| add or remove a module | Gear → **Start over**, see [Adding or removing modules](#adding-or-removing-modules) |
| stop the pumps for feeding | Switch **Feeding mode** (10 minutes) |
| work on the tank without devices coming on | Card → **Maintenance** → choose how long, see [Maintenance](#maintenance-cleaning-water-change) |
| correct a wrong water value | Card → **Logbook** → pencil next to the entry |
| set up a second tank | Settings → Devices & services → **Aquaterra Pilot** → **Add service** |
| rearrange the Aquaterra page | Open the page → pencil at the top right → **Take control** |

## First setup
Installation is described in the [README](../README.md#installation). After that:

1. **Settings → Devices & services → Add integration**, search for *Aquaterra* and choose **Aquaterra Pilot**.
2. Enter a **Name** and the **Tank type** (aquarium, paludarium, terrarium). The type decides which modules and starting values are offered.
3. Tick the **Modules**: only what your tank really has. What usually fits is ticked already.
4. Each module has its own form, the warnings come last. Confirm each form with **Submit** at the bottom right. Forms are often longer than the screen: **always scroll all the way down**.
5. **Check your setup** shows all your answers in words. If everything is right, tap **Looks good, create it**. Only this saves the setup.

The forms have no back button. If you made a mistake, just carry on and choose **Redo one module** at the end.

After the setup **Control** is off: nothing is switched yet. How to compare first and then switch over is described under [Switching Control on and off](#switching-control-on-and-off).

## Changing settings later
The fan's field **Sensor rule waits after the mister (min, 0 = no)** as an example:

![Five steps: gear, Redo one module, Fan, change the field, Looks good, create it](img/guide-change-setting-en.png)

1. **Settings → Devices & services → Aquaterra Pilot**, then tap the **gear** next to your tank.
2. Scroll down, the menu is below the summary. Choose **Redo one module**.
3. Choose the module (here **Fan**) and tap **Submit**. All fields show your current values.
4. **Scroll down**, change the field and tap **Submit**.
5. Scroll down again and tap **Looks good, create it**. The button has this name for changes too; it does not create a second tank.

> **Only "Looks good, create it" saves.** If you close the window with the X before that, everything stays as it was.

**The menu at a glance**

| Menu item | What it does |
|---|---|
| **Looks good, create it** | Saves all changes. The tank restarts with them, Control stays as it was |
| **Schedule (on and off times)** | The main times in one form: light on and off, length of sunrise and sunset, day and night of the mister, up to four interval pumps, feedings, water change reminder |
| **Change tank type** | Changes what the setup offers. What is set up stays |
| **Redo one module** | Change a single module or the warnings |
| **Start over** | All questions again, filled in with your current values. Name and tank type stay |

The fixed times of the mister and the fan, the moonlight and CO2 are not in the schedule. You find them in their modules.

### Careful with pumps, additives and filters
You can have several of these, and when you change them you go through them one by one. **For every entry that is followed by another one, tick "Add another pump" at the bottom** (or **Add another additive**, **Add another filter**). Without the tick the list ends there and the remaining entries are dropped. Check the summary before you save. If something is missing, close the window with the X and start again.

### Adding or removing modules
Choose **Start over** and tick the modules again. All forms then come once more, filled in with your current values. Confirm what stays the same with **Submit**, fill in the new module and tap **Looks good, create it** at the end. A module you untick loses its settings.

## Switching Control on and off
The switch **Control** decides whether the integration switches your devices. On the card its button is called **Automation**.

| Control | What happens |
|---|---|
| **off** (after the setup) | The automatic control switches nothing. The logbook shows what it *would have* switched. Tapping the card is locked. Warnings and reminders are sent anyway |
| **on** | Light, pumps, heater and everything else follow your settings |

**How to switch over:** leave Control off for a few days and compare the logbook with your existing automations. Then switch the old automations off first, and Control on after that. Two controls must never switch the same device. In detail: [MIGRATION.md](MIGRATION.md).

**When you switch a device by hand,** the integration leaves it alone for a while (default 30 minutes, set under [Warnings](#warnings)). Safety cut-offs still apply, and while the mister runs the fan goes off again at once. The lamp has its own rules, see [Light by hand](#light-by-hand).

### Maintenance: cleaning, water change
1. On the card tap **Maintenance** and choose how long.
2. Switch off what you need off, in the list or in the picture. It stays off. Switch the heater off before it leaves the water.
3. Done earlier? **End maintenance**. Otherwise it ends by itself, with a message to the phones 5 minutes before.

Until then pumps, heater, mister and fan do not come on by themselves. The light is not affected and follows its schedule. Safety cut-offs still apply. Afterwards everything follows your settings again, so the heater must be under water by then. This also works while Control is off; then only the pumps that ran at the start come back on. Fish need oxygen: keep pumps off only as long as needed.

## The modules and their fields
"Default" is the value a new tank starts with. Fields without a default are empty.

### Light
First you choose the **Light type**. After that only fields that fit it appear:

| Light type | For |
|---|---|
| **1 - On/off only** | Socket or simple lamp |
| **2 - Dimmable** | Lamp with brightness: adds sunrise and sunset |
| **3 - Colour / white** | RGB, RGBW or tunable white: adds the colour wave and the day colour |
| **4 - Segmented** | For example WLED with several segments |

**Basics**

| Field | Default | What it does |
|---|---|---|
| **Light** | | The lamp. For WLED the main light |
| **Power socket (optional)** | | Socket in front of the lamp (light type 2 and up). It always stays on: the integration never switches it off. If it is off, it comes on with the light, never in the dark. Once it is on again, the lamp follows the schedule, moonlight included |
| **Power sensor of the socket (optional)** | | The self-test checks that this sensor answers |
| **Light on** | 08:00 | Start of the sunrise |
| **Light off** | 16:00 | End of the sunset, then it is dark |
| **Overheat protection: light off above (air)** | 0 = off | Light off when the air is warmer for 2 minutes; 1 °C below it comes back. Needs the air temperature sensor in the module Sensors |
| **Brightness during the day** | 100 % | Brightness between sunrise and sunset (light type 2 and up) |
| **Sunrise/sunset duration** | 60 min | Lies inside the light period: with 08:00 and 60 minutes, full brightness is reached at 09:00. For light type 1 only with a light wave |

**No full light at night after a power cut:** set the socket's own power-on behaviour to *on* or *previous*, and let the lamp start dark if it can. On WLED, open Config → LED Preferences and switch off *Turn LEDs on after power up/reset*.

**Light wave and colour** (further down in the form)

| Field | Default | What it does |
|---|---|---|
| **Light wave: lamps or segments (optional, left to right)** | | These lamps come on one after another instead of all at once. With several single lamps, the first one also goes into the field Light above |
| **Sunset runs back (right to left)** | on | Direction in the evening |
| **Day colour** | Colour temperature | **Colour temperature** = white light, **Own colour** = your own mix (light types 3 and 4) |
| **Colour temperature (day)** | 4500 K | Lower = warmer, higher = cooler |
| **Own colour (day)** | White | Only with own colour, for example red and blue for plants |
| **White channel (day)** | 0 % | Only with own colour and RGBW lamps |

**Moonlight** (at the very bottom of the form, only while the day light is off)

| Field | Default | What it does |
|---|---|---|
| **Moonlight (optional): own lamp or the main lamp** | | Empty = no moonlight. The main lamp only works if it is dimmable and has no light wave |
| **Moonlight runs** | Own times | **Own times**, **Real moon** (rise, set and phase at your location) or **Off** |
| **Moon wanders over the light wave** | off | One lamp of the wave after another shows the moon. Needs a light wave, but no moonlight lamp |
| **Moonlight on** | 20:30 | Only with own times |
| **Moonlight off** | 23:00 | Only with own times |
| **Moonlight brightness** | 5 % | With the real moon, the brightness at full moon |
| **Moonlight colour** | Blue | For lamps that can show colour |

#### Light by hand
Tap the lamp on the card or press **Toggle light**.
- **Switched off**, the light stays off until the next "light on".
- **Switched back on during the light period**, it follows the schedule at once.
- **Switched on outside the light period**, it stays on until the next phase of the schedule begins.
- **Light: schedule** on the card (or the button **Light: back to schedule**) ends this at once.

**Light preview (time-lapse)** plays the whole light day on the real lamps in one minute. Good for trying out the wave, the colour and the moon.

### Pumps
Add each pump on its own. When changing them, mind the [note on several entries](#careful-with-pumps-additives-and-filters).

| Field | Default | What it does |
|---|---|---|
| **Name** | | Used in messages |
| **What kind of pump?** | Water pump | Chooses the picture on the card |
| **Switch / socket** | | What is switched |
| **Power sensor (optional, enables the watchdog)** | | If the running pump draws less than 1 W for longer than the alarm delay, it is restarted once. If that does not help, a warning follows |
| **Run mode** | Always on | **Always on** or **Interval (on / off in a cycle)** |
| **Interval: minutes on** | 15 min | Only for intervals. The cycle starts at midnight every day |
| **Interval: minutes off** | 45 min | Only for intervals |
| **Pause during feeding mode** | on | Stops while the feeding mode runs. You can switch this off for an air pump |
| **Add another pump** | off | Tick it if another pump follows |

### Fan
The fan follows a sensor, fixed times or both. Without a sensor, times of day and a fixed run length the integration does not switch it.

**If the humidity sensor fails,** the fan goes off after the alarm delay. A fan that cools by temperature goes on. Fixed times still apply.

**The mister has priority:** while the mister runs, the fan is off, whatever the sensor or a fixed time says. If you switch it on by hand, it goes off again at once. Afterwards the fan follows its rules again. One exception: during a fan run of a fixed length, and for 5 minutes after it, the humidity does not start the mister, because the air flow makes the sensor read too low. Fixed spray times and switching on by hand still come first.

| Field | Default | What it does |
|---|---|---|
| **Fan or switch** | | What is switched |
| **Power sensor (optional)** | | For the warning "not running" |
| **Sensor that controls the fan (optional)** | | Air humidity or temperature |
| **Counts as running above (W)** | 1 W | Below this the fan counts as standing still. 0 = check off. Fans whose power the socket cannot measure cause no warning |
| **Fan on above** | 80 | In the unit of the sensor. **Be sure to change it for a temperature sensor**, otherwise it means 80 °C |
| **Fan off below** | 70 | Must be lower than "on above" |
| **Fixed length of each run (min, 0 = runs until "off below")** | 0 | For example 20: the sensor starts the fan at "on above", then it always runs for 20 minutes, even far below "off below". Without a sensor, run and pause take turns all the time, day and night. Only a fixed spray time or a mister switched on by hand interrupts a run. Not meant for a fan that cools by temperature |
| **Minimum run time by sensor (min, 0 = none)** | 5 min | Only without a fixed length. Once the sensor has switched the fan on, it runs at least this long, even when the reading is already below "off below" |
| **Minimum pause after a run (min, 0 = none)** | 10 min | After going off, the fan stays off at least this long. With a fixed length, 60 is a sensible value, for example. These times keep the socket from switching every minute when the fan blows right on the sensor. The mister, fixed times and safety switch-offs do not wait |
| **Sensor rule waits after the mister (min, 0 = no)** | 0 | For this many minutes after the mister, the sensor does not switch the fan on. The fresh mist stays in the tank. While the mister runs, the fan is off in any case, and the minimum pause also applies with 0. A restart of Home Assistant does not end the wait |
| **Fan stops and warns if the humidity does not fall after (min, 0 = never)** | 30 min | Only with a humidity sensor. The fan runs, but the humidity stays above "on above" and falls by less than 3 %: probably the sensor is wet or broken, or the fan is blocked. The fan stops, you get a warning, and it tries again after 3 hours. With a fixed length, several runs in a row are added up. As soon as the humidity is clearly below "on above", everything runs as usual. Fixed times still apply |
| **Also run at these times (optional, e.g. 08:00, 12:00, 16:00)** | | Airs the tank at these times, whatever the sensor says. While the mister runs, the fan is off; if some of the run time is left afterwards, it airs for the rest |
| **Run time at these times** | 10 min | Length of each run |

**Example:** the mister raises the humidity to 85 %, the fan starts at 80 % and would blow the mist away right after the misting. With a wait of 60 minutes the mist stays for an hour. Fixed fan times still apply.

### Heater
First you choose the **Heater type**:

| Heater type | What the integration does |
|---|---|
| **1 - On/off only** | Keeps the socket on all the time. The heater regulates with its own thermostat |
| **2 - With power measurement** | Like 1, plus a warning when the heater draws no power for 3 hours |
| **3 - With temperature sensor and hard cut-off** | Regulates by temperature itself, with a safety cut-off and warnings |

| Field | Default | What it does |
|---|---|---|
| **Heater socket** | | What is switched |
| **Power sensor** | | Required for type 2, optional for type 3 |
| **Alarm if it draws less than (W) while on** | 5 W | Below this the heater counts as drawing no power |
| **Temperature sensors (water)** | | Several are averaged. If one fails, the others carry on. If they contradict each other, see below |
| **Heater on below** | 23.5 °C (terrarium 25) | |
| **Heater off from** | 24 °C (terrarium 27) | A little higher than "on below", so the heater does not switch all the time |
| **Hard cut-off above** | 26 °C (terrarium 32) | Safety cut-off with a warning, even if you switched the heater on by hand |
| **Alarm below** | 19 °C (terrarium 18) | Warning when it gets too cold |
| **Night setback (°C lower, 0 = off)** | 0 | Terrarium only. Lowers "on below", "off from" and "alarm below" at night, at most 5 °C ⚠️ |
| **Night setback from** | 22:00 | Start ⚠️ |
| **Night setback until** | 07:00 | End ⚠️ |

⚠️ = not yet tested on real hardware, only with simulations.

**If the sensors differ by 2 °C or more,** one of them is probably dry or broken, and you get a warning. Please check with a thermometer. Until they agree again (aquarium and paludarium):
- With three or more sensors, the majority counts.
- With two, the heater follows the colder one and goes off when the warmer one reaches **Hard cut-off above**. So the tank neither gets cold nor too hot. If the warmer one does not cool down while the heater is off, but the other does, it is ignored.

If not a single temperature sensor gives a usable value for longer than the alarm delay, the heater goes off and you get an alarm. The heater's own thermostat remains the last safeguard: set it a little above "off from".

### Mister
| Field | Default | What it does |
|---|---|---|
| **Mister switch** | | What is switched |
| **Humidity sensor (optional)** | | Empty = the air humidity sensor from the module Sensors. If there is none at all, it only mists at fixed times |
| **Day starts at** | 07:00 | From here the day values apply |
| **Night starts at** | 21:00 | From here the night values apply |
| **Day: on below** | 60 % | |
| **Day: off above** | 75 % | |
| **Night: on below** | 75 % | |
| **Night: off above** | 85 % | |
| **Maximum run time** | 10 min | Then it goes off even if the target is not reached, and you get a warning (often the reservoir is empty). If the humidity does not rise in three full runs in a row, the mister pauses and tries one run every 3 hours. Fixed times still apply |
| **Minimum pause** | 10 min | Pause before the sensor may start it again |
| **Also spray at these times (optional, e.g. 08:00, 12:00, 16:00)** | | Mists at these times even when the humidity is fine, for example for moss |
| **Spray time at these times** | 3 min | Length of each run |
| **Water reservoir sensor (optional)** | | Empty for a minute: warning, and the mister stays off until there is water again ⚠️ |
| **Float switch: empty when** | on | Which state means "empty" ⚠️ |
| **Level sensor: empty below** | 0 = not used | Only for sensors with a number ⚠️ |

⚠️ = not yet tested on real hardware, only with simulations.

### Sensors
These values appear on the card and trigger warnings. Which fields appear depends on the tank type. **0 = no warning.**

| Field | Default | What it does |
|---|---|---|
| **Water temperature sensor(s)** | | Several are averaged. If they differ by 2 °C or more, you get a warning |
| **Air temperature sensor** | | Also needed for the overheat protection of the light |
| **Air humidity sensor** | | Also used by the mister if none is chosen there |
| **Warning: air temperature below** | 16 °C | |
| **Warning: air temperature above** | 30 °C | |
| **Warning: air humidity below** | 0 | |
| **Warning: water temperature above** | 0 | Only a warning. The safety cut-off is in the module Heater |
| **Warm side: temperature sensor** | | On land near the heat lamp or heat mat, for animals that need a warm and a cool place. Not offered for aquariums ⚠️ |
| **Cool side: temperature sensor** | | On land at the other end. One side alone works, too ⚠️ |
| **Warning: warm side below** | 0 | The animals cannot warm up. Only checked by day, from one hour after the sunrise is complete, so a cool night is fine ⚠️ |
| **Warning: cool side above** | 0 | The animals cannot cool down. Checked day and night ⚠️ |

Which temperatures are right depends on the species, so there are no suggested limits. These fields only warn, they switch nothing. A terrarium heater can be controlled by air or ground temperature: choose that sensor in the module [Heater](#heater).

⚠️ = not yet tested on real hardware, only with simulations.

### Feeding plan
Three forms: times, foods, week.

| Field | Default | What it does |
|---|---|---|
| **Feeding time 1** | 09:00 | |
| **Feeding time 2 (optional)** | | |
| **Feeding time 3 (optional)** | | |
| **Remind me at feeding time** | on | Message to the phone, unless you entered "Fed" within the hour before or since |
| **Automatic feeder (optional)** | | Switch, button or script. Triggered at most once per feeding time |
| **Feeder switch: off again after** | 3 s | Only for a switch. 0 = stays on |
| **Pause the pumps while the feeder feeds (feeding mode)** | on | So the food is not swept away |
| **Foods** | | Pick from the list or type your own and press Enter. Empty = no weekly plan |
| **Monday** to **Sunday** | | What is fed on that day. Empty = fasting day: no reminder, no feeder |

### Water changes
| Field | Default | What it does |
|---|---|---|
| **Every how many days** | 7 | Counted from the last "Water change" entry in the logbook |
| **Total tank volume (optional, to calculate the litres)** | | The reminder then names litres instead of only percent |
| **Amount of water changed** | 30 % | |
| **Remind me when a change is due** | on | Once a day until you enter the change |
| **Reminder time** | 18:00 | |

### Additives
Fertiliser, water conditioner, bacteria and so on, each on its own. When changing them, mind the [note on several entries](#careful-with-pumps-additives-and-filters).

| Field | Default | What it does |
|---|---|---|
| **Name** | | Gets its own button in the logbook |
| **Dose (optional, e.g. 5 ml)** | | Shown in the reminder |
| **Every how many days** | 7 | Reminder from 10:00, once a day until entered |
| **Add another additive** | off | Tick it if another one follows |

### Water values
| Field | Default | What it does |
|---|---|---|
| **Values to track** | GH, KH, pH, nitrite, nitrate | Each value gets an input field in the logbook and a sensor |
| **Test method** | Drop test | With **Test strips** you pick the colour field in the logbook instead of a number. **Both** shows both ways |
| **Measure every how many days** | 7 | |
| **Remind me when a measurement is due** | on | From 10:00, once a day until entered |

### Filter care
When changing filters, mind the [note on several entries](#careful-with-pumps-additives-and-filters).

| Field | Default | What it does |
|---|---|---|
| **Name (for example canister filter)** | | Gets the button **Filter cleaned** in the logbook |
| **Clean every how many days** | 28 | Reminder from 10:00, once a day until entered |
| **Add another filter** | off | Tick it if another one follows |

### Water level and top-up
> ⚠️ **Not yet tested on real hardware**, only with simulations. Try it carefully and stay with the tank for the first fill.

| Field | Default | What it does |
|---|---|---|
| **Level sensor or float switch** | | Tells whether water is missing |
| **Float switch: water is low when it is** | on | Which state means "too low" |
| **Level sensor: fill below** | 0 | Only for sensors with a number, then required |
| **Level sensor: full from** | 0 | Filling stops here. 0 = at the "fill below" value |
| **Top-up pump (optional)** | | Without a pump you only get warnings |
| **Maximum run time per fill** | 60 s | If there is not enough water by then, top-up is locked |
| **Maximum run time per day** | 300 s | After that not before tomorrow |
| **Pause between two fills** | 30 min | |
| **Overflow sensor (optional, on = too high)** | | Pump off at once and locked |
| **Leak sensors (optional, on = wet)** | | Pump off at once and locked |

After a lock: find and fix the cause, then press **Release top-up**. It never continues by itself.

### CO2
> ⚠️ **Not yet tested on real hardware**, only with simulations. Watch your fish closely for the first days.

| Field | Default | What it does |
|---|---|---|
| **CO2 solenoid valve** | | What is switched |
| **Open before light on** | 60 min | |
| **Close before light off** | 60 min | At night the valve is always closed |
| **Light on** | 08:00 | Only appears without the module Light |
| **Light off** | 16:00 | Only appears without the module Light |
| **pH sensor (optional)** | | Without a valid value the valve stays closed |
| **Close below pH** | 6.6 | Opens again only from 0.2 above it |

### UVB lamp
> ⚠️ **Not yet tested on real hardware**, only with simulations. Not offered for aquariums.

| Field | Default | What it does |
|---|---|---|
| **UVB lamp (switch or light)** | | Only counted, not switched |
| **Replace after (hours on)** | 3000 h | A warning follows after that. Check the maker's advice |
| **Hours it has already been on** | 0 | For a used lamp |

After replacing the lamp press **UVB lamp replaced**, and it counts from 0 again.

### Warnings
The last form of the setup. Later: gear → **Redo one module** → **Warnings / notifications** (at the very end of the list).

| Field | Default | What it does |
|---|---|---|
| **Phones (notify services)** | | Who gets messages. The list shows devices with the Home Assistant app. Empty = no messages to phones |
| **Alarm after (minutes)** | 15 | A problem has to last this long. Some urgent cases report sooner, for example a leak, an overflow and the two temperature limits of the heater |
| **Warn if the air humidity does not change for (hours, 0 = off)** | 4 h | A wet sensor often shows 99 % for hours. If the value stays the same for this long (less than 0.5 % difference), a warning comes. In a tank that is always very humid, set it higher or switch it off |
| **Warn if a sensor sends nothing for (minutes, 0 = off)** | 360 | Applies on the first day. After that the integration learns the rhythm of each sensor |
| **Switch a device back on after it was switched off by hand (minutes)** | 30 | How long a device switched by hand is left alone |

If a problem lasts, you get a new message every 6 hours. Once it is solved you get "resolved". You also see all current warnings on the **Aquaterra** page.

## The Aquaterra page and the card
![The Aquaterra page with card, buttons, warnings and logbook](img/guide-page-en.jpg)

**Aquaterra** in the sidebar shows the card, the current warnings and the latest logbook entries of each tank. Several tanks get tabs.

**On the card**
- **Tap a device in the picture** to switch it: lamp, filter, air pump, fan, heater, mister. Only while Control is on or during maintenance.
- **Tap a value in the info box** to see its history.
- **Buttons below the picture:** coloured means on. **Automation** is the switch Control. **Light: schedule** only appears while the light is switched by hand.

**Putting the card on another dashboard:** edit the dashboard → **Add card** → **Aquaterra Pilot**. You do not have to fill in anything; empty fields come from the setup. In the editor you can change the scene, lamp, fish, animal and cabinet colour. With several tanks, choose the tank at the top. All options: [README](../README.md#dashboard-card).

**Rearranging the page**
1. Tap the pencil at the top right.
2. Choose **Take control**. Leave **Start with an empty dashboard** off, otherwise the page is empty.
3. Add, move or remove cards like on any dashboard. *Aquaterra warnings* and *Aquaterra logbook* are also available as single cards.

From then on the page is yours, and new tanks no longer appear on it by themselves. The [way back to the automatic page](../README.md#new-in-04-feeder-water-level-co2-moonlight-preview) is in the README.

## The logbook
The **Logbook** button on the card opens it. Which buttons you see depends on your modules.

- **Fed**, **Water change**, **Additive: …**, **Filter cleaned: …**: one tap enters it with the current time. This also settles the reminder, and the interval starts again.
- **Water values:** enter numbers (empty fields are fine), then **Water values save**. **Water values: History** shows the chart.
- **Note:** write a text and press Enter.
- **Delete:** tap the ✕ next to the entry, then **Delete?**.
- **Correct:** for water values the pencil opens the numbers. An empty field removes the value.

While Control is off, the top also shows what it would have switched.

## Entities and actions
Each tank is a device in Home Assistant with these entities. Only those that fit your modules appear.

| Entity | What for |
|---|---|
| **Control** | Automatic control on and off |
| **Maintenance mode** | Pumps, heater, mister and fan do not come on by themselves for 60 minutes, see [Maintenance](#maintenance-cleaning-water-change) |
| **Feeding mode** | Pause the pumps for 10 minutes, they start again by themselves |
| **Light on**, **Light off**, **Day brightness** | Change light times and brightness, applies at once |
| **Toggle light**, **Light: back to schedule** | Light by hand and back |
| **Light preview (time-lapse)** | Show the light day in one minute |
| **White light**, **Plant light** | Dim white and colour separately (light types 3 and 4 with own colour) |
| **Problem** | On while there is a warning. Good for your own automations |
| **Light phase**, **Heater**, **Water temperature** | Current state |
| **GH**, **KH**, **pH**, **Nitrite**, **Nitrate** … | Last measured water value |
| **Release top-up** ⚠️ | Lift the lock after a leak, overflow or failed fill |
| **UVB lamp hours**, **UVB lamp replaced** ⚠️ | Hours on, and restarting the count |
| **Temperature gradient** ⚠️ | How much warmer the warm side is than the cool side. Only with both sensors |

⚠️ = not yet tested on real hardware, only with simulations.

The actions for your own automations (for example `aquaterra_pilot.feeding_mode`) are listed in the [README](../README.md#actions). To try them: **Settings → Tools → Actions** (in older versions **Developer tools → Actions**), then search for *Aquaterra*.

## When something does not work
| What you see | Cause and solution |
|---|---|
| Nothing is switched | **Control** is off. Switch it on |
| Tapping the card does nothing | The same: Control is off. For work on the tank start **Maintenance** |
| A device comes back on while you work on the tank | Start **Maintenance** first, then switch it off |
| A change is gone again | **Looks good, create it** was not tapped at the end |
| A field cannot be found | Scroll further down in the form. Otherwise it does not fit the chosen light or heater type or the tank type |
| A module is missing in the list | It is not switched on, see [Adding or removing modules](#adding-or-removing-modules) |
| A pump, additive or filter is missing after a change | The tick for the next entry was missing, see the [note](#careful-with-pumps-additives-and-filters). Add it again |
| A device does not react after switching it by hand | It is paused for 30 minutes (set under Warnings) |
| The light does not follow the schedule | Press **Light: schedule** on the card |
| The light has the wrong colour or brightness after a WLED restart | Fixed in 0.4.4: update the integration and restart Home Assistant |
| No moonlight after the light's socket was off for a moment | Fixed in 0.4.9: update the integration and restart Home Assistant |
| The mister goes off again at once | The humidity sensor gives no value, none is chosen, or the reservoir counts as empty |
| Warning "the air humidity does not fall" | Dry the humidity sensor and hang it where nothing drips on it and the mist does not hit it. Start [maintenance](#maintenance-cleaning-water-change) first, else the mister starts when the sensor measures dry room air |
| Warning "the air humidity does not rise" | Fill the reservoir, check the mister and the humidity sensor. The mister works as usual again as soon as the humidity rises |
| Warning "should run but has stayed off" | The socket does not switch the pump on. Check whether it answers and is not locked, and try it by hand |
| Warning "Internal error in the part …" | Check this device on the tank, then restart Home Assistant. If it comes back, please open an issue |
| The fan goes on and off every few minutes | It probably blows right on the humidity sensor: hang the sensor somewhere else. Also give the fan a fixed run length (for example 20) and a longer minimum pause (for example 60), or set "on above" and "off below" further apart |
| The fan starts after every misting | Set **Sensor rule waits after the mister** |
| No messages on the phone | No phone is chosen under Warnings |
| Card or page is missing or looks old after an update | Restart Home Assistant, then reload the page in the browser (in the app, reset the frontend cache) |
| Messages, logbook or entity names are in another language than the card | They follow the system language (Settings → System → General), the card follows the language in your own profile |
| Self-test or warnings report missing devices right after a restart | Fixed in 0.4.10: both now wait until the devices answer, at most 15 minutes. What is still reported then really does not answer |
| Not sure whether all devices answer | Run the action `aquaterra_pilot.self_test`. The result is in the logbook |

Nothing helps? Open an [issue](https://github.com/Teschler193/aquaterra-pilot/issues), please without personal data such as real entity ids or phone names.
