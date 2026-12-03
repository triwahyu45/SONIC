#!/usr/bin/env python3
"""
loudness.py — Single-source-of-truth FFmpeg EBU R128 loudness measurement & two-pass normalization.

Zero external dependencies (Python 3.10+ stdlib + ffmpeg on PATH).
Usage:
  python -B scripts/loudness.py measure input.wav
  python -B scripts/loudness.py normalize input.wav output.wav --target -14 --tp -1.0
  python -B scripts/loudness.py --self-test
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def measure_loudness(media_path: Path) -> dict[str, float]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-i",
        str(media_path),
        "-af",
        "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json",
        "-f",
        "null",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.DOTALL)
    if not matches:
        raise RuntimeError(f"loudnorm JSON not found in ffmpeg stderr:\n{res.stderr[-500:]}")
    raw = json.loads(matches[-1])
    return {
        "input_i": float(raw["input_i"]),
        "input_tp": float(raw["input_tp"]),
        "input_lra": float(raw["input_lra"]),
        "input_thresh": float(raw["input_thresh"]),
        "target_offset": float(raw["target_offset"]),
    }


def normalize_loudness(
    src: Path, dst: Path, target_i: float = -14.0, target_tp: float = -1.0, target_lra: float = 7.0
) -> dict[str, object]:
    m = measure_loudness(src)
    af = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:"
        f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
        f"offset={m['target_offset']}:linear=true:print_format=summary"
    )
    cmd = ["ffmpeg", "-y", "-hide_banner", "-i", str(src), "-af", af, "-ar", "48000", str(dst)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg normalize failed:\n{res.stderr[-500:]}")
    post = measure_loudness(dst)
    return {
        "before": m,
        "after": post,
        "pass": abs(post["input_i"] - target_i) <= 1.0 and post["input_tp"] <= target_tp + 0.2,
    }


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        src = tdp / "tone_quiet.wav"
        dst = tdp / "tone_norm.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-af", "volume=-24dB", str(src)],
            capture_output=True,
            check=True,
        )
        report = normalize_loudness(src, dst, target_i=-14.0, target_tp=-1.0)
        print(json.dumps(report, indent=2))
        return 0 if report["pass"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="EBU R128 loudness measure & two-pass normalize CLI")
    parser.add_argument("--self-test", action="store_true", help="Synthesize a test tone and verify -14 LUFS normalization")
    sub = parser.add_subparsers(dest="cmd")

    p_meas = sub.add_parser("measure", help="Measure integrated LUFS, TP, LRA")
    p_meas.add_argument("input", type=Path)

    p_norm = sub.add_parser("normalize", help="Two-pass linear EBU R128 normalize")
    p_norm.add_argument("input", type=Path)
    p_norm.add_argument("output", type=Path)
    p_norm.add_argument("--target", type=float, default=-14.0)
    p_norm.add_argument("--tp", type=float, default=-1.0)
    p_norm.add_argument("--lra", type=float, default=7.0)

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if args.cmd == "measure":
        print(json.dumps(measure_loudness(args.input), indent=2))
        return 0
    if args.cmd == "normalize":
        rep = normalize_loudness(args.input, args.output, args.target, args.tp, args.lra)
        print(json.dumps(rep, indent=2))
        return 0 if rep["pass"] else 1
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
