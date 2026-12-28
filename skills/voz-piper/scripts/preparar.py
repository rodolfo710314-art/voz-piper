"""Revisa la carpeta de una voz y crea frases.csv. Uso: python3 -B preparar.py CARPETA"""
import json, re, sys, unicodedata, wave
from collections import Counter
from pathlib import Path

PUNTOS = json.loads((Path(__file__).parent / 'colab/puntos.json').read_text(encoding='utf8'))


def leer(p): return p.read_text(encoding='utf8')


def revisar(base):
    """Devuelve (filas, errores, avisos)."""
    errores, avisos = [], []
    v = json.loads(leer(base / 'voz.json'))
    for k in ('nombre', 'modo', 'espeak', 'idioma', 'texto_muestra', 'base', 'vueltas'):
        if not v.get(k): errores.append(f'voz.json: falta «{k}»')
    if not re.fullmatch(r'[a-z0-9_]+', v.get('nombre', '')): errores.append('voz.json: «nombre» solo lleva a-z, 0-9 y _')
    if v.get('modo') not in ('ids', 'texto'): errores.append('voz.json: «modo» es «ids» o «texto»')
    if v.get('base') not in PUNTOS: errores.append(f'voz.json: «base» es una de {", ".join(PUNTOS)}')
    elif PUNTOS[v['base']].get('aviso'): avisos.append(f'Base {v["base"]}: {PUNTOS[v["base"]]["aviso"]}')
    if v.get('vueltas') and not 100 <= v['vueltas'] <= 5000: avisos.append('«vueltas» fuera de 100 a 5000')

    muestra = base / 'muestra.wav'
    if not muestra.exists(): avisos.append('Falta muestra.wav: solo se puede entrenar con grabaciones propias')
    else:
        try:
            with wave.open(str(muestra)) as w: s = w.getnframes() / w.getframerate()
            if not 5 <= s <= 30: avisos.append(f'muestra.wav dura {s:.0f} s; conviene de 10 a 20')
        except wave.Error: avisos.append('muestra.wav no es PCM: no se midió su duración')

    frases = [unicodedata.normalize('NFC', l.strip()) for l in leer(base / 'frases.txt').splitlines()]
    frases = [f for f in frases if f and not f.startswith('#')]
    for f, n in Counter(frases).items():
        if n > 1: errores.append(f'Repetida {n} veces: {f}')
        if '|' in f or '"' in f: errores.append(f'Tiene | o comillas dobles: {f}')
        if re.search(r'\d', f): errores.append(f'Tiene cifras, escríbelas en palabras: {f}')
        if len(f) > 250: avisos.append(f'Muy larga ({len(f)} letras): {f[:60]}…')
    if len(frases) < 300: avisos.append(f'Solo hay {len(frases)} frases; conviene unas 500')

    nuevas = json.loads(leer(base / 'prueba.json')) if (base / 'prueba.json').exists() else []
    if not nuevas: errores.append('Falta prueba.json, con frases que no se entrenan')
    for n in nuevas:
        t = n if isinstance(n, str) else n[0]
        if t in frases: errores.append(f'La frase de prueba está en el entrenamiento: {t}')
        if v.get('modo') == 'ids' and isinstance(n, str): errores.append(f'La frase de prueba no trae ids: {t}')

    ids = {}
    if v.get('modo') == 'ids':
        if not (base / 'ids.json').exists() or not (base / 'simbolos.json').exists():
            errores.append('El modo ids necesita ids.json y simbolos.json')
        else:
            ids = {unicodedata.normalize('NFC', k): x for k, x in json.loads(leer(base / 'ids.json')).items()}
            mapa = {k: (x if isinstance(x, list) else [x]) for k, x in json.loads(leer(base / 'simbolos.json')).items()}
            nombre = {x[0]: k for k, x in mapa.items()}
            ini, rel, fin = (mapa.get(c, [None])[0] for c in '^_$')
            cuenta = Counter()
            for f, x in [(f, ids.get(f)) for f in frases] + [tuple(n) for n in nuevas if not isinstance(n, str)]:
                if not x: errores.append(f'Sin ids: {f}'); continue
                if x[:2] != [ini, rel] or x[-1] != fin or any(i != rel for i in x[1:-1:2]) or len(x) % 2 == 0:
                    errores.append(f'Orden de ids incorrecto (inicio, relleno, símbolo, relleno… fin): {f}')
                raros = {i for i in x if i not in nombre}
                if raros: errores.append(f'Ids fuera del mapa {sorted(raros)}: {f}')
                cuenta.update(i for i in x if i not in (ini, rel, fin))
            escasos = [f'{nombre.get(i, i)!r}:{n}' for i, n in sorted(cuenta.items(), key=lambda p: p[1]) if n < 30]
            if escasos: avisos.append('Sonidos con menos de 30 apariciones: ' + ' '.join(escasos))
            dobles = sorted({nombre[i] for i in cuenta if len(nombre.get(i, '')) > 1})
            if dobles: avisos.append(f'Símbolos de dos letras, que sherpa-onnx no acepta: {" ".join(dobles)}')

    ancho = max(3, len(str(len(frases))))
    filas = [[f'f{i:0{ancho}d}', f] + ([' '.join(map(str, ids.get(f, [])))] if ids else []) for i, f in enumerate(frases, 1)]
    return filas, errores, avisos


def main(base):
    filas, errores, avisos = revisar(base)
    for a in avisos: print('Aviso:', a)
    for e in errores: print('Error:', e)
    if errores: return 1
    (base / 'frases.csv').write_text(''.join('|'.join(f) + '\n' for f in filas), encoding='utf8')
    letras = sum(c.isalnum() for f in filas for c in f[1])
    print(f'{len(filas)} frases, unos {letras / 18 / 60:.0f} minutos de habla. Listo: {base / "frases.csv"}')
    return 0


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    sys.exit(main(Path(sys.argv[1])))
