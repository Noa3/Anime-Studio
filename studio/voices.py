"""Acted voices for the lines of timeline.json with VOICEVOX ENGINE (CPU, loopback only). -> audio/voice/NN_who.wav (48 kHz stereo) and audio/voice.json

anime PROJECT voices [n ...]        all lines, or only these numbers
anime PROJECT voices list [name]    speakers, styles and ids of the engine

acting.py of the project: ROLES[who] = id, credit, fx, gain;  L[n] = acting notes. A line without notes is spoken with the reading and melody of the engine.
Notes: kana (AquesTalk: ' accent, / phrase, 、 pause), speed, pitch, inton, vol, pause, ramp=(start, end), drive, reverb, tremble, breath, id (other style for this line),
edits=[(phrase, mora, dict(p=+log F0, v=vowel times, c=consonant times))], None = all, negative index from the end. wav="ref/line.wav" takes a recording instead of the engine.
Every line is sped up until it fits its window [beat, until] with its reverb tail.
"""
import io
import json
import sys
import warnings

import numpy as np
import soundfile as sf
from scipy import signal

from studio_env import P, TL, options

import vv
from acting import L, ROLES

warnings.filterwarnings("ignore", message="invalid value encountered in cast")           # harmless, from the pitch shift of librosa
SR = 48000
BEAT = 60 / TL["bpm"]
OUT = P / "audio/voice"


def build_query(spec, speed):
    if "kana" in spec:
        q = vv.audio_query("あ", spec["id"])
        q["accent_phrases"] = json.loads(vv.req("/accent_phrases", {"text": spec["kana"], "speaker": spec["id"], "is_kana": "true"}))
    else:                                                                        # no acting notes yet: reading and melody of the engine
        q = vv.audio_query(spec["text"], spec["id"])
    aps = q["accent_phrases"]
    n_all = sum(len(a["moras"]) for a in aps)
    k = 0
    for ap in aps:
        for m in ap["moras"]:
            if "ramp" in spec and m["pitch"] > 0:
                m["pitch"] += spec["ramp"][0] + (spec["ramp"][1] - spec["ramp"][0]) * k / max(1, n_all - 1)
            k += 1
    for ph, mo, d in spec.get("edits", []):
        for pi, ap in enumerate(aps):
            if ph is not None and pi != ph:
                continue
            ms = ap["moras"]
            for mi, m in enumerate(ms):
                if mo is not None and mi != (mo if mo >= 0 else len(ms) + mo):
                    continue
                if m["pitch"] > 0:
                    m["pitch"] += d.get("p", 0)
                if m["vowel_length"] is not None:
                    m["vowel_length"] *= d.get("v", 1)
                if m.get("consonant_length") is not None:
                    m["consonant_length"] *= d.get("c", 1)
    for ap in aps:
        if ap.get("pause_mora") and "pause" in spec:
            ap["pause_mora"]["vowel_length"] = spec["pause"]
    q.update(speedScale=speed, pitchScale=spec.get("pitch", 0.0), intonationScale=spec.get("inton", 1.3), volumeScale=spec.get("vol", 1.0),
             prePhonemeLength=0.05, postPhonemeLength=0.05, outputSamplingRate=SR, outputStereo=False)
    return q


def to48(wav):
    x, sr = sf.read(io.BytesIO(wav), dtype="float64")
    if x.ndim > 1:
        x = x.mean(1)
    if sr != SR:
        x = signal.resample_poly(x, SR, sr)
    return x


def span(x, floor_db=-40.0):
    """First and last sample where the 5 ms envelope is within floor_db of the peak."""
    h = int(SR * 0.005)
    env = np.sqrt(np.convolve(x * x, np.ones(h) / h, "same"))
    idx = np.where(env > env.max() * 10 ** (floor_db / 20))[0]
    return idx[0], idx[-1]


def reverb_ir(rt60, seed, pre=0.03, ch=2):
    n = int(SR * rt60 * 1.1)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    ir = np.zeros((ch, n))
    for c in range(ch):
        noise = rng.standard_normal(n) * 10 ** (-60 * t / rt60 / 20)
        b, a = signal.butter(1, 4500, fs=SR)       # darker tail
        noise = signal.lfilter(b, a, noise) * (1 - np.exp(-t / 0.02))
        ir[c, int(pre * SR):] = noise[: n - int(pre * SR)]
    return ir / np.sqrt((ir[0] ** 2).sum())


def fx(x, spec, n):
    """Effect chain of the role, ROLES[...]["fx"]: giant (lowered, doubled), deep (more chest), announcer (slap echo), system (airy), plain. Returns stereo (2, N)."""
    role = spec["fx"]
    rng = np.random.default_rng(n)
    if spec.get("drive"):
        d = spec["drive"]
        x = np.tanh(x * d) / np.tanh(d) * 0.9
    if spec.get("tremble"):
        t = np.arange(len(x)) / SR
        x = x * (1 + 0.1 * np.sin(2 * np.pi * 6.5 * t))
    if spec.get("breath"):  # breathy whimper: a little band-limited noise following the envelope
        env = np.abs(signal.hilbert(x))
        env = signal.sosfilt(signal.butter(2, 30, fs=SR, output="sos"), env)
        nz = signal.sosfilt(signal.butter(2, [2000, 7000], "bandpass", fs=SR, output="sos"), rng.standard_normal(len(x)))
        x = x + 0.12 * nz * env
    st = np.stack([x, x])
    if role == "giant":
        import librosa
        low = librosa.effects.pitch_shift(x.astype(np.float32), sr=SR, n_steps=-4.0).astype(np.float64)
        sh = int(0.016 * SR)
        low = np.concatenate([np.zeros(sh), low])[: len(x)]
        mid = np.concatenate([np.zeros(int(0.011 * SR)), x])[: len(x)]
        dbl = 0.8 * x + 0.7 * low
        st = np.stack([dbl + 0.25 * mid, dbl + 0.25 * mid])
        sos = signal.butter(2, 70, "highpass", fs=SR, output="sos")
        st = signal.sosfilt(sos, st, axis=1)
    elif role == "deep":
        st = st + signal.sosfilt(signal.butter(2, [120, 260], "bandpass", fs=SR, output="sos"), st, axis=1) * 0.5   # chest
        st = signal.sosfilt(signal.butter(2, 60, "highpass", fs=SR, output="sos"), st, axis=1)
    elif role == "announcer":
        sh = int(0.085 * SR)
        slap = np.concatenate([np.zeros(sh), x])[: len(x)] * 0.18
        st = np.stack([x + slap, x + np.roll(slap, 50)])
        st = signal.sosfilt(signal.butter(2, 120, "highpass", fs=SR, output="sos"), st, axis=1)
    elif role == "system":
        ping = signal.sosfilt(signal.butter(2, [3000, 9000], "bandpass", fs=SR, output="sos"), x) * 0.2
        st = np.stack([x + ping, x + np.roll(ping, 30)])
    else:
        st = signal.sosfilt(signal.butter(2, 90, "highpass", fs=SR, output="sos"), st, axis=1)
    rt = spec.get("reverb")
    if rt:
        ir = reverb_ir(rt, n)
        wet_g = {"giant": 0.55, "deep": 0.3}.get(role, 0.2) if rt > 0.4 else 0.2
        tail = np.stack([signal.fftconvolve(st[c], ir[c])[: len(st[c]) + len(ir[c]) - 1] for c in range(2)])
        out = np.zeros_like(tail)
        out[:, : st.shape[1]] += st
        out += tail * wet_g * (np.abs(st).max() / (np.abs(tail).max() + 1e-9)) * 1.0
        st = out
    return st


def render_line(n, spec, win):
    """Synthesise one line, fit its speech into `win` seconds (bisection on speedScale), apply the role chain. Returns (stereo, speech_dur, speed, query)."""
    sid = spec["id"]
    target = win * 0.97 - 0.03     # speech plus reverb tail (to -40 dB) must end inside the window

    def synth_at(sp):
        q = build_query(spec, sp)
        x = to48(vv.synth(q, sid))
        a, b = span(x)
        x = x[max(0, a - int(0.005 * SR)):]
        st = fx(x, spec, n)
        m = st.mean(0)
        a2, b2 = span(m, -40.0)          # total extent including any reverb tail
        return q, st, (b - a) / SR, (b2 - a2) / SR

    speed = spec.get("speed", 1.05)
    q, st, speech, total = synth_at(speed)
    if total > target:
        lo, hi = speed, 2.4
        for _ in range(9):
            mid = (lo + hi) / 2
            r = synth_at(mid)
            if r[3] > target:
                lo = mid
            else:
                hi, (q, st, speech, total), speed = mid, r, mid
        if total > target:
            speed = hi
            q, st, speech, total = synth_at(speed)
    return st, speech + 0.02, speed, q


def trim_norm(st):
    mono = st.mean(0) if st.ndim == 2 else st
    a2, b2 = span(mono, -45.0)
    a2 = max(0, a2 - int(0.004 * SR))
    st = st[..., a2:b2 + int(0.02 * SR)].copy()
    fade = int(0.012 * SR)
    st[..., :int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))
    st[..., -fade:] *= np.linspace(1, 0, fade)
    return st / np.abs(st).max() * 10 ** (-1.5 / 20)


def recording(path, win):
    x, sr = sf.read(P / path, dtype="float64")
    x = x.mean(1) if x.ndim > 1 else x
    x = signal.resample_poly(x, SR, sr) if sr != SR else x
    a, b = span(x)
    if (b - a) / SR > win:
        print(f"WARNING {path} is {(b - a) / SR:.2f} s long, the window has {win:.2f} s")
    return x


def main():
    args, _ = options(sys.argv[1:])
    if args[:1] == ["list"]:
        vv.start()
        for s in json.loads(vv.req("/speakers", method="GET")):
            if len(args) < 2 or args[1] in s["name"]:
                print(s["name"], "  ".join(f"{t['name']}={t['id']}" for t in s["styles"]))
        return
    OUT.mkdir(parents=True, exist_ok=True)
    f = P / "audio/voice.json"
    old = {i["n"]: i for i in json.loads(f.read_text())["lines"]} if f.exists() else {}
    info = []
    for line in TL["lines"]:
        n, who = line["n"], line["who"]
        if args and str(n) not in args and n in old:
            info.append(old[n])
            continue
        role = ROLES[who]
        spec = dict(id=role.get("id"), fx=role.get("fx", "plain"), text=line["text"]) | L.get(n, {})
        t0, win = line["beat"] * BEAT, (line["until"] - line["beat"]) * BEAT
        if "wav" in spec:
            st, speed, reading = fx(recording(spec["wav"], win), spec, n), 1.0, ""
        else:
            vv.start()
            st, _, speed, q = render_line(n, spec, win)
            reading = vv.kana(q)
        st = trim_norm(st)
        name = f"voice/{n:02d}_{who}.wav"
        sf.write(P / "audio" / name, st.T, SR, subtype="PCM_24")
        a, b = span(st.mean(0))
        info.append(dict(n=n, who=who, text=line["text"], reading=reading, file=name, start=round(t0, 4), window=round(win, 4), duration=round(st.shape[1] / SR, 4),
                         speech_duration=round(b / SR + 0.02, 4), fits=bool(b / SR <= win), speed=round(speed, 3), id=spec["id"], credit=role.get("credit", "")))
        print(f"VOICE {n:2d} {who:10s} window {win:5.2f} s, speech {b / SR:5.2f} s, speed {speed:.2f}{'' if info[-1]['fits'] else '  TOO LONG'}  {reading}", flush=True)
    f.write_text(json.dumps(dict(lines=info), ensure_ascii=False, indent=1))
    print("credits:", *sorted({i["credit"] for i in info if i["credit"]}))


if __name__ == "__main__":
    main()
