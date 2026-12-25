"""What happens on which frame. Every number is a local frame of the shot (24 fps). An empty table is fine."""
from cutfx import *

SKIP = {"s02": 4}                                                                # raw frames to drop at the start: the model needs a moment to get going
SPAN = {}                                                                        # "s02": (10, 40) uses only these raw frames, spread over the shot, so that an event lands on its beat
PARTS = {}                                                                       # "s02": [("s02a", 0), ("s02", 18)] cuts inside a shot, needs source() below
HOLD = {"s01": 2, "s03": [(0, 4, 4), (4, 54, 2)]}                                # drawings on twos (3 = on threes); s03 freezes 4 frames on the hit, then goes on in twos
LINES = {"s02": 0.6}                                                             # speed lines (gfx fx_speedlines), strength
IMPACT = [("s03", 0)]                                                            # three frames of hand-drawn impact (gfx fx_impact) from this frame on
FLASH = [("s02", 0, 4, WHITE, 0.8, "out"), ("s02", 31, 5, WHITE, 1.0, "in"), ("s03", 0, 6, WHITE, 1.0, "out")]          # frame, length, colour, strength, out or in
SHAKE = [("s02", 0, 14, 20), ("s03", 0, 34, 4)]                                 # frame, pixels, frames until half
SUBPOS = {}                                                                      # 1: "an9" puts burnt-in subtitle 1 into another corner (numbers as on the number pad)


def grade(sid, im, f):
    """Colour and light of the picture, before the camera. One recipe per scene, the same in all of its shots. The shade comes from the side away from the light: the moon is above."""
    return diffusion(para(im, (28, 34, 92), 0.45, angle=90), 0.35)


def extra(sid, im, f):
    """Camera and light that the video model does too politely."""
    if sid == "s01":
        im = push(im, 1.0 + 0.0012 * f)
    if sid == "s03":
        im = ring(im, f, 0, 960, 560, 170, 0.7, GOLD)
        im = push(im, 1.05 + 0.0012 * f, 960, 0)                                 # upper edge fixed: small invented subtitles sit at the lower one
    return im
