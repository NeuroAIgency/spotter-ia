"""Lo que Le Mans Ultimate cuenta y SimHub no pasa a los de todos: la energía virtual, el híbrido, los ajustes del volante, los límites de pista, la goma por dentro, los daños y la previsión de lluvia.

Sale de dos sitios del propio juego: su memoria (lmu_memoria.py) y su dirección local. Si la memoria no se deja leer, lo básico se pide a SimHub,
que desde su versión 9.13 la deja en otro sitio que antes: por eso cada dato se busca primero en el nuevo."""
import json
import threading
import time
import urllib.request

import lmu_memoria

JUEGOS = ("lmu", "lemansultimate")
RUEDAS = ("delantera izquierda", "delantera derecha", "trasera izquierda", "trasera derecha")
_T = "PlayerNativeTelemetry."
PIDE = {"energia": _T + "mVirtualEnergy", "caliente": _T + "mOverheating", "anulada": _T + "mLapInvalidated",
        **{f"abolladura{i}": f"{_T}mDentSeverity{i:02d}" for i in range(1, 9)}, **{f"suelta{i}": f"{_T}mWheel{i:02d}.mDetached" for i in range(1, 5)}, **{f"pinchada{i}": f"{_T}mWheel{i:02d}.mFlat" for i in range(1, 5)}}
# Lo que se cambia desde el volante: cómo se llama en el juego y cómo se lo decimos al piloto.
AJUSTES = (("mTC", "Control de tracción"), ("mTCSlip", "TC, deslizamiento"), ("mTCCut", "TC, corte"), ("mABS", "ABS"), ("mMotorMap", "Mapa motor"), ("mMigration", "Migración de frenada"), ("mFrontAntiSway", "Barra delantera"), ("mRearAntiSway", "Barra trasera"))
COMPUESTOS = {0: "blando", 1: "medio", 2: "duro", 3: "lluvia"}
ELECTRICO = {1: "en espera", 2: "empuja", 3: "recupera"}
AGARRE = {0: "verde", 1: "bajo", 2: "medio", 3: "alto", 4: "saturado"}
CADA = 10                 # segundos entre preguntas a la dirección local: es más despacio que lo que cambia, y al juego no le molesta
TRAMOS = (("START", "al empezar"), ("NODE_25", "al primer cuarto"), ("NODE_50", "hacia la mitad"), ("NODE_75", "en el último tercio"), ("FINISH", "al final"))
LLOVERA = 50              # por ciento a partir del cual merece la pena avisar


def es(juego):
    return (juego or "").lower() in JUEGOS


def _grados(kelvin):
    return round(kelvin - 273.15) if 200 < kelvin < 700 else None


class Local:
    """La dirección local del juego. Pregunta en su hilo; lo que no entiende, lo deja como estaba."""
    BASE = "http://127.0.0.1:6397"

    def __init__(self, base=None):
        self.base, self.sabe, self._hilo, self._en = base or self.BASE, {}, None, -1e9

    def _pedir(self, ruta):
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(self.base + ruta, timeout=3) as r:
            return json.loads(r.read(2_000_000))

    def mirar(self, ahora):
        if ahora - self._en >= CADA and not (self._hilo and self._hilo.is_alive()):
            self._en = ahora
            self._hilo = threading.Thread(target=self.preguntar, daemon=True)
            self._hilo.start()

    def preguntar(self):
        for ruta, entiende in (("/rest/garage/UIScreen/DriverHandOffStintEnd", self._desgastes), ("/rest/strategy/pitstop-estimate", self._parada), ("/rest/sessions/weather", self._cielo)):
            try:
                entiende(self._pedir(ruta))
            except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
                pass   # ese dato no está en esta versión, o no ahora

    def _desgastes(self, d):
        w = d["wearables"]
        aero = float(w["body"]["aero"])
        if 0 <= aero <= 1:
            self.sabe["aero"] = round(100 * aero)
        frenos = [float(x) for x in w["brakes"][:4]]
        if len(frenos) == 4 and all(0 < x < 0.1 for x in frenos):   # el grosor del disco, en metros
            self.sabe["frenos"] = [round(1000 * x, 1) for x in frenos]
        muelles = [float(x) for x in w["suspension"][:4]]
        if len(muelles) == 4 and all(0 <= x <= 1 for x in muelles):
            self.sabe["suspension"] = [round(100 * x) for x in muelles]

    def _parada(self, d):
        total, arreglo = float(d["total"]), float(d.get("damage") or 0)
        if 0 <= arreglo <= total < 3600:
            self.sabe["parada"], self.sabe["arreglo"] = round(total), round(arreglo)

    def _cielo(self, d):
        self.sabe["cielo"] = {de: [min(100, max(0, round(float(d[de][n]["WNV_RAIN_CHANCE"]["currentValue"])))) for n, _ in TRAMOS] for de in ("PRACTICE", "QUALIFY", "RACE") if de in d}

    def lluvia(self, sesion):
        """Lo que dan para la sesión en la que se está: cinco tantos por ciento, repartidos a lo largo de ella."""
        s = (sesion or "").lower()
        return (self.sabe.get("cielo") or {}).get("RACE" if "race" in s else "QUALIFY" if "qual" in s else "PRACTICE")

    def olvidar(self):
        self.sabe, self._en = {}, -1e9


class Mas:
    """Todo lo de aparte. Con la memoria del juego llega entero en cada lectura; sin ella, un dato cada vez por turnos."""

    def __init__(self, memoria=None, local=None):
        self.memoria, self.local = memoria or lmu_memoria.Memoria(), local or Local()
        self.reiniciar(None)

    def reiniciar(self, sesion):
        self.sesion, self.valores, self._turno, self._tope = sesion, {}, 0, 0.0
        self._vuelta, self._al_empezar, self._boxes, self.gastos = None, None, False, []
        self.leido, self._fallos = None, 0
        self._pasos, self._dicho_lluvia, self._entro = None, False, None
        self.local.olvidar()

    # --- leer -----------------------------------------------------------------------------------------------
    def leer(self, juego):
        """De golpe, de la memoria del juego. Devuelve si ha podido; si no, hay que pedírselo a SimHub."""
        if not es(juego):
            if self.leido:
                self.leido = None
                self.memoria.soltar()
            return True   # no hay nada que pedir
        try:
            nuevo = self.memoria.leer()
        except (OSError, ValueError):
            nuevo = None
        if nuevo is None:
            self._fallos += 1
            if self._fallos > 40:      # un par de segundos sin ella: lo de antes ya no vale
                self.leido = None
            if self._fallos % 200 == 0:
                self.memoria.soltar()  # el juego se ha podido cerrar y volver a abrir
            return self.leido is not None
        self.leido, self._fallos = nuevo, 0
        t = nuevo[2]
        self.recibir("energia", float(t.mVirtualEnergy))
        self.valores.update(caliente=bool(t.mOverheating), anulada=bool(t.mLapInvalidated), **{f"abolladura{i + 1}": t.mDentSeverity[i] for i in range(8)},
                            **{f"suelta{i + 1}": bool(r.mDetached) for i, r in enumerate(t.mWheel)}, **{f"pinchada{i + 1}": bool(r.mFlat) for i, r in enumerate(t.mWheel)})
        return True

    def siguiente(self, juego):
        """(nombre, dónde está) de lo que toca pedir ahora a SimHub, o None."""
        if not es(juego):
            return None
        self._turno = (self._turno + 1) % (len(PIDE) + 4)
        nombre = list(PIDE)[self._turno] if self._turno < len(PIDE) else "energia"   # la energía, más a menudo
        return nombre, PIDE[nombre]

    def recibir(self, nombre, valor):
        if isinstance(valor, (bool, int, float)):
            self.valores[nombre] = valor
            if nombre == "energia":
                self._tope = max(self._tope, float(valor))

    def seguir(self, datos, ahora=None):
        n = datos.get("NewData") or {}
        if not es(datos.get("GameName")):
            return
        if datos.get("SessionId") != self.sesion:
            leido = self.leido
            self.reiniciar(datos.get("SessionId"))
            self.leido = leido
        self.local.mirar(time.monotonic() if ahora is None else ahora)
        queda, vuelta = self.queda, n.get("CompletedLaps") or 0
        self._boxes = self._boxes or bool(n.get("IsInPitLane") or n.get("IsInPit"))
        if queda is None:
            return
        if vuelta != self._vuelta:
            gasto = self._al_empezar - queda if self._al_empezar is not None and vuelta == (self._vuelta or 0) + 1 else 0
            if 0.2 < gasto < 60 and not self._boxes:
                self.gastos = (self.gastos + [gasto])[-5:]
            self._vuelta, self._al_empezar, self._boxes = vuelta, queda, False

    def sucesos(self, datos, ahora, llueve=False):
        """Lo que merece un aviso: que se acaban los límites de pista, y que dan lluvia para la carrera."""
        n, r = datos.get("NewData") or {}, []
        if not es(datos.get("GameName")):
            return r
        x = self.limites()
        if x:
            antes, self._pasos = self._pasos, x["pasos"]
            if antes is not None and x["pasos"] > antes and x["pasos"] >= x["tope"] / 2:
                r.append({"tipo": "limites_a_punto" if x["quedan"] <= 1 else "limites_de_pista", "datos": {"puntos": _coma(x["puntos"]), "maximo": _coma(x["maximo"])}})
        self._entro = ahora if self._entro is None else self._entro
        dan = self.local.lluvia(n.get("SessionTypeName"))
        if dan and not self._dicho_lluvia and "race" in (n.get("SessionTypeName") or "").lower() and ahora - self._entro > 12:
            self._dicho_lluvia = True
            i = next((i for i, p in enumerate(dan) if p >= LLOVERA), None)
            if i is not None and not llueve:
                r.append({"tipo": "dan_lluvia", "datos": {"cuando": TRAMOS[i][1], "porcentaje": dan[i]}})
        return r

    # --- lo que se sabe -----------------------------------------------------------------------------------------
    @property
    def queda(self):
        """Energía virtual, en tanto por ciento. None si el coche no la usa."""
        if not self._tope or "energia" not in self.valores:
            return None
        return float(self.valores["energia"]) * (100 if self._tope <= 1.5 else 1)   # según la versión, de 0 a 1 o de 0 a 100

    @property
    def por_vuelta(self):
        return sum(self.gastos) / len(self.gastos) if self.gastos else None

    def ajustes(self):
        """[(clave, nombre, puesto, máximo)] de lo que ese coche deja cambiar desde el volante."""
        t = self.leido and self.leido[2]
        return [(c, nombre, getattr(t, c), getattr(t, c + "Max")) for c, nombre in AJUSTES if getattr(t, c + "Max") > 0] if t else []

    def limites(self):
        """Los límites de pista. El juego los cuenta en pasos y los enseña en puntos."""
        if not self.leido:
            return None
        info, _, t = self.leido
        por, tope = info.mTrackLimitsStepsPerPoint, info.mTrackLimitsStepsPerPenalty
        if not por or not tope or tope > 200:
            return None
        return {"pasos": t.mTrackLimitsSteps, "tope": tope, "quedan": max(0, tope - t.mTrackLimitsSteps), "puntos": t.mTrackLimitsSteps / por, "maximo": tope / por}

    def hibrido(self):
        t = self.leido and self.leido[2]
        if not t or not t.mElectricBoostMotorState:
            return None
        return {"bateria": round(100 * min(1.0, max(0.0, t.mBatteryChargeFraction))), "estado": ELECTRICO.get(t.mElectricBoostMotorState, ""), "recupera": round(abs(t.mRegen), 1), "motor": round(t.mElectricBoostMotorTemperature) or None, "agua": round(t.mElectricBoostWaterTemperature) or None}

    def gomas(self):
        """Por rueda: compuesto, temperatura ideal, y cómo está por dentro."""
        t = self.leido and self.leido[2]
        if not t:
            return None
        r = []
        for w in t.mWheel:
            ideal = w.mOptimalTemp - 273.15 if w.mOptimalTemp > 200 else w.mOptimalTemp
            r.append({"compuesto": COMPUESTOS.get(w.mCompoundType, ""), "ideal": round(ideal) if 20 < ideal < 160 else None, "carcasa": _grados(w.mTireCarcassTemperature), "dentro": _grados(sum(w.mTireInnerLayerTemperature) / 3),
                      "carga": round(w.mTireLoad), "presion_freno": round(100 * min(1.0, max(0.0, w.mBrakePressure))), "altura": round(1000 * w.mRideHeight)})
        return r

    def pista(self):
        return {"agarre": AGARRE.get(self.leido[0].mTrackGripLevel, "")} if self.leido else {}

    def resumen(self):
        """Lo de la energía, para el ingeniero."""
        if self.queda is None:
            return None
        r = {"queda_por_ciento": round(self.queda)}
        if self.por_vuelta:
            r.update(gasto_por_vuelta=round(self.por_vuelta, 1), vueltas_que_da=round(self.queda / self.por_vuelta, 1))
        r["nota"] = "es la energía permitida por el reglamento: si se acaba antes que la gasolina, hay que parar igual. Manda la que dé para menos vueltas"
        return r

    def para_la_ia(self, sesion=""):
        """El resto, para el ingeniero. Solo lo que haya."""
        r, s = {}, self.local.sabe
        if a := self.ajustes():
            r["ajustes_del_volante"] = {nombre: f"{v} de {tope}" for _, nombre, v, tope in a}
        if h := self.hibrido():
            r["hibrido"] = {"bateria_por_ciento": h["bateria"], "motor_electrico": h["estado"], "recuperacion_kw": h["recupera"], "temperatura_del_motor": h["motor"]}
        if x := self.limites():
            r["limites_de_pista"] = f"{_coma(x['puntos'])} de {_coma(x['maximo'])} puntos; al llegar al tope, sanción"
        if (g := self.gomas()) and g[0]["ideal"]:
            r["gomas_por_dentro"] = {nombre: {"compuesto": w["compuesto"], "temperatura_ideal": w["ideal"], "carcasa": w["carcasa"]} for nombre, w in zip(RUEDAS, g)}
        if self.pista().get("agarre"):
            r["agarre_de_la_pista"] = self.pista()["agarre"]
        if self.leido:
            t = self.leido[2]
            r["reparto_de_frenada_delante"] = round(100 - 100 * t.mRearBrakeBias, 1)
        if s.get("frenos"):
            r["grosor_de_los_frenos_mm"] = dict(zip(RUEDAS, s["frenos"]))
        if s.get("parada"):
            r["parada_prevista_por_el_juego"] = {"segundos": s["parada"], "de_ellos_reparando": s["arreglo"]}
        if dan := self.local.lluvia(sesion):
            r["probabilidad_de_lluvia_por_ciento"] = {cuando: p for (_, cuando), p in zip(TRAMOS, dan)}
        return r or None

    def danos(self):
        v, r = self.valores, {}
        sueltas = [RUEDAS[i - 1] for i in range(1, 5) if v.get(f"suelta{i}")]
        pinchadas = [RUEDAS[i - 1] for i in range(1, 5) if v.get(f"pinchada{i}") and not v.get(f"suelta{i}")]
        golpes = [v.get(f"abolladura{i}") or 0 for i in range(1, 9)]
        if sueltas:
            r["ruedas_perdidas"] = sueltas
        if pinchadas:
            r["ruedas_pinchadas"] = pinchadas
        if any(golpes):
            r["carroceria"] = f"{sum(1 for g in golpes if g)} zonas golpeadas de 8" + (", alguna muy fuerte" if max(golpes) >= 2 else "")
        if self.local.sabe.get("aero"):
            r["aerodinamica_perdida_por_ciento"] = self.local.sabe["aero"]
        if any(x >= 2 for x in self.local.sabe.get("suspension") or ()):
            r["suspension_danada_por_ciento"] = {n: x for n, x in zip(RUEDAS, self.local.sabe["suspension"]) if x >= 2}
        if v.get("caliente"):
            r["motor"] = "demasiado caliente"
        return r or ("ninguno" if v else "todavía no los sé")

    def pantalla(self, sesion=""):
        """La caja de Le Mans Ultimate de la pestaña Telemetría, o None si no se puede leer su memoria."""
        if not self.leido:
            return None
        s, x = self.local.sabe, self.limites()
        dan = self.local.lluvia(sesion)
        return {"ajustes": [{"nombre": n, "v": v, "tope": tope} for _, n, v, tope in self.ajustes()], "hibrido": self.hibrido(), "gomas": self.gomas(), "energia": None if self.queda is None else round(self.queda, 1), "gasto": self.por_vuelta and round(self.por_vuelta, 2),
                "limites": x and {"puntos": round(x["puntos"], 2), "maximo": round(x["maximo"], 2), "parte": min(1.0, x["pasos"] / x["tope"])}, "agarre": self.pista()["agarre"],
                "lluvia": dan and [{"cuando": c, "p": p} for (_, c), p in zip(TRAMOS, dan)], "aero": s.get("aero"), "suspension": s.get("suspension"), "frenos": s.get("frenos"), "parada": s.get("parada"), "arreglo": s.get("arreglo")}

    def todo(self):
        """Cada dato de la memoria del juego con su nombre, para la lista completa."""
        return lmu_memoria.todo(self.leido) if self.leido else {}


def _coma(x):
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def util(lector, consumo):
    """(gasolina que sirve, depósito que sirve): si la energía da para menos vueltas que la gasolina, el resto de la gasolina no cuenta."""
    n = lector.datos["NewData"]
    hay, deposito, mas = n.get("Fuel") or 0, n.get("MaxFuel") or 0, getattr(lector, "mas", None)
    if mas is None or mas.queda is None or not mas.por_vuelta or not consumo:
        return hay, deposito
    lleno = 100 / mas.por_vuelta * consumo
    return min(hay, mas.queda / mas.por_vuelta * consumo), min(deposito, lleno) if deposito else deposito
