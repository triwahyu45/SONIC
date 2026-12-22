# World Instruments, Orchestra & Authentic Hybrid Instrument Atlas

Guide to scoring authentic **orchestral, regional, and cross-cultural hybrid music** using **100% free/open-source local engines** (`music-production` / `owoevan-dev/music-skill`, `sfizz`, `FluidSynth`, Surge XT, and Python DSP) — zero paid VSTs, zero black-box AI audio slop.

---

## 1. Verified Free & Open-Source Sample / Engine Stack

| Repository / Engine | License | Best For |
| :--- | :--- | :--- |
| **`owoevan-dev/music-skill`** (`music-production`) | MIT (31 CC0 / free banks) | Primary note-by-note composition engine: pianos, **VSCO-2-CE** full orchestra, **Iowa MIS** brass/winds/strings/perc/guitar, **Erhu**, **Dan Tranh**, **Steel Drum**, **Kalimba/Mbira**, **Balafon**, **Folk Harp**, **Psaltery**, **World Percussion**, **Recorders/Ocarina**, **Pipe Organ**, Surge XT (3,008 patches) |
| **`sgossner/VSCO-2-CE`** | CC0 1.0 | Full chamber orchestra (strings articulations, horn/trumpet/trombone/tuba, woodwinds, glockenspiel, timpani) |
| **`sgossner/VCSL`** | CC0 1.0 | Steinway B, harpsichords, organs, Dan Tranh, world percussion, recorders, harmonicas, kalimbas, balafon, wine glasses |
| **`sfzinstruments/*`** | Mostly CC0 | Modular world & specialty SFZ banks: `aliexpress-erhu`, `jlearman.SteelDrum`, `cithara-barbarica`, `ganjo`, `karoryfer.gogodze-phu-vol-i`, `OrgueEglise`, `Osiris_Piano`, `Discord-SFZ-GM-Bank` |
| **`freepats/*`** | CC0 / Free | `bagpipe`, `hang-D-minor`, `world-percussion`, `ocarina1`, `ukulele1`, `timpani`, `tubular-bells1`, `electric-guitar-FSBS-*`, `electric-bass-YR` |
| **`sfztools/sfizz`** (`sfizz_render`) | BSD-2-Clause | Offline SFZ 2.0 renderer for multi-velocity, round-robin, keyswitched world/orchestral libraries |
| **FluidSynth + MS Basic / GeneralUser GS** | LGPL-2.1 / MIT | Ultra-fast 1–2s CPU multi-stem GM sketch renderer (128 instruments) |

*Note on licenses:* Prefer **CC0 / Public Domain / MIT / Unlicense** banks for commercial/global releases with zero credit burden. Always verify any newly added third-party SFZ/SF2 license before publishing.

---

## 2. Orchestral Seating, Panning & Gain-Staging Blueprint

Use standard concert-hall seating (`-1.0` hard left to `+1.0` hard right, keep sub-bass & timpani centered, **leave `dynamics: "wide"` without heavy compressors** so `pp` and `ff` breathe):

| Section | Pan (`L/R`) | `level_dbfs` Start | Reverb Send | Attack / Performance Note |
| :--- | :---: | :---: | :---: | :--- |
| **Violin I / II** | `-0.65` / `-0.35` | `-8.0` / `-10.0` | Hall `0.32` | Slow sustain needs `-40..-80 ms` pre-onset offset |
| **Viola / Cello / Double Bass** | `+0.25` / `+0.50` / `+0.65` | `-10.0` / `-9.0` / `-11.0` | Hall `0.30` | Keep cello/bass mono below `120 Hz` |
| **Flute / Oboe / Clarinet / Bassoon** | `-0.20` / `+0.15` / `-0.30` / `+0.30` | `-9.5` | Hall `0.28` | Breath-shaped phrase swells (`CC11`/dynamics) |
| **French Horn (4)** | `-0.45` | `-10.5` | Hall `0.38` | Round bell tone; great bridge between woodwinds & strings |
| **Trumpet / Trombone / Tuba** | `+0.40` / `+0.55` / `+0.60` | `-11.0` / `-11.5` / `-12.0` | Hall `0.35` | HPF brass modestly; save `ff` stabs for climax bars |
| **Timpani / Harp / Celesta** | `0.00` / `-0.55` / `-0.25` | `-10.5` / `-11.0` / `-12.5` | Hall `0.36` | Keep harp velocity `55–95`; timpani tuned to tonic/dominant |
| **World Lead (Erhu, Suling, Oud, Sitar)** | `0.00` or `±0.12` | `-6.5` | Hall/Chamber `0.26` | Microtonal pitch bends + delayed vibrato (`>180 ms`) |

---

## 3. Regional World Families & Authentic Playing Cues

- **Nusantara (Indonesia):** *Gamelan Jawa/Bali* (Saron, Gender, Bonang, Kenong, Gong Ageng — use **Slendro** 5-tone or **Pelog** 7-tone tuning, interlock *imbal*/*kotekan* patterns), *Angklung* (rapid tremolo shake on sustained notes), *Suling* (bamboo breath onset + ornaments), *Kendang* (syncopated low/high skin dialogue).
- **East Asia:** *Erhu* (portamento slides between adjacent tones, delicate bowing), *Dan Tranh / Guzheng / Koto* (pentatonic plucks + vibrato pitch bend after pluck), *Shakuhachi* (breathy *muraiki* transient), *Taiko* (huge low rim + center hits with wide hall reverb).
- **South Asia:** *Sitar* (sympathetic drone + *meend* pitch glides across microtones), *Tabla* (resonant *bayan* pitch bend + crisp *dayan* strokes), *Bansuri* (expressive breathy slurs), *Tanpura* (continuous 5th/octave root drone).
- **Middle East & Mediterranean:** *Oud* (fretless **Maqam** quarter-tones, tremolo *risha*), *Ney* (airy end-blown breath), *Darbuka* (*doum/tek/ka* rhythmic phrasing), *Qanun*.
- **Europe / Celtic:** *Bagpipes* (continuous drone + rapid grace-note cuts), *Harpsichord / Pipe Organ* (terraced dynamics, zero velocity softness on harpsichord), *Folk Harp / Mandolin / Accordion*.
- **Africa / Latin / Caribbean:** *Kalimba / Mbira* (layered polyrhythms, woody mallet transients), *Balafon*, *Steel Drum / Hang Drum D-minor*, *Djembe / Conga / Cajon*.

---

## 4. Authentic Hybrid Instrument Creation Recipe (3-Layer Architecture)

When an exact world instrument isn't available as one single SFZ bank — or when designing a **signature cinematic hybrid instrument** — stack **3 complementary physical roles**:

1. **Attack / Transient Layer (`~20–30%` weight):** Short woody/plucked/breath strike (e.g., *Kalimba*, *Balafon*, *Pizzicato*, *Filtered Noise Breath*) shaped with fast `2–12 ms` attack & short decay (`60–220 ms`). Defines instant acoustic realism.
2. **Body / Sustain Core (`~55–65%` weight):** Expressive harmonic carrier (e.g., *Erhu*, *Cello*, *Oboe*, *Bamboo Flute*, *Modal Resonator*). Apply micro-detune (`±4–7 cents`), delayed vibrato (`180–260 ms`), and real tuning table (`Slendro`, `Pelog`, `Maqam`, `Raga`, `Just Intonation`).
3. **Resonance / Air / Drone Tail (`~10–20%` weight):** Sympathetic shimmer, bowed glass/wine-glass overtone, muted string drone, or dark hall convolution IR (`HPF 280 Hz`, `LPF 6.5 kHz`) to glue both layers into one living instrument.

*Quick deterministic CLI generator:* run `python -B scripts/world_score_helper.py blend --instruments "erhu,cello" --role lead` or `scale --name pelog --root D4`.

---

## 5. `music-production` Integration Notes
- Keep `~/.music-skill` runtime/soundbanks **outside git** (optional download sizes: `~1 GB` core / `~3 GB` lite all 31 banks / `~12 GB` full built banks — always inform the user before downloading).
- Never claim to have heard rendered audio; report LUFS, true peak, frequency/tuning checks, and exact file paths for human ear-check.

---

## World Mode Reference & "Same Motif, N Scales" Technique

Distilled from musical analysis of `@bev_violin` (*"5 Scales Around the World"*, IG `DhNQ_ijxA1d`):

| Mode / Origin | Chromatic Pitch Classes (`Do = 0`) | Authentic Solfège / Clock Labels | Musical Color |
| :--- | :--- | :--- | :--- |
| **Maqam Hijaz** (Arabic/Egypt) | `0, 1, 4, 5, 7, 8, 10` | `Do, Re♭, Mi, Fa, Sol, La♭, Si♭` | Signature augmented-2nd leap (`Re♭ → Mi`, `La♭ → Si♭`) |
| **Celtic Dorian** (Ireland/Celtic) | `0, 2, 3, 5, 7, 9, 10` | `Do, Re, Mi♭, Fa, Sol, La, Si♭` | Minor 3rd brightened by natural 6th (`La`) |
| **Gōng Diào (宫调)** (China) | `0, 2, 4, 7, 9` | `Gōng(宫), Shāng(商), Jué(角), Zhǐ(徵), Yǔ(羽)` | Open major pentatonic (`1–2–3–5–6`) |
| **Miyako-bushi** (Japan) | `0, 1, 5, 7, 8` | `Do, Re♭, Fa, Sol, La♭` | Asymmetric `1–♭2–4–5–♭6` tension + open 4th/5th |
| **Sundanese Degung** (Indonesia) | Observed clock hours `12, 5, 6, 7, 11` (`0, 5, 6, 7, 11`) | Descending pelog `Da(1)–Mi(2)–Na(3)–Ti(4)–La(5)` | Pelog tension cluster + wide interval contrast |

- **Pedagogical A/B Hook:** Play a 1-bar bare ascent/descent of the mode first, then immediately replay one recognizable melody re-mapped into those exact scale degrees so listeners hear harmonic transformation instantly without rhythmic clutter.
