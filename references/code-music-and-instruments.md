# Code-Based Music, Realistic Instruments & Clean Dark-Tension SFX

Create genuinely musical, frame-accurate background scores featuring real-sounding **guitar, bass, piano, and drums** — without a heavy DAW (no FL Studio/Ableton needed), zero harsh sine waves, and zero piercing treble hiss.

---

## 1. Engine Selection Matrix (Zero Heavy DAW)

| Engine | Best For | Stack / License | Notes |
| :--- | :--- | :--- | :--- |
| **`music-production` (`owoevan-dev/music-skill`, Local MIT Skill)** | Full studio-quality multi-instrument scores (CC0 pianos, real electric guitars, Bass YR, Big Rusty Drums, 31 banks + Surge XT 3,008 patches + automated `review`/`analyze`/`compare` + per-part stem cache) | Local third-party MIT skill (`music-production`, runtime kept in a user cache dir outside git; never push to `triwahyu45/*`) | **Preferred default** for full-band/orchestral/cinematic original scores. Composes readable Python/MIDI scores, renders offline on CPU, mixes through buses/reverbs/sidechain, outputs WAV/MP3/MIDI/stems/game loops. Sister SFX skill: `owoevan-dev/sfx-skill`. |
| **FluidSynth + GM SF2 (Fast Lightweight Path)** | Quick frame-accurate multi-stem sketches (exact drops, silence gaps, error pockets) | `FluidSynth/fluidsynth` (LGPL-2.1, portable ~2.7 MB Win64) + `GeneralUser-GS.sf2` (~32 MB, free commercial music output) + Python `mido` | Renders 45–60s multi-stem 48 kHz WAVs in ~1–2 s on CPU with zero GPU/VRAM load. Keep `.sf2` in a local user cache dir (never commit raw `.sf2` to git). |
| **SpessaSynth / WebAudioFont + Tone.js** | Browser-native live previews or `OfflineAudioContext` rendering via headless Chromium/Playwright | `Tonejs/Tone.js` (MIT), `spessasus/SpessaSynth` (Apache-2.0), `gleitz/midi-js-soundfonts` (MIT), `surikov/webaudiofont` (GPL-3.0, data MIT) | Zero native binary install; multi-sample SF2/MP3 instrument banks. Slightly slower offline render (~8–15 s) than FluidSynth. |
| **Multi-Velocity Lossless Sample Engine (Browser Concert Piano)** | Concert-grade solo piano / acoustic showcase players synced to WebGL | Lossless 16-bit FLAC banks (e.g. Accurate-Salamander V6.3, 16 velocity layers) + Web Audio | Add per-key tuning, 3-layer sympathetic string release resonance, and soft key/pedal mechanics noise (pattern popularized by local-first 3D MIDI players like OpenPiano). |
| **Strudel** | Live-coding pattern sketches & tech-reel visuals | `tidalcycles/strudel` (AGPL-3.0) | Browser live-coding pattern engine; great when screen-recording the code itself. |
| **ACE-Step 1.5** | Freeform AI instrumental beds when exact beat-locked cut points aren't required | `ACE-Music/ACE-Step-1.5` (MIT, <4 GB VRAM w/ CPU offload) | Use `[Instrumental]` in lyrics box + explicit band prompt (guitar/bass/drums). Harder to lock exact millisecond silence drops or pockets without post-chopping. |
| **Python DSP Fallback (`numpy`/`scipy`)** | Custom SFX, sidechain ducking, amp/cab filtering, room IR reverb, loop-safe mastering | Built-in `numpy`, `scipy`, `soundfile` | Pair with SF2 stems; avoid pure sine/square melodies for primary music. |

---

## 2. Portable FluidSynth + SF2 Per-Stem Workflow

Always render **separate instrument stems** (one MIDI file per stem, soloed) so Python can apply dedicated EQ, amp saturation, kick-to-bass sidechain ducking, stereo width, and frame-locked automation pockets:

```text
fluidsynth -ni -q -g 0.65 -r 48000 -O float -F stem.wav soundfont.sf2 stem.mid
```

Keep portable binaries and `.sf2` banks in a local user cache folder outside git repositories (never commit raw `.sf2` files inside skill or project repos).

---

## 3. Realistic Instrument Recipes (GM Programs + Post-FX)

Avoid robotic MIDI playback by combining **humanized timing, velocity curves, strum offsets, and stem-specific filtering**:

### A. Electric & Acoustic Guitar
- **GM Programs:** `25` Steel Acoustic, `27` Clean Electric, `28` Palm-Muted Electric, `29` Overdriven Guitar, `30` Distortion Guitar.
- **Humanization:** Vary velocity `65–112` (accent downbeats, soften off-beats); stagger chord notes by **`8–22 ms`** (alternate down/up strum offsets); add subtle pitch bend (`±1–2` semitones) for slide entries.
- **Post-FX Chain:**
  - High-pass at **`100 Hz`** (never muddy the bass).
  - Cab-style low-pass at **`4.8–5.5 kHz`** (removes fizzy digital highs immediately).
  - Gentle soft-clip drive (`np.tanh(drive * sig) / drive` with `drive` ~`1.3–1.8` on overdrive/dist stems).
  - Subtle stereo Haas/slap delay (`14–22 ms`) or short room IR (`12–18%` wet) for width.

### B. Bass (Fingered / Picked)
- **GM Programs:** `33` Fingered Bass, `34` Picked Bass (optional subtle `38` Synth Bass layer one octave below during climax drops).
- **Post-FX Chain:**
  - High-pass at **`32 Hz`**, subtle pluck presence boost around `180–250 Hz`, low-pass at **`1.8 kHz`**.
  - **Mono below `120 Hz`** (use M/S split: sum L+R below 120 Hz) for phone-speaker & club solidity.
  - **Kick-to-bass sidechain duck:** `-3` to `-5 dB` dip triggered from kick stem envelope (`6 ms` attack, `90–110 ms` release).

### C. Piano (Dark Felt / Cinematic Grand)
- **GM Program:** `0` Acoustic Grand Piano.
- **Performance:** Keep velocities **`52–96`** (maxing velocity `127` triggers harsh metallic hammers); use sustain pedal (`CC64 = 127` / `0` re-pedaled cleanly on every chord change).
- **Post-FX Chain:** Low-pass at **`4.5–6.0 kHz`** for a warm felt/cinematic tone; short dark hall IR reverb (`15–20%` wet); gentle stereo spread.

### D. Drums (GM Channel 10 / 0-indexed `9`)
- **Core Notes:** Kick `36`, Snare `38`/`40` (layer ghost hits at vel `38–55`), Side-stick/Rim `37`, Closed Hat `42`, Open Hat `46`, Crash `49` (only on section drops), Toms `45`/`47`/`50`.
- **Humanization:** Offset hats/ghost snares `±5–8 ms` with alternating velocities (`45–95`); avoid identical machine-gun 16ths.
- **Post-FX Chain:** High-pass drum bus subtly at `30 Hz`; **roll off highs gently above `9.5 kHz`** to prevent listener fatigue on earbuds; parallel subtle saturation on snare/kick for punch.

---

## 4. Clean Low-Bass Futuristic SFX (Zero Treble Hiss)

Strict mix hierarchy for narrated vertical reels: **`VO > BGM > SFX`** (target SFX global RMS **`4–6 dB` below BGM RMS**, except intentional hero cues inside a BGM pocket).

1. **Deep Bass Whoosh (No Harsh "Wess-Wess" Hiss):**
   - Source **brown/pink-tilted noise** (never raw white noise) layered with a sub-sine pitch sweep (`58 -> 138 -> 52 Hz`).
   - Band-pass noise strictly inside **`85–620 Hz`** and low-pass final whoosh at **`<= 750–1,200 Hz`**.
   - Shape with a smooth cosine/sine bell envelope (`sin(pi * t / dur) ** 1.45`).
2. **Tight Sub Impact:**
   - Pitch-dropping sine (`98 -> 36 Hz`, fast `exp(-t * 16)`) + soft 2nd harmonic + gentle `tanh` saturation; low-pass at **`320 Hz`**.
3. **Warm HUD Telemetry Tap:**
   - Short `35–65 ms` sine + muted 3rd harmonic (or 2:1 FM with modulation index `< 0.6`), downward pitch flick, low-pass at **`1.3–2.6 kHz`**, `>= 4 ms` soft attack.
4. **Sleek Wrong / Reject Error Chime (e.g. Red `X` Slash):**
   - Double descending warm tone (e.g. `E4->D4`, gap `45 ms`, `B3->F#3` or minor-2nd/tritone woody pair) + soft sub thump (`85 Hz`), low-pass at **`1.45–2.2 kHz`**.
   - Carve a **brief BGM pocket (`-8` to `-13 dB` dip for `~0.4–0.6 s`)** right around the hit so it reads unmistakable without painful treble volume.
5. **Story Silence Drop:**
   - Hard-duck BGM (`-28` to `-34 dB`) with `25–35 ms` cosine fade-out/re-entry for comedic or dramatic reveal words.

---

## 5. Arrangement & Loop-Safe Mastering Pattern for Vertical Tech Reels

- **Section-Locked Arrangement (Zero Generic Looping):**
  - *Hook (0–3 s):* sparse dark piano + pulsing fingered bass + muted guitar 8ths.
  - *Setup:* lock drums + clean/acoustic guitar arpeggio.
  - *Dramatic Drop / Mistake:* mute BGM briefly -> restrained piano/bass -> brief BGM pocket for wrong chime.
  - *Payoff / Reveal:* full band (overdriven guitar power chords + soaring piano + punchy drums + subtle crash).
  - *Audit / Tension:* drop back to palm-muted guitar riff + syncopated bass + rim groove.
  - *Calm Resolution -> Loop Handoff:* strip to warm felt piano + clean guitar sustain during calm visuals, then swell low bass/pedal note into the final transition before looping to `0.0 s`.
- **Vocal Pocket Carving:** Cut BGM around **`2.0–3.2 kHz` by `-3` to `-4 dB`** and apply gentle sidechain ducking against Dry VO (`ratio 1.8–2.4`, slow release `180–240 ms`) so spoken consonants stay crisp.
- **Speech-Safe Loop Fades:** Apply full **`110 ms` fade-in / `250–260 ms` fade-out** on the **BGM and SFX beds** first; fade the summed master only inside the measured silent speech handles before the first syllable and after the last syllable (forcing exact `0.0` samples on the outer `>= 10 ms` edges without chopping speech onset or tail).
- **Final Spec Gate:** Two-pass `loudnorm` to **`-14.0 LUFS ±1`**, **`TP <= -1.0 dBTP`**, `0` clipped samples, exact sample count matching `frames * (sr / fps)`.

---

## 6. Verified Anti-Hiss CC0 Band Remix & Story-Breath Rules

- **CC0 Distorted Electric Guitar (`fsbs_dist1`/`fsbs_dist2`) Anti-Hiss Cab:** Raw samples can sound fizzy in earbuds. Shape every distorted guitar stem with `highpass=f=95`, warm body boost (`+4 dB @ 175 Hz`), presence cut (`-4 dB @ 2.75 kHz`), and **dual low-pass cab filtering** (`lowpass=f=2950:p=2,lowpass=f=3350:p=2`).
- **CC0 Rock Drums (`rusty`) Kick Punch & Cymbal Tame:** Boost kick body (`+5 dB @ 68 Hz`, `+2 dB @ 118 Hz`) for warm *dum-dum* weight, tame harsh cymbal fizz with a treble shelf (`-6.5 dB @ 4.2 kHz`) + `lowpass=f=7600:p=2`.
- **Picked Bass (`bass_pick`) Warmth:** Boost `+4 dB @ 85 Hz` (`+2.5 dB @ 155 Hz`), `lowpass=f=1350:p=2`, and sum **mono below `120 Hz`**.
- **Gentle Story-Breath (No Abrupt Mid-Speech Mute):** During dramatic narration transitions, prefer a soft **`-3.5` to `-6 dB` cosine dip** bridged by a warm ringing chord/pad instead of hard `-30` to `-50 dB` dead drops that sound like an accidental mute. Keep `sfx` strictly below `bgm` (`~5 dB` quieter RMS) and low-pass brown/pink whooshes (`<= 700–1,200 Hz`, never raw white noise).
- **`music-production` Config & Style Tip:** Pass `--config <local-config.studio.json>` (or set `$MUSIC_SKILL_CONFIG`) and use only valid style-map IDs (e.g., `rock/classic-hard`, not `rock/hard_rock`). Keep `clock.tail_seconds` generous when rendering standalone tracks, or trim/fade strictly inside silent speech handles when locking to video.
