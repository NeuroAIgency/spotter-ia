@echo off
rem Abre el spotter en su propia ventana, por si el plugin de SimHub diera problemas.
set "DEST=%LOCALAPPDATA%\SpotterIA"
set "SPOTTER_DATOS=%DEST%"
set "UV=%DEST%\uv\uv.exe"
set "UV_PYTHON_INSTALL_DIR=%DEST%\python"
set "HF_HUB_DISABLE_SYMLINKS_WARNING=1"
set "KMP_DUPLICATE_LIB_OK=TRUE"
set "PATH=%DEST%\codex;%SystemRoot%\System32;%PATH%"
if not exist "%DEST%\app\ventana.py" goto falta
cd /d "%DEST%\app"
start "" "%DEST%\entorno\Scripts\pythonw.exe" -W ignore arrancar.py
exit /b
:falta
echo Primero abre INSTALAR.bat
pause
