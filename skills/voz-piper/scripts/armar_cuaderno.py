"""Junta la carpeta de una voz y los programas en un cuaderno de Colab.

Uso: python3 -B armar_cuaderno.py CARPETA   (antes, preparar.py). El cuaderno lleva la voz: no lo publiques.
Crea ENTRENAR-VOZ.ipynb, y OIR-VOZ.ipynb para oír cómo va sin detener el entrenamiento.
"""
import base64, io, json, sys, zipfile
from pathlib import Path

import preparar

if len(sys.argv) != 2: sys.exit(__doc__)
base = Path(sys.argv[1])
if preparar.main(base): sys.exit('Corrige los errores antes de armar el cuaderno.')
v = json.loads((base / 'voz.json').read_text(encoding='utf8'))
carpeta = f"VOZ-{v['nombre']}"

bulto = io.BytesIO()
with zipfile.ZipFile(bulto, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted((Path(__file__).parent / 'colab').glob('*.*')): z.write(p, p.name)
    for n in ('voz.json', 'frases.csv', 'prueba.json', 'simbolos.json', 'muestra.wav'):
        if (base / n).exists(): z.write(base / n, n)
datos = base64.b64encode(bulto.getvalue()).decode()


def texto(t): return {'cell_type': 'markdown', 'metadata': {}, 'source': t.strip()}
def codigo(t, titulo):
    return {'cell_type': 'code', 'metadata': {'cellView': 'form'}, 'execution_count': None, 'outputs': [],
            'source': f'#@title {titulo}\n{t.strip()}'}


# Se usa en el paso 5 y en el cuaderno para oír sin detener el entrenamiento.
OIR = '''
# Entorno aparte: sacar la voz pide PyTorch 2.5 o más, y el del entrenamiento puede ser otro.
!pip -q install uv==0.14.0
!uv venv -q --allow-existing --python 3.12 /content/salida && uv pip install -q --torch-backend cpu --python /content/salida/bin/python "piper-tts[train]==1.9.2" "torch==2.8.0" "onnxruntime==1.32.0" "onnxscript==0.7.2" "setuptools==84.2.1"
import glob
d = glob.glob('/content/salida/lib/python3*/site-packages/piper_tts/train/vits/monotonic_align')[0]
!cd "{d}" && wget -q -O core.pyx https://raw.githubusercontent.com/OHF-Voice/piper1-gpl/v1.9.2/src/piper_tts/train/vits/monotonic_align/core.pyx && echo "79c45161d0e9cba9a1c97b644260885f79eac5d0e982e427c7157a9b1e2e1673  core.pyx" | sha256sum -c --quiet && mkdir -p monotonic_align && /content/salida/bin/cythonize -i core.pyx > /dev/null 2>&1 && mv core*.so monotonic_align/
!/content/salida/bin/python "$BASE/probar.py" "$BASE"
import json
from IPython.display import Audio, display
for i, t in enumerate(json.load(open(f'{BASE}/prueba.json', encoding='utf8')), 1):
    print(t if isinstance(t, str) else t[0]); display(Audio(f'{BASE}/muestras/{i:02d}.wav'))
'''

celdas = [
    texto(f'''
# La voz «{v['nombre']}»
Este cuaderno crea una voz de Piper. Pulsa el botón ▶ de cada paso, en orden, y espera a que termine antes del siguiente.

Antes de empezar: menú **Entorno de ejecución → Cambiar tipo de entorno de ejecución → GPU T4 → Guardar**.

Si Colab se desconecta, vuelve a correr el paso 1 y después el paso donde ibas. Todo sigue donde se quedó, porque se guarda en tu Drive, en la carpeta `{carpeta}`.
'''),
    codigo(f'''
import base64, io, os, shutil, subprocess, zipfile
from google.colab import drive
if subprocess.run(['nvidia-smi'], capture_output=True).returncode: raise SystemExit('Falta la gráfica. Elige GPU T4 en el menú Entorno de ejecución.')
drive.mount('/content/drive')
BASE = '/content/drive/MyDrive/{carpeta}'
os.makedirs(BASE, exist_ok=True)
zipfile.ZipFile(io.BytesIO(base64.b64decode(DATOS := "{datos}"))).extractall(BASE)
libre = shutil.disk_usage('/content/drive/MyDrive').free / 1e9
print(f'Listo. Espacio libre en Drive: {{libre:.1f}} GB.', '' if libre > 3 else 'Hacen falta al menos 3 GB: libera espacio antes de seguir.')
''', 'Paso 1. Conectar tu Drive (1 minuto)'),
    codigo('''
!pip -q install uv==0.14.0
!uv venv -q --allow-existing --python 3.12 /content/voz && uv pip install -q --python /content/voz/bin/python "qwen-tts==0.1.1" "soundfile==0.14.0"
!/content/voz/bin/python "$BASE/grabar.py" "$BASE"
''', 'Paso 2. Grabar las frases'),
    codigo('''
import json, random
from IPython.display import Audio, display
hecho = json.load(open(f'{BASE}/grabaciones.json'))
frases = dict(l.split('|')[:2] for l in open(f'{BASE}/frases.csv', encoding='utf8'))
for n in random.sample([k for k, v in hecho.items() if v['bien']], 8):
    print(frases[n], f"({hecho[n].get('tono', 0):.0f} Hz)"); display(Audio(f'{BASE}/grabaciones/{n}.wav'))
''', 'Paso 3. Oír 8 frases al azar. ¿Todas suenan a la voz elegida?'),
    codigo('''
!pip -q install uv==0.14.0
# La versión se fija para que PyTorch, NumPy y la CUDA de Colab se entiendan. La línea siguiente lo prueba.
!uv venv -q --allow-existing --python 3.12 /content/piper && uv pip install -q --torch-backend cu126 --python /content/piper/bin/python "piper-tts[train]==1.9.2" "torch==2.8.0" "onnxruntime==1.32.0" "onnxscript==0.7.2" "setuptools==84.2.1"
!/content/piper/bin/python -c "import numpy, torch; assert torch.from_numpy(numpy.ones(2)).cuda().cpu().numpy().sum() == 2; print('Gráfica lista:', torch.cuda.get_device_name(), '· PyTorch', torch.__version__, '· NumPy', numpy.__version__)"
%cd -q /content
import glob
d = glob.glob('/content/piper/lib/python3*/site-packages/piper_tts/train/vits/monotonic_align')[0]
!cd "{d}" && wget -q -O core.pyx https://raw.githubusercontent.com/OHF-Voice/piper1-gpl/v1.9.2/src/piper_tts/train/vits/monotonic_align/core.pyx && echo "79c45161d0e9cba9a1c97b644260885f79eac5d0e982e427c7157a9b1e2e1673  core.pyx" | sha256sum -c --quiet && mkdir -p monotonic_align && /content/piper/bin/cythonize -i core.pyx > /dev/null 2>&1 && mv core*.so monotonic_align/
!/content/piper/bin/python "$BASE/entrenar.py" /content/piper/bin/python "$BASE" /content/entreno
''', 'Paso 4. Entrenar (varias horas; se puede repetir en varios días)'),
    codigo(OIR, 'Paso 5. Oír la voz nueva (cuando el paso 4 ya no gire)'),
]
nb = {'nbformat': 4, 'nbformat_minor': 0, 'cells': celdas, 'metadata': {
    'accelerator': 'GPU', 'colab': {'name': 'ENTRENAR-VOZ.ipynb', 'gpuType': 'T4', 'provenance': []},
    'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}, 'language_info': {'name': 'python'}}}
salida = base / 'ENTRENAR-VOZ.ipynb'
salida.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding='utf8')
print(salida, f'{salida.stat().st_size / 1e6:.1f} MB')

# Cuaderno chico, para otra pestaña y sin gráfica. Los programas ya están en Drive desde el paso 1.
oir = {'nbformat': 4, 'nbformat_minor': 0, 'cells': [
    texto(f'''
# Oír la voz «{v['nombre']}»
Saca la voz del último avance guardado en `{carpeta}` y le hace decir frases nuevas. El entrenamiento del otro cuaderno no se detiene.

No hace falta gráfica. Pulsa ▶, da permiso a tu Drive y espera unos 5 minutos. Repítelo cuando quieras oír cómo va.
'''),
    codigo(f'''
from google.colab import drive
drive.mount('/content/drive')
BASE = '/content/drive/MyDrive/{carpeta}'
{OIR.strip()}
''', 'Oír la voz con lo que lleva entrenado'),
], 'metadata': {'colab': {'name': 'OIR-VOZ.ipynb', 'provenance': []},
                'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}, 'language_info': {'name': 'python'}}}
(base / 'OIR-VOZ.ipynb').write_text(json.dumps(oir, ensure_ascii=False, indent=1), encoding='utf8')
print(base / 'OIR-VOZ.ipynb')
