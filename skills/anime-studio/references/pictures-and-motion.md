# Key pictures and motion

## Key pictures with Qwen-Image-Edit 2511

- 1664x928, 4 steps with the Lightning LoRA, CFG 1, euler/simple, shift 3.1. References: 1 to 3 pictures. Multi-reference method `index_timestep_zero`.
- Start each prompt with "The man from image 1: ..." and the whole identity list (sides, one horn, ornaments), then pose, camera, light, and one fixed style sentence.
  The sentence "Screenshot from a high-budget Japanese TV anime, clean cel shading with two-tone shadows, crisp dark line art" held 30 shots together.
- Image 1 should already have the target style. The 3D render as image 1 gave a good splash; the splash as image 1 gave a consistent film.
- Repairs are edits too: "Remove the small horn on the left side. The large horn stays. Change nothing else." Two passes beat one long prompt (figure to ash: first hair
  and pose, then "change the hoodie to pale ash grey").
- Extreme close-ups: crop the splash (even a blurry 200 px crop), ask to redraw it as a sharp close-up, and name what must not appear (hands, second person).
- Order: figures first (`key only=girl`, `pick`), then the scenes that use `key:girl`, then edits of scenes (`key:s11a`). A job stops when its reference was not picked yet.
- Pairs for first and last frame (`ENDS` in shots.py): make A, then edit A into B ("opens his eyes, everything else stays"). Ask for a plain look; "glowing eyes, blue light on the skin" drew
  stripes like tears. Add glow in the cut.
- Comedy needs drawing instructions: "eyes pop out as two huge round white cartoon circles with tiny dot pupils" works, "shocked" does not.
- Scale: the model likes to lay a giant sword across the picture. Accept a composition that reads at once over the one that was planned.
- Objects that also exist in the graphics (a card back) must come from the graphics: crop it and use it as reference.

- Write one paragraph per figure and use it word for word in every prompt. Count people and animals in each picture before it is animated: a second copy in the background comes back in the video.

## Change one thing and keep the rest

An `edit` hands the model the reference shrunk to about one megapixel. When the picture has another size, the result moves and zooms, even if reference and result are equally large: by 1 to 14 % in portraits of 896 to 1120 pixels, by up to
6 % in a full figure of 928x1664, and not at all at 1024x1024. Kind `keep` gives the model the reference in its full size and takes every pixel it did not mean to change from the picture before:

    "bald": ("keep", ["girl"], "Remove all of the hair of this woman. She is now completely bald. Keep the face, the pose, the clothes, the place and the size exactly the same."),
    # choose it first: anime NAME pick bald=1
    "flat": ("keep", ["key:bald"], "Remove all shading from the clothes: no folds, no shadows. Every piece of clothing gets one single flat color inside its dark outline. Keep the outlines."),

- For a repair, another expression, the pair of `ENDS`, a picture without hair for the [rig](rigged-figures.md), a figure in layers. For a new pose or camera take `edit`.
- **What counts as a change**: a place that covers 1/5000 of the picture, or one that can be seen clearly (more than 20 of 255 levels, smoothed). A mole, a blue iris and a strong hair-thin line survive (1 pixel wide from about 105 levels of contrast, 2 pixels from 55); a very light blush or a slight change of light
  over a small area counts as noise and is put back. The line `KEEP` says how many places. The picture as the model drew it lies beside it: `pick bald=1_raw` takes that one.
- The size comes from the first reference: both sides divisible by 16, at most 2 megapixels, upright, without transparency. The style sentence `STY` is left out, it would light the whole picture anew.
- Measured on an RTX 5090: 76 to 98 s for the first picture with loading, then 8 to 10 s. Eleven edits of four pictures (two portraits, a full figure, a roof above a city at another time of day) stayed within 0.7 pixels. Without the second step faint noise added up, and after three edits in a row the empty background was full of specks. With it four in a row stayed clean.
- Tall pictures: `SIZE = {"girl": (928, 1664)}` sets the size of a `still` or an `edit`.

### A figure in layers, with whole clothes

The order comes from a [post by KYS](https://x.com/yskim_3271/status/2137752830035603515) on Live2D models from one drawing (video without tools or files): he gives the model one small step at a time, because it overlooks details when asked for everything at once.

1. **Prepare**: take off the hair, then all shading.
2. **Undress in steps**, each `keep` from the last result: ribbon and jacket, then the skirt, down to plain opaque clothes. Every picture shows the next layer complete, also where it was covered. The layer is what differs between two pictures; cutting it out was not tried here.
   Name colours as they are in the last picture: a white blouse called "cream" in the prompt turned cream, and a little shading came back with it.
3. **Shade again**, part by part, after cutting.
4. **Depth last**: near and far per layer, for the turn.

Taking each picture from the last result is our way, not shown in the post. Steps 1 and 2 were run here on one full figure with cardigan, blouse, skirt and tights. Asking for single parts on an empty page was worse: only the ribbon was usable. Jacket and skirt came in another size at another place, and the blouse still wore the skirt. Steps 3 and 4
are his, not run here, and `rig` still takes busts only.

## Motion with AniSora V3.2

- `WanFirstLastFrameToVideo`, 1280x720, 4n+1 frames, 8 steps, CFG 1, euler/simple, shift 5. The high noise model runs while sigma >= 0.9: 3 of 8 steps.
- The prompt ends with `aesthetic score: 5.5. motion score: 3.0. There is no text in the video.` The original data was labelled like this. 2 to 2.5 for faces and calm shots,
  3 to 3.5 for wind and walking, 4 to 5 for action.
- Describe only what moves, in order, plus the camera. The look is in the picture. One movement of the figure and one of the camera.
- "Static camera" when the shot will be held on twos (`HOLD`): then move the camera in the cut.
- Light, fire and magic grow until the picture burns out: add "constant brightness, no flash".
- 33 to 57 frames are enough for shots of 1.5 to 3 s. Render 6 to 10 frames more than the shot needs and drop the first ones, the model starts slowly.
- Trained at 16 fps. Calm shots: RIFE times 3, every 2nd frame. Action: play the frames at 24 fps.
- Measured on an RTX 5090 that was shared with other programs: 33 frames 85 s, 45 frames 125 s, 57 frames 175 s, plus about 70 s for loading once.

## Camera through a still

`anime PROJECT camera SHOT` moves a real camera in front of one picture: the roof passes the city, the moon stands still. A zoom (`push`) makes everything grow alike and shows that it is a photo of a drawing.
For places, pauses, a figure that thinks or listens, and shots for which the motion model would only make the lines swim. Not for turning around something, and nothing in the picture moves by itself: add dust, rain, light or
a line of sound.

    CAMERA = {
        "s01": dict(move=(110, 0), plate="key:s01bg"),       # sideways, the figure passes the city
        "s04": dict(dolly=0.05, ease="both"),                # slowly in
    }

1. Pick the key picture and give the shot an entry in `CAMERA`. `camera look s01` then shows depth, first and last frame, and in red what has to be painted in.
2. `move` is the way of the nearest thing against the farthest in pixels at 1920, `dolly` 0.05 lets the nearest thing grow by 5 %. 40 to 60 is calm, above 100 is a statement.
3. **Above about 60 pixels, or `dolly` 0.06, give a `plate`**, the same picture without the figure and in the same size. An edit in `KEY` makes it in 8 s, then `key only=s01bg` and `pick s01bg=1`:
   `"s01bg": ("edit", ["key:s01"], "Remove the woman and her scarf completely. Show the city, the sky, the moon and the roof edge that were hidden behind her, continued in the same painting style. Change nothing else: same framing,`
   `same moon, same buildings, same colors.")`. Its colours are matched to the picture automatically. Without a plate the gap beside the figure is filled softly from its surroundings, which is good in front of a sky and visible in front of a city.
4. `camera s01` writes the frames where `cut` looks for them. Take the shot out of `MOVE`, and out of `SKIP`, `SPAN` and `HOLD` in `effects.py` (the template holds s01 on twos): the frames fit the shot exactly, and a
   camera runs on ones. `push`, `SHAKE` and graphics work as usual.

Tried with eight pictures: anime at night, a room, a portrait with long hair, a dive at the viewer, a tower in a storm, a flat cartoon, a street and a photorealistic crowd. Depth came out right in all of them. Loose hair in front of a calm
background goes along with the head; in front of a busy one only the plate saves it. Depth takes 1 to 2 s on an RTX 3080 plus the start of the server, a shot of 54 frames about 16 s with 10 processes on a processor with 32 threads.

## Photo to background

Qwen-Image-Edit turns a photo into a background painting and keeps the place: "Repaint this photograph as a background painting of a high-budget Japanese TV anime: hand-painted gouache look, clear simplified shapes, crisp edges, rich but clean
colors. Keep the same place, camera, perspective and every building. No people, no text." **Name weather and time of day.** With "luminous sky with large painted clouds" in the prompt a rainy evening became a sunny noon. 7 s per seed, tried
on two generated photographs. Use photos of your own: a photographer's picture stays his work when it is repainted.
