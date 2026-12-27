"""A real camera move through a still: what is near passes what is far. For places, pauses and calm figures, without the video model.

anime PROJECT camera SHOT [SHOT ...]      frames of the shots in CAMERA of shots.py -> W/up/SHOT, ready for the cut
anime PROJECT camera look SHOT            sheet W/camera/look_SHOT.jpg: picture, depth, first and last frame, what is painted in behind the figure

CAMERA = {"s01": dict(move=(50, 0)), "s04": dict(dolly=0.05, ease="both")}
  picture  key:<shot> or a path inside the project. Without it: the key picture of the shot
  move     (x, y) pixels that the nearest thing travels against the farthest one during the shot, at 1920 width. 40 to 60 is calm, above 100 is a statement. Plus = to the right and down
  dolly    0.05 = the camera goes in: the nearest thing grows by 5 %, the sky stays as it is. Minus = it goes back
  focus    0 to 1, the depth that stands still during move: 0 the farthest, 1 the nearest, normally 0.5
  ease     none (even), in, out, both
  plate    the same picture without the figure (key:<shot> or a path), for more than about 60 pixels of travel (dolly 0.06). Without it the gap is filled from its surroundings

The frames fit the shot exactly. Take it out of MOVE in shots.py and out of SKIP, SPAN and HOLD in effects.py, they were meant for the video model.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd

SIZE, BIG = (1920, 1080), (2880, 1620)
CLIFF = 0.08                                                                     # a jump in depth of this size is an edge between two things, less is the shape of one thing
EASE = {"none": lambda u: u, "in": lambda u: u * u, "out": lambda u: 1 - (1 - u) ** 2, "both": lambda u: u * u * (3 - 2 * u)}


# the picture in two sheets --------------------------------------------------------------------------------------------------------------------------------------------------------------
def crisp(d, r):
    """Depth maps have soft edges, and a soft edge becomes a rubber sheet. Every pixel near a cliff goes to one of the two sides, rather to the near one, so that the outline stays on the figure."""
    d = np.asarray(Image.fromarray(np.uint8(d * 255 + 0.5)).filter(ImageFilter.MedianFilter(2 * r - 1)), np.float32) / 255             # without specks
    hi, lo = nd.maximum_filter(d, 2 * r + 1), nd.minimum_filter(d, 2 * r + 1)
    d = np.where(hi - lo > CLIFF, np.where(d - lo > 0.25 * (hi - lo), hi, lo), nd.gaussian_filter(d, 1.0))
    hi = nd.maximum_filter(d, 2 * (r // 2) + 1)                                  # a bit wider: the drawn outline must go with the thing, not stay behind on the wall
    return np.where(hi - d > CLIFF, hi, d)


def strands(d, pic, band, other=None):
    """Tips of hair, fringes and drawn outlines are too fine for the depth map. Beside a cliff everything that does not look like the background there, and hangs on the thing in front, belongs
    to that thing. other: the picture without the figure, then the comparison is exact."""
    for n, step, least, times in ((max(3, band // 4), CLIFF, 14, 2), (band, 0.3, 40, 4))[other is None:]:                             # close to the edge a small difference is enough, if one knows what is behind
        hi = nd.maximum_filter(d, 2 * n + 1)
        beside = hi - d > step
        calm = nd.maximum_filter(d, 6 * n + 1) - hi > step                       # a bit farther away, where nothing of it reaches
        if not beside.any() or not calm.any():
            continue
        ground = spread(pic, calm) if other is None else other
        restless = np.abs(pic - (nd.gaussian_filter(pic, (n / 2, n / 2, 0)) if other is None else other)).max(-1)
        usual = spread(np.dstack([nd.uniform_filter(restless, n)] * 3), calm)[..., 0]                                                # in a city everything differs from everything, in the sky nothing
        differs = np.abs(pic - ground).max(-1) > least + times * usual
        near = nd.binary_dilation(beside, iterations=2) & ~beside
        mine = nd.binary_propagation(near, mask=near | (beside & differs)) & beside
        d = np.where(nd.binary_dilation(mine, iterations=1) & beside, hi, d)
    return d


def spread(pic, known):
    """Colours of the known pixels carried on into the unknown ones, the softer the farther."""
    out, left, k = pic.copy(), ~known, known.astype(np.float32)
    for s in (2, 4, 8, 16, 32, 64, 128):
        if not left.any():
            break
        f = 4 if s >= 16 else 1                                                  # wide blurs on a small copy
        w = nd.gaussian_filter(k[::f, ::f], s / f)
        c = np.stack([nd.gaussian_filter((pic[..., i] * k)[::f, ::f], s / f) for i in range(3)], -1) / np.maximum(w, 1e-6)[..., None]
        if f > 1:
            c, w = (np.repeat(np.repeat(a, f, 0), f, 1)[:pic.shape[0], :pic.shape[1]] for a in (c, w))
        new = left & (w > 0.06)
        out[new] = c[new]
        left &= ~new
    if left.any() and known.any():
        at = nd.distance_transform_edt(~known, return_distances=False, return_indices=True)
        rest = pic[at[0], at[1]]
        out[left] = np.stack([nd.gaussian_filter(rest[..., i], 12) for i in range(3)], -1)[left]
    return out


def fit(x, y):
    """Gain and offset that bring x to y. An even ground (plain sky, studio wall) says nothing about the gain."""
    x, y = x[::97].astype(float), y[::97].astype(float)
    g = ((x - x.mean()) * (y - y.mean())).mean() / x.var() if x.std() > 0.02 * max(1.0, x.max()) else 1.0
    g = g if 0.6 < g < 1.6 else 1.0
    return g, np.median(y - g * x)


def behind(d, reach):
    """Where something nearer covers what lies behind it, near the edge. -> mask of these pixels, and of the ones beside that show what goes on behind"""
    return d - nd.minimum_filter(d, 4 * reach + 1) > CLIFF, nd.maximum_filter(d, 2 * reach + 1) - d > CLIFF                          # twice as far: a rest of the thing would be a second cliff


# the camera ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def reserve(move, dolly, focus, size=SIZE):
    """How much of the picture may be shown so that no frame looks past its border."""
    far = [max(abs(m) / 2 * max(focus, 1 - focus) / (s / 2) for m, s in zip(move, size))]
    return 1 - max(far) - 0.002


def rays(move, dolly, focus, u, size=SIZE):
    """Frame u (0 to 1) of the move -> for each pixel of the frame the place in the picture as a + b * depth."""
    w, h = size
    k = reserve(move, dolly, focus, size)
    t = dolly * u if dolly >= 0 else -dolly * (1 - u)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = (x - (w - 1) / 2) * k, (y - (h - 1) / 2) * k
    sx, sy = ((u - 0.5) * m for m in move)
    return (x + (w - 1) / 2 + sx * focus, -x * t - sx), (y + (h - 1) / 2 + sy * focus, -y * t - sy)


def march(d, rx, ry, steps, bound, only=None):
    """Follow each ray from near to far until it meets the surface. -> depth of the meeting point, and where it came through the side of a cliff (there one looks behind the thing).
    bound: nearest and farthest depth around each pixel, the ray cannot meet anything outside of them."""
    h, w = d.shape
    pick = np.flatnonzero(only) if only is not None else np.arange(h * w)
    ax, bx, ay, by = (a.ravel()[pick] for a in (*rx, *ry))
    flat, step = d.ravel(), 1 / steps
    q, low = bound[0].ravel()[pick] + 1e-3, bound[1].ravel()[pick]
    z, side, before = low.copy(), np.zeros(pick.size, bool), np.full(pick.size, -1.0, np.float32)
    live = np.arange(pick.size)
    for k in range(steps + 2):
        ix = np.clip(ax + bx * q + 0.5, 0, w - 1).astype(np.int32)
        iy = np.clip(ay + by * q + 0.5, 0, h - 1).astype(np.int32)
        over = flat[iy * w + ix] - q
        hit = over >= 0
        i, o = live[hit], over[hit]
        z[i] = np.clip(q[hit] + (step * o / np.maximum(o - before[hit], 1e-6) if k else 0), 0, 1)
        side[i] = o > CLIFF * 0.6 + step if k else False
        go = ~hit & (q > low)
        live, before = live[go], over[go]
        if not live.size:
            break
        ax, bx, ay, by, low = ax[go], bx[go], ay[go], by[go], low[go]
        q = np.maximum(q[go] - step, low)
    out = np.zeros(h * w, np.float32), np.zeros(h * w, bool)
    out[0][pick], out[1][pick] = z, side
    return out[0].reshape(h, w), out[1].reshape(h, w)


def paint(pic, rx, ry, z, only=None):
    """Colours of the picture (any size) at the meeting points."""
    h, w = z.shape
    fy, fx = pic.shape[0] / h, pic.shape[1] / w
    at = [(ry[0] + ry[1] * z + 0.5) * fy - 0.5, (rx[0] + rx[1] * z + 0.5) * fx - 0.5]
    if only is not None:
        at = [a[only] for a in at]
    return np.stack([nd.map_coordinates(pic[..., c], at, order=1, mode="nearest", output=np.float32) for c in range(3)], -1)


def view(sheets, move, dolly, focus, u):
    """One frame. sheets: picture, its depth and bounds, the picture behind, its depth and bounds."""
    pic, d, bound, back, bd, bbound = sheets
    size = d.shape[::-1]
    rx, ry = rays(move, dolly, focus, u, size)
    steps = int(np.clip(np.hypot(*move) / 2 + abs(dolly) * size[0] / 2, 16, 96))
    z, side = march(d, rx, ry, steps, bound)
    out = paint(pic, rx, ry, z)
    if side.any():
        zb, _ = march(bd, rx, ry, steps, bbound, side)
        out[side] = paint(back, rx, ry, zb, side)
        y, x = np.nonzero(nd.binary_dilation(side) & ~nd.binary_erosion(side))   # smooth edge instead of stairs
        y1, x1 = np.clip(y, 1, size[1] - 2), np.clip(x, 1, size[0] - 2)
        out[y, x] = 0.4 * out[y, x] + 0.15 * (out[y1 - 1, x] + out[y1 + 1, x] + out[y, x1 - 1] + out[y, x1 + 1])
    return np.clip(out + 0.5, 0, 255).astype(np.uint8), side


def bounds(d, reach):
    n = 2 * reach + 1
    return nd.maximum_filter(d, n), nd.minimum_filter(d, n)


def sheets(pic, depth, move, dolly, focus=0.5, plate=None, plate_depth=None):
    """pic uint8 in any size, depth 0 to 1 in the size of the frame."""
    h, w = depth.shape
    r, band = max(2, round(w / 480)), max(3, round(w / 64))
    travel = np.hypot(*move) + abs(dolly) * w / 2
    reach = int(travel) + 4
    small = np.asarray(Image.fromarray(pic).resize((w, h), Image.BOX), np.float32)
    pic, d = pic.astype(np.float32), crisp(depth, r)
    if plate is not None:
        thin = np.asarray(Image.fromarray(plate).resize((w, h), Image.BOX), np.float32)
        plate, away = plate.astype(np.float32), nd.maximum_filter(d, 2 * band + 1) - d < CLIFF
        same = away & (d < 0.6) & (np.abs(small - thin).max(-1) < 60)            # the edit model changes the colours a little, and the depth of the second picture has its own scale: fit both
        if same.sum() > 5000:
            for c in range(3):
                g, o = fit(thin[same][:, c], small[same][:, c])
                plate[..., c], thin[..., c] = np.clip(plate[..., c] * g + o, 0, 255), np.clip(thin[..., c] * g + o, 0, 255)
            g, o = fit(plate_depth[same], d[same])
            plate_depth = np.clip(plate_depth * g + o, 0, 1).astype(np.float32)
        d = strands(d, small, band, thin)
        back, bd = plate, np.minimum(crisp(plate_depth, r), d)
    else:
        d = strands(d, small, band)
        front, beside = behind(d, min(reach, w // 10))
        fill = spread(small, beside & ~front) if front.any() else small
        back, bd = np.where(front[..., None], fill, small), np.where(front, spread(np.dstack([d] * 3), beside & ~front)[..., 0], d) if front.any() else d
    out = int(travel + (1 - reserve(move, dolly, focus, (w, h))) * w / 2) + 3
    return pic, d, bounds(d, out), back, bd.astype(np.float32), bounds(bd.astype(np.float32), out)


# the shots --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def stale(big, src):
    """The enlarged copy was made from another picture. The content counts: a picked seed or another path can be older than the copy."""
    note = big.with_suffix(".sha1")
    return not big.exists() or not note.exists() or note.read_text() != hashlib.sha1(Path(src).read_bytes()).hexdigest()


def prepare(files, W):
    """Enlarged pictures and depth maps in W/camera, made once. files: {name: source}"""
    from run import run, scope
    from studio_env import ENV, HERE, ROOT, gpu_lock, model_missing
    (W / "camera").mkdir(exist_ok=True)
    gpu, need = ENV.get("STUDIO_GPU2", ENV["STUDIO_GPU"]), []
    todo = {n: src for n, src in files.items() if stale(W / "camera" / f"{n}.png", src)}
    flat = [n for n in files if n in todo or not (W / "camera" / f"{n}_depth.png").exists()]
    if todo:
        need.append(("upscale_models/RealESRGAN_x4plus_anime_6B.pth", "finish"))
    if flat:
        need.append(("geometry_estimation/depth_anything_3_mono_large.safetensors", "camera"))
    model_missing(*need)
    for n, src in todo.items():
        big = W / "camera" / f"{n}.png"
        for old in (big.with_suffix(".sha1"), W / "camera" / f"{n}_depth.png"):
            old.unlink(missing_ok=True)
        with gpu_lock(gpu):
            subprocess.run(scope() + [ENV["STUDIO_PYTHON"], str(HERE / "upscale.py"), src, str(big), f"size={BIG[0]}x{BIG[1]}", "net=still"], check=True, cwd=ROOT,
                           env=dict(os.environ, CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES="" if gpu == "cpu" else gpu))
        big.with_suffix(".sha1").write_text(hashlib.sha1(Path(src).read_bytes()).hexdigest())
    if flat:
        f = W / "jobs_camera.json"
        f.write_text(json.dumps([dict(label=n + "_depth", kind="depth", src=str(W / "camera" / f"{n}.png"), out=str(W / "camera" / f"{n}_depth.png")) for n in flat], indent=1))
        run(f, gpu=gpu)


def shapes(sid, pic, plate=None):
    """The enlarging fills 16:9 and cuts the rest. Says how much, and stops when picture and plate would be cut differently."""
    a = [w / h for w, h in (Image.open(p).size for p in (pic, plate) if p)]
    if len(a) == 2 and abs(a[1] / a[0] - 1) > 0.01:
        sys.exit(f"{sid}: picture and plate have different proportions ({a[0]:.3f} and {a[1]:.3f}), so they do not lie on each other. Make the plate in the size of the picture")
    keep = min(a[0] / (SIZE[0] / SIZE[1]), SIZE[0] / SIZE[1] / a[0])
    if keep < 0.98:
        print(f"NOTE: {sid} is not 16:9, only the middle {keep:.0%} of its {'width' if a[0] > SIZE[0] / SIZE[1] else 'height'} is used")


def load(files, o):
    pics = [None if f is None else np.asarray(Image.open(f).convert("RGB")) for f in files[::2]]
    deps = [None if f is None else np.asarray(Image.open(f).convert("L").resize(SIZE, Image.BICUBIC)).astype(np.float32) / 255 for f in files[1::2]]
    return sheets(pics[0], deps[0], o["move"], o["dolly"], o["focus"], pics[1], deps[1])


def settings(o, sid=""):
    def number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v)
    if not isinstance(o, dict):
        sys.exit(f"CAMERA {sid}: write dict(move=(90, 0)), not {o!r}")
    bad = set(o) - {"picture", "move", "dolly", "focus", "ease", "plate"}
    if bad:
        sys.exit(f"CAMERA {sid} does not know {sorted(bad)}. It knows picture, move, dolly, focus, ease, plate")
    o = {"move": (0, 0), "dolly": 0.0, "focus": 0.5, "ease": "none", **{k: v for k, v in o.items() if v is not None}}
    for k in ("picture", "plate"):
        if k in o and not (isinstance(o[k], (str, Path)) and str(o[k]).strip()):
            sys.exit(f"CAMERA {sid}: {k} is key:<shot> or a path, not {o[k]!r}")
    if not (isinstance(o["move"], (tuple, list)) and len(o["move"]) == 2 and all(map(number, o["move"]))):
        sys.exit(f"CAMERA {sid}: move is two numbers, sideways and up or down, for example (90, 0), not {o['move']!r}")
    for k in ("dolly", "focus"):
        if not number(o[k]):
            sys.exit(f"CAMERA {sid}: {k} is a number, not {o[k]!r}")
    if o["ease"] not in list(EASE) or not 0 <= o["focus"] <= 1 or abs(o["dolly"]) > 0.4 or max(map(abs, o["move"])) > 400:
        sys.exit(f"CAMERA {sid}: ease is none, in, out or both; focus 0 to 1; dolly -0.4 to 0.4; move up to 400")
    if not any(o["move"]) and not o["dolly"]:
        sys.exit(f"CAMERA {sid}: give move or dolly, otherwise nothing moves")
    return o


def start(folder, o):
    global SHEETS, SET
    a = [np.load(folder / f"{k}.npy", mmap_mode="r") for k in range(8)]
    SHEETS, SET = (a[0], a[1], a[2:4], a[4], a[5], a[6:8]), o


def one(job):
    p, u = job
    im, side = view(SHEETS, SET["move"], SET["dolly"], SET["focus"], EASE[SET["ease"]](u))
    Image.fromarray(im).save(p, compress_level=2)
    return side.mean()


def main():
    from studio_env import P, TL, W, cut_note
    import shots
    args = sys.argv[1:]
    look = args[:1] == ["look"]
    ids, table = list(dict.fromkeys(args[look:])), getattr(shots, "CAMERA", {})
    if not ids or [i for i in ids if i not in table]:
        sys.exit(f"which shots? CAMERA in shots.py has {sorted(table) or 'no entries'}\n{__doc__}")

    def ref(r):
        p = W / "key" / f"{r[4:]}.png" if str(r).startswith("key:") else P / getattr(shots, "REF", {}).get(r, r)
        if not p.is_file():
            sys.exit(f"picture {r} is missing: {p}")
        return str(p)
    length, plan, files = {x["id"]: x["frames"] for x in TL["shots"]}, {}, {}
    for s in ids:                                                                # everything that can be wrong first, the graphics card later
        o = plan[s] = settings(table[s], s)
        if not look and not length.get(s):
            sys.exit(f"{s} is no shot of timeline.json")
        files[s] = ref(o.get("picture", "key:" + s))
        if "plate" in o:
            files[s + "_plate"] = ref(o["plate"])
        shapes(s, files[s], files.get(s + "_plate"))
    prepare(files, W)
    for s, o in plan.items():
        made = [W / "camera" / f"{s}{x}.png" if "_plate" not in x or "plate" in o else None for x in ("", "_depth", "_plate", "_plate_depth")]
        crop = 1 - reserve(o["move"], o["dolly"], o["focus"])
        if look:
            sh = load(made, o)
            ends = [view(sh, o["move"], o["dolly"], o["focus"], u) for u in (0, 1)]
            red = [np.where(side[..., None], (255, 40, 90), im) for im, side in ends]
            row = [np.asarray(Image.open(made[0]).convert("RGB")), np.dstack([sh[1] * 255] * 3), sh[3], ends[0][0], ends[1][0], red[1]]
            t = Image.new("RGB", (3 * 960, 2 * 540))
            for k, (a, n) in enumerate(zip(row, ("picture", "depth, white = near", "what lies behind", "first frame", "last frame", "red: painted in"))):
                im = Image.fromarray(a.astype(np.uint8)).resize((960, 540), Image.LANCZOS)
                ImageDraw.Draw(im).text((12, 10), n, fill="white", stroke_width=3, stroke_fill="black", font_size=24)
                t.paste(im, (k % 3 * 960, k // 3 * 540))
            t.save(W / "camera" / f"look_{s}.jpg", quality=90)
            print("LOOK", W / "camera" / f"look_{s}.jpg", f"picture cropped by {crop:.1%}, painted in {ends[0][1].mean():.1%} and {ends[1][1].mean():.1%}")
            continue
        n, d = length[s], W / "up" / s
        with tempfile.TemporaryDirectory(dir=W / "camera") as t:                 # worked out once, read by all
            a, new = load(made, o), Path(t) / "frames"
            new.mkdir()
            for k, x in enumerate((a[0], a[1], *a[2], a[3], a[4], *a[5])):
                np.save(Path(t) / f"{k}.npy", x)
            with ProcessPoolExecutor(min(10, os.cpu_count() or 4), initializer=start, initargs=(Path(t), o)) as ex:
                open_ = list(ex.map(one, [(new / f"f_{f:04d}.png", f / max(1, n - 1)) for f in range(n)], chunksize=2))
            shutil.rmtree(d, ignore_errors=True)                                 # the old frames go when the new ones are complete
            d.parent.mkdir(exist_ok=True)
            shutil.move(new, d)
        travel = np.hypot(*o["move"]) + abs(o["dolly"]) * SIZE[0] / 2
        print("CAMERA", s, n, "frames,", f"picture cropped by {crop:.1%}, painted in at most {max(open_):.1%}", f"- {travel:.0f} pixels of travel without a plate, look at the edges" if travel > 60 and "plate" not in o else "")
        cut_note(s, "SKIP", "SPAN", "HOLD")


if __name__ == "__main__":
    main()
