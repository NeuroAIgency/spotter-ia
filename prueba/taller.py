"""El taller: decide qué tocarle al coche. Aquí no hay IA: son reglas de ingeniería de pista, siempre las mismas,
con pasos pequeños y sin tocar nada cuyo sentido no se conozca con seguridad."""
import math
import re

FASES = ("entrada", "medio", "salida")
CURVAS = ("lentas", "medias", "rápidas")
CELDAS = [(f, c) for f in FASES for c in CURVAS]
EN_FASE = {"entrada": "al entrar", "medio": "en mitad de curva", "salida": "al salir"}

# Cuánto pesa cada tipo de ajuste según la velocidad de la curva.
MECANICO = {"lentas": 1.0, "medias": 0.8, "rápidas": 0.45}
AERO = {"lentas": 0.1, "medias": 0.5, "rápidas": 1.0}
FRENADA = {"lentas": 1.0, "medias": 1.0, "rápidas": 0.8}
ALTURA = {"lentas": 0.6, "medias": 0.7, "rápidas": 0.8}

CORREGIR = 0.75      # se busca quitar tres cuartos del problema: pasarse es peor que quedarse corto
TRAMO = 0.15         # parte del recorrido de un ajuste que se mueve, como mucho, en una propuesta
TRAMOS = {"CAMBER": 0.07, "ROD_LENGTH": 0.08, "FRONT_BIAS": 0.1}   # estos se notan mucho: pasos más cortos
MUY_LEJOS = {"FRONT_BIAS": ("%", 3.0), "CAMBER": ("°", 0.8)}   # como mucho, 3 puntos de reparto y 0,8 grados de caída desde el reglaje de partida
SIN_MEDIR = 0.35     # lo que cuenta estropear una curva de la que no se sabe nada, frente a una que se sabe que va bien
LEJOS = 0.35         # parte del recorrido que puede alejarse del reglaje del que partió el piloto
MINIMO = 0.02        # mejora mínima para que un clic más merezca la pena
NUEVO = 0.05         # lo que cuesta tocar un ajuste más: mejor pocos cambios que muchos
PROBADO = 0.08       # si ya se movió hacia ahí y el problema sigue, antes otra cosa


class Palanca:
    """Un ajuste del coche y lo que pasa al SUBIR su número: positivo, el coche gira más; negativo, subvira más."""

    def __init__(self, familia, eje, nombre, efecto, peso, coste, sube, baja):
        self.familia, self.eje, self.nombre, self.coste, self.sube, self.baja = familia, eje, nombre, coste, sube, baja
        self.clave = (familia, eje)
        self.e = {(f, c): efecto.get(f, 0.0) * peso[c] for f, c in CELDAS}


def _p(familia, eje, nombre, coste, peso, sube, baja, **efecto):
    return Palanca(familia, eje, nombre, efecto, peso, coste, sube, baja)


# No están la convergencia (su signo cambia de un coche a otro), la extensión delantera (las guías se contradicen sobre lo que hace al
# salir) ni las marchas: no se tocan solas.
PALANCAS = (
    _p("FRONT_BIAS", "", "reparto de frenada", 1, FRENADA, "más adelante", "más atrás", entrada=-0.9),
    _p("DIFF_COAST", "", "diferencial en retención", 1, FRENADA, "más bloqueo", "menos bloqueo", entrada=-0.7),
    _p("WING", "detrás", "alerón trasero", 1, AERO, "más carga", "menos carga", entrada=-0.8, medio=-1.0, salida=-0.7),
    _p("WING", "delante", "alerón delantero", 1, AERO, "más carga", "menos carga", entrada=0.7, medio=1.0, salida=0.5),
    _p("ARB", "delante", "barra estabilizadora delantera", 1.3, MECANICO, "más dura", "más blanda", entrada=-0.4, medio=-1.0, salida=-0.4),
    _p("ARB", "detrás", "barra estabilizadora trasera", 1.3, MECANICO, "más dura", "más blanda", entrada=0.4, medio=1.0, salida=0.6),
    _p("SPRING_RATE", "delante", "muelle delante", 2, MECANICO, "más duro", "más blando", entrada=-0.3, medio=-0.7, salida=-0.2),
    _p("SPRING_RATE", "detrás", "muelle detrás", 2, MECANICO, "más duro", "más blando", entrada=0.2, medio=0.7, salida=0.6),
    _p("CAMBER", "delante", "caída delante", 2, MECANICO, "menos caída negativa", "más caída negativa", entrada=-0.2, medio=-0.6),
    _p("CAMBER", "detrás", "caída detrás", 2, MECANICO, "menos caída negativa", "más caída negativa", medio=0.5, salida=0.3),
    _p("ROD_LENGTH", "delante", "altura delante", 3, ALTURA, "más alta", "más baja", entrada=-0.2, medio=-0.5),
    _p("ROD_LENGTH", "detrás", "altura detrás", 3, ALTURA, "más alta", "más baja", medio=0.5, salida=0.2),
    _p("DIFF_PRELOAD", "", "precarga del diferencial", 3, FRENADA, "más precarga", "menos precarga", entrada=-0.3, medio=-0.2),
    _p("DAMP_BUMP", "delante", "amortiguador en compresión delante", 4, MECANICO, "más duro", "más blando", entrada=-0.4),
    _p("DAMP_REBOUND", "detrás", "amortiguador en extensión detrás", 4, MECANICO, "más duro", "más blando", entrada=0.4),
    _p("DAMP_BUMP", "detrás", "amortiguador en compresión detrás", 4, MECANICO, "más duro", "más blando", salida=0.4),
)
POR_CLAVE = {p.clave: p for p in PALANCAS}
# Ajustes que no mueven el equilibrio y solo se tocan por un motivo concreto.
OTRAS = {("DIFF_POWER", ""): ("diferencial en aceleración", "más bloqueo", "menos bloqueo"),
         ("PRESSURE", "delante"): ("presión delante", "más presión", "menos presión"), ("PRESSURE", "detrás"): ("presión detrás", "más presión", "menos presión"),
         ("DAMP_FAST_BUMP", "delante"): ("amortiguador rápido en compresión delante", "más duro", "más blando"),
         ("DAMP_FAST_BUMP", "detrás"): ("amortiguador rápido en compresión detrás", "más duro", "más blando"),
         ("DAMP_FAST_REBOUND", "delante"): ("amortiguador rápido en extensión delante", "más duro", "más blando"),
         ("DAMP_FAST_REBOUND", "detrás"): ("amortiguador rápido en extensión detrás", "más duro", "más blando"),
         ("DAMP_REBOUND", "delante"): ("amortiguador en extensión delante", "más duro", "más blando"),
         ("BRAKE_POWER_MULT", ""): ("potencia de frenada", "más potencia", "menos potencia")}
NOMBRE = {**{p.clave: (p.nombre, p.sube, p.baja) for p in PALANCAS}, **OTRAS}

# Lo que puede pedir el piloto con sus palabras. "más" sube el número, salvo en la caída, donde significa más caída negativa.
PIEZAS = {"alerón": "WING", "barra": "ARB", "muelle": "SPRING_RATE", "altura": "ROD_LENGTH", "caída": "CAMBER", "presión": "PRESSURE",
          "reparto de frenada": "FRONT_BIAS", "diferencial en aceleración": "DIFF_POWER", "diferencial en retención": "DIFF_COAST",
          "amortiguador en compresión": "DAMP_BUMP", "amortiguador en extensión": "DAMP_REBOUND"}
QUEJAS = ("subvira", "sobrevira", "pianos", "toca_suelo", "falta_punta", "falta_apoyo", "bloquea_delante", "bloquea_detras", "pedido")


def eje_del_aleron(etiqueta):
    """El número del alerón no dice cuál es: cambia con cada coche. Solo vale el nombre que le pone el juego."""
    t = (etiqueta or "").lower()
    return "delante" if re.search(r"front|delant|splitter|canard", t) else "detrás" if re.search(r"rear|tras|gurney", t) else ""


def fuerza(grados):
    """De los grados medidos a cuánto hay que corregir: positivo pide más giro (subvira), negativo pide menos (sobrevira)."""
    if grados >= 2:
        return min(3.0, 1 + (grados - 2) / 2.5)
    if grados <= -0.8:
        return -min(3.0, 1 + (-grados - 0.8) / 1.7)
    return 0.0


def inclinacion(grados):
    """Hacia dónde tira una curva que todavía se da por buena, en la misma escala: 1 sería ya un problema."""
    return grados / 2 if grados > 0 else grados / 0.8


def validar(sintomas):
    """Se queda con lo que la IA ha escrito bien. Lo demás se ignora: no decide nada por su cuenta."""
    buenos = []
    for s in sintomas if isinstance(sintomas, list) else []:
        if not isinstance(s, dict) or s.get("que") not in QUEJAS:
            continue
        cuanto = s.get("cuanto")
        limpio = {"que": s["que"], "cuanto": max(1, min(3, round(cuanto))) if isinstance(cuanto, (int, float)) and not isinstance(cuanto, bool) else 2,
                  "fase": s.get("fase") if s.get("fase") in FASES else "todas", "curvas": s.get("curvas") if s.get("curvas") in CURVAS else "todas"}
        if s["que"] == "pedido":
            if s.get("pieza") not in PIEZAS or s.get("sentido") not in ("más", "menos"):
                continue
            limpio.update(pieza=s["pieza"], sentido=s["sentido"], eje=s.get("eje") if s.get("eje") in ("delante", "detrás") else "")
        buenos.append(limpio)
    return buenos[:12]


class Coche:
    """Los ajustes que este coche deja tocar, con sus límites. Sin lista (otros juegos) se supone que tiene de todo."""

    def __init__(self, ajustes, base=None):
        self.hay, self.base = ajustes is not None, base or {}
        self.por_nombre = {a["name"]: a for a in ajustes or []}
        alerones = [a for a in ajustes or [] if a["name"].startswith("WING")]
        self.alerones = {eje_del_aleron(a.get("label")): a["name"] for a in alerones if eje_del_aleron(a.get("label"))}
        if len(alerones) == 1 and not self.alerones:
            self.alerones["detrás"] = alerones[0]["name"]  # un solo alerón es casi siempre el trasero

    def nombre(self, clave):
        familia, eje = clave
        if familia == "WING":
            return self.alerones.get(eje)
        if familia == "ARB":
            return {"delante": "ARB_FRONT", "detrás": "ARB_REAR"}[eje]
        return f"{familia}_{'LF' if eje == 'delante' else 'LR'}" if eje else familia

    def ajuste(self, clave):
        a = self.por_nombre.get(self.nombre(clave) or "")
        if a and clave[0] == "CAMBER" and not (a["max"] <= 0 or a["value"] < 0):
            return None  # si la caída no se escribe en negativo, no se sabe hacia dónde va
        return a

    def tope(self, clave):
        """Pasos que se pueden dar de una vez con este ajuste."""
        if not self.hay:
            return 2
        a = self.ajuste(clave)
        return max(1, round(TRAMOS.get(clave[0], TRAMO) * (a["max"] - a["min"]) / a["step"])) if a else 0

    def caben(self, clave, sentido, pasos, pedido=False):
        """Pasos que de verdad se pueden dar hacia ese lado sin salirse del coche ni alejarse demasiado del reglaje de partida."""
        if not self.hay:
            return pasos
        a = self.ajuste(clave)
        if not a:
            return 0
        minimo, maximo = a["min"], a["max"]
        if not pedido:
            margen, base = max(a["step"], LEJOS * (a["max"] - a["min"])), self.base.get(a["name"], a["value"])
            if clave[0] in MUY_LEJOS and a.get("units") == MUY_LEJOS[clave[0]][0] and a.get("mult"):
                # Con estos, alejarse mucho es peligroso: el límite va en sus unidades, no en parte del recorrido.
                margen = min(margen, max(a["step"], MUY_LEJOS[clave[0]][1] / abs(a["mult"])))
            minimo, maximo = max(minimo, base - margen), min(maximo, base + margen)
        libre = (maximo - a["value"]) if sentido > 0 else (a["value"] - minimo)
        return max(0, min(pasos, math.floor(libre / a["step"] + 1e-6)))


class Propuesta:
    def __init__(self, coche):
        self.coche, self.cambios, self.usadas = coche, [], {}

    def poner(self, clave, sentido, pasos, por, pedido=False):
        """Apunta un cambio. Devuelve los pasos que se han podido dar."""
        if clave in self.usadas or not pasos:
            return 0
        pasos = self.coche.caben(clave, sentido, pasos, pedido)
        if not pasos:
            return 0
        self.usadas[clave] = sentido
        nombre, sube, baja = NOMBRE[clave]
        if self.coche.hay:
            self.cambios.append({"ajuste": self.coche.nombre(clave), "pasos": sentido * pasos, "por": por})
        else:
            self.cambios.append({"ajuste": nombre, "cambio": f"{'un punto' if pasos == 1 else f'{pasos} puntos'} {sube if sentido > 0 else baja}", "por": por})
        return pasos


def necesidades(medido, sintomas, amplio):
    """Cuánto giro falta (positivo) o sobra (negativo) en cada fase y tipo de curva. Lo que dice el piloto manda sobre lo medido."""
    falta = {}
    for celda, grados in (medido or {}).items():
        f = fuerza(grados)
        # Con una queja concreta solo se suman los problemas medidos que sean claros.
        if celda in CELDAS and f and (amplio or abs(f) >= 2):
            falta[celda] = f * 0.8
    for s in sintomas:
        if s["que"] not in ("subvira", "sobrevira"):
            continue
        valor = s["cuanto"] * (1 if s["que"] == "subvira" else -1)
        for f, c in CELDAS:
            if s["fase"] in (f, "todas") and s["curvas"] in (c, "todas"):
                # Dicho en general ("subvira") es menos preciso que con fase y curva: se reparte con menos fuerza.
                concreto = (s["fase"] != "todas") + (s["curvas"] != "todas")
                nuevo, dato = valor * (0.5, 0.7, 1.0)[concreto], fuerza((medido or {}).get((f, c), 0.0))
                # Si lo medido dice lo mismo, se queda en medio: ni se cuenta dos veces ni se exagera.
                falta[f, c] = (nuevo + dato) / 2 if nuevo * dato > 0 else nuevo
    return falta


def describir(celda, valor):
    return f"{'subvira' if valor > 0 else 'sobrevira'} {EN_FASE[celda[0]]} en {celda[1]}"


def _gomas(p, gomas):
    """Caída y presión, con las temperaturas medidas de cada eje. Devuelve los ejes en los que la caída ya está decidida."""
    decididos = set()
    for eje, empieza in (("delante", "delant"), ("detrás", "tras")):
        ruedas = [r for nombre, r in (gomas or {}).items() if nombre.startswith(empieza)]
        if not ruedas:
            continue
        decididos.add(eje)
        dentro = sum(r["interior_menos_exterior"] for r in ruedas) / len(ruedas)
        centro = sum(r["centro_menos_media_de_bordes"] for r in ruedas) / len(ruedas)
        a = p.coche.ajuste(("CAMBER", eje))
        grado = round(1 / (a["step"] * abs(a["mult"]))) if a and a.get("units") == "°" and a["step"] * abs(a["mult"]) > 0 else 4
        if dentro > 13:
            p.poner(("CAMBER", eje), 1, max(1, round(min(0.5, (dentro - 9) / 20) * grado)) if p.coche.hay else 1, f"interior {round(dentro)} grados más caliente")
        elif dentro < 4:
            p.poner(("CAMBER", eje), -1, max(1, round(min(0.5, (8 - dentro) / 20) * grado)) if p.coche.hay else 1, "el interior casi no trabaja más que el exterior")
        if abs(centro) > 3:
            p.poner(("PRESSURE", eje), -1 if centro > 0 else 1, 2 if abs(centro) > 7 else 1, f"centro {round(abs(centro))} grados más {'caliente' if centro > 0 else 'frío'}")
    return decididos


def _equilibrio(p, falta, tira, maximo, sin_caida, anteriores):
    """Elige, de uno en uno, el ajuste que más arregla lo que queda por arreglar, y descuenta su efecto antes de elegir el siguiente."""
    # En las curvas que van bien se cuenta hacia dónde tiran ya, para no acabar de descolocarlas.
    resto = {c: falta[c] * CORREGIR if c in falta else tira.get(c, 0.0) for c in CELDAS}
    peso = {c: 1.0 if c in falta or c in tira else SIN_MEDIR for c in CELDAS}
    # Lo que ya se haya decidido por las gomas también mueve el equilibrio.
    for clave, sentido in p.usadas.items():
        if clave in POR_CLAVE:
            for c in CELDAS:
                resto[c] -= sentido * 0.5 * POR_CLAVE[clave].e[c]
    salida = max((abs(resto[c]) for c in falta if c[0] == "salida"), default=0)
    if salida >= 0.9:
        # Menos bloqueo al acelerar ayuda tanto si empuja de morro como si se va de atrás: la entrega es más progresiva.
        peor = max((c for c in falta if c[0] == "salida"), key=lambda c: abs(resto[c]))
        tope = p.coche.tope(("DIFF_POWER", ""))
        dados = p.poner(("DIFF_POWER", ""), -1, max(1, round(min(1, salida / 2.5) * tope)), describir(peor, resto[peor]))
        if dados:
            for c in CELDAS:
                if c[0] == "salida":
                    resto[c] *= 1 - 0.4 * dados / tope
    # De clic en clic: cada vez se da el paso que más arregla, contando lo que estropea en las demás curvas.
    dados, motivo, hecho = {}, {}, {c: 0.0 for c in CELDAS}
    claras = [c for c in falta if abs(falta[c]) >= 1.5]

    def estropea(palanca, paso):
        """Un clic no vale si empeora un problema claro, se pasa de largo en uno o descoloca una curva que iba bien."""
        for c in CELDAS:
            nuevo = hecho[c] + paso * palanca.e[c]
            if c in claras and nuevo * falta[c] < -0.02:
                return True
            if c in falta and nuevo * falta[c] > 0 and abs(nuevo) > abs(falta[c]) + 0.3:
                return True
            if c in tira and c not in falta and (abs(nuevo) > 1.0 or abs(tira[c] - nuevo) > max(abs(tira[c]) + 0.12, 0.6)):
                return True
        return False

    for _ in range(60):
        mejor = None
        for palanca in PALANCAS:
            clave, llevo = palanca.clave, dados.get(palanca.clave, 0)
            if clave in p.usadas or palanca.familia == "CAMBER" and palanca.eje in sin_caida or not llevo and len(dados) >= maximo:
                continue
            tope = p.coche.tope(clave)
            for sentido in ((1, -1) if not llevo else (1 if llevo > 0 else -1,)):
                if abs(llevo) >= tope or p.coche.caben(clave, sentido, abs(llevo) + 1) <= abs(llevo):
                    continue
                paso = sentido / tope
                gana = {c: peso[c] * (2 * paso * resto[c] * palanca.e[c] - (paso * palanca.e[c]) ** 2) for c in CELDAS}
                # Tiene que arreglar algo de lo que falla, no solo compensar a otro cambio.
                if sum(gana[c] for c in falta) <= 0 or estropea(palanca, paso):
                    continue
                mejora = sum(gana.values()) / palanca.coste ** 0.5 - (0 if llevo else NUEVO) - (PROBADO if anteriores.get(clave) == sentido else 0)
                if mejora > MINIMO and (mejor is None or mejora > mejor[0]):
                    mejor = (mejora, palanca, sentido, paso)
        if not mejor:
            break
        _, palanca, sentido, paso = mejor
        dados[palanca.clave] = dados.get(palanca.clave, 0) + sentido
        motivo.setdefault(palanca.clave, max(falta, key=lambda c: resto[c] * palanca.e[c] * sentido))
        for c in CELDAS:
            resto[c] -= paso * palanca.e[c]
            hecho[c] += paso * palanca.e[c]
    for clave, pasos in dados.items():
        p.poner(clave, 1 if pasos > 0 else -1, abs(pasos), describir(motivo[clave], falta[motivo[clave]]))


def _directos(p, sintomas, rally=False):
    for s in sintomas:
        n = s["cuanto"]
        if s["que"] == "pedido":
            familia = PIEZAS[s["pieza"]]
            sentido = (1 if s["sentido"] == "más" else -1) * (-1 if familia == "CAMBER" else 1)
            ejes = [s["eje"]] if s["eje"] else [""] if (familia, "") in NOMBRE else ["delante", "detrás"]
            if familia == "WING" and not s["eje"]:
                ejes = ["detrás"]
            for eje in ejes:
                if (familia, eje) in NOMBRE:
                    p.poner((familia, eje), sentido, n, "lo has pedido", pedido=True)
        elif s["que"] == "pianos":
            for eje in ("delante", "detrás"):
                p.poner(("DAMP_FAST_BUMP", eje), -1, n, "salta en los baches" if rally else "salta en los pianos")
                p.poner(("DAMP_FAST_REBOUND", eje), -1, 1, "que vuelva a apoyar antes")
        elif s["que"] == "toca_suelo":
            for eje in ("delante", "detrás"):
                p.poner(("ROD_LENGTH", eje), 1, n, "toca el suelo")
        elif s["que"] in ("falta_punta", "falta_apoyo"):
            sentido, por = (-1, "más velocidad punta") if s["que"] == "falta_punta" else (1, "más apoyo en rápidas")
            # Los dos a la vez, para no cambiar el equilibrio.
            p.poner(("WING", "detrás"), sentido, n, por)
            p.poner(("WING", "delante"), sentido, max(1, n - 1), por)
        elif s["que"] == "bloquea_delante":
            p.poner(("FRONT_BIAS", ""), -1, n, "bloqueas las ruedas de delante")
        elif s["que"] == "bloquea_detras":
            p.poner(("FRONT_BIAS", ""), 1, n, "bloqueas las ruedas de detrás")


def calcular(ajustes, medido, gomas, sintomas, completo=False, base=None, anteriores=None, rally=False):
    """Devuelve los cambios, lo que se busca, por qué no se toca nada (si es el caso) y los ajustes movidos con su sentido.

    ajustes: los del coche, o None si el juego no deja verlos. medido: {(fase, curvas): grados}. gomas: temperaturas por rueda.
    sintomas: lo que dice el piloto, ya validado. anteriores: {ajuste: sentido} de lo último que se puso.
    rally: solo cuenta lo que diga el piloto. Lo medido no vale, porque se va de lado aposta, y la caída buena depende de la superficie."""
    if rally:
        medido, gomas = None, None
    piloto = [s for s in sintomas if s["que"] != "pedido"]
    amplio = completo or not sintomas
    p = Propuesta(Coche(ajustes, base))
    _directos(p, sintomas, rally)
    sin_caida = _gomas(p, gomas) if amplio else {eje for eje, e in (("delante", "delant"), ("detrás", "tras")) if any(n.startswith(e) for n in gomas or {})}
    if rally:
        sin_caida = {"delante", "detrás"}
    falta = necesidades(medido, sintomas, amplio)
    if piloto or amplio:
        # Si solo ha pedido un cambio concreto ("súbeme el alerón"), se hace eso y nada más.
        tira = {c: 0.8 * (fuerza(g) or inclinacion(g)) for c, g in (medido or {}).items() if c in CELDAS and c not in falta}
        _equilibrio(p, falta, tira, 7 if completo else 4, sin_caida, anteriores or {})
    plan = {"cambios": p.cambios, "busca": [describir(c, v) for c, v in sorted(falta.items(), key=lambda x: -abs(x[1]))[:4]], "motivo": "",
            "usadas": dict(p.usadas)}
    if p.cambios:
        return plan
    if not medido and not piloto and not any(s["que"] == "pedido" for s in sintomas):
        plan["motivo"] = "En rally me guío por lo que notes tú. Dime qué hace el coche y dónde: por ejemplo, que se va de morro al entrar en las lentas, o que rebota en los baches." if rally else \
            "Para hacerlo bien necesito datos. Da dos o tres vueltas limpias, o dime qué notas: por ejemplo, que subvira al entrar en las lentas."
    elif falta or sintomas:
        plan["motivo"] = "Con lo que deja tocar este coche no puedo mejorar eso sin estropear otra cosa."
    else:
        plan["motivo"] = "En los datos el coche está equilibrado y las gomas trabajan bien. No toco nada. Si notas algo, dímelo."
    return plan
