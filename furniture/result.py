"""JSON description of one generated furniture model."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import trimesh

from furniture.prompt import PromptError, parse_prompt


def result_document(prompt: str, mesh: trimesh.Trimesh) -> dict:
    """Describe the parsed model and the mesh that was written for it."""
    spec = parse_prompt(prompt)
    size = mesh.bounds[1] - mesh.bounds[0]
    return {
        "prompt": prompt,
        "unit": "mm",
        "model": asdict(spec),
        "mesh": {
            "watertight": bool(mesh.is_watertight),
            "triangles": int(len(mesh.faces)),
            "volume_mm3": round(float(mesh.volume), 1),
            "bounds_mm": {
                "min": _vec(mesh.bounds[0]),
                "max": _vec(mesh.bounds[1]),
                "size": _vec(size),
            },
        },
    }


def write_result_json(document: dict, destination: Path) -> Path:
    """Write one result document. Only a .json file is accepted, and .. is rejected."""
    if ".." in destination.parts or destination.suffix.lower() != ".json":
        raise PromptError("Die JSON-Datei muss auf .json enden und darf kein .. enthalten.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    destination.write_text(payload, encoding="utf-8")
    return destination


def _vec(values) -> list[float]:
    return [round(float(value), 3) for value in values]
