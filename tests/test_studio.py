"""Checks with known answers for the flash screening, the light effects and the held drawings. Needs ffmpeg, NumPy, SciPy and Pillow, no graphics card and no installed studio.

    ROOT/venv/tools/bin/python tests/test_studio.py          (Windows: ROOT\\venv\\tools\\Scripts\\python)
"""
import ast
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))
sys.dont_write_bytecode = True

import cutfx
import flash

BLACK = "color=c=black:s=640x360:r=24"
BOX = ",drawbox={area}c={col}:t=fill:enable='lt(mod(n,{n}),{half})'"


def blink(per_second, col="white", area="", ground=BLACK):
    n = 24 // per_second
    return ground + BOX.format(area=area, col=col, n=n, half=n // 2)


class Flash(unittest.TestCase):
    """Films that blink a known number of times in a second."""

    def most(self, source):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, "-t", "3", "-pix_fmt", "yuv444p", "-c:v", "libx264", "-crf", "10", str(f)], check=True)
            return {kind: (most, bool(spans)) for kind, most, spans in flash.screen(f)}

    def test_rate(self):
        for n, bad in ((2, False), (3, False), (6, True)):
            self.assertEqual(self.most(blink(n))["light"], (n, bad))

    def test_small_area_is_no_problem(self):
        self.assertEqual(self.most(blink(6, area="x=0:y=0:w=200:h=110:"))["light"], (0, False))

    def test_weak_change_is_no_flash(self):
        self.assertEqual(self.most(blink(6, "0x868686", ground="color=c=0x808080:s=640x360:r=24"))["light"], (0, False))

    def test_red(self):
        self.assertEqual(self.most(blink(6, "0xc00000", ground="color=c=0x3a3a3a:s=640x360:r=24"))["red"], (6, True))


class Light(unittest.TestCase):
    def setUp(self):
        self.grey = Image.new("RGB", (1920, 1080), (120, 120, 120))

    def test_para_shades_one_side_only(self):
        a = np.asarray(cutfx.para(self.grey, (20, 20, 80), 0.5, angle=90)).astype(int)
        self.assertLess(a[1070, 960, 0], 80)
        self.assertEqual(a[10, 960].tolist(), [120, 120, 120])

    def test_diffusion_blooms_and_never_darkens(self):
        im = self.grey.copy()
        im.paste((255, 255, 255), (900, 480, 1020, 600))
        a, b = np.asarray(im).astype(int), np.asarray(cutfx.diffusion(im, 0.4)).astype(int)
        self.assertGreaterEqual((b - a).min(), 0)
        self.assertGreater(b[540, 890, 0], b[540, 100, 0])

    def test_grain_repeats_and_keeps_the_brightness(self):
        a, b, c = (np.asarray(cutfx.grain(self.grey, f)).astype(float) for f in (0, 1, 2))
        self.assertTrue((a == b).all())
        self.assertFalse((b == c).all())
        self.assertAlmostEqual(a.mean(), 120, delta=0.1)


class Hold(unittest.TestCase):
    """held() is taken out of cut.py, because cut.py itself wants a project."""

    def held(self, hold, parts=None):
        tree = ast.parse((STUDIO / "cut.py").read_text(encoding="utf-8"))
        code = ast.Module([n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "held"], [])
        env = dict(HOLD={"s": hold}, PARTS={"s": parts or []}, length=lambda sid: 12)
        exec(compile(code, "cut.py", "exec"), env)
        return [env["held"]("s", f) for f in range(12)]

    def test_twos_and_threes(self):
        self.assertEqual(self.held(2), [0, 0, 2, 2, 4, 4, 6, 6, 8, 8, 10, 10])
        self.assertEqual(self.held(3), [0, 0, 0, 3, 3, 3, 6, 6, 6, 9, 9, 9])

    def test_freeze_then_ones(self):
        self.assertEqual(self.held([(0, 4, 4)]), [0, 0, 0, 0, 4, 5, 6, 7, 8, 9, 10, 11])

    def test_cut_inside_a_shot_starts_a_new_drawing(self):
        self.assertEqual(self.held(3, [("a", 0), ("b", 5)]), [0, 0, 0, 3, 3, 5, 5, 5, 8, 8, 8, 11])


if __name__ == "__main__":
    unittest.main()
