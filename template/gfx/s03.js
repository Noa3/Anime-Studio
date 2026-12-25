// Title: two lines slam in on beats 10 and 11, the face in the upper right stays free. Id, length and start come from the timeline.
// Toolkit: gx.js in ROOT/tools/studio (slam, slide, shake, text, metal, bevel, gem, star, burst, ring, speedLines, halftone, flash, layer).
GX.shot({ images: [], draw(g, f) {
  const c = g.ctx, C = g.C, a = g.at(10), b = g.at(11);                          // g.at(beat) = local frame of a beat, half beats rounded up: a picture never leads the sound
  const [sx, sy] = g.shake(f, a, 8, 22); c.save(); c.translate(sx, sy);
  const t1 = g.slam(f, a), t2 = g.slam(f, b);
  if (t1.k >= 0) { c.save(); c.translate(70, 760); c.scale(t1.s, t1.s); c.globalAlpha = t1.a;
    g.text('夜の配達', 0, 0, { font: 'Dela', size: 230, w: 1250, grad: 'gold', stroke: '#2a0a12', sw: 34, inner: '#fff', shadow: ['#c8102e', 10, 12, 0], chroma: 12 * g.pulse(f, a, 6) }); c.restore(); }
  if (t2.k >= 0) { c.save(); c.translate(84, 900); c.scale(t2.s, t2.s); c.globalAlpha = t2.a;
    g.text('最後の一通、月まで。', 0, 0, { font: 'Reggae', size: 84, fill: '#fff', stroke: '#1a0208', sw: 16, ls: 6 }); c.restore(); }
  g.burst(500, 700, f, a, { n: 40, v: 220, size: 22, life: 14, seed: 3, cols: [C.gold1, '#fff', C.cr1] });
  c.restore();
}});
