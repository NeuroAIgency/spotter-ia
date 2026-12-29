"""Lo que Le Mans Ultimate cuenta en sus datos en bruto y SimHub no pasa a los de todos: la energía virtual, los daños y el estado del motor.

SimHub, desde su versión 9.13, lee la memoria nueva del juego y la deja en otro sitio que antes: por eso cada dato se busca primero en el nuevo."""
JUEGOS = ("lmu", "lemansultimate")
RUEDAS = ("delantera izquierda", "delantera derecha", "trasera izquierda", "trasera derecha")
_T = "PlayerNativeTelemetry."
PIDE = {"energia": _T + "mVirtualEnergy", "caliente": _T + "mOverheating", "anulada": _T + "mLapInvalidated",
        **{f"abolladura{i}": f"{_T}mDentSeverity{i:02d}" for i in range(1, 9)}, **{f"suelta{i}": f"{_T}mWheel{i:02d}.mDetached" for i in range(1, 5)}, **{f"pinchada{i}": f"{_T}mWheel{i:02d}.mFlat" for i in range(1, 5)}}


def es(juego):
    return (juego or "").lower() in JUEGOS


class Mas:
    """Un dato por lectura, por turnos: así no se retrasa lo demás. En un segundo ha dado la vuelta."""

    def __init__(self):
        self.reiniciar(None)

    def reiniciar(self, sesion):
        self.sesion, self.valores, self._turno, self._tope = sesion, {}, 0, 0.0
        self._vuelta, self._al_empezar, self._boxes, self.gastos = None, None, False, []

    def siguiente(self, juego):
        """(nombre, dónde está) de lo que toca pedir ahora, o None."""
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

    def seguir(self, datos):
        n = datos.get("NewData") or {}
        if not es(datos.get("GameName")):
            return
        if datos.get("SessionId") != self.sesion:
            self.reiniciar(datos.get("SessionId"))
        queda, vuelta = self.queda, n.get("CompletedLaps") or 0
        self._boxes = self._boxes or bool(n.get("IsInPitLane") or n.get("IsInPit"))
        if queda is None:
            return
        if vuelta != self._vuelta:
            gasto = self._al_empezar - queda if self._al_empezar is not None and vuelta == (self._vuelta or 0) + 1 else 0
            if 0.2 < gasto < 60 and not self._boxes:
                self.gastos = (self.gastos + [gasto])[-5:]
            self._vuelta, self._al_empezar, self._boxes = vuelta, queda, False

    @property
    def queda(self):
        """Energía virtual, en tanto por ciento. None si el coche no la usa."""
        if not self._tope or "energia" not in self.valores:
            return None
        return float(self.valores["energia"]) * (100 if self._tope <= 1.5 else 1)   # según la versión, de 0 a 1 o de 0 a 100

    @property
    def por_vuelta(self):
        return sum(self.gastos) / len(self.gastos) if self.gastos else None

    def resumen(self):
        if self.queda is None:
            return None
        r = {"queda_por_ciento": round(self.queda)}
        if self.por_vuelta:
            r.update(gasto_por_vuelta=round(self.por_vuelta, 1), vueltas_que_da=round(self.queda / self.por_vuelta, 1))
        r["nota"] = "es la energía permitida por el reglamento: si se acaba antes que la gasolina, hay que parar igual. Manda la que dé para menos vueltas"
        return r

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
        if v.get("caliente"):
            r["motor"] = "demasiado caliente"
        return r or ("ninguno" if v else "todavía no los sé")


def util(lector, consumo):
    """(gasolina que sirve, depósito que sirve): si la energía da para menos vueltas que la gasolina, el resto de la gasolina no cuenta."""
    n = lector.datos["NewData"]
    hay, deposito, mas = n.get("Fuel") or 0, n.get("MaxFuel") or 0, getattr(lector, "mas", None)
    if mas is None or mas.queda is None or not mas.por_vuelta or not consumo:
        return hay, deposito
    lleno = 100 / mas.por_vuelta * consumo
    return min(hay, mas.queda / mas.por_vuelta * consumo), min(deposito, lleno) if deposito else deposito
