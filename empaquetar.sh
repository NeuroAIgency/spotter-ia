#!/bin/sh
# Uso: ./empaquetar.sh 11   (compila antes plugin/ y piezas/ en instalador/ si han cambiado)
set -e
cd "$(dirname "$0")"
grep -q "VERSION = \"$1\"" prueba/informe.py && grep -q "prueba $1" instalador/INSTALAR.bat && grep -q "PRUEBA $1" instalador/INSTRUCCIONES.txt || { echo "La versión no es $1 en todas partes"; exit 1; }
Z="$PWD/spotter-ia-prueba$1.zip"; D=$(mktemp -d); mkdir "$D/app" "$D/archivos"
cp prueba/*.py prueba/*.html prueba/*.js prueba/idiomas.json prueba/requisitos.txt "$D/app/"
cp instalador/instalar.ps1 instalador/SpotterIA.dll instalador/SpotterIA.Piezas.dll "$D/archivos/"
cp -R assettocorsa "$D/archivos/"
cp instalador/INSTALAR.bat instalador/SIN_PLUGIN.bat instalador/INSTRUCCIONES.txt "$D/"
rm -f "$Z"; (cd "$D" && zip -qr "$Z" .); rm -r "$D"; echo "$Z"
