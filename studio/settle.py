"""settle(BEFORE, AFTER): pixels that an edit in place did not mean to change come from the picture before. The picture as the model drew it stays beside it as <name>_raw.png.

Without it faint noise adds up: after four edits in a row the empty background was full of specks. Only where the two pictures really differ the new one stays, with a soft edge of a few pixels.
A change of the whole picture (another time of day) stays whole.
"""
import shutil

import numpy as np
from PIL import Image
from scipy import ndimage as nd

FAINT = 20                                                                       # of 255 levels, smoothed over 2 pixels. In 11 edits of clean pictures the noise of the model reached 19


def changed(a, b):
    """-> mask 0 to 1 of what differs, number of places kept, number put back. A place stays when it covers 1/5000 of the picture or can be seen clearly; what is small and faint is noise."""
    d = np.abs(a - b).max(-1)
    soft = nd.gaussian_filter(d, 2)
    lab, n = nd.label(soft > 8)
    ids = range(1, n + 1)
    real = (nd.sum(d > 8, lab, ids) >= lab.size / 5000) | (nd.maximum(soft, lab, ids) > FAINT) if n else np.zeros(0, bool)
    big = np.isin(lab, 1 + np.flatnonzero(real))
    return nd.gaussian_filter(nd.binary_dilation(big, iterations=max(3, len(a) // 200)).astype(np.float32), 1.5), int(real.sum()), int(n - real.sum())


def settle(before, after):
    raw = after.with_name(after.stem + "_raw.png")
    shutil.copyfile(after, raw)
    a, b = (np.asarray(Image.open(p).convert("RGB")).astype(np.float32) for p in (before, after))
    k, kept, back = changed(a, b)
    Image.fromarray(np.uint8(np.rint(a * (1 - k[..., None]) + b * k[..., None]))).save(after)
    print(f"KEEP {after.parent.name}/{after.name}: {kept} changed places stay, {back} faint ones put back. Something missing? pick {after.parent.name}={raw.stem}", flush=True)
