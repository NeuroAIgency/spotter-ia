"""La parada en boxes: entender lo que pide el piloto, ponerla en el juego y calcular en qué puesto saldría."""
import ctypes
import json
import re
import statistics
import sys
import time
import urllib.request

import ajustes
import banco
import simhub

GOMAS = {"ninguna": "sin cambiar gomas", "todas": "cambio de las cuatro gomas", "delanteras": "gomas delanteras", "traseras": "gomas traseras"}
TRANSITO = 22.0        # segundos que se pierden por pasar por boxes, hasta haber visto una parada en ese circuito
SERVICIO = {"gomas": 12.0, "litro": 0.4}   # lo mismo, para lo que se tarda parado
PREGUNTA = re.compile(r"\?|¿|^(cu[aá]nt|qu[eé] |en qu[eé]|debo|deber[ií]a|c[oó]mo|crees|me conviene|es mejor)", re.I)
NEUMATICOS = r"(?:neum[aá]ticos?|gomas?|ruedas?)"


def entender(texto):
    """Órdenes habituales al momento, sin esperar a la IA. None si no está claro que sea una orden."""
    t = " ".join(texto.lower().split())
    if PREGUNTA.search(t):
        return None
    deseo = {}
    litros = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:l\b|litros?)", t)
    if litros and (re.search(r"\b(c[aá]rg|carg|ech|p[oó]n|met|m[eé]t|repost|a[nñ]ad)", t) or re.search(NEUMATICOS, t) and "cambi" in t):
        deseo["litros"] = float(litros[1].replace(",", "."))
    elif re.search(r"\b(sin repostar|no (?:me )?repost|sin gasolina|no (?:me )?(?:eches|cargues|pongas|metas) gasolina)", t):
        deseo["litros"] = 0.0
    if re.search(rf"\b(sin (?:el )?(?:cambio de|cambiar|tocar)?\s*(?:los |las )?(?:cuatro )?{NEUMATICOS}|no (?:me )?(?:cambies|toques|pongas)\s*(?:los |las )?{NEUMATICOS}|solo (?:gasolina|combustible|repostar))", t):
        deseo["gomas"] = "ninguna"
    elif re.search(r"\b(c[aá]mbi|cambi|p[oó]n|mont)", t):
        if "delanter" in t:
            deseo["gomas"] = "delanteras"
        elif "traser" in t:
            deseo["gomas"] = "traseras"
        elif re.search(rf"(?:las|los) cuatro|{NEUMATICOS}", t):
            deseo["gomas"] = "todas"
    if re.search(r"\bsin reparar|no (?:me )?repares", t):
        deseo["reparar"] = False
    elif re.search(r"\brep[aá]ra", t):
        deseo["reparar"] = True
    # Si habla de gasolina de una forma que no he sabido leer, o la frase es larga, que lo resuelva la IA entero: mejor eso que
    # cumplir la mitad.
    dudas = r"\b(justo|llen|llegar|acabar|dep[oó]sito|vueltas?|litros? (?:m[aá]s|menos)|(?:m[aá]s|menos) litros?|si |cuando|luego|pero)"
    if re.search(dudas, t) or len(t.split()) > 16 or "litros" not in deseo and re.search(r"\blitros?\b|gasolina|combustible", t) and "solo" not in t:
        return None
    return deseo or None


def pregunta_puesto(texto):
    return bool(re.search(r"(en )?qu[eé] (puesto|posici[oó]n)\b.*\b(salgo|saldr[ií]a|salir|quedo|quedar[ií]a)|(d[oó]nde|c[oó]mo) (salgo|saldr[ií]a)", texto.lower()))


def contar(deseo):
    partes = []
    if deseo.get("gomas"):
        partes.append(GOMAS[deseo["gomas"]])
    if deseo.get("litros") is not None:
        partes.append(f"{simhub_numero(deseo['litros'])} litros" if deseo["litros"] > 0 else "sin repostar")
    if deseo.get("reparar") is not None:
        partes.append("reparar daños" if deseo["reparar"] else "sin reparar")
    return ", ".join(partes)


def simhub_numero(x):
    return f"{x:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def leer_propiedad(lector, nombre):
    x = lector._pedir("/api/GetProperty/DataCorePlugin.GameRawData." + nombre)
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


class IRacing:
    """Mensajes oficiales de su SDK: el juego los acepta mientras estás en el coche."""
    CASILLAS = {"delanteras": (3, 4), "traseras": (5, 6), "todas": (3, 4, 5, 6), "ninguna": ()}

    def _mandar(self, orden, valor=0):
        usuario = ctypes.windll.user32
        mensaje = usuario.RegisterWindowMessageW("IRSDK_BROADCASTMSG")
        usuario.SendNotifyMessageW(0xFFFF, mensaje, 9 | orden << 16, int(valor) & 0xFFFF)
        time.sleep(0.05)

    def poner(self, deseo, lector):
        if deseo.get("gomas"):
            self._mandar(7)
            for casilla in self.CASILLAS[deseo["gomas"]]:
                self._mandar(casilla)
        litros = deseo.get("litros")
        if litros is not None:
            self._mandar(2, max(1, round(litros))) if litros > 0 else self._mandar(11)
        if deseo.get("reparar") is not None:
            self._mandar(8 if deseo["reparar"] else 10)
        time.sleep(0.7)
        marcas, cargado = leer_propiedad(lector, "Telemetry.PitSvFlags"), leer_propiedad(lector, "Telemetry.PitSvFuel")
        if marcas is None:
            return
        marcas = int(marcas)
        if deseo.get("gomas") and marcas & 0xF != sum(1 << (c - 3) for c in self.CASILLAS[deseo["gomas"]]):
            raise RuntimeError("iRacing no ha aceptado el cambio de gomas. Míralo en su menú.")
        if litros is not None and (bool(marcas & 0x10) != (litros > 0) or litros > 0 and cargado is not None and abs(cargado - max(1, round(litros))) > 1.5):
            raise RuntimeError("iRacing no ha aceptado la gasolina. Míralo en su menú.")


class LeMansUltimate:
    """Su menú de boxes se lee y se escribe entero por la dirección local del propio juego."""
    BASE = "http://127.0.0.1:6397/rest/garage/PitMenu/"
    LADOS = {"delanteras": ("FL", "FR"), "traseras": ("RL", "RR"), "todas": ("FL", "FR", "RL", "RR"), "ninguna": ()}

    def _pedir(self, ruta, cuerpo=None):
        peticion = urllib.request.Request(self.BASE + ruta, method="GET" if cuerpo is None else "POST", headers={"Content-Type": "application/json"},
                                          data=None if cuerpo is None else json.dumps(cuerpo).encode("utf-8"))
        abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with abridor.open(peticion, timeout=3) as r:
            texto = r.read()
        return json.loads(texto) if texto.strip() else None

    @staticmethod
    def _cifra(texto):
        m = re.search(r"-?\d+(?:[.,]\d+)?", texto)
        return float(m[0].replace(",", ".")) if m else None

    @classmethod
    def _litros(cls, texto):
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*(l|gal)\b|(\d+(?:[.,]\d+)?)l/", texto, re.I)
        if not m:
            return None
        return float((m[1] or m[3]).replace(",", ".")) * (3.785 if (m[2] or "").lower() == "gal" else 1)

    @classmethod
    def preparar(cls, menu, deseo, hay):
        menu = json.loads(json.dumps(menu))
        filas = {f["name"]: f for f in menu}
        litros = deseo.get("litros")
        if litros is not None:
            quiero = hay + litros   # el menú habla de lo que llevas al salir, no de lo que echas
            energia, relacion, gasolina = filas.get("VIRTUAL ENERGY:"), filas.get("FUEL RATIO:"), filas.get("FUEL:")
            por_punto = relacion and cls._cifra(relacion["settings"][relacion["currentSetting"]]["text"])
            if energia and por_punto:
                valores = [cls._cifra(o["text"]) for o in energia["settings"]]
                bastan = [i for i, v in enumerate(valores) if v is not None and v * por_punto >= quiero - 0.5]
                energia["currentSetting"] = bastan[0] if bastan else len(valores) - 1
            elif gasolina:
                valores = [cls._litros(o["text"]) for o in gasolina["settings"]]
                bastan = [(v, i) for i, v in enumerate(valores) if v is not None and v >= quiero - 0.5]
                sirven = [(v, i) for i, v in enumerate(valores) if v is not None]
                if not sirven:
                    raise RuntimeError("No entiendo la gasolina del menú de Le Mans Ultimate.")
                gasolina["currentSetting"] = (min(bastan) if bastan else max(sirven))[1]
            else:
                raise RuntimeError("El menú de Le Mans Ultimate no tiene gasolina.")
        if deseo.get("gomas"):
            cuales = cls.LADOS[deseo["gomas"]]
            for nombre in ["TIRES:"] * (deseo["gomas"] in ("todas", "ninguna")) + [f"{x} TIRE:" for x in cls.LADOS["todas"]]:
                fila = filas.get(nombre)
                if not fila:
                    continue
                if nombre != "TIRES:" and nombre[:2] not in cuales or not cuales:
                    fila["currentSetting"] = 0
                    continue
                nuevas = [i for i, o in enumerate(fila["settings"]) if i > 0 and not o.get("isUsed") and o.get("type") != "Wet" and "invalid" not in o["text"].lower()]
                puesta = fila["settings"][fila["currentSetting"]] if fila["currentSetting"] else None
                # Si ya tenías elegido un compuesto (por ejemplo, de lluvia), se respeta.
                if puesta and not puesta.get("isUsed"):
                    continue
                if not nuevas:
                    raise RuntimeError("No quedan gomas nuevas en Le Mans Ultimate.")
                fila["currentSetting"] = nuevas[0]
        if deseo.get("reparar") is not None and len(filas.get("DAMAGE:", {}).get("settings", [])) > 1:
            filas["DAMAGE:"]["currentSetting"] = len(filas["DAMAGE:"]["settings"]) - 1 if deseo["reparar"] else 0
        return menu

    def poner(self, deseo, lector):
        try:
            antes = self._pedir("receivePitMenu")
            nuevo = self.preparar(antes, deseo, lector.datos["NewData"].get("Fuel") or 0)
            self._pedir("loadPitMenu", nuevo)
            time.sleep(0.4)
            ahora = {f["name"]: f["currentSetting"] for f in self._pedir("receivePitMenu")}
        except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
            raise RuntimeError("No puedo hablar con el menú de boxes de Le Mans Ultimate.") from e
        if any(ahora.get(f["name"]) != f["currentSetting"] for f, a in zip(nuevo, antes) if f["currentSetting"] != a["currentSetting"]):
            raise RuntimeError("Le Mans Ultimate no ha aceptado todos los cambios. Míralo en su menú.")


class AssettoCorsa:
    """A través de la app Spotter IA que va dentro del juego."""

    def __init__(self, reglaje):
        self.reglaje = reglaje

    def poner(self, deseo, lector):
        carpeta = self.reglaje.carpeta
        if not carpeta or not self.reglaje.app():
            raise RuntimeError("No veo la app Spotter IA dentro de Assetto Corsa.")
        quien = f"{time.time():.3f}"
        temporal = carpeta / "parada.tmp"
        temporal.write_text(json.dumps({"id": quien, **{k: v for k, v in deseo.items() if v is not None}}), encoding="utf-8")
        temporal.replace(carpeta / "parada.json")
        fin = time.monotonic() + 6
        while time.monotonic() < fin:
            time.sleep(0.2)
            r = (self.reglaje.app() or {}).get("parada") or {}
            if r.get("id") == quien:
                if r.get("error"):
                    raise RuntimeError(r["error"])
                return
        raise RuntimeError("Assetto Corsa no ha contestado. Mira el menú de boxes.")


class Parada:
    def __init__(self, reglaje, piloto, archivo_modo):
        self.piloto, self.archivo_modo, self.reglaje = piloto, archivo_modo, reglaje
        self.juegos = {"assettocorsa": AssettoCorsa(reglaje), "iracing": IRacing(), "lmu": LeMansUltimate(), "lemansultimate": LeMansUltimate()}
        self.reiniciar()

    def reiniciar(self):
        self.puesta = {}         # lo que hay ahora en el menú del juego
        self.intento = None      # lo último que el plan ha intentado poner, haya salido bien o no
        self.a_mano = False      # el piloto ha pedido algo concreto: el plan ya no lo pisa
        self._dentro = {}
        self._sesion = None

    # --- editar la parada --------------------------------------------------------
    @property
    def automatica(self):
        return ajustes.leer(self.archivo_modo, "ia") == "ia"

    def poner_modo(self, automatica):
        ajustes.guardar(self.archivo_modo, "ia" if automatica else "yo")

    def _juego(self, lector):
        return self.juegos.get(((lector.datos or {}).get("GameName") or "").lower().replace(" ", "")) if lector.jugando() else None

    def disponible(self, lector):
        juego = self._juego(lector)
        if isinstance(juego, AssettoCorsa):
            return self.reglaje.app() is not None
        return juego is not None and (sys.platform == "win32" or not isinstance(juego, IRacing))

    @staticmethod
    def del_plan(plan):
        if not plan or not plan.get("hay_que_parar"):
            return None
        gomas = plan.get("neumaticos", "")
        return {"litros": float(plan.get("repostar") or 0), "gomas": "todas" if "cuatro" in gomas else "delanteras" if "delanteras" in gomas else "ninguna"}

    def poner(self, deseo, lector, a_mano=True):
        """Lo deja puesto en el juego y devuelve lo que hay que decir."""
        deseo = {k: v for k, v in deseo.items() if k in ("litros", "gomas", "reparar") and v is not None}
        if not lector.jugando():
            return "Todavía no estás en pista."
        n = lector.datos["NewData"]
        if deseo.get("litros"):
            # Se puede pedir más de lo que cabe ahora, porque al llegar habrá menos; pero nunca más que el depósito.
            deseo["litros"] = min(deseo["litros"], n.get("MaxFuel") or deseo["litros"])
        juego = self._juego(lector)
        if isinstance(juego, AssettoCorsa) and deseo.get("gomas") in ("delanteras", "traseras"):
            deseo["gomas"] = "todas"   # Assetto Corsa no cambia solo un eje
        if juego is None:
            self.puesta.update(deseo)
            return f"Apuntado: {contar(deseo)}. En este juego lo tienes que poner tú en el menú."
        try:
            juego.poner(deseo, lector)
        except RuntimeError as e:
            return str(e)
        self.puesta.update(deseo)
        self.a_mano = self.a_mano or a_mano
        return f"Listo: {contar(deseo)}."

    def seguir_plan(self, plan, lector):
        """En automático, mantiene el menú del juego al día con el plan. Devuelve la frase solo la primera vez."""
        deseo = self.del_plan(plan)
        if not deseo or not self.automatica or self.a_mano or not self.disponible(lector):
            return None
        previo = self.intento
        if previo and previo["gomas"] == deseo["gomas"] and abs(previo["litros"] - deseo["litros"]) < 2:
            return None
        primera, self.intento = previo is None, dict(deseo)
        texto = self.poner(deseo, lector, a_mano=False)
        if not texto.startswith("Listo"):
            return texto if primera else None
        return f"Te he dejado puesta la parada: {contar(deseo)}." if primera else None

    def al_entrar(self, lector):
        """Le Mans Ultimate guarda lo que llevarás al salir: se corrige al llegar con la gasolina que queda de verdad."""
        if isinstance(self._juego(lector), LeMansUltimate) and self.puesta.get("litros"):
            self.poner({"litros": self.puesta["litros"]}, lector, a_mano=self.a_mano)

    # --- cuánto se pierde parando ---------------------------------------------------
    def observar(self, lector, ahora):
        """Aprende de cada parada que ve, propia o ajena, cuánto cuesta en este circuito."""
        if lector.datos.get("GameName") == banco.JUEGO:
            return   # lo que pasa en el modo de prueba no enseña nada de un circuito
        n = lector.datos["NewData"]
        sesion = lector.datos.get("SessionId")
        if sesion != self._sesion:
            self.reiniciar()
            self._sesion = sesion
        for o in lector.rivales:
            quien = o.get("Id") or o.get("CarNumber") or o.get("Name")
            boxes, recorrido = o.get("IsCarInPitLane") or o.get("IsCarInPit"), o.get("CurrentLapHighPrecision")
            if o.get("IsPlayer"):
                boxes = n.get("IsInPitLane") or n.get("IsInPit")
            d = self._dentro.get(quien)
            if boxes and d is None:
                self._dentro[quien] = {"desde": ahora, "en": recorrido, "parado": 0.0, "antes": ahora, "hay": n.get("Fuel") or 0}
            elif boxes:
                velocidad = n.get("SpeedKmh") if o.get("IsPlayer") else o.get("Speed")
                if velocidad is not None and velocidad < 3:
                    d["parado"] += ahora - d["antes"]
                d["antes"] = ahora
            elif d is not None:
                del self._dentro[quien]
                ritmo = simhub.segundos(o.get("BestLapTime")) or simhub.segundos(n.get("BestLapTime"))
                if o.get("IsPlayer"):
                    self.puesta, self.intento, self.a_mano = {}, None, False
                if ritmo <= 0 or recorrido is None or d["en"] is None or not 0 <= recorrido - d["en"] < 0.4:
                    continue
                transito = ahora - d["desde"] - d["parado"] - (recorrido - d["en"]) * ritmo
                if 3 < transito < 90 and 0.5 < d["parado"] < 180:
                    self.piloto.anotar_parada(lector.datos.get("GameName"), self._circuito(n), transito, d["parado"], bool(o.get("IsPlayer")))

    @staticmethod
    def _circuito(n):
        return " ".join(x for x in (n.get("TrackName"), n.get("TrackConfig")) if x)

    def perdida(self, lector, deseo):
        """(segundos, si es una estimación sin haber visto paradas aquí)"""
        vistas = self.piloto.paradas_vistas(lector.datos.get("GameName"), self._circuito(lector.datos["NewData"]))
        tiempos = {**SERVICIO, **((self.reglaje.app() or {}).get("boxes") or {})}
        servicio = (tiempos["gomas"] if deseo.get("gomas", "ninguna") != "ninguna" else 0) + tiempos["litro"] * (deseo.get("litros") or 0)
        return (statistics.median(vistas) if vistas else TRANSITO) + servicio, not vistas

    def puesto_al_salir(self, lector, deseo):
        yo = next((o for o in lector.rivales if o.get("IsPlayer")), None)
        n = lector.datos["NewData"]
        ritmo = simhub.segundos(n.get("LastLapTime")) or simhub.segundos(n.get("BestLapTime"))
        if not yo or not yo.get("Position") or ritmo <= 0:
            return None
        pierdo, estimado = self.perdida(lector, deseo)
        huecos = []
        for o in lector.rivales:
            if o.get("IsPlayer") or not o.get("Position") or not o.get("IsConnected", True):
                continue
            a, b = yo.get("CurrentLapHighPrecision"), o.get("CurrentLapHighPrecision")
            hueco = (a - b) * ritmo if a is not None and b is not None else o.get("GaptoPlayer")
            if hueco is not None:
                huecos.append((hueco - pierdo, o))   # negativo: saldría por delante de mí
        delante = [x for x in huecos if x[0] < 0]
        clase = [x for x in delante if x[1].get("CarClass") == yo.get("CarClass")]
        return {"puesto": len(delante) + 1, "puesto_clase": len(clase) + 1, "clases": any(o.get("CarClass") != yo.get("CarClass") for _, o in huecos),
                "delante": max(delante, key=lambda x: x[0], default=None), "detras": min((x for x in huecos if x[0] >= 0), key=lambda x: x[0], default=None),
                "pierdo": pierdo, "estimado": estimado}

    def frase_puesto(self, lector, plan):
        if not lector.jugando() or not lector.rivales:
            return "No me llegan datos de los rivales, así que no te lo puedo calcular."
        litros = self.puesta.get("litros")
        if litros is None:
            litros = (self.del_plan(plan) or {}).get("litros", 0)
        casos = [(t, self.puesto_al_salir(lector, {"gomas": g, "litros": litros})) for g, t in (("todas", "con gomas"), ("ninguna", "sin gomas" if litros else "solo pasando"))]
        if not casos[0][1]:
            return "Dame una vuelta completa y te lo digo."
        de = lambda r: f"{r['puesto_clase']} de tu clase" if r["clases"] else str(r["puesto"])
        (_, con), (t, sin) = casos
        texto = f"Si entras ahora{f' y cargas {simhub_numero(litros)} litros' if litros else ''}, "
        texto += f"sales el {de(con)}, cambies gomas o no." if de(con) == de(sin) else f"con gomas sales el {de(con)}; {t}, el {de(sin)}."
        cerca = con["detras"]
        if cerca and cerca[0] < 3:
            texto += f" Con gomas tendrías a {cerca[1].get('Name')} pegado detrás."
        return texto + (" Es aproximado: aún no he visto ninguna parada en este circuito." if con["estimado"] else "")

    def estado(self, lector):
        return {"disponible": self.disponible(lector), "falta_app": isinstance(self._juego(lector), AssettoCorsa) and self.reglaje.app() is None, "automatica": self.automatica, "puesta": contar(self.puesta) if self.puesta else "", "a_mano": self.a_mano}
