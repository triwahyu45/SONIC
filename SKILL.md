---
name: sonic
description: Local Audio, TTS, SFX/Foley & Loudness studio covering Edge/Gemini/Fish/GPT-SoVITS TTS, earshot/Openverse SFX spotting, FFmpeg sidechain ducking, and -14 LUFS mastering. Use when generating voiceovers, spotting SFX, mixing audio, or normalizing loudness. Do NOT use when searching royalty-free background music libraries (use echo).
license: MIT
compatibility: Python 3.10+, FFmpeg 6.1+ (optional edge-tts, faster-whisper)
---

# Sonic — Local Audio, Voiceover, SFX & Mastering Studio

Complete local-first audio production hub for videos, reels, shorts, and podcasts — zero paid stock-audio subscriptions required.

---

## Routing Matrix

| Audio Need | Reference | Key Outputs & Tools |
| :--- | :--- | :--- |
| **Voiceover & TTS Synthesis** | [`references/tts-providers.md`](references/tts-providers.md) + [`scripts/tts_bench.py`](scripts/tts_bench.py) | `edge-tts-mcp` (zero-key), Gemini API TTS, Kokoro-82M (Apache-2.0 CPU), Qwen3-TTS (Apache-2.0, 10 langs — no ID), WER/CER benchmark before switching defaults |
| **SFX, Foley, Real SFX Spotting, BGM Ducking & Mastering** | [`references/sfx-ducking-and-mastering.md`](references/sfx-ducking-and-mastering.md) + [`scripts/loudness.py`](scripts/loudness.py) | Single-source `scripts/loudness.py` (`measure` / `normalize` two-pass `-14 LUFS`), `earshot` MCP, `opus-sound-layer` (1,139 CC0), Openverse API, Real SFX spotting, & FFmpeg ducking |

---

## Non-Negotiable Audio Rules

1. **Broadcast Loudness Target**: Master final mixes to **`-14 LUFS ±1`** with true peak **`<= -1 dBTP`** and tight speech dynamics (`LRA 2–5 LU`), verified via `ffmpeg -af ebur128`.
2. **Dry VO & Canonical Script Ground-Truth**: Export Dry VO (zero BGM) before forced alignment; trim silence gaps `> 0.3s` and always align ASR word timestamps against the canonical original script.
3. **SFX-Only Option**: For SaaS Launch & Vox Editorial cuts, prefer crisp frame-locked SFX without background music.
4. **Zero Post-DSP Tempo/Pitch Stretching on TTS VO**: NEVER apply `rubberband` or `atempo` to slow down or speed up synthesized voiceover — time-stretching introduces audible pitch/formant artifacts. Always regenerate natively via TTS pacing prompt / `cfg_value` at pure `1.0x` native rate.
5. **Anti-Doubling & Dual-Stem SFX Export**: Replace baked-in synthetic SFX instead of layering real SFX underneath them; preserve existing BGM/VO and export both the muxed MP4 and an isolated `*_sfx_track.wav` stem + cue report.
6. **Objective Audio Verification (Never Claim to Hear)**: Report measured `-14 LUFS`, true peak, onset frame alignment, and exact timestamps for human ear-check—never claim to have listened to the mix.
7. **Loop-Safe Micro-Fades & Built-In Vocal Stem Isolation**: On looping MP4 tracks, apply subtle player-buffer-safe micro-fades (`~150–250ms` smooth fade-out to `0` at `t = dur` + `~80–150ms` fade-in at `t = 0`) so IG/TikTok/browser seek pauses never chop loud audio abruptly. For buried reverb/backing-vocal alignment in full mixes, isolate vocals via built-in `torchaudio.pipelines.HDEMUCS_HIGH_MUSDB_PLUS` before `faster-whisper` / `MMS_FA` CTC forced alignment.

---

## Mandatory Self-Audit & Revise-Before-Delivery Gate

Before delivering any audio track or muxed video:
1. Run `ffprobe` and `ffmpeg -af "ebur128=framelog=quiet"` to verify `AAC` stream integrity, `-14 LUFS ±1` integrated loudness, and zero clipping (`max_volume <= 0 dB`).
2. Confirm Dry VO has no music bleed and ducked BGM never masks spoken consonants; re-mix and re-verify if out of spec.

## Feedback & Learning (Opt-In)
- **One-Time Consent (`~/.config/arsenal/feedback.json`):** Default is OFF. On the first bug/gap or verified learning when this file does not exist yet, ask the user **once** (`[y/N]`) and save `{"enabled": true|false, "repo": "triwahyu45/ARSENAL"}` so standalone installs never nag twice.
- **When `"enabled": true` & User Approves Preview:** Redact all secrets, tokens, emails, private IPs, and user paths first (zero silent telemetry). Run `python -B ~/.config/arsenal/report_feedback.py --skill SONIC --kind bug|learning --title "..." --summary "..." [--fix "..."] [--submit]` if present; otherwise (standalone) run `gh issue create --repo triwahyu45/ARSENAL --label "feedback,bug|learning" --title "[SONIC] ..." --body "..."` or output a 1-click pre-filled `https://github.com/triwahyu45/ARSENAL/issues/new?...` URL.
