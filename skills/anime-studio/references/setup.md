# Setup

The programs are in the repository https://github.com/Noa3/Anime-Studio, this skill is a part of it:

    git clone https://github.com/Noa3/Anime-Studio
    cd Anime-Studio
    python3 setup.py check
    python3 setup.py all --root /path/with/160GB --hermes-home "$HERMES_HOME" [--link /path/to/ComfyUI/models]

`check` changes nothing. `all` downloads up to 105 GB, so ask the user first. `python3 setup.py test --root ROOT --quick` makes a small film without a graphics card.
Update: `git pull`, then the steps `base`, `rig`, `models --sets camera` (1.3 GB, for `camera`) and `skill`. A second Hermes profile: the step `skill` again with its folder as `--hermes-home`. Your notes in `references/this-machine.md` stay.

Windows: `setup.cmd` instead of `python3 setup.py`, everything behind it is the same.

## What it needs

| Part | Tested with | Less |
|---|---|---|
| System | Linux x86_64 (CachyOS) | Windows 11 x64: see "Windows" below. WSL2 and other distributions are not tested, macOS does not work |
| Card | RTX 5090, 32 GB | ComfyUI moves parts of the models into main memory when the card is too small. See the measured values below |
| Memory | 124 GB | 64 GB should do because the two motion models are read from disk one after the other; not tested |
| Disk | 105 GB models, about 12 GB programs, up to 15 GB working files per film | leave out sets with `--sets` |

What works without an NVIDIA card: graphics, voices, shots of a finished rig, effects, mix, cut. Pictures, motion, music and the layers for a new rig do not.

## Measured

| What | RTX 5090 with 28 GB free | same card with only 5 GB free |
|---|---|---|
| New picture (Z-Image), 1664x928 | 6 s | 22 to 24 s, the first one 79 s |
| Edited picture (Qwen-Image-Edit, 4 steps), 1664x928 | 6 to 13 s | 17 s, the first one 105 s |
| Motion (AniSora), 1280x720, 33 / 45 / 57 frames | 85 / 125 / 175 s | not measured. A small one, 832x464 with 17 frames: 108 s |
| Depth of a picture for `camera` | 1 to 2 s on an RTX 3080 with 10 GB | not measured |
| Music, 14 s | about 5 s | 5 s, the first one 62 s |

With less than about 3 GB free the jobs end with OUT OF MEMORY. Loading a model for the first time adds one to two minutes. A 54 s film took about 57 minutes of pure motion rendering for 29 shots.
Graphics need about 0.35 s per frame, the final cut of 54 s about 45 s on 32 threads.

## What goes where

- `ROOT/comfy` ComfyUI at a fixed commit, `ROOT/venv` two Python 3.12 environments with fixed versions, `ROOT/models` weights with checked SHA-256, `ROOT/bin` uv, node and ffmpeg if the system
  has none that fits, `ROOT/tools` HyperFrames, Iki, VOICEVOX and the own programs.
- Settings: `ROOT/studio.env`. `STUDIO_MODELS` may list several folders, separated by a colon, on Windows by a semicolon. `STUDIO_GPU2` is the card for upscaling and may be the same.
- `ROOT/fonts` five Japanese display fonts from Google Fonts with checked SHA-256.
- Nothing is installed system-wide. Uninstall: delete ROOT and the skill folders.

## Windows

- Short path without spaces, `D:/AnimeStudio`: Windows stops at 260 characters.
- PyTorch needs the Visual C++ runtime. `check` says if it is missing. It is installed for the whole system, so ask the user first.
- Existing models (`--link`): on the same drive they become hard links, on another drive symbolic links, which need the developer mode of Windows. Without that right the file is downloaded again. A hard link is
  the same file under a second name: deleting it here does not delete the original.
- Programs started by the studio end together with the command that started them, also when it is killed.
- Background jobs of the agent: start `anime.cmd` directly, not through `start`.

## When something fails

| Sign | Cause and way out |
|---|---|
| `ComfyUI did not start` | read the named log. Often a driver older than CUDA 12.8 needs (570) |
| Out of memory | close other programs on the card, raise `STUDIO_RESERVE_VRAM` in `studio.env` (2 to 4), then smaller: `move size=832x464` |
| Every step is slow and the disk is busy | too little main memory, or the agent's background job is limited to a few GB. The commands use `systemd-run --user --scope` against that; without systemd raise the limit of the container |
| `waiting for gpu-....lock` | another command uses this card, it goes on by itself |
| Windows Defender or a virus scanner holds a file | wait and repeat the step |
| Browser does not start | setup prints the missing packages; the snap Chromium of Ubuntu cannot read the project folder |
| `PROBLEM ... no glyph` | take another font for this character |
| Download stops | start the step again, it resumes |
