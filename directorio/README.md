# Voz Piper

[Español abajo](#en-español)

A skill that helps Claude create, train and ship a custom [Piper](https://github.com/OHF-Voice/piper1-gpl) text-to-speech voice for your project. The voice can be designed with AI, recorded by someone who gave permission, or your own. You start with 10 to 20 seconds of a voice and end with two files, `voice.onnx` (about 63 MB) and its `.json`. They run offline on the web, in a Chrome extension, on Android, iOS, desktop or a server.

It was written while creating the voice of a cheerful Mexican Spanish character that reads aloud to students. That voice was designed with AI and copies no real person. It took 498 recorded sentences, 1,000 epochs and 7 to 9 hours on a free Google Colab T4. The skill is written in Spanish. Claude answers in your language.

## What you can ask

- "I want a custom voice for my app, with the character I choose: calm, serious, playful. It has to work offline."
- "My Piper voice sounds foreign. Why?"
- "Put this voice.onnx in my Chrome extension."
- "Can I sell an app with this voice?"

## How it works

1. You choose the character, the origin of the voice and where it will run.
2. Claude writes about 500 sentences and checks them.
3. Claude writes with you a Google Colab notebook. You upload it and run five steps from your own Google account.
4. The notebook records the sentences, discards the ones with wrong words, speed or pitch, trains the voice and lets you hear it.
5. Claude puts the voice in your app and writes its model card.

You listen and approve at every stage. Measurements help to discard bad audio, and your ear decides.

## What this edition contains

This edition is a guide: text only. It has no programs, no hooks and no servers. It runs nothing, downloads nothing and sends nothing by itself.

Claude uses the guide to write the programs in your own project, and you see them before they run. The guide tells you what the Colab notebook needs: Qwen3-TTS and Whisper models, the Piper trainer, one Piper checkpoint (849 MB) and 3 GB free in your own Google Drive. The voice sample and the recordings stay in your Google account. The notebook contains the voice sample, so do not publish it.

The author also keeps a full edition with ready-made programs in the [same repository](https://github.com/rodolfo710314-art/voz-piper). It is separate, and this plugin does not use it.

More detail: [Privacy](PRIVACY.md).

## Using voices responsibly

Clone a real person only with their written permission. The skill tells Claude not to imitate public figures, dubbing actors or characters that belong to someone else. `references/licencias.md` explains the licenses of each piece. It is not legal advice.

## What has been tested

- Tested from start to finish: Mexican Spanish, own text-to-sound converter, `hifi` checkpoint, Chrome extension.
- One difference: that training ran on PyTorch 2.2.2, installed by hand. The guide recommends 2.8.0, tested for the export step only.
- Taken from the documentation and not tested: espeak-ng mode, the other checkpoints, Android, iOS and server.

## Credits

**Made by a person and an AI.** Rodolfo brought the idea, chose the character of the voice, listened at every step and decided when it was ready. Claude Opus 5.6 (effort level "high") wrote the programs and the guide, and corrected them with what Rodolfo found. RZStudio promotes this way of working and invites you to try it.

- Author: Rodolfo Gonzalez (RZStudio).
- It relies on Piper (GPL-3.0), Qwen3-TTS (Apache 2.0) and Whisper (MIT). None of their code is included here.

This is an independent community project. It is not an official product of Anthropic or of the Piper project. License: MIT.

---

## En español

Una Skill para que Claude te ayude a crear una voz a la medida de tu proyecto con Piper, entrenarla y publicarla. La voz puede estar diseñada con IA, ser de una persona que dio su permiso, o ser la tuya. Empiezas con 10 a 20 segundos de una voz y terminas con dos archivos que hablan sin internet en la web, una extensión de Chrome, Android, iOS, escritorio o un servidor.

Se escribió mientras se creaba la voz de un personaje alegre, con acento de México, que lee en voz alta a estudiantes. Esa voz se diseñó con IA y no copia a ninguna persona. Llevó 498 frases, 1.000 vueltas y de 7 a 9 horas en una T4 gratis de Google Colab.

**Qué puedes pedir**

- «Quiero una voz a la medida para mi app, con el carácter que yo elija: serena, seria, juguetona. Y que funcione sin internet.»
- «Mi voz de Piper suena extranjera. ¿Por qué?»
- «Pon este voz.onnx en mi extensión de Chrome.»
- «¿Puedo vender una app con esta voz?»

**Qué contiene esta edición**

Es solo una guía, en texto. No trae programas, y por sí sola no corre, no baja y no envía nada. Claude la usa para escribir contigo los programas en tu proyecto, y los ves antes de correrlos. La muestra y las grabaciones se quedan en tu cuenta de Google. El cuaderno lleva la voz de muestra: no lo publiques. Más detalle: [Privacidad](PRIVACY.md#privacidad).

El autor tiene una edición completa, con programas listos, en el [mismo repositorio](https://github.com/rodolfo710314-art/voz-piper). Va aparte, y este plugin no la usa.

**Uso responsable.** Clona a una persona real solo con su permiso por escrito. No imites a figuras públicas, actores de doblaje ni personajes ajenos.

**Hecho entre una persona y una IA.** Rodolfo puso la idea, eligió el carácter de la voz, la oyó en cada paso y decidió cuándo estaba lista. Claude Opus 5.6 («Esfuerzo alto») escribió los programas y la guía, y corrigió con lo que Rodolfo encontraba. RZStudio promueve esta forma de trabajar y te invita a probarla.

Autor: Rodolfo Gonzalez (RZStudio). Es un proyecto independiente de la comunidad, sin carácter oficial de Anthropic ni de Piper.
