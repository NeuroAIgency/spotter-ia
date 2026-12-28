#!/bin/sh
# Publica una versión en GitHub. Quien tenga el programa la recibe solo.
# Uso: ./publicar.sh 21 "Qué cambia, en una o varias líneas"
set -e
cd "$(dirname "$0")"
N="$1"; NOTAS="$2"
[ -n "$N" ] && [ -n "$NOTAS" ] || { echo 'Uso: ./publicar.sh 21 "Qué cambia"'; exit 1; }
! gh release view "v$N" >/dev/null 2>&1 || { echo "La versión $N ya está publicada."; exit 1; }
# Un fallo de sintaxis aquí llegaría a todos los PC.
python3 - prueba/*.py <<'P'
import ast, sys
for f in sys.argv[1:]:
    ast.parse(open(f, encoding="utf-8").read(), f)
P
for f in prueba/*.js; do node --check "$f"; done
for par in "plugin instalador/SpotterIA.dll" "piezas instalador/SpotterIA.Piezas.dll"; do
  set -- $par
  [ -z "$(find "$1" -name '*.cs' -newer "$2")" ] || { echo "$1/ ha cambiado y $2 no está recompilado."; exit 1; }
done
./empaquetar.sh "$N"
Z=$(mktemp -d)/SpotterIA.zip; cp "spotter-ia-prueba$N.zip" "$Z"
git add -A
git diff --cached --quiet || git commit -q -m "Prueba $N

$NOTAS

Co-Authored-By: Claude Code <noreply@anthropic.com>"
git push -q origin main
gh release create "v$N" "$Z" --target main --title "Prueba $N" --notes "$NOTAS"
