"""Iluminación exterior reproducible, pátina de hormigón y perspectiva atmosférica."""
from pathlib import Path
from math import radians
import bpy

ROOT=Path(__file__).resolve().parents[1]


def sky(world):
    # CC0. Greg Zaal y Jarod Guest · Poly Haven.
    # https://polyhaven.com/a/kloofendal_38d_partly_cloudy_puresky
    asset=ROOT/'assets/kloofendal_38d_partly_cloudy_puresky_2k.hdr'
    if not asset.exists(): return
    im=bpy.data.images.load(str(asset),check_existing=True)
    im.pack()
    im.filepath='//assets/'+asset.name
    t=world.node_tree; N=t.nodes.new; W=t.links.new
    coord=N('ShaderNodeTexCoord'); coord.location=(-1230,120)
    rot=N('ShaderNodeVectorRotate');rot.rotation_type='Z_AXIS'
    rot.inputs['Angle'].default_value=radians(90.5)
    rot.location=(-1020,120)
    W(coord.outputs['Generated'],rot.inputs[0])
    env=N('ShaderNodeTexEnvironment');env.location=(-800,120)
    env.image=im
    W(rot.outputs[0],env.inputs[0])
    limit=N('ShaderNodeVectorMath');limit.operation='MINIMUM'
    limit.inputs[1].default_value=(1.55,1.68,1.79)
    limit.location=(-490,-210)
    W(env.outputs[0],limit.inputs[0])
    camera=N('ShaderNodeLightPath');camera.location=(-480,470)
    mult=N('ShaderNodeVectorMath');mult.operation='SCALE'
    mult.location=(-275,250);mult.inputs['Scale'].default_value=1.36
    W(env.outputs[0],mult.inputs[0])
    mix=N('ShaderNodeMixRGB');mix.location=(-55,80)
    W(camera.outputs['Is Camera Ray'],mix.inputs[0]);W(limit.outputs[0],mix.inputs[1])
    W(mult.outputs[0],mix.inputs[2])
    bg=t.nodes.get('Background');bg.location=(174,100); bg.inputs['Strength'].default_value=1.52
    t.nodes.get('World Output').location=(414,100)
    W(mix.outputs[0],bg.inputs[0])
    for n in list(t.nodes):
        if n.type=='TEX_SKY': t.nodes.remove(n)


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
    for x,y in ((.14,.014),(.23,.021),(.45,.085),(.85,.34),(.98,.42)):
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
    from model.superficies import aplicar
    aplicar()
    distance(s)
