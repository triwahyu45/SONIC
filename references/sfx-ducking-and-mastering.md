# Audio Ducking, Free SFX & Broadcast Loudness Mastering

Professional audio engineering for code-rendered videos, reels, and explainers.

---

## 1. VO-Dominant BGM Ducking & SFX Gain Staging with FFmpeg

Keep the voiceover unmistakably dominant in front of BGM and SFX by pre-leveling Dry VO (`-14 LUFS`), boosting VO presence (`volume=1.25`), dropping BGM to **`volume=0.075` (~`-22.5 dB`)** with `sidechaincompress`, and keeping SFX subtle (`-17` to `-13 dB` for UI/whoosh/pop/clock, `-10 dB` for hero impacts, `-24 dB` for ambient water/room beds):

```bash
ffmpeg -y \
  -i vo_dry.wav \
  -i bgm.wav \
  -i sfx_track.wav \
  -filter_complex \
  "[0:a]volume=1.25,asplit=2[vo1][vo2]; \
   [1:a]volume=0.075[bgm_v]; \
   [bgm_v][vo1]sidechaincompress=threshold=0.02:ratio=5:attack=20:release=280[bgm_duck]; \
   [vo2][bgm_duck][2:a]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=5[out]" \
  -map "[out]" -ar 48000 -c:a aac -b:a 192k master_audio.m4a
```

---

## 2. Generating High-Energy Procedural BGM (Python / NumPy)

Generate electronic driving beats, basslines, and synth arpeggios directly using NumPy without external music files:

```python
import numpy as np
import scipy.io.wavfile as wav

sr = 44100
duration = 30.0
t = np.linspace(0, duration, int(sr * duration), endpoint=False)

# Kick beat at 128 BPM
bpm = 128
beat_period = 60.0 / bpm
kick_trigger = (t % beat_period) < 0.12
kick = np.sin(2 * np.pi * 55 * np.exp(-t % beat_period * 20)) * kick_trigger

# Hi-hat on eighth notes
hat_trigger = (t % (beat_period / 2)) < 0.04
hat = (np.random.rand(len(t)) * 2 - 1) * hat_trigger * 0.15

# Synthwave Bassline
bass_freq = 110 # A2
bass = 0.2 * np.sin(2 * np.pi * bass_freq * t) * (0.5 + 0.5 * np.sin(2 * np.pi * (bpm/120) * t))

mix = kick * 0.4 + hat * 0.2 + bass * 0.3
wav.write("synth_bgm.wav", sr, (mix * 32767).astype(np.int16))
```

---

## 3. Free Zero-Key Audio & SFX Stack (`earshot`, `opus-sound-layer`, `Openverse`)

Prefer real acoustic SFX and CC0/CC-licensed recordings over pure sine synthesis whenever an authentic foley, UI click, whoosh, or ambient bed is needed:

1. **`earshot` MCP (`Leonxlnx/earshot`, MIT)** — Local audio design & foley studio (922 procedural sound designs, 252 film SFX bank, 20 MCP tools).
   - Generate a full batch of WAV SFX in one CLI call via `earshot make --spec sfx_spec.json -o ./sfx` (avoid stale `earshot search`/`render` subcommands), or single sound via `earshot make "<description>" -o out.wav`.
   - Use for UI clicks, cinematic risers/whooshes, mechanical impacts, and acoustic stingers with zero cloud API keys.
2. **`opus-sound-layer` (`Bodila51/opus-sound-layer`, MIT)** — 1,139 CC0 public-domain field recordings & foley layers ready for commercial use without attribution.
3. **Openverse Audio API (`api.openverse.org`)** — 5.2M+ Creative Commons audio tracks & SFX with **zero API key required**:
   ```bash
   # SFX-only trick: most Openverse audio is music/field recordings; pin source=freesound & license=cc0
   curl -s "https://api.openverse.org/v1/audio/?q=whoosh&source=freesound&license=cc0&page_size=5"
   ```
   - Filter **`source=freesound&license=cc0`** (free, no credit required) for actual sound effects rather than music/field recordings (use `license_type=commercial` when CC-BY attribution is acceptable), and inspect `results[].url` + `results[].license` before downloading and muxing with Section 1 FFmpeg ducking.
4. **`sfxwright` (free Claude Code plugin)** — alternative shot-list → frame-pinned sound-list + frame-sync verifier alongside Section 5 `Real SFX` (`Clipwing/skills`).

---

## 4. Broadcast Loudness Mastering & Verification (`-14 LUFS`)

Normalize final narration/video audio to social-broadcast standard (`-14 LUFS`, `-1.0 dBTP` ceiling) and verify with `ebur128`:

```bash
# Normalize to -14 LUFS, -1.0 dBTP true peak, LRA 4 LU
ffmpeg -y -i master_audio.wav -af "loudnorm=I=-14:TP=-1.0:LRA=4" -ar 48000 -c:a aac -b:a 192k master_norm.m4a

# Verify integrated loudness (I:)
ffmpeg -hide_banner -i master_norm.m4a -af "ebur128=framelog=quiet" -f null -
```

---

## 5. Real SFX Frame-Accurate Spotting, Placement & Anti-Doubling (`Clipwing/skills`)

Pair **Openverse** + **`opus-sound-layer`** (real recordings) with **Real SFX** spotting and **`earshot`** (custom fallback only when no recording fits) so motion graphics and UI animations sound like human-cut film audio rather than toy synth beeps:

- **3-Source Cue Spotting**:
  1. **Project Cue List / Audio Script**: Parse `docs/cues.json`, `scripts/cues.json`, or Remotion/HyperFrames cue timings directly.
  2. **Screen Recordings**: Detect UI event regions (clicks, typing bursts, toasts, scrolls) and snap subtle CC0 UI cues (`uisfx` / mechanical clicks) to exact onset frames.
  3. **Silent / Soft-Colored Animations**: Automated motion detectors miss subtle UI moves—extract a `0.1s`-step contact sheet around transitions and write an explicit typed cue list (`whoosh`, `hit`, `pop`, `click`, `riser`, `chime`, `foley`).
- **Anti-Doubling Rule**: Strip or replace baked-in synthetic placeholder audio before placing real SFX—never layer real SFX underneath old toy beeps.
- **Dual-Deliverable Export + BGM/VO Preservation**: Keep existing music/voice with voice-safe ducking and export both the final muxed `.mp4` (`-14 LUFS`, `-1.0 dBTP`) AND an isolated `*_sfx_track.wav` stem + cue report (`timestamp, frame, cue_type, source_file, gain_db`).
- **SFX-Only Motion Polish**: For clips with no BGM or VO, add a low-level real ambient **bed** (`-32` to `-28 LUFS` room tone) plus subtle micro-texture foley in dead-air gaps. If no real sound fits a moment, leave it silent and report the gap.
- **Frame-Accurate Placement (`adelay`)**: Convert target frame to milliseconds (`delay_ms = round(frame / fps * 1000)`), place each cue with `adelay=<ms>:all=1` + `volume=<dB>` in an FFmpeg filter script, `asplit` the SFX stem before mixing with original audio, and normalize to `-14 LUFS`.
- **Phrase-Motivated Impact Spotting (Anti-Beat-Spam)**: Place hero impacts/stingers on genuine vocal peaks, snare drops, or scene transitions (~8–12 accents per 35–40s edit) instead of spamming hits on every quarter-note kick.
- **Honest "Agent Cannot Hear" Gate**: Never claim to have listened to a mix—report measured LUFS, true peak, onset frame alignment, doubling checks, and 3–5 hero cue timestamps for a fast human ear-check.

---

## 6. Pro Reels/Shorts VO-to-BGM Calibration, Vocal Pocket EQ & Lossless Re-Mux

- **Auto-Calibrated 10.5–11.5 dB VO-to-BGM Separation**: Never guess BGM gain blindly. Measure `VO_LUFS` and post-EQ `BGM_LUFS` with `ebur128`, then compute exact `gain_db = (vo_lufs - 10.5) - bgm_eq_lufs` so narration sits 10.5–11.5 dB above music on phone speakers.
- **Vocal Pocket EQ on BGM (Works Even with Official Vocal Tracks)**: Apply `equalizer=f=2200:t=q:w=1.2:g=-4.0,equalizer=f=900:t=q:w=1.4:g=-2.0` to the BGM stem before mixing. Bass and beat stay full and punchy while the human vocal band stays clear.
- **Whisper-Thin Ducking (~1 dB Breathing, Zero Pumping)**: When gentle ducking is desired on `-14 LUFS` VO, avoid low thresholds (`0.04–0.06` pumps continuously). Use `sidechaincompress=threshold=0.22:ratio=1.20:knee=6:attack=40:release=420` (or omit `sidechaincompress` for a flat mix).
- **Lossless Audio-Only Video Re-Mux (~2s)**: When iterating BGM, ducking, or SFX on an already-rendered MP4, never re-render video frames—remux losslessly:
  ```bash
  ffmpeg -y -i video.mp4 -i master_audio.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest out.mp4
  ```
- **Headless Music Taste & Viral Chorus Timestamp Discovery**:
  - Public Spotify playlist tracklist without login: fetch `https://open.spotify.com/embed/playlist/<id>` and parse `<script id="__NEXT_DATA__">` (`props.pageProps.state.data.entity.trackList`).
  - Exact viral chorus start timestamp on YouTube: run `yt-dlp --write-auto-sub --write-sub --sub-lang en --skip-download <url>` and grep the hook lyric in the `.vtt` file.
- **FFmpeg `-ss` Before `-i` + `volumedetect` Gate (Zero Silent-Fade Bug)**: Never place `-ss` after `-i` when using `afade=t=out:st=...` — output seeking retains source PTS (`54s > 11.5s`) and mutes the entire clip to `-91 dB` silence. Always put `-ss` BEFORE `-i` (or prepend `asetpts=PTS-STARTPTS`) and verify `mean_volume > -25 dB` via `volumedetect`.
- **Kenney.nl CC0 Starter Packs, Leading Silence Trim & 4-Slot Short-Form SFX Map**: Grab zero-copyright CC0 packs from `kenney.nl` (`UI Audio`, `Interface Sounds`, `Impact Sounds`) for crisp everyday motion graphics. Always **trim leading silence** immediately before the first waveform transient so SFX hits never fire late behind visuals. Default short-form 4-slot map: **`Whoosh`** (scene/camera cuts), **`Pop`** (UI cards/text/stickers), **`Click/Tick`** (lists/buttons/counters), and **`Impact`** (big reveals), mixed **`-10` to `-14 dB` (sweet spot `-12 dB`)** below VO peak.

---

## 7. Peak-Aligned, Tail-Trimmed SFX & Underwater *Mendem* Loops (Anti-Lag / Anti-Bleed)

- **Measure MP4 Cuts & SFX Peak First (Never Guess `cut - 0.38s`):** Stock transition packs frequently peak `0.4–1.8 s` into the file and carry `11–16 s` trailing rumble that bleeds across subsequent shots. Detect exact visual cuts directly from the rendered MP4 (`gray frame MAD > 12`), locate each SFX clip's true 10 ms RMS peak, normalize peak to `0.90`, trim to `[peak - pre_s, peak + post_s]` (`<= 1.0–1.8 s` total) with smooth fade-in (`60 ms`) and fade-out (`280 ms`), and shift start time so **`sfx_peak === exact_visual_cut_s`**.
- **Audible Underwater *Mendem* Curves (Zero Dead-Air Intros):** For deep cinematic contrast, apply zero-phase `~500 Hz` low-pass blending (`muf = 0.82–0.90`) on intro builds, brief pre-impact inhales, macro sensor dives, and logo outros — snapping crystal open on drops/reveals. Avoid aggressive `360 Hz` + heavy gain cuts over already-quiet pre-chorus stems (prevents dead silence before the drop); use tight silent loop edges (`80 ms` head / `120 ms` tail) and 2-pass `loudnorm` (`I=-14:TP=-1.5`).
- **Hardware / Dark-Tech Foley Discipline:** Avoid cheesy UI notification chimes (`chime_ok`, typing) on robotics/engineering reveals — keep ~10–12 clean, uncluttered mechanical cues (`Klick`, `gate_slam`, `impact_boom`, trimmed swooshes) locked 1:1 to real cuts and logo lock frames.
