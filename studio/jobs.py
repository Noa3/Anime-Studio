"""Job files from shots.py of the project, and the run on the GPU.

anime PROJECT key  seeds=1,2,3 [only=s01,s02] [full=1]                 candidates -> W/key/<shot>/<seed>.png, contact sheet W/key/sheet_<shots>.jpg
                   kind edit draws a new 1664x928 picture, kind keep changes only what the prompt names: same size, every other line at its place
anime PROJECT pick s01=2 s02=1 ...                                      choice -> W/key/<shot>.png, remembered in picks.json
anime PROJECT move tag=v1 [only=...] [seed=1] [size=1280x720] [score=]  motion -> W/raw/<tag>/<shot>/
dry=1 only writes the job file.
"""
import json
import os
import shutil
import sys

import shots
from PIL import Image
from run import run
from studio_env import P, W, options

mode = sys.argv[1]
_, opt = options(sys.argv[2:])
only = opt["only"].split(",") if "only" in opt else None


def ref(r):
    """key:<shot> is a chosen key picture, everything else a name in shots.REF or a path inside the project."""
    p = W / "key" / f"{r[4:]}.png" if r.startswith("key:") else P / shots.REF.get(r, r)
    if not p.exists():
        sys.exit(f"reference {r} is missing: {p}")
    return str(p)


def place(p):
    """Size of the picture that is changed in place."""
    with Image.open(p) as im:
        w, h = im.size
        if im.getexif().get(0x0112, 1) != 1:
            sys.exit(f"{p} is a photo that is only marked as turned. Save it upright as PNG first, otherwise the two pictures do not lie on each other")
        if im.mode[0] in "IF":
            sys.exit(f"{p} has 16 or 32 bits per channel. Save it with 8 bits first, otherwise it turns white")
        if im.has_transparency_data and im.convert("RGBA").getextrema()[3][0] < 255:
            sys.exit(f"{p} has transparent areas, kind keep would make them black. Put it on a plain background first")
    if w % 16 or h % 16 or w * h > 2_000_000:
        sys.exit(f"{p} is {w}x{h}. For kind keep both sides must be divisible by 16 and the picture at most 2 megapixels: crop or shrink it, enlarge the result")
    return dict(width=w, height=h)


def start(jobs, name):
    if not jobs:
        sys.exit("no jobs")
    f = W / f"jobs_{name}.json"
    f.write_text(json.dumps(jobs, indent=1, ensure_ascii=False))
    print(len(jobs), "jobs in", f, flush=True)
    if "dry" not in opt:
        run(f)


(W / "key").mkdir(exist_ok=True)
if mode == "key":
    jobs, sizes = [], getattr(shots, "SIZE", {})
    if not isinstance(sizes, dict):
        sys.exit(f"SIZE = {sizes}: write SIZE = {{\"girl\": (928, 1664)}}, one entry per picture")
    for sid, size in sizes.items():
        if sid not in shots.KEY or not isinstance(size, (tuple, list)) or len(size) != 2 or any(not isinstance(v, int) or v <= 0 or v % 16 for v in size):
            sys.exit(f"SIZE {sid}: {size}. It needs the name of a picture in KEY, and width and height divisible by 16")
    for sid, (kind, refs, prompt) in shots.KEY.items():
        if only and sid not in only:
            continue
        if kind == "plate":                                                      # a finished picture of the project is the key picture
            shutil.copyfile(ref(refs[0]), W / "key" / f"{sid}.png")
            continue
        for s in opt.get("seeds", "1").split(","):
            w, h = sizes.get(sid, (1664, 928))
            j = dict(label=f"{sid}_{s}", kind=kind, seed=int(s), width=w, height=h, out=str(W / "key" / sid / f"{s}.png"), prompt=f"{prompt} {shots.STY}")
            if kind in ("edit", "keep"):
                j.update(refs=[ref(r) for r in refs], fast="full" not in opt, steps=30, cfg=3.0)
            if kind == "keep" and not refs:
                sys.exit(f"{sid}: kind keep changes a picture, so it needs one: (\"keep\", [\"girl\"], \"...\")")
            if kind == "keep":                                                   # without the style line: it would light and colour the whole picture anew
                j.update(kind="edit", inplace=True, prompt=prompt, **place(j["refs"][0]))
            jobs.append(j)
    jobs.sort(key=lambda j: j["kind"])                                           # one model after the other
    failed = None
    try:
        start(jobs, "key")
    except SystemExit as e:
        failed = e
    if "dry" not in opt:
        from sheet import sheet
        jobs = [j for j in jobs if os.path.exists(j["out"])]
        ids = list(dict.fromkeys(j["label"].rsplit("_", 1)[0] for j in jobs))
        n = len(opt.get("seeds", "1").split(","))
        for k in range(0, len(ids), 6):
            part = ids[k:k + 6]
            sheet(W / "key" / f"sheet_{part[0]}-{part[-1]}.jpg", n, max(300, 1380 // n), [j["out"] for j in jobs if j["label"].rsplit("_", 1)[0] in part])
    if failed:
        raise failed
elif mode == "pick":
    f = P / "picks.json"
    picks = json.loads(f.read_text()) if f.exists() else {}
    for sid, s in opt.items():
        shutil.copyfile(W / "key" / sid / f"{s}.png", W / "key" / f"{sid}.png")
        picks[sid] = s
    f.write_text(json.dumps(dict(sorted(picks.items())), indent=1) + "\n")
    print("picked", picks)
elif mode == "move":
    w, h = (int(v) for v in opt.get("size", "1280x720").split("x"))
    tag, jobs = opt.get("tag", "v1"), []
    for sid, (_, length, score, text) in shots.MOVE.items():
        if only and sid not in only:
            continue
        a, b = getattr(shots, "ENDS", {}).get(sid, (sid, None))
        j = dict(label=f"{sid}_{tag}", kind="shot", model=opt.get("model", "anisora"), seed=int(opt.get("seed", 1)), width=w, height=h, length=length, first=ref("key:" + a),
                 out=str(W / "raw" / tag / sid), prompt=f"{getattr(shots, 'MOVE_STY', 'Japanese TV anime, cel shading, high quality key animation.')} {text} "
                 f"aesthetic score: 5.5. motion score: {opt.get('score', score)}. There is no text in the video.")
        if b:
            j["last"] = ref("key:" + b)
        jobs.append(j)
    start(jobs, "move_" + tag)
