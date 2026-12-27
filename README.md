# Anime Studio

Make short anime films on your own computer: an AI agent plans the shots, local models draw and animate them, and one command cuts everything to the beat of the music.

![A courier with white hair and a red scarf looks over a city at night, frame from the example film](docs/night-courier.jpg)

*One frame of the small example film whose plans come with the kit. Drawn, animated and lit by the tools below.*

It is a skill for [Hermes Agent](https://hermes-agent.nousresearch.com/docs) plus the programs it uses. The skill also teaches the craft: timing, storyboard, light, acting, hits and sound, and what to change
when an anime looks "like AI". Those pages are useful without installing anything:

- [How anime is made to work](skills/anime-studio/references/craft.md)
- [Make an existing anime better](skills/anime-studio/references/improve.md): symptom, cause, remedy
- [Rigged figures](skills/anime-studio/references/rigged-figures.md): let one drawing talk, listen and blink, for dialogue scenes
- [Camera through a still](skills/anime-studio/references/pictures-and-motion.md#camera-through-a-still): one picture, and the roof passes the city while the moon stands still
- [Tool catalogue](skills/anime-studio/references/tool-catalogue.md): two viral "20 free repos" lists, checked one by one

## What you need

- Linux x86_64, or Windows 10 and 11 (tested on 11, see [setup](skills/anime-studio/references/setup.md#windows))
- An NVIDIA card for pictures, motion and music. Tested with an RTX 5090. With only 5 GB free on it pictures and music still worked, slower. Graphics, voices, finished rigs, sound and cut need no card
- About 160 GB of free disk space, 105 GB of it for the models
- Python 3.9 or newer and Git

## Install

1. Get the files.

       git clone https://github.com/Noa3/Anime-Studio
       cd Anime-Studio

2. See what is missing. This changes nothing.

       python3 setup.py check

3. Install into a folder of your choice. Nothing is installed system-wide. If you already have ComfyUI models, name their folder and they are not downloaded again.

       python3 setup.py all --root ~/AnimeStudio --hermes-home ~/.hermes --link ~/ComfyUI/models

   On Windows write `setup.cmd` instead of `python3 setup.py`.

4. Start a new chat with your agent and say what you want to see, for example: *"Make a 20 second anime opening about a courier who delivers the last letter to the moon."*

Only the skill, without the programs: `hermes skills install Noa3/Anime-Studio/skills/anime-studio`

## Without an agent

    ~/AnimeStudio/anime new night          # a small working film, about 6 seconds, as a start
    ~/AnimeStudio/anime night info         # the beat grid
    ~/AnimeStudio/anime night key seeds=1,2,3
    ~/AnimeStudio/anime help               # everything else

## Questions

**What does the work?** Z-Image Turbo and Qwen-Image-Edit draw, AniSora V3.2 animates, VOICEVOX speaks Japanese, ACE-Step makes the music, HyperFrames draws titles, Iki moves talking figures, Depth Anything 3 tells the camera what is near and far, FFmpeg writes the film. ComfyUI runs the models.

**May I publish my film?** The models in the kit allow it. Every VOICEVOX voice has its own terms and wants a credit line. Details: [licences](skills/anime-studio/references/licences.md).

**Can it make a whole episode?** It was made for 5 to 90 seconds. A 54 second film with 30 shots needed about an hour of pure motion rendering on an RTX 5090.

**Is my film safe for people with photosensitive epilepsy?** `anime NAME flash FILM.mp4` counts dangerous flashes. It is a screening and does not replace a certified test.

**How do I uninstall it?** Delete the studio folder and the skill folder `anime-studio`.

## Working on the kit

`python tests/test_studio.py` with the Python of the installed studio (`ROOT/venv/tools`) checks the flash counter, the light effects, the held drawings, the camera through a still and the rigged figures. `setup.py test --root ROOT --quick` makes a film
without a graphics card, without `--quick` it also tries every model.

## Licence

The code and the texts are [MIT](LICENSE). Programs, fonts and models are not in this repository; `setup.py` loads them from their official sources, and `models.json` names the licence of each model.
