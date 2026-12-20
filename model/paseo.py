"""Toma de presentación y recorrido por Preferència. Sin scripts al abrir el archivo."""
from math import sin, cos, pi, floor, radians
from pathlib import Path
from mathutils import Vector
import bpy

from model.camaras import orient


def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)


def travel(time):
    """Interpolación de Hermite. Las llegadas a puerta y escalera coinciden con el foley."""
    keys=[(4.,65.9,-1.45),(8.5,58.86,-1.67),(10.6,54.995,-.94),
          (18.2,49.08,-.965),(20.8,46.02,-.68),(22.24,45.37,0.),(24,45.37,0.)]
    for (t0,y0,v0),(t1,y1,v1) in zip(keys,keys[1:]):
        if time<=t1:
            dt=t1-t0
            u=max(0,(time-t0)/dt)
            return y0*(1-ease(u))+y1*ease(u)+dt*u*(u-1)*(v0*(u-1)+v1*u)
    return keys[-1][1]


def sample(pts, y):
    t=(pts[0][0][1]-y)*90/26.7
    j=max(0,min(89,floor(t)))
    return tuple(Vector(pts[j][i]).lerp(Vector(pts[j+1][i]), t-j) for i in range(2))


def camino(t, pts):
    p, view=sample(pts,travel(t))
    atten=1-ease((t-20.48)/.93)
    # Leve movimiento de cabeza, sujeto a la altura de paso, estabilizado al detenerse.
    phase=(t-4)*1.885+max(0,t-10.6)*(.48)-max(0,t-18.2)*.48
    p.x+=.019*sin(phase*pi)*atten
    p.z+=.012*cos(phase*2*pi)*atten
    # La mirada gira hacia el marcador al salir de la boca y se detiene.
    delta=view-p
    yaw=.71*ease((t-18.05)/5.73)
    delta=Vector((cos(yaw)*delta.x-sin(yaw)*delta.y,sin(yaw)*delta.x+cos(yaw)*delta.y,delta.z))
    delta.z+=.58*ease((t-19.6)/3.5)
    return p,p+delta


def montar(col,pts):
    s=bpy.context.scene
    def cam(name,lens):
        data=bpy.data.cameras.new(name); data.lens=lens; data.sensor_width=36
        data.clip_start=.04; data.clip_end=3000; data.passepartout_alpha=1; data.display_size=.54
        obj=bpy.data.objects.new(name,data);col.objects.link(obj)
        return obj
    move=cam('13 · Volver a Sarrià · 24 s',41)
    for f in range(1,577):
        t=(f-1)/24
        if f<97:
            v=t/4
            pos=(160-22*v,-207+8*v,152-14*v)
            target=(0,-3.4+4*v,4)
            move.data.lens=41
        else:
            pos,target=camino(t,pts)
            move.data.lens=21.2
        orient(move,pos,target)
        move.keyframe_insert('location',frame=f)
        move.keyframe_insert('rotation_euler',frame=f)
        if f in (1,96,97,576): move.data.keyframe_insert('lens',frame=f)
    # Evitar la interpolación de focal previa al corte entre vuelo y peatón.
    for block in (move,move.data):
        for fc in block.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation='LINEAR'
    for j,tag in [(1,'Sarrià · Barcelona'),(97,'Preferència'),(205,'Umbral'),(255,'Escalera'),(438,'Salida a la grada'),(501,'El campo')]:
        s.timeline_markers.new(tag,frame=j)
    s.frame_start=1;s.frame_end=576;s.render.fps=24
    s.camera=move
    s.frame_set(1)
    s['Vista animada']='13 · Volver a Sarrià. 1–96 vuelo, 97–576 entrada a Preferència. 24 fps. Cámara 12 para vuelo largo sin cortes.'
    for n,k in [(14,0),(15,32),(16,67)]:
        obj=cam('%02d · '%n+{14:'Puerta de Preferència',15:'Escalera',16:'Primera vista del campo'}[n],22)
        orient(obj,*pts[k])
    detail=cam('17 · En el banquillo',54)
    orient(detail,(-7.85,-35.57,.95),(-6.45,-38.021,.203))
    detail.data.dof.use_dof=True
    detail.data.dof.focus_distance=2.90;detail.data.dof.aperture_fstop=4.5
    full=cam('18 · Panorama 360 · Tribuna',24)
    orient(full,(-4,-51.52,12.92),(-4,0,12.92))
    full.data.type='PANO';full.data.panorama_type='EQUIRECTANGULAR'
    full['Formato']='Equirectangular 2:1. Usar Cycles y 4096 × 2048 píxeles o superior.'
    near=cam('19 · Primera fila de Gol Sud',20)
    orient(near,(59.8,-23,4),(34,9,5))
    cover=cam('20 · Tribuna de pie',21)
    orient(cover,(-12.6,-56.59,16.25),(-4,10,6))
    # Cámara perpendicular a la rejilla del ICGC. El centro de la ortofoto
    # está 5,5 m al oeste y 19 m al sur del centro del césped.
    grid=cam('21 · Cotejo ICGC · norte arriba',36)
    a=radians(41.5)
    grid.location=(-5.5*cos(a)+19*sin(a),-5.5*sin(a)-19*cos(a),295)
    grid.rotation_euler=(0,0,a)
    grid.data.type='ORTHO';grid.data.ortho_scale=370
    grid['Formato']='370 × 308 m. Render a 1110 × 924 o 2220 × 1848 px. EPSG:25831.'
    grid['Encuadre']='427348,4582606 — 427718,4582914'
    for i,name,eye,aim in [
            (22,'Preferència',(-30.44,45.37,4.688),(-26,0,4.688)),
            (23,'Centro del campo',(0,0,1.67),(0,50,1.67))]:
        c=cam('%02d · Panorama 360 · '%i+name,24)
        orient(c,eye,aim)
        c.data.type='PANO';c.data.panorama_type='EQUIRECTANGULAR'
        c['Formato']=full['Formato']
    sound=Path(__file__).resolve().parents[1]/'audio'/'Volver-a-Sarria.wav'
    if sound.exists():
        editor=s.sequence_editor_create()
        strip=editor.strips.new_sound('Ambiente de estudio · 24 s',str(sound),1,1)
        strip.sound.pack();strip.sound.filepath='//audio/Volver-a-Sarria.wav'
        strip.frame_final_duration=576
        # Conservar el audio durante la reproducción de la línea de tiempo.
        # Los renders de cámara se calculan desde la escena 3D.
        s.render.use_sequencer=False
        s.sync_mode='AUDIO_SYNC'
