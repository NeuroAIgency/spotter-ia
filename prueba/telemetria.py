"""Lo que se enseña dibujado en la pestaña Telemetría: pocos datos, los que sirven al volante, y cada uno con su «bien o mal» cuando hay con qué juzgarlo."""
RUEDAS = ("FrontLeft", "FrontRight", "RearLeft", "RearRight")
CENTRO = 3.0            # grados entre el centro de la goma y sus bordes: lo mismo que mira el taller para tocar la presión
PIERDE = 0.85           # por debajo de esta parte de lo que llegó a tener, está perdiendo aire
# Competizione no da la goma por zonas. Las guías coinciden en unos 26 a 27 en seco, y 29,5 a 31 con las de lluvia: con holgura, porque no todas dicen lo mismo.
DE_ACC = ((25.5, "baja"), (28.0, "bien"), (29.3, "alta"), (31.2, ""), (999, "alta"))
DE_ACC_AGUA = ((29.0, "baja"), (31.5, "bien"), (999, "alta"))
TEMPERATURA = ((60, "fria"), (105, "bien"), (118, "ojo"), (999, "mal"))
FRENO = ((130, "fria"), (650, "bien"), (800, "ojo"), (9999, "mal"))
AGUA = ((60, "fria"), (105, "bien"), (113, "ojo"), (999, "mal"))
ACEITE = ((60, "fria"), (125, "bien"), (138, "ojo"), (999, "mal"))


def _n(x, cifras=1):
    return round(float(x), cifras) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) < 1e7 else None


def _con_ideal(t, ideal):
    """Lo mismo que TEMPERATURA, cuando el juego dice a cuántos grados va mejor ese compuesto."""
    return _tramo(t, ((ideal - 25, "fria"), (ideal + 15, "bien"), (ideal + 30, "ojo"), (999, "mal")))


def _tramo(valor, pasos):
    return next(nombre for tope, nombre in pasos if valor < tope) if valor else ""


class Directo:
    """Recuerda lo justo de la sesión para saber si una rueda pierde aire y cuánto se ha girado el volante como mucho."""

    def __init__(self):
        self._de, self._tope, self._giro = None, {}, 0.0

    def presion(self, n, rueda, juego, psi, agua=None):
        """«baja», «bien», «alta», «pierde» o vacío si no hay con qué juzgarla."""
        p = n.get("TyrePressure" + rueda) or 0
        if p <= 0:
            return ""
        tope = self._tope[rueda] = max(self._tope.get(rueda, 0), p)
        if psi > 8 and p < PIERDE * tope and all((n.get("TyrePressure" + r) or 0) > PIERDE * self._tope.get(r, 0) for r in RUEDAS if r != rueda):
            return "pierde"
        dentro, centro, fuera = (n.get(f"TyreTemperature{rueda}{z}") or 0 for z in ("Inner", "Middle", "Outer"))
        # Si las tres son iguales, el juego no las distingue. Y en frío no dicen nada.
        if min(dentro, centro, fuera) > 45 and max(dentro, centro, fuera) - min(dentro, centro, fuera) > 0.2:
            d = centro - (dentro + fuera) / 2
            return "alta" if d > CENTRO else "baja" if d < -CENTRO else "bien"
        return _tramo(psi, DE_ACC if not agua else DE_ACC_AGUA) if juego == "assettocorsacompetizione" else ""

    def leer(self, lector, danos=None):
        """Todo lo que se dibuja, o None sin juego."""
        if not lector.jugando():
            return None
        g, n = lector.datos, lector.datos["NewData"]
        juego = (g.get("GameName") or "").lower()
        de = (juego, g.get("SessionId"), n.get("CarModel"))
        if de != self._de or n.get("IsInPitLane") or n.get("IsInPit"):   # en boxes se cambian: se empieza de cero
            self._de, self._tope = de, {}
        grados = (lambda x: (x - 32) / 1.8) if n.get("TemperatureUnit") == "Fahrenheit" else (lambda x: x)
        cielo = getattr(lector, "clima", None)
        temp = lambda clave: round(grados(n[clave])) if _n(n.get(clave)) else None
        suyas = lector.mas.gomas() if getattr(lector, "mas", None) and hasattr(lector.mas, "gomas") and not lector.banco else None
        ruedas = []
        for i, r in enumerate(RUEDAS):
            ideal = suyas[i]["ideal"] if suyas else None
            juzga = (lambda x, ideal=ideal: _con_ideal(x, ideal)) if ideal else (lambda x: _tramo(x, TEMPERATURA))
            p = _n(n.get("TyrePressure" + r)) or None
            # Según la opción de SimHub llega en psi, en bar o en kPa: se reconoce por el tamaño.
            psi = 0 if not p else p * 14.5 if p < 6 else p / 6.895 if p > 75 else p
            zonas = [temp(f"TyreTemperature{r}{z}") for z in ("Inner", "Middle", "Outer")]
            t = temp("TyreTemperature" + r)
            ruedas.append({"presion": _n(n.get("TyrePressure" + r), 2 if p and p < 6 else 1) or None, "unidad": "bar" if p and p < 6 else "kPa" if p and p > 75 else "psi", "como": self.presion(n, r, juego, psi, cielo.gomas_de_agua(n) if cielo else None),
                           "temp": t, "ideal": ideal, "tono": juzga(t), "zonas": [{"t": z, "tono": juzga(z)} for z in zonas] if all(zonas) and max(zonas) != min(zonas) else None,
                           "goma": round(n.get("TyreWear" + r) or 0) or None, "freno": temp("BrakeTemperature" + r), "tono_freno": _tramo(temp("BrakeTemperature" + r), FRENO)})
        hay, gasto, quedan = n.get("Fuel") or 0, lector.consumo, lector.distancia_restante() if not lector.rally else None
        pide = gasto * quedan if gasto and quedan and "race" in (n.get("SessionTypeName") or "").lower() else None
        dan = hay / gasto if gasto else None
        agua, aceite = temp("WaterTemperature"), temp("OilTemperature")
        giro = getattr(lector, "giro", None)
        if giro is not None:
            # Cada juego lo da a su manera, en grados, en radianes o de -1 a 1: se enseña respecto a lo más que se ha girado.
            self._giro = max(self._giro, abs(giro), 1.0 if abs(giro) <= 1 else 0)
        energia = getattr(lector.mas, "queda", None)
        nivel = lambda clave: n[clave] if isinstance(n.get(clave), (int, float)) and n[clave] >= 0 else None
        return {
            "ruedas": ruedas, "danos": danos, "lados": [bool((n.get("SpotterCarLeft") or 0) > 0), bool((n.get("SpotterCarRight") or 0) > 0)],
            "gasolina": {"hay": _n(hay), "cabe": _n(n.get("MaxFuel")) or None, "unidad": "gal" if "Gal" in str(n.get("FuelUnit")) else "L", "gasto": _n(gasto, 2), "vueltas": _n(dan), "pide": _n(pide), "energia": round(energia) if energia is not None else None,
                         "tono": "" if dan is None and pide is None else "mal" if dan is not None and dan < 1.5 and not (pide is not None and hay >= pide) else "ojo" if pide is not None and hay < pide or dan is not None and dan < 3 and not (pide is not None and hay >= pide) else "bien"} if hay or n.get("MaxFuel") else None,
            "motor": {"rpm": round(n.get("Rpms") or 0), "tope": round(n.get("CarSettings_MaxRPM") or n.get("MaxRpm") or 0) or None, "marcha": str(n.get("Gear") or "N"), "velocidad": round(n.get("SpeedLocal") or n.get("SpeedKmh") or 0), "unidad": "mph" if n.get("SpeedLocalUnit") == "MPH" else "km/h",
                      "agua": agua, "tono_agua": _tramo(agua, AGUA), "aceite": aceite, "tono_aceite": _tramo(aceite, ACEITE)},
            "pedales": [round(n.get(k) or 0) for k in ("Throttle", "Brake", "Clutch")], "giro": None if giro is None else round(max(-1.0, min(1.0, giro / self._giro)) if self._giro else 0.0, 3),
            "g": [_n(n.get("AccelerationSway"), 2), _n(n.get("AccelerationSurge"), 2)] if n.get("AccelerationSway") is not None and n.get("AccelerationSurge") is not None else None,
            "ayudas": {"tc": nivel("TCLevel"), "abs": nivel("ABSLevel"), "tc_actua": bool(n.get("TCActive")), "abs_actua": bool(n.get("ABSActive")), "reparto": _n(n.get("BrakeBias")) or None, "limitador": bool(n.get("PitLimiterOn"))},
            "tiempo": cielo.pantalla() if cielo else None,
            "lmu": lector.mas.pantalla(n.get("SessionTypeName")) if suyas else None,
            "pista": {"aire": temp("AirTemperature"), "asfalto": temp("RoadTemperature"), "bandera": n.get("Flag_Name") if n.get("Flag_Name") not in (None, "", "None") else None},
            "mas": {k: v for k, v in (("Turbo", _n(n.get("TurboBar"), 2) and f"{n['TurboBar']:.2f} bar"), ("Presión de aceite", _n(n.get("OilPressure")) and f"{n['OilPressure']:.1f}"), ("Mapa motor", nivel("EngineMap")), ("Batería", _n(n.get("ERSPercent")) and f"{n['ERSPercent']:.0f} %"),
                                      ("Embrague", f"{round(n.get('Clutch') or 0)} %"), ("Revoluciones", f"{round(n.get('Rpms') or 0)}"), ("Vuelta válida", None if n.get("IsLapValid") is None else "Sí" if n["IsLapValid"] else "No")) if v not in (None, 0, False)},
        }
