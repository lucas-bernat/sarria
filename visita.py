"""Visita a pie de Sarrià · Blender 4.4. Este archivo funciona junto al .blend.

Desde el directorio del proyecto
    blender Sarria-1997.blend --python visita.py

W/S o ↑/↓ recorren la escalera en ambos sentidos. Mayús acelera.
En la pasarela (tecla 2), A/D permiten caminar de lado hasta el túnel o el fondo.
Desde allí W/S vuelven al eje de la escalera y continúan por el recorrido.
Arrastra con el botón izquierdo para mirar. ←/→ giran, I/K suben o bajan
la mirada y R la centra. 1, 2 y 3 saltan a la calle, pasarela y primera fila.
4–9 abren miradores. Esc cierra el paseo y restaura la vista de Blender.
Para repetir en la misma sesión, usa F3 y busca «Visita de Sarrià».

Para comprobar la visita sin interfaz, renderizado ni cambios en disco
    blender -b Sarria-1997.blend --python-exit-code 1 --python visita.py

La vista utiliza la geometría de la maqueta en modo sólido. El desplazamiento
está limitado al acceso de Preferencia y su pasarela. No hay personaje animado.
El itinerario es una hipótesis de circulación basada en la maqueta.
"""

from math import atan, atan2, cos, hypot, radians, sin
from time import perf_counter

import bpy
from mathutils import Vector


LARGO = 26.70
EJE = -54.8 + 2 * 109.6 / 9
LIMITE_NORTE = -52.5
LIMITE_TUNEL = -2.95  # El muro del túnel de los jugadores separa ambos sectores.
ALTURA = 1.63
VISTAS = {
    'FOUR': ('02', 'Gol Sud'),
    'FIVE': ('03', 'Bajo la visera'),
    'SIX': ('20', 'Tribuna de pie'),
    'SEVEN': ('05', 'Césped'),
    'EIGHT': ('17', 'Banquillo'),
    'NINE': ('01', 'Vista aérea'),
}
TECLADO = dict(zip(('NUMPAD_' + str(i) for i in range(1, 10)),
                    ('ONE', 'TWO', 'THREE', *VISTAS)))
VELOCIDAD = 1.5
PASO = .08
VENTANA = .49


def curva(x):
    return 1.2 * (1 - (x / 54.8)**2)


CRUCE = 65.90 - 45.1 - curva(EJE)


def limitar(x, a, b):
    return max(a, min(b, x))


def suave(a, b, x):
    u = limitar((x-a)/(b-a), 0., 1.)
    return u*u*(3.-2.*u)


def muestra(distancia):
    """Perfil de model.tribunas.route_points, independiente del repositorio."""
    y = 65.9 - distancia
    x = EJE + .60 * suave(60., 65.90, y)
    borde = 44.50 + curva(EJE)
    suelo = -.12 + 3.184 * limitar((54.987+.333*.5-y)/(.333*18), 0., 1.)
    if y < borde+.15:
        suelo -= .20 * suave(borde+.15, borde-.15, y)
        suelo -= .246 * max(0., (borde-.488-y)/.70)
    pendiente = .167 * suave(59.6, 65.3, y)
    pendiente += .265 * suave(59.6, 55.5, y) * (1-suave(53.6, 49.55, y))
    pendiente -= .08 * suave(50.1, 46.5, y) * (1-suave(44.9, 40., y))
    pendiente += .042 * suave(42.4, 39.25, y)
    giro = -.131 * suave(59.8, 65.9, y) + .49 * suave(50.1, 42.8, y)
    giro += .11 * suave(42.1, 39.2, y)
    return Vector((x, y, suelo+ALTURA)), giro, atan(pendiente)


def avanzar_hasta(valor, meta, paso):
    return valor + limitar(meta-valor, -paso, paso)


class Recorrido:
    """Estado puramente local. No se utiliza la cámara activa para navegar."""

    def __init__(self, escena):
        self.miradores = {}
        for tecla, (numero, nombre) in VISTAS.items():
            cam = next((o for o in escena.objects if o.type == 'CAMERA'
                        and o.name.startswith(numero+' ')), None)
            if cam is not None:
                m = cam.matrix_world.copy()
                v = m.to_quaternion() @ Vector((0, 0, -1))
                self.miradores[tecla] = (m.translation.copy(), atan2(v.x, -v.y),
                                        atan2(v.z, hypot(v.x, v.y)))
        self.pulsadas = set()
        self.raton = None
        self.saltar('ONE')

    def saltar(self, tecla):
        self.pulsadas.clear()
        self.raton = None
        self.giro = self.alzado = 0.
        self.vista = tecla if tecla in self.miradores else None
        self.distancia = {'ONE': 0., 'TWO': CRUCE, 'THREE': LARGO}.get(tecla, CRUCE)
        self.x = EJE

    @property
    def en_pasarela(self):
        return self.vista is None and abs(self.distancia-CRUCE) <= VENTANA

    def entrada(self, tecla, valor, pos=None):
        tecla = TECLADO.get(tecla, tecla)
        if tecla == 'WINDOW_DEACTIVATE':
            self.pulsadas.clear()
            self.raton = None
        elif tecla == 'LEFTMOUSE':
            self.raton = pos if valor == 'PRESS' else None
        elif tecla == 'MOUSEMOVE' and self.raton is not None:
            self.giro -= (pos[0]-self.raton[0])*.0042
            self.alzado = limitar(self.alzado+(pos[1]-self.raton[1])*.0042, -1.5, 1.5)
            self.raton = pos
        elif valor == 'RELEASE':
            self.pulsadas.discard(tecla)
        elif valor == 'PRESS':
            if tecla in ('ONE', 'TWO', 'THREE') or tecla in self.miradores:
                self.saltar(tecla)
            elif tecla == 'R':
                self.alzado = self.giro = 0.
            elif tecla in {'W','S','UP_ARROW','DOWN_ARROW','LEFT_ARROW','RIGHT_ARROW',
                            'I','K','A','D','LEFT_SHIFT','RIGHT_SHIFT'}:
                if self.vista and tecla in {'W','S','UP_ARROW','DOWN_ARROW','A','D'}:
                    self.saltar('TWO')
                self.pulsadas.add(tecla)

    def actualizar(self, dt):
        dt = limitar(dt, 0., PASO)
        keys = self.pulsadas
        self.giro += dt * 1.67 * (('LEFT_ARROW' in keys)-('RIGHT_ARROW' in keys))
        self.alzado = limitar(self.alzado + dt * (('I' in keys)-('K' in keys)), -1.5, 1.5)
        rapido = 'LEFT_SHIFT' in keys or 'RIGHT_SHIFT' in keys
        paso = dt * VELOCIDAD * (2.35 if rapido else 1.)
        avance = int('W' in keys or 'UP_ARROW' in keys)-int('S' in keys or 'DOWN_ARROW' in keys)
        lado = int('A' in keys)-int('D' in keys)
        if lado and self.en_pasarela:
            if self.distancia != CRUCE:
                self.distancia = avanzar_hasta(self.distancia, CRUCE, paso)
            else:
                self.x = limitar(self.x + paso*lado, LIMITE_NORTE, LIMITE_TUNEL)
        elif avance:
            if self.x != EJE:
                self.x = avanzar_hasta(self.x, EJE, paso*1.9)
            else:
                self.distancia = limitar(self.distancia+paso*avance, 0., LARGO)

    def pose(self):
        if self.vista:
            ojo, yaw, pitch = self.miradores[self.vista]
        elif self.x != EJE:
            ojo = Vector((self.x, 45.1+curva(self.x), 3.064+ALTURA))
            yaw = muestra(CRUCE)[1] + .40*(atan2(-self.x, 46)-atan2(-EJE, 46))
            pitch = muestra(CRUCE)[2]
        else:
            ojo, yaw, pitch = muestra(self.distancia)
        yaw += self.giro
        pitch = limitar(pitch + self.alzado, radians(-84), radians(84))
        direccion = Vector((sin(yaw)*cos(pitch), -cos(yaw)*cos(pitch), sin(pitch)))
        return ojo, direccion

    def titulo(self):
        if self.vista:
            sitio = VISTAS[self.vista][1]
        elif self.en_pasarela:
            sitio = 'Pasarela · A/D lateral'
        elif self.distancia < 7:
            sitio = 'Calle'
        elif self.distancia < 17:
            sitio = 'Acceso'
        else:
            sitio = 'Preferencia'
        return (f'Sarrià 97   /   {sitio}      W/S  caminar    ·    Arrastrar  mirar    '
                '·    2  pasarela    ·    4–9  miradores    ·    R  centrar    ·    Esc  salir')


class Vista:
    """Conserva el encuadre de la región y todos los valores que se tocan."""

    def __init__(self, area):
        self.area = area
        espacio = area.spaces.active
        region = espacio.region_3d
        self.espacio, self.region = espacio, region
        self.antes = []
        for obj, nombres in (
            (espacio, ('lens','clip_start','clip_end')),
            (espacio.overlay, ('show_overlays',)),
            (espacio.shading, ('type','color_type')),
            (region, ('view_distance','view_location','view_rotation',
                      'view_camera_zoom','view_camera_offset','view_perspective')),
            (espacio, ('lock_camera',)),  # Reconectar la cámara al final de la restauración.
        ):
            for nombre in nombres:
                valor = getattr(obj, nombre)
                self.antes.append((obj, nombre, valor.copy() if hasattr(valor, 'copy') else valor))
        self.texto = None

    def iniciar(self):
        sp = self.espacio
        sp.lock_camera = False
        self.region.view_perspective = 'PERSP'
        sp.clip_start, sp.clip_end = .035, 3000.
        sp.lens = 42.
        sp.overlay.show_overlays = False
        sp.shading.type = 'SOLID'
        sp.shading.color_type = 'MATERIAL'
        self.region.view_distance = 1.

    def mostrar(self, recorrido):
        ojo, direccion = recorrido.pose()
        self.region.view_rotation = direccion.to_track_quat('-Z','Y')
        self.region.view_location = ojo + direccion
        titulo = recorrido.titulo()
        if titulo != self.texto and not bpy.app.background:
            self.area.header_text_set(titulo)
            self.texto = titulo
        self.area.tag_redraw()

    def restaurar(self):
        for obj, nombre, valor in self.antes:
            setattr(obj, nombre, valor)
        if not bpy.app.background:
            self.area.header_text_set(None)
        self.area.tag_redraw()


class VIEW3D_OT_visita_sarria(bpy.types.Operator):
    bl_idname = 'view3d.visita_sarria'
    bl_label = 'Visita de Sarrià'
    bl_options = {'BLOCKING'}

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == 'VIEW_3D'

    def invoke(self, context, event):
        return self.execute(context)

    def execute(self, context):
        if bpy.app.background:
            comprobar(context)
            return {'FINISHED'}
        self.reloj = None
        self.visita = Recorrido(context.scene)
        self.visor = Vista(context.area)
        try:
            self.visor.iniciar()
            self.visor.mostrar(self.visita)
            self.ultimo = perf_counter()
            self.reloj = context.window_manager.event_timer_add(1/60, window=context.window)
            context.window_manager.modal_handler_add(self)
            return {'RUNNING_MODAL'}
        except Exception:
            self.cancel(context)
            raise

    def modal(self, context, event):
        try:
            if event.type == 'ESC':
                self.cancel(context)
                return {'CANCELLED'}
            if event.type == 'TIMER':
                ahora = perf_counter()
                dt, self.ultimo = ahora-self.ultimo, ahora
                if not self.visita.pulsadas:
                    return {'RUNNING_MODAL'}
                self.visita.actualizar(dt)
            else:
                self.visita.entrada(event.type, event.value, (event.mouse_x, event.mouse_y))
            self.visor.mostrar(self.visita)
            return {'RUNNING_MODAL'}
        except Exception:
            self.cancel(context)
            raise

    def cancel(self, context):
        if self.reloj is not None:
            context.window_manager.event_timer_remove(self.reloj)
            self.reloj = None
        try:
            self.visor.restaurar()
        except ReferenceError:
            pass  # La ventana o su área han dejado de existir.


def iniciar():
    for window in bpy.context.window_manager.windows:
        areas = [a for a in window.screen.areas if a.type=='VIEW_3D']
        if not areas:
            continue
        area = max(areas, key=lambda a: a.width*a.height)
        region = next(r for r in area.regions if r.type=='WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            bpy.ops.view3d.visita_sarria('EXEC_DEFAULT')
            return None
    if bpy.app.background:
        raise RuntimeError('No hay vista 3D en la escena de prueba.')
    return .25


def comprobar(context):
    """Prueba la navegación real sobre la maqueta ya abierta, sin reproducirla."""
    escena = context.scene
    deps = context.evaluated_depsgraph_get()
    estado = (escena.camera, escena.frame_current, len(escena.objects),
              [(o, o.matrix_world.copy()) for o in escena.objects if o.type == 'CAMERA'])
    r = Recorrido(escena)
    vista = Vista(context.area)
    total = 0
    minimo = 4.

    def tecla(t, estado='PRESS', pos=None):
        r.entrada(t, estado, pos)

    def mover(t, pasos, rapido=False):
        if rapido:
            tecla('LEFT_SHIFT')
        tecla(t)
        for _ in range(pasos):
            r.actualizar(.05)
        tecla(t, 'RELEASE')
        if rapido:
            tecla('LEFT_SHIFT', 'RELEASE')

    def verificar(pasarela=False):
        nonlocal total, minimo
        vista.mostrar(r)
        region = vista.region
        ojo, direccion = r.pose()
        real = region.view_location + region.view_rotation @ Vector((0, 0, region.view_distance))
        assert (real-ojo).length < 1e-4
        assert (region.view_rotation @ Vector((0, 0, -1))).dot(direccion) > .99999
        for offset in (-.245, 0., .245):
            origen = ojo + Vector((0, offset, -.45) if pasarela else (offset, 0, -.45))
            hit, suelo, _, _, obj, _ = escena.ray_cast(deps, origen, (0, 0, -1), distance=2.2)
            assert hit and abs(ojo.z-suelo.z-ALTURA)<.2, (ojo, 'apoyo', obj)
            techo, p, _, _, obj, _ = escena.ray_cast(
                deps, suelo + Vector((0,0,.034)), (0,0,1), distance=3.95)
            if techo:
                minimo = min(minimo, p.z-suelo.z)
                assert p.z-suelo.z >= 2., (ojo, 'obstáculo', obj)
            total += 1

    try:
        vista.iniciar()
        assert len(r.miradores)==6, 'Se requiere la escena completa de Sarrià.'
        assert r.distancia==0.
        verificar()
        tecla('W')
        for _ in range(368):
            r.actualizar(.05)
            verificar()
        tecla('W', 'RELEASE')
        assert r.distancia==LARGO
        mover('DOWN_ARROW', 170, True)
        assert r.distancia==0.
        mover('UP_ARROW', 12)
        mover('S', 14)
        assert r.distancia==0.
        tecla('TWO')
        verificar(True)
        for lado, final in (('D', LIMITE_NORTE), ('A', LIMITE_TUNEL)):
            tecla(lado)
            for _ in range(1450):
                r.actualizar(.05)
                verificar(True)
                if r.x==final:
                    break
            tecla(lado,'RELEASE')
            assert r.x==final
        mover('W', 330, True)
        assert r.x==EJE and r.distancia==LARGO
        tecla('NUMPAD_2')
        mover('D', 10)
        mover('S', 300)
        assert r.x==EJE and r.distancia==0.
        for key in ('ONE','TWO','THREE',*VISTAS):
            tecla(key)
            vista.mostrar(r)
            assert r.vista==(key if key in VISTAS else None)
            initial = r.pose()[1].copy()
            tecla('LEFTMOUSE','PRESS',(410, 200))
            tecla('MOUSEMOVE','NOTHING',(612, 378))
            tecla('LEFTMOUSE','RELEASE',(612, 378))
            assert (r.pose()[1]-initial).length > .1
            tecla('R')
            assert (r.pose()[1]-initial).length < 1.e-6
            mover('LEFT_ARROW', 10)
            mover('I', 40)
            assert r.alzado==1.5 and r.giro>0
            mover('RIGHT_ARROW', 12)
            mover('K', 80)
            assert r.alzado==-1.5 and r.giro<0
            tecla('WINDOW_DEACTIVATE')
            assert not r.pulsadas
        mover('W', 2)
        assert not r.vista and r.distancia>CRUCE

        # Reproduce la entrega de eventos al operador, incluida la salida con Esc.
        from types import SimpleNamespace
        op = VIEW3D_OT_visita_sarria
        agente = SimpleNamespace(visor=vista, visita=r, reloj=None)
        agente.cancel = lambda ctx: op.cancel(agente, ctx)

        def evento(tipo, valor='PRESS'):
            event = SimpleNamespace(type=tipo, value=valor, mouse_x=200, mouse_y=125)
            return op.modal(agente, context, event)

        evento('ONE')
        evento('W')
        agente.ultimo = perf_counter() - .05
        assert evento('TIMER', 'NOTHING') == {'RUNNING_MODAL'}
        evento('W', 'RELEASE')
        assert 0 < r.distancia <= PASO * VELOCIDAD and not r.pulsadas
        assert evento('ESC') == {'CANCELLED'}
    except Exception:
        vista.restaurar()
        raise
    for obj, name, before in vista.antes:
        after = getattr(obj, name)
        if hasattr(before,'__iter__') and not isinstance(before, str):
            assert all(abs(x-y)<1e-4 for x,y in zip(before, after)), name
        else:
            assert before==after, name
    assert estado[:3]==(escena.camera, escena.frame_current, len(escena.objects))
    assert all(cam.matrix_world==m for cam, m in estado[3])
    print(f'VISITA OK · {total} controles de paso · gálibo mínimo {minimo:.3f} m · '
          f'{len(r.miradores)} miradores · {len(estado[3])} cámaras intactas · vista restaurada')


if __name__ == '__main__':
    bpy.utils.register_class(VIEW3D_OT_visita_sarria)
    if bpy.app.background:
        iniciar()
    else:
        bpy.app.timers.register(iniciar, first_interval=.4)
