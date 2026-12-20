"""Movimiento a pie por la geometría de la escena abierta. Unidades en metros."""
from math import atan2, ceil, cos, exp, floor, hypot, pi, sin
from mathutils import Vector
from mathutils.bvhtree import BVHTree

EJE = -54.8 + 2 * 109.6 / 9
# Posición aproximada de los pies y orientación inicial en cada zona.
LUGARES = {
    'ONE': ('Calle de Preferència', EJE, 65.9, -.12, 0.),
    'TWO': ('Pasarela de Preferència', EJE, 45.93, 3.064, .15),
    'THREE': ('Grada baja', EJE, 39.25, .896, .58),
    'FOUR': ('Centro del campo', 0., 0., .01, 2.83),
    'FIVE': ('Gol Sud', 59.8, -23., 2.36, -1.95),
    'SIX': ('Tribuna cubierta', -4., -51.52, 11.17, 3.04),
    'SEVEN': ('Gol Nord', -59.8, -23., 2.36, 1.95),
    'EIGHT': ('Banda de los banquillos', -6., -34.5, 0., 0.),
    'NINE': ('Avinguda de Sarrià', 48.3, -75.7, -.17, -1.17),
}
NUMEROS = {'NUMPAD_'+str(i): k for i,k in enumerate(LUGARES, 1)}
TECLAS = set('WASDIK') | {'UP_ARROW','DOWN_ARROW','LEFT_ARROW','RIGHT_ARROW',
                           'LEFT_SHIFT','RIGHT_SHIFT'}
Z = Vector((0,0,1))
RADIO = .245
ESCALON = .325
ALTURA = 1.78


def limitar(v, bajo, alto):
    return min(alto, max(bajo, v))


class Terreno:
    """La capa de colisiones contiene el estadio, excluyendo al propio aficionado."""
    def __init__(self, context, grupo):
        self.escena = context.scene
        self.capa = self.escena.view_layers.new('Sarrià · Geometría de paso')
        try:
            self.capa.use = False
            self.capa.layer_collection.children[grupo.name].exclude = True
            with context.temp_override(view_layer=self.capa):
                self.dg = context.evaluated_depsgraph_get()
                self._indexar()
        except Exception:
            self.cerrar()
            raise

    def cerrar(self):
        if self.capa:
            self.celdas = self.arboles = None
            self.escena.view_layers.remove(self.capa)
            self.capa = self.dg = None

    def _indexar(self):
        """Índice estático de proximidad. Solo se construye la malla de contacto al acercarse."""
        self.celdas = {}
        self.arboles = {}
        margen=6.0
        for ob in self.dg.objects:
            if ob.type!='MESH' or not ob.data.polygons:
                continue
            if ob.data.name.startswith(('01 · Ballico', '01 · Briznas')):
                continue  # La superficie del campo sostiene al aficionado.
            mundo=ob.matrix_world.copy()
            puntos=[mundo @ Vector(c) for c in ob.bound_box]
            x,y,z=zip(*puntos)
            xmin,xmax=min(x)-.001,max(x)+.001
            ymin,ymax=min(y)-.001,max(y)+.001
            inv=mundo.inverted_safe()
            original=ob.original
            llave=original.as_pointer() if original.modifiers else original.data.as_pointer()
            ficha=(xmin,xmax,ymin,ymax,min(z)-.001,max(z)+.001,
                   llave,original,inv,inv.to_3x3())
            # Cada rayo de cámara, pies o cuerpo mide menos de seis metros.
            for i in range(floor((xmin-margen)/8),floor((xmax+margen)/8)+1):
                for j in range(floor((ymin-margen)/8),floor((ymax+margen)/8)+1):
                    self.celdas.setdefault((i,j),[]).append(ficha)

    def impacto(self, p, dir, largo):
        if largo>6.:
            hit, punto, _, _, _, _ = self.escena.ray_cast(self.dg,p,dir,distance=largo)
            return punto if hit else None
        q=p+dir*largo
        x0,x1=min(p.x,q.x),max(p.x,q.x)
        y0,y1=min(p.y,q.y),max(p.y,q.y)
        z0,z1=min(p.z,q.z),max(p.z,q.z)
        cerca=None
        for a,b,c,d,e,f,llave,ob,inv,rot in self.celdas.get((floor(p.x/8),floor(p.y/8)),()):
            if a>x1 or b<x0 or c>y1 or d<y0 or e>z1 or f<z0:
                continue
            if llave not in self.arboles:
                self.arboles[llave]=BVHTree.FromObject(ob,self.dg)
            delta=rot @ dir
            escala=delta.length
            if escala<1.e-8:
                continue
            _,_,_,dist=self.arboles[llave].ray_cast(inv @ p,delta/escala,largo*escala)
            if dist is not None:
                largo=dist/escala
                cerca=p+dir*largo
        return cerca

    def apoyo(self, p, subida=ESCALON, bajada=.375):
        punto = self.impacto(p + Z*subida, -Z, subida+bajada)
        return punto.z if punto is not None else None

    def libre(self, p):
        return self.impacto(p+Z*.04, Z, ALTURA-.04) is None

    def intentar(self, p, avance):
        largo = avance.length
        if largo < 1e-7:
            return None
        q = p + avance
        suelo = self.apoyo(q)
        if suelo is None or abs(suelo-p.z) > .375:
            return None
        q.z = suelo
        # Las trazas laterales impiden que el torso atraviese jambas estrechas.
        dir = avance/largo
        lado = Vector((-dir.y, dir.x, 0))
        base = max(q.z,p.z)
        for lateral, margen in ((0., RADIO), (-.19,.125), (.19,.125)):
            origen = p+lado*lateral
            for altura in (.36, .66, .92, 1.13, 1.48, 1.71):
                origen.z = base+altura
                if self.impacto(origen, dir, margen+largo) is not None:
                    return None
        if not self.libre(q):
            return None
        return q

    def avanzar(self, p, delta):
        # Subpasos cortos, incluso si el visor pierde fotogramas. Deslizar por muros.
        n = max(1, ceil(delta.length/.095))
        d = delta/n
        for _ in range(n):
            q = self.intentar(p, d)
            if q is None and abs(d.x)>.0001 and abs(d.y)>.0001:
                for eje in sorted((Vector((d.x,0,0)),Vector((0,d.y,0))), key=lambda v:-v.length):
                    q = self.intentar(p, eje)
                    if q is not None:
                        break
            if q is None:
                break
            p = q
        return p

    def distancia_camara(self, centro, dir, derecha, largo):
        # El centro y los bordes próximos al objetivo deben quedar delante del muro.
        vertical = derecha.cross(dir).normalized()
        tope = largo
        for offset in (Vector(), derecha*.125, -derecha*.125, vertical*.105, -vertical*.105):
            orig = centro + offset
            punto = self.impacto(orig, dir, tope+.14)
            if punto is not None:
                tope = max(0., (punto-orig).length-.14)
        return tope

    def butaca(self, p, giro):
        """Busca solo al pulsar E. Cada módulo de la tribuna contiene varias plazas."""
        opciones = []
        mirada = Vector((sin(giro), -cos(giro), 0.))
        for ob in self.escena.objects:
            if ob.type != 'MESH' or not ob.data.name.startswith('Módulo de butacas · '):
                continue
            m = ob.matrix_world
            centro = m.translation
            if abs(centro.z-p.z) > .34 or (centro-p).length > 4.65:
                continue
            # El molde de tribunas._seatline usa pasos locales de medio metro.
            ancho = ob.bound_box[6][0] - ob.bound_box[0][0]
            n = round(ancho/.5)
            frente = -(m.to_3x3().col[1]).normalized()
            for i in range(n):
                q = m @ Vector(((i-(n-1)*.5)*.5, 0., 0.))
                delta = q-p
                d = delta.length
                if d > 1.55:
                    continue
                coste = d + .6*abs(delta.z) - .22*delta.dot(mirada)
                opciones.append((coste,q,frente))
        for _,q,frente in sorted(opciones,key=lambda a:a[0]):
            # No atravesar los muros del túnel ni una barandilla para entrar.
            paso = q + Z*.88 - (p + Z*.94)
            if self.impacto(p+Z*.94, paso.normalized(), paso.length) is not None:
                continue
            cubeta = self.impacto(q+Z*.51, -Z, .21)
            if cubeta is None or not .33 < cubeta.z-q.z < .41:
                continue
            if self.impacto(q+Z*.48, Z, .92) is not None:
                continue
            return q, atan2(frente.x,-frente.y), cubeta.z-q.z+.006
        return None


class Paseante:
    def __init__(self, terreno):
        self.terreno = terreno
        self.tercera = True
        self.zoom = 2.95
        self.pulsadas = set()
        self.raton = None
        self.sentado = False
        self.aviso_butaca = False
        self.retorno = None
        self.saltar('ONE')

    def saltar(self, tecla):
        nombre,x,y,z,yaw = LUGARES[tecla]
        q = Vector((x,y,z))
        suelo = self.terreno.apoyo(q,.47,.62)
        if suelo is None:
            return False
        q.z = suelo
        if not self.terreno.libre(q):
            return False
        self.orbita = False
        self.sentado = self.aviso_butaca = False
        self.retorno = None
        self.pos, self.z, self.sitio = q, suelo, nombre
        self.inicio = self.giro = self.cuerpo = yaw
        self.paso = self.ritmo = self.avance = 0.
        self.inclinacion = -.065
        self.brazo = self.zoom
        self.raton = None
        self.pulsadas.clear()
        return True

    def alternar_butaca(self):
        if self.sentado:
            self.pos,self.giro,self.cuerpo,self.inicio,self.inclinacion = self.retorno
            self.retorno = None
            self.sentado = False
        else:
            asiento = self.terreno.butaca(self.pos,self.giro)
            self.aviso_butaca = asiento is None
            if asiento is None:
                return
            self.retorno = self.pos.copy(),self.giro,self.cuerpo,self.inicio,self.inclinacion
            self.pos,self.cuerpo,self.altura_asiento = asiento
            self.inicio = self.giro = self.cuerpo
            self.inclinacion = -.075
            self.sentado = True
        self.z = self.pos.z
        self.paso = self.ritmo = 0.
        self.brazo = self.zoom
        self.pulsadas.clear()
        self.raton = None

    def centrar_retrato(self):
        self.azimut = self.cuerpo + pi - .32
        self.elevacion = -.105
        self.distancia_foto = 1.80

    def encuadrar_retrato(self, pies):
        a,v = self.azimut,self.elevacion
        dir = Vector((sin(a)*cos(v),-cos(a)*cos(v),sin(v)))
        rumbo = Vector((sin(self.cuerpo),-cos(self.cuerpo),0))
        base = self.altura_asiento+.785 if self.sentado else 1.60
        centro = pies + rumbo*(.145 if self.sentado else .035)
        # Al acercarse, pasar de medio cuerpo a primer plano sin perder la cara.
        def objetivo(d):
            return centro + Z*(base-min(.59,max(0.,d-.72)*.17))
        def tope(d):
            return self.terreno.distancia_camara(objetivo(d),-dir,
                        Vector((-cos(a),-sin(a),0)),d)
        d = tope(self.distancia_foto)
        if d < self.distancia_foto:
            d = tope(d)
        if d > .52:
            return objetivo(d)-dir*d, dir, True
        return None

    def evento(self, tecla, valor='PRESS', pos=None):
        tecla = NUMEROS.get(tecla,tecla)
        if tecla == 'WINDOW_DEACTIVATE':
            self.raton = None
            self.pulsadas.clear()
        elif tecla == 'LEFTMOUSE':
            self.raton = pos if valor=='PRESS' else None
        elif tecla == 'MOUSEMOVE' and self.raton is not None:
            if self.orbita:
                self.azimut -= .006*(pos[0]-self.raton[0])
                self.elevacion = limitar(self.elevacion+.005*(pos[1]-self.raton[1]),-.98,.68)
                self.raton = pos
                return
            self.giro -= .0042*(pos[0]-self.raton[0])
            self.inclinacion = limitar(self.inclinacion+.0042*(pos[1]-self.raton[1]),-1.15,1.17)
            self.raton = pos
        elif valor == 'RELEASE':
            self.pulsadas.discard(tecla)
        elif valor == 'PRESS':
            self.aviso_butaca = False
            if tecla == 'O':
                self.orbita = not self.orbita
                self.raton = None
                self.pulsadas.clear()
                if self.orbita:
                    self.centrar_retrato()
                return
            if self.orbita:
                if tecla == 'R':
                    self.centrar_retrato()
                    return
                if tecla in ('WHEELUPMOUSE', 'WHEELDOWNMOUSE'):
                    paso = -.16 if tecla=='WHEELUPMOUSE' else .16
                    self.distancia_foto = limitar(self.distancia_foto+paso,.78,4.40)
                    return
                if tecla in TECLAS or tecla in ('E','C'):
                    self.orbita = False
                    self.raton = None
            if tecla in LUGARES:
                self.saltar(tecla)
            elif tecla == 'E':
                self.alternar_butaca()
            elif tecla in TECLAS:
                self.pulsadas.add(tecla)
            elif tecla == 'C':
                self.tercera = not self.tercera
                self.brazo = self.zoom
            elif tecla == 'R':
                self.giro = self.inicio
                self.inclinacion = -.065
                self.cuerpo = self.giro
            elif tecla in ('WHEELUPMOUSE', 'WHEELDOWNMOUSE'):
                self.zoom = limitar(self.zoom+(-.32 if tecla=='WHEELUPMOUSE' else .32),1.65,5.50)
                self.brazo = min(self.zoom,self.brazo)

    def actualizar(self, dt):
        dt = limitar(dt,0.,.085)
        t = self.pulsadas
        self.giro += 1.8*dt*(('LEFT_ARROW' in t)-('RIGHT_ARROW' in t))
        self.inclinacion = limitar(self.inclinacion+dt*(('I' in t)-('K' in t)),-1.15,1.17)
        f = int('W' in t or 'UP_ARROW' in t)-int('S' in t or 'DOWN_ARROW' in t)
        s = int('D' in t)-int('A' in t)
        carrera = bool(t & {'LEFT_SHIFT','RIGHT_SHIFT'})
        recorrido = 0.
        if self.sentado:
            self.giro = limitar(self.giro,self.cuerpo-1.48,self.cuerpo+1.48)
        if (f or s) and dt and not self.sentado:
            a = self.giro
            dir = Vector((sin(a)*f-cos(a)*s, -cos(a)*f-sin(a)*s, 0.)).normalized()
            q = self.terreno.avanzar(self.pos, dir * (3.65 if carrera else 1.68) * dt)
            dif = q-self.pos
            recorrido = hypot(dif.x, dif.y)
            if recorrido > 1.e-5:
                self.pos = q
                destino = atan2(dif.x,-dif.y)
                ang = destino-self.cuerpo
                self.cuerpo += limitar(atan2(sin(ang),cos(ang)), -10*dt, 10*dt)
                self.paso = (self.paso + recorrido*2*pi/(2.03 if carrera else 1.49))%(2*pi)
                self.avance += recorrido
        self.ritmo += ((min(1.30,recorrido/max(.001,dt)/1.68)) - self.ritmo)*(1-exp(-16*dt))
        self.z += (self.pos.z-self.z)*(1-exp(-18*dt))
        if abs(self.z-self.pos.z)<.0005:
            self.z = self.pos.z
        if self.ritmo<.002:
            self.ritmo=0.
        self.brazo += (self.zoom-self.brazo)*(1-exp(-6*dt))

    def ubicacion(self):
        x,y,z=self.pos
        if abs(x-EJE)<1.15 and 46.6<y<59.2:
            return 'Escalera de Preferència' if y<55.2 else 'Acceso de Preferència'
        if abs(x)<53 and abs(y)<35.1:
            return 'Centro del campo' if x*x+y*y<9.15**2 else 'Terreno de juego'
        if abs(x)<54 and -38.<y<-35.1:
            return 'Banda de los banquillos'
        if abs(x)<55 and 37.5<y<59.2 and z>.4:
            if z>7.: return 'Anfiteatro de Preferència'
            return 'Pasarela de Preferència' if 2.99<z<3.15 else 'Grada de Preferència'
        if abs(x)<55 and -61.<y<-37.5 and z>.4:
            return 'Tribuna cubierta'
        if abs(x)>52.5 and abs(y)<48. and z>.4:
            return 'Gol Sud' if x>0. else 'Gol Nord'
        if abs(x)<60 and 59.<y<75.:
            return 'Calle de Preferència'
        if -68.<x<80. and -100.<y<-61.:
            return 'Avinguda de Sarrià'
        return 'Sarrià'

    def pose(self):
        if self.sentado:
            self.giro = limitar(self.giro,self.cuerpo-1.48,self.cuerpo+1.48)
        a = self.giro
        pies = Vector((self.pos.x, self.pos.y, self.z))
        self.retrato_visible = False
        if self.orbita:
            retrato = self.encuadrar_retrato(pies)
            if retrato is not None:
                self.retrato_visible = True
                return retrato
        frente = Vector((sin(a),-cos(a),0))
        if self.tercera:
            v = limitar(self.inclinacion-(.245 if self.sentado else .145),-1.26,.95)
            dir = frente*cos(v)+Z*sin(v)
            pivote = pies + Z*(self.altura_asiento+.61 if self.sentado else 1.23)
            maximo = self.terreno.distancia_camara(pivote,-dir,Vector((-cos(a),-sin(a),0)),self.zoom)
            self.brazo = min(maximo,self.brazo)
            if self.brazo > .86:
                return pivote-dir*self.brazo, dir, True
        v = self.inclinacion
        ojo = pies+Z*(1.635-.012*cos(2*self.paso)*self.ritmo)
        if self.sentado:
            ojo = pies+Z*(self.altura_asiento+.778)+Vector((sin(self.cuerpo),-cos(self.cuerpo),0.))*.229
        return ojo, frente*cos(v)+Z*sin(v), False
