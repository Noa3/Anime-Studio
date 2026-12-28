# Make an existing anime better

For a finished or half-finished film, own or generated elsewhere. Watch first, then repair the biggest fault, not the easiest one.

## Order

1. **Story and reads.** Watch the contact sheet without sound. Can somebody tell what happens? If not, no better model helps: cut, reorder, add a reaction shot. One gag carries a short, not an episode: change the format instead of stretching it.
2. **Who is it?** Same face, hair, sides and clothes in all shots. A figure that changes ruins more than bad motion.
3. **Timing.** Lengths, holds, pauses. Costs nothing, `timeline.json` and `effects.py`.
4. **Light and colour** per scene, `grade`.
5. **Sound**: understandable lines, room tone, small sounds, silence before the peak.
6. **Single shots** again with new seeds, only those that still disturb.
7. **Sharpness** last. An upscaler makes a wrong hand sharper.

`watch FILM.mp4` for the sheets, `watch pairs TAG` for all raw shots at a glance, `measure FILM.mp4` for numbers, `flash FILM.mp4` for flashes. For a film from elsewhere: `new NAME`, then `clip SHOT FILE at=SECONDS` for each shot.

## Symptoms

| What disturbs | Usual cause | Remedy |
|---|---|---|
| "Looks like AI", swims, too smooth | new picture in every frame, even spacing | `HOLD` 2 or 3 on shots with a static camera; ones only for fast parts; [timing](craft.md#3-timing-of-the-drawings) |
| Everything moves a little, nothing matters | no event, motion prompt lists five things | one movement of the figure and one of the camera per shot; the rest stands |
| Figure changes from shot to shot | description written anew each time | one fixed paragraph per figure, word for word in every prompt, and the same picture as image 1 |
| Second copy of the figure, extra animal | it is already in the key picture | count people in the key picture before `move`; redraw instead of repairing |
| Fingers melt | few-step sampling, small hands | hide or crop the hand; key picture with a clear hand; for a hero shot Wan 2.2 without speed LoRA, 20 steps. See "Hands" |
| Object turns round or changes into another | unclear in the key picture | repair the key picture; a new seed alone did not help |
| Figure leaves the picture | not forbidden | say where it stays **and** change the seed |
| Picture burns out to white | light, fire and magic grow | "constant brightness, no flash, no blown highlights" in the motion prompt |
| Colours jump between shots | every shot graded alone | one `grade` recipe per scene; compare frames side by side |
| Figure looks pasted in | brightness or colour of figure and background do not fit | name the light in the prompt for both; `para` over both; `diffusion` 0.2 to 0.35 |
| Figure disappears in the background | same brightness | check in black and white; darken or blur the background |
| Plastic skin, airbrush | illustration look instead of TV frame | "flat two-tone cel shading, hard shadow edge, thin dark lines"; no "masterpiece", no "highly detailed" |
| Blow without force | no anticipation, no freeze, flash too early | 3 to 6 frames of gathering, contact, freeze of 2 to 4 frames, shake, silence before it |
| Tiring | flash and shake on everything, all shots short | halve the effects; one long shot after the peak; `flash` |
| Mouth is wrong | realistic lip sync on three lines of a mouth | [acting](craft.md#4-acting): avoid, simplify, [rig](rigged-figures.md) for close-ups, then InfiniteTalk |
| Face swims in a calm close-up | the video model redraws it in every frame | [rig](rigged-figures.md) the figure: the drawing stays, only its parts move |
| Talking figure looks like a puppet | everything moves at once, on ones, blinks without reason | eyes first, then head, then body; `HOLD` 3; cut to the listener |
| Slide show, "zoom into a picture" | everything grows alike, no depth | [`camera`](pictures-and-motion.md#camera-through-a-still) with a plate, and something that moves by itself |
| Double, half transparent edges in fast motion | frames blended or made by `minterpolate` | RIFE on the raw footage, [timing](craft.md#3-timing-of-the-drawings) |
| Seems to stop | complete still without a reason | blink, hair, dust, slow push. A freeze is fine if something led to it |
| Bands in the sky | 8 bit, dark, flat | `grain(im, f, 4)` last |
| Jerks at 48 or 60 fps | interpolation over held drawings | go back to 24 |
| Words nobody understands | music in the same range | `measure`: clearness below 4 dB; lower the music there |
| Garbage text | drawn by the picture model | remove it, write it with `gfx` |

## Many picture errors at once

Do not go through the film clip by clip. `watch pairs TAG` puts the key picture of every shot beside the frame 1.2 s later: what was planned, and what the motion made of it. Sort first, then repair only the shots concerned.

| On the sheet | Usual cause | Remedy |
|---|---|---|
| Wrong already in the key picture | picture model | redraw the key picture, no seed of the motion repairs it |
| Extra limbs or faces in empty space | the model fills what nobody described | calmer composition, static camera, second seed |
| Double contours on moving edges | too few steps, or `minterpolate` | RIFE; the slow way under "Hands" for the shot that matters |
| Mush in the dark | shadow detail lost in few steps | brighter key picture, darken it later with `grade` |
| The same wrong thing with every seed | the words | change the prompt, not the seed |

Experience from a series made with AniSora and Wan 2.2, not a measurement.

## Which take is better

1. Fresh eyes first: a subagent that did not work on the film gets only the sheets and the question what looks broken or generated. It names the worst fault, with shot and place.
2. Repair that one.
3. `watch blind v1 v2 s08` shows both takes as A and B in random order. Decide, write down why, and only then read `blind.json`. The new take stays only if it wins: later is not better.
4. Two rounds, then deliver and say what is still weak.

Five pictures of a shot show faults in the drawing, not flicker. The user can also draw on a frame (`cut x stills=DIR@120` writes it): what is not marked stays as it was. The method comes from
[a guide by Anthropic](https://x.com/addyosmani/status/2135271682311168394), where it improved a 3D scene.

## Hands

A [published test](https://localailab.info/2026/12/06/ai-anime-fingers-wan22-14b-quality/) with Wan 2.2 14B at 832x480 compared the 4-step LoRA with 20 full steps (guidance 3.5, shift 8). With the LoRA
fingers melted, also at 1280x720. With 20 steps they held in four of four hand shots, for 741 s instead of 113 s a shot on an RTX 4070 Ti. Not repeated here. AniSora V3.2 in this kit also works with few steps
(8), so plan two seeds for each shot with hands and keep the slow way for the one that matters.

## Where an hour is best spent

| Hour | On | Why |
|---|---|---|
| 1st | storyboard, reads, lengths | decides everything, needs no graphics card |
| 2nd | the hero's reference picture | every shot inherits its faults |
| 3rd | three seeds per key picture | seconds each; motion takes minutes and cannot rescue a bad start |
| 4th | sound and pauses | half of the effect |
| 5th | two hero shots in motion | that is what people remember |

A still with a good camera move, wind and sound beats a full motion shot that swims.

## Before calling it done

- [ ] Sheet understood by somebody who does not know the story
- [ ] Figures checked on crops: sides, ornaments, eyes, number of fingers in every close-up
- [ ] No three equal lengths in a row; at least one real pause
- [ ] Black and white check of the key pictures
- [ ] `measure` without PROBLEM, or each one explained
- [ ] Once on a phone, once without sound, once only listening. An agent cannot do this: ask the user and say so
