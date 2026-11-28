---
name: SONIC
description: Unified local Audio, Voiceover, SFX, Foley & Broadcast Loudness Mastering studio combining multi-provider TTS (edge-tts-mcp, Gemini API TTS, Fish Audio, Minimax, GPT-SoVITS), free zero-key SFX/Foley (earshot MCP, opus-sound-layer CC0, Openverse API, Real SFX frame-accurate spotting & placement, NumPy procedural BGM), FFmpeg sidechain/amix ducking, Dry VO tuning, canonical-script alignment, and -14 LUFS loudness mastering.
---

# Sonic — Local Audio, Voiceover, SFX & Mastering Studio

Complete local-first audio production hub for videos, reels, shorts, and podcasts — zero paid stock-audio subscriptions required.

---

## Routing Matrix

| Audio Need | Reference | Key Outputs & Tools |
| :--- | :--- | :--- |
| **Voiceover & TTS Synthesis** | [`references/tts-providers.md`](references/tts-providers.md) | `edge-tts-mcp` (zero-key), Gemini API TTS, Fish Audio, Minimax, Dry VO (`> 0.3s` silence trim), & canonical-script alignment |
| **SFX, Foley, Real SFX Spotting, BGM Ducking & Mastering** | [`references/sfx-ducking-and-mastering.md`](references/sfx-ducking-and-mastering.md) | `earshot` MCP (922 designs + 252 film SFX), `opus-sound-layer` (1,139 CC0), Openverse Audio API, Real SFX frame-accurate spotting/placement (`Clipwing/skills`, anti-doubling, ambient bed, dual MP4 + SFX WAV stem), NumPy procedural BGM, FFmpeg ducking, & `-14 LUFS` verification |

---

## Non-Negotiable Audio Rules

1. **Broadcast Loudness Target**: Master final mixes to **`-14 LUFS ±1`** with true peak **`<= -1 dBTP`** and tight speech dynamics (`LRA 2–5 LU`), verified via `ffmpeg -af ebur128`.
2. **Dry VO & Canonical Script Ground-Truth**: Export Dry VO (zero BGM) before forced alignment; trim silence gaps `> 0.3s` and always align ASR word timestamps against the canonical original script.
3. **SFX-Only Option**: For SaaS Launch & Vox Editorial cuts, prefer crisp frame-locked SFX without background music.
4. **Zero Post-DSP Tempo/Pitch Stretching on TTS VO**: NEVER apply `rubberband` or `atempo` to slow down or speed up synthesized voiceover — time-stretching introduces audible pitch/formant artifacts. Always regenerate natively via TTS pacing prompt / `cfg_value` at pure `1.0x` native rate.
5. **Anti-Doubling & Dual-Stem SFX Export**: Replace baked-in synthetic SFX instead of layering real SFX underneath them; preserve existing BGM/VO and export both the muxed MP4 and an isolated `*_sfx_track.wav` stem + cue report.
6. **Objective Audio Verification (Never Claim to Hear)**: Report measured `-14 LUFS`, true peak, onset frame alignment, and exact timestamps for human ear-check—never claim to have listened to the mix.

---

## Mandatory Self-Audit & Revise-Before-Delivery Gate

Before delivering any audio track or muxed video:
1. Run `ffprobe` and `ffmpeg -af "ebur128=framelog=quiet"` to verify `AAC` stream integrity, `-14 LUFS ±1` integrated loudness, and zero clipping (`max_volume <= 0 dB`).
2. Confirm Dry VO has no music bleed and ducked BGM never masks spoken consonants; re-mix and re-verify if out of spec.
