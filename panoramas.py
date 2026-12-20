"""Genera un visor 360° portátil con las tres imágenes renderizadas por Cycles."""
from pathlib import Path
from base64 import b64encode
import json

ROOT = Path(__file__).resolve().parent
plantilla = (ROOT/'visor'/'panorama.html').read_text(encoding='utf8')
fotos = []
for n in (18, 22, 23):
    data = (ROOT/'renders'/f'Sarria-{n}.jpg').read_bytes()
    if data[:2] != b'\xff\xd8' or data[-2:] != b'\xff\xd9':
        raise ValueError(f'Panorama {n} incompleto')
    fotos.append('data:image/jpeg;base64,' + b64encode(data).decode('ascii'))
destino = ROOT/'Sarria-360.html'
destino.write_text(plantilla.replace('/*IMAGENES*/[]', json.dumps(fotos)),encoding='utf8')
print(destino, destino.stat().st_size, 'bytes')
