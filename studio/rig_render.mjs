// node rig_render.mjs JOB.json     called by rig.py: frames of a rig with alpha, drawn one by one in a headless browser. The same job gives the same pixels.
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import { createRequire } from 'node:module'

const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))
const lib = (n) => path.join(process.env.IKI, 'node_modules/@ikijs', n, 'dist/index.mjs')
const model = JSON.parse(fs.readFileSync(job.model, 'utf8'))
const height = Math.round(job.size), width = Math.round((job.size * model.canvas.width) / model.canvas.height)
const html = `<!doctype html><meta charset="utf-8"><link rel="icon" href="data:,"><style>body{margin:0}canvas{display:block;width:${width}px;height:${height}px}</style><canvas></canvas>
<script type="importmap">{"imports":{"@ikijs/format":"/format.js","@ikijs/engine":"/engine.js"}}</script>`
const files = { '/format.js': lib('format'), '/engine.js': lib('engine'), '/model.iki': job.model, ...(job.act ? { '/act.js': job.act } : {}) }

const server = http.createServer((q, r) => {
  if (q.url === '/') return r.setHeader('content-type', 'text/html').end(html)
  if (!files[q.url]) return r.writeHead(404).end()
  r.setHeader('content-type', q.url.endsWith('.js') ? 'text/javascript' : 'application/json').end(fs.readFileSync(files[q.url]))
})
await new Promise((ok) => server.listen(0, '127.0.0.1', ok))

const browser = await createRequire(path.join(process.env.HF, 'x.js'))('puppeteer-core').launch({
  executablePath: process.env.STUDIO_BROWSER,
  headless: true,
  args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--force-color-profile=srgb'], // drawn by the processor: equal on every machine
})
try {
  const page = await browser.newPage()
  page.on('pageerror', (e) => console.error('PAGE ERROR', e.message))
  await page.setViewport({ width, height, deviceScaleFactor: 1 })
  await page.goto(`http://127.0.0.1:${server.address().port}/`)
  await page.evaluate(async (job) => {
    let seed = (job.seed ?? 1) >>> 0
    Math.random = () => { // blinks and glances of the idle motion come from here
      seed = (seed + 0x6d2b79f5) | 0
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296
    }
    const { IkiPlayer, IkiMotion } = await import('@ikijs/engine')
    const { loadIkiModel } = await import('@ikijs/format')
    const model = loadIkiModel(await (await fetch('/model.iki')).text())
    const canvas = document.querySelector('canvas'), player = new IkiPlayer(canvas)
    if ((await player.load(model)).failedTextures.length) throw Error('the textures of the rig do not load')
    const known = new Set(model.parameters.map((p) => p.id))
    const set = (o) => {
      for (const [k, v] of Object.entries(o)) {
        if (!known.has('Param' + k)) throw Error(`the rig has no ${k}. It knows: ${[...known].map((x) => x.slice(5)).join(' ')}`)
        if (!Number.isFinite(v)) throw Error(`${k} is ${v}`)
        player.setParameter('Param' + k, v)
      }
    }
    const draw = () => {
      if (known.has('ParamMouthCut')) player.setParameter('ParamMouthCut', player.getParameter('ParamMouthOpenY') > 0.1 ? 1 : 0)
      player.renderFrame()
      return canvas.toDataURL('image/png')
    }
    if (job.poses) {
      window.shot = (f) => {
        for (const p of model.parameters) player.setParameter(p.id, p.default)
        set(job.poses[f])
        return draw()
      }
      return
    }
    const ease = (f, a, b) => { const u = Math.min(1, Math.max(0, (f - a) / (b - a))); return u * u * (3 - 2 * u) }
    const blink = (f, at) => [0.5, 0, 0, 0.3, 0.6, 0.85][f - at] ?? 1 // shuts in two frames, opens in four
    const s = { frames: job.frames, fps: job.fps, mouth: job.mouth, ease, blink }
    const act = job.act ? (await import('/act.js')).act : (f) => ({ MouthOpenY: s.mouth[f] })
    // What act() names belongs to it, the rest is idle motion. The hair springs read the head during update(), so they have to see the one of act() already then.
    let own = new Map()
    const motion = new IkiMotion(model, (id) => own.get(id) ?? player.getParameter(id), (id, v) => player.setParameter(id, v))
    let face
    window.shot = (f) => {
      const { expression, motion: clip, gaze, ...values } = act(f, s) ?? {}
      if (expression !== face) {
        if (expression && !motion.playExpression(expression)) throw Error(`the rig has no expression ${expression}. It knows: ${(model.expressions ?? []).map((e) => e.id).join(' ')}`)
        if (!expression) motion.stopExpression()
        face = expression
      }
      if (clip && !motion.playMotion(clip, 0)) throw Error(`the rig has no motion ${clip}. It knows: ${Object.keys(model.motions ?? {}).join(' ')}`)
      if (gaze) motion.setGazeTarget(...gaze); else motion.clearGazeTarget()
      own = new Map(Object.entries(values).map(([k, v]) => ['Param' + k, v]))
      motion.update((f * 1000) / job.fps)
      set(values)
      return draw()
    }
  }, job)
  for (let f = 0; f < job.frames; f++) {
    const url = await page.evaluate((f) => window.shot(f), f)
    fs.writeFileSync(path.join(job.out, `f_${String(f).padStart(4, '0')}.png`), Buffer.from(url.slice(22), 'base64'))
  }
} finally {
  await browser.close()
  server.close()
}
