"""Verificación de los controles sobre la escena abierta en Blender sin interfaz."""
from mathutils import Vector
from types import SimpleNamespace
from time import perf_counter
import bpy


def comprobar(ctx, Sesion, Operador, mov):
    sc=ctx.scene
    def estado():
        return (sc.camera,sc.frame_current,len(sc.objects),len(sc.view_layers),
                len(bpy.data.collections),len(bpy.data.meshes),len(bpy.data.materials),len(bpy.data.images),len(bpy.data.curves),
                {o.name for o in ctx.view_layer.objects if o.hide_get(view_layer=ctx.view_layer)},
                {o.name:o.matrix_world.copy() for o in sc.objects if o.type=='CAMERA'})
    antes=estado()
    ui=Sesion(ctx)
    r=ui.p
    mock=SimpleNamespace(sesion=ui,timer=None,recuperar=False)
    mock.cancel=lambda c:Operador.cancel(mock,c)
    def pulsar(k,v='PRESS',x=0,y=0):
        ev=SimpleNamespace(type=k,value=v,mouse_x=x,mouse_y=y)
        return Operador.modal(mock,ctx,ev)
    def verificar():
        ui.mostrar()
        ojo,dir,visible=r.pose()
        real=ui.rv.view_location+ui.rv.view_rotation @ Vector((0,0,ui.rv.view_distance))
        assert (ojo-real).length<1.e-4
        assert (dir-ui.rv.view_rotation @ Vector((0,0,-1))).length<1.e-4
        assert all(ob.hide_viewport!=visible for ob in ui.actor.objetos)
        if visible:
            altura=r.altura_asiento+.61 if r.sentado else 1.23
            pivote=Vector((r.pos.x,r.pos.y,r.z+altura))
            assert r.terreno.impacto(pivote,-dir,(pivote-ojo).length-.001) is None
        if not r.sentado:
            assert r.terreno.libre(r.pos)
    try:
        for k in ('FOUR','TWO','THREE'):
            pulsar(k)
            if k!='FOUR':
                pulsar('E')
                assert r.sentado
                pulsar('C')
            antes_o=r.pose()
            lugar=r.pos.copy()
            direccion=(r.giro,r.inclinacion,r.cuerpo,r.tercera,r.zoom)
            pulsar('O')
            ojo,dir,visible=r.pose()
            assert visible and r.retrato_visible and ui.sp.lens > 43., (k,ui.sp.lens)
            assert (ojo-r.pos).xy.dot(Vector((mov.sin(r.cuerpo),-mov.cos(r.cuerpo))))>.5
            pulsar('LEFTMOUSE','PRESS',400,200)
            pulsar('MOUSEMOVE','NOTHING',645,210)
            pulsar('LEFTMOUSE','RELEASE')
            assert dir.dot(r.pose()[1])<.4
            pulsar('WHEELUPMOUSE')
            assert r.distancia_foto < 1.80
            pulsar('R')
            assert (r.pose()[0]-ojo).length<.001
            pulsar('O')
            assert (r.pose()[0]-antes_o[0]).length<.001
            assert r.pos==lugar and (r.giro,r.inclinacion,r.cuerpo,r.tercera,r.zoom)==direccion
            if r.sentado:
                pulsar('C')
                pulsar('E')
            print('RETRATO OK',k)
        for k in ('TWO','THREE'):
            pulsar(k)
            entrada=r.pos.copy()
            pulsar('E')
            assert r.sentado and .33<r.altura_asiento<.41, (k,r.pos)
            butaca=r.pos.copy()
            verificar()
            assert ui.visible, 'Vista trasera obstruida'
            pulsar('W')
            r.actualizar(.08)
            pulsar('W','RELEASE')
            assert r.pos==butaca and not r.ritmo
            pulsar('C')
            verificar()
            ojo,dir,visible=r.pose()
            assert not visible and abs(ojo.z-r.z-r.altura_asiento-.778)<.0001
            assert dir.y<-.9
            print('BUTACA OK',k,'altura',round(r.altura_asiento,3),'posición',r.pos)
            pulsar('C')
            pulsar('E')
            assert not r.sentado and r.pos==entrada
            verificar()
            pulsar('E')
            pulsar('FOUR')
            assert not r.sentado and r.retorno is None
            pulsar('E')
            assert not r.sentado and r.aviso_butaca
        for k in mov.LUGARES:
            assert r.saltar(k),k
            verificar()
            pos=r.pos.copy()
            pulsar('C')
            verificar()
            assert not ui.visible and r.pos==pos
            pulsar('C')
            assert r.tercera and r.pos==pos
            pulsar('W')
            for _ in range(10): r.actualizar(.04)
            pulsar('W','RELEASE')
            assert (pos-r.pos).length>.12,k
            verificar()
        pulsar('ONE')
        pulsar('W')
        mock.instante=perf_counter()-.04
        pulsar('TIMER','NOTHING')
        assert r.avance>0.
        alto=r.pos.z
        for j in range(342):
            r.actualizar(.05)
            alto=max(alto,r.pos.z)
            if j%6==0: verificar()
        pulsar('W','RELEASE')
        assert 3.05<alto<3.1 and 38.4<r.pos.y<39.4, (alto,r.pos)
        print('Calle, escalera y primera fila',r.pos, 'cota máxima',alto)
        pulsar('S')
        for j in range(325): r.actualizar(.05)
        pulsar('S','RELEASE')
        assert r.pos.y>65.,r.pos
        pulsar('ONE')
        pulsar('W')
        for j in range(108): r.actualizar(.05)
        pulsar('W','RELEASE')
        pulsar('D')
        for j in range(40): r.actualizar(.05)
        assert .32<mov.EJE-r.pos.x<.82,r.pos
        pulsar('WINDOW_DEACTIVATE','NOTHING')
        assert not r.pulsadas
        pulsar('NUMPAD_4')
        pulsar('LEFTMOUSE',x=100,y=100)
        pulsar('MOUSEMOVE','NOTHING',x=350,y=135)
        pulsar('LEFTMOUSE','RELEASE')
        assert abs(r.giro-(r.inicio-1.05))<1e-5
        pulsar('R')
        pulsar('LEFT_SHIFT')
        pulsar('W')
        pulsar('D')
        for _ in range(40): r.actualizar(.05)
        assert abs(r.avance-7.30)<.01
        pulsar('WINDOW_DEACTIVATE','NOTHING')
        assert not r.pulsadas
        pulsar('WHEELUPMOUSE')
        assert r.zoom<2.95
        verificar()
        ctx.view_layer.update()
        assert pulsar('ESC')=={'CANCELLED'}
    finally:
        ui.cerrar()
    ctx.view_layer.update()
    assert estado()==antes,'Cambió la escena al salir'
    for ob,campo,v in ui.previos:
        w=getattr(ob,campo)
        if hasattr(v,'__iter__') and not isinstance(v,str):
            assert all(abs(a-b)<1e-4 for a,b in zip(v,w)),campo
        else: assert v==w,campo
    print(f'EXPLORACIÓN OK · {len(mov.LUGARES)} zonas · primera y tercera persona · colisiones · escena restaurada')
