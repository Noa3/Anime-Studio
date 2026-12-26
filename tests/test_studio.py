"""Checks with known answers for the flash screening, the light effects, the held drawings and the layers and lips of rigged figures. Needs ffmpeg, NumPy, SciPy and Pillow, no graphics card and no installed studio.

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
import rig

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


class Lips(unittest.TestCase):
    SR = 8000

    def voice(self, *loud):
        """One eighth of a second of tone per number, at 24 fps that is one mouth."""
        t = np.arange(self.SR // 8) / self.SR
        return np.concatenate([k * np.sin(2 * np.pi * 200 * t) for k in loud])

    def test_loudness_and_start(self):
        m = rig.mouths(self.voice(1, 0.4, 0, 1), self.SR, 24, 18, start=0.125)
        self.assertEqual(m[::3], [0, 1, 0.5, 0, 1, 0])
        self.assertEqual(m[3:6], [1, 1, 1])

    def test_no_open_mouth_three_times(self):
        m = rig.mouths(self.voice(*[1] * 7), self.SR, 24, 21)[::3]
        self.assertFalse(any(a == b == c for a, b, c in zip(m, m[1:], m[2:])), m)

    def test_silence_stays_shut(self):
        self.assertEqual(set(rig.mouths(np.zeros(self.SR), self.SR, 24, 24)), {0.0})


class Layers(unittest.TestCase):
    """A figure of plain boxes on grey: hair over a face with two eyes and a mouth, a red coat that no layer holds."""

    def setUp(self):
        self.pic = self.box((210, 210, 210), 0, 0, 200, 200)
        self.parts = []
        for name, col, *at in (("back hair", (240, 240, 250), 60, 20, 140, 110), ("face", (250, 210, 180), 70, 40, 130, 110), ("mouth", (120, 40, 40), 92, 92, 108, 95),
                               ("eyewhite", (255, 255, 255), 110, 60, 122, 70), ("eyewhite", (254, 254, 254), 78, 60, 90, 70), ("front hair", (235, 235, 245), 60, 20, 140, 50)):
            self.parts.append((name, self.box(col, *at)))
        coat = self.box((180, 20, 30), 50, 110, 150, 200)
        for a in [coat] + [a for _, a in self.parts]:
            self.pic = np.where(a[..., 3:] > 0, a, self.pic)

    @staticmethod
    def box(col, x0, y0, x1, y1):
        a = np.zeros((200, 200, 4), np.float32)
        a[y0:y1, x0:x1] = (*col, 255)
        return a

    def test_left_is_the_side_of_the_figure(self):
        out = rig.roles(self.pic, self.parts)
        self.assertEqual(np.where(out["eye_L"][..., 3] > 0)[1].min(), 110)
        self.assertEqual(np.where(out["eye_R"][..., 3] > 0)[1].min(), 78)

    def test_both_eyes_in_one_layer(self):
        both = np.maximum(self.parts[3][1], self.parts[4][1])
        out = rig.roles(self.pic, [*self.parts[:3], ("eyewhite", both), self.parts[5]])
        self.assertEqual(np.where(out["eye_L"][..., 3] > 0)[1].min(), 110)
        self.assertEqual(np.where(out["eye_R"][..., 3] > 0)[1].max(), 89)
        with self.assertRaisesRegex(SystemExit, "both eyes free"):
            rig.roles(self.pic, [*self.parts[:3], self.parts[3], self.parts[5]])

    def test_clothes_come_from_the_picture(self):
        body = rig.roles(self.pic, self.parts)["body"]
        self.assertEqual(body[160, 100].tolist(), [180, 20, 30, 255])
        self.assertEqual(body[160, 20, 3], 0)

    def test_specks_do_not_blow_up_a_layer(self):
        mouth = self.parts[2][1].copy()
        mouth[..., 3] = np.maximum(mouth[..., 3], 9)
        mouth[199, 199, 3] = 255
        ys, xs = np.where(rig.clean(mouth)[..., 3] > 0)
        self.assertEqual((xs.min(), xs.max(), ys.min(), ys.max()), (92, 107, 92, 94))

    def test_hair_in_a_wrong_colour_comes_from_the_picture(self):
        """Dark hair, the layer behind the head painted grey, one lock beside the face in no layer, a piece of background shining through."""
        dark, grey = (30, 34, 60), (150, 150, 148)
        parts = [("back hair", self.box(grey, 40, 20, 160, 150)), *self.parts[1:5], ("front hair", self.box(dark, 60, 20, 140, 50))]
        pic = self.box((210, 210, 210), 0, 0, 200, 200)
        for a in (self.box((180, 20, 30), 40, 110, 160, 200), self.box(dark, 40, 20, 160, 110), self.box(dark, 140, 50, 158, 170), self.box((212, 212, 212), 46, 70, 56, 100), *[a for _, a in parts[1:]]):
            pic = np.where(a[..., 3:] > 0, a, pic)
        out = rig.roles(pic, parts)
        self.assertEqual(out["hair_front"][140, 150, :3].tolist(), list(dark))    # the lock over the coat, in one piece with the fringe
        self.assertLess(out["hair_back"][60, 100, :3].max(), 60)                 # behind the head dark instead of grey
        self.assertEqual(out["body"][130, 100].tolist(), [180, 20, 30, 255])      # the coat does not belong to the hair
        self.assertLess(out["body"][85, 51, 3], 10)                              # the background between the locks is gone

    def test_grey_cloth_is_no_background(self):
        pic = np.where(self.box((205, 205, 205), 85, 120, 115, 180)[..., 3:] > 0, self.box((205, 205, 205), 85, 120, 115, 180), self.pic)
        self.assertEqual(rig.roles(pic, self.parts)["body"][150, 100].tolist(), [205, 205, 205, 255])

    def test_open_mouth_moves_to_the_closed_one(self):
        talk = self.pic.copy()
        talk[92:95, 92:108] = (250, 210, 180, 255)
        talk[94:102, 94:110] = (120, 30, 30, 255)                                 # drawn two pixels too far right and down
        ys, xs = np.where(rig.open_mouth(talk, self.parts[2][1])[..., 3] > 200)
        self.assertEqual(ys.min(), 91)                                           # one pixel of soft edge above the line at 92
        self.assertAlmostEqual((xs.min() + xs.max()) / 2, 99.5, delta=1)

    def test_open_mouth_is_not_the_collar(self):
        talk = self.pic.copy()
        talk[92:95, 92:108] = (250, 210, 180, 255)
        talk[92:100, 92:108] = (120, 30, 30, 255)
        talk[101:, 60:140] = (20, 90, 40, 255)                                    # larger than the mouth and close below it
        out = rig.open_mouth(talk, self.parts[2][1])
        self.assertEqual(out[96, 100, :3].tolist(), [120, 30, 30])
        self.assertEqual(out[104, 100, 3], 0)

    def test_missing_part_is_named(self):
        with self.assertRaisesRegex(SystemExit, "mouth"):
            rig.roles(self.pic, [p for p in self.parts if p[0] != "mouth"])


if __name__ == "__main__":
    unittest.main()
