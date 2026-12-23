"""The user guide names every field, menu item and entity exactly as Home Assistant shows it, in both languages."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
GUIDES = {"en": "GUIDE.md", "de": "GUIDE.de.md"}
WEEKDAYS = {"tue", "wed", "thu", "fri", "sat"}  # the guide says "Monday to Sunday"
# single water values beyond the usual five are summed up as "..."
OTHER_VALUES = {"wv_nh4", "wv_po4", "wv_fe", "wv_co2", "wv_conductivity"}


def _load(lang):
    text = (ROOT / "docs" / GUIDES[lang]).read_text(encoding="utf-8")
    names = json.loads((ROOT / f"custom_components/aquaterra_pilot/translations/{lang}.json").read_text(encoding="utf-8"))
    return text, names


@pytest.mark.parametrize("lang", GUIDES)
def test_guide_names_every_field_and_menu_item(lang):
    text, names = _load(lang)
    missing = []
    for step_id, step in names["config"]["step"].items():
        if step_id == "schedule":
            continue  # the same times again, described in one sentence
        for key, label in {**step.get("data", {}), **step.get("menu_options", {})}.items():
            if key in WEEKDAYS or step_id == "confirm_redo":
                continue
            if f"**{label}**" not in text:
                missing.append(f"{step_id}.{key}: {label}")
    assert not missing


@pytest.mark.parametrize("lang", GUIDES)
def test_guide_names_every_entity(lang):
    text, names = _load(lang)
    missing = [e["name"] for platform in names["entity"].values() for key, e in platform.items()
               if key not in OTHER_VALUES and f"**{e['name']}**" not in text]
    assert not missing


@pytest.mark.parametrize("lang", GUIDES)
def test_guide_links_and_pictures_exist(lang):
    text, _ = _load(lang)

    def anchors(md):
        heads = re.findall(r"^#+ (.+)$", md, re.M)
        return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in heads}

    for target in re.findall(r"\]\(([^)]+)\)", text):
        if target.startswith("http"):
            continue
        path, _, anchor = target.partition("#")
        file = (ROOT / "docs" / path).resolve() if path else ROOT / "docs" / GUIDES[lang]
        assert file.exists(), target
        if anchor:
            assert anchor in anchors(file.read_text(encoding="utf-8")), target
