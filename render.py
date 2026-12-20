"""Render desde un .blend ya abierto con Blender en segundo plano."""
from pathlib import Path
import bpy,sys,argparse,time
from math import radians
from mathutils import Vector
p=argparse.ArgumentParser()
p.add_argument('--vistas',default='1,2,3,4')
p.add_argument('--ancho',type=int,default=1920)
p.add_argument('--alto',type=int)
p.add_argument('--muestras',type=int,default=24)
p.add_argument('--carpeta',default='renders')
p.add_argument('--cpu',action='store_true')
p.add_argument('--exposicion',type=float)
p.add_argument('--fotograma',type=int,default=1)
p.add_argument('--animacion',action='store_true',help='Secuencia de la cámara 13, reanudable por fotogramas')
p.add_argument('--jpg',action='store_true',help='Guardar las vistas fijas como JPEG de alta calidad')
p.add_argument('--hasta',type=int,default=576)
opt=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out=Path(opt.carpeta).resolve();out.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene
if not opt.cpu:
    pref=bpy.context.preferences.addons['cycles'].preferences
    try:
        pref.compute_device_type='METAL'
        pref.get_devices_for_type('METAL')
        if any(d.type=='METAL' for d in pref.devices):
            for d in pref.devices: d.use=(d.type=='METAL')
            sc.cycles.device='GPU'
    except (TypeError,ValueError): pass
sc.render.engine='CYCLES'
sc.render.use_sequencer=False
sc.cycles.samples=opt.muestras
sc.render.resolution_x=opt.ancho; sc.render.resolution_y=opt.alto or round(opt.ancho*9/16)
sc.render.resolution_percentage=100;sc.render.use_persistent_data=True
if opt.exposicion is not None: sc.view_settings.exposure=opt.exposicion
sc.frame_set(opt.fotograma)
print('Dispositivo:',sc.cycles.device,flush=True)
if opt.animacion:
    sc.camera=next(ob for ob in sc.objects if ob.type=='CAMERA' and ob.name.startswith('13 ·'))
    sc.frame_start=opt.fotograma
    sc.frame_end=opt.hasta
    sc.render.filepath=str(out/'####')
    sc.render.use_overwrite=False
    sc.render.image_settings.compression=12
    sc.cycles.use_animated_seed=False
    bpy.ops.render.render(animation=True)
# Luz de día sobre el fondo de Mitre para cotejarlo con las fotos de archivo.
sun=next(ob for ob in sc.objects if ob.type=='LIGHT' and ob.data.type=='SUN')
sky=next(nd for nd in sc.world.node_tree.nodes if nd.type=='VECTOR_ROTATE')
orient=sun.rotation_euler.copy()
angle=sky.inputs['Angle'].default_value
for n in (() if opt.animacion else map(int,opt.vistas.split(','))):
    camera=next(ob for ob in sc.objects if ob.type=='CAMERA' and ob.name.startswith('%02d ·'%n))
    sc.camera=camera
    norte=n in (24,25)
    sun.rotation_euler=Vector((-97.,43.,-83.)).to_track_quat('-Z','Y').to_euler() if norte else orient
    sky.inputs['Angle'].default_value=radians(-11.96) if norte else angle
    if opt.jpg:
        sc.render.image_settings.file_format='JPEG'
        sc.render.image_settings.quality=96
    sc.render.filepath=str(out/('Sarria-%02d.%s'%(n,'jpg' if opt.jpg else 'png')))
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    print(camera.name, round(time.monotonic()-t,1),'s',flush=True)
