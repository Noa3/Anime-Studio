"""See the sound, because the agent cannot hear it.

anime PROJECT look clips OUT.png chorus_s23 [...]   spectrograms of raw clips below each other, 250 to 5000 Hz, 12 s: wavy stacked lines = somebody sings, and when it starts
anime PROJECT look tempo chorus_s23 [...]           true tempo of raw clips (autocorrelation of the drums over 1 to 16 beats) -> bpm in PICK
anime PROJECT look grid                             phase of the half beats of the finished music in every PLAN section; a phase that walks means a wrong tempo
anime PROJECT look levels                           loudness of the stems per PLAN section
anime PROJECT look beats 29 41                      level of the stems for every half beat: proves stops, silences and drops
"""
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw
from scipy import signal

from studio_env import P, TL, W

HERE = P / "audio"
BEAT = 60 / TL["bpm"]
STEMS = ("stems/music.wav", "stems/voice.wav", "stems/sfx.wav", "mix.wav")


def kweight(x, sr):
    b, a = signal.butter(2, 60 / (sr / 2), "high")
    y = signal.lfilter(b, a, x)
    b, a = signal.butter(1, 1700 / (sr / 2), "high")
    return y + 0.58 * signal.lfilter(b, a, y)


def loud(x, sr):
    y = np.stack([kweight(c, sr) for c in x.T])
    return -0.691 + 10 * np.log10((y ** 2).mean(-1).sum() + 1e-12)


def env(x, sr, hop=240):
    import librosa
    lo = librosa.onset.onset_strength(y=x, sr=sr, hop_length=hop, n_fft=2048, fmax=200, n_mels=8)
    hi = librosa.onset.onset_strength(y=x, sr=sr, hop_length=hop, n_fft=1024, fmin=5000, n_mels=20)
    return lo / (lo.std() + 1e-9) + hi / (hi.std() + 1e-9), sr / hop


def raw(name):
    x, sr = sf.read(W / "music_raw" / f"{name}.flac")
    return x.mean(1), sr


def sections():
    import score
    return sorted({(p[2], p[2] + p[3]) for p in score.PLAN})


mode, args = sys.argv[1], sys.argv[2:]
if mode == "clips":
    rows = []
    for p in args[1:]:
        x, sr = raw(p)
        f, t, s = signal.stft(x[:int(12 * sr)], sr, nperseg=4096, noverlap=4096 - 480)
        s = 20 * np.log10(np.abs(s) + 1e-6)
        m = np.stack([s[np.argmin(np.abs(f - w))] for w in np.geomspace(250, 5000, 230)])[::-1]
        m = m - np.percentile(m, 30, axis=1, keepdims=True)
        im = Image.fromarray(np.clip(m * 7, 0, 255).astype(np.uint8)).resize((1300, 230))
        ImageDraw.Draw(im).text((4, 2), f"{p}   one second = {1300 * sr / max(len(x[:int(12 * sr)]), 1):.0f} px", fill=255)
        rows.append(im)
    o = Image.new("L", (1300, 232 * len(rows)))
    for k, im in enumerate(rows):
        o.paste(im, (0, k * 232))
    o.save(args[0])
    print(args[0], o.size)
elif mode == "tempo":
    for p in args:
        x, sr = raw(p)
        e, f = env(x[int(1.4 * sr):int(17 * sr)], sr)
        e = e - e.mean()
        ac = np.correlate(e, e, "full")[len(e) - 1:]
        res = []
        for bpm in np.arange(TL["bpm"] * 0.88, TL["bpm"] * 1.12, 0.1):
            s = 0
            for k in (1, 2, 4, 8, 16):
                i = k * 60 / bpm * f
                if int(i) + 1 < len(ac):
                    s += (ac[int(i)] * (1 - i % 1) + ac[int(i) + 1] * (i % 1)) / (1 - i / len(e) + 1e-9)
            res.append((s, round(float(bpm), 1)))
        print(p, [b for _, b in sorted(res)[::-1][:6]])
elif mode == "grid":
    x, sr = sf.read(HERE / STEMS[0])
    x = x.mean(1)
    for a, b in sections():
        for c in range(int(a), int(b) - 3, 6):
            d = min(b, c + 6)
            e, f = env(x[int(c * BEAT * sr):int(d * BEAT * sr)], sr)
            e = np.maximum(0, e - np.percentile(e, 75))
            z = (e * np.exp(-2j * np.pi * np.arange(len(e)) / (BEAT * f / 2))).sum() / (e.sum() + 1e-9)
            print(f"beats {c:3d}-{d:3d}: phase {np.angle(z) / 2 / np.pi * BEAT * 500:6.1f} ms, strength {abs(z):.2f}")
elif mode in ("levels", "beats"):
    data = [sf.read(HERE / n) for n in STEMS]
    spans = sections() if mode == "levels" else [(b, b + 0.5) for b in np.arange(float(args[0]), float(args[1]), 0.5)]
    for a, b in spans:
        row = []
        for n, (x, sr) in zip(STEMS, data):
            y = x[int(a * BEAT * sr):int(b * BEAT * sr)]
            v = loud(y, sr) if mode == "levels" else 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
            row.append(f"{n.split('/')[-1][:-4]} {v:6.1f}")
        print(f"beats {a:5.1f}-{b:5.1f}  " + "  ".join(row))
else:
    sys.exit(__doc__)
