"""Analiza cómo conduce el piloto y cómo se comporta el coche, vuelta a vuelta."""
import hashlib
import threading
from pathlib import Path

import numpy as np

import simhub
from tramo import lugar

PUNTOS = 600
PASO = 8          # metros por punto en un tramo de rally, los mismos que salen en un circuito de 5 km
GUARDADOS = 400   # circuitos y tramos de los que se recuerda la mejor vuelta entera
OTRO_DIA = 1.04   # más lento que esto respecto a su mejor de siempre, son otras condiciones: lluvia, mucho combustible...
BATALLA = 2.6  # metros entre ejes de un coche típico
FASES = ("entrada", "medio", "salida")
VELOCIDADES = (("lentas", 0, 100), ("medias", 100, 170), ("rápidas", 170, 999))
RUEDAS = {"FrontLeft": "delantera izquierda", "FrontRight": "delantera derecha",
          "RearLeft": "trasera izquierda", "RearRight": "trasera derecha"}
CAMPOS = ("pos", "t", "v", "gas", "freno", "giro", "guinada", "abs", "tc")


def numero_hablado(segundos):
    decimas = round(segundos * 10)
    return "menos de una décima" if decimas < 1 else "una décima" if decimas == 1 else f"{decimas} décimas" if decimas < 10 else f"{segundos:.1f} segundos".replace(".", ",")


def suavizar(x, n=5):
    return np.convolve(x, np.ones(n) / n, "same")


class Vuelta:
    def __init__(self, muestras, tiempo, gomas, valida=True, puntos=PUNTOS, sitios=None):
        self.tiempo, self.gomas, self.valida = tiempo, gomas, valida
        datos = np.array(muestras, dtype=float)
        _, unicos = np.unique(np.maximum.accumulate(datos[:, 0]), return_index=True)
        datos = datos[unicos]
        self.crudo = {c: datos[:, i] for i, c in enumerate(CAMPOS)}
        if sitios is not None and len(sitios) == len(muestras):
            donde = np.asarray(sitios, dtype=float)[unicos]
            self.crudo["x"], self.crudo["z"] = donde[:, 0], donde[:, 1]
            if donde.shape[1] > 3:   # en rally, la altura y lo que se inclina el coche: de ahí salen los rasantes y los peraltes
                self.crudo["y"] = donde[:, 2]
                if np.isfinite(donde[:, 3]).all():
                    self.crudo["roll"] = donde[:, 3]
        rejilla = np.linspace(0, 1, puntos)
        self.t = np.interp(rejilla, self.crudo["pos"], self.crudo["t"] - self.crudo["t"][0])
        self.v = np.interp(rejilla, self.crudo["pos"], self.crudo["v"])
        self.guinada = np.interp(rejilla, self.crudo["pos"], self.crudo["guinada"])
        self.gas = np.interp(rejilla, self.crudo["pos"], self.crudo["gas"])
        self.freno = np.interp(rejilla, self.crudo["pos"], self.crudo["freno"])


def buscar_curvas(vuelta):
    """Tramos donde el coche va apoyado hacia el mismo lado."""
    v, puntos = vuelta.v / 3.6, len(vuelta.v)
    lateral = suavizar(vuelta.guinada * v)
    tope = np.percentile(np.abs(lateral), 95)
    if tope <= 0:
        return []
    apoyado = np.where(np.abs(lateral) > 0.35 * tope, np.sign(lateral), 0)
    curvas, i = [], 0
    while i < puntos:
        if apoyado[i] == 0:
            i += 1
            continue
        j = i
        while j + 1 < puntos and (apoyado[j + 1] == apoyado[i] or (apoyado[j + 1:j + 5] == apoyado[i]).any()
                                  and not (apoyado[j + 1:j + 5] == -apoyado[i]).any()):
            j += 1
        if vuelta.t[j] - vuelta.t[i] > 0.7:
            vertice = i + int(np.argmin(vuelta.v[i:j + 1]))
            curvas.append({"inicio": i / (puntos - 1), "vertice": vertice / (puntos - 1), "fin": j / (puntos - 1)})
        i = j + 1
    return curvas


class Pasada:
    """Un tramo del que solo se sabe el tiempo, porque el juego no dice por dónde iba."""
    crudo, gomas, valida = None, None, True

    def __init__(self, tiempo):
        self.tiempo = tiempo


class Conduccion:
    def __init__(self, carpeta=None):
        self.carpeta = Path(carpeta) if carpeta else None  # donde se guardan las mejores vueltas y pasadas
        self.cerrojo = threading.Lock()
        self.nombres = []  # (metros, nombre) de las curvas que ha bautizado el piloto
        self.reiniciar(None)

    def reiniciar(self, clave):
        self.clave = clave
        self.vueltas = []
        self.mejor = None       # con la que se compara
        self.mojada = False     # en mojado solo se compara con vueltas en mojado
        self.de_siempre = None  # su mejor vuelta válida, también de otros días
        self.de_hoy, self.hoy = None, 0
        self.curvas = []
        self.largo = 0.0
        self._empezar("empezó a media vuelta")
        self._pos = None
        self._pendiente = None
        self._oficial = None
        self.aviso = ""
        self._cache = None
        self.rally = False
        self._intento = self._acabado = None

    def _empezar(self, sucia=""):
        self._muestras, self._gomas, self._sucia, self._valida, self._sitios = [], [], sucia, True, []
        self._comentadas, self._dicho = set(), -1e9  # metros del último comentario en un tramo

    def delta(self):
        """Segundos frente a su mejor vuelta, por donde va ahora. None si no hay con qué comparar."""
        m, mejor = self._muestras, self.mejor
        if self.rally or not m or mejor is None or getattr(mejor, "crudo", None) is None or self._sucia:
            return None
        return round(float(m[-1][1] - m[0][1] - np.interp(m[-1][0], mejor.crudo["pos"], mejor.crudo["t"] - mejor.crudo["t"][0])), 3)

    def velocidad_normal(self):
        """A cuánto suele pasar por donde está, según su mejor vuelta. None si aún no hay ninguna."""
        mejor, pos = self.mejor, self._pos
        if mejor is None or pos is None or getattr(mejor, "crudo", None) is None:
            return None
        return float(np.interp(pos, mejor.crudo["pos"], mejor.crudo["v"]))

    def muestra(self, lector, ahora):
        """Se llama con cada lectura. Devuelve la vuelta recién acabada si ha sido limpia."""
        if not lector.jugando():
            self._empezar("empezó a media vuelta")
            self._pos = None
            return None
        if lector.rally:
            return self._muestra_de_tramo(lector)
        g, n = lector.datos, lector.datos["NewData"]
        clave = (g.get("GameName"), n.get("CarModel"), n.get("TrackName"), n.get("TrackConfig"))
        if clave != self.clave:
            with self.cerrojo:
                self.reiniciar(clave)
                self.largo = n.get("TrackLength") or 0.0
                self._recuperar()
                self.de_siempre = self.mejor
        if g.get("GamePaused") or g.get("GameReplay") or g.get("GameInMenu"):
            return None
        # La vuelta se corta al cruzar la meta, no con el contador del juego, que puede ir por delante o por detrás.
        pos = getattr(lector, "posicion", None)
        pos = n.get("TrackPositionPercent") or 0.0 if pos is None else pos
        antes, self._pos = self._pos, pos
        self.largo = n.get("TrackLength") or self.largo
        if n.get("IsInPitLane") or n.get("IsInPit"):
            self._sucia = "pasó por boxes"
        if antes is not None and antes > 0.9 and pos < 0.1:
            vuelta = self._cerrar()
            if vuelta:
                self._pendiente = (vuelta, ahora + 2, self._oficial)
            self._empezar("pasó por boxes" if n.get("IsInPitLane") or n.get("IsInPit") else "")
        elif antes is not None and not self._sucia and (pos < antes - 0.02 or pos > antes + 0.08):
            self._sucia = "hubo un salto en los datos"
        self._oficial = n.get("LastLapTime")
        acabada = None
        if self._pendiente and (self._oficial != self._pendiente[2] or ahora >= self._pendiente[1]):
            # Se entrega cuando el juego ya ha publicado el tiempo oficial de esa vuelta.
            acabada, self._pendiente = self._pendiente[0], None
        if len(self._muestras) > 20 and n.get("IsLapValid") is False:
            self._valida = False
        self._apuntar(lector, n, pos, ahora)
        if len(self._muestras) % 20 == 0:
            self._gomas.append([[n.get(f"TyreTemperature{r}{z}") or 0 for z in ("Inner", "Middle", "Outer")]
                                + [n.get(f"TyrePressure{r}") or 0] for r in RUEDAS])
        return acabada

    def _apuntar(self, lector, n, pos, t):
        self._muestras.append((pos, t, n.get("SpeedKmh") or 0, n.get("Throttle") or 0, n.get("Brake") or 0,
                               lector.giro if lector.giro is not None else np.nan, n.get("OrientationYawVelocity") or 0,
                               n.get("ABSActive") or 0, n.get("TCActive") or 0))
        donde = n.get("CarCoordinates")
        if isinstance(donde, (list, tuple)) and len(donde) >= 3 and (donde[0] or donde[2]):
            roll = n.get("OrientationRoll") if self.rally else None
            self._sitios.append((donde[0], donde[2], donde[1], roll if isinstance(roll, (int, float)) else np.nan) if self.rally else (donde[0], donde[2]))

    # --- rally ------------------------------------------------------------------------
    def _muestra_de_tramo(self, lector):
        """Un tramo empieza y acaba cuando lo dice tramo.py, y se mide con el reloj del juego. Devuelve la pasada recién acabada."""
        t, g, clave = lector.tramo, lector.datos, ("rally", *lector.tramo.clave)
        if clave != self.clave:
            with self.cerrojo:
                self.reiniciar(clave)
                self.rally, self.largo = True, t.largo
                self._recuperar()
        self.largo = t.largo or self.largo
        self._pos = t.pos
        if t.intento != self._intento:
            self._intento = t.intento
            self._empezar("" if t.limpio else "empezó a medio tramo")
        if t.fase == "meta" and self._acabado != t.intento:
            self._acabado = t.intento
            return self._cerrar_tramo(t)
        if t.fase == "marcha" and not (g.get("GamePaused") or g.get("GameReplay") or g.get("GameInMenu")):
            self._apuntar(lector, g["NewData"], t.pos, t.tiempo)
            if self.mejor is not None and t.medible and t.limpio and t.pos > 0.01:
                t.diferencia = float(t.tiempo - np.interp(t.pos, self.mejor.crudo["pos"], self.mejor.crudo["t"]))
        return None

    def _cerrar_tramo(self, t):
        m = self._muestras if t.ajuste == 1 else [(p[0] * t.ajuste, *p[1:]) for p in self._muestras if p[0] * t.ajuste <= 1]
        if self._sucia:
            self.aviso = f"El último tramo no cuenta: {self._sucia}."
            return None
        if not t.medible:
            self.aviso = "Este juego no dice por dónde vas: del tramo solo puedo guardar el tiempo."
            return Pasada(t.final)
        if len(m) < 200 or m[0][0] > 0.05 or m[-1][0] < 0.95:
            self.aviso = "Del último tramo faltan datos: guardo solo el tiempo."
            return Pasada(t.final)
        pasada = Vuelta(m, t.final, None, True, max(PUNTOS, round(self.largo / PASO)), self._sitios)
        with self.cerrojo:
            self.aviso = ""
            self.vueltas = (self.vueltas + [pasada])[-8:]
            t.diferencia = pasada.tiempo - self.mejor.tiempo if self.mejor else None
            antigua = self.mejor
            if self.mejor is None or pasada.tiempo < self.mejor.tiempo:
                self.mejor = pasada
                self.curvas = buscar_curvas(pasada)
                self._guardar(m, pasada)
            self._guardar_ultima(pasada, antigua if pasada is self.mejor else None)
            self._cache = None
        return pasada

    def _archivo(self):
        return self.carpeta / (self.archivo() + ".npz")

    def _guardar(self, muestras, vuelta):
        """Otro día se vuelve al mismo sitio: sin la mejor vuelta entera no habría con qué comparar ni serían las mismas curvas."""
        if not self.carpeta:
            return
        try:
            self.carpeta.mkdir(exist_ok=True)
            destino, temporal = self._archivo(), self.carpeta / "guardando.tmp"
            with open(temporal, "wb") as f:
                np.savez_compressed(f, tiempo=vuelta.tiempo, largo=self.largo, muestras=np.array(muestras, dtype=np.float32))
            temporal.replace(destino)
            for viejo in sorted(self.carpeta.glob("*.npz"), key=lambda a: a.stat().st_mtime)[:-GUARDADOS]:
                viejo.unlink()
        except OSError as e:
            print("No he podido guardar la pasada:", e)

    def _guardar_ultima(self, vuelta, antigua=None):
        """La última, para ponerla al lado de la mejor aunque se cierre el programa. Si la última es la mejor, se guarda la que lo era antes."""
        if not self.carpeta:
            return
        vuelta = antigua or vuelta
        try:
            c = self.carpeta / "ultimas"
            c.mkdir(parents=True, exist_ok=True)
            with open(c / "guardando.tmp", "wb") as f:
                np.savez_compressed(f, tiempo=vuelta.tiempo, antigua=antigua is not None, **{k: getattr(vuelta, k).astype(np.float32) for k in ("t", "v", "gas", "freno")})
            (c / "guardando.tmp").replace(c / self._archivo().name)
            for viejo in sorted(c.glob("*.npz"), key=lambda a: a.stat().st_mtime)[:-GUARDADOS]:
                viejo.unlink()
        except OSError as e:
            print("No he podido guardar la vuelta:", e)

    def archivo(self):
        """Con qué nombre se guardan las vueltas de este coche en este sitio."""
        return hashlib.sha1("|".join(map(str, self.clave)).encode("utf-8")).hexdigest()[:16] if self.clave else None

    def comparativa(self, archivo, rally, puntos=600):
        """La mejor vuelta y la última, punto a punto, y dónde empieza y acaba cada curva."""
        if not self.carpeta or not archivo:
            return None
        try:
            with np.load(self.carpeta / (archivo + ".npz")) as d:
                mejor = Vuelta(d["muestras"], float(d["tiempo"]), None, True, max(PUNTOS, round(float(d["largo"]) / PASO)) if rally else PUNTOS)
                largo = float(d["largo"])
            with np.load(self.carpeta / "ultimas" / (archivo + ".npz")) as d:
                ultima = {k: d[k].astype(float) for k in ("t", "v", "gas", "freno")}
                tiempo, antigua = float(d["tiempo"]), bool(d["antigua"])
        except Exception:
            return None
        pos, en = np.linspace(0, 1, puntos), lambda x: np.interp(np.linspace(0, 1, puntos), np.linspace(0, 1, len(x)), x)
        lista = lambda x, n=0: [round(v, n) for v in x.tolist()]
        return {"largo": largo, "tiempos": [mejor.tiempo, tiempo], "misma": abs(mejor.tiempo - tiempo) < 0.0005, "antigua": antigua, "mejor": lista(en(mejor.v)), "ultima": lista(en(ultima["v"])),
                "diferencia": lista(en(ultima["t"]) - en(mejor.t), 2), "freno": [lista(en(mejor.freno)), lista(en(ultima["freno"]))],
                "curvas": [(c["inicio"], c["vertice"], c["fin"]) for c in buscar_curvas(mejor)]}

    def llamar(self, i):
        """«curva 12», o «curva Spoon» si le ha puesto nombre."""
        if self.rally:
            return lugar(self.sitio(i), True)
        metros = self.curvas[i]["vertice"] * (self.largo or 5000)
        return "curva " + next((n for m, n in self.nombres if abs(m - metros) <= 60), str(i + 1))

    def _recuperar(self):
        if not self.carpeta or not self._archivo().exists():
            return
        try:
            with np.load(self._archivo()) as d:
                if self.largo > 0 and abs(float(d["largo"]) / self.largo - 1) > 0.01:
                    return  # el mismo nombre con otro recorrido
                self.mejor = Vuelta(d["muestras"], float(d["tiempo"]), None, True, max(PUNTOS, round(float(d["largo"]) / PASO)) if self.rally else PUNTOS)
            self.curvas = buscar_curvas(self.mejor)
        except Exception as e:
            # Un archivo a medias puede fallar de muchas formas; sin él solo se pierde la comparación.
            self.mejor, self.curvas = None, []
            print("No he podido leer la mejor vuelta de este sitio:", repr(e))

    @property
    def _escala(self):
        """Los márgenes alrededor de una curva están pensados para un circuito de 5 km; un tramo puede medir 30."""
        return min(1.0, 5000 / self.largo) if self.rally and self.largo > 0 else 1.0

    def sitio(self, i):
        return round(self.curvas[i]["vertice"] * self.largo / 100) if self.rally else i + 1

    def _cerrar(self):
        m = self._muestras
        motivo = self._sucia or ("faltaron datos" if len(m) < 200 or m[0][0] > 0.05 or m[-1][0] < 0.95 else "")
        if motivo:
            self.aviso = f"La última vuelta no cuenta: {motivo}."
            return None
        vuelta = Vuelta(m, m[-1][1] - m[0][1], np.mean(self._gomas, axis=0) if self._gomas else None, self._valida, sitios=self._sitios)
        with self.cerrojo:
            if self.vueltas and vuelta.tiempo > 1.2 * min(v.tiempo for v in self.vueltas):
                self.aviso = "La última vuelta no cuenta: fue mucho más lenta que las demás."
                return None
            self.aviso = ""
            self.vueltas = (self.vueltas + [vuelta])[-8:]
            self.hoy += 1
            if self.de_hoy is None or vuelta.tiempo < self.de_hoy.tiempo:
                self.de_hoy = vuelta
            antigua = self.de_siempre
            vuelta.mojada = self.mojada
            if vuelta.valida and not self.mojada and (antigua is None or vuelta.tiempo < antigua.tiempo):
                self.de_siempre = vuelta
                self._guardar(m, vuelta)
            self._guardar_ultima(vuelta, antigua if vuelta is self.de_siempre else None)
            referencia = self._referencia()
            if referencia is not self.mejor:
                self.mejor = referencia
                self.curvas = buscar_curvas(referencia)
            self._cache = None
        return vuelta

    def poner_mojada(self, si):
        """Al mojarse la pista, su mejor vuelta en seco deja de valer para corregirle, y al secarse, la de mojado."""
        if si == self.mojada or self.rally:
            return
        with self.cerrojo:
            self.mojada, self.de_hoy, self.hoy = si, None, 0
            self.vueltas = [v for v in self.vueltas if getattr(v, "mojada", False) == si]
            self.mejor = None if si else self.de_siempre
            self.curvas = buscar_curvas(self.mejor) if self.mejor else self.curvas
            self._cache = None

    def _referencia(self):
        """Su mejor vuelta de siempre, salvo que hoy no se le acerque ni de lejos: con lluvia, compararse con ella no enseña nada."""
        s, h = self.de_siempre, self.de_hoy
        if self.mojada:
            return h
        if s is None or h.tiempo < s.tiempo or self.hoy >= 3 and h.tiempo > OTRO_DIA * s.tiempo:
            return h
        return s

    # --- comportamiento del coche --------------------------------------------
    @staticmethod
    def _giro_real(c):
        """Curvatura (1/m) y aceleración lateral. SimHub da la guiñada en grados o radianes según el juego."""
        guinada = c["guinada"] / 57.3 if np.percentile(np.abs(c["guinada"]), 95) > 3 else c["guinada"]
        ms = np.maximum(c["v"] / 3.6, 1)
        return guinada / ms, guinada * ms

    def _volante_por_metro(self):
        """Volante que pide cada unidad de curvatura cuando las ruedas no resbalan."""
        x = {c: np.concatenate([v.crudo[c] for v in self.vueltas]) for c in ("v", "giro", "guinada", "freno")}
        curvatura, lateral = self._giro_real(x)
        tope = np.percentile(np.abs(lateral), 95)
        vale = (x["v"] > 30) & (np.abs(lateral) > 0.08 * tope) & (np.abs(lateral) < 0.7 * tope) & (x["freno"] < 5) & np.isfinite(x["giro"])
        if vale.sum() < 100:
            return None
        # El segundo término absorbe lo que resbala el coche con la velocidad y deja limpio el primero.
        matriz = np.column_stack([curvatura[vale], lateral[vale]])
        (a, _), *_ = np.linalg.lstsq(matriz, x["giro"][vale], rcond=None)
        return a if abs(a) > 1e-9 else None

    def equilibrio(self, cuantas=5):
        """Grados de más que giran las ruedas respecto a lo que pide la curva: positivo subvira, negativo sobrevira."""
        # En rally se va de lado aposta: el volante no dice si el coche subvira o sobrevira.
        a = self._volante_por_metro() if self.vueltas and not self.rally else None
        if a is None:
            return {}
        grupos = {}
        for vuelta in self.vueltas[-cuantas:]:
            c = vuelta.crudo
            curvatura, lateral = self._giro_real(c)
            sobra = (c["giro"] / a - curvatura) * BATALLA * 57.3 * np.sign(curvatura)
            for curva in self.curvas:
                dentro = (c["pos"] >= curva["inicio"]) & (c["pos"] <= curva["fin"]) & np.isfinite(c["giro"]) & (c["v"] > 20)
                if dentro.sum() < 8:
                    continue
                dentro &= np.abs(lateral) > 0.4 * np.abs(lateral[dentro]).max()
                minima = c["v"][dentro].min()
                tipo = next(n for n, x, y in VELOCIDADES if x <= minima < y)
                fases = {"entrada": dentro & (c["freno"] > 8), "salida": dentro & (c["pos"] > curva["vertice"]) & (c["gas"] > 25)}
                fases["medio"] = dentro & ~fases["entrada"] & ~fases["salida"]
                for fase, cuales in fases.items():
                    if cuales.sum() >= 3:
                        grupos.setdefault((fase, tipo), []).append(np.median(sobra[cuales]))
        return {f: float(np.median(g)) for f, g in grupos.items() if len(g) >= 2}

    @staticmethod
    def nombre_equilibrio(grados):
        if grados >= 4.5:
            return "subvira mucho"
        if grados >= 2:
            return "subvira"
        if grados <= -2.5:
            return "sobrevira mucho"
        if grados <= -0.8:
            return "sobrevira"
        return "neutro"

    # --- curva a curva ------------------------------------------------------------
    def _tramos(self):
        """De cada curva, desde su frenada hasta donde empieza la siguiente."""
        cortes = [max(0.0, c["inicio"] - 0.03 * self._escala) for c in self.curvas] + [1.0]
        if self.rally:
            # Con las curvas enlazadas, cada una empieza como pronto donde acaba la anterior.
            cortes[1:-1] = [max(corte, antes["fin"]) for corte, antes in zip(cortes[1:-1], self.curvas)]
        return [(a, b) for a, b in zip(cortes, cortes[1:])]

    def _medir(self, c, tramo, vertice):
        """Dónde frena, a cuánto pasa y dónde vuelve a acelerar en un tramo."""
        pos, dentro = c["pos"], (c["pos"] >= tramo[0]) & (c["pos"] <= tramo[1])
        if dentro.sum() < 5:
            return None
        frenada = np.flatnonzero((pos > tramo[0] - 0.05 * self._escala) & (pos < vertice + 0.01 * self._escala) & (c["freno"] > 15))
        lenta = np.flatnonzero(dentro)[int(np.argmin(c["v"][dentro]))]
        gas = np.flatnonzero((pos >= pos[lenta]) & (pos <= tramo[1]) & (c["gas"] > 60))
        t = np.interp(tramo, pos, c["t"])
        return {"tiempo": t[1] - t[0], "minima": c["v"][lenta], "frena": pos[frenada[0]] if len(frenada) else None, "gas": pos[gas[0]] if len(gas) else None}

    def _diferencias(self, i, crudo):
        """En la curva i, respecto a su mejor vuelta: segundos perdidos, km/h de más, metros que acelera tarde y que frena antes."""
        tramo, vertice = self._tramos()[i], self.curvas[i]["vertice"]
        yo, ref = self._medir(crudo, tramo, vertice), self._medir(self.mejor.crudo, tramo, vertice)
        if not yo or not ref:
            return None
        metros = lambda k: (yo[k] - ref[k]) * self.largo if yo[k] is not None and ref[k] is not None and self.largo > 0 else 0
        perdido, velocidad = float(yo["tiempo"] - ref["tiempo"]), float(yo["minima"] - ref["minima"])
        return perdido, velocidad, metros("gas"), -metros("frena")

    def _hasta_el_vertice(self, i, crudo):
        """De lo que pierde en la curva, cuánto es frenando y entrando. El resto es saliendo."""
        medio = lambda c: float(np.diff(np.interp((self._tramos()[i][0], self.curvas[i]["vertice"]), c["pos"], c["t"]))[0])
        return medio(crudo) - medio(self.mejor.crudo)

    def comparar_curva(self, i, crudo):
        """Cuánto pierde en la curva i respecto a su mejor vuelta y por qué: (segundos, causa, km/h de diferencia)."""
        d = self._diferencias(i, crudo)
        if not d:
            return None
        perdido, velocidad, tarde, antes = d
        # Cada causa, en segundos aproximados, para quedarse con la que más pesa.
        causas = [(tarde / 60, f"aceleras {round(tarde)} metros tarde"), (antes / 90, f"frenas {round(antes)} metros antes"),
                  (-velocidad / 12, f"pasas {abs(round(velocidad))} por hora más lento")]
        peso, causa = max(causas)
        if perdido > 0 and tarde > 10 and velocidad > 3:
            causa, peso = f"entras pasado y aceleras {round(tarde)} metros tarde", 1
        return perdido, causa if perdido > 0 and peso > 0.12 else "", velocidad

    def entrenar(self):
        """Comentario de la curva que acaba de dejar atrás, o None. Se llama en cada lectura."""
        if self.mejor is None or self._sucia or self._pos is None:
            return None
        for i, (_, fin) in enumerate(self._tramos()):
            if i in self._comentadas or not fin <= self._pos < fin + 0.05 * self._escala:
                continue
            self._comentadas.add(i)
            datos = np.array(self._muestras, dtype=float)
            datos = datos[np.unique(np.maximum.accumulate(datos[:, 0]), return_index=True)[1]]
            r = self.comparar_curva(i, {c: datos[:, k] for k, c in enumerate(CAMPOS)})
            if r is None:
                return None
            perdido, causa, _ = r
            if self.rally:
                # El copiloto va cantando notas: solo se interrumpe por algo que pese y no dos veces seguidas.
                if perdido <= 0.3 or not causa or self._pos * self.largo - self._dicho < 800:
                    return None
                self._dicho = self._pos * self.largo
                return f"{lugar(self.sitio(i), True).capitalize()}: {causa}."
            if perdido > 0.08 and causa:
                return f"C{self.llamar(i)[1:]}: {causa}."
            return f"C{self.llamar(i)[1:]}: bien, ganas {numero_hablado(-perdido)}." if perdido < -0.04 else None
        return None

    # --- dónde pierde el piloto ----------------------------------------------
    def perdidas(self, vuelta):
        """Segundos perdidos por curva, con su salida, respecto a su mejor vuelta."""
        if self.mejor is None or vuelta is self.mejor or not self.curvas or vuelta.crudo is None:
            return []
        r = []
        for i in range(len(self.curvas)):
            c = self.comparar_curva(i, vuelta.crudo)
            if c:
                r.append((self.sitio(i), c[0], c[2], c[1]))
        return sorted(r, key=lambda x: -x[1])

    def medidas(self, vuelta):
        """Lo que se guarda de cada curva para acordarse otro día. La propia referencia cuenta: ahí no pierde nada."""
        if self.mejor is None or not self.curvas or vuelta.crudo is None:
            return []
        largo, r = self.largo or 5000, []
        for i, c in enumerate(self.curvas):
            d = self._diferencias(i, vuelta.crudo)
            if d:
                r.append({"sitio": self.sitio(i), "metros": round(c["vertice"] * largo), "perdido": d[0], "lento": -d[1], "tarde": d[2], "antes": d[3], "entrada": self._hasta_el_vertice(i, vuelta.crudo)})
        return r

    def variacion_de_frenada(self, largo):
        """Metros que varía de vuelta en vuelta el punto donde empieza a frenar, en la curva típica."""
        with self.cerrojo:
            if largo <= 0 or len(self.vueltas) < 4:
                return None
            variaciones = []
            for i, curva in enumerate(self.curvas):
                desde = max(self.curvas[i - 1]["vertice"] if i else 0.0, curva["vertice"] - 0.12 * self._escala)
                puntos = []
                for v in self.vueltas:
                    c = v.crudo
                    frena = np.flatnonzero((c["pos"] > desde) & (c["pos"] < curva["vertice"]) & (c["freno"] > 15))
                    if len(frena):
                        puntos.append(c["pos"][frena[0]] * largo)
                if len(puntos) >= 4:
                    variaciones.append(float(np.std(puntos)))
            return float(np.median(variaciones)) if len(variaciones) >= 2 else None

    def habitos(self):
        juntas = {c: np.concatenate([v.crudo[c] for v in self.vueltas[-5:]]) for c in ("gas", "freno", "abs", "tc", "v")}
        moviendo = juntas["v"] > 30
        por_ciento = lambda x: round(100 * float(np.mean(x[moviendo])), 1)
        h = {"sin_gas_ni_freno_por_ciento": por_ciento((juntas["gas"] < 5) & (juntas["freno"] < 5)),
             "gas_y_freno_a_la_vez_por_ciento": por_ciento((juntas["gas"] > 15) & (juntas["freno"] > 15)),
             "a_fondo_por_ciento": por_ciento(juntas["gas"] > 97),
             "abs_actuando_por_ciento": por_ciento(juntas["abs"] > 0), "tc_actuando_por_ciento": por_ciento(juntas["tc"] > 0)}
        if len(self.vueltas) >= 3:
            tiempos = [v.tiempo for v in self.vueltas]
            h["diferencia_entre_sus_vueltas_segundos"] = round(float(np.std(tiempos)), 2)
            minimas = [[v.v[int(c["inicio"] * (len(v.v) - 1)):int(c["fin"] * (len(v.v) - 1)) + 1].min() for v in self.vueltas]
                       for c in self.curvas]
            if minimas:
                i = int(np.argmax(np.std(minimas, axis=1)))
                h["curva_mas_irregular"] = {"kilometro" if self.rally else "curva": self.sitio(i) / 10 if self.rally else i + 1, "variacion_kmh": round(float(np.std(minimas[i])), 1)}
        return h

    def gomas(self):
        con_datos = [v.gomas for v in self.vueltas[-3:] if v.gomas is not None and v.gomas[:, :3].max() > 0]
        if not con_datos:
            return {}
        media = np.mean(con_datos, axis=0)
        return {nombre: {"interior": round(m[0]), "centro": round(m[1]), "exterior": round(m[2]), "presion": round(float(m[3]), 1),
                         "interior_menos_exterior": round(m[0] - m[2]), "centro_menos_media_de_bordes": round(m[1] - (m[0] + m[2]) / 2)}
                for nombre, m in zip(RUEDAS.values(), media)}

    def progreso(self):
        """Para que se vea que está midiendo, y por qué no cuenta una vuelta."""
        if self.rally:
            actual = "Esperando la salida del tramo." if not self._muestras or self._acabado == self._intento else \
                f"Tramo en curso: {round(100 * (self._pos or 0))} %." if not self._sucia else f"Este tramo no contará ({self._sucia}). El siguiente sí."
            return f"{self.aviso} {actual}".strip()
        if self._pos is None:
            return "Sal a pista para empezar a medir."
        actual = f"Vuelta en curso: {round(100 * self._pos)} %." if not self._sucia else f"Esta vuelta no contará ({self._sucia}). La siguiente sí."
        return f"{self.aviso} {actual}".strip()

    def resumen(self):
        with self.cerrojo:
            if self._cache is None and self.vueltas:
                ultima = self.vueltas[-1]
                self._cache = {
                    "vueltas_analizadas": len(self.vueltas),
                    "equilibrio_del_coche": {f"{f} de curvas {t}": f"{self.nombre_equilibrio(r)} ({r:+.1f} grados)" for (f, t), r in sorted(self.equilibrio().items())}
                    or ("en rally no se mide" if self.rally else "sin datos del volante en este juego"),
                    "ultima_vuelta_respecto_a_su_mejor": round(ultima.tiempo - self.mejor.tiempo, 2),
                    "donde_mas_pierde": [{**({} if self.rally else {"curva": c}), "donde": lugar(c, True).capitalize() if self.rally else "C" + self.llamar(c - 1)[1:], "segundos": round(s, 2),
                                          "diferencia_de_velocidad_kmh": round(v), "causa": p}
                                         for c, s, v, p in self.perdidas(ultima)[:3] if s > 0.03],
                    "habitos": self.habitos(), "temperatura_de_gomas": self.gomas(),
                    "curvas_del_tramo" if self.rally else "curvas_numeradas_desde_meta": len(self.curvas)}
            return self._cache or {}

    def frase_de_tramo(self, tiempo, pasada, anterior):
        """Al cruzar la meta de un tramo. anterior: su mejor tiempo hasta ahora, o None."""
        texto = f"Tramo en {simhub.hablado(tiempo)}."
        if pasada is None:
            return texto
        if not anterior:
            return texto + " Ya tenemos referencia."
        if tiempo < anterior:
            return texto + f" ¡Tu mejor tiempo aquí! Bajas {numero_hablado(anterior - tiempo)}."
        texto += f" A {numero_hablado(tiempo - anterior)} de tu mejor."
        peor = next((p for p in self.perdidas(pasada) if p[1] > 0.15), None)
        if peor:
            sitio, segundos, _, causa = peor
            texto += f" Donde más pierdes es en el {lugar(sitio, True)}, {numero_hablado(segundos)}" + (f": {causa}." if causa else ".")
        return texto

    def frase_de_vuelta(self, vuelta):
        """Comentario inmediato al acabar una vuelta de práctica o clasificación."""
        texto = f"{simhub.hablado(vuelta.tiempo)}."
        if vuelta is self.mejor:
            return texto + (" Tu mejor vuelta." if len(self.vueltas) > 1 else "")
        texto += f" A {vuelta.tiempo - self.mejor.tiempo:.1f} de tu mejor.".replace(".", ",", 1)
        peor = [p for p in self.perdidas(vuelta) if p[1] > 0.05][:1]
        if peor:
            curva, segundos, _, causa = peor[0]
            texto += f" Donde más pierdes es en la {self.llamar(curva - 1)}, {numero_hablado(segundos)}"
            texto += f": {causa}." if causa else "."
        return texto
