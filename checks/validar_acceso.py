"""Prueba de geometría del itinerario de Preferencia.

    blender -b escena.blend --python-exit-code 1 -P checks/validar_acceso.py

Si se inicia con --factory-startup y sin archivo, genera solo ambas tribunas.
Los rayos muestrean el paso humano, no simulan un controlador de personaje.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import tribunas


def validate():
    if not bpy.data.filepath:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        tribunas.build()
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    route = [Vector(at) for at, _ in tribunas.route_points()]
    points = [a.lerp(b, j/7) for a, b in zip(route, route[1:]) for j in range(7)]
    points.append(route[-1])
    minimum = 4.
    tallest_step = 0.
    rays = 0

    def cast(origin, direction, distance):
        nonlocal rays
        rays += 1
        hit, p, _, _, ob, _ = scene.ray_cast(depsgraph, origin, direction, distance=distance)
        return (p, ob.name) if hit else (None, None)

    for shift in (-.32, 0., .32):
        previous = None
        for i, pos in enumerate(points):
            x, y, z = pos
            x += shift
            foot, name = cast((x, y, z-.55), (0, 0, -1), 2.55)
            assert foot is not None and 1.43 < z-foot.z < 1.83, (
                f'Sin apoyo a altura de paso en {tuple(pos)}, desplazamiento {shift}, {name}')
            if previous is not None:
                tallest_step = max(tallest_step, abs(foot.z-previous))
            previous = foot.z
            upper, name = cast((x, y, foot.z+.028), (0, 0, 1), 3.95)
            if upper is not None:
                minimum = min(minimum, upper.z-foot.z)
                assert upper.z-foot.z >= 2.0, f'Gálibo insuficiente en {name} a y={y:.3f}'
            if i+1 < len(points):
                delta = points[i+1]-pos
                for h in (.31, .93, 1.63, 1.8):
                    p, name = cast((x, y, foot.z+h), delta.normalized(), delta.length)
                    assert p is None, f'Obstáculo en {name} en {tuple(p)}'
    assert tallest_step < .215, f'Desnivel súbito de {tallest_step:.3f} m'
    print(f'Preferencia · {len(points)} estaciones × 3 trazas, {rays} rayos. '
          f'Gálibo mínimo {minimum:.3f} m. Salto máximo {tallest_step:.3f} m.')


if __name__ == '__main__':
    validate()
