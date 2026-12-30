"""La calculadora de combustible: cuánta gasolina y cuánta energía hacen falta para una carrera, en cuántas tandas y con cuánto salir de cada parada.

En Le Mans Ultimate, los Hypercar y los LMGT3 paran por la energía virtual aunque quede gasolina; los demás coches, y los demás juegos, por el depósito.
Se rellena sola: de cada coche y circuito se guarda lo último que se ha medido corriendo."""
import math
import re
import statistics
import time

import ajustes
import lmu
import simhub

DE_SERIE = {"limite": "deposito", "largo": 45, "unidad": "minutos", "vuelta": "", "litros": "", "energia": "", "deposito": "", "margen": 1, "parada": 30, "formacion": True}
UNIDADES = {"minutos": 60, "horas": 3600, "vueltas": 0}
RESERVA = 0.5            # vueltas de más con las que se sale de una parada intermedia, por si se alarga
MUCHO = 0.15             # ahorrar más de esto por vuelta cuesta más tiempo que parar
GUARDA = 40              # coches y circuitos que se recuerdan
_c = lambda x: math.ceil(x - 1e-6)
_f = lambda x: math.floor(x + 1e-6)


def numero(x, nombre, minimo, maximo, vacio=None):
    if x is None or str(x).strip() == "":
        if vacio is not None:
            return vacio
        raise ValueError(f"Falta un dato: {nombre}.")
    try:
        v = float(str(x).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"No entiendo este dato: {nombre}.") from None
    if not minimo <= v <= maximo:       # también se queda fuera lo que no es un número
        raise ValueError(f"Este dato no puede ser: {nombre}.")
    return v


def segundos(texto):
    """«1:47,6» o «107,6» -> segundos."""
    m = re.fullmatch(r"\s*(?:(\d{1,2})[:.' ])?(\d{1,3}(?:[.,]\d+)?)\s*", str(texto or ""))
    if not m:
        raise ValueError("Escribe tu vuelta así: 1:47,6")
    t = int(m[1] or 0) * 60 + float(m[2].replace(",", "."))
    if not 10 <= t <= 1800:
        raise ValueError("Escribe tu vuelta así: 1:47,6")
    return t


def _cabe(vueltas, paradas, tanda, margen):
    """Si con esas paradas se llega. La última tanda guarda el margen."""
    return vueltas > paradas and paradas * _f(tanda) + _f(tanda - margen) >= vueltas


def calcular(d):
    """d: los campos de la pantalla. ValueError con lo que falta, dicho para el piloto."""
    unidad = d.get("unidad") if d.get("unidad") in UNIDADES else "minutos"
    largo = numero(d.get("largo"), "la duración de la carrera", 0.1, 5000)
    vuelta = segundos(d.get("vuelta")) if unidad != "vueltas" or d.get("vuelta") else 0
    margen, formacion = numero(d.get("margen"), "el margen", 0, 10, 0), 1 if d.get("formacion") else 0
    pierde = numero(d.get("parada"), "lo que pierdes al parar", 0, 600, 0)
    por_energia = d.get("limite") == "energia"
    litros = numero(d.get("litros"), "la gasolina por vuelta", 0.05, 100)
    energia = numero(d.get("energia"), "la energía por vuelta", 0.1, 100) if por_energia else None
    deposito = numero(d.get("deposito"), "el depósito", 1, 1000, 0 if por_energia else None)
    tanda = min(100 / energia if por_energia else 1e9, deposito / litros if deposito else 1e9)
    if _f(tanda - margen) < 1:
        raise ValueError("Con esos datos no da ni para una vuelta con su margen.")

    def carrera_con(paradas):
        """Vueltas que salen. En las de tiempo, lo que se está parado no se corre; y la vuelta empezada antes del cero se acaba."""
        return _c(largo) if unidad == "vueltas" else max(1, _c((largo * UNIDADES[unidad] - paradas * pierde) / vuelta))

    paradas = next((k for k in range(200) if _cabe(carrera_con(k) + formacion, k, tanda, margen)), None)
    if paradas is None:
        raise ValueError("Con esos datos salen demasiadas paradas. Revísalos.")
    vueltas = carrera_con(paradas)
    todas, llena, ultima = vueltas + formacion, _f(tanda), _f(tanda - margen)
    relacion = math.ceil(litros / energia * 100 - 1e-6) / 100 if por_energia else None
    tandas, hechas, quedaba = [], 0, 0.0
    for i in range(paradas + 1):
        faltan, quedan = todas - hechas, paradas + 1 - i
        # A partes iguales, pero sin dejar para el final más de lo que cabe.
        n = faltan if quedan == 1 else min(llena, max(faltan - (quedan - 2) * llena - ultima, _f(faltan / quedan + 0.5)))
        lleva = min(tanda, n + (margen if quedan == 1 else RESERVA))
        t = {"desde": max(1, hechas - formacion + 1), "hasta": hechas + n - formacion, "vueltas": n - (formacion if not i else 0)}
        if por_energia:
            t["energia"] = min(100, _c(lleva * energia))
            t["litros"] = _c(t["energia"] * relacion) if not deposito else min(_f(deposito), _c(t["energia"] * relacion))
        else:
            t["litros"] = min(_f(deposito), _c(lleva * litros))
        if i:
            t["echar"] = max(0, _c(t["litros"] - quedaba))
            # La ventana: ni tan pronto que luego no se llegue, ni tan tarde que se acabe antes.
            t["ventana"] = [max(1, todas - (quedan - 1) * llena - ultima - formacion), min(vueltas - 1, i * llena - formacion)]
        quedaba = max(0.0, t["litros"] - n * litros)
        tandas.append(t)
        hechas += n
    r = {"vueltas": vueltas, "litros": _c((todas + margen) * litros), "energia": _c((todas + margen) * energia) if por_energia else None, "por_tanda": llena, "manda": "energia" if por_energia and 100 / energia <= tanda + 1e-9 else "deposito",
         "paradas": paradas, "tandas": tandas, "relacion": relacion, "ahorro": None}
    if paradas:
        otras = carrera_con(paradas - 1) + formacion
        pasos = sorted({x for i in range(llena, otras + 2) for x in (i, i + margen % 1)})
        hace_falta = next((x for x in pasos if x >= tanda - 1e-9 and _cabe(otras, paradas - 1, x, margen)), None)
        if hace_falta:
            k = tanda / hace_falta
            r["ahorro"] = {"menos": max(1, _c((1 - k) * 100)), "energia": _f(energia * k * 100) / 100 if por_energia else None, "litros": _f(litros * k * 100) / 100, "vale": 1 - k <= MUCHO}
    return r


# --- lo que ya se sabe de cada coche y circuito -------------------------------------------------------------
class Memoria:
    def __init__(self, archivo):
        self.archivo = archivo
        d = ajustes.leer_json(archivo, {}, dict)
        self.sitios = {k: v for k, v in (d.get("sitios") or {}).items() if isinstance(v, dict) and v.get("litros")} if isinstance(d.get("sitios"), dict) else {}
        self.ultimo = {**DE_SERIE, **{k: v for k, v in (d.get("ultimo") or {}).items() if k in DE_SERIE}} if isinstance(d.get("ultimo"), dict) else dict(DE_SERIE)
        self.actual, self._mirado, self._vueltas = "", 0.0, None

    def _guardar(self):
        ajustes.guardar_json(self.archivo, {"sitios": self.sitios, "ultimo": self.ultimo})

    def apuntar(self, d):
        """Los campos tal y como los ha dejado el piloto."""
        nuevo = {k: d.get(k, v) for k, v in self.ultimo.items()}
        if nuevo != self.ultimo:
            self.ultimo = nuevo
            self._guardar()

    def aprender(self, lector, carrera, ahora, parada=None):
        """Al acabar cada vuelta: lo que gasta, lo que tarda y lo que cabe."""
        if ahora - self._mirado < 1:
            return
        self._mirado = ahora
        if not lector.jugando() or lector.banco or lector.rally:
            self.actual = "" if not lector.jugando() else self.actual
            return
        g, n = lector.datos, lector.datos["NewData"]
        coche, circuito = n.get("CarModel") or "", " ".join(x for x in (n.get("TrackName"), n.get("TrackConfig")) if x)
        if not coche or not circuito:
            return
        agua = bool(getattr(getattr(lector, "clima", None), "mojada", False))
        clave = "|".join((g.get("GameName") or "", coche, circuito, "agua" if agua else ""))
        self.actual = clave if clave in self.sitios else ""
        firma = (g.get("SessionId"), len(carrera.vueltas))
        if firma == self._vueltas:
            return
        self._vueltas = firma
        tiempos = [t for t, v in ((simhub.segundos(v["tiempo"]), v) for v in carrera.vueltas) if t > 0 and not v["boxes"]]
        gasto = carrera.consumo(lector)
        if len(tiempos) < 2 or not gasto or gasto <= 0:
            return
        normales = [t for t in tiempos if t <= 1.07 * min(tiempos)]
        mas = getattr(lector, "mas", None) if lmu.es(g.get("GameName")) else None
        self.sitios.pop(clave, None)
        self.sitios[clave] = {"nombre": f"{coche} · {circuito}", "agua": agua, "hora": time.time(), "vuelta": round(statistics.median(normales[-10:]), 2), "litros": round(gasto, 2), "deposito": round(n.get("MaxFuel") or 0, 1) or None,
                              "energia": round(mas.por_vuelta, 2) if mas is not None and mas.queda is not None and mas.por_vuelta else None, "unidad": "gal" if "Gal" in str(n.get("FuelUnit")) else "L", "parada": round(parada()) if parada else None}
        while len(self.sitios) > GUARDA:
            del self.sitios[next(iter(self.sitios))]
        self.actual = clave
        self._guardar()

    def estado(self):
        lista = [{"id": k, **{c: v.get(c) for c in ("nombre", "agua", "vuelta", "litros", "energia", "deposito", "unidad", "parada")}} for k, v in reversed(self.sitios.items())]
        return {"sitios": lista, "actual": self.actual, "ultimo": self.ultimo}

    def con_lo_medido(self, largo, unidad):
        """Los campos para ese largo con lo que se sabe de aquí, o None."""
        s = self.sitios.get(self.actual)
        if not s:
            return None
        return {**self.ultimo, "largo": largo, "unidad": unidad, "limite": "energia" if s["energia"] else "deposito", "vuelta": str(s["vuelta"]), "litros": s["litros"], "energia": s["energia"], "deposito": s["deposito"],
                "parada": s["parada"] or self.ultimo["parada"]}


# --- preguntándoselo por radio --------------------------------------------------------------------------------
DE_ESO = re.compile(r"gasolina|combust|litros?|energ|fuel|litres?|liters?|essence|carburant|benzina|carburante|sprit|kraftstoff|gas[oó]leo|cargo\b|cargar", re.I)
CUANTO = re.compile(r"(?:(\d+(?:[.,]\d+)?)|\b(una?|media|one|an|half an|uma|meia|une|un'|un|mezz'|mezza|einer?|eine halbe|dos|two|duas|deux|due|zwei|tres|three|três|trois|tre|drei)\b)\s*(minut\w*|horas?|hours?|heures?|or[ae]\b|stunden?|vueltas?|laps?|voltas?|tours?|giri|giro|runden?)(\s+y\s+media|\s+and\s+a\s+half|\s+e\s+meia|\s+et\s+demie|\s+e\s+mezza)?", re.I)
PALABRA = {"media": 0.5, "half an": 0.5, "meia": 0.5, "mezz'": 0.5, "mezza": 0.5, "eine halbe": 0.5, **dict.fromkeys(("dos", "two", "duas", "deux", "due", "zwei"), 2), **dict.fromkeys(("tres", "three", "três", "trois", "tre", "drei"), 3)}


def lo_pide(texto):
    """(cuánto, unidad) si pregunta por el combustible de una carrera entera."""
    texto = texto or ""
    m = CUANTO.search(texto)
    if not m or not DE_ESO.search(texto):
        return None
    cuanto = float(m[1].replace(",", ".")) if m[1] else PALABRA.get(m[2].lower(), 1)
    que = m[3].lower()
    unidad = "minutos" if que.startswith("minut") else "horas" if re.match(r"hora|hour|heure|or[ae]|stund", que) else "vueltas"
    return (cuanto + (0.5 if m[4] else 0), unidad) if cuanto else None


def en_palabras(d, r):
    """La respuesta por radio."""
    coma = lambda x: f"{x:g}".replace(".", ",")
    nombre = {"minutos": "minutos", "horas": "horas" if d["largo"] != 1 else "hora", "vueltas": "vueltas"}[d["unidad"]]
    partes = [] if d["unidad"] == "vueltas" else [f"Para {coma(d['largo'])} {nombre} salen {r['vueltas']} vueltas."]
    partes.append(f"En total, {r['litros']} litros y el {r['energia']} por ciento de energía, con su margen." if r["energia"] else f"En total, {r['litros']} litros, con su margen.")
    t = r["tandas"][0]
    partes.append(f"Sal con el {t['energia']} por ciento de energía y {t['litros']} litros." if r["energia"] else f"Sal con {t['litros']} litros.")
    if not r["paradas"]:
        partes.append("No hace falta parar.")
    else:
        a, b = r["tandas"][1]["ventana"]
        partes.append(f"Una parada, entre la vuelta {a} y la {b}." if r["paradas"] == 1 else f"{r['paradas']} paradas: la primera, entre la vuelta {a} y la {b}.")
    return " ".join(partes)
