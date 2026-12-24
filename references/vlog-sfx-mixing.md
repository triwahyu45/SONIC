# Vlog SFX, Auto-Ducking & Mixing

Relative loudness, sample-accurate SFX placement, FFmpeg sidechain BGM ducking, and master verification for vlog mixes. Machine-readable values live in `presets/sfx_trigger_matrix.json`; procedural patches are synthesized by `scripts/synth_vlog_sfx.py` (48 kHz stereo 16-bit PCM, peak about -2.44 dBFS, clean fades).

## Relative Loudness Guide

Measure everything relative to the dry VO active RMS (or LUFS for the master). `rel_db_to_vo` in the matrix means: SFX active-region RMS = VO active-region RMS + `rel_db_to_vo` dB.

| Stem / role | Target level | Notes |
|---|---|---|
| VO / narration | -16 to -14 LUFS nominal | Speech reference; export dry before BGM; keep peak headroom |
| BGM under speech | 18-22 dB below VO RMS | Sidechain duck adds 4-8 dB reduction while VO is active |
| BGM in VO pauses | 10-12 dB below VO RMS | Restore bed in gaps (e.g. 3.2s VO-silent gap); never jump above VO |
| SFX: whoosh | 16-12 dB below VO (default -14) | Lead transitions by -100ms; soft/fast sweeps |
| SFX: pop | 13-9 dB below VO (default -11) | Keyword/card pop-ins, crisp transient |
| SFX: UI | 16-12 dB below VO (default -15; chime -10) | Clicks and HUD ticks stay under speech; chime may accent payoff |
| SFX: comedy | 12-8 dB below VO (default -9) | Boing/scratch/buzz can sit closer to VO but never clip |
| SFX: paper | 15-11 dB below VO (default -13) | Crinkle bursts; crisp but dry |
| SFX: riser | 15-10 dB below VO (default -12) | Start -1000ms before the reveal; swell builds into the cut |
| SFX: impact | 10-6 dB below VO (default -8) | Sub bass hit on milestone; keep headroom for limiter |
| SFX: foley | 13-9 dB below VO (default -11) | Scribble/pencil texture under graphics |
| Broadcast master | -14.0 LUFS integrated | Accept -14.5 to -13.5 LUFS; true peak <= -1.5 dBTP; zero clipping |

Master filter chain used by this pack: `loudnorm=I=-14.0:TP=-2.0:LRA=7:linear=false,alimiter=limit=0.77:attack=3:release=40:level=false`. The limiter ceiling 0.77 is about -2.27 dBFS, leaving ~0.7 dB margin for AAC true-peak overshoot.

## Ready-to-Run FFmpeg Commands

Duck BGM with VO as sidechain (main input 0 = BGM, sidechain input 1 = VO):

```sh
ffmpeg -y -i bgm_raw.wav -i vo_stem.wav \
  -filter_complex "[0:a][1:a]sidechaincompress=threshold=0.015:ratio=8:attack=25:release=320:makeup=1[out]" \
  -map "[out]" -ar 48000 -ac 2 -c:a pcm_s16le bgm_ducked.wav
```

Full mix: VO + ducked BGM + SFX stem, mastered and limited:

```sh
ffmpeg -y -i vo_stem.wav -i bgm_raw.wav -i sfx_stem.wav \
  -filter_complex "[1:a][0:a]sidechaincompress=threshold=0.015:ratio=8:attack=25:release=320:makeup=1[bgmduck]; \
    [0:a][bgmduck][2:a]amix=inputs=3:normalize=0:dropout_transition=0[mix]; \
    [mix]loudnorm=I=-14.0:TP=-2.0:LRA=7:linear=false,alimiter=limit=0.77:attack=3:release=40:level=false[out]" \
  -map "[out]" -ar 48000 -ac 2 -c:a pcm_s16le final_audio.wav
```

Remux into an existing 1080p30 H.264 video without re-encoding video (write to a temp file in the same folder, then replace atomically):

```sh
ffmpeg -y -i video_only.mp4 -i final_audio.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 \
  -movflags +faststart out.tmp.mp4 && mv out.tmp.mp4 Demo_Style_Absorption.mp4
```

On Windows PowerShell use `Move-Item -Force out.tmp.mp4 Demo_Style_Absorption.mp4`.

## timing.json -> sfx_trigger_matrix.json Auto-Placement

Placement rule: `start_sample = int(round(scheduled_sec * 48000))`, where `scheduled_sec = round(t + offset_ms / 1000, 4)` (or use the `scheduled_sec` already computed in `demo_timing.json`). Scale each patch so its active-region RMS is VO active RMS + `rel_db_to_vo` dB. This is sample-accurate and keeps all cues deterministic.

```python
import json, wave
from pathlib import Path
import numpy as np

SR = 48000
MATRIX = Path("sfx_trigger_matrix.json")
TIMING = Path("timing.json")
matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
timing = json.loads(TIMING.read_text(encoding="utf-8"))

def read_wav(path):
    with wave.open(str(path), "rb") as w:
        if w.getframerate() != SR:
            raise ValueError("expected 48 kHz: " + str(path))
        ch = w.getnchannels()
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0
    if ch == 1:
        raw = np.repeat(raw, 2)
    return raw.reshape(-1, 2).T

def write_wav(path, stereo):
    pcm = np.clip(np.round(stereo.T * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

def load_patch(patch, spec):
    p = Path(spec["vault_path"])
    if not p.exists():
        p = Path("sfx") / (patch + ".wav")
    return read_wav(p)

vo = read_wav("vo_stem.wav")
duration = float(timing["duration"])
n_total = int(round(duration * SR))
vo = vo[:, :n_total]
if vo.shape[1] < n_total:
    vo = np.pad(vo, ((0, 0), (0, n_total - vo.shape[1])))
active_vo = np.max(np.abs(vo), axis=0) > 0.006
vo_rms = float(np.sqrt(np.mean(vo[:, active_vo] ** 2))) if np.any(active_vo) else 0.05

stem = np.zeros((2, n_total), dtype=np.float64)
for beat in timing["beats"]:
    patch = beat["patch"]
    spec = matrix["patches"][patch]
    sfx = load_patch(patch, spec)
    active = np.max(np.abs(sfx), axis=0) > 1e-4
    cur_rms = float(np.sqrt(np.mean(sfx[:, active] ** 2)))
    target_rms = vo_rms * (10.0 ** (spec["rel_db_to_vo"] / 20.0))
    sfx = sfx * (target_rms / max(cur_rms, 1e-9))
    scheduled = beat.get("scheduled_sec", round(beat["t"] + spec["offset_ms"] / 1000.0, 4))
    start = int(round(scheduled * SR))
    end = min(n_total, start + sfx.shape[1])
    if start < n_total and end > start:
        stem[:, start:end] += sfx[:, :end - start]
peak = float(np.max(np.abs(stem)))
if peak > 0.98:
    stem *= 0.98 / peak
write_wav("sfx_stem.wav", stem)
```

FFmpeg `adelay` alternative (sample suffix `S`; note `all=1` applies the delay to both stereo channels):

```sh
ffmpeg -y -i whoosh_soft.wav -i pop_bubble.wav -i boing_comedy.wav \
  -filter_complex "[0:a]volume=-14dB,adelay=148800S:all=1[a]; \
    [1:a]volume=-11dB,adelay=14400S:all=1[b]; \
    [2:a]volume=-9dB,adelay=69600S:all=1[c]; \
    [a][b][c]amix=inputs=3:normalize=0:dropout_transition=0[sfx]" \
  -map "[sfx]" -ar 48000 -ac 2 -c:a pcm_s16le sfx_stem.wav
```

Placement guide:
- Transitions/whooshes: `offset_ms` -100 (3 frames at 30fps), scheduled before the visual cut.
- Riser: `offset_ms` -1000 (30 frames at 30fps), scheduled before the reveal.
- Paper flip/card reveal: `offset_ms` -33 (1 frame) when the visual flips on the next beat.
- Pops, clicks, impacts, scribble: `offset_ms` 0, locked to the visual event.

## Local SFX Vault Taxonomy

```text
sfx/
  whoosh/   whoosh_soft.wav, whoosh_fast.wav
  pop/      pop_bubble.wav
  ui/       ui_click.wav, chime_success.wav, wrong_buzz.wav
  comedy/   boing_comedy.wav, record_scratch.wav
  paper/    paper_flip.wav
  riser/    riser_tension.wav
  impact/   bass_hit.wav
  foley/    scribble_pencil.wav
```

`presets/sfx_trigger_matrix.json` maps every patch to its category folder (`vault_path`) and relative level. Running `python -B scripts/synth_vlog_sfx.py --out-dir sfx` writes flat `<patch>.wav` files; organize them into category folders using `vault_path` (or keep flat and let the loader fall back to `sfx/<patch>.wav`). Keep 48 kHz stereo 16-bit WAVs and never hardcode per-event gain outside the matrix.

## Objective QA Checks

```sh
ffprobe -v error -show_entries format=duration,size:stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels -of json output.mp4
ffmpeg -hide_banner -nostats -i output.mp4 -filter_complex ebur128=peak=true -f null - 2>&1
```

Acceptance gates:
- Integrated loudness -14.5 to -13.5 LUFS; true peak <= -1.5 dBTP; no clipped samples (`max_volume <= 0 dB`).
- SFX sync: for every cue, measured onset in `sfx_stem.wav` within 40ms of `scheduled_sec`.
- BGM ducking: RMS during VO-active windows (0.8-3.2s and 7.2-9.8s) is at least 4.0 dB lower than RMS during the VO-silent gap (4.2-6.2s).
- VO stem has zero bleed in the declared 3.2s gap (3.6-6.8s) and clean clip fades at each VO segment boundary.
