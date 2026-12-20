#!/bin/zsh
# Prefiere la última escena probada si la maqueta de entrega aún es anterior.
set -eu
cd "${0:A:h}"
blender="/Applications/Blender.app/Contents/MacOS/Blender"
if [[ ! -x "$blender" ]]; then
    blender="$(command -v blender || true)"
fi
escena="$PWD/Sarria-1997.blend"
prueba="$PWD/work/visita/Sarria-1997.blend"
if [[ -s "$prueba" && ( ! -s "$escena" || "$prueba" -nt "$escena" ) ]]; then
    escena="$prueba"
fi
if [[ ! -x "$blender" || ! -s "$escena" || ! -f exploracion/explorar.py ]]; then
    print 'Se necesitan Blender, Sarria-1997.blend y la carpeta exploracion junto al lanzador.'
    exit 1
fi
print "Abriendo $escena"
exec "$blender" "$escena" --python "$PWD/exploracion/explorar.py"
