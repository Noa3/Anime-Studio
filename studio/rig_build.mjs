// node rig_build.mjs ROLES_FOLDER OUT.iki [PLAN]     called by rig.py: role-named layers -> rig with blink, gaze, lips, head turn and hair springs (auto-rigger of Iki, MIT)
import fs from 'node:fs'
import path from 'node:path'
import { pathToFileURL } from 'node:url'

const { autoRigFromLayers } = await import(pathToFileURL(path.join(process.env.IKI, 'node_modules/@ikijs/mcp/dist/index.mjs')).href)
const [dir, out] = process.argv.slice(2, 4).map((p) => path.resolve(p))
const plan = JSON.parse(process.argv[4] ?? '{}') // {"turn": {"angle": 28}}: the head turns as a round body, 0 = it slides
process.chdir(path.dirname(out)) // Iki writes inside the current folder only
const layers = fs.readdirSync(dir).filter((f) => f.endsWith('.png')).sort().map((f) => ({ path: path.join(dir, f), fileName: f }))
const r = await autoRigFromLayers({ layers, outputPath: path.basename(out), quantizeColors: 256, rigPlan: plan })
if (!r.ok) {
  console.error('RIG FAILED', r.error ?? r)
  process.exit(1)
}
// Iki fades from the closed to the open drawing, so a half open mouth would be a ghost. Here the drawings change hard, MouthOpenY only opens the second one; rig_render.mjs turns the switch.
const model = JSON.parse(fs.readFileSync(path.basename(out), 'utf8'))
if (model.parts.some((p) => p.id === 'mouth_open')) {
  model.parameters.push({ id: 'ParamMouthCut', name: 'Mouth drawing', min: 0, max: 1, default: 0 })
  for (const p of model.parts) if (p.id === 'mouth' || p.id === 'mouth_open') for (const b of p.bindings ?? []) if (b.channel === 'opacity') b.parameter = 'ParamMouthCut'
  fs.writeFileSync(path.basename(out), JSON.stringify(model))
}
const bad = [...(r.folds?.targets ?? [])].filter((t) => t.kind !== 'ok').map((t) => `${t.target.id} ${t.kind}`)
console.log('RIG', path.basename(out), layers.length, 'layers,', r.partCount, 'parts,', Math.round(fs.statSync(out).size / 1024), 'KB', bad.length ? 'PROBLEM folds: ' + bad.join(', ') : '')
const less = r.turn?.clamped ?? []
if (less.length) console.log('note: the drawing leaves little room for', less.join(', '), '- keep AngleX within 20')
