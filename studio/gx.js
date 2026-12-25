/* GX - shared canvas toolkit for game graphics, titles and lettering.
 * Every picture is a pure function of the integer local frame f (24 fps). No Date, no Math.random.
 * A shot file calls GX.shot({id, frames, start, draw(g, f)}), g = GX context wrapper. */
const GX = (() => {
  const W = 1920, H = 1080, FPS = 24;
  const C = {
    gold1: '#fff3b8', gold2: '#ffd447', gold3: '#e29a1a', gold4: '#8b4a08', gold5: '#4a2204',
    cr1: '#ff4d6e', cr2: '#d4103c', cr3: '#8c0c28', cr4: '#3d0414',
    blk: '#0a0508', ink: '#12060c', violet: '#8a3cff', teal: '#2fe0e8', white: '#fff',
    silver1: '#ffffff', silver2: '#cfd8e6', silver3: '#7f8ca3', silver4: '#3b4458',
    greyblue: '#4d5a78',
  };
  const FONT = { dela: 'Dela', reggae: 'Reggae', rampart: 'Rampart', yuji: 'Yuji', potta: 'Potta' };
  const FILES = { Dela: 'DelaGothicOne-Regular.ttf', Reggae: 'ReggaeOne-Regular.ttf', Rampart: 'RampartOne-Regular.ttf',
    Yuji: 'YujiBoku-Regular.ttf', Potta: 'PottaOne-Regular.ttf' };
  const used = {}; // font -> chars, for the glyph audit
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const mix = (a, b, t) => a + (b - a) * clamp(t);
  const ease = {
    outCubic: t => 1 - Math.pow(1 - t, 3), inCubic: t => t * t * t, inQuad: t => t * t,
    outExpo: t => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)), inExpo: t => (t <= 0 ? 0 : Math.pow(2, 10 * (t - 1))),
    outBack: (t, s = 1.9) => 1 + (s + 1) * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2),
    inOut: t => (t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2),
  };
  function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const hash = (n) => { const r = rng(Math.floor(n) * 7919 + 13); r(); return r(); };
  // Slam: 2-3 frames of travel from oversize, overshoot below 1, settle. k = frames since hit.
  const SLAM = [2.6, 1.55, 0.88, 1.08, 0.97, 1.02, 1];
  function slam(f, f0) { const k = f - f0; if (k < 0) return { s: 0, a: 0, k }; const s = k >= SLAM.length ? 1 : SLAM[k]; return { s, a: k === 0 ? 0.55 : 1, k }; }
  // slide with overshoot: returns 0..1.x position, travel `len` frames
  function slide(f, f0, len = 3, ov = 1.7) { const k = (f - f0) / len; if (k <= 0) return 0; if (k >= 1) { const e = f - f0 - len; return 1 + Math.sin(e * 1.9) * 0.05 * Math.exp(-e * 0.55) * (ov / 1.7); } return ease.outBack(k, ov) ; }
  // screen shake offset, decays after f0 over dur frames
  function shake(f, f0, dur, amp) { const k = f - f0; if (k < 0 || k >= dur) return [0, 0]; const d = 1 - k / dur; return [(hash(f * 3 + 1) - .5) * 2 * amp * d, (hash(f * 5 + 2) - .5) * 2 * amp * d]; }
  const pulse = (f, f0, dur) => { const k = f - f0; return k < 0 || k >= dur ? 0 : 1 - k / dur; };

  let canvas, ctx, ready, opts;

  function lin(x0, y0, x1, y1, stops) { const g = ctx.createLinearGradient(x0, y0, x1, y1); stops.forEach(([o, c]) => g.addColorStop(o, c)); return g; }
  const goldStops = [[0, '#fffbe6'], [.26, '#ffd84a'], [.47, '#c47a10'], [.5, '#4e2204'], [.53, '#f0aa24'], [.74, '#ffe680'], [1, '#fff6c8']];
  const crimsonStops = [[0, C.cr1], [.45, C.cr2], [.55, C.cr3], [1, C.cr4]];
  const silverStops = [[0, C.silver1], [.4, C.silver2], [.5, C.silver3], [.55, C.silver4], [.8, C.silver2], [1, C.silver1]];
  const STOPS = { gold: goldStops, crimson: crimsonStops, silver: silverStops,
    grey: [[0, '#b9bcc4'], [.5, '#6d717c'], [1, '#2c2e36']],
    rainbow: [[0, '#ff4d6e'], [.17, '#ffb347'], [.34, '#fff35c'], [.5, '#4dff9a'], [.67, '#4dd2ff'], [.84, '#8a6bff'], [1, '#ff4dd2']] };

  function diamondPath(cx, cy, w, h) { ctx.beginPath(); ctx.moveTo(cx, cy - h / 2); ctx.lineTo(cx + w / 2, cy); ctx.lineTo(cx, cy + h / 2); ctx.lineTo(cx - w / 2, cy); ctx.closePath(); }
  function starPath(cx, cy, R, r, n = 5, rot = -Math.PI / 2) { ctx.beginPath(); for (let i = 0; i < n * 2; i++) { const a = rot + i * Math.PI / n, d = i % 2 ? r : R; ctx.lineTo(cx + Math.cos(a) * d, cy + Math.sin(a) * d); } ctx.closePath(); }
  function rrect(x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }
  function poly(pts) { ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); }

  // bevelled metal frame: kind gold|crimson|silver|grey ; fill optional
  function bevel(x, y, w, h, o = {}) {
    const r = o.r ?? 14, bw = o.bw ?? 10, kind = o.kind || 'gold', st = STOPS[kind];
    ctx.save();
    if (o.shadow) { ctx.shadowColor = o.shadow; ctx.shadowBlur = o.blur ?? 24; }
    rrect(x, y, w, h, r); ctx.fillStyle = '#1b0a06'; ctx.fill(); ctx.restore();
    ctx.save(); rrect(x, y, w, h, r); ctx.fillStyle = lin(x, y, x + w * .4, y + h, st); ctx.fill();
    // light top-left / dark bottom-right edge lines
    ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(255,255,255,.85)'; ctx.beginPath(); ctx.moveTo(x + r, y + 1.5); ctx.lineTo(x + w - r, y + 1.5); ctx.moveTo(x + 1.5, y + r); ctx.lineTo(x + 1.5, y + h - r); ctx.stroke();
    ctx.strokeStyle = 'rgba(0,0,0,.55)'; ctx.beginPath(); ctx.moveTo(x + r, y + h - 1.5); ctx.lineTo(x + w - r, y + h - 1.5); ctx.moveTo(x + w - 1.5, y + r); ctx.lineTo(x + w - 1.5, y + h - r); ctx.stroke();
    // inner recess
    rrect(x + bw, y + bw, w - 2 * bw, h - 2 * bw, Math.max(2, r - bw * .6)); if (o.hollow) { ctx.save(); ctx.globalCompositeOperation = 'destination-out'; ctx.fillStyle = '#000'; ctx.fill(); ctx.restore(); } else { ctx.fillStyle = o.fill || '#14060a'; ctx.fill(); }
    ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(0,0,0,.7)'; ctx.stroke();
    ctx.lineWidth = 1.5; ctx.strokeStyle = 'rgba(255,230,160,.55)'; rrect(x + bw + 3, y + bw + 3, w - 2 * bw - 6, h - 2 * bw - 6, Math.max(1, r - bw * .6)); ctx.stroke();
    ctx.restore();
  }

  // text: opt {font,size,x,y,align,base,fill,grad,stroke,sw,shadow:[c,dx,dy],ls,chroma,rot,sx,sy,alpha,w(maxwidth),skew}
  function text(str, x, y, o = {}) {
    const fam = o.font || 'Dela'; const size = o.size || 60;
    (used[fam] = used[fam] || new Set()); for (const ch of str) used[fam].add(ch);
    ctx.save();
    ctx.translate(x, y); if (o.rot) ctx.rotate(o.rot); if (o.skew) ctx.transform(1, 0, o.skew, 1, 0, 0);
    ctx.scale(o.sx ?? o.s ?? 1, o.sy ?? o.s ?? 1);
    ctx.font = `${size}px ${fam}`; ctx.textAlign = o.align || 'left'; ctx.textBaseline = o.base || 'alphabetic';
    ctx.lineJoin = 'round'; ctx.miterLimit = 2; ctx.globalAlpha *= o.alpha ?? 1;
    if ('letterSpacing' in ctx) ctx.letterSpacing = (o.ls || 0) + 'px';
    let maxW = o.w; if (maxW) { const m = ctx.measureText(str).width; if (m > maxW) ctx.scale(maxW / m, 1); }
    if (o.chroma) { const c = o.chroma; ctx.save(); ctx.globalAlpha *= .85; ctx.fillStyle = '#ff2a4a'; ctx.fillText(str, -c, -c * .3); ctx.fillStyle = '#25e6ff'; ctx.fillText(str, c, c * .3); ctx.restore(); }
    if (o.shadow) { const [sc, dx, dy, bl] = o.shadow; ctx.save(); ctx.shadowColor = sc; ctx.shadowOffsetX = dx; ctx.shadowOffsetY = dy; ctx.shadowBlur = bl || 0; ctx.fillStyle = sc; if (o.sw) { ctx.lineWidth = o.sw; ctx.strokeStyle = sc; ctx.strokeText(str, 0, 0); } ctx.fillText(str, 0, 0); ctx.restore(); }
    if (o.stroke && o.sw) { ctx.lineWidth = o.sw; ctx.strokeStyle = o.stroke; ctx.strokeText(str, 0, 0); }
    let fill = o.fill || '#fff';
    if (o.grad) { const st = STOPS[o.grad] || o.grad; const top = -size * .85, bot = size * .15; fill = lin(0, top, 0, bot, st); }
    ctx.fillStyle = fill; ctx.fillText(str, 0, 0);
    if (o.inner) { ctx.lineWidth = 1.6; ctx.strokeStyle = o.inner; ctx.strokeText(str, 0, 0); }
    ctx.restore();
  }
  function measure(str, size, fam = 'Dela', ls = 0) { ctx.save(); ctx.font = `${size}px ${fam}`; if ('letterSpacing' in ctx) ctx.letterSpacing = ls + 'px'; const w = ctx.measureText(str).width; ctx.restore(); return w; }
  // gold metal text with dark outline, the "expensive" look
  function metal(str, x, y, size, o = {}) {
    text(str, x, y, Object.assign({ font: 'Dela', size, grad: o.kind || 'gold', stroke: o.outline || '#3a0f02', sw: size * .16, inner: 'rgba(255,255,255,.7)',
      shadow: [o.drop || 'rgba(0,0,0,.65)', 0, size * .06, 0] }, o));
  }

  function sparkle(x, y, r, rot = 0, col = '#fff') {
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.fillStyle = col; ctx.shadowColor = col; ctx.shadowBlur = r * .6;
    ctx.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, d = i % 2 ? r * .16 : r; ctx.lineTo(Math.cos(a) * d, Math.sin(a) * d); } ctx.closePath(); ctx.fill(); ctx.restore();
  }
  // radial speed lines. f drives re-randomisation every `hold` frames
  function speedLines(cx, cy, f, o = {}) {
    const n = o.n || 90, r0 = o.r0 || 380, r1 = o.r1 || 1400, hold = o.hold || 2, rnd = rng(Math.floor(f / hold) * 131 + (o.seed || 1));
    ctx.save(); ctx.fillStyle = o.color || 'rgba(255,255,255,.8)'; ctx.globalAlpha *= o.alpha ?? 1;
    for (let i = 0; i < n; i++) { const a = rnd() * Math.PI * 2, w = (o.w || .012) * (.3 + rnd()), ra = r0 + rnd() * (r1 - r0) * .5, rb = ra + (r1 - r0) * (.25 + rnd() * .5);
      ctx.beginPath(); ctx.moveTo(cx + Math.cos(a - w) * ra, cy + Math.sin(a - w) * ra); ctx.lineTo(cx + Math.cos(a) * rb, cy + Math.sin(a) * rb); ctx.lineTo(cx + Math.cos(a + w) * ra, cy + Math.sin(a + w) * ra); ctx.closePath(); ctx.fill(); }
    ctx.restore();
  }
  // halftone: dots on a grid whose radius follows fn(x,y)->0..1 ; clipped by caller
  function halftone(x0, y0, x1, y1, o = {}) {
    const sp = o.sp || 22, ang = o.ang ?? Math.PI / 6, col = o.color || '#000', fn = o.fn || (() => 1), cs = Math.cos(ang), sn = Math.sin(ang);
    ctx.save(); ctx.fillStyle = col; ctx.beginPath();
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, R = Math.hypot(x1 - x0, y1 - y0) / 2;
    for (let i = -R / sp; i < R / sp; i++) for (let j = -R / sp; j < R / sp; j++) {
      const lx = i * sp, ly = j * sp, x = cx + lx * cs - ly * sn, y = cy + lx * sn + ly * cs;
      if (x < x0 - sp || x > x1 + sp || y < y0 - sp || y > y1 + sp) continue;
      const v = clamp(fn(x, y)); if (v <= .03) continue; const r = sp * .72 * Math.sqrt(v); ctx.moveTo(x + r, y); ctx.arc(x, y, r, 0, 6.2832);
    }
    ctx.fill(); ctx.restore();
  }
  function glow(x, y, r, col, a = 1) { const g = ctx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, col); g.addColorStop(1, 'rgba(0,0,0,0)'); ctx.save(); ctx.globalAlpha *= a; ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r); ctx.restore(); }
  function flash(a, col = '#fff') { if (a <= 0) return; ctx.save(); ctx.globalAlpha = clamp(a); ctx.fillStyle = col; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  function cosmic(f, o = {}) { // dark amber cosmic backdrop, deterministic
    const g = ctx.createRadialGradient(W / 2, H / 2, 80, W / 2, H / 2, 1200); g.addColorStop(0, o.c0 || '#3a1a08'); g.addColorStop(.5, o.c1 || '#1a0a10'); g.addColorStop(1, o.c2 || '#050208');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    const r = rng(7); for (let i = 0; i < 160; i++) { const x = r() * W, y = r() * H, s = .6 + r() * 2.2, ph = r() * 6.28, tw = .5 + .5 * Math.sin(f * .35 + ph); ctx.fillStyle = `rgba(255,${200 + r() * 55 | 0},${150 + r() * 80 | 0},${.25 + .5 * tw})`; ctx.fillRect(x, y, s, s); }
    for (let i = 0; i < 14; i++) { const x = r() * W, y = r() * H, s = 14 + r() * 40; ctx.save(); ctx.globalAlpha = .08; ctx.fillStyle = C.gold2; diamondPath(x, (y + f * (.4 + r())) % H, s, s * 1.5); ctx.fill(); ctx.restore(); }
  }
  // glass-like fixed diamond emblem
  function gem(x, y, w, h, kind = 'crimson', o = {}) {
    ctx.save(); const st = STOPS[kind] || STOPS.crimson;
    if (o.glow) { ctx.shadowColor = o.glow; ctx.shadowBlur = o.blur ?? 30; }
    diamondPath(x, y, w, h); ctx.fillStyle = lin(x - w / 2, y - h / 2, x + w / 2, y + h / 2, st); ctx.fill(); ctx.shadowBlur = 0;
    ctx.lineWidth = o.lw ?? 4; ctx.strokeStyle = o.edge || '#2a0a06'; ctx.lineJoin = 'round'; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x - w / 2, y); ctx.lineTo(x, y - h * .12); ctx.lineTo(x + w / 2, y); ctx.moveTo(x, y - h / 2); ctx.lineTo(x, y + h / 2);
    ctx.lineWidth = 1.6; ctx.strokeStyle = 'rgba(255,255,255,.45)'; ctx.stroke(); ctx.restore();
  }
  function star(x, y, R, o = {}) {
    ctx.save(); const st = STOPS[o.kind || 'gold']; if (o.glow) { ctx.shadowColor = o.glow; ctx.shadowBlur = R * .5; }
    starPath(x, y, R, R * .47); ctx.fillStyle = lin(x, y - R, x, y + R, st); ctx.fill(); ctx.shadowBlur = 0; ctx.lineWidth = R * .12; ctx.lineJoin = 'round'; ctx.strokeStyle = o.edge || '#4a1c02'; ctx.stroke();
    ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(255,255,255,.8)'; starPath(x, y, R * .8, R * .38); ctx.stroke(); ctx.restore();
  }
  // image cache
  const imgs = {};
  function img(src) { return imgs[src]; }
  function loadImgs(list) { return Promise.all(list.map(s => new Promise(res => { const i = new Image(); i.onload = () => { imgs[s] = i; res(); }; i.onerror = () => { console.error('img fail ' + s); res(); }; i.src = s; }))); }


  // offscreen layer: run fn with ctx pointing to a cached offscreen canvas, returns that canvas (cleared each call)
  const layers = {};
  function layer(key, fn, w = W, h = H) {
    let L = layers[key]; if (!L || L.c.width !== w || L.c.height !== h) { const c = document.createElement('canvas'); c.width = w; c.height = h; L = layers[key] = { c, x: c.getContext('2d') }; }
    const prev = ctx; ctx = L.x; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.shadowBlur = 0; ctx.clearRect(0, 0, w, h); ctx.save(); fn(L.x); ctx.restore(); ctx = prev; return L.c;
  }
  // deterministic particle burst of diamonds / sparkles from (x,y) starting at frame f0
  function burst(x, y, f, f0, o = {}) {
    const k = f - f0; if (k < 0 || k > (o.life || 14)) return; const life = o.life || 14, n = o.n || 24, r = rng((o.seed || 5) * 977);
    ctx.save(); ctx.globalCompositeOperation = o.add === false ? 'source-over' : 'lighter';
    for (let i = 0; i < n; i++) { const a = r() * 6.2832, v = (o.v || 60) * (.35 + r()), sz = (o.size || 14) * (.4 + r()), d = v * (1 - Math.pow(1 - k / life, 2)) * 1; const px = x + Math.cos(a) * d * 1.8, py = y + Math.sin(a) * d * 1.8 + k * k * (o.grav || 0.5); const al = 1 - k / life;
      ctx.globalAlpha = al; ctx.fillStyle = o.cols ? o.cols[i % o.cols.length] : C.gold1; if (i % 3 === 0) sparkle(px, py, sz * 1.6, r() * 3, ctx.fillStyle); else { diamondPath(px, py, sz * .8, sz * 1.5); ctx.fill(); } }
    ctx.restore();
  }
  function ring(x, y, f, f0, o = {}) { const k = f - f0, life = o.life || 8; if (k < 0 || k > life) return; const t = k / life; ctx.save(); ctx.globalAlpha = (1 - t) * (o.a ?? 1); ctx.strokeStyle = o.col || '#fff'; ctx.lineWidth = (o.lw || 16) * (1 - t) + 2; ctx.beginPath(); ctx.arc(x, y, (o.r || 200) * ease.outCubic(t) + 10, 0, 6.2832); ctx.stroke(); ctx.restore(); }

  const api = { layer, burst, ring, W, H, FPS, C, STOPS, ease, clamp, lerp, mix, rng, hash, slam, slide, shake, pulse, lin, diamondPath, starPath, rrect, poly, bevel, text, metal, measure,
    sparkle, speedLines, halftone, glow, flash, cosmic, gem, star, img, used, get ctx() { return ctx; }, get canvas() { return canvas; } };
  // frame of a beat inside a shot: ceil so the visual never leads the sound
  api.at = (beat, start = window.SHOT.start) => Math.ceil(beat * (window.SHOT.fpb || 9) - 1e-9) - start;

  api.shot = (o) => {
    o = Object.assign({}, window.SHOT, o); opts = o;                          // id, frames, start come from the timeline unless the file sets them
    canvas = document.getElementById('c'); ctx = canvas.getContext('2d');
    const fontP = Promise.all(Object.entries(FILES).map(async ([fam, file]) => { const ff = new FontFace(fam, `url(assets/fonts/${file})`); await ff.load(); document.fonts.add(ff); }));
    ready = Promise.all([fontP, loadImgs(o.images || [])]);
    const drawFrame = (f) => { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.shadowBlur = 0; ctx.clearRect(0, 0, W, H); ctx.save(); o.draw(api, f); ctx.restore(); };
    const frameOf = (t) => Math.min(o.frames - 1, Math.max(0, Math.round(t * FPS)));
    window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {}; window.__hf.buildReady['gx'] = ready;
    window.addEventListener('hf-seek', (e) => { const p = ready.then(() => drawFrame(frameOf(e.detail.time))); if (e.detail.waitUntil) e.detail.waitUntil(p); });
    ready.then(() => drawFrame(0));
    // QA mode: ?qa=1 draws every frame once and dumps the glyph audit into #qa
    if (/[?&]qa=1/.test(location.search)) ready.then(() => { for (let f = 0; f < o.frames; f++) drawFrame(f); const out = {}; for (const k in used) out[k] = [...used[k]].join(''); const pre = document.createElement('pre'); pre.id = 'qa'; pre.textContent = JSON.stringify({ id: o.id, fonts: out, loaded: [...document.fonts].map(f => f.family + ':' + f.status) }); document.body.appendChild(pre); });
    // debug: ?f=N draws that frame only
    const m = location.search.match(/[?&]f=(\d+)/); if (m) ready.then(() => drawFrame(+m[1]));
  };
  return api;
})();
