"""Tarde de junio. Cámaras de cotejo y presentación, en metros."""
import math
from math import radians
import bpy
from mathutils import Vector

# nombre, posición, mirada, distancia focal. No son ópticas de archivo calibradas.
SHOTS = [
 ('01 · Can Ràbia', (136,-196,131), (0,0,4), 43),
 ('02 · Desde Gol Sud', (66,-19,9.4), (-7,10.8,4.7), 25),
 ('03 · Bajo la visera', (-31,51,14.3), (17,-10,6), 22),
 ('04 · Gol Nord y marcador', (-103,4,38.8), (8,-7,3), 33),
 ('05 · A ras de césped', (-45,-31,1.72), (-2,19,6.0), 27),
 ('06 · La curva de Mitre', (-43,-54,17), (5,1,5), 23),
 ('07 · Avinguda de Sarrià', (90,-103,4.5), (17,-53,9), 31),
 ('08 · Tribuna desde el lateral', (15,40.0,2.6), (0,-36,6.7), 28),
 ('09 · Planta', (0,0,261), (0,0,0), 0),
 ('10 · Gradería oeste', (12,177,123), (0,-3,5), 37),
 ('11 · Luz de tarde', (82,69,30), (-13,1,4), 28),
]


def orient(obj,eye,target):
    obj.location=eye
    obj.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()


def sunlight(col):
    # Sol de poniente, con luz a través de la grada descubierta.
    data=bpy.data.lights.new('Sol de junio · simulación libre','SUN')
    data.color=(1.,.787,.57); data.energy=5.25; data.angle=radians(1.35)
    obj=bpy.data.objects.new('Sol · tarde sobre General Mitre', data)
    col.objects.link(obj)
    orient(obj,(-93,-73,89),(0,0,0))
    world=bpy.data.worlds.new('Barcelona · cielo de verano')
    world.use_nodes=True
    bpy.context.scene.world=world
    nt=world.node_tree
    bg=nt.nodes.get('Background')
    bg.inputs['Strength'].default_value=.32
    sky=nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type='NISHITA'; sky.sun_disc=False
    sky.sun_elevation=radians(31); sky.sun_rotation=radians(137)
    sky.altitude=105; sky.air_density=1.1; sky.dust_density=1.35; sky.ozone_density=1.2
    sky.location=(-590,90); bg.location=(20,160)
    nt.nodes.get('World Output').location=(320,160)
    nt.links.new(sky.outputs[0],bg.inputs[0])


def cameras(col):
    scene=bpy.context.scene
    for i,(name,eye,aim,lens) in enumerate(SHOTS):
        data=bpy.data.cameras.new(name)
        o=bpy.data.objects.new(name,data); col.objects.link(o)
        orient(o,eye,aim)
        if lens: data.lens=lens
        else: data.type='ORTHO'; data.ortho_scale=266.
        data.sensor_width=36; data.clip_start=.05; data.clip_end=2800; data.display_size=1.1
        data.passepartout_alpha=1
        if not i: scene.camera=o
    scene.frame_start=1;scene.frame_end=240;scene.render.fps=24
    # Una cámara independiente deja las once vistas de estudio intactas.
    data=bpy.data.cameras.new('Pase de cámara · 10 s')
    o=bpy.data.objects.new('12 · Vuelo sobre Sarrià',data); col.objects.link(o)
    data.lens=35; data.clip_end=3000;data.passepartout_alpha=1
    for f,eye,aim in [(1,(109,-168,100),(-4,0,4)),(80,(79,-142,87),(-5,1,4)),
                      (160,(44,-121,73),(-6,4,4)),(240,(6,-104,58),(-5,9,2.5))]:
        orient(o,eye,aim)
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    scene.frame_set(1)
    scene['Vista animada']='Selecciona 12 · Vuelo sobre Sarrià como cámara activa y reproduce los fotogramas 1–240.'
    return o


def quality(scene):
    scene.render.engine='CYCLES'; scene.cycles.samples=32
    scene.cycles.use_denoising=True; scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.035
    scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=2;scene.cycles.transmission_bounces=3
    scene.cycles.transparent_max_bounces=6
    scene.cycles.sample_clamp_indirect=4.
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1920;scene.render.resolution_y=1080
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=-.08
    scene.render.film_transparent=False
    scene.render.filepath='//renders/Sarria-'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.length_unit='METERS'
    scene.unit_settings.scale_length=1.


def build():
    scene=bpy.context.scene
    col=bpy.data.collections.new('00  Vistas y luz  ·  1996–97')
    scene.collection.children.link(col)
    cameras(col);sunlight(col);quality(scene)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D': continue
            space=area.spaces.active
            space.clip_end=3200;space.clip_start=.04
            space.overlay.show_overlays=False
            space.shading.type='SOLID';space.shading.light='STUDIO'
            space.shading.color_type='MATERIAL';space.shading.show_cavity=True
            space.shading.cavity_type='WORLD';space.shading.show_shadows=True
            space.shading.studio_light='paint.sl'
            space.region_3d.view_distance=169
            space.region_3d.view_location=(0,0,4)
            space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=1
