"""Parametric round table as one solid."""

from __future__ import annotations

import math

import cadquery as cq

from furniture.prompt import PromptError, TableSpec
from furniture.solids import fuse_all


def build_table(spec: TableSpec) -> cq.Solid:
    top_radius = spec.diameter / 2
    leg_radius = spec.leg_diameter / 2
    clearance = max(leg_radius * 0.5, top_radius * 0.03)
    orbit = top_radius - leg_radius - clearance
    if orbit <= leg_radius:
        raise PromptError("Die Beine passen nicht unter die Platte.")

    overlap = spec.top_thickness * 0.2
    parts: list[cq.Shape] = [
        cq.Solid.makeCylinder(
            top_radius,
            spec.top_thickness,
            cq.Vector(0, 0, spec.height - spec.top_thickness),
        )
    ]
    if spec.apron:
        parts.append(_apron(spec, orbit, leg_radius, overlap))

    leg_top = spec.height - spec.top_thickness * 0.15
    shift = math.pi / spec.leg_count
    for index in range(spec.leg_count):
        angle = shift + 2 * math.pi * index / spec.leg_count
        parts.append(
            cq.Solid.makeCylinder(
                leg_radius,
                leg_top,
                cq.Vector(orbit * math.cos(angle), orbit * math.sin(angle), 0),
            )
        )
    return fuse_all(parts)


def _apron(spec: TableSpec, orbit: float, leg_radius: float, overlap: float) -> cq.Solid:
    outer_radius = orbit + leg_radius * 0.8
    inner_radius = orbit - leg_radius * 0.4
    if outer_radius <= inner_radius:
        raise PromptError("Die Zarge passt nicht zu den Beinen.")
    z0 = spec.height - spec.top_thickness - spec.apron_height + overlap
    if z0 <= 0:
        raise PromptError("Die Zarge ist zu hoch für die Tischhöhe.")
    outer = cq.Solid.makeCylinder(outer_radius, spec.apron_height, cq.Vector(0, 0, z0))
    inner = cq.Solid.makeCylinder(
        inner_radius,
        spec.apron_height + overlap * 2,
        cq.Vector(0, 0, z0 - overlap),
    )
    ring = outer.cut(inner)
    solids = list(ring.Solids())
    if len(solids) != 1:
        raise PromptError("Die Zarge lässt sich nicht als Ring bauen.")
    return solids[0]
