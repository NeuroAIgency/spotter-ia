"""Telemetría inventada, para probarlo todo sin abrir ningún juego: el dashboard, los avisos, la estrategia y las voces.

Manda los mismos datos que mandaría SimHub, así que el resto del programa no nota la diferencia. Lo que pasa aquí no se guarda en el historial."""
import math
import time

import numpy as np

JUEGO = "Prueba"
LARGO, VUELTAS, DEPOSITO, CONSUMO, RPM = 4200.0, 18, 70.0, 3.1, 8200
GENTE = (("Rossi", "Ferrari 296 GT3"), ("Dupont", "Porsche 911 GT3 R"), ("García", "BMW M4 GT3"), ("Müller", "Audi R8 LMS"), ("Smith", "McLaren 720S GT3"), ("Costa", "Mercedes-AMG GT3"), ("Novak", "Lamborghini Huracán GT3"), ("Tanaka", "Lexus RC F GT3"), ("Silva", "Aston Martin Vantage GT3"))
RUEDAS = ("FrontLeft", "FrontRight", "RearLeft", "RearRight")
# id: nombre, cuánto dura (0: se queda) y en qué modo sirve.
SUCESOS = {
    "adelantas": ("Adelantas a uno", 0, "carrera"), "te_adelantan": ("Te adelantan", 0, "carrera"), "izquierda": ("Coche a la izquierda", 4, "carrera"), "derecha": ("Coche a la derecha", 4, "carrera"), "pegado": ("Uno pegado detrás", 25, "carrera"),
    "amarilla": ("Bandera amarilla", 6, "carrera"), "azul": ("Bandera azul", 5, "carrera"), "negra": ("Bandera negra", 6, "carrera"), "sancion": ("Drive-through", 20, "carrera"), "golpe": ("Golpe", 2.5, ""), "fuera": ("Salida de pista", 5, "carrera"),
    "pinchazo": ("Pinchazo", 0, ""), "motor_caliente": ("Motor muy caliente", 15, ""), "motor_roto": ("Motor roto", 0, ""), "gasolina_baja": ("Queda poca gasolina", 0, "carrera"), "gomas_gastadas": ("Gomas gastadas", 0, "carrera"), "boxes": ("Parada en boxes", 22, "carrera"),
    "dato_roto": ("Datos que llegan mal", 12, "carrera"), "ultima_vuelta": ("Última vuelta", 0, "carrera"), "meta": ("Bandera a cuadros", 0, "carrera"),
    "salto": ("Salto", 1.4, "rally"), "derrape": ("Derrape", 2.4, "rally"), "trompo": ("Trompo", 3, "rally")}
MARCHAS = ("R", "N", "1", "2", "3", "4", "5", "6")
PUNTAS = (0, 72, 112, 152, 194, 236, 285)   # a cuánto llega cada marcha


def _hms(s):
    s = max(0.0, s)
    return f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{s % 60:010.7f}"


class Circuito:
    """Una vuelta entera ya calculada: por dónde va, a cuánto, y qué hace con los pedales en cada metro."""

    def __init__(self, rally=False):
        n = 1200
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        if rally:
            x, y = np.linspace(0, 1500, n), 190 * np.sin(a * 2.3) + 90 * np.sin(a * 6.1 + 1) + 40 * np.sin(a * 13)
        else:
            r = 1 + 0.34 * np.cos(2 * a + 0.4) + 0.17 * np.sin(3 * a) + 0.10 * np.cos(5 * a + 1.1)
            x, y = r * np.cos(a) * 1.35, r * np.sin(a)
        self.largo = 6200.0 if rally else LARGO
        dx, dy = (np.gradient(v) if rally else (np.roll(v, -1) - np.roll(v, 1)) / 2 for v in (x, y))
        paso = np.hypot(dx, dy)
        escala = self.largo / paso.sum()
        self.x, self.y, paso = x * escala, y * escala, paso * escala
        rumbo = np.unwrap(np.arctan2(dy, dx))
        self.curva = (np.gradient(rumbo) if rally else np.angle(np.exp(1j * (np.roll(rumbo, -1) - np.roll(rumbo, 1)))) / 2) / paso
        v = np.minimum(np.sqrt((8 if rally else 17) / np.maximum(np.abs(self.curva), 1e-5)), 42 if rally else 72)
        for _ in range(2):
            for i in range(1, n):
                v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * 5.5 * paso[i]))
            for i in range(n - 2, -1, -1):
                v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * 10.5 * paso[i]))
            if rally:
                break
            v[0] = v[-1] = min(v[0], v[-1])
        if rally:
            v[:40] = np.minimum(v[:40], np.sqrt(np.arange(1, 41) * 2 * 5 * paso[0]))
        self.v, self.rumbo = v, rumbo
        # El tramo tiene cambios de rasante y un par de hondonadas: así se oyen también en las notas de prueba.
        self.alto = 3 * np.sin(self.x / 90) + (sum(h * np.exp(-0.5 * ((np.arange(n) / n - p) * self.largo / 19) ** 2) for p, h in ((0.13, 2.1), (0.31, 1.9), (0.44, -2.2), (0.57, 2.2), (0.72, 1.9), (0.86, 2.1))) if rally else 0)
        self.s = np.concatenate([[0], np.cumsum(paso)])[:n] / self.largo
        self.t = np.concatenate([[0], np.cumsum(paso / np.maximum(v, 2))])[:n]
        self.dura = float(self.t[-1] + paso[-1] / max(v[-1], 2))
        self.acelera = np.gradient(v, np.maximum(self.t, np.arange(n) * 1e-6))

    def en(self, t):
        """Todo lo del coche en ese segundo de la vuelta."""
        i = min(len(self.t) - 1, int(np.searchsorted(self.t, t)))
        return {"pos": float(np.interp(t, self.t, self.s)), "v": float(np.interp(t, self.t, self.v)), "a": float(self.acelera[i]), "curva": float(self.curva[i]), "x": float(np.interp(t, self.t, self.x)), "y": float(np.interp(t, self.t, self.y)), "rumbo": float(np.degrees(self.rumbo[i])), "alto": float(np.interp(t, self.t, self.alto))}


class Banco:
    def __init__(self, modo="carrera", ahora=None):
        self.modo = modo if modo in ("carrera", "rally") else "carrera"
        self.pista = Circuito(self.modo == "rally")
        self.rpm, self.marcha = None, None   # a mano: tanto por ciento de vueltas y marcha
        self.reiniciar(ahora)

    def reiniciar(self, ahora=None):
        self.inicio = time.monotonic() if ahora is None else ahora
        self.sesion = f"{JUEGO}-{self.inicio:.3f}"
        self.activos, self.puesto, self.extra = {}, 5, 0.0
        self.gasolina, self.goma, self.dano, self.presion = 33.0, 100.0, [0.0] * 5, [27.4, 27.4, 26.8, 26.8]
        self.salto_de_vueltas, self.parado, self._antes, self._x = 0, 0.0, self.inicio, 0.0
        self.temperatura, self.roto = 84.0, False

    def poner(self, d):
        """Los mandos: rpm de 0 a 100 o None, y marcha o None."""
        if "rpm" in d:
            self.rpm = max(0.0, min(100.0, float(d["rpm"]))) if isinstance(d["rpm"], (int, float)) and not isinstance(d["rpm"], bool) else None
        if "marcha" in d:
            self.marcha = d["marcha"] if d["marcha"] in MARCHAS else None

    def simular(self, cual, ahora=None):
        ahora = time.monotonic() if ahora is None else ahora
        if cual not in SUCESOS or SUCESOS[cual][2] not in ("", self.modo):
            return
        self.activos[cual] = ahora
        if cual in ("adelantas", "te_adelantan"):
            self.puesto = max(1, min(len(GENTE) + 1, self.puesto + (-1 if cual == "adelantas" else 1)))
        elif cual == "golpe":
            self.dano = [max(d, x) for d, x in zip(self.dano, (28.0, 0.0, 12.0, 0.0, 9.0))]
        elif cual == "pinchazo":
            self.presion[2] = 3.0
        elif cual == "gasolina_baja":
            self.gasolina = 1.7 * CONSUMO
        elif cual == "gomas_gastadas":
            self.goma = 24.0
        elif cual == "motor_roto":
            self.roto, self.temperatura = True, 126.0   # sin hervir antes, un motor que se para es que se ha calado
        elif cual == "boxes":
            self.presion, self.goma, self.gasolina = [27.4, 27.4, 26.8, 26.8], 100.0, max(self.gasolina, 40.0)
        elif cual in ("ultima_vuelta", "meta"):
            hechas = int(self._corrido(ahora) // self.pista.dura) + self.salto_de_vueltas
            self.salto_de_vueltas += max(0, VUELTAS - (1 if cual == "ultima_vuelta" else 0) - hechas)

    def _lleva(self, cual, ahora):
        """Los segundos que lleva pasando, o None si ya se ha acabado."""
        if cual not in self.activos:
            return None
        u, dura = ahora - self.activos[cual], SUCESOS[cual][1]
        return u if u < (dura or 1e9) else None

    def _corrido(self, ahora):
        return max(0.0, ahora - self.inicio - (4.0 if self.modo == "rally" else 0.0) - self.parado)

    def leer(self, ahora=None):
        """Lo que mandaría SimHub ahora mismo: (datos, coches, giro del volante, sanciones, consumo)."""
        ahora = time.monotonic() if ahora is None else ahora
        pasa, self._antes = max(0.0, min(0.5, ahora - self._antes)), ahora
        rally, lleva = self.modo == "rally", lambda k: self._lleva(k, ahora)
        # Lo que frena al coche: se le descuenta tiempo de pista.
        freno = 1.0
        for k, cuanto in (("golpe", 0.35), ("fuera", 0.12), ("trompo", 0.15), ("boxes", 0.12)):
            u = lleva(k)
            if u is not None:
                freno = min(freno, cuanto + (1 - cuanto) * max(0.0, u / SUCESOS[k][1] - 0.6) / 0.4)
        if self.roto:
            freno = max(0.0, 1 - (ahora - self.activos.get("motor_roto", ahora)) / 8)
        self.parado += pasa * (1 - freno)
        t = self._corrido(ahora)
        hechas, en_vuelta = (0, t) if rally else (int(t // self.pista.dura), t % self.pista.dura)
        c = self.pista.en(min(en_vuelta, self.pista.dura))
        acabado = rally and t >= self.pista.dura or not rally and hechas + self.salto_de_vueltas >= VUELTAS
        if rally and t >= self.pista.dura + 12:
            self.reiniciar(ahora)
        hechas += self.salto_de_vueltas
        v = (c["v"] * freno) if t > 0 and not (rally and acabado) else 0.0
        kmh = v * 3.6
        marcha = 1 + sum(kmh > p for p in PUNTAS[1:6])
        parte = 0.42 + 0.56 * (kmh - PUNTAS[marcha - 1] * 0.78) / max(1, PUNTAS[marcha] - PUNTAS[marcha - 1] * 0.78)
        rpm = 0.0 if self.roto else max(1100.0, min(1.0, parte) * RPM)
        gas, pisa = (0.0, min(100.0, -c["a"] * 9)) if c["a"] < -2 else (100.0 if c["a"] > 1 else 62.0, 0.0)
        if v < 1:
            gas = pisa = 0.0
        if self.rpm is not None:
            rpm = self.rpm / 100 * RPM
        letra = self.marcha or ("N" if v < 0.5 else str(marcha))
        self.gasolina = max(0.0, self.gasolina - pasa * freno * CONSUMO / self.pista.dura)
        self.goma = max(5.0, self.goma - pasa * freno * 1.9 / self.pista.dura)
        caliente = lleva("motor_caliente") is not None
        self.temperatura += ((124.0 if caliente else 84.0) - self.temperatura) * min(1.0, pasa / 2)
        gomas = [self.goma - e for e in (3, 1, 0, 0.5)]
        carga = abs(c["curva"]) * v * v
        cruz, alto = 0.0, c["alto"]
        if (u := lleva("derrape")) is not None:
            cruz = 44 * math.sin(math.pi * u / 2.4)
        if (u := lleva("trompo")) is not None:
            cruz = 178 * math.sin(math.pi * u / 3)
        if (u := lleva("salto")) is not None:
            alto += 9.81 / 2 * u * (1.4 - u)
        if lleva("golpe") is not None and lleva("golpe") < 0.12:
            kmh = max(4.0, kmh * 0.5)
        distancia = hechas + c["pos"]
        n = {
            "CarModel": "Coche de prueba", "CarClass": "GT3", "TrackName": "Tramo de prueba" if rally else "Circuito de prueba", "TrackConfig": None, "TrackLength": self.pista.largo, "PlayerName": None, "Spectating": True,
            "SessionTypeName": "" if rally else "RACE", "TotalLaps": 1 if rally else VUELTAS, "CompletedLaps": (1 if acabado else 0) if rally else min(hechas, VUELTAS), "CurrentLap": hechas + 1, "RemainingLaps": max(0, VUELTAS - hechas),
            "TrackPositionPercent": min(1.0, c["pos"]) if t > 0 else 0.0, "Position": 0 if rally else self.puesto, "SessionTimeLeft": "00:00:00", "CurrentLapTime": _hms(0 if acabado and rally else en_vuelta if t > 0 else 0),
            "LastLapTime": _hms(self.pista.dura) if (acabado if rally else hechas) else "00:00:00", "BestLapTime": _hms(self.pista.dura - 0.31) if hechas and not rally else "00:00:00", "IsLapValid": True,
            "SpeedKmh": kmh, "SpeedLocal": kmh, "SpeedLocalUnit": "KMH", "MaxSpeedLocal": 262.0, "Gear": letra, "Rpms": rpm, "MaxRpm": float(RPM), "CarSettings_MaxRPM": float(RPM), "CarSettings_RPMRedLineReached": 1.0 if rpm >= 0.95 * RPM else 0.0,
            "Throttle": gas, "Brake": pisa, "Clutch": 0.0, "Fuel": self.gasolina, "MaxFuel": DEPOSITO, "FuelPercent": 100 * self.gasolina / DEPOSITO, "FuelUnit": "Liters", "OilPressure": 0.0 if self.roto else 4.2, "OilTemperature": self.temperatura + 14, "WaterTemperature": self.temperatura, "TemperatureUnit": "Celsius",
            "AirTemperature": 22.0, "RoadTemperature": 31.0, "EngineIgnitionOn": 1, "EngineStarted": 1, "TCLevel": 4, "ABSLevel": 3, "TCActive": int(gas > 90 and carga > 14), "ABSActive": int(pisa > 85), "BrakeBias": 56.5, "EngineMap": 2, "TurboBar": round(1.2 * gas / 100, 2), "DRSEnabled": 0, "ERSPercent": 0.0,
            "Flag_Yellow": int(lleva("amarilla") is not None), "Flag_Blue": int(lleva("azul") is not None), "Flag_Black": int(lleva("negra") is not None), "Flag_Orange": 0, "Flag_Checkered": int(acabado and not rally), "Flag_White": 0, "Flag_Green": 0, "Flag_Name": "None",
            "SpotterCarLeft": int(lleva("izquierda") is not None), "SpotterCarRight": int(lleva("derecha") is not None), "IsInPitLane": int(lleva("boxes") is not None), "IsInPit": 0, "PitLimiterOn": int(lleva("boxes") is not None), "PitLimiterSpeedMs": 22.0, "OpponentsCount": 0 if rally else len(GENTE) + 1,
            "CarCoordinates": [c["x"], alto, c["y"]], "OrientationYaw": (c["rumbo"] - cruz + 180) % 360 - 180, "OrientationYawVelocity": math.degrees(c["curva"] * v), **{f"CarDamage{i + 1}": d for i, d in enumerate(self.dano)}, "CarDamagesMax": max(self.dano)}
        for i, r in enumerate(RUEDAS):
            n.update({"TyreWear" + r: gomas[i], "TyrePressure" + r: self.presion[i] + (0.5 if self.presion[i] > 10 else 0), "TyreTemperature" + r: 82 + 6 * math.sin(t / 9 + i) + carga * (0.5 if i % 2 == (c["curva"] > 0) else 0.2), "BrakeTemperature" + r: 340 + 260 * (0.5 + 0.5 * math.sin(t / 5)) * (1.1 if i < 2 else 0.8)})
        for i, k in enumerate(("Sector1", "Sector2", "Sector3")):
            n.update({k + "LastLapTime": _hms(self.pista.dura * (0.31, 0.38, 0.31)[i]), k + "BestTime": _hms(self.pista.dura * (0.31, 0.38, 0.31)[i] - 0.1)} if hechas else {k + "LastLapTime": None, k + "BestTime": None})
        if lleva("dato_roto") is not None and int((ahora - self.activos["dato_roto"]) * 4) % 4 == 0:
            n["Fuel"], n["TyreTemperatureFrontLeft"] = 9999.0, -900.0
        datos = {"GameRunning": True, "GameName": JUEGO, "SessionId": self.sesion, "GamePaused": False, "GameInMenu": False, "GameReplay": False, "NewData": n}
        giro = max(-1.0, min(1.0, c["curva"] * 22)) * 140
        return datos, [] if rally else self._gente(n, distancia, ahora), giro, {} if rally else {"drive": int(lleva("sancion") is not None)}, None if rally else CONSUMO

    def _gente(self, n, distancia, ahora):
        orden = [*GENTE[:self.puesto - 1], None, *GENTE[self.puesto - 1:]]
        r = []
        for i, quien in enumerate(orden):
            lejos = i - (self.puesto - 1)
            # Cada uno con su ritmo: los huecos se mueven un poco, pero sin cambiar el orden.
            hueco = lejos * 2.4 + 0.7 * math.sin(ahora / 11 + i) if lejos else 0.0
            if lejos == 1 and self._lleva("pegado", ahora) is not None:
                hueco = 0.5
            ritmo = self.pista.dura + 0.12 * i
            r.append({"Name": quien[0] if quien else "Tú", "CarName": quien[1] if quien else "Coche de prueba", "CarNumber": str(11 * (i + 1)), "CarClass": "GT3", "IsPlayer": quien is None, "IsConnected": True, "Position": i + 1, "PositionInClass": i + 1,
                      "RelativeGapToPlayer": hueco, "GaptoPlayer": hueco, "RelativeDistanceToPlayer": hueco * 50, "CurrentLapHighPrecision": distancia - hueco / self.pista.dura, "IsCarInPitLane": bool(n["IsInPitLane"]) if quien is None else False, "IsCarInPit": False,
                      "LastLapTime": _hms(ritmo) if n["CompletedLaps"] else "00:00:00", "BestLapTime": _hms(ritmo - 0.4) if n["CompletedLaps"] else "00:00:00", "PitCount": 0, "Speed": n["SpeedKmh"]})
        return r

    def mapa(self):
        """El dibujo del circuito de prueba, igual que los que se aprenden rodando."""
        x, y = self.pista.x - self.pista.x.min(), self.pista.y - self.pista.y.min()
        escala = min(1000 / x.max(), 620 / max(1, y.max()))
        paso = np.linspace(0, 1, 500)
        x, y = np.interp(paso, self.pista.s, x) * escala, np.interp(paso, self.pista.s, y) * escala
        return {"x": np.round(x, 1).tolist(), "y": np.round(y, 1).tolist(), "ancho": round(float(x.max())), "alto": round(float(y.max())), "aproximado": False, "cerrado": self.modo == "carrera"}

    def estado(self):
        return {"modo": self.modo, "rpm": self.rpm, "marcha": self.marcha, "marchas": MARCHAS, "sucesos": {k: v[0] for k, v in SUCESOS.items() if v[2] in ("", self.modo)}}
