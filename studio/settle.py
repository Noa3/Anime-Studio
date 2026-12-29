"""settle(BEFORE, AFTER): pixels that an edit in place did not mean to change come from the picture before.

Without it faint noise adds up: after four edits in a row the empty background was full of specks. Only where the two pictures really differ the new one stays, with a soft edge of a few pixels.
A change of the whole picture (another time of day) stays whole.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd


def changed(a, b):
    """Mask 0 to 1 of what differs. Specks below 1/5000 of the picture are noise."""
    d = np.abs(a - b).max(-1)
    lab, n = nd.label(nd.gaussian_filter(d, 2) > 8)
    big = np.isin(lab, 1 + np.flatnonzero(nd.sum(d > 8, lab, range(1, n + 1)) >= lab.size / 5000))
    return nd.gaussian_filter(nd.binary_dilation(big, iterations=max(3, len(a) // 200)).astype(np.float32), 1.5)


def settle(before, after):
    a, b = (np.asarray(Image.open(p).convert("RGB")).astype(np.float32) for p in (before, after))
    k = changed(a, b)[..., None]
    Image.fromarray(np.uint8(np.rint(a * (1 - k) + b * k))).save(after)
