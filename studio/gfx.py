"""Game graphics, titles and overlays with HyperFrames: gfx/<id>.js of the project -> W/gfx/<id>/f_0000.png (1920x1080, RGBA or RGB).

anime PROJECT gfx [id ...]            render and check
anime PROJECT gfx look id 0,5,9,36    contact sheet over the key picture of the shot -> W/gfx/_look_<id>.jpg
anime PROJECT gfx debug id 20         one frame straight from the browser, shows JavaScript errors

gfx/gfx.json names the sequences: {"s03": {}, "s07": {"alpha": false}, "hud": {"parts": ["s14", "s15"]}, "fx_impact": {"frames": 12}}
  {}               overlay of the shot with the same id, length from the timeline
  alpha: false     opaque, replaces the shot
  parts            one continuous sequence over several shots, split into their folders afterwards
  frames           free length, for effects that are not tied to a shot (fx_speedlines, fx_impact)
Files in gfx/lib/*.js are loaded before the shot, pictures in gfx/assets and plates are copied to assets/. A shot draws from its frame number only: no Date, no Math.random.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys

from PIL import Image

import cmap
from studio_env import ENV, HERE, P, ROOT, TL, W, WIN, options, own_home, same_file

SHOT = {s["id"]: s for s in TL["shots"]}
LIST = P / "gfx/gfx.json"
HF = ROOT / "tools/hyperframes"
FONTS = {"Dela": "DelaGothicOne-Regular.ttf", "Reggae": "ReggaeOne-Regular.ttf", "Rampart": "RampartOne-Regular.ttf", "Yuji": "YujiBoku-Regular.ttf", "Potta": "PottaOne-Regular.ttf"}
PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:transparent;overflow:hidden}canvas{position:absolute;left:0;top:0}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="%(dur).6f" data-width="1920" data-height="1080" data-fps="%(fps)d">
<canvas id="c" width="1920" height="1080"></canvas></div>
<script>window.SHOT=%(meta)s;</script><script src="gx.js"></script>%(libs)s<script src="shot.js"></script></body></html>"""


def specs():
    out = {}
    for sid, o in (json.loads(LIST.read_text()) if LIST.exists() else {}).items():
        parts = o.get("parts", [])
        n = o.get("frames") or (sum(SHOT[p]["frames"] for p in parts) if parts else SHOT[sid]["frames"])
        out[sid] = dict(frames=n, start=SHOT[parts[0] if parts else sid]["start"] if parts or sid in SHOT else 0, alpha=o.get("alpha", True), parts=parts)
    return out


def graphics():
    """shot id -> (frames, alpha) for the cut"""
    out = {}
    for sid, o in specs().items():
        for p in o["parts"] or [sid]:
            if p in SHOT:
                out[p] = (SHOT[p]["frames"], o["alpha"])
    return out


def env():
    return dict(os.environ, **own_home(HF / "user"), npm_config_cache=str(HF / "npm-cache"), HYPERFRAMES_CACHE_DIR=str(HF / "cache"),
             HYPERFRAMES_EXTRACT_CACHE_DIR=str(HF / "extract-cache"), HYPERFRAMES_BROWSER_PATH=ENV["STUDIO_BROWSER"], HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1",
             HYPERFRAMES_NO_UPDATE_CHECK="1", HYPERFRAMES_SKIP_SKILLS="1")


def hyperframes():
    """The command. Windows gets node and the script itself, the .cmd wrapper of npm would mangle special characters."""
    if not WIN:
        return [str(HF / "node_modules/.bin/hyperframes")]
    p = HF / "node_modules/hyperframes"
    b = json.loads((p / "package.json").read_text(encoding="utf-8"))["bin"]
    return [str(ROOT / "bin/node.exe") if (ROOT / "bin/node.exe").exists() else "node", str(p / (b if isinstance(b, str) else b["hyperframes"]))]


def project(sid, o):
    """Real copies, no links: HyperFrames refuses links that leave its folder and then renders empty frames without an error."""
    d = W / "gfx/_proj" / sid
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(ROOT / "fonts", d / "assets/fonts")
    for src in (P / "gfx/assets", P / "plates"):
        if src.is_dir():
            for f in src.glob("*.*"):
                shutil.copy(f, d / "assets" / f.name)
    shutil.copy(HERE / "gx.js", d / "gx.js")
    libs = sorted((P / "gfx/lib").glob("*.js"))
    for f in libs:
        shutil.copy(f, d / f.name)
    shutil.copy(P / "gfx" / f"{sid}.js", d / "shot.js")
    meta = json.dumps(dict(id=sid, frames=o["frames"], start=o["start"], fpb=TL["frames_per_beat"]))
    (d / "index.html").write_text(PAGE % dict(dur=o["frames"] / TL["fps"], fps=TL["fps"], meta=meta, libs="".join(f'<script src="{f.name}"></script>' for f in libs)))
    return d


def browser(d, query, *more):
    cmd = [ENV["STUDIO_BROWSER"], "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--window-size=1920,1080", *more,
           f"{(d / 'index.html').as_uri()}?{query}"]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=env())


def audit(sid, d):
    """Every glyph that is drawn has to exist in its font, and every font has to be loaded."""
    m = re.search(r'<pre id="qa">(.*?)</pre>', browser(d, "qa=1", "--virtual-time-budget=60000", "--dump-dom").stdout, re.S)
    if not m:
        return [f"{sid}: page did not draw, look with: gfx debug {sid} 0"]
    j = json.loads(html.unescape(m.group(1)))
    bad = [f"{sid}: {fam} has no glyph for {miss}" for fam, chars in j["fonts"].items()
           if (miss := [c for c in chars if c != " " and ord(c) not in cmap.cmap(str(ROOT / "fonts" / FONTS[fam]))])]
    return bad + [f"{sid}: font not loaded: {x}" for x in j["loaded"] if not x.endswith(":loaded")]


def render(sid, o):
    d, raw, dst = project(sid, o), W / "gfx/_raw" / sid, W / "gfx" / sid
    shutil.rmtree(raw, ignore_errors=True)
    raw.parent.mkdir(exist_ok=True)
    r = subprocess.run([*hyperframes(), "render", str(d), "--format", "png-sequence", "-o", str(raw), "--fps", str(TL["fps"]), "--quiet", "--no-browser-gpu"],
                       env=env(), capture_output=True, text=True)
    files = sorted(raw.glob("*.png"))
    if r.returncode or len(files) != o["frames"]:
        sys.exit(f"{sid}: {len(files)} of {o['frames']} frames\n{r.stdout[-1500:]}{r.stderr[-1500:]}")
    shutil.rmtree(dst, ignore_errors=True)
    dst.mkdir(parents=True)
    seen = 0
    for k, f in enumerate(files):                                                # output starts at 1; fully opaque frames arrive as RGB
        im = Image.open(f)
        seen += (im.convert("RGBA").getchannel("A").getextrema()[1] > 0)
        assert im.size == (1920, 1080), im.size
        if im.mode == ("RGBA" if o["alpha"] else "RGB"):
            shutil.move(f, dst / f"f_{k:04d}.png")
        else:
            im.convert("RGBA" if o["alpha"] else "RGB").save(dst / f"f_{k:04d}.png", compress_level=3)
    n = 0
    for p in o["parts"]:
        q = W / "gfx" / p
        shutil.rmtree(q, ignore_errors=True)
        q.mkdir()
        for k in range(SHOT[p]["frames"]):
            same_file(dst / f"f_{n + k:04d}.png", q / f"f_{k:04d}.png")
        n += SHOT[p]["frames"]
    bad = audit(sid, d) + ([] if seen else [f"{sid}: every frame is empty"])
    print("GFX", sid, o["frames"], "frames,", seen, "not empty", *("PROBLEM " + b for b in bad), flush=True)
    return bad


if __name__ == "__main__":
    args, opt = options(sys.argv[1:])
    if args[:1] == ["debug"]:
        d = project(args[1], specs()[args[1]])
        png = W / "gfx" / f"_debug_{args[1]}_{args[2]}.png"
        e = browser(d, f"f={args[2]}", "--enable-logging=stderr", "--v=0", "--virtual-time-budget=6000", "--default-background-color=00000000", f"--screenshot={png}").stderr
        print(png, *[l for l in e.splitlines() if "CONSOLE" in l or "Uncaught" in l], sep="\n")
    elif args[:1] == ["look"]:
        sid = args[1]
        key, tiles = W / "key" / f"{sid}.png", []
        (W / "gfx/_look").mkdir(parents=True, exist_ok=True)
        for f in (args[2].split(",") if len(args) > 2 else [str(k * (specs()[sid]["frames"] - 1) // 11) for k in range(12)]):
            im = Image.open(W / "gfx" / sid / f"f_{int(f):04d}.png").convert("RGBA")
            bg = (Image.open(key).convert("RGBA") if key.exists() else Image.new("RGBA", (64, 36), (118, 118, 124, 255))).resize(im.size)
            Image.alpha_composite(bg, im).convert("RGB").save(p := W / "gfx/_look" / f"{sid}_{int(f):04d}.png")
            tiles.append(p)
        from sheet import sheet
        sheet(W / "gfx" / f"_look_{sid}.jpg", 4, 345, tiles)
    else:
        all_ = specs()
        bad = [b for sid in (args or all_) for b in render(sid, all_[sid])]
        sys.exit(1 if bad else 0)
