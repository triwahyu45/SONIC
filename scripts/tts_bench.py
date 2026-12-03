#!/usr/bin/env python3
"""
tts_bench.py — Objective TTS pronunciation benchmark (WER / CER via faster-whisper).

Synthesizes fixed Indonesian & English test sentences with a chosen TTS backend,
transcribes back with faster-whisper, and reports WER/CER so provider switches are
evidence-based (never switch default TTS without measured numbers).

Candidate providers to benchmark:
- Edge TTS (zero-key default, ID + EN)
- Gemini API TTS (natural prosody, ID + EN)
- Kokoro-82M (Apache-2.0, fast CPU synthesis)
- Qwen3-TTS (Apache-2.0, 10 languages — note: Indonesian NOT natively supported)
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

DEFAULT_SENTENCES = {
    "id": [
        "Sistem kendali robot ini memakai sensor inersia dua ratus hertz.",
        "Jangan langsung percaya angka tanpa uji ulang di lapangan.",
    ],
    "en": [
        "Deterministic rendering guarantees identical frames on every machine.",
        "Measure integrated loudness at minus fourteen LUFS before export.",
    ],
}


def _norm_tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _levenshtein(a: list[str] | str, b: list[str] | str) -> int:
    m, n = len(a), len(b)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            cur = dp[j]
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = cur
    return dp[n]


def score_pair(reference: str, hypothesis: str) -> dict[str, float]:
    ref_w, hyp_w = _norm_tokens(reference), _norm_tokens(hypothesis)
    ref_c, hyp_c = " ".join(ref_w), " ".join(hyp_w)
    wer = _levenshtein(ref_w, hyp_w) / max(1, len(ref_w))
    cer = _levenshtein(ref_c, hyp_c) / max(1, len(ref_c))
    return {"wer": round(wer, 4), "cer": round(cer, 4)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Objective TTS WER/CER benchmark helper")
    parser.add_argument("--self-test", action="store_true", help="Verify WER/CER scoring math")
    parser.add_argument("--ref", default="", help="Reference canonical text")
    parser.add_argument("--hyp", default="", help="Transcribed hypothesis text")
    parser.add_argument("--audio", type=Path, default=None, help="Optional audio file to transcribe via faster-whisper")
    parser.add_argument("--model", default="base", help="faster-whisper model size")
    args = parser.parse_args()

    if args.self_test:
        perfect = score_pair(DEFAULT_SENTENCES["id"][0], DEFAULT_SENTENCES["id"][0])
        noisy = score_pair("halo dunia robot", "halo dunia")
        ok = perfect["wer"] == 0.0 and 0.30 < noisy["wer"] < 0.35
        print(json.dumps({"perfect": perfect, "noisy": noisy, "pass": ok}, indent=2))
        return 0 if ok else 1

    hyp = args.hyp
    if args.audio:
        from faster_whisper import WhisperModel  # type: ignore

        model = WhisperModel(args.model, device="cpu", compute_type="int8")
        segs, _ = model.transcribe(str(args.audio), beam_size=1)
        hyp = " ".join(s.text.strip() for s in segs)

    if args.ref:
        out = score_pair(args.ref, hyp)
        out["hypothesis"] = hyp
        print(json.dumps(out, indent=2))
        return 0

    print(json.dumps({"sentences": DEFAULT_SENTENCES}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
