#!/bin/zsh
set -eu
cd "${0:A:h}"
blender="/Applications/Blender.app/Contents/MacOS/Blender"
if [[ ! -x "$blender" ]]; then
    blender="$(command -v blender || true)"
fi
escena="$PWD/Sarria-1997.blend"
if [[ ! -x "$blender" || ! -s "$escena" || ! -f exploracion/explorar.py ]]; then
    print 'Se necesitan Blender, Sarria-1997.blend y la carpeta exploracion junto al lanzador.'
    exit 1
fi
print "Abriendo $escena"
args=()
if [[ "${1:-}" == "--gorra" ]]; then args=(-- --gorra); fi
exec "$blender" --disable-autoexec "$escena" --python "$PWD/exploracion/explorar.py" "${args[@]}"
