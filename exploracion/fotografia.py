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
        'enfoque': (sesion.actor.cabeza.matrix_world.translation-ojo).dot(rumbo)
                    if visible and sesion.p.retrato_visible else None,
        'hincha': hasattr(sesion.actor,'retrato'),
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
    """Acabados de proximidad para Cycles, siempre en coordenadas de la pieza."""
    if hasattr(actor,'retrato'):
        return  # La variante nueva ya incluye los materiales de foto.
    for tipo,mat in actor.materiales.items():
        base=tuple(mat.diffuse_color)
        mat.use_nodes=True
        nt=mat.node_tree
        bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=base
        bs.inputs['Roughness'].default_value=.75
        bs.inputs['Specular IOR Level'].default_value=.25
        if tipo=='ojal':
            bs.inputs['Metallic'].default_value=.78
            bs.inputs['Roughness'].default_value=.33
            continue
        if tipo in ('goma','sombra','suela','labio'):
            continue

        def nodo(clase,**entradas):
            n=nt.nodes.new('ShaderNode'+clase)
            for nombre,v in entradas.items():
                n.inputs[nombre].default_value=v
            return n

        def ruido(vector,escala,detalle):
            n=nodo('TexNoise',Scale=escala,Detail=detalle,Roughness=.68)
            nt.links.new(vector,n.inputs['Vector'])
            return n.outputs['Fac']

        def combinar(a,b,factor,modo):
            n=nodo('MixRGB')
            n.blend_type=modo
            n.inputs[0].default_value=factor
            for k,v in enumerate((a,b),1):
                if isinstance(v,tuple):
                    n.inputs[k].default_value=v
                else:
                    nt.links.new(v,n.inputs[k])
            return n.outputs[0]

        pelo=tipo in ('pelo','mechon','raiz','puntas')
        piel=tipo in ('piel','mejilla')
        lana=tipo in ('canale','lana','nieve')
        denim=tipo in ('vaquero','tejido','tejano','costura')
        gorra=tipo in ('sarga','pespunte')
        coord=nodo('TexCoord').outputs['Object']
        tejido=nodo('Mapping')
        tejido.inputs['Scale'].default_value=((1.,1.,.16) if pelo else
            (1.,1.,.29) if lana else (1.,1.,.53) if denim else (1.,1.,.82))
        if denim or gorra:
            tejido.inputs['Rotation'].default_value=(.6,.48,.13)
        nt.links.new(coord,tejido.inputs['Vector'])
        vector=tejido.outputs['Vector']
        fibra=ruido(vector,390 if pelo else 265 if lana else 415,2.)
        # Bajos y altos de la sarga, reflejos de los pelos, motas de algodón.
        # La variación ancha sobrevive al filtrado de píxeles de la fotografía.
        matiz=ruido(vector,29 if denim else 54 if pelo else 36,4.)
        relieve=fibra
        if not (pelo or piel):
            trama=nodo('TexWave',Scale=51 if lana else 96,Distortion=1.7,Detail=2.)
            trama.bands_direction='DIAGONAL' if denim or gorra else 'X'
            nt.links.new(vector,trama.inputs['Vector'])
            relieve=combinar(fibra,trama.outputs['Fac'],.32,'MIX')
        grano=combinar(matiz,fibra,.41,'MIX')
        tonos=nodo('ValToRGB')
        oscuro,claro=tonos.color_ramp.elements
        oscuro.position=.26
        claro.position=.74
        amplitud=.18 if piel else .64 if pelo else .57 if denim else .35
        oscuro.color=tuple(c*(1.-amplitud) for c in base[:3])+(1.,)
        claro.color=tuple(c*(1.+amplitud) for c in base[:3])+(1.,)
        nt.links.new(grano,tonos.inputs[0])
        color=tonos.outputs[0]
        if tipo in ('azul','blanco','marino','sarga','vaquero','piel','canale','lana'):
            # Contacto bajo el dobladillo, las capas de lana y las costuras.
            ao=nodo('AmbientOcclusion',Distance=.043)
            ao.samples=3
            color=combinar(color,ao.outputs['Color'],.41,'MULTIPLY')
        nt.links.new(color,bs.inputs['Base Color'])
        bump=nodo('Bump',Strength=.23 if piel else .55 if lana else .39,
                  Distance=.00037 if piel else .00114 if lana else .00078)
        nt.links.new(relieve,bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        if piel:
            bs.inputs['Roughness'].default_value=.56
            bs.inputs['Subsurface Weight'].default_value=.12
            bs.inputs['Subsurface Scale'].default_value=.003
        elif pelo:
            bs.inputs['Roughness'].default_value=.51
            bs.inputs['Anisotropic'].default_value=.47
            bs.inputs['Specular IOR Level'].default_value=.31
        else:
            bs.inputs['Sheen Weight'].default_value=.34 if lana else .19 if denim else .13
            bs.inputs['Sheen Roughness'].default_value=.78
            bs.inputs['Roughness'].default_value=.86 if lana else .74


def enfocar(camara,datos):
    distancia=datos.get('enfoque')
    if distancia:
        camara.dof.use_dof=True
        camara.dof.focus_distance=max(.25,distancia-.065)
        camara.dof.aperture_fstop=4.5
        camara.dof.aperture_blades=7


def revelar(destino,datos):
    sc=bpy.context.scene
    if datos['cuerpo']:
        spec=importlib.util.spec_from_file_location('aficionado_foto',Path(__file__).with_name('hincha.py' if datos.get('hincha') else 'aficionado.py'))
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
    enfocar(cam.data,datos)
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
