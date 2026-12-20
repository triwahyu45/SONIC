"""Offline unit tests for SONIC world_score_helper.py."""
from __future__ import annotations

from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "world_score_helper.py"
spec = importlib.util.spec_from_file_location("world_score_helper", SCRIPT)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class WorldScoreHelperTests(unittest.TestCase):
    def run_cli(self, *args: str) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = mod.main(list(args))
        return code, buf.getvalue()

    def test_list_covers_world_and_indonesia(self) -> None:
        code, out = self.run_cli("list", "--region", "indonesia", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        ids = {x["id"] for x in data["instruments"]}
        self.assertIn("gamelan_saron", ids)
        self.assertIn("angklung", ids)
        self.assertIn("suling", ids)
        self.assertGreaterEqual(len(mod.INSTRUMENTS), 40)

    def test_scale_slendro_and_pelog_monotonic(self) -> None:
        for name, expected_count in (("slendro", 5), ("pelog", 7), ("maqam_rast", 7)):
            code, out = self.run_cli("scale", "--name", name, "--root", "D4", "--json")
            self.assertEqual(code, 0)
            notes = json.loads(out)["notes"]
            self.assertEqual(len(notes), expected_count)
            hzs = [n["hz"] for n in notes]
            self.assertEqual(hzs, sorted(hzs))
            self.assertGreater(hzs[-1], hzs[0])

    def test_scale_just_intonation_fifth_ratio(self) -> None:
        code, out = self.run_cli("scale", "--name", "just_major", "--root", "A4", "--json")
        self.assertEqual(code, 0)
        notes = json.loads(out)["notes"]
        ratio = notes[4]["hz"] / notes[0]["hz"]
        self.assertAlmostEqual(ratio, 1.5, places=3)

    def test_blend_weights_sum_to_one(self) -> None:
        code, out = self.run_cli("blend", "--instruments", "erhu,cello_solo,wine_glass", "--role", "lead", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(len(data["layers"]), 3)
        self.assertAlmostEqual(sum(l["weight"] for l in data["layers"]), 1.0, places=3)

    def test_blend_two_layers_and_invalid_rejected(self) -> None:
        code, out = self.run_cli("blend", "--instruments", "suling,flute", "--role", "pad", "--json")
        self.assertEqual(code, 0)
        self.assertAlmostEqual(sum(l["weight"] for l in json.loads(out)["layers"]), 1.0, places=3)
        code_bad, _ = self.run_cli("blend", "--instruments", "erhu")
        self.assertEqual(code_bad, 1)

    def test_orchestrate_export_valid_seating_and_duration(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_file = Path(td) / "score.json"
            code, _ = self.run_cli("orchestrate", "--preset", "gamelan_fusion", "--tempo", "120", "--bars", "8", "--out", str(out_file))
            self.assertEqual(code, 0)
            data = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(data["duration_s"], 16.0)
            for p in data["parts"]:
                self.assertGreaterEqual(p["pan"], -1.0)
                self.assertLessEqual(p["pan"], 1.0)


if __name__ == "__main__":
    unittest.main()
