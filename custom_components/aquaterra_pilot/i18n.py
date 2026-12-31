"""Languages of the texts that the integration writes itself: messages, summary, logbook (pure Python).

Every text is a tuple in the order of LANGS. A text that has no translation yet falls back to English.
The forms and names of entities are in translations/*.json, the texts of the card in tools/build_card.py.
"""
from __future__ import annotations

from typing import Any

LANGS = ("de", "en", "fr", "nl")
ENGLISH = LANGS.index("en")


def lang_index(lang: str | None) -> int:
    """Position of the language in the text tuples; regions are ignored ("fr-CA" = "fr"), unknown = English."""
    base = (lang or "").lower().replace("_", "-").split("-")[0]
    return LANGS.index(base) if base in LANGS else ENGLISH


def pick(texts: Any, lang: str | int | None) -> str:
    """The text in this language. A plain string is the same in every language."""
    if not isinstance(texts, tuple):
        return str(texts)
    i = lang if isinstance(lang, int) else lang_index(lang)
    return texts[i] if i < len(texts) else texts[ENGLISH]
