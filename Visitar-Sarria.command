#!/bin/zsh
# Abre una instancia de Blender con la visita, sin instalar complementos.
set -eu
cd "${0:A:h}"
blender="/Applications/Blender.app/Contents/MacOS/Blender"
if [[ ! -x "$blender" ]]; then
    blender="$(command -v blender || true)"
fi
if [[ -z "$blender" || ! -f Sarria-1997.blend || ! -f visita.py ]]; then
    print 'Se necesitan Blender 4.4, Sarria-1997.blend y visita.py junto a este lanzador.'
    exit 1
fi
exec "$blender" "$PWD/Sarria-1997.blend" --python "$PWD/visita.py"
