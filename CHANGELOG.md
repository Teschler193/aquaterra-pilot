# Changelog

All notable changes per version, written for people who use the integration. Newest first. Planned work is in the [roadmap](#roadmap) below.

## 0.5.4
- **Changed: the mister no longer cuts a fixed fan run short.** A fan that blows on the humidity sensor can push the reading below *Mister on below* within minutes. The mister then started, and because it has priority, the fan went off long before its fixed length was over. Now the humidity rule of the mister waits while the fan does a run of a fixed length, and 5 more minutes until the reading has recovered (65 minutes at most). If the air is really dry, it sprays right after that. Fixed times of the mister and a mister switched on by hand still come first and end the run. Without a fixed run length nothing changes.
- **After updating:** restart Home Assistant.

## 0.5.3
- **New: fixed run length for the fan**, for example 20 minutes on and then off for at least 60. The humidity sensor only starts the fan, and the clock alone ends the run, even when the humidity has fallen far below *Fan off below*. It also works **without a sensor**: run and pause then take turns. The mister keeps its priority and the wait after it. Set *Fixed length of each run* and *Minimum pause after a run* in the fan setup. 0 = as before.
- **New: warning when the humidity does not move.** A wet sensor often shows 99 % for hours. If the value stays the same for 4 hours, a warning comes. The time can be changed in the module *Warnings*, 0 = off. In a tank that is always very humid, set it higher.
- **Changed:** the field *Minimum pause by sensor* is now called *Minimum pause after a run*. Your value stays.
- **After updating:** restart Home Assistant.

## 0.5.2
- **Fixed: the fan could switch on and off every minute.** When a fan blows on its own humidity sensor, the reading can fall from "on above" to "off below" within a minute and rise again just as fast. The fan followed every swing, about 25 times an hour, which wears out the relay of the socket. Now the sensor rule lets it run at least 5 minutes and then keeps it off at least 10. The mister still switches the fan off at once, and fixed times and safety switch-offs do not wait either.
- **New: both times can be changed** in the fan setup (*Minimum run time by sensor*, *Minimum pause by sensor*, 0 = none). They also apply to a fan that cools by temperature. Existing tanks get 5 and 10 minutes without any change.
- **After updating:** restart Home Assistant.

## 0.5.1
Security update: the integration was attacked on purpose in a test installation. Nobody got in without signing in to Home Assistant, but signed-in users could do more than they should.
- **Fixed: users who may only look could switch.** The integration's own actions and the logbook did not check the rights of the user. Somebody in the *Read only* group could pause pumps, switch the light, start maintenance and write or delete logbook entries. Now it takes the right to control the tank's *Control* switch. Normal users, administrators and automations notice nothing.
- **Fixed: a broken logbook entry could stop saving.** An entry sent with extremely nested data could not be saved, and from then on nothing of this tank was saved any more. Very long entries could fill the disk. Entries are now limited and checked, and impossible water values are refused.
- **Fixed: feeding mode without a limit.** The action `aquaterra_pilot.feeding_mode` accepted any length, so the pumps could have stayed off for months by mistake. Now it is 1 to 120 minutes.
- **After updating:** restart Home Assistant.

## 0.5.0
When something fails, the rest of the tank carries on, and the heater no longer trusts the average of two sensors that contradict each other. In normal operation nothing changes, and there is nothing to set.
- **Fixed: overheated water with one wrong temperature sensor** (heater type 3, aquarium and paludarium). Several sensors were averaged, also for the hard cut-off. If one of two hung dry at 20 °C, the water could reach 28 °C before the average was high enough. Now, when sensors differ by 2 °C or more: with three or more, the majority counts. With two, the heater follows the colder one, so the tank does not get cold, and goes off at *Hard cut-off above* of the warmer one, so it does not get too hot. If the warmer one holds the heater off but does not cool down while the other does, it is the faulty one and is ignored until both agree again. The water can move between *Heater on below* and *Hard cut-off above* during that time, in rare cases up to about 1.5 °C beyond, and the warning asks you to check with a thermometer. In a terrarium the average stays, because warm and cool spots are normal there.
- **Fixed: an error in one part stopped everything.** An unexpected error, for example in the light, kept the heater, pumps and all other devices from being controlled, and only the system log knew. Now every part, and every pump, works on its own. If the error lasts 2 minutes, a warning names the part. A mister, top-up pump, CO2 valve or humidity fan that nobody watches any more is switched off, a heater of type 3 after the alarm delay.
- **Fixed: a device that never answers held up all others.** The integration now waits 20 seconds at most.
- **New: warning when a pump stays off.** It should run and was switched on, but still reports "off" after the alarm delay.
- **Fixed: the fan ran on without end when its humidity sensor failed.** It now goes off after the alarm delay. Fixed times still apply. A fan that cools by temperature goes on, because stopping it could overheat the animals.
- **New: the mister pauses when it has no effect.** If the humidity does not rise by 3 % in three full runs in a row (at least 15 minutes of spraying together), the reservoir is probably empty or the sensor broken. Until now it sprayed again after every pause, day and night. Now a warning comes and one run is tried every 3 hours, until the humidity rises. Fixed times still apply.
- **New: a failed sensor of the mister or fan is reported** even if it is not chosen in the module *Sensors*.
- *Tested with simulated faults, also in a real Home Assistant, but not yet on a real tank.*
- **After updating:** restart Home Assistant.

## 0.4.10
*Released together with 0.5.0.*

No more false alarms after a restart: the self-test and the warnings wait until the devices answer.
- **Fixed: the automatic self-test ran too early.** It started 2 minutes after the integration was loaded. Systems such as Zigbee2MQTT often need longer after a restart, so it reported sensors and sockets as not reachable although nothing was wrong. Now it runs as soon as every device of the tank answers, at the latest 15 minutes after Home Assistant has started.
- **Fixed: "not reachable" warnings during the start.** With a short alarm delay, sensors and devices that were still starting were reported to the phones. These warnings now wait in the same way. Real failures are not hidden: the time without an answer counts from the beginning, so with the default delay of 15 minutes a sensor that stays away is reported about 15 minutes after the start, as before.
- **Changed: a self-test message goes away by itself** once the devices answer. Until now it stayed until the next self-test. A self-test started by hand during the start says that some devices may still need a moment.
- **Changed: automatic feeder.** If a feeding time falls into the start and the feeder does not answer yet, it gets until the end of the feeding time (15 minutes) before the message "did not trigger" goes out. A button that has never been pressed no longer counts as not reachable in the self-test.
- **Unchanged: the control never waits.** Heater, pumps and all other devices are regulated from the first second as soon as they answer, and dangers such as too warm or too cold water or a leak are reported at once, also during the start.
- **After updating:** restart Home Assistant.

## 0.4.9
The moonlight comes back by itself after the light's socket was off for a moment, and so does the daylight.
- **Fixed: no light after the socket went off and on again.** A press on the button of the power strip or a short power cut was taken for switching the light by hand, so the light stayed paused until the next phase of the schedule. At night that meant no moonlight until sunrise. This happened when the lamp's controller (such as WLED) was back so quickly that Home Assistant never saw it as unavailable. Now the lamp gets its scheduled state as soon as it reports back, day and night, whoever switched the socket.
- **No flash of light from the integration:** at night every segment is first set to dark or to moonlight, and the main light comes on last. What a lamp shows by itself in the first seconds after it gets power depends on its own settings.
- **Unchanged: what you switch by hand counts.** A lamp switched in an app, by an automation or with **Toggle light** stays as you set it, and a socket that is off at night stays off until the light comes on in the morning. In the first 90 seconds after the socket comes on, only switching through Home Assistant counts as by hand; other changes are taken for the lamp starting up.
- *Tested with simulations, not yet on real hardware.*
- **After updating:** restart Home Assistant.

## 0.4.8
*Released together with 0.4.9.*

Aquaterra Pilot speaks French and Dutch, next to English and German. Nothing is switched differently.
- **New: French and Dutch.** Everything is translated: the setup with all help texts, entities, warnings and reminders on the phone, the logbook, the card with its editor and dialogs, and the Aquaterra page. The setup, the card and the Aquaterra page follow the language of the Home Assistant user; entity names, messages and the logbook follow the language of the Home Assistant system. Every other language still shows English.
- **Changed: options in the card editor** (lamp, fish, animal, cabinet, buttons) are shown in your language only, no longer in German and English side by side.
- **Good to know:** with French or Dutch, the names of the entities change from English to that language. The entity ids stay, so dashboards and automations keep working. The user guide and the names of the actions are still in English (guide: also German).
- *The French and Dutch texts have not been checked by native speakers yet.* Corrections are welcome as an [issue](https://github.com/Teschler193/aquaterra-pilot/issues).
- **After updating:** restart Home Assistant and reload the browser page once.

## 0.4.7
*Released together with 0.4.9.*

The mister has priority: while it runs, the fan is off. And a wet humidity sensor no longer keeps the fan running for hours.
- **New: the fan stops when it has no effect.** A drop of water in the humidity sensor can make it read almost 100 % for hours; the fan ran all that time and cooled the tank down. If the humidity stays above *Fan on above* and falls by less than 3 % in 30 minutes of running, the fan now stops and a warning asks you to check the sensor and the fan. It tries again after 3 hours, and at once works as usual when the humidity is clearly below *Fan on above*. Fixed times still apply. Only for humidity sensors: a fan that cools by temperature is never stopped. The time can be changed in the fan setup (0 = off).
- **Changed: the fan goes off when the mister starts.** Until now a fan that was already running stayed on during the misting, and without a set wait its sensor could even start it in the middle of it. Now the fan is off for as long as the mister runs, whatever its sensor or a fixed time says and whoever switched the mister on. A fan switched on by hand goes off again at once. There is nothing to set. *Tested with simulations, not yet on real hardware.*
- **Changed: fixed fan times** that fall into a misting: the fan stops, and what is left of its run time follows afterwards. If mister and fan are set to the same time, the mister goes first.
- **Unchanged:** *Sensor rule waits after the mister* starts when the mister is done. A fan without a sensor and without fixed times is not switched.
- **After updating:** restart Home Assistant.

## 0.4.6
A warning when land animals can no longer warm up or cool down. Everything new is off until you set it up; nothing is switched differently.
- **New: warm and cool side** (module *Sensors*, paludarium and terrarium). Land animals need a warm place and a cool one. Choose a temperature sensor for each side and set the limits: a warning comes when the warm side is too cold to warm up, or the cool side too warm to cool down. The warm side is only checked by day, from one hour after the sunrise is complete, so a cool night is no problem; the cool side is checked day and night. It only warns and switches nothing. Off until you set it up. *Not yet tested on real hardware.*
- **New: sensor *Temperature gradient*:** how much warmer the warm side is than the cool side.
- **Changed: heater warnings in a terrarium** talk about the temperature at the heater, no longer about water.
- **Fixed: false "sensor unavailable" warnings with an alarm delay of 0 minutes.** Every working sensor was reported all the time.
- **After updating:** restart Home Assistant. To use it, open **Configure → Redo one module → Sensors**. The right limits depend on the species.

## 0.4.5
No more full light in the dark: the light's socket stays on, and the moon starts dim. And the fan leaves the mist alone after a restart of Home Assistant, too.
- **Changed: the light's socket is never switched off.** Until now it went off after the light and on again for the moonlight or the morning. Many lamps and controllers start at full brightness when they get power, so the animals got a flash of full light after hours of darkness. Darkness and moonlight are now made with the lamp alone. A socket that is off (switched by hand, power cut) comes on again with the light, never in the dark; that night has no moonlight.
- **Removed: three socket settings.** *Socket on before light on*, *Socket off after light off* and *Restart the lamp after* are gone, because they switched the socket off. A lamp that does not answer is still reported, but no longer restarted by cutting its power.
- **Fixed: full light when the moonlight starts after a power-up.** With a wandering moon on WLED, the main light was switched on before the segments were set, so all segments shone at full brightness for several seconds and then faded slowly. Now every segment is set first and the main light comes on last; it waits for segments that have not answered yet.
- **Fixed: slow fade after a restart.** A lamp that comes back bright in the dark is now set to moonlight or off at once instead of fading over 20 seconds, also when the light was paused by hand before.
- **Fixed: the fan ignored its wait after the mister when Home Assistant restarted.** The time of the last misting was only kept in memory. After a restart or a reload the fan's sensor rule could start at once and blow the fresh mist away. Now the time is saved and *Sensor rule waits after the mister* goes on. If the mister was running when Home Assistant stopped and is off afterwards, the wait counts from the restart. Fixed fan times are not affected.
- **Fixed: the mister's own minimum pause was lost in the same way,** so it could start again right after a restart.
- **After updating:** restart Home Assistant and reload the browser page once. If a lamp sits behind a socket, set the socket's own power-on behaviour to *on* or *previous*. On WLED, switch off *Turn LEDs on after power up/reset* (Config → LED Preferences), so it starts dark after a power cut.

## 0.4.4
The light finds its way back after a restart of the lamp's controller.
- **Fixed: wrong colour or brightness after a WLED restart.** After an update, a restart or a power cut, a controller such as WLED can come back with its own colour and brightness. The integration took the lamp or segment for already set and left it like that until the next phase of the schedule, for example a bright segment instead of the moonlight. Now every lamp and segment that answers again gets its scheduled state sent again.
- **After updating:** restart Home Assistant.

## 0.4.3
Maintenance for pumps, heater, mister and fan, and switching off by hand that is always respected.
- **New: maintenance.** The button **Maintenance** on the card (30 minutes to 4 hours), the switch *Maintenance mode* (60 minutes) or the action `aquaterra_pilot.maintenance`. Until the end pumps, heater, mister and fan do not come on by themselves, nor do top-up, CO2 and feeder. The light is not affected and follows its schedule. What is switched off by hand stays off, and the dialog lists every device with a switch, also a second pump. It works while Control is off, too.
- **It always ends by itself,** also after a restart of Home Assistant, with a message to the phones 5 minutes before and at the end. Then everything follows the setup again. With Control off, the pumps that ran at the start come back on.
- **Safety stays:** the heater's hard cut-off, the limits of mister, top-up and CO2 still switch off. Warnings about switched-off or unplugged devices pause; leaks and too much heat are still reported.
- **Fixed: a device switched off by hand came back on at once.** For 20 seconds after the integration had switched a device itself, switching by hand was taken for a late report of the device and undone, again and again. Switching by a person or another automation now always counts, and the device stays as it is for the set time (default 30 minutes).
- **After updating:** restart Home Assistant and reload the browser page once. When maintenance ends, the heater can come on: it must be under water by then.

## 0.4.2
An editable Aquaterra page, a fan that leaves the mist alone, and fewer false fan alarms.
- **New: edit the Aquaterra page like any other dashboard.** The page now has Home Assistant's pencil at the top right. **Take control** turns it into your own version: add cards for any device, move, resize or remove what is there, add views. Until then the page keeps building itself from your tanks, as before. Editing needs an administrator account.
- **New: two cards for every dashboard.** *Aquaterra warnings* and *Aquaterra logbook* (number of entries selectable) show the two boxes of the page and can be added to any dashboard.
- **New: choose the tank in the card editor.** With several tanks, the card *Aquaterra Pilot* has a field *Tank*; before, this only worked in the code editor.
- **New: the fan waits after the mister.** The mister itself pushes the humidity over the fan's *on above*, so the fan started a few minutes into each misting and blew the fresh mist away. In the fan setup, *Sensor rule waits after the mister* (minutes, default 0 = as before) keeps the fan's sensor rule from switching it on while the mister runs and for that long after it switched off. Fixed fan times are not affected.
- **Fixed: "fan is on but not running" for small fans.** Many small fans draw less than their socket can measure, so the fan check only starts once the fan's power was really seen. A single short reading when the fan starts (a few watts for some seconds) was enough for that, and from then on every longer fan run raised the warning, followed by "resolved" when the fan switched off. Now the power has to show for at least 3 minutes in a row. What was learned by older versions is not taken over; a fan whose power can really be measured is learned again at its next run.
- **After updating:** restart Home Assistant and reload the browser page once. To use the fan wait, open **Configure → change a module → Fan** and enter the minutes. After **Take control** the page belongs to you: a tank that is set up later does not appear on it by itself. To get the automatic page back, open the raw configuration editor of the page and replace everything with the two lines `strategy:` and `  type: custom:aquaterra-pilot`.

## 0.4.1
First stable release of the 0.4 update: everything from the betas 0.4.0b1 and 0.4.0b2, plus the following. Everything new is off until you set it up.
- **New: the light preview ends with the moon.** With moonlight set up, the time-lapse finishes with the moon wandering once over the light wave (or the moon lamp shining briefly).
- **New: water reservoir for the mister.** Optional float switch or level sensor in the mister setup. Empty for a minute: a warning, and the mister stays off (also at fixed times and when switched on by hand) until there is water again. *Not yet tested on real hardware.*
- **New: UVB lamp hours** (module *UVB lamp*, not offered for aquariums). Counts the hours the UVB lamp is on, warns at the set limit (default 3000 h), **UVB lamp replaced** starts again and writes it to the logbook; sensor *UVB lamp hours*. *Not yet tested on real hardware.*
- **New: night setback for terrariums** (heater stage 3). In a night window the heater targets and its low warning are a few degrees lower (at most 5 °C, default off); the hard cut-off stays. Never used for water tanks. *Not yet tested on real hardware.*

## 0.4.0b2
- **New: moonlight by the real moon.** In the light setup, **Moonlight runs** offers *own times* (as before), *real moon* or *off*. *Real moon* switches the moonlight on while the moon is above the horizon at the Home Assistant home location; the set brightness is for the full moon, a thinner moon shines dimmer, a new moon stays dark. Calculated locally, no internet needed.
- **New: the moon wanders over the light wave.** With **Moon wanders over the light wave** one lamp or segment of the wave shows the moon at a time and it moves from the first to the last, from moonrise to moonset (*real moon*) or through the own times. Works with WLED segments and with several lamps.
- **Changed: moonlight fades in and out** over 20 seconds instead of switching hard (lamps that can fade).
- **Changed: the card no longer shows the Preview button by default.** Card option `preview_button: true` brings it back; the button entity and the action stay. While a preview runs, **Stop** still shows.
- **Changed: the tank page is tidier.** The box with the setup in words is gone; the page shows the card, the warnings and the logbook. The setup stays in **Configure**.

## 0.4.0b1
Beta of the big 0.4 update: a page per tank, setup by tank type, light preview, moonlight, automatic feeder, water level with leak alarm and CO2. Everything new is off until you set it up; tanks that do not use it behave as before.
- **New: own page per tank in the sidebar.** *Aquaterra* shows each tank with its card (all buttons), the current warnings, the latest 20 logbook entries (with Control off: what it would have switched) and the setup in words. Several tanks get tabs.
- **New: the tank type shapes the setup.** Aquarium, paludarium and terrarium tick the modules that usually fit, leave out the ones that do not (no mister for an aquarium; no water changes, water values or CO2 for a terrarium; air humidity fields only where they fit) and suggest matching starting values (terrarium heater 25 to 27 °C). Modules and fields already set up always stay. **Configure → Change tank type** changes it later.
- **New: light preview in time-lapse.** The card button **Preview**, the button entity *Light preview (time-lapse)* or the action `aquaterra_pilot.light_preview` play the whole light day (dark, sunrise with the wave, day, sunset, dark) on the real lamps in 60 seconds (20 to 600). It also works with Control off: the lamps are saved first and put back afterwards. **Stop** or **Light: back to schedule** ends it; overheat protection always wins.
- **New: moonlight.** Optional in the light setup: a separate lamp, a WLED segment outside the wave, or the main lamp itself (dimmable, without a wave). Own times (default 20:30 to 23:00), brightness (default 5 %) and colour, only while the day light is off.
- **New: automatic feeder.** Optional in the feeding plan: a `switch`, `button`, `input_button` or `script` is triggered at each feeding time, at most once, only in the 15 minutes after it, never on a fasting day and not when somebody fed by hand in the hour before. Pumps marked for it pause, the logbook gets an entry. A feeder that does not answer is reported, and the normal reminder follows.
- **New: water level, top-up, overflow and leak alarm** (module *Water level / top-up*). Float switch or level sensor; top-up pump only while the sensor answers and says low, at most 60 seconds per fill and 300 seconds per day by default, with a pause between fills. No rise within a fill, overflow or a wet leak sensor switch the pump off at once and lock the top-up until **Release top-up** is pressed. *Not yet tested on real hardware.*
- **New: CO2 valve with the light period** (module *CO2*). Opens 60 minutes before light on and closes 60 minutes before light off by default, never at night; optional pH limit (closes below 6.6, opens from 0.2 above, closed without a valid pH reading). *Not yet tested on real hardware.*
- **Before you update:** this is a beta for testing. Keep Control off at first for new modules and compare with the logbook. Water level and CO2 were only tested with simulations; please report how they work with real devices.
- **After updating:** reload the browser page (or clear the app cache) so the new card and the tank page load. Nothing else is required.

## 0.3.17
The heater keeps running when one water sensor fails.
- **Fixed: a faulty reading of one sensor could switch off the heater.** Some temperature sensors send an impossible value on a fault instead of going unavailable (typically 85 °C or -127 °C). This value went into the average of all water sensors: with 85 °C the hard cut-off could switch the heater off although the other sensor measured normal water. Readings below 0 or above 50 °C now count as a failed sensor and are left out. A warning names the sensor and its value.
- **Clarified: one failed sensor does not switch off the heater.** With several water sensors (heater type 3), the heater keeps regulating on the sensors that still deliver a value, and you get a warning for the failed one. Only when no sensor delivers a usable value for longer than the alarm delay is the heater switched off, with an alarm to check the water at once. The help text in the heater setup said otherwise; it is corrected. Slow sensors that only report on a change never count as failed.
- **After updating:** nothing is required.

## 0.3.16
Fixed times for mister and fan, a fairer comparison with existing automations, and fewer false alarms.
- **New: fixed times for the mister and the fan.** In the setup of each, a field *Also spray / run at these times* (for example `08:00, 12:00, 16:00`) and a run time. At these times the device runs for the set minutes, even when the humidity or temperature sensor says all is fine. This keeps moss on the land part nicely damp, gives all plants enough water (the mister is their shower, also those away from the stream) and airs the tank regularly against mould. The sensor rules stay as they are. The fan waits while the mister runs, so the mist is not blown away. A fixed run is not cut short by the humidity target or the run-time limit; a hand switch-off still wins.
- **New: warning when the water is too warm** (Sensors module, *Warning: water temperature above*, 0 = off). It is separate from the heater's hard cut-off.
- **New: second warning when a lamp controller stays unreachable** after the automatic restart by its socket.
- **Changed: fans that draw too little power.** Many small fans draw less than a socket can measure. A fan's "on but not running" warning now only appears for a fan whose power was measured above the limit at least once. The limit can be set (*Counts as running above*), and 0 switches the check off.
- **Changed: sensors that only report on a change.** Temperature sensors often send nothing for hours while the value stays the same. The "no readings" warning now learns each sensor's own rhythm: the limit is three times its longest pause of the last 7 days (at least 30 minutes, at most 24 hours), so slow sensors stay quiet and fast sensors are still found quickly. Until a sensor has been watched for a day, the limit from the Warnings module applies (default now 360 minutes). The warning also waits for the alarm delay now, like all others.
- **Fixed: with Control off, switching by other automations paused the integration.** While Control is off, the integration no longer treats switching from outside as a hand switch, so the list *what it would have switched* follows its own rules and can be compared with an existing automation. Switching Control on or off starts with no pauses.
- **Fixed: the list *what it would have switched* was lost on every restart and showed only 60 entries.** It is now saved, keeps up to 2000 entries and the card shows the last 300.
- **After updating:** nothing is required. Fixed times are empty by default. Existing settings keep their values; to use the new limit for sensors open **Configure → Warnings** once.

## 0.3.15
White light and plant light separately.
- **New:** colour lamps (light type 3 or 4) with an own day colour get two lights: **White light** (the white channel of RGBW lamps) and **Plant light** (the colour channels). Each can be switched and dimmed on its own, the plant light also set to another colour, on dashboards, in automations and by voice. Before, the lamp could only be switched as a whole, always with the full mix of colour and white. With a light wave all lamps or segments follow.
- **How it behaves:** a change counts as switching by hand and works while Control is off. It lasts until the next phase of the schedule or until **Light: back to schedule**. While the schedule runs, both lights show the share of white and colour the lamp has right now.
- **After updating:** nothing to set up; the two lights appear by themselves for colour lamps with an own day colour. Lamps with a colour temperature as day colour do not get them.

## 0.3.14
Scenes for aquarium and terrarium, and a choice of looks.
- **New:** the card draws the scene for the tank type: aquarium (water up to the top, LED bar, driftwood, a school of small fish) and terrarium (no water, basking spot with UVB tube, mesh lid, front doors, heat mat, a gecko). Paludarium stays as it was.
- **New:** options for the look, also in the visual editor: `scene`, `lamp` (arch, LED bar, pendant lights, basking spot + UVB), `fish` (orange, yellow, neon school, angelfish, betta, shrimp, none), `animal` (gecko, frog, none) and `tank_style` (wood, white, black). They only change the picture.
- **Changed:** in a terrarium without a water sensor the info box shows no water line.
- **After updating:** reload the browser page (or clear the app cache) so the new card loads.

## 0.3.13
Hands off while Control is off.
- **Changed:** while **Control** is off, tapping the scene in the card (lamp, filter, heater, air pump, fan, mister) and the card's device buttons switch nothing. A short note under the picture says so. So with Control off, nothing in the tank is switched, not even by a stray tap on a touch screen. Switch **Control** on to tap again. The Home Assistant buttons and the services `aquaterra_pilot.light_toggle` and `aquaterra_pilot.light_resume` keep working.

## 0.3.12
Tapping the scene works again.
- **Fixed:** tapping the lamp in the card did nothing; only the button switched it. An invisible night-sky layer lay over the scene and caught the taps. The fan was blocked the same way by the glass reflection.
- **Changed:** larger tap areas. The whole filter box now switches the pump (before only the thin pipes did), the lamp reacts to taps near the arc, the whole heater area switches the heater instead of only its small light, and fan and air pump got finger-sized areas too (made for touch panels and tablets).
- **After updating:** reload the browser page (or clear the app cache) so the new card loads.

## 0.3.11
Filter care.
- **Filter care.** New module: add each filter with a name and a cleaning interval (default 28 days). When one is due, the phones get a reminder at 10:00, once a day until done. The card's Logbook dialog has a button **Filter cleaned: <name>** for each filter; it starts the interval again and shows in the logbook.
- **After updating:** switch the module on under Configure, Modules.

## 0.3.10
All times in one place.
- **Schedule.** The menu under Configure has a new entry **Schedule (on and off times)**. One form shows every time of the tank: light on and off, sunrise/sunset duration, mister day and night, on and off minutes of pumps with an interval (up to four), feeding times and the water change reminder. Only modules you use appear. Saving works as for the other entries of the menu.
- **After updating:** nothing to do. The times are the same as before; they are only easier to find.

## 0.3.9
Light wave: sunrise and sunset across several lamps or segments.
- **Light wave.** New optional field **Light wave** in the light setup: several lamps or WLED segments, left to right. Instead of all at once they come on and go off one after another. On/off lamps switch in turn; dimmable lamps get three waves of brightness; colour lamps and segments get three waves of colour (red, warm orange, day colour), each a third of the sunrise, with smooth fades. The sunset runs back from right to left (can be switched off). After a restart in the middle of a sunrise every lamp jumps to its place and fades on.
- **WLED.** Choose the main light as Light and the segments under Light wave. The main light goes on at full brightness, the segments carry colour and brightness. Light type 4 is no longer the same as type 3.
- **Works with the rest.** Toggle light, back to schedule, overheat protection and the socket handle all lamps of the wave. Changing one of them in another app pauses the light until the next phase, as for the main light.
- **After updating:** nothing changes until you choose lamps under Configure, Light. On/off lights now also have the field for the sunrise duration; it is only used with a light wave.

## 0.3.8
Devices switched off by hand come back on, with a message.
- **Back on after a set time.** A pump, the heater, fan, mister or the light's socket that somebody switched off by hand (or another app did) comes back on after **Switch a device back on after…** (new field in the module Warnings, default 30 minutes) when the plan wants it on. The phones get a message such as *"Pump" was off for 30 minutes and was switched back on.* No message when it was switched on again by hand, or when Control is off.
- **Light socket.** A light socket switched off by hand during the light period no longer pauses the light until the next phase. It comes back on after the same time, with a message, and the lamp follows the schedule again.
- **After updating:** existing tanks keep 30 minutes. Set your own time under Configure, Warnings.

## 0.3.7
Light by hand, a calmer card.
- **Light by hand.** Tap the lamp in the card, press the new button **Toggle light** or call `aquaterra_pilot.light_toggle`. A light that is on goes off and stays off until the next "light on" of the schedule. A light that is off during the light period jumps back to where the schedule is now (for example the right point of the sunrise, with the right colour and brightness). Outside the light period it comes on with the day colour and brightness until the next phase. A socket in front of the lamp is switched on first. This works even while Control is off.
- **Back to the schedule.** The new button **Light: back to schedule** (and `aquaterra_pilot.light_resume`) ends a hand toggle at once, and also a pause after the light was changed in another app. The card shows a **Light: schedule** button and a hint while the light is switched by hand. The light phase sensor has a new attribute `manual` (`on`, `off`, `hand` or empty).
- **Tap the scene to switch.** Tapping the lamp, the filter and pipes, the air pump, fan, heater or mister in the card switches it. Turn this off with `tap: false`.
- **Fewer buttons.** Below the picture the card now shows only **Control**, **Logbook** and, when needed, **Light: schedule**. `buttons: all` brings back a button for every device, `buttons: none` hides them.
- **Calmer water values.** The water values in the info box use a smaller line. `water_values` (also in the card editor) chooses which values show there; the others stay in the logbook.
- **After updating:** the card options `tap_toggle` and `show_controls` are replaced by `tap` and `buttons`. `show_controls: false` still hides the buttons; the card editor removes the old options the next time you save. Reload the browser page once if the card still looks the same.

## 0.3.6
Delete and correct logbook entries, history of the water values.
- **Delete logbook entries.** Every entry in the card's Logbook dialog has a delete button. Tap it twice to remove an entry that was logged by mistake (feeding, water change, additive, water values, note). Reminders then count from the entry before.
- **Correct water values.** Water value tests have a pencil button: change the values and save. An empty field removes that value; nothing left removes the whole test.
- **Water value history.** Each measured water value gets a sensor with the newest value (for example `sensor.my_tank_gh`). The card shows the values as a third line in its info box. Tap one to see a chart of all tests; the logbook has a **Water values: History** button as well. Water value tests are kept apart from the logbook limit, so many feedings never push them out.
- **Tap for history.** Tapping the water temperature, air humidity or air temperature in the card opens Home Assistant's dialog for that sensor with its history and, for sensors with a state class, long-term statistics.
- **Good to know:** the water value sensors have no Home Assistant long-term statistics on purpose, because those cannot be corrected afterwards. The chart on the card is the long-term view, and it always matches the logbook. When a water value is corrected or deleted, the recorded state history of the water value sensors is cleared (needs the recorder, which is on by default).
- **After updating:** the new water value sensors appear by themselves. Entries logged before this version can be deleted as well.

## 0.3.5
Light settings without the options dialog, and an own day colour.
- **Light on, light off and day brightness as entities.** Each tank with a light gets the time entities "Light on" and "Light off" and, for lamps that Home Assistant can dim, the number entity "Day brightness". Changes apply at once without restarting the tank and are saved in the setup.
- **Own day colour.** Colour lamps (stages 3 and 4) can use an own day colour instead of a colour temperature: an RGB colour plus an optional white channel for RGBW lamps, for example a plant mix of red, blue and white. The colour temperature for the day can now be set as well (default 4500 K).
- **After updating:** the new entities appear by themselves. Helpers that held the light times or brightness for old automations are no longer needed. The day colour stays as before until you change it under Configure, Light.

## 0.3.4
The light's socket: lead and lag, and a restart for a lamp that does not answer.
- **Socket lead and lag.** For lamps with a socket in front: the socket goes on a set number of minutes before the light and off a set number of minutes after it, so the lamp's controller has time to start and to finish fading out.
- **Restart a lamp that does not answer.** If the lamp does not answer for a set time although its socket is on during the light period, the socket is switched off for about 30 seconds and on again, once per outage, with a message. If the lamp still does not answer, the warning for unavailable devices follows.
- **After updating:** existing tanks keep the old behaviour (no lead, no lag, no restart). Set the new fields under Configure, Light. New setups start with 1 minute lead, 1 minute lag and a restart after 5 minutes.

## 0.3.3
Test mode removed; new warnings and overheat protection for the light.
- **Test mode removed.** The switch "Test mode", the simulation and the actions `aquaterra_pilot.set_virtual`, `aquaterra_pilot.clear_virtual` and `aquaterra_pilot.set_speed` are gone. The **Control** switch does the same job: while it is off, nothing is switched.
- **Compare with your automations.** While Control is off, the Logbook dialog on the card lists what the integration would have switched, each change once. So you can run it next to existing automations and compare before you switch over.
- **Air warnings.** New limits in the module Sensors: air temperature too low or too high, air humidity too low. A warning goes out after the alarm delay; 0 = no warning.
- **Overheat protection for the light.** New field in the light setup: above this air temperature for 2 minutes the light goes off (also against a hand switch) and comes back 1 °C below it. Needs an air temperature sensor. Off by default.
- **Devices that do not answer.** A pump, the light's socket or lamp, the heater, mister or fan that stays unavailable for longer than the alarm delay raises a warning. A lamp behind a socket that is off does not count.
- **After updating:** the old "Test mode" switch is removed. If test mode was on, Control starts **off**, so nothing starts switching by itself; turn Control on when you are ready. Existing tanks have no air limits and no overheat protection until you set them under Configure (Sensors, Light).

## 0.3.2
Bug fixes, no new features.
- **Fixed: reminders after test mode.** A feeding, water change, additive or water value reminder that came due while test mode was on counted as sent, so it did not reach your phone that day after switching test mode off. Reminders in test mode now only go to the test log, and the real reminder still goes out.
- **Fixed: self-test filled the logbook.** The automatic self-test 2 minutes after every start or reload wrote a logbook entry each time. It now writes only when the result changed (a problem appears or goes away). When everything is fine again, the self-test notification in Home Assistant is removed. Running `aquaterra_pilot.self_test` yourself still always writes the result.
- **Fixed: the same tank could be added twice.** Setup now refuses a name that another tank already uses (case and extra spaces do not matter) and asks for a different one.
- **After updating:** the first start with 0.3.2 writes one more self-test entry to the logbook. From then on it only writes when something changes.

## 0.3.1
Maintenance release, no new features.
- **Fixed: feeding mode action description.** The "On" field of `aquaterra_pilot.feeding_mode` was read as a yes/no value instead of a name, so Home Assistant rejected the action's description (fields and help text in the action editor). It now shows correctly.
- **Checked automatically.** Every change is now checked against the Home Assistant rules (hassfest) and the Marketplace rules before it is released.

## 0.3.0
Safe to run for real: setup checks, more watchdogs, pump programs.
- **Setup self-test.** Checks that every entity of the setup exists and answers. Runs 2 minutes after start and on demand (`aquaterra_pilot.self_test`); the result goes to the logbook, problems also appear as a notification in Home Assistant.
- **Options form prefilled.** When you change a tank later (or redo one module), the form starts with your saved answers instead of empty fields.
- **Stale sensor detection.** A water/air sensor that stays "available" but sends nothing for a long time (default 180 minutes, 0 = off, set under Warnings) raises a warning.
- **Fan power watchdog.** A fan that is on but draws no power raises a warning (needs the fan's power sensor; the fan no longer needs a trigger sensor for this).
- **Pump programs.** Each pump can run always or in an on/off interval cycle (minutes on / minutes off).
- **Feeding mode.** New switch "Feeding mode" and service `aquaterra_pilot.feeding_mode`: pumps marked for it pause for 10 minutes (or the given time) and start again by themselves. Air pumps are not paused by default.
- **Strip tests.** In the logbook you pick the colour field of a typical 6-in-1 strip for GH, KH, pH, NO2, NO3; the value is converted (approximate, your pack's colour chart is what counts).
- **New default thresholds.** Heater on below 23.5 °C / off above 24.0 °C; mister during the day on below 60 % / off above 75 %, at night on below 75 % / off above 85 %. Existing tanks keep their saved values.
- **Guide for replacing existing automations:** see `docs/MIGRATION.md`.

## 0.2.3
- **Simulator in test mode.** The test mode is now a complete simulated tank: lamp, socket, pumps, heater, fan and mister are simulated devices, and the sensors react to them (heater warms the water, the water cools towards room temperature, mister raises the humidity, power sensors show watts when a device is on). It starts from the real values and never touches a real entity. The card shows the simulated values and the simulated time.
- **Fast forward.** Service `aquaterra_pilot.set_speed` runs the simulated clock faster (60 = a day in 24 minutes, 720 = a day in 2 minutes). Light schedule with sunrise/sunset, mister runs, alarms and reminders follow the simulated clock.
- `set_virtual` now overrides a value inside the simulation (for example water 28 degrees), `clear_virtual` restarts the simulation from the real values.
- In test mode the card buttons (and tap-to-toggle) no longer switch real devices; they switch the simulated device instead.
- **Fix: light button on the card.** It targeted the lamp entity even when the lamp was unavailable (nothing happened). Now it falls back to the light's socket when the lamp is unavailable. In test mode the button changes the simulated state.

## 0.2.2 - big update (everything since 0.1.6)
Summary of what this release brings compared with 0.1.6:
- **Test mode** with virtual sensors (on by default; nothing reaches real devices or phones). Services `set_virtual` / `clear_virtual`.
- **Night mode** for the card (night sky, moon, stars, dimmed scene), option `night: auto | on | off`.
- **Options dialog**: change one module, the warnings or the module list without losing the rest.
- **Tracking and logbook**: reminders for feeding (weekly plan), water change (litres), additives, water values; logbook dialog on the card with quick buttons and water value entry.
- **Control buttons** under the picture (control, test mode, light, pump, air pump, fan, heater, mister, logbook) and hints when the control switch is off or test mode is on.
- **Never offered to Alexa, Google or Assist** automatically (entity categories).
- Cleaner scene: staircase shapes and dark rectangle removed. Editor note that empty fields fill automatically. Section asks for full width.
- README with pictures of the scene by day and by night.
- In test mode the card buttons (and tap-to-toggle) no longer switch real devices; only the control and test switches work.

## 0.2.1
- **Test mode.** Every tank gets a switch **Test mode** (on by default, also after any failed start). While it is on, nothing is sent to real devices or to phones: the controller runs on the real sensor values but only *simulates* its switching (simulated states, a log of what it would do). The card shows a hint, a "Testmodus" button and, in the logbook dialog, the list of what would have been switched.
- **Virtual sensors.** Services `aquaterra_pilot.set_virtual` (pretend an entity has a state, e.g. water 17 or 28 degrees) and `aquaterra_pilot.clear_virtual`. They only work in test mode, the real entities are never changed. Leaving test mode drops all virtual values.

## 0.2.0
- Removed the dark rectangle in the back wall of the scene; scene pictures for the README (day, night).
- **Night mode for the card.** When the sun is down (`sun.sun`), the card shows a night sky with moon and stars and dims the scene; the lamp glow stays bright. Option `night: auto | on | off` (also in the visual editor). Without `sun.sun` it falls back to 21:00-06:00.
- **Options dialog.** "Configure" on the integration opens the summary of the saved settings: redo just one module (or the warnings), switch modules on or off, or start over, without losing the rest. Saving restarts the tank with the new settings.

- **Tracking and logbook.** Reminders on the phones (the notify services of the setup), each once per day until done: feeding at the set times from the weekly plan (skipped on days without food, or if you logged feeding just before), water change after the interval at the set time with litres, additives per their interval, water value tests per their interval.
- **Logbook on the card.** A "Logbuch" button opens a dialog: quick buttons for fed, water change (with litres), each additive, entry of the chosen water values (GH/KH in degrees dH, note for drop tests) and free notes; below it the latest entries. Saved by the integration (survives restarts).
- Card hint when the "Steuerung" switch is off.

## 0.1.6
- Removed the brown staircase shapes from the paludarium scene background.
- **Never offered to voice assistants.** All entities of the integration now carry an entity category (switch: configuration, sensors: diagnostic), so Home Assistant does not expose them to Alexa, Google or Assist automatically.
- **Control buttons under the picture.** Steuerung (the automation master switch), Licht, Pumpe, Luftpumpe, Lüfter, Heizung and Nebler - only for what was set up, lit when on, tap to switch. Entities come from the setup automatically; the master switch is looked up by the integration. Can be hidden with `show_controls: false` (also in the visual editor).

## 0.1.5
- **Full width in the automatic section.** The section now asks for the full row width (column span 4, card columns full) instead of the default half-width grid cell.

## 0.1.4
- **Card editor explains itself.** A note at the top says nothing has to be filled in: empty fields are taken from the tank setup automatically, fields only override. It also lists the entities it found.

## 0.1.3
- **Readable setup summary** with real names (light type, pump types, weekly feeding plan, litres per water change, water values) in German or English instead of raw field names.
- Fixed a stray `\n\n` that showed up as text under the summary.

## 0.1.2
- **Water changes with tank volume.** Enter the total volume (optional); the setup summary and the coming reminder then say how many litres to change, e.g. 30 % of 120 l = 36 litres. Without a volume the reminder names only the percentage.

## 0.1.1
- **Feeding plan as a weekly calendar.** Three steps: feeding times and reminder; the foods you use (pick suggestions or type your own); then for every weekday which foods are fed. An empty day is a fasting day. The reminder logic that uses the plan comes with the tracking part.

## 0.1.0 - first version that controls things
**Safety first:** every tank gets a switch **Control** (`switch.<name>_steuerung`). It is **off** after setup and then keeps its last state across restarts. While it is off nothing is switched. Warnings and status sensors work anyway, so you can watch first and switch control on when you trust it. Your existing automations are not touched; do not run both on the same device.

- **Light**: schedule with sunrise and sunset. Plain lights: on/off. Dimmable lights: brightness ramp (set the day brightness in the setup). Colour lights: red - orange - warm white wave, white day. An optional socket in front of the lamp goes on before the lamp is addressed and off after it. If somebody switches the light by hand, the control leaves it alone until the next phase.
- **Heater**: stage 1 keeps it on. Stage 2 adds a watchdog (on but no power for 3 hours). Stage 3 regulates with the temperature sensors (mean value, on below / off above), **hard cut-off** at the limit that stays off until the water cooled down, fail-safe off when all sensors are gone, low-temperature warning and "heater on, water cold, no power" warning. The cut-off also wins over a hand override.
- **Pumps**: kept running. With a power sensor: a pump that is on but draws almost nothing for the alarm delay is restarted once, then you get a warning. Switched off by hand (feeding): back on after 30 minutes.
- **Mister**: day/night humidity windows, maximum run time, minimum pause. If it runs the maximum without reaching the target (empty tank?) it stops and warns. Never keeps running without a humidity reading.
- **Fan**: on/off by a humidity or temperature sensor with hysteresis.
- **Sensor watchdog**: warning when a sensor is gone for the alarm delay, or when redundant water sensors differ by 2 degrees or more.
- **Warnings** by phone notification (German or English following your Home Assistant language): when raised, still active after 6 hours, and when resolved.
- New entities per tank: Control (switch), Problem (binary sensor with the list of warnings), Light phase, Heater state, Water temperature (mean) as sensors.
- Setup: light setup has a "brightness during the day" field. Existing tanks keep working with 100 percent; a tank set up before this version has no such field, set it up again to choose it.
- Tests simulate whole days (morning sequence, hand switching, hard cut-off, sensor loss, pump watchdog, mister, fan, warnings).

## 0.0.12
- Water values: the usual set GH, KH, pH, nitrite and nitrate is pre-ticked. Every value in the list can be ticked or unticked, so each person tracks only what they measure (CO2, phosphate, iron and others stay optional).

## 0.0.11
- **Scene shows only what you set up.** New pictures: an **air pump** in the cabinet with a hose, air stone and rising bubbles, and a **fan** in the tank lid that spins when on. Water pump / filter pipes, heater and mister appear only if the module was chosen. Without any setup (preview) everything is shown.
- Water pumps (water, internal or external filter) drive the pipes and the filter; an air pump no longer does.
- Setup dialog: four new steps for the tracking modules.
  - **Feeding plan**: up to three feeding times, what is fed, reminder.
  - **Water changes**: every how many days, how much, reminder and time.
  - **Additives**: any number, each with name, dose and interval.
  - **Water values**: pick GH, KH, pH, nitrite, nitrate, ammonium, phosphate, iron, CO2, conductivity; drop test, strips or both (converted internally later); interval and reminder.
- These steps only collect your plan so far. Reminders, the logbook and the drop/strip conversion come with the control logic.
- Visual editor: new fields for air pump and fan.
- Tests now also run the whole setup chain with a stand-in for Home Assistant.

## 0.0.10
- Card fills the full width of its section in sections dashboards (grid options, block layout).

## 0.0.9
- The card and the automatic section **take their entities from the setup** (light, pump, heater, mister, water/air temperature, humidity). Nothing has to be entered twice; fields in the editor or YAML only override.
- A light whose own entity is unavailable (e.g. WLED while its socket is off) falls back to the socket state for the lamp glow.

## 0.0.8
- **Visual editor** for the card and the automatic section: pick light, pump, heater, mister and sensors from entity drop-downs, no YAML needed. German and English labels.
- README example now clearly marks the entity names as placeholders.

## 0.0.7
- The card can now also be added as an **automatic section** (Home Assistant 2026.11+): it appears under *Community sections* in the section picker of a sections dashboard.

## 0.0.6
- Setup dialog ends with a **summary page**: save, redo a single module, or start over. (Home Assistant dialogs have no back button.)

## 0.0.5
- Setup dialog: new steps for **fan**, **heater** (3 stages: on/off, with power measurement, with temperature sensor and hard cut-off), **mister** (day/night humidity windows, run-time limit, minimum pause) and **sensors** (water temperature, several averaged; air temperature; air humidity).
- Steps run only for the modules that were selected.

## 0.0.4
- Logo and icon (light and dark variants).
- **Pumps**: any number of pumps, each with a name, a type (water pump, air pump, internal filter pump, external filter pump, other), a switch and an optional power sensor.
- **Light**: optional power sensor for the socket on every light type.
- **Warnings**: choose the notify services (phones) and the alarm delay.

## 0.0.3
- Light setup split into two steps: first the light type, then only the fitting fields. A plain on/off light has no sunrise/sunset; lamps Home Assistant can dim get the duration and an optional separate power socket.

## 0.0.2
- Dashboard card `aquaterra-pilot-card`: animated tank scene (lamp, water flow, heater, mister) driven by real entity states. Served and loaded by the integration, no manual resource entry.

## 0.0.1
- HACS skeleton: config flow for the virtual tank (name, type aquarium / paludarium / terrarium, modules), German and English translations, architecture draft.

## Roadmap

Planned features are [issues with the label roadmap](https://github.com/Teschler193/aquaterra-pilot/issues?q=is%3Aissue+is%3Aopen+label%3Aroadmap), marked with the tank type and a priority. Reliability comes first: the integration should run a tank at least as dependably as well-tested hand-made automations before new features follow.
