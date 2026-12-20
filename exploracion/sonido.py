"""Paseo de Sarrià. Audio optativo con las tomas locales de la visita."""
from math import cos, exp, hypot, pi
from pathlib import Path

EJE = -54.8 + 2 * 109.6 / 9  # Eje del acceso de Preferència en movimiento.py.
BANCO = ('calle', 'grada') + tuple(f'{s}{i}' for s in ('paso', 'eco', 'hierba') for i in range(4))


def _fundido(a, b, x):
    t = max(0., min(1., (x-a)/(b-a)))
    return t*t*(3.-2.*t)


def perfil(pos):
    """Ganancias de tráfico, tráfico amortiguado, aire, eco de pasos y césped."""
    x, y, z = pos
    # La galería empieza en el portón (y=59), la escalera sale de la
    # cubierta en y≈51 y termina junto a la pasarela (y≈46,5).
    eje = _fundido(1.5, .83, abs(x-EJE)) * _fundido(5., 3.35, z)
    puerta = _fundido(60., 57.3, y)
    salida = _fundido(46.55, 51.2, y)
    galeria = eje * puerta * salida
    exterior = max(_fundido(56.4, 61., abs(y)), _fundido(74., 80., abs(x)))
    exterior *= _fundido(3., .5, z)
    hierba = _fundido(53.6, 52.45, abs(x))*_fundido(35.75, 34.98, abs(y))*_fundido(.5, .1, z)
    calle = (.105+.61*exterior-.055*hierba)*(1.-.97*galeria)
    muro = galeria*(.115+.17*_fundido(51., 59., y))
    aire = (.60-.44*exterior+.065*hierba)*(1.-.92*galeria)
    # Algo de reflexión bajo la tribuna cubierta, sin el eco pleno del pasillo.
    visera = _fundido(39., 47., -y)*_fundido(61., 58., -y)*_fundido(56., 52., abs(x))
    return calle, muro, aire, max(galeria, .21*visera), hierba


class Sonido:
    def __init__(self, ruta=None):
        self.ruta = Path(ruta) if ruta else Path(__file__).resolve().with_name('sonidos')
        self.salida = self.calle = self.grada = self.muro = None
        self.banco = {}
        self.apoyos = []
        self.indice = 0
        self.error = self.pausado = False
        self._pos = self._avance = None

    @property
    def activo(self):
        return self.salida is not None

    @property
    def _ambientes(self):
        return self.calle, self.muro, self.grada

    def alternar(self):
        if self.activo:
            self.cerrar()
            return
        try:
            import aud
            self.banco = {n:aud.Sound.file(str(self.ruta/(n+'.wav'))).cache() for n in BANCO}
            # La calle filtrada y la directa deben compartir reloj y posición.
            filtrada = self.banco['calle'].lowpass(610., .68).cache()
            self.salida = aud.Device()
            self.salida.lock()
            try:
                self.calle = self.salida.play(self.banco['calle'])
                self.muro = self.salida.play(filtrada)
                self.grada = self.salida.play(self.banco['grada'])
                for pista in self._ambientes:
                    pista.volume = 0.
                    pista.loop_count = -1
            finally:
                self.salida.unlock()
            self.error = False
        except Exception as exc:
            self._fallo(exc)

    def actualizar(self, r, anterior, dt):
        if not self.activo or self.pausado:
            return
        try:
            calle, muro, aire, eco, hierba = perfil(r.pos)
            # Incluso a baja frecuencia de dibujo el fundido dura lo mismo.
            mezcla = 1.-exp(-5.3*min(.12, max(0., dt)))
            for pista, nivel in zip(self._ambientes, (calle, muro, aire)):
                delta = nivel-pista.volume
                if abs(delta) > .0002:
                    pista.volume += delta*mezcla

            avance = getattr(r, 'avance', None)
            previo, pos = self._avance, self._pos
            self._avance, self._pos = avance, tuple(r.pos)
            sentado = getattr(r, 'sentado', False)
            # El paseante limita cada actualización a 0,085 s y 3,65 m/s.
            salto = (avance is not None and
                     (avance == 0. or (previo is not None and avance < previo) or
                      (pos and hypot(pos[0]-r.pos[0], pos[1]-r.pos[1]) > .36)))
            if sentado or salto:
                self._detener_pasos()
                return
            if (dt <= 0. or r.ritmo < .01 or (previo is not None and avance == previo)
                    or not 0. < (r.paso-anterior) % (2*pi) < 1.45):
                return
            # Cada máximo del avance de un pie marca un contacto con el suelo.
            fase = int((r.paso+pi*.5)//pi) % 2
            if fase == int((anterior+pi*.5)//pi) % 2:
                return
            lado = (-1. if fase else 1.) * cos(getattr(r, 'cuerpo', 0.)-getattr(r, 'giro', 0.))
            self._pisada(r.ritmo, lado, eco, hierba)
        except Exception as exc:
            self._fallo(exc)

    def _pisada(self, ritmo, lado, eco, hierba):
        i = self.indice % 4
        tono = (.97, 1.04, 1., .95)[i]+(.08 if ritmo>1.12 else 0.)
        nivel = min(.69, .43+.17*ritmo)
        # paso y eco contienen el mismo ataque alineado. La suma lineal
        # preserva el nivel del impacto y abre la cola según la posición.
        pesos = (('paso', (1.-hierba)*(1.-eco)), ('eco', (1.-hierba)*eco), ('hierba', hierba))
        self.salida.lock()
        try:
            for grupo, peso in pesos:
                if peso < .002:
                    continue
                pista = self.salida.play(self.banco[grupo+str(i)])
                self.apoyos.append(pista)
                pista.volume = nivel*peso
                pista.pitch = tono
                pista.relative = True
                pista.location = (.16*lado, -.25, -1.)
            # Máximo de dos voces por paso y cuatro pasos solapados.
            while len(self.apoyos) > 8:
                self.apoyos.pop(0).stop()
            self.indice += 1
        finally:
            self.salida.unlock()

    def pausar(self, valor=True):
        """Congela los bucles al ver una foto y descarta las colas de pisadas."""
        if not self.activo or self.pausado == valor:
            return
        try:
            self.pausado = valor
            self._pos = self._avance = None
            self._detener_pasos()
            self.salida.lock()
            try:
                for pista in self._ambientes:
                    if valor:
                        pista.pause()
                    else:
                        pista.volume = 0.
                        pista.resume()
            finally:
                self.salida.unlock()
        except Exception as exc:
            self._fallo(exc)

    def _fallo(self, exc):
        self.error = True
        print('Audio de la visita no disponible', exc)
        self.cerrar()

    def _detener_pasos(self):
        for pista in self.apoyos:
            try:
                pista.stop()
            except Exception:
                pass
        self.apoyos.clear()

    def cerrar(self):
        self._detener_pasos()
        for pista in self._ambientes:
            if pista is not None:
                try:
                    pista.stop()
                except Exception:
                    pass
        self.banco.clear()
        self.indice = 0
        self.calle = self.grada = self.muro = self.salida = None
        self._pos = self._avance = None
        self.pausado = False
