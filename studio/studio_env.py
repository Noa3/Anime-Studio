"""Paths, settings and the timeline. Every tool imports this file first.

ROOT  studio folder, the one that holds studio.env (found above this file, or ANIME_STUDIO_HOME)
ENV   settings from studio.env; a STUDIO_* variable in the environment wins
P, W  project folder and its work folder ROOT/work/<name> (only when ANIME_PROJECT is set, the anime command does that)
TL    timeline.json of the project with start and frames worked out from the beats
"""
import contextlib
import json
import os
import shutil
import socket
import sys
import time
from pathlib import Path

WIN = os.name == "nt"

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("ANIME_STUDIO_HOME") or next((d for d in HERE.parents if (d / "studio.env").is_file()), HERE.parents[1])).resolve()
ENV = {}
if (ROOT / "studio.env").is_file():
    for _l in (ROOT / "studio.env").read_text(encoding="utf-8").splitlines():
        if "=" in _l and not _l.lstrip().startswith("#"):
            _k, _v = _l.split("=", 1)
            ENV[_k.strip()] = _v.strip().replace("$ROOT", str(ROOT))
ENV.update({k: v for k, v in os.environ.items() if k.startswith("STUDIO_")})


MODELS = [m for m in ENV.get("STUDIO_MODELS", "").split(os.pathsep) if m]           # several folders: colon on Linux, semicolon on Windows


@contextlib.contextmanager
def gpu_lock(gpu):
    """One job per card. The system frees the lock when the process ends, however it ends."""
    p = ROOT / "run" / f"gpu-{gpu}.lock"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        print("waiting for", p.name, flush=True)
        if WIN:
            import msvcrt
            while True:
                try:
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    time.sleep(1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        yield


def card_env(gpu):
    """Environment for a program that uses this card: a UUID of an NVIDIA card, mps (Apple chip) or cpu."""
    return dict(os.environ, CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES="" if gpu in ("cpu", "mps") else gpu, STUDIO_DEVICE=gpu if gpu in ("cpu", "mps") else "cuda", PYTORCH_ENABLE_MPS_FALLBACK="1")


SANDBOX = "If an agent runs this in a sandbox: run it outside, after asking the user. See references/setup.md of the skill, Agents"


def free_port():
    try:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]
    except PermissionError as e:
        sys.exit(f"no local server allowed here ({e}). {SANDBOX}")


def there(p):
    """A file named on the command line: as given, otherwise inside the project."""
    return Path(p).resolve() if P is None or Path(p).exists() else (P / p).resolve()


def same_file(src, dst):
    """Hard link, or a copy where the file system has none."""
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def own_home(folder):
    """Variables that keep a program out of the home folder of the user."""
    f = Path(folder)
    v = dict(HOME=f / "home", XDG_CACHE_HOME=f / "cache", XDG_CONFIG_HOME=f / "config", XDG_DATA_HOME=f / "data", TMPDIR=f / "temp")
    if WIN:
        v.update(USERPROFILE=f / "home", APPDATA=f / "config", LOCALAPPDATA=f / "data", TEMP=f / "temp", TMP=f / "temp")
    for d in set(v.values()):
        d.mkdir(parents=True, exist_ok=True)
    return {k: str(d) for k, d in v.items()}


def die_together():
    """Windows: everything started from here ends with this process, also when it is killed. Without this a ComfyUI server would stay behind and hold the card."""
    if not WIN:
        return
    import ctypes
    from ctypes import wintypes as w

    class Basic(ctypes.Structure):
        _fields_ = [("t1", ctypes.c_int64), ("t2", ctypes.c_int64), ("LimitFlags", w.DWORD), ("a", ctypes.c_size_t), ("b", ctypes.c_size_t), ("c", w.DWORD), ("d", ctypes.c_size_t),
                    ("e", w.DWORD), ("f", w.DWORD)]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = w.HANDLE
    k.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
    k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    x = Extended()
    x.basic.LimitFlags = 0x2000                                                 # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    job = k.CreateJobObjectW(None, None)                                        # never closed on purpose: Windows closes it when this process ends
    if not (job and k.SetInformationJobObject(job, 9, ctypes.byref(x), ctypes.sizeof(x)) and k.AssignProcessToJobObject(job, k.GetCurrentProcess())):
        print("note: child programs are not tied to this one, Windows error", ctypes.get_last_error(), flush=True)


def timeline(project):
    t = json.loads((project / "timeline.json").read_text(encoding="utf-8"))
    fpb = t["fps"] * 60 / t["bpm"]
    assert abs(fpb - round(fpb)) < 1e-9, f"{t['bpm']} BPM at {t['fps']} fps gives {fpb:.3f} frames per beat. Choose a tempo with whole frames, at 24 fps: 120, 144, 160, 180"
    t["frames_per_beat"] = fpb = round(fpb)
    n = 0
    for s in t["shots"]:
        fr = s["beats"] * fpb
        assert abs(fr - round(fr)) < 1e-9, f"{s['id']}: {s['beats']} beats are no whole number of frames"
        assert s.get("start", n) == n and s.get("frames", round(fr)) == round(fr), f"{s['id']}: start or frames in timeline.json contradict the beats; delete them"
        s.update(start=n, frames=round(fr), beat=n / fpb)
        n += round(fr)
    t.update(frames=n, seconds=n / t["fps"])
    t.setdefault("lines", [])
    t.setdefault("hits", {})
    return t


P = W = TL = None
if os.environ.get("ANIME_PROJECT"):
    P = Path(os.environ["ANIME_PROJECT"]).resolve()
    W = ROOT / "work" / P.name
    W.mkdir(parents=True, exist_ok=True)
    TL = timeline(P)
    if str(P) not in sys.path:
        sys.path.insert(1, str(P))


def model_missing(*need):
    """need: (file below a model folder, its set in setup.py). Ends with the command that loads what is not there."""
    sets = sorted({s for f, s in need if not any((Path(m) / f).exists() for m in MODELS)})
    if sets:
        files = ", ".join(f for f, s in need if s in sets)
        sys.exit(f"model missing: {files}\nIn the folder of the kit: python3 setup.py models --root {ROOT} --sets {','.join(sets)}")


def cut_note(sid, *names):
    """The frames of this shot fit exactly. Says so when a table in effects.py that was meant for the video model still changes them."""
    try:
        import effects
    except ImportError:
        return
    left = [n for n in names if sid in (getattr(effects, n, None) or {})]
    if left:
        print(f"NOTE: take {sid} out of {' and '.join(left)} in effects.py, otherwise the cut drops, stretches or holds these frames")


def options(args):
    """['a.json', 'only=s01'] -> (['a.json'], {'only': 's01'})"""
    return [a for a in args if "=" not in a], dict(a.split("=", 1) for a in args if "=" in a)
