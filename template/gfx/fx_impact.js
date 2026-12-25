// fx_impact: white/black manga impact frame, 12 frames, reusable. f0-1 white rays on black, f2-3 black rays on white, f4-5 white rays on black, then fades out.
GX.shot({ id: 'fx_impact', frames: 12, start: 0, draw(g, f) {
  const c = g.ctx; const inv = f < 2 || (f >= 4 && f < 6); const fade = f < 6 ? 1 : 1 - (f - 5) / 7;
  c.save(); c.globalAlpha = fade;
  c.fillStyle = inv ? '#000' : '#fff'; if (f < 6) c.fillRect(0, 0, 1920, 1080);
  const r = g.rng(1200 + (f % 2)); c.fillStyle = inv || f >= 6 ? '#fff' : '#000';
  const n = 70; for (let i = 0; i < n; i++) { const a = r() * 6.2832, w = .01 + r() * .05, r0 = 120 + r() * 160 + f * 30, r1 = 1500; c.beginPath(); c.moveTo(960 + Math.cos(a - w) * r1, 540 + Math.sin(a - w) * r1); c.lineTo(960 + Math.cos(a) * r0, 540 + Math.sin(a) * r0); c.lineTo(960 + Math.cos(a + w) * r1, 540 + Math.sin(a + w) * r1); c.closePath(); c.fill(); }
  if (f >= 6) { c.globalCompositeOperation = 'destination-out'; }
  c.restore();
  if (f < 6) { c.save(); c.globalAlpha = fade; c.fillStyle = inv ? '#000' : '#fff'; c.beginPath(); c.arc(960, 540, 110 + 40 * (f % 2), 0, 6.2832); c.fill(); c.restore(); }
}});
