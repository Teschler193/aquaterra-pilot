# Writing release notes

Release notes (the `CHANGELOG.md` section and the text of the GitHub release) are read by everyone who installs
Aquaterra Pilot. Write them for those people, not for the maintainer.

## Rules
- **Address the reader as a user of the integration.** Say what changed for them and what they can do now.
  Never write to one person ("I checked your automation ...", "your values"), and never in the first person of the developer or an AI assistant.
- **No personal data.** No real entity ids, device names, phone or notify service names, people's names, addresses or
  descriptions of one particular home. Use placeholders such as `switch.my_pump` or `notify.mobile_app_my_phone`.
- **Only what a user notices.** New features, changed behaviour, changed defaults, fixes, things to do after updating.
  Leave out internal work (test counts, refactoring, how a doc was fixed) unless it changes something for users.
- **Say what users must do**, if anything: settings to check, entities that were renamed, steps after the update.
  Put this first under a heading **Before you update** or **After updating**.
- **Plain, short sentences.** Name services and entities in `code`. Name units (°C, %, minutes).
- **Two languages, same content.** English first, then German (`## Deutsch`). Translate terms consistently:
  card = Karte (never "Map"), socket = Steckdose, mister = Nebler, test mode = Testmodus, Control = Steuerung.

## Layout of a GitHub release
```
## What's new
- **Feature.** What it does for the user.

## Changed
- ...

## Fixed
- ...

## After updating
- ... (only if needed)

## Deutsch
(same sections in German)
```
The CHANGELOG entry carries the English text. Tag names use a lower-case `v` followed by the version from `manifest.json`, e.g. `v0.4.0`.
