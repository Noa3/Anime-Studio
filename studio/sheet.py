#!/usr/bin/env python3
"""sheet.py OUT.jpg COLUMNS WIDTH file [file ...]: labelled contact sheet. A video is given as FILE.mp4@frame, a folder as DIR@frame (f_NNNN.png)."""
import subprocess
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def load(a):
    p, _, f = str(a).partition("@")
    p = Path(p)
    if p.is_dir():
        return Image.open(p / f"f_{int(f or 0):04d}.png"), f"{p.name} {f}"
    if p.suffix in (".mp4", ".mov", ".webm"):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"select=eq(n\\,{int(f or 0)})", "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, check=True).stdout
        return Image.open(BytesIO(raw)), f"{p.stem} {f}"
    return Image.open(p), f"{p.parent.name} {p.stem}"


def sheet(out, cols, w, files):
    font = ImageFont.load_default(16)
    tiles = []
    for a in files:
        a, name = a if isinstance(a, tuple) else (a, None)                       # (file, label): another label than the file name
        im, own = load(a)
        name = name or own
        if im.mode == "RGBA":
            im = Image.alpha_composite(Image.new("RGBA", im.size, (110, 110, 118, 255)), im)
        im = im.convert("RGB")
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        bar = Image.new("RGB", (w, im.height + 20))                              # the label stands above the picture: on the picture it hid the upper left corner
        bar.paste(im, (0, 20))
        ImageDraw.Draw(bar).text((4, 1), name, fill=(255, 230, 0), font=font)
        tiles.append(bar)
    h = max(t.height for t in tiles)
    big = Image.new("RGB", (cols * w, -(-len(tiles) // cols) * h))
    for k, t in enumerate(tiles):
        big.paste(t, (k % cols * w, k // cols * h))
    big.save(out, quality=90)
    print(out, big.size)


if __name__ == "__main__":
    sheet(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
