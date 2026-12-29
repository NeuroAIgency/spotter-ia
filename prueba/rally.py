"""El perfil de rally y la academia. Todo sale de medir cada pasada; lo que no se puede medir se queda sin nota.

Una pasada se compara con lo mejor que ha hecho el propio piloto en cada curva de ese tramo con ese coche: los juegos no dan los tiempos de los demás."""
import json
import statistics
import time

import numpy as np

import ruta
from piloto import limitar

TIPOS = {"horquillas": (0, 1), "lentas": (2, 3), "medias": (4,), "rapidas": (5, 6)}
FACETAS = {
    "horquillas": ("Horquillas", "Lo que pierdes en las curvas más cerradas respecto a lo mejor que has hecho tú en cada una. Un 1 % de tiempo son 8 puntos."),
    "lentas": ("Curvas lentas", "Igual que en horquillas, en las curvas de 2 y 3."),
    "medias": ("Curvas medias", "Igual que en horquillas, en las curvas de 4."),
    "rapidas": ("Curvas rápidas", "Igual que en horquillas, en las curvas de 5 y 6."),
    "frenada": ("Frenada", "Si frenas en el mismo sitio en cada pasada. Variar 5 metros es un 87; 20 metros, un 50."),
    "decision": ("Decisión", "El rato que vas sin gas ni freno. Hasta un 5 % es normal; un 25 %, un 40."),
    "control": ("Control", "Golpes, trompos y sustos por cada 10 kilómetros."),
    "saltos": ("Saltos", "Cuántos saltos acabas sin golpe, trompo ni susto en los cuatro segundos siguientes."),
}
SUPERFICIES = {"asfalto": "Asfalto", "tierra": "Tierra", "barro": "Barro", "nieve": "Nieve", "hielo": "Hielo"}
PESOS = {"toque": 1, "por_poco": 1, "golpe_tramo": 3, "trompo": 4}
RECIENTES = 24          # pasadas que cuentan para el perfil
GRUPO = "juego=? AND coche=? AND tramo=?"

# id: nombre, qué hay que hacer, unidad, lo que hay que lograr para 3, 2 y 1 estrellas (menos es mejor), y a qué nota del perfil ayuda.
EJERCICIOS = {
    "limpio": ("Coche entero", "Llega a la meta sin golpes, trompos ni sustos. Aquí no importa el tiempo.", "puntos", (0, 1, 3), "control"),
    "reloj": ("Como un reloj", "Repite tu última pasada: cuanto más parecido el tiempo, mejor.", "%", (0.3, 0.8, 2.0), "frenada"),
    "frenadas": ("Frena donde siempre", "Frena en los mismos puntos que en tu mejor pasada.", "m", (6, 12, 22), "frenada"),
    "horquillas": ("Horquillas", "Acércate a lo mejor que has hecho en cada horquilla. Entra despacio y sal pronto.", "%", (1.5, 4.0, 8.0), "horquillas"),
    "rapidas": ("Valor en las rápidas", "No regales tiempo en las curvas de 5 y 6 respecto a lo mejor que has hecho en cada una.", "%", (0.8, 2.0, 4.0), "rapidas"),
    "vacio": ("Siempre haciendo algo", "O gas o freno: rueda lo menos posible sin pisar nada.", "%", (8, 14, 22), "decision"),
    "gas": ("El gas, pronto", "En cuanto pases el punto más lento de la curva, vuelve a pisar.", "s", (0.5, 0.9, 1.5), "lentas"),
    "saltos": ("Cae recto", "Que ningún salto acabe en susto. El tramo tiene que tener dos o más.", "%", (0, 20, 40), "saltos"),
    "memoria": ("De memoria", "Sin copiloto. A ver cuánto te acercas a tu mejor tiempo sin que nadie te cante nada.", "%", (1.0, 3.0, 6.0), "medias"),
    "record": ("A por el récord", "Baja tu mejor tiempo en este tramo. Con un 1 % menos, las tres estrellas.", "%", (-1.0, 0.0, 0.5), "rapidas"),
}
RANGOS = ((0, "Debutante"), (6, "Aficionado"), (12, "Regional"), (18, "Nacional"), (24, "Mundial"), (30, "Leyenda"))


def coma(x, n=1):
    return f"{x:.{n}f}".replace(".", ",")


def analizar(vuelta, largo, sitios, cuenta=None, angulos=()):
    """Lo que se guarda de una pasada. angulos: (metros, cuánto iba cruzado). sitios: las curvas del tramo, siempre las mismas para poder comparar."""
    c = vuelta.crudo
    m, t, v, gas, freno = c["pos"] * largo, c["t"], c["v"], c["gas"], c["freno"]
    r, moviendo = [], v > 30
    por_metros = np.array(angulos, dtype=float) if len(angulos) > 50 else None
    for i, s in enumerate(sitios):
        antes = sitios[i - 1]["fin"] if i else 0
        a, b = max(antes, s["m"] - 50), min(largo, s["fin"] + 40)
        dentro = np.flatnonzero((m >= s["m"]) & (m <= s["fin"]))
        if len(dentro) < 2 or b <= a:
            continue
        lento = dentro[int(np.argmin(v[dentro]))]
        frena = np.flatnonzero((m > max(antes, s["m"] - 180)) & (m <= m[lento]) & (freno > 15))
        pisa = np.flatnonzero((m >= m[lento]) & (m <= s["fin"] + 120) & (gas > 80))
        r.append([i, round(float(np.interp(b, m, t) - np.interp(a, m, t)), 3), round(float(m[frena[0]]), 1) if len(frena) else None,
                  round(float(t[pisa[0]] - t[lento]), 2) if len(pisa) and s["grado"] <= 4 else None, round(float(v[lento]), 1),
                  _cruzado(por_metros, s["m"] - 20, s["fin"] + 15)])
    cuenta = cuenta or {}
    return {"t": round(float(vuelta.tiempo), 3), "km": round(largo / 1000, 2), "c": r, "vacio": round(100 * float(np.mean((gas[moviendo] < 5) & (freno[moviendo] < 5))), 1) if moviendo.any() else None,
            "sucesos": {k: int(cuenta.get(k, 0)) for k in (*PESOS, "saltos", "malos")}}


def _cruzado(angulos, desde, hasta):
    """Lo más cruzado que ha ido en una curva, sin contar un pico suelto."""
    if angulos is None:
        return None
    suyos = angulos[(angulos[:, 0] >= desde) & (angulos[:, 0] <= hasta), 1]
    return round(float(np.percentile(suyos, 85))) if len(suyos) >= 4 else None


def superficie_probable(datos, sitios):
    """Por lo que agarra el coche en las curvas: en asfalto pasa de 0,9 g, en tierra ronda 0,7, con barro baja a 0,5, en nieve a 0,4 y en hielo no llega a 0,28.
    Es una suposición: entre dos vecinas se puede equivocar, y el piloto la puede cambiar."""
    g = [(x[4] / 3.6) ** 2 / max(6, sitios[x[0]]["radio"]) / 9.81 for x in datos["c"] if 1 <= sitios[x[0]]["grado"] <= 5]
    if len(g) < 4:
        return None
    g = float(np.percentile(g, 70))
    return "asfalto" if g > 0.9 else "tierra" if g > 0.56 else "barro" if g > 0.47 else "nieve" if g > 0.28 else "hielo"


class Rally:
    def __init__(self, sql, cambiar):
        self.sql, self.cambiar = sql, cambiar
        sql("CREATE TABLE IF NOT EXISTS rally_tramos (juego TEXT, tramo TEXT, sitios TEXT, superficie TEXT, elegida INTEGER DEFAULT 0, PRIMARY KEY (juego, tramo))")
        sql("CREATE TABLE IF NOT EXISTS rally_pasadas (id INTEGER PRIMARY KEY, hora REAL, juego TEXT, coche TEXT, tramo TEXT, datos TEXT)")
        sql("CREATE TABLE IF NOT EXISTS rally_ejercicios (id INTEGER PRIMARY KEY, hora REAL, ejercicio TEXT, juego TEXT, tramo TEXT, coche TEXT, estrellas INTEGER, medida REAL)")
        self.activo, self.ultimo, self._cache = None, None, None

    # --- cada pasada -------------------------------------------------------------------
    def _tramo(self, juego, tramo):
        f = self.sql("SELECT * FROM rally_tramos WHERE juego=? AND tramo=?", juego, tramo)
        return (json.loads(f[0]["sitios"]), f[0]["superficie"], bool(f[0]["elegida"])) if f else (None, None, False)

    def _pasadas(self, clave, cuantas=40):
        return [json.loads(f["datos"]) for f in self.sql(f"SELECT datos FROM rally_pasadas WHERE {GRUPO} ORDER BY id DESC LIMIT ?", *clave, cuantas)]

    def apuntar(self, clave, vuelta, largo, notas, cuenta, sin_copiloto=False, angulos=(), cien=None):
        """clave: juego, coche y tramo. notas: las curvas sacadas de esta pasada. Devuelve lo que hay que decir del ejercicio, si había uno."""
        self._cache = None
        juego, coche, tramo = clave
        sitios, superficie, elegida = self._tramo(juego, tramo)
        if not sitios:
            sitios = [{k: n[k] for k in ("m", "fin", "grado", "radio")} for n in notas if n.get("lado")]
            if len(sitios) < 3:
                return self._sin_medir("En este tramo no encuentro curvas para medir.")
            self.cambiar("INSERT OR REPLACE INTO rally_tramos VALUES (?,?,?,NULL,0)", juego, tramo, json.dumps(sitios))
        previas, datos = self._pasadas(clave), analizar(vuelta, largo, sitios, cuenta, angulos)
        if cien:
            datos["cien"] = round(cien, 2)
        if not elegida:
            supuesta = superficie_probable(datos, sitios)
            if supuesta and (superficie is None or not previas):
                self.cambiar("UPDATE rally_tramos SET superficie=? WHERE juego=? AND tramo=?", supuesta, juego, tramo)
        self.cambiar("INSERT INTO rally_pasadas (hora, juego, coche, tramo, datos) VALUES (?,?,?,?,?)", time.time(), juego, coche, tramo, json.dumps(datos, separators=(",", ":")))
        return self._acabar(clave, datos, previas, sitios, sin_copiloto)

    def arranque(self, juego, coche):
        """Su mejor 0 a 100 desde la salida con ese coche, o None."""
        suyos = [json.loads(f["datos"]).get("cien") for f in self.sql("SELECT datos FROM rally_pasadas WHERE juego=? AND coche=? ORDER BY id DESC LIMIT 60", juego, coche)]
        return min((c for c in suyos if c), default=None)

    def elegir_superficie(self, juego, tramo, cual):
        if cual in SUPERFICIES:
            self._cache = None
            self.cambiar("UPDATE rally_tramos SET superficie=?, elegida=1 WHERE juego=? AND tramo=?", cual, juego, tramo)

    # --- el perfil ----------------------------------------------------------------------
    @staticmethod
    def _mejores(pasadas):
        mejor = {}
        for p in pasadas:
            for x in p["c"]:
                mejor[x[0]] = min(mejor.get(x[0], 1e9), x[1])
        return mejor

    @staticmethod
    def _perdido(datos, mejor, sitios, grados):
        """Por ciento de tiempo de más en las curvas de esos grados, y en cuántas."""
        suyas = [x for x in datos["c"] if x[0] in mejor and sitios[x[0]]["grado"] in grados]
        base = sum(mejor[x[0]] for x in suyas)
        return (100 * (sum(x[1] for x in suyas) - base) / base if base else None), len(suyas)

    def perfil(self):
        if self._cache is None:
            self._cache = self._calcular()
        return self._cache

    def _calcular(self):
        filas = self.sql("SELECT juego, coche, tramo, datos FROM rally_pasadas ORDER BY id DESC LIMIT ?", RECIENTES)
        grupos, notas, por_superficie, kilometros = {}, {f: [] for f in FACETAS}, {}, 0.0
        for i, f in enumerate(filas):
            clave, peso, d = (f["juego"], f["coche"], f["tramo"]), 0.94 ** i, json.loads(f["datos"])
            if clave not in grupos:
                sitios, superficie, _ = self._tramo(clave[0], clave[2])
                todas = self._pasadas(clave)
                grupos[clave] = (sitios, superficie, todas, self._mejores(todas))
            sitios, superficie, todas, mejor = grupos[clave]
            kilometros += d["km"]
            golpes = 10 * sum(PESOS[k] * d["sucesos"].get(k, 0) for k in PESOS) / max(1, d["km"])
            control = limitar(100 - 8 * golpes)
            notas["control"].append((control, peso * d["km"]))
            if d["vacio"] is not None:
                notas["decision"].append((limitar(100 - 3 * max(0, d["vacio"] - 5)), peso))
            suelo = por_superficie.setdefault(superficie, {"km": 0.0, "notas": []})
            suelo["km"] += d["km"]
            if len(todas) >= 2:
                for tipo, grados in TIPOS.items():
                    pierde, cuantas = self._perdido(d, mejor, sitios, grados)
                    if cuantas >= 2:
                        notas[tipo].append((limitar(100 - 8 * pierde), peso * cuantas))
                pierde, _ = self._perdido(d, mejor, sitios, range(7))
                if pierde is not None:
                    suelo["notas"].append(((limitar(100 - 8 * pierde) + control) / 2, peso))
        for sitios, _, todas, _ in grupos.values():
            puntos = {}
            for p in todas[:5]:
                for x in p["c"]:
                    if x[2] is not None:
                        puntos.setdefault(x[0], []).append(x[2])
            varia = [statistics.pstdev(p) for p in puntos.values() if len(p) >= 3]
            if len(varia) >= 3:
                notas["frenada"].append((limitar(100 - 2.5 * statistics.median(varia)), 1.0))
        saltos = [json.loads(f["datos"])["sucesos"] for f in filas]
        dados = sum(s.get("saltos", 0) for s in saltos)
        if dados >= 5:
            notas["saltos"].append((100 * (dados - sum(s.get("malos", 0) for s in saltos)) / dados, 1.0))
        # Cruzado o recto: por tipo de curva, lo que le sale más rápido. Solo cuenta la misma curva hecha de las dos maneras.
        estilos = {}
        for sitios, _, todas, _ in grupos.values():
            for tipo, d in ruta.comparar_estilos(todas, sitios, TIPOS).items():
                for estilo, (suma, n) in d.items():
                    a = estilos.setdefault(tipo, {}).setdefault(estilo, [0.0, 0])
                    a[0], a[1] = a[0] + suma, a[1] + n
        derrapes = []
        for tipo, d in estilos.items():
            validos = {k: s / n for k, (s, n) in d.items() if n >= 2}
            if len(validos) >= 2:
                mejor = min(validos, key=validos.get)
                gana = min(v for k, v in validos.items() if k != mejor) - validos[mejor]
                derrapes.append({"id": tipo, "nombre": FACETAS[tipo][0], "mejor": ruta.ESTILOS[mejor], "gana": round(gana, 2), "curvas": d[mejor][1]})
        media = lambda l: round(sum(n * p for n, p in l) / sum(p for _, p in l)) if l and sum(p for _, p in l) else None
        facetas = [{"id": k, "nombre": n, "que_es": q, "nota": media(notas[k]), "antes": None} for k, (n, q) in FACETAS.items()]
        con = [f for f in facetas if f["nota"] is not None]
        tramos = self.sql("SELECT t.juego, t.tramo, t.superficie, t.elegida, COUNT(p.id) n FROM rally_tramos t JOIN rally_pasadas p ON p.juego=t.juego AND p.tramo=t.tramo GROUP BY t.juego, t.tramo ORDER BY MAX(p.id) DESC LIMIT 30")
        return {"pasadas": len(filas), "kilometros": round(kilometros, 1), "facetas": facetas, "nota": round(statistics.mean(f["nota"] for f in con)) if len(con) >= 3 else None,
                "fuerte": max(con, key=lambda f: f["nota"])["nombre"] if len(con) >= 3 else None, "debil": min(con, key=lambda f: f["nota"])["id"] if len(con) >= 3 else None,
                "superficies": [{"id": k, "nombre": n, "km": round(por_superficie[k]["km"], 1), "nota": media(por_superficie[k]["notas"])} for k, n in SUPERFICIES.items() if k in por_superficie],
                "tramos": [{**dict(t), "elegida": bool(t["elegida"])} for t in tramos], "todas_las_superficies": SUPERFICIES, "derrapes": derrapes}

    def para_la_ia(self):
        p = self.perfil()
        return {"kilometros_de_rally": p["kilometros"], "notas_de_rally": {f["nombre"]: f["nota"] for f in p["facetas"] if f["nota"] is not None},
                "como_le_sale_mejor_cada_curva": [f"{d['nombre']}: {d['mejor'].lower()}, {coma(d['gana'], 2)} segundos por curva" for d in p["derrapes"] if d["gana"] >= 0.05],
                "por_superficie": {s["nombre"]: s["nota"] for s in p["superficies"] if s["nota"] is not None}} if p["pasadas"] else {}

    # --- la academia ----------------------------------------------------------------------
    def estrellas(self):
        return {f["ejercicio"]: f["e"] for f in self.sql("SELECT ejercicio, MAX(estrellas) e FROM rally_ejercicios GROUP BY ejercicio") if f["ejercicio"] in EJERCICIOS}

    def recomendado(self):
        """El que trabaja su punto más flojo; si no, el primero que tenga a medias."""
        tiene, debil = self.estrellas(), self.perfil()["debil"]
        return next((k for k, e in EJERCICIOS.items() if e[4] == debil and tiene.get(k, 0) < 3), None) or next((k for k in EJERCICIOS if tiene.get(k, 0) < 3), None)

    def empezar(self, cual):
        self.activo = cual if cual in EJERCICIOS else None
        self.ultimo = None
        return f"Ejercicio: {EJERCICIOS[cual][0]}. {EJERCICIOS[cual][1]}" if self.activo else ""

    @property
    def sin_copiloto(self):
        return self.activo == "memoria"

    def _sin_medir(self, porque):
        if not self.activo:
            return ""
        self.ultimo = {"ejercicio": self.activo, "estrellas": None, "texto": porque}
        return porque   # sigue activo: lo puede repetir

    def _medida(self, cual, datos, previas, sitios):
        """(lo medido, por qué no se puede medir)."""
        s, mejor, tiempo = datos["sucesos"], self._mejores(previas), min((p["t"] for p in previas), default=None)
        if cual == "limpio":
            return sum(PESOS[k] * s[k] for k in PESOS), ""
        if cual == "vacio":
            return datos["vacio"], "No tengo los pedales de esta pasada."
        if cual == "gas":
            tarda = [x[3] for x in datos["c"] if x[3] is not None]
            return (statistics.median(tarda) if len(tarda) >= 4 else None), "En este tramo hay pocas curvas para medirlo."
        if cual == "saltos":
            return (100 * s["malos"] / s["saltos"] if s["saltos"] >= 2 else None), "Aquí no has saltado bastante. Prueba en un tramo con más rasantes."
        if tiempo is None:
            return None, "Es tu primera pasada aquí con este coche. Repite y ya podré comparar."
        if cual == "reloj":
            return 100 * abs(datos["t"] - previas[0]["t"]) / previas[0]["t"], ""
        if cual in ("memoria", "record"):
            return 100 * (datos["t"] - tiempo) / tiempo, ""
        if cual in ("horquillas", "rapidas"):
            pierde, cuantas = self._perdido(datos, mejor, sitios, (0, 1, 2) if cual == "horquillas" else (5, 6))
            return (max(0.0, pierde) if cuantas >= 2 else None), "En este tramo hay pocas curvas de esas. Prueba en otro."
        buena = {x[0]: x[2] for x in min(previas, key=lambda p: p["t"])["c"] if x[2] is not None}
        varia = [abs(x[2] - buena[x[0]]) for x in datos["c"] if x[2] is not None and x[0] in buena]
        return (statistics.median(varia) if len(varia) >= 3 else None), "En este tramo hay pocas frenadas para medirlo."

    def _acabar(self, clave, datos, previas, sitios, sin_copiloto):
        cual = self.activo
        if not cual:
            return ""
        if cual == "memoria" and not sin_copiloto:
            return self._sin_medir("Este ejercicio es sin copiloto desde la salida. Repite el tramo.")
        medida, falta = self._medida(cual, datos, previas, sitios)
        if medida is None:
            return self._sin_medir(falta)
        nombre, _, unidad, metas, _ = EJERCICIOS[cual]
        # Las centésimas que no se enseñan no deben quitarle una estrella.
        estrellas = next((n for n, meta in zip((3, 2, 1), metas) if round(medida, 1) <= meta), 0)
        antes = self.estrellas().get(cual, 0)
        self.cambiar("INSERT INTO rally_ejercicios (hora, ejercicio, juego, tramo, coche, estrellas, medida) VALUES (?,?,?,?,?,?,?)", time.time(), cual, clave[0], clave[2], clave[1], estrellas, medida)
        sigue = None if estrellas == 3 else metas[2 - estrellas]
        que = "Tres estrellas" if estrellas == 3 else "Dos estrellas" if estrellas == 2 else "Una estrella" if estrellas == 1 else "Esta vez, ninguna estrella"
        texto = f"{que} en {nombre}." + (" ¡Tu mejor marca!" if estrellas > antes else "") + (f" Tu marca es {self.escribir(medida, unidad)}. Para la siguiente estrella hace falta {self.escribir(sigue, unidad)}." if sigue is not None else "")
        self.ultimo = {"ejercicio": cual, "estrellas": estrellas, "texto": texto}
        if estrellas == 3:
            self.activo = None
        return texto

    @staticmethod
    def escribir(x, unidad):
        if unidad == "puntos":
            return "un punto" if round(x) == 1 else f"{round(x)} puntos"
        return f"{coma(x)} {unidad}"

    def academia(self):
        tiene = self.estrellas()
        total = sum(tiene.values())
        marcas = {f["ejercicio"]: f["m"] for f in self.sql("SELECT ejercicio, MIN(medida) m FROM rally_ejercicios GROUP BY ejercicio")}
        siguiente = next(((n - total, r) for n, r in RANGOS if n > total), None)
        return {"ejercicios": [{"id": k, "nombre": e[0], "que": e[1], "estrellas": tiene.get(k, 0), "marca": self.escribir(marcas[k], e[2]) if k in marcas else None, "metas": [self.escribir(m, e[2]) for m in e[3]]} for k, e in EJERCICIOS.items()],
                "estrellas": total, "de": 3 * len(EJERCICIOS), "rango": [r for n, r in RANGOS if total >= n][-1], "faltan": siguiente[0] if siguiente else 0, "siguiente": siguiente[1] if siguiente else None,
                "activo": self.activo, "ultimo": self.ultimo, "recomendado": self.recomendado()}
