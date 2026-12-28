// Hace hablar a una voz de Piper sin instalar nada: usa el onnxruntime-web del proyecto donde se corre.
// Uso: node probar_voz.mjs voz.onnx ids.json salida.wav [frase]
//   ids.json: {"frase": [1, 0, …, 2]} o [["frase", [ids]]]. Sin «frase», usa la primera.
import { createRequire } from 'node:module'
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { pathToFileURL } from 'node:url'

const [modelo, archivo, salida, pedida] = process.argv.slice(2)
if (!salida) { console.error('Uso: node probar_voz.mjs voz.onnx ids.json salida.wav [frase]'); process.exit(1) }
let ruta
try { ruta = createRequire(join(process.cwd(), 'x.js')).resolve('onnxruntime-web/wasm') } catch {
  console.error('Corre esto desde un proyecto que tenga onnxruntime-web instalado.'); process.exit(1)
}
const m = await import(pathToFileURL(ruta)), ort = m.InferenceSession ? m : m.default
ort.env.wasm.numThreads = 1
ort.env.wasm.wasmPaths = { wasm: pathToFileURL(join(dirname(ruta), 'ort-wasm-simd-threaded.wasm')).href }

const config = JSON.parse(readFileSync(`${modelo}.json`, 'utf8')), datos = JSON.parse(readFileSync(archivo, 'utf8'))
const lista = Array.isArray(datos) ? datos : Object.entries(datos)
const [frase, ids] = pedida ? lista.find(([f]) => f === pedida) ?? [] : lista[0]
if (!ids) { console.error('Esa frase no está en el archivo de ids.'); process.exit(1) }
const max = Math.max(...ids)
if (max >= config.num_symbols) { console.error(`El id ${max} no cabe en ${config.num_symbols} símbolos.`); process.exit(1) }

let t = performance.now()
const s = await ort.InferenceSession.create(readFileSync(modelo), { executionProviders: ['wasm'] })
const carga = performance.now() - t, e = config.inference, sr = config.audio.sample_rate
t = performance.now()
const r = await s.run({
  input: new ort.Tensor('int64', BigInt64Array.from(ids, BigInt), [1, ids.length]),
  input_lengths: new ort.Tensor('int64', BigInt64Array.of(BigInt(ids.length)), [1]),
  scales: new ort.Tensor('float32', Float32Array.of(e.noise_scale, e.length_scale, e.noise_w), [3]),
})
const tarda = (performance.now() - t) / 1000, x = r[s.outputNames[0]].data, dura = x.length / sr
const b = Buffer.alloc(44 + x.length * 2)
b.write('RIFF'); b.writeUInt32LE(36 + x.length * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16)
b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(sr, 24); b.writeUInt32LE(sr * 2, 28)
b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(x.length * 2, 40)
let pico = 0
x.forEach((v, i) => { pico = Math.max(pico, Math.abs(v)); b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v)) * 32767), 44 + i * 2) })
writeFileSync(salida, b)
console.log(`«${frase}»\n${dura.toFixed(2)} s de audio en ${tarda.toFixed(2)} s; carga ${(carga / 1000).toFixed(1)} s; pico ${pico.toFixed(2)}; entradas: ${s.inputNames.join(', ')}`)
if (dura < .2 || pico < .01) { console.error('El audio salió vacío.'); process.exit(1) }
