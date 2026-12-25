"""Music and effects of the project.

anime PROJECT musicgen [section ...] [seeds=8]    candidates with ACE-Step -> W/music_raw/<section>_s<seed>.flac
anime PROJECT sound                               clips of PLAN + synthesised layers + effects -> stems, then the mix

score.py of the project holds SECTIONS (prompts), PICK (chosen clip, tempo, anchor), PLAN (which beats go where), SILENCE, layers(), hits() and events().
Every clip is stretched to the exact tempo, aligned to a bar line and cut on beats.
"""
import json
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf

import beatgrid
from dsp import *
from studio_env import W, options

import score

REPORT = {}
SEEDS = [11, 23, 47, 91, 123, 211, 307, 409, 503, 601, 701, 809]


def stretch(src, dst, ratio, semitones):
    """ratio: new length / old length. The Rubber Band program (R3 engine) sounds best, the ffmpeg filter is the fallback."""
    if shutil.which("rubberband"):
        cmd = ["rubberband", "-3", "-q", "-t", f"{ratio:.6f}", "-p", str(semitones), str(src), str(dst)]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", f"rubberband=tempo={1 / ratio:.6f}:pitch={2 ** (semitones / 12):.6f}:pitchq=quality", "-c:a", "pcm_s24le", str(dst)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def load_aligned(sec, seed, anchor=None, semitones=0, bpm=None):
    """Stretch to the tempo of the film, return (stereo array, offset seconds of the first bar line). anchor: second in the raw clip at which the section really starts
    (band entry, read from a spectrogram, see look); it is snapped to the next beat and used instead of the guess from the low band. semitones: key change."""
    src = W / "music_raw" / f"{sec}_s{seed}.flac"
    a = beatgrid.analyse(str(src), BPM, bpm=bpm)
    ratio = a["tempo"] / BPM
    x, sr = sf.read(src, dtype="float64")
    assert sr == SR
    if abs(ratio - 1) > 0.0004 or semitones:
        tin, tout = W / f"tmp_{sec}{semitones}_in.wav", W / f"tmp_{sec}{semitones}_out.wav"
        sf.write(tin, x, SR, subtype="PCM_24")
        stretch(tin, tout, ratio, semitones)
        x, _ = sf.read(tout, dtype="float64")
    x = x.T if x.ndim == 2 else np.stack([x, x])
    phase = a["phase"] * ratio
    # bar line: the beat modulo 4 with the strongest low-band energy
    low = lp(x.mean(0), 200)
    nb = int((x.shape[1] / SR - phase) / BEAT)
    e = []
    for k in range(nb):
        i = int((phase + k * BEAT) * SR)
        e.append(np.sqrt((low[i:i + int(0.08 * SR)] ** 2).mean()) if i + int(0.08 * SR) < len(low) else 0)
    e = np.array(e)
    o = int(np.argmax([e[j::4].mean() for j in range(4)]))
    off = phase + o * BEAT
    if anchor is not None:
        off = phase + round((anchor * ratio - phase) / BEAT) * BEAT
    a.update(ratio=ratio, bar_offset_beats=o, first_bar_s=off)
    REPORT[f"{sec}_s{seed}_{semitones:+d}"] = a
    return x, off


class Seg:
    """Cut `n_beats` beats starting at clip beat `cb` (relative to the clip's bar line) into the canvas at beat `db`."""
    def __init__(self, clip, off):
        self.x, self.off = clip, off

    def cut(self, cb, n_beats, fin=0.004, fout=0.012):
        i = int(round((self.off + cb * BEAT) * SR))
        n = int(round(n_beats * BEAT * SR))
        seg = self.x[:, i:i + n].copy()
        if seg.shape[1] < n:
            seg = np.pad(seg, ((0, 0), (0, n - seg.shape[1])))
        return fade(seg, fin, fout)


def rms(x):
    return float(np.sqrt((x ** 2).mean()) + 1e-12)


def build_music():
    cv, clips, levels = np.zeros((2, N)), {}, {}
    for name, p in score.PICK.items():                                           # {"seed": 23, "bpm": 161.4, "anchor": 1.48, "clip": "chorus", "up": 2}
        clips[name] = Seg(*load_aligned(p.get("clip", name), p["seed"], p.get("anchor"), p.get("up", 0), p.get("bpm")))
    for name, cb, dest, nb, gain, *more in score.PLAN:                           # clip, beat inside the clip, beat of the film, length in beats, gain in dB, rise in dB
        c = clips[name]
        levels.setdefault(name, rms(c.x[:, int(c.off * SR):int((c.off + 14 * BEAT) * SR)]))
        seg = c.cut(cb, nb, 0.004, 0.012) / levels[name] * 0.12 * db(gain)      # all clips equally loud, then the gain of the plan
        if more:                                                                 # a bed that starts lower and grows
            seg *= db(-more[0]) + (1 - db(-more[0])) * np.linspace(0, 1, seg.shape[1]) ** 1.5
        place(cv, seg, bt(dest))
    beds, hits = np.zeros((2, N)), np.zeros((2, N))
    score.layers(beds)
    score.hits(hits)
    cv += beds + hits * db(-8)
    for a, b in score.SILENCE:                                                   # nothing survives here, no layer either
        cv[:, int(bt(a) * SR):int(bt(b) * SR)] = 0
    return cv


def build_sfx():
    cv, events = np.zeros((2, N)), []

    def ev(name, beat, x, gain=1.0, p=0.0, dt=0.0):
        """Place sound x (mono with pan p, or stereo) on a beat, dt seconds later."""
        events.append(dict(name=name, beat=beat, t=bt(beat) + dt))
        place(cv, x if x.ndim == 2 else pan(x, p), bt(beat) + dt, gain)
    score.events(ev)
    (W / "sfx_events.json").write_text(json.dumps(events, indent=1))
    print("SFX", len(events), "events")
    return cv


if __name__ == "__main__":
    args, opt = options(sys.argv[2:])
    if sys.argv[1] == "gen":
        jobs = []
        for name in args or score.SECTIONS:
            for s in SEEDS[:int(opt.get("seeds", 8))]:
                out = W / "music_raw" / f"{name}_s{s}.flac"
                if not out.exists():
                    jobs.append(dict(label=f"{name}_s{s}", kind="music", seed=s, bpm=BPM, out=str(out), **score.SECTIONS[name]))
        if not jobs:
            sys.exit("all candidates exist")
        f = W / "jobs_music.json"
        f.write_text(json.dumps(jobs, indent=1, ensure_ascii=False))
        from run import run
        run(f)
    else:
        np.save(W / "sfx_stem.npy", build_sfx().astype(np.float32))
        np.save(W / "music_stem.npy", build_music().astype(np.float32))
        (W / "music_report.json").write_text(json.dumps(REPORT, indent=1))
        import mix
        mix.main()
