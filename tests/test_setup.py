"""Checks of setup.py that need no studio, no network and no packages: where each agent gets the skill, what happens to an older copy, and what a computer without an NVIDIA card is spared.

    python3 tests/test_setup.py
"""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.dont_write_bytecode = True

import setup

SKILL = KIT / "skills/anime-studio"


class Agents(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name).resolve() / "home"
        self.root = Path(t.name).resolve() / "studio"
        (self.home / "empty").mkdir(parents=True)
        self.root.mkdir()
        (self.root / "studio.env").write_text("STUDIO_GPU=cpu\n")

    def go(self, *args, code=0, **env):
        keep = {k: v for k, v in os.environ.items() if k in ("SYSTEMROOT", "SYSTEMDRIVE", "TEMP", "TMP", "TMPDIR", "COMSPEC", "PATHEXT")}
        keep.update(HOME=str(self.home), USERPROFILE=str(self.home), LOCALAPPDATA=str(self.home / "local"), PATH=str(self.home / "empty"), PYTHONIOENCODING="cp1252", **env)
        r = subprocess.run([sys.executable, "-B", str(KIT / "setup.py"), "skill", *args], capture_output=True, env=keep, cwd=str(self.home))
        said = (r.stdout + r.stderr).decode("utf-8")
        self.assertEqual(r.returncode, code, said)
        return said

    def copies(self):
        return sorted(p.parent.relative_to(self.home).as_posix() for p in self.home.rglob("SKILL.md"))

    def test_every_agent_has_its_place(self):
        (self.home / ".hermes").mkdir()
        (self.home / "local/hermes").mkdir(parents=True)
        self.go("--root", str(self.root), "--agent", "claude", "--agent", "codex", "--agent", "hermes", "--agent", "./project/.claude/skills")
        hermes = "local/hermes" if os.name == "nt" else ".hermes"
        self.assertEqual(self.copies(), sorted([".claude/skills/anime-studio", ".agents/skills/anime-studio", f"{hermes}/skills/creative/anime-studio", "project/.claude/skills/anime-studio"]))
        for d in self.copies():
            self.assertTrue(setup.same_tree(SKILL, self.home / d), d)
            self.assertIn(self.root.as_posix(), (self.home / d / "references/this-machine.md").read_text(encoding="utf-8"))

    def test_only_agents_that_are_here(self):
        self.assertIn("no agent found", self.go())
        (self.home / ".codex").mkdir()
        self.go()
        self.assertEqual(self.copies(), [".agents/skills/anime-studio"])

    def test_inside_hermes_only_this_profile(self):
        (self.home / ".claude").mkdir()
        (self.home / "profile").mkdir()
        self.go(HERMES_HOME=str(self.home / "profile"))
        self.assertEqual(self.copies(), ["profile/skills/creative/anime-studio"])
        self.go("--hermes-home", str(self.home / "nowhere"), code=1)

    def test_old_copy_is_kept_aside_and_notes_stay(self):
        old = self.home / ".codex/skills/anime-studio"                           # where the installer inside Codex puts skills
        (old / "references").mkdir(parents=True)
        (old / "SKILL.md").write_text("mine")
        (old / "references/this-machine.md").write_text("ROOT is on drive X")
        self.go("--root", str(self.root), "--agent", "codex")
        self.assertEqual(self.copies(), [".codex/skills/anime-studio"])          # not a second one beside it
        self.assertTrue(setup.same_tree(SKILL, old))
        self.assertEqual((old / "references/this-machine.md").read_text(), "ROOT is on drive X")
        self.assertEqual([p.read_text() for p in self.root.rglob("SKILL.md")], ["mine"])
        self.assertIn("ready", self.go("--root", str(self.root), "--agent", "codex"))
        self.assertEqual(len(list(self.root.rglob("SKILL.md"))), 1)              # the same version again moves nothing

    def test_shared_copy_stays_shared(self):
        real, link = self.home / ".agents/skills/anime-studio", self.home / ".claude/skills/anime-studio"
        real.mkdir(parents=True)
        (real / "SKILL.md").write_text("old")
        link.parent.mkdir(parents=True)
        self.link(real, link)
        self.go("--root", str(self.root), "--agent", "claude", "--agent", "codex")
        self.assertTrue(os.path.samefile(link, real))
        self.assertTrue(setup.same_tree(SKILL, real))

    def link(self, real, link):
        if os.name == "nt":                                                      # a junction, for which nobody needs a special right
            import _winapi
            _winapi.CreateJunction(str(real), str(link))
        else:
            link.symlink_to(real, target_is_directory=True)

    def test_link_in_the_older_place(self):
        real, link = self.home / "shared/anime-studio", self.home / ".codex/skills/anime-studio"
        real.mkdir(parents=True)
        (real / "SKILL.md").write_text("old")
        link.parent.mkdir(parents=True)
        self.link(real, link)
        self.go("--root", str(self.root), "--agent", "codex")
        self.assertTrue(setup.same_tree(SKILL, real))
        self.assertFalse((self.home / ".agents").exists())

    def test_two_old_copies_become_one(self):
        for d in (".agents", ".codex"):
            (self.home / d / "skills/anime-studio").mkdir(parents=True)
            (self.home / d / "skills/anime-studio/SKILL.md").write_text(d)
        self.go("--root", str(self.root), "--agent", "codex")
        self.assertEqual(self.copies(), [".agents/skills/anime-studio"])
        self.assertEqual(sorted(p.read_text() for p in self.root.rglob("SKILL.md")), [".agents", ".codex"])

    def test_another_program_called_hermes(self):
        (self.home / ".claude").mkdir()
        for n in ("hermes", "hermes.bat"):
            (self.home / "empty" / n).write_text("")
            (self.home / "empty" / n).chmod(0o755)
        self.go()
        self.assertEqual(self.copies(), [".claude/skills/anime-studio"])
        self.assertIn("no Hermes home", self.go("--agent", "hermes", code=1))

    @unittest.skipIf(os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0, "needs a folder without write permission")
    def test_read_only_folder_loses_nothing(self):
        old = self.home / ".claude/skills/anime-studio"
        old.mkdir(parents=True)
        (old / "SKILL.md").write_text("mine")
        old.parent.chmod(0o555)
        self.addCleanup(old.parent.chmod, 0o755)
        said = self.go("--root", str(self.root), "--agent", "claude", "--agent", "codex", code=1)
        self.assertIn("could not be written for claude", said)
        self.assertNotIn("Traceback", said)
        self.assertEqual((old / "SKILL.md").read_text(), "mine")
        self.assertTrue(setup.same_tree(SKILL, self.home / ".agents/skills/anime-studio"))

    def test_unknown_agent(self):
        self.assertIn("hermes, claude, codex or a folder", self.go("--agent", "cloud", code=1))


class Skill(unittest.TestCase):
    def test_head_follows_the_open_standard(self):
        """https://agentskills.io/specification. Uploading to claude.ai fails with any other field."""
        head = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
        fields = dict(re.findall(r"^([a-z-]+):[ ]*(.*)$", head, re.M))
        self.assertLessEqual(set(fields), {"name", "description", "license", "compatibility", "metadata", "allowed-tools"})
        self.assertEqual(fields["name"], SKILL.name)
        self.assertTrue(0 < len(fields["description"]) <= 60)                    # the index of Hermes cuts after 60
        self.assertLessEqual(len(fields["compatibility"]), 500)
        self.assertRegex(head, r"\n  version: \"\d+\.\d+\.\d+\"\n")


class NoCard(unittest.TestCase):
    def models(self, cards, **o):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(setup, "gpus", lambda: cards), mock.patch.object(setup, "fetch", lambda url, dst, *_: got.append(Path(dst).relative_to(t).as_posix())), \
                mock.patch.object(setup.shutil, "disk_usage", lambda _: types.SimpleNamespace(free=10 ** 12)), contextlib.redirect_stdout(io.StringIO()):
            got = []
            setup.models(types.SimpleNamespace(**{**dict(root=Path(t), sets=None, link=[]), **o}))
        sets = {"models/" + m["file"]: m["set"] for m in json.loads((KIT / "models.json").read_text(encoding="utf-8"))}
        return {sets[g] for g in got}

    def test_no_card_no_100_gigabytes(self):
        self.assertEqual(self.models([]), {"camera", "finish"})
        self.assertEqual(self.models([], sets="pictures"), {"pictures"})
        self.assertEqual(self.models([["GPU-1", "RTX", 32, "580"]]), {"pictures", "motion", "music", "camera", "finish"})


class Settings(unittest.TestCase):
    def base(self, root, cards, **o):
        with mock.patch.object(setup, "gpus", lambda: cards), contextlib.redirect_stdout(io.StringIO()):
            setup.base(types.SimpleNamespace(**{**dict(root=root, gpu=None, gpu2=None), **o}))
        return setup.read_env(root)

    def test_update_keeps_what_the_user_set(self):
        big, small, new = ["GPU-big", "A", 32, "580"], ["GPU-small", "B", 10, "580"], ["GPU-new", "C", 48, "580"]
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            e = self.base(r, [big, small])
            self.assertEqual((e["STUDIO_GPU"], e["STUDIO_GPU2"], e["STUDIO_MODELS"]), ("GPU-big", "GPU-small", "$ROOT/models"))
            setup.write_env(r, STUDIO_GPU="GPU-small", STUDIO_GPU2="cpu", STUDIO_MODELS="$ROOT/models" + os.pathsep + "X", STUDIO_RESERVE_VRAM="4")
            e = self.base(r, [big, small])
            self.assertEqual((e["STUDIO_GPU"], e["STUDIO_GPU2"], e["STUDIO_RESERVE_VRAM"]), ("GPU-small", "cpu", "4"))
            self.assertTrue(e["STUDIO_MODELS"].endswith("X"))
            self.assertEqual(self.base(r, [new])["STUDIO_GPU"], "GPU-new")        # the old card is gone
            e = self.base(r, [big, small], gpu="GPU-big")
            self.assertEqual((e["STUDIO_GPU"], e["STUDIO_GPU2"]), ("GPU-big", "GPU-small"))


class Cards(unittest.TestCase):
    def test_interpolation_leaves_the_apple_chip(self):
        """studio.py needs the settings of a studio when it is loaded, so only the function is taken out of it."""
        text = (KIT / "studio/studio.py").read_text(encoding="utf-8")
        space = {}
        exec(text[text.index("def split("):text.index("def main():")], space)
        jobs = [dict(kind=k, label=str(n)) for n, k in enumerate(("still", "smooth", "depth"))]
        said = lambda gpu, js: [(g, "".join(j["label"] for j in part)) for g, part in space["split"](js, gpu)]
        self.assertEqual(said("GPU-1", jobs), [("GPU-1", "012")])
        self.assertEqual(said("mps", jobs), [("mps", "02"), ("cpu", "1")])
        self.assertEqual(said("mps", jobs[1:2]), [("cpu", "1")])                 # no empty server


if __name__ == "__main__":
    unittest.main()
