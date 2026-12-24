"""Procedural vlog SFX synthesizer (48 kHz stereo 16-bit PCM, pure NumPy/SciPy DSP).

All 12 patches are deterministic, peak-normalized to about -2.4 dBFS, and
edge-faded to avoid clicks. CLI:
    python synth_vlog_sfx.py --out-dir sfx [--only whoosh_soft,pop_bubble]
    python synth_vlog_sfx.py --list
"""

import argparse
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
PEAK = 0.755  # about -2.44 dBFS, safely below -2.0 dBFS

NAMES = [
    "whoosh_soft",
    "whoosh_fast",
    "pop_bubble",
    "ui_click",
    "chime_success",
    "riser_tension",
    "bass_hit",
    "paper_flip",
    "boing_comedy",
    "record_scratch",
    "scribble_pencil",
    "wrong_buzz",
]

DURATIONS = {
    "whoosh_soft": 0.40,
    "whoosh_fast": 0.22,
    "pop_bubble": 0.09,
    "ui_click": 0.035,
    "chime_success": 0.65,
    "riser_tension": 1.20,
    "bass_hit": 0.45,
    "paper_flip": 0.25,
    "boing_comedy": 0.45,
    "record_scratch": 0.32,
    "scribble_pencil": 0.55,
    "wrong_buzz": 0.38,
}


def rng_for(name, salt=0):
    seed = (sum((i + 1) * ord(ch) for i, ch in enumerate(name)) + 1000 * salt) % (2**32 - 1)
    return np.random.default_rng(seed)


def tgrid(dur, sr=SR):
    n = int(round(sr * dur))
    t = np.arange(n, dtype=np.float64) / sr
    return t, n


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def fade_edges(sig, sr=SR, fade_in_ms=4.0, fade_out_ms=18.0):
    """Raised-cosine fade in/out on mono or stereo arrays (channels x samples)."""
    x = np.asarray(sig, dtype=np.float64)
    if x.ndim == 1:
        x = x[None, :]
    n = x.shape[-1]
    n_in = min(n, max(1, int(round(sr * fade_in_ms / 1000.0))))
    n_out = min(n, max(1, int(round(sr * fade_out_ms / 1000.0))))
    win_in = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, n_in, endpoint=False))
    win_out = 0.5 + 0.5 * np.cos(np.linspace(0.0, np.pi, n_out, endpoint=True))
    x[:, :n_in] *= win_in
    x[:, n - n_out:] *= win_out
    return x


def normalize(sig, peak=PEAK):
    x = np.asarray(sig, dtype=np.float64)
    m = float(np.max(np.abs(x)))
    if m < 1e-12:
        return x
    return x * (peak / m)


def stereo_from_pair(left, right=None):
    if right is None:
        right = left
    return np.vstack([np.asarray(left, dtype=np.float64), np.asarray(right, dtype=np.float64)])


def bandpass_sos(lo, hi, sr=SR, order=2):
    lo = max(20.0, float(lo))
    hi = min(sr * 0.45, float(hi))
    if hi <= lo * 1.02:
        hi = lo * 1.05
    return butter(order, [lo, hi], btype="bandpass", fs=sr, output="sos")


def highpass_sos(fc, sr=SR, order=2):
    return butter(order, max(20.0, float(fc)), btype="highpass", fs=sr, output="sos")


def lowpass_sos(fc, sr=SR, order=2):
    return butter(order, min(sr * 0.45, float(fc)), btype="lowpass", fs=sr, output="sos")


def swept_bandpass(x, freqs, sr=SR, q=1.5, n_bands=26):
    """Swept band-pass approximation: filter banks crossfaded along log frequency."""
    x = np.asarray(x, dtype=np.float64)
    f = np.clip(np.asarray(freqs, dtype=np.float64), 30.0, sr * 0.44)
    centers = np.geomspace(max(25.0, float(f.min()) / 1.35), min(sr * 0.44, float(f.max()) * 1.35), n_bands)
    nb = len(centers)
    n = len(x)
    bands = np.empty((nb, n), dtype=np.float64)
    for i, fc in enumerate(centers):
        bw = fc / q
        lo = max(20.0, fc - 0.5 * bw)
        hi = min(sr * 0.44, fc + 0.5 * bw)
        if hi <= lo * 1.02:
            hi = lo * 1.04
        bands[i] = sosfilt(butter(2, [lo, hi], btype="bandpass", fs=sr, output="sos"), x)
    log_c = np.log(centers)
    pos = np.interp(np.log(f), log_c, np.arange(nb, dtype=np.float64))
    pos = np.clip(pos, 0.0, nb - 1.001)
    i0 = np.floor(pos).astype(np.int64)
    w = pos - i0
    idx = np.arange(n)
    return bands[i0, idx] * (1.0 - w) + bands[np.minimum(i0 + 1, nb - 1), idx] * w


def sweep_freq(t, dur, f_start, f_peak, f_end, peak_pos=0.45):
    """Log-frequency smooth sweep start -> peak -> end."""
    u = np.clip(t / dur, 0.0, 1.0)
    out = np.empty_like(u)
    rise = u <= peak_pos
    x1 = smoothstep(u[rise] / max(peak_pos, 1e-6))
    out[rise] = f_start * (f_peak / f_start) ** x1
    x2 = smoothstep((u[~rise] - peak_pos) / max(1.0 - peak_pos, 1e-6))
    out[~rise] = f_peak * (f_end / f_peak) ** x2
    return out


def integrate_phase(freq, sr=SR):
    return 2.0 * np.pi * np.cumsum(freq) / sr


def stereo_noise_sweep(dur, f_start, f_peak, f_end, peak_pos, q, env_fn, name, order=2):
    t, n = tgrid(dur)
    f = sweep_freq(t, dur, f_start, f_peak, f_end, peak_pos=peak_pos)
    chans = []
    for ch in range(2):
        rng = rng_for(name, salt=11 + ch)
        noise = rng.normal(0.0, 1.0, n)
        noise = sosfilt(highpass_sos(70.0, order=2), noise)
        swept = swept_bandpass(noise, f, q=q)
        chans.append(swept * env_fn(t, dur))
    out = np.vstack(chans)
    # subtle center blend so the stereo image is wide but not hollow
    mono = 0.5 * (out[0] + out[1])
    out = 0.82 * out + 0.18 * mono[None, :]
    return out


def child_env(t, dur, attack=0.10, decay=1.0):
    u = np.clip(t / dur, 0.0, 1.0)
    a = smoothstep(u / max(attack, 1e-6))
    d = (1.0 - smoothstep((u - attack) / max(1.0 - attack, 1e-6))) ** decay
    return a * d


def whoosh_soft():
    dur = DURATIONS["whoosh_soft"]
    env = lambda t, d: (np.sin(np.pi * np.clip(t / d, 0.0, 1.0)) ** 1.35)
    sig = stereo_noise_sweep(dur, 220.0, 1800.0, 280.0, 0.46, 1.35, env, "whoosh_soft")
    return fade_edges(normalize(sig), fade_in_ms=12.0, fade_out_ms=28.0)


def whoosh_fast():
    dur = DURATIONS["whoosh_fast"]
    def env(t, d):
        u = np.clip(t / d, 0.0, 1.0)
        rise = smoothstep(u / 0.24)
        fall = (1.0 - smoothstep((u - 0.24) / 0.76)) ** 0.85
        return rise * fall
    sig = stereo_noise_sweep(dur, 320.0, 4000.0, 400.0, 0.34, 1.05, env, "whoosh_fast")
    return fade_edges(normalize(sig), fade_in_ms=2.0, fade_out_ms=14.0)


def pop_bubble():
    dur = DURATIONS["pop_bubble"]
    t, n = tgrid(dur)
    f = 240.0 * (880.0 / 240.0) ** (t / dur)
    phase = integrate_phase(f)
    tone = np.sin(phase) + 0.18 * np.sin(2.0 * phase + 0.4)
    attack = 1.0 - np.exp(-t / 0.0012)
    decay = np.exp(-t / 0.028)
    env = attack * decay
    sig = tone * env
    sig = stereo_from_pair(sig, sig)
    return fade_edges(normalize(sig), fade_in_ms=0.8, fade_out_ms=7.0)


def ui_click():
    dur = DURATIONS["ui_click"]
    t, n = tgrid(dur)
    rng = rng_for("ui_click")
    impulsive = rng.normal(0.0, 1.0, n) * np.exp(-t / 0.0011)
    impulsive = sosfilt(highpass_sos(1700.0, order=2), impulsive)
    tone = (
        0.85 * np.sin(2.0 * np.pi * 2400.0 * t) * np.exp(-t / 0.0042)
        + 0.32 * np.sin(2.0 * np.pi * 3650.0 * t) * np.exp(-t / 0.0022)
    )
    attack = 1.0 - np.exp(-t / 0.00035)
    sig = (0.72 * impulsive + tone) * attack
    sig = stereo_from_pair(sig, sig)
    return fade_edges(normalize(sig), fade_in_ms=0.4, fade_out_ms=5.0)


def chime_success():
    dur = DURATIONS["chime_success"]
    t, n = tgrid(dur)
    notes = [
        (1046.50, 0.000, -0.24),
        (1318.51, 0.055, -0.08),
        (1567.98, 0.110, 0.08),
        (1975.53, 0.165, 0.24),
    ]
    left = np.zeros(n)
    right = np.zeros(n)
    for freq, offset, pan in notes:
        local = t - offset
        active = local >= 0.0
        tn = np.where(active, local, 0.0)
        attack = 1.0 - np.exp(-tn / 0.0018)
        decay = np.exp(-tn / 0.245)
        phase = 2.0 * np.pi * freq * tn
        detune = 2.0 * np.pi * (freq * 1.0032) * tn
        bell = (
            1.00 * np.sin(phase) * np.exp(-tn / 0.285)
            + 0.34 * np.sin(2.01 * phase + 0.3) * np.exp(-tn / 0.155)
            + 0.18 * np.sin(3.02 * phase + 0.7) * np.exp(-tn / 0.095)
            + 0.09 * np.sin(4.23 * phase + 1.1) * np.exp(-tn / 0.065)
            + 0.22 * np.sin(detune) * np.exp(-tn / 0.20)
        )
        note = bell * attack * decay * active
        gl = np.sqrt((1.0 - pan) * 0.5)
        gr = np.sqrt((1.0 + pan) * 0.5)
        left += note * gl
        right += note * gr
    # airy shimmer tail
    rng = rng_for("chime_success", salt=3)
    shimmer_l = rng.normal(0.0, 1.0, n)
    shimmer_r = rng.normal(0.0, 1.0, n)
    shimmer_env = np.clip(t / 0.08, 0.0, 1.0) * np.exp(-t / 0.18)
    sos = bandpass_sos(5200.0, 10500.0, order=2)
    left += 0.06 * sosfilt(sos, shimmer_l) * shimmer_env
    right += 0.06 * sosfilt(sos, shimmer_r) * shimmer_env
    sig = np.vstack([left, right])
    return fade_edges(normalize(sig), fade_in_ms=1.5, fade_out_ms=24.0)


def riser_tension():
    dur = DURATIONS["riser_tension"]
    t, n = tgrid(dur)
    u = t / dur
    # Rising sweep noise (160 Hz -> 6.5 kHz), starts audible immediately for sync.
    freq_noise = 160.0 * (6500.0 / 160.0) ** (u ** 1.55)
    noise_l = np.zeros(n)
    noise_r = np.zeros(n)
    for ch, target in ((0, "left"), (1, "right")):
        rng = rng_for("riser_tension", salt=5 + ch)
        raw = sosfilt(highpass_sos(110.0), rng.normal(0.0, 1.0, n))
        swept = swept_bandpass(raw, freq_noise, q=1.2)
        # early air stays present so onset lands at t=0
        if target == "left":
            noise_l = swept
        else:
            noise_r = swept
    sub_f = 85.0 * (440.0 / 85.0) ** (u ** 1.15)
    sub_phase = integrate_phase(sub_f)
    sub = np.sin(sub_phase) + 0.35 * np.sin(2.0 * sub_phase + 0.5) + 0.18 * np.sin(3.0 * sub_phase)
    sub = np.tanh(1.1 * sub)
    swell = 0.12 + 0.88 * (u ** 2.05)
    flutter = 1.0 + 0.05 * np.sin(2.0 * np.pi * 11.0 * t)
    env = swell * flutter
    left = (0.62 * noise_l + 0.55 * sub) * env
    right = (0.62 * noise_r + 0.55 * sub) * env
    sig = np.vstack([left, right])
    sig = fade_edges(normalize(sig), fade_in_ms=7.0, fade_out_ms=18.0)
    return sig


def bass_hit():
    dur = DURATIONS["bass_hit"]
    t, n = tgrid(dur)
    u = t / dur
    f = 42.0 * (135.0 / 42.0) ** (1.0 - u)
    phase = integrate_phase(f)
    sub = np.sin(phase) + 0.28 * np.sin(2.0 * phase) + 0.12 * np.sin(3.0 * phase)
    sub = np.tanh(1.55 * sub * (1.0 - np.exp(-t / 0.002)))
    env = (1.0 - np.exp(-t / 0.0015)) * (0.22 + 1.0 * np.exp(-t / 0.155))
    body = sub * env
    rng = rng_for("bass_hit")
    punch_noise = rng.normal(0.0, 1.0, n) * np.exp(-t / 0.007)
    punch_noise = sosfilt(bandpass_sos(700.0, 3200.0, order=2), punch_noise)
    punch_tone = np.sin(2.0 * np.pi * 1850.0 * t) * np.exp(-t / 0.0045)
    punch = (0.55 * punch_noise + 0.35 * punch_tone) * (1.0 - np.exp(-t / 0.0004))
    mono = 0.92 * body + 0.55 * punch
    sig = stereo_from_pair(mono, mono)
    return fade_edges(normalize(sig), fade_in_ms=1.0, fade_out_ms=28.0)


def paper_flip():
    dur = DURATIONS["paper_flip"]
    t, n = tgrid(dur)
    rng = rng_for("paper_flip")
    centers = [0.004, 0.030, 0.061, 0.096, 0.132, 0.170, 0.208]
    widths = [0.009, 0.014, 0.010, 0.018, 0.011, 0.016, 0.020]
    amps = [1.00, 0.62, 0.86, 0.52, 0.78, 0.46, 0.58]
    env = np.zeros(n)
    for c, w, a in zip(centers, widths, amps):
        env += a * np.exp(-0.5 * ((t - c) / w) ** 2)
    env += 0.10 * np.exp(-0.5 * ((t - 0.12) / 0.085) ** 2)
    sos = bandpass_sos(1800.0, 6500.0, order=3)
    left = sosfilt(sos, rng.normal(0.0, 1.0, n))
    right = sosfilt(sos, rng.normal(0.0, 1.0, n))
    # crinkle grit modulation
    grit_l = 0.78 + 0.22 * rng.random(n)
    grit_r = 0.78 + 0.22 * rng.random(n)
    sig = np.vstack([left * env * grit_l, right * env * grit_r])
    return fade_edges(normalize(sig), fade_in_ms=0.8, fade_out_ms=12.0)


def boing_comedy():
    dur = DURATIONS["boing_comedy"]
    t, n = tgrid(dur)
    rise = 1.0 - np.exp(-t / 0.085)
    wobble = 52.0 * np.exp(-t / 0.185) * np.sin(2.0 * np.pi * 9.2 * t)
    f = 160.0 + 260.0 * rise + wobble
    f = np.clip(f, 65.0, 950.0)
    phase = integrate_phase(f)
    fm = 1.65 * np.exp(-t / 0.15) * np.sin(2.0 * np.pi * 10.5 * t)
    carrier = np.sin(phase + fm) + 0.36 * np.sin(2.0 * phase + 0.6 + 0.5 * fm)
    bounce = 0.72 + 0.28 * np.cos(2.0 * np.pi * 6.2 * t) * np.exp(-t / 0.24)
    env = (1.0 - np.exp(-t / 0.0018)) * bounce * np.exp(-t / 0.20)
    sig = carrier * env
    sig = stereo_from_pair(sig, sig)
    return fade_edges(normalize(sig), fade_in_ms=1.2, fade_out_ms=24.0)


def record_scratch():
    dur = DURATIONS["record_scratch"]
    t, n = tgrid(dur)
    rng = rng_for("record_scratch")
    knots_t = np.array([0.0, 0.060, 0.120, 0.168, 0.228, dur])
    knots_f = np.array([260.0, 1520.0, 310.0, 1780.0, 350.0, 880.0])
    f = np.exp(np.interp(t, knots_t, np.log(knots_f)))
    phase = integrate_phase(f)
    frac = (phase / (2.0 * np.pi)) % 1.0
    saw = 2.0 * frac - 1.0
    zip_tone = 0.62 * saw + 0.50 * np.sin(2.01 * phase + 0.2)
    seg_env = np.zeros(n)
    for k in range(len(knots_t) - 1):
        a, b = knots_t[k], knots_t[k + 1]
        mask = (t >= a) & (t <= b)
        x = (t[mask] - a) / max(b - a, 1e-6)
        seg_env[mask] = 0.18 + 0.82 * (np.sin(np.pi * x) ** 0.65)
    zip_sig = sosfilt(bandpass_sos(140.0, 5200.0, order=2), zip_tone) * seg_env
    # sparse vinyl crackle impulses
    crackle = np.zeros(n)
    for _ in range(70):
        pos = int(rng.integers(0, n))
        length = min(n - pos, int(SR * 0.004))
        if length <= 0:
            continue
        tt = np.arange(length) / SR
        amp = 0.18 + 0.55 * rng.random()
        crackle[pos:pos + length] += amp * rng.normal(0.0, 1.0, length) * np.exp(-tt / 0.0008)
    crackle = sosfilt(highpass_sos(1500.0, order=2), crackle)
    crackle_env = 0.55 + 0.45 * np.exp(-t / 0.16)
    hiss = sosfilt(highpass_sos(2800.0, order=2), rng.normal(0.0, 1.0, n)) * 0.045
    mono = 0.80 * zip_sig + 0.60 * crackle * crackle_env + hiss * seg_env
    sig = stereo_from_pair(mono, mono)
    return fade_edges(normalize(sig), fade_in_ms=1.0, fade_out_ms=12.0)


def scribble_pencil():
    dur = DURATIONS["scribble_pencil"]
    t, n = tgrid(dur)
    rng = rng_for("scribble_pencil")
    frame = 1.0 / 12.0
    env = np.zeros(n)
    n_frames = int(np.ceil(dur / frame))
    for k in range(n_frames):
        start = k * frame + 0.004
        length = float(rng.uniform(0.046, 0.070))
        amp = float(rng.uniform(0.58, 1.00))
        end = min(dur, start + length)
        if end <= start:
            continue
        mask = (t >= start) & (t < end)
        x = (t[mask] - start) / (end - start)
        stroke_env = np.sin(np.pi * np.clip(x, 0.0, 1.0)) ** 0.55
        # graphite tooth variation inside each 12fps stroke
        tooth = 0.78 + 0.22 * np.sin(2.0 * np.pi * (31.0 + 3.0 * k) * (t[mask] - start))
        env[mask] = np.maximum(env[mask], amp * stroke_env * tooth)
    graphite_l = sosfilt(bandpass_sos(2200.0, 5500.0, order=3), rng.normal(0.0, 1.0, n))
    graphite_r = sosfilt(bandpass_sos(2200.0, 5500.0, order=3), rng.normal(0.0, 1.0, n))
    body_l = sosfilt(bandpass_sos(420.0, 1100.0, order=2), rng.normal(0.0, 1.0, n))
    body_r = sosfilt(bandpass_sos(420.0, 1100.0, order=2), rng.normal(0.0, 1.0, n))
    left = (graphite_l + 0.10 * body_l) * env
    right = (graphite_r + 0.10 * body_r) * env
    sig = np.vstack([left, right])
    return fade_edges(normalize(sig), fade_in_ms=1.0, fade_out_ms=10.0)


def wrong_buzz():
    dur = DURATIONS["wrong_buzz"]
    t, n = tgrid(dur)
    phase1 = 2.0 * np.pi * 145.0 * t
    phase2 = 2.0 * np.pi * 153.0 * t
    saw1 = 2.0 * (((phase1 / (2.0 * np.pi)) % 1.0)) - 1.0
    saw2 = 2.0 * (((phase2 / (2.0 * np.pi)) % 1.0)) - 1.0
    buzz = 0.52 * saw1 + 0.52 * saw2 + 0.12 * np.sin(2.0 * np.pi * 72.5 * t)
    buzz = sosfilt(lowpass_sos(1150.0, order=3), buzz)
    buzz = np.tanh(1.35 * buzz)
    env = (1.0 - np.exp(-t / 0.0022)) * (0.82 + 0.18 * np.exp(-t / 0.18))
    sig = buzz * env
    sig = stereo_from_pair(sig, sig)
    return fade_edges(normalize(sig), fade_in_ms=1.2, fade_out_ms=22.0)


SYNTH = {
    "whoosh_soft": whoosh_soft,
    "whoosh_fast": whoosh_fast,
    "pop_bubble": pop_bubble,
    "ui_click": ui_click,
    "chime_success": chime_success,
    "riser_tension": riser_tension,
    "bass_hit": bass_hit,
    "paper_flip": paper_flip,
    "boing_comedy": boing_comedy,
    "record_scratch": record_scratch,
    "scribble_pencil": scribble_pencil,
    "wrong_buzz": wrong_buzz,
}


def write_wav(path, stereo):
    data = np.asarray(stereo, dtype=np.float64)
    if data.ndim == 1:
        data = np.vstack([data, data])
    pcm = np.clip(np.round(data * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.T.tobytes())


def main():
    parser = argparse.ArgumentParser(description="Procedural vlog SFX generator")
    parser.add_argument("--out-dir", default="sfx")
    parser.add_argument("--only", default=None, help="comma-separated patch names")
    parser.add_argument("--list", action="store_true", help="list patch names")
    args = parser.parse_args()
    if args.list:
        print("\n".join(NAMES))
        return
    selected = NAMES if not args.only else [name.strip() for name in args.only.split(",") if name.strip()]
    unknown = [name for name in selected if name not in SYNTH]
    if unknown:
        raise SystemExit("unknown patch(es): " + ", ".join(unknown))
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name in selected:
        stereo = SYNTH[name]()
        if stereo.shape != (2, int(round(SR * DURATIONS[name]))):
            raise RuntimeError(f"unexpected shape for {name}: {stereo.shape}")
        write_wav(out / f"{name}.wav", stereo)


if __name__ == "__main__":
    main()
