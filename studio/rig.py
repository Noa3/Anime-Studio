"""Shots from a rigged figure: one front view in layers, moved by rules instead of a video model. Lines stand still, the lips follow the voice, no graphics card needed.

anime PROJECT rig crop OUT.png PICTURE [x=LEFT] [up=2]        square cut out of a wide key picture, for the layers and for the open mouth alike. up=2: twice as large, for close-ups
anime PROJECT rig build NAME PICTURE LAYERS [talk=PICTURE2] [bald=PICTURE3] [turn=28] [nod=18] [body=10]
                                                              layers -> rig/NAME.iki and the sheet. talk: the same picture with an open mouth, bald: without hair, for the clothes behind it
                                                              turn, nod, body: degrees of a real rotation at full deflection, 0 = head and chest only slide
anime PROJECT rig look NAME                                   sheet: turns, lids, mouths -> W/rig/look_NAME.jpg
anime PROJECT rig SHOT [SHOT ...]                             frames of the shots in rig/rig.json -> W/up/SHOT, ready for the cut

LAYERS is a folder of pictures with the proportions of PICTURE. Either the folder that See-through writes ("front hair.png", "eyelash.png", also "05_mouth.png", "eyelash-l.png") or the roles of Iki
(face, eye_L, eye_R, mouth, iris_*, lash_*, brow_*, nose, hair_front, hair_back, body ...). With See-through the clothes are taken from PICTURE, because they are often missing there.
rig/rig.json  {"s03": {"model": "girl", "back": "key:s03", "who": "girl", "size": 1180, "x": 960, "y": 1110, "blur": 6, "tint": "#dfe4ff", "step": 3, "seed": 1}}
  back   key:<shot>, a path in the project or a colour "#1b2450"      who   whose lines move the mouth (needs voices first), step = frames per mouth
  size   height of the figure in pixels, x and y = middle and lower edge      tint   colour of the light on the figure (night: a pale blue), blur = of the background
rig/SHOT.js   export function act(f, s) { return { AngleX: 12 * s.ease(f, 10, 24), MouthOpenY: s.mouth[f] } }        without it: blinks, breath, looks around, speaks
  names  AngleX/Y/Z -30..30, BodyAngleX/Y/Z -10..10, EyeLOpen EyeROpen 0..1, EyeLSmile EyeRSmile, EyeBallX EyeBallY -1..1, BrowLY BrowRY, MouthOpenY 0..1, MouthForm -1..1, Breath
  s      frames, fps, mouth[f], ease(f, from, to) 0..1, blink(f, at) 1 = open; hair springs run by themselves. Also: expression: "smile", motion: "Nod" (at its first frame), gaze: [x, y]
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter
from scipy import ndimage as nd

from studio_env import ENV, HERE, P, ROOT, TL, W, card_env, cut_note, gpu_lock, own_home, there

IKI, HF = ROOT / "tools/iki", ROOT / "tools/hyperframes"
ROLE = {"back hair": "hair_back", "neck": "neck", "face": "face", "ears": "face", "earwear": "face", "mouth": "mouth", "nose": "nose", "eyewhite": "eye", "irides": "iris", "eyelash": "lash",
        "eyebrow": "brow", "front hair": "hair_front", "headwear": "hair_front", "eyewear": "hair_front"}                              # from back to front
PAIRS = ("eye", "iris", "lash", "brow")


# layers ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def rgba(p, size=None):
    im = Image.open(p).convert("RGBA")
    if size and im.size != size:
        if im.width * size[1] != im.height * size[0]:
            sys.exit(f"{p}: {im.size} does not have the proportions of the picture {size}")
        im = im.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    return np.asarray(im).astype(np.float32)


def save(a, p):
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA").save(p)


def over(stack):
    acc = np.zeros_like(stack[0])
    for a in stack:
        k = a[..., 3:] / 255
        acc[..., :3] = a[..., :3] * k + acc[..., :3] * (1 - k)
        acc[..., 3:] = k + acc[..., 3:] * (1 - k)
    return np.concatenate([np.where(acc[..., 3:] > 1e-4, acc[..., :3] / np.maximum(acc[..., 3:], 1e-4), 0), acc[..., 3:] * 255], -1)


def clean(a, least=12):
    """Without specks and faint noise. The rig measures a layer by its outermost pixels: one speck in the corner and a smile pulls the mouth down to the neck."""
    m = a[..., 3] > 30
    lab, n = nd.label(nd.binary_dilation(m, iterations=2))
    good = np.isin(lab, 1 + np.flatnonzero(nd.sum(m, lab, range(1, n + 1)) >= least))
    a = a.copy()
    a[..., 3] = np.where(good & (a[..., 3] > 12), a[..., 3], 0)
    return a


def figure(pic, head, front, locks):
    """Mask of the figure: everything but the even background that joins the upper corners. A picture that is cut out already keeps its own mask."""
    if pic[..., 3].min() < 128:
        return pic[..., 3] > 128
    rgb = pic[..., :3]
    span, like = np.max([nd.maximum_filter(rgb[..., c], 3) - nd.minimum_filter(rgb[..., c], 3) for c in range(3)], 0), np.abs(rgb - np.median(rgb[:6], (0, 1))).max(-1) < 60
    even, s = (span < 6) & like, max(1, round(len(rgb) / 900))
    lab, _ = nd.label(even & (head < 0.5))
    back = np.isin(lab, np.setdiff1d(np.unique(np.concatenate([lab[0], lab[:, 0], lab[:, -1]])), [0]))
    if back.any():                                                               # islands between strands of hair: the same colour as the background next to them
        at = nd.distance_transform_edt(~back, return_distances=False, return_indices=True)
        off = np.abs(rgb - rgb[at[0], at[1]]).max(-1)
        maybe = (span < 24) & like & (front < 0.5) & ~back & (off < 45)
        lab, n = nd.label(maybe)
        for k, box in enumerate(nd.find_objects(lab), 1):                        # inside the hair, or enclosed by it. A grey collar has the same colour and stays
            box = tuple(slice(max(0, b.start - 7 * s), b.stop + 7 * s) for b in box)
            one = lab[box] == k
            ring = nd.binary_dilation(one, iterations=6 * s) & ~nd.binary_dilation(one, iterations=3 * s)
            if one.sum() >= 25 and (locks[box][ring].mean() > 0.4 or (head[box][one] >= 0.5).mean() > 0.5 and np.median(off[box][one]) < 8):
                back[box] |= one
    return ~nd.binary_dilation(back, iterations=max(3, round(len(rgb) / 300)))     # the light rim of the drawn outline would shine on a dark background


def hair(pic, parts, fig):
    """See-through sometimes paints the hair behind the head in a wrong colour (grey for black hair) and leaves locks out. Then the hair is found by its colour: all of it that is visible becomes
    front hair in one piece, and what lies behind is filled with a dark tone of the same hair."""
    names = [n for n, _ in parts]
    if not {"back hair", "front hair"} <= set(names):
        return parts
    f, b = parts[names.index("front hair")][1], parts[names.index("back hair")][1]
    sure, H = (f[..., 3] > 250) & fig, len(pic)
    if sure.sum() < 500 or not (b[..., 3] > 128).any():
        return parts
    px = Image.fromarray(pic[sure][None, :, :3].astype(np.uint8)).quantize(16, method=Image.Quantize.MEDIANCUT)
    pal = np.array(px.getpalette()[:48], np.float32).reshape(-1, 3)
    pal = pal[np.bincount(np.asarray(px).ravel(), minlength=len(pal))[:len(pal)] > sure.sum() / 200]
    far = lambda rgb: np.min([np.abs(rgb - c).max(-1) for c in pal], 0)
    if np.median(far(b[..., :3][b[..., 3] > 128])) < 45:
        return parts
    print("the hair behind the head was painted in a wrong colour: taken from the picture instead")
    skin = np.max([a[..., 3] for n, a in parts if n not in ("back hair", "front hair", "neck", "face", "ears")], 0) > 30       # eyes, brows, glasses, earrings keep their dark pixels
    own = nd.median_filter(((far(pic[..., :3]) < 18) & fig & ~skin).astype(np.uint8), max(5, H // 130) | 1) > 0
    lab, n = nd.label(own)
    own = np.isin(lab, 1 + np.flatnonzero(nd.sum(own, lab, range(1, n + 1)) >= H * pic.shape[1] / 1500)) & ~(f[..., 3] > 250)
    at = nd.distance_transform_edt(~(own | sure), return_distances=False, return_indices=True)
    lock = np.dstack([pic[..., :3], 255 * nd.gaussian_filter(own.astype(np.float32), 0.6)])
    behind = np.dstack([nd.gaussian_filter(pic[at[0], at[1], :3], (H / 150, H / 150, 0)) * 0.55, b[..., 3]])
    return [(n, over([a, lock]) if n == "front hair" else behind if n == "back hair" else a) for n, a in parts]


def roles(pic, parts, talk=None, bald=None):
    """[(See-through name, layer)] from back to front -> {role of Iki: layer}. Visible pixels come from the picture itself, only hidden ones stay as the model painted them."""
    H, B = pic.shape[:2]
    parts = [(n, clean(a)) for n, a in parts if n in ROLE]
    mask = lambda *no: np.max([np.zeros((H, B))] + [a[..., 3] / 255 for n, a in parts if n not in no], 0)
    head, front = mask("neck"), mask("neck", "back hair")
    fig = figure(pic, head, front, np.zeros((H, B), bool))
    done = hair(pic, parts, fig)
    fixed, parts = done is not parts, done
    if fixed:                                                                    # hair painted in a wrong colour says nothing about where the clothes begin
        head = mask("neck", "back hair")
        fig = figure(pic, mask("neck"), head, next(a[..., 3] > 128 for n, a in parts if n == "front hair"))
    near = np.zeros((H, B), bool)                                                # around eyes and mouth the face keeps its painted skin, otherwise lid lines stay behind when the eye shuts
    for n, a in parts:
        if ROLE[n] in (*PAIRS, "nose", "mouth"):
            near |= nd.binary_dilation(a[..., 3] > 30, iterations=max(3, H // 100))
    cover, done = np.zeros((H, B)), []
    for n, a in parts[::-1]:
        k = a[..., 3] / 255
        see = (cover < 0.02) & (k > 0.98) & fig & ~(near & (n == "face")) & (not (fixed and n == "back hair"))
        a[see, :3] = pic[see, :3]
        cover = np.maximum(cover, k)
        done.append((n, a))
    group = {}
    for n, a in done[::-1]:
        if (a[..., 3] > 30).any():
            group.setdefault(ROLE[n], []).append(a)
    lack = {"face", "eye", "mouth"} - set(group)
    if lack:
        sys.exit(f"layers without {', '.join(sorted(lack))}: the figure cannot be rigged")
    out = {}
    for r, v in group.items():
        if r in PAIRS:
            if len(v) == 1:                                                      # both sides in one layer: parted in the middle of the face
                xs, x = np.where(group["face"][0][..., 3] > 30)[1], np.arange(B)[None, :]
                v = [np.dstack([v[0][..., :3], v[0][..., 3] * side]) for side in (x < (xs.min() + xs.max()) / 2, x >= (xs.min() + xs.max()) / 2)]
            if len(v) != 2 or not all((a[..., 3] > 30).any() for a in v):
                sys.exit(f"{r}: not one on the left and one on the right. The picture has to show the face from the front with both eyes free")
            v.sort(key=lambda a: np.where(a[..., 3] > 30)[1].mean())             # L and R are the sides of the figure: its left eye is on the right in the picture
            out[r + "_R"], out[r + "_L"] = v
        elif r != "neck":
            out[r] = over(v)
    own = fig & (nd.maximum_filter(head, 5) < 0.02)                              # clothes: what is visible and belongs to no part of the head
    lab, n = nd.label(own)
    own = np.isin(lab, 1 + np.flatnonzero(nd.sum(own, lab, range(1, n + 1)) >= H * B / 2000))
    if own.any():
        top, pad = np.flatnonzero(own.any(1))[0], H // 6
        hull = nd.binary_closing(np.pad(own, pad, mode="edge"), iterations=pad - 10)[pad:-pad, pad:-pad] & fig & (np.arange(H)[:, None] > top + 6)       # and what hair and chin hide of them
        at = nd.distance_transform_edt(~own, return_distances=False, return_indices=True)
        seam = fig & (cover < 0.5) & nd.binary_dilation(own, iterations=max(6, H // 120)) & ~own                                                # a hair's breadth that belongs to no layer
        fill = pic[at[0], at[1], :3]
        if bald is not None:                                                     # clothes that were painted without the hair, not the stretched edge of what is visible
            none = np.zeros((H, B))
            hull &= figure(bald, none, none, none > 0) | own
            fill = np.where(own[..., None], fill, bald[..., :3])
        body = np.dstack([np.where(seam[..., None], pic[..., :3], fill), 255 * nd.gaussian_filter((own | hull | seam).astype(np.float32), 0.6)])
        out["body"] = over([*group.get("neck", []), body])
    if talk is not None:
        out["mouth_open"] = open_mouth(talk, out["mouth"])
    return out


def open_mouth(pic, mouth):
    """The mouth of the second drawing, put under the upper edge of the closed one. The edit model never keeps its place to the pixel."""
    ys, xs = np.where(mouth[..., 3] > 60)
    x, y, r = int((xs.min() + xs.max()) / 2), int(ys.min()), int(xs.max() - xs.min())
    box = slice(max(0, y - r // 2), y + r), slice(max(0, x - r), x + r)
    crop = pic[box][..., :3]
    k = np.abs(crop - np.median(crop.reshape(-1, 3), 0)).max(-1) > 40            # not skin
    lab, n = nd.label(k)
    k = np.isin(lab, np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])), invert=True)                          # nose, jaw and collar run out of the window, a small mouth does not
    lab, n = nd.label(k)
    k = nd.binary_fill_holes(lab == 1 + int(np.argmax(nd.sum(k, lab, range(1, n + 1))))) if n else k
    ys, xs = np.where(k)
    if n == 0 or np.ptp(ys) < r / 12:
        sys.exit("no small open mouth in the talk picture: ask for one \"about as wide as her closed mouth\" and nothing else changed")
    out = np.zeros_like(mouth)
    out[box] = np.dstack([crop, 255 * nd.gaussian_filter(nd.binary_dilation(k).astype(np.float32), 0.5)])
    return np.roll(out, (y - (box[0].start + ys.min()), x - (box[1].start + (xs.min() + xs.max()) // 2)), (0, 1))


# voice --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def mouths(x, sr, fps, frames, start=0.0, step=3):
    """Closed, half, open (0, 0.5, 1) per frame from the loudness of a mono voice that begins at start seconds of the shot. One drawing stays for step frames, and an open one is shown
    at most twice in a row: lips that stay open look like a yawn, lips that follow every sound look like a dubbed film."""
    out, v, last = [0.0] * frames, [], [0.0, 0.0]
    for f in range(0, frames, step):
        a, b = (round((g / fps - start) * sr) for g in (f, f + step))
        s = x[max(0, a):max(0, b)]
        v.append(float(np.sqrt(np.mean(np.square(s)))) if len(s) else 0.0)
    full = np.percentile([q for q in v if q > 0], 90) if any(v) else 1
    for k, q in enumerate(v):
        m = 0.0 if q < 0.16 * full else 0.5 if q < 0.6 * full else 1.0
        if m and last == [m, m]:
            m -= 0.5
        last = [last[1], m]
        out[k * step:(k + 1) * step] = [m] * len(out[k * step:(k + 1) * step])
    return out


def lips(who, shot, step):
    f, t0, m = P / "audio/voice.json", shot["start"] / TL["fps"], [0.0] * shot["frames"]
    if not f.is_file():
        sys.exit(f"{shot['id']}: the mouth of {who} needs the voices first: anime PROJECT voices")
    import soundfile as sf
    for l in json.loads(f.read_text(encoding="utf-8"))["lines"]:
        if l["who"] == who and l["start"] < t0 + shot["frames"] / TL["fps"] and l["start"] + l["duration"] > t0:
            x, sr = sf.read(P / "audio" / l["file"])
            m = np.maximum(m, mouths(x.mean(1) if x.ndim > 1 else x, sr, TL["fps"], shot["frames"], l["start"] - t0, step)).tolist()
    return m


# Iki ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def node(script, *args):
    if not (IKI / "node_modules/@ikijs/mcp").is_dir():
        sys.exit("the rig programs are missing: python3 setup.py rig --root " + str(ROOT))
    exe = ROOT / "bin/node.exe"
    env = dict(os.environ, **own_home(HF / "user"), STUDIO_BROWSER=ENV["STUDIO_BROWSER"], IKI=str(IKI), HF=str(HF))
    r = subprocess.run([str(exe) if exe.exists() else "node", str(HERE / script), *map(str, args)], env=env)
    if r.returncode:
        sys.exit(r.returncode)


def render(model, out, frames, size, **more):
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    job = W / "rig" / f"job_{out.name}.json"
    job.write_text(json.dumps(dict(model=str(model), out=str(out), frames=frames, size=size, fps=TL["fps"], **more)), encoding="utf-8")
    node("rig_render.mjs", job)
    got = sorted(out.glob("f_*.png"))
    if len(got) != frames:
        sys.exit(f"{out.name}: {len(got)} of {frames} frames")
    return got


def look(name):
    turns = [({"AngleX": x, "AngleY": y}, f"turn {x} nod {y}") for y in (14, 0, -14) for x in (-20, 0, 20)]
    lids = [({"EyeLOpen": k, "EyeROpen": k}, f"lids {k}") for k in (0.5, 0)] + [({"EyeLOpen": 0, "EyeROpen": 0, "EyeLSmile": 1, "EyeRSmile": 1, "MouthForm": 0.9}, "smile")]
    talk = [({"MouthOpenY": 0.5}, "mouth half"), ({"MouthOpenY": 1}, "mouth open"), ({"EyeBallX": 0.9, "EyeBallY": 0.3, "AngleZ": 12, "AngleX": -20, "MouthOpenY": 1}, "all together")]
    cells = turns + lids + talk
    files, C = render(P / "rig" / f"{name}.iki", W / "rig" / f"look_{name}", len(cells), 720, poses=[c[0] for c in cells]), 460
    sheet = Image.new("RGB", (C * 5, (C + 22) * 3), (24, 24, 28))
    for k, (f, (_, text)) in enumerate(zip(files, cells)):
        col, row = (k % 3, k // 3) if k < 9 else (3 + (k - 9) // 3, (k - 9) % 3)                        # nine turns left, lids and mouths on dark and light at the right
        im = Image.open(f)
        im = Image.alpha_composite(Image.new("RGBA", im.size, (236, 238, 240, 255) if col == 4 else (52, 66, 108, 255)), im).convert("RGB")
        sheet.paste(im.resize((C, round(C * im.height / im.width)), Image.LANCZOS).crop((0, 0, C, C)), (col * C, row * (C + 22) + 22))
        ImageDraw.Draw(sheet).text((col * C + 6, row * (C + 22) + 5), text, fill=(230, 230, 230))
    p = W / "rig" / f"look_{name}.jpg"
    sheet.save(p, quality=90)
    print("LOOK at", p, "- neck and collar, hair roots, lash on the closed eye, lips. Then at single frames in", files[0].parent)


def number(name, text, most):
    try:
        v = float(text)
    except ValueError:
        v = -1
    if not 0 <= v <= most:
        sys.exit(f"{name}={text}: a number of degrees from 0 to {most}")
    return v


def build(name, picture, folder, talk=None, bald=None, plan=None):
    pic = rgba(there(picture))
    size, found = (pic.shape[1], pic.shape[0]), {}
    for f in sorted(there(folder).glob("*.png")):
        found[re.sub(r"^\d+_", "", f.stem)] = f
    tmp = W / "rig" / f"roles_{name}"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    if "face" in found and {"eye_L", "eye_R"} <= set(found):
        if bald:
            sys.exit(f"bald= fills the clothes behind the hair in layers of See-through. {folder} holds finished parts: draw them complete there")
        out = {k: clean(rgba(f, size)) for k, f in found.items()}
        if talk:
            out["mouth_open"] = open_mouth(rgba(there(talk), size), out["mouth"])
    else:
        parts = [(re.sub(r"-[lr]$", "", k).replace("_", " "), f) for k, f in found.items() if not re.search(r"depth$|^src_|^sheet|^reco|^head$", k)]
        if not all(f.name[0].isdigit() for _, f in parts):
            parts.sort(key=lambda p: [*ROLE, p[0]].index(p[0]))                  # the folder of See-through itself has no numbers
        print("not moved on their own:", ", ".join(sorted({n for n, _ in parts} - set(ROLE))) or "nothing")
        out = roles(pic, [(n, rgba(f, size)) for n, f in parts if n in ROLE], rgba(there(talk), size) if talk else None, rgba(there(bald), size) if bald else None)
    for r, a in out.items():
        save(a, tmp / f"{r}.png")
    (P / "rig").mkdir(exist_ok=True)
    node("rig_build.mjs", tmp, P / "rig" / f"{name}.iki", json.dumps(plan or {}))
    look(name)


def ground(o):
    b = o.get("back", "#000000")
    if b.startswith("#"):
        return Image.new("RGBA", (1920, 1080), b)
    p = W / "key" / f"{b[4:]}.png" if b.startswith("key:") else P / b
    if not p.is_file():
        sys.exit(f"background {b} is missing: {p}")
    im = Image.open(p).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    return (im.filter(ImageFilter.GaussianBlur(o["blur"])) if o.get("blur") else im).convert("RGBA")


def shot(sid):
    o = json.loads((P / "rig/rig.json").read_text(encoding="utf-8")).get(sid)
    s = next((s for s in TL["shots"] if s["id"] == sid), None)
    if not o or not s:
        sys.exit(f"{sid} is missing in rig/rig.json or timeline.json")
    act, size = P / "rig" / f"{sid}.js", o.get("size", 1180)
    mouth = lips(o["who"], s, o.get("step", 3)) if o.get("who") else [0.0] * s["frames"]
    files = render(P / "rig" / f"{o['model']}.iki", W / "rig" / sid, s["frames"], size, mouth=mouth, seed=o.get("seed", 1), act=str(act) if act.is_file() else None)
    back, out, seen, tint = ground(o), W / "up" / sid, set(), ImageColor.getrgb(o.get("tint", "#ffffff"))
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for k, f in enumerate(files):
        im, fr = Image.open(f).convert("RGBA"), back.copy()
        im = Image.merge("RGBA", [c.point([round(v * t / 255) for v in range(256)]) for c, t in zip(im.split(), (*tint, 255))])
        layer = Image.new("RGBA", fr.size)
        layer.paste(im, (round(o.get("x", 960) - im.width / 2), round(o.get("y", 1080 + size * 0.03) - im.height)))
        fr = Image.alpha_composite(fr, layer).convert("RGB")
        fr.save(out / f"f_{k:04d}.png", compress_level=2)
        seen.add(hash(fr.resize((240, 135)).tobytes()))
    opened = sum(1 for a, b in zip([0, *mouth], mouth) if b > a == 0)
    print("RIG", sid, len(files), "frames,", len(seen), "different,", opened, "times the mouth opens", "" if len(seen) > len(files) / 4 else "PROBLEM: hardly any movement")
    cut_note(sid, "SKIP", "SPAN")


def main():
    a, opt = [x for x in sys.argv[1:] if "=" not in x], dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x)
    if not a:
        sys.exit(__doc__)
    (W / "rig").mkdir(exist_ok=True)
    if a[0] == "crop" and len(a) == 3:
        im = Image.open(there(a[2]))
        x = int(opt.get("x", (im.width - im.height) // 2))
        out = P / a[1]
        out.parent.mkdir(parents=True, exist_ok=True)
        im.crop((x, 0, x + im.height, im.height)).save(out)
        size = im.height * int(opt.get("up", 1))
        if size > im.height:
            gpu = ENV.get("STUDIO_GPU2", ENV["STUDIO_GPU"])
            with gpu_lock(gpu):
                subprocess.run([ENV["STUDIO_PYTHON"], str(HERE / "upscale.py"), str(out), str(out), f"size={size}x{size}", "net=still"], check=True, cwd=ROOT,
                               env=card_env(gpu))
        print("CROP", out, f"{size}x{size} from x={x}")
    elif a[0] == "build" and len(a) == 4:
        if wrong := set(opt) - {"talk", "bald", "turn", "nod", "body"}:
            sys.exit(f"rig build does not know {', '.join(sorted(wrong))}. Options: talk= bald= turn= nod= body=")
        plan = {k: {"angle": number(k, opt.get(k, 0), most)} for k, most in (("turn", 45), ("nod", 30), ("body", 15))}
        if plan["nod"]["angle"] and not plan["turn"]["angle"]:
            sys.exit("nod works only together with turn: turn=28 nod=18")
        build(*a[1:], opt.get("talk"), opt.get("bald"), plan)
    elif a[0] == "look" and len(a) == 2:
        look(a[1])
    elif a[0] in ("crop", "build", "look"):
        sys.exit(__doc__)
    else:
        for sid in a:
            shot(sid)


if __name__ == "__main__":
    main()
