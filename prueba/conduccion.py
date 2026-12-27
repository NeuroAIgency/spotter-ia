"""Analiza cómo conduce el piloto y cómo se comporta el coche, vuelta a vuelta."""
import threading

import numpy as np

PUNTOS = 600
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
    def __init__(self, muestras, tiempo, gomas, valida=True):
        self.tiempo, self.gomas, self.valida = tiempo, gomas, valida
        datos = np.array(muestras, dtype=float)
        _, unicos = np.unique(np.maximum.accumulate(datos[:, 0]), return_index=True)
        datos = datos[unicos]
        self.crudo = {c: datos[:, i] for i, c in enumerate(CAMPOS)}
        rejilla = np.linspace(0, 1, PUNTOS)
        self.t = np.interp(rejilla, self.crudo["pos"], self.crudo["t"] - self.crudo["t"][0])
        self.v = np.interp(rejilla, self.crudo["pos"], self.crudo["v"])
        self.guinada = np.interp(rejilla, self.crudo["pos"], self.crudo["guinada"])


def buscar_curvas(vuelta):
    """Tramos donde el coche va apoyado hacia el mismo lado."""
    v = vuelta.v / 3.6
    lateral = suavizar(vuelta.guinada * v)
    tope = np.percentile(np.abs(lateral), 95)
    if tope <= 0:
        return []
    apoyado = np.where(np.abs(lateral) > 0.35 * tope, np.sign(lateral), 0)
    curvas, i = [], 0
    while i < PUNTOS:
        if apoyado[i] == 0:
            i += 1
            continue
        j = i
        while j + 1 < PUNTOS and (apoyado[j + 1] == apoyado[i] or (apoyado[j + 1:j + 5] == apoyado[i]).any()
                                  and not (apoyado[j + 1:j + 5] == -apoyado[i]).any()):
            j += 1
        if vuelta.t[j] - vuelta.t[i] > 0.7:
            vertice = i + int(np.argmin(vuelta.v[i:j + 1]))
            curvas.append({"inicio": i / (PUNTOS - 1), "vertice": vertice / (PUNTOS - 1), "fin": j / (PUNTOS - 1)})
        i = j + 1
    return curvas


class Conduccion:
    def __init__(self):
        self.cerrojo = threading.Lock()
        self.reiniciar(None)

    def reiniciar(self, clave):
        self.clave = clave
        self.vueltas = []
        self.mejor = None
        self.curvas = []
        self.largo = 0.0
        self._empezar("empezó a media vuelta")
        self._pos = None
        self._pendiente = None
        self._oficial = None
        self.aviso = ""
        self._cache = None

    def _empezar(self, sucia=""):
        self._muestras, self._gomas, self._sucia, self._valida = [], [], sucia, True
        self._comentadas = set()

    def muestra(self, lector, ahora):
        """Se llama con cada lectura. Devuelve la vuelta recién acabada si ha sido limpia."""
        if not lector.jugando():
            self._empezar("empezó a media vuelta")
            self._pos = None
            return None
        g, n = lector.datos, lector.datos["NewData"]
        clave = (g.get("GameName"), n.get("CarModel"), n.get("TrackName"), n.get("TrackConfig"))
        if clave != self.clave:
            with self.cerrojo:
                self.reiniciar(clave)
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
        self._muestras.append((pos, ahora, n.get("SpeedKmh") or 0, n.get("Throttle") or 0, n.get("Brake") or 0,
                               lector.giro if lector.giro is not None else np.nan, n.get("OrientationYawVelocity") or 0,
                               n.get("ABSActive") or 0, n.get("TCActive") or 0))
        if len(self._muestras) % 20 == 0:
            self._gomas.append([[n.get(f"TyreTemperature{r}{z}") or 0 for z in ("Inner", "Middle", "Outer")]
                                + [n.get(f"TyrePressure{r}") or 0] for r in RUEDAS])
        return acabada

    def _cerrar(self):
        m = self._muestras
        motivo = self._sucia or ("faltaron datos" if len(m) < 200 or m[0][0] > 0.05 or m[-1][0] < 0.95 else "")
        if motivo:
            self.aviso = f"La última vuelta no cuenta: {motivo}."
            return None
        vuelta = Vuelta(m, m[-1][1] - m[0][1], np.mean(self._gomas, axis=0) if self._gomas else None, self._valida)
        with self.cerrojo:
            if self.vueltas and vuelta.tiempo > 1.2 * min(v.tiempo for v in self.vueltas):
                self.aviso = "La última vuelta no cuenta: fue mucho más lenta que las demás."
                return None
            self.aviso = ""
            self.vueltas = (self.vueltas + [vuelta])[-8:]
            if self.mejor is None or vuelta.tiempo < self.mejor.tiempo:
                self.mejor = vuelta
                self.curvas = buscar_curvas(vuelta)
            self._cache = None
        return vuelta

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

    def equilibrio(self):
        """Grados de más que giran las ruedas respecto a lo que pide la curva: positivo subvira, negativo sobrevira."""
        a = self._volante_por_metro() if self.vueltas else None
        if a is None:
            return {}
        grupos = {}
        for vuelta in self.vueltas[-5:]:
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
        cortes = [max(0.0, c["inicio"] - 0.03) for c in self.curvas] + [1.0]
        return [(a, b) for a, b in zip(cortes, cortes[1:])]

    def _medir(self, c, tramo, vertice):
        """Dónde frena, a cuánto pasa y dónde vuelve a acelerar en un tramo."""
        pos, dentro = c["pos"], (c["pos"] >= tramo[0]) & (c["pos"] <= tramo[1])
        if dentro.sum() < 5:
            return None
        frenada = np.flatnonzero((pos > tramo[0] - 0.05) & (pos < vertice + 0.01) & (c["freno"] > 15))
        lenta = np.flatnonzero(dentro)[int(np.argmin(c["v"][dentro]))]
        gas = np.flatnonzero((pos >= pos[lenta]) & (pos <= tramo[1]) & (c["gas"] > 60))
        t = np.interp(tramo, pos, c["t"])
        return {"tiempo": t[1] - t[0], "minima": c["v"][lenta], "frena": pos[frenada[0]] if len(frenada) else None, "gas": pos[gas[0]] if len(gas) else None}

    def comparar_curva(self, i, crudo):
        """Cuánto pierde en la curva i respecto a su mejor vuelta y por qué: (segundos, causa, km/h de diferencia)."""
        tramo, vertice = self._tramos()[i], self.curvas[i]["vertice"]
        yo, ref = self._medir(crudo, tramo, vertice), self._medir(self.mejor.crudo, tramo, vertice)
        if not yo or not ref:
            return None
        metros = lambda k: (yo[k] - ref[k]) * self.largo if yo[k] is not None and ref[k] is not None and self.largo > 0 else 0
        perdido, velocidad = float(yo["tiempo"] - ref["tiempo"]), float(yo["minima"] - ref["minima"])
        tarde, antes = metros("gas"), -metros("frena")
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
            if i in self._comentadas or not fin <= self._pos < fin + 0.05:
                continue
            self._comentadas.add(i)
            datos = np.array(self._muestras, dtype=float)
            datos = datos[np.unique(np.maximum.accumulate(datos[:, 0]), return_index=True)[1]]
            r = self.comparar_curva(i, {c: datos[:, k] for k, c in enumerate(CAMPOS)})
            if r is None:
                return None
            perdido, causa, _ = r
            if perdido > 0.08 and causa:
                return f"Curva {i + 1}: {causa}."
            return f"Curva {i + 1}: bien, ganas {numero_hablado(-perdido)}." if perdido < -0.04 else None
        return None

    # --- dónde pierde el piloto ----------------------------------------------
    def perdidas(self, vuelta):
        """Segundos perdidos por curva, con su salida, respecto a su mejor vuelta."""
        if self.mejor is None or vuelta is self.mejor or not self.curvas:
            return []
        r = []
        for i in range(len(self.curvas)):
            c = self.comparar_curva(i, vuelta.crudo)
            if c:
                r.append((i + 1, c[0], c[2], c[1]))
        return sorted(r, key=lambda x: -x[1])

    def variacion_de_frenada(self, largo):
        """Metros que varía de vuelta en vuelta el punto donde empieza a frenar, en la curva típica."""
        with self.cerrojo:
            if largo <= 0 or len(self.vueltas) < 4:
                return None
            variaciones = []
            for i, curva in enumerate(self.curvas):
                desde = max(self.curvas[i - 1]["vertice"] if i else 0.0, curva["vertice"] - 0.12)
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
            minimas = [[v.v[int(c["inicio"] * (PUNTOS - 1)):int(c["fin"] * (PUNTOS - 1)) + 1].min() for v in self.vueltas]
                       for c in self.curvas]
            if minimas:
                i = int(np.argmax(np.std(minimas, axis=1)))
                h["curva_mas_irregular"] = {"curva": i + 1, "variacion_kmh": round(float(np.std(minimas[i])), 1)}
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
                    or "sin datos del volante en este juego",
                    "ultima_vuelta_respecto_a_su_mejor": round(ultima.tiempo - self.mejor.tiempo, 2),
                    "donde_mas_pierde": [{"curva": c, "segundos": round(s, 2), "velocidad_minima_kmh": round(v), "causa": p}
                                         for c, s, v, p in self.perdidas(ultima)[:3] if s > 0.03],
                    "habitos": self.habitos(), "temperatura_de_gomas": self.gomas(),
                    "curvas_numeradas_desde_meta": len(self.curvas)}
            return self._cache or {}

    def frase_de_vuelta(self, vuelta):
        """Comentario inmediato al acabar una vuelta de práctica o clasificación."""
        t = vuelta.tiempo
        texto = f"{int(t // 60)} {int(t % 60):02d} con {int(t * 10 % 10)}."
        if vuelta is self.mejor:
            return texto + (" Tu mejor vuelta." if len(self.vueltas) > 1 else "")
        texto += f" A {vuelta.tiempo - self.mejor.tiempo:.1f} de tu mejor.".replace(".", ",", 1)
        peor = [p for p in self.perdidas(vuelta) if p[1] > 0.05][:1]
        if peor:
            curva, segundos, _, causa = peor[0]
            texto += f" Donde más pierdes es en la curva {curva}, {numero_hablado(segundos)}"
            texto += f": {causa}." if causa else "."
        return texto
