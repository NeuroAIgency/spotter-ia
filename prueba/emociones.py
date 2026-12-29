"""Lo que haría dar un respingo a quien va al lado: un salto, un derrape, casi un trompo, un golpe o el motor que se para.

Solo mira la telemetría y dice qué ha pasado; quién lo dice y cómo, lo deciden spotter.py y copiloto.py. Aquí nada se inventa:
si el juego no da un dato, eso no se comenta."""
import collections
import math

import ajustes
import idioma
import personalidades

G = 9.81
CUANTO = {"nada": 0.0, "poco": 2.5, "normal": 1.0, "mucho": 0.5}   # por cuánto se multiplica la espera entre dos comentarios del mismo tipo
HUMORES = ("normal", "gracioso", "negro")
# Segundos entre dos del mismo tipo. Lo que se rompe se dice siempre, una vez.
ESPERA = {"salto": 25, "saltazo": 12, "derrape": 45, "por_poco": 12, "trompo": 10, "toque": 12, "golpe_tramo": 8, "a_fondo": 60, "caida_dura": 15, "caida_mala": 10, "racha": 5, "riesgo_pinchazo": 60, "agresivo": 60}
EN_COMPETICION = ("motor_roto", "calado", "pinchazo", "temperatura", "sin_gasolina", "riesgo_pinchazo", "agresivo")
CAIDA_DURA = 7.5   # metros por segundo que el suelo le quita de golpe al caer: como dejarlo caer desde casi tres metros
HUECOS = {"pinchazo": ("rueda",), "racha": ("curvas",), "agresivo": ("quedan",)}
AVERIAS = ("motor_roto", "calado", "pinchazo", "temperatura", "sin_gasolina")
RUEDAS = {"FrontLeft": "delantera izquierda", "FrontRight": "delantera derecha", "RearLeft": "trasera izquierda", "RearRight": "trasera derecha"}


def _vuelta(a):
    """Un ángulo, entre -180 y 180."""
    return (a + 180) % 360 - 180


class Rumbo:
    """Cada juego cuenta el giro del coche a su manera: con otro signo, otro cero, y en grados o en radianes. Yendo recto, el coche apunta hacia donde va:
    con eso se aprende cuál de las cuatro formas es, y a partir de ahí se sabe cuánto va cruzado."""

    def __init__(self):
        self.pares, self.forma = collections.deque(maxlen=400), None

    def aprender(self, hacia, giro):
        self.pares.append((hacia, giro))
        if len(self.pares) < 60 or len(self.pares) % 20:
            return
        medio = math.atan2(sum(math.sin(math.radians(h)) for h, _ in self.pares), sum(math.cos(math.radians(h)) for h, _ in self.pares))
        if math.hypot(sum(math.cos(math.radians(h)) for h, _ in self.pares), sum(math.sin(math.radians(h)) for h, _ in self.pares)) / len(self.pares) > 0.93:
            return   # todo en la misma dirección: aún no se distingue el signo
        mejor = None
        for escala in (1.0, 57.29578):
            for signo in (1, -1):
                resto = [math.radians(h - signo * escala * g) for h, g in self.pares]
                c, s = sum(map(math.cos, resto)) / len(resto), sum(map(math.sin, resto)) / len(resto)
                acuerdo = math.hypot(c, s)
                if mejor is None or acuerdo > mejor[0]:
                    mejor = (acuerdo, signo * escala, math.degrees(math.atan2(s, c)))
        self.forma = mejor[1:] if mejor[0] > 0.97 else None

    def cruzado(self, hacia, giro):
        return None if self.forma is None else _vuelta(hacia - self.forma[0] * giro - self.forma[1])


class Emociones:
    def __init__(self, archivo=None):
        self.archivo = archivo
        guardado = ajustes.leer_json(archivo, {}, dict) if archivo else {}
        self.cuanto = guardado.get("cuanto") if guardado.get("cuanto") in CUANTO else "normal"
        self.humor = guardado.get("humor") if guardado.get("humor") in HUMORES else "gracioso"
        self.personaje = guardado.get("personaje") if guardado.get("personaje") in personalidades.COPILOTOS else next(iter(personalidades.COPILOTOS))
        self.texto = " ".join(str(guardado.get("texto") or "").split())[:1500]   # el personaje, si lo ha escrito él
        self.rasgos = personalidades.limpiar_rasgos(guardado.get("rasgos"))
        self.rumbo, self._juego = Rumbo(), None
        self.reiniciar()

    def poner(self, datos):
        self.cuanto = datos["cuanto"] if datos.get("cuanto") in CUANTO else self.cuanto
        self.humor = datos["humor"] if datos.get("humor") in HUMORES else self.humor
        if datos.get("personaje") in personalidades.COPILOTOS:
            self.personaje, self.texto = datos["personaje"], ""
        if isinstance(datos.get("texto"), str):
            self.texto = " ".join(datos["texto"].split())[:1500]
            igual = next((k for k, v in personalidades.COPILOTOS.items() if self.texto in (v, idioma.t(v))), None)
            if igual:
                self.personaje, self.texto = igual, ""
        if isinstance(datos.get("rasgos"), dict):
            self.rasgos = personalidades.limpiar_rasgos({**self.rasgos, **datos["rasgos"]})
        if self.archivo:
            ajustes.guardar_json(self.archivo, self.estado())

    def estado(self):
        return {"cuanto": self.cuanto, "humor": self.humor, "personaje": self.personaje, "texto": self.texto, "rasgos": self.rasgos}

    def reiniciar(self):
        self.previas = collections.deque(maxlen=40)   # dos segundos
        self.angulo, self.angulos, self.nuevos = None, [], []   # cuánto va cruzado ahora, por metros del tramo, y lo que acaba de pasar, se comente o no
        self._cae = None
        self.sustos, self._en = [], 0.0               # dónde se ha dado o ha trompeado: ahí se le avisa la próxima vez
        self.saltos = []                              # metros del tramo donde ha volado, para que el copiloto lo cante la próxima vez
        self._dicho, self._vuela, self._cruce, self._pie = {}, None, None, None
        self.cuenta, self._contado, self._aterrizo, self._golpe = collections.Counter(), {}, -1e9, None
        self._hirvio = -1e9   # la última vez que el motor iba demasiado caliente
        self._presiones, self._parado, self._rpm_buenas, self._calor, self._rotas = {}, None, -1e9, None, set()

    def _toca(self, tipo, ahora):
        if tipo in AVERIAS:
            if tipo in self._rotas:
                return False
            self._rotas.add(tipo)
            return self.cuanto != "nada"
        factor = CUANTO[self.cuanto]
        if not factor or ahora - self._dicho.get(tipo, -1e9) < ESPERA[tipo] * factor:
            return False
        self._dicho[tipo] = ahora
        return True

    def mirar(self, lector, ahora):
        """En cada lectura. Devuelve los sucesos nuevos, con el mismo formato que los de la carrera."""
        self.nuevos, self.angulo = [], None
        g = lector.datos or {}
        n = g.get("NewData") or {}
        clave = (g.get("GameName"), g.get("SessionId"), lector.tramo.intento if lector.rally else None)
        if clave != self._juego:
            if not self._juego or clave[0] != self._juego[0]:
                self.rumbo = Rumbo()
            self._juego = clave
            self.reiniciar()
        self._en = getattr(lector.tramo, "metros", 0.0) or 0.0
        if not lector.jugando() or g.get("GamePaused") or g.get("GameReplay") or g.get("GameInMenu") or n.get("IsInPitLane") or n.get("IsInPit"):
            self.previas.clear()
            self._vuela = self._cruce = self._pie = self._parado = None
            return []
        if lector.rally and lector.tramo.fase != "marcha":
            self.previas.clear()
            self._parado = None
            return []
        donde, v = n.get("CarCoordinates"), n.get("SpeedKmh") or 0.0
        sitio = tuple(float(c) for c in donde[:3]) if isinstance(donde, (list, tuple)) and len(donde) >= 3 and (donde[0] or donde[2]) else None
        if self.previas and ahora - self.previas[-1][0] > 0.4:
            self.previas.clear()   # un hueco en los datos: de un salto así no se puede sacar nada
        # En un tramo, la hora es la del reloj del juego: la nuestra baila unas centésimas entre lectura y lectura, y en un salto eso son decímetros.
        reloj = getattr(lector.tramo, "tiempo", 0) or ahora if lector.rally else ahora
        nueva = not self.previas or reloj != self.previas[-1][3]
        if nueva:
            self.previas.append((ahora, sitio, v, reloj))
        r = []
        if lector.rally and nueva:
            self._en_el_aire(ahora, v, lector)
            r += self._de_lado(ahora, v, n) + self._golpes(ahora) + self._gas(ahora, v, n)
            r += self._al_caer(ahora, r)
            if self.angulo is not None:
                self.angulos.append((lector.tramo.metros, self.angulo))
        r += self._averias(ahora, v, n, lector)
        self.nuevos = [s["tipo"] for s in r]
        for tipo in self.nuevos:
            if tipo not in ("salto", "saltazo", "caida_dura", "caida_mala"):   # el salto se cuenta al tocar el suelo
                self._contar(tipo, ahora)
        return [s for s in r if self._toca(s["tipo"], ahora)]

    def _contar(self, tipo, ahora):
        """Todo lo que ha pasado en el tramo, se comente o no: con eso se pone la nota de control y la de saltos."""
        if ahora - self._contado.get(tipo, -1e9) < 2:
            return
        self._contado[tipo] = ahora
        if tipo in ("salto", "saltazo"):
            self.cuenta["saltos"] += 1
            self._aterrizo = ahora
        elif tipo in ("toque", "golpe_tramo", "por_poco", "trompo"):
            self.cuenta[tipo] += 1
            if tipo in ("golpe_tramo", "trompo") and self._en > 30:
                self.sustos.append(round(self._en))
            if ahora - self._aterrizo < 4:
                self.cuenta["malos"] += 1
                self._aterrizo = -1e9

    # --- el coche en el aire ----------------------------------------------------------
    def _en_el_aire(self, ahora, v, lector):
        """En el aire solo manda la gravedad: la altura dibuja una parábola con 9,8 de caída, sea cual sea el coche."""
        ya = self.previas[-1][3]
        ultimas = [(t - ya, s[1]) for _, s, _, t in self.previas if s and 0 <= ya - t <= 0.5]
        cae = None
        if len(ultimas) >= 4 and ultimas[-1][0] - ultimas[0][0] > 0.25 and v > 45:
            cae = self._curva(ultimas)
        if cae is not None and -13.5 < cae < -7.5:
            self._vuela = self._vuela or (ultimas[0][0] + ahora, lector.tramo.metros)
            return
        if not self._vuela:
            return
        (desde, metros), self._vuela = self._vuela, None
        dura = ahora - desde - 0.1
        if dura < 0.45 or dura > 4:
            return
        self.saltos.append(round(metros))
        tipo = "saltazo" if dura >= 0.95 else "salto"
        self._contar(tipo, ahora)
        # Lo que baja justo antes de tocar: de las últimas alturas en el aire.
        alturas = [(t, s[1]) for _, s, _, t in self.previas if s and ya - t <= 0.45]
        baja = max(((a[1] - b[1]) / (b[0] - a[0]) for a, b in zip(alturas, alturas[1:]) if b[0] > a[0]), default=0.0)
        self._cae = {"desde": ahora, "tipo": tipo, "baja": baja, "mal": False}

    def _al_caer(self, ahora, sucesos):
        """Un segundo después de tocar el suelo se sabe cómo ha caído: limpio, muy fuerte o sin control."""
        c = self._cae
        if not c:
            return []
        if any(s["tipo"] in ("trompo", "por_poco", "toque", "golpe_tramo") for s in sucesos) or self.angulo is not None and abs(self.angulo) > 25 or self._cruce:
            c["mal"] = True
        if ahora - c["desde"] < 0.9:
            return []
        self._cae = None
        if c["mal"]:
            return [{"tipo": "caida_mala", "datos": {}}]
        # Después sigue la carretera, que puede ir cuesta abajo: lo que duele es lo que se frena de golpe.
        ya = self.previas[-1][3]
        despues = [(t, s[1]) for _, s, _, t in self.previas if s and ya - t <= 0.5]
        sigue = (despues[0][1] - despues[-1][1]) / (despues[-1][0] - despues[0][0]) if len(despues) > 1 and despues[-1][0] > despues[0][0] else 0.0
        return [{"tipo": "caida_dura" if c["baja"] - sigue > CAIDA_DURA else c["tipo"], "datos": {}}]

    @staticmethod
    def _curva(puntos):
        """La aceleración vertical, con una parábola por mínimos cuadrados. None si los puntos no la siguen."""
        k = len(puntos)
        m = sum(t for t, _ in puntos) / k
        x = [t - m for t, _ in puntos]
        a0 = sum(h for _, h in puntos) / k
        s2, s3, s4 = (sum(t ** e for t in x) for e in (2, 3, 4))
        y0, y1, y2 = (sum((h - a0) * t ** e for t, (_, h) in zip(x, puntos)) for e in (0, 1, 2))
        det = k * (s2 * s4 - s3 * s3) - s2 * s2 * s2
        if abs(det) < 1e-12:
            return None
        c = (y2 * k * s2 - y0 * s2 * s2 - y1 * s3 * k) / det
        b = (y1 - c * s3) / s2 if s2 else 0
        a = (y0 - c * s2) / k
        peor = max(abs(h - a0 - (a + b * t + c * t * t)) for t, (_, h) in zip(x, puntos))
        return 2 * c if peor < 0.07 else None

    # --- cruzado ----------------------------------------------------------------------
    def _de_lado(self, ahora, v, n):
        giro = n.get("OrientationYaw")
        antes = next((p for p in self.previas if p[1] and ahora - p[0] <= 0.16), None)
        actual = self.previas[-1][1]
        if giro is None or not antes or not actual or v < 15:
            self._cruce = None if v < 5 else self._cruce
            return []
        dx, dz = actual[0] - antes[1][0], actual[2] - antes[1][2]
        if math.hypot(dx, dz) < 0.6:
            return []
        hacia = math.degrees(math.atan2(dz, dx))
        # Recto de verdad: apenas gira y va deprisa. De ahí se aprende.
        if v > 50 and abs(n.get("OrientationYawVelocity") or 0) < 3:
            self.rumbo.aprender(hacia, giro)
        lado = self.rumbo.cruzado(hacia, giro)
        if lado is None:
            return []
        self.angulo = lado = abs(lado)
        if self._cruce is None:
            if lado > 30 and v > 40:
                self._cruce = {"desde": ahora, "peor": lado, "lento": v}
            return []
        c = self._cruce
        c["peor"], c["lento"] = max(c["peor"], lado), min(c["lento"], v)
        if lado > 12 and ahora - c["desde"] < 8:
            return []
        self._cruce, dura = None, ahora - c["desde"]
        if c["peor"] > 115:
            return [{"tipo": "trompo", "datos": {}}]
        if c["peor"] > 52 and c["lento"] > 12 and dura < 5:
            return [{"tipo": "por_poco", "datos": {}}]
        if dura > 1.1 and c["lento"] > 35:
            return [{"tipo": "derrape", "datos": {}}]
        return []

    # --- golpes y gas -----------------------------------------------------------------
    def _golpes(self, ahora):
        v = self.previas[-1][2]
        antes = [p for p in self.previas if 0.09 <= ahora - p[0] <= 0.24]
        if not antes or len(self.previas) < 5:
            return []
        cae = max(p[2] for p in antes) - v   # frenando a tope en asfalto se pierden unos 9 km/h en ese rato
        if 24 <= cae <= 160:
            # Un golpe tarda dos o tres lecturas en acabar: hasta entonces no se sabe cómo ha sido de fuerte.
            self._golpe = self._golpe or {"desde": ahora, "peor": 0}
            self._golpe["peor"], self._cruce = max(self._golpe["peor"], cae), None
        if not self._golpe or ahora - self._golpe["desde"] < 0.15:
            return []
        peor, self._golpe = self._golpe["peor"], None
        self.previas.clear()   # que no lo cuente otra vez
        return [{"tipo": "golpe_tramo" if peor > 48 else "toque", "datos": {}}]

    def _gas(self, ahora, v, n):
        if (n.get("Throttle") or 0) < 97 or v < 110:
            self._pie = None
            return []
        self._pie = self._pie or ahora
        return [{"tipo": "a_fondo", "datos": {}}] if ahora - self._pie > 6 else []

    # --- averías ----------------------------------------------------------------------
    def _averias(self, ahora, v, n, lector):
        r, rpm = [], n.get("Rpms") or 0
        if rpm > 900:
            if self._parado and self._parado["dicho"]:
                self._rotas -= {"calado", "motor_roto"}   # ha vuelto a arrancar
            self._parado, self._rpm_buenas = None, ahora
        elif rpm < 50 and self._rpm_buenas > -1e8:
            self._parado = self._parado or {"desde": ahora, "v": v, "dicho": False, "arranca": 0.0, "antes": ahora}
            if n.get("StarterActive"):
                self._parado["arranca"] += min(0.5, ahora - self._parado["antes"])
            self._parado["antes"] = ahora
            # Roto de verdad: le ha dado al arranque un buen rato y no responde.
            if self._parado["dicho"] and self._parado["arranca"] > 6:
                r.append({"tipo": "motor_roto", "datos": {}})
            if not self._parado["dicho"] and ahora - self._parado["desde"] > 1.8:
                self._parado["dicho"] = True
                if (n.get("Fuel") or 0) <= 0.05 and (n.get("MaxFuel") or 0) > 0 and lector.consumo:
                    r.append({"tipo": "sin_gasolina", "datos": {}})
                # Que se apague lanzado no quiere decir que haya reventado: en un trompo con la marcha metida se cala igual. Solo si venía hirviendo.
                elif self._parado["v"] > 60 and self._parado["desde"] - self._hirvio < 25:
                    r.append({"tipo": "motor_roto", "datos": {}})
                else:
                    r.append({"tipo": "calado", "datos": {}})
        # Una rueda que pierde aire de golpe mientras las otras siguen igual.
        presiones = {w: n.get("TyrePressure" + w) or 0 for w in RUEDAS}
        if min(presiones.values()) > 5 or self._presiones:
            for w, p in presiones.items():
                self._presiones[w] = max(self._presiones.get(w, 0), p)
            bajas = [w for w, p in presiones.items() if self._presiones[w] > 12 and p < 0.55 * self._presiones[w]]
            if len(bajas) == 1 and v > 15 and all(presiones[w] > 0.8 * self._presiones[w] for w in RUEDAS if w not in bajas):
                r.append({"tipo": "pinchazo", "datos": {"rueda": RUEDAS[bajas[0]]}})
        # Demasiado caliente durante un rato, y subiendo respecto a como iba.
        agua = n.get("WaterTemperature") or 0
        agua = (agua - 32) / 1.8 if n.get("TemperatureUnit") == "Fahrenheit" else agua
        mas = getattr(lector, "mas", None)
        if agua > 118 or mas is not None and mas.valores.get("caliente"):
            self._hirvio = ahora
            self._calor = self._calor or ahora
            if ahora - self._calor > 5 and not self._parado:
                r.append({"tipo": "temperatura", "datos": {}})
        else:
            self._calor = None
        return r


# tipo: frases. El segundo grupo sale con humor «gracioso» o «negro»; el tercero, solo con «negro». [risa], [suspiro] y [aire] se oyen, no se leen.
FRASES = {
    "salto": (("¡Arriba! Bien caído.", "¡Hop! Con los cuatro abajo, sigue."), ("¡Yuju! Otra vez, otra vez.", "[risa] Eso no venía en el billete."), ("Mi estómago se ha quedado ahí atrás.",)),
    "saltazo": (("¡Madre mía, qué vuelo! ¿Todo bien?", "¡Uf! Ese ha sido largo. Endereza."), ("¡Señores pasajeros, abróchense los cinturones!", "[risa] He visto mi casa desde ahí arriba."), ("He visto la luz, y a mi abuela haciéndome señas.",)),
    "caida_dura": (("¡Uf! Ahí hemos caído fuerte. Mira si va recto.", "¡Ay! Esa ha dolido. Más despacio en la próxima."), ("[aire] Creo que he perdido un empaste.", "[risa] Los amortiguadores mandan recuerdos."), ("Mi columna acaba de presentar la dimisión.",)),
    "caida_mala": (("¡Sujétalo! Caímos torcidos. Ruedas rectas antes de tocar suelo.", "Mal caído. Endereza antes de saltar."), ("[aire] ¡Eso no es aterrizar, eso es caerse!", "El plan era caer con las cuatro."), ("He rezado en tres idiomas ahí arriba.",)),
    "racha": (("¡{curvas} curvas seguidas clavadas! Sigue así.", "Llevas {curvas} curvas perfectas. Qué ritmo."), ("¡{curvas} seguidas! ¿Quién eres tú y qué has hecho con mi piloto?", "[risa] {curvas} curvas bordadas. Casi puedo soltar el asidero."), ("{curvas} curvas perfectas. Ya puedo morirme tranquilo. Pero hoy no.",)),
    "riesgo_pinchazo": (("Llevamos unos cuantos golpes. Esas ruedas han sufrido: evita piedras y bordillos.", "Cuidado con las ruedas, que van tocadas de tanto golpe."), ("Las ruedas y yo te pedimos un poco de cariño.",), ("Si pinchamos, a mí no me mires. Bueno, sí, que tendré que cambiarla yo.",)),
    "agresivo": (("Quedan {quedan} y vas muy al límite. Guarda algo de coche.", "Afloja un punto: quedan {quedan} y así no llegan las gomas."), ("Quedan {quedan}. A este paso llegamos sin gomas y sin copiloto.",), ("Quedan {quedan}. Yo quería llegar vivo, por variar.",)),
    "derrape": (("¡Eso es, bien cruzado!", "Bonito. Y ahora, recto."), ("[risa] ¡Qué arte, por favor!", "Yo miro por la ventanilla y veo la carretera. Todo normal."), ("Si tenemos que matarnos, que sea así de bonito.",)),
    "por_poco": (("[aire] Uf, menos mal. Ha faltado poco.", "¡La has salvado! No sé cómo, pero la has salvado."), ("[suspiro] Menos mal. Ya estaba soltando el cuaderno.", "[risa] Eso lo tenías controlado, ¿verdad?"), ("Ya tenía elegida la foto para la esquela.", "[aire] He notado cómo se me caía el pelo.")),
    "trompo": (("Tranquilo, que no pasa nada. Dale la vuelta y seguimos.", "Trompo. Respira, primera y otra vez a lo nuestro."), ("[risa] Bonito paisaje, por los dos lados.", "Si querías volver a casa, haberlo dicho."), ("Pues ya que miramos para atrás, me despido del podio.",)),
    "toque": (("¡Cuidado! Hemos tocado.", "Un toquecito. Mira que vaya recto."), ("Eso era un adorno, no hacía falta.", "[risa] Ese árbol estaba mal puesto."), ("Un trocito menos que llevar a meta.",)),
    "golpe_tramo": (("¡Ay! Menudo golpe. ¿Estás bien?", "¡Uf! Fuerte. Mira si el coche anda y seguimos."), ("[aire] El seguro no va a cubrir esto.", "La puerta sigue aquí. Algo es algo."), ("¿Seguimos vivos? Pues segunda y gas.", "Si oyes a alguien rezar, soy yo.")),
    "a_fondo": (("¡A fondo, a fondo, a fondo!", "¡Vamos! ¡No levantes!"), ("¡Dale, que esto corre!", "¡Písale, que cierran!"), ("¡Dale! Total, el testamento ya lo hice.",)),
    "motor_roto": (("[suspiro] Se acabó. El motor ha dicho basta.", "Nos hemos quedado sin motor. Apártate donde puedas."), ("Eso que ha sonado era caro.", "[suspiro] Llamo a la grúa. Y a un psicólogo."), ("Descanse en paz. Era un buen motor y nos lo has matado.", "[risa] Ha muerto haciendo lo que odiaba: aguantarte a ti.")),
    "calado": (("Se ha calado. Embrague, arranca y seguimos.", "Motor parado. Arranca, sin nervios."), ("Se nos ha dormido. Despiértalo.", "[risa] Como en la autoescuela, igual."), ("Lo has matado un poquito. Reanímalo.",)),
    "pinchazo": (("Hemos pinchado, la {rueda}. Llévalo con cuidado.", "Rueda en el suelo: {rueda}. Baja el ritmo."), ("La {rueda} ha dimitido. Vamos con tres.", "[suspiro] Pinchazo, la {rueda}. ¿Quién se baja, tú o yo?"), ("La {rueda} se ha ido a un sitio mejor.",)),
    "temperatura": (("El motor se está calentando mucho. Levanta un poco si puedes.", "Ojo con la temperatura del agua. Dale aire."), ("Esto echa más humo que una barbacoa. Afloja.",), ("O aflojas, o lo que hacemos es una cremación.",)),
    "sin_gasolina": (("Nos hemos quedado sin gasolina.", "Depósito vacío. Hasta aquí hemos llegado."), ("[suspiro] Gasolina. Se nos ha olvidado la gasolina.",), ("Muertos de sed a mitad de camino. Poético.",)),
}
QUE_PASA = {"salto": "Rally: el coche ha saltado y ha caído bien", "saltazo": "Rally: el coche ha dado un salto enorme", "caida_dura": "Rally: tras un salto el coche ha caído muy fuerte", "caida_mala": "Rally: tras un salto ha caído torcido y casi pierde el control", "racha": "Rally: ha enlazado varias curvas seguidas igual o mejor que en su mejor pasada", "riesgo_pinchazo": "Rally: con los golpes que lleva hay riesgo de pinchar. Es un aviso, aún no ha pinchado", "agresivo": "Rally: va demasiado al límite para lo largo que es el tramo", "derrape": "Rally: el piloto ha hecho un derrape largo y controlado", "por_poco": "Rally: ha estado a punto de hacer un trompo y lo ha salvado",
            "trompo": "Rally: ha hecho un trompo", "toque": "Rally: ha tocado algo, un golpe pequeño", "golpe_tramo": "Rally: un golpe fuerte contra algo. Pregunta por él", "a_fondo": "Rally: lleva varios segundos a fondo y toca animarle", "motor_roto": "El motor se ha roto y no puede seguir",
            "calado": "El motor se ha calado y hay que arrancarlo", "pinchazo": "Ha pinchado una rueda", "temperatura": "El motor se está calentando demasiado", "sin_gasolina": "Se ha quedado sin gasolina"}


def frases(tipo, humor):
    normales, graciosas, negras = FRASES[tipo]
    return list(normales) + (list(graciosas) if humor != "normal" else []) + (list(negras) * 2 if humor == "negro" else [])
