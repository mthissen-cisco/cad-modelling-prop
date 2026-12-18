"""Parametric chair: seat, four legs, back posts and a backrest, one solid."""

from __future__ import annotations

import cadquery as cq

from furniture.prompt import ChairSpec, PromptError
from furniture.solids import fuse_all


def build_chair(spec: ChairSpec) -> cq.Solid:
    leg_radius = spec.leg_diameter / 2
    inset_x = spec.seat_width / 2 - leg_radius - spec.seat_width * 0.05
    inset_y = spec.seat_depth / 2 - leg_radius - spec.seat_depth * 0.05
    if inset_x <= leg_radius or inset_y <= leg_radius:
        raise PromptError("Die Beine passen nicht unter den Sitz.")

    parts: list[cq.Shape] = [
        cq.Solid.makeBox(
            spec.seat_width,
            spec.seat_depth,
            spec.seat_thickness,
            cq.Vector(
                -spec.seat_width / 2,
                -spec.seat_depth / 2,
                spec.seat_height - spec.seat_thickness,
            ),
        )
    ]
    front_top = spec.seat_height - spec.seat_thickness * 0.15
    back_top = spec.seat_height + spec.back_height
    for x in (-inset_x, inset_x):
        parts.append(cq.Solid.makeCylinder(leg_radius, front_top, cq.Vector(x, -inset_y, 0)))
    for x in (-inset_x, inset_x):
        parts.append(cq.Solid.makeCylinder(leg_radius, back_top, cq.Vector(x, inset_y, 0)))

    panel_bottom = spec.seat_height + spec.back_height * 0.22
    panel_top = back_top - spec.back_height * 0.03
    if panel_top <= panel_bottom:
        raise PromptError("Die Lehne ist zu niedrig.")
    parts.append(
        cq.Solid.makeBox(
            inset_x * 2,
            spec.leg_diameter,
            panel_top - panel_bottom,
            cq.Vector(-inset_x, inset_y - leg_radius, panel_bottom),
        )
    )
    return fuse_all(parts)
