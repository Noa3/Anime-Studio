# How anime is made to work

What professional anime does and how to get it in this studio. Read it before the timeline is written. If something already looks wrong, start with
[improve](improve.md). Numbers with a letter in brackets come from the sources at the end; the rest is experience from films made with this kit.

## 1. Length and structure

- One film says one thing. Write it as one sentence and drop what does not serve it. For 1 to 3 minutes: hook, development, turn, payoff. Show the figure and the question within the
  first 5 seconds, put the turn right before the payoff, let the last picture stand a little longer [A].
- TV episode: about 24 minutes without advertising, often cold open, opening 1:30, part A about 10 min, eyecatch, part B about 10 min, ending 1:30, preview 0:30. Part A ends on a small
  peak, part B on a pull into the next episode [B].
- Such an episode has about 300 shots in 20 minutes, so 4 s on average; action goes to 350 to 400, dialogue pieces below 250 [C]. Toei directs its series towards at most 3500 drawings
  per episode [D]. Anime is therefore the art of choosing where the movement goes. Spend it on two or three shots and let the others be good drawings.

## 2. Storyboard

- For every shot write the **event** (what is different at the end) and the **reads**: what the viewer has to understand, in order. One read at a time, each with time to be found, understood
  and felt. The reads set the length of the shot, not the other way round. This is the most useful rule in Claude Animation Base [E], and it holds for generated footage too.
- Fast action, slow meaning. A blow may take 3 frames, the face after it needs a second.
- Vary size and length: wide shots need longer, close-ups read quickly. Shorter shots towards the peak, a long one after it. List the lengths; three equal ones in a row are a warning.
- Keep the line between two people. A stays left, B stays right. Cross it only with a visible camera move or a neutral shot in between [F]. Image models do not know this rule: write the side
  and the direction of the eyes into every prompt.
- Show who listens, not only who speaks. The reaction tells the audience what the event means [G], and a listener needs no mouth movement.
- Shots without people (sky, wires, a cup) carry time and mood, cost one still and hide a change of place.
- Rhyme the last picture with the first one: same place, something changed.

## 3. Timing of the drawings

- Film runs at 24 frames. A drawing stays for 1, 2 or 3 of them: on ones, twos (12 drawings a second), threes (8). Japanese TV work is mostly on threes, with twos and ones where movement is the
  attraction. Camera and moving backgrounds run on ones, otherwise they stutter [H].
- Changing the rate inside a shot is a tool of expression. Hold the drawing at the moment of impact and the pain reads better and the blow feels harder [I].
- Spacing makes weight: drawings close together are slow, far apart fast. Gather before the move, few drawings in it, gather again at the stop. Even spacing looks like a machine [J].
- Video models give a new picture in every frame with even spacing. That is much of what looks "generated". In this studio:

  | Wanted | `effects.py` |
  |---|---|
  | whole shot on twos or threes | `HOLD = {"s01": 2}` |
  | freeze 4 frames on the hit, then twos | `HOLD = {"s03": [(0, 4, 4), (4, 54, 2)]}` |
  | ones for the fast part only | `HOLD = {"s05": [(0, 20, 3), (30, 60, 2)]}` |

  Camera (`push`, `SHAKE`), light and graphics still run on ones, like on an animation stand. **Use it only on shots whose camera stands still in the footage.** A pan that the
  model itself made would stutter: ask for "static camera" and move the camera in `extra`.
- Do not interpolate finished anime to 48 or 60 fps. Between two equal drawings there is no movement, so it goes hold, jump, hold; smears and mouths turn to mush; the timing is lost [K]. If a
  platform or a client wants 48 fps, repeat frames. RIFE in `finish` is something else: it brings raw 16 fps footage to the 24 of the film before the timing is set.
- For raw footage take RIFE and not `minterpolate` of ffmpeg. Test with 66 frames of our own AniSora shots, every second one left out and drawn again: RIFE 4.26 was closer to the true frame in all 66 by LPIPS, a measure
  of visible difference (0.038 against 0.046). In a fast dive RIFE kept 91 % of the line strength, `minterpolate` 74 %, with double, half transparent hair. Pixel measures say the opposite: SSIM puts `minterpolate` slightly ahead (0.75 against 0.74) and, on
  average, a plain blend of two frames ahead of both, because blur costs them little. So look at the frames.
  Interpolate shot by shot, never across a cut.

## 4. Acting

- Eyes first, then head, then body. Hair, cloth and ears follow and settle last. Never move everything together, never both arms the same way.
- Small move against the direction before a big one. A blink on a turn of the head. Breath in a still figure.
- Japanese mouths are drawn before the voice is recorded: closed, half, open, in mixed order, on threes [L]. Exact phonemes are not expected and look foreign. Options, from cheap to costly:
  1. Avoid it: back of the head, listener, wide shot, hand over the mouth, voice over a landscape. TV does it all the time.
  2. "She speaks" in the motion prompt, `HOLD` 2 or 3. Good enough below half of the picture height.
  3. A [rigged figure](rigged-figures.md): three mouths, changed on threes by the loudness of the line, eyes and head as you write them. The best way for several lines in close-up.
  4. InfiniteTalk (Apache-2.0, in ComfyUI) from picture and voice. In a published test on anime it opened the mouth on the stressed syllables with clean lines, but only with the official template
     (guidance 1, turbo LoRA, 6 steps); without guidance at full steps the mouth stayed shut. Wan 2.2 S2V kept the picture but drew a heavy, realistic mouth [M]. Documented, not run here.
- A pause before an answer is acting. Length changes its meaning. Keep a blink or some hair moving so that it does not look like a stopped player.

## 5. Hits

- Order: anticipation, contact, freeze, aftermath. Flash and impact frame lie **on** the contact frame, never before it; the sound on the same frame or one later [N].
- Impact frame: 2 to 4 frames, black and white or few colours. Rule of thumb: once in ten seconds of action [N]. If every blow flashes, the last one has nothing left.
- The biggest blow may be shown up to three times from different sides, 0.5 to 1 s each [N].
- One frame of smear or a speed line layer replaces three clean drawings. Video models rarely draw them: use `LINES`, `IMPACT`, `slash`.
- Silence right before the hit makes it bigger than any layer of sound: `SILENCE` in `score.py`.

## 6. Colour and light

- Decide the colours per scene before the first picture: time of day, one main colour, one accent that belongs to the hero. Figures need their own evening and night colours; day colours on a night
  background look cut out [O]. Put it into every prompt ("blue moonlight, her coat dark blue").
- Look at every key picture in black and white. The figure must separate from the background by brightness, colour alone is not enough [P].
- Two-tone shading: one base, one shadow, sharp edge. Soft airbrushed gradients on skin and hair look like generated illustration, not like a TV frame.
- Compositing (撮影, *satsuei*) turns the parts into one picture: glow, haze, filters, depth. In this studio it is `grade` in `effects.py`:

  | Effect | Call | Use |
  |---|---|---|
  | Diffusion | `diffusion(im, 0.35)` | light areas bloom, lines stay. Damp air, memory, night. 0.2 to 0.5 |
  | Para | `para(im, (28, 34, 92), 0.45, angle=90)` | colour film over one side. Darken the side **away from the light**: from above it turned a white moon grey |
  | Light para | `para(im, (255, 214, 150), 0.3, angle=-45, mode="light")` | sun from the upper right |
  | Glow | `ring`, `beam`, `light` | things that shine: magic, lamps, eyes. Do not ask the picture model for it |
  | Grain | `grain(im, f, 4)` | last, hides colour bands in flat dark skies; costs bit rate |

- The same recipe in all shots of a scene. Too much makes the picture muddy and hides the drawing [Q].
- Postcard memory: at the emotional peak the picture freezes into a painting (Osamu Dezaki's trademark [R]). Key picture, then the edit model: "repaint as a pastel drawing with visible strokes, same
  pose". Once per film.
- Depth from a still: at least three layers, the near one moves fastest, constant ratio [S]. [`camera`](pictures-and-motion.md#camera-through-a-still) does it with the depth of every pixel.

## 7. Sound

- Music leaves room for speech; the ear forgives a weak drawing sooner than a line it cannot understand.
- Small sounds make drawings real: cloth, steps, a cup, breath. One per movement that the viewer should believe.
- Never complete digital silence inside a scene: it seems like a fault. Leave a little room tone [T]. An exact stop of the music before a hit is fine.
- Cut on the beat for the big moments only. If every cut lies on a beat, the film ticks like a clock.

## 8. Subtitles and formats

- Switchable track beside a clean picture. English about 160 to 180 words per minute; Japanese at most 13 characters per line, two lines, about 4 characters a second; every subtitle 5/6 to 7 s [U].
- Vertical 9:16 is a storyboard of its own, not a crop. One figure, large; right edge and lower part stay free for the buttons of the app [V].
- Review drafts: small, with the shot id in the picture, so that "s08 is too slow" is clear. Never in the delivered film.

## 9. Flashes can hurt people

- In 1997 a flashing scene in a Japanese TV anime sent hundreds of children to hospital; guidelines followed. The common limit: not more than three flashes in one second over a large part of the picture, special
  care with saturated red, no stripes or spirals that fill the screen [W].
- Anime editing runs into it easily: one hit with a white flash and an impact frame that inverts is still fine, several of them within one second are over the limit.
- `anime NAME flash FILM.mp4` counts them, `measure` includes it. It found six passages in the first film made with this kit. Remedies: fewer flashes, lower strength (`0.4`), one long fade instead of three
  short ones, smaller area, dark red instead of pure red.
- It is a screening. Broadcasters ask for a certified test.

## 10. Publishing

- YouTube asks for the disclosure of realistic generated content, and of generated **music that is the main focus** of a video. Drawn, clearly unrealistic pictures are not on that list, but labels may still
  appear [X]. A music video with a generated song therefore needs the "AI use" setting. Read the page again before each upload.
- Keep a list per film: model, licence, seed, voice credit, fonts. See [licences](licences.md).

## Sources

Read on 2026-12-25. Blogs and studio notes are experience, not measurement.

A [fantasist a-08](https://fantasist.org/anime-techniques/a-08/) · B [a-07](https://fantasist.org/anime-techniques/a-07/) · C [storyboard artist Hakata](http://www.anilec.net/2021/06/2.html) ·
D [Japanese Journal of Animation Studies 17-1](https://www.jstage.jst.go.jp/article/jjas/17/1/17_25/_article/-char/en) ·
E [Claude Animation Base guide](https://github.com/JohnHeibel/ClaudeAnimationBase/blob/0ac8bf2b3194/ANIMATION_GUIDE.md), MIT · F [c-10](https://fantasist.org/anime-techniques/c-10/) ·
G [h-02](https://fantasist.org/anime-techniques/h-02/) · H [d-03](https://fantasist.org/anime-techniques/d-03/) ·
I [Wave Motion Cannon, framerate modulation](https://wavemotioncannon.com/2016/12/31/an-introduction-to-framerate-modulation/) · J [d-02](https://fantasist.org/anime-techniques/d-02/) ·
K [FrameFlo, anime in 60 fps](https://frameflo.app/en/guides/anime-60fps) · L [director Sunao Katabuchi, column 23](http://style.fm/as/05_column/katabuchi/katabuchi_023.shtml) ·
M [Alan Kent, anime lip sync tests](https://ordinaryanimator.com/blog/anime-lipsync-approaches) · N [Slopcannon wiki, impact frames](https://slop.cc/wiki/impact-frames-and-smears) ·
O [f-03](https://fantasist.org/anime-techniques/f-03/) · P [f-06](https://fantasist.org/anime-techniques/f-06/) · Q [e-01](https://fantasist.org/anime-techniques/e-01/),
[e-08](https://fantasist.org/anime-techniques/e-08/) · R [e-06](https://fantasist.org/anime-techniques/e-06/), [portrait of Dezaki](https://sakugaart.com/en/osamu-dezaki-portrait) ·
S [b-10](https://fantasist.org/anime-techniques/b-10/) · T [g-04](https://fantasist.org/anime-techniques/g-04/) · U [j-03](https://fantasist.org/anime-techniques/j-03/), which quotes Netflix and BBC ·
V [j-02](https://fantasist.org/anime-techniques/j-02/) · W [j-04](https://fantasist.org/anime-techniques/j-04/), [WCAG 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html),
[ITU-R BT.1702-3](https://www.itu.int/dms_pubrec/itu-r/rec/bt/R-REC-BT.1702-3-202311-I!!PDF-E.pdf) · X [YouTube help](https://support.google.com/youtube/answer/14328491?hl=en)

More to read: [Sakuga Blog](https://blog.sakugabooru.com/) with glossary and staff interviews, for example the
[colour and photography team of A Silent Voice](https://blog.sakugabooru.com/2020/04/30/koe-no-katachi-a-silent-voice-staff-roundtable-aesthetics-team); [fantasist](https://fantasist.org/anime-techniques/), a
Japanese catalogue of techniques; [T-light on layers](https://shinobicreative.com/en/blogs/animator-guidance-blogs/what-is-t-lightt%E5%85%89-effects-understanding-t-light-effects-in-japanese-animation.html).
