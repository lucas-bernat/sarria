"""Render desde un .blend ya abierto con Blender en segundo plano."""
from pathlib import Path
import bpy,sys,argparse,time
p=argparse.ArgumentParser()
p.add_argument('--vistas',default='1,2,3,4')
p.add_argument('--ancho',type=int,default=1920)
p.add_argument('--alto',type=int)
p.add_argument('--muestras',type=int,default=24)
p.add_argument('--carpeta',default='renders')
p.add_argument('--cpu',action='store_true')
p.add_argument('--exposicion',type=float)
p.add_argument('--fotograma',type=int,default=1)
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
sc.cycles.samples=opt.muestras
sc.render.resolution_x=opt.ancho; sc.render.resolution_y=opt.alto or round(opt.ancho*9/16)
sc.render.resolution_percentage=100;sc.render.use_persistent_data=True
if opt.exposicion is not None: sc.view_settings.exposure=opt.exposicion
sc.frame_set(opt.fotograma)
print('Dispositivo:',sc.cycles.device,flush=True)
for n in map(int,opt.vistas.split(',')):
    camera=next(ob for ob in sc.objects if ob.type=='CAMERA' and ob.name.startswith('%02d ·'%n))
    sc.camera=camera
    sc.render.filepath=str(out/('Sarria-%02d.png'%n))
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    print(camera.name, round(time.monotonic()-t,1),'s',flush=True)
