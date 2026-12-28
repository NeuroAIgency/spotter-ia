"""Lo que hace falta para saber qué ha pasado: registro en disco, comprobaciones y un ZIP para enviar."""
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

VERSION = "22"
MAXIMO = 1_000_000
AJUSTES = ("modos.json", "voz.json", "audio.json", "avisos.json", "comentarios.txt", "volumen.txt", "botones.json", "reglaje.txt", "parada.txt", "simhub.txt", "assettocorsa.txt",
           "motor_error.txt", "fallo_grave.txt")


class Diario:
    """El registro que se ve en la pantalla, también en un archivo, para poder mirarlo cuando ya se ha cerrado todo."""

    def __init__(self, carpeta):
        self.archivo, self.viejo = Path(carpeta) / "registro.txt", Path(carpeta) / "registro_anterior.txt"
        self.cerrojo = threading.Lock()

    def anotar(self, lineas):
        with self.cerrojo:
            try:
                if self.archivo.exists() and self.archivo.stat().st_size > MAXIMO:
                    os.replace(self.archivo, self.viejo)
                with open(self.archivo, "a", encoding="utf-8") as f:
                    f.writelines(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {l}\n" for l in lineas)
            except OSError:
                pass  # sin disco se sigue corriendo igual


def limpiar(texto, secretos=()):
    """Fuera claves, correos y el nombre de usuario de Windows."""
    for s in secretos:
        if s:
            texto = texto.replace(s, "[clave]")
    texto = re.sub(r"\bhf_\w+|\bsk-[\w-]+|\beyJ[\w.-]{20,}", "[clave]", texto)
    texto = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[correo]", texto)
    return re.sub(r"(?i)(\\{1,2}|/)(users)(\\{1,2}|/)[^\\/\"'\r\n]+", r"\1\2\3usuario", texto)


def escritorio():
    if sys.platform == "win32":
        import winreg

        try:
            # Con OneDrive el escritorio no está en la carpeta del usuario.
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as clave:
                ruta = Path(os.path.expandvars(winreg.QueryValueEx(clave, "Desktop")[0]))
                if ruta.is_dir():
                    return ruta
        except OSError:
            pass
    ruta = Path.home() / "Desktop"
    return ruta if ruta.is_dir() else Path.home()


def ensenar(archivo):
    if sys.platform == "win32":
        subprocess.Popen(f'explorer /select,"{archivo}"')


def guardar(carpeta, revision, extra, secretos=(), destino=None):
    """Crea el ZIP. No lleva claves, voces, grabaciones ni el historial del piloto."""
    carpeta = Path(carpeta)
    archivo = Path(destino or escritorio()) / f"Informe Spotter IA {time.strftime('%Y-%m-%d %H.%M.%S')}.zip"
    resumen = [f"Spotter IA, prueba {VERSION}", time.strftime("%Y-%m-%d %H:%M:%S"), f"{platform.platform()}, {os.cpu_count()} núcleos, Python {platform.python_version()}", ""]
    resumen += [f"[{r['estado'].upper()}] {r['nombre']}: {r['detalle']}" for r in revision]
    with zipfile.ZipFile(archivo, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("resumen.txt", limpiar("\n".join(resumen), secretos))
        for nombre in ("registro.txt", "registro_anterior.txt", *AJUSTES):
            if (carpeta / nombre).exists():
                z.writestr(nombre, limpiar((carpeta / nombre).read_text(encoding="utf-8", errors="replace"), secretos))
        for nombre, datos in extra.items():
            if datos:
                z.writestr(nombre + ".json", limpiar(json.dumps(datos, ensure_ascii=False, indent=1, default=str), secretos))
    return archivo
