"""Actualizaciones desde GitHub: buscar, bajar, comprobar, poner y, si la nueva no arranca, volver a la anterior.

Solo usa la biblioteca de Python: tiene que funcionar aunque lo demás esté roto."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

REPO = "NeuroAIgency/spotter-ia"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
DESCARGAS = f"https://github.com/{REPO}/releases/download/"
ARCHIVO = "SpotterIA.zip"
MAXIMO = 60_000_000
DLLS = ("SpotterIA.dll", "SpotterIA.Piezas.dll")
CADA = 6 * 3600
INTENTOS = 2  # arranques fallidos de una versión nueva antes de volver a la anterior


def _leer(archivo, defecto):
    try:
        valor = json.loads(Path(archivo).read_text(encoding="utf-8"))
        return valor if isinstance(valor, type(defecto)) else defecto
    except (OSError, ValueError):
        return defecto


def _guardar(archivo, valor):
    temporal = Path(str(archivo) + ".tmp")
    temporal.write_text(json.dumps(valor, ensure_ascii=False), encoding="utf-8")
    os.replace(temporal, archivo)


def _huella(archivo):
    h = hashlib.sha256()
    with open(archivo, "rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def nombre_de(carpeta, version):
    """Cómo se enseña esa versión: v28122026.25beta. Las antiguas no lo traían."""
    try:
        m = re.search(r'^NOMBRE = "([\w.]+)"', (Path(carpeta) / "informe.py").read_text(encoding="utf-8"), re.M)
    except OSError:
        m = None
    return m.group(1) if m else f"prueba {version}"


def version_de(carpeta):
    try:
        m = re.search(r'^VERSION = "(\d+)"', (Path(carpeta) / "informe.py").read_text(encoding="utf-8"), re.M)
        return int(m.group(1)) if m else 0
    except OSError:
        return 0


class Actualizador:
    def __init__(self, datos, app):
        self.datos, self.app = Path(datos), Path(app)
        self.carpeta = self.datos / "actualizacion"
        self.pendiente, self.a_prueba = self.carpeta / "pendiente.json", self.carpeta / "a_prueba.json"
        self.descartadas, self.novedades = self.carpeta / "descartadas.json", self.carpeta / "novedades.json"
        self.anterior = self.datos / "app_anterior"
        self.interruptor = self.datos / "actualizar.txt"
        self.version, self._nombre = version_de(app), (None, "")
        self.cerrojo = threading.Lock()
        self.estado = {"estado": "sin_mirar", "version": None, "notas": "", "detalle": ""}

    # --- ajustes ------------------------------------------------------------------
    @property
    def sola(self):
        try:
            return self.interruptor.read_text(encoding="utf-8").strip() != "no"
        except OSError:
            return True

    def poner_sola(self, si):
        self.interruptor.write_text("si" if si else "no", encoding="utf-8")

    def _anotar(self, estado, detalle="", version=None, notas="", nombre=""):
        self.estado = {"estado": estado, "version": version, "nombre": nombre, "notas": notas, "detalle": detalle}

    # --- buscar y bajar -------------------------------------------------------------
    @staticmethod
    def _abrir(url, espera=15):
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "SpotterIA", "Accept": "application/vnd.github+json"
                                                                           if url == API else "application/octet-stream"}), timeout=espera)

    def buscar(self):
        """Mira si hay versión nueva y la deja bajada y comprobada, lista para la próxima vez que se abra."""
        if not self.cerrojo.acquire(blocking=False):
            return
        try:
            self._buscar()
        except urllib.error.HTTPError as e:
            self._anotar("error", "Todavía no hay ninguna versión publicada." if e.code == 404 else f"GitHub ha contestado {e.code}. Lo intento más tarde.")
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
            self._anotar("error", f"No he podido actualizar: {e}")
            print("Actualización:", repr(e))
        finally:
            self.cerrojo.release()

    def _buscar(self):
        self._anotar("buscando", "Buscando versión nueva...")
        with self._abrir(API) as r:
            publicada = json.loads(r.read(2_000_000))
        m = re.fullmatch(r"v(\d+)", str(publicada["tag_name"]))
        version = int(m.group(1)) if m else 0
        nombre = str(publicada.get("name") or "")
        nombre = nombre if re.fullmatch(r"v\d{8}\.\d+(beta|final)", nombre) else f"prueba {version}"
        notas = str(publicada.get("body") or "").strip()[:3000]
        if version <= self.version:
            return self._anotar("al_dia", "Tienes la última versión.")
        if version in _leer(self.descartadas, []):
            return self._anotar("al_dia", f"La versión {nombre} no arrancó en este PC y la he descartado. Espero a la siguiente.")
        if _leer(self.pendiente, {}).get("version") == version and version_de(self.carpeta / str(version) / "app") == version:
            return self._anotar("lista", "Se instalará la próxima vez que abras SimHub.", version, notas, nombre)
        ficha = next(a for a in publicada["assets"] if a["name"] == ARCHIVO)
        url, digest = ficha["browser_download_url"], str(ficha.get("digest") or "")
        if not url.startswith(DESCARGAS) or not digest.startswith("sha256:"):
            raise ValueError("la descarga no viene de donde debe")
        self._anotar("bajando", f"Bajando la versión {nombre}...", version, notas, nombre)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        bajado, destino = self.carpeta / "descarga.zip", self.carpeta / str(version)
        with self._abrir(url, 60) as r, open(bajado, "wb") as f:
            total = 0
            while trozo := r.read(1 << 16):
                total += len(trozo)
                if total > MAXIMO:
                    raise ValueError("el archivo es demasiado grande")
                f.write(trozo)
        if _huella(bajado) != digest.removeprefix("sha256:").lower():
            raise ValueError("el archivo ha llegado dañado")
        shutil.rmtree(destino, ignore_errors=True)
        with zipfile.ZipFile(bajado) as z:
            for n in z.namelist():
                if n.startswith(("/", "\\")) or ".." in Path(n).parts or ":" in n:
                    raise ValueError("el archivo trae rutas raras")
            z.extractall(destino)
        bajado.unlink()
        if version_de(destino / "app") != version or not all((destino / p).is_file() for p in ("app/arrancar.py", "app/actualizar.py", "app/ventana.py", "app/requisitos.txt")):
            raise ValueError("la versión publicada está incompleta")
        _guardar(self.pendiente, {"version": version, "notas": notas})
        self._anotar("lista", "Se instalará la próxima vez que abras SimHub.", version, notas, nombre)
        print(f"Actualización: la versión {nombre} está bajada.")

    def vigilar(self, ocupado):
        """En segundo plano. Nunca baja nada mientras se corre."""
        time.sleep(20)
        self.confirmar()
        while True:
            while ocupado():
                time.sleep(30)
            if self.sola:
                self.buscar()
            time.sleep(CADA if self.estado["estado"] != "error" else 1800)

    # --- poner ------------------------------------------------------------------------
    def _instalar_requisitos(self, carpeta, avisar):
        nuevos, viejos = Path(carpeta) / "requisitos.txt", self.app / "requisitos.txt"
        if viejos.exists() and nuevos.read_bytes() == viejos.read_bytes():
            return
        avisar("Actualizando componentes. Puede tardar unos minutos.")
        r = subprocess.run([os.environ.get("UV", "uv"), "pip", "install", "-p", sys.executable, "--only-binary", ":all:", "-r", str(nuevos)],
                           capture_output=True, text=True, errors="replace", timeout=1200, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode:
            raise OSError("no he podido instalar los componentes: " + r.stderr[-300:])

    @staticmethod
    def _copiar(de, a):
        """Archivo a archivo y de golpe cada uno. Si se corta a medias, al volver a abrir se repite entero."""
        a.mkdir(parents=True, exist_ok=True)
        nuevos = {f.name for f in de.iterdir() if f.is_file()}
        for nombre in nuevos:
            temporal = a / (nombre + ".nuevo")
            shutil.copyfile(de / nombre, temporal)
            os.replace(temporal, a / nombre)
        for viejo in a.iterdir():
            if viejo.is_file() and viejo.name not in nuevos and viejo.suffix in (".py", ".js", ".html", ".txt", ".nuevo"):
                viejo.unlink()

    def aplicar(self, avisar=lambda _: None):
        """Pone la versión que esté bajada. Se llama al abrir, antes de cargar nada."""
        p = _leer(self.pendiente, {})
        version = p.get("version")
        nueva = self.carpeta / str(version)
        if not version or version <= version_de(self.app) and not p.get("a_medias") or version_de(nueva / "app") != version:
            self.pendiente.unlink(missing_ok=True)
            return False
        avisar(f"Instalando la versión {nombre_de(nueva / 'app', version)}...")
        self._instalar_requisitos(nueva / "app", avisar)
        if not p.get("a_medias"):
            self._copiar(self.app, self.anterior)
            _guardar(self.pendiente, {**p, "a_medias": True})
        self._copiar(nueva / "app", self.app)
        archivos = nueva / "archivos"
        for nombre in (*DLLS, "instalar.ps1"):
            if (archivos / nombre).is_file():
                shutil.copyfile(archivos / nombre, self.datos / nombre)
        try:
            juego = Path((self.datos / "assettocorsa.txt").read_text(encoding="utf-8-sig").strip())
            if juego.is_dir():
                self._copiar(archivos / "assettocorsa" / "SpotterIA", juego)
        except OSError as e:
            print("Actualización: la app de Assetto Corsa se queda como estaba.", e)
        _guardar(self.a_prueba, {"version": version, "intentos": 0})
        _guardar(self.novedades, {"version": version, "notas": p.get("notas", "")})
        self.pendiente.unlink()
        shutil.rmtree(nueva, ignore_errors=True)
        self.version = version
        return True

    # --- volver atrás --------------------------------------------------------------------
    def al_abrir(self, avisar=lambda _: None):
        """Cuenta los arranques de una versión recién puesta y la quita si no llega a funcionar."""
        prueba = _leer(self.a_prueba, {})
        if not prueba:
            return False
        prueba["intentos"] = prueba.get("intentos", 0) + 1
        if prueba["intentos"] <= INTENTOS or version_de(self.anterior) == 0:
            _guardar(self.a_prueba, prueba)
            return False
        avisar("La versión nueva no arranca. Vuelvo a la anterior.")
        _guardar(self.descartadas, sorted({*_leer(self.descartadas, []), prueba.get("version", 0)}))
        try:
            self._instalar_requisitos(self.anterior, avisar)
        except (OSError, subprocess.SubprocessError) as e:
            print("Actualización:", e)
        self._copiar(self.anterior, self.app)
        self.a_prueba.unlink()
        self.novedades.unlink(missing_ok=True)
        self.version = version_de(self.app)
        return True

    def confirmar(self):
        self.a_prueba.unlink(missing_ok=True)

    # --- el plugin -------------------------------------------------------------------------
    def plugin_viejo(self):
        """El plugin está en la carpeta de SimHub y no se puede cambiar con SimHub abierto."""
        try:
            simhub = Path((self.datos / "simhub.txt").read_text(encoding="utf-8-sig").strip())
            return any((self.datos / d).is_file() and (not (simhub / d).is_file() or _huella(self.datos / d) != _huella(simhub / d)) for d in DLLS) if simhub.is_dir() else False
        except OSError:
            return False

    def cambiar_plugin(self):
        """Cierra SimHub, copia el plugin y lo vuelve a abrir. Sigue solo aunque este programa se cierre con SimHub."""
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(self.datos / "instalar.ps1"),
                          "-Paso", "actualizar", "-Destino", str(self.datos)], cwd=str(self.datos), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))

    @property
    def nombre(self):
        if self._nombre[0] != self.version:
            self._nombre = (self.version, nombre_de(self.app, self.version))
        return self._nombre[1]

    def resumen(self):
        return {**self.estado, "actual": self.version, "actual_nombre": self.nombre, "sola": self.sola, "novedades": _leer(self.novedades, {})}
