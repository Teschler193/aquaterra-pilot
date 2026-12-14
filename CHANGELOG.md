# Changelog

All notable changes per version. Newest first. Planned work is in the [roadmap](#roadmap) below.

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
- Tracking logic behind the new setup steps: reminders, logbook, drop/strip test conversion, nicer entry of GH/KH.
- Fan control, sensor watchdog, temperature comparison.

**Later**
- Release tags for HACS update notices, HACS default list, more languages.
