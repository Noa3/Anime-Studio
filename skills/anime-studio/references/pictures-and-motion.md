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
