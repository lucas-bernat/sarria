"""Cabeza adaptada de MakeHuman y acabados del aficionado, sin conexión."""
from pathlib import Path
import json, gzip
import bpy

DATOS = Path(__file__).resolve().with_name('rostro')
COLORES = {'cara':('C88B6A','A76255','612F23'), 'ceja':('503326','9C664E'),
           'iris':('463327','D4C9BC','171719'), 'pelo':('34251F','35261F'), 'pestana':('855241','A3664C')}


def cabeza(actor):
    with gzip.open(DATOS/'cabeza.json.gz','rt') as f:
        piezas=json.load(f)
    m=bpy.data.meshes.new('Sarrià · Cabeza y pelo')
    actor.mallas.append(m)
    puntos,poligonos,coords,materiales=[],[],[],[]
    for clave,vertices,caras,uv,tonos in piezas:
        inicio=len(puntos)
        puntos.extend(vertices)
        poligonos.extend(tuple(inicio+j for j in cara) for cara in caras)
        coords.extend(uv)
        base=len(m.materials)
        for i,hexcolor in enumerate(COLORES[clave]):
            key='rostro_'+clave+str(i)
            mat=bpy.data.materials.new('Aficionado · '+key)
            actor.materiales[key]=mat
            mat.diffuse_color=tuple(((int(hexcolor[j:j+2],16)/255+.055)/1.055)**2.4 for j in (0,2,4))+(1.,)
            mat.roughness=.64
            m.materials.append(mat)
            superficie(actor,clave,mat)
        materiales.extend(base+t for t in tonos)
    m.from_pydata(puntos,[],poligonos)
    m.polygons.foreach_set('material_index',materiales)
    m.polygons.foreach_set('use_smooth',[True]*len(poligonos))
    m.uv_layers.new(name='Retrato').data.foreach_set('uv',coords)
    m.update()
    ob=bpy.data.objects.new('Aficionado · Rostro',m)
    actor.grupo.objects.link(ob)
    ob.hide_select=ob.hide_render=True
    actor.objetos.append(ob)
    return ob


def imagen(actor,nt,nombre):
    if nombre not in actor.texturas:
        im=bpy.data.images.load(str(DATOS/(nombre+'.png')),check_existing=False)
        actor.texturas[nombre]=im
        if nombre=='relieve': im.colorspace_settings.name='Non-Color'
    nodo=nt.nodes.new('ShaderNodeTexImage')
    nodo.image=actor.texturas[nombre]
    return nodo


def grano(nt,co,escala,detalle=2.):
    n=nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value=escala
    n.inputs['Detail'].default_value=detalle
    n.inputs['Roughness'].default_value=.66
    nt.links.new(co,n.inputs['Vector'])
    return n.outputs['Fac']


def rugosidad(nt,bs,fac,fuerza,relieve):
    bump=nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=fuerza
    bump.inputs['Distance'].default_value=relieve
    nt.links.new(fac,bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])


def piel(bs):
    bs.inputs['Roughness'].default_value=.485
    bs.inputs['Subsurface Weight'].default_value=.16
    bs.inputs['Subsurface Scale'].default_value=.0027
    bs.inputs['Subsurface Radius'].default_value=(1.,.43,.25)
    bs.inputs['Specular IOR Level'].default_value=.32


def superficie(actor,clave,mat):
    mat.use_nodes=True
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    tex=imagen(actor,nt,clave)
    nt.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    if clave in ('cara','pelo'):
        tono=nt.nodes.new('ShaderNodeMixRGB')
        tono.blend_type='MULTIPLY'
        tono.inputs[0].default_value=1.
        tono.inputs[2].default_value=(.84,.73,.66,1.) if clave=='cara' else (.46,.38,.32,1.)
        nt.links.new(tex.outputs['Color'],tono.inputs[1])
        nt.links.new(tono.outputs[0],bs.inputs['Base Color'])
    if clave in ('ceja','pelo','pestana','iris'):
        nt.links.new(tex.outputs['Alpha'],bs.inputs['Alpha'])
    if clave=='cara':
        piel(bs)
        co=nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
        poros=nt.nodes.new('ShaderNodeMixRGB')
        poros.inputs[0].default_value=.48
        nt.links.new(tex.outputs['Color'],poros.inputs[1])
        nt.links.new(grano(nt,co,1090.),poros.inputs[2])
        rugosidad(nt,bs,poros.outputs[0],.29,.00035)
    if clave=='pelo':
        bs.inputs['Roughness'].default_value=.62
        bs.inputs['Specular IOR Level'].default_value=.16
        bs.inputs['Sheen Weight'].default_value=.021
        nm=nt.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value=.44
        nt.links.new(imagen(actor,nt,'relieve').outputs['Color'],nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
    if clave=='iris':
        bs.inputs['Roughness'].default_value=.20
        bs.inputs['Coat Weight'].default_value=.24


def vestir(actor):
    for nombre,mat in actor.materiales.items():
        if nombre.startswith('rostro_'): continue
        mat.use_nodes=True
        nt=mat.node_tree
        bs=nt.nodes.get('Principled BSDF')
        c=tuple(mat.diffuse_color)
        bs.inputs['Base Color'].default_value=c
        co=nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
        if nombre in ('piel','mejilla','unha'):
            piel(bs)
            rugosidad(nt,bs,grano(nt,co,1080.),.17,.00016)
            continue
        if nombre in ('ojal','goma','cuero','talon','suela','lona'):
            bs.inputs['Roughness'].default_value=.45 if nombre in ('ojal','cuero') else .72
            if nombre=='ojal':bs.inputs['Metallic'].default_value=.84
            rugosidad(nt,bs,grano(nt,co,515.),.25,.00047)
            continue
        denim=nombre in ('vaquero','tejido','costura','hilo')
        bufanda=nombre in ('punto','punto_claro')
        bs.inputs['Sheen Weight'].default_value=.22 if bufanda else (.14 if denim else .095)
        bs.inputs['Roughness'].default_value=.78 if denim or bufanda else .57
        n=grano(nt,co,22. if denim else 34.,4.)
        variacion=nt.nodes.new('ShaderNodeMixRGB')
        oscuro,claro=(.48,1.42) if denim else (.73,1.14)
        variacion.inputs[1].default_value=tuple(x*oscuro for x in c[:3])+(1.,)
        variacion.inputs[2].default_value=tuple(x*claro for x in c[:3])+(1.,)
        nt.links.new(n,variacion.inputs[0])
        nt.links.new(variacion.outputs[0],bs.inputs['Base Color'])
        giro=nt.nodes.new('ShaderNodeVectorRotate')
        giro.inputs['Axis'].default_value=(0.,1.,0.)
        giro.inputs['Angle'].default_value=.69 if denim else .045
        nt.links.new(co,giro.inputs['Vector'])
        wave=nt.nodes.new('ShaderNodeTexWave')
        wave.wave_type='BANDS'
        wave.inputs['Scale'].default_value=92. if bufanda else (235. if denim else 335.)
        wave.inputs['Distortion'].default_value=1.4
        nt.links.new(giro.outputs[0],wave.inputs['Vector'])
        fibras=nt.nodes.new('ShaderNodeMixRGB')
        fibras.inputs[0].default_value=.42
        nt.links.new(grano(nt,co,335. if bufanda else 805.),fibras.inputs[1])
        nt.links.new(wave.outputs[0],fibras.inputs[2])
        rugosidad(nt,bs,fibras.outputs[0],.31 if bufanda else .23,.0012 if bufanda else .00055)
