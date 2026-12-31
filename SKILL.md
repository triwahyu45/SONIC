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
- **Golden Starter**: [`templates/vo_style_and_ducking.json`](templates/vo_style_and_ducking.json) (ID/EN anti-robot VO style + FFmpeg sidechain ducking `-14 LUFS` config).

| Audio Need | Reference | Key Outputs & Tools |
| :--- | :--- | :--- |
| **Voiceover & TTS Synthesis** | [`references/tts-providers.md`](references/tts-providers.md) + [`scripts/tts_bench.py`](scripts/tts_bench.py) + [`scripts/prepare_voice_timing.py`](scripts/prepare_voice_timing.py) | `edge-tts-mcp` (zero-key), Gemini API TTS, Kokoro-82M (Apache-2.0 CPU), Qwen3-TTS (Apache-2.0, 10 langs — no ID), WER/CER benchmark, & pause-tightened `timing.json` (1.0× native rate, zero `atempo`) |
| **SFX, Foley, Real SFX Spotting, BGM Ducking & Mastering** | [`references/sfx-ducking-and-mastering.md`](references/sfx-ducking-and-mastering.md) + [`scripts/loudness.py`](scripts/loudness.py) | Single-source `scripts/loudness.py` (`measure` / `normalize` two-pass `-14 LUFS`), `earshot` MCP, `opus-sound-layer` (1,139 CC0), Openverse API, Real SFX spotting, & FFmpeg ducking |
| **Code-Based Music, Realistic Instruments & Clean SFX** | [`references/code-music-and-instruments.md`](references/code-music-and-instruments.md) | Local `music-production` (`owoevan-dev/music-skill`, CC0 banks + Surge XT + per-stem cache), FluidSynth + SF2 fallback, Tone.js/SpessaSynth/Strudel, amp/cab FX, & low-bass hiss-free sci-fi SFX |
| **World Instruments, Orchestra & Authentic Hybrids** | [`references/world-instruments-and-orchestra.md`](references/world-instruments-and-orchestra.md) + [`scripts/world_score_helper.py`](scripts/world_score_helper.py) | 40+ orchestral & regional instruments (incl. Nusantara Gamelan/Angklung/Suling, Erhu, Sitar, Oud, Steel Drum), Slendro/Pelog/Maqam/Raga tuning math, 3-layer hybrid recipes, & seated orchestral blueprints (`list`/`scale`/`blend`/`orchestrate`) |
| **Paradox Live Beat, Sync & Audio DNA** | [`references/paradox-beat-audio.md`](references/paradox-beat-audio.md) | Measured 4-unit BPM/key/sub-bass/H-P presets, anticipation cut rule (`-21.6ms` median), SFX layer guide, & VO ducking pacing |
| **Shot-Driven SFX & TTS Provider Routing** | [`references/shot-driven-sfx-and-tts-routing.md`](references/shot-driven-sfx-and-tts-routing.md) | Foot-contact/weather SFX anchored to shots, per-character casting, line-level reuse, Kokoro EN-only guard, single-key provider fallback & single-pass mux |

---

## Non-Negotiable Audio Rules

1. **Broadcast Loudness Target**: Master final mixes to **`-14 LUFS ±1`** with true peak **`<= -1 dBTP`** and tight speech dynamics (`LRA 2–5 LU`), verified via `ffmpeg -af ebur128`.
2. **Dry VO & Canonical Script Ground-Truth**: Export Dry VO (zero BGM) before forced alignment; trim silence gaps `> 0.3s` and always align ASR word timestamps against the canonical original script.
3. **SFX-Only Option**: For SaaS Launch & Vox Editorial cuts, prefer crisp frame-locked SFX without background music.
4. **Zero Post-DSP Tempo/Pitch Stretching on TTS VO**: NEVER apply `rubberband` or `atempo` to slow down or speed up synthesized voiceover — time-stretching introduces audible pitch/formant artifacts. Always regenerate natively via TTS pacing prompt / `cfg_value` at pure `1.0x` native rate.
5. **Anti-Doubling & Dual-Stem SFX Export**: Replace baked-in synthetic SFX instead of layering real SFX underneath them; preserve existing BGM/VO and export both the muxed MP4 and an isolated `*_sfx_track.wav` stem + cue report.
6. **Objective Audio Verification (Never Claim to Hear)**: Report measured `-14 LUFS`, true peak, onset frame alignment, and exact timestamps for human ear-check—never claim to have listened to the mix.
7. **Loop-Safe Micro-Fades & Built-In Vocal Stem Isolation**: On looping MP4 tracks, apply short, speech-safe micro-fades (`~60–120ms` fade-in at `t = 0` + `~150–250ms` fade-out to `0` at `t = dur`, without adding extra dead silence holds that double social-loop pauses) so IG/TikTok/browser seek pauses never chop loud audio abruptly. For buried reverb/backing-vocal alignment in full mixes, isolate vocals via built-in `torchaudio.pipelines.HDEMUCS_HIGH_MUSDB_PLUS` before `faster-whisper` / `MMS_FA` CTC forced alignment.
8. **Natural VO Direction (Anti-Robot, ID/EN) & Pause-Tightened `timing.json`**:
   - **Direct like an actor, not an adjective:** Replace vague tags (`"santai"`) with concrete delivery: who speaks to whom, tempo & pause length, quoted lines with emotion cues (surprise, soft laugh, whisper, firm), and phonetic pronunciation for foreign terms (e.g., `"AI"` → `"ei-ai"`). If a read feels stiff, **change the style prompt first — leave the script intact**.
   - **Provider formatting:** Keep **Google AI Studio** split cleanly into `STYLE` (1 director paragraph) + `NASKAH` (spoken language, 1 short sentence `<=14` words/line, zero emojis/parens). For **ElevenLabs v3/v4**, put inline English tags `[excited]`, `[curious]`, `[surprised]`, `[calm]`, `[laughs]`, `[sighs]`, `[whispers]`, `[softly]` right before the line (1 tag per 1–3 sentences; `...` for pauses; nudge Stability toward *Creative* if tags are ignored).
   - **Sample-before-bulk & pause sync:** Offer 3 short hook voice samples when choosing a new voice, then generate the full script in **one take** for voice consistency. Run `python -B scripts/prepare_voice_timing.py <raw.wav> <SHOTS.txt> --out-wav voiceover.wav --out-json timing.json` to tighten inter-shot gaps (`~0.42s`) / intra-shot gaps (`~0.20s`) via `silencedetect` DP alignment and emit `timing.json` at native `1.0x` rate **without** `atempo` stretching (respect Rule #4).

---

## Two-transmitter speech recovery

Check both channels across the full take before downmixing. If they are identical, inspect short overlapping speech windows for a moving peak in the real cepstrum. Compare against a dry excerpt. For a distinct drifting delayed copy, try a bounded causal cepstral inverse followed by local weighted prediction error filtering. Crossfade across the onset, preserve clean samples and retain the original. Compare level-matched excerpts at the transition and across the take, check length and clipping, and report peak changes as a diagnostic only. Keep recovered clips separate for listening and training selection.

## Quick Workflow

1. Copy [`templates/vo_style_and_ducking.json`](templates/vo_style_and_ducking.json) and confirm provider/voice sample before bulk generation.
2. Generate Dry VO at native `1.0x` rate (no `atempo` / `rubberband`), then run `scripts/prepare_voice_timing.py`.
3. Spot/layer non-doubled SFX (`earshot` / Openverse) and apply sidechain ducking + loop-safe micro-fades.
4. Normalize two-pass via `scripts/loudness.py` to `-14 LUFS ±1` and verify `TP <= -1 dBTP`.

## Top Pitfalls

- **Time-stretching TTS (`atempo` / `rubberband`):** Creates robotic artifacts; regenerate natively at `1.0x`.
- **Claiming to "hear" audio:** Report objective LUFS, true peak, and cue timestamps for human ear-check.
- **Layering real SFX over baked synthetic SFX:** Replace baked SFX to avoid doubling.
- **Abrupt loop cuts:** Add short speech-safe fade-in/out without extra dead silence holds.

## Example Prompt → Output

- *Prompt:* "Normalize `vo_mix.wav` to YouTube loudness and build pause-tightened `timing.json`."
- *Output:* `prepare_voice_timing.py` output (`voiceover.wav` + `timing.json`) and `loudness.py` report confirming `-14 LUFS ±1` and `TP <= -1 dBTP`.

## Mandatory Self-Audit & Revise-Before-Delivery Gate

Before delivering any audio track or muxed video:
1. Run `ffprobe` and `ffmpeg -af "ebur128=framelog=quiet"` to verify `AAC` stream integrity, `-14 LUFS ±1` integrated loudness, and zero clipping (`max_volume <= 0 dB`).
2. Confirm Dry VO has no music bleed and ducked BGM never masks spoken consonants; re-mix and re-verify if out of spec.

Optional support: [Trakteer](https://trakteer.id/triwahyu45) or [Saweria](https://saweria.co/triwahyu45).

## Mode Picker, Checkpoints & Preferences

- **Pick variant first (when unspecified):** Offer one compact numbered choice (e.g. voice/mood (`Indonesian Charon / Sulafat / ElevenLabs tags` or music genre preset) and loudness target) with a recommended default; skip asking if the user already specified it.
- **Stage checkpoints:** Pause briefly for an `"oke"` before expensive/irreversible steps (full render, CAD export, firmware flash, deploy, or publish) unless the user asked for full autopilot.
- **Save user taste:** After completing a run, note confirmed non-secret preferences/defaults (e.g. chosen style, language, chassis, voice) in `.agents/WORKSPACE_STATE.md` or local notes so future runs stay consistent.
- **End-of-task tag:** Close non-trivial tasks with one short tag: `Skill: SONIC` (or `Skill: SONIC (Updated)` if improved); explain details only when asked.

## Auto-Git (Mandatory for Code Projects)
- Auto `git init` + binary-safe `.gitignore` (`.wav`/`.mp3`/`.flac` stems, TTS caches, `.env*`) if missing, and create structured `git commit` (`feat:`/`fix:`/`chore:`) after every verified script/cue/preset iteration.

## Auto-Fix First

- **Auto-fix first:** When hitting solvable local blockers (GPU/WebGPU/headless fallback flags like `--use-angle=swiftshader`, Windows DPI `device_scale_factor=1`, `EPERM` lock retry, stale sync/lock drift, missing venv path), diagnose, fix, and verify automatically before reporting — never stop to ask back. (Still never bypass auth/anti-bot/security checks or run destructive/paid actions without consent.)

## Updates & Feedback (Optional)

- **Weekly update check (read-only):** At most every 7 days, run `python -B scripts/check_updates.py --quiet` (or `~/.config/arsenal/check_updates.py --quiet` when hub-installed; zero telemetry, never auto-overwrites; disable with `--disable`).
- **Private feedback (opt-in):** Missing/outdated `~/.config/arsenal/feedback.json` means **off**; never interrupt work or send raw prompts, transcripts, files, IDs, or telemetry. Only when the user explicitly reports a skill issue/improvement while opted in, run `python -B scripts/report_feedback.py --skill SONIC --kind correction|bug|feature|learning --title "..." --summary "..." [--fix "..."] --submit` (works standalone or via `~/.config/arsenal/report_feedback.py`; sends redacted summary to owner-only private inbox or local outbox; revoke with `--consent off`).
## Vlog SFX
Use `references/vlog-sfx-mixing.md`, `presets/sfx_trigger_matrix.json`, and `scripts/synth_vlog_sfx.py` for procedural cues and sync.
