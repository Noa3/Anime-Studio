#!/usr/bin/env python3
"""upscale.py SRC OUT [size=1920x1080] [net=video|still] [mix=0.8]    Real-ESRGAN (anime) for a picture or a folder of pictures.

Runs with the python of the ComfyUI runtime (torch, spandrel), normally through anime PROJECT finish. mix keeps a part of the original, so soft painting survives.
STUDIO_DEVICE: cuda, mps (Apple chip) or cpu. The last two work in tiles, a whole picture would need more than 6 GB.
"""
import os
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from spandrel import ModelLoader

from studio_env import MODELS, SANDBOX, model_missing

TILE, PAD = 384, 32

src, out = Path(sys.argv[1]), Path(sys.argv[2])
opt = dict(a.split("=", 1) for a in sys.argv[3:])
W, H = (int(v) for v in opt.get("size", "1920x1080").split("x"))
mix = float(opt.get("mix", 0.8))
name = {"video": "realesr-animevideov3.pth", "still": "RealESRGAN_x4plus_anime_6B.pth"}[opt.get("net", "video")]
model_missing((f"upscale_models/{name}", "finish"))
path = next(p for p in (Path(m) / "upscale_models" / name for m in MODELS) if p.exists())
dev = os.environ.get("STUDIO_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
if dev == "cuda" and not torch.cuda.is_available():
    sys.exit(f"the graphics card is not visible. {SANDBOX}. Otherwise: does nvidia-smi show the card named in studio.env?")
if dev == "mps" and not torch.backends.mps.is_available():
    dev = "cpu"
gpu = dev == "cuda"
net = ModelLoader().load_from_file(str(path)).eval()
net = net.cuda().half() if gpu else net.float().to(dev)


def enlarge(x):
    if gpu:
        return net(x.half()).float()
    h, w = x.shape[2:]
    out = None
    for t in range(0, h, TILE):
        for l in range(0, w, TILE):
            a, b = max(0, t - PAD), max(0, l - PAD)
            y = net(x[:, :, a:t + TILE + PAD, b:l + TILE + PAD].to(dev)).cpu()    # put together and resized by the processor: PyTorch cannot do the last step on an Apple chip
            k = y.shape[2] // (min(h, t + TILE + PAD) - a)                       # the factor of the model, 4
            if out is None:
                out = torch.empty(1, 3, h * k, w * k)
            y = y[:, :, (t - a) * k:(t - a + TILE) * k, (l - b) * k:(l - b + TILE) * k]
            out[:, :, t * k:t * k + y.shape[2], l * k:l * k + y.shape[3]] = y
    return out


files = sorted(src.glob("*.png")) if src.is_dir() else [src]
if src.is_dir():
    out.mkdir(parents=True, exist_ok=True)
else:
    out.parent.mkdir(parents=True, exist_ok=True)
for p in files:
    x = torch.from_numpy(np.asarray(Image.open(p).convert("RGB")).copy()).permute(2, 0, 1)[None].to("cuda" if gpu else "cpu").float() / 255
    s = max(W / x.shape[3], H / x.shape[2])                                     # fill the target, cut the rest evenly
    hw = (round(x.shape[2] * s), round(x.shape[3] * s))
    with torch.inference_mode():
        y = F.interpolate(enlarge(x).clamp(0, 1), size=hw, mode="area" if s <= 4 else "bicubic")
        z = F.interpolate(x, size=hw, mode="bicubic", align_corners=False, antialias=True).clamp(0, 1)
        y = y * mix + z * (1 - mix)
    t, l = (hw[0] - H) // 2, (hw[1] - W) // 2
    a = (y[0, :, t:t + H, l:l + W].clamp(0, 1).permute(1, 2, 0).cpu().numpy() * 255 + 0.5).astype(np.uint8)
    Image.fromarray(a).save(out / p.name if src.is_dir() else out, compress_level=2)
print("UP", src.name, len(files), "->", f"{W}x{H}")
