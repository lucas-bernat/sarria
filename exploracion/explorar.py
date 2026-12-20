"""Exploración independiente del estadio en Blender. No modifica el .blend en disco."""
import bpy
import importlib.util
import sys
from pathlib import Path
from time import perf_counter


def modulo(nombre):
    ruta = Path(__file__).resolve().with_name(nombre+'.py')
    spec = importlib.util.spec_from_file_location('sarria_exploracion_'+nombre,ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mov = modulo('movimiento')
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
Aficionado = modulo('aficionado' if '--gorra' in args else 'hincha').Aficionado
Camara = modulo('fotografia').Camara
Sonido = modulo('sonido').Sonido


class Sesion:
    def __init__(self, context):
        self.area = context.area
        self.sp = context.area.spaces.active
        self.rv = self.sp.region_3d
        self.previos = []
        self.actor = self.terreno = self.hud = None
        self.fotos = Camara()
        self.sonido = Sonido()
        self.capa = context.view_layer
        self.detalles = []
        self.referencia = None
        self.imagen = None
        self.ayuda = 1
        self.texto = None
        self.visible = True
        self.activa = True
        for ob, campos in (
            (self.sp,('lens','clip_start','clip_end','show_gizmo','show_region_toolbar','show_region_ui')),
            (self.sp.overlay,('show_overlays',)),
            (self.sp.shading,('type','light','color_type','show_cavity','cavity_type','show_specular_highlight',
                              'background_type','background_color','show_object_outline',
                              'curvature_ridge_factor','curvature_valley_factor')),
            (self.rv,('view_distance','view_location','view_rotation','view_camera_zoom',
                      'view_camera_offset','view_perspective')),
            (self.sp,('lock_camera',)),
        ):
            for campo in campos:
                val = getattr(ob,campo)
                self.previos.append((ob,campo,val.copy() if hasattr(val,'copy') else val))
        try:
            self.actor=Aficionado(context.scene)
            self.terreno=mov.Terreno(context,self.actor.grupo)
            self.p=mov.Paseante(self.terreno)
            self.preparar_detalles(context.scene)
            self.sp.lock_camera=False
            self.rv.view_perspective='PERSP'
            self.rv.view_distance=1.
            self.sp.clip_start=.04
            self.sp.clip_end=2400.
            self.sp.show_gizmo=False
            if not bpy.app.background:
                self.sp.show_region_toolbar=False
                self.sp.show_region_ui=False
            self.sp.overlay.show_overlays=False
            sh=self.sp.shading
            sh.type='SOLID'
            sh.light='STUDIO'
            sh.color_type='MATERIAL'
            sh.show_cavity=True
            sh.cavity_type='SCREEN'
            sh.curvature_ridge_factor=.32
            sh.curvature_valley_factor=.52
            sh.background_type='VIEWPORT'
            sh.background_color=(.60,.755,.88)
            sh.show_object_outline=False
            sh.show_specular_highlight=True
            if not bpy.app.background:
                self.hud=bpy.types.SpaceView3D.draw_handler_add(self.dibujar,(), 'WINDOW','POST_PIXEL')
            self.mostrar()
        except Exception:
            self.cerrar()
            raise

    def preparar_detalles(self, escena):
        # Conservar el césped base y todo el graderío. Solo se reduce el detalle
        # de las matas individuales y los árboles alejados en la vista de paseo.
        for ob in escena.objects:
            if ob.type!='MESH':
                continue
            if ob.data.name.startswith('Plátano de sombra'):
                distancia=105.
            elif ob.data.name.startswith(('01 · Ballico','Ballico con pintura')):
                distancia=24.
            else:
                continue
            if ob.name not in self.capa.objects or ob.hide_get(view_layer=self.capa):
                continue
            from mathutils import Vector
            centro=ob.matrix_world @ ((Vector(ob.bound_box[0])+Vector(ob.bound_box[6]))*.5)
            self.detalles.append([ob, centro.x, centro.y, distancia, False])

    def ajustar_detalles(self):
        p=self.p.pos
        if self.referencia is not None and (p-self.referencia).length<10.:
            return
        self.referencia=p.copy()
        for dato in self.detalles:
            ob,x,y,d,oculto=dato
            limite=d if oculto else d+8.
            lejos=(x-p.x)**2+(y-p.y)**2>limite*limite
            if lejos!=oculto:
                ob.hide_set(lejos,view_layer=self.capa)
                dato[4]=lejos

    def dibujar(self):
        if not self.activa or bpy.context.area!=self.area:
            return
        import blf
        import gpu
        from gpu_extras.batch import batch_for_shader
        region=bpy.context.region
        escala=min(1.7,max(1.,bpy.context.preferences.system.ui_scale))
        ancho=region.width/escala
        if self.imagen is not None:
            self.dibujar_foto(region)
        if not self.ayuda and not self.imagen:
            return
        if ancho<340:
            return
        etiqueta='Silenciar' if self.sonido.activo else 'Sonido'
        lineas=['WASD  Caminar     Mayús  Correr     Arrastrar  Mirar     C  Cámara     O  Retrato',
                '1–9  Zonas     B  '+etiqueta+'     P  Foto     V  Ver foto     H  Ayuda     Esc  Salir']
        if ancho>=1190:
            lineas=[lineas[0]+'     '+lineas[1]]
        if ancho<480:
            lineas=['WASD  Caminar    Arrastrar  Mirar    C  Cámara','1–9  Zonas    O  Retrato    H  Ayuda    Esc  Salir']
        if self.ayuda==2:
            lineas=['1  Calle     2  Pasarela     3  Grada baja',
                    '4  Césped     5  Gol Sud     6  Tribuna',
                    '7  Gol Nord     8  Banquillos     9  Avenida',
                    'Flechas  Girar y caminar     I / K  Mirar',
                    'R  Centrar     M  Materiales     B  '+etiqueta,
                    'Rueda  Distancia     H  Ocultar']+lineas
        if self.p.sentado:
            lineas=['E  Levantarse     C  Cámara     O  Retrato     Arrastrar  Mirar',
                    'B  '+etiqueta+'     P  Foto     V  Ver foto     Esc  Salir']
        elif self.p.aviso_butaca:
            lineas=['Acércate a una butaca o pulsa 3 y después E']+lineas
        elif self.p.ubicacion() in ('Pasarela de Preferència','Grada de Preferència',
                                    'Anfiteatro de Preferència','Tribuna cubierta'):
            lineas[0]='E  Sentarse     '+lineas[0]
        if self.p.orbita:
            lineas=['O  Volver    Arrastrar  Girar    Rueda  Zoom',
                    'R  Centrar    M  Materiales    P  Foto    V  Ver foto']
            if not self.p.retrato_visible:
                lineas=['Falta espacio. Gira la cámara para recuperar el retrato.']+lineas
        if self.imagen is not None:
            lineas=['V  Volver al paseo     ·     '+self.fotos.ultima.name]
        elif self.fotos.estado:
            lineas=[self.fotos.estado]+lineas
        if self.sonido.error:
            lineas=['No se ha podido activar el audio']+lineas
        blf.size(0,round(12*escala))
        w=max(blf.dimensions(0,t)[0] for t in lineas)+30*escala
        h=(14+19*len(lineas))*escala
        x=(region.width-w)/2
        y=27*escala
        shader=gpu.shader.from_builtin('UNIFORM_COLOR')
        fondo=batch_for_shader(shader,'TRI_FAN',{'pos':[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]})
        anterior=gpu.state.blend_get()
        try:
            gpu.state.blend_set('ALPHA')
            shader.bind()
            shader.uniform_float('color',(.012,.033,.070,.86))
            fondo.draw(shader)
            for j,t in enumerate(reversed(lineas)):
                blf.color(0,.95,.97,1.,1.)
                blf.position(0,x+15*escala,y+(12+j*19)*escala,0)
                blf.draw(0,t)
        finally:
            gpu.state.blend_set(anterior)

    def dibujar_foto(self,region):
        import gpu
        from gpu_extras.batch import batch_for_shader
        w,h=self.imagen.size
        if not w or not h:
            return
        f=min(region.width/w,region.height/h)
        x,y=(region.width-w*f)/2,(region.height-h*f)/2
        coords=[(x,y),(x+w*f,y),(x+w*f,y+h*f),(x,y+h*f)]
        shader=gpu.shader.from_builtin('IMAGE')
        batch=batch_for_shader(shader,'TRI_FAN',{'pos':coords,
                               'texCoord':[(0,0),(1,0),(1,1),(0,1)]})
        shader.bind()
        shader.uniform_sampler('image',gpu.texture.from_image(self.imagen))
        batch.draw(shader)

    def ocultar_foto(self):
        if self.imagen is not None:
            bpy.data.images.remove(self.imagen)
            self.imagen=None
            self.sonido.pausar(False)
        self.fotos.estado=''
        self.area.tag_redraw()

    def ver_foto(self):
        if self.imagen is not None:
            self.ocultar_foto()
        elif self.fotos.ultima and self.fotos.ultima.is_file():
            self.p.evento('WINDOW_DEACTIVATE')
            self.imagen=bpy.data.images.load(str(self.fotos.ultima),check_existing=False)
            self.sonido.pausar(True)
        elif self.fotos.proceso is None:
            self.fotos.estado='Pulsa P para hacer tu primera foto'
        self.area.tag_redraw()

    def mostrar(self):
        self.ajustar_detalles()
        ojo,dir,self.visible=self.p.pose()
        self.actor.situar(self.p,self.visible)
        proporcion=self.area.width/max(1,self.area.height)
        self.sp.lens=min(43.,75./max(1.,proporcion)) if self.visible else 40.
        if self.p.retrato_visible:
            self.sp.lens=min(85.,145./max(1.,proporcion))
        self.rv.view_rotation=dir.to_track_quat('-Z','Y')
        self.rv.view_location=ojo+dir
        if not bpy.app.background:
            modo='3.ª persona' if self.visible else ('1.ª persona · paso estrecho' if self.p.tercera else '1.ª persona')
            if self.p.retrato_visible:
                modo='Retrato'
            titulo='Sarrià 1997   /   '+modo+'    ·    '+self.p.ubicacion()+'    ·    H  Controles    ·    Esc  Salir'
            if titulo!=self.texto:
                self.area.header_text_set(titulo)
                self.texto=titulo
        self.area.tag_redraw()

    def cerrar(self):
        if not self.activa:
            return
        self.activa=False
        self.sonido.cerrar()
        if self.imagen is not None:
            self.ocultar_foto()
        if self.hud is not None:
            bpy.types.SpaceView3D.draw_handler_remove(self.hud,'WINDOW')
            self.hud=None
        for ob,_,_,_,oculto in self.detalles:
            if oculto:
                ob.hide_set(False,view_layer=self.capa)
        self.detalles.clear()
        if self.terreno:
            self.terreno.cerrar()
        if self.actor:
            self.actor.cerrar()
        try:
            for ob,campo,val in self.previos:
                if campo in ('show_region_toolbar','show_region_ui') and (
                        bpy.app.background or getattr(ob,campo)==val):
                    continue
                setattr(ob,campo,val)
            if not bpy.app.background:
                self.area.header_text_set(None)
            self.area.tag_redraw()
        except ReferenceError:
            pass


class VIEW3D_OT_explorar_sarria(bpy.types.Operator):
    bl_idname='view3d.explorar_sarria'
    bl_label='Explorar Sarrià a pie'
    bl_options={'BLOCKING'}

    @classmethod
    def poll(cls,context):
        return context.area and context.area.type=='VIEW_3D'

    def execute(self,context):
        self.timer=None
        self.sesion=Sesion(context)
        try:
            self.instante=perf_counter()
            self.timer=context.window_manager.event_timer_add(1/60,window=context.window)
            context.window_manager.modal_handler_add(self)
            return {'RUNNING_MODAL'}
        except Exception:
            self.cancel(context)
            raise

    def modal(self,context,event):
        try:
            ui=self.sesion
            r=ui.p
            k=event.type
            if ui.imagen is not None and ui.area.type=='VIEW_3D':
                if k in ('ESC','V') and event.value=='PRESS' and not getattr(event,'is_repeat',False):
                    ui.ocultar_foto()
                    self.instante=perf_counter()
                return {'RUNNING_MODAL'}
            if k=='ESC' or ui.area.type!='VIEW_3D':
                self.cancel(context)
                return {'CANCELLED'}
            if k=='TIMER':
                actual=perf_counter()
                dt,self.instante=actual-self.instante,actual
                if ui.fotos.comprobar():
                    ui.area.tag_redraw()
                if not (r.pulsadas or r.ritmo or r.z!=r.pos.z or
                        (r.tercera and ui.visible and .002<r.zoom-r.brazo and self.recuperar)):
                    ui.sonido.actualizar(r,r.paso,dt)
                    return {'RUNNING_MODAL'}
                anterior=r.brazo
                fase=r.paso
                r.actualizar(dt)
                ui.sonido.actualizar(r,fase,dt)
                ui.mostrar()
                self.recuperar=abs(anterior-r.brazo)>.0001
                return {'RUNNING_MODAL'}
            if event.value=='PRESS' and getattr(event,'is_repeat',False):
                return {'RUNNING_MODAL'}
            if k=='MOUSEMOVE' and r.raton is None:
                return {'RUNNING_MODAL'}
            if event.value=='PRESS' and k=='H':
                ui.ayuda=(ui.ayuda+1)%3
            elif event.value=='PRESS' and k=='B':
                ui.sonido.alternar()
            elif event.value=='PRESS' and k=='P':
                reg=next(a for a in ui.area.regions if a.type=='WINDOW')
                ui.fotos.disparar(ui,reg.width/max(1,reg.height))
                ui.ayuda=1
            elif event.value=='PRESS' and k=='V':
                ui.ver_foto()
                ui.ayuda=1
            elif event.value=='PRESS' and k=='M':
                sh=ui.sp.shading
                sh.type='MATERIAL' if sh.type=='SOLID' else 'SOLID'
            else:
                r.evento(k,event.value,(event.mouse_x,event.mouse_y))
            self.recuperar=True
            ui.mostrar()
            return {'RUNNING_MODAL'}
        except Exception:
            self.cancel(context)
            raise

    recuperar=False

    def cancel(self,context):
        if self.timer is not None:
            context.window_manager.event_timer_remove(self.timer)
            self.timer=None
        self.sesion.cerrar()


def iniciar():
    for win in bpy.context.window_manager.windows:
        areas=[a for a in win.screen.areas if a.type=='VIEW_3D']
        if not areas:
            continue
        area=max(areas,key=lambda a:a.width*a.height)
        region=next(r for r in area.regions if r.type=='WINDOW')
        with bpy.context.temp_override(window=win,area=area,region=region):
            if bpy.app.background:
                modulo('pruebas').comprobar(bpy.context, Sesion, VIEW3D_OT_explorar_sarria, mov)
            else:
                bpy.ops.view3d.explorar_sarria('EXEC_DEFAULT')
        return None
    if bpy.app.background:
        raise RuntimeError('Falta una vista 3D en el estadio.')
    return .25


if __name__=='__main__':
    if bpy.app.background:
        iniciar()
    else:
        bpy.utils.register_class(VIEW3D_OT_explorar_sarria)
        bpy.app.timers.register(iniciar,first_interval=.35)
