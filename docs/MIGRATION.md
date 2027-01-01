# Replacing existing automations

Many tanks are already run by Home Assistant automations, blueprints or scripts. This guide shows how to move that
work to Aquaterra Pilot step by step, without two controls switching the same device.

**Rule number one:** never let your old automations and Aquaterra Pilot control the same socket or lamp at the same time.

## 1. Write down your current values
Look through your old automations and note the values they use. The table shows where each one goes in Aquaterra Pilot.

| What your automation does | Aquaterra Pilot field | Default |
|---|---|---|
| Switch the heater on below a water temperature | Heater: on below | 23.5 °C |
| Switch the heater off above a water temperature | Heater: off from | 24.0 °C |
| Hard heater cut-off at a high temperature | Heater: hard cut-off above | 26 °C |
| Warning when the water is too cold | Heater: alarm below | 19 °C |
| Warning when the water is too warm | comes with the hard cut-off; an earlier warning under Sensors: water temperature above | same value as the cut-off / 0 = off |
| Mean of several water temperature sensors (often a helper) | Sensors: water temperature sensors | pick all real sensors; the mean is built by the integration, the helper is not needed |
| Mister during the day: on below / off above humidity | Mister: day on below / off above | 60 % / 75 % |
| Mister at night: on below / off above humidity | Mister: night on below / off above | 75 % / 85 % |
| Mist or run the fan at fixed times | Mister / Fan: also spray / run at these times | empty = off |
| Fan by humidity or temperature | Fan: on above / off below | 80 / 70, in the unit of the sensor |
| Fan for a fixed time, then a pause | Fan: fixed length of each run / minimum pause after a run | 0 = off / 10 minutes |
| Fan off while the mister runs | built in, nothing to set | always |
| Fan pause so the fresh mist stays | Fan: sensor rule waits after the mister | 0 = off |
| Pump with a power-measuring socket | Pump: switch and power sensor | restarted once, then a warning |
| Message when a sensor is gone | Warnings: alarm after | 15 minutes |
| Message when the humidity does not change for hours | Warnings: warn if the air humidity does not change for | 4 hours |
| Message when two water sensors disagree | built in (2 °C or more) | same delay as above |
| Phones that get the messages | Warnings: notify services | pick every phone |
| Light on / off times (often `input_datetime` helpers) | Light: light on / light off, later the entities **Light on** / **Light off** | enter the same times; the helpers are not needed |
| Day brightness (often an `input_number` helper) | Light: brightness during the day, later the entity **Day brightness** | the same value |
| Own day colour (RGB/RGBW values in the automation) | Light: day colour = own colour, colour and white channel | e.g. RGB 128/0/128 and 70 % white |
| Moonlight at night | Light: moonlight, by own times or the real moon | empty = off |
| Light off when the air gets too warm | Light: overheat protection | 0 = off |
| Warning when the air is too cold / too warm | Sensors: air temperature warning below / above | 16 °C / 30 °C |
| Warning when the humidity stays too low | Sensors: air humidity warning below | 0 = off |
| Warning when the warm side on land is too cold or the cool side too warm | Sensors: warm side below / cool side above | 0 = off |
| Pause everything for cleaning (often a helper or script) | built in: **Maintenance** on the card or `aquaterra_pilot.maintenance` | 60 minutes |
| Message when a pump or socket is unavailable | built in | after the alarm delay |
| Socket on before / off after the light | not needed: the socket always stays on, the lamp itself goes dark | - |
| LED controller not reachable: socket off and on again | not done, because the lamp could start at full brightness at night; you get a warning | after the alarm delay |

## 2. What Aquaterra Pilot does not do (yet)
Keep the old automation for these, or accept the gap:
- Watching other automations (for example a separate sunrise/sunset automation for an LED strip).
- Polling devices on a schedule (for example asking a power strip for new values every minute). Such automations can stay as they are.

## 3. Safe order
1. Set up the tank in Aquaterra Pilot. **Control** is off, so nothing is switched yet. Your old automations keep running.
2. Watch for a few days. The **Logbook** dialog on the card lists what Aquaterra Pilot would have switched, each change once. Compare it with what your old automations do. Warnings already go out while Control is off; leave the phones out under Warnings if you do not want them twice.
3. Run `aquaterra_pilot.self_test` and fix every entity it reports as missing or unavailable.
4. Switch your old automations off.
5. Turn **Control** on.
6. Watch the logbook and the warnings for the first days.

To go back, turn **Control** off and your old automations on again.
