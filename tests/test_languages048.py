"""All languages are complete: forms, messages, summary and the texts of the card and the page (issue #27)."""
import ast
import json
import re
from pathlib import Path

import pytest

from tests._load import ROOT as COMPONENTS, load

i18n = load("i18n")
const = load("const")
messages = load("messages")
summary = load("summary")
selftest = load("selftest")
tracking = load("tracking")

HERE = COMPONENTS / "aquaterra_pilot"
ROOT = Path(__file__).parents[1]
FIELD = re.compile(r"\{[^{}]*\}")


def flat(data, path=""):
    for key, value in data.items():
        if isinstance(value, dict):
            yield from flat(value, f"{path}{key}.")
        else:
            yield f"{path}{key}", value


def forms(lang):
    return dict(flat(json.loads((HERE / f"translations/{lang}.json").read_text(encoding="utf-8"))))


def test_languages_and_fallback():
    assert {f.stem for f in (HERE / "translations").glob("*.json")} == set(i18n.LANGS) == set(const.FOOD_SUGGESTIONS)
    for lang, want in {"de": 0, "de-CH": 0, "en-GB": 1, "fr": 2, "fr_CA": 2, "nl-BE": 3, "es": 1, "": 1, None: 1}.items():
        assert i18n.lang_index(lang) == want
    assert i18n.pick(("a", "b"), "fr") == "b" and i18n.pick("CO2", "nl") == "CO2"


@pytest.mark.parametrize("lang", i18n.LANGS)
def test_forms_are_complete(lang):
    english, other = forms("en"), forms(lang)
    assert other.keys() == english.keys()
    for key, text in english.items():
        assert other[key].strip(), key
        assert sorted(FIELD.findall(other[key])) == sorted(FIELD.findall(text)), key


def _groups(node):
    """Text tuples of a module: every tuple that consists of plain texts only."""
    for n in ast.walk(node):
        if isinstance(n, ast.Tuple) and len(n.elts) > 1 and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts):
            yield [e.value for e in n.elts]


@pytest.mark.parametrize("module", ["messages", "tracking", "selftest"])
def test_messages_are_complete_and_keep_their_values(module):
    skip = set(tracking.KINDS)
    groups = [g for g in _groups(ast.parse((HERE / f"{module}.py").read_text(encoding="utf-8"))) if not set(g) <= skip]
    assert groups
    for g in groups:
        assert len(g) == len(i18n.LANGS), g
        assert len({tuple(sorted(FIELD.findall(t))) for t in g}) == 1, g


def test_every_text_of_the_summary_has_all_languages():
    tree = ast.parse((HERE / "summary.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "tr"]
    assert len(calls) > 40
    for c in calls:
        assert len(c.args) == len(i18n.LANGS), ast.unparse(c)
        names = [sorted(ast.unparse(v) for v in ast.walk(a) if isinstance(v, ast.FormattedValue)) for a in c.args]
        assert all(n == names[0] for n in names), ast.unparse(c)


def test_messages_in_french_and_dutch():
    p = {"value": 18.4, "limit": 19.0}
    assert messages.notification("raised", "heater_temp_low", p, "Bac", "fr") == (
        "Bac\u00a0: avertissement", "La température de l'eau (18.4 °C) est inférieure à 19.0 °C.")
    assert messages.notification("raised", "heater_temp_low", p, "Bak", "nl-BE") == (
        "Bak: waarschuwing", "Watertemperatuur 18.4 °C is lager dan 19.0 °C.")
    assert messages.water_change_text(30, 120, "nl") == "Waterwissel nodig: 30 % van 120 l = 36 liter verversen."
    assert "36 litres" in messages.water_change_text(30, 120, "fr")
    assert messages.restored("Pomp", 31, "Bak", "nl") == ("Bak: weer aangezet", '"Pomp" was 31 minuten uit en is weer aangezet.')
    assert tracking.kind_label("filter", "fr") == "Filtre nettoyé" and tracking.kind_label("x", "fr") == "x"
    res = {"ok": ["a"], "missing": ["b"], "unavailable": []}
    assert selftest.text(res, "nl") == "Zelftest: 1 van 2 in orde. Niet gevonden: b"


def test_summary_in_french_and_dutch():
    data = {"name": "T", "tank_type": "terrarium", "modules": ["sensors", "heater"],
            "heater": {"stage": "3", "entity": "switch.h", "on_below": 23, "off_above": 24, "hard_off_above": 28, "alarm_below": 20},
            "sensors": {"land_warm_sensor": "sensor.w", "land_warm_alarm_below": 28}}
    fr, nl = summary.build_summary(data, "fr"), summary.build_summary(data, "nl")
    assert "arrêt d'urgence 28 °C" in fr and "côté chaud (avertissement en dessous de 28 °C)" in fr
    assert "harde uitschakeling 28 °C" in nl and "warme kant (waarschuwing onder 28 °C)" in nl


# ------------------------------------------------------------------ JavaScript
def _args(src, start):
    """Number of arguments of the call whose opening bracket is at `start`."""
    depth, quote, n, i, last = 0, "", 1, start, ""
    while True:
        c = src[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = ""
        elif c in "\"'`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if not depth:
                return n - (last == ",")
        elif c == "," and depth == 1:
            n += 1
        if not c.isspace():
            last = c
        i += 1


def test_every_text_of_the_card_has_all_languages():
    src = (ROOT / "tools/build_card.py").read_text(encoding="utf-8")
    assert re.search(r"const LANGS = (\[.*?\]);", src).group(1) == json.dumps(list(i18n.LANGS))
    calls = [m for m in re.finditer(r"\bsay\((?!\.\.\.)", src)]
    assert len(calls) > 40
    for m in calls:
        assert _args(src, m.end() - 1) == len(i18n.LANGS), src[m.start():m.start() + 80]


@pytest.mark.parametrize(("file", "table"), [
    ("tools/build_card.py", "LABELS"),
    ("custom_components/aquaterra_pilot/frontend/aquaterra-pilot-dashboard.js", "DASH_TEXT"),
    ("custom_components/aquaterra_pilot/frontend/aquaterra-pilot-panel.js", "PANEL_TEXT"),
])
def test_tables_of_the_card_and_the_page_are_complete(file, table):
    src = (ROOT / file).read_text(encoding="utf-8")
    body = src[src.index(f"const {table} = {{"):]
    rows = dict(re.findall(r"^  (\w\w): \{ (.*) \},$", body[:body.index("\n};")], re.M))
    assert set(rows) == set(i18n.LANGS)
    keys = {lang: re.findall(r'(\w+): "(?:[^"\\]|\\.)*"', row) for lang, row in rows.items()}
    assert all(k == keys["en"] for k in keys.values())
