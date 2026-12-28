"""Convierte el avance en NOMBRE.onnx y le hace decir las frases de prueba.json, que nunca vio."""
import json, shutil, subprocess, sys, wave
from pathlib import Path


def copiar(base, trabajo, avance):
    """Copia el avance más nuevo: el de esta sesión si entrenó aquí, o el de Drive.

    Se trabaja sobre una copia porque el entrenamiento puede seguir guardando mientras tanto.
    """
    aqui = sorted(trabajo.glob('lightning_logs/version_*/checkpoints/last.ckpt'), key=lambda f: f.stat().st_mtime)
    if aqui: return shutil.copyfile(aqui[-1], avance)
    nota = json.loads((base / 'avance.json').read_text()) if (base / 'avance.json').exists() else None
    if not nota: sys.exit('Todavía no hay avance: espera la línea «Avance guardado en Drive» del paso 4.')
    shutil.copyfile(base / nota['archivo'], avance)
    if avance.stat().st_size != nota['bytes']: sys.exit('El avance aún se está copiando a Drive. Repite en 5 minutos.')
    return avance


def main(base):
    import numpy as np, torch
    v = json.loads((base / 'voz.json').read_text(encoding='utf8'))
    avance = copiar(base, Path('/content/entreno'), Path('/tmp/avance.ckpt'))
    print('Vueltas de esta voz:', torch.load(avance, map_location='cpu', mmap=True, weights_only=False)['epoch'] + 1, flush=True)
    modelo = base / f"{v['nombre']}.onnx"
    subprocess.check_call([sys.executable, '-m', 'piper_tts.train.export_onnx', '--checkpoint',
                           str(avance), '--output-file', str(modelo)])
    e = json.loads(Path(f'{modelo}.json').read_text(encoding='utf8'))
    escala = [e['inference'][k] for k in ('noise_scale', 'length_scale', 'noise_w')]
    salida = base / 'muestras'
    salida.mkdir(exist_ok=True)
    if v['modo'] == 'ids':
        import onnxruntime as ort
        s = ort.InferenceSession(str(modelo), providers=['CPUExecutionProvider'])
    else:
        from piper_tts import PiperVoice
        voz = PiperVoice.load(str(modelo))
    for i, frase in enumerate(json.loads((base / 'prueba.json').read_text(encoding='utf8')), 1):
        texto, ids = (frase, None) if isinstance(frase, str) else frase
        with wave.open(str(salida / f'{i:02d}.wav'), 'wb') as w:
            if v['modo'] == 'texto': voz.synthesize_wav(texto, w)
            else:
                a = s.run(None, {'input': np.array([ids], np.int64), 'input_lengths': np.array([len(ids)], np.int64),
                                 'scales': np.array(escala, np.float32)})[0].squeeze()
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(e['audio']['sample_rate'])
                w.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())
        print(i, texto)
    print(f'Modelo: {modelo.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
