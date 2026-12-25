"""Screen a film for flashes that can trigger seizures.   anime PROJECT flash FILM.mp4 [area=0.25]   or, for any film:   python flash.py FILM.mp4

Counts flashes the way ITU-R BT.1702 and WCAG 2.3.1 define them: a pair of opposing changes of at least 10 % of full luminance whose darker side is below 80 %, and every pair
of changes to and from a saturated red. More than three in one second on at least a quarter of the picture is a PROBLEM. area=0.03 comes close to the stricter estimate of WCAG for
films that are watched large on a web page. This is a screening, not one of the certified tests that broadcasters ask for, and it does not judge stripes and spirals.
Needs ffmpeg and NumPy only.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

W_, H_ = 64, 36                                                                  # cells in which changes are counted
LIMIT = 3


def frames(path):
    q = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "json", str(path)], capture_output=True, text=True, check=True)
    a, b = map(int, json.loads(q.stdout)["streams"][0]["avg_frame_rate"].split("/"))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", f"scale={W_}:{H_}:flags=area,format=rgb24", "-fps_mode", "passthrough", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    c = np.frombuffer(raw, np.uint8).reshape(-1, H_ * W_, 3).astype(np.float32) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), a / b                              # linear light


def changes(x, step, bright=math.inf):
    """True where a cell has completed a rise or a fall of at least step, always in turns. The darker side has to be below bright."""
    out = np.zeros(x.shape, bool)
    lo, hi, way = x[0].copy(), x[0].copy(), np.zeros(x.shape[1], np.int8)
    for k in range(1, len(x)):
        v = x[k]
        lo, hi = np.minimum(lo, v), np.maximum(hi, v)
        up = (way != 1) & (v - lo >= step) & (lo < bright)
        down = ~up & (way != -1) & (hi - v >= step) & (v < bright)
        way[up], way[down] = 1, -1
        hi[up], lo[down] = v[up], v[down]                                        # the next change is measured from the peak or valley that follows
        out[k] = up | down
    return out


def per_second(ch, fps, area):
    """Flashes within the second that ends at each frame, reached by at least the given share of the picture."""
    n = max(1, round(fps))
    c = np.cumsum(ch, 0, dtype=np.int32)
    c[n:] = c[n:] - c[:-n]
    k = max(1, math.ceil(area * ch.shape[1]))
    return np.sort(c, 1)[:, -k] / 2


def screen(path, area=0.25):
    """-> list of (kind, most flashes in one second, [(from, to) in seconds where it is more than three])"""
    rgb, fps = frames(path)
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    red = ((rgb[..., 0] >= 0.8 * rgb.sum(-1)) & (rgb[..., 0] >= 0.1)).astype(np.float32)
    out = []
    for kind, ch in (("light", changes(lum, 0.1, 0.8)), ("red", changes(red, 1.0))):
        f = per_second(ch, fps, area)
        spans, bad = [], np.flatnonzero(f > LIMIT)
        for k in bad:
            a, b = max(0.0, (k + 1) / fps - 1), (k + 1) / fps
            if spans and a <= spans[-1][1]:
                spans[-1][1] = b
            else:
                spans.append([a, b])
        out.append((kind, float(f.max()), [(round(a, 2), round(b, 2)) for a, b in spans]))
    return out


def report(path, area=0.25):
    """-> [(fine, text)]"""
    return [(not spans, f"{kind} flashes: at most {most:g} in one second on {area:.0%} of the picture" + (f", limit {LIMIT}, too many at " + ", ".join(f"{a:g} to {b:g} s" for a, b in spans) if spans else ""))
            for kind, most, spans in screen(path, area)]


if __name__ == "__main__":
    args, opt = [a for a in sys.argv[1:] if "=" not in a], dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    if len(args) != 1:
        sys.exit(__doc__)
    film = args[0]
    if "ANIME_PROJECT" in os.environ:                                            # inside a project a name counts from the project folder
        from studio_env import there
        film = there(film)
    lines = report(film, float(opt.get("area", 0.25)))
    for ok, text in lines:
        print("ok:     " if ok else "PROBLEM:", text)
    sys.exit(0 if all(ok for ok, _ in lines) else 1)
