#!/usr/bin/env python3
"""Install the anime studio into ONE folder. Nothing outside of it is written, except the skill folder of your agent in the step skill.
Linux x86_64, Windows 10/11 x64 or macOS 14+ with an Apple chip, Python 3.9+. Windows without Python: setup.cmd takes the same words and brings its own.

  python3 setup.py check                                   what this machine has and what is missing; changes nothing
  python3 setup.py all  --root DIR [options]               every step below in order; can be repeated, finished work is skipped
  python3 setup.py STEP --root DIR [options]               base | fonts | programs | comfy | tools | hyperframes | rig | voicevox | models | skill | test

options
  --link DIR        folder with existing ComfyUI models (repeatable). Files with the right name, size and SHA-256 are linked instead of downloaded; DIR is only read
  --sets a,b        models: pictures (46 GB), motion (37 GB), music (20 GB), camera (1.3 GB), finish (small). Default: all of them, without an NVIDIA card camera,finish
  --agent NAME      who gets the skill: hermes, claude, codex or a folder that holds skills (repeatable). Default: every one of the three that is found here
  --hermes-home D   Hermes home or profile folder that gets the skill. Default: $HERMES_HOME. Repeat the step skill for each profile
  --gpu / --gpu2    UUIDs from "nvidia-smi -L". Default: the card with the most memory, and a second one from 8 GB for upscaling. Also: cpu, on a Mac mps

Only the skill, without the studio: python3 setup.py skill --agent claude
  --quick           test without the GPU part
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

KIT = Path(__file__).resolve().parent
WIN, MAC = os.name == "nt", sys.platform == "darwin"
OS = 1 if WIN else 2 if MAC else 0                                              # place in the lists below: Linux, Windows, macOS on Apple chips
COMFY = ("https://github.com/Comfy-Org/ComfyUI", "3c80da7f87ee359b2d06f107cb3c0797079dfbbb")                    # the exact state the films were made with, a bit after v0.36.0
HYPERFRAMES = "0.10.65"
IKI = {"@ikijs/mcp": "0.62.0", "@ikijs/editor": "0.57.0", "@ikijs/engine": "0.17.0", "@ikijs/format": "0.16.1"}               # young and changing: always update the four together
UV = (("https://github.com/astral-sh/uv/releases/download/0.13.5/uv-x86_64-unknown-linux-gnu.tar.gz", "f68d291c75783122dad58ab77def0e13f3233f358731db5d6d7e8715603b928f"),
      ("https://github.com/astral-sh/uv/releases/download/0.13.5/uv-x86_64-pc-windows-msvc.zip", "a38b8d1902b7cfbc76b423ba1bb456f623f42064cdc72628b6075b89afd1019a"),
      ("https://github.com/astral-sh/uv/releases/download/0.13.5/uv-aarch64-apple-darwin.tar.gz", "743f85035a1996ecb350659e01cd9faea9709829be09b1b4b03c73eaf3c9cd73"))[OS]
NODE = (("https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz", "e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17"),
        ("https://nodejs.org/dist/v24.24.0/node-v24.24.0-win-x64.zip", "97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc"),
        ("https://nodejs.org/dist/v24.24.0/node-v24.24.0-darwin-arm64.tar.gz", "a729e07b7a04780eaf657544ab0a6d6c25a64a06f835cbc4caf50d9fe4126e14"))[OS]
FFMPEG = (("https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n9.1-latest-linux64-gpl-9.1.tar.xz", None),                       # rolling build, no fixed hash
          ("https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n9.1-latest-win64-gpl-9.1.zip", None),
          ("https://github.com/jellyfin/jellyfin-ffmpeg/releases/download/v8.1.4-1/jellyfin-ffmpeg_8.1.4-1_portable_macarm64-gpl.tar.xz",
           "351dd6c83ddf1645faf00e837160ee8f63f64b34722baf593aa10c84c6471d7f"))[OS]
RUBBERBAND = ("https://breakfastquay.com/files/releases/rubberband-4.0.0-gpl-executable-macos.tar.bz2",                                          # only for the Mac, its ffmpeg has no filter for it
              "0dc91509a31a94c1144436cc20e6f1d165bdab39fe125f9be7d46139921b733f")
VOICEVOX = (("https://github.com/VOICEVOX/voicevox_engine/releases/download/0.26.2/voicevox_engine-linux-cpu-x64-0.26.2.7z.001",
             "483633de02700cd918731538543a22ce895877aeb09450a990ff38af6e4c26c0"),
            ("https://github.com/VOICEVOX/voicevox_engine/releases/download/0.26.2/voicevox_engine-windows-cpu-0.26.2.vvpp",      # a zip under another name
             "82b65585a733afc8bc8fe48af998f0145af88936835ff6ce73dc7254ca74a5d2"),
            ("https://github.com/VOICEVOX/voicevox_engine/releases/download/0.26.2/voicevox_engine-macos-arm64-0.26.2.7z.001",
             "60aa5610682960aa74e4f1abc17a1d014c67cd569f116a37e65e6ed0bf6eb1fd"))[OS]
FONTS = ("https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/", [                                 # SIL Open Font License 1.1
    ("delagothicone", "DelaGothicOne-Regular.ttf",
     "4ff87a0965f1b0505e5a2c58424bc6ad3cff27e56a82f21c2fc9d6b0e3857ee2"),
    ("reggaeone", "ReggaeOne-Regular.ttf",
     "aebe62598732d76036f30ec11bb0ec5f68938e373a06d1b4ceb6b9cf1abf3db2"),
    ("rampartone", "RampartOne-Regular.ttf",
     "a4c60ee835175fa147eb483fac0dd8ff9007c37884ef77af86b0a868fa554d49"),
    ("yujiboku", "YujiBoku-Regular.ttf",
     "94fda16384f3bdac24376a000c57e99abfa314961bd89ef27badfb7410322003"),
    ("pottaone", "PottaOne-Regular.ttf",
     "bde843868b56e429e1c863da2efa76df533162b226d990efcb96d533b0ca2a93"),
])
LOCAL = "this-machine.md"                                                        # notes of this machine inside the skill, never part of the repository
STEPS = ["base", "fonts", "programs", "comfy", "tools", "hyperframes", "rig", "voicevox", "models", "skill", "test"]


def say(*a):
    print(*a, flush=True)


def found(cmd, env):
    """Windows looks for a program in the PATH of the caller and ignores the one that is handed over, so it is looked up here."""
    cmd = [str(c) for c in cmd]
    return [shutil.which(cmd[0], path=env["PATH"]) or cmd[0], *cmd[1:]] if env else cmd


def sh(cmd, **kw):
    say("$", " ".join(str(c) for c in cmd))
    subprocess.run(found(cmd, kw.get("env")), check=True, **kw)


def out(cmd, env=None, limit=60):
    try:
        r = subprocess.run(found(cmd, env), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limit, env=env)
        return (r.stdout + r.stderr).strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def fetch(url, dst, want=None, size=None):
    """Download with resume into dst.part, check, then rename."""
    dst = Path(dst)
    if dst.exists() and (size is None or dst.stat().st_size == size):
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    part, tries, last = dst.with_name(dst.name + ".part"), 0, 0.0
    while True:
        have = part.stat().st_size if part.exists() else 0
        if size and have >= size:
            break
        try:
            q = urllib.request.Request(url, headers={"User-Agent": "anime-studio-kit", **({"Range": f"bytes={have}-"} if have else {})})
            with urllib.request.urlopen(q, timeout=60) as r:
                if have and r.status != 206:                                     # the server starts again from zero
                    have = 0
                total = have + int(r.headers.get("Content-Length") or 0)
                with part.open("ab" if have else "wb") as f:
                    while b := r.read(1 << 22):
                        f.write(b)
                        have += len(b)
                        if time.monotonic() - last > 30:
                            last = time.monotonic()
                            say(f"  {dst.name} {have / 1e9:.2f} of {total / 1e9:.2f} GB")
            if have >= total:
                break
        except urllib.error.HTTPError as e:
            if e.code == 416:
                break
            if e.code in (401, 403, 404):
                sys.exit(f"{url}: HTTP {e.code}")
            tries += 1
        except OSError as e:
            tries += 1
            say(f"  {dst.name}: {e}, attempt {tries}")
        if tries > 10:
            sys.exit(f"download failed: {url}")
        time.sleep(3)
    if want and (got := sha256(part)) != want:
        part.unlink()
        sys.exit(f"{dst.name}: SHA-256 is {got}, wanted {want}. File removed, start again")
    part.replace(dst)
    say(f"  {dst.name} complete" + (", SHA-256 right" if want else ""))
    return dst


def gpus():
    rows = [l.split(", ") for l in out(["nvidia-smi", "--query-gpu=uuid,name,memory.total,driver_version", "--format=csv,noheader,nounits"]).splitlines()]
    return sorted(([u, n, int(m) / 1024, d] for u, n, m, d in rows if m.isdigit()), key=lambda g: -g[2])


def path_env(root):
    return dict(os.environ, PATH=os.pathsep.join((str(root / "bin"), os.environ["PATH"])))


def venv_python(root, name):
    return root / "venv" / name / ("Scripts/python.exe" if WIN else "bin/python")


def own_home(folder):
    sys.path.insert(0, str(KIT / "studio"))
    from studio_env import own_home as f
    return f(folder)


def memory_gb():
    if not WIN:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
    import ctypes
    kb = ctypes.c_ulonglong()
    ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(kb))
    return kb.value / 2 ** 20


def ffmpeg_ok(env=None):
    f, e = out(["ffmpeg", "-hide_banner", "-filters"], env), out(["ffmpeg", "-hide_banner", "-encoders"], env)
    if shutil.which("rubberband", path=(env or os.environ)["PATH"]):             # the program is as good as the filter
        f += " rubberband "
    return [n for n, t in (("subtitles", f), ("ebur128", f), ("rubberband", f), ("libx264", e)) if not re.search(rf"\b{n}\b", t)]


def node_ok(env=None):
    v = [int(x) for x in re.findall(r"\d+", out(["node", "-v"], env))[:2]]
    return v >= [22, 19]


def system_browser():
    if WIN or MAC:                                                              # Chrome and Edge are window programs there: no output, and they join a running browser. HyperFrames brings its own
        return None
    return next((b for n in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable") if (b := shutil.which(n)) and "/snap/" not in os.path.realpath(b)), None)


def check(a):
    env = path_env(a.root) if a.root else None
    rows, g = [], gpus()

    def row(ok, what, note="", more=""):                                       # note only helps when something is wrong, more is always shown
        rows.append(ok)
        say(f"{'ok      ' if ok else 'MISSING ' if ok is None else 'WARNING '} {what:24s} {'  '.join(x for x in (more, '' if ok else note) if x)}")
    say(f"{platform.platform()}, Python {platform.python_version()}")
    fits = (platform.system(), platform.machine()) in (("Linux", "x86_64"), ("Windows", "AMD64"), ("Darwin", "arm64")) and not (MAC and int(platform.mac_ver()[0].split(".")[0]) < 14)
    row(fits or None, f"{platform.system()} {platform.machine()}", "only Linux and Windows on 64-bit Intel or AMD processors, and macOS 14 or newer on Apple chips")
    for k, (u, n, m, d) in enumerate(g):
        row(m >= 23 or k > 0, n, "less than the 32 GB this was made with, see references/setup.md", f"{m:.0f} GB, driver {d}, {u}")
    if MAC:
        row(False, "Apple chip", "graphics, voices, finished rigs, camera, sound and cut work. Pictures, motion and music are made for NVIDIA cards and not tested here")
    elif not g:
        row(None, "NVIDIA card", "pictures, motion and music cannot be made here. Graphics, voices, cut still work")
    elif int(g[0][3].split(".")[0]) < 570:
        row(False, "NVIDIA driver", "PyTorch here is built for CUDA 12.8, driver 570 or newer is recommended")
    if g:
        ram = memory_gb()
        row(ram >= 60, "memory", "made with 124 GB; two motion models of 15 GB each are loaded one after the other", f"{ram:.0f} GB")
    where = a.root or Path.home()
    while not Path(where).exists():
        where = Path(where).parent
    free = shutil.disk_usage(where).free / 1e9
    row(free > (160 if g else 30), "free disk space", f"needed: about {'105 GB for models, 12 GB' if g else '1.4 GB for models, 10 GB'} for programs, up to 15 GB per film", f"{free:.0f} GB at {where}")
    row(bool(shutil.which("git")), "git", "not needed, ComfyUI is then loaded as a zip")
    if WIN:
        row(all((Path(os.environ["SYSTEMROOT"]) / "System32" / n).exists() for n in ("vcruntime140_1.dll", "msvcp140.dll")) or None, "Visual C++ runtime",
            "PyTorch needs it. It is installed for the whole system, ask the user first: winget install Microsoft.VCRedist.2015+.x64")
        if a.root:
            row(len(str(a.root)) <= 40, "short studio path", "Windows stops at 260 characters, take something like D:\\AnimeStudio", str(a.root))
    for n, ok, note in (("uv", bool(shutil.which("uv", path=(env or os.environ)["PATH"])), "brings Python 3.12"), ("node >= 22.19", node_ok(env), ""), ("ffmpeg", not ffmpeg_ok(env), "missing parts: " + ", ".join(ffmpeg_ok(env)) if ffmpeg_ok(env) else ""),
                        ("browser", bool(system_browser()), "" if WIN or MAC else "Chromium or Chrome, not the snap package")):
        row(ok, n, f"{note}  -> setup puts one into the studio folder".strip())
    row(bool(shutil.which("rubberband")), "rubberband program", "optional, better time stretching than the ffmpeg filter")
    if not WIN and not MAC:
        row(bool(out(["systemd-run", "--user", "--scope", "--quiet", "true"]) == "" and shutil.which("systemd-run")), "systemd-run", "optional, keeps the models out of small memory limits")
    if None in rows:
        say("\nAt least one required part is missing.")


def read_env(root):
    return dict(l.split("=", 1) for l in (root / "studio.env").read_text(encoding="utf-8").splitlines() if "=" in l and not l.startswith("#"))


def write_env(root, **new):
    f = root / "studio.env"
    e = read_env(root) if f.exists() else {}
    e.update({k: v for k, v in new.items() if v is not None})
    f.write_text("# Settings of the anime studio, written by setup.py. $ROOT is the folder of this file.\n" + "".join(f"{k}={v}\n" for k, v in e.items()), encoding="utf-8")


def base(a):
    r = a.root
    for d in ("bin", "models", "projects", "run", "tools", "venv", "work"):
        (r / d).mkdir(parents=True, exist_ok=True)
    for src, dst in (("studio", "tools/studio"), ("template", "template")):
        shutil.rmtree(r / dst, ignore_errors=True)                               # programs and template are replaced completely, projects are never touched
        shutil.copytree(KIT / src, r / dst, ignore=shutil.ignore_patterns("__pycache__"))
    py = venv_python(r, "tools").relative_to(r)
    (r / "anime").write_bytes(f'#!/bin/sh\n# anime help\nhere=$(cd "$(dirname "$0")" && pwd)\nexec "$here/{py.as_posix()}" -X utf8 -B "$here/tools/studio/anime.py" "$@"\n'.encode())        # also for Git Bash
    if WIN:
        (r / "anime.cmd").write_bytes(f'@echo off\r\n"%~dp0{py}" -X utf8 -B "%~dp0tools\\studio\\anime.py" %*\r\n'.encode())
    (r / "anime").chmod(0o755)
    g = gpus()
    old = read_env(r) if (r / "studio.env").exists() else {}                     # settings of the user stay, as long as the card is still there
    kept = {k: old[k] for k in ("STUDIO_GPU", "STUDIO_GPU2") if old.get(k) in ["cpu", "mps"] + [x[0] for x in g]}
    first = a.gpu or kept.get("STUDIO_GPU") or (g[0][0] if g else "mps" if MAC else "cpu")
    second = a.gpu2 or ("" if a.gpu else kept.get("STUDIO_GPU2")) or next((u for u, _, m, _ in g if u != first and m >= 7.5), first)
    write_env(r, STUDIO_COMFY="$ROOT/comfy", STUDIO_PYTHON="$ROOT/" + venv_python(r, "comfy").relative_to(r).as_posix(), STUDIO_TOOLS_PYTHON="$ROOT/" + py.as_posix(),
              STUDIO_MODELS=old.get("STUDIO_MODELS") or "$ROOT/models", STUDIO_GPU=first, STUDIO_GPU2=second, STUDIO_RESERVE_VRAM=old.get("STUDIO_RESERVE_VRAM") or "1.5")
    say("studio folder", r, "| GPU", first, "| second", second)


def fonts(a):
    for folder, name, h in FONTS[1]:
        fetch(FONTS[0] + f"{folder}/{name}", a.root / "fonts" / name, h)
        fetch(FONTS[0] + f"{folder}/OFL.txt", a.root / "fonts" / f"OFL-{folder}.txt")
    say("fonts ready:", len(FONTS[1]))


def programs(a):
    """uv, node and ffmpeg go into ROOT/bin when the system has none that fits."""
    r, env = a.root, path_env(a.root)
    dl, exe = r / "tools/downloads", ".exe" if WIN else ""

    def unpack(spec, into):
        f = fetch(spec[0], dl / spec[0].split("/")[-1], spec[1])
        shutil.rmtree(into, ignore_errors=True)
        into.mkdir(parents=True)
        if f.suffix == ".zip":
            with zipfile.ZipFile(f) as t:
                t.extractall(into)
        else:
            with tarfile.open(f) as t:
                t.extractall(into, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
        inside = list(into.iterdir())
        return inside[0] if len(inside) == 1 else into                          # the uv zip for Windows has no folder of its own

    def link(src):
        dst = r / "bin" / src.name
        dst.unlink(missing_ok=True)
        if WIN:                                                                 # symbolic links need special rights there
            shutil.copy2(src, dst)
        else:
            dst.symlink_to(os.path.relpath(src, dst.parent))
    if not shutil.which("uv", path=env["PATH"]):
        link(unpack(UV, r / "tools/uv") / f"uv{exe}")
    if not node_ok(env):
        d = unpack(NODE, r / "tools/node")
        if WIN:
            link(d / "node.exe")                                                # npm is started through node, see the step hyperframes
        else:
            for n in ("node", "npm", "npx"):
                link(d / "bin" / n)
    if MAC and not shutil.which("rubberband", path=env["PATH"]):
        link(unpack(RUBBERBAND, r / "tools/rubberband") / "rubberband")
    if ffmpeg_ok(env):
        d = unpack(FFMPEG, r / "tools/ffmpeg")
        for n in ("ffmpeg", "ffprobe"):
            link(next(p for p in (d / "bin" / f"{n}{exe}", d / f"{n}{exe}") if p.exists()))                                                       # the Mac archive has no folder bin
    left = [n for n, bad in (("uv", not shutil.which("uv", path=env["PATH"])), ("node", not node_ok(env)), ("ffmpeg " + ",".join(ffmpeg_ok(env)), ffmpeg_ok(env))) if bad]
    if left:
        sys.exit(f"still missing: {left}")
    say("programs ready:", out(["uv", "--version"], env), "| node", out(["node", "-v"], env), "|", out(["ffmpeg", "-version"], env).split(" Copyright")[0])


def uv_env(r):
    return dict(path_env(r), UV_CACHE_DIR=str(r / "tools/uv-cache"), UV_PYTHON_INSTALL_DIR=str(r / "tools/python"), UV_PYTHON_PREFERENCE="only-managed")


def venv(r, name, lock, probe):
    own = KIT / "locks" / lock.replace(".txt", ("", "-windows.txt", "-mac.txt")[OS] or ".txt")
    py, lock = venv_python(r, name), own if own.exists() else KIT / "locks" / lock                                                               # tools.txt is the same for Linux and Mac
    if out([str(py), "-c", probe], limit=600):
        say("venv", name, "ready")
        return
    sh(["uv", "venv", "--quiet", "--clear", "--python", "3.12", r / "venv" / name], env=uv_env(r))
    more = ["--torch-backend", "cu128"] if WIN and name == "comfy" else []       # the PyTorch of PyPI for Windows cannot use a card
    sh(["uv", "pip", "install", "--quiet", "--python", py, *more, "-r", lock], env=uv_env(r))
    say("first start, the virus scanner of Windows can make this take minutes" if WIN else "first start")
    r_ = subprocess.run([str(py), "-c", probe], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1200)
    if r_.returncode:
        sys.exit(f"venv {name} does not work: {py} -c '{probe}'\n{r_.stderr[-1500:]}")


def comfy(a):
    d = a.root / "comfy"
    mark = d / ".studio-commit"
    if (mark.read_text().strip() if mark.exists() else out(["git", "-C", str(d), "rev-parse", "HEAD"])) != COMFY[1]:
        shutil.rmtree(d, ignore_errors=True)
        if shutil.which("git") and not WIN:
            d.mkdir()
            sh(["git", "-C", d, "init", "--quiet"])
            sh(["git", "-C", d, "fetch", "--quiet", "--depth", "1", COMFY[0], COMFY[1]])
            sh(["git", "-C", d, "-c", "advice.detachedHead=false", "checkout", "--quiet", "FETCH_HEAD"])
        else:                                                                   # the same commit as a zip
            f, tmp = fetch(f"{COMFY[0]}/archive/{COMFY[1]}.zip", a.root / "tools/downloads" / f"comfy-{COMFY[1][:10]}.zip"), a.root / "comfy-new"
            shutil.rmtree(tmp, ignore_errors=True)
            with zipfile.ZipFile(f) as z:
                z.extractall(tmp)
            next(tmp.iterdir()).rename(d)
            tmp.rmdir()
        mark.write_text(COMFY[1])
    venv(a.root, "comfy", "comfy.txt", "import torch, transformers, av, spandrel; print(torch.__version__)")
    say("ComfyUI", mark.read_text()[:10] if mark.exists() else COMFY[1][:10], "| torch", out([str(venv_python(a.root, "comfy")), "-c", "import torch; print(torch.__version__, 'cuda', torch.cuda.is_available(), 'mps', torch.backends.mps.is_available())"], limit=600))


def tools(a):
    venv(a.root, "tools", "tools.txt", "import numpy, scipy, soundfile, librosa, pyloudnorm, PIL, faster_whisper; print(1)")


def npm(r, d, name, deps, env):
    node = shutil.which("node", path=env["PATH"])
    cmd = [node, next((p for p in (r / "tools/node").glob("*/node_modules/npm/bin/npm-cli.js")), None) or Path(node).parent / "node_modules/npm/bin/npm-cli.js"] if WIN else ["npm"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "package.json").write_text(json.dumps({"name": name, "private": True, "dependencies": deps}))
    sh([*cmd, "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=d, env=env)


def rig(a):
    """Iki (MIT): rigger and player for figures in layers. The browser and its driver are those of HyperFrames."""
    r, d = a.root, a.root / "tools/iki"
    f = d / "package.json"
    if not (d / "node_modules/@ikijs/mcp").is_dir() or json.loads(f.read_text())["dependencies"] != IKI:
        npm(r, d, "anime-studio-iki", IKI, dict(path_env(r), **own_home(r / "tools/hyperframes/user"), npm_config_cache=str(r / "tools/hyperframes/npm-cache")))
    say("Iki", IKI["@ikijs/mcp"])


def hyperframes(a):
    r, d = a.root, a.root / "tools/hyperframes"
    env = dict(path_env(r), **own_home(d / "user"), npm_config_cache=str(d / "npm-cache"), HYPERFRAMES_CACHE_DIR=str(d / "cache"), HYPERFRAMES_NO_TELEMETRY="1",
               DO_NOT_TRACK="1", HYPERFRAMES_NO_UPDATE_CHECK="1", HYPERFRAMES_SKIP_SKILLS="1", PUPPETEER_SKIP_DOWNLOAD="1")       # the first call, even --help, writes into HOME with telemetry on
    node = shutil.which("node", path=env["PATH"])
    exe = [node, d / "node_modules/hyperframes/bin/hyperframes.mjs"]
    if not exe[1].exists():
        npm(r, d, "anime-studio-hyperframes", {"hyperframes": HYPERFRAMES}, env)
    b = system_browser()
    if not b:
        sh([*exe, "browser", "ensure"], env=env)
        b = next((l.strip() for l in out([*map(str, exe), "browser", "path"], env).splitlines()[::-1] if os.path.isabs(l.strip()) and Path(l.strip()).is_file()), None)
    if not b or "<html" not in out([b, "--headless=new", "--no-sandbox", "--disable-gpu", "--dump-dom", "about:blank"], env):
        sys.exit(f"the browser does not start: {b}." + ("" if WIN or MAC else " On a bare Debian or Ubuntu it needs: apt install libnss3 libatk-bridge2.0-0 libgbm1 libasound2t64 libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2 libcups2"))
    write_env(r, STUDIO_BROWSER=b)
    say("HyperFrames", HYPERFRAMES, "| browser", b)


def voicevox(a):
    d, name = a.root / "tools/voicevox", "engine/**/run.exe" if WIN else "engine/**/run"
    if not next(d.glob(name), None):
        f = fetch(VOICEVOX[0], d / ("engine.zip" if WIN else "engine.7z.001"), VOICEVOX[1])
        z = next((x for n in ("7z", "7zz", "7za") if (x := shutil.which(n))), None)
        if WIN:
            with zipfile.ZipFile(f) as t:
                t.extractall(d / "engine")
        elif z:
            sh([z, "x", "-y", f"-o{d / 'engine'}", f], stdout=subprocess.DEVNULL)
        else:
            sh(["uv", "run", "--no-project", "--python", "3.12", "--with", "py7zr==1.0.0", "python", "-m", "py7zr", "x", f, d / "engine"], env=uv_env(a.root))
        next(d.glob(name)).chmod(0o755)
        f.unlink()
    say("VOICEVOX", next(d.glob(name)))


def link_model(src, dst):
    for f in (os.symlink, os.link):
        try:
            f(src, dst)
            return True
        except OSError:
            pass
    return False


def models(a):
    if not a.sets and not gpus():
        a.sets = "camera,finish"
        say("no NVIDIA card: only the sets camera and finish. Pictures, motion and music (103 GB) are " + ("not tested on Apple chips" if MAC else "far too slow without one") + ". To load them anyway, name them with --sets")
    todo = [m for m in json.loads((KIT / "models.json").read_text(encoding="utf-8")) if not a.sets or m["set"] in a.sets.split(",")]
    have = {}
    for d in a.link:
        for p in Path(d).expanduser().rglob("*"):
            if p.suffix in (".safetensors", ".pth") and p.is_file():
                have.setdefault(p.name, []).append(p)
    need = sum(m["size"] for m in todo if not (a.root / "models" / m["file"]).exists() and not any(p.stat().st_size == m["size"] for p in have.get(Path(m["file"]).name, [])))
    say(f"{len(todo)} files, {sum(m['size'] for m in todo) / 1e9:.0f} GB, about {need / 1e9:.0f} GB to download")
    if need * 1.02 > shutil.disk_usage(a.root).free:
        sys.exit("not enough disk space")
    for m in todo:
        dst = a.root / "models" / m["file"]
        if dst.exists() and dst.stat().st_size == m["size"]:
            say("  ready", m["file"])
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        for p in have.get(dst.name, []):
            if p.stat().st_size == m["size"] and sha256(p) == m["sha256"]:
                dst.unlink(missing_ok=True)
                if not link_model(p.resolve(), dst):
                    say("  cannot link", p, "- another drive and no right for symbolic links (Windows: developer mode). Downloading it")
                    continue
                say("  linked", m["file"], "<-", p)
                break
        else:
            fetch(m["url"], dst, m["sha256"], m["size"])


def same_tree(a, b):
    def files(d):
        return {p.relative_to(d).as_posix(): p.read_bytes().replace(b"\r\n", b"\n") for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != LOCAL}
    return files(a) == files(b)


def agent_homes(a):
    """-> [(agent, folders in which an older copy may lie, folder for a new one)]"""
    own = Path.home()
    hermes = Path(a.hermes_home or os.environ.get("HERMES_HOME") or (Path(os.environ["LOCALAPPDATA"]) / "hermes" if WIN and os.environ.get("LOCALAPPDATA") else own / ".hermes")).expanduser().resolve()
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or own / ".claude").expanduser()
    codex = Path(os.environ.get("CODEX_HOME") or own / ".codex").expanduser()                                                                     # its settings. Skills of the user lie in ~/.agents/skills
    names = list(dict.fromkeys(a.agent + ["hermes"] * bool(a.hermes_home)))
    if not names and os.environ.get("HERMES_HOME"):
        names = ["hermes"]
    if not names:
        names = [n for n, d in (("hermes", hermes), ("claude", claude), ("codex", codex)) if d.is_dir() or n != "hermes" and shutil.which(n)]                 # another program is called hermes too
    known = {"hermes": ([hermes / "skills"], hermes / "skills/creative"), "claude": ([claude / "skills"], claude / "skills"),
             "codex": ([own / ".agents/skills", codex / "skills"], own / ".agents/skills")}
    homes = []
    for n in names:
        if n not in known and not re.search(r"[/\\\\]", n):
            sys.exit(f"--agent {n}: hermes, claude, codex or a folder such as ./.claude/skills")
        if n == "hermes" and not hermes.is_dir():
            sys.exit(f"there is no Hermes home at {hermes}. Give --hermes-home. A profile: .../profiles/NAME")
        homes.append((n, *known.get(n, ([Path(n).expanduser().resolve()], Path(n).expanduser().resolve()))))
    return homes


def is_link(p):
    """Symbolic links, and the junctions of Windows, which is_symlink does not see."""
    return os.path.normcase(os.path.realpath(p)) != os.path.normcase(os.path.join(os.path.realpath(p.parent), p.name))


def copies(agent, look, name):
    """The installed copies of a skill, the preferred place first. Hermes sorts its skills into folders, the others do not."""
    found = [p for d in look for g in ((name, "*/" + name, "*/*/" + name) if agent == "hermes" else (name,)) for p in sorted(d.glob(g))]
    return [p for p in found if p.is_dir() and not any(x.startswith(".") for d in look if d in p.parents for x in p.relative_to(d).parts)]


def skill(a):
    """The skill goes to the agents. An older copy is moved to ROOT/tools/skills-before-DATE, its references/this-machine.md is kept: those notes exist nowhere else."""
    homes, failed = agent_homes(a), []
    if not homes:
        say("no agent found here. Install the skill later: setup.py skill --agent hermes, claude, codex or a folder that holds skills")
        return
    stamp = f"skills-before-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
    for agent, look, new in homes:
        aside = (a.root / "tools" if a.root else KIT / "old-skills") / stamp / re.sub(r"\W+", "_", agent).strip("_")

        def away(p):
            to = next(t for k in range(99) if not (t := aside / (f"{p.name}-{k}" if k else p.name)).exists())
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), str(to))
            say("  moved     ", p, "->", to)
        for src in sorted(p.parent for p in (KIT / "skills").glob("*/SKILL.md")):
            have = copies(agent, look, src.name)
            dst = have[0] if have else new / src.name
            try:
                if dst.is_symlink() and not dst.exists():
                    dst.unlink()                                                 # a link to nowhere
                real = Path(os.path.realpath(dst)) if is_link(dst) else dst      # one copy shared by several agents stays one
                notes = real / "references" / LOCAL
                kept = notes.read_text(encoding="utf-8") if notes.is_file() else None
                if real.exists() and same_tree(src, real):
                    say("  ready     ", dst)
                else:
                    fresh = real.with_name(f".{real.name}-{os.getpid()}")        # complete before the old one goes
                    try:
                        shutil.copytree(src, fresh, ignore=shutil.ignore_patterns("__pycache__", LOCAL))
                        if real.exists():
                            away(real)
                        fresh.rename(real)
                    finally:
                        shutil.rmtree(fresh, ignore_errors=True)
                    say("  installed ", dst)
                if kept is not None:
                    if not notes.is_file():
                        notes.write_text(kept, encoding="utf-8")
                    say("  kept      ", LOCAL)
                elif a.root:
                    this_machine(a, real)
                for p in have[1:] if agent != "hermes" else []:                  # the agent would see the skill twice, once in the old version
                    if os.path.realpath(p) != os.path.realpath(dst):
                        away(p)
            except OSError as e:
                failed.append(f"{agent}: {e}")
                say("  FAILED    ", dst, "-", e)
        if agent == "codex" and a.root:
            say("  Codex runs commands in a sandbox without graphics card and local servers. How to allow the studio: references/setup.md, Agents")
    if failed:
        sys.exit("the skill could not be written for " + "; ".join(failed) + "\nAllow writing there, or name another place with --agent, then repeat the step skill")
    say("the skill appears in new chats" + ("" if a.root else ". Without --root it is only the craft, the programs are not installed"))


def this_machine(a, d):
    g = "".join(f"- {n}, {m:.0f} GB, `{u}`\n" for u, n, m, _ in gpus()) or ("- Apple chip, `mps`\n" if MAC else "- no NVIDIA card found\n")
    r = a.root.as_posix()
    call = f"`{r}/anime.cmd` in PowerShell and cmd, `{r}/anime` in Git Bash. Write paths as `C:/folder/file`" if WIN else f"`{r}/anime`"
    (d / "references/this-machine.md").write_text(f"""# This machine

Written by setup.py on {time.strftime('%Y-%m-%d')}, {platform.system()}. Add measured times and local rules here.

- Studio folder (ROOT): `{r}`
- Command: {call}
- Projects: `{r}/projects/NAME`, big working files: `{r}/work/NAME`
- Settings: `{r}/studio.env` (cards, model folders, reserve of video memory)

## Cards

{g}
## Local rules

- Ask the user which programs share the card, and hold back while they need it.
""", encoding="utf-8")


def test(a):
    """A real check: a project from the template with graphics, a voice, a rigged figure and a cut. Then every model that is installed: small pictures, motion and music, and a camera move through a still."""
    r, name = a.root, "selftest"
    shutil.rmtree(r / "projects" / name, ignore_errors=True)
    shutil.rmtree(r / "work" / name, ignore_errors=True)
    an = [venv_python(r, "tools"), "-X", "utf8", "-B", r / "tools/studio/anime.py"]                                # what the command anime does
    sh([*an, "new", name])
    sh([*an, name, "info"])
    sh([*an, name, "gfx"])
    sh([*an, name, "voices"])
    sh([*an, name, "rig", "s03"])
    w = r / "work" / name
    if a.quick:
        sh([*an, name, "cut", w / "quick.mp4"])
        say("quick test done:", w / "quick.mp4", "- two grey shots, then the figure with the title: that is right, the models were left out")
        return
    folders = [Path(d.replace("$ROOT", str(r))) for d in read_env(r)["STUDIO_MODELS"].split(os.pathsep) if d]
    missing = {m["set"] for m in json.loads((KIT / "models.json").read_text(encoding="utf-8")) if not any((d / m["file"]).exists() for d in folders)}
    if missing:
        say("left out, models not installed:", ", ".join(sorted(missing)), "(step models --sets ...)")
    ok = {"pictures", "motion", "music", "camera", "finish"} - missing
    pic, jobs, tiles = w / "test/still.png", [], []
    if "pictures" in ok:
        jobs += [dict(label="t_still", kind="still", seed=3, width=832, height=464, out=str(pic), prompt="Anime screenshot, a girl with short blue hair on a roof at sunset, wind, cel shading. No text."),
                 dict(label="t_edit", kind="edit", fast=True, seed=1, width=832, height=464, refs=[str(pic)], out=str(w / "test/edit.png"), prompt="The girl from image 1 laughs with closed eyes, close-up. Anime, cel shading. No text.")]
        tiles += [pic, w / "test/edit.png"]
        if "motion" in ok:
            jobs.append(dict(label="t_shot", kind="shot", seed=1, width=832, height=464, length=17, first=str(pic), out=str(w / "test/shot"), prompt="Japanese TV anime. Her hair blows in the wind, she turns her head. aesthetic score: 5.5. motion score: 3.0. There is no text in the video."))
            tiles += [f"{w / 'test/shot'}@{k}" for k in (0, 8, 16)]
            if "finish" in ok:
                jobs.append(dict(label="t_smooth", kind="smooth", src=str(w / "test/shot"), out=str(w / "test/smooth"), times=3, keep=2))
                tiles.append(f"{w / 'test/smooth'}@20")
        if "camera" in ok:
            jobs.append(dict(label="t_depth", kind="depth", src=str(pic), out=str(w / "test/depth.png")))
            tiles.append(w / "test/depth.png")
    if "music" in ok:
        jobs.append(dict(label="t_music", kind="music", seed=1, dur=10, bpm=160, key="D minor", tags="anime opening, rock band, 160 bpm, instrumental", out=str(w / "test/music.flac")))
    if jobs:
        f = w / "jobs_test.json"
        f.write_text(json.dumps(jobs))
        sh([*an, name, "run", f])
    if ok >= {"camera", "finish"}:
        with (r / "projects" / name / "shots.py").open("a", encoding="utf-8") as f:
            f.write('\nCAMERA = {"s01": dict(picture="plates/night.jpg", move=(50, 0))}\n')
        sh([*an, name, "camera", "s01"])
        tiles += [f"{w / 'up/s01'}@{k}" for k in (0, 53)]
    if "pictures" not in ok and "finish" in ok:                                 # the interpolation without footage of the motion model: every ninth frame of the camera move
        src = w / "test/steps"
        src.mkdir(parents=True, exist_ok=True)
        for k, p in enumerate(sorted((w / "up/s01").glob("*.png"))[::9][:3]):
            shutil.copyfile(p, src / f"f_{k:04d}.png")
        if any(src.iterdir()):
            f = w / "jobs_smooth.json"
            f.write_text(json.dumps([dict(label="t_smooth", kind="smooth", src=str(src), out=str(w / "test/smooth"), times=2)]))
            sh([*an, name, "run", f])
            tiles.append(f"{w / 'test/smooth'}@1")
    sh([*an, name, "cut", w / "film.mp4"])
    if tiles:
        sh([*an, name, "sheet", w / "test/sheet.jpg", "3", "460", *tiles])
    say("test done. LOOK at", w / "test/sheet.jpg" if tiles else "", w / "film.mp4")


def main():
    os.environ["PYTHONUTF8"] = "1"                                              # for every Python started from here
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=["check", "all", *STEPS])
    p.add_argument("--root", type=lambda s: Path(s).expanduser().resolve())
    p.add_argument("--link", action="append", default=[])
    p.add_argument("--sets")
    p.add_argument("--agent", action="append", default=[])
    p.add_argument("--hermes-home")
    p.add_argument("--gpu")
    p.add_argument("--gpu2")
    p.add_argument("--quick", action="store_true")
    a = p.parse_args()
    if a.step == "check":
        return check(a)
    if not a.root and a.step != "skill":
        p.error("--root DIR is needed: a folder with about 160 GB free, 30 GB without an NVIDIA card")
    if a.root and a.step != "base" and a.step != "all" and not (a.root / "studio.env").exists():
        p.error("run the step base first")
    for s in STEPS if a.step == "all" else [a.step]:
        say(f"\n== {s}")
        try:
            globals()[s](a)
        except subprocess.CalledProcessError as e:
            sys.exit(f"STEP {s} FAILED (exit code {e.returncode}): {' '.join(map(str, e.cmd))}\nThe message above tells why. Repeat with: setup.py {s} --root {a.root}")
    say("\nDONE", a.step)


if __name__ == "__main__":
    main()
