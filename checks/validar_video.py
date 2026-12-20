"""Comprueba el MP4 entregado y decodifica imágenes del comienzo, el corte y el final."""
import sys
from pathlib import Path

import bpy
import wave
from array import array
from math import sqrt

root = Path(__file__).resolve().parents[1]
movie = root/'Volver-a-Sarria.mp4'
frames = 576
if '--' in sys.argv:
    movie, frames = sys.argv[sys.argv.index('--')+1:]
    movie, frames = Path(movie).resolve(), int(frames)

bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.resolution_x, s.render.resolution_y = 1920, 1080
s.render.resolution_percentage = 100
s.frame_start, s.frame_end, s.render.fps = 1, frames, 24
s.render.use_sequencer = True
s.view_settings.view_transform = 'Standard'
s.view_settings.look = 'None'
s.sequencer_colorspace_settings.name = 'sRGB'
strips = s.sequence_editor_create().strips
img = strips.new_movie('Película', str(movie), 1, 1)
son = strips.new_sound('Sonido', str(movie), 2, 1)
print('Pistas:', img.frame_duration, son.frame_duration, 'fotogramas y', img.fps, 'fps')
assert img.frame_duration == frames and abs(img.fps-24)<.001
assert abs(son.frame_duration-frames)<=1
original = img.elements[0]
assert original.orig_width == 1920 and original.orig_height == 1080
out = root/'.build'/'control'
out.mkdir(exist_ok=True,parents=True)
for f in sorted(set(f for f in [1,96,97,295,436,frames] if f<=frames)):
    s.frame_set(f)
    s.render.filepath = str(out/f'video-{f:04}.png')
    bpy.ops.render.render(write_still=True)
    still = bpy.data.images.load(s.render.filepath)
    pix = array('f', [0.0]) * (1920*1080*4)
    still.pixels.foreach_get(pix)
    assert max(pix[0::388]) > .1 and min(pix[0::388]) < .25, f
    bpy.data.images.remove(still)
    print('Fotograma', f, 'decodificado')
path = out/'audio.wav'
bpy.ops.sound.mixdown(filepath=str(path), container='WAV', codec='PCM', format='S16')
with wave.open(str(path)) as audio:
    assert audio.getnchannels() == 2
    assert abs(audio.getnframes()/audio.getframerate()-frames/24) < .05
    samples = array('h', audio.readframes(audio.getnframes()))
    rms = sqrt(sum(x*x for x in samples)/len(samples))/32768
    assert .001 < rms < .5
    print('Audio estéreo',audio.getframerate(),'Hz,', len(samples)//2,'muestras por canal, RMS',round(rms,4))
print('VÍDEO OK')
