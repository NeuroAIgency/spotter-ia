"""Lo que hace falta para saber qué ha pasado: registro en disco, comprobaciones, un ZIP y el buzón para enviarlo."""
import base64
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

VERSION = "33"                 # el número con el que se comparan y se publican: los programas ya instalados solo entienden este
NOMBRE = "v29122026.33beta"    # lo que se enseña: fecha, número y si es beta o final
BUZON = "https://spotter-ia-buzon.ivanpn98.workers.dev/v1/aviso"
CABE = 1_250_000  # lo que admite el buzón por aviso
MAXIMO = 1_000_000
AJUSTES = ("idioma.txt", "modos.json", "voz.json", "audio.json", "avisos.json", "comentarios.txt", "volumen.txt", "botones.json", "reglaje.txt", "parada.txt", "simhub.txt", "assettocorsa.txt",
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
    resumen = [f"Spotter IA {NOMBRE}", time.strftime("%Y-%m-%d %H:%M:%S"), f"{platform.platform()}, {os.cpu_count()} núcleos, Python {platform.python_version()}", ""]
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


def enviar(tipo, texto, contacto, juego, hacer_informe=None):
    """Manda una sugerencia o un fallo a quien hace el programa. hacer_informe(carpeta) devuelve el ZIP, si el piloto quiere adjuntarlo."""
    texto = str(texto).strip()
    if len(texto) < 5:
        raise RuntimeError("Cuéntame un poco más.")
    datos = {"tipo": tipo, "texto": texto[:4000], "contacto": str(contacto).strip()[:120], "version": VERSION, "juego": juego or ""}
    aviso = ""
    if hacer_informe:
        with tempfile.TemporaryDirectory() as carpeta:
            crudo = Path(hacer_informe(carpeta)).read_bytes()
        if len(crudo) <= CABE:
            datos["informe"] = base64.b64encode(crudo).decode()
        else:
            aviso = " El informe pesa demasiado y no ha ido: guárdalo con el otro botón si te lo piden."
    pedido = urllib.request.Request(BUZON, data=json.dumps(datos).encode("utf-8"), headers={"Content-Type": "application/json", "User-Agent": "SpotterIA"})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as r:
            return f"Enviado, es el aviso {json.loads(r.read())['numero']}. ¡Gracias!{aviso}"
    except urllib.error.HTTPError as e:
        try:
            motivo = json.loads(e.read())["error"]
        except (ValueError, KeyError):
            motivo = "El buzón no contesta bien. Prueba más tarde."
        raise RuntimeError(motivo) from None
    except (OSError, ValueError, KeyError):
        raise RuntimeError("No he podido enviarlo. Mira si tienes Internet y vuelve a darle: no se ha borrado lo que has escrito.") from None
