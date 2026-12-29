"""Checks with known answers for the flash screening, the light effects, the held drawings, the camera through a still and the layers and lips of rigged figures. Needs ffmpeg, NumPy, SciPy and Pillow, no graphics card and no installed studio.

    ROOT/venv/tools/bin/python tests/test_studio.py          (Windows: ROOT\\venv\\tools\\Scripts\\python)
"""
import ast
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image
from scipy import ndimage as nd

STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))
sys.dont_write_bytecode = True

import camera
import cutfx
import flash
import rig
import run
import settle
import studio_env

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


class Camera(unittest.TestCase):
    """A red square close to the camera in front of a far wall with grey stripes. So every pixel of every frame is known."""

    def setUp(self):
        self.wall = np.full((270, 480, 3), 90, np.uint8)
        self.wall[:, ::60] = 200                                                 # stripes at 0, 60, 120 ...
        self.wall[:, 1::60] = 200
        self.pic, self.depth = self.wall.copy(), np.zeros((270, 480), np.float32)
        self.pic[90:180, 200:290] = (200, 20, 30)
        self.wall[90:180, 200:290] = (20, 200, 60)                               # only the picture without the square shows this door
        self.depth[90:180, 200:290] = 1

    def frame(self, u, plate=True, **o):
        o = dict(move=(0, 0), dolly=0.0, focus=0.0) | o
        s = camera.sheets(self.pic, self.depth, *o.values(), *((self.wall, np.zeros_like(self.depth)) if plate else ()))
        return camera.view(s, *o.values(), u)

    def red(self, im):
        y, x = np.nonzero((im[..., 0] > 150) & (im[..., 1] < 60))
        return x.min(), x.max(), y.min(), y.max()

    def stripes(self, im):
        return np.flatnonzero(im[20, :, 0] > 150)

    def test_near_passes_far(self):
        a, b = self.frame(0, move=(40, 0))[0], self.frame(1, move=(40, 0))[0]
        k = camera.reserve((40, 0), 0, 0, (480, 270))                            # the picture is shown a little larger, so that no frame looks past the border
        self.assertAlmostEqual(self.red(b)[0] - self.red(a)[0], 40 / k, delta=1.5)
        self.assertLessEqual(np.abs(self.stripes(a) - self.stripes(b)).max(), 0)

    def test_focus_near_moves_the_far(self):
        a, b = self.frame(0, move=(40, 0), focus=1.0)[0], self.frame(1, move=(40, 0), focus=1.0)[0]
        self.assertAlmostEqual(self.red(a)[0], self.red(b)[0], delta=1)
        k = camera.reserve((40, 0), 0, 1.0, (480, 270))
        gone = self.stripes(b) - self.stripes(a)[4]                              # one stripe in the middle, looked for in the last frame
        self.assertLess(np.abs(gone + 40 / k).min(), 1.5)

    def test_even_ground_says_nothing_about_the_gain(self):
        n = np.random.default_rng(1).normal(0, 0.4, 97 * 4000)                   # a plain sky: only noise, here with a false gain of 1.5
        g, o = camera.fit(90 + n, 100 + 1.5 * n)
        self.assertEqual(g, 1.0)
        self.assertAlmostEqual(o, 10, delta=0.2)
        x = np.random.default_rng(2).uniform(20, 220, 97 * 4000)                 # a real picture: gain and offset are found
        g, o = camera.fit(x, 1.2 * x - 7)
        self.assertAlmostEqual(g, 1.2, delta=0.01)
        self.assertAlmostEqual(o, -7, delta=0.5)

    def test_going_in_is_no_zoom(self):
        a, b = self.frame(0, dolly=0.2)[0], self.frame(1, dolly=0.2)[0]
        w = [x[1] - x[0] + 1 for x in (self.red(a), self.red(b))]
        self.assertAlmostEqual(w[1] / w[0], 1 / (1 - 0.2), delta=0.03)
        self.assertEqual(self.stripes(a).tolist(), self.stripes(b).tolist())

    def test_the_wall_behind_comes_from_the_plate(self):
        im, side = self.frame(1, move=(40, 0))
        ref = camera.view(camera.sheets(self.wall, np.zeros_like(self.depth), (40, 0), 0.0, 0.0), (40, 0), 0.0, 0.0, 1)[0]
        side = nd.binary_erosion(side, iterations=2)
        self.assertGreater(side.sum(), 1000)
        self.assertLess(np.abs(im.astype(int) - ref)[side].max(), 30)
        self.assertGreater((im[..., 1][side] > 150).sum(), 1000)                 # one looks at the door

    def test_without_a_plate_nothing_of_the_square_stays(self):
        im, side = self.frame(1, plate=False, move=(40, 0))
        x0 = self.red(im)[0]
        self.assertGreater(side.sum(), 1000)
        self.assertLess(im[90:180, 150:x0 - 3, 0].astype(int).max() - im[90:180, 150:x0 - 3, 1].max(), 30)                          # no red to the left of it

    def test_thin_strand_goes_along(self):
        for a in (self.pic, self.wall):
            a[60:210, 290:] = 90                                                 # an even ground beside it. In front of a busy one only the plate helps
        self.pic[130:132, 290:296] = (200, 20, 30)                               # a hair that the depth map does not know, 24 pixels long at 1920
        for plate in (True, False):
            a, b = (self.frame(u, plate=plate, move=(40, 0))[0] for u in (0, 1))
            self.assertAlmostEqual(self.red(b)[1] - self.red(a)[1], 40 / camera.reserve((40, 0), 0, 0, (480, 270)), delta=1.5)
            self.assertAlmostEqual(self.red(a)[1] - self.red(a)[0], 96 / camera.reserve((40, 0), 0, 0, (480, 270)), delta=3)       # and leaves nothing behind

    def test_no_look_past_the_border(self):
        for o in (dict(move=(60, 30)), dict(move=(60, 0), focus=1.0), dict(dolly=-0.2), dict(move=(-50, 20), dolly=0.2, focus=0.5)):
            o = dict(move=(0, 0), dolly=0.0, focus=0.0) | o
            for u in (0, 0.5, 1):
                rx, ry = camera.rays(*o.values(), u, (480, 270))
                for q in (0, 1):
                    self.assertGreaterEqual(min((rx[0] + rx[1] * q).min(), (ry[0] + ry[1] * q).min()), 0)
                    self.assertLessEqual((rx[0] + rx[1] * q).max(), 479)
                    self.assertLessEqual((ry[0] + ry[1] * q).max(), 269)


class CameraCommand(unittest.TestCase):
    """The command from shots.py to the finished frames. Only the enlarging and the depth model are replaced, by a plain resize and an empty depth."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)
        self.p, self.w, self.models = (self.dir / n for n in ("project", "work", "models"))
        for d in (self.p, self.w / "key", self.models / "upscale_models", self.models / "geometry_estimation"):
            d.mkdir(parents=True)
        (self.models / "upscale_models/RealESRGAN_x4plus_anime_6B.pth").touch()
        (self.models / "geometry_estimation/depth_anything_3_mono_large.safetensors").touch()
        self.shots, self.effects, self.work = types.ModuleType("shots"), types.ModuleType("effects"), []
        env = dict(STUDIO_GPU="cpu", STUDIO_PYTHON=sys.executable)
        for m in (mock.patch.multiple(studio_env, P=self.p, W=self.w, ROOT=self.dir, ENV=env, MODELS=[str(self.models)], TL={"shots": [dict(id="s01", frames=3), dict(id="s02", frames=3)]}),
                  mock.patch.dict(sys.modules, shots=self.shots, effects=self.effects), mock.patch.object(run, "run", self.depth), mock.patch.object(run, "scope", lambda: []),
                  mock.patch.object(camera.subprocess, "run", self.enlarge)):
            m.start()
            self.addCleanup(m.stop)
        for n in ("s01", "s02"):
            self.colour(self.w / f"key/{n}.png", (0, 200, 0))

    def colour(self, p, c, size=(1664, 928)):
        Image.new("RGB", size, c).save(p)

    def enlarge(self, cmd, **_):
        src, out = next((cmd[i + 1], cmd[i + 2]) for i, x in enumerate(cmd) if str(x).endswith("upscale.py"))
        self.work.append(Path(out).stem)
        Image.open(src).resize((960, 540)).save(out)

    def depth(self, jobs, gpu=None):
        for j in json.loads(Path(jobs).read_text()):
            self.work.append(j["label"])
            Image.new("L", (960, 540)).save(j["out"])

    def go(self, *args, **table):
        """-> what it printed, or the message it ended with"""
        self.shots.CAMERA, said = table, io.StringIO()
        self.work.clear()
        with mock.patch.object(sys, "argv", ["camera", *args]), contextlib.redirect_stdout(said):
            try:
                camera.main()
            except SystemExit as e:
                return str(e.code)
        return said.getvalue()

    def shown(self, sid="s01"):
        f = sorted((self.w / "up" / sid).glob("*.png"))
        self.assertEqual(len(f), 3)
        return Image.open(f[1]).getpixel((960, 540))

    def test_another_picture_is_used_even_if_it_is_older(self):
        self.go("s01", s01=dict(move=(40, 0)))
        self.assertEqual(self.shown(), (0, 200, 0))
        self.colour(self.p / "old.png", (200, 0, 0))
        os.utime(self.p / "old.png", (1e9, 1e9))
        self.go("s01", s01=dict(move=(40, 0), picture="old.png"))
        self.assertEqual(self.shown(), (200, 0, 0))
        self.assertEqual(self.work, ["s01", "s01_depth"])
        self.go("s01", s01=dict(move=(60, 0), picture="old.png"))
        self.assertEqual(self.work, [])                                          # nothing is made twice

    def test_wrong_options_are_named_and_keep_the_frames(self):
        self.go("s01", s01=dict(move=(40, 0)))
        for o, word in ((dict(move=90), "move"), (dict(move=(90,)), "move"), (dict(move=(90, 0, 0)), "move"), (dict(move="90,0"), "move"), (dict(move=(float("nan"), 0)), "move"), (dict(dolly="0.1"), "dolly"),
                        (dict(dolly=float("nan")), "dolly"), (dict(move=(9, 0), focus="x"), "focus"), (dict(move=(9, 0), ease=["in"]), "ease"), (dict(move=(9, 0), plate=""), "plate"),
                        (dict(move=(9, 0), picture=3), "picture"), (dict(move=(9, 0), zoom=1), "zoom"), ((90, 0), "dict"), (dict(), "nothing moves"), (dict(move=(9, 0), plate="key:none"), "missing"),
                        (dict(move=(9, 0), picture="."), "missing")):
            said = self.go("s01", s01=o)
            self.assertIn(word, said, o)
            self.assertEqual(self.work, [], o)
            self.shown()
        self.assertIn("CAMERA s01 3 frames", self.go("s01", s01=dict(move=(40, 0), plate=None, focus=None)))

    def test_a_render_that_fails_keeps_the_frames(self):
        self.go("s01", s01=dict(move=(40, 0)))
        with mock.patch.object(camera, "ProcessPoolExecutor", side_effect=OSError("no memory")), self.assertRaises(OSError):
            self.go("s01", s01=dict(move=(60, 0)))
        self.shown()

    def test_everything_is_checked_before_the_card_works(self):
        ok = dict(move=(40, 0))
        self.assertIn("s02", self.go("s01", "s02", s01=ok, s02=dict(move=(40, 0), ease="x")))
        self.assertEqual(self.work, [])
        self.colour(self.w / "key/s09.png", (0, 0, 0))
        self.assertIn("timeline.json", self.go("s01", "s09", s01=ok, s09=ok))
        self.assertEqual(self.work, [])

    def test_missing_model_names_the_command(self):
        for f, s in (("geometry_estimation/depth_anything_3_mono_large.safetensors", "camera"), ("upscale_models/RealESRGAN_x4plus_anime_6B.pth", "finish")):
            (self.models / f).unlink()
            said = self.go("s01", s01=dict(move=(40, 0)))
            self.assertIn("setup.py models --root", said)
            self.assertIn(s, said.split("--sets")[1])
            self.assertEqual(self.work, [])

    def test_other_proportions(self):
        self.colour(self.w / "key/s01.png", (0, 200, 0), (900, 1600))
        self.assertIn("only the middle 32% of its height", self.go("look", "s01", s01=dict(move=(40, 0))))
        self.colour(self.w / "key/bg.png", (0, 0, 200))
        self.assertIn("different proportions", self.go("s01", s01=dict(move=(40, 0), plate="key:bg")))

    def test_tables_for_the_video_model_are_named(self):
        self.effects.SKIP, self.effects.HOLD, self.effects.SPAN = {"s01": 4}, {"s01": 2, "s02": 2}, {}
        self.assertIn("take s01 out of SKIP and HOLD", self.go("s01", s01=dict(move=(40, 0))))
        self.effects.SKIP = self.effects.HOLD = {}
        self.assertNotIn("NOTE", self.go("s01", s01=dict(move=(40, 0))))


class Watch(unittest.TestCase):
    """The sheets that compare: a red first take, a blue second one, key pictures in green."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)
        self.w = self.dir / "work/film"
        (self.dir / "projects/film").mkdir(parents=True)
        (self.dir / "projects/film/timeline.json").write_text(json.dumps(dict(fps=24, bpm=160, shots=[dict(id="s01", beats=4), dict(id="s02", beats=4)])))
        (self.w / "key").mkdir(parents=True)
        Image.new("RGB", (160, 90), (0, 200, 0)).save(self.w / "key/s01.png")
        for tag, shot, n, c in (("v1", "s01", 30, (200, 0, 0)), ("v1", "s02", 5, (200, 0, 0)), ("v2", "s01", 9, (0, 0, 200))):
            d = self.w / "raw" / tag / shot
            d.mkdir(parents=True)
            for f in range(n):
                Image.new("RGB", (160, 90), c).save(d / f"f_{f:04d}.png")

    def go(self, *args):
        env = dict(os.environ, ANIME_STUDIO_HOME=str(self.dir), ANIME_PROJECT=str(self.dir / "projects/film"))
        r = subprocess.run([sys.executable, "-B", str(STUDIO / "watch.py"), *args], capture_output=True, text=True, env=env)
        return r.stdout + r.stderr

    def colour(self, sheet, x, y):
        return "RGB"[int(np.argmax(Image.open(self.w / "watch" / sheet).getpixel((x, y))))]

    def test_pairs(self):
        self.go("pairs", "v1")
        self.assertEqual([self.colour("pairs_v1_1.jpg", 345 * k + 170, 120) for k in range(4)], list("GRRR"))      # s02 has no key picture and only 5 frames

    def test_blind_solution_fits_the_sheet(self):
        for _ in range(8):
            said = self.go("blind", "v1", "v2")
            self.assertNotRegex(said, r"(?<![a-z0-9])v[12](?![a-z0-9])")          # nothing gives the answer away. Whole words: a temporary folder was once called tmpbbzlv1ak
            solution = json.loads((self.w / "watch/blind.json").read_text())
            self.assertEqual(list(solution), ["s01"])
            for x, y in (("A", 100), ("B", 275)):
                self.assertEqual(self.colour("blind_s01.jpg", 130, y), {"v1": "R", "v2": "B"}[solution["s01"][x]])

    def test_wrong_tag_names_the_right_ones(self):
        self.assertIn("Tags: v1 v2", self.go("pairs", "v9"))
        self.assertIn("not s02", self.go("blind", "v1", "v2", "s02"))
        self.assertIn("watch blind TAG1 TAG2", self.go("blind", "v1"))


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

    def test_clothes_behind_the_hair_come_from_the_bald_picture(self):
        lock, badge = self.box((235, 235, 245), 60, 100, 80, 190), self.box((20, 90, 200), 62, 140, 78, 160)
        parts = [*self.parts[:5], ("front hair", np.maximum(self.parts[5][1], lock))]
        pic = np.where(lock[..., 3:] > 0, lock, self.pic)
        bald = np.where(badge[..., 3:] > 0, badge, self.pic)
        self.assertEqual(rig.roles(pic, parts)["body"][150, 70, :3].tolist(), [180, 20, 30])              # guessed: the colour next to the lock
        body = rig.roles(pic, parts, bald=bald)["body"]
        self.assertEqual(body[150, 70].tolist(), [20, 90, 200, 255])                                     # known: a badge under the lock
        self.assertEqual(body[160, 100].tolist(), [180, 20, 30, 255])
        self.assertEqual(body[160, 20, 3], 0)

    def test_degrees_are_checked(self):
        self.assertEqual(rig.number("turn", "28", 45), 28)
        for bad in ("90", "-3", "much", "nan"):
            with self.subTest(bad=bad), self.assertRaisesRegex(SystemExit, "0 to 45"):
                rig.number("turn", bad, 45)


class RigOptions(unittest.TestCase):
    """Options of `rig build` that would otherwise be ignored without a word."""

    def test_wrong_options_are_named(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "layers").mkdir()
            for f in ("pic.png", "layers/face.png", "layers/eye_L.png", "layers/eye_R.png"):
                Image.new("RGBA", (64, 64)).save(root / f)
            for words, *options in (("does not know trun", "trun=28"), ("only together with turn", "nod=18"), ("0 to 45", "turn=90"), ("holds finished parts", "bald=missing.png")):
                with self.subTest(words), mock.patch.multiple(rig, create=True, P=root, W=root), mock.patch.object(sys, "argv", ["rig", "build", "girl", str(root / "pic.png"), str(root / "layers"), *options]):
                    with self.assertRaisesRegex(SystemExit, words):
                        rig.main()

    def test_the_angles_reach_the_rigger(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "layers").mkdir()
            for f in ("pic.png", "layers/face.png", "layers/eye_L.png", "layers/eye_R.png"):
                Image.new("RGBA", (64, 64), (9, 9, 9, 255)).save(root / f)
            for options, angles in ((["turn=28", "nod=18", "body=10"], (28, 18, 10)), ([], (0, 0, 0))):
                with self.subTest(options), mock.patch.multiple(rig, create=True, P=root, W=root, node=mock.DEFAULT, look=mock.DEFAULT) as fake, \
                        mock.patch.object(sys, "argv", ["rig", "build", "girl", str(root / "pic.png"), str(root / "layers"), *options]):
                    rig.main()
                    script, _, out, plan = fake["node"].call_args.args
                    self.assertEqual((script, out.name), ("rig_build.mjs", "girl.iki"))
                    self.assertEqual(json.loads(plan), {k: {"angle": v} for k, v in zip(("turn", "nod", "body"), angles)})


class EditJob(unittest.TestCase):
    """What ComfyUI is told for an edit in place, and what happens to its picture. Nothing is computed."""

    def setUp(self):
        with mock.patch.dict(studio_env.ENV, STUDIO_PYTHON="x", STUDIO_GPU="cpu", STUDIO_COMFY="x"):
            import studio
        self.studio = studio

    def graph(self, **more):
        g = self.studio.graph(dict(label="x", kind="edit", prompt="p", refs=["a.png", "b.png"], width=928, height=1664, fast=True, **more), lambda p: p)
        return g, lambda cls: [n["inputs"] for n in g.values() if n["class_type"] == cls]

    def test_the_first_reference_keeps_its_size(self):
        g, all_of = self.graph(inplace=True)
        self.assertFalse(any("vae" in n for n in all_of("TextEncodeQwenImageEditPlus")))        # that input is what shrinks the reference
        sources = [g[n["pixels"][0]] for n in all_of("VAEEncode")]
        self.assertEqual([s["class_type"] for s in sources], ["LoadImage", "ImageScaleToTotalPixels"])
        self.assertEqual(sources[0]["inputs"]["image"], "a.png")
        self.assertEqual(len(all_of("ReferenceLatent")), 4)                                     # two references, for the prompt and for its opposite
        self.assertEqual([(n["width"], n["height"]) for n in all_of("EmptySD3LatentImage")], [(928, 1664)])

    def test_an_ordinary_edit_is_as_before(self):
        _, all_of = self.graph()
        self.assertTrue(all("vae" in n for n in all_of("TextEncodeQwenImageEditPlus")))
        self.assertEqual(all_of("ReferenceLatent") + all_of("VAEEncode"), [])

    def test_the_result_is_settled_only_in_place(self):
        a = Image.new("RGB", (400, 400), (200, 200, 200))
        b = a.copy()
        b.paste((180, 180, 180), (100, 100, 105, 105))                                          # faint noise
        for inplace in (True, False):
            with self.subTest(inplace=inplace), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                a.save(root / "a.png")
                server = self.studio.Server(gpu="cpu")
                server.dir, server.proc = root, types.SimpleNamespace(poll=lambda: None)

                def call(path, data=None):
                    if path == "prompt":
                        (root / "output/mole_1").mkdir(parents=True)
                        b.save(root / "output/mole_1/f_00001_.png")
                        return {"prompt_id": "1"}
                    return {"1": {"status": {"status_str": "success"}}}
                (root / "input").mkdir()
                with mock.patch.object(server, "call", call), contextlib.redirect_stdout(io.StringIO()) as said:
                    server.run(dict(label="mole_1", kind="edit", prompt="p", refs=[str(root / "a.png")], out=str(root / "key/mole/1.png"), inplace=inplace))
                c = np.asarray(Image.open(root / "key/mole/1.png"))
                self.assertEqual(bool((c == np.asarray(a)).all()), inplace)
                self.assertEqual((root / "key/mole/1_raw.png").is_file(), inplace)
                self.assertEqual("KEEP" in said.getvalue(), inplace)


class InPlace(unittest.TestCase):
    """An edit that should change a red square only, but leaves faint noise and a few specks everywhere."""

    def test_only_the_change_stays(self):
        rng = np.random.default_rng(1)
        a = np.full((400, 400, 3), 200, np.uint8)
        a[50:120, 50:120] = (40, 80, 40)
        b = np.clip(a + rng.normal(0, 2, a.shape), 0, 255)
        b[200:260, 200:260] = (200, 30, 30)
        b[350:354, 40:44] -= 30                                                  # a speck as the model leaves them. A black one would stay, it could be a mole
        with tempfile.TemporaryDirectory() as d:
            p, q = Path(d) / "a.png", Path(d) / "b.png"
            Image.fromarray(a).save(p)
            Image.fromarray(np.uint8(b)).save(q)
            settle.settle(p, q)
            c = np.asarray(Image.open(q)).astype(int)
        far = np.ones((400, 400), bool)
        far[190:270, 190:270] = False
        self.assertTrue((c[far] == a[far]).all())
        self.assertLess(np.abs(c[205:255, 205:255] - (200, 30, 30)).max(), 2)

    def test_a_change_everywhere_stays_everywhere(self):
        a = np.full((100, 100, 3), 200, np.float32)
        self.assertGreater(settle.changed(a, a * (0.8, 0.9, 1))[0].min(), 0.999)

    def test_small_things_that_can_be_seen_stay(self):
        a = np.full((1664, 928, 3), 200, np.float32)
        for name, (h, w, level) in dict(mole=(8, 8, 60), light=(6, 6, 255), line=(2, 60, 60), hair=(1, 200, 40)).items():
            with self.subTest(name):
                b = a.copy()
                b[400:400 + h, 300:300 + w] = level
                mask, kept, back = settle.changed(a, b)
                self.assertEqual((kept, back), (1, 0))
                self.assertGreater(mask[400:400 + h, 300:300 + w].min(), 0.9)
        b = a.copy()
        b[400:412, 300:312] -= 14                                                # as faint as the noise of the model
        self.assertEqual(settle.changed(a, b)[1:], (0, 1))

    def test_the_picture_of_the_model_stays_beside_it(self):
        a = np.full((400, 400, 3), 200, np.uint8)
        b = a.copy()
        b[100:105, 100:105] -= 20
        with tempfile.TemporaryDirectory() as d:
            p, q = Path(d) / "a.png", Path(d) / "mole/1.png"
            q.parent.mkdir()
            Image.fromarray(a).save(p)
            Image.fromarray(b).save(q)
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                settle.settle(p, q)
            self.assertTrue((np.asarray(Image.open(q)) == a).all())
            self.assertTrue((np.asarray(Image.open(q.with_name("1_raw.png"))) == b).all())
        self.assertRegex(said.getvalue(), r"^KEEP mole/1\.png: 0 changed places stay, 1 faint ones put back.*pick mole=1_raw")


class KeyJobs(unittest.TestCase):
    """The job file that `key` writes for each kind of picture."""

    def jobs(self, key, size=(928, 1664), picture=None, **more):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "studio.env").write_text("STUDIO_PYTHON=x\n", encoding="utf-8")
            project = root / "projects/film"
            (project / "ref").mkdir(parents=True)
            (root / "work/film").mkdir(parents=True)
            (picture or Image.new("RGB", size)).save(project / "ref/girl.png", **more.get("save", {}))
            (project / "timeline.json").write_text(json.dumps(dict(title="t", fps=24, bpm=120, shots=[dict(id="s01", beats=4)], lines=[], hits={})), encoding="utf-8")
            (project / "shots.py").write_text(f"STY = 'STYLE'\nREF = {{'girl': 'ref/girl.png'}}\nKEY = {key!r}\nSIZE = {more.get('sizes', {})!r}\n", encoding="utf-8")
            env = dict(os.environ, ANIME_STUDIO_HOME=str(root), ANIME_PROJECT=str(project), PYTHONPATH=os.pathsep.join((str(STUDIO), str(project))))
            r = subprocess.run([sys.executable, "-X", "utf8", "-B", str(STUDIO / "jobs.py"), "key", "dry=1"], env=env, capture_output=True, text=True)
            f = root / "work/film/jobs_key.json"
            return r, {j["label"]: j for j in json.loads(f.read_text(encoding="utf-8"))} if f.is_file() else {}

    def test_keep_takes_the_size_of_the_picture_and_no_style(self):
        r, j = self.jobs({"bald": ("keep", ["girl"], "Remove the hair."), "new": ("edit", ["girl"], "She runs."), "tall": ("still", [], "A tower.")}, sizes={"tall": (928, 1664)})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((j["bald_1"]["kind"], j["bald_1"]["inplace"], j["bald_1"]["width"], j["bald_1"]["height"], j["bald_1"]["prompt"]), ("edit", True, 928, 1664, "Remove the hair."))
        self.assertEqual((j["new_1"]["width"], j["new_1"]["height"], j["new_1"]["prompt"], "inplace" in j["new_1"]), (1664, 928, "She runs. STYLE", False))
        self.assertEqual((j["tall_1"]["width"], j["tall_1"]["height"]), (928, 1664))

    def test_keep_names_a_size_that_does_not_work(self):
        for size in ((930, 1664), (1856, 1856)):
            with self.subTest(size=size):
                r, _ = self.jobs({"bald": ("keep", ["girl"], "Remove the hair.")}, size=size)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn(f"{size[0]}x{size[1]}", r.stdout + r.stderr)

    def test_keep_refuses_what_it_would_spoil(self):
        turned = Image.Exif()
        turned[0x0112] = 6
        keep = {"bald": ("keep", ["girl"], "Remove the hair.")}
        for words, key, more in (("transparent", keep, dict(picture=Image.new("RGBA", (928, 1664), (9, 9, 9, 0)))), ("marked as turned", keep, dict(save=dict(exif=turned))),
                                 ("needs one", {"bald": ("keep", [], "Remove the hair.")}, {}), ("16 or 32 bits", keep, dict(picture=Image.new("I;16", (928, 1664), 30000))),
                                 ("one entry per picture", keep, dict(sizes=(1664, 928))), ("divisible by 16", keep, dict(sizes={"bald": 928})), ("divisible by 16", keep, dict(sizes={"bald": (0, -16)})), ("divisible by 16", keep, dict(sizes={"bald": (930, 1001)})), ("name of a picture", keep, dict(sizes={"bold": (928, 928)}))):
            with self.subTest(words):
                r, j = self.jobs(key, **more)
                self.assertIn(words, r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertEqual((r.returncode, j), (1, {}))
        self.assertEqual(self.jobs(keep, picture=Image.new("RGBA", (928, 1664), (9, 9, 9, 255)))[0].returncode, 0)      # an alpha channel without holes is fine


if __name__ == "__main__":
    unittest.main()
