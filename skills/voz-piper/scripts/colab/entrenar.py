"""Entrena una voz con Piper. Corre en Google Colab.

Guarda el avance en Drive cada 20 minutos. Si la sesión se corta, al repetirlo sigue desde ahí.
"""
import hashlib, json, shutil, subprocess, sys, threading, time, urllib.request
from pathlib import Path

PUNTOS = json.loads((Path(__file__).parent / 'puntos.json').read_text(encoding='utf8'))
PARTIDA = ''  # base elegida en voz.json; un avance hecho desde otra no se continúa


def orden(python, base, trabajo, punto, v):
    """Comando de Piper 1.9.2. `punto` es el avance guardado, o None para empezar."""
    o = {
        'data.voice_name': v['nombre'], 'data.csv_path': base / 'metadata.csv', 'data.audio_dir': trabajo / 'grabaciones',
        'data.cache_dir': trabajo / 'cache', 'data.config_path': base / f"{v['nombre']}.onnx.json",
        'data.espeak_voice': v['espeak'],
        'data.num_symbols': 256, 'data.batch_size': v.get('lote', 16), 'data.validation_split': 0.05, 'data.num_workers': 2,
        'data.length_bucketing': 'true', 'model.sample_rate': 22050, 'model.mos_metric': 'none',
        'trainer.max_epochs': v['vueltas'], 'trainer.check_val_every_n_epoch': 10,
        'trainer.default_root_dir': trabajo, 'trainer.accelerator': 'gpu', 'trainer.devices': 1,
    }
    if v['modo'] == 'ids': o |= {'data.dataset_type': 'phoneme_ids', 'data.phonemes_path': base / 'simbolos.json'}
    if punto: o['ckpt_path'] = punto
    else: o['model.warmstart_ckpt'] = trabajo / 'base.ckpt'
    return [python, '-m', 'piper_tts.train', 'fit', *(x for k, v in o.items() for x in (f'--{k}', str(v)))]


def ultimo(trabajo):
    p = sorted(trabajo.glob('lightning_logs/version_*/checkpoints/last.ckpt'), key=lambda f: f.stat().st_mtime)
    return p[-1] if p else None


def guardado(base):
    """Ruta del último avance completo en Drive, o None."""
    nota = base / 'avance.json'
    if not nota.exists(): return None
    n = json.loads(nota.read_text())
    if n.get('base') != PARTIDA: return None
    p = base / n['archivo']
    return p if p.exists() and p.stat().st_size == n['bytes'] else None


def copiar(trabajo, base, visto, espera=5):
    """Copia a Drive el último avance, cuando ya se terminó de escribir.

    Usa dos archivos por turnos: uno siempre queda completo. Escribe encima en vez de reemplazar,
    porque Drive manda a la papelera cada archivo reemplazado (849 MB) y se llenaría.
    """
    p = ultimo(trabajo)
    if not p or p.stat().st_mtime == visto or time.time() - p.stat().st_mtime < espera: return visto
    marca, actual = p.stat().st_mtime, guardado(base)
    destino = base / ('avance-b.ckpt' if actual and actual.name == 'avance-a.ckpt' else 'avance-a.ckpt')
    shutil.copyfile(p, destino)
    if not p.exists() or p.stat().st_mtime != marca: return visto  # cambió a media copia
    (base / 'avance.json').write_text(json.dumps({'archivo': destino.name, 'bytes': destino.stat().st_size,
                                                  'base': PARTIDA}))
    print('  Avance guardado en Drive', time.strftime('%H:%M'), flush=True)
    return marca


def main(python, base, trabajo):
    v = json.loads((base / 'voz.json').read_text(encoding='utf8'))
    global PARTIDA
    PARTIDA = v['base']
    inicio = PUNTOS[PARTIDA]
    trabajo.mkdir(parents=True, exist_ok=True)
    shutil.copytree(base / 'grabaciones', trabajo / 'grabaciones', dirs_exist_ok=True)
    punto, previo = None, guardado(base)
    if previo:
        punto = trabajo / 'seguir.ckpt'
        shutil.copyfile(previo, punto)
        print('Sigue desde el avance guardado.')
    elif not (trabajo / 'base.ckpt').exists():
        print('Descargando el punto de partida (849 MB)…', flush=True)
        urllib.request.urlretrieve(inicio['url'], trabajo / 'base.tmp')
        with open(trabajo / 'base.tmp', 'rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != inicio['sha256']: sys.exit('La descarga llegó dañada.')
        (trabajo / 'base.tmp').rename(trabajo / 'base.ckpt')

    fin, visto = threading.Event(), [None]

    def vigilar():
        while not fin.wait(60 if visto[0] is None else 1200):
            try: visto[0] = copiar(trabajo, base, visto[0])
            except OSError as e: print('  No se pudo guardar el avance:', e, flush=True)

    hilo = threading.Thread(target=vigilar, daemon=True)
    hilo.start()
    try: codigo = subprocess.call(orden(python, base, trabajo, punto, v))
    finally:
        fin.set(); hilo.join(); copiar(trabajo, base, visto[0], espera=0)
    print('Entrenamiento terminado.' if codigo == 0 else f'Se detuvo con el código {codigo}.')
    return codigo


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])))
