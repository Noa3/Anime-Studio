# Setup

The programs are in the repository https://github.com/Noa3/Anime-Studio, this skill is a part of it:

    git clone https://github.com/Noa3/Anime-Studio
    cd Anime-Studio
    python3 setup.py check
    python3 setup.py all --root /path/of/the/studio [--agent claude] [--link /path/to/ComfyUI/models]

`check` changes nothing. `all` downloads up to 105 GB with an NVIDIA card and about 1.4 GB of models without one, plus the programs, so ask the user first. `python3 setup.py test --root ROOT --quick` makes a small film without any model.
On Windows write `.\setup.cmd` instead of `python3 setup.py`, everything behind it is the same.
Update: `git pull`, then the steps `base`, `rig`, `models --sets camera,finish` and `skill`. Your notes in `references/this-machine.md` and your settings in `studio.env` stay.

## Agents

The step `skill` puts this skill where the agent looks for it. Without `--agent` every one that is found on the computer gets it. Started by Hermes itself (`HERMES_HOME` is set), or with `--hermes-home`, only this Hermes profile gets it.

| Agent | Option | Folder | Call it by name |
|---|---|---|---|
| Hermes Agent | `--agent hermes`, a profile: `--hermes-home .../profiles/NAME` | `skills/creative/` of its home | `/anime-studio` |
| Claude Code | `--agent claude` | `~/.claude/skills/` | `/anime-studio` |
| Codex | `--agent codex` | `~/.agents/skills/` | `$anime-studio` in the CLI and the IDE |
| Another one that reads `SKILL.md` | `--agent /path/to/its/skills` | that folder | see its manual |

Checked with Claude Code 2.1 and Codex CLI 0.180 (December 2026): both list the skill after the step. Only one project: in its folder, `python3 /path/to/Anime-Studio/setup.py skill --agent ./.claude/skills`, for Codex `./.agents/skills`. Only the craft, without the studio: `python3 setup.py skill --agent claude`, no `--root`.
The Claude app and claude.ai take the folder `skills/anime-studio` as a ZIP. The craft works there, the commands do not, because they run on this computer.

**Codex** runs commands in a sandbox that hides the graphics card and forbids local servers (tried on Linux with version 0.180), so `voices`, `gfx`, `key` and the like fail in it. When Codex asks whether `ROOT/anime` may run outside, say yes. To be asked only once, on Linux and macOS,
put this rule with the real path into `~/.codex/rules/default.rules` and start Codex again. The user decides about it, not the agent: a project contains Python files that the agent writes, and with this rule they run without a question and without the sandbox.

    prefix_rule(pattern = ["/path/of/the/studio/anime"], decision = "allow")

**Claude Code** ends a command after 2 minutes, 10 at most, or moves it to the background. Start the long ones in the background yourself. With `-p`, without a user, background commands end too, normally after 10 minutes: give a longer `timeout`
(up to 2 hours) or set `BASH_DEFAULT_TIMEOUT_MS`.
Its sandbox is off unless the user has switched it on. Then `ROOT/anime *` under `sandbox.excludedCommands` in `~/.claude/settings.json` takes the command out of it. The normal question for permission still comes. The warning above holds here too.

## What works where

| | Linux or Windows with an NVIDIA card | the same without one | Mac with an Apple chip |
|---|---|---|---|
| Craft pages, plans, beat grid | yes | yes | yes |
| Titles, voices, effects, mix, cut, `watch`, `measure`, `flash` | yes | yes | yes |
| Shots of a finished rig | yes | yes | yes |
| `camera`, `finish` | yes | yes, slower | yes, slower |
| Pictures, motion, music (`key`, `move`, `musicgen`) | yes | no, far too slow | not tested. `models --sets pictures,motion,music` loads them anyway |
| Layers for a new rig, made by See-through | yes | no | no |
| Layers for a new rig, [drawn by hand](rigged-figures.md) | yes | yes | yes |

Every change of the programs runs on [real Windows, macOS and Linux computers](https://github.com/Noa3/Anime-Studio/actions/workflows/platforms.yml) without a graphics card: installation, a small film with titles, voice, rig and camera, and the tests.

## What it needs

| Part | Tested with | Less |
|---|---|---|
| System | Linux x86_64 (CachyOS, Ubuntu), Windows 11 x64, macOS on Apple chips | macOS 14 is the oldest one the packages are made for. Macs with an Intel processor, Windows on ARM and WSL2 are not tested |
| Card | RTX 5090, 32 GB | ComfyUI moves parts of the models into main memory when the card is too small. See the measured values below |
| Memory | 124 GB | 64 GB should do because the two motion models are read from disk one after the other; not tested. Without pictures and motion 8 GB |
| Disk | 105 GB models, about 12 GB programs, up to 15 GB working files per film | without an NVIDIA card about 14 GB in all, or leave out sets with `--sets` |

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
  has none that fits (on a Mac also Rubber Band), `ROOT/tools` HyperFrames, Iki, VOICEVOX and the own programs.
- Settings: `ROOT/studio.env`. `STUDIO_MODELS` may list several folders, separated by a colon, on Windows by a semicolon. `STUDIO_GPU` is the UUID of a card, `mps` (Apple chip) or `cpu`. `STUDIO_GPU2` is the card for upscaling and may be the same.
- `ROOT/fonts` five Japanese display fonts from Google Fonts with checked SHA-256.
- Nothing is installed system-wide. Uninstall: delete ROOT and the skill folders.

## Windows

- Short path without spaces, `D:/AnimeStudio`: Windows stops at 260 characters.
- PyTorch needs the Visual C++ runtime. `check` says if it is missing. It is installed for the whole system, so ask the user first.
- Existing models (`--link`): on the same drive they become hard links, on another drive symbolic links, which need the developer mode of Windows. Without that right the file is downloaded again. A hard link is
  the same file under a second name: deleting it here does not delete the original.
- Programs started by the studio end together with the command that started them, also when it is killed.
- Background jobs of the agent: start `anime.cmd` directly, not through `start`.

## macOS

- Apple chips only, macOS 14 or newer. `git` and `python3` come with Apple's command line tools: `xcode-select --install`.
- Everything lands in ROOT, Homebrew is not needed. An ffmpeg of Homebrew is only used if it can write subtitles.
- The Apple chip is used for the depth in `camera` and for enlarging. Frames in between (`finish`) come from the processor, because PyTorch cannot do that on an Apple chip. If a job fails on the chip, `STUDIO_GPU=cpu` and `STUDIO_GPU2=cpu` in `ROOT/studio.env` take the processor.

## When something fails

| Sign | Cause and way out |
|---|---|
| `ComfyUI did not start` | read the named log. Often a driver older than CUDA 12.8 needs (570) |
| Out of memory | close other programs on the card, raise `STUDIO_RESERVE_VRAM` in `studio.env` (2 to 4), then smaller: `move size=832x464` |
| Every step is slow and the disk is busy | too little main memory, or the agent's background job is limited to a few GB. The commands use `systemd-run --user --scope` against that; without systemd raise the limit of the container |
| `waiting for gpu-....lock` | another command uses this card, it goes on by itself |
| Windows Defender or a virus scanner holds a file | wait and repeat the step |
| `No local server allowed`, `card is not visible` | the agent's sandbox, see [agents](#agents) |
| `CERTIFICATE_VERIFY_FAILED` on a Mac | the Python of python.org has no certificates yet: run `Install Certificates.command` in its folder under Applications, or start setup with `/usr/bin/python3` |
| Browser does not start | setup prints the missing packages; the snap Chromium of Ubuntu cannot read the project folder |
| `PROBLEM ... no glyph` | take another font for this character |
| Download stops | start the step again, it resumes |
