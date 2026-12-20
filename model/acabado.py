"""Iluminación exterior reproducible, pátina de hormigón y perspectiva atmosférica."""
from pathlib import Path
from math import radians
import bpy

ROOT=Path(__file__).resolve().parents[1]


def sky(world):
    # CC0. Sergej Majboroda y Jarod Guest · Poly Haven.
    # https://polyhaven.com/a/industrial_sunset_02_puresky
    asset=ROOT/'assets/industrial_sunset_02_puresky_4k.hdr'
    if not asset.exists(): return
    im=bpy.data.images.load(str(asset),check_existing=True)
    im.pack()
    im.filepath='//assets/'+asset.name
    t=world.node_tree; N=t.nodes.new; W=t.links.new
    coord=N('ShaderNodeTexCoord'); coord.location=(-1230,120)
    rot=N('ShaderNodeVectorRotate');rot.rotation_type='Z_AXIS'
    rot.inputs['Angle'].default_value=radians(92)
    rot.location=(-1020,120)
    W(coord.outputs['Generated'],rot.inputs[0])
    env=N('ShaderNodeTexEnvironment');env.location=(-800,120)
    env.image=im
    W(rot.outputs[0],env.inputs[0])
    limit=N('ShaderNodeVectorMath');limit.operation='MINIMUM'
    limit.inputs[1].default_value=(2.15,2.55,3.15)
    limit.location=(-490,-210)
    W(env.outputs[0],limit.inputs[0])
    camera=N('ShaderNodeLightPath');camera.location=(-480,470)
    mult=N('ShaderNodeVectorMath');mult.operation='SCALE'
    mult.location=(-275,250);mult.inputs['Scale'].default_value=1.86
    W(env.outputs[0],mult.inputs[0])
    mix=N('ShaderNodeMixRGB');mix.location=(-55,80)
    W(camera.outputs['Is Camera Ray'],mix.inputs[0]);W(limit.outputs[0],mix.inputs[1])
    W(mult.outputs[0],mix.inputs[2])
    bg=t.nodes.get('Background');bg.location=(174,100); bg.inputs['Strength'].default_value=.56
    t.nodes.get('World Output').location=(414,100)
    W(mix.outputs[0],bg.inputs[0])
    for n in list(t.nodes):
        if n.type=='TEX_SKY': t.nodes.remove(n)


def weather():
    """Oscurecimiento de contrahuellas, juntas protegidas y chorretones por lluvia."""
    for m in bpy.data.materials:
        label=m.name.split(' · ')[-1]
        concrete=label in {'Hormigón visto','Peldaño','Cemento gastado','Canto pulido','Revoco','Pórticos',
                           'Cemento','Peldaños','Solera','Canto','Viga','Enfoscado','Cubierta','Chapa'}
        if not concrete or not m.use_nodes: continue
        t=m.node_tree
        bs=t.nodes.get('Principled BSDF')
        if not bs: continue
        old=bs.inputs[0].links[0].from_socket if bs.inputs[0].is_linked else None
        for n in t.nodes:
            n.location.x-=700 if n!=bs and n.type!='OUTPUT_MATERIAL' else 0
        N=t.nodes.new; W=t.links.new
        geo=N('ShaderNodeNewGeometry');geo.location=(-1650,770)
        sc=N('ShaderNodeVectorMath');sc.operation='MULTIPLY';sc.location=(-1420,770)
        sc.inputs[1].default_value=(1.5,1.5,.135)
        W(geo.outputs[0],sc.inputs[0])
        n=N('ShaderNodeTexNoise');n.location=(-1200,770);n.inputs['Scale'].default_value=.97
        n.inputs['Detail'].default_value=5.; n.inputs['Roughness'].default_value=.68
        W(sc.outputs[0],n.inputs[0])
        r=N('ShaderNodeValToRGB');r.location=(-950,770);W(n.outputs[0],r.inputs[0])
        ramp=r.color_ramp; ramp.elements[0].position=.235;ramp.elements[1].position=.655
        ramp.elements[0].color=(.295,.273,.236,1);ramp.elements[1].color=(.945,.947,.964,1)
        if label in {'Cubierta','Chapa'}:
            ramp.elements[1].color=(.58,.61,.68,1)
        ao=N('ShaderNodeAmbientOcclusion');ao.location=(-740,406);ao.samples=2
        ao.inputs['Distance'].default_value=.54;ao.only_local=False
        W(r.outputs[0],ao.inputs[0])
        streak=N('ShaderNodeMixRGB');streak.location=(-515,300);streak.blend_type='MULTIPLY'
        streak.inputs[0].default_value=.92
        if old: W(old,streak.inputs[1])
        else: streak.inputs[1].default_value=bs.inputs[0].default_value
        W(ao.outputs['Color'],streak.inputs[2])
        nz=N('ShaderNodeSeparateXYZ');nz.location=(-972,1110); W(geo.outputs['Normal'],nz.inputs[0])
        norm=N('ShaderNodeMath');norm.operation='MULTIPLY_ADD';norm.location=(-510,870)
        norm.inputs[1].default_value=.242;norm.inputs[2].default_value=.757
        W(nz.outputs[2],norm.inputs[0])
        riser=N('ShaderNodeMixRGB');riser.blend_type='MULTIPLY';riser.location=(-265,320)
        riser.inputs[0].default_value=1.
        W(streak.outputs[0],riser.inputs[1]);W(norm.outputs[0],riser.inputs[2])
        W(riser.outputs[0],bs.inputs['Base Color'])
        bs.location=(40,230); t.nodes.get('Material Output').location=(374,230)


def distance(scene):
    # La distancia se mide por rayo y no por posición absoluta en el campo.
    scene.use_nodes=True
    nt=scene.node_tree; nt.nodes.clear()
    N=nt.nodes.new; W=nt.links.new
    render=N('CompositorNodeRLayers');render.location=(-700,90)
    scene.view_layers[0].use_pass_mist=True
    scene.world.mist_settings.start=45
    scene.world.mist_settings.depth=990
    scene.world.mist_settings.falloff='LINEAR'
    grade=N('CompositorNodeValToRGB');grade.location=(-395,-130)
    ramp=grade.color_ramp;ramp.elements[0].color=(0,0,0,1);ramp.elements[1].color=(.08,.08,.08,1)
    for x,y in ((.14,.012),(.23,.025),(.45,.105),(.85,.39),(.98,.47)):
        e=ramp.elements.new(x);e.color=(y,y,y,1)
    W(render.outputs['Mist'],grade.inputs[0])
    haze=N('CompositorNodeMixRGB');haze.location=(-45,26)
    W(grade.outputs[0],haze.inputs[0]);W(render.outputs['Image'],haze.inputs[1])
    haze.inputs[2].default_value=(.57,.67,.82,1.)
    out=N('CompositorNodeComposite'); out.location=(215,26)
    W(haze.outputs[0],out.inputs['Image'])


def build():
    s=bpy.context.scene
    sky(s.world)
    weather()
    distance(s)
