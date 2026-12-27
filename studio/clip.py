"""Bring finished material into the film: Blender renders, Manim, p5.js, ASCII video, recordings, own music.

anime PROJECT clip SHOT FILE [at=SECONDS] [fit=crop|pad]       a video -> W/up/<shot>/f_NNNN.png, 1920x1080, speed as it is, exactly the frames the shot needs
anime PROJECT clip SHOT FOLDER [fps=24] [fit=crop|pad]         the same from numbered pictures, for example an animation rendered as PNG by Blender
anime PROJECT song NAME FILE [at=SECONDS] [dur=SECONDS]        own music -> W/music_raw/NAME_s1.flac, 48 kHz stereo

The shot then counts as finished: no key, move or finish for it. Take it out of SKIP and SPAN in effects.py, they were meant for the video model.
After song: "look tempo" finds the tempo, then in score.py PICK["NAME"] = dict(seed=1, bpm=..., anchor=second of the first bar) and a line in PLAN.
"""
import shutil
import subprocess
import sys

from PIL import Image, ImageOps

from studio_env import TL, W, cut_note, options, there

SIZE = (1920, 1080)


def clip(sid, src, opt):
    need = next((s["frames"] for s in TL["shots"] if s["id"] == sid), None)
    if not need:
        sys.exit(f"no shot {sid} in timeline.json: {[s['id'] for s in TL['shots']]}")
    fps, out, crop = TL["fps"], W / "up" / sid, opt.get("fit", "crop") == "crop"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    if src.is_dir():
        files = sorted(p for p in src.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
        step = float(opt.get("fps", fps)) / fps
        for k in range(need):
            if int(k * step) >= len(files):
                break
            im = Image.open(files[int(k * step)]).convert("RGBA")
            im = Image.alpha_composite(Image.new("RGBA", im.size, (0, 0, 0, 255)), im).convert("RGB")
            (ImageOps.fit if crop else ImageOps.pad)(im, SIZE, Image.LANCZOS).save(out / f"f_{k:04d}.png", compress_level=2)
    else:
        fit = "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080" if crop else "scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,pad=1920:1080:-1:-1"
        subprocess.run(["ffmpeg", "-v", "error", "-ss", opt.get("at", "0"), "-i", str(src), "-an", "-vf", f"fps={fps},{fit}", "-frames:v", str(need), "-start_number", "0", str(out / "f_%04d.png")], check=True)
    n = len(list(out.glob("f_*.png")))
    print("CLIP", sid, n, "of", need, "frames" + ("" if n >= need else ", TOO SHORT: the last picture stands still for the rest"))
    cut_note(sid, "SKIP", "SPAN")


def song(name, src, opt):
    out = W / "music_raw" / f"{name}_s1.flac"
    out.parent.mkdir(parents=True, exist_ok=True)
    more = ["-t", opt["dur"]] if "dur" in opt else []
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", opt.get("at", "0"), "-i", str(src), *more, "-vn", "-ar", "48000", "-ac", "2", "-sample_fmt", "s32", str(out)], check=True)
    print("SONG", out)


args, opt = options(sys.argv[1:])
if len(args) != 3 or not there(args[2]).exists():
    sys.exit(__doc__ if len(args) != 3 else f"not there: {args[2]}")
{"clip": clip, "song": song}[args[0]](args[1], there(args[2]), opt)
