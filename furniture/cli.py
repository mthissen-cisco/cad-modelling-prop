"""Command line: one prompt in, one STL out."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from furniture.export import write_stl
from furniture.model import build
from furniture.prompt import PromptError, parse_prompt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="furniture",
        description="Erzeugt einen runden Tisch oder einen Stuhl als STL aus einem kurzen Prompt.",
    )
    parser.add_argument(
        "prompt",
        help='Zum Beispiel: runder Tisch, Durchmesser 120 cm, Höhe 75 cm, Maßstab 1:10',
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="Zieldatei, endet auf .stl",
    )
    args = parser.parse_args(argv)
    try:
        spec = parse_prompt(args.prompt)
        shape = build(spec)
        written = write_stl(shape, Path(args.output))
    except PromptError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(written)
    return 0
