"""Measure the finished film and its sound. Nothing is listened to here, and the report says so.   anime PROJECT measure [FILM.mp4] [whisper=1]

Checks: frames, length, black and frozen passages, flashes that can trigger seizures, loudness, true peak, hits of timeline.json, silences of score.py, windows and clearness of every line.
whisper=1 lets Whisper large-v3 write down each line from the finished mix (3 GB download at the first use, CPU). Calm lines should come back right, screams never do.
-> audio/report.md
"""
import json
import re
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy import signal

from dsp import *
from flash import report as flashes
from studio_env import P, ROOT, TL, options, there

import score

HERE = P / "audio"


def env_ms(x, ms=2.0):
    h = max(1, int(SR * ms / 1000))
    return np.sqrt(np.convolve(x * x, np.ones(h) / h, "same"))


def onset_log(x, t, lo=0.06, hi=0.08, hpf=60):
    """Steepest rise of the 1 ms envelope in dB (3 ms difference) inside [t-lo, t+hi], only where the level is within 20 dB of the window peak."""
    m = hp(x, hpf) if hpf else x
    a, b = max(0, int((t - lo) * SR)), int((t + hi) * SR)
    e = env_ms(m[a:b], 1.0)
    if e.max() < 1e-5:
        return None, -120.0
    s3 = int(0.003 * SR)
    L = 20 * np.log10(e + 1e-7)
    d = L[s3:] - L[:-s3]
    ok = e[s3:] > 0.1 * e.max()
    d = np.where(ok, d, -1e9)
    k = int(np.argmax(d))
    j = k
    while j > 0 and e[j] > 0.3 * e[k + s3]:
        j -= 1
    return (a + j) / SR, 20 * np.log10(e.max())


def band_power(x, lo=300, hi=4000):
    return signal.sosfilt(signal.butter(4, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def ffmpeg(path, *filters):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), *filters, "-f", "null", "-"], capture_output=True, text=True).stderr


def loudness(path):
    t = ffmpeg(path, "-vn", "-af", "ebur128=peak=true:framelog=quiet")
    g = lambda pat: float(re.findall(pat, t)[-1])
    return g(r"I:\s+(-?[\d.]+) LUFS"), g(r"Peak:\s+(-?[\d.]+) dBFS")


def main():
    args, opt = options(sys.argv[1:])
    md, bad = ["# Measurements", "", "Everything here is measured, nobody has listened to it.", ""], []

    def check(ok, text):
        md.append(("- ok: " if ok else "- **PROBLEM**: ") + text)
        if not ok:
            bad.append(text)

    if args:
        args[0] = str(there(args[0]))
        q = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames,width,height,duration", "-of", "json", args[0]],
                           capture_output=True, text=True, check=True)
        v = json.loads(q.stdout)["streams"][0]
        check(int(v["nb_read_frames"]) == TL["frames"], f"film has {v['nb_read_frames']} frames, timeline {TL['frames']}; {v['width']}x{v['height']}, {float(v['duration']):.3f} s")
        t = ffmpeg(args[0], "-vf", "blackdetect=d=0.08:pix_th=0.06,freezedetect=n=-65dB:d=0.25", "-an")
        spots = re.findall(r"(black_start:[\d.]+ black_end:[\d.]+|freeze_start: [\d.]+)", t)
        check(not spots, "no black and no frozen passage" if not spots else "black or frozen: " + ", ".join(spots))
        for ok, text in flashes(args[0]):
            check(ok, text)
        i, tp = loudness(args[0])
        check(abs(i + 14) < 0.7 and tp <= -0.5, f"film: {i} LUFS, true peak {tp} dBTP")
    mix, sr = sf.read(HERE / "mix.wav")
    check(sr == SR and len(mix) == N, f"mix.wav has {len(mix)} samples, wanted {N}")
    stems = {k: sf.read(HERE / f"stems/{k}.wav")[0].T for k in ("voice", "music", "sfx")}
    m = mix.mean(1)
    md += ["", "## Hits", "", "Onset in the mix minus the time in timeline.json. Risers and tails right before a hit can fool this value.", ""]
    for name, beat in TL["hits"].items():
        t, _ = onset_log(m, bt(beat))
        md.append(f"- {name}, beat {beat}: " + ("nothing found" if t is None else f"{(t - bt(beat)) * 1000:+.0f} ms"))
    md += ["", "## Silences of the music", ""]
    for a, b in score.SILENCE:
        x = stems["music"][:, int(bt(a) * SR) + 480:int(bt(b) * SR) - 480]
        lv = 20 * np.log10(np.abs(x).max() + 1e-12)
        check(lv < -60, f"beats {a} to {b}: music peak {max(lv, -200):.0f} dB")
    md += ["", "## Lines", "", "Clearness = voice minus everything else in 300 to 4000 Hz. Below 4 dB a line is hard to understand.", ""]
    f = HERE / "voice.json"
    rest, vo = (stems["music"] + stems["sfx"]).mean(0), stems["voice"].mean(0)
    for l in json.loads(f.read_text())["lines"] if f.exists() else []:
        s = slice(int(l["start"] * SR), int((l["start"] + l["speech_duration"]) * SR))
        c = 10 * np.log10(((band_power(vo[s]) ** 2).mean() + 1e-20) / ((band_power(rest[s]) ** 2).mean() + 1e-20))
        said = ""
        if opt.get("whisper"):
            said = ", Whisper heard: " + transcribe(m[int(max(0, l["start"] - 0.3) * SR):int((l["start"] + l["window"] + 0.6) * SR)], opt.get("lang", "ja"))
        check(l["fits"] and c >= 4, f"line {l['n']} {l['who']}: fits {l['fits']}, clearness {c:.1f} dB, {l['text']}{said}")
    (HERE / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print("\nPROBLEMS:", len(bad))


_model = None


def transcribe(x, lang):
    global _model
    from faster_whisper import WhisperModel
    _model = _model or WhisperModel("large-v3", device="cpu", compute_type="int8", download_root=str(ROOT / "models/whisper"), cpu_threads=8)
    seg, _ = _model.transcribe(signal.resample_poly(x, 1, 3).astype(np.float32), language=lang, beam_size=5, condition_on_previous_text=False, no_speech_threshold=0.9, temperature=0.0)
    return " ".join(s.text.strip() for s in seg)


if __name__ == "__main__":
    main()
