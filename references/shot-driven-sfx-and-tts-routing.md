# Shot-Driven SFX Mapping, Voice Casting & TTS Failover

Production audio rules for multi-shot animated shorts and recurring character series (clean-room engineering patterns).

---

## 1. Shot-Driven Sound Design (Never Voice-and-Taps Only)
Assign concrete sounds directly to **visible events** rather than generic UI clicks:
- **Foley Sync:** footsteps locked to exact **foot-contact frame** (not start of walk cycle), hammer strikes, squeaky doors, liquid pours, cloth rustles, punchline hits.
- **Environmental Bed:** continuous ambience matched to location & weather (night crickets/frogs, wind in trees, indoor room tone, drizzle/rain/storm drips & splashes).
- **Timing-Bound Cues:** attach every SFX cue to its owning **shot/event anchor**, not a brittle raw second offset, so cues move automatically when dialogue or scene pacing changes.
- **Duplicate Simultaneous Hits:** allow two identical SFX triggers on the exact same timestamp (e.g., two impacts) with slight gain/pan separation — never silently drop duplicates.
- **End-of-Track Clamp:** trim or drop any SFX scheduled past `total_duration` before building the FFmpeg filter graph so one stray cue never silences the entire soundtrack.
- **Silent Beats:** honor full silent-shot durations between tight lines — never compress/slow neighboring dialogue to "fill" an intentional beat.

---

## 2. Per-Character Casting & Incremental Re-Recording
- **Character Voices Table:** bind each recurring character to one locked voice ID + preview sample so multi-episode series keep consistent casting.
- **Line-Level Reuse:** when a script edit touches 2 lines out of 20, re-record **only those 2 lines** and match integrated loudness/room tone to adjacent lines — saves quota and preserves approved takes.
- **Default Lean Mix:** start new story/explainer episodes **without music** unless requested; prioritize voice clarity over ambience and SFX.
- **Single-Pass Final Mux:** encode final output audio **once straight from the master mix** (`-14 LUFS ±1`, `TP <= -1 dBTP`). Re-encoding intermediate mixes noticeably lowers vertical `9:16` export loudness.

---

## 3. TTS Provider Constraints & Provider Fallback
- **Offline English vs Multilingual:** local **Kokoro TTS** is fast, free, and offline — **English only** (block accidental selection for non-English scripts!). Use **Gemini TTS** (100+ languages), **ElevenLabs**, or local/custom OpenAI-compatible voice APIs for Indonesian and multilingual narration.
- **Pre-Synthesis Cost / Token Gate:** always display estimated runtime/characters/cost **before** generating paid TTS; fail gracefully with zero silent billing on empty/failed takes.
- **Ordered Provider Fallback & Quota Messages:** use **1 official API key per provider** (never rotate multiple keys to bypass rate limits). Configure clean fallback across distinct providers (e.g., Gemini TTS → local Kokoro/Edge-TTS); when a provider hits quota, print a clear credit/limit message instead of cryptic HTTP codes.
- **Space-Efficient Storage:** store approved stems cleanly compressed (e.g., lossless FLAC or high-bitrate Opus/AAC for archives instead of giant redundant uncompressed intermediates) while keeping a clean dry VO master during active mixing.
