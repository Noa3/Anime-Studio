# Tool catalogue: the "20 free repos" lists

Three lists went around. [The second one](#second-list-a-whole-anime-film-crew-in-20-free-repos) and [the third one](#third-list-a-virtual-girlfriend-in-20-repos), about live avatars, are further down. From the second came the idea for `camera`, the comparison of RIFE with `minterpolate`, and two candidates: VACE and a LoRA for one figure.

## First list: "a whole anime studio in 20 free repos"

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

## Second list: "a whole anime film crew in 20 free repos"

Source: post by @renproton on X, 2026-12-26 (https://x.com/renproton/status/2136920814989754671). All 20 repositories exist, licences and code were read on 2026-12-27. The video again shows demos of the projects, the linked article is a
general course on prompting; the guide behind it gave the [blind comparison](improve.md#which-take-is-better). The three it wants installed first (LayerAnimate, DiffSynth-Studio, DepthFlow) are not needed here: the first makes small pictures and is no longer updated, the second is a
framework, of the third the kit now has its own version.

| # | Repository | Licence | What it is | Verdict |
|---|---|---|---|---|
| 1 | [TencentARC/ToonComposer](https://github.com/TencentARC/ToonComposer) | MIT | sketches and one coloured picture to a coloured shot | **special**, for people who draw. Its README asks for about 57 GB of video memory for 61 frames in 480p, so not for one consumer card |
| 2 | [IamCreateAI/LayerAnimate](https://github.com/IamCreateAI/LayerAnimate) | Apache-2.0 code, weights MIT | moves the layers of a picture separately | **skip**: 16 frames in 320x512, or 81 in 480x832 with the small Wan 2.1; no change since August 2025. Two given pictures: `ENDS` |
| 3 | [FoundationVision/InfinityStar](https://github.com/FoundationVision/InfinityStar) | MIT | video from text or picture, not diffusion | **skip**: 5 s in 720p, a general model with a few anime examples |
| 4 | [Lightricks/LTX-2](https://github.com/Lightricks/LTX-2) | code Apache-2.0, weights own licence | picture and sound in one model, now at 2.5 | candidate, see below. About 71 GB to download |
| 5 | [SkyworkAI/SkyReels-V2](https://github.com/SkyworkAI/SkyReels-V2) | Skywork community licence, commercial use with conditions | shots of any length | **skip**: anime shots last 2 to 6 s, a cut is better than an endless shot |
| 6 | [modelscope/DiffSynth-Studio](https://github.com/modelscope/DiffSynth-Studio) | Apache-2.0 | framework to run and train picture and video models | **special**: training a LoRA for one figure, see below. Its Diffutoon-2 (real video to anime) is built on MiniMax H3 and therefore closed to the EU, the UK, South Korea and the USA |
| 7 | [TachibanaYoshino/AnimeGANv3](https://github.com/TachibanaYoshino/AnimeGANv3) | non-commercial only | photo to anime background | **skip**: Qwen-Image-Edit does it, see [photo to background](pictures-and-motion.md#photo-to-background) |
| 8 | [ColinLeung-NiloCat/UnityURPToonLitShaderExample](https://github.com/ColinLeung-NiloCat/UnityURPToonLitShaderExample) | MIT | short toon shader for Unity, made for learning | **special**: 3D figures in Unity. The pictures in its README show the closed NiloToonURP, not this code |
| 9 | [Unity-Technologies/com.unity.toonshader](https://github.com/Unity-Technologies/com.unity.toonshader) | Unity Companion License, only within Unity | complete toon shader, 3 colours per surface as on a colour sheet | **special**: the better one of the two for film from Unity, take the frames in with `clip` |
| 10 | [dillongoostudios/goo-engine](https://github.com/dillongoostudios/goo-engine) | GPL-3.0 | Blender with extra nodes for the anime look | **special**: 3D shots; ready builds through its Patreon page. Own release branches up to Blender 4.4 |
| 11 | [BrokenSource/DepthFlow](https://github.com/BrokenSource/DepthFlow) | AGPL-3.0 | picture to a camera move with depth | **idea taken**: `camera` does this in the kit, written anew, with a second picture for what lies behind the figure. Its docs warn of hair, wires and fences, rightly |
| 12 | [DepthAnything/Depth-Anything-V2](https://github.com/DepthAnything/Depth-Anything-V2) | code and Small Apache-2.0, larger ones CC BY-NC | near and far in a picture | **use** the successor: Depth Anything 3 Mono Large is Apache-2.0 and runs in ComfyUI without additions |
| 13 | [ali-vilab/VACE](https://github.com/ali-vilab/VACE) | Apache-2.0 code and weights | repaints a part of a finished shot | candidate, see below |
| 14 | [SkyTNT/anime-segmentation](https://github.com/SkyTNT/anime-segmentation) | Apache-2.0 | cuts anime figures out | **special**: a figure in front of a busy picture. For rigs a flat background is easier, for `camera` depth is enough |
| 15 | [facebookresearch/sam2](https://github.com/facebookresearch/sam2) | Apache-2.0 | follows a thing through a video | **special**: the mask for a repair with VACE. ComfyUI has its successor SAM 3 built in, which has a licence of its own |
| 16 | [cumulo-autumn/StreamDiffusion](https://github.com/cumulo-autumn/StreamDiffusion) | Apache-2.0 code, see [licences](licences.md) for its models | paints live while you scribble | **skip** for film; no change since December 2024 |
| 17 | [Fannovel16/ComfyUI-Frame-Interpolation](https://github.com/Fannovel16/ComfyUI-Frame-Interpolation) | MIT | a dozen ways of interpolation as nodes | **skip**: ComfyUI has its own node with RIFE 4.26 |
| 18 | [hzwer/Practical-RIFE](https://github.com/hzwer/Practical-RIFE) | MIT | interpolation | **use**, already in `finish`. Its new table puts 4.18 to 4.26 close together on anime and `minterpolate` far behind; [our own test](craft.md#3-timing-of-the-drawings) agrees in direction, with a smaller gap |
| 19 | [hkchengrex/MMAudio](https://github.com/hkchengrex/MMAudio) | code MIT, weights **CC BY-NC** | sound for a silent clip, 8 s, 6 GB | **skip** for anything that earns money. Its README names invented voices and music as known faults |
| 20 | [Kiteretsu77/APISR](https://github.com/Kiteretsu77/APISR) | see [licences](licences.md) | repairs and enlarges old, damaged anime | **skip**: our pictures are clean, Real-ESRGAN is enough |

Only `camera`, the interpolation test and the photo test were run here. Everything else in this table comes from the repositories.

## Third list: "a virtual girlfriend in 20 repos"

Source: post by @Jackmudr on X, 2026-12-28 (https://x.com/Jackmudr/status/2137560898793542011), in Chinese. It is about avatars that talk live, not about film. All 20 repositories exist; READMEs and licences were read on 2026-12-29. Nothing new had to be
installed: the gain is the real head rotation of Iki, which `rig` did not use before. The article it quotes is a guide to Claude Code and holds nothing for anime.

| # | Repository | Licence | Verdict |
|---|---|---|---|
| 1 | [zeikar/iki](https://github.com/zeikar/iki) | MIT | **use**, already in `rig`. Taken now: the rig plan with [turn, nod and body](rigged-figures.md#head-that-turns-instead-of-sliding) |
| 2 | [shinshin86/mesh-avatar-studio](https://github.com/shinshin86/mesh-avatar-studio) | MIT, sample character excluded | **special**: talking avatar in the browser, moved by webcam and microphone. See the first list |
| 3 | [shitagaki-lab/see-through](https://github.com/shitagaki-lab/see-through) | Apache-2.0 code, weights OpenRAIL++-M | **special**, already in `rig` |
| 4 | [shinshin86/still2rig-psd](https://github.com/shinshin86/still2rig-psd) | MIT | **special**: figure to layered PSD with See-through or the image generation of Codex. v0.1 alpha; says itself that one picture gives no real closed eye or open mouth. Not tested |
| 5 | [shinshin86/live2d-add-motion](https://github.com/shinshin86/live2d-add-motion-sample-web-ui) | MIT, Live2D samples under their own licence | **special**: new motions for an existing Live2D model as JSON, with a check. Not tested |
| 6 to 9 | [mcp-for-blender](https://github.com/ahujasid/mcp-for-blender), [VRM add-on](https://github.com/saturday06/VRM-Addon-for-Blender), [lilToon](https://github.com/lilxyzw/lilToon), [UniVRM](https://github.com/vrm-c/UniVRM) | GPL-3.0; MIT or GPL-3.0; MIT; MIT | 3D: see `vrm-export` and `avatar-receivers` in the skill [blender-workshop](https://github.com/Noa3/Blender-Workshop) |
| 10 | [met4citizen/TalkingHead](https://github.com/met4citizen/TalkingHead) | MIT | **skip** for film: 3D head in the browser with live lip sync |
| 11, 12, 13 | [MediaPipe](https://github.com/google-ai-edge/mediapipe), [OpenSeeFace](https://github.com/emilianavt/OpenSeeFace), [XR Animator](https://github.com/ButzYung/SystemAnimatorOnline) | Apache-2.0; BSD-2; CC BY-NC-SA 4.0 for the code, recordings are yours | **skip**: webcam tracking. Never open a camera from an agent run |
| 14, 15 | [VMagicMirror](https://github.com/malaybaku/VMagicMirror), [VTube Studio API](https://github.com/DenchiSoft/VTubeStudio) | MIT; MIT | **skip** for film: desktop avatars |
| 16, 17 | [AIRI](https://github.com/moeru-ai/airi), [Persona Engine](https://github.com/elevenyellow/handcrafted-persona-engine) | MIT; no licence file | **skip** for film: chat companions |
| 18 | [tegnike/aituber-kit](https://github.com/tegnike/aituber-kit) | own licence since 2.0, commercial use has to be paid for | **skip** for film; its Live2D sample may not be given to an AI at all, not even as a screenshot |
| 19 | [w-okada/voice-changer](https://github.com/w-okada/voice-changer) | MIT, each voice its own terms | **skip**: no voice of a real person without permission |
| 20 | [obsproject/obs-studio](https://github.com/obsproject/obs-studio) | GPL-2.0 | **skip** for film: records and streams the screen |

## Found later: figures from one drawing

| Repository | Licence | What it is | Verdict |
|---|---|---|---|
| [zeikar/iki](https://github.com/zeikar/iki) | MIT | free alternative to Live2D: auto-rigger, file format, player for the browser, MCP server | **use**: `rig` is built on it. Young and changing fast, therefore fixed versions in `setup.py` |
| [Linaqruf/kanadeus](https://github.com/Linaqruf/kanadeus) | Apache-2.0 | studio around Iki: an agent draws and rigs, the user directs with pinned notes and compares takes. v0.1 beta, Windows package, the kit also runs on Linux | **special**: for a figure that carries a film, or a user who wants to direct himself. What we took from it: [rigged figures](rigged-figures.md#what-was-taken-from-kanadeus-and-what-not) |

## Missing in the first list, but needed

| Tool | Licence | Why |
|---|---|---|
| Qwen-Image-Edit 2511 | Apache-2.0 | keeps a character on model over 30 scenes; without it every shot shows somebody else |
| Z-Image Turbo | Apache-2.0 | first drawing of new figures and places |
| VOICEVOX | engine LGPL, each voice own terms with credit | Japanese acted speech |
| ComfyUI | GPL-3.0 | runs all of them, headless through its API |

## Candidates, not run here

From both lists and from our own search. Licences read from the model cards on 2026-12-25 and 2026-12-27. Test with one calm, one fast and one hero shot against the kit before changing anything.

| For | Tool | Licence | Note |
|---|---|---|---|
| Motion | [AnimeGen-I2V](https://huggingface.co/aidealab/AnimeGen-I2V) | Apache-2.0 | Wan 2.2 14B trained on Japanese anime, by AIdeaLab with public Japanese funding; 4 steps with the Lightning LoRA, also first and last frame. The most interesting rival of AniSora |
| Lip sync | [InfiniteTalk](https://huggingface.co/MeiGen-AI/InfiniteTalk) | Apache-2.0 | picture and voice to a talking shot, template in ComfyUI. See [acting](craft.md#4-acting) for the settings that worked on anime |
| Lip sync, sound | [LTX-2.5](https://huggingface.co/Lightricks/LTX-2.5) | own licence, gated; free below 10 million dollars yearly revenue | the user has to accept the terms himself. Marks of origin may not be removed |
| Repair of a finished shot | [VACE](https://huggingface.co/Wan-AI/Wan2.1-VACE-14B), [for Wan 2.2](https://huggingface.co/alibaba-pai/Wan2.2-VACE-Fun-A14B) | Apache-2.0 | a mask over the melted hand and only that part is drawn again, instead of the whole shot with a new seed. ComfyUI has the node `WanVaceToVideo`; 35 GB in fp16 for 2.1, the small 1.3B 4 GB. The most useful gap of this kit that is still open |
| Same figure without a reference | LoRA for Z-Image with [DiffSynth-Studio](https://github.com/modelscope/DiffSynth-Studio/blob/main/docs/en/Model_Details/Z-Image.md) | Apache-2.0 | for a figure of a series. Its docs: training Z-Image **Turbo** directly spoils its 8 steps, so train with its differential method and the training adapter, or on Z-Image. `--enable_model_cpu_offload` saves video memory |
| Layers | [Qwen-Image-Layered](https://huggingface.co/Qwen/Qwen-Image-Layered) | Apache-2.0 | picture to transparent layers, alternative to See-through for parallax |
| Japanese voice | [Irodori-TTS v5](https://huggingface.co/Aratako/Irodori-TTS-v5-Small) | MIT, rules against imitation of persons | designs a voice from a description, controls style by text; output carries a watermark |
| Voices in 10 languages | [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) | Apache-2.0 | voice from a description, among them Japanese, English and German |
| Upscaling | [SeedVR2](https://huggingface.co/ByteDance-Seed/SeedVR2-7B) | Apache-2.0 | made for real footage; compare line art with Real-ESRGAN animevideov3 first |

Newer is not freer: Qwen-Image 2.1 and Anima carry their own licences ("other"), while Qwen-Image-Edit 2511 and Z-Image are Apache-2.0. MiniMax H3 gives no rights in the EU, the UK, South Korea **and the USA**.

## Tricks from the first list that work without its tools

- Turnaround before the first shot: AniSora can turn a figure once around itself from one picture; take side and back view from it as references.
- See-through and Qwen-Image-Layered replace a video model where only hair, cloth and camera move: layers on different speeds, on ones, without any melting.
- Motion can start and end on given pictures (`ENDS` in `shots.py`). Two good drawings and the way between them are easier to control than one drawing and a long prompt.
