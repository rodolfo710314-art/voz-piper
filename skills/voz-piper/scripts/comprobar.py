"""Prueba los programas de la Skill sin gráfica ni internet. Uso: python3 -B comprobar.py"""
import ast, base64, io, json, os, re, subprocess, sys, tempfile, time, wave, zipfile
from pathlib import Path

A = Path(__file__).parent
sys.path.insert(0, str(A / 'colab'))
import convertir_sherpa, entrenar, grabar, preparar, probar

# Whisper escribe cifras, comas y mayúsculas a su manera: eso no debe descartar una frase bien dicha.
si = lambda t, o, s: grabar.aprobada(t, o, s)[0]
assert si('La expropiación petrolera ocurrió en mil novecientos treinta y ocho.', 'La expropiación petrolera ocurrió en 1938.', 4)
assert si('El veinticinco por ciento de cien es veinticinco, o sea, una cuarta parte.', 'El 25% de 100 es 25, o sea, una cuarta parte.', 4)
assert not si('Los mayas observaron el cielo durante siglos.', 'Los mayas observaron el cielo', 2)      # cortada
assert not si('Los mayas observaron el cielo durante siglos.', 'Los mayas observaron el cielo durante siglos.', 9)  # lentísima
assert not si('¡Muy bien!', 'Gracias por ver el video.', 2)                                         # inventada
assert grabar.limpio('Привет, Мир!') == 'приветмир'                                                 # otros alfabetos

# El tono: 340 Hz contra 255 suena agudo aunque las palabras estén bien (caso real, 2026-12-26).
assert not grabar.en_tono(340, 255, 'Los mayas observaron el cielo durante siglos.') and not grabar.en_tono(0, 255, 'Hola')
assert grabar.en_tono(282, 255, 'Los mayas observaron el cielo durante siglos.') and grabar.en_tono(311, 255, '¡Hola! Soy Ana.')

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    # El avance se turna entre dos archivos y nunca apunta a uno incompleto.
    t, b = d / 't', d / 'b'; c = t / 'lightning_logs/version_0/checkpoints'; c.mkdir(parents=True); b.mkdir()
    visto = None
    for n, esperado in ((10, 'a'), (20, 'b'), (30, 'a')):
        (c / 'last.ckpt').write_bytes(b'x' * n); os.utime(c / 'last.ckpt', (time.time() - 100 + n,) * 2)
        visto = entrenar.copiar(t, b, visto); g = entrenar.guardado(b)
        assert g.name == f'avance-{esperado}.ckpt' and g.stat().st_size == n
    entrenar.PARTIDA = 'otra'; assert entrenar.guardado(b) is None
    entrenar.PARTIDA = ''; assert entrenar.guardado(b)

    # Al oír la voz gana el avance de esta sesión; sin él, el de Drive, y uno a medias se rechaza.
    assert probar.copiar(b, t, d / 'x').stat().st_size == 30
    assert probar.copiar(b, d / 'nada', d / 'x').stat().st_size == g.stat().st_size
    g.write_bytes(b'x'); assert entrenar.guardado(b) is None
    for carpeta in (b, d):
        try: probar.copiar(carpeta, d / 'nada', d / 'x')
        except SystemExit: pass
        else: raise AssertionError('Aceptó un avance incompleto')

    # Una carpeta completa en cada modo termina en un cuaderno válido.
    mapa = {'_': [0], '^': [1], '$': [2], ' ': [3], 'a': [14], 'aɪ': [160]}
    for modo in ('ids', 'texto'):
        m = d / modo; m.mkdir()
        v = {'nombre': 'prueba', 'modo': modo, 'espeak': 'es-419', 'idioma': 'Spanish', 'texto_muestra': 'Hola.', 'base': 'hifi', 'vueltas': 1000}
        escribe = lambda n, x: (m / n).write_text(x if isinstance(x, str) else json.dumps(x), encoding='utf8')
        escribe('voz.json', v); escribe('frases.txt', '# comentario\nHola.\nAdiós.\n')
        escribe('prueba.json', [['Nueva.', [1, 0, 14, 0, 2]]] if modo == 'ids' else ['Nueva.'])
        with wave.open(str(m / 'muestra.wav'), 'wb') as w: w.setparams((1, 2, 8000, 0, 'NONE', '')); w.writeframes(bytes(16000 * 12))
        if modo == 'ids': escribe('simbolos.json', mapa); escribe('ids.json', {'Hola.': [1, 0, 14, 0, 2], 'Adiós.': [1, 0, 160, 0, 2]})
        filas, errores, avisos = preparar.revisar(m)
        assert not errores and [f[0] for f in filas] == ['f001', 'f002'] and len(filas[0]) == (3 if modo == 'ids' else 2), errores
        assert any('aɪ' in a for a in avisos) == (modo == 'ids')
        r = subprocess.run([sys.executable, '-B', str(A / 'armar_cuaderno.py'), str(m)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr + r.stdout
        celdas = [x['source'] for x in json.loads((m / 'ENTRENAR-VOZ.ipynb').read_text(encoding='utf8'))['cells'] if x['cell_type'] == 'code']
        oir = [x['source'] for x in json.loads((m / 'OIR-VOZ.ipynb').read_text(encoding='utf8'))['cells'] if x['cell_type'] == 'code']
        assert len(oir) == 1 and 'VOZ-prueba' in oir[0] and 'DATOS' not in oir[0]
        for x in celdas + oir:  # cada paquete con su versión fija
            for l in re.findall(r'pip (?:-q )?install (.*)', x):
                sueltos = [p for p in re.sub(r'--?[\w-]+( cu126| cpu| /\S+)?', '', l.split('&&')[0]).split() if '==' not in p]
                assert not sueltos, sueltos
        for x in celdas + oir: ast.parse(re.sub(r'^[!%].*$', 'pass', x, flags=re.M))
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(re.search(r'DATOS := "([^"]+)"', celdas[0])[1])))
        assert {'grabar.py', 'entrenar.py', 'probar.py', 'puntos.json', 'voz.json', 'frases.csv', 'muestra.wav', 'prueba.json'} <= set(z.namelist())
        assert ('simbolos.json' in z.namelist()) == (modo == 'ids') and 'VOZ-prueba' in celdas[0]
        nuevo, sigue = (entrenar.orden('py', m, m, p, v) for p in (None, m / 'x'))
        assert '--model.warmstart_ckpt' in nuevo and '--ckpt_path' not in nuevo and ('phoneme_ids' in nuevo) == (modo == 'ids')
        assert '--ckpt_path' in sigue and '--model.warmstart_ckpt' not in sigue
        escribe('frases.txt', 'Hola.\nHola.\nSon 3.\nNueva.\n')
        malos = ' '.join(preparar.revisar(m)[1])
        assert all(x in malos for x in ('Repetida', 'cifras', 'frase de prueba')), malos

    # sherpa-onnx: los datos quedan al final, el original no cambia y no hay símbolos dobles.
    o = d / 'v.onnx'; o.write_bytes(b'\x08\x08' + convertir_sherpa.campo(7, b'g' * 300))
    antes = o.read_bytes()
    Path(f'{o}.json').write_text(json.dumps({'phoneme_id_map': mapa, 'espeak': {'voice': 'es-419'}, 'num_speakers': 1, 'audio': {'sample_rate': 22050}, 'phoneme_counts': {'aɪ': 5}}))
    nuevo, _, dobles, usados = convertir_sherpa.convertir(str(o), d / 's')
    assert o.read_bytes() == antes and nuevo.read_bytes().startswith(antes) and dobles == usados == ['aɪ']
    x = convertir_sherpa.metadatos(nuevo)
    assert x['comment'] == 'piper' and x['sample_rate'] == '22050' and x['voice'] == 'es-419'
    lineas = (d / 's/tokens.txt').read_text(encoding='utf8').splitlines()
    assert '  3' in lineas and 'a 14' in lineas and not any('aɪ' in l for l in lineas)
print('Todo bien')
