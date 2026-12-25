"""Tempo + beat phase of a music clip by comb scoring on an onset envelope (tempo range +-7.5 % around the target, 0.05 BPM steps)."""
import numpy as np, librosa, soundfile as sf

def analyse(path, target, sr=24000, hop=96, bpm=None):                                   # bpm: tempo known from look.py tempo, then only the phase is searched
    y, _ = librosa.load(path, sr=sr, mono=True)
    # drums-weighted onset envelope: full band spectral flux + low band
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, n_fft=1024, aggregate=np.median, lag=1, max_size=3)
    env = env / (env.max() + 1e-9)
    fps = sr / hop
    n = len(env)
    best = (-1, None, None)
    for T in (np.arange(target * 0.925, target * 1.075, 0.05) if bpm is None else np.arange(bpm - 0.3, bpm + 0.31, 0.05)):
        p = 60 / T * fps
        for ph in np.arange(0, p, 0.5):
            pos = ph + p * np.arange(int((n - ph) / p))
            idx = np.round(pos).astype(int)
            idx = idx[idx < n]
            score = env[idx].mean() * (1 + 0.0 * len(idx))
            # downbeat bonus not used: beat phase only
            if score > best[0]:
                best = (score, T, ph / fps)
    return dict(tempo=float(best[1]), phase=float(best[2]), score=float(best[0]), dur=len(y) / sr)
