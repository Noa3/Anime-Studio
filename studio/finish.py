"""Raw shots of the video model -> W/up/<shot>, 1920x1080 at 24 fps.   anime PROJECT finish TAG shot [shot ...]   (no shots = all of that tag)

smooth shots: RIFE times 3, every 2nd frame (16 -> 24 fps). fast shots: frames as they are, so the motion runs 1.5 times faster. Then Real-ESRGAN.
Runs on STUDIO_GPU2, which may be a small second card or the same card.
"""
import json
import os
import shutil
import subprocess
import sys

import shots
from run import run, scope
from studio_env import ENV, HERE, ROOT, W, gpu_lock, options

args, opt = options(sys.argv[1:])
tag, ids = args[0], args[1:] or sorted(d.name for d in (W / "raw" / args[0]).iterdir() if d.is_dir())
gpu = ENV.get("STUDIO_GPU2", ENV["STUDIO_GPU"])
calm = [s for s in ids if shots.MOVE[s][0] == "smooth"]
if calm:
    f = W / f"jobs_smooth_{tag}.json"
    f.write_text(json.dumps([dict(label=f"{s}_smooth", kind="smooth", src=str(W / "raw" / tag / s), out=str(W / "smooth" / s), times=3, keep=2) for s in calm]))
    run(f, gpu=gpu)
with gpu_lock(gpu):
    for s in ids:
        src = W / "smooth" / s if s in calm else W / "raw" / tag / s
        shutil.rmtree(W / "up" / s, ignore_errors=True)
        subprocess.run(scope() + [ENV["STUDIO_PYTHON"], str(HERE / "upscale.py"), str(src), str(W / "up" / s), "net=" + opt.get("net", "video"), "mix=" + opt.get("mix", "0.8")],
                       check=True, cwd=ROOT, env=dict(os.environ, CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES="" if gpu == "cpu" else gpu))
