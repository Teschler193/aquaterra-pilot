# Aquaterra Pilot

Home Assistant integration (HACS) that bundles the automations for a tank in one place:
light (day, sunrise, sunset), pumps/filter, fan, heater, mister and sensors,
plus tracking of feeding, water changes, additives and water values.

You set up a **virtual tank** (aquarium, paludarium or terrarium), pick the modules you have,
and assign your own entities. Works with any switchable or measuring sockets, no specific brands.

**Status:** early development (v0.0.1), skeleton only.

## Planned heater stages
1. On/off only
2. With power measurement (watchdog)
3. With temperature sensor and hard cut-off

## Installation (HACS, custom repository)
HACS -> three dots -> Custom repositories -> add this repo as type "Integration".

## License
MIT
