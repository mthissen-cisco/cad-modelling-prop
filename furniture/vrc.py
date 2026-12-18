"""Collabexperience custom-item file for the example chair.

A .vrcCustomItems.json entry is a floor-plan shape: one closed SVG path in
meters, centered on 0,0. The Video Room Calculator extrudes that path; it does
not import a triangle mesh.
"""

from __future__ import annotations

import base64
import json
import struct
import uuid
import zlib

# Stable id so re-importing this file updates the same library entry.
CHAIR_ITEM_ID = str(uuid.uuid5(uuid.NAMESPACE_URL, "furniture:chair:v1"))

# Footprint of the example chair, in meters. Outer bounds match the STL.
_HALF_WIDTH = 0.230
_HALF_DEPTH = 0.215
_SEAT_HALF_WIDTH = 0.200
_BACK_FRONT = 0.175


def chair_plan_path() -> str:
    """Top view: narrower seat, full-width backrest, one closed subpath."""
    return (
        f"M {-_SEAT_HALF_WIDTH:.3f} {-_HALF_DEPTH:.3f} "
        f"L {_SEAT_HALF_WIDTH:.3f} {-_HALF_DEPTH:.3f} "
        f"L {_SEAT_HALF_WIDTH:.3f} {_BACK_FRONT:.3f} "
        f"L {_HALF_WIDTH:.3f} {_BACK_FRONT:.3f} "
        f"L {_HALF_WIDTH:.3f} {_HALF_DEPTH:.3f} "
        f"L {-_HALF_WIDTH:.3f} {_HALF_DEPTH:.3f} "
        f"L {-_HALF_WIDTH:.3f} {_BACK_FRONT:.3f} "
        f"L {-_SEAT_HALF_WIDTH:.3f} {_BACK_FRONT:.3f} Z"
    )


def chair_vrc_document() -> dict:
    """One library record in the same shape as a working .vrcCustomItems.json file."""
    label = json.dumps({"path": chair_plan_path()}, separators=(",", ":"))
    return {
        "vrcCustomItems": [
            {
                "customItemBaseId": CHAIR_ITEM_ID,
                "customItemName": "Stuhl",
                "author": "Stuhl",
                "description": "",
                "version": "1",
                "width": round(_HALF_WIDTH * 2, 3),
                "height": round(_HALF_DEPTH * 2, 3),
                "customItemParts": [
                    {
                        "data_deviceid": "pathShape",
                        "x": 0,
                        "y": 0,
                        "width": 0,
                        "height": 0,
                        "rotation": 0,
                        "data_labelField": label,
                        "data_tilt": 0,
                        "data_slant": 0,
                        "data_zPosition": 0,
                    }
                ],
                "menuImage": _menu_image(),
                "addedAt": "2026-12-18T14:22:00.000Z",
                "updatedAt": "2026-12-18T14:22:00.000Z",
            }
        ]
    }


def _menu_image() -> str:
    """100×100 PNG of the same outline, the size used by the library thumbnail."""
    size = 100
    margin = 12
    scale = (size - 2 * margin) / (_HALF_WIDTH * 2)
    polygon = [
        (size / 2 + x * scale, size / 2 - y * scale)
        for x, y in (
            (-_SEAT_HALF_WIDTH, -_HALF_DEPTH),
            (_SEAT_HALF_WIDTH, -_HALF_DEPTH),
            (_SEAT_HALF_WIDTH, _BACK_FRONT),
            (_HALF_WIDTH, _BACK_FRONT),
            (_HALF_WIDTH, _HALF_DEPTH),
            (-_HALF_WIDTH, _HALF_DEPTH),
            (-_HALF_WIDTH, _BACK_FRONT),
            (-_SEAT_HALF_WIDTH, _BACK_FRONT),
        )
    ]
    raw = _png(size, size, _fill_polygon(size, size, polygon, b"\x3d\x4a\x45\xff", b"\xf4\xf1\xea\xff"))
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def _fill_polygon(
    width: int,
    height: int,
    points: list[tuple[float, float]],
    color: bytes,
    background: bytes,
) -> bytes:
    buffer = bytearray(background * (width * height))
    count = len(points)
    for y in range(height):
        scan = y + 0.5
        crossings: list[float] = []
        for index in range(count):
            x1, y1 = points[index]
            x2, y2 = points[(index + 1) % count]
            if (y1 <= scan < y2) or (y2 <= scan < y1):
                crossings.append(x1 + (scan - y1) / (y2 - y1) * (x2 - x1))
        crossings.sort()
        for left, right in zip(crossings[0::2], crossings[1::2]):
            start = max(0, int(left))
            stop = min(width, int(right) + 1)
            for x in range(start, stop):
                offset = (y * width + x) * 4
                buffer[offset : offset + 4] = color
    return bytes(buffer)


def _png(width: int, height: int, rgba: bytes) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    rows = b"".join(b"\x00" + rgba[y * width * 4 : (y + 1) * width * 4] for y in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")
