# Replacing the old Paludarium automations

Checked on 2026-12-14 against "Paludarium - Komplettsteuerung" (blueprint values) and "Paludarium - Temperatur-Vergleich".
Do this only when you want Aquaterra Pilot to take over: switch the old automations off first, then turn test mode off
and the control switch on. Never run both on the same sockets.

| What | Old automation | Aquaterra Pilot field | Note |
|---|---|---|---|
| Heater on below | 23.5 C | Heater: on below | default is now 23.5 |
| Heater off above | 24.0 C | Heater: off above | default is now 24.0 |
| Heater hard cut-off | 26 C | Hard cut-off above | default 26 |
| Alarm low | below 19 C | Alarm below | enter 19 |
| Alarm high | above 26 C | same value as hard cut-off | alarm comes with the cut-off |
| Water temperature | mean of two sensors (helper `sensor.paludarium_wassertemperatur_mittel`) | Sensors: water temperature sensors | enter both real sensors (`..._pumpe_temperature`, `..._heizung_temperature`); the mean is built by the integration, the helper is not needed |
| Mister, day on / off | below 60 % / above 75 % | Mister: day on below / off above | defaults are now 60 / 75 |
| Mister, night on / off | below 75 % / above 85 % | Mister: night on below / off above | defaults are now 75 / 85 |
| Pump | switch.paludarium_2, power sensor `sensor.paludarium_power_2` | Pump + power sensor | restart once, then alarm |
| Sensor failure | message after 30 min | Warnings: alarm after | set 30 minutes |
| Sensor difference | above 2 C for 30 min | built in (2 C) | same delay as above |
| Phones | notify.mobile_app_teschlers_iphone, notify.mobile_app_channis_samsung | Warnings: notify services | pick both |

Not (yet) done by Aquaterra Pilot, so keep the old automation for it or accept the gap:
- Watching the sunrise/sunset LED-strip automation ("watched_automations").
- Light schedule from the helpers `input_datetime.paludarium_licht_an/aus`: enter the same times in the light setup.
- Self-healing of the light socket is part of the light control (socket lead and lag), but compare it in test mode first.
- The separate automation "Messwerte abfragen" (polling) stays as it is.

Safe order: run test mode with fast forward and compare behaviour, run `aquaterra_pilot.self_test`, switch the old automations off,
turn test mode off, turn control on, watch the logbook. Socket 4 (light) stays off until you say otherwise.
