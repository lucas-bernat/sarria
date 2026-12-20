"""Prueba local del movimiento y del banco real. blender -b -noaudio Sarria-1997.blend -P checks/validar_sonido.py."""
from pathlib import Path
from math import log10
from unittest.mock import patch
import importlib.util
import sys
import wave
import aud
import bpy
import numpy as np

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
FPS = 60
HZ = 24000
N = HZ//FPS


def cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


carpeta = ROOT/'exploracion'
RUTA = carpeta/'sonidos'
son = cargar('prueba_sarria_sonido', carpeta/'sonido.py')
mov = cargar('prueba_sarria_movimiento', carpeta/'movimiento.py')
print('Controlador', carpeta)


class Voz:
    def __init__(self, sonido):
        self.audio = sonido
        self.volume = self.pitch = 1.
        self.relative = self.pausada = self.fin = False
        self.location = (0., 0., 0.)
        self.loop_count = self.cursor = 0

    def stop(self):
        self.fin = True

    def pause(self):
        self.pausada = True

    def resume(self):
        self.pausada = False

    def leer(self, n):
        if self.fin or self.pausada:
            return 0.
        data = self.audio.data()
        assert self.audio.specs[0] == HZ
        indices = self.cursor + np.arange(n)*self.pitch
        self.cursor += n*self.pitch
        if self.loop_count == -1:
            return data[indices.astype(int)%len(data)]*self.volume
        assert data.shape[1] == 1 and self.relative and 0. < self.volume <= .69
        x = np.interp(indices, np.arange(len(data)), data[:, 0], right=0.)
        self.fin = self.cursor >= len(data)
        # La ubicación estéreo del dispositivo real depende del motor de salida.
        # La maqueta de escucha usa un paneo de potencia constante.
        lado = self.location[0]
        return x[:, None]*np.sqrt([.5-.5*lado, .5+.5*lado])*self.volume


class Memoria:
    def __init__(self):
        self.voces = []
        self.bloqueo = 0

    def lock(self):
        self.bloqueo += 1

    def unlock(self):
        self.bloqueo -= 1
        assert self.bloqueo == 0

    def play(self, sonido):
        assert self.bloqueo == 1
        pista = Voz(sonido)
        self.voces.append(pista)
        return pista

    def leer(self):
        assert self.bloqueo == 0
        self.voces[:] = [v for v in self.voces if not v.fin]
        bloque = np.zeros((N, 2))
        for v in self.voces:
            bloque += v.leer(N)
        return bloque


def prueba(terreno):
    s = son.Sonido(RUTA)
    assert not s.activo
    s.alternar()
    assert s.activo and not s.error and len(s.banco) == 14
    assert set(s.gestos)==set(son.GESTOS) and len(s.gestos)==5
    assert len(s.salida.voces) == 3 and all(v.volume == 0. for v in s._ambientes)
    # Señal de cámara, 100 % en memoria, sin llamadas a aud.Device.
    for n, archivo in {**s.banco,**s.gestos}.items():
        x = archivo.data()
        assert np.isfinite(x).all() and 0. < abs(x).max() < .36, n
        assert archivo.specs == (HZ, 2 if n in ('calle', 'grada') else 1)
    def agudos(x):
        esp = np.fft.rfft(x[:,0])
        return np.linalg.norm(esp[np.fft.rfftfreq(len(x), 1./HZ) > 1400])
    filtrado = 20*log10(agudos(s.muro.audio.data())/agudos(s.calle.audio.data()))
    assert filtrado < -10.
    print(f'19 WAV leídos · atenuación del tráfico por encima de 1,4 kHz {filtrado:.1f} dB')

    r = mov.Paseante(terreno)
    assert abs(r.pos.x-son.EJE)<.0001
    bloques, apoyos, niveles = [], [], []
    def tick(capturar=False):
        fase = r.paso
        r.actualizar(1./FPS)
        cuenta = s.indice
        s.actualizar(r, fase, 1./FPS)
        assert s.activo and not s.error
        if capturar:
            niveles.append([p.volume for p in s._ambientes])
            if s.indice > cuenta:
                apoyos.append((len(bloques), r.pos.y, s.apoyos[-1].location[0]))
            bloques.append(s.salida.leer())
    for _ in range(45):
        tick(True)
    r.evento('W')
    for _ in range(950):   # 26,6 m de calle a primera fila
        tick(True)
    r.evento('W', 'RELEASE')
    for _ in range(90):
        tick(True)
    assert 39.18 < r.pos.y < 39.42, r.pos
    print('Primera fila', r.pos)
    assert s.indice == len(apoyos) == round(r.avance/.745) == 36
    assert all(a[2]*b[2]<0 for a,b in zip(apoyos, apoyos[1:]))
    assert all(abs((a[0]-45)/FPS - (i+.5)*.745/1.68) < 1./FPS for i,a in enumerate(apoyos))
    niveles = np.array(niveles)
    assert niveles[44,0]>.68 and niveles[500,0]<.01 and niveles[500,1]>.14
    assert niveles[500,2]<.07 and niveles[-1,2]>.59
    assert np.max(np.abs(np.diff(niveles[60:],axis=0)))<.012
    print(f'{r.avance:.2f} m · {s.indice} contactos alternos · desviación de fase < 1 fotograma')
    print('Calle, galería, grada (directo, filtrado, aire)', niveles[[44,500,-1]].round(3).tolist())

    cuenta = s.indice
    for k in mov.LUGARES:
        assert r.saltar(k)
        s.actualizar(r, 2.32, .016)
        assert s.indice == cuenta and not s.apoyos
    assert r.saltar('FOUR')
    for _ in range(60):
        tick()
    r.evento('W')
    for _ in range(60):
        tick()
    assert s.indice == cuenta+2 and s.apoyos[-1].audio is s.banco['hierba1']
    con_butaca = hasattr(r, 'alternar_butaca')
    if con_butaca:
        assert r.saltar('TWO')
        tick()
        r.evento('E')
        assert r.sentado
        print('Butaca', r.pos, 'altura', round(r.altura_asiento,3))
        r.evento('W')
    else:
        r.sentado = True
    cuenta = s.indice
    for _ in range(60):
        tick()
    assert s.indice == cuenta and not s.apoyos
    if con_butaca:
        r.evento('E')
        assert not r.sentado
        tick()
        assert s.indice == cuenta and not s.apoyos
        assert r.saltar('FOUR')
        tick()
        r.evento('W')
    else:
        r.sentado = False
    s.pausar()
    assert s.pausado and np.max(abs(s.salida.leer())) == 0.
    for _ in range(60):
        tick()
    assert s.indice == cuenta
    s.pausar(False)
    assert not s.pausado and all(not v.pausada and v.volume==0. for v in s._ambientes)
    for _ in range(60):
        tick()
    assert s.indice > cuenta
    r.evento('W','RELEASE')
    # Probar el trote a 12 Hz con el límite del paseante.
    assert r.saltar('FOUR')
    tick()
    r.evento('W')
    r.evento('LEFT_SHIFT')
    cuenta = s.indice
    for _ in range(96):
        anterior = r.paso
        r.actualizar(1./12)
        s.actualizar(r, anterior, 1./12)
        assert s.activo and s.salida.bloqueo == 0
    assert s.indice-cuenta == round(r.avance/1.015) == 29
    print('Carrera a 12 Hz · 29 impactos en 29,2 m')
    salida = s.salida
    s.cerrar()
    s.cerrar()
    assert not s.activo and salida.bloqueo == 0 and all(p.fin for p in salida.voces)
    print(f'{len(mov.LUGARES)} saltos, césped, asiento, pausa, reanudación y doble cierre OK')
    s.alternar()
    assert s.activo and s.indice == 0
    s.alternar()
    assert not s.activo
    # Se escribe la muestra sin normalizar para medir el margen original.
    y = np.concatenate(bloques)
    y[-HZ//3:] *= np.linspace(1., 0., HZ//3)[:,None]
    pico = float(np.abs(y).max())
    assert .04 < pico < .5
    (ROOT/'.build').mkdir(exist_ok=True)
    with wave.open(str(ROOT/'.build/De-la-calle-a-la-grada.wav'),'wb') as f:
        f.setparams((2,2,HZ,0,'NONE','PCM'))
        f.writeframes(np.rint(y*32767).astype('<i2').tobytes())
    print(f'Demo estéreo {len(y)/HZ:.2f} s · pico {20*log10(pico):.1f} dBFS · sin salida física')
    print('ACÚSTICA OK')


# Comprobar los descriptores nativos antes de sustituir la salida física.
for k in ('play', 'lock', 'unlock'):
    assert callable(getattr(aud.Device, k)), k
for k in ('relative', 'location', 'volume', 'pitch', 'loop_count'):
    assert hasattr(getattr(aud.Handle, k), '__set__'), k
print('API aud nativa OK · lock, unlock, relative, location y controles')
grupo = None
terreno = None
try:
    assert bpy.data.filepath, 'Se necesita la escena de la visita'
    grupo = bpy.data.collections.new('Prueba de acústica')
    bpy.context.scene.collection.children.link(grupo)
    terreno = mov.Terreno(bpy.context, grupo)
    with patch.object(aud, 'Device', Memoria):
        prueba(terreno)
finally:
    if terreno:
        terreno.cerrar()
    if grupo:
        bpy.data.collections.remove(grupo)
