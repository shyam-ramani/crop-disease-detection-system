"""Fixed texts in the language of the reader. Nothing here is generated."""

import json
import os
from typing import Dict

from app.schemas.advisory import Note

with open(os.path.join(os.path.dirname(__file__), "data", "texts.json"), encoding="utf-8") as _f:
    TEXTS: Dict[str, Dict[str, Dict[str, str]]] = {k: v for k, v in json.load(_f).items() if k != "about"}


def text(group: str, code: str, language: str) -> str:
    return TEXTS[group][code][language]


def note(group: str, code: str, language: str) -> Note:
    return Note(code=code, message=text(group, code, language))
