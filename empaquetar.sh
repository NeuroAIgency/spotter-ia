#!/bin/sh
# Uso: ./empaquetar.sh 11   (compila antes plugin/ y piezas/ en instalador/ si han cambiado)
set -e
cd "$(dirname "$0")"
NOMBRE=$(sed -n 's/^NOMBRE = "\([^"]*\)".*/\1/p' prueba/informe.py)
echo "$NOMBRE" | grep -Eq "^v[0-9]{8}\.$1(beta|final)$" && grep -q "VERSION = \"$1\"" prueba/informe.py && [ "$(grep -c "$NOMBRE" instalador/INSTALAR.bat)" = 2 ] && grep -q "$NOMBRE" instalador/INSTRUCCIONES.txt || { echo "La versión no es $1 en todas partes, o el nombre $NOMBRE no cuadra"; exit 1; }
Z="$PWD/spotter-ia-prueba$1.zip"; D=$(mktemp -d); mkdir "$D/app" "$D/archivos"
cp prueba/*.py prueba/*.html prueba/*.js prueba/idiomas.json prueba/requisitos.txt prueba/rally_limites* prueba/acc_limites.json prueba/lmu_piezas.json prueba/actores.json prueba/letra* "$D/app/"
cp instalador/instalar.ps1 instalador/SpotterIA.dll instalador/SpotterIA.Piezas.dll "$D/archivos/"
cp -R assettocorsa "$D/archivos/"
cp instalador/INSTALAR.bat instalador/SIN_PLUGIN.bat instalador/INSTRUCCIONES.txt "$D/"
rm -f "$Z"; (cd "$D" && zip -qr "$Z" .); rm -r "$D"; echo "$Z"
