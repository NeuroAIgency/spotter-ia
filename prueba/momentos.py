"""Guardar en vídeo los mejores momentos: pulsa por el piloto la tecla de «guardar lo último» de su grabador.

El programa no graba nada. Lo hace NVIDIA, AMD o Windows, que ya llevan los últimos segundos en memoria si la repetición está activada."""
import ctypes
import os
import re
import sys
import threading
import time
from pathlib import Path

import ajustes

PROGRAMAS = {"no": "", "nvidia": "alt+f10", "amd": "ctrl+shift+s", "windows": "win+alt+g", "otro": ""}
CUANDO = {"doble": "Dos adelantamientos seguidos", "adelantamiento": "Cualquier adelantamiento", "record": "Récord personal", "podio": "Acabar en el podio", "golpe": "Un golpe fuerte"}
DE_SERIE = {"programa": "no", "tecla": "", "cuando": ["doble", "record", "podio"]}
SEGUIDOS = 30     # segundos entre dos adelantamientos para que sean uno doble
COLETA = 8        # lo que se espera antes de guardar, para que salga también lo que pasa después
DESCANSO = 45     # entre un clip y otro
SUELTAS = {"ctrl": 0x11, "control": 0x11, "alt": 0x12, "shift": 0x10, "mayus": 0x10, "mayús": 0x10, "win": 0x5B, "windows": 0x5B}
LO_PIDE = re.compile(r"\b(guarda|graba|save|salva|enregistre|sauvegarde|speicher|grav)\w*\b.{0,30}\b(clip|jugada|repetici[oó]n|[uú]ltimo minuto|v[ií]deo|video|replay|last minute|lance|action|azione|szene)\b", re.I)


def instalado():
    """El grabador que ya tiene en el PC. Windows trae el suyo, así que siempre hay uno."""
    raiz = os.environ.get("ProgramFiles", r"C:\Program Files")
    for programa, carpetas in (("nvidia", (r"NVIDIA Corporation\NVIDIA App", r"NVIDIA Corporation\NVIDIA GeForce Experience")), ("amd", (r"AMD\CNext",))):
        if any(os.path.isdir(os.path.join(raiz, c)) for c in carpetas):
            return programa
    return "windows"


def carpeta_de_videos():
    if sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as clave:
                return Path(os.path.expandvars(winreg.QueryValueEx(clave, "My Video")[0]))
        except OSError:
            pass
    return Path.home() / "Videos"


def video_nuevo(carpeta, desde):
    """El último vídeo creado después de ese momento. NVIDIA los deja en una carpeta por juego y Windows en Captures: con dos niveles basta."""
    mejor = None
    for patron in ("*", "*/*", "*/*/*"):
        for f in carpeta.glob(patron):
            if f.suffix.lower() in (".mp4", ".mkv", ".mov"):
                try:
                    s = f.stat()
                except OSError:
                    continue
                if s.st_mtime >= desde - 1 and (mejor is None or s.st_mtime > mejor[0]):
                    mejor = (s.st_mtime, f, s.st_size)
    return mejor and mejor[1:]


def teclas(texto):
    """«alt+f10» -> códigos de Windows, con la tecla de verdad al final. ValueError si no se entiende."""
    partes = [p.strip().lower() for p in str(texto).split("+") if p.strip()]
    if not partes or len(partes) > 4:
        raise ValueError("Escribe la combinación así: alt+f10")
    codigos = []
    for i, p in enumerate(partes):
        ultima = i == len(partes) - 1
        if not ultima and p in SUELTAS:
            codigos.append(SUELTAS[p])
        elif ultima and re.fullmatch(r"f([1-9]|1\d|2[0-4])", p):
            codigos.append(0x6F + int(p[1:]))
        elif ultima and re.fullmatch(r"[a-z0-9]", p):
            codigos.append(ord(p.upper()))
        else:
            raise ValueError("Escribe la combinación así: alt+f10")
    return codigos


def pulsar(codigos):
    """Las aprieta en orden y las suelta al revés, con un respiro: hay programas que no ven una pulsación de cero segundos."""
    if sys.platform != "win32":
        raise RuntimeError("Solo funciona en Windows.")
    usuario = ctypes.windll.user32
    # La tecla de Windows es la única de estas que va marcada como «extendida».
    tocar = lambda c, suelta: usuario.keybd_event(c, usuario.MapVirtualKeyW(c, 0), (1 if c == 0x5B else 0) | (2 if suelta else 0), 0)
    puestas = []
    try:
        for c in codigos:
            tocar(c, False)
            puestas.append(c)
            time.sleep(0.03)
        time.sleep(0.08)
    finally:
        for c in reversed(puestas):
            tocar(c, True)


class Momentos:
    def __init__(self, archivo, apretar=pulsar, al_guardar=lambda desde, ruta: None, videos=None, paciencia=25):
        self.archivo, self._apretar, self.al_guardar = archivo, apretar, al_guardar
        self._videos, self._paciencia = videos or carpeta_de_videos, paciencia
        self.video, self.aviso = "", ""
        g = ajustes.leer_json(archivo, {}, dict)
        self.ajuste = {**DE_SERIE, **{k: v for k, v in g.items() if k in DE_SERIE}}
        self._adelantos, self._pendiente, self._ultimo, self.guardados, self.error = [], None, -1e9, 0, ""
        self.instalado = instalado()

    @property
    def activo(self):
        return bool(self.tecla)

    @property
    def tecla(self):
        p = self.ajuste["programa"]
        return "" if p == "no" else self.ajuste["tecla"] or PROGRAMAS.get(p, "")

    def poner(self, datos):
        nuevo = dict(self.ajuste)
        if datos.get("programa") in PROGRAMAS:
            nuevo.update(programa=datos["programa"], tecla="" if datos["programa"] != self.ajuste["programa"] else nuevo["tecla"])
        if "tecla" in datos:
            tecla = str(datos["tecla"]).strip().lower()
            if tecla:
                teclas(tecla)
            nuevo["tecla"] = tecla
        if isinstance(datos.get("cuando"), list):
            nuevo["cuando"] = [c for c in CUANDO if c in datos["cuando"]]
        self.ajuste, self.error = nuevo, ""
        ajustes.guardar_json(self.archivo, nuevo)

    def suceso(self, tipo, ahora, posicion=None):
        """Apunta lo que acaba de pasar y, si es de los elegidos, deja el clip para dentro de unos segundos."""
        que = {tipo}
        if tipo == "adelantamiento":
            self._adelantos = [t for t in self._adelantos if ahora - t <= SEGUIDOS] + [ahora]
            if len(self._adelantos) >= 2:
                que.add("doble")
                self._adelantos = []
        elif tipo == "meta" and posicion and posicion <= 3:
            que.add("podio")
        if self.activo and que & set(self.ajuste["cuando"]) and (self._pendiente or ahora - self._ultimo >= DESCANSO):
            self._pendiente = ahora + COLETA   # si encadena otra, un solo clip con las dos

    def seguir(self, ahora):
        if self._pendiente and ahora >= self._pendiente:
            self._pendiente = None
            self.guardar(ahora)

    def reciente(self, ahora):
        return self.activo and ahora - self._ultimo < 20

    def guardar(self, ahora):
        """No bloquea: lo llama el bucle que vigila la pista."""
        if not self.activo:
            return False
        self._ultimo, self._pendiente = ahora, None
        threading.Thread(target=self._guardar, daemon=True).start()
        return True

    def _guardar(self):
        try:
            desde = time.time()
            self._apretar(teclas(self.tecla))
            self.guardados, self.error, self.aviso = self.guardados + 1, "", "Tecla pulsada. Espero a ver si aparece el vídeo..."
            print(f"Clip: he pulsado {self.tecla} para guardar lo último.")
            self._esperar(desde)
        except (ValueError, RuntimeError, OSError) as e:
            self.error = str(e)
            print("Clip:", e)

    def _esperar(self, desde):
        """Mira si el grabador ha dejado de verdad un vídeo, y espera a que termine de escribirlo."""
        fin, antes = time.monotonic() + self._paciencia, None
        while time.monotonic() < fin:
            time.sleep(min(1.5, self._paciencia / 5))
            visto = video_nuevo(self._videos(), desde)
            if visto and visto == antes and visto[1] > 0:
                self.video, self.aviso = str(visto[0]), f"Vídeo guardado: {visto[0].name}"
                print(f"Clip guardado: {visto[0].name}")
                return self.al_guardar(desde, visto[0])
            antes = visto
        self.aviso = "No veo ningún vídeo nuevo en tu carpeta Vídeos. Mira que tu grabador tenga la repetición activada. Si los guarda en otra carpeta, puede estar allí."
        print("Clip: no ha aparecido ningún vídeo nuevo.")

    def estado(self):
        return {**self.ajuste, "de_serie": PROGRAMAS.get(self.ajuste["programa"], ""), "todas": CUANDO, "guardados": self.guardados, "error": self.error, "instalado": self.instalado, "aviso": self.aviso, "video": bool(self.video)}


def lo_pide(texto):
    return bool(LO_PIDE.search(texto or ""))
