---
name: voz-piper
description: "Crea, entrena y publica una voz a la medida con Piper TTS (VITS, ONNX) y llévala a Web, extensión de Chrome, Android, iOS, escritorio o servidor. Cubre diseño de la voz, licencias, grabación, cuaderno de Google Colab, exportación, sherpa-onnx y código por plataforma. Úsala siempre que se hable de entrenar, afinar, clonar o cambiar una voz de Piper, de un .onnx de voz, de texto a voz sin internet o de darle voz a un personaje o app, aunque nadie diga «Piper»; también si una voz suena extranjera, plana o con pausas largas. Train, fine-tune and ship a custom Piper TTS voice: use it whenever someone wants an offline text-to-speech voice, a character voice, a voice .onnx file, sherpa-onnx or onnxruntime speech, or has a Piper voice that sounds foreign, flat or slow."
license: MIT
---

# Una voz a la medida con Piper

Un entrenamiento produce dos archivos, `voz.onnx` (unos 63 MB) y `voz.onnx.json`. Los mismos dos sirven en todas las plataformas. Lo que cambia en cada una es quién convierte el texto en sonidos y quién ejecuta el modelo.

```
frases + voz de muestra → grabaciones → entrenamiento → voz.onnx + voz.onnx.json
                                                              │
        Web / extensión · Android · iOS · escritorio · servidor
```

Contesta en el idioma de la persona. Los programas y el cuaderno están en español: si habla otro idioma, traduce los títulos y avisos antes de entregarlos.

## Antes de empezar: cuatro decisiones

Resuélvelas en este orden, porque cambiarlas después obliga a volver a entrenar. Pregunta solo lo que el proyecto no responda.

1. **Carácter de la voz.** Pide adjetivos y lo que nunca debe ser. Cualquier tono es posible: serena, seria, cálida, juguetona. Piper copia el ánimo de las grabaciones, así que todas deben tener el carácter elegido.
2. **Origen y permiso.** ¿De quién es la voz? Lee [references/licencias.md](references/licencias.md) antes de elegir muestra y punto de partida. No clones a una persona sin su permiso.
3. **Plataformas de destino.** Lee solo la guía que toque (tabla de abajo).
4. **Quién convierte el texto en sonidos.** Es la decisión que más errores causa:

| Modo | Quién convierte | Cuándo conviene |
|---|---|---|
| `ids` | Un conversor propio del proyecto, el mismo en todas las plataformas | App cerrada, web, extensión, varias plataformas a la vez |
| `texto` | espeak-ng, incluido en Piper | Servidor, escritorio, o proyecto con licencia GPL |

La voz debe recibir en la app exactamente los símbolos con que se entrenó. Si se entrena con espeak-ng y la app usa otro conversor, la voz se oye extranjera aunque el modelo sea bueno. espeak-ng es GPL-3.0: incluirlo en una app cerrada trae obligaciones.

## Proceso

| Paso | Qué se hace | Cómo se sabe que está bien |
|---|---|---|
| 1. Muestra | 10 a 20 segundos de la voz elegida, con su texto exacto | La persona dice «esa es» |
| 2. Fidelidad | 12 frases nuevas con esa voz, antes de gastar horas | La persona las oye y confirma |
| 3. Frases | Unas 500, unos 27 minutos, del tipo de texto que leerá la app | `preparar.py` no marca errores |
| 4. Grabación | En Colab, con revisión automática de cada audio | 400 o más aprobadas, y 8 al azar bien oídas |
| 5. Entrenamiento | En Colab o en una gráfica NVIDIA | Se oye bien en frases que no se entrenaron |
| 6. Exportación | `voz.onnx` y su `.json` | `probar_voz.mjs` genera un audio correcto |
| 7. Integración | Guía de la plataforma | Se oye en el equipo real, a la velocidad esperada |
| 8. Publicación | Ficha de la voz, tamaño y SHA-256 | La ficha nombra toda la cadena de licencias |

Los pasos 1, 2, 4 y 5 terminan cuando una persona oye y aprueba. Las medidas ayudan a descartar, y no sustituyen al oído.

Para los pasos 3 a 6 lee [references/entrenar.md](references/entrenar.md).

## Plataformas

| Destino | Guía | Ejecuta el modelo |
|---|---|---|
| Página web o extensión de Chrome | [references/web.md](references/web.md) | onnxruntime-web |
| Android (app o voz del sistema) | [references/android.md](references/android.md) | sherpa-onnx u ONNX Runtime |
| iOS, escritorio, servidor, Raspberry Pi | [references/otros.md](references/otros.md) | sherpa-onnx, piper-tts |

## Programas incluidos

`SKILL` es la carpeta de esta Skill. Ninguno descarga nada en el equipo de la persona, salvo los de `colab/`, que corren en Colab.

```bash
python3 -B SKILL/scripts/preparar.py CARPETA          # revisa voz.json y frases.txt, crea frases.csv
python3 -B SKILL/scripts/armar_cuaderno.py CARPETA    # crea el cuaderno para entrenar y otro para oír cómo va
node SKILL/scripts/probar_voz.mjs voz.onnx ids.json salida.wav   # corre desde un proyecto con onnxruntime-web
python3 -B SKILL/scripts/convertir_sherpa.py voz.onnx SALIDA     # copia para sherpa-onnx, más tokens.txt
python3 -B SKILL/scripts/comprobar.py                 # prueba los programas, sin gráfica
```

## Errores que ya costaron tiempo

- **Suena extranjera.** Compara los símbolos que envía la app con los del entrenamiento, y revisa de qué voz se partió. El nombre del modelo no basta: `es_MX-ald-medium` cambió de base en noviembre de 2026 y conservó el nombre.
- **Bajar el tono para volverla de hombre.** La distorsiona y le quita el ánimo. Elige una muestra con el tono correcto.
- **Pausas largas entre frases.** Cada frase se fabricaba al terminar la anterior. Prepara las dos siguientes por adelantado.
- **Pausas en «Jr.» o «3.5».** Un punto no siempre termina la oración: respeta abreviaturas y decimales.
- **Voz de respaldo silenciosa.** Si el modelo falta, avisa. Cambiar a la voz del sistema sin decirlo confunde a todos.
- **Cifras.** «2,828» puede leerse como decimal. Convierte los números en palabras antes de los sonidos.
- **Avisar antes de tiempo que terminó.** Un avance guardado no es el final. Espera «Entrenamiento terminado» y que la celda deje de girar.
- **Ajustes de la voz anterior.** Al cambiarla, quita el cambio de tono y borra el modelo y el audio guardados.
- **Colab se corta.** Guarda el avance en Drive y permite continuar. Los programas incluidos ya lo hacen.

## Qué está comprobado

Di con honestidad en qué estado está cada parte, porque esta guía mezcla experiencia propia y documentación. Al 2026-12-27:

- Comprobado de principio a fin, con una voz en español de México: muestra diseñada con IA, 498 frases, 1.000 vueltas en una T4 de Colab, exportación e integración en una extensión de Chrome. Modo `ids`, base `hifi`. La persona oyó y aprobó el resultado.
- Comprobado sin gráfica: los programas de `scripts/`, con `comprobar.py`. Falta abrir con sherpa-onnx una copia hecha con `convertir_sherpa.py`.
- Con una diferencia: ese entrenamiento corrió con PyTorch 2.2.2, instalado a mano, y la exportación con 2.8.0. El cuaderno usa 2.8.0 en los dos pasos, y el paso 4 falta correrlo así.
- Tomado de la documentación, sin probar: modo `texto`, bases `rdh` y `davefx`, Android, iOS y servidor.

Cuando se compruebe algo nuevo, actualiza esta lista y la guía. Las versiones y licencias cambian: verifica en la fuente antes de afirmarlas.
