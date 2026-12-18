"""Build the solid described by a parsed prompt."""

from __future__ import annotations

import cadquery as cq

from furniture.chair import build_chair
from furniture.prompt import ChairSpec, Spec, TableSpec
from furniture.table import build_table


def build(spec: Spec) -> cq.Solid:
    if isinstance(spec, TableSpec):
        return build_table(spec)
    if isinstance(spec, ChairSpec):
        return build_chair(spec)
    raise ValueError("Unbekanntes Modell.")
