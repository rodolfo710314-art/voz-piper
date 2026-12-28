# Web y extensión de Chrome

Comprobado en una extensión de Chrome real (onnxruntime-web 1.24, Chrome de escritorio). La versión publicada el 2026-12-26 es 1.31.1.

## Núcleo

Es igual en una página, un worker o un service worker:

```js
import * as ort from 'onnxruntime-web/wasm'

ort.env.wasm.numThreads = 1                       // más de uno exige aislamiento de origen cruzado
ort.env.wasm.wasmPaths = { wasm: URL_DEL_WASM }   // objeto, no texto: ver abajo

const sesion = await ort.InferenceSession.create(bytesDelModelo, { executionProviders: ['wasm'] })
const ids = textoAIds(frase, config)              // BigInt64Array, el mismo conversor del entrenamiento
const { output } = await sesion.run({
  input: new ort.Tensor('int64', ids, [1, ids.length]),
  input_lengths: new ort.Tensor('int64', BigInt64Array.of(BigInt(ids.length)), [1]),
  scales: new ort.Tensor('float32', Float32Array.of(0.667, 1, 0.8), [3]),  // variación, duración, ritmo
})
// output.data: Float32Array de −1 a 1, a config.audio.sample_rate (22050)
```

Toma los tres valores de `scales` de `config.inference`. El segundo es duración: 2 es el doble de lento.

## Fluidez

- Crear la sesión tarda varios segundos. Hazlo al abrir, y guarda la sesión.
- Velocidad medida en una portátil con Intel de séptima generación, con un hilo: 4,3 s de audio en 2,1 s. La primera frase tarda 4 s.
- Parte el texto en frases, y prepara las dos siguientes mientras suena la actual.
- Ordena las inferencias en una cola: dos a la vez compiten por el mismo procesador.
- Guarda en caché el audio de las frases fijas. La clave incluye el texto, los tres valores **y la versión del modelo**.
- Cada petición lleva un identificador, para que un audio viejo no suene sobre uno nuevo.

## Archivos

- Guarda el modelo (63 MB) en IndexedDB u OPFS después de comprobar tamaño y SHA-256.
- Fija la dirección a una versión o commit. Un mismo nombre puede cambiar de contenido.
- Pide permiso y muestra el tamaño antes de bajarlo. Si falta, avisa y espera.

## Extensión de Chrome (Manifest V3)

- `content_security_policy.extension_pages` debe permitir WebAssembly en `script-src`. El valor exacto está en la [documentación de Chrome](https://developer.chrome.com/docs/extensions/reference/manifest/content-security-policy).
- El `.wasm` y todo el código van dentro del paquete. El modelo es dato: puede ir dentro o bajarse después. Dentro, el paquete crece unos 56 MB, no hay descarga que falle y la voz queda lista en 1,5 s.
- Si el modelo no está en git, haz que el empaquetado falle cuando falte el archivo.
- `wasmPaths` va como objeto. Escrito como texto, onnxruntime-web intenta una importación dinámica, y un service worker no la permite.
- onnxruntime-web buscaba `window`: en el service worker se definió `globalThis.window = globalThis`.
- Un service worker se duerme. Guarda el estado en `chrome.storage` y cuenta con volver a crear la sesión.
- Los mensajes de Chrome no conservan un `ArrayBuffer`: convierte el audio en texto antes de mandarlo a la pestaña.

## Página web

Los hilos múltiples requieren `Cross-Origin-Opener-Policy: same-origin` y `Cross-Origin-Embedder-Policy: require-corp`. Corre la inferencia en un Web Worker para no congelar la página. El navegador exige un clic antes de reproducir sonido.

En modo `texto` hace falta espeak-ng compilado a WebAssembly, que es GPL-3.0.

## Cambiar la voz en una app que ya existe

1. Sube los dos archivos y la ficha a una dirección fija.
2. Cambia dirección, tamaño y SHA-256. Sube la versión de la clave de caché.
3. Quita ajustes que corregían la voz anterior, como un cambio de tono.
4. Prueba con la instalación limpia y con una que ya tenía la voz vieja.
