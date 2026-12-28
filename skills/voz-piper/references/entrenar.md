# De las frases al modelo

Contenido: carpeta · frases · modo ids · cuaderno · medidas · problemas.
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
- Cada sonido debe aparecer unas 30 veces o más (criterio propio). `preparar.py` lista los escasos.
- Aparta 6 frases de `prueba.json` que nunca se entrenan.

## Modo ids

El proyecto genera `ids.json` con **la misma función que usará la app**. El orden que espera Piper es: inicio (`^`), relleno (`_`), y después cada símbolo seguido de relleno, y al final `$`. Con el mapa habitual: `1 0 a 0 b 0 … 2`.

Usa símbolos de un solo carácter. El mapa actual trae cinco dobles (`aɪ`, `aʊ`, `eɪ`, `oʊ`, `ɔɪ`) que sherpa-onnx no acepta.

Escribe para eso un programa corto dentro del proyecto. Debe importar el conversor de la app, sin copiarlo, y fallar si aparece un símbolo que no está en el mapa.

## Cuaderno de Colab

```bash
python3 -B SKILL/scripts/preparar.py mi-voz && python3 -B SKILL/scripts/armar_cuaderno.py mi-voz
```

La persona sube `mi-voz/ENTRENAR-VOZ.ipynb` a [Colab](https://colab.research.google.com), elige GPU T4 y corre cinco pasos: conectar Drive, grabar, oír 8 al azar, entrenar y oír el resultado. Con `OIR-VOZ.ipynb`, en otra pestaña y sin gráfica, oye cómo va sin detener el entrenamiento. Necesita 3 GB libres en Drive. No escribas su contraseña ni inicies su sesión.

Con grabaciones de una persona, se salta el paso 2: pon los WAV en `grabaciones/` y un `metadata.csv` con `f001.wav|texto` o `f001.wav|texto|ids`.

Dentro del cuaderno:

- Qwen3-TTS 1.7B Base clona la muestra y Whisper `large-v3-turbo` revisa cada audio. Compara el texto sin acentos ni signos, la velocidad y el tono. Repite hasta 5 veces lo que salga mal. El clonador cambia de tono entre frases: en un caso real, una salió 5 semitonos más aguda con todas las palabras bien dichas.
- El avance se guarda en Drive cada 20 minutos en dos archivos por turnos. Uno siempre queda completo, y la papelera no se llena.
- Al empezar usa `--model.warmstart_ckpt`; al continuar, `--ckpt_path`. Confundirlos reinicia la cuenta o hereda un ritmo de aprendizaje equivocado.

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
| Falta `monotonic_align` | El paquete de PyPI no trae `core.pyx`; el cuaderno lo baja y lo compila |
| Falta memoria | Baja `lote` a 8 |
| Muchas frases «Fuera» | Lee lo que oyó Whisper: suele ser una sigla, un nombre propio o una cifra |
| NumPy y PyTorch chocan en el paso 4 | Pasa con PyTorch anterior a 2.3 y NumPy 2 (reportado el 2026-12-26 con 2.2.2). El cuaderno fija 2.8.0 con cu126 y los prueba juntos |
| El entrenamiento corre, pero sacar la voz falla con `dynamo` | PyTorch menor a 2.5 en ese entorno. El paso 5 usa uno aparte, con 2.8.0 |
| Sacar la voz falla con `onnxscript` | Falta ese paquete. El cuaderno ya lo instala |
| Parece que terminó, y sigue girando | «Avance guardado en Drive» sale cada 20 minutos. El final dice «Entrenamiento terminado» y la celda deja de girar |
| Las horas no coinciden | Colab escribe la hora UTC, no la local |
| Aviso de menos de 150 pasadas | Ese mínimo es para entrenar desde cero; partiendo de otra voz han funcionado unas 75, según la guía de Piper |
| Voz áspera o metálica | Pocas vueltas, o base `rdh` con voz aguda: prueba `hifi` |
| Ritmo raro en frases cortas | Faltan frases cortas en el entrenamiento |
