"""Final mix: places the voice files, rides music and effects under every line (voice minus rest in 300-4000 Hz), sets the loudness with a true-peak limiter.
-> audio/mix.wav, audio/mix_novoice.wav, audio/stems/{voice,music,sfx}.wav, 48 kHz stereo 24 bit, exactly as long as the timeline."""
import json

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

from dsp import *
from studio_env import P, W

import acting

HERE = P / "audio"
TARGET_LUFS = -14.0
CEIL_DB = -1.3                                                                   # ceiling of the limiter; the true peak of the finished file has to stay below -1 dBTP
BLOCK_GOAL = 3.0                                                                 # dB, every 200 ms block of speech should be this far above music and effects
MARGIN_GOAL = 4.5                                                                # dB, average of a line
BAND = (300, 4000)


def band(x, lo=BAND[0], hi=BAND[1]):
    return signal.sosfilt(signal.butter(4, [lo, hi], "bandpass", fs=SR, output="sos"), x, axis=-1)


def smooth_gain(g_db, atk=0.06, rel=0.25):
    """g_db: per-sample desired gain in dB (<=0). Fast attack, slow release smoothing of the reduction."""
    out = np.zeros_like(g_db)
    a, r = np.exp(-1 / (atk * SR)), np.exp(-1 / (rel * SR))
    y = 0.0
    # vectorised via blocks would be faster; sample loop on a 10 ms grid is enough
    step = int(0.005 * SR)
    for i in range(0, len(g_db), step):
        tgt = g_db[i:i + step].min()
        y = tgt + (y - tgt) * (a ** step if tgt < y else r ** step)
        out[i:i + step] = y
    return out


def limiter(x, ceil_db):
    """Look-ahead true-peak limiter (4x oversampled detection), same gain on both channels."""
    ceil = db(ceil_db)
    up = signal.resample_poly(x, 4, 1, axis=1)
    pk = np.abs(up).max(0)
    pk = pk.reshape(-1, 4).max(1)[: x.shape[1]]
    g = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    la = int(0.003 * SR)
    from scipy.ndimage import minimum_filter1d
    g = minimum_filter1d(g, 2 * la + 1, mode="nearest")
    # smooth with a 3 ms Hann average (keeps the minimum because the window is the same size as the lookahead)
    w = np.hanning(2 * la + 1)
    w /= w.sum()
    gs = np.convolve(np.pad(g, (la, la), mode="edge"), w, "valid")[: len(g)]
    return x * gs, gs


def main():
    vj = json.loads((HERE / "voice.json").read_text()) if (HERE / "voice.json").exists() else dict(lines=[])
    for nm in ("music_stem", "sfx_stem"):
        assert np.isfinite(np.load(W / f"{nm}.npy")).all(), nm
    music = np.load(W / "music_stem.npy").astype(np.float64)
    sfxs = np.load(W / "sfx_stem.npy").astype(np.float64)
    sfxs = sfxs / (np.abs(sfxs).max() + 1e-12) * 0.9
    music = music / np.sqrt((music ** 2).mean() + 1e-12) * 0.08          # rough starting levels
    sfxs = sfxs * 0.6
    # soft peak control before the master limiter so that single booms do not pull the whole mix (and the voice) down
    sfxs = 0.30 * np.tanh(sfxs / 0.30)
    music = 0.30 * np.tanh(music / 0.30)
    voice = np.zeros((2, N))
    wins = []
    for ln in vj["lines"]:
        x, sr = sf.read(HERE / ln["file"], dtype="float64")
        x = x.T
        i = int(round(ln["start"] * SR))
        wins.append(dict(n=ln["n"], i0=i, i1=i + int(ln["speech_duration"] * SR), x=x))
    params = {"lines": {}}
    # initial voice gains by role (the files are peak-normalised): screams and boss louder than whispers
    gains = {l["n"]: acting.ROLES[l["who"]].get("gain", 0.5) for l in vj["lines"]}
    cm = np.zeros(N)           # music reduction in dB (>=0), per sample, block-wise
    cs = np.zeros(N)           # sfx reduction in dB
    boost = {w["n"]: 0.0 for w in wins}
    blk, hop = int(0.2 * SR), int(0.1 * SR)
    for it in range(8):
        voice[:] = 0
        for w in wins:
            place(voice, w["x"], w["i0"] / SR, gains[w["n"]] * db(boost[w["n"]]))
        mus = music * db(smooth_gain(-cm, 0.03, 0.12))
        sfs = sfxs * db(smooth_gain(-cs, 0.03, 0.12))
        vb = band(voice.mean(0))
        rb = band((mus + sfs).mean(0))
        changed = False
        cm0, cs0 = cm.copy(), cs.copy()
        for w in wins:
            sl = slice(w["i0"], w["i1"])
            mean_m = 10 * np.log10(((vb[sl] ** 2).mean() + 1e-20) / ((rb[sl] ** 2).mean() + 1e-20))
            w["margin"] = mean_m
            if it < 2 and mean_m < MARGIN_GOAL and boost[w["n"]] < 3.0:
                boost[w["n"]] += min(3.0 - boost[w["n"]], MARGIN_GOAL - mean_m)
                changed = True
            pv = (vb[sl] ** 2).mean()
            for k in range(w["i0"] - hop, w["i1"] + hop, hop):
                s_ = slice(max(0, k), k + blk)
                pvb, prb = (vb[s_] ** 2).mean() + 1e-20, (rb[s_] ** 2).mean() + 1e-20
                if pvb < 0.05 * pv:
                    continue                    # pause inside the line
                need = BLOCK_GOAL - 10 * np.log10(pvb / prb)
                if need > 0.3:
                    c0, c1 = max(0, k), k + blk
                    cm[c0:c1] = np.minimum(7.0, np.maximum(cm[c0:c1], cm0[c0:c1].max() + need * 0.9))
                    cs[c0:c1] = np.minimum(5.0, np.maximum(cs[c0:c1], cs0[c0:c1].max() + need * 0.5))
                    changed = True
        if not changed:
            break
    mus = music * db(smooth_gain(-cm, 0.03, 0.12))
    sfs = sfxs * db(smooth_gain(-cs, 0.03, 0.12))
    params["lines"] = {str(w["n"]): dict(voice_gain_db=round(20 * np.log10(gains[w["n"]] * db(boost[w["n"]])), 2), margin_db_mean=round(float(w["margin"]), 2),
                                         music_duck_max_db=round(float(cm[w["i0"]:w["i1"]].max()), 2), sfx_duck_max_db=round(float(cs[w["i0"]:w["i1"]].max()), 2)) for w in wins}
    # master: gain search to reach -14 LUFS after limiting
    meter = pyln.Meter(SR)
    pre = 1.0
    for k in range(8):
        stems = [voice * pre, mus * pre, sfs * pre]
        mix = sum(stems)
        lim, gl = limiter(mix, CEIL_DB)
        lufs = meter.integrated_loudness(lim.T)
        err = TARGET_LUFS - lufs
        print(f"master iter {k}: pre {20*np.log10(pre):.2f} dB -> {lufs:.2f} LUFS", flush=True)
        if abs(err) < 0.1:
            break
        pre *= db(err)
    # same limiter gain on every stem: derive the gain curve from mix
    print("limiter: min gain %.2f dB, %.2f %% of samples reduced by more than 1 dB" % (20 * np.log10(gl.min()), 100 * (gl < db(-1)).mean()))
    params["limiter_min_gain_db"] = round(float(20 * np.log10(gl.min())), 2)
    out_stems = {"voice": voice * pre * gl, "music": mus * pre * gl, "sfx": sfs * pre * gl}
    final = out_stems["voice"] + out_stems["music"] + out_stems["sfx"]
    (HERE / "stems").mkdir(parents=True, exist_ok=True)
    for k, v in out_stems.items():
        sf.write(HERE / "stems" / f"{k}.wav", v.T, SR, subtype="PCM_24")
    sf.write(HERE / "mix.wav", final.T, SR, subtype="PCM_24")
    sf.write(HERE / "mix_novoice.wav", (out_stems["music"] + out_stems["sfx"]).T, SR, subtype="PCM_24")
    params["master_pre_gain_db"] = round(20 * np.log10(pre), 2)
    (W / "mix_params.json").write_text(json.dumps(params, indent=1))
    print("final peak dBFS", 20 * np.log10(np.abs(final).max()), "LUFS", meter.integrated_loudness(final.T))
    for n, p in params["lines"].items():
        print(n, p)


if __name__ == "__main__":
    main()
