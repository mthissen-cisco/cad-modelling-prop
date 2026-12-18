"""Turn a short furniture prompt into a typed spec.

The prompt is data, never code: nothing is evaluated and nothing is passed to a shell.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

MAX_PROMPT_LENGTH = 400
_ALLOWED = re.compile(r"[\w\s.,:;/+-]+", re.UNICODE)

_TABLE = re.compile(r"\b(?:rundtisch|esstisch|tisch|table)\b", re.IGNORECASE)
_CHAIR = re.compile(r"\b(?:stuhl|chair)\b", re.IGNORECASE)
_SQUARE = re.compile(
    r"\b(?:eckig|eckige[rsnm]?|rechteckig\w*|quadratisch\w*|square|rectangular)\b",
    re.IGNORECASE,
)
_SCALE = re.compile(
    r"\b(?:maßstab|massstab|scale)\s+1\s*[:/]\s*(\d+)\b",
    re.IGNORECASE,
)
_SCALE_WORD = re.compile(r"\b(?:maßstab|massstab|scale)\b", re.IGNORECASE)
_RATIO = re.compile(r"\d+\s*[:/]\s*\d+")
_LEG_COUNT = re.compile(
    r"\b(\d+)\s*(?:beine|beinen|legs)\b|\b(?:beine|beinen|legs)\s*[:=]?\s*(\d+)\b",
    re.IGNORECASE,
)
_NO_APRON = re.compile(r"\b(?:ohne\s+zarge|no\s+apron)\b", re.IGNORECASE)
_LEFTOVER_MEASURE = re.compile(r"\d+(?:[.,]\d+)?\s*(?:mm|cm|m)\b", re.IGNORECASE)

# Longer labels first so "Sitzhöhe" is not read as "Höhe".
_MEASURES: tuple[tuple[str, str, str], ...] = (
    ("leg_diameter", "Beindurchmesser", r"beindurchmesser|leg\s+diameter"),
    (
        "top_thickness",
        "Plattenstärke",
        r"plattenstärke|plattenstarke|plattendicke|top\s+thickness",
    ),
    ("seat_height", "Sitzhöhe", r"sitzhöhe|sitzhoehe|seat\s+height"),
    (
        "back_height",
        "Lehnenhöhe",
        r"lehnenhöhe|lehnenhoehe|backrest|back\s+height|lehne",
    ),
    ("apron_height", "Zarge", r"zarge|apron"),
    ("diameter", "Durchmesser", r"durchmesser|diameter"),
    ("seat_width", "Breite", r"sitzbreite|seat\s+width|breite|width"),
    ("seat_depth", "Tiefe", r"sitztiefe|seat\s+depth|tiefe|depth"),
    ("height", "Höhe", r"höhe|hoehe|height"),
)

_BARE_LABELS: tuple[tuple[str, str], ...] = tuple(
    (name, label) for _field, name, label in _MEASURES
)


class PromptError(ValueError):
    """The prompt is not a supported furniture description."""


@dataclass(frozen=True)
class TableSpec:
    kind: Literal["table"]
    diameter: float
    height: float
    top_thickness: float
    leg_count: int
    leg_diameter: float
    apron: bool
    apron_height: float
    scale: float


@dataclass(frozen=True)
class ChairSpec:
    kind: Literal["chair"]
    seat_width: float
    seat_depth: float
    seat_height: float
    back_height: float
    seat_thickness: float
    leg_diameter: float
    scale: float


Spec = TableSpec | ChairSpec


def parse_prompt(prompt: str) -> Spec:
    """Parse one furniture prompt. Lengths on the spec are already scaled millimeters."""
    text = _normalize(prompt)
    text, scale = _extract_scale(text)
    text, no_apron = _extract_flag(text, _NO_APRON)
    values: dict[str, float] = {}
    for field, name, label in _MEASURES:
        text, amount = _extract_length(text, label, name)
        if amount is not None:
            values[field] = amount
    text, leg_count = _extract_leg_count(text)
    _reject_leftovers(text)

    is_table = _TABLE.search(text) is not None
    is_chair = _CHAIR.search(text) is not None
    if is_table and is_chair:
        raise PromptError("Unklar, ob ein Tisch oder ein Stuhl gemeint ist.")
    if is_table and _SQUARE.search(text):
        raise PromptError("Es gibt nur runde Tische.")
    if is_table:
        return _table_spec(values, leg_count, no_apron, scale)
    if is_chair:
        return _chair_spec(values, no_apron, scale)
    raise PromptError("Unbekanntes Möbel. Möglich sind ein runder Tisch oder ein Stuhl.")


def _normalize(prompt: str) -> str:
    if not isinstance(prompt, str):
        raise PromptError("Der Prompt muss ein Text sein.")
    text = unicodedata.normalize("NFKC", prompt).strip().lower()
    if not text:
        raise PromptError("Der Prompt ist leer.")
    if len(text) > MAX_PROMPT_LENGTH:
        raise PromptError("Der Prompt ist zu lang.")
    if _ALLOWED.fullmatch(text) is None:
        raise PromptError("Der Prompt enthält unerlaubte Zeichen.")
    return text


def _extract_scale(text: str) -> tuple[str, float]:
    found = list(_SCALE.finditer(text))
    if len(found) > 1:
        raise PromptError("Der Maßstab darf nur einmal stehen.")
    if not found:
        if _SCALE_WORD.search(text):
            raise PromptError("Der Maßstab muss wie „Maßstab 1:10“ geschrieben sein.")
        return text, 1.0
    denominator = int(found[0].group(1))
    if denominator < 1 or denominator > 20:
        raise PromptError("Der Maßstab muss zwischen 1:1 und 1:20 liegen.")
    match = found[0]
    return text[: match.start()] + " " + text[match.end() :], 1.0 / denominator


def _extract_flag(text: str, pattern: re.Pattern[str]) -> tuple[str, bool]:
    found = list(pattern.finditer(text))
    if len(found) > 1:
        raise PromptError("„ohne Zarge“ darf nur einmal stehen.")
    if not found:
        return text, False
    match = found[0]
    return text[: match.start()] + " " + text[match.end() :], True


def _extract_length(text: str, label: str, name: str) -> tuple[str, float | None]:
    full = re.compile(
        rf"\b(?:{label})\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*(mm|cm|m)\b",
        re.IGNORECASE,
    )
    found = list(full.finditer(text))
    if len(found) > 1:
        raise PromptError(f"„{name}“ darf nur einmal stehen.")
    if found:
        match = found[0]
        millimeters = _to_mm(_number(match.group(1), name), match.group(2))
        return text[: match.start()] + " " + text[match.end() :], millimeters
    missing = re.compile(
        rf"\b(?:{label})\s*[:=]?\s*(\d+(?:[.,]\d+)?)(?!\s*(?:mm|cm|m)\b)",
        re.IGNORECASE,
    )
    if missing.search(text):
        raise PromptError(f"Bei „{name}“ fehlt die Einheit (mm, cm oder m).")
    return text, None


def _extract_leg_count(text: str) -> tuple[str, int | None]:
    found = list(_LEG_COUNT.finditer(text))
    if len(found) > 1:
        raise PromptError("Die Beinanzahl darf nur einmal stehen.")
    if not found:
        return text, None
    match = found[0]
    raw = match.group(1) or match.group(2)
    count = int(raw)
    if count < 3 or count > 8:
        raise PromptError("Die Beinanzahl muss zwischen 3 und 8 liegen.")
    return text[: match.start()] + " " + text[match.end() :], count


def _reject_leftovers(text: str) -> None:
    if _RATIO.search(text):
        raise PromptError("Der Maßstab muss wie „Maßstab 1:10“ geschrieben sein.")
    if _LEFTOVER_MEASURE.search(text):
        raise PromptError("Ein Maß ist keinem Bauteil zugeordnet.")
    for name, label in _BARE_LABELS:
        if re.search(rf"\b(?:{label})\b", text, re.IGNORECASE):
            raise PromptError(f"Bei „{name}“ fehlt eine Zahl mit Einheit (mm, cm oder m).")


def _table_spec(
    values: dict[str, float],
    leg_count: int | None,
    no_apron: bool,
    scale: float,
) -> TableSpec:
    _reject_foreign(
        values,
        {"diameter", "height", "top_thickness", "leg_diameter", "apron_height"},
        "Tisch",
    )
    if no_apron and "apron_height" in values:
        raise PromptError("Zargenhöhe und „ohne Zarge“ zusammen sind unklar.")
    diameter = _ranged("Durchmesser", values.get("diameter", 1200), 400, 2400)
    height = _ranged("Höhe", values.get("height", 750), 500, 1100)
    top_thickness = _ranged("Plattenstärke", values.get("top_thickness", 30), 12, 50)
    leg_diameter = _ranged("Beindurchmesser", values.get("leg_diameter", 40), 20, 80)
    apron_height = _ranged("Zarge", values.get("apron_height", 80), 40, 160)
    if top_thickness >= height * 0.4:
        raise PromptError("Die Platte ist zu dick für die Tischhöhe.")
    if not no_apron and apron_height + top_thickness >= height * 0.85:
        raise PromptError("Die Zarge ist zu hoch für die Tischhöhe.")
    return TableSpec(
        kind="table",
        diameter=diameter * scale,
        height=height * scale,
        top_thickness=top_thickness * scale,
        leg_count=4 if leg_count is None else leg_count,
        leg_diameter=leg_diameter * scale,
        apron=not no_apron,
        apron_height=apron_height * scale,
        scale=scale,
    )


def _chair_spec(values: dict[str, float], no_apron: bool, scale: float) -> ChairSpec:
    _reject_foreign(
        values,
        {"seat_width", "seat_depth", "seat_height", "back_height", "leg_diameter", "height"},
        "Stuhl",
    )
    if no_apron or "apron_height" in values:
        raise PromptError("Eine Zarge gehört zu einem Tisch, nicht zu einem Stuhl.")
    if "seat_height" in values and "height" in values:
        raise PromptError("Sitzhöhe und Höhe zusammen sind unklar. Nenne nur die Sitzhöhe.")
    seat_height = _ranged(
        "Sitzhöhe",
        values.get("seat_height", values.get("height", 450)),
        350,
        550,
    )
    seat_width = _ranged("Breite", values.get("seat_width", 460), 350, 600)
    seat_depth = _ranged("Tiefe", values.get("seat_depth", 430), 350, 550)
    back_height = _ranged("Lehnenhöhe", values.get("back_height", 400), 200, 550)
    leg_diameter = _ranged("Beindurchmesser", values.get("leg_diameter", 30), 20, 50)
    return ChairSpec(
        kind="chair",
        seat_width=seat_width * scale,
        seat_depth=seat_depth * scale,
        seat_height=seat_height * scale,
        back_height=back_height * scale,
        seat_thickness=25 * scale,
        leg_diameter=leg_diameter * scale,
        scale=scale,
    )


def _reject_foreign(values: dict[str, float], allowed: set[str], kind: str) -> None:
    names = {
        "diameter": "Durchmesser",
        "height": "Höhe",
        "top_thickness": "Plattenstärke",
        "leg_diameter": "Beindurchmesser",
        "apron_height": "Zarge",
        "seat_width": "Breite",
        "seat_depth": "Tiefe",
        "seat_height": "Sitzhöhe",
        "back_height": "Lehnenhöhe",
    }
    for field in values:
        if field not in allowed:
            raise PromptError(f"„{names[field]}“ gehört nicht zu einem {kind}.")


def _ranged(name: str, value: float, low: float, high: float) -> float:
    if value < low or value > high:
        raise PromptError(f"„{name}“ muss zwischen {low:.0f} mm und {high:.0f} mm liegen.")
    return value


def _number(raw: str, name: str) -> float:
    if raw.count(",") + raw.count(".") > 1:
        raise PromptError(f"Die Zahl bei „{name}“ ist nicht lesbar.")
    try:
        value = float(raw.replace(",", "."))
    except ValueError:
        raise PromptError(f"Die Zahl bei „{name}“ ist nicht lesbar.") from None
    if value <= 0:
        raise PromptError(f"Die Zahl bei „{name}“ ist nicht lesbar.")
    return value


def _to_mm(value: float, unit: str) -> float:
    if unit == "mm":
        return value
    if unit == "cm":
        return value * 10.0
    if unit == "m":
        return value * 1000.0
    raise PromptError("Die Einheit muss mm, cm oder m sein.")
