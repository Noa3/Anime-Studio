"""Look at a result. The pictures are for the eyes of the agent (at most 1400 px wide).

anime PROJECT watch FILM.mp4 [step=9] [from=0] [to=]      sheets with 15 pictures each -> W/watch/<film>/sheet_N.jpg; step 9 = one picture per beat at 160 BPM
anime PROJECT watch raw TAG [shot ...]                     every shot as a row of 5 pictures over time -> W/watch/raw_<tag>_N.jpg
"""
import shutil
import subprocess
import sys

from sheet import sheet
from studio_env import TL, W, options, there

args, opt = options(sys.argv[1:])
out = W / "watch"
if args[0] == "raw":
    tag, ids = args[1], args[2:] or sorted(d.name for d in (W / "raw" / args[1]).iterdir() if d.is_dir())
    out.mkdir(exist_ok=True)
    for k in range(0, len(ids), 5):
        rows = []
        for s in ids[k:k + 5]:
            d = W / "raw" / tag / s
            n = len(list(d.glob("f_*.png")))
            rows += [f"{d}@{(n - 1) * q // 4}" for q in range(5)]
        sheet(out / f"raw_{tag}_{k // 5 + 1}.jpg", 5, 276, rows)
else:
    film = there(args[0])
    d = out / film.stem
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    step, a, b = int(opt.get("step", TL["frames_per_beat"])), int(opt.get("from", 0)), int(opt.get("to", TL["frames"]))
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(film), "-vf", f"select='between(n,{a},{b})*not(mod(n-{a},{step}))',scale=920:-1", "-fps_mode", "passthrough", str(d / "t_%04d.png")], check=True)
    fs = sorted(d.glob("t_*.png"))
    for k, f in enumerate(fs):
        n = a + k * step
        sid = next((s["id"] for s in TL["shots"] if s["start"] <= n < s["start"] + s["frames"]), "")
        fs[k] = f.rename(d / f"{sid} f{n} b{n / TL['frames_per_beat']:.1f}.png")
    for k in range(0, len(fs), 15):
        sheet(d / f"sheet_{k // 15 + 1}.jpg", 3, 460, fs[k:k + 15])
