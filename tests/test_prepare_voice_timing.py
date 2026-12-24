"""Unit tests for SONIC prepare_voice_timing.py (zero-atempo pause-tightening & timing.json)."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare_voice_timing.py"
spec = importlib.util.spec_from_file_location("prepare_voice_timing", SCRIPT)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class PrepareVoiceTimingTests(unittest.TestCase):
    def test_parse_shots_ignores_comments_and_rejects_duplicates(self) -> None:
        shots = mod.parse_shots("# header\n\nhook | Halo dunia.\nbody | Ini tes kedua!\n")
        self.assertEqual(len(shots), 2)
        self.assertEqual(shots[0][0], "hook")
        with self.assertRaises(ValueError):
            mod.parse_shots("hook | Satu.\nhook | Dua.\n")

    def test_dp_alignment_and_zero_atempo_timing(self) -> None:
        shots = [
            ("hook", "Pertama, ini kalimat pembuka."),
            ("mid", "Kedua, ada jeda di tengah, lalu lanjut."),
            ("end", "Ketiga, penutup singkat."),
        ]
        # Synthetic timeline: 0.1s lead silence, speech + pauses, 0.2s tail silence
        silences = [
            (0.0, 0.1),
            (1.1, 1.4),   # comma inside hook
            (2.4, 3.3),   # boundary after hook (0.9s -> should clamp to 0.42s)
            (4.5, 4.9),   # comma inside mid (0.4s -> should clamp to 0.20s)
            (6.0, 6.9),   # boundary after mid (0.9s -> should clamp to 0.42s)
            (8.0, 8.2),   # tail silence
        ]
        start, end, inner = mod.trim_edge_silences(8.2, silences, edge_tol=0.05)
        self.assertAlmostEqual(start, 0.1)
        self.assertAlmostEqual(end, 8.0)

        full_text, events = mod.extract_punctuation_events(shots)
        matches = mod.align_events_to_silences(full_text, events, inner, start, end)
        bset = {
            matches[k]
            for si in range(len(shots) - 1)
            for k, e in enumerate(events)
            if e["shot_index"] == si
        }
        self.assertEqual(len(bset), 2)

        pieces = mod.build_tightened_pieces(start, end, inner, bset, between_gap=0.42, inside_gap=0.20)
        payload = mod.compute_timing_payload(shots, pieces, lead=0.15, tail=0.80, fps=30)

        self.assertEqual(payload["speed"], 1.0)
        self.assertFalse(payload["time_stretch_applied"])
        self.assertEqual(len(payload["shots"]), 3)
        self.assertAlmostEqual(payload["shots"][0]["start"], 0.15, places=3)
        # Gap between shot 0 end and shot 1 start must equal 0.42s
        gap01 = payload["shots"][1]["start"] - payload["shots"][0]["end"]
        self.assertAlmostEqual(gap01, 0.42, places=3)

    def test_script_source_contains_no_atempo_or_rubberband_filter(self) -> None:
        code_body = SCRIPT.read_text(encoding="utf-8").split("from __future__", 1)[1]
        self.assertNotIn("atempo=", code_body)
        self.assertNotIn("rubberband", code_body)


if __name__ == "__main__":
    unittest.main()
