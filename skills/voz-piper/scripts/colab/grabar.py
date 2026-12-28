"""Graba las frases con la voz de muestra.wav (Qwen3-TTS) y descarta las mal dichas (Whisper).

Corre en Google Colab. Si la sesión se corta, al repetirlo sigue donde se quedó.
"""
import csv, difflib, json, math, re, sys, unicodedata
from pathlib import Path

INTENTOS, LOTE = 5, 4
ESPANOL = True  # las cifras que escribe Whisper se pasan a palabras solo en español
U = ('cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis '
     'diecisiete dieciocho diecinueve veinte veintiuno veintidos veintitres veinticuatro veinticinco '
     'veintiseis veintisiete veintiocho veintinueve').split()
D = 'x x x treinta cuarenta cincuenta sesenta setenta ochenta noventa'.split()
C = ('x ciento doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos '
     'novecientos').split()


def numero(n):
    if n < 30: return U[n]
    if n < 100: return D[n // 10] + (f' y {U[n % 10]}' if n % 10 else '')
    if n == 100: return 'cien'
    if n < 1000: return C[n // 100] + (f' {numero(n % 100)}' if n % 100 else '')
    if n < 1_000_000:
        miles = 'mil' if n < 2000 else f'{numero(n // 1000)} mil'
        return miles + (f' {numero(n % 1000)}' if n % 1000 else '')
    return str(n)


def limpio(t):
    """Texto sin acentos, signos ni espacios, con las cifras en palabras."""
    t = re.sub(r'(?<=\d)[.,\s](?=\d{3}\b)', '', t.lower()).replace('%', ' por ciento ' if ESPANOL else '%')
    if ESPANOL: t = re.sub(r'\d+', lambda m: f' {numero(int(m[0]))} ', t)
    return ''.join(c for c in unicodedata.normalize('NFD', t) if c.isalnum())


def parecido(a, b):
    return difflib.SequenceMatcher(None, limpio(a), limpio(b), autojunk=False).ratio()


def aprobada(texto, oido, segundos):
    """Dice si el audio contiene el texto y va a una velocidad normal. Devuelve (sí o no, parecido)."""
    n, p = len(limpio(texto)), parecido(texto, oido)
    minimo = .92 if n > 25 else .75
    ritmo = n / max(segundos, .1)
    return p >= minimo and (n <= 25 or 9 <= ritmo <= 24) and segundos < 4 + n / 6, round(p, 3)


def tono(a, sr):
    """Tono medio de la voz en Hz (mediana), o 0 si no se encuentra."""
    import numpy as np
    n, paso, corto, largo = int(sr * .04), int(sr * .01), int(sr / 500), int(sr / 80)
    a = np.asarray(a, dtype=np.float64); a = a / max(np.sqrt(np.mean(a ** 2)), 1e-9)
    r = []
    for i in range(0, len(a) - n - largo, paso):
        x, y = a[i:i + n], a[i:i + n + largo]
        ex = float(x @ x)
        if ex < n * .05: continue  # silencio
        f = 2 ** int(np.ceil(np.log2(len(y) + n)))
        c = np.fft.irfft(np.fft.rfft(y, f) * np.conj(np.fft.rfft(x, f)), f)[:largo + 1]
        s = np.concatenate([[0], np.cumsum(y ** 2)])
        c = c / np.sqrt(ex * (s[n:n + largo + 1] - s[:largo + 1]) + 1e-9)
        m = c[corto:].max()
        if m < .6: continue
        # El primer pico casi tan alto como el mejor evita confundir la octava.
        k = next((k for k in range(corto, largo) if c[k] > m * .9 and c[k] >= c[k - 1] and c[k] >= c[k + 1]), 0)
        if k: r.append(sr / k)
    return round(float(np.median(r)), 1) if len(r) > 10 else 0


def en_tono(hz, referencia, texto):
    """Permite de -3 a 3 semitonos frente a la muestra, y hasta 4 en frases cortas, que salen más alegres."""
    if not hz: return False
    s = 12 * math.log2(hz / referencia)
    return -3 <= s <= (4 if len(limpio(texto)) <= 30 else 3)


def main(base):
    global ESPANOL
    v = json.loads((base / 'voz.json').read_text(encoding='utf8'))
    ESPANOL = v['idioma'] == 'Spanish'
    import numpy as np, soundfile as sf, torch
    from qwen_tts import Qwen3TTSModel
    from transformers import pipeline

    voces = base / 'grabaciones'; voces.mkdir(exist_ok=True)
    registro = base / 'grabaciones.json'
    hecho = json.loads(registro.read_text()) if registro.exists() else {}
    a, sr = sf.read(base / 'muestra.wav')
    referencia = tono(a if a.ndim == 1 else a.mean(1), sr)
    print(f'Tono de la muestra: {referencia:.0f} Hz. Revisando lo ya grabado.', flush=True)
    filas = [r for r in csv.reader(open(base / 'frases.csv', encoding='utf8'), delimiter='|')]
    texto_de = {r[0]: r[1] for r in filas}
    for nombre, h in hecho.items():  # grabaciones de una versión que no medía el tono
        if 'tono' in h or nombre not in texto_de or not (voces / f'{nombre}.wav').exists(): continue
        a, sr = sf.read(voces / f'{nombre}.wav')
        h['tono'] = tono(a, sr)
        if h.get('bien') and not en_tono(h['tono'], referencia, texto_de[nombre]): h.update(bien=False, intentos=0)
    registro.write_text(json.dumps(hecho, ensure_ascii=False, indent=0))
    resumen(hecho, referencia)
    if all(hecho.get(r[0], {}).get('bien') for r in filas): return terminar(base, filas, hecho)
    nativo = torch.cuda.is_bf16_supported(including_emulation=False)
    voz = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cuda:0',
                                        dtype=torch.bfloat16 if nativo else torch.float32,
                                        attn_implementation='sdpa')
    oreja = pipeline('automatic-speech-recognition', 'openai/whisper-large-v3-turbo', device='cuda:0',
                     torch_dtype=torch.float16)
    muestra = voz.create_voice_clone_prompt(ref_audio=str(base / 'muestra.wav'), ref_text=v['texto_muestra'])

    for vuelta in range(1, INTENTOS + 1):
        faltan = [r for r in filas if not hecho.get(r[0], {}).get('bien')
                  and hecho.get(r[0], {}).get('intentos', 0) < vuelta]
        faltan.sort(key=lambda r: len(r[1]))  # frases de largo parecido en cada lote
        print(f'Vuelta {vuelta} de {INTENTOS}: {len(faltan)} frases por grabar', flush=True)
        for i in range(0, len(faltan), LOTE):
            lote = faltan[i:i + LOTE]
            audios, sr = voz.generate_voice_clone(text=[r[1] for r in lote], language=[v['idioma']] * len(lote),
                                                  voice_clone_prompt=muestra, max_new_tokens=400)
            for (nombre, texto, *_), a in zip(lote, audios):
                a = np.asarray(a, dtype=np.float32).squeeze()
                oido = oreja({'raw': a.copy(), 'sampling_rate': sr},
                             generate_kwargs={'language': v['idioma'].lower(), 'task': 'transcribe'})['text']
                dicha, p = aprobada(texto, oido, len(a) / sr)
                hz = tono(a, sr)
                bien = dicha and en_tono(hz, referencia, texto)
                antes = hecho.get(nombre, {})
                if bien or 'oido' not in antes:
                    nivel = .1 / max(float(np.sqrt(np.mean(a ** 2))), 1e-4)
                    a = a * min(nivel, .95 / max(float(np.abs(a).max()), 1e-4))
                    sf.write(voces / f'{nombre}.wav', a, sr)
                    antes = {'bien': bien, 'parecido': p, 'oido': oido, 'segundos': round(len(a) / sr, 2),
                             'tono': hz}
                hecho[nombre] = {**antes, 'intentos': vuelta}
            registro.write_text(json.dumps(hecho, ensure_ascii=False, indent=0))
            if i // LOTE % 10 == 0:
                print(f'  {min(i + LOTE, len(faltan))} de {len(faltan)}', flush=True)

    resumen(hecho, referencia)
    terminar(base, filas, hecho)


def resumen(hecho, referencia):
    t = sorted(h['tono'] for h in hecho.values() if h.get('tono'))
    if t:
        fuera = sum(not h.get('bien') for h in hecho.values())
        print(f'Tono de {len(t)} grabaciones: la de en medio, {t[len(t) // 2]:.0f} Hz; de {t[0]:.0f} a {t[-1]:.0f}. '
              f'Por repetir: {fuera}.', flush=True)


def terminar(base, filas, hecho):
    buenas = [r for r in filas if hecho.get(r[0], {}).get('bien')]
    with open(base / 'metadata.csv', 'w', encoding='utf8') as f:
        f.writelines('|'.join([f'{r[0]}.wav', *r[1:]]) + '\n' for r in buenas)
    minutos = sum(hecho[r[0]]['segundos'] for r in buenas) / 60
    print(f'\nListas: {len(buenas)} de {len(filas)} frases, {minutos:.1f} minutos.')
    for r in filas:
        if not hecho.get(r[0], {}).get('bien'):
            h = hecho.get(r[0], {})
            print('  Fuera:', r[1], '| se oyó:', h.get('oido'), '| tono:', h.get('tono'), 'Hz')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
