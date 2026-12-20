"""Codifica los fotogramas PNG y la mezcla estéreo con el secuenciador de Blender."""
import argparse
from pathlib import Path
import struct
import sys
import wave

import bpy

root = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('--carpeta', type=Path, default=root/'.build/fotogramas')
p.add_argument('--salida', type=Path, default=root/'Volver-a-Sarria.mp4')
p.add_argument('--hasta', type=int, default=576)
opt = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
imagenes = [(opt.carpeta / f'{i:04}.png').resolve() for i in range(1, opt.hasta+1)]
audio = root/'audio/Volver-a-Sarria.wav'
with wave.open(str(audio)) as w:
    assert w.getnchannels() == 2 and w.getframerate() == 48000
    assert w.getnframes() >= opt.hasta*2000

def medidas(ruta):
    with ruta.open('rb') as f:
        assert f.read(8) == b'\x89PNG\r\n\x1a\n', ruta
        f.seek(16)
        wh = struct.unpack('>II', f.read(8))
        f.seek(-8, 2)
        assert f.read(4) == b'IEND', ruta
        return wh

ancho, alto = medidas(imagenes[0])
for ruta in imagenes:
    assert medidas(ruta) == (ancho, alto), ruta
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.frame_start, s.frame_end = 1, opt.hasta
r = s.render
r.fps = 24
r.resolution_x, r.resolution_y, r.resolution_percentage = ancho, alto, 100
r.use_sequencer = True
s.view_settings.view_transform = 'Standard'
s.view_settings.look = 'None'
s.view_settings.exposure = 0.
s.view_settings.gamma = 1.
s.sequencer_colorspace_settings.name = 'sRGB'
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format = 'MPEG4'
r.ffmpeg.codec = 'H264'
r.ffmpeg.constant_rate_factor = 'PERC_LOSSLESS'
r.ffmpeg.ffmpeg_preset = 'GOOD'
r.ffmpeg.audio_codec = 'AAC'
r.ffmpeg.audio_bitrate = 192
r.ffmpeg.audio_mixrate = 48000
r.ffmpeg.audio_channels = 'STEREO'
opt.salida.parent.mkdir(exist_ok=True, parents=True)
r.filepath = str(opt.salida.resolve())
canales = s.sequence_editor_create().strips
plano = canales.new_image('Sarrià', str(imagenes[0]), 1, 1)
for ruta in imagenes[1:]:
    plano.elements.append(ruta.name)
plano.frame_final_duration = opt.hasta
mezcla = canales.new_sound('Ambiente', str(audio), 2, 1)
mezcla.frame_final_duration = opt.hasta
bpy.ops.render.render(animation=True)
