"""Parser checks and STL checks for the round table and the chair."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import trimesh

from furniture.cli import main
from furniture.export import write_stl
from furniture.model import build
from furniture.prompt import ChairSpec, PromptError, TableSpec, parse_prompt
from furniture.result import result_document
from furniture.vrc import chair_vrc_document

TABLE_PROMPT = "runder Tisch, Durchmesser 120 cm, Höhe 75 cm, 4 Beine"
CHAIR_PROMPT = "Stuhl, Sitzhöhe 45 cm, Breite 46 cm, Lehne 40 cm"


def _mesh(path: Path) -> trimesh.Trimesh:
    loaded = trimesh.load(path, force="mesh", process=True)
    if not isinstance(loaded, trimesh.Trimesh):
        raise AssertionError("STL enthält kein einzelnes Mesh.")
    return loaded


class ParseTests(unittest.TestCase):
    def test_round_table_example(self) -> None:
        spec = parse_prompt(TABLE_PROMPT)
        self.assertIsInstance(spec, TableSpec)
        assert isinstance(spec, TableSpec)
        self.assertEqual(spec.diameter, 1200)
        self.assertEqual(spec.height, 750)
        self.assertEqual(spec.leg_count, 4)
        self.assertTrue(spec.apron)
        self.assertEqual(spec.scale, 1)

    def test_scale_and_german_decimal(self) -> None:
        spec = parse_prompt("runder Tisch, Durchmesser 120 cm, Höhe 75,5 cm, Maßstab 1:10")
        assert isinstance(spec, TableSpec)
        self.assertAlmostEqual(spec.diameter, 120)
        self.assertAlmostEqual(spec.height, 75.5)
        self.assertAlmostEqual(spec.scale, 0.1)

    def test_english_table(self) -> None:
        spec = parse_prompt("round table, diameter 100 cm, height 72 cm, 3 legs, no apron")
        assert isinstance(spec, TableSpec)
        self.assertEqual(spec.diameter, 1000)
        self.assertEqual(spec.height, 720)
        self.assertEqual(spec.leg_count, 3)
        self.assertFalse(spec.apron)

    def test_chair_example(self) -> None:
        spec = parse_prompt(CHAIR_PROMPT)
        assert isinstance(spec, ChairSpec)
        self.assertEqual(spec.seat_height, 450)
        self.assertEqual(spec.seat_width, 460)
        self.assertEqual(spec.back_height, 400)
        self.assertEqual(spec.seat_depth, 430)

    def test_defaults_when_sizes_omitted(self) -> None:
        table = parse_prompt("runder Tisch")
        chair = parse_prompt("Stuhl")
        assert isinstance(table, TableSpec)
        assert isinstance(chair, ChairSpec)
        self.assertEqual(table.diameter, 1200)
        self.assertEqual(table.height, 750)
        self.assertEqual(chair.seat_height, 450)

    def test_unknown_kind(self) -> None:
        with self.assertRaises(PromptError):
            parse_prompt("Lampe, Höhe 40 cm")

    def test_table_and_chair_together(self) -> None:
        with self.assertRaises(PromptError):
            parse_prompt("Tisch Stuhl")

    def test_square_table_rejected(self) -> None:
        with self.assertRaises(PromptError):
            parse_prompt("eckiger Tisch, Breite 80 cm")

    def test_missing_unit(self) -> None:
        with self.assertRaises(PromptError):
            parse_prompt("runder Tisch, Durchmesser 120")

    def test_bad_scale(self) -> None:
        with self.assertRaises(PromptError):
            parse_prompt("runder Tisch, Maßstab 2:1")

    def test_rejected_characters(self) -> None:
        with self.assertRaises(PromptError):
            parse_prompt("runder Tisch; $(rm)")


class MeshTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_table_is_one_watertight_body(self) -> None:
        path = self.tmp / "tisch.stl"
        write_stl(build(parse_prompt(TABLE_PROMPT)), path)
        mesh = _mesh(path)
        self.assertTrue(mesh.is_watertight)
        self.assertEqual(len(mesh.split(only_watertight=False)), 1)
        size = mesh.bounds[1] - mesh.bounds[0]
        self.assertAlmostEqual(size[0], 1200, delta=2)
        self.assertAlmostEqual(size[1], 1200, delta=2)
        self.assertAlmostEqual(size[2], 750, delta=2)

    def test_chair_is_one_watertight_body(self) -> None:
        path = self.tmp / "stuhl.stl"
        write_stl(build(parse_prompt(CHAIR_PROMPT)), path)
        mesh = _mesh(path)
        self.assertTrue(mesh.is_watertight)
        self.assertEqual(len(mesh.split(only_watertight=False)), 1)
        size = mesh.bounds[1] - mesh.bounds[0]
        self.assertAlmostEqual(size[0], 460, delta=2)
        self.assertAlmostEqual(size[1], 430, delta=2)
        self.assertAlmostEqual(size[2], 850, delta=2)

    def test_scale_halves_the_box(self) -> None:
        full_path = self.tmp / "voll.stl"
        half_path = self.tmp / "halb.stl"
        write_stl(build(parse_prompt("round table, diameter 80 cm, height 70 cm")), full_path)
        write_stl(
            build(parse_prompt("round table, diameter 80 cm, height 70 cm, scale 1:2")),
            half_path,
        )
        full = _mesh(full_path).bounds
        half = _mesh(half_path).bounds
        full_size = full[1] - full[0]
        half_size = half[1] - half[0]
        for axis in range(3):
            self.assertAlmostEqual(half_size[axis], full_size[axis] / 2, delta=2)

    def test_bad_prompt_writes_nothing(self) -> None:
        path = self.tmp / "kein.stl"
        code = main(["Lampe, Höhe 30 cm", "-o", str(path)])
        self.assertEqual(code, 2)
        self.assertFalse(path.exists())

    def test_result_json_for_table_and_chair(self) -> None:
        root = Path("examples")
        expected = {
            "table.json": (TABLE_PROMPT, "table", 1200, 750),
            "chair.json": (CHAIR_PROMPT, "chair", 460, 850),
        }
        for filename, (prompt, kind, size_x, size_z) in expected.items():
            stl = self.tmp / filename.replace(".json", ".stl")
            write_stl(build(parse_prompt(prompt)), stl)
            fresh = result_document(prompt, _mesh(stl))
            saved = json.loads((root / filename).read_text(encoding="utf-8"))
            self.assertEqual(saved["prompt"], prompt)
            self.assertEqual(saved["unit"], "mm")
            self.assertEqual(saved["model"], fresh["model"])
            self.assertEqual(saved["model"]["kind"], kind)
            self.assertTrue(saved["mesh"]["watertight"])
            self.assertAlmostEqual(saved["mesh"]["bounds_mm"]["size"][0], size_x, delta=2)
            self.assertAlmostEqual(saved["mesh"]["bounds_mm"]["size"][2], size_z, delta=2)

    def test_parent_directory_in_output_is_rejected(self) -> None:
        code = main([TABLE_PROMPT, "-o", "out/../fremd.stl"])
        self.assertEqual(code, 2)
        self.assertFalse(Path("fremd.stl").exists())


class VrcFormatTests(unittest.TestCase):
    def test_chair_matches_custom_item_shape(self) -> None:
        saved = json.loads(Path("examples/stuhl.vrcCustomItems.json").read_text(encoding="utf-8"))
        fresh = chair_vrc_document()
        self.assertEqual(saved, fresh)
        item = saved["vrcCustomItems"][0]
        self.assertEqual(
            set(item),
            {
                "customItemBaseId",
                "customItemName",
                "author",
                "description",
                "version",
                "width",
                "height",
                "customItemParts",
                "menuImage",
                "addedAt",
                "updatedAt",
            },
        )
        part = item["customItemParts"][0]
        self.assertEqual(part["data_deviceid"], "pathShape")
        self.assertEqual(part["width"], 0)
        self.assertEqual(part["height"], 0)
        label = json.loads(part["data_labelField"])
        self.assertEqual(set(label), {"path"})
        self.assertTrue(label["path"].endswith("Z"))
        self.assertEqual(item["width"], 0.46)
        self.assertEqual(item["height"], 0.43)
        self.assertTrue(item["menuImage"].startswith("data:image/png;base64,"))


if __name__ == "__main__":
    unittest.main()
