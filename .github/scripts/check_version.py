"""Check that the release metadata is consistent.

- manifest.json has a version in the form X.Y.Z, or X.Y.ZbN / X.Y.ZrcN for a beta (a pre-release on GitHub)
- hacs.json exists in the repository root (the Marketplace refuses versions without it)
- the CHANGELOG has a section for that version
- on a tag build (refs/tags/vX.Y.Z) the tag matches the manifest version
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []

manifest = json.loads((ROOT / "custom_components/aquaterra_pilot/manifest.json").read_text())
version = manifest.get("version", "")
if not re.fullmatch(r"\d+\.\d+\.\d+((b|rc)\d+)?", version):
    errors.append(f"manifest.json version {version!r} is not X.Y.Z (or X.Y.ZbN for a beta)")

hacs = ROOT / "hacs.json"
if not hacs.is_file():
    errors.append("hacs.json is missing in the repository root")
else:
    json.loads(hacs.read_text())

changelog = (ROOT / "CHANGELOG.md").read_text()
if not re.search(rf"^## {re.escape(version)}\b", changelog, re.M):
    errors.append(f"CHANGELOG.md has no section '## {version}'")

ref = sys.argv[1] if len(sys.argv) > 1 else ""
if ref.startswith("refs/tags/"):
    tag = ref.removeprefix("refs/tags/")
    if tag != f"v{version}":
        errors.append(f"tag {tag!r} does not match manifest version (expected 'v{version}')")

for e in errors:
    print(f"::error::{e}")
print(f"version {version}: {'FAILED' if errors else 'ok'}")
sys.exit(1 if errors else 0)
