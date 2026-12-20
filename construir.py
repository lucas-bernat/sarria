"""blender -b --factory-startup --python-exit-code 1 -P construir.py -- [opciones]"""
import sys
import argparse
import importlib.util
from pathlib import Path
import bpy
import time

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from model import barrio, camaras, acabado

args=argparse.ArgumentParser()
args.add_argument('--salida',default='Sarria-1997.blend')
args.add_argument('--partes',default='cesped,tribunas,goles,barrio,ambiente')
args.add_argument('--desarrollo',action='store_true',help='Lee módulos no integrados de los worktrees')
opt=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='Sarrià · Barcelona 1996–97'
built=[]
for part in opt.partes.split(','):
    origin=ROOT/'model'/f'{part}.py'
    if opt.desarrollo and part in ('tribunas','goles','cesped'):
        origin=ROOT/'.worktrees'/part/'model'/f'{part}.py'
    if part not in ('cesped','tribunas','goles','barrio','ambiente'): raise ValueError(part)
    spec=importlib.util.spec_from_file_location('model.'+part,origin)
    module=importlib.util.module_from_spec(spec); sys.modules['model.'+part]=module
    spec.loader.exec_module(module)
    t=time.monotonic(); module.build(); built.append(part)
    print('Maqueta:',part,round(time.monotonic()-t,2),'s',flush=True)
camaras.build()
acabado.build()
scene['Coordenadas']='Metros. Centro del campo (0,0,0). Gol Nord −X, Gol Sud +X, visera +Y. Norte de cuadrícula ≈ (−0,663, 0,749, 0).'
scene['Versión']='Reconstrucción de Sarrià 02  ·  1996/97'
scene['Base cartográfica']='ICGC, vuelo del 1 de junio de 1994. ETRS89 UTM 31 N. Centro del césped ≈ (427538.5, 4582779) m.'
scene['Estado']='Reconstrucción interpretativa. Ver la ficha de fuentes y las hipótesis en LEEME.'
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
txt=bpy.data.texts.new('LEEME · Sarrià')
txt.write((ROOT/'README.md').read_text(encoding='utf8'))
out=(ROOT/opt.salida).resolve()
out.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
print('Objetos:',len(bpy.data.objects),'Mallas:',len(bpy.data.meshes),'Caras únicas:',sum(len(m.polygons) for m in bpy.data.meshes),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
