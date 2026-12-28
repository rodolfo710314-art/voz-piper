"""Prepara una voz de Piper para sherpa-onnx: copia el modelo con sus datos y crea tokens.txt.

Uso: python3 -B convertir_sherpa.py voz.onnx CARPETA_DE_SALIDA   (necesita voz.onnx.json al lado)

No usa el paquete `onnx`. Un archivo ONNX es un mensaje protobuf, y agregar al final entradas del campo
repetido 14 (metadata_props) equivale a insertarlas. El original no se toca.
"""
import json, shutil, sys
from pathlib import Path


def varint(n):
    b = bytearray()
    while n > 127: b.append(n & 127 | 128); n >>= 7
    return bytes(b + bytes([n]))


def campo(n, dato): return varint(n << 3 | 2) + varint(len(dato)) + dato


def metadatos(ruta):
    """Lee las parejas del campo 14 recorriendo solo el primer nivel del archivo."""
    def entero(f):
        n = d = 0
        while True:
            b = f.read(1)
            if not b: return None
            n |= (b[0] & 127) << d; d += 7
            if b[0] < 128: return n

    r = {}
    with open(ruta, 'rb') as f:
        while (k := entero(f)) is not None:
            tipo = k & 7
            if tipo == 0: entero(f)
            elif tipo == 1: f.seek(8, 1)
            elif tipo == 5: f.seek(4, 1)
            elif tipo == 2:
                largo = entero(f)
                if k >> 3 != 14: f.seek(largo, 1); continue
                d, i, par = f.read(largo), 0, []
                while i < len(d): par.append(d[i + 2:i + 2 + d[i + 1]].decode()); i += 2 + d[i + 1]
                r[par[0]] = par[1]
            else: raise ValueError(f'{ruta} no parece un archivo ONNX')
    return r


def convertir(modelo, salida):
    c = json.loads(Path(f'{modelo}.json').read_text(encoding='utf8'))
    if 'comment' in metadatos(modelo): raise SystemExit('Este modelo ya tiene los datos de sherpa-onnx.')
    # sherpa-onnx cierra el programa si un símbolo tiene más de un carácter (aɪ, aʊ, eɪ, oʊ, ɔɪ).
    simples = {k: v for k, v in c['phoneme_id_map'].items() if len(k) == 1}
    dobles = sorted(set(c['phoneme_id_map']) - set(simples))
    usados = [d for d in dobles if c.get('phoneme_counts', {}).get(d)]
    datos = {
        'model_type': 'vits', 'comment': 'piper', 'has_espeak': 1,
        'language': c.get('language', {}).get('name_english') or c['espeak']['voice'],
        'voice': c['espeak']['voice'], 'n_speakers': c['num_speakers'], 'sample_rate': c['audio']['sample_rate'],
    }
    salida.mkdir(parents=True, exist_ok=True)
    nuevo = salida / Path(modelo).name
    if nuevo.resolve() == Path(modelo).resolve(): raise SystemExit('La salida debe ser otra carpeta.')
    shutil.copyfile(modelo, nuevo)
    with open(nuevo, 'ab') as f:
        for k, v in datos.items(): f.write(campo(14, campo(1, k.encode()) + campo(2, str(v).encode())))
    (salida / 'tokens.txt').write_text(''.join(f'{k} {v[0]}\n' for k, v in simples.items()), encoding='utf8')
    return nuevo, simples, dobles, usados


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    nuevo, simples, dobles, usados = convertir(sys.argv[1], Path(sys.argv[2]))
    print(f'{nuevo}: {nuevo.stat().st_size / 1e6:.1f} MB; tokens.txt: {len(simples)} símbolos.')
    if dobles: print('Quitados por tener dos letras:', ' '.join(dobles))
    if usados: print('Cuidado: la voz se entrenó con', ' '.join(usados), 'y sherpa-onnx dirá mal esos diptongos.')
