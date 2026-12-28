# iOS, escritorio, servidor y Raspberry Pi

Tomado de la documentación de Piper 1.9.2 y sherpa-onnx 2.0.4, consultada el 2026-12-26. **Sin probar por nosotros**, salvo lo que se indique.

## Python, en escritorio, servidor o Raspberry Pi

Instala [piper-tts](https://pypi.org/project/piper-tts/) 1.9.2 con las instrucciones de su proyecto.

```python
import wave
from piper_tts import PiperVoice, SynthesisConfig   # antes de 1.9.0 el paquete se llamaba `piper`

voz = PiperVoice.load("voz.onnx")                   # busca voz.onnx.json al lado
with wave.open("salida.wav", "wb") as w:
    voz.synthesize_wav("Hola, soy Ana.", w, syn_config=SynthesisConfig(length_scale=1.0))
```

`voz.synthesize(texto)` entrega una frase a la vez, útil para empezar a sonar pronto. Convierte el texto con espeak-ng, así que **solo sirve para voces en modo `texto`**. Con una voz en modo `ids`, usa onnxruntime directo, con las mismas tres entradas que en la [guía de web](web.md).

## Servidor HTTP

Piper trae un servidor sencillo, con el extra `http`. Recibe el texto en JSON y devuelve un WAV. Está explicado en la [documentación de Piper](https://github.com/OHF-Voice/piper1-gpl/tree/v1.9.2/docs).

- No tiene contraseña: déjalo en `localhost` detrás de tu propio servidor.
- El texto sale del equipo de la persona. Si la app promete privacidad, no uses servidor.
- `piper-tts` es GPL-3.0. Consulta el efecto antes de distribuirlo.

## C y C++

`libpiper` puede empezar a sonar antes de terminar la frase si el modelo se divide:

Piper trae un programa para dividirlo, `split_voice_for_streaming`. Crea `voz.encoder.onnx` y `voz.decoder.onnx`. Conserva también `voz.onnx`.

## iOS y macOS

- sherpa-onnx tiene ejemplos en `swift-api-examples`, y ONNX Runtime publica su paquete para iOS.
- Las reglas son las de Android: mismo conversor, mismo `tokens.txt`, sonidos entregados por la app.
- GPL-3.0 y la App Store suelen chocar. Evita espeak-ng en una app para iOS.

## Flutter, Node, Go, C#

sherpa-onnx tiene ejemplos en `flutter-examples`, `nodejs-examples`, `go-api-examples` y `dotnet-examples`. Los que terminan en `phonemize` muestran cómo entregar los sonidos.

## Comprobar en cualquier equipo

Genera las mismas 6 frases de `prueba.json` y compáralas con las de Colab. Deben oírse iguales, salvo la variación normal. Si la pronunciación cambia, los ids son distintos: ahí está el error.
