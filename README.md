# Aquaterra Pilot

Home Assistant integration (HACS) that bundles the automations for a tank in one place:
light (day, sunrise, sunset), pumps/filter, fan, heater, mister and sensors,
plus tracking of feeding, water changes, additives and water values.

You set up a **virtual tank** (aquarium, paludarium or terrarium), pick the modules you have,
and assign your own entities. Works with any switchable or measuring sockets, no specific brands.

**Status:** early development (v0.0.10). The setup dialog and the dashboard card exist; the control logic (light, heater, pumps, mister) is being built next.
See [CHANGELOG.md](CHANGELOG.md) for what each version added and what is planned.

## Dashboard card
The integration ships the card `aquaterra-pilot-card` and loads it automatically (no resource entry needed).
Add it to a dashboard via *Add card -> Aquaterra Pilot*. **No entity input needed:** the card takes light, pump, heater, mister and sensors from the setup of your tank automatically. Anything you fill in by hand overrides the setup. With several tanks add `tank: <name>` (default is the first one). A **visual editor** lets you pick the entities from drop-down lists, no YAML needed. If you prefer YAML:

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
```

On Home Assistant 2026.11 or newer the card is also offered as an automatic section: *Add section → Automatic section → Community sections → Aquaterra Pilot*. Entities are then picked in the section's visual editor (or YAML, same keys as the card).

The scene is generated from `docs/preview/paludarium.html` with `python3 tools/build_card.py`.

## Planned heater stages
1. On/off only
2. With power measurement (watchdog)
3. With temperature sensor and hard cut-off

## Installation (HACS, custom repository)
HACS -> three dots -> Custom repositories -> add this repo as type "Integration".

## License
MIT
