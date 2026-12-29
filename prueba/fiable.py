"""Qué da cada juego y qué no es de fiar: antes de que nadie saque una conclusión de un dato, se mira si tiene sentido.

Un tirón suelto (la gasolina que sube sola, una goma a 900 grados) se tapa con el último valor bueno. Si el valor raro se queda, es que era verdad.
Aparte se apunta, juego por juego, qué datos llegan: con eso se sabe qué no hay que prometer ni inventar."""
import collections
import math

import ajustes
import banco

RUEDAS = ("FrontLeft", "FrontRight", "RearLeft", "RearRight")
# id: nombre, campos, si tiene que moverse al rodar, y qué se pierde sin él.
DATOS = {
    "gasolina": ("Gasolina", ("Fuel",), True, "Sin esto no hay estrategia de gasolina."),
    "desgaste": ("Desgaste de las gomas", tuple("TyreWear" + r for r in RUEDAS), True, "Sin esto no te aviso de cuándo se acaban las gomas."),
    "temperatura": ("Temperatura de las gomas", tuple("TyreTemperature" + r for r in RUEDAS), True, "Sin esto no te digo si están frías o pasadas."),
    "presion": ("Presión de las gomas", tuple("TyrePressure" + r for r in RUEDAS), False, "Sin esto no detecto pinchazos."),
    "frenos": ("Temperatura de los frenos", tuple("BrakeTemperature" + r for r in RUEDAS), True, "Sin esto no te aviso si se calientan."),
    "agua": ("Temperatura del motor", ("WaterTemperature",), False, "Sin esto no te aviso si se calienta."),
    "volante": ("Giro del volante", (), True, "Sin esto no mido si subvira o sobrevira."),
    "sitio": ("Posición del coche en el mapa", (), True, "Sin esto no hay dibujo del circuito, ni saltos ni derrapes en rally."),
    "rivales": ("Los demás coches", (), False, "Sin esto no hay huecos, ni puesto al salir de boxes."),
    "danos": ("Daños", (), False, "Sin esto solo sé que ha habido un golpe por cómo frena el coche."),
    "tiempo": ("Temperatura del aire y de la pista", ("AirTemperature", "RoadTemperature"), False, "Sin esto no comparo reglajes de días distintos."),
}
DAN_DANOS = ("assettocorsa", "automobilista2", "rrre", "raceroom", "lmu", "lemansultimate")
# Entre qué valores tiene sentido cada campo y cuánto puede cambiar de una lectura a otra rodando. None: no se mira.
LIMITES = {"Fuel": (0, 500, None), "SpeedKmh": (0, 650, 130), "WaterTemperature": (-60, 400, 45), "OilTemperature": (-60, 500, 45), "Rpms": (0, 30000, None),
           **{"TyreWear" + r: (0, 100.5, 18) for r in RUEDAS}, **{"TyreTemperature" + r: (-60, 600, 70) for r in RUEDAS},
           **{"BrakeTemperature" + r: (-60, 2500, None) for r in RUEDAS}, **{"TyrePressure" + r: (0, 700, None) for r in RUEDAS}}
GRUPO = {campo: ident for ident, (_, campos, _, _) in DATOS.items() for campo in campos}
SE_QUEDA = 2.5     # si el valor raro dura esto, es que era verdad
TIRONES = 5        # con tantos en una sesión, ese dato deja de usarse
MIRANDO, QUIETO = 60, 480   # segundos rodando para decir que no llega, y para extrañarse de que no se mueva


class Fiable:
    def __init__(self, archivo):
        self.archivo = archivo
        self.sabido = {j: d for j, d in ajustes.leer_json(archivo, {}, dict).items() if isinstance(d, dict)}
        self.juego = ""
        self.nueva(None)

    def nueva(self, sesion):
        self.sesion = sesion
        self.buenos, self.raros = {}, {}
        self.tirones, self.dicho = collections.Counter(), set()
        self.rango, self.rodando, self._antes, self._guardado = {}, 0.0, None, 0.0

    # --- tapar los tirones --------------------------------------------------------------
    def limpiar(self, datos, ahora):
        """Corrige en el sitio lo que no puede ser. Se llama con cada lectura, antes de que nadie la use."""
        n = datos.get("NewData") if datos.get("GameRunning") else None
        if not n:
            self._antes = None
            return
        clave = (datos.get("GameName"), datos.get("SessionId"))
        if clave != self.sesion:
            self._guardar()
            self.nueva(clave)
            self.juego = datos.get("GameName") or ""
        pasa = ahora - self._antes if self._antes is not None else 99.0
        self._antes = ahora
        quieto = pasa > 1.5 or datos.get("GamePaused") or datos.get("GameReplay") or datos.get("GameInMenu") or n.get("IsInPitLane") or n.get("IsInPit") or (n.get("SpeedKmh") or 0) < 20
        for campo, (menos, mas, salto) in LIMITES.items():
            v = n.get(campo)
            if v is None:
                continue
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                self._tapar(n, campo, None, ahora, True)
                continue
            if campo == "Fuel":
                tanque = n.get("MaxFuel") or 0
                mas, salto = (tanque * 1.05 + 1 if tanque > 0 else mas), max(3.0, tanque * 0.05)
            antes = self.buenos.get(campo)
            imposible = not menos <= v <= mas
            brinco = not quieto and antes is not None and salto and abs(v - antes) > salto and not (campo == "SpeedKmh" and v < antes)
            if imposible or brinco:
                self._tapar(n, campo, v, ahora, imposible)
            else:
                if campo in self.raros:
                    del self.raros[campo]   # ha vuelto solo: era un tirón
                    self.tirones[GRUPO.get(campo, campo)] += 1
                self.buenos[campo] = v
        if not quieto:
            self.rodando += min(pasa, 0.5)

    def _tapar(self, n, campo, v, ahora, imposible):
        desde = self.raros.setdefault(campo, ahora)
        if not imposible and ahora - desde > SE_QUEDA:
            self.buenos[campo] = v
            del self.raros[campo]
            return
        if imposible and ahora - desde > SE_QUEDA:
            n[campo] = 0   # así, todo el programa lo trata como un dato que no llega
            self.tirones[GRUPO.get(campo, campo)] = max(TIRONES, self.tirones[GRUPO.get(campo, campo)])
            return
        n[campo] = self.buenos.get(campo, 0)

    # --- qué llega de este juego ----------------------------------------------------------
    def mirar(self, lector, ahora):
        """Aprende qué da el juego. Devuelve lo que haya que avisar, una vez por sesión."""
        n = (lector.datos or {}).get("NewData") or {}
        if not lector.jugando() or not self.juego:
            return ""
        valores = {k: [n.get(c) for c in campos] for k, (_, campos, _, _) in DATOS.items() if campos}
        donde = n.get("CarCoordinates")
        valores.update(volante=[lector.giro], sitio=list(donde[:3:2]) if isinstance(donde, (list, tuple)) and len(donde) >= 3 else [None], rivales=[len(lector.rivales) if len(lector.rivales) > 1 else None],
                       danos=[1 if (self.juego or "").lower() in DAN_DANOS else max((n.get(f"CarDamage{i}") or 0 for i in range(1, 6)), default=0)])
        for k, vs in valores.items():
            v = next((x for x in vs if isinstance(x, (int, float)) and not isinstance(x, bool) and x), None)
            if v is None:
                continue
            a, b = self.rango.get(k, (v, v))
            self.rango[k] = (min(a, v), max(b, v))
        if ahora - self._guardado > 60:
            self._guardado = ahora
            self._guardar()
        for k in ("gasolina", "desgaste", "temperatura"):
            if k in self.dicho or k == "desgaste" and "racing" in self.juego.lower():
                continue
            if self.tirones[k] >= TIRONES:
                self.dicho.add(k)
                return {"gasolina": "La gasolina me llega a tirones. De ese dato no me fío: míralo tú también.", "desgaste": "El desgaste de las gomas me llega mal. No me fío de él, así que dime tú cómo las notas.",
                        "temperatura": "La temperatura de las gomas me llega mal. No me fío de ella."}[k]
        return ""

    def _guardar(self):
        """Lo que se ha visto llegar alguna vez se queda apuntado para ese juego."""
        if not self.juego or self.juego == banco.JUEGO or self.rodando < MIRANDO:
            return
        d = self.sabido.setdefault(self.juego, {"llega": [], "minutos": 0})
        antes = (list(d.get("llega") or []), d.get("minutos"))
        d["llega"] = sorted(set(antes[0]) | {k for k, (a, b) in self.rango.items() if a or b})
        d["minutos"] = max(d.get("minutos") or 0, round(self.rodando / 60))
        if (d["llega"], d["minutos"]) != antes:
            try:
                ajustes.guardar_json(self.archivo, self.sabido)
            except OSError as e:
                print("Sin apuntar qué da el juego:", e)

    def como(self, k):
        """bien, tirones (no es de fiar), quieto (llega pero no se mueve), no (no llega) o mirando."""
        if self.tirones[k] >= TIRONES:
            return "tirones"
        if k in self.rango:
            a, b = self.rango[k]
            return "quieto" if DATOS[k][2] and self.rodando > QUIETO and abs(b - a) < 1e-3 else "bien"
        return "no" if self.rodando >= MIRANDO else "mirando"

    def vale(self, k):
        """Si se puede sacar una conclusión de ese dato ahora mismo. Mientras no se sepa, se da por bueno."""
        return self.como(k) in ("bien", "mirando")

    def para_la_ia(self, rally=False):
        estados = {k: self.como(k) for k in DATOS if not (rally and k in ("rivales", "volante"))}
        r = {}
        if faltan := [DATOS[k][0].lower() for k, e in estados.items() if e == "no"]:
            r["datos_que_este_juego_no_da"] = faltan
        if malos := [DATOS[k][0].lower() for k, e in estados.items() if e == "tirones"]:
            r["datos_que_llegan_mal_y_no_hay_que_usar"] = malos
        if quietos := [DATOS[k][0].lower() for k, e in estados.items() if e == "quieto"]:
            r["datos_que_no_se_mueven"] = {"cuales": quietos, "nota": "o está quitado en las opciones de la partida, o el juego no lo da de verdad: no saques conclusiones"}
        return r

    def estado(self, jugando):
        ahora = [{"id": k, "nombre": n, "estado": self.como(k), "sin_el": sin} for k, (n, _, _, sin) in DATOS.items()] if jugando else []
        return {"juego": self.juego if jugando else "", "datos": ahora, "juegos": [{"juego": j, "llega": [DATOS[k][0] for k in DATOS if k in (d.get("llega") or [])], "falta": [DATOS[k][0] for k in DATOS if k not in (d.get("llega") or [])]}
                                                                                    for j, d in sorted(self.sabido.items()) if (d.get("minutos") or 0) >= 1]}
