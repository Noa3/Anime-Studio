#!/usr/bin/env python3
"""Local picture, video and music jobs on an isolated ComfyUI server that exists only while the jobs run.

studio.py jobs.json [only=label,label] [port=N]        normally started by: anime PROJECT run jobs.json

jobs.json is a list. Common keys: label, kind, prompt, seed, out (folder, or file for a single result).
  still   text to picture, Z-Image Turbo.            width, height, steps=9
  edit    picture from 1 to 3 references, Qwen-Image-Edit 2511.   refs=[...], width, height, fast=true (4 steps with the Lightning LoRA) or steps=30 cfg=3
          inplace=true: what the prompt does not name stays at its place to the pixel. Needs width and height of the first reference, both divisible by 16
  shot    start frame (and end frame) to video, AniSora V3.2 (anime) or model="wan" (needs the optional Wan models).   first, last, width, height, length=4n+1, steps=8
  smooth  RIFE frame interpolation of a folder.      src, times=3, keep=2 keeps every 2nd frame (16 fps * 3 / 2 = 24 fps)
  depth   how near everything is, white = near.      src, resolution=1008 (Depth Anything 3 Mono Large)
  music   ACE-Step 1.5 XL turbo.                     tags, lyrics, language, dur, bpm, key, steps=8

Settings come from studio.env (see studio_env.py): STUDIO_COMFY, STUDIO_PYTHON, STUDIO_MODELS (folders, only read, separated by a colon, on Windows by a semicolon), STUDIO_GPU, STUDIO_RESERVE_VRAM.
"""
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from studio_env import ENV, MODELS, ROOT, WIN, card_env, free_port, gpu_lock, own_home

APP = Path(ENV["STUDIO_COMFY"])
PY = ENV["STUDIO_PYTHON"]
GPU = ENV["STUDIO_GPU"]

WAN_NEG = "色调艳丽，过曝，静态，细节模糊不清，字幕，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，三条腿"
VIDEO = {"anisora": ("Wan2_2-I2V_AniSoraV3_2_HIGH_14B_fp8_e4m3fn_scaled_KJ.safetensors", "Wan2_2-I2V_AniSoraV3_2_LOW_14B_fp8_e4m3fn_scaled_KJ.safetensors", None),
         "wan": ("wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors",
                 ("wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors", "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors"))}


def graph(j, up):
    g, c = {}, iter(range(1, 999))

    def n(cls, **inputs):
        i = str(next(c))
        g[i] = {"class_type": cls, "inputs": inputs}
        return i

    def image(p):
        return [n("LoadImage", image=up(p)), 0]
    kind, seed = j["kind"], j.get("seed", 1)
    prefix = j["label"] + "/f"
    if kind == "still":
        clip = [n("CLIPLoader", clip_name="qwen_3_4b_fp8_mixed.safetensors", type="lumina2", device="default"), 0]
        vae = [n("VAELoader", vae_name="ae.safetensors"), 0]
        model = [n("ModelSamplingAuraFlow", model=[n("UNETLoader", unet_name="z_image_turbo_bf16.safetensors", weight_dtype="default"), 0], shift=3.0), 0]
        pos = [n("CLIPTextEncode", clip=clip, text=j["prompt"]), 0]
        lat = [n("EmptySD3LatentImage", width=j.get("width", 1664), height=j.get("height", 928), batch_size=j.get("batch", 1)), 0]
        s = [n("KSampler", model=model, positive=pos, negative=[n("ConditioningZeroOut", conditioning=pos), 0], latent_image=lat, seed=seed, steps=j.get("steps", 9), cfg=1.0,
               sampler_name="res_multistep", scheduler="simple", denoise=1.0), 0]
    elif kind == "edit":
        clip = [n("CLIPLoader", clip_name="qwen_2.5_vl_7b_nvfp4.safetensors", type="qwen_image", device="default"), 0]
        vae = [n("VAELoader", vae_name="qwen_image_vae.safetensors"), 0]
        model = [n("UNETLoader", unet_name="qwen_image_edit_2511_fp8mixed.safetensors", weight_dtype="default"), 0]
        fast = j.get("fast", False)
        if fast:
            model = [n("LoraLoaderModelOnly", model=model, lora_name="Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors", strength_model=1.0), 0]
        model = [n("CFGNorm", model=[n("ModelSamplingAuraFlow", model=model, shift=3.1), 0], strength=1.0, pre_cfg=False), 0]
        refs = {f"image{k + 1}": image(p) for k, p in enumerate(j["refs"])}
        inplace = j.get("inplace")
        cond = [[n("TextEncodeQwenImageEditPlus", clip=clip, prompt=t, **({} if inplace else {"vae": vae}), **refs), 0] for t in (j["prompt"], j.get("negative", " "))]
        if inplace:                                                              # the node above shrinks a reference to about 1024 x 1024 pixels. A result of another size then moves and zooms
            for k, im in enumerate(refs.values()):
                if k:
                    im = [n("ImageScaleToTotalPixels", image=im, upscale_method="area", megapixels=1.0, resolution_steps=16), 0]
                lat = [n("VAEEncode", pixels=im, vae=vae), 0]
                cond = [[n("ReferenceLatent", conditioning=c, latent=lat), 0] for c in cond]
        cond = [[n("FluxKontextMultiReferenceLatentMethod", conditioning=c, reference_latents_method="index_timestep_zero"), 0] for c in cond]
        lat = [n("EmptySD3LatentImage", width=j.get("width", 1664), height=j.get("height", 928), batch_size=1), 0]
        s = [n("KSampler", model=model, positive=cond[0], negative=cond[1], latent_image=lat, seed=seed, steps=4 if fast else j.get("steps", 30), cfg=1.0 if fast else j.get("cfg", 3.0),
               sampler_name="euler", scheduler="simple", denoise=1.0), 0]
    elif kind == "shot":
        hi, lo, lora = VIDEO[j.get("model", "anisora")]
        clip = [n("CLIPLoader", clip_name="umt5_xxl_fp8_e4m3fn_scaled.safetensors", type="wan", device="default"), 0]
        vae = [n("VAELoader", vae_name="wan_2.1_vae.safetensors"), 0]
        steps, shift, border = j.get("steps", 8 if lora is None else 6), j.get("shift", 5.0), 0.9
        t = border / (shift - (shift - 1) * border)                              # sigma = shift*t / (1 + (shift-1)*t); first step below the border goes to the low noise model
        cut = j.get("cut", next(k for k in range(steps + 1) if 1 - k / steps < t))
        m = []
        for k, name in enumerate((hi, lo)):
            x = [n("UNETLoader", unet_name=name, weight_dtype="default"), 0]
            if lora:
                x = [n("LoraLoaderModelOnly", model=x, lora_name=lora[k], strength_model=1.0), 0]
            m.append([n("ModelSamplingSD3", model=x, shift=shift), 0])
        inp = dict(positive=[n("CLIPTextEncode", clip=clip, text=j["prompt"]), 0], negative=[n("CLIPTextEncode", clip=clip, text=j.get("negative", WAN_NEG)), 0], vae=vae,
                   width=j.get("width", 1280), height=j.get("height", 720), length=j["length"], batch_size=1)
        if j.get("first"):
            inp["start_image"] = image(j["first"])
        if j.get("last"):
            inp["end_image"] = image(j["last"])
        w = n("WanFirstLastFrameToVideo", **inp)
        s = [w, 2]
        for k, (a, b) in enumerate(((0, cut), (cut, steps))):
            s = [n("KSamplerAdvanced", model=m[k], add_noise="enable" if k == 0 else "disable", noise_seed=seed, steps=steps, cfg=j.get("cfg", 1.0), sampler_name=j.get("sampler", "euler"),
                   scheduler="simple", positive=[w, 0], negative=[w, 1], latent_image=s, start_at_step=a, end_at_step=b, return_with_leftover_noise="enable" if k == 0 else "disable"), 0]
    elif kind == "smooth":
        frames = sorted(Path(j["src"]).glob("*.png"))
        im = image(frames[0])
        for p in frames[1:]:
            im = [n("ImageBatch", image1=im, image2=image(p)), 0]
        mod = [n("FrameInterpolationModelLoader", model_name=j.get("net", "rife_v4.26.safetensors")), 0]
        n("SaveImage", images=[n("FrameInterpolate", interp_model=mod, images=im, multiplier=j.get("times", 3)), 0], filename_prefix=prefix)
        return g
    elif kind == "depth":
        geo = [n("DA3Inference", da3_model=[n("LoadDA3Model", model_name="depth_anything_3_mono_large.safetensors", weight_dtype="default"), 0], image=image(j["src"]),
                 resolution=j.get("resolution", 1008), resize_method="upper_bound_resize", mode="mono"), 0]
        n("SaveImage", images=[n("DA3Render", da3_geometry=geo, **{"output": "depth", "output.normalization": "v2_style", "output.apply_sky_clip": False}), 0], filename_prefix=prefix)
        return g
    elif kind == "music":
        model = [n("ModelSamplingAuraFlow", model=[n("UNETLoader", unet_name="acestep_v1.5_xl_turbo_bf16.safetensors", weight_dtype="default"), 0], shift=3.0), 0]
        ck = n("CheckpointLoaderSimple", ckpt_name="ace_step_1.5_turbo_aio.safetensors")                                        # only its text encoder and VAE are used
        pos = [n("TextEncodeAceStepAudio1.5", clip=[ck, 1], tags=j["tags"], lyrics=j.get("lyrics", "[Instrumental]"), seed=seed, bpm=j["bpm"], duration=float(j["dur"]), timesignature="4",
                 language=j.get("language", "ja"), keyscale=j.get("key", "D minor"), generate_audio_codes=True, cfg_scale=2.0, temperature=0.85, top_p=0.9, top_k=0, min_p=0.0), 0]
        lat = [n("EmptyAceStep1.5LatentAudio", seconds=float(j["dur"]), batch_size=1), 0]
        s = [n("KSampler", model=model, positive=pos, negative=[n("ConditioningZeroOut", conditioning=pos), 0], latent_image=lat, seed=seed, steps=j.get("steps", 8), cfg=1.0,
               sampler_name="euler", scheduler="simple", denoise=1.0), 0]
        n("SaveAudioAdvanced", audio=[n("VAEDecodeAudio", samples=s, vae=[ck, 2]), 0], filename_prefix=prefix, format="flac")
        return g
    else:
        raise ValueError(kind)
    n("SaveImage", images=[n("VAEDecode", samples=s, vae=vae), 0], filename_prefix=prefix)
    return g


class Server:
    def __init__(self, port=0, gpu=GPU):
        self.port, self.gpu, self.dir = port, gpu, ROOT / "work/_server" / str(gpu)

    def __enter__(self):
        self.lock = gpu_lock(self.gpu)
        self.lock.__enter__()
        for p in ("input", "output", "temp", "user"):
            (self.dir / p).mkdir(parents=True, exist_ok=True)
        yml = self.dir / "models.yaml"
        kinds = ("checkpoints", "diffusion_models", "text_encoders", "vae", "loras", "upscale_models", "frame_interpolation", "geometry_estimation")
        yml.write_text("".join(f"m{i}:\n  base_path: {json.dumps(b)}\n" + "".join(f"  {k}: {k}\n" for k in kinds) for i, b in enumerate(MODELS)), encoding="utf-8")
        if not self.port:
            self.port = free_port()
        keep = ("PATH", "LANG", "LC_ALL") + (("SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "PROGRAMDATA", "PROGRAMFILES", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "USERNAME") if WIN else ())
        env = {k: os.environ[k] for k in keep if k in os.environ}
        env.update(own_home(self.dir), PYTHONUTF8="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", OMP_NUM_THREADS="8", PYTHONDONTWRITEBYTECODE="1",
                   **{k: v for k, v in card_env(self.gpu).items() if k in ("CUDA_DEVICE_ORDER", "CUDA_VISIBLE_DEVICES", "PYTORCH_ENABLE_MPS_FALLBACK")})
        cmd = [PY, "-u", str(APP / "main.py"), "--listen", "127.0.0.1", "--port", str(self.port), "--disable-all-custom-nodes", "--disable-api-nodes", "--disable-auto-launch",
               "--disable-metadata", "--preview-method", "none", "--reserve-vram", ENV.get("STUDIO_RESERVE_VRAM", "1.5"), "--base-directory", str(self.dir), "--database-url", f"sqlite:///{(self.dir / 'local.db').as_posix()}",
               "--input-directory", str(self.dir / "input"), "--output-directory", str(self.dir / "output"), "--temp-directory", str(self.dir / "temp"), "--user-directory", str(self.dir / "user"),
               "--extra-model-paths-config", str(yml)]
        if self.gpu == "cpu":                                                    # only good for smooth and for tests, hundreds of times slower for everything else
            cmd.append("--cpu")
        self.log = self.dir / f"server-{int(time.time())}.log"
        self.proc = subprocess.Popen(cmd, env=env, cwd=self.dir, stdout=self.log.open("w"), stderr=subprocess.STDOUT)
        self.op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        end = time.monotonic() + 900                                            # the first start on Windows is slow, every file gets scanned
        while True:
            if self.proc.poll() is not None or time.monotonic() > end:
                raise RuntimeError(f"ComfyUI did not start, see {self.log}")
            try:
                d = self.call("system_stats")["devices"][0]
                break
            except (OSError, ValueError):
                time.sleep(1)
        free = d["vram_free"] / 1e9
        print("server", d["name"], "free GB", round(free, 1), "log", self.log, flush=True)
        if free < 8 and self.gpu not in ("cpu", "mps"):
            print(f"server WARNING only {free:.1f} GB free, other programs use this card. Below about 5 GB jobs are slow, below about 3 GB they fail", flush=True)
        return self

    def __exit__(self, *_):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(20)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        for p in ("input", "output", "temp"):                                    # copies of references and finished files, no longer needed
            shutil.rmtree(self.dir / p, ignore_errors=True)
        self.lock.__exit__(None, None, None)

    def call(self, path, data=None):
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}/{path}", data=None if data is None else json.dumps(data).encode(), headers={"Content-Type": "application/json"})
        try:
            with self.op.open(r, timeout=60) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{path}: HTTP {e.code} {e.read().decode()[:3000]}") from e

    def upload(self, path):
        p = Path(path)
        st = p.stat()
        name = hashlib.sha1(f"{p.resolve()} {st.st_mtime_ns} {st.st_size}".encode()).hexdigest()[:14] + "_" + p.name
        if not (self.dir / "input" / name).exists():
            shutil.copyfile(p, self.dir / "input" / name)
        return name

    def run(self, j, limit=5400):
        shutil.rmtree(self.dir / "output" / j["label"], ignore_errors=True)
        t0 = time.monotonic()
        r = self.call("prompt", {"prompt": graph(j, self.upload)})
        if r.get("node_errors"):
            raise RuntimeError(json.dumps(r["node_errors"])[:3000])
        while True:
            if self.proc.poll() is not None:
                raise RuntimeError(f"ComfyUI exited, see {self.log}")
            h = self.call(f"history/{r['prompt_id']}").get(r["prompt_id"])
            if h:
                break
            if time.monotonic() - t0 > limit:
                raise TimeoutError(j["label"])
            time.sleep(1)
        if h["status"]["status_str"] != "success":
            e = next((m[1] for m in h["status"]["messages"] if m[0] == "execution_error"), {})
            why = str(e.get("exception_message", h["status"]))[:500].split("\n")[0]
            if "OutOfMemory" in str(e.get("exception_type")) or "out of memory" in why.lower() or "vram grow" in why.lower():
                why = "OUT OF MEMORY on the card. Close other programs or wait for them, then repeat; smaller size or a higher STUDIO_RESERVE_VRAM also helps. " + why
            raise RuntimeError(f"{e.get('node_type', '')} {e.get('exception_type', '')}: {why} (whole text in {self.log})")
        files = sorted(f for f in (self.dir / "output" / j["label"]).iterdir() if f.suffix in (".png", ".flac"))
        sec, out = round(time.monotonic() - t0, 1), Path(j["out"])
        if out.suffix in (".png", ".flac"):
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(files[0]), out)
            if j.get("inplace"):
                from settle import settle
                settle(j["refs"][0], out)
            out.with_suffix(".json").write_text(json.dumps({**j, "seconds": sec}, indent=1, ensure_ascii=False))
        else:
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir(parents=True)
            for k, f in enumerate(files[::j.get("keep", 1)]):
                shutil.move(str(f), out / f"f_{k:04d}.png")
            (out / "job.json").write_text(json.dumps({**j, "seconds": sec}, indent=1, ensure_ascii=False))
        print("OK", j["label"], len(files), "files", sec, "s", flush=True)


def split(jobs, gpu):
    """-> [(card, its jobs)]. RIFE uses a function that PyTorch does not have on an Apple chip (grid_sample with border), so the processor does it there."""
    if gpu != "mps":
        return [(gpu, jobs)]
    return [(g, part) for g, part in (("mps", [j for j in jobs if j["kind"] != "smooth"]), ("cpu", [j for j in jobs if j["kind"] == "smooth"])) if part]


def main():
    jobs = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    opt = dict(a.split("=", 1) for a in sys.argv[2:])
    if "only" in opt:
        jobs = [j for j in jobs if j["label"] in opt["only"].split(",")]
    bad = 0
    for gpu, part in split(jobs, GPU):
        with Server(int(opt.get("port", 0)), gpu) as s:
            for j in part:
                try:
                    s.run(j)
                except (RuntimeError, TimeoutError) as e:
                    bad += 1
                    print("FAILED", j["label"], str(e)[:2500], flush=True)
                    if s.proc.poll() is not None:
                        raise
    print("ALL DONE", len(jobs) - bad, "of", len(jobs), flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    main()
