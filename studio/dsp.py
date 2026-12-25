"""Small numpy/scipy sound toolbox. 48 kHz, float64, stereo arrays are (2, N). BPM and length come from timeline.json."""
import numpy as np
from scipy import signal

from studio_env import TL

SR = 48000
BPM = TL["bpm"]
BEAT = 60 / BPM
TOTAL_S = TL["seconds"]
N = int(round(TOTAL_S * SR))


def bt(beat):
    """beat -> seconds"""
    return beat * BEAT


def rng(seed):
    return np.random.default_rng(seed)


def tt(dur):
    return np.arange(int(dur * SR)) / SR


def sos(kind, f, order=2):
    return signal.butter(order, f, kind, fs=SR, output="sos")


def hp(x, f, order=2):
    return signal.sosfilt(sos("highpass", f, order), x, axis=-1)


def lp(x, f, order=2):
    return signal.sosfilt(sos("lowpass", min(f, SR * 0.49), order), x, axis=-1)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(sos("bandpass", [lo, min(hi, SR * 0.49)], order), x, axis=-1)


def noise(dur, r):
    return r.standard_normal(int(dur * SR))


def expenv(n, tau, attack=0.001):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-5), 0, 1)
    return a * np.exp(-t / tau)


def sweep_phase(f):
    return 2 * np.pi * np.cumsum(f) / SR


def tone_sweep(dur, f0, f1, curve="exp"):
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    f = f0 * (f1 / f0) ** u if curve == "exp" else f0 + (f1 - f0) * u
    return np.sin(sweep_phase(f))


def sweep_filter(x, f0, f1, q=2.0, kind="bandpass"):
    """Block-wise band-pass with a centre frequency sliding exponentially f0 -> f1 (filter state carried over)."""
    n = len(x)
    out = np.zeros(n)
    blk = 512
    zi = None
    for i in range(0, n, blk):
        u = i / max(1, n - 1)
        fc = f0 * (f1 / f0) ** u
        fc = min(max(fc, 30), SR * 0.45)
        s = signal.butter(2, [fc / (1 + 0.5 / q), min(fc * (1 + 0.5 / q), SR * 0.49)], "bandpass", fs=SR, output="sos")
        if zi is None:
            zi = np.zeros((s.shape[0], 2))
        out[i:i + blk], zi = signal.sosfilt(s, x[i:i + blk], zi=zi)
    return out


def fade(x, a=0.002, b=0.01):
    x = x.copy()
    na, nb = int(a * SR), int(b * SR)
    if na:
        x[..., :na] *= np.linspace(0, 1, na)
    if nb:
        x[..., -nb:] *= np.linspace(1, 0, nb)
    return x


def soft(x, d=2.0):
    return np.tanh(x * d) / np.tanh(d)


def ir(rt60, seed, pre=0.02, dark=5000, ch=2):
    n = int(SR * rt60 * 1.15)
    t = np.arange(n) / SR
    r = rng(seed)
    out = np.zeros((ch, n))
    for c in range(ch):
        z = r.standard_normal(n) * 10 ** (-60 * t / rt60 / 20)
        z = signal.sosfilt(sos("lowpass", dark, 1), z) * (1 - np.exp(-t / 0.015))
        k = int(pre * SR)
        out[c, k:] = z[: n - k]
    return out / np.sqrt((out[0] ** 2).sum())


def reverb(x, rt60, wet=0.3, seed=1, pre=0.02, dark=5000):
    """x mono or stereo -> stereo with tail (length grows)."""
    if x.ndim == 1:
        x = np.stack([x, x])
    imp = ir(rt60, seed, pre, dark)
    tail = np.stack([signal.fftconvolve(x[c], imp[c]) for c in range(2)])
    out = np.zeros_like(tail)
    out[:, : x.shape[1]] += x
    g = wet * (np.abs(x).max() + 1e-9) / (np.abs(tail).max() + 1e-9)
    return out + tail * g


def pan(x, p):
    """mono -> stereo, p in [-1, 1], equal power"""
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)])


def stereo(x):
    return np.stack([x, x]) if x.ndim == 1 else x


def place(canvas, x, t0, gain=1.0):
    """Add x (mono/stereo) into canvas (2,N) starting at t0 seconds; sub-sample exact to the nearest sample."""
    x = stereo(x) * gain
    i = int(round(t0 * SR))
    if i >= canvas.shape[1] or i + x.shape[1] <= 0:
        return
    a = max(0, -i)
    b = min(x.shape[1], canvas.shape[1] - i)
    canvas[:, i + a:i + b] += x[:, a:b]


def db(g):
    return 10 ** (g / 20)


def S(*xs):
    """Sum arrays of different length (mono or stereo mixed) padded with zeros at the end."""
    xs = [np.asarray(x) for x in xs]
    st = any(x.ndim == 2 for x in xs)
    m = max(x.shape[-1] for x in xs)
    out = np.zeros((2, m) if st else m)
    for x in xs:
        if st and x.ndim == 1:
            x = np.stack([x, x])
        out[..., : x.shape[-1]] += x
    return out
