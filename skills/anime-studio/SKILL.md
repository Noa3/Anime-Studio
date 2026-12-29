---
name: anime-studio
description: Use when making or improving anime. Local kit and craft.
license: MIT
compatibility: Linux, Windows 10 and 11, macOS 14 or newer on Apple chips. Drawing and animating with the local models needs an NVIDIA card. The craft pages need nothing.
metadata:
  author: Noa3
  version: "3.5.0"
  hermes:
    tags: [anime, video, comfyui, anisora, wan, qwen-image-edit, hyperframes, voicevox, ace-step, storyboard, live2d, iki]
    homepage: https://github.com/Noa3/Anime-Studio
    related_skills: [blender-workshop, vtuber-avatar-production, p5js, manim-video, songwriting-and-ai-music]
---

# Anime Studio

From an idea to a finished anime clip with pictures, motion, game graphics, Japanese voices, music and cut, on local models, with one command: `ROOT/anime`. And the craft behind it: timing, light, acting,
sound, and how to repair an anime that does not work yet.

**Read [this machine](references/this-machine.md) first**: it names ROOT, the cards and local rules, which go before the rules here. If the file is missing, the studio is not installed:
[setup](references/setup.md). The craft pages help without it.

- **Windows**: the command is `ROOT/anime.cmd` in PowerShell and cmd, and `ROOT/anime` in Git Bash. Write paths with forward slashes.
- **No NVIDIA card, or a Mac**: `key`, `move`, `musicgen` and See-through are out, so a new rig needs layers drawn by hand. Take drawn or painted pictures of the user (or of a service he chooses) into `ref/` and `plates/`, move them with `camera` and finished rigs,
  bring other footage in with `clip` and `song`. Titles, voices, effects, cut and all checks work. Say this before planning the film. [What works where](references/setup.md#what-works-where)
- **"No local server allowed", or the card is not visible**: your commands run in a sandbox. Ask the user, then run `ROOT/anime` outside of it: [agents](references/setup.md#agents).

## When to Use

- Anime sequence, opening, trailer, music video or gag clip with drawn characters, about 5 to 90 seconds.
- An anime looks wrong, stiff, cheap or "like AI": [improve](references/improve.md), symptom by symptom.
- Questions about storyboard, timing, compositing, lip flaps, hits, subtitles, flashes: [craft](references/craft.md), with sources.
- A list of "AI anime" repositories should be judged: [tool catalogue](references/tool-catalogue.md). Three lists of 20 are checked there, most of it is not needed.
- A figure talks or listens in close-up, over several lines or as a loop: [rigged figures](references/rigged-figures.md), one picture in layers instead of the video model.
- A still, a place or a photo should get a real camera move with depth: [camera](references/pictures-and-motion.md#camera-through-a-still).
- Not for exact 3D acting of a rigged avatar.

## The kit

| Job | Tool | Command |
|---|---|---|
| New figure, background | Z-Image Turbo, 9 steps | `key` (kind still) |
| Same figure in every scene | Qwen-Image-Edit 2511 + Lightning, 4 steps | `key` (kind edit) |
| Change one thing, everything else stays at its pixel | the same model on the full size | `key` (kind [keep](references/pictures-and-motion.md#change-one-thing-and-keep-the-rest)) |
| Motion | AniSora V3.2 (Wan 2.2 trained on anime), 8 steps, 1280x720 | `move` |
| Dialogue, listener, loop from one front view | Iki rig over the layers of See-through (own installation) | `rig` |
| Camera move through a still, near passes far | Depth Anything 3 Mono Large, own renderer | `camera` |
| 16 to 24 fps, 720p to 1080p | RIFE 4.26, Real-ESRGAN animevideov3 | `finish` |
| Titles, HUD, lettering | HyperFrames (canvas to PNG with alpha) | `gfx` |
| Voices | VOICEVOX for Japanese (acted styles, credit line per voice), [other languages](references/voice-music-sound.md#voices-in-other-languages) from another tool | `voices` |
| Music | ACE-Step 1.5 XL turbo | `musicgen`, `sound` |
| Effects, mix, cut | own code in ROOT/tools/studio | `sound`, `cut` |
| Shots from Blender, Manim, p5.js, own songs | ffmpeg | `clip`, `song` |

`ROOT/anime help` lists all commands, `ROOT/anime PROJECT COMMAND help` explains one.

## A project is only plans

`ROOT/anime new NAME` copies a working 6 s miniature film. Rewrite its files, the tools stay untouched:

| File | Holds |
|---|---|
| `PRODUCTION.md` | story, cast with sides and must-nots, colours, licence rules |
| `timeline.json` | tempo, shots in beats, named hits, lines with window, text and subtitles. The only source for times |
| `shots.py` | look of the figures, key picture prompts, motion prompts, camera moves through stills |
| `effects.py` | held drawings (on twos, threes), flashes, shakes, impact frames, light, camera pushes, slashes, per local frame |
| `gfx/gfx.json`, `gfx/<id>.js` | titles, HUD, overlays |
| `rig/rig.json`, `rig/<id>.js` | rigged figures: place and light, acting per frame |
| `acting.py` | voice per role, acting notes per line |
| `score.py` | music prompts, chosen clips, plan in beats, synthesised hits and effects |

`ROOT/anime new EPISODE2 from=EPISODE1` takes over the plans, graphics and the pictures in `ref/` of an own film. Put the picked figures of the first one into `ref/` before.

## Procedure

1. **Idea.** One sentence for the feeling, one picture the viewer remembers. Ask the user only about what changes the film: figures, language, length, publication.
2. **Beat grid.** Tempo with whole frames per beat (24 fps: 120, 144, 160, 180 BPM). Big hits on bar lines (every 4 beats). `anime NAME info` prints the list.
   Write the event and the reads of every shot, then its length ([storyboard](references/craft.md#2-storyboard)).
3. **Contract.** Fill `PRODUCTION.md`. Graphics and sound need no pictures and can go to subagents in parallel. Split the sound (voices, music, effects and mix).
4. **Figures first.** `key only=girl seeds=1,2,3,4`, look at the sheet, `pick girl=2`. A figure that exists already: put its picture into `ref/` and name it in `REF`.
5. **Key pictures.** `key only=s01,s02 seeds=1,2,3`, look, `pick s01=3 s02=1`. Rules: [pictures and motion](references/pictures-and-motion.md).
6. **Motion test** with one calm, one fast and one hero shot before the whole list: `move only=... tag=t1`, `watch raw t1`.
   Calm dialogue close-ups do not need it: decide now which of them come from a [rig](references/rigged-figures.md) and leave those out of `MOVE`.
   The same for places and pauses, where a [camera through the still](references/pictures-and-motion.md#camera-through-a-still) is enough.
7. **All shots** in one background run: `move tag=v1`. Meanwhile cut over the still key pictures: `cut out/rough.mp4` prints STILL ONLY for each missing shot.
8. **Finish**: `watch pairs v1` shows every shot at a glance, then `finish v1`, repeats of weak shots with another tag: `move only=s08 tag=v2 seed=2`, `finish v2 s08`.
9. **Graphics** ([HyperFrames](references/game-graphics-hyperframes.md)) and **sound** ([voices, music, mix](references/voice-music-sound.md)).
10. **Timing and light in the cut**, not in the model: `HOLD` puts drawings on twos, `grade` ties figure and background together, then impact frame, flash, shake, light ring, push, slash.
    All in `effects.py`, reasons in [craft](references/craft.md#3-timing-of-the-drawings).
11. **Watch it.** `cut out/film.mp4`, `watch out/film.mp4`, look at every sheet and at single frames of faces and hands (`cut x stills=DIR@120,300`), `measure out/film.mp4`. Redo what is weak, in the order of [improve](references/improve.md).
    Let a subagent that did not work on the film look first, and choose between two takes with [`watch blind`](references/improve.md#which-take-is-better).
12. **Deliver** the MP4 and a picture overview in the reply, credit lines in `out/CREDITS.txt`, and say what was only measured and not heard.

GPU commands (`key`, `move`, `musicgen`, `finish`, and `camera` for a minute or two) run for minutes to hours, longer than your shell tool may wait: start them in the background and work on something else. The log is
`ROOT/work/NAME/jobs_*.log` and ends with `ALL DONE n of n`.

## Pitfalls

- The full 30-step edit is not better than the 4-step one: it lost a hand and took 13 times as long. Spend the time on seeds.
- Similes become objects. "A blade as thick as a house" drew a house. Describe size by what it covers in the picture.
- A full-figure reference in an extreme close-up makes the model paste the whole figure into the face. Give it a crop and ask to redraw it.
- Text in generated pictures and videos is garbage, and another video model does not change that. All writing comes from `gfx`, also over a finished shot.
- A HUD bar centred at the top covers every face, because heads sit in the upper fifth of battle shots. Small, into a corner. Look at each overlay over the real picture:
  `gfx look s03`.
- Sliding halves, shakes and pushes need reserve around the picture. Mirrored borders duplicated horns and moon; the functions in `cutfx.py` scale up first.
- Burnt-in subtitles collide with lettering: give those lines a corner in `SUBPOS`, and deliver a clean version with switchable subtitles as well.
- The video model turns stylised eyes back into normal ones. Say "eyes stay closed all the time" and plan a second seed.
- It also writes tiny fake subtitles at the lower edge. Push in with the upper edge fixed (`push(im, 1.06, 960, 0)`).
- Use the best part of a shot, not its start: `SPAN` maps raw frames to film frames, so that a snap or explosion lands on its beat.
- `HOLD` on a shot in which the model moves the camera makes the background stutter. Static camera in the prompt, movement in `extra`.
- `para` from the side of the light turns moon and lamps grey. Shade the opposite side.
- White flash plus inverting impact frames on several hits in a row is over the limit for photosensitive viewers. `flash out/film.mp4` counts them.
- Interpolating the finished film to 48 or 60 fps destroys its timing. Repeat frames if somebody insists on the number.
- `SKIP`, `SPAN` and `HOLD` were made for footage of the video model. On a shot from `camera`, `rig` or `clip` a leftover `SKIP` cuts off the start and freezes the end. The commands print a NOTE.
- `camera` without a `plate` smears beside the figure above about 60 pixels of travel. The picture without the figure is one edit of 8 s.
- `minterpolate` of ffmpeg draws double, half transparent edges in fast anime. RIFE, on raw footage, shot by shot.
- A rig is one drawing. Build it with `turn=28 nod=18 body=10`, otherwise the head only slides. Turns up to 20 degrees, no hands, and not three such shots in a row, otherwise the film looks like a game dialogue.
- Never edit a shell script that is running or waiting: bash reads on at the old position. Stop it, change it, start it again.
- Two processes on one card: the second ran out of memory. The commands hold a lock per card; do not start `studio.py` or `upscale.py` around them.
- Check the licence of the WEIGHTS, not of the repository. HunyuanVideo (therefore FramePack too) gives no rights in the EU, the UK and South Korea, MiniMax H3 also none in the USA.
  With H3 this holds for the finished film too: made in an allowed country, it still may not be shown in the others, so it is not for a worldwide channel without permission from MiniMax.
- A Japanese engine reads English with a strong accent. The voice has to be native in the language of the line; let the user choose from samples first.
- No voice of a real person, no imitation of an existing game, song or character.

## Verification

- `cut` prints no line `STILL ONLY`, `GRAPHICS n of m` or `NO SOUND`; `gfx` prints no `PROBLEM`; `measure` ends with `PROBLEMS: 0` or every problem is explained to the user.
- Every shot looked at over time; the identity list of `PRODUCTION.md` checked on large crops (sides, ornaments, must-nots).
- Planned stops and silences proven with `look beats`, not assumed.
- Sources and credit lines listed: [licences](references/licences.md).
