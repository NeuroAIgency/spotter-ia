"""Rally: saber cuándo lo es y seguir cada tramo de la salida a la meta. Aquí no hay vueltas: un tramo se corre una vez y acaba en otro sitio."""
import re

# Dirt Rally y 2.0, Dirt 4, EA WRC, WRC 7 a Generations, Richard Burns Rally, gRally y Assetto Corsa Rally.
DE_RALLY = re.compile(r"rally|wrc|^rbr|^codemastersdirt", re.I)
PARCIALES = (0.25, 0.5, 0.75)
SIN_COCHE = "coche sin identificar"


def es_rally(juego, vueltas, modo=None):
    """modo: lo que haya elegido el piloto para ese juego. Con más de una vuelta es rallycross, que se corre en circuito."""
    if modo:
        return modo == "rally"
    return bool(DE_RALLY.search(juego or "")) and (vueltas or 0) <= 1


def inventado(nombre):
    """Cuando el juego no dice el nombre, SimHub pone uno al azar (DT_ y DC_) o la longitud."""
    return not nombre or re.match(r"D[TC]_", nombre) is not None or re.fullmatch(r"[\d.,]+", nombre) is not None


def nombre_del_tramo(nombre, largo):
    if not inventado(nombre):
        return nombre.strip()
    return f"Tramo de {round(largo)} metros" if largo > 0 else "Tramo sin nombre"


def coma(x, decimales=1):
    return f"{x:.{decimales}f}".replace(".", ",")


def lugar(sitio, rally):
    """En circuito se guarda el número de la curva; en un tramo, que tiene decenas, los hectómetros desde la salida."""
    return f"kilómetro {coma(sitio / 10)}" if rally else f"curva {sitio}"


def en_palabras(diferencia):
    s = abs(diferencia)
    if s < 0.1:
        return "clavado a tu mejor tiempo"
    cuanto = f"{coma(s)} segundos" if s >= 1 else "una décima" if round(s * 10) == 1 else f"{round(s * 10)} décimas"
    return f"{cuanto} por {'delante' if diferencia < 0 else 'detrás'} de tu mejor tiempo"


class Tramo:
    def __init__(self):
        self.activo = False
        self.intento = 0       # sube en cada salida
        self.sucesos = []      # lo que ha pasado en esta lectura
        self._nuevo(None, "", 0.0)

    def _nuevo(self, clave, nombre, largo):
        self.clave, self.nombre, self.largo = clave, nombre, largo
        # EA WRC manda "Rally - Tramo": por radio sobra el nombre del rally.
        self.corto = nombre.partition(" - ")[2] if clave and "eawrc" in (clave[0] or "").lower() and " - " in nombre else nombre
        self.sin_datos = self.presentado = False
        self._desde = self._hora = self._previo = None
        self._corriendo = 0.0
        self._esperar()

    def _esperar(self):
        self.fase = "espera"   # espera, marcha o meta
        self.pos = self.metros = self.tiempo = 0.0
        self.final = self.diferencia = self._cierre = None
        self.limpio, self.medible = True, self.largo > 0
        self.recolocado = self._atras = 0
        self.ajuste = 1.0      # si al llegar resulta que el tramo medía otra cosa: por cuánto hay que multiplicar las posiciones
        self._rodado = 0.0

    def apagar(self):
        if self.activo:
            self.activo = False
            self._nuevo(None, "", 0.0)
        self.sucesos = []

    # --- cada lectura ---------------------------------------------------------------
    def recibir(self, datos, tiempo, ultimo, ahora, a_mano=False):
        """tiempo: el del tramo en marcha. ultimo: el del último acabado. a_mano: el juego no es de rally, lo ha dicho el piloto."""
        n = datos["NewData"]
        self.activo, self.sucesos = True, []
        largo = n.get("TrackLength") or 0.0
        coche = SIN_COCHE if inventado(n.get("CarModel")) else n["CarModel"]
        nombre = nombre_del_tramo(n.get("TrackName"), largo)
        clave = (datos.get("GameName"), coche, nombre)
        if clave != self.clave:
            self._nuevo(clave, nombre, largo)
        if self.fase == "marcha" and largo > 0 and self.largo > 0 and abs(largo - self.largo) > 1:
            self.ajuste *= self.largo / largo
        self.largo = largo or self.largo
        pasa = min(0.5, ahora - self._hora) if self._hora is not None else 0.0
        self._hora = ahora
        pos, hechas = max(0.0, n.get("TrackPositionPercent") or 0.0), n.get("CompletedLaps") or 0
        parado = bool(datos.get("GamePaused") or datos.get("GameReplay") or datos.get("GameInMenu"))
        if self.fase == "marcha":
            # La meta se mira aunque el juego ya esté en pausa: algunos se paran nada más cruzarla.
            self._en_marcha(pos, hechas, tiempo, ultimo, 0.0 if parado else (n.get("SpeedKmh") or 0) / 3.6 * pasa, ahora)
        elif not parado:
            self._parado(pos, hechas, tiempo, ultimo, n.get("SpeedKmh") or 0, pasa, ahora, a_mano)
        self._previo = tiempo

    def _parado(self, pos, hechas, tiempo, ultimo, velocidad, pasa, ahora, a_mano):
        if self.fase == "meta":
            # Tras la meta el coche sigue rodando y algún juego pone el reloj otra vez a contar: eso no es otra salida.
            if not (hechas < self._hechas_meta if self._por_vueltas and not a_mano else pos < 0.5 and tiempo < self.final - 1):
                return
            self._esperar()
        self._desde = ahora if self._desde is None else self._desde
        if self._previo is not None and 0 < tiempo - self._previo < 5:
            self.fase, self.sin_datos = "marcha", False
            self.intento += 1
            self.limpio = tiempo < 3 or pos < 0.01 or pos > 0.99
            self._hechas_salida, self._ultimo_salida = hechas, ultimo
            self.tiempo, self.pos = tiempo, 0.0 if self.limpio else pos
            self.metros = self.pos * self.largo
            return
        self._corriendo = self._corriendo + pasa if velocidad > 30 and tiempo == 0 else 0.0
        if self._corriendo > 10:
            self.sin_datos = True
        if not self.presentado and ahora - self._desde > 1.5 and (self.largo > 0 or not self.nombre.startswith("Tramo sin")):
            self.presentado = True
            self.sucesos.append("llegada")

    def _en_marcha(self, pos, hechas, tiempo, ultimo, avance, ahora):
        oficial = ultimo > 0 and ultimo != self._ultimo_salida and ultimo >= self.tiempo - 2
        if self._cierre is None and (hechas > self._hechas_salida or oficial):
            self._cierre, self._por_vueltas = ahora, hechas > self._hechas_salida
        if self._cierre is not None:
            # El tiempo oficial, con penalizaciones, puede llegar un instante después de la meta.
            if oficial or ahora - self._cierre > 0.5:
                self._acabar(ultimo if oficial else self.tiempo, hechas)
            return
        if tiempo < self.tiempo - 1:
            # El reloj ha vuelto atrás: ha repetido la salida. Una lectura suelta no basta.
            self._atras += 1
            if self._atras >= 3:
                if self.pos > 0.985:
                    self._por_vueltas = False
                    self._acabar(self.tiempo, hechas)
                else:
                    self._esperar()
            return
        self._atras = 0
        antes, km_antes = self.pos, self.metros
        # Antes de la línea de salida el juego da una posición negativa, y pasada la meta, más de 1: SimHub las convierte en 0,99 y 0,01.
        if self.pos < 0.1 and pos > 0.9:
            pos = self.pos
        elif self.pos > 0.9 and pos < 0.1:
            pos = self.pos
        if (antes - pos) * self.largo > 8:
            self.recolocado += 1
        self.tiempo, self.pos = max(self.tiempo, tiempo), pos
        self._rodado += avance
        if self.tiempo > 10 and self._rodado > 200 and pos < 1e-4:
            self.medible = False  # da la longitud, pero no por dónde va
        self.metros = pos * self.largo if self.medible else self._rodado
        if self.medible:
            self.sucesos += [("parcial", p) for p in PARCIALES if antes < p <= pos]
            if self.largo >= 3000 and km_antes < self.largo - 1000 <= self.metros:
                self.sucesos.append("ultimo_km")

    def _acabar(self, tiempo, hechas):
        self.fase, self.final, self._hechas_meta, self._cierre = "meta", tiempo, hechas, None
        self.sucesos.append("meta")

    # --- para contarlo -----------------------------------------------------------------
    @property
    def queda(self):
        return max(0.0, self.largo - self.metros) if self.largo > 0 else None

    def frase(self):
        """Cómo va, sin IA."""
        if self.sin_datos:
            return "Este juego no me da el tiempo ni la distancia del tramo."
        if self.fase == "marcha":
            texto = f"Llevas {coma(self.metros / 1000)} kilómetros" + (f" de {coma(self.largo / 1000)}." if self.largo else ".")
            return texto + (f" Vas {en_palabras(self.diferencia)}." if self.diferencia is not None else "")
        if self.fase == "meta":
            return "Tramo acabado." + (f" {en_palabras(self.diferencia).capitalize()}." if self.diferencia is not None else "")
        return f"Esperando la salida. Son {coma(self.largo / 1000)} kilómetros." if self.largo else "Esperando la salida."

    def pantalla(self):
        km = lambda m: round(m / 1000, 2)
        return {"nombre": self.nombre, "fase": self.fase, "largo": km(self.largo) or None, "hecho": km(self.largo if self.fase == "meta" and self.largo else self.metros),
                "queda": None if self.queda is None else km(self.queda), "avance": 1.0 if self.fase == "meta" else round(self.pos, 4) if self.medible else None,
                "diferencia": None if self.diferencia is None else round(self.diferencia, 2), "sin_datos": self.sin_datos}
