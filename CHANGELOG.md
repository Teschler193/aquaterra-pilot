# Changelog

All notable changes per version. Newest first. Planned work is in the [roadmap](#roadmap) below.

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

Nothing below is built yet unless it appears in a version above.

**Next**
- Light control: schedule, on/off, sunrise/sunset ramp (dimming, colour, segmented lights), socket lead/lag, controller self-heal.
- Heater control for all three stages, with alarms and hard cut-off.
- Pump watchdog (restart, power watchdog) and mister control with protection.
- Entities for status, alarms and measured values; warnings by phone notification.

**Then**
- Options dialog (change settings without removing the integration).
- Own dashboard page (sidebar panel) next to the card; card finds the entities by itself.
- Scenes for aquarium and terrarium; paludarium scene exists.
- Tracking: feeding plan, water changes, additives, water values (drop test or strip test with internal conversion).
- Fan control, sensor watchdog, temperature comparison.

**Later**
- Release tags for HACS update notices, HACS default list, more languages.
