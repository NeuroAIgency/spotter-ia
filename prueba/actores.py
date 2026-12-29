"""Las voces con actores: mucho más naturales, y de verdad se alteran o se ríen. Es una descarga aparte y necesita tarjeta gráfica.

Las pone Qwen3-TTS (de Alibaba, licencia Apache 2.0) con el motor qwentts.cpp (licencia MIT), en un programa aparte que solo escucha en este PC.
Los actores no existen: sus tomas de muestra las generó el mismo modelo a partir de una descripción. De cada uno se usa siempre la misma identidad y, según lo que diga, la toma tranquila, la urgente o la de fiesta."""
import hashlib
import io
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import wave
import zipfile
from pathlib import Path

import numpy as np

import idioma
import numeros

MODELOS = "https://huggingface.co/Serveurperso/Qwen3-TTS-GGUF/resolve/b7ee2e8c7459c3bea99da23e3d178125a7d1713c/"
MOTOR = {"nombre": "motor-voz-1.zip", "url": "https://github.com/NeuroAIgency/spotter-ia/releases/download/motor-voz-1/motor-voz-1.zip", "pesa": 18058428, "sha": "8573de5f1c39660372275ca2aa9b0580d6377cf1a2fb6502e5ca432c806f5f9a"}
VOZ = {"nombre": "qwen-talker-0.6b-base-Q8_0.gguf", "pesa": 992615488, "sha": "d54dbaf10591421fa764ed630d764efa717ae40cd959bd48c66d4eb1af226426"}
OIDO = {"nombre": "qwen-tokenizer-12hz-Q8_0.gguf", "pesa": 291150624, "sha": "1883beeed99348fc35e23dd225e9082f93f6f8c109330a33d935baa8acdbfd94"}
PROGRAMA = "tts-server.exe" if sys.platform == "win32" else "tts-server"
ACTORES = json.loads(Path(__file__).with_name("actores.json").read_text(encoding="utf-8"))
HABLA = {"es": "Spanish", "en": "English", "pt": "Portuguese", "fr": "French", "it": "Italian", "de": "German"}
AGUANTA = 0.75        # lo que puede tardar como mucho en generar un segundo de voz: con más, contesta tarde
OCIOSO = 1200         # segundos callado antes de dejar libre la tarjeta gráfica
DESCANSO = 60         # segundos sin intentarlo tras un fallo
FIESTA = re.compile(r"\b(ganad[oa]|ganamos|victoria|podio|campe[oó]n\w*|r[eé]cord|vuelta r[aá]pida|enhorabuena|fen[oó]men\w*|m[aá]quina|yuju|vamos|toma ya|won|win|winner|victory|podium|record|champion|gagn[eé]\w*|victoire|vinto|vittoria|gewonnen|sieg|venceu|vit[oó]ria)\b", re.I)
URGENCIA = re.compile(r"\b(cuidado|ojo|frena|levanta|para|peligro|amarilla|roja|negra|golpe|pinchazo|roto|rota|humo|fuego|trompo|careful|watch|brake|danger|yellow|red|puncture|attention|freine|jaune|attento|frena|gialla|vorsicht|achtung|brems\w*|gelb\w*|cuidado|freia|amarela)\b", re.I)


def animo(texto, ritmo=1.0):
    """Con qué toma va: hace falta una exclamación. Sin ella, por serio que sea, se dice tranquilo."""
    if "!" not in texto:
        return "urgencia" if ritmo >= 1.07 else "calma"
    if URGENCIA.search(texto):
        return "urgencia"
    return "fiesta" if FIESTA.search(texto) or texto.count("!") >= 2 else "calma" if ritmo < 1.03 else "urgencia"


def toma_de(nombre, estilo):
    """La toma con la que canta un tramo: la de las notas o, en los avisos, la suya de peligro."""
    hay = ACTORES[nombre]["animos"]
    return next((t for t in (("aviso", "notas") if estilo == "aviso" else ("notas",) if estilo == "notas" else ()) if t in hay), "")


_atadura = []


def atar(proceso):
    """Que muera con el programa, se cierre como se cierre: si no, se quedaría ocupando la tarjeta gráfica."""
    if sys.platform != "win32":
        return
    import ctypes

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = ctypes.c_void_p
    k.CreateJobObjectW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p)
    k.SetInformationJobObject.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32)
    k.AssignProcessToJobObject.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
    if not _atadura:
        limites = (ctypes.c_byte * 144)()       # JOBOBJECT_EXTENDED_LIMIT_INFORMATION de 64 bits: las marcas van en el octeto 16
        ctypes.c_uint32.from_buffer(limites, 16).value = 0x2000
        obra = k.CreateJobObjectW(None, None)
        if not obra or not k.SetInformationJobObject(obra, 9, limites, 144):
            return print("Actores: sin atar el motor.")
        _atadura.append(obra)
    k.AssignProcessToJobObject(_atadura[0], int(proceso._handle))


def huella(archivo):
    h = hashlib.sha256()
    with open(archivo, "rb") as f:
        while trozo := f.read(1 << 20):
            h.update(trozo)
    return h.hexdigest()


class NoPuede(RuntimeError):
    """Este PC no puede con ellas: no tiene sentido guardar lo descargado."""


class Actores:
    def __init__(self):
        self.carpeta = None
        self.proceso = None
        self.puerto = 0
        self.sabe = set()
        self.turno, self.obra = threading.Lock(), threading.Lock()
        self.hecho, self.fase, self.fallo, self.parar = 0.0, "", "", False
        self._roto = -DESCANSO
        self.reloj = None

    def en(self, carpeta):
        """carpeta: la de las voces. Todo lo suyo va en una propia, para poder borrarlo entero."""
        self.carpeta = Path(carpeta) / "actores"
        return self

    # --- instalarlo ------------------------------------------------------------------------------
    @property
    def ficha(self):
        try:
            d = json.loads((self.carpeta / "listo.json").read_text(encoding="utf-8")) if self.carpeta else {}
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def listo(self):
        return self.ficha.get("motor") == MOTOR["nombre"]

    def pesa(self):
        return MOTOR["pesa"] + VOZ["pesa"] + OIDO["pesa"]

    def _bajar(self, url, pieza, antes):
        """Sigue por donde iba si se cortó. No vale hasta que su huella es la que tiene que ser."""
        destino, parte = self.carpeta / pieza["nombre"], self.carpeta / (pieza["nombre"] + ".parte")
        if destino.is_file() and destino.stat().st_size == pieza["pesa"] and huella(destino) == pieza["sha"]:
            return destino
        for intento in range(4):
            llevo = parte.stat().st_size if parte.exists() else 0
            if llevo < pieza["pesa"]:
                try:
                    peticion = urllib.request.Request(url, headers={"User-Agent": "SpotterIA", **({"Range": f"bytes={llevo}-"} if llevo else {})})
                    with urllib.request.urlopen(peticion, timeout=30) as r, open(parte, "ab" if llevo and r.status == 206 else "wb") as f:
                        llevo = f.tell()
                        while trozo := r.read(1 << 18):
                            if self.parar:
                                raise InterruptedError
                            f.write(trozo)
                            llevo += len(trozo)
                            if llevo > pieza["pesa"]:
                                break
                            self.hecho = (antes + llevo) / self.pesa()
                except (urllib.error.URLError, TimeoutError, ConnectionError):
                    time.sleep(2 * (intento + 1))
                    continue
            if parte.exists() and parte.stat().st_size == pieza["pesa"] and huella(parte) == pieza["sha"]:
                parte.replace(destino)
                return destino
            if parte.exists() and parte.stat().st_size >= pieza["pesa"]:
                parte.unlink()      # ha llegado mal: otra vez desde el principio
        raise RuntimeError("No se ha podido descargar. Revisa Internet y vuelve a intentarlo: sigue por donde iba.")

    def instalar(self):
        """Lo baja, comprueba que esta tarjeta puede con ello y solo entonces lo da por bueno."""
        if not self.obra.acquire(blocking=False):
            return
        try:
            self.fallo, self.parar, self.hecho, self.fase = "", False, 0.0, "bajando"
            self.carpeta.mkdir(parents=True, exist_ok=True)
            falta = self.pesa() - sum(f.stat().st_size for f in self.carpeta.glob("*") if f.is_file())
            if shutil.disk_usage(self.carpeta).free < falta + 500_000_000:
                raise RuntimeError("No queda sitio en el disco. Hacen falta unos 2 GB libres.")
            motor = self._bajar(MOTOR["url"], MOTOR, 0)
            self._bajar(MODELOS + OIDO["nombre"], OIDO, MOTOR["pesa"])
            self._bajar(MODELOS + VOZ["nombre"], VOZ, MOTOR["pesa"] + OIDO["pesa"])
            self.fase = "probando"
            self.cerrar()
            programa = self.carpeta / "motor"
            shutil.rmtree(programa, ignore_errors=True)
            with zipfile.ZipFile(motor) as z:
                for n in z.namelist():
                    if Path(n).name == n:       # todo va suelto: nada que se salga de su carpeta
                        z.extract(n, programa)
            tarda, grafica = self.medir()
            if not grafica:
                raise NoPuede("Estas voces necesitan una tarjeta gráfica con Vulkan, y no encuentro ninguna. Las de siempre siguen funcionando.")
            if tarda > AGUANTA:
                raise NoPuede("Tu tarjeta gráfica va justa para estas voces: contestaría tarde. Las de siempre siguen funcionando.")
            (self.carpeta / "listo.json").write_text(json.dumps({"motor": MOTOR["nombre"], "tarda": round(tarda, 2), "grafica": grafica}), encoding="utf-8")
            self.fase = ""
        except InterruptedError:
            self.fase = ""
        except (RuntimeError, OSError, zipfile.BadZipFile) as e:
            self.fase, self.fallo = "", str(e) if isinstance(e, RuntimeError) else "No he podido instalar las voces. Prueba otra vez."
            self.cerrar()
            if isinstance(e, NoPuede):
                shutil.rmtree(self.carpeta, ignore_errors=True)
            print("Actores:", repr(e))
        finally:
            self.obra.release()

    def medir(self):
        """(segundos que tarda por segundo de voz, nombre de la tarjeta o "")."""
        nombre = next(iter(ACTORES))
        self._pedir(nombre, "calma", "Hola.")      # la primera carga el modelo
        empieza = time.monotonic()
        audio, frecuencia = self._pedir(nombre, "calma", "Bien, llevas buen ritmo. Mantén la calma, que quedan diez vueltas.")
        return (time.monotonic() - empieza) / max(0.5, len(audio) / frecuencia), self.grafica()

    def grafica(self):
        try:
            t = (self.carpeta / "motor.log").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        m = re.search(r"ggml_vulkan: \d+ = ([^|(\n]+)", t) or re.search(r"(?:using device|GPU name:)\s*(.+)", t)
        return m[1].strip()[:60] if m else ""

    def quitar(self):
        self.parar = True
        with self.obra:
            self.cerrar()
            shutil.rmtree(self.carpeta, ignore_errors=True)
            self.fase = self.fallo = ""

    # --- el motor ----------------------------------------------------------------------------------
    def _arrancar(self):
        if self.proceso and self.proceso.poll() is None:
            return
        self.sabe = set()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.puerto = s.getsockname()[1]
        programa = self.carpeta / "motor" / PROGRAMA
        orden = [str(programa), "--model", str(self.carpeta / VOZ["nombre"]), "--codec", str(self.carpeta / OIDO["nombre"]), "--host", "127.0.0.1", "--port", str(self.puerto)]
        with open(self.carpeta / "motor.log", "w", encoding="utf-8") as registro:
            self.proceso = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=registro, stderr=subprocess.STDOUT, cwd=programa.parent, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        atar(self.proceso)
        fin = time.monotonic() + 90
        while time.monotonic() < fin:
            if self.proceso.poll() is not None:
                raise RuntimeError("El motor de las voces se ha cerrado solo.")
            try:
                self._http("/v1/models", None, 2)
                return
            except (OSError, ValueError):
                time.sleep(0.2)
        raise RuntimeError("El motor de las voces no arranca.")

    def _http(self, ruta, datos, limite):
        abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        peticion = urllib.request.Request(f"http://127.0.0.1:{self.puerto}{ruta}", data=None if datos is None else json.dumps(datos).encode("utf-8"), headers={"Content-Type": "application/json"})
        with abridor.open(peticion, timeout=limite) as r:
            return r.read()

    def _pedir(self, nombre, toma, texto):
        with self.turno:
            self._arrancar()
            if self.reloj:
                self.reloj.cancel()
            self.reloj = threading.Timer(OCIOSO, self._descansar)
            self.reloj.daemon = True
            self.reloj.start()
            actor, clave = ACTORES[nombre], f"a{list(ACTORES).index(nombre)}_{toma}"
            if clave not in self.sabe:
                self._http("/v1/audio/voices", {"name": clave, "ref_text": actor["animos"][toma]["texto"], "spk_b64": actor["voz"], "rvq_b64": actor["animos"][toma]["toma"]}, 60)
                self.sabe.add(clave)
            # Doce cuadros y medio por segundo: con este tope, si se embala, no se queda hablando solo.
            tope = 40 + int(len(texto) * 1.9)
            crudo = self._http("/v1/audio/speech", {"input": numeros.en_palabras(texto, idioma.codigo()), "voice": clave, "language": HABLA[idioma.codigo()], "response_format": "wav", "seed": secrets.randbelow(1 << 30), "temperature": 0.7, "max_new_tokens": tope}, 60)
        with wave.open(io.BytesIO(crudo)) as w:
            return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32768, w.getframerate()

    def hablar(self, nombre, texto, ritmo=1.0, estilo=""):
        """estilo: «notas» cantando un tramo, «charla» si solo habla. (audio, frecuencia), o None si ahora mismo no puede: entonces habla la voz de respaldo."""
        if not self.listo() or time.monotonic() - self._roto < DESCANSO:
            return None
        try:
            audio, frecuencia = self._pedir(nombre, toma_de(nombre, estilo) or animo(texto, 1.0 if estilo == "charla" else ritmo), texto)
        except (OSError, RuntimeError, ValueError, EOFError, wave.Error) as e:
            print("Actores: uso la voz de siempre.", repr(e)[:200])
            self._roto = time.monotonic()
            self.cerrar()
            return None
        # Muda, o a medias: mejor la otra que un silencio.
        if len(audio) < 0.2 * frecuencia or np.abs(audio).max() < 0.02 or len(audio) / frecuencia < len(texto) / 45:
            return None
        return audio.astype(np.float64), frecuencia

    def _descansar(self):
        with self.turno:
            self.cerrar()

    def cerrar(self):
        if self.proceso and self.proceso.poll() is None:
            self.proceso.kill()
            self.proceso.wait()
        self.proceso = None

    def estado(self):
        f = self.ficha if self.carpeta else {}
        return {"listo": self.listo(), "fase": self.fase, "hecho": round(100 * self.hecho), "fallo": self.fallo, "gigas": round(self.pesa() / 1e9, 1), "tarda": f.get("tarda"), "grafica": f.get("grafica") or "", "nombres": list(ACTORES)}


ACTUAL = Actores()
