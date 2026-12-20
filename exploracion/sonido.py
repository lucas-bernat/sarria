"""Ambiente y pisadas de la visita. Solo se abre el dispositivo al pulsar B."""
from math import exp, pi
from pathlib import Path


class Sonido:
    def __init__(self):
        self.salida=None
        self.banco={}
        self.calle=self.grada=None
        self.indice=0
        self.apoyos=[]
        self.error=False

    @property
    def activo(self):
        return self.salida is not None

    def alternar(self):
        if self.activo:
            self.cerrar()
            return
        try:
            import aud
            ruta=Path(__file__).resolve().parent/'sonidos'
            nombres=['calle','grada']+[f'{s}{i}' for s in ('paso','eco','hierba') for i in range(4)]
            self.banco={n:aud.Sound.file(str(ruta/(n+'.wav'))).cache() for n in nombres}
            self.salida=aud.Device()
            self.calle=self.salida.play(self.banco['calle'])
            self.grada=self.salida.play(self.banco['grada'])
            for pista in (self.calle,self.grada):
                pista.volume=0.
                pista.loop_count=-1
            self.error=False
        except Exception as exc:
            self.error=True
            print('Audio de la visita no disponible',exc)
            self.cerrar()

    def actualizar(self,r,anterior,dt):
        if not self.activo:
            return
        try:
            x,y,z=r.pos
            pasillo=abs(x+30.4444)<1.35 and 46.7<y<59.1
            hierba=abs(x)<53.5 and abs(y)<35.6
            fuera=abs(y)>59.1 or abs(x)>78
            niveles=(.16,.045) if pasillo else ((.72,.18) if fuera else (.105,.61))
            for pista,nivel in zip((self.calle,self.grada),niveles):
                if abs(pista.volume-nivel)>.001:
                    pista.volume+=(nivel-pista.volume)*(1-exp(-3.8*min(.1,dt)))
            # El contacto se produce al final del avance de cada pie.
            fase=lambda a:int((a+pi*.5)//pi)%2
            if fase(anterior)==fase(r.paso):
                return
            grupo='eco' if pasillo else ('hierba' if hierba else 'paso')
            pista=self.salida.play(self.banco[grupo+str(self.indice%4)])
            pista.volume=min(.8,.45+.17*r.ritmo)
            pista.pitch=(.97,1.04,1.0,.95)[self.indice%4]+(.08 if r.ritmo>1.12 else 0.)
            self.apoyos=(self.apoyos+[pista])[-4:]
            self.indice+=1
        except Exception as exc:
            self.error=True
            print('Audio interrumpido',exc)
            self.cerrar()

    def cerrar(self):
        for pista in [self.calle,self.grada,*self.apoyos]:
            if pista is not None:
                try: pista.stop()
                except Exception: pass
        self.apoyos.clear()
        self.banco.clear()
        self.calle=self.grada=self.salida=None
