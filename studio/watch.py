"""Look at a result. The pictures are for the eyes of the agent (at most 1400 px wide).

anime PROJECT watch FILM.mp4 [step=9] [from=0] [to=]      sheets with 15 pictures each -> W/watch/<film>/sheet_N.jpg; step 9 = one picture per beat at 160 BPM
anime PROJECT watch raw TAG [shot ...]                     every shot as a row of 5 pictures over time -> W/watch/raw_<tag>_N.jpg
anime PROJECT watch pairs TAG [shot ...]                   every shot as key picture and the frame 1.2 s later, 10 shots on a sheet -> W/watch/pairs_<tag>_N.jpg
anime PROJECT watch blind TAG1 TAG2 [shot ...]             both versions of a shot as A and B in random order -> W/watch/blind_<shot>.jpg; which is which stands in blind.json beside it
"""
import json
import random
import shutil
import subprocess
import sys

from sheet import sheet
from studio_env import TL, W, options, there



def shots_of(tag, wanted=()):
    d = W / "raw" / tag
    have = {x.name: len(list(x.glob("f_*.png"))) for x in sorted(d.iterdir()) if x.is_dir()} if d.is_dir() else {}
    have = {s: n for s, n in have.items() if n}
    if not have or set(wanted) - set(have):
        tags = sorted(x.name for x in (W / "raw").iterdir()) if (W / "raw").is_dir() else []
        sys.exit(f"tag {tag} has the shots {' '.join(have) or 'none'}, not {' '.join(sorted(set(wanted) - set(have))) or 'any'}. Tags: {' '.join(tags) or 'none'}")
    return {s: have[s] for s in wanted or have}


args, opt = options(sys.argv[1:])
if not args or args[0] in ("raw", "pairs") and len(args) < 2 or args[0] == "blind" and len(args) < 3:
    sys.exit(__doc__)
out = W / "watch"
out.mkdir(parents=True, exist_ok=True)
if args[0] == "pairs":
    tag, tiles = args[1], []
    for s, n in shots_of(tag, args[2:]).items():
        d, key = W / "raw" / tag / s, W / "key" / f"{s}.png"
        tiles += [(key, f"{s} key") if key.exists() else (f"{d}@0", f"{s} first frame"), (f"{d}@{min(19, n - 1)}", f"{s} frame {min(19, n - 1)}")]          # 16 raw frames are one second
    for k in range(0, len(tiles), 20):
        sheet(out / f"pairs_{tag}_{k // 20 + 1}.jpg", 4, 345, tiles[k:k + 20])
elif args[0] == "blind":
    a, b, solution = args[1], args[2], {}
    both = args[3:] or [s for s in shots_of(a) if s in shots_of(b)]
    if a == b or not both:
        sys.exit(f"{a} and {b} have no shot in common to compare")
    frames = {t: shots_of(t, both) for t in (a, b)}
    for s in both:
        order = random.sample([a, b], 2)
        solution[s] = dict(zip("AB", order))
        sheet(out / f"blind_{s}.jpg", 5, 276, [(f"{W / 'raw' / t / s}@{(frames[t][s] - 1) * q // 4}", f"{s} {x} {q * 25}%") for x, t in zip("AB", order) for q in range(5)])
    (out / "blind.json").write_text(json.dumps(solution, indent=1))
    print("Write down for each shot whether A or B is better and why. Only then read", out / "blind.json")
elif args[0] == "raw":
    tag, ids = args[1], list(shots_of(args[1], args[2:]))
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
