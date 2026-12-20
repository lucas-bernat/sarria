"""Validación de la entrega después de volver a abrir el .blend en Blender."""
import math
import bpy
from mathutils import Vector

s = bpy.context.scene
assert s.render.engine == 'CYCLES'
assert (s.frame_start, s.frame_end, s.render.fps) == (1, 576, 24)
assert s.unit_settings.system == 'METRIC' and s.unit_settings.scale_length == 1
assert bpy.data.filepath and not bpy.data.libraries
assert bpy.data.texts.get('LEEME · Sarrià')
assert bpy.data.images and bpy.data.sounds
for resource in [*bpy.data.images, *bpy.data.sounds]:
    assert resource.packed_file and resource.packed_file.size > 0, resource.name
    assert resource.filepath.startswith('//'), resource.filepath
    print('Incrustado', resource.name, resource.packed_file.size, 'bytes')
sound, = s.sequence_editor.strips
assert sound.type == 'SOUND' and sound.frame_final_duration == 576
assert not s.render.use_sequencer
cams = {int(o.name[:2]): o for o in s.objects if o.type == 'CAMERA'}
assert set(cams) == set(range(1,29)) and s.camera == cams[13]
assert all(cams[n].data.type == 'PANO' for n in (18,22,23))
assert cams[21].data.ortho_scale == 370
asientos = sum(o.get('localidades_modeladas', 0) for o in s.objects)
caras = sum(len(m.polygons) for m in bpy.data.meshes)
print(asientos, 'butacas,', caras, 'caras únicas,', len(cams), 'cámaras')
assert asientos > 9500 and caras > 1200000
for o in s.objects:
    assert all(math.isfinite(a) for r in o.matrix_world for a in r), o.name
    if o.type == 'MESH':
        assert len(o.data.vertices) > 0 and len(o.data.polygons) > 0, o.name
        assert all(math.isfinite(val) for p in o.bound_box for val in p), o.name
start = s.frame_current
for key, count in ((12, 240), (13, 576)):
    prev = None
    max_dist, max_angle = 0, 0
    for i in range(1, count+1):
        s.frame_set(i)
        m = cams[key].matrix_world
        pos, look = m.translation.copy(), (m.to_quaternion() @ Vector((0,0,-1)))
        if prev and (key, i) != (13, 97):
            max_dist = max(max_dist, (pos - prev[0]).length)
            max_angle = max(max_angle, math.degrees(look.angle(prev[1])))
        prev = pos, look
        if key == 13 and i >= 97:
            assert pos.z > 1.4 and pos.z < 4.85, (i, pos)
            assert not s.ray_cast(bpy.context.evaluated_depsgraph_get(), pos, look, distance=.25)[0], i
    print(f'Cámara {key} · paso máximo {max_dist:.3f} m y giro {max_angle:.3f} grados por fotograma')
    assert max_dist < 1.1 and max_angle < 4.0
s.frame_set(start)
# Comprobar las piezas construidas, incluidas las dos jambas laterales.
# La planta del peldaño y la cara de su contrahuella deben mantenerse paralelas
# a los ejes del campo en las siete escaleras, incluidas las de los extremos.
bocas=sorted((o for o in s.objects if o.type=='MESH' and o.name.startswith('Gol Nord · Boca ')),key=lambda o:o.name)
assert len(bocas)==7, [o.name for o in bocas]
for i,o in enumerate(bocas):
    ys=[]
    for p in o.data.polygons:
        if p.area<.31: continue
        n=o.matrix_world.to_3x3()@p.normal
        if abs(n.z)>.005 or abs(n.x)<.9: continue
        ys.append((o.matrix_world@p.center).y)
        assert abs(n.y)<1.e-4, (o.name, n)
    assert sum(abs(y-(i-3)*11.05)<.01 for y in ys)>10, (o.name,ys)
print('GOL NORD OK · siete escaleras paralelas')
print('ESCENA OK')
