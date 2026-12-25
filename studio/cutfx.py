"""Light, camera and impact effects for the cut. All are pure functions of the local frame number f and take and return a 1920x1080 RGB picture.

Import them in effects.py of the project: from cutfx import *
"""
import math
import random

import numpy as np
from PIL import Image, ImageFilter

GOLD, RED, WHITE, VIOLET, BLUE = (255, 214, 120), (225, 20, 45), (255, 255, 255), (190, 120, 255), (90, 170, 255)
YY, XX = np.mgrid[0:270, 0:480].astype(np.float32) * 4                           # light effects are computed at quarter size and added


def light(im, layer):
    """Add a (270, 480, 3) light layer; what is already bright burns to white."""
    l = np.stack([np.asarray(Image.fromarray(layer[..., c]).resize((1920, 1080), Image.BICUBIC)) for c in range(3)], -1)
    return Image.fromarray(np.clip(np.asarray(im).astype(np.float32) + l, 0, 255).astype(np.uint8))


def beam(im, f, cx, base, top, wide, col):
    """Pillar of light that slams open, overshoots and pulses. base: y of its foot, wide: final half width."""
    w = wide * (1 - math.exp(-(f + 1) / 3.5)) * (1 + 0.25 * math.exp(-f / 6) * math.cos(f * 0.9)) * (1 + 0.05 * math.sin(f * 2.4))
    d = np.abs(XX - cx) / (1 + 0.35 * np.clip((base - YY) / 1080, 0, 1))
    core = np.clip((w * 0.55 - d) / 14, 0, 1)
    halo = np.exp(-np.maximum(0, d - w * 0.5) / (w * 0.75))
    up = np.clip((base - YY) / 40 + 0.5, 0, 1) * np.clip((YY - top) / 60 + 1, 0, 1)
    foot = np.exp(-np.hypot(XX - cx, (YY - base) * 1.9) / (w * 1.6 + 60))
    c = np.array(col, np.float32)
    k = min(1.0, 0.75 + 0.5 * math.exp(-f / 5))
    return light(im, ((core * 255 * up)[..., None] * np.array([1, 1, 0.92], np.float32) + (halo * up * 0.75 + foot * 0.8)[..., None] * c) * k)


def ring(im, f, at, cx, cy, speed, flat, col, power=1.0):
    """Shock wave: a glowing ellipse that races outward."""
    if f < at:
        return im
    t = f - at + 1
    r = speed * t ** 0.85
    d = np.hypot(XX - cx, (YY - cy) / flat)
    k = power * math.exp(-t / 9)
    g = np.exp(-np.abs(d - r) / (14 + 2.2 * t)) + 0.5 * np.exp(-np.abs(d - r * 0.72) / (10 + 2 * t))
    return light(im, (g * k)[..., None] * np.array(col, np.float32) * 1.3)


def push(im, z, cx=960, cy=540):
    """Camera push towards (cx, cy)."""
    if z <= 1.001:
        return im
    w, h = 1920 / z, 1080 / z
    l, t = cx - w * cx / 1920, cy - h * cy / 1080
    return im.resize((1920, 1080), Image.BICUBIC, box=(l, t, l + w, t + h))


def slash(im, f, start=9, angle=-17, at=(960, 600), travel=430, tint=(0.78, 0.86, 1.05)):
    """A cut through the whole picture: a glowing line runs across it, from frame start the two halves slide apart. at: a point on the line, angle in degrees, tint: colour of
    the drained picture."""
    big = im.resize((2276, 1280), Image.BICUBIC)                                 # closer: the film shows (178, 71) to (2098, 1151), the rest is reserve for sliding
    a = np.asarray(big).astype(np.float32)
    g = a.mean(-1, keepdims=True)
    a = g * np.array(tint, np.float32)
    ang = math.radians(angle)
    dx, dy = math.cos(ang), math.sin(ang)
    yy, xx = np.mgrid[0:1080, 0:1920].astype(np.float32)
    side = (yy - at[1]) * dx - (xx - at[0]) * dy                                     # distance to the line, negative above it
    along = (xx - at[0]) * dx + (yy - at[1]) * dy
    s = 0.0 if f < start else travel * (1 - math.exp(-(f - start) / 10))
    wide = np.pad(np.clip(a, 0, 255).astype(np.uint8), ((0, 0), (160, 160), (0, 0)), mode="reflect")          # mirrored clouds at the sides,
    wide = Image.fromarray(np.pad(wide, ((60, 60), (0, 0), (0, 0)), mode="edge"))                             # stretched sky above
    a = a[71:1151, 178:2098]
    if s:
        def move(k):
            im2 = wide.transform((1920, 1080), Image.AFFINE, (1, 0, 160 + 178 - k * dx, 0, 1, 60 + 71 - k * dy), Image.BICUBIC)
            return np.asarray(im2).astype(np.float32)
        gap = min(12.0, (f - start) * 0.9)
        up, down = move(-s * 0.70), move(s * 0.30)                                # the upper half slides down the slope, to the left
        a = np.where((side < -gap)[..., None], up, np.where((side > gap)[..., None], down, 0.0))
    reach = -1100 + 2200 * min(1.0, (f + 1) / 3)
    width = 3.0 + (7 * math.exp(-f / 4)) + (min(12.0, (f - start) * 0.9) if f >= start else 0)
    core = np.clip(width - np.abs(side), 0, 2.5) / 2.5 * (along < reach)
    glow = np.exp(-(np.maximum(0, np.abs(side) - width) / (40 + 4 * f)) ** 1.0) * (along < reach)
    a = a + glow[..., None] * np.array([255, 18, 48], np.float32) * (0.9 if f < start else 0.75)
    a = a * (1 - core[..., None]) + core[..., None] * np.array([255, 235, 235], np.float32)
    if f in (3, 4):                                                              # one impact frame: negative
        a = 255 - np.clip(a, 0, 255)
        a = a.mean(-1, keepdims=True) * np.array([1.0, 0.25, 0.3], np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def drain(im, f, over=6, dark=0.18):
    """The colour leaves the picture within over frames, only red survives."""
    a = np.asarray(im).astype(np.float32)
    g = a @ np.array([0.3, 0.59, 0.11], np.float32)
    red = np.clip((a[..., 0] - np.maximum(a[..., 1], a[..., 2]) - 40) / 60, 0, 1)
    k = min(1.0, f / over) * (1 - 0.85 * red)
    a = a * (1 - k[..., None]) + (g[..., None] * np.array([0.88, 0.94, 1.06], np.float32)) * k[..., None]
    return Image.fromarray(np.clip(a * (1 - dark * min(1.0, f / over)), 0, 255).astype(np.uint8))


def diffusion(im, k=0.35, radius=14):
    """Diffusion filter: a blurred copy is laid over the picture so that light areas bloom while lines stay sharp. k: strength, radius in pixels. 0.2 to 0.5 is usual."""
    small = im.resize((480, 270), Image.BOX).filter(ImageFilter.GaussianBlur(radius / 4))
    b = np.asarray(small.resize((1920, 1080), Image.BICUBIC)).astype(np.float32) / 255
    a = np.asarray(im).astype(np.float32) / 255
    return Image.fromarray(np.clip((a + (1 - a) * b * b * k) * 255 + 0.5, 0, 255).astype(np.uint8))


def para(im, col, k=0.35, angle=-90, reach=0.6, mode="shade"):
    """Graded colour film over a part of the picture. angle: the side it comes from (0 right, -90 top, 90 bottom, 180 left), reach: how far it goes in (1 = the whole way),
    mode "shade" darkens towards col, "light" brightens towards it. Ties figure and background together and leads the eye away from the edge.
    Shade the side away from the light: over a moon or a lamp it turns the light grey."""
    x, y = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    d = ((XX - 958) / 958 * x + (YY - 538) / 538 * y) / (abs(x) + abs(y))        # 1 at the side it comes from, -1 opposite
    m = np.clip((d - (1 - 2 * reach)) / (2 * reach), 0, 1) ** 1.5 * k
    m = np.asarray(Image.fromarray(m.astype(np.float32)).resize((1920, 1080), Image.BICUBIC))[..., None]
    a, c = np.asarray(im).astype(np.float32) / 255, np.array(col, np.float32) / 255
    to = a * c if mode == "shade" else 1 - (1 - a) * (1 - c)
    return Image.fromarray(np.clip((a + (to - a) * m) * 255 + 0.5, 0, 255).astype(np.uint8))


def grain(im, f, k=4, step=2):
    """Fine film grain that changes every step frames. k: strength in steps of 255. It also hides colour bands in dark skies. Costs bit rate."""
    n = np.random.default_rng(f // step).normal(0, k, (1080, 1920, 1)).astype(np.float32)
    return Image.fromarray(np.clip(np.asarray(im).astype(np.float32) + n + 0.5, 0, 255).astype(np.uint8))


def blue_glow(im, k):
    """Bright blue pixels bloom, for glowing eyes. k: strength."""
    a = np.asarray(im).astype(np.float32)
    m = np.clip((a[..., 2] - a[..., 0] - 45) / 70, 0, 1) * np.clip((a[..., 2] - 110) / 90, 0, 1)
    small = Image.fromarray((m * 255).astype(np.uint8)).resize((480, 270), Image.BOX)
    wide = np.asarray(small.filter(ImageFilter.GaussianBlur(16)).resize((1920, 1080), Image.BICUBIC)).astype(np.float32) / 255
    near = np.asarray(small.filter(ImageFilter.GaussianBlur(4)).resize((1920, 1080), Image.BICUBIC)).astype(np.float32) / 255
    return Image.fromarray(np.clip(a + (wide * 1.6 + near * 0.6)[..., None] * k * np.array([40, 130, 235], np.float32), 0, 255).astype(np.uint8))


def shaken(im, sid, f, table):
    """Shake with a zoom punch. table: [(shot, first frame, pixels, frames until half)]"""
    x = y = 0.0
    punch = 0.0
    for s, at, px, half in table:
        if s == sid and f >= at:
            k = px * 0.5 ** ((f - at) / half)
            r = random.Random(f"{sid}{at}{f}")
            x += k * r.uniform(-1, 1)
            y += k * r.uniform(-1, 1)
            punch += k / 900
    if abs(x) + abs(y) < 0.6 and punch < 0.002:
        return im
    z = 1 + punch + (abs(x) / 960 + abs(y) / 540) * 1.05                         # zoom in far enough that no border shows
    w, h = 1920 / z, 1080 / z
    l, t = (1920 - w) / 2 + x, (1080 - h) / 2 + y
    l, t = min(max(l, 0), 1920 - w), min(max(t, 0), 1080 - h)
    return im.resize((1920, 1080), Image.BICUBIC, box=(l, t, l + w, t + h))


def fringe(im, px):
    """Colour fringe: red and blue run apart by px pixels."""
    if px < 1:
        return im
    r, g, b = im.split()
    r = r.transform(r.size, Image.AFFINE, (1, 0, px, 0, 1, 0), fillcolor=None)
    b = b.transform(b.size, Image.AFFINE, (1, 0, -px, 0, 1, 0))
    m = Image.merge("RGB", (r, g, b))
    k = int(px) + 1
    m.paste(im.crop((0, 0, k, 1080)), (0, 0))
    m.paste(im.crop((1920 - k, 0, 1920, 1080)), (1920 - k, 0))
    return m


def flash(im, u, k, col, curve):
    """Full-screen flash. u: 0 to 1 over its length, k: strength, curve "out" fades out, "in" fades in."""
    v = k * ((1 - u) ** 1.6 if curve == "out" else u ** 1.8)
    a = np.asarray(im).astype(np.float32)
    c = np.array(col, np.float32)
    a = 255 - (255 - a) * (1 - c / 255 * min(1, v * 1.15))                       # screen: bright parts burn out first
    a = a * (1 - max(0, v - 0.6) / 0.4 * 0.9) + c * (max(0, v - 0.6) / 0.4 * 0.9) if v > 0.6 else a
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
