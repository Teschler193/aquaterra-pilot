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
  card = Karte (never "Map"), socket = Steckdose, mister = Nebler, Control = Steuerung.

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
The CHANGELOG entry carries the English text. Tag names use a lower-case `v` followed by the version from `manifest.json`, e.g. `v0.5.3`. A capital `V` still works in the Marketplace, but skips the automatic version check.

# Automatic checks

Every push to `main`, every pull request and every `v*` tag runs these GitHub Actions:

| Workflow | Job | What it checks |
|---|---|---|
| `tests.yml` | pytest | The test suite (`python -m pytest -q`) on Python 3.13 and 3.14. |
| `tests.yml` | Version check | `manifest.json` has an `X.Y.Z` version (`X.Y.ZbN` for a beta), `hacs.json` exists, `CHANGELOG.md` has a section for that version, and a tag equals `v` + that version. |
| `validate.yml` | hassfest | Home Assistant's own validator: manifest (keys sorted: `domain`, `name`, then alphabetical), `services.yaml`, translations, config flow, `brand/` images. |
| `validate.yml` | Marketplace | `hacs/action` (category `integration`): the same checks the Marketplace (formerly HACS) uses. Needs a repository description and topics on GitHub. |

`validate.yml` also runs once a day, so a rule change in Home Assistant or the Marketplace shows up even without new commits.

## Before tagging a release
1. Raise `version` in `manifest.json` (the last number for fixes and small additions; a new minor version only for a planned feature release).
2. Add the `## X.Y.Z` section to `CHANGELOG.md`.
3. Bring the repository page up to date with every release: `README.md` and `README.de.md` describe what the new version does (both files together), `docs/GUIDE.md` and `docs/GUIDE.de.md` explain every new or changed field, menu item and entity (`tests/test_guide.py` fails when a name is missing), and the roadmap issues (label `roadmap`) are checked: close or update what the release changed, add new plans, keep the roadmap list in both READMEs in line with the open issues.
4. Wait until all checks are green on `main`.
5. Create the tag `vX.Y.Z` and a GitHub **release** from it. The Marketplace offers releases, a tag alone is not enough. `hacs.json` must stay in the repository root in every version.
