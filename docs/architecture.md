# Aquaterra Pilot - architecture draft (v0)

> Original design notes from the start of the project. For what the integration does today, see the [README](../README.md) and the [CHANGELOG](../CHANGELOG.md).

Derived from a read-only inventory of an existing paludarium setup (one master blueprint,
a sunrise/sunset light automation with helper scripts, a temperature comparison automation,
a polling automation and a water-value input form). Nothing here is brand specific:
every function is bound to user-selected entities.

## Concept
One config entry = one **virtual tank** (type: aquarium, paludarium, terrarium).
Modules are enabled per tank; each module asks only for the entities it needs and
unlocks optional features depending on what is available (e.g. power sensor -> watchdog).

## Modules and stages

| Module | Required | Optional (unlocks) |
|---|---|---|
| Light | switch or light entity, on/off time | brightness, sunrise/sunset ramp (duration), colour mix (fixed values, plants), socket (always stays on), controller reachability warning, overheat cut-off (air temp) |
| Pumps / filter | switch(es) | power sensor -> watchdog (alarm below X W), auto restart after N min |
| Fan | switch | air temp / humidity as trigger |
| Mister | switch + humidity sensor | day/night hysteresis, max runtime + minimum pause |
| Heater | switch | see heater stages |
| Sensors | any temp / humidity sensors | mean + difference of two water sensors, failure alarm, min/max alarms with delay, warm/cool side on land (warnings only) |
| Feeding | - | plan (interval, portions), reminder, log |
| Water changes | - | interval, amount, reminder, log |
| Additives | - | product list, dose, log |
| Water values | - | test type (drops or strips) with internal conversion to mg/l, dH, pH ... |

### Light stages
The light is the most device-dependent module, so it works in stages. The user picks the stage per tank.
1. **Switch only** (smart socket or any on/off lamp): on/off by schedule (on time, off time). Nothing else is offered.
2. **Dimmable light** (brightness only): schedule plus brightness and a sunrise/sunset ramp by dimming.
3. **Colour / white light** (e.g. RGB, RGBW, tunable white): schedule, ramp, fixed colour mix for the day (e.g. plant light), colour ramp at sunrise/sunset.
4. **Segmented light** (e.g. WLED with several segments): additionally the sunrise/sunset wave over the segments.

Optional: a socket in front of the lamp, never switched off since 0.4.5 (many lamps start at full brightness when they get power; dark and moonlight are made with the lamp), a warning when the lamp does not answer, overheat cut-off (needs an air temperature sensor).
Only stage 1 is required to work; the richer stages are never the default.

### Heater stages
1. **On/off only** - hysteresis only if a temperature sensor exists; otherwise a plain switch.
2. **With power measurement** - detects "heater switched on but draws no power" (defect, tripped thermostat).
3. **With temperature sensor + hard cut-off** - hysteresis on the water temperature, hard OFF above a limit,
   alarm below/above limits. One failed sensor is left out; only when no sensor delivers a usable value -> heater off + alarm. Sensors that contradict each other (2 °C or more): `water_sensors.py`. The heater's own mechanical thermostat stays the last line of defence.

## Inventory findings (to take over)
- Mister: day/night humidity windows, max runtime and minimum pause. It has priority: while it runs, the fan is off.
- Pump watchdog: restart after 5 min, power below 0.5 W for 2 min raises an alarm.
- Heater: on below / off above (hysteresis), hard OFF above max, alarms.
- Light socket: schedule with 1 min lead/lag, restart in window after 2 min, controller unreachable 5 min -> power cycle, 2nd alert after 15 min. (Taken over at first, dropped in 0.4.5: the socket always stays on.)
- Sunrise/sunset: 60 min wave over 8 segments (red -> orange -> white), fixed plant mix of white/red/blue. Segments are an LED-controller specific detail -> optional "segmented light" feature.
- Sensor watchdog (timeout 10 min), alarms with 15 min delay, notifications to several notify services.
- Polling of a power strip every minute via MQTT: Zigbee2MQTT specific -> optional "refresh action" per socket group.
- Water values: nine numeric helpers + a script writing the value and a tablet notification.
- Feeding plan, water changes, additives: not present yet -> new in the integration.

## Rights of users
Home Assistant checks rights only for entities. Every own action takes its tanks from `_tanks()` in `__init__.py`, every websocket
command asks `may_read` or `may_control` (`permissions.py`). The measure is the tank's Control switch. Input for the logbook goes
through `clean_input()` in `tracking.py`. Text reaches the browser only as `textContent`, or escaped in the fallback panel.

## Languages
German, English, French, Dutch; everything else falls back to English. A new or changed text needs all of them, `tests/test_languages048.py` checks that:
- forms and entity names: `translations/*.json` (`strings.json` = `en.json`),
- messages, summary, logbook: text tuples in the order of `LANGS` in `i18n.py`,
- card: `say(...)` and the tables in `tools/build_card.py`; page: the tables in `frontend/aquaterra-pilot-dashboard.js` and `-panel.js`.

## Requirements added later
- **Logo/icon** in `custom_components/aquaterra_pilot/brand/` (icon, logo, dark variants).
- **Dashboard in two forms:** (a) the card `aquaterra-pilot-card` for existing dashboards, (b) an own sidebar page, a normal storage dashboard registered by the integration (`dashboard.py`). A dashboard strategy (`frontend/aquaterra-pilot-dashboard.js`) builds one view per tank until the user takes control. If registering it fails, the fixed panel `aquaterra-pilot-panel.js` is shown instead. Both show the same scene.
- **Light:** the socket is optional on every light type; with a power sensor the socket gets measurement (and, later, a watchdog). The light entity and the socket are two separate things.
- **Pumps:** any number of pumps, each with a name, a type (water pump, air pump, internal filter pump, external filter pump, other), a switch and an optional power sensor.
- **Warnings and phone notifications:** notify services chosen at setup, alarms with a delay, later per-alarm switches.

## Open items
- Dashboard: one generated view per tank (cards depend on enabled modules).
- Data model: config entry + options flow per module, entities (sensor/binary_sensor/number/time/switch), services for logging events.
- Migration: run next to existing automations for several days before switching them off.
- Each part of the check (`TankController.tick`) runs in `_part()`: an error stays in that part. A new part needs a name in `_PARTS` (`messages.py`) and, if it can do harm unwatched, an entry in `_part_fail_safe()`.
- Docs, tests and release notes never contain personal entity ids, names or addresses (see `docs/RELEASING.md`).
