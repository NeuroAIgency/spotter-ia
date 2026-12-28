import importlib
import importlib.util
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import numpy as np

import idioma
import voces

REPO = "kyutai/pocket-tts"
WEB_PERMISO = "https://huggingface.co/kyutai/pocket-tts"
WEB_CLAVE = "https://huggingface.co/settings/tokens"
FRECUENCIA = 24000
TEXTO = ("Atención, piloto, aquí tu ingeniero. Salimos cuartos y tenemos a Müller pegado detrás, así que las dos "
         "primeras curvas, con cabeza. ¿Me recibes bien? Perfecto. La pista está a treinta y un grados y las gomas "
         "tardarán una vuelta en coger temperatura. ¡Venga, que hoy sí! Si ves bandera amarilla, levanta el pie y "
         "avísame. Quedan veinte vueltas, gasolina justa, y ni un solo error en la última chicane.")
PRUEBA = "Hola, así es como sueno con tu voz. ¿Salimos a pista?"
SIN_INTERNET = "No puedo conectar con Hugging Face. Revisa Internet y vuelve a intentarlo."
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def python():
    # pythonw.exe no tiene salida, y aquí hace falta leer lo que contesta.
    return sys.executable if sys.platform != "win32" else str(Path(sys.executable).with_name("python.exe"))


class Proceso:
    """Habla con clonador_proceso.py."""

    orden = [python(), "-W", "ignore", str(Path(__file__).with_name("clonador_proceso.py"))]

    def __init__(self):
        self.proceso = None
        self.registro = None
        self.respuestas = queue.Queue()
        self.turno = threading.Lock()

    def _arrancar(self):
        if self.proceso and self.proceso.poll() is None:
            return
        self.registro = Path(tempfile.gettempdir()) / "spotter_clonador.log"
        self.respuestas = cola = queue.Queue()
        with open(self.registro, "w", encoding="utf-8") as registro:
            self.proceso = subprocess.Popen(self.orden, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=registro,
                                            text=True, encoding="utf-8", creationflags=SIN_VENTANA)
        salida = self.proceso.stdout

        def leer():
            for linea in salida:
                cola.put(json.loads(linea))
            cola.put(None)

        threading.Thread(target=leer, daemon=True).start()

    def pedir(self, limite, **orden):
        with self.turno:
            self._arrancar()
            try:
                self.proceso.stdin.write(json.dumps(orden) + "\n")
                self.proceso.stdin.flush()
                r = self.respuestas.get(timeout=limite)
            except queue.Empty:
                self.cerrar()
                raise RuntimeError(f"El clonador lleva más de {limite // 60} minutos sin contestar. Vuelve a intentarlo.") from None
            except OSError:
                r = None
            if r is None:
                codigo = self.proceso.wait()
                raise RuntimeError(f"El clonador se ha cerrado solo (código {codigo}).\n{self.final_del_registro()}")
        if not r["ok"]:
            raise RuntimeError(explicar(r["tipo"], r["error"]))
        return r

    def final_del_registro(self):
        texto = self.registro.read_text(encoding="utf-8", errors="replace").strip() if self.registro else ""
        return texto[-500:]

    def cerrar(self):
        if self.proceso:
            self.proceso.kill()
            self.proceso.wait()


PROCESO = Proceso()


def explicar(tipo, error):
    if tipo in ("GatedRepoError", "RepositoryNotFoundError"):
        return "Hugging Face no deja descargar el modelo: falta aceptar las condiciones con la misma cuenta de la clave."
    if any(p in tipo for p in ("Connect", "Timeout", "LocalEntryNotFound", "Offline")):
        return "No se ha podido descargar el modelo. Revisa Internet y vuelve a intentarlo."
    if "No space" in error or "disk" in error.lower():
        return "No queda sitio en el disco. Hacen falta unos 2 GB libres."
    return f"El clonador ha fallado: {tipo}: {error[:300]}"


def instalado():
    return importlib.util.find_spec("pocket_tts") is not None


def instalar():
    if instalado():
        return
    r = subprocess.run([os.environ.get("UV", "uv"), "pip", "install", "-p", python(), "pocket-tts==4.0.1"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=SIN_VENTANA)
    if r.returncode != 0:
        raise RuntimeError("No se ha podido instalar el clonador. Revisa Internet y repite.\n" + r.stderr[-400:])
    importlib.invalidate_caches()


def comprobar_permiso(clave=None):
    """Devuelve el nombre de la cuenta si puede descargar el modelo; si no, dice qué falta."""
    from huggingface_hub import HfApi, get_token, login
    from huggingface_hub.errors import GatedRepoError, HfHubHTTPError

    clave = (clave or "").strip()
    if clave:
        if not re.fullmatch(r"hf_\w+", clave):
            raise RuntimeError('Eso no parece una clave. Empieza por "hf_" y no lleva espacios. Cópiala con su botón Copy.')
        try:
            login(token=clave, add_to_git_credential=False)
        except (HfHubHTTPError, ValueError):
            raise RuntimeError("Hugging Face dice que esa clave no vale. Crea otra y cópiala entera.") from None
        except Exception:
            raise RuntimeError(SIN_INTERNET) from None
    elif not get_token():
        raise PermissionError
    try:
        cuenta = HfApi().whoami()
        nombre = cuenta.get("name", "")
        tipo = ((cuenta.get("auth") or {}).get("accessToken") or {}).get("role", "")
        HfApi().auth_check(REPO)
        return nombre
    except GatedRepoError:
        if tipo == "fineGrained":
            raise RuntimeError(f"La clave de «{nombre}» es de tipo Fine-grained y no sirve. Crea una de tipo Read.") from None
        raise RuntimeError(f"La clave está bien, pero la cuenta «{nombre}» no ha aceptado las condiciones. Haz el paso 1 "
                           "con esa misma cuenta y pulsa Comprobar otra vez.") from None
    except HfHubHTTPError as e:
        if e.response is not None and e.response.status_code == 401:
            raise RuntimeError("La clave guardada ya no vale. Crea otra y pégala.") from None
        raise RuntimeError("Hugging Face no responde bien ahora mismo. Prueba en unos minutos.") from None
    except Exception:
        raise RuntimeError(SIN_INTERNET) from None


def cargar():
    PROCESO.pedir(1800, que="cargar", clonar=True, lengua=modelo())


def revisar(audio):
    """Devuelve la grabación lista para clonar, o lanza ValueError diciendo qué repetir."""
    nivel = np.abs(audio)
    if not len(audio) or nivel.max() < 0.02:
        raise ValueError("No se oye nada. Elige otro micrófono en Ingeniero, Sonido, y repite.")
    if (nivel > 0.99).mean() > 0.001:
        raise ValueError("Suena saturado. Aléjate del micrófono o baja su volumen y repite.")
    ventana = FRECUENCIA // 50
    energia = np.sqrt(np.convolve(audio ** 2, np.ones(ventana) / ventana, "same"))
    con_voz = np.flatnonzero(energia > energia.max() * 0.05)
    margen = FRECUENCIA // 5
    audio = audio[max(0, con_voz[0] - margen):con_voz[-1] + margen]
    if len(audio) < 8 * FRECUENCIA:
        raise ValueError(f"Es muy corto ({len(audio) / FRECUENCIA:.0f} segundos). Lee el texto entero, con calma.")
    return audio * (0.9 / np.abs(audio).max())


def nombre_valido(nombre):
    nombre = re.sub(r"[^\w \-]", "", nombre).strip()[:30]
    if not nombre:
        raise ValueError("Ponle un nombre a la voz.")
    if nombre in voces.VOCES:
        raise ValueError("Ese nombre ya lo usa otra voz.")
    return nombre


def modelo():
    return idioma.LENGUAS[idioma.codigo()][2]


def aprender(grabacion, destino):
    """La misma voz para el idioma que haya puesto ahora."""
    if not grabacion.exists():
        raise RuntimeError("no está la grabación")
    nueva = destino.with_name("nueva.tmp.safetensors")
    PROCESO.pedir(1800, que="aprender", wav=str(grabacion), destino=str(nueva), lengua=modelo())
    PROCESO.cerrar()
    nueva.replace(destino)


def crear(carpeta, nombre, audio):
    """Copia la voz y no la da por buena hasta que ha dicho una frase con ella."""
    destino = carpeta / voces.MIAS
    destino.mkdir(parents=True, exist_ok=True)
    grabacion, nueva = destino / f"{nombre}.wav", destino / "nueva.tmp.safetensors"
    voces.guardar(audio, FRECUENCIA, grabacion)
    PROCESO.pedir(900, que="aprender", wav=str(grabacion), destino=str(nueva), lengua=modelo())
    with tempfile.TemporaryDirectory() as temporal:
        prueba, _ = hablar(nueva, idioma.t(PRUEBA), Path(temporal) / "prueba.wav")
    if len(prueba) < FRECUENCIA or np.abs(prueba).max() < 0.02:
        nueva.unlink()
        grabacion.unlink()
        raise RuntimeError("La copia ha salido muda. Repite la grabación, más cerca del micrófono y sin ruido.")
    PROCESO.cerrar()
    nueva.replace(voces._archivo(destino, nombre))


def hablar(voz, texto, destino):
    import wave

    PROCESO.pedir(300, que="hablar", voz=str(voz), texto=texto, destino=str(destino), lengua=modelo())
    with wave.open(str(destino), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32768, w.getframerate()
