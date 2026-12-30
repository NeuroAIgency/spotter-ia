"""El grabador propio: tiene siempre el último minuto en memoria mientras corres y lo deja en un vídeo cuando se le pide."""
import json
import queue
import subprocess
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

from clonar import SIN_VENTANA, python

MENOS_PRISA = 0x4000 if SIN_VENTANA else 0   # por debajo del juego
DESPEDIDA = 90    # segundos sin correr antes de apagarlo: entre sesión y sesión no se pierde nada


class Grabadora:
    orden = [python(), "-W", "ignore", str(Path(__file__).with_name("grabadora_proceso.py"))]

    def __init__(self, videos):
        self._videos = videos
        self.proceso, self.turno, self.cerrojo = None, threading.Lock(), threading.Lock()
        self.registro = Path(tempfile.gettempdir()) / "spotter_grabadora.log"
        self._respuestas, self._corria, self._caidas, self._espera = queue.Queue(), -1e9, 0, 0.0
        self._olvidar()

    def _olvidar(self):
        self.lista, self.negro, self.error, self.desde = None, False, "", None

    @property
    def viva(self):
        return bool(self.proceso and self.proceso.poll() is None)

    def encender(self):
        with self.cerrojo:
            if self.viva:
                return
            self._olvidar()
            self._respuestas = cola = queue.Queue()
            with open(self.registro, "w", encoding="utf-8") as registro:
                self.proceso = p = subprocess.Popen(self.orden, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=registro, text=True, encoding="utf-8", creationflags=SIN_VENTANA | MENOS_PRISA)
        threading.Thread(target=self._leer, args=(p, cola), daemon=True).start()

    def _leer(self, p, cola):
        for linea in p.stdout:
            try:
                x = json.loads(linea)
            except ValueError:
                continue
            if x["que"] == "lista":
                self.lista, self.error, self._caidas = x, "", 0
                self.desde = time.monotonic()
                print(f"Grabador: en marcha ({x['como']}, {x['compresor']}, {x['ancho']}x{x['alto']}).")
            elif x["que"] == "negro":
                self.negro = x["si"]
            elif x["que"] == "fallo":
                self.error = x["texto"]
                print("Grabador:", x["texto"])
            else:
                cola.put(x)
        cola.put({"que": "sin_guardar", "texto": "el grabador se ha cerrado solo"})

    def apagar(self):
        with self.cerrojo:
            p, self.proceso = self.proceso, None
            self._olvidar()
        if p and p.poll() is None:
            p.kill()
            p.wait()

    def seguir(self, hace_falta, corriendo, ahora):
        """Encendido mientras se corre; si se cae, se levanta, cada vez con más calma."""
        if corriendo:
            self._corria = ahora
        if not hace_falta or ahora - self._corria > DESPEDIDA:
            if self.proceso:
                self.apagar()
            return
        if not self.viva and ahora >= self._espera:
            if self.proceso is not None:
                self._caidas += 1
                print("Grabador: se ha cerrado solo.", self.final_del_registro())
            self._espera = ahora + min(300, 5 * 2 ** self._caidas)
            self.encender()

    def final_del_registro(self):
        try:
            return self.registro.read_text(encoding="utf-8", errors="replace").strip()[-400:]
        except OSError:
            return ""

    def guardar(self, limite=40):
        """Deja el vídeo en su carpeta y devuelve (ruta, segundos, si se oye). RuntimeError si no ha podido."""
        with self.turno:
            if not self.viva:
                self._corria = time.monotonic()
                self.encender()
            fin = time.monotonic() + 12
            while self.lista is None or time.monotonic() - self.desde < 3:   # recién encendido: al menos unos segundos
                if time.monotonic() > fin or not self.viva:
                    raise RuntimeError(self.error or "No he podido empezar a grabar la pantalla.")
                time.sleep(0.1)
            while not self._respuestas.empty():
                self._respuestas.get_nowait()
            carpeta, nombre = self._videos() / "Spotter IA", f"{datetime.now():%Y-%m-%d %H.%M.%S}"
            ruta = next(r for r in (carpeta / f"{nombre}{n and f' ({n})' or ''}.mp4" for n in range(99)) if not r.exists())
            try:
                self.proceso.stdin.write(json.dumps({"que": "guardar", "ruta": str(ruta)}) + "\n")
                self.proceso.stdin.flush()
                r = self._respuestas.get(timeout=limite)
            except (OSError, AttributeError, queue.Empty):
                raise RuntimeError("El grabador no contesta.") from None
            if r["que"] != "guardado" or not ruta.is_file():
                raise RuntimeError(f"No he podido guardar el vídeo: {r.get('texto', 'no aparece el archivo')}.")
            return ruta, r["dura"], r["suena"]

    def estado(self):
        return {"graba": self.viva and self.lista is not None, "tiene": 0 if self.desde is None else min(60, int(time.monotonic() - self.desde)), "negro": self.negro, "error": self.error,
                "medida": f"{self.lista['ancho']} × {self.lista['alto']}" if self.lista else "", "grafica": bool(self.lista) and self.lista["compresor"] not in ("libx264", "h264_mf")}
