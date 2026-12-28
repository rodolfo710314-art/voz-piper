# De las frases al modelo

Contenido: carpeta · frases · modo ids · revisar · cuaderno · medidas · problemas.
Fuente del entrenador: `docs/TRAINING.md` de Piper 1.9.2, consultada el 2026-12-26.

## Carpeta de trabajo

Guárdala fuera de git si la voz es privada.

```
mi-voz/
├── voz.json       configuración
├── muestra.wav    10 a 20 segundos de la voz
├── frases.txt     una frase por línea; # para comentarios
├── ids.json       solo modo ids: {"frase": [1, 0, …, 2]}
├── simbolos.json  solo modo ids: el phoneme_id_map
└── prueba.json    modo ids: [["frase nueva", [ids]]]; modo texto: ["frase nueva"]
```

```json
{
  "nombre": "leo",
  "modo": "ids",
  "espeak": "es-419",
  "idioma": "Spanish",
  "texto_muestra": "Lo que dice muestra.wav, palabra por palabra.",
  "base": "hifi",
  "vueltas": 1000,
  "lote": 16
}
```

`idioma` es el nombre en inglés que usan Qwen3-TTS y Whisper. `espeak` se escribe en el modelo también en modo `ids`.

## Frases

- Unas 500, de 3 a 15 segundos cada una, escritas para este proyecto. No copies textos con derechos.
- Mezcla: lectura seria, diálogo, preguntas, exclamaciones, frases muy cortas y las que la voz dirá a diario.
- Sin cifras, siglas raras ni símbolos: escríbelos en palabras. Así el texto coincide con lo que se oye.
- Evita palabras que tu conversor pronuncie mal, o corrige antes el conversor.
- Cada sonido debe aparecer unas 30 veces o más (criterio propio). La revisión lista los escasos.
- Aparta 6 frases de `prueba.json` que nunca se entrenan.

## Modo ids

El proyecto genera `ids.json` con **la misma función que usará la app**. El orden que espera Piper es: inicio (`^`), relleno (`_`), y después cada símbolo seguido de relleno, y al final `$`. Con el mapa habitual: `1 0 a 0 b 0 … 2`.

Usa símbolos de un solo carácter. El mapa actual trae cinco dobles (`aɪ`, `aʊ`, `eɪ`, `oʊ`, `ɔɪ`) que sherpa-onnx no acepta.

Escribe para eso un programa corto dentro del proyecto. Debe importar el conversor de la app, sin copiarlo, y fallar si aparece un símbolo que no está en el mapa.

## Revisar antes de grabar

El programa que revisa la carpeta debe detenerse si encuentra:

- Frases repetidas, con cifras, con `|` o con comillas dobles.
- Una frase de `prueba.json` que también está en el entrenamiento.
- En modo `ids`: una frase sin ids, un id fuera del mapa o un orden distinto al de arriba.

Avisa, sin detenerse, de frases de más de 250 letras, sonidos con menos de 30 apariciones y símbolos de dos letras. Al final crea `frases.csv`, con `f001|texto` o `f001|texto|ids`.

## Cuaderno de Colab

La persona lo sube a [Colab](https://colab.research.google.com), elige GPU T4 y corre cinco pasos. Necesita 3 GB libres en Drive. No escribas su contraseña ni inicies su sesión. El cuaderno lleva la voz de muestra: no se publica.

| Paso | Qué hace |
|---|---|
| 1. Conectar | Comprueba la gráfica, conecta Drive y copia ahí la carpeta de trabajo |
| 2. Grabar | Clona la muestra con Qwen3-TTS 1.7B Base y revisa cada audio con Whisper `large-v3-turbo` |
| 3. Oír 8 al azar | La persona confirma que todas suenan a la voz elegida |
| 4. Entrenar | Parte de un punto de partida y guarda el avance en Drive |
| 5. Oír la voz | Exporta el avance y dice las frases de `prueba.json` |

Haz también un cuaderno chico con el paso 5, para otra pestaña y sin gráfica. Así se oye cómo va sin detener el entrenamiento.

Con grabaciones de una persona se salta el paso 2: los WAV van en `grabaciones/`, con un `metadata.csv` de `f001.wav|texto` o `f001.wav|texto|ids`.

### Versiones que se entienden

Usa un entorno de Python 3.12 por paso, y fija cada versión. Sigue las instrucciones de instalación de cada proyecto.

| Paso | Paquetes |
|---|---|
| Grabar | [qwen-tts](https://pypi.org/project/qwen-tts/) 0.1.1, soundfile 0.14.0 |
| Entrenar | [piper-tts](https://pypi.org/project/piper-tts/) 1.9.2 con su extra `train`, PyTorch 2.8.0 para CUDA 12.6, onnxruntime 1.32.0, setuptools 84.2.1 |
| Oír | Los de entrenar, con PyTorch 2.8.0 para CPU y onnxscript 0.7.2 |

El paquete de Piper no trae `core.pyx`, de `monotonic_align`. Está en su [repositorio](https://github.com/OHF-Voice/piper1-gpl/tree/v1.9.2/src/piper_tts/train/vits/monotonic_align), y hay que compilarlo con Cython en los entornos de entrenar y de oír. Antes de entrenar, comprueba que PyTorch y NumPy pasen datos a la gráfica juntos.

### Revisar cada grabación

- Compara lo que oyó Whisper con la frase, sin acentos, signos ni espacios, y con las cifras en palabras. Pide 92 % de parecido, o 75 % en frases de 25 letras o menos.
- La velocidad normal va de 9 a 24 letras por segundo.
- Mide el tono medio contra la muestra. Acepta 3 semitonos de diferencia, o 4 hacia arriba en frases cortas. El clonador cambia de tono entre frases: en un caso real, una salió 5 semitonos más aguda con todas las palabras bien dichas.
- Repite hasta 5 veces lo que salga mal, y anota cada resultado en Drive para continuar si Colab se corta.
- Iguala el volumen de los audios aprobados.

### Opciones del entrenador

| Opción | Valor |
|---|---|
| `data.csv_path`, `data.audio_dir`, `data.cache_dir`, `data.config_path` | Rutas de la carpeta de trabajo; `config_path` será el `.json` de la voz |
| `data.voice_name`, `data.espeak_voice` | Los de `voz.json` |
| `data.num_symbols` | 256 |
| `data.batch_size` | 16 en una T4 |
| `data.validation_split` | 0.05 |
| `data.dataset_type`, `data.phonemes_path` | Solo modo `ids`: `phoneme_ids` y `simbolos.json` |
| `model.sample_rate` | 22050 |
| `trainer.max_epochs` | Las vueltas elegidas |
| `trainer.check_val_every_n_epoch` | 10 |
| `model.warmstart_ckpt` | Punto de partida, solo la primera vez |
| `ckpt_path` | El avance guardado, para continuar |

Confundir las dos últimas reinicia la cuenta o hereda un ritmo de aprendizaje equivocado.

### Guardar el avance

Cada avance pesa unos 846 MB. Cópialo a Drive cada 20 minutos, en dos archivos por turnos, y anota cuál quedó completo y su tamaño. Escribe encima: si se reemplaza el archivo, Drive manda el anterior a la papelera y se llena. Al continuar, usa solo un avance cuyo tamaño coincida con lo anotado y que haya partido de la misma base.

### Puntos de partida

Comprueba el SHA-256 después de bajar el archivo (849 MB). Las licencias están en [licencias.md](licencias.md).

| Base | Descarga | SHA-256 |
|---|---|---|
| `hifi` | [archivo](https://huggingface.co/datasets/rhasspy/piper-checkpoints/resolve/main/en/en_US/hifi_tts_92/medium/epoch%3D3642-val_mel%3D0.3319.ckpt) | `1cf854279c5cd05edab8f749e9f17247adab05c73348edd74f75ab85f2b72c28` |
| `rdh` | [archivo](https://huggingface.co/datasets/rhasspy/piper-checkpoints/resolve/main/nl/nl_BE/rdh/medium/epoch%3D2999-step%3D690000.ckpt) | `cae1e24bedad94a1ad14961d427d88044d3ef572bdaaac4157ca12aba01172a1` |
| `davefx` | [archivo](https://huggingface.co/datasets/rhasspy/piper-checkpoints/resolve/main/es/es_ES/davefx/medium/epoch%3D1999-step%3D92000.ckpt) | `f675054bcc53a4b763fcbc5f0a665afbae0fd7608d7c4f9f9d855597f7cdd018` |
| `ald` | [archivo](https://huggingface.co/datasets/rhasspy/piper-checkpoints/resolve/main/es/es_MX/ald/medium/epoch%3D3799-step%3D114000.ckpt) | `1afa052496aa7d339c6faacf8a605609639b51f58e0814a16c35d8d31120faf4` |

## Cuánto entrenar

| Audio | Vueltas |
|---|---|
| Menos de 5 horas | 2.000 según la guía de Piper, con ejemplos de 0,9 a 4 horas |
| Media hora | 1.000. Con 498 frases (30 minutos) dieron una voz aprobada; 2.000 si suena áspera |

Elige el número antes de empezar: el ritmo de aprendizaje se calcula con él. Alargar un entrenamiento terminado rinde poco; empieza otro.

Tiempo: una RTX 3090 tarda unos 25 segundos por vuelta y por hora de audio. Media hora de audio y 1.000 vueltas son 3,5 horas ahí. En una T4 gratis de Colab, 30 minutos de audio y 1.000 vueltas tardaron entre 7 y 9 horas (caso real). Colab puede cortar antes; el avance queda en Drive.

Lugares: Colab T4 gratis; Hugging Face Jobs A10G a 1 USD por hora (precio visto el 2026-12-26). Pide permiso antes de gastar.

## Elegir y medir

- Empieza por el último avance y compáralo de oído con los de mejor `val_mel`.
- Oye frases nuevas. Las del entrenamiento siempre suenan mejor.
- `val_mos` no sirve para comparar idiomas, y casi no nota una palabra mal dicha.
- Medidas útiles contra la muestra: tono medio, movimiento del tono en semitonos y letras por segundo. En un caso real: 251 Hz, 9,2 y 17,3 en la muestra; 266, 9,1 y 18,1 en 12 frases nuevas; y de 251 a 292 Hz en la voz ya entrenada.

## Problemas conocidos

| Síntoma | Causa y arreglo |
|---|---|
| `data_type` no se reconoce | La guía tiene un error: la opción es `--data.dataset_type` |
| Falta `monotonic_align` | El paquete de PyPI no trae `core.pyx`; hay que compilarlo aparte |
| Falta memoria | Baja `lote` a 8 |
| Muchas frases «Fuera» | Lee lo que oyó Whisper: suele ser una sigla, un nombre propio o una cifra |
| NumPy y PyTorch chocan en el paso 4 | Pasa con PyTorch anterior a 2.3 y NumPy 2 (reportado el 2026-12-26 con 2.2.2). Fija 2.8.0 con CUDA 12.6 y pruébalos juntos |
| El entrenamiento corre, pero sacar la voz falla con `dynamo` | PyTorch menor a 2.5 en ese entorno. Usa un entorno aparte para el paso 5, con 2.8.0 |
| Sacar la voz falla con `onnxscript` | Falta ese paquete en el entorno del paso 5 |
| Parece que terminó, y sigue girando | Un avance guardado no es el final. Haz que el cuaderno escriba «Entrenamiento terminado», y espera a que la celda deje de girar |
| Las horas no coinciden | Colab escribe la hora UTC, no la local |
| Aviso de menos de 150 pasadas | Ese mínimo es para entrenar desde cero; partiendo de otra voz han funcionado unas 75, según la guía de Piper |
| Voz áspera o metálica | Pocas vueltas, o base `rdh` con voz aguda: prueba `hifi` |
| Ritmo raro en frases cortas | Faltan frases cortas en el entrenamiento |
