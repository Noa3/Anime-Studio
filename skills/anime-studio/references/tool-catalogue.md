# Tool catalogue: "a whole anime studio in 20 free repos"

Source: post by @elessarxi on X, 2026-12-22 (https://x.com/elessarxi/status/2135308953512731082). All 20 repositories exist; licences and activity were read from GitHub and the
model cards on 2026-12-25. The post is advertising all the same: its 19 s video shows demos from the READMEs, no episode made with the list, and the prompts in it ("color every sketch in
episode_01/ with AniDoc and keep my hero on model") only name the tools. [Atlas Cloud](https://www.atlascloud.ai/blog/tips/can-claude-make-anime), which sells hosted models, read all 20 READMEs and
came to the same result. The advice in the post is good: do not install all 20, take what the episode needs. Its first three (Claude Animation Base, See-through, HyperFrames) are not the best
first three for a TV-anime look: that takes a key picture model, a video model trained on anime, and HyperFrames.

Verdict: **use** = part of the kit; **special** = only for the named case; **skip** = reason given.

## Drawing and editing

| # | Repository | Licence | What it is | Verdict |
|---|---|---|---|---|
| 1 | [JohnHeibel/ClaudeAnimationBase](https://github.com/JohnHeibel/ClaudeAnimationBase) | MIT | p5.js + p5.brush starter kit: the agent paints a cartoon in code, headless render, `ANIMATION_GUIDE.md` | **special**: hand-made, painterly look or a simple mascot without any image model. Not TV anime. Its guide on timing and acting is the best text in the whole list, the essence is in [craft](craft.md). Not part of this kit |
| 2 | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Apache-2.0 | HTML, CSS, canvas to frame-exact video, CLI, Node 22+ | **use**: HUD, cards, lettering, end card. See `game-graphics-hyperframes.md` |
| 3 | [remotion-dev/remotion](https://github.com/remotion-dev/remotion) | own licence: free, also commercially, for individuals and companies up to 3 people | the same in React | **skip** while HyperFrames does it with a free licence |
| 4 | [processing/p5.js](https://github.com/processing/p5.js) | LGPL-2.1 | canvas drawing | **special**: particles inside a HyperFrames page |
| 5 | [robbyant-research/AniDoc](https://github.com/robbyant-research/AniDoc) | Apache-2.0 code, needs Stable Video Diffusion weights (Stability community licence) | colours line art from a reference | **skip** unless real line-art animation exists; last commit April 2025, small format. ToonComposer below is newer |

## Characters and rigs

| # | Repository | Licence | What it is | Verdict |
|---|---|---|---|---|
| 6 | [shitagaki-lab/see-through](https://github.com/shitagaki-lab/see-through) | Apache-2.0 code, weights OpenRAIL++-M | one illustration to about 23 inpainted layers (PSD) | **special**: layers for a [rigged figure](rigged-figures.md) or for parallax. `rig` reads its folder, the program itself is installed separately (9 GB in NF4, about 8 min a picture on a 10 GB card). Tested on busts: face, eyes and hair good, clothes often missing. On a full figure horn, collar and brooch were lost, and parts at the lower edge are dropped upstream |
| 7 | [shinshin86/mesh-avatar-studio](https://github.com/shinshin86/mesh-avatar-studio) | MIT, sample character excluded | illustration to a blinking, talking web avatar | **special**: talking head or stream avatar, not film. Not tested |
| 8 | [Misakago/langcore-live2d-studio](https://github.com/Misakago/langcore-live2d-studio) | AGPL-3.0, artwork CC BY-NC-ND | 2.5D rig editor in the browser, own engine without Cubism | **special**, not tested; do not ship its characters |
| 9 | [Inochi2D/inochi2d](https://github.com/Inochi2D/inochi2d) | BSD-2 | free puppet format and runtime | **special**: live 2D avatar. Not tested |
| 10 | [pixiv/three-vrm](https://github.com/pixiv/three-vrm) | MIT | VRM avatars in the browser | **special**: shows an exported avatar |

## Acting, voice, music

| # | Repository | Licence | What it is | Verdict |
|---|---|---|---|---|
| 11 | [yeemachine/kalidokit](https://github.com/yeemachine/kalidokit) | MIT | webcam landmarks to rig values | **skip**: officially deprecated, its README points to MediaPipe. Live only, never open a camera from an agent run |
| 12 | [yuyuyzl/EasyVtuber](https://github.com/yuyuyzl/EasyVtuber) | MIT code, Talking Head Anime weights | one picture follows a head | **skip** for film: live only; check the weights licence first |
| 13 | [Open-LLM-VTuber/Open-LLM-VTuber](https://github.com/Open-LLM-VTuber/Open-LLM-VTuber) | MIT, Live2D samples under their own licence | a character that talks back | **skip** for film: chat companion |
| 14 | [QwenAudio/CosyVoice](https://github.com/QwenAudio/CosyVoice) | Apache-2.0 code and weights | speech in 9 languages incl. Japanese, needs a voice sample | **special**: when a cleared recording of the wanted voice exists. For Japanese anime acting VOICEVOX has ready styles and clear terms |
| 15 | [ACE-Music/ACE-Step-1.5](https://github.com/ACE-Music/ACE-Step-1.5) | MIT code and weights | songs with lyrics, 50+ languages | **use**: runs in ComfyUI, see `voice-music-sound.md` |

## Shots and finish

| # | Repository | Licence | What it is | Verdict |
|---|---|---|---|---|
| 16 | [bilibili/Index-anisora](https://github.com/bilibili/Index-anisora) | Apache-2.0 code and weights | Wan video model trained on anime; V3.2 = Wan 2.2, 8 steps | **use**: the heart of the kit. ComfyUI files: `Kijai/WanVideo_comfy_fp8_scaled`, folder `I2V/AniSora` (2 x 15 GB) |
| 17 | [lllyasviel/FramePack](https://github.com/lllyasviel/FramePack) | Apache-2.0 code, but HunyuanVideo weights | long shots from one image on small cards | **skip**: the HunyuanVideo licence gives no rights in the EU, the UK and South Korea |
| 18 | [Wan-Video/Wan2.2](https://github.com/Wan-Video/Wan2.2) | Apache-2.0 | general image/text to video | **use** as fallback (`move model=wan`), e.g. for effects and landscapes. Its weights are not in models.json: `wan2.2_i2v_{high,low}_noise_14B_fp8_scaled` and the lightx2v 4-step LoRAs from `Comfy-Org/Wan_2.2_ComfyUI_Repackaged` |
| 19 | [lllyasviel/sd-forge-layerdiffuse](https://github.com/lllyasviel/sd-forge-layerdiffuse) | Apache-2.0 code, weights OpenRAIL-M | pictures with transparent background (SDXL, Forge) | **skip**: old, needs Forge; draw overlays in HyperFrames |
| 20 | [k4yt3x/video2x](https://github.com/k4yt3x/video2x) | AGPL-3.0 | upscaling and interpolation as one program | **skip** here: the same models (Real-ESRGAN, RIFE) already run in our scripts. Good single tool for finished videos: AppImage or AUR |

## Found later: figures from one drawing

| Repository | Licence | What it is | Verdict |
|---|---|---|---|
| [zeikar/iki](https://github.com/zeikar/iki) | MIT | free alternative to Live2D: auto-rigger, file format, player for the browser, MCP server | **use**: `rig` is built on it. Young and changing fast, therefore fixed versions in `setup.py` |
| [Linaqruf/kanadeus](https://github.com/Linaqruf/kanadeus) | Apache-2.0 | studio around Iki: an agent draws and rigs, the user directs with pinned notes and compares takes. v0.1 beta, Windows package, the kit also runs on Linux | **special**: for a figure that carries a film, or a user who wants to direct himself. What we took from it: [rigged figures](rigged-figures.md#what-was-taken-from-kanadeus-and-what-not) |

## Missing in the list, but needed

| Tool | Licence | Why |
|---|---|---|
| Qwen-Image-Edit 2511 | Apache-2.0 | keeps a character on model over 30 scenes; without it every shot shows somebody else |
| Z-Image Turbo | Apache-2.0 | first drawing of new figures and places |
| VOICEVOX | engine LGPL, each voice own terms with credit | Japanese acted speech |
| ComfyUI | GPL-3.0 | runs all of them, headless through its API |

## Candidates, not run here

Licence read from the model card on 2026-12-25. Test with one calm, one fast and one hero shot against the kit before changing anything.

| For | Tool | Licence | Note |
|---|---|---|---|
| Motion | [AnimeGen-I2V](https://huggingface.co/aidealab/AnimeGen-I2V) | Apache-2.0 | Wan 2.2 14B trained on Japanese anime, by AIdeaLab with public Japanese funding; 4 steps with the Lightning LoRA, also first and last frame. The most interesting rival of AniSora |
| Lip sync | [InfiniteTalk](https://huggingface.co/MeiGen-AI/InfiniteTalk) | Apache-2.0 | picture and voice to a talking shot, template in ComfyUI. See [acting](craft.md#4-acting) for the settings that worked on anime |
| Lip sync, sound | [LTX-2.5](https://huggingface.co/Lightricks/LTX-2.5) | own licence, gated; free below 10 million dollars yearly revenue | the user has to accept the terms himself |
| In-betweens | [ToonComposer](https://huggingface.co/TencentARC/ToonComposer) | MIT | sketches and one coloured picture to a coloured shot, based on Wan 2.1. For people who draw |
| Layers | [Qwen-Image-Layered](https://huggingface.co/Qwen/Qwen-Image-Layered) | Apache-2.0 | picture to transparent layers, alternative to See-through for parallax |
| Japanese voice | [Irodori-TTS v5](https://huggingface.co/Aratako/Irodori-TTS-v5-Small) | MIT, rules against imitation of persons | designs a voice from a description, controls style by text; output carries a watermark |
| Voices in 10 languages | [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) | Apache-2.0 | voice from a description, among them Japanese, English and German |
| Upscaling | [SeedVR2](https://huggingface.co/ByteDance-Seed/SeedVR2-7B) | Apache-2.0 | made for real footage; compare line art with Real-ESRGAN animevideov3 first |

Newer is not freer: Qwen-Image 2.1 and Anima carry their own licences ("other"), while Qwen-Image-Edit 2511 and Z-Image are Apache-2.0. MiniMax H3 gives no rights in the EU, the UK, South Korea **and the USA**.

## Tricks from the list that work without its tools

- Turnaround before the first shot: AniSora can turn a figure once around itself from one picture; take side and back view from it as references.
- See-through and Qwen-Image-Layered replace a video model where only hair, cloth and camera move: layers on different speeds, on ones, without any melting.
- Motion can start and end on given pictures (`ENDS` in `shots.py`). Two good drawings and the way between them are easier to control than one drawing and a long prompt.
