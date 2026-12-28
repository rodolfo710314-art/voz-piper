# Android

Tomado de la documentación y del código de sherpa-onnx 2.0.4 y ONNX Runtime 1.32.0, consultados el 2026-12-26. **No se ha compilado ni probado en un teléfono.** Dilo al entregar.

## Elegir

| Camino | Ventaja | Costo |
|---|---|---|
| sherpa-onnx | Trae partición de frases, avance por partes y ejemplo de voz del sistema | Hay que convertir el modelo |
| ONNX Runtime directo | Usa los mismos archivos e ids que la web | La cola, el audio y las pausas van por tu cuenta |

Si ya hay un conversor propio en la web, llévalo a Kotlin y comprueba que dé **los mismos ids** con las mismas frases. Ese es el error más probable. Exporta desde la web 100 frases con sus ids y úsalas como prueba unitaria.

## Camino A: sherpa-onnx 2

La versión 2.0.0 quitó espeak-ng y piper-phonemize. `dataDir` ya no hace nada: la app entrega los sonidos o un `lexicon.txt`. Los tutoriales anteriores están desactualizados.

1. Prepara una copia del modelo. sherpa-onnx pide unos datos dentro del `.onnx` (`metadata_props`): `model_type` = `vits`, `comment` = `piper`, `has_espeak` = `1`, `language`, `voice`, `n_speakers` y `sample_rate`. También pide `tokens.txt`, con una línea por símbolo: el símbolo, un espacio y su id. Deja fuera los símbolos de dos letras: el programa de la documentación oficial los escribe, y sherpa-onnx cierra la app al leerlos.
2. Baja `sherpa-onnx-2.0.4.aar` de sus [versiones publicadas](https://github.com/k2-fsa/sherpa-onnx/releases) a `app/libs/`.
3. Copia los dos archivos a `assets/voz/`.

```kotlin
val tts = OfflineTts(
    assetManager = context.assets,
    config = OfflineTtsConfig(model = OfflineTtsModelConfig(
        vits = OfflineTtsVitsModelConfig(model = "voz/voz.onnx", tokens = "voz/tokens.txt"),
        numThreads = 2)))

// Un arreglo de códigos Unicode por frase, sin ^, _ ni $: sherpa-onnx los agrega.
val sonidos = frases.map { f -> aSonidos(f).map(Char::code).toIntArray() }.toTypedArray()
tts.generateWithConfigAndCallback("", GenerationConfig(phonemeCodepoints = sonidos)) { parte ->
    audioTrack.write(parte, 0, parte.size, AudioTrack.WRITE_BLOCKING)
    if (detener) 0 else 1
}
```

`piper-phonemize` para Android existe como paquete aparte y es GPL-3.0.

## Camino B: ONNX Runtime

Agrega `onnxruntime-android` 1.32.0 con las [instrucciones de ONNX Runtime](https://onnxruntime.ai/docs/install/).

```kotlin
class Voz(ruta: String) : AutoCloseable {
    private val env = OrtEnvironment.getEnvironment()
    private val sesion = env.createSession(ruta, OrtSession.SessionOptions().apply { setIntraOpNumThreads(2) })

    fun hablar(ids: LongArray, variacion: Float, duracion: Float, ritmo: Float): FloatArray {
        val x = OnnxTensor.createTensor(env, LongBuffer.wrap(ids), longArrayOf(1, ids.size.toLong()))
        val n = OnnxTensor.createTensor(env, LongBuffer.wrap(longArrayOf(ids.size.toLong())), longArrayOf(1))
        val s = OnnxTensor.createTensor(env, FloatBuffer.wrap(floatArrayOf(variacion, duracion, ritmo)), longArrayOf(3))
        x.use { n.use { s.use {
            sesion.run(mapOf("input" to x, "input_lengths" to n, "scales" to s)).use { r ->
                val b = (r[0] as OnnxTensor).floatBuffer
                return FloatArray(b.remaining()).also { b.get(it) }
            }
        } } }
    }
    override fun close() = sesion.close()
}
```

Copia el modelo de `assets` a `filesDir` una vez y abre la sesión con esa ruta. Así no se cargan 63 MB en la memoria de Java.

## Audio y vida de la app

- Genera fuera del hilo principal, en un solo hilo de trabajo.
- Reproduce con `AudioTrack` en modo `MODE_STREAM`, mono, 22.050 Hz. Prepara la frase siguiente mientras suena la actual.
- Pide el foco de audio, y pausa al perderlo.
- Para leer con la pantalla apagada hace falta un servicio en primer plano con su notificación.

## Voz del sistema

Para que otras apps usen la voz, extiende `TextToSpeechService`. El ejemplo completo está en `android/SherpaOnnxTtsEngine` del repositorio de sherpa-onnx. El manifiesto lleva:

```xml
<service android:name=".MiVoz" android:exported="true" android:label="@string/app_name">
  <intent-filter>
    <action android:name="android.intent.action.TTS_SERVICE" />
    <category android:name="android.intent.category.DEFAULT" />
  </intent-filter>
  <meta-data android:name="android.speech.tts" android:resource="@xml/tts_engine" />
</service>
```

Android manda la velocidad con 100 como normal. En Piper la duración es `100f / velocidad`.

## Tamaño

sherpa-onnx publica versiones de sus voces Piper en `fp16` (36 MB) e `int8` (21 MB), contra 67 MB la normal. Pueden perder calidad: haz que la persona las oiga antes de elegir. Revisa el límite de descarga vigente en Google Play, o entrega el modelo después de instalar.

## Comprobar

1. Los ids de las 100 frases son iguales a los de la web o del entrenamiento.
2. En un teléfono modesto, generar tarda menos que lo que dura el audio.
3. Se oye bien con pantalla apagada, con llamada entrante y sin internet.
