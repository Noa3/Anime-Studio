"""Synthesised sounds, numpy only. The transient lies at sample 0 unless noted. Placed on the beat by events() and hits() in score.py of the project."""
import numpy as np
from scipy import signal

from dsp import *


def thump(dur=0.6, f0=110, f1=38, tau=0.18, click=0.5, seed=1):
    r = rng(seed)
    n = int(dur * SR)
    body = tone_sweep(dur, f0, f1) * expenv(n, tau, 0.0008)
    c = lp(noise(dur, r), 3000) * expenv(n, 0.008, 0.0002) * click
    return body + c


def boom(dur=3.0, tail=2.4, seed=2, power=1.0, bright=1.0):
    r = rng(seed)
    n = int(dur * SR)
    sub = tone_sweep(dur, 70, 28) * expenv(n, 0.7, 0.001)
    rumble = lp(noise(dur, r), 260, 3) * expenv(n, 0.9 * tail / 2.4, 0.001) * 5
    crack = bp(noise(dur, r), 600, 9000) * expenv(n, 0.07, 0.0003) * 1.2 * bright
    deb = hp(noise(dur, r), 1500) * expenv(n, 0.35, 0.03) * 0.25 * bright
    x = soft((sub + rumble + crack + deb) * power, 1.3)
    return reverb(x, tail, 0.25, seed)


def whoosh(dur, f0, f1, q=1.5, shape=2.0, seed=3, rev=False, gain=1.0):
    r = rng(seed)
    n = int(dur * SR)
    x = sweep_filter(noise(dur, r), f0, f1, q)
    u = np.linspace(0, 1, n)
    if not rev:
        env = (u ** shape) * np.clip((1 - u) * 20, 0, 1)
    else:
        env = ((1 - u) ** shape) * np.clip(u * 20, 0, 1)
    x = x * env
    return x / (np.abs(x).max() + 1e-9) * gain


def riser(dur, f0=200, f1=9000, seed=4):
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    w = sweep_filter(noise(dur, rng(seed)), f0, f1, 1.2)
    w = w / (np.abs(w).max() + 1e-9)
    return w * u ** 2.2 + tone_sweep(dur, f0 * 0.5, f1 * 0.25) * 0.25 * u ** 2


def impact(f0=90, tau=0.25, metal=False, seed=5, dur=1.2, gain=1.0):
    r = rng(seed)
    n = int(dur * SR)
    x = thump(dur, f0 * 1.6, f0 * 0.5, tau, 0.7, seed)
    x += bp(noise(dur, r), 300, 6000) * expenv(n, 0.05, 0.0003) * 0.8
    if metal:
        t = tt(dur)
        for k, f in enumerate([523, 1210, 1890, 2740, 3560]):
            x += np.sin(2 * np.pi * f * t) * expenv(n, 0.35 - 0.04 * k, 0.0005) * 0.08
    return soft(x, 1.4) * gain


def shock_ring(dur=1.4, seed=6, f0=3500, f1=250):
    r = rng(seed)
    n = int(dur * SR)
    x = sweep_filter(noise(dur, r), f0, f1, 1.0) * expenv(n, 0.35, 0.002)
    ring = np.sin(2 * np.pi * 1760 * tt(dur)) * expenv(n, 0.6, 0.002) * 0.08
    return x / (np.abs(x).max() + 1e-9) * 0.7 + ring


def bell(freq, dur=1.2, tau=0.5, partials=(1, 2.76, 5.4, 8.9), amp=(1, 0.5, 0.25, 0.12)):
    t = tt(dur)
    n = len(t)
    x = np.zeros(n)
    for p, a in zip(partials, amp):
        x += np.sin(2 * np.pi * freq * p * t) * a * expenv(n, tau / (1 + p / partials[-1]), 0.0005)
    return x


def sparkle(dur=1.0, seed=7, lo=3000, hi=11000, count=28, tau=0.18):
    r = rng(seed)
    n = int(dur * SR)
    x = np.zeros(n)
    m = int(0.25 * SR)
    for k in range(count):
        t0 = int(r.uniform(0, 0.6 * dur) * SR)
        f = r.uniform(lo, hi)
        s = np.sin(2 * np.pi * f * np.arange(m) / SR) * expenv(m, tau * r.uniform(0.3, 1), 0.0005) * r.uniform(0.2, 1)
        seg = min(m, n - t0)
        x[t0:t0 + seg] += s[:seg]
    return x / (np.abs(x).max() + 1e-9)


def glass(dur=1.2, seed=8, count=60):
    r = rng(seed)
    n = int(dur * SR)
    x = hp(noise(dur, r), 2500) * expenv(n, 0.05, 0.0002) * 0.6
    for k in range(count):
        t0 = int(abs(r.normal(0, 0.25 * dur)) * SR)
        if t0 > n - 4000:
            continue
        f = r.uniform(2500, 9500)
        m = int(r.uniform(0.04, 0.2) * SR)
        s = np.sin(2 * np.pi * f * np.arange(m) / SR) * expenv(m, 0.03, 0.0003) * r.uniform(0.2, 0.8)
        seg = min(m, n - t0)
        x[t0:t0 + seg] += s[:seg]
    return x / (np.abs(x).max() + 1e-9)


def click(dur=0.02, f=2500, seed=9, gain=1.0):
    n = int(dur * SR)
    return bp(noise(dur, rng(seed)), f * 0.6, f * 1.6) * expenv(n, dur / 4, 0.0002) * gain


def step(seed):
    r = rng(seed)
    x = thump(0.25, 140, 55, 0.05, 0.6, seed) * 0.8
    s2 = np.zeros(len(x))
    m = int(0.12 * SR)
    s2[:m] = lp(noise(0.12, r), 1800) * expenv(m, 0.03, 0.0005) * 0.5
    return x + s2


def wind(dur, seed=10, gain=0.5):
    r = rng(seed)
    x = sweep_filter(noise(dur, r), 250, 700, 0.8)
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(0.5 + 0.2 * lp(noise(dur, r), 1)) / SR)
    gust = lp(noise(dur, r), 0.8, 1) * 6
    env = np.clip(0.5 + gust, 0.1, 1.2) * lfo
    y = x * env
    return y / (np.abs(y).max() + 1e-9) * gain


def choir(dur, freq=220, gain=0.3):
    t = tt(dur)
    x = np.zeros(len(t))
    for k, d in enumerate([-0.012, 0, 0.012, 0.02]):
        for h, a in [(1, 1), (2, 0.5), (3, 0.35), (4, 0.2)]:
            x += np.sin(2 * np.pi * freq * (1 + d) * h * t + k) * a
    x = bp(x, 150, 3500)
    env = np.minimum(1, np.minimum(t / 0.3, (dur - t) / 0.3).clip(0, None))
    return x * env / (np.abs(x).max() + 1e-9) * gain


def ramp(d, p=1.0):
    return np.linspace(0, 1, int(d * SR)) ** p


def brass(freqs, dur, attack=0.04, rel=0.25, vib=0.0, bright=1.0, gain=0.3):
    t = tt(dur)
    n = len(t)
    out = np.zeros(n)
    for k, f in enumerate(freqs):
        for d in (-0.004, 0.004):
            ph = 2 * np.pi * f * (1 + d) * t + (6 * vib * np.sin(2 * np.pi * 5.5 * t) if vib else 0)
            out += signal.sawtooth(ph) * 0.5
    out = lp(out, 1800 * bright + 2500 * bright * np.minimum(1, t / 0.15).mean(), 2)
    env = np.minimum(1, t / attack) * np.minimum(1, np.maximum(0, (dur - t) / rel))
    return out * env / (np.abs(out).max() + 1e-9) * gain


def timpani(f=70, dur=1.6):
    return thump(dur, f * 1.4, f, 0.45, 0.4, 1)


def hz(m):
    """MIDI note -> Hz, 69 = 440"""
    return 440 * 2 ** ((m - 69) / 12)
