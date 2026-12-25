# Graphics and titles with HyperFrames

`anime NAME gfx` renders every sequence of `gfx/gfx.json`, `gfx s03` one of them. A 1.5 s sequence takes about 10 to 30 s. Working examples: `template/gfx/s03.js` (title that slams in),
`fx_impact.js` and `fx_speedlines.js`. The same way made card pulls, name plates, a battle HUD, cut-ins and end cards.

## Way of working

- One canvas page per sequence that draws from the frame number alone: `GX.shot({ images: [], draw(g, f) { ... } })`. Id, length and start come from the timeline.
  Random numbers only from `g.rng(seed)` and `g.hash(n)`, no Date, no Math.random.
- `g.at(beat)` gives the local frame of a beat of the film. Half beats round up, so a picture never leads the sound.
- Toolkit `gx.js`: `slam` (2 to 3 frames of travel, overshoot, settle), `slide`, `shake`, `pulse`, `text`, `metal`, `bevel`, `gem`, `star`, `burst`, `ring`, `speedLines`, `halftone`, `glow`,
  `flash`, `cosmic`, `layer` (offscreen canvas).
- Brief per sequence: id, length, overlay or opaque, hits as beats, which part of the picture must stay free, exact text.
- A HUD that lives through several shots is one sequence with `parts`; it is split into the folders of the shots afterwards.
- `gfx look s03` shows it over the key picture. `gfx debug s03 20` draws one frame and prints JavaScript errors, which the renderer hides.

## Fonts

Dela (Dela Gothic One, heavy), Reggae (Reggae One, manga speech), Potta (Potta One, screams), Rampart (Rampart One, 3D outline), Yuji (Yuji Boku, brush). All SIL OFL. `gfx` compares every
drawn glyph with the font; Yuji Boku has no infinity sign. German umlauts: check them, not every display font has them.

## Pitfalls that are handled by gfx.py, for the case that you call HyperFrames yourself

- Even `--help` writes `~/.hyperframes` with telemetry on. HOME and the caches have to point somewhere else, `HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1`.
- A linked `lib` or `assets` folder renders "successfully" with empty frames. Copy the files.
- `data-no-timeline` on the root gives empty frames as well.
- Output starts at `frame_000001` for t=0. Fully opaque frames come out as RGB.
- Load fonts with `FontFace` and `waitUntil`, otherwise the canvas falls back silently.
