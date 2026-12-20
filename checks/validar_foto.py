"""Comprueba el modo foto con la postura sentada en la escena de entrega."""
import bpy, importlib.util, json, sys
from pathlib import Path

base=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('paseo_prueba',base/'exploracion/explorar.py')
paseo=importlib.util.module_from_spec(spec)
spec.loader.exec_module(paseo)
foto=paseo.modulo('fotografia')
ctx=bpy.context
w=ctx.window_manager.windows[0]
area=max((a for a in w.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
region=next(r for r in area.regions if r.type=='WINDOW')
with ctx.temp_override(window=w,area=area,region=region):
    ui=paseo.Sesion(ctx)
    try:
        ui.p.evento('TWO')
        ui.p.evento('E')
        assert ui.p.sentado
        retrato='--retrato' in sys.argv
        if retrato:
            ui.p.evento('O')
            # Desde la fila contigua, de perfil mientras el aficionado mira al campo.
            ui.p.azimut = ui.p.cuerpo + 1.65
            ui.p.elevacion = -.045
            ui.p.distancia_foto = 1.34
        else:
            ui.p.giro=.79
            ui.p.zoom=2.19
            ui.p.inclinacion=.022
        ui.mostrar()
        enc=json.loads(json.dumps(foto.encuadre(ui,16/9)))
        assert len(enc['cuerpo'])==12
        assert ('--gorra' not in sys.argv)==enc['hincha']
        assert bool(enc['enfoque'])==retrato
        print('POSE',enc['ojo'],enc['rumbo'],len(enc['cuerpo']),flush=True)
    finally:
        ui.cerrar()
salida=base/'renders'/('Retrato.png' if retrato else 'Desde-la-butaca.png')
salida.parent.mkdir(exist_ok=True)
foto.revelar(salida,enc)
assert salida.is_file()
print('FOTO OK',salida)
