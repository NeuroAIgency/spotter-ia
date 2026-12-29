"""El chat del juego, por voz: el piloto lo dice en su idioma y el ingeniero lo escribe en el del rival. Y al revés: si le escriben, se lo cuenta traducido.

En iRacing se abre su chat con la orden oficial y se pega el texto; no deja leer lo que contestan. En Assetto Corsa lo hace nuestra app de dentro del juego, que sí lee.
Lo que se manda lo lee gente de verdad: se dice antes de enviarlo, se puede cancelar, los insultos no salen y no se repite ni se manda en ráfaga."""
import collections
import json
import re
import sys
import threading
import time
import unicodedata

import ajustes

MARCA = re.compile(r"CHAT:\s*(\{.*?\})", re.S)
LARGO = 120
ENTRE, POR_MINUTO, IGUAL = 5.0, 4, 45.0      # segundos entre mensajes, cuántos por minuto y cuánto hay que esperar para repetir el mismo
MARGEN = 1.5                                  # segundos para arrepentirse, desde que acaba de leerlo
CERCA = 6.0                                   # segundos de distancia para que un «perdona» sea para alguien
LENGUAS = {"en": "inglés", "es": "español", "pt": "portugués", "fr": "francés", "it": "italiano", "de": "alemán"}
RAPIDOS = {
    "perdon": ("cerca", {"en": "Sorry, my fault", "es": "Perdona, culpa mía", "pt": "Desculpa, foi culpa minha", "fr": "Désolé, c'est ma faute", "it": "Scusa, colpa mia", "de": "Sorry, mein Fehler"}),
    "gracias": ("cerca", {"en": "Thank you!", "es": "¡Gracias!", "pt": "Obrigado!", "fr": "Merci !", "it": "Grazie!", "de": "Danke!"}),
    "pasa": ("detras", {"en": "You can pass, I'll keep my line", "es": "Puedes pasar, mantengo mi línea", "pt": "Pode passar, mantenho minha linha", "fr": "Tu peux passer, je garde ma ligne", "it": "Puoi passare, tengo la mia linea", "de": "Du kannst vorbei, ich halte meine Linie"}),
    "boxes": ("detras", {"en": "I'm pitting this lap", "es": "Entro en boxes en esta vuelta", "pt": "Vou para os boxes nesta volta", "fr": "Je rentre au stand à ce tour", "it": "Rientro ai box in questo giro", "de": "Ich fahre diese Runde in die Box"}),
}
PARA_LA_IA = """
CHAT. Si te pide que le digas o le escribas algo a otro piloto ("dile al de delante que...", "contéstale que...", "avisa a todos de que..."), no hables tú: añade una sola línea con
CHAT: {"para": "delante", "detras", "todos", "contesta" o "piloto", "quien": "número o nombre, solo con piloto", "texto": "el mensaje, en %s", "dicho": "lo mismo, muy corto, en el idioma del piloto", "insulto": true o false}.
El mensaje, de menos de 100 letras, educado y claro, como lo escribiría un buen piloto. "insulto" es true si lo que quiere decir ofende, amenaza o se burla: entonces "texto" va vacío.
Lo manda el programa: no digas que ya está enviado.
"""
# Por si la IA deja pasar alguno. Palabras sueltas, sin acentos.
FEOS = re.compile(r"\b(payas\w*|idiota\w*|imbecil\w*|gilipoll\w*|cabron\w*|put[ao]s?|mierda|subnormal\w*|retrasad\w*|tont[oa]s?|estupid\w*|maric[oa]\w*|inutil\w*|clown\w*|stupid|idiots?|moron\w*|assholes?|bastards?|bitch\w*|f+u+c+k\w*|shit\w*|"
                  r"retard\w*|loser\w*|noobs?|trash|kill yourself|kys|cunt\w*|dick\w*|merde|connard\w*|salope\w*|encule\w*|cazz\w*|stronz\w*|coglion\w*|merda|palhac\w*|otari\w*|caralho|viado\w*|arschl\w*|scheiss\w*|wichser\w*|hurens\w*|vollidiot\w*|depp\w*)\b")


def llano(texto):
    return unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower().replace("$", "s").replace("0", "o").replace("@", "a")


def feo(texto):
    return bool(FEOS.search(llano(texto)))


def limpio(texto):
    """Una línea corta que no pueda ser una orden del juego: las de iRacing empiezan por / o !, y las de los servidores de Assetto Corsa también."""
    t = " ".join(re.sub(r"[\x00-\x1f\x7f-\x9f​-‏ -‮﻿]", " ", str(texto or "")).split()).lstrip("/!#$. ")
    return t[:LARGO].rstrip()


def separar(texto):
    """De lo que contesta la IA: (lo que se dice, el mensaje pedido o None)."""
    m = MARCA.search(texto)
    if not m:
        return texto, None
    try:
        d = json.loads(m[1])
    except ValueError:
        d = {}
    pide = {"para": d["para"] if d.get("para") in ("delante", "detras", "todos", "contesta", "piloto") else "", "quien": str(d.get("quien") or "")[:40], "texto": limpio(d.get("texto")), "dicho": limpio(d.get("dicho")), "insulto": d.get("insulto") is True}
    return (texto[:m.start()] + texto[m.end():]).strip(), pide


class NoSePuede(ValueError):
    pass


class IRacing:
    """El chat se abre con la orden de su SDK y el texto se pega. Solo si iRacing está delante: si no, se escribiría en otro programa."""
    lee = False
    PROGRAMAS = ("iracingsim64dx11.exe", "iracingsim64dx12.exe", "iracingsim64.exe")

    def _orden(self, modo):
        import ctypes

        u = ctypes.windll.user32
        u.SendNotifyMessageW(0xFFFF, u.RegisterWindowMessageW("IRSDK_BROADCASTMSG"), 8 | modo << 16, 0)

    @classmethod
    def delante(cls):
        import ctypes
        from ctypes import wintypes

        u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
        u.GetForegroundWindow.restype = k.OpenProcess.restype = ctypes.c_void_p
        quien = wintypes.DWORD()
        u.GetWindowThreadProcessId(ctypes.c_void_p(u.GetForegroundWindow()), ctypes.byref(quien))
        asa = k.OpenProcess(0x1000, False, quien)
        if not asa:
            return False
        nombre, largo = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
        bien = k.QueryFullProcessImageNameW(ctypes.c_void_p(asa), 0, nombre, ctypes.byref(largo))
        k.CloseHandle(ctypes.c_void_p(asa))
        return bool(bien) and nombre.value.lower().rpartition("\\")[2] in cls.PROGRAMAS

    def mandar(self, numero, nombre, texto):
        if sys.platform != "win32":
            raise NoSePuede("Escribir en el chat de iRacing solo se puede en Windows.")
        if not self.delante():
            raise NoSePuede("No lo he mandado: iRacing no está en primer plano.")
        import teclado

        with teclado.portapapeles(f"/{numero} {texto}" if numero else texto):
            self._orden(3)       # cierra lo que hubiera a medias
            time.sleep(0.1)
            self._orden(1)       # abre uno nuevo
            time.sleep(0.2)
            if not self.delante():
                self._orden(3)
                raise NoSePuede("No lo he mandado: iRacing no está en primer plano.")
            teclado.pegar()
            time.sleep(0.2)
            teclado.intro()
            time.sleep(0.2)
            self._orden(3)


class AssettoCorsa:
    """A través de nuestra app. Su chat es de todos: al que va dirigido se le nombra."""
    lee = True

    def __init__(self, reglaje):
        self.reglaje = reglaje

    def mandar(self, numero, nombre, texto):
        carpeta, app = self.reglaje.carpeta, self.reglaje.app()
        if not carpeta or not app:
            raise NoSePuede("No veo la app Spotter IA dentro de Assetto Corsa.")
        if "chat" not in app:
            raise NoSePuede("La app de Assetto Corsa es de una versión anterior. Vuelve a entrar en la sesión.")
        if not app["chat"].get("en_linea"):
            raise NoSePuede("Aquí no hay a quién escribir: no estás en línea.")
        quien = f"{time.time():.3f}"
        temporal = carpeta / "chat.tmp"
        temporal.write_text(json.dumps({"id": quien, "texto": f"@{nombre}: {texto}" if nombre else texto}, ensure_ascii=False), encoding="utf-8")
        temporal.replace(carpeta / "chat.json")
        fin = time.monotonic() + 5
        while time.monotonic() < fin:
            time.sleep(0.2)
            r = ((self.reglaje.app() or {}).get("chat") or {}).get("enviado") or {}
            if r.get("id") == quien:
                if r.get("error"):
                    raise NoSePuede(r["error"])
                return
        raise NoSePuede("Assetto Corsa no ha contestado: no sé si ha salido.")


class Chat:
    def __init__(self, archivo, reglaje):
        self.archivo = archivo
        a = ajustes.leer_json(archivo, {}, dict)
        self.a = {"activo": a.get("activo") is not False, "lengua": a["lengua"] if a.get("lengua") in LENGUAS else "en", "leer": a["leer"] if a.get("leer") in ("nada", "mios", "todos") else "mios"}
        self.juegos = {"iracing": IRacing(), "assettocorsa": AssettoCorsa(reglaje)}
        self.reglaje = reglaje
        self.historia = collections.deque(maxlen=40)     # lo que se ha escrito y leído, para la pantalla
        self.mandados = collections.deque(maxlen=10)     # (hora, texto)
        self.ultimo_de = None                            # quién escribió el último, para «contéstale»
        self.cancelado = threading.Event()
        self.esperando = False
        self._visto = None
        self.turno = threading.Lock()

    def poner(self, datos):
        if isinstance(datos.get("activo"), bool):
            self.a["activo"] = datos["activo"]
        if datos.get("lengua") in LENGUAS:
            self.a["lengua"] = datos["lengua"]
        if datos.get("leer") in ("nada", "mios", "todos"):
            self.a["leer"] = datos["leer"]
        ajustes.guardar_json(self.archivo, self.a)

    def juego(self, lector):
        return self.juegos.get(((lector.datos or {}).get("GameName") or "").lower()) if lector.jugando() and not lector.banco else None

    def para_la_ia(self, lector):
        return PARA_LA_IA % LENGUAS[self.a["lengua"]] if self.a["activo"] and self.juego(lector) else ""

    # --- a quién ----------------------------------------------------------------------------------
    def buscar(self, pide, lector):
        """El rival al que va, o None si es para todos."""
        para = pide["para"]
        if para == "todos":
            return None
        _, delante, detras = lector.vecinos()
        otros = [o for o in lector.rivales if not o.get("IsPlayer") and o.get("Name")]
        if para == "delante" and delante:
            return delante
        if para == "detras" and detras:
            return detras
        if para == "cerca":
            juntos = [(abs(o.get("RelativeGapToPlayer") if o.get("RelativeGapToPlayer") is not None else 99), o) for o in (delante, detras) if o]
            juntos = sorted((x for x in juntos if x[0] <= CERCA), key=lambda x: x[0])
            if juntos:
                return juntos[0][1]
            raise NoSePuede("No tienes a nadie cerca a quien decírselo.")
        busca = self.ultimo_de if para == "contesta" else pide["quien"]
        if para == "contesta" and not busca:
            raise NoSePuede("No sé a quién contestar: no me ha llegado ningún mensaje.")
        if busca:
            b = llano(busca).strip("# ")
            exacto = [o for o in otros if str(o.get("CarNumber") or "").strip("# ").lower() == b or llano(o["Name"]) == b]
            parecido = exacto or [o for o in otros if len(b) > 2 and b in llano(o["Name"])]
            if len(parecido) == 1:
                return parecido[0]
            raise NoSePuede("Hay varios con ese nombre. Dime el número." if parecido else "No encuentro a ese piloto.")
        raise NoSePuede({"delante": "No veo a nadie delante.", "detras": "No veo a nadie detrás."}.get(para, "No sé a quién decírselo."))

    # --- mandar -----------------------------------------------------------------------------------------
    def comprobar(self, pide, ahora):
        if not self.a["activo"]:
            raise NoSePuede("El chat está apagado. Se enciende en la pestaña Radio.")
        if pide["insulto"] or feo(pide["texto"]) or feo(pide["dicho"]):
            raise NoSePuede("Eso no lo mando: por insultar te pueden sancionar. Dímelo de otra manera.")
        if not pide["texto"]:
            raise NoSePuede("No he entendido qué quieres que le diga.")
        recientes = [(h, t) for h, t in self.mandados if ahora - h < 60]
        if recientes and ahora - recientes[-1][0] < ENTRE or len(recientes) >= POR_MINUTO:
            raise NoSePuede("Espera un poco: van muchos mensajes seguidos.")
        if any(t == pide["texto"] and ahora - h < IGUAL for h, t in recientes):
            raise NoSePuede("Eso mismo se lo acabo de mandar.")

    def cancelar(self):
        """El botón de callar, mientras lo está leyendo. Devuelve si había algo que cancelar."""
        if self.esperando:
            self.cancelado.set()
        return self.esperando

    def mandar(self, pide, lector, decir):
        """Lo lee, espera por si se arrepiente y lo manda. Devuelve lo que hay que decir al final."""
        with self.turno:
            juego = self.juego(lector)
            if not juego:
                return "En este juego no puedo escribir en el chat."
            try:
                self.comprobar(pide, time.monotonic())
                o = self.buscar(pide, lector)
                numero, nombre = (str(o.get("CarNumber") or "").strip("# "), o.get("Name") or "") if o else ("", "")
                if o and not juego.lee and not re.fullmatch(r"\d{1,3}", numero):
                    raise NoSePuede("No sé el número de ese coche, así que no puedo escribirle solo a él.")
                quien = f"al {numero}" if numero else f"a {nombre}" if nombre else "a todos"
                self.cancelado.clear()
                self.esperando = True
                try:
                    decir(f"Le escribo {quien}: {pide['dicho'] or pide['texto']}")
                    if self.cancelado.wait(MARGEN):
                        return "Vale, no lo mando."
                finally:
                    self.esperando = False
                juego.mandar(numero, nombre, pide["texto"])
            except NoSePuede as e:
                return str(e)
            except OSError as e:
                print("Chat:", e)
                return "No he podido escribir en el chat."
            self.mandados.append((time.monotonic(), pide["texto"]))
            self.historia.append({"hora": time.time(), "yo": True, "quien": nombre or "", "numero": numero, "texto": pide["texto"], "dicho": pide["dicho"]})
            return "Enviado."

    def rapido(self, cual, lector, decir, lengua_piloto):
        para, textos = RAPIDOS[cual]
        return self.mandar({"para": para, "quien": "", "texto": textos[self.a["lengua"]], "dicho": textos.get(lengua_piloto, textos["es"]), "insulto": False}, lector, decir)

    # --- leer lo que escriben -----------------------------------------------------------------------------------
    def novedades(self, lector):
        """Los mensajes nuevos que hay que contarle: [{quien, texto}]. Solo donde el juego deja leerlos."""
        juego = self.juego(lector)
        if not self.a["activo"] or not juego or not juego.lee:
            return []
        c = (self.reglaje.app() or {}).get("chat") or {}
        lista = [m for m in c.get("mensajes") or [] if isinstance(m, dict) and isinstance(m.get("n"), int) and isinstance(m.get("texto"), str)]
        tope = max((m["n"] for m in lista), default=0)
        if self._visto is None or c.get("sesion") != self._visto[0]:
            self._visto = (c.get("sesion"), tope)     # al entrar, lo de antes no se lee
            return []
        nuevos = [m for m in lista if m["n"] > self._visto[1]]
        self._visto = (self._visto[0], max(tope, self._visto[1]))
        yo = llano(next((o.get("Name") for o in lector.rivales if o.get("IsPlayer")), "") or c.get("yo") or "")
        _, delante, detras = lector.vecinos()
        salida = []
        for m in nuevos:
            quien, texto = limpio(m.get("quien"))[:40], limpio(m["texto"])
            if not quien or not texto:
                continue
            conmigo = bool(yo) and (yo in llano(texto) or any(len(p) > 3 and re.search(rf"\b{re.escape(p)}\b", llano(texto)) for p in yo.split()))
            le_escribi = any(h["yo"] and h["quien"] == quien and time.time() - h["hora"] < 90 for h in self.historia)
            cerca = any(o and o.get("Name") == quien and abs(o.get("RelativeGapToPlayer") or 99) < CERCA for o in (delante, detras))
            self.historia.append({"hora": time.time(), "yo": False, "quien": quien, "numero": "", "texto": texto, "dicho": ""})
            if self.a["leer"] == "todos" or self.a["leer"] == "mios" and (conmigo or le_escribi or cerca):
                self.ultimo_de = quien
                salida.append({"quien": quien, "texto": texto})
        return salida[-2:]

    def traducido(self, texto, dicho):
        for h in reversed(self.historia):
            if not h["yo"] and h["texto"] == texto:
                h["dicho"] = dicho
                return

    def estado(self, lector):
        juego = self.juego(lector)
        return {**self.a, "lenguas": LENGUAS, "puede": bool(juego), "lee": bool(juego and juego.lee), "jugando": lector.jugando(), "historia": [dict(h) for h in list(self.historia)[-12:]]}
