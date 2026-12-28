# Licencias y origen de una voz

Consultado el 2026-12-26 en `docs/LICENSING.md` y `docs/COMMERCIAL_USE.md` de [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl). No es consejo legal. Para vender un producto, recomienda consultar a un abogado.

## Tres piezas, tres licencias

| Pieza | Licencia | Efecto |
|---|---|---|
| Programa de Piper (entrenar, `piper-tts`) | GPL-3.0 | Usarlo para entrenar no lo mete en la app. Incluirlo en la app sí trae obligaciones |
| espeak-ng y piper-phonemize | GPL-3.0 | Lo mismo: evita incluirlos en una app cerrada |
| Modelo entrenado | La de sus grabaciones y las de su punto de partida | Hay que seguir toda la cadena |

onnxruntime es MIT y sherpa-onnx es Apache 2.0. Desde la versión 2.0.0, sherpa-onnx ya no incluye espeak-ng.

## La cadena

Una voz afinada hereda la historia de su punto de partida. Lee el `MODEL_CARD`: `Dataset` da las grabaciones y `Training` dice de qué voz partió. Repite hasta llegar a «Trained from scratch».

Piper aclara que nadie ha resuelto si un modelo es obra derivada de sus grabaciones, y que no toma postura.

## Puntos de partida

Los cuatro son `medium`, de 22.050 Hz, con 256 símbolos y el mismo mapa de símbolos. Se pueden intercambiar sin cambiar las frases.

| Clave en `voz.json` | Voz | Grabaciones | Uso comercial según Piper |
|---|---|---|---|
| `rdh` | `nl_BE-rdh-medium` | CC0 | En la lista |
| `hifi` | `en_US-hifi_tts_92-medium` | CC BY 4.0 | En la lista; exige dar crédito a Hi-Fi TTS |
| `davefx` | `es_ES-davefx-medium` (partió de rdh) | CC0 | En la lista |
| `ald` | `es_MX-ald-medium` (partió de rdh) | Marcadas Unlicense | **Fuera de la lista.** Piper duda de que quien las subió tenga los derechos |

Piper recomienda `hifi` para voces agudas, porque `rdh` suele dejar defectos en ellas. `davefx` y `ald` partieron de `rdh`.

Evita todo lo que descienda de `lessac` o `ryan`: sus licencias excluyen el uso comercial. Muchas voces se reentrenaron a fines de 2026 con el mismo nombre, así que una copia vieja puede seguir siendo la restringida. Guarda el SHA-256 de lo que uses.

## Voz de muestra

- Persona real: permiso escrito que mencione entrenar un modelo y usarlo comercialmente.
- Voz diseñada con IA: revisa la licencia del modelo y las condiciones de la página que la generó. Qwen3-TTS es Apache 2.0.
- Nunca imites a una persona conocida, a un actor de doblaje ni a un personaje ajeno.

## Ficha que acompaña a la voz

El `.onnx.json` no lleva ningún dato de licencia. Publica siempre un `MODEL_CARD` junto a los dos archivos:

```
# Voz NOMBRE (medium)
* Idioma: es_MX      * Frecuencia: 22.050 Hz      * Hablantes: 1
## Grabaciones
* Origen: (persona con permiso del FECHA, o voz diseñada con MODELO, licencia)
* Cantidad: 480 frases, 26 minutos
## Entrenamiento
* Piper 1.9.2, afinada desde BASE (SHA-256 …), N vueltas
* Créditos que exige la base: …
## Licencia de esta voz
## Archivos: tamaño y SHA-256
```
