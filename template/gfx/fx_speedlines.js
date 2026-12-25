// fx_speedlines: looping radial manga speed lines, white, centre kept clear. 36 frames, loops seamlessly (pure function of f % 36).
GX.shot({ id: 'fx_speedlines', frames: 36, start: 0, draw(g, f) {
  const c = g.ctx; const ff = f % 36;
  g.speedLines(960, 540, ff, { n: 150, r0: 560, r1: 1500, hold: 2, seed: 3, color: '#fff', w: .010 });
  g.speedLines(960, 540, ff + 1, { n: 60, r0: 700, r1: 1500, hold: 2, seed: 8, color: 'rgba(255,255,255,.6)', w: .006 });
}});
