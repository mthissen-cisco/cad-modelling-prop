"""Shared solid helpers. Geometry stays in millimeters."""

from __future__ import annotations

import cadquery as cq

from furniture.prompt import PromptError


def fuse_all(parts: list[cq.Shape]) -> cq.Solid:
    """Fuse overlapping parts into the one solid a printable STL needs."""
    if not parts:
        raise PromptError("Das Modell enthält keine Teile.")
    acc: cq.Shape = parts[0]
    for part in parts[1:]:
        acc = acc.fuse(part)
    solids = list(acc.Solids())
    if len(solids) != 1:
        raise PromptError("Die Teile ergeben keinen zusammenhängenden Körper.")
    cleaned = solids[0].clean()
    cleaned_solids = list(cleaned.Solids())
    if len(cleaned_solids) == 1:
        return cleaned_solids[0]
    return solids[0]
