"""Foto de la vista actual. Un segundo Blender calcula una imagen y termina."""
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import bpy
from mathutils import Matrix, Vector


def encuadre(sesion, aspecto):
    ojo, rumbo, visible = sesion.p.pose()
    # Blender usa el doble de apertura en la vista de perspectiva libre.
    return {
        'ojo': list(ojo), 'rumbo': list(rumbo), 'mm': sesion.sp.lens*.5,
        'aspecto': min(3.0, max(.55, aspecto)),
        'cuerpo': [[[float(x) for x in fila] for fila in ob.matrix_world]
                   for ob in sesion.actor.objetos] if visible else [],
    }


class Camara:
    def __init__(self):
        self.proceso = self.ultima = self.destino = self.registro = None
        self.estado = ''

    def disparar(self, sesion, aspecto):
        if self.proceso is not None:
            return
        if not bpy.data.filepath:
            self.estado = 'La escena necesita un archivo guardado para tomar fotos'
            return
        carpeta = Path(__file__).resolve().parents[1]/'work'/'visita'/'Fotos'
        try:
            carpeta.mkdir(parents=True, exist_ok=True)
            nombre = datetime.now().strftime('Sarria-%Y%m%d-%H%M%S-%f')
            self.destino = carpeta/(nombre+'.png')
            self.registro = carpeta/('.'+nombre+'.log')
            opciones = json.dumps(encuadre(sesion,aspecto),separators=(',',':'))
            orden = [bpy.app.binary_path,'-b','-t','2','--disable-autoexec',bpy.data.filepath,
                     '--python-exit-code','1','--python',str(Path(__file__).resolve()),
                     '--',str(self.destino),opciones]
            with self.registro.open('xb') as log:
                self.proceso = subprocess.Popen(orden,stdout=log,stderr=subprocess.STDOUT,
                                                 stdin=subprocess.DEVNULL)
            self.estado = 'Revelando la foto en segundo plano…'
        except OSError as exc:
            self.estado = 'No se ha podido iniciar la foto'
            print('Sarrià ·',exc)

    def comprobar(self):
        if self.proceso is None:
            return False
        resultado = self.proceso.poll()
        if resultado is None:
            return False
        self.proceso = None
        if resultado==0 and self.destino.is_file() and self.destino.stat().st_size>0:
            self.ultima = self.destino
            self.estado = 'Foto guardada   ·   V  Ver foto'
            print('Foto guardada en',self.ultima)
            try:
                self.registro.unlink()
            except OSError:
                pass
        else:
            self.estado = 'No se pudo revelar la foto. Consulta la carpeta Fotos.'
            print('Sarrià · Error de render',self.registro)
        return True


def preparar_materiales(actor):
    # Relieve fino sobre la ropa, con coordenadas del propio objeto, en metros.
    for tipo,mat in actor.materiales.items():
        base=tuple(mat.diffuse_color)
        mat.use_nodes=True
        nt=mat.node_tree
        bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=base
        bs.inputs['Roughness'].default_value=.52 if tipo in ('piel','mejilla','cuero') else .81
        if tipo not in ('marino','azul','blanco','vivo','vaquero','costura','tejido','pelo'):
            continue
        coord=nt.nodes.new('ShaderNodeTexCoord')
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=290 if tipo!='pelo' else 140
        noise.inputs['Detail'].default_value=2.0
        bump=nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.24
        bump.inputs['Distance'].default_value=.0006
        nt.links.new(coord.outputs['Object'],noise.inputs['Vector'])
        nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        bs.inputs['Sheen Weight'].default_value=.14


def revelar(destino,datos):
    sc=bpy.context.scene
    if datos['cuerpo']:
        spec=importlib.util.spec_from_file_location('aficionado_foto',Path(__file__).with_name('aficionado.py'))
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        actor=mod.Aficionado(sc)
        preparar_materiales(actor)
        for ob,pose in zip(actor.objetos,datos['cuerpo'],strict=True):
            ob.matrix_world=Matrix(pose)
            ob.hide_render=False
    cam=bpy.data.objects.new('Foto del paseo',bpy.data.cameras.new('Cámara del aficionado'))
    sc.collection.objects.link(cam)
    cam.location=datos['ojo']
    cam.rotation_euler=Vector(datos['rumbo']).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=datos['mm']
    cam.data.clip_start=.04
    cam.data.clip_end=2400.
    cam.data.sensor_width=cam.data.sensor_height=36.
    sc.camera=cam
    sc.render.engine='CYCLES'
    sc.render.use_sequencer=False
    sc.cycles.samples=16
    sc.cycles.use_denoising=True
    sc.cycles.device='CPU'
    try:
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type='METAL'
        pref.get_devices_for_type('METAL')
        if any(d.type=='METAL' for d in pref.devices):
            for dev in pref.devices:
                dev.use=dev.type=='METAL'
            sc.cycles.device='GPU'
    except (KeyError,TypeError,ValueError,RuntimeError):
        pass
    aspecto=datos['aspecto']
    sc.render.resolution_percentage=100
    sc.render.resolution_x=round(1920*min(1.,aspecto))
    sc.render.resolution_y=round(1920/max(1.,aspecto))
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.filepath=str(destino)
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    salida,estado=sys.argv[sys.argv.index('--')+1:]
    revelar(Path(salida),json.loads(estado))
