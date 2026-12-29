"""Modo inmersión: pedirlo todo por la radio, sin tocar menús. «Prepárame el coche para clasificar, comprueba los sistemas, ponme el dashboard de carrera y avísame cuando pueda salir».

Cada cosa se hace si el juego deja; si no, se dice qué tiene que hacer el piloto. Nada se da por hecho sin comprobarlo."""
import json
import math
import re
import time

import ajustes
from rapidas import coma

MARCA = re.compile(r"PREPARAR:\s*(\{.*?\})", re.S)
SALIDA = 0.03            # en qué punto de la vuelta se suele salir de boxes, hasta haberlo visto en ese circuito
TARDA = 13               # segundos desde que se le dice hasta que está en pista
ESPERA_MAXIMA = 150
VUELTAS_DE_CLASIFICACION = 3   # salir, la buena y volver
PARA_LA_IA = """
PREPARAR. Si te pide preparar el coche para clasificación o carrera, comprobar los sistemas, cambiar la página del dashboard o que le avises cuando pueda salir, contesta con una
frase muy corta y añade una última línea: PREPARAR: {"coche": "clasificacion" o "carrera", "sistemas": true, "dashboard": "nombre de la página", "avisar": true, "mejor_reglaje": true}. "mejor_reglaje" es ponerle el reglaje que mejor le ha ido en este circuito, de los que ya ha probado. Pon solo lo que haya pedido. Lo hace el programa
y lo cuenta él: no digas que ya está hecho. Preparar el coche es solo la gasolina; si pide reglaje, eso es lo de SINTOMAS.
"""
TIPOS = {"clasificacion": r"clasific|qualy|quali|vuelta r[aá]pida", "carrera": r"carrera|race"}


def entender(texto, paginas=()):
    """Lo que pide, sin esperar a la IA. None si no está claro. paginas: los nombres de las páginas del dashboard."""
    t = " ".join(texto.lower().split())
    r = {}
    trozos = re.split(r"[,.;]| y (?=pon|av[ií]s|comprueb|revis|prep|c[aá]mbi)", t)
    for x in trozos:
        if re.search(r"\bprep[aá]ra\w*\b.*\b(coche|clasific|qual|carrera|gasolina)", x) and not re.search(r"reglaje|set ?up|parada", x):
            r["coche"] = next((k for k, p in TIPOS.items() if re.search(p, x)), None)
            if not r["coche"]:
                del r["coche"]
        elif re.search(r"\b(comprueb|revis|chequ)\w*\b.*\b(sistemas|(el|mi) coche(?! de)|todo)\b|\bmira\b.*\bsistemas\b", x):
            r["sistemas"] = True
        elif re.search(r"\b(pon\w*|c[aá]mbi\w*|quiero|ens[eé]ñ\w*|saca\w*)\b.*\b(dashboard|dash|pantalla|p[aá]gina|tablero)\b", x):
            cual = next((p for p in sorted(paginas, key=len, reverse=True) if p.lower() in x), None)
            if cual:
                r["dashboard"] = cual
        elif re.search(r"\bav[ií]s\w*\b.*\b(salir|salgo|salga|salimos|pista libre|hueco)\b", x):
            r["avisar"] = True
    return r or None


def separar(texto):
    """De lo que contesta la IA: (lo que se dice, lo que hay que hacer)."""
    m = MARCA.search(texto)
    if not m:
        return texto, None
    try:
        d = json.loads(m.group(1))
    except ValueError:
        d = {}
    r = {}
    if d.get("coche") in TIPOS:
        r["coche"] = d["coche"]
    if isinstance(d.get("dashboard"), str) and d["dashboard"].strip():
        r["dashboard"] = d["dashboard"].strip()[:40]
    r.update({k: True for k in ("sistemas", "avisar", "mejor_reglaje") if d.get(k) is True})
    return (texto[:m.start()] + texto[m.end():]).strip(), r or None


def litros_para(cual, lector, consumo, plan=None):
    """(litros, por qué no se sabe)."""
    n = lector.datos["NewData"]
    tanque = n.get("MaxFuel") or 0
    if not consumo:
        return None, "Aún no sé cuánto gasta este coche. Da un par de vueltas y te digo la gasolina."
    if cual == "clasificacion":
        litros = VUELTAS_DE_CLASIFICACION * consumo + 0.7 * consumo
    else:
        distancia = lector.distancia_restante() if "race" in (n.get("SessionTypeName") or "").lower() else None
        if not distancia:
            return None, "Para la gasolina de carrera necesito saber cuántas vueltas son, y eso el juego no me lo da hasta que empieza la sesión de carrera."
        litros = distancia * consumo + 0.7 * consumo
    return math.ceil(min(litros, tanque) if tanque > 0 else litros), ""


def sistemas(lector, fiable, app=None):
    """El repaso antes de salir: primero lo que está mal, y en una frase lo que está bien. Lo que el juego no da, se dice."""
    n, mal, bien = lector.datos["NewData"], [], []
    fahrenheit = n.get("TemperatureUnit") == "Fahrenheit"
    hay = n.get("Fuel") or 0
    if fiable.vale("gasolina") and hay > 0:
        justa = lector.consumo and hay < 2 * lector.consumo
        (mal if justa else bien).append(f"solo quedan {coma(hay)} litros" if justa else f"{coma(hay)} litros de gasolina")
    gomas = [n.get("TyreWear" + r) or 0 for r in ("FrontLeft", "FrontRight", "RearLeft", "RearRight")]
    if fiable.vale("desgaste") and all(gomas):
        (mal if min(gomas) < 40 else bien).append(f"las gomas están al {round(min(gomas))} por ciento" if min(gomas) < 40 else f"gomas al {round(min(gomas))} por ciento")
    presiones = [n.get("TyrePressure" + r) or 0 for r in ("FrontLeft", "FrontRight", "RearLeft", "RearRight")]
    if fiable.vale("presion") and all(presiones):
        dispar = max(abs(presiones[0] - presiones[1]) / max(presiones[:2]), abs(presiones[2] - presiones[3]) / max(presiones[2:]))
        (mal if dispar > 0.15 else bien).append("hay una rueda con mucha menos presión que su pareja" if dispar > 0.15 else "presiones parejas")
    agua = n.get("WaterTemperature") or 0
    agua = (agua - 32) / 1.8 if fahrenheit else agua
    if fiable.vale("agua") and agua > 1:
        (mal if agua > 112 else bien).append(f"el motor está a {round(agua)} grados" if agua > 112 else f"motor a {round(agua)} grados")
    danos = lector._danos(lector.datos, n)
    if danos == "ninguno":
        bien.append("sin daños")
    elif isinstance(danos, dict):
        mal.append("el coche tiene daños")
    faltan = [q for k, q in (("gasolina", "la gasolina"), ("desgaste", "las gomas"), ("agua", "el motor")) if fiable.como(k) in ("no", "tirones")]
    texto = ("Ojo: " + ", ".join(mal) + ". ") if mal else ""
    texto += ("Lo demás, bien: " if mal else "Todo bien: ") + ", ".join(bien) + "." if bien else "" if mal else "Este juego no me da casi nada para comprobar."
    if faltan and bien:
        texto += f" De {', '.join(faltan)} no me llegan datos."
    return texto.strip()


class Salida:
    """Cuándo salir de boxes sin encontrarse a nadie encima. Aprende en cada circuito por dónde se sale."""

    def __init__(self, archivo):
        self.archivo, self.sitios = archivo, ajustes.leer_json(archivo, {}, dict)
        self.desde, self._boxes, self._dicho = None, False, False

    @staticmethod
    def _clave(lector):
        g, n = lector.datos, lector.datos["NewData"]
        return "|".join(str(x or "") for x in (g.get("GameName"), n.get("TrackName"), n.get("TrackConfig")))

    def mirar(self, lector):
        """En cada lectura: apunta por dónde se sale."""
        n = (lector.datos or {}).get("NewData") or {}
        boxes = bool(n.get("IsInPitLane"))
        if self._boxes and not boxes and lector.jugando() and not lector.rally and 30 < (n.get("SpeedKmh") or 0) and 0 < (lector.posicion or 0) < 0.3:
            clave = self._clave(lector)
            if abs(self.sitios.get(clave, 9) - lector.posicion) > 0.005:
                self.sitios[clave] = round(lector.posicion, 4)
                ajustes.guardar_json(self.archivo, self.sitios)
        self._boxes = boxes

    def empezar(self, ahora):
        self.desde = ahora

    def parar(self):
        self.desde = None

    def hueco(self, lector, ritmo):
        """Si saliendo ahora no viene nadie cerca. None si no se sabe."""
        otros = [o for o in lector.rivales if not o.get("IsPlayer") and o.get("IsConnected", True) and not o.get("IsCarInPitLane") and not o.get("IsCarInPit") and not o.get("IsCarInGarage")]
        otros = [o["CurrentLapHighPrecision"] % 1 for o in otros if isinstance(o.get("CurrentLapHighPrecision"), (int, float))]
        if not otros:
            return True
        if ritmo <= 0:
            return None
        sale = self.sitios.get(self._clave(lector), SALIDA)
        # Segundos que tarda cada uno en llegar a la salida de boxes: que no sea cuando salga él, ni justo detrás.
        return not any(TARDA - 4 <= ((sale - p) % 1) * ritmo <= TARDA + 8 for p in otros)

    def seguir(self, lector, ritmo, ahora, ocupado=False):
        """Qué decir, o "". ocupado: aún se está cambiando algo del coche."""
        if self.desde is None:
            return ""
        if not lector.jugando():
            self.parar()
            return ""
        n = lector.datos["NewData"]
        if not (n.get("IsInPitLane") or n.get("IsInPit")):
            if (n.get("SpeedKmh") or 0) > 30:
                self.parar()
            return ""
        if ocupado and ahora - self.desde < 60:
            return ""
        if n.get("Flag_Black") or n.get("Flag_Checkered"):
            self.parar()
            return "La sesión ha terminado: ya no se puede salir."
        libre = self.hueco(lector, ritmo)
        if libre or libre is None:
            self.parar()
            return "Pista libre. Puedes salir ya." if libre else "Por mí, puedes salir. No sé dónde van los demás, así que mira al incorporarte."
        if ahora - self.desde > ESPERA_MAXIMA:
            self.parar()
            return "No va a haber un hueco mejor. Sal cuando quieras y deja pasar al que venga rápido."
        return ""


PAGINA = {"cual": 0, "hasta": 0.0}


def pedir_pagina(cual, ahora=None):
    """Durante un par de segundos el dashboard solo deja ver esa página: así cambia, y luego se puede seguir pasando a mano."""
    PAGINA.update(cual=cual, hasta=(time.monotonic() if ahora is None else ahora) + 2.5)


def pagina_pedida(ahora=None):
    return PAGINA["cual"] if (time.monotonic() if ahora is None else ahora) < PAGINA["hasta"] else 0
