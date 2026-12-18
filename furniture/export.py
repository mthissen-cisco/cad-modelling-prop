"""Write one solid to an STL file. The destination path is never passed to a shell."""

from __future__ import annotations

import os
import re
from pathlib import Path

import cadquery as cq

from furniture.prompt import PromptError

_STL_NAME = re.compile(r"[A-Za-z0-9._-]+\.stl\Z", re.IGNORECASE)


def validate_output_path(path: Path) -> Path:
    raw = str(path)
    if not raw.strip() or raw != raw.strip() or "\x00" in raw:
        raise PromptError("Der Ausgabepfad ist ungültig.")
    if ".." in Path(raw).parts:
        raise PromptError("Der Ausgabepfad darf kein .. enthalten.")
    if path.suffix.lower() != ".stl":
        raise PromptError("Die Ausgabedatei muss auf .stl enden.")
    if _STL_NAME.fullmatch(path.name) is None or len(path.name) > 120:
        raise PromptError(
            "Der Dateiname darf nur Buchstaben, Ziffern, Punkt, Unterstrich und Bindestrich enthalten."
        )
    resolved = path.expanduser().resolve()
    if resolved.exists() and resolved.is_dir():
        raise PromptError("Der Ausgabepfad ist ein Ordner.")
    return resolved


def write_stl(shape: cq.Shape, destination: Path) -> Path:
    """Export STL in millimeters. The destination is replaced only after a full write."""
    target = validate_output_path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.stem}.{os.getpid()}.stl")
    try:
        cq.exporters.export(
            shape,
            str(temporary),
            exportType="STL",
            tolerance=0.1,
            angularTolerance=0.05,
        )
        os.replace(temporary, target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return target
