"""Cut the film: finished shot frames + graphics + impact effects + sound -> MP4.

anime PROJECT cut OUT.mp4 [sub=de] [subsize=17] [only=s01,s02] [stills=DIR@20,300] [src=up] [crf=14]

Frames come from W/<src>/<shot>/f_NNNN.png (1920x1080, 24 fps, from finish), graphics from W/gfx/<id>/. A missing shot shows its key picture and a missing graphic is
skipped; both are printed (STILL ONLY, GRAPHICS), so an unfinished cut is never mistaken for the film. sub=de burns the German lines in, subsize=26 for a telephone; without sub all languages go into
the file as switchable tracks. What happens on which frame stands in effects.py of the project, see template/effects.py.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

import cutfx
from gfx import graphics
from studio_env import P, TL, W, options

import effects as FX

ARGS, OPT = options(sys.argv[1:])
SRC = OPT.get("src", "up")
SHOTS = TL["shots"]
SIZE = (1920, 1080)
GFX = graphics()                                                                 # sequence or part of one -> (frames, alpha)


def table(name, empty):
    return getattr(FX, name, empty)


SKIP, SPAN, FLASH, SHAKE = table("SKIP", {}), table("SPAN", {}), table("FLASH", []), table("SHAKE", [])
LINES, IMPACT, PARTS, SUBPOS = table("LINES", {}), table("IMPACT", []), table("PARTS", {}), table("SUBPOS", {})
HOLD = table("HOLD", {})


@lru_cache(maxsize=4)
def lines_layer(k):
    f = sorted((W / "gfx/fx_speedlines").glob("f_*.png"))
    return Image.open(f[k % len(f)]).convert("RGBA") if f else None


@lru_cache(maxsize=256)
def count(folder):
    return len(list(folder.glob("f_*.png"))) if folder.is_dir() else 0


def length(sid):
    return next(s["frames"] for s in SHOTS if s["id"] == sid)


def held(sid, f):
    """The drawing that frame f shows. HOLD["s02"] = 2 (on twos) or [(from, to, step), ...] in local frames; a step as long as its span is a freeze. A cut inside the shot
    (PARTS) starts a new drawing. Only the picture is held: camera, light, graphics and speed lines keep moving on every frame, as on an animation stand."""
    h = HOLD.get(sid, 1)
    for a, b, step in [(0, length(sid), h)] if isinstance(h, int) else h:
        if a <= f < b:
            a = max([a] + [at for _, at in PARTS.get(sid, []) if a < at <= f])
            return a + (f - a) // step * step
    return f


def picture(sid, f):
    """Frame f of a shot, or its key picture. effects.source(sid, f) may answer (folder, raw frame or None)."""
    name, k = (table("source", None) or (lambda *_: None))(sid, f) or (sid, None)
    g = f - next((at for part, at in PARTS.get(sid, []) if part == name), 0)
    d = W / SRC / name
    n = count(d)
    if n:
        if k is None and name in SPAN:
            a, b, *ln = SPAN[name]
            k = a + round((b - a) * g / ((ln[0] if ln else length(sid)) - 1))
        elif k is None:
            k = g + SKIP.get(name, 0)
        return Image.open(d / f"f_{min(n - 1, k):04d}.png").convert("RGB")
    p = W / "key" / f"{name}.png"
    im = Image.open(p).convert("RGB") if p.exists() else Image.new("RGB", SIZE, (40, 40, 48))
    return im.resize(SIZE, Image.LANCZOS)


def over(im, layer):
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def frame(n):
    s = next(s for s in SHOTS if s["start"] <= n < s["start"] + s["frames"])
    sid, f = s["id"], n - s["start"]
    g = W / "gfx" / sid / f"f_{f:04d}.png"
    full = sid in GFX and not GFX[sid][1]                                        # opaque graphics replace the shot
    if full and g.exists():
        im = Image.open(g).convert("RGB")
    else:
        im = picture(sid, held(sid, f))
        im = table("grade", lambda sid, im, f: im)(sid, im, f)
        im = table("extra", lambda sid, im, f: im)(sid, im, f)
        im = cutfx.shaken(im, sid, f, SHAKE)
    hit = max([px * 0.5 ** ((f - at) / 3) for q, at, px, _ in SHAKE if q == sid and f >= at] or [0])
    im = cutfx.fringe(im, hit / 6)
    for q, at in IMPACT:                                                         # hand-drawn impact frames, only the first three
        p = W / "gfx/fx_impact" / f"f_{f - at:04d}.png"
        if q == sid and at <= f < at + 3 and p.exists():
            im = over(im, Image.open(p).convert("RGBA"))
    if sid in LINES and lines_layer(f):
        l = lines_layer(f).copy()
        l.putalpha(l.getchannel("A").point(lambda v, k=LINES[sid]: int(v * k)))
        im = over(im, l)
    if sid in GFX and not full and g.exists():
        im = over(im, table("overlay", lambda sid, o, f: o)(sid, Image.open(g).convert("RGBA"), f))
    for q, at, ln, col, k, curve in FLASH:
        if q == sid and at <= f < at + ln:
            im = cutfx.flash(im, (f - at + (curve == "in")) / ln, k, col, curve)
    return im.tobytes()


def text(line, lang):
    return line.get("sub", {}).get(lang) or line.get(lang)


def srt(path, lang):
    def t(sec):
        ms = round(sec * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    voice = {}
    if (P / "audio/voice.json").exists():                                        # real times of the recorded lines
        for r in json.loads((P / "audio/voice.json").read_text())["lines"]:
            voice[r["n"]] = (r["start"], r["start"] + r["duration"])
    b, ls, out = 60 / TL["bpm"], [l for l in TL["lines"] if text(l, lang)], []
    for i, l in enumerate(ls):
        a, e = voice.get(l["n"], (l["beat"] * b, l["until"] * b))
        nxt = voice.get(ls[i + 1]["n"], (ls[i + 1]["beat"] * b, 0))[0] if i + 1 < len(ls) else TL["seconds"]
        out.append(f"{i + 1}\n{t(a)} --> {t(min(max(e + 0.35, a + 1.1), nxt - 0.04))}\n{text(l, lang)}\n")
    path.write_text("\n".join(out), encoding="utf-8")
    return bool(out)


def main():
    out = (P / (ARGS[0] if ARGS else "out/film.mp4")).resolve()                 # a relative name lies in the project, wherever the shell stands
    out.parent.mkdir(parents=True, exist_ok=True)
    ids = OPT["only"].split(",") if "only" in OPT else [s["id"] for s in SHOTS]
    for s in SHOTS:
        if s["id"] not in ids:
            continue
        if s["id"] in GFX and count(W / "gfx" / s["id"]) != s["frames"]:
            print("GRAPHICS", s["id"], count(W / "gfx" / s["id"]), "of", s["frames"])
        if s["id"] not in GFX or GFX[s["id"]][1]:
            for name in [p for p, _ in PARTS.get(s["id"], [])] or [s["id"]]:
                if not count(W / SRC / name):
                    print("STILL ONLY", name)
    nums = [n for s in SHOTS if s["id"] in ids for n in range(s["start"], s["start"] + s["frames"])]
    if "stills" in OPT:
        d, _, fr = OPT["stills"].partition("@")
        d = P / d
        d.mkdir(parents=True, exist_ok=True)
        for n in (int(v) for v in fr.split(",")):
            Image.frombytes("RGB", SIZE, frame(n)).save(d / f"f_{n:04d}.png")
        return
    whole, sound, vf = len(nums) == TL["frames"], P / "audio/mix.wav", "format=yuv420p"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(TL["fps"]), "-i", "-"]
    maps = ["-map", "0:v"]
    if whole and sound.exists():
        cmd += ["-i", str(sound)]
        maps += ["-map", "1:a", "-metadata:s:a:0", "language=" + TL.get("voice_language", "jpn")]
    elif whole:
        print("NO SOUND, audio/mix.wav is missing")
    if whole and "sub" in OPT:
        tmp = W / "burn_in.srt"
        srt(tmp, OPT["sub"])
        t = tmp.read_text(encoding="utf-8")
        for n, tag in SUBPOS.items():                                            # burnt-in text must not lie on the lettering
            line = text(next(l for l in TL["lines"] if l["n"] == n), OPT["sub"])
            assert t.count(line) == 1, line
            t = t.replace(line, "{\\" + tag + "}" + line.replace("! ", "!\n", 1).replace(": ", ":\n"))
        tmp.write_text(t, encoding="utf-8")
        style = f"FontName=Noto Sans,Bold=1,FontSize={OPT.get('subsize', 17)},PrimaryColour=&H00FFFFFF,OutlineColour=&H00201018,BorderStyle=1,Outline=1.6,Shadow=0.6,MarginV=20"
        vf = f"subtitles={tmp.name}:force_style='{style}'," + vf
    elif whole:
        k = 0
        for lang in sorted({x for l in TL["lines"] for x in l.get("sub", {})}):
            p = out.with_suffix(f".{lang}.srt")
            if srt(p, lang):
                cmd += ["-i", str(p)]
                maps += ["-map", f"{1 + sound.exists() + k}:s", f"-metadata:s:s:{k}", "language=" + {"de": "ger", "en": "eng", "ja": "jpn", "fr": "fre"}.get(lang, lang)]
                k += 1
        maps += ["-c:s", "mov_text"] if k else []
    cmd += maps + ["-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", OPT.get("crf", "14"), "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709",
                   "-colorspace", "bt709", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=W)                       # in W, so that the subtitle filter gets a plain file name; it cannot read C:\\ paths
    with ProcessPoolExecutor(min(12, os.cpu_count() or 4)) as ex:
        for b in ex.map(frame, nums, chunksize=4):
            p.stdin.write(b)
    p.stdin.close()
    if p.wait():
        sys.exit("ffmpeg failed")
    print("FILM", out, len(nums), "frames", f"{len(nums) / TL['fps']:.3f} s")


if __name__ == "__main__":
    main()
