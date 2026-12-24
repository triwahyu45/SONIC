#!/usr/bin/env python3
"""
prepare_voice_timing.py — Pause-tighten a dry VO track and emit timing.json at native 1.0x speed.

Zero external dependencies (Python 3.10+ stdlib + ffmpeg/ffprobe on PATH).
Strictly enforces SONIC Rule #4: NEVER applies atempo/rubberband time-stretching.

SHOTS.txt format (one shot per line, spoken order; blank lines and # comments ignored):
  hook | Di tahun seribu sembilan ratus tujuh puluh delapan, mereka diam-diam memperbaiki gedung ini.
  body | Setiap malam saat kota tidur, tim las naik ke lantai lima puluh.

Usage:
  python -B scripts/prepare_voice_timing.py raw.wav SHOTS.txt --out-wav voiceover.wav --out-json timing.json
  python -B scripts/prepare_voice_timing.py raw.wav SHOTS.txt --dry-run --json
  python -B scripts/prepare_voice_timing.py --self-test
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def probe_duration(media_path: Path) -> float:
    res = _run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(media_path),
        ]
    )
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"ffprobe failed on {media_path}: {res.stderr.strip()}")
    return float(res.stdout.strip())


def detect_silences(
    media_path: Path, noise: str = "-35dB", min_silence: float = 0.20
) -> list[tuple[float, float]]:
    res = _run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(media_path),
            "-af",
            f"silencedetect=noise={noise}:d={min_silence}",
            "-f",
            "null",
            "-",
        ]
    )
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg silencedetect failed:\n{res.stderr[-500:]}")
    start_ts: float | None = None
    out: list[tuple[float, float]] = []
    for line in res.stderr.splitlines():
        m_start = re.search(r"silence_start:\s*([\d.]+)", line)
        if m_start:
            start_ts = float(m_start.group(1))
        m_end = re.search(r"silence_end:\s*([\d.]+)", line)
        if m_end and start_ts is not None:
            end_ts = float(m_end.group(1))
            if end_ts > start_ts:
                out.append((start_ts, end_ts))
            start_ts = None
    return out


def parse_shots(text: str) -> list[tuple[str, str]]:
    shots: list[tuple[str, str]] = []
    seen_keys: set[str] = set()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "|" not in line:
            continue
        key, body = line.split("|", 1)
        key = key.strip()
        body = re.sub(r"\s+", " ", body.strip())
        if not key or not body:
            continue
        if key in seen_keys:
            raise ValueError(f"Duplicate shot key in SHOTS file: {key!r}")
        seen_keys.add(key)
        shots.append((key, body))
    if not shots:
        raise ValueError("No valid 'key | text' shots found.")
    return shots


def trim_edge_silences(
    total_duration: float, silences: list[tuple[float, float]], edge_tol: float = 0.05
) -> tuple[float, float, list[tuple[float, float]]]:
    inner = list(silences)
    start = 0.0
    end = total_duration
    if inner and inner[0][0] <= edge_tol:
        start = inner[0][1]
        inner = inner[1:]
    if inner and inner[-1][1] >= total_duration - edge_tol:
        end = inner[-1][0]
        inner = inner[:-1]
    if end <= start:
        raise ValueError(
            f"Audio appears completely silent (start={start:.3f}, end={end:.3f}, total={total_duration:.3f})."
        )
    return start, end, inner


def extract_punctuation_events(
    shots: list[tuple[str, str]],
) -> tuple[str, list[dict[str, Any]]]:
    full = ""
    shot_end_char: list[int] = []
    for _, body in shots:
        full += body + " "
        shot_end_char.append(len(full) - 1)

    events: list[dict[str, Any]] = []
    matched_shots: set[int] = set()
    for m in re.finditer(r"[,;:.!?]+(?=\s)", full):
        pos = m.end()
        end_of_shot: int | None = None
        for si, ce in enumerate(shot_end_char):
            if abs(ce - pos) <= 1:
                end_of_shot = si
                matched_shots.add(si)
                break
        if end_of_shot == len(shots) - 1:
            continue
        events.append(
            {
                "pos": pos,
                "is_sentence_end": any(c in m.group() for c in ".!?"),
                "shot_index": end_of_shot,
            }
        )

    for si in range(len(shots) - 1):
        if si not in matched_shots:
            events.append(
                {
                    "pos": shot_end_char[si],
                    "is_sentence_end": True,
                    "shot_index": si,
                }
            )
    events.sort(key=lambda e: e["pos"])
    return full, events


def align_events_to_silences(
    full_text: str,
    events: list[dict[str, Any]],
    silences: list[tuple[float, float]],
    start: float,
    end: float,
) -> dict[int, int]:
    if not events:
        return {}
    span = end - start
    total_chars = max(len(full_text), 1)
    expected = [start + span * (e["pos"] / total_chars) for e in events]
    num_e, num_s = len(events), len(silences)
    inf = 1e9

    def match_cost(i: int, j: int) -> float:
        a0, b0 = silences[j]
        mid = (a0 + b0) / 2.0
        dur = b0 - a0
        cost = abs(mid - expected[i]) / span * 10.0
        if events[i]["is_sentence_end"] and dur < 0.35:
            cost += 0.6
        if not events[i]["is_sentence_end"] and dur > 0.70:
            cost += 0.3
        return cost

    def skip_event_cost(i: int) -> float:
        if events[i]["shot_index"] is not None:
            return 2.5
        return 1.2 if events[i]["is_sentence_end"] else 0.6

    def skip_silence_cost(j: int) -> float:
        a0, b0 = silences[j]
        return 0.25 + 1.0 * min(b0 - a0, 1.2)

    dp = [[inf] * (num_s + 1) for _ in range(num_e + 1)]
    back: list[list[str | None]] = [[None] * (num_s + 1) for _ in range(num_e + 1)]
    dp[0][0] = 0.0

    for i in range(num_e + 1):
        for j in range(num_s + 1):
            if i == 0 and j == 0:
                continue
            best = inf
            bk: str | None = None
            if i > 0 and j > 0:
                cand = dp[i - 1][j - 1] + match_cost(i - 1, j - 1)
                if cand < best:
                    best, bk = cand, "m"
            if i > 0:
                cand = dp[i - 1][j] + skip_event_cost(i - 1)
                if cand < best:
                    best, bk = cand, "e"
            if j > 0:
                cand = dp[i][j - 1] + skip_silence_cost(j - 1)
                if cand < best:
                    best, bk = cand, "s"
            dp[i][j] = best
            back[i][j] = bk

    i, j = num_e, num_s
    matches: dict[int, int] = {}
    while i > 0 or j > 0:
        bk = back[i][j]
        if bk == "m":
            matches[i - 1] = j - 1
            i -= 1
            j -= 1
        elif bk == "e":
            i -= 1
        else:
            j -= 1
    return matches


def build_tightened_pieces(
    start: float,
    end: float,
    silences: list[tuple[float, float]],
    boundary_indices: set[int],
    between_gap: float = 0.42,
    inside_gap: float = 0.20,
) -> list[dict[str, Any]]:
    pieces: list[dict[str, Any]] = []
    cur = start
    for j, (a0, b0) in enumerate(silences):
        if a0 > cur:
            pieces.append({"kind": "speech", "start": cur, "end": a0})
        is_boundary = j in boundary_indices
        target_gap = between_gap if is_boundary else inside_gap
        gap_dur = min(b0 - a0, target_gap)
        pieces.append({"kind": "gap", "duration": gap_dur, "is_boundary": is_boundary})
        cur = b0
    if end > cur:
        pieces.append({"kind": "speech", "start": cur, "end": end})
    return pieces


def compute_timing_payload(
    shots: list[tuple[str, str]],
    pieces: list[dict[str, Any]],
    lead: float = 0.15,
    tail: float = 0.80,
    fps: int = 30,
) -> dict[str, Any]:
    t = 0.0
    starts = [0.0]
    ends: list[float] = []
    for p in pieces:
        if p["kind"] == "speech":
            t += p["end"] - p["start"]
        else:
            if p["is_boundary"]:
                ends.append(t)
                starts.append(t + p["duration"])
            t += p["duration"]
    ends.append(t)

    if len(starts) != len(shots) or len(ends) != len(shots):
        raise RuntimeError(
            f"Shot count mismatch: shots={len(shots)}, starts={len(starts)}, ends={len(ends)}"
        )

    shot_rows: list[dict[str, Any]] = []
    total_words = 0
    for idx, (key, txt) in enumerate(shots):
        s_sec = round(starts[idx] + lead, 3)
        e_sec = round(ends[idx] + lead, 3)
        wc = len(txt.split())
        total_words += wc
        shot_rows.append(
            {
                "key": key,
                "start": s_sec,
                "end": e_sec,
                "start_frame": round(s_sec * fps),
                "end_frame": round(e_sec * fps),
                "words": wc,
                "text": txt,
            }
        )

    final_duration = round(t + lead + tail, 3)
    speech_span = max(ends[-1] - starts[0], 1e-6)
    return {
        "fps": fps,
        "speed": 1.0,
        "time_stretch_applied": False,
        "lead_s": lead,
        "tail_s": tail,
        "duration": final_duration,
        "total_frames": round(final_duration * fps),
        "words": total_words,
        "effective_wpm": round(total_words / (speech_span / 60.0), 1),
        "shots": shot_rows,
    }


def render_tightened_wav(
    raw_path: Path,
    pieces: list[dict[str, Any]],
    out_wav: Path,
    lead: float = 0.15,
    tail: float = 0.80,
) -> None:
    filt: list[str] = []
    labels: list[str] = []
    for n, p in enumerate(pieces):
        if p["kind"] == "speech":
            filt.append(
                f"[0:a]atrim={p['start']:.3f}:{p['end']:.3f},asetpts=PTS-STARTPTS,"
                f"aresample=48000,aformat=channel_layouts=stereo[s{n}]"
            )
        else:
            filt.append(
                f"anullsrc=r=48000:cl=stereo,atrim=0:{p['duration']:.3f},asetpts=PTS-STARTPTS[s{n}]"
            )
        labels.append(f"[s{n}]")

    lead_ms = int(round(lead * 1000))
    chain = (
        "".join(labels)
        + f"concat=n={len(pieces)}:v=0:a=1,"
        + f"adelay={lead_ms}|{lead_ms},apad=pad_dur={tail:.3f}[out]"
    )
    filt.append(chain)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    res = _run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(raw_path),
            "-filter_complex",
            ";".join(filt),
            "-map",
            "[out]",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(out_wav),
        ]
    )
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg concat render failed:\n{res.stderr.strip()}")


def prepare_voice_timing(
    raw_path: Path,
    shots_path: Path,
    out_wav: Path | None,
    out_json: Path | None,
    *,
    between_gap: float = 0.42,
    inside_gap: float = 0.20,
    lead: float = 0.15,
    tail: float = 0.80,
    fps: int = 30,
    noise: str = "-35dB",
    min_silence: float = 0.20,
    dry_run: bool = False,
) -> dict[str, Any]:
    shots = parse_shots(shots_path.read_text(encoding="utf-8"))
    total_dur = probe_duration(raw_path)
    raw_silences = detect_silences(raw_path, noise=noise, min_silence=min_silence)
    start, end, inner_silences = trim_edge_silences(total_dur, raw_silences)

    full_text, events = extract_punctuation_events(shots)
    matches = align_events_to_silences(full_text, events, inner_silences, start, end)

    boundary_indices: set[int] = set()
    for si in range(len(shots) - 1):
        ev_idxs = [k for k, e in enumerate(events) if e["shot_index"] == si]
        if not ev_idxs or ev_idxs[0] not in matches:
            raise RuntimeError(
                f'Could not match a silence pause after shot "{shots[si][0]}". '
                "Check that SHOTS.txt matches the spoken audio or adjust --noise / --min-silence."
            )
        boundary_indices.add(matches[ev_idxs[0]])

    pieces = build_tightened_pieces(
        start, end, inner_silences, boundary_indices, between_gap=between_gap, inside_gap=inside_gap
    )
    payload = compute_timing_payload(shots, pieces, lead=lead, tail=tail, fps=fps)

    if not dry_run and out_wav is not None:
        render_tightened_wav(raw_path, pieces, out_wav, lead=lead, tail=tail)
        payload["output_wav"] = str(out_wav)
        payload["output_wav_duration"] = round(probe_duration(out_wav), 3)

    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        payload["output_json"] = str(out_json)

    return payload


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        raw_wav = tdp / "raw.wav"
        shots_txt = tdp / "SHOTS.txt"
        out_wav = tdp / "voiceover.wav"
        out_json = tdp / "timing.json"

        # 3 tone bursts separated by 0.9s silences (simulating 3 shots)
        fc = (
            "sine=f=330:d=1.0[a0];"
            "anullsrc=r=48000:cl=mono:d=0.9[g0];"
            "sine=f=440:d=1.2[a1];"
            "anullsrc=r=48000:cl=mono:d=0.9[g1];"
            "sine=f=520:d=0.8[a2];"
            "[a0][g0][a1][g1][a2]concat=n=5:v=0:a=1[out]"
        )
        res = _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-filter_complex", fc, "-map", "[out]", str(raw_wav)])
        if res.returncode != 0:
            raise RuntimeError(f"self-test synth failed: {res.stderr}")

        shots_txt.write_text(
            "hook | Pertama, kita cek sistemnya.\n"
            "mid  | Kedua, jeda panjang dirapikan tanpa atempo.\n"
            "end  | Ketiga, timing json siap dipakai.\n",
            encoding="utf-8",
        )
        result = prepare_voice_timing(raw_wav, shots_txt, out_wav, out_json)
        ok = (
            result["speed"] == 1.0
            and result["time_stretch_applied"] is False
            and len(result["shots"]) == 3
            and out_wav.is_file()
            and out_json.is_file()
            and abs(result["output_wav_duration"] - result["duration"]) <= 0.15
        )
        print(json.dumps({"self_test_pass": ok, "result": result}, indent=2))
        return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Tighten VO pauses via FFmpeg silencedetect DP alignment and emit timing.json (strictly 1.0x native rate, zero atempo)."
    )
    ap.add_argument("raw", nargs="?", type=Path, help="Input dry voiceover audio file")
    ap.add_argument("shots", nargs="?", type=Path, help="SHOTS.txt ('key | spoken text' per line)")
    ap.add_argument("--out-wav", type=Path, default=None, help="Output tightened WAV path (48 kHz stereo)")
    ap.add_argument("--out-json", type=Path, default=Path("timing.json"), help="Output timing.json path")
    ap.add_argument("--between", type=float, default=0.42, help="Max pause between shots in seconds (default: 0.42)")
    ap.add_argument("--inside", type=float, default=0.20, help="Max pause inside a shot in seconds (default: 0.20)")
    ap.add_argument("--lead", type=float, default=0.15, help="Lead silence in seconds (default: 0.15)")
    ap.add_argument("--tail", type=float, default=0.80, help="Tail silence pad in seconds (default: 0.80)")
    ap.add_argument("--fps", type=int, default=30, help="Timeline FPS for frame numbers (default: 30)")
    ap.add_argument("--noise", default="-35dB", help="silencedetect noise threshold (default: -35dB)")
    ap.add_argument("--min-silence", type=float, default=0.20, help="silencedetect minimum duration (default: 0.20)")
    ap.add_argument("--dry-run", action="store_true", help="Compute timing.json without rendering WAV")
    ap.add_argument("--json", action="store_true", help="Print full JSON result to stdout")
    ap.add_argument("--self-test", action="store_true", help="Run synthetic FFmpeg end-to-end self-test")

    args = ap.parse_args(argv)
    if args.self_test:
        return run_self_test()
    if args.raw is None or args.shots is None:
        ap.error("Both 'raw' and 'shots' are required unless --self-test is set.")

    payload = prepare_voice_timing(
        args.raw,
        args.shots,
        args.out_wav,
        args.out_json,
        between_gap=args.between,
        inside_gap=args.inside,
        lead=args.lead,
        tail=args.tail,
        fps=args.fps,
        noise=args.noise,
        min_silence=args.min_silence,
        dry_run=args.dry_run,
    )
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(
            f"1.0x native rate (no atempo) | {payload['words']} words | "
            f"{payload['effective_wpm']} wpm | {payload['duration']}s ({payload['total_frames']}f @ {payload['fps']}fps)"
        )
        for s in payload["shots"]:
            print(f"  {s['key']:12} {s['start']:6.2f}-{s['end']:6.2f}s ({s['start_frame']:4d}-{s['end_frame']:4d}f)  {s['text'][:60]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
