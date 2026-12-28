"""Cuando le dan un golpe o se sale: primero el piloto, luego volver a pista sin que le lleven por delante, y solo después los puestos.

Mientras dura, nadie le canta adelantamientos. Al volver a rodar se le dice de una vez dónde ha quedado."""
import collections

ESPERA_COCHE = "Espera, viene coche"
VIA_LIBRE = "Libre, puedes volver"
CALLAR = ("adelantamiento", "puesto_perdido", "cazando", "presion", "rival_a_boxes", "mejor_vuelta", "gomas_gastadas")
TOPE = 60           # como mucho, esto dura un percance
HUECO = 7           # segundos libres por detrás para poder volver


class Percance:
    def __init__(self):
        self.reiniciar()

    def reiniciar(self, sesion=None):
        self.sesion, self.desde, self.puesto = sesion, None, None
        self._velocidades, self._puestos = collections.deque(maxlen=60), collections.deque(maxlen=160)
        self._lento = self._rodando = None
        self._trafico, self._rapido, self._hasta, self.impacto = None, -1e9, -1e9, -1e9

    @property
    def activo(self):
        return self.desde is not None

    def mirar(self, ahora, v):
        """En cada lectura, no cuatro veces por segundo: un golpe dura un instante. Devuelve si acaba de haber uno.
        Busca un cambio de velocidad que ni el motor ni los frenos pueden dar: contra algo, o empujado por detrás."""
        self._velocidades.append((ahora, v))
        despues = ahora
        for t, antes in list(reversed(self._velocidades))[1:]:
            if despues - t > 0.16 or ahora - t > 0.27:   # con un hueco en los datos no se puede saber
                return False
            despues = t
            if ahora - t >= 0.09 and (antes - v > 55 or v - antes > 20 and antes > 50) and abs(antes - v) < 160:
                nuevo, self.impacto = ahora - self.impacto > 1, ahora
                return nuevo
        return False

    def _viene_alguien(self, lector, n, ritmo):
        """Si el primero que llega por detrás pasa por aquí en unos segundos. Se cuenta por sitio en la pista: con el coche parado, las distancias en segundos engañan."""
        aqui = n.get("TrackPositionPercent") or 0
        for o in lector.rivales:
            donde = o.get("TrackPositionPercent")
            if o.get("IsPlayer") or donde is None or o.get("IsCarInPitLane") or o.get("IsCarInPit") or not o.get("IsConnected", True):
                continue
            if (aqui - donde) % 1 * ritmo < HUECO:
                return True
        return False

    def seguir(self, lector, sucesos, ahora, esperada=None, ritmo=0.0):
        """Filtra lo que se iba a decir y añade lo que toca. esperada: a cuánto se pasa por ese sitio normalmente. Devuelve (sucesos, aviso corto o None)."""
        g, n = lector.datos, lector.datos.get("NewData") or {}
        if g.get("SessionId") != self.sesion:
            self.reiniciar(g.get("SessionId"))
        if not lector.jugando() or lector.rally or g.get("GamePaused") or g.get("GameReplay") or "race" not in (n.get("SessionTypeName") or "").lower():
            self.reiniciar(self.sesion)
            return sucesos, None
        v, puesto = n.get("SpeedKmh") or 0, n.get("Position") or 0
        self._puestos.append((ahora, puesto))
        if n.get("IsInPitLane") or n.get("IsInPit") or n.get("Flag_Checkered"):
            self.desde = self._lento = None
            self._velocidades.clear()
            self._puestos.clear()
            return sucesos, None
        if v > 80:
            self._rapido = ahora
        roto = any(s["tipo"] == "golpe" for s in sucesos)
        golpe = roto or ahora - self.impacto < 0.6
        if not self.activo:
            # Muy por debajo de lo normal ahí, cuando hace nada iba lanzado: se ha salido, ha trompeado o está cruzado.
            lento = ahora - self._rapido < 12 and (v < 30 or esperada and v < 0.4 * esperada and esperada > 70)
            self._lento = (self._lento or ahora) if lento else None
            hace_poco = next((p for t, p in self._puestos if ahora - t <= 6 and p), puesto)
            cae = puesto - hace_poco >= 3
            if ahora < self._hasta or not (golpe or cae or self._lento and ahora - self._lento >= 1.0):
                return sucesos, None
            self.desde, self._rodando, self._trafico = ahora, None, None
            self.puesto = next((p for t, p in self._puestos if ahora - t <= 8 and p), puesto)
            sucesos = [s for s in sucesos if s["tipo"] != "golpe"] + [{"tipo": "golpe" if roto else "contacto" if golpe else "salida_de_pista", "datos": {}}]
        elif roto:
            sucesos = [s for s in sucesos if s["tipo"] != "golpe"]   # ya se le ha preguntado cómo está
        sucesos = [s for s in sucesos if s["tipo"] not in CALLAR]
        aviso = None
        if v < 40:
            self._rodando = None
            if ahora - self.desde > 2.5 and ritmo > 0:
                viene = self._viene_alguien(lector, n, ritmo)
                if viene != self._trafico and (viene or self._trafico):
                    aviso = ESPERA_COCHE if viene else VIA_LIBRE
                self._trafico = viene
        else:
            normal = v > (0.7 * esperada if esperada else 80)
            self._rodando = (self._rodando or ahora) if normal else None
        if self._rodando and ahora - self._rodando >= 3 or ahora - self.desde > TOPE:
            perdidos = puesto - self.puesto if puesto and self.puesto else 0
            if ahora - self.desde <= TOPE:
                sucesos.append({"tipo": "percance_puestos", "datos": {"posicion": puesto, "puestos": "un puesto" if perdidos == 1 else f"{perdidos} puestos"}} if perdidos > 0 else {"tipo": "percance_bien", "datos": {}})
            self.desde = self._lento = None
            self._hasta = ahora + 5
            self._puestos.clear()
        return sucesos, aviso
