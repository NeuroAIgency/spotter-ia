"""Hablar con ChatGPT a través de Codex: pedir, cancelar y explicar en cristiano por qué falla."""
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

# (qué aparece en el error, clave, lo que se dice por radio, lo que se enseña en la pantalla)
MOTIVOS = (
    (r"not logged in|log ?in again|sign in again|refresh token|unauthorized|\b401\b|token.{0,20}(expired|revoked)", "sesion",
     "Se ha cerrado tu sesión de ChatGPT.", "Se ha cerrado tu sesión de ChatGPT. Pulsa «Entrar en ChatGPT»."),
    (r"usage limit|rate limit|quota|\b429\b|too many requests", "limite",
     "Has llegado al límite de uso de ChatGPT.", "Has llegado al límite de uso de tu plan de ChatGPT. Se renueva solo; mientras, lo demás sigue funcionando."),
    (r"error sending request|stream disconnected|dns|could not connect|connection (refused|reset|closed)|network|offline|timed? ?out|\b50[234]\b", "conexion",
     "No llego a ChatGPT.", "No hay conexión con ChatGPT. Puede ser tu Internet o que ellos tengan un problema."),
    (r"unexpected argument|unrecognized|requires a newer version|please (update|upgrade)", "version",
     "Codex necesita actualizarse.", "Codex se ha quedado antiguo. Abre INSTALAR.bat: lo actualiza."),
)
PAUSA = 600  # tras un fallo que no se arregla solo, no se insiste por cuenta propia


class Fallo(RuntimeError):
    def __init__(self, clave, dicho, detalle):
        super().__init__(detalle)
        self.clave, self.dicho, self.detalle = clave, dicho, detalle


class Cancelado(Exception):
    pass


def explicar(texto):
    for patron, clave, dicho, detalle in MOTIVOS:
        if re.search(patron, texto, re.I):
            return Fallo(clave, dicho, detalle)
    return Fallo("otro", "La inteligencia artificial ha fallado.", "Codex ha fallado: " + (texto.strip()[-300:] or "sin explicación"))


class Nube:
    def __init__(self):
        self.estado = {"estado": "comprobando", "detalle": "Comprobando tu sesión de ChatGPT...", "segundos": None}
        self.desde_fallo = -1e9
        self.entrando = None

    @staticmethod
    def _oculto():
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}

    def _anotar(self, estado, detalle, segundos=None):
        self.estado = {"estado": estado, "detalle": detalle, "segundos": segundos}

    def _fallar(self, fallo):
        self.desde_fallo = time.monotonic()
        self._anotar(fallo.clave, fallo.detalle)
        return fallo

    def en_pausa(self):
        """Para lo que hace por su cuenta: si acaba de fallar, no vale la pena insistir en mitad de la carrera."""
        return self.estado["estado"] in ("sesion", "limite", "conexion", "version", "falta") and time.monotonic() - self.desde_fallo < PAUSA

    def pedir(self, pedido, esfuerzo="low", limite=None, vigente=lambda: True):
        codex = shutil.which("codex")
        if not codex:
            raise self._fallar(Fallo("falta", "Me falta Codex.", "No encuentro Codex. Puede que tu antivirus lo haya borrado: abre INSTALAR.bat y se repone."))
        limite = limite or {"low": 45, "medium": 100}.get(esfuerzo, 120)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as carpeta:
            salida, inicio = Path(carpeta) / "respuesta.txt", time.monotonic()
            orden = [codex, "exec", "--ephemeral", "--skip-git-repo-check", "--ignore-user-config",
                     "--sandbox", "read-only", "--effort", esfuerzo, "-C", carpeta, "-o", str(salida), "-"]
            # Con archivos y no con tuberías: si Codex deja un proceso hijo abierto, cancelar no se queda esperándolo.
            entrada, registro = Path(carpeta) / "pedido.txt", Path(carpeta) / "registro.txt"
            entrada.write_text(pedido, encoding="utf-8")
            with open(entrada, "rb") as de, open(registro, "wb") as a:
                proceso = subprocess.Popen(orden, stdin=de, stdout=a, stderr=subprocess.STDOUT, **self._oculto())
            while proceso.poll() is None:
                if not vigente():
                    self._matar(proceso)
                    raise Cancelado()
                if time.monotonic() - inicio > limite:
                    self._matar(proceso)
                    raise self._fallar(Fallo("conexion", "ChatGPT tarda demasiado.", f"ChatGPT no ha contestado en {limite} segundos."))
                time.sleep(0.05)
            if proceso.returncode != 0 or not salida.exists():
                raise self._fallar(explicar(registro.read_text(encoding="utf-8", errors="replace")[-4000:]))
            self._anotar("bien", "Conectado con ChatGPT.", round(time.monotonic() - inicio, 1))
            return salida.read_text(encoding="utf-8").strip()

    def _matar(self, proceso):
        if sys.platform == "win32":
            # También lo que haya abierto él.
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proceso.pid)], capture_output=True, **self._oculto())
        proceso.kill()

    def comprobar(self):
        """Mira si hay sesión, sin gastar una consulta."""
        codex = shutil.which("codex")
        if not codex:
            self._fallar(Fallo("falta", "", "No encuentro Codex. Puede que tu antivirus lo haya borrado: abre INSTALAR.bat y se repone."))
            return
        try:
            r = subprocess.run([codex, "login", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, **self._oculto())
        except (OSError, subprocess.TimeoutExpired) as e:
            self._fallar(Fallo("otro", "", f"No puedo abrir Codex: {e}"))
            return
        if r.returncode != 0:
            self._fallar(explicar("not logged in"))
        elif self.estado["estado"] in ("comprobando", "sesion", "falta", "otro"):
            self._anotar("bien", "Sesión de ChatGPT iniciada.")

    def entrar(self):
        """Abre el navegador para iniciar sesión y espera a que termine."""
        codex = shutil.which("codex")
        if not codex or self.entrando and self.entrando.poll() is None:
            return
        self._anotar("entrando", "Termina de entrar en la página de ChatGPT que se ha abierto en el navegador.")
        self.entrando = subprocess.Popen([codex, "login"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **self._oculto())

        def esperar():
            try:
                self.entrando.wait(300)
            except subprocess.TimeoutExpired:
                self.entrando.kill()
            self.estado["estado"] = "comprobando"
            self.comprobar()

        threading.Thread(target=esperar, daemon=True).start()
