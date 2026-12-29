"""Start studio.py for a job file. anime PROJECT run JOBS.json [only=label,label]

The agent's background jobs may live in a cgroup with little memory; model weights would then fall out of the page cache and be read from disk in every step. Where systemd
allows it, the server therefore runs in a scope of its own. The log lies next to the job file (.log) and ends with "ALL DONE n of n".
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from studio_env import ROOT

HERE = Path(__file__).resolve().parent


def scope():
    c = ["systemd-run", "--user", "--scope", "--collect", "--quiet", "-p", "MemoryMax=infinity"]
    ok = shutil.which(c[0]) and subprocess.run(c + ["true"], capture_output=True).returncode == 0
    return c if ok else []


def run(jobs, *args, gpu=None):
    jobs = Path(jobs).resolve()
    log = jobs.with_suffix(".log")
    env = dict(os.environ)
    if gpu:
        env["STUDIO_GPU"] = gpu
    print("log", log, flush=True)
    with log.open("w", encoding="utf-8") as f:
        code = subprocess.run(scope() + [sys.executable, "-u", str(HERE / "studio.py"), str(jobs), *args], stdout=f, stderr=subprocess.STDOUT, env=env, cwd=ROOT).returncode
    t = log.read_text(encoding="utf-8", errors="replace").splitlines()
    print("\n".join(l[:400] for l in t if l.startswith(("OK", "KEEP", "FAILED", "ALL DONE", "server"))) or "\n".join(t[-12:]), flush=True)
    if code:
        sys.exit(f"studio.py ended with {code}, see {log}")


if __name__ == "__main__":
    run(*sys.argv[1:])
