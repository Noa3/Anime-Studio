# Rigged figures: talking and listening without the video model

One front view is cut into layers, and rules move the layers: eyes, lids, brows, mouth, head, breath, hair. That is the method of Live2D. The command is `anime PROJECT rig`, the rigger behind it is
[Iki](https://github.com/zeikar/iki) (MIT). The idea to direct such a figure like an actor comes from [Kanadeus](https://github.com/Linaqruf/kanadeus), see the end of this page.

## Which shots

| Take the rig | Take the video model (`move`) |
|---|---|
| dialogue in close-up or bust, above all several lines of the same figure | action, walking, falling, fighting |
| the listener: looks, blinks, understands | hands that do something, props, two figures that touch |
| a narrator, a host, a singer in a music video who comes back again and again | turns beyond about 20 degrees, profile, back of the head |
| gag with a hard change of expression | strong wind, water, cloth as the main thing |
| a loop: title screen, eyecatch, waiting picture, dialogue portrait of a game | moving camera around the figure |

What speaks for it: the lines stand still, the face is the same in every frame, the mouth hits the voice, every eye movement lands on its frame, and a change costs seconds instead of a new seed. A rig is
built once per figure, clothes and view, and after that no graphics card is needed. What speaks against it: it is one drawing. With `turn` the head turns as a round
body, but nothing new comes into sight behind the cheek. Shots longer than about
5 s without a cut, or three rig shots in a row, show that. Mix it with reaction shots, details and one real motion shot.

## From a picture to a shot

1. **Front view.** An edit of the figure (`shots.py`, kind `edit`), three or four seeds. This wording worked:

       "Portrait from the chest up, exactly front view, straight symmetric head, she looks straight at the viewer, both eyes open and completely visible, no hair in front of the eyes, mouth closed,
       neutral calm face, arms down. The head is large and fills half of the picture height, a little space above the hair. Completely flat plain light grey background, one single color, no gradient, no shadow."

   Take the most symmetric one. A head that is turned a little already will look wrong on one side. Hair should not touch the upper edge.
   A new figure from Z-Image becomes finer when the edit model draws it once more: "Redraw the woman from image 1 ... Same person, same hairstyle and clothes. Finer line art, ..." plus the wording above.
2. **Open mouth**, an edit of the picked picture: `"Change only the mouth of the woman: she talks quietly, her small mouth is slightly open, about as wide as her closed mouth, dark red inside with a thin dark
   outline, a hint of pink tongue, no teeth. The chin and the jaw stay where they are. Keep everything else exactly the same."` Without "quietly" and "small" she shouts. The edit always changes the rest a
   little too, therefore `rig` takes only the mouth out of it.
   Kind [`keep`](pictures-and-motion.md#change-one-thing-and-keep-the-rest) holds the rest at its place.
   **Without hair**, worth it for long hair in front of the clothes: a third picture of kind `keep`, `"Remove all of the hair of this woman, also the locks in front of the shoulders and behind the back. She is now completely bald with a
   smooth clean skull and both ears visible. Paint the neck, the collar and the shoulders complete where the hair covered them. Keep the face, the pose, the clothes, the place and the size exactly the same."` It shows the real clothes behind the
   locks; without it `rig build` stretches the visible edge into the gap.
3. **Same square out of all**: `rig crop ref/girl_sq.png work/NAME/key/bust.png x=372` and the same `x` for the talking and the bald picture.
   For tight close-ups add `up=2` to all of them: visible lines then come from the enlarged picture. See-through still gets the small one.
4. **Layers** with See-through (below). It paints what hair and lids hide, which is the part nobody can cut out of a finished picture.
5. **Build**: `rig build girl ref/girl_sq.png LAYERS talk=ref/talk_sq.png bald=ref/bald_sq.png turn=28 nod=18 body=10`. `turn`, `nod` and `body` are the degrees of a real rotation at full deflection
   ([below](#head-that-turns-instead-of-sliding)); leave them out and the head slides as before. It writes `rig/girl.iki` and a sheet with nine turns, lids, smile and mouths on dark and light. Look at the sheet before anything
   else, list below.
6. **Shot** in `rig/rig.json` (figure, background, size, place, light) and the acting in `rig/SHOT.js`. `anime PROJECT rig help` has every field, `rig/s03.js` of the template is a small example.
   Voices first (`voices`), the mouth is read from their loudness. Leave the shot out of `MOVE`: `rig` and `finish` write into the same folder, the last one wins.
7. `rig SHOT`, then `cut` as always. `grade`, `push`, `SHAKE`, graphics and `HOLD` work on it like on any other shot. Take it out of `SKIP` and `SPAN` in `effects.py`.

`HOLD` on 3 with `step` 3, or on 2 with `step` 4, gives the look of single drawings and keeps mouth and picture together. On ones it looks like a game portrait. Choose one per film.

## Acting in rules

`act(f, s)` gives the values of frame `f`. What it does not name goes on by itself: breath, small glances, blinks, hair springs. Name the lids if the blink is part of the acting.

    export function act(f, s) {
      const look = s.ease(f, 14, 17), turn = s.ease(f, 19, 32), lid = s.blink(f, 18)
      return { EyeBallX: 0.85 * look, AngleX: 17 * turn, AngleZ: 4 * turn, EyeLOpen: lid, EyeROpen: lid, MouthOpenY: s.mouth[f] }
    }

- Order: something happens, the **eyes** go there in 2 to 4 frames, the **head** follows 2 to 5 frames later and takes 10 to 14, body and hair come last. Then a pause, then the answer. Moving all at once is what makes
  a puppet.
- A blink has a reason: turn of the head, a new thought, the end of a line. `s.blink` shuts in two frames and opens in four. No blink in a stare that should be felt.
- Two signs per emotion, for example brows **and** a corner of the mouth, so that it reads through the fringe. A smile pushes the lids up: `EyeLSmile` with `EyeLOpen` 0 is the happy closed eye.
- `AngleZ` (tilt) makes a figure friendly or doubtful, more than `AngleX`. A small nod on the stressed word sells the line.
- `AngleX` up to 20, `AngleY` up to 15. The number is a control value, not a measured angle: 30 is full deflection, which `turn=28` makes 28 degrees. Without `turn` the far cheek and the neck show beyond that how it is made.
- The mouth has three drawings, each stays for `step` frames, an open one at most twice in a row. That is the custom of TV anime ([acting](craft.md#4-acting)), not a phoneme sync.
- Ready expressions (`expression: "smile"`: laugh, wink, angry, sad, surprised, nervous, relieved, smug, unimpressed) and motions (`motion: "Nod"`: Shake, Tilt, Flinch, Bounce, Droop, Giggle, Bow, TurnAway) are good for a test
  and for gags. Own values act better.

## Head that turns instead of sliding

`turn`, `nod` and `body` give Iki a plan: head and chest become round bodies and the layers are projected from them. Iki has had all three since editor 0.53 (`@ikijs/mcp` 0.57); `rig` uses it since 3.5.

- Start with `turn=28 nod=18 body=10`. `turn` goes from 0 to 45, `nod` to 30 and only together with `turn`, `body` to 15.
- Compared on the three figures below, old and new from the same layers at `AngleX` -30 and 30: far eye and mouth get narrower, the nose moves ahead of the face, and the eyes of the man stay behind his glasses. The slide lost them there.
- Weak spot: at full deflection a notch opened below the near ear of the woman with long hair, beside her earring. Stay within 20 as before; for more, look at `rig look NAME` and at the frames first.
- The file grows by about half to three quarters (610 to 889 KB, 910 to 1561 KB).
- A rig built before keeps its slide. Build it again from the same layers to change that; the acting files stay as they are.

## Look at the sheet for

| Fault | Cause | Remedy |
|---|---|---|
| line of the lid stays on the skin when the eye shuts | the face layer still holds the drawn lash | `rig` takes the painted skin of See-through around the eyes; in own layers paint clean skin there |
| gap between chin and collar on a nod | nothing painted behind the chin | smaller `AngleY`, or paint the neck further up |
| light rim around the figure on a dark background | rest of the old background | flat background in step 1; never white behind white hair |
| second contour beside hair or cheek | the same line in two layers | erase it in the rear layer |
| glasses, earrings or goggles stay behind | the part lies in the wrong layer | move it into `front hair` or `face`. Round glasses: build with `turn=28`; without it `AngleX` up to 12, beyond that the eyes slide inside them |
| grey or light gaps in dark hair | See-through painted the hair behind the head in a wrong colour | `rig build` notices it, says so, and takes the hair from the picture. Works when the hair has another colour than the clothes |
| light piece between two locks | background that shines through | `rig build` removes it if it is surrounded by hair; otherwise paint it out in the picture |
| stretched stripes on collar or shoulder when the hair swings | clothes behind the hair are guessed | `bald=` with a picture without hair, same crop |
| notch below the ear at a wide turn | the jaw ends where the ear layer begins | smaller `AngleX`, or `turn=20` |
| a hole in light clothes | clothes as grey as the background | another background colour in step 1 |
| mouth sits too low or jumps | mouth layer with specks, or the talking picture was cropped at another place | `rig` removes specks; same `x` for both crops |
| figure looks pasted in | light does not fit | `tint` in `rig.json`, `para` and `diffusion` over both, blur the background |

Then look at the blink and at the line frame by frame, and once at full speed. Single frames do not show a jump.

## Layers with See-through

[See-through](https://github.com/shitagaki-lab/see-through) (code Apache-2.0, weights OpenRAIL++-M: commercial use allowed, a list of forbidden uses) is not installed by `setup.py`. It needs an NVIDIA card with about 10 GB and
14 GB on the disk. Into a folder of its own, as tested with commit `fc4440d`:

    git clone https://github.com/shitagaki-lab/see-through && cd see-through && ln -s common/assets assets
    uv venv --python 3.12 .venv && source .venv/bin/activate
    uv pip install torch==2.8.0+cu128 torchvision==0.23.0+cu128 --index-url https://download.pytorch.org/whl/cu128
    uv pip install -r requirements.txt -r requirements-inference-bnb.txt
    python inference/scripts/inference_psd_quantized.py --srcp /full/path/girl_sq.png --save_dir /full/path/out --save_to_psd --resolution 1280

`LAYERS` is then the folder `/full/path/out/girl_sq`, exactly as the program leaves it. Clothes come from the picture itself, because See-through often drops or mixes them up in a bust.

Other ways to the same folder: layers drawn by hand (Krita, Photoshop) with the names of the roles, or the tool `cut_layers_from_illustration` of Iki, which cuts along points that an agent marks and needs no card. The
second one is documented there and was not run here.

## Measured

Three figures, all busts from the front: a woman with short white hair, goggles and a scarf, a man with glasses, beard and suit, a woman with long dark hair, earrings and a necklace. Full figures, animals and Windows were not tried.

| What | Time |
|---|---|
| front view or talking picture, per seed | 6 to 8 s on an RTX 5090, the first one 48 to 100 s |
| layers with See-through, 1280 px | 7 to 8 minutes on an RTX 3080, 8.3 to 9.1 GB of its memory |
| `rig build` with the sheet | 6 s for 928 px, about 25 s for 1856 px |
| `rig SHOT` | about 0.2 s per frame, on the processor. The same job gave the same pixels twice |

The program was written with the first of them. The other two each uncovered a fault that is fixed and tested now, so look at the sheet of a new figure with suspicion.

## What was taken from Kanadeus, and what not

[Kanadeus](https://github.com/Linaqruf/kanadeus) (Apache-2.0, v0.1 beta, read at `3d0d395`) is a studio for the browser: an agent draws or cuts the layers of one illustration and rigs them with Iki, the user pins notes to moments of
the performance and compares takes.

- **Taken**, in own words: direct a figure by what it notices and when it changes its mind; nine head positions and the half shut lid before any scene; check on dark **and** light; paint further behind every edge than the movement
  needs; judge likeness and performance separately, because the better drawing and the better acting may be in different takes.
- **Useful on its own**: its test sheets. `tools/rig.mjs` and `tools/review.mjs` in its folder `kit` ran on Linux with our layers, although only a Windows package is offered: 21 sheets in 15 s, among them lids, turns, springs on and off.
  They warned about the half transparent mouth of our first version. Worth it for a figure that carries a whole film.
- **Taken when the user wants to direct himself**: its studio with pins and takes. It exports `.iki`, not Live2D Cubism and not VTube Studio.
- **Left out**: the redrawing of the whole figure by the agent (it is a new drawing, no longer the figure of the film) and the ten-second loop as a fixed form.
