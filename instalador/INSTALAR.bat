@echo off
if defined SPOTTER_VENTANA goto inicio
set SPOTTER_VENTANA=1
cmd /k ""%~f0""
exit /b

:inicio
title Spotter con IA - prueba 24
cd /d "%~dp0"
set "DEST=%LOCALAPPDATA%\SpotterIA"
set "SPOTTER_DATOS=%DEST%"
set "PY=%DEST%\entorno\Scripts\python.exe"
set "UV=%DEST%\uv\uv.exe"
set "UV_PYTHON_INSTALL_DIR=%DEST%\python"
set "HF_HUB_DISABLE_SYMLINKS_WARNING=1"
rem El clonador y el reconocimiento traen cada uno su copia de OpenMP.
set "KMP_DUPLICATE_LIB_OK=TRUE"
set "PATH=%DEST%\codex;%SystemRoot%\System32;%PATH%"

echo SPOTTER CON IA - PRUEBA 24
echo.
if not exist app\ventana.py goto sin_descomprimir
if not exist app\clonador_proceso.py goto sin_descomprimir
if not exist app\piloto.js goto sin_descomprimir
if not exist app\arrancar.py goto sin_descomprimir
if not exist app\nube.py goto sin_descomprimir
if not exist app\bola.js goto sin_descomprimir
if not exist app\panel.html goto sin_descomprimir
if not exist app\requisitos.txt goto sin_descomprimir
if not exist archivos\instalar.ps1 goto sin_descomprimir
if not exist archivos\assettocorsa\SpotterIA\SpotterIA.lua goto sin_descomprimir
if not exist archivos\SpotterIA.dll goto sin_descomprimir
if not exist archivos\SpotterIA.Piezas.dll goto sin_descomprimir
if not exist "%DEST%" mkdir "%DEST%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0archivos\instalar.ps1" -Paso cerrar -Destino "%DEST%"
rem Cierra versiones anteriores del spotter que sigan abiertas.
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -like '*\SpotterIA\*' -and $_.CommandLine -match 'spotter\.py|ventana\.py|arrancar\.py|clonador_proceso\.py' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

set "PASO=copiar el programa"
xcopy /y /q /i app "%DEST%\app" >nul
if errorlevel 1 goto error
rem Archivos de la pestana Paneles, que ya no existe.
if exist "%DEST%\actualizacion" rmdir /s /q "%DEST%\actualizacion"
for %%f in (widgets.js editor.js panel_ver.html paneles.py) do if exist "%DEST%\app\%%f" del /q "%DEST%\app\%%f"
cd /d "%DEST%\app"

set "PASO=1 de 6: Python"
echo Paso %PASO%
if exist "%UV%" goto uv_listo
if not exist "%DEST%\uv" mkdir "%DEST%\uv"
curl.exe -fL -# -o "%DEST%\uv.zip" https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip
if errorlevel 1 goto error
tar.exe -xf "%DEST%\uv.zip" -C "%DEST%\uv"
if errorlevel 1 goto error
del "%DEST%\uv.zip"
:uv_listo
if exist "%PY%" goto python_listo
"%UV%" venv --python 3.12 --python-preference only-managed "%DEST%\entorno"
if errorlevel 1 goto error
:python_listo

set "PASO=2 de 6: componentes de voz"
echo Paso %PASO%
"%UV%" pip install -p "%PY%" --only-binary :all: -r requisitos.txt
if errorlevel 1 goto error
if exist "%SystemRoot%\System32\msvcp140_1.dll" goto vc_listo
echo Windows te pedira permiso para instalar un componente de Microsoft. Acepta.
curl.exe -fL -# -o "%DEST%\vc_redist.x64.exe" https://aka.ms/vs/17/release/vc_redist.x64.exe
if errorlevel 1 goto error
start /wait "" "%DEST%\vc_redist.x64.exe" /install /passive /norestart
:vc_listo

set "PASO=3 de 6: voces en espanol (unos 400 MB)"
echo Paso %PASO%
if exist "%DEST%\voces\voz_lista2.txt" goto voz_lista
"%PY%" -W ignore -c "import spotter, voces; voces.preparar(spotter.CARPETA_VOCES)"
if errorlevel 1 goto error
echo ok> "%DEST%\voces\voz_lista2.txt"
:voz_lista

set "PASO=4 de 6: Codex de OpenAI (descarga grande, paciencia)"
echo Paso %PASO%
if not exist "%DEST%\codex\codex.exe" goto codex_bajar
rem Con mas de 45 dias se cambia por la version nueva. Si no se puede, vale la que hay.
forfiles /p "%DEST%\codex" /m codex.exe /d -45 >nul 2>nul
if errorlevel 1 goto codex_listo
echo Actualizando Codex...
curl.exe -fL -# -o "%DEST%\codex.zip" https://github.com/openai/codex/releases/latest/download/codex-x86_64-pc-windows-msvc.exe.zip
if errorlevel 1 goto codex_listo
tar.exe -xf "%DEST%\codex.zip" -C "%DEST%\codex"
if errorlevel 1 goto codex_listo
move /y "%DEST%\codex\codex-x86_64-pc-windows-msvc.exe" "%DEST%\codex\codex.exe" >nul
del "%DEST%\codex.zip"
goto codex_listo
:codex_bajar
if not exist "%DEST%\codex" mkdir "%DEST%\codex"
curl.exe -fL -# -o "%DEST%\codex.zip" https://github.com/openai/codex/releases/latest/download/codex-x86_64-pc-windows-msvc.exe.zip
if errorlevel 1 goto error
tar.exe -xf "%DEST%\codex.zip" -C "%DEST%\codex"
if errorlevel 1 goto error
ren "%DEST%\codex\codex-x86_64-pc-windows-msvc.exe" codex.exe
if errorlevel 1 goto error
del "%DEST%\codex.zip"
:codex_listo

set "PASO=5 de 6: tu cuenta de ChatGPT"
echo Paso %PASO%
"%DEST%\codex\codex.exe" login status
if not errorlevel 1 goto sesion_lista
echo.
echo Se abrira el navegador para entrar en ChatGPT.
echo Si no se abre, copia en el navegador la direccion que sale aqui debajo.
echo.
"%DEST%\codex\codex.exe" login
if errorlevel 1 goto error
:sesion_lista

set "PASO=6 de 6: plugin de SimHub"
echo Paso %PASO%
"%PY%" -W ignore -c "import ventana"
if errorlevel 1 goto error
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0archivos\instalar.ps1" -Paso assetto -Destino "%DEST%"
if errorlevel 1 echo No se ha podido preparar Assetto Corsa. Lo demas sigue adelante.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0archivos\instalar.ps1" -Paso plugin -Destino "%DEST%"
if errorlevel 1 goto error
echo.
echo ==============================================
echo INSTALADO. Ya puedes cerrar esta ventana.
echo Como se usa todo: INSTRUCCIONES.txt
echo En SimHub: activa "Spotter IA" si te pregunta por el plugin nuevo
echo y marca que salga en el menu de la izquierda.
echo ==============================================
exit /b

:sin_descomprimir
echo Faltan archivos. Descomprime primero el ZIP:
echo boton derecho en el ZIP, "Extraer todo", y abre INSTALAR.bat desde la carpeta nueva.
exit /b

:error
echo.
echo ==============================================
echo HA FALLADO EL PASO: %PASO%
echo Haz una captura de TODA esta ventana y enviala.
echo ==============================================
exit /b
