#!/usr/bin/env python3
"""world_score_helper.py — Zero-dependency world/orchestral instrument atlas,
microtonal scale calculator, hybrid instrument recipe builder & seating planner.

Python 3.10+ stdlib only. Zero telemetry, zero network calls, zero external deps.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

# Curated catalog of 40 orchestral & world instruments with free/CC0 sources.
INSTRUMENTS: list[dict[str, Any]] = [
    # Western Orchestra — Strings
    {"id": "violin_sec", "name": "Violin Section", "family": "strings", "region": "western", "gm": 48, "range": "G3-E7", "pan": -0.65, "level_dbfs": -8.0, "source": "vsco / vsco_strings (CC0)", "tip": "Slow sustain needs -45..-80ms pre-onset offset."},
    {"id": "violin_solo", "name": "Solo Violin", "family": "strings", "region": "western", "gm": 40, "range": "G3-A7", "pan": -0.40, "level_dbfs": -7.0, "source": "vsco / iowa_strings (CC0/free)", "tip": "Use legato slurs + delayed vibrato on sustained peaks."},
    {"id": "viola_sec", "name": "Viola Section", "family": "strings", "region": "western", "gm": 48, "range": "C3-C6", "pan": 0.25, "level_dbfs": -10.0, "source": "vsco_strings (CC0)", "tip": "Warm inner harmony bridge between violins and cello."},
    {"id": "cello_solo", "name": "Solo Cello", "family": "strings", "region": "western", "gm": 42, "range": "C2-A5", "pan": 0.35, "level_dbfs": -7.5, "source": "cello_bigcat / iowa_strings (CC0/free)", "tip": "4 dynamic layers + down/up-bow round robins."},
    {"id": "cello_sec", "name": "Cello Section", "family": "strings", "region": "western", "gm": 42, "range": "C2-C5", "pan": 0.50, "level_dbfs": -9.0, "source": "vsco_strings (CC0)", "tip": "Keep fundamental mono below 120 Hz."},
    {"id": "double_bass", "name": "Double Bass", "family": "strings", "region": "western", "gm": 43, "range": "E1-C4", "pan": 0.65, "level_dbfs": -10.5, "source": "vsco_extra / bass_sneaky (CC0)", "tip": "Double cellos an octave down for orchestral weight."},
    {"id": "harp", "name": "Concert Harp", "family": "strings", "region": "western", "gm": 46, "range": "C1-G7", "pan": -0.55, "level_dbfs": -11.0, "source": "vcsl (CC0)", "tip": "Stagger arpeggio notes 18-35ms; avoid velocity 127."},
    # Western Orchestra — Woodwinds
    {"id": "piccolo", "name": "Piccolo", "family": "woodwinds", "region": "western", "gm": 72, "range": "D5-C8", "pan": -0.15, "level_dbfs": -12.0, "source": "vsco_extra (CC0)", "tip": "Reserve high octaves for climaxes; cuts through brass."},
    {"id": "flute", "name": "Concert Flute", "family": "woodwinds", "region": "western", "gm": 73, "range": "C4-D7", "pan": -0.20, "level_dbfs": -9.5, "source": "vsco / iowa_winds (CC0/free)", "tip": "Shape phrase arches with gentle dynamic swells."},
    {"id": "oboe", "name": "Oboe", "family": "woodwinds", "region": "western", "gm": 68, "range": "Bb3-A6", "pan": 0.15, "level_dbfs": -9.5, "source": "vsco / vsco_colors (CC0)", "tip": "Reedy solo voice; give sparse accompaniments."},
    {"id": "clarinet", "name": "Clarinet (Bb/Eb/Bass)", "family": "woodwinds", "region": "western", "gm": 71, "range": "D3-C7", "pan": -0.30, "level_dbfs": -9.5, "source": "vsco / iowa_winds (CC0/free)", "tip": "Smooth dark chalumeau register below Bb4."},
    {"id": "bassoon", "name": "Bassoon", "family": "woodwinds", "region": "western", "gm": 70, "range": "Bb1-Eb5", "pan": 0.30, "level_dbfs": -10.5, "source": "vsco / vsco_colors (CC0)", "tip": "Agile bass counterpoint with dry staccato punch."},
    # Western Orchestra — Brass
    {"id": "french_horn", "name": "French Horn", "family": "brass", "region": "western", "gm": 60, "range": "F2-F5", "pan": -0.45, "level_dbfs": -10.5, "source": "vsco / iowa_brass (CC0/free)", "tip": "Glue between woodwinds and strings; warm hall send."},
    {"id": "trumpet", "name": "Trumpet", "family": "brass", "region": "western", "gm": 56, "range": "F#3-C6", "pan": 0.40, "level_dbfs": -11.0, "source": "vsco / vsco_colors (CC0)", "tip": "Use straight/harmon mute for noir tension."},
    {"id": "trombone", "name": "Tenor/Bass Trombone", "family": "brass", "region": "western", "gm": 57, "range": "E2-Bb4", "pan": 0.55, "level_dbfs": -11.5, "source": "vsco_extra / iowa_brass (CC0/free)", "tip": "Open fifths in mid-low register sound massive."},
    {"id": "tuba", "name": "Orchestral Tuba", "family": "brass", "region": "western", "gm": 58, "range": "D1-F4", "pan": 0.60, "level_dbfs": -11.5, "source": "vsco_extra / tuba_war (CC0)", "tip": "4-dynamic War Tuba gives realistic breath swell."},
    # Keyboard & Orchestral Percussion
    {"id": "steinway", "name": "Steinway B Grand Piano", "family": "keys", "region": "western", "gm": 0, "range": "A0-C8", "pan": -0.10, "level_dbfs": -8.5, "source": "vcsl / piano_osiris (CC0)", "tip": "Velocity 52-96 for cinematic tone; clean CC64 re-pedaling."},
    {"id": "harpsichord", "name": "Harpsichord", "family": "keys", "region": "european", "gm": 6, "range": "F1-F6", "pan": -0.25, "level_dbfs": -10.5, "source": "vcsl_keys (CC0)", "tip": "Baroque terraced dynamics; avoid wide velocity curves."},
    {"id": "pipe_organ", "name": "Pipe Organ", "family": "keys", "region": "european", "gm": 19, "range": "C2-C6", "pan": 0.00, "level_dbfs": -9.5, "source": "organ_vcsl / OrgueEglise (CC0)", "tip": "Wide dynamics, long cathedral IR reverb."},
    {"id": "timpani", "name": "Orchestral Timpani", "family": "percussion", "region": "western", "gm": 47, "range": "D2-C4", "pan": 0.00, "level_dbfs": -10.5, "source": "vcsl / freepats timpani (CC0)", "tip": "Tune strictly to tonic/dominant; avoid muddy overlaps."},
    {"id": "marimba", "name": "Marimba", "family": "percussion", "region": "world", "gm": 12, "range": "C2-C7", "pan": 0.20, "level_dbfs": -10.0, "source": "vcsl (CC0)", "tip": "Soft wooden rolling ostinatos drive modern film scores."},
    {"id": "vibraphone", "name": "Vibraphone", "family": "percussion", "region": "western", "gm": 11, "range": "F3-F6", "pan": -0.25, "level_dbfs": -10.5, "source": "vcsl (CC0)", "tip": "Warm soft mallets blend well with jazz and lo-fi."},
    {"id": "glockenspiel", "name": "Glockenspiel / Bells", "family": "percussion", "region": "western", "gm": 9, "range": "G5-C8", "pan": -0.35, "level_dbfs": -12.5, "source": "vsco / iowa_perc (CC0/free)", "tip": "Sparkling top layer; roll off extreme >12kHz hiss."},
    {"id": "gong_cymbals", "name": "Thai Gongs / Tam-Tam / Cymbals", "family": "percussion", "region": "asia", "gm": 119, "range": "unpitched", "pan": 0.00, "level_dbfs": -13.0, "source": "iowa_perc (free)", "tip": "Bowed cymbals create eerie cinematic risers."},
    # Indonesian Nusantara
    {"id": "gamelan_saron", "name": "Gamelan Saron / Gender (Bronze)", "family": "world_metallophone", "region": "indonesia", "gm": 14, "range": "Slendro/Pelog", "pan": -0.30, "level_dbfs": -9.5, "source": "hybrid(balafon+thai_gong+bells)", "tip": "Apply slendro/pelog cents offsets; interlocking kotekan."},
    {"id": "angklung", "name": "Angklung (Bamboo Shaken)", "family": "world_percussion", "region": "indonesia", "gm": 12, "range": "C4-C6", "pan": 0.35, "level_dbfs": -10.5, "source": "hybrid(marimba+shaker_tremolo)", "tip": "Rapid 10-14 Hz tremolo repeat mimics hand shaking."},
    {"id": "suling", "name": "Suling (Bamboo Flute)", "family": "world_winds", "region": "indonesia", "gm": 73, "range": "D4-G6", "pan": -0.10, "level_dbfs": -7.5, "source": "hybrid(recorder+flute_breath)", "tip": "Gentle breath attack + Pelog grace slides."},
    {"id": "kendang", "name": "Kendang (Hand Drum)", "family": "world_percussion", "region": "indonesia", "gm": 116, "range": "unpitched", "pan": 0.05, "level_dbfs": -9.0, "source": "vcsl_world frame/conga (CC0)", "tip": "Alternate muted tak and resonant dung hits for tempo cues."},
    # East Asian
    {"id": "erhu", "name": "Erhu (Two-String Fiddle)", "family": "world_strings", "region": "east_asia", "gm": 110, "range": "D4-D7", "pan": 0.00, "level_dbfs": -6.5, "source": "aliexpress-erhu (CC0)", "tip": "Expressive portamento slides & delayed vibrato."},
    {"id": "dan_tranh", "name": "Dan Tranh / Guzheng Zither", "family": "world_strings", "region": "east_asia", "gm": 107, "range": "G3-G6", "pan": 0.35, "level_dbfs": -9.0, "source": "vcsl_world (CC0)", "tip": "Pluck, vibrato, and tremolo layers; pentatonic runs."},
    {"id": "koto", "name": "Koto / Shamisen", "family": "world_strings", "region": "east_asia", "gm": 107, "range": "D3-G5", "pan": 0.40, "level_dbfs": -9.5, "source": "hybrid(dan_tranh+sharp_pluck)", "tip": "Use hirajoshi scale and crisp post-pluck pitch bends."},
    {"id": "shakuhachi", "name": "Shakuhachi", "family": "world_winds", "region": "east_asia", "gm": 77, "range": "D4-D6", "pan": -0.15, "level_dbfs": -8.0, "source": "hybrid(iowa_alto_flute+breath_noise)", "tip": "Breathy muraiki attack; leave generous silent phrasing."},
    # South Asian & Middle Eastern
    {"id": "sitar", "name": "Sitar", "family": "world_strings", "region": "south_asia", "gm": 104, "range": "C3-C6", "pan": 0.15, "level_dbfs": -8.5, "source": "hybrid(psaltery+metallic_comb+drone)", "tip": "Pair with continuous tanpura drone and meend bends."},
    {"id": "tabla", "name": "Tabla", "family": "world_percussion", "region": "south_asia", "gm": 116, "range": "unpitched", "pan": -0.10, "level_dbfs": -9.0, "source": "vcsl_world darbuka/conga (CC0)", "tip": "Pitch-modulate low bayan hits slightly upward."},
    {"id": "oud", "name": "Oud (Fretless Lute)", "family": "world_strings", "region": "middle_east", "gm": 105, "range": "F2-C5", "pan": 0.10, "level_dbfs": -8.5, "source": "hybrid(nylon_guitar+maqam_bend)", "tip": "Use maqam Hijaz/Rast quarter-tone bends (-50 cents)."},
    {"id": "darbuka", "name": "Darbuka / Frame Drum", "family": "world_percussion", "region": "middle_east", "gm": 116, "range": "unpitched", "pan": 0.00, "level_dbfs": -9.0, "source": "vcsl_world (CC0)", "tip": "Contrast crisp rim tek against resonant center doum."},
    # Europe / Africa / Americas / Caribbean
    {"id": "bagpipe", "name": "Highland Bagpipe", "family": "world_winds", "region": "european", "gm": 109, "range": "G4-A5", "pan": 0.00, "level_dbfs": -10.5, "source": "freepats bagpipe (CC0/free)", "tip": "Continuous root+fifth drone; rapid grace-note cuts."},
    {"id": "kalimba", "name": "Kalimba / Mbira", "family": "world_percussion", "region": "africa", "gm": 108, "range": "C4-E6", "pan": -0.25, "level_dbfs": -9.5, "source": "vcsl_world (CC0)", "tip": "Polyrhythmic interlocking ostinatos feel hypnotic."},
    {"id": "balafon", "name": "Balafon", "family": "world_percussion", "region": "africa", "gm": 12, "range": "C3-C6", "pan": 0.30, "level_dbfs": -9.5, "source": "vcsl_world (CC0)", "tip": "Woody gourd resonance; great attack transient layer."},
    {"id": "steel_drum", "name": "Trinidad Steel Drum", "family": "world_percussion", "region": "caribbean", "gm": 114, "range": "C4-B5", "pan": 0.25, "level_dbfs": -9.0, "source": "steel_drum Unlicense", "tip": "5 velocity layers + round robins; bright tropical lead."},
    {"id": "hang_drum", "name": "Hang / Handpan (D minor)", "family": "world_percussion", "region": "european", "gm": 114, "range": "D3-A4", "pan": -0.10, "level_dbfs": -9.5, "source": "freepats hang-D-minor", "tip": "Meditative ambient beds; long natural decay."},
    {"id": "guitar_nylon", "name": "Classical Nylon Guitar", "family": "strings", "region": "latin", "gm": 24, "range": "E2-E6", "pan": 0.20, "level_dbfs": -8.5, "source": "iowa_guitar (free)", "tip": "Stagger chords 10-22ms; HPF at 100 Hz."},
    {"id": "ukulele", "name": "Ukulele", "family": "strings", "region": "pacific", "gm": 24, "range": "C4-A5", "pan": 0.30, "level_dbfs": -9.5, "source": "freepats ukulele1", "tip": "Light alternating down/up strum velocity accents."},
    {"id": "sax_baritone", "name": "Baritone / Tenor Saxophone", "family": "woodwinds", "region": "jazz", "gm": 67, "range": "Db2-A4", "pan": 0.15, "level_dbfs": -8.5, "source": "sax_bear / vcsl_winds (CC0)", "tip": "Swing eighths + breathy staccato punctuation."},
    {"id": "vocal_ah", "name": "Vocal Ah Choir Layer", "family": "voice", "region": "world", "gm": 52, "range": "C3-C5", "pan": 0.00, "level_dbfs": -11.5, "source": "vocal_ah (CC0)", "tip": "Subtle cinematic pad glue under strings and brass."},
    {"id": "wine_glass", "name": "Wine Glasses / Psaltery", "family": "world_strings", "region": "world", "gm": 91, "range": "C4-C6", "pan": -0.35, "level_dbfs": -13.0, "source": "vcsl_world (CC0)", "tip": "Ethereal harmonic air layer for hybrid instruments."},
]

INST_BY_ID = {i["id"]: i for i in INSTRUMENTS}

# Scale intervals in cents relative to root (supports microtonal non-12-TET!).
SCALES_CENTS: dict[str, dict[str, Any]] = {
    "major": {"desc": "12-TET Ionian major", "cents": [0, 200, 400, 500, 700, 900, 1100]},
    "minor": {"desc": "12-TET Natural minor", "cents": [0, 200, 300, 500, 700, 800, 1000]},
    "pentatonic_minor": {"desc": "Universal minor pentatonic", "cents": [0, 300, 500, 700, 1000]},
    "pentatonic_major": {"desc": "Universal major pentatonic", "cents": [0, 200, 400, 700, 900]},
    "slendro": {"desc": "Javanese Gamelan Slendro (approx. 5-tone equi-spaced)", "cents": [0, 240, 480, 720, 960]},
    "pelog": {"desc": "Javanese Gamelan Pelog (approx. 7-tone asymmetric)", "cents": [0, 120, 270, 540, 670, 790, 950]},
    "hirajoshi": {"desc": "Japanese Hirajoshi (koto/shamisen)", "cents": [0, 200, 300, 700, 800]},
    "maqam_hijaz": {"desc": "Middle Eastern Maqam Hijaz (flat-2, maj-3)", "cents": [0, 100, 400, 500, 700, 800, 1000]},
    "maqam_rast": {"desc": "Middle Eastern Maqam Rast (neutral 3rd & 7th, 3/4-tone)", "cents": [0, 200, 350, 500, 700, 900, 1050]},
    "raga_bhairav": {"desc": "North Indian Raga Bhairav (dawn rag)", "cents": [0, 100, 400, 500, 700, 800, 1100]},
    "raga_yaman": {"desc": "North Indian Raga Yaman (Lydian evening)", "cents": [0, 200, 400, 600, 700, 900, 1100]},
    "just_major": {"desc": "Pure Just Intonation major (5-limit)", "cents": [0.0, 203.91, 386.31, 498.04, 701.96, 884.36, 1088.27]},
}

NOTE_NAMES = {"C": 0, "C#": 1, "DB": 1, "D": 2, "D#": 3, "EB": 3, "E": 4, "F": 5, "F#": 6, "GB": 6, "G": 7, "G#": 8, "AB": 8, "A": 9, "A#": 10, "BB": 10, "B": 11}

ORCHESTRA_PRESETS: dict[str, dict[str, Any]] = {
    "symphony": {
        "desc": "Full Western chamber/symphony orchestra (wide dynamics, hall IR)",
        "dynamics": "wide",
        "reverb": "hall_large",
        "parts": ["violin_sec", "viola_sec", "cello_sec", "double_bass", "flute", "oboe", "clarinet", "bassoon", "french_horn", "trumpet", "trombone", "tuba", "timpani", "harp"],
    },
    "gamelan_fusion": {
        "desc": "Nusantara Gamelan + Symphony cinematic fusion (Pelog/Slendro ready)",
        "dynamics": "wide",
        "reverb": "hall_warm",
        "parts": ["suling", "gamelan_saron", "angklung", "kendang", "cello_sec", "double_bass", "french_horn", "gong_cymbals", "vocal_ah"],
    },
    "cinema_east_west": {
        "desc": "East-meets-West film score (Erhu + Dan Tranh + full strings + Taiko/gong)",
        "dynamics": "wide",
        "reverb": "hall_large",
        "parts": ["erhu", "dan_tranh", "shakuhachi", "violin_sec", "cello_sec", "double_bass", "french_horn", "timpani", "gong_cymbals", "vocal_ah"],
    },
    "chamber": {
        "desc": "Intimate chamber ensemble (Steinway + solo strings + flute)",
        "dynamics": "wide",
        "reverb": "chamber_wood",
        "parts": ["steinway", "violin_solo", "cello_solo", "flute"],
    },
    "folk_band": {
        "desc": "Acoustic global folk band (Nylon guitar + Kalmiba + Suling + Percussion)",
        "dynamics": "balanced",
        "reverb": "room_warm",
        "parts": ["guitar_nylon", "kalimba", "suling", "steel_drum", "darbuka", "double_bass"],
    },
}

ROLE_PROFILES: dict[str, dict[str, Any]] = {
    "lead": {"weights": [0.22, 0.63, 0.15], "attack_ms": 14, "release_ms": 220, "detune_cents": 4, "reverb": 0.24, "hpf_hz": 120},
    "pad": {"weights": [0.10, 0.60, 0.30], "attack_ms": 180, "release_ms": 850, "detune_cents": 7, "reverb": 0.42, "hpf_hz": 90},
    "pluck": {"weights": [0.40, 0.48, 0.12], "attack_ms": 3, "release_ms": 340, "detune_cents": 3, "reverb": 0.22, "hpf_hz": 110},
    "bass": {"weights": [0.25, 0.68, 0.07], "attack_ms": 8, "release_ms": 160, "detune_cents": 1, "reverb": 0.08, "hpf_hz": 32},
    "perc": {"weights": [0.55, 0.35, 0.10], "attack_ms": 2, "release_ms": 260, "detune_cents": 0, "reverb": 0.20, "hpf_hz": 35},
}


def note_to_hz(note: str) -> tuple[float, int]:
    s = note.strip()
    if len(s) < 2:
        raise ValueError(f"Invalid note: {note!r} (expected e.g. D4, F#3, Bb2)")
    if s[1] in "#bB" and len(s) >= 3:
        name, oct_s = s[:2].upper(), s[2:]
    else:
        name, oct_s = s[:1].upper(), s[1:]
    if name not in NOTE_NAMES:
        raise ValueError(f"Unknown pitch class in {note!r}")
    octave = int(oct_s)
    midi = (octave + 1) * 12 + NOTE_NAMES[name]
    hz = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    return hz, midi


def cmd_list(args: argparse.Namespace) -> int:
    rows = INSTRUMENTS
    if args.family:
        fam = args.family.strip().lower()
        rows = [r for r in rows if fam in r["family"].lower()]
    if args.region:
        reg = args.region.strip().lower()
        rows = [r for r in rows if reg in r["region"].lower()]
    if args.query:
        q = args.query.strip().lower()
        rows = [
            r for r in rows
            if q in r["id"].lower() or q in r["name"].lower() or q in r["region"].lower() or q in r["source"].lower() or q in r["tip"].lower()
        ]
    if args.json:
        print(json.dumps({"count": len(rows), "instruments": rows}, indent=2, ensure_ascii=False))
        return 0
    if not rows:
        print("No matching instruments.")
        return 1
    print(f"Found {len(rows)} instrument(s):")
    for r in rows:
        print(f"  {r['id']:15s} | {r['region']:11s} | {r['family']:18s} | pan={r['pan']:+5.2f} | {r['source']}")
    return 0


def cmd_scale(args: argparse.Namespace) -> int:
    key = args.name.strip().lower()
    if key not in SCALES_CENTS:
        print(f"ERROR: Unknown scale {key!r}. Available: {', '.join(sorted(SCALES_CENTS))}", file=sys.stderr)
        return 1
    root_hz, root_midi = note_to_hz(args.root)
    spec = SCALES_CENTS[key]
    notes = []
    for o in range(args.octaves):
        for deg, cents in enumerate(spec["cents"], start=1):
            total_cents = cents + o * 1200.0
            hz = root_hz * (2.0 ** (total_cents / 1200.0))
            nearest_midi = round(root_midi + total_cents / 100.0)
            bend_cents = round((root_midi + total_cents / 100.0 - nearest_midi) * 100.0, 2)
            notes.append({
                "octave": o + 1,
                "degree": deg,
                "cents_from_root": round(total_cents, 2),
                "hz": round(hz, 3),
                "nearest_midi": nearest_midi,
                "pitch_bend_cents": bend_cents,
            })
    out = {"scale": key, "description": spec["desc"], "root": args.root, "root_hz": round(root_hz, 3), "notes": notes}
    if args.json:
        print(json.dumps(out, indent=2))
        return 0
    print(f"Scale: {key} ({spec['desc']}) | Root: {args.root} ({root_hz:.2f} Hz)")
    for n in notes:
        print(f"  Oct {n['octave']} deg {n['degree']}: {n['cents_from_root']:7.2f}c | {n['hz']:8.3f} Hz | MIDI {n['nearest_midi']:3d} ({n['pitch_bend_cents']:+6.2f}c)")
    return 0


def cmd_blend(args: argparse.Namespace) -> int:
    ids = [x.strip().lower() for x in args.instruments.split(",") if x.strip()]
    if len(ids) < 2 or len(ids) > 3:
        print("ERROR: --instruments requires 2 or 3 comma-separated instrument IDs.", file=sys.stderr)
        return 1
    picked = []
    for i in ids:
        if i not in INST_BY_ID:
            print(f"ERROR: Unknown instrument ID {i!r}. Run 'list' to inspect valid IDs.", file=sys.stderr)
            return 1
        picked.append(INST_BY_ID[i])

    prof = ROLE_PROFILES[args.role]
    roles = ["attack_transient", "body_sustain_core", "resonance_air_tail"]
    if len(picked) == 2:
        raw_w = [prof["weights"][0] + prof["weights"][2], prof["weights"][1]]
        labels = ["body_sustain_core", "attack_or_air_color"]
        if args.role in ("pluck", "perc"):
            labels = ["attack_transient", "body_sustain_core"]
            raw_w = [prof["weights"][0] + prof["weights"][2] * 0.5, prof["weights"][1] + prof["weights"][2] * 0.5]
        s = sum(raw_w)
        weights = [round(w / s, 4) for w in raw_w]
        weights[-1] = round(1.0 - sum(weights[:-1]), 4)
    else:
        labels = roles
        s = sum(prof["weights"])
        weights = [round(w / s, 4) for w in prof["weights"]]
        weights[-1] = round(1.0 - sum(weights[:-1]), 4)

    layers = []
    for idx, (inst, lbl, w) in enumerate(zip(picked, labels, weights)):
        layers.append({
            "layer": idx + 1,
            "role": lbl,
            "instrument": inst["id"],
            "name": inst["name"],
            "weight": w,
            "gain_offset_db": round(20.0 * math.log10(max(w, 0.01)), 2),
            "detune_cents": (0 if idx == 0 else prof["detune_cents"] * (1 if idx == 1 else -1)),
            "source": inst["source"],
        })

    recipe = {
        "hybrid_name": " + ".join(p["name"] for p in picked),
        "target_role": args.role,
        "envelope": {"attack_ms": prof["attack_ms"], "release_ms": prof["release_ms"]},
        "mix": {"hpf_hz": prof["hpf_hz"], "reverb_send": prof["reverb"], "stereo_tip": "Keep <120Hz mono; widen air tail only."},
        "layers": layers,
    }
    if args.json:
        print(json.dumps(recipe, indent=2, ensure_ascii=False))
        return 0
    print(f"Hybrid Instrument: {recipe['hybrid_name']} (role={args.role})")
    print(f"  Envelope: attack={prof['attack_ms']}ms release={prof['release_ms']}ms | HPF={prof['hpf_hz']}Hz | Reverb={prof['reverb']}")
    for l in layers:
        print(f"  L{l['layer']} [{l['role']:19s}] {l['name']:28s} w={l['weight']:.2f} ({l['gain_offset_db']:+5.2f} dB) detune={l['detune_cents']:+d}c | {l['source']}")
    return 0


def cmd_orchestrate(args: argparse.Namespace) -> int:
    key = args.preset.strip().lower()
    if key not in ORCHESTRA_PRESETS:
        print(f"ERROR: Unknown preset {key!r}. Available: {', '.join(sorted(ORCHESTRA_PRESETS))}", file=sys.stderr)
        return 1
    pr = ORCHESTRA_PRESETS[key]
    dur_s = round(args.bars * 4 * (60.0 / args.tempo), 3)
    parts = []
    for pid in pr["parts"]:
        inst = INST_BY_ID[pid]
        parts.append({
            "id": pid,
            "name": inst["name"],
            "family": inst["family"],
            "gm_program": inst["gm"],
            "range": inst["range"],
            "pan": inst["pan"],
            "level_dbfs": inst["level_dbfs"],
            "source": inst["source"],
            "performance_tip": inst["tip"],
        })
    blueprint = {
        "schema": "arsenal-sonic-orchestra-v1",
        "preset": key,
        "description": pr["desc"],
        "tempo_bpm": args.tempo,
        "meter": "4/4",
        "bars": args.bars,
        "duration_s": dur_s,
        "mix": {
            "chain": "bus",
            "dynamics": pr["dynamics"],
            "reverb": pr["reverb"],
            "target_lufs": -14.0,
            "true_peak_dbtp": -1.0,
        },
        "parts": parts,
    }
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(blueprint, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote orchestra blueprint ({len(parts)} parts, {dur_s}s) -> {out_p}")
        return 0
    if args.json:
        print(json.dumps(blueprint, indent=2, ensure_ascii=False))
        return 0
    print(f"Orchestra Blueprint: {key} | {args.tempo} BPM | {args.bars} bars ({dur_s}s) | {len(parts)} parts | reverb={pr['reverb']}")
    for p in parts:
        print(f"  {p['id']:15s} | pan={p['pan']:+5.2f} | lvl={p['level_dbfs']:+5.1f} dBFS | {p['source']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="World & orchestral instrument atlas, microtonal scale calculator, hybrid recipes & seating planner.")
    sub = p.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("list", help="Search/list curated orchestral & world instruments.")
    pl.add_argument("--family", default="")
    pl.add_argument("--region", default="")
    pl.add_argument("--query", default="")
    pl.add_argument("--json", action="store_true")
    pl.set_defaults(func=cmd_list)

    ps = sub.add_parser("scale", help="Compute frequencies & pitch-bend cents for global tuning systems.")
    ps.add_argument("--name", required=True, help=f"Scale name: {', '.join(sorted(SCALES_CENTS))}")
    ps.add_argument("--root", default="D4")
    ps.add_argument("--octaves", type=int, default=1)
    ps.add_argument("--json", action="store_true")
    ps.set_defaults(func=cmd_scale)

    pb = sub.add_parser("blend", help="Generate a 2- or 3-layer authentic hybrid instrument recipe.")
    pb.add_argument("--instruments", required=True, help="Comma-separated 2-3 instrument IDs (e.g. erhu,cello,wine_glass)")
    pb.add_argument("--role", choices=sorted(ROLE_PROFILES), default="lead")
    pb.add_argument("--json", action="store_true")
    pb.set_defaults(func=cmd_blend)

    po = sub.add_parser("orchestrate", help="Export a gain-staged, seated orchestral blueprint JSON.")
    po.add_argument("--preset", default="symphony", help=f"Preset: {', '.join(sorted(ORCHESTRA_PRESETS))}")
    po.add_argument("--tempo", type=float, default=96.0)
    po.add_argument("--bars", type=int, default=32)
    po.add_argument("--out", default="")
    po.add_argument("--json", action="store_true")
    po.set_defaults(func=cmd_orchestrate)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "octaves", 1) < 1 or getattr(args, "octaves", 1) > 4:
        print("ERROR: --octaves must be between 1 and 4.", file=sys.stderr)
        return 1
    if getattr(args, "tempo", 96.0) <= 0 or getattr(args, "bars", 32) < 1:
        print("ERROR: --tempo and --bars must be positive.", file=sys.stderr)
        return 1
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
