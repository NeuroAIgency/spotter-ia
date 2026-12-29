"""Los reglajes de Assetto Corsa Rally. El juego los guarda todos en un solo archivo y no deja que nadie los toque mientras está abierto:
aquí se leen, se calcula uno nuevo a partir del que elija el piloto y se añade al archivo cuando el juego está cerrado.

Los suyos no se cambian nunca: lo nuestro va siempre en una entrada aparte, «Spotter IA». Si el archivo no se entiende de principio a fin, no se escribe."""
import json
import os
import shutil
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

import acrally
import ajustes

ARCHIVO = "CarSetupsDataSaveSlot.sav"
NUESTRO = "Spotter IA"
MARCA = b"CarSetupsSaveGameData\0"
RARO = "El archivo de reglajes de Assetto Corsa Rally ha cambiado de formato, y así no lo toco. Pon los cambios a mano."
REPOSO = 6          # segundos desde que se cierra el juego: puede estar guardando todavía
EPOCA = 621355968000000000   # el 1 de enero de 1970 en las cuentas del juego, que empiezan en el año 1 y van de 100 en 100 nanosegundos
RUEDAS = {"FrontLeft": "LF", "FrontRight": "RF", "RearLeft": "LR", "RearRight": "RR"}
# Cómo se llama aquí cada cosa que el juego guarda por rueda, y cómo se enseña: (nombre, por cuánto se multiplica, unidad)
POR_RUEDA = {"TyrePressure": ("PRESSURE", 1, "psi"), "Camber": ("CAMBER", 1, "°"), "Toe": ("TOE_OUT", 1000, "mm"), "SpringStiffness": ("SPRING_RATE", 0.001, "N/mm"), "AdjusterRing": ("ROD_LENGTH", 1000, "mm"),
             "SlowBump": ("DAMP_BUMP", 1, ""), "SlowRebound": ("DAMP_REBOUND", 1, ""), "FastBump": ("DAMP_FAST_BUMP", 1, ""), "FastRebound": ("DAMP_FAST_REBOUND", 1, "")}
SUELTOS = {"Axles.Front.ARBStiffness": ("ARB_FRONT", 0.001, "N/mm"), "Axles.Rear.ARBStiffness": ("ARB_REAR", 0.001, "N/mm"), "Brakes.BrakesMain.FrontBias": ("FRONT_BIAS", 100, "%"),
           "Brakes.BrakesMain.HandbrakeForce": ("HANDBRAKE", 100, "%")}
# El juego no trae límites del reparto en su lista: estos son prudentes, y además el taller no se aleja más de tres puntos.
REPARTO = [0.40, 0.80, 0.005]


def guardados():
    local = os.environ.get("LOCALAPPDATA")
    return Path(local) / "acr" / "Saved" / "SaveGames" / ARCHIVO if local else None


def abierto():
    """Si el juego está en marcha."""
    if sys.platform != "win32":
        return False
    r = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {acrally.PROGRAMA}", "/NH"], capture_output=True, text=True, errors="replace", creationflags=0x08000000)
    return acrally.PROGRAMA in r.stdout.lower()


# --- el archivo ------------------------------------------------------------------------------
class Lectura:
    def __init__(self, b, i=0):
        self.b, self.i = b, i

    def coge(self, n):
        if n < 0 or self.i + n > len(self.b):
            raise ValueError(RARO)
        self.i += n
        return self.b[self.i - n:self.i]

    def numero(self, tope=None):
        v = struct.unpack("<i", self.coge(4))[0]
        if tope is not None and not 0 <= v <= tope:
            raise ValueError(RARO)
        return v

    def texto(self):
        n = self.numero()
        if n == 0:
            return ""
        if abs(n) > 8192:
            raise ValueError(RARO)
        return self.coge(n)[:-1].decode("latin-1") if n > 0 else self.coge(-2 * n)[:-2].decode("utf-16-le", "surrogatepass")

    def lista(self):
        return [self.texto() for _ in range(self.numero(200))]


def en_bytes(s):
    if not s:
        return b"\0\0\0\0"
    if s.isascii():
        return struct.pack("<i", len(s) + 1) + s.encode("ascii") + b"\0"
    b = s.encode("utf-16-le", "surrogatepass")
    return struct.pack("<i", -(len(b) // 2 + 1)) + b + b"\0\0"


class Reglaje:
    """Una entrada: cabecera (sin tocar), nombre, autor, hora, versión del juego, coche, tramo, superficies, tiempo que hacía, etiquetas y valores."""

    def __init__(self, r):
        desde = r.i
        self.cabeza = r.coge(5)
        self.con_nombre = r.numero(1)
        if self.cabeza[4] != 255:
            raise ValueError(RARO)
        self.nombre = r.texto() if self.con_nombre else ""
        self.autor = r.texto()
        self.hora = struct.unpack("<q", r.coge(8))[0]
        self.version, self.coche, self.tramo = r.texto(), r.texto(), r.texto()
        self.superficies, self.tiempos, self.etiquetas = r.lista(), r.lista(), r.lista()
        self.valores = [(r.texto(), r.texto()) for _ in range(r.numero(2000))]
        self.crudo = r.b[desde:r.i]

    def escribir(self):
        lista = lambda l: struct.pack("<i", len(l)) + b"".join(map(en_bytes, l))
        return b"".join((self.cabeza, struct.pack("<i", self.con_nombre), en_bytes(self.nombre) if self.con_nombre else b"", en_bytes(self.autor), struct.pack("<q", self.hora), en_bytes(self.version), en_bytes(self.coche),
                         en_bytes(self.tramo), lista(self.superficies), lista(self.tiempos), lista(self.etiquetas), struct.pack("<i", len(self.valores)), *(en_bytes(k) + en_bytes(v) for k, v in self.valores)))


class Archivo:
    """[lo de antes][largo][resto del largo o versión][coches: nombre y sus reglajes][lo de después]. Lo que no es un reglaje se devuelve tal cual."""

    def __init__(self, b):
        donde = b.find(MARCA)
        if b[:4] != b"GVAS" or donde < 4:
            raise ValueError(RARO)
        r = Lectura(b, donde + len(MARCA))
        self.antes, self.largo, self.cabeza = b[:r.i], struct.unpack("<i", b[r.i:r.i + 4])[0], b[r.i + 4:r.i + 8]
        r.coge(8)
        desde = r.i
        self.coches = []
        for _ in range(r.numero(2000)):
            coche = r.texto()
            self.coches.append((coche, [Reglaje(r) for _ in range(r.numero(20000))]))
        self.cuerpo, self.despues = r.i - desde, b[r.i:]
        if self.escribir() != b:
            raise ValueError(RARO)

    def escribir(self):
        cuerpo = struct.pack("<i", len(self.coches)) + b"".join(en_bytes(c) + struct.pack("<i", len(l)) + b"".join(x.escribir() for x in l) for c, l in self.coches)
        return self.antes + struct.pack("<i", self.largo + len(cuerpo) - self.cuerpo) + self.cabeza + cuerpo + self.despues

    def de(self, coche):
        return next((l for c, l in self.coches if acrally.simple(c) == acrally.simple(coche)), [])


# --- del idioma del juego al del taller ------------------------------------------------------------
def nombres(claves):
    """{clave del juego: (nombre del taller, por cuánto se multiplica, unidad)} de lo que se sabe qué es."""
    r = {}
    for k in claves:
        grupo, _, resto = k.partition(".")
        rueda, _, cual = resto.partition(".")
        if grupo in ("Wheels", "Suspensions", "Dampers") and rueda in RUEDAS and cual in POR_RUEDA:
            nombre, por, unidad = POR_RUEDA[cual]
            r[k] = (f"{nombre}_{RUEDAS[rueda]}", por, unidad)
        elif k in SUELTOS:
            r[k] = SUELTOS[k]
    # El que manda en el equilibrio es el de detrás; en un tracción delantera, el que hay.
    ejes = [e for e in ("Rear", "Front", "Centre") if f"Differentials.{e}.LSDPreload" in claves]
    for i, e in enumerate(ejes):
        r[f"Differentials.{e}.LSDPreload"] = ("DIFF_PRELOAD" if i == 0 else f"DIFF_PRELOAD_{'DELANTE' if e == 'Front' else 'CENTRO'}", 1, "")
    return r


LIMITES = {acrally.simple(c): v for c, v in json.loads(Path(__file__).with_name("rally_limites.json").read_text(encoding="utf-8"))["coches"].items()}


def en_ajustes(coche, valores):
    """Los valores de un reglaje como los ajustes que entiende el taller, cada uno con lo que ese coche permite."""
    limites, v, salida = LIMITES.get(acrally.simple(coche), {}), dict(valores), []
    for clave, (nombre, por, unidad) in nombres(v).items():
        lim = limites.get(clave) or (REPARTO if clave.endswith(".FrontBias") else None)
        try:
            valor = float(v[clave])
        except ValueError:
            continue
        if not lim or lim[2] <= 0:
            continue
        # Alguno de los que trae el juego se sale de sus propios límites: entonces el límite es él.
        salida.append({"name": nombre, "label": nombre, "value": valor, "min": min(lim[0], valor), "max": max(lim[1], valor), "step": lim[2], "mult": por, "units": unidad, "readOnly": False, "clave": clave})
    return salida


def como_estaba(antes, valor):
    """El número nuevo escrito con la misma forma que tenía el viejo."""
    return f"{valor:.{len(antes.partition('.')[2])}f}" if "." in antes else str(round(valor))


class Garaje:
    juego, nombre_juego = "AssettoCorsaRally", "Assetto Corsa Rally"
    cierra = "Cierra el juego del todo y lo dejo guardado. Con él abierto no se puede."
    hecho = f"Hecho. Está guardado como {NUESTRO}. Elígelo en el juego antes de salir, corre el tramo y me cuentas."
    deshecho = f"Ya está como antes, y guardado como {NUESTRO}."
    poniendo = "Lo estoy guardando."

    def __init__(self, datos, ruta=None, en_marcha=abierto):
        self.eleccion, self.copias = Path(datos) / "rally_reglaje.json", Path(datos) / "copias_rally"
        self._ruta, self.en_marcha = ruta, en_marcha
        self.cerrojo = threading.RLock()
        self.activo, self.coche_, self.pista = False, "", ""
        self._leido, self._archivo, self.fallo = None, None, ""
        self.pendiente, self.respuesta = None, None
        self._visto_abierto = 0.0
        self._abierto, self._mirado, self._corre = False, -99.0, -99.0

    @property
    def ruta(self):
        return self._ruta or guardados()

    def ver(self, datos):
        """Con cada mirada: si el juego de ahora es este, y con qué coche y en qué tramo."""
        juego = (datos or {}).get("GameName")
        if juego:
            self.activo = acrally.es(juego)
        n = (datos or {}).get("NewData") if self.activo and (datos or {}).get("GameRunning") else None
        if n:
            self._corre = time.monotonic()
        if n and n.get("CarModel"):
            self.coche_, self.pista = n["CarModel"], n.get("TrackName") or self.pista

    def leer(self):
        """El archivo, si ha cambiado desde la última vez. None si no hay o no se entiende."""
        with self.cerrojo:
            try:
                marca = (self.ruta.stat().st_mtime_ns, self.ruta.stat().st_size) if self.ruta else None
            except OSError:
                marca = None
            if marca is None:
                self._leido, self._archivo, self.fallo = None, None, ""
            elif marca != self._leido:
                try:
                    self._archivo, self.fallo = Archivo(self.ruta.read_bytes()), ""
                    self._leido = marca
                except OSError:
                    self._archivo = None   # lo está escribiendo el juego: a la próxima
                except ValueError as e:
                    self._archivo, self.fallo, self._leido = None, str(e), marca
            return self._archivo

    def lista(self):
        a = self.leer()
        return a.de(self.coche_) if a else []

    def _elegido(self):
        """El que dice el piloto que lleva puesto o, si no ha dicho nada, el último que guardó."""
        todos = self.lista()
        quiere = ajustes.leer_json(self.eleccion, {}, dict).get(acrally.simple(self.coche_))
        return next((r for r in todos if r.nombre == quiere), None) or max(todos, key=lambda r: r.hora, default=None)

    def elegir(self, nombre):
        if not any(r.nombre == nombre for r in self.lista()):
            raise ValueError("Ese reglaje ya no está en el juego.")
        todo = ajustes.leer_json(self.eleccion, {}, dict)
        todo[acrally.simple(self.coche_)] = nombre
        ajustes.guardar_json(self.eleccion, todo)

    def coche(self):
        """Lo mismo que cuenta la app de Assetto Corsa: el coche y sus ajustes, con sus límites."""
        with self.cerrojo:
            return self.coche_fijo() if self.activo else None

    def coche_fijo(self):
        """Lo mismo, aunque ya se haya cerrado el juego y SimHub esté con otra cosa."""
        with self.cerrojo:
            r = self._elegido()
            if not r:
                return None
            lista = en_ajustes(r.coche, r.valores)
            return {"coche": acrally.simple(r.coche), "nombre": self.coche_ or r.coche, "pista": r.tramo or "cualquier tramo", "ajustes": lista, "editable": not self.abierto_ahora(), "impuesto": False, "rally": r.nombre, "respuesta": self.respuesta} if lista else None

    def falta(self):
        """Por qué no hay reglaje que tocar, con este juego."""
        if self.fallo:
            return self.fallo
        if not self.coche_:
            return "Sal a un tramo con ese coche, que sepa cuál es."
        return "Aún no hay ningún reglaje guardado de este coche. Guarda uno en el juego, aunque sea el de serie con otro nombre, y parto de él."

    def abierto_ahora(self):
        ahora = time.monotonic()
        if ahora - self._corre < 5:
            self._abierto, self._visto_abierto = True, ahora   # llegan datos: no hace falta preguntarle a Windows
        elif ahora - self._mirado > 4:
            self._mirado, antes = ahora, self._abierto
            try:
                self._abierto = self.en_marcha()
            except OSError:
                self._abierto = True   # si no se puede saber, no se escribe
            if self._abierto or antes:
                self._visto_abierto = ahora
        return self._abierto

    # --- escribir ----------------------------------------------------------------------------------
    def encargar(self, orden, de):
        with self.cerrojo:
            self.pendiente, self.respuesta = {**orden, "de": de}, None

    def olvidar(self):
        with self.cerrojo:
            self.pendiente = None

    def seguir(self):
        """Pone lo encargado en cuanto se puede. El juego vuelve a escribir su archivo al cerrarse: por eso se espera un poco."""
        if not self.pendiente or self.abierto_ahora() or time.monotonic() - self._visto_abierto < REPOSO:
            return
        with self.cerrojo:
            orden = self.pendiente
            self.pendiente = None
            if not orden:
                return
            try:
                self.respuesta = {"id": orden["id"], "hechos": self._poner(orden)}
            except (OSError, ValueError) as e:
                self.respuesta = {"id": orden["id"], "error": str(e) if isinstance(e, ValueError) else "No he podido escribir en los reglajes de Assetto Corsa Rally. Pon los cambios a mano."}

    def _poner(self, orden):
        antes = self.ruta.read_bytes()
        a = Archivo(antes)
        suyos = a.de(orden["coche"])
        base = next((r for r in suyos if r.nombre == orden["de"]), None)
        if not base:
            raise ValueError("Ya no encuentro el reglaje del que partía. Pídeme otro.")
        ahora = {x["name"]: x for x in en_ajustes(base.coche, base.valores)}
        nuevo, hechos, valores = Reglaje(Lectura(base.escribir())), [], dict(base.valores)
        for c in orden["cambios"]:
            x = ahora.get(c["name"])
            if not x:
                continue
            valores[x["clave"]] = como_estaba(valores[x["clave"]], c["value"])
            hechos.append({"name": c["name"], "antes": x["value"], "ahora": float(valores[x["clave"]])})
        if not hechos:
            raise ValueError("Ese reglaje ya no tiene los ajustes que iba a cambiar. Pídeme otro.")
        nuevo.con_nombre, nuevo.nombre, nuevo.hora = 1, NUESTRO, EPOCA + int(time.time() * 1e7)
        nuevo.valores = [(k, valores[k]) for k, _ in base.valores]
        sitio = next((i for i, r in enumerate(suyos) if r.nombre == NUESTRO), None)
        if sitio is None:
            suyos.append(nuevo)
        else:
            suyos[sitio] = nuevo
        despues = a.escribir()
        # Se vuelve a leer lo que se va a guardar: los demás tienen que estar idénticos.
        ver = Archivo(despues)
        los_demas = lambda f: [r.crudo for _, l in f.coches for r in l if not (r.nombre == NUESTRO and acrally.simple(r.coche) == acrally.simple(base.coche))]
        if los_demas(ver) != los_demas(Archivo(antes)):
            raise ValueError(RARO)
        self.copias.mkdir(parents=True, exist_ok=True)
        (self.copias / f"{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 10**9:09d}.sav").write_bytes(antes)
        for vieja in sorted(self.copias.glob("*.sav"))[:-20]:
            vieja.unlink()
        temporal = self.ruta.with_name(self.ruta.name + ".spotter")
        temporal.write_bytes(despues)
        if self.ruta.read_bytes() != antes:
            temporal.unlink()
            raise ValueError("El juego ha guardado algo mientras tanto. Pídemelo otra vez.")
        shutil.copystat(self.ruta, temporal)
        os.utime(temporal)
        temporal.replace(self.ruta)
        self.elegir_sin_mirar(base.coche)
        return hechos

    def elegir_sin_mirar(self, coche):
        todo = ajustes.leer_json(self.eleccion, {}, dict)
        todo[acrally.simple(coche)] = NUESTRO
        ajustes.guardar_json(self.eleccion, todo)

    def estado(self):
        """Lo que enseña la pantalla, o None si no se está con este juego."""
        if not self.activo:
            return None
        e, a_mano = self._elegido(), self.pendiente
        hora = lambda r: max(0, (r.hora - EPOCA) / 1e7)
        return {"lista": [{"nombre": r.nombre, "hora": hora(r), "tramo": r.tramo, "superficies": r.superficies} for r in sorted(self.lista(), key=lambda r: -r.hora)], "elegido": e.nombre if e else "", "coche": self.coche_,
                "falta": "" if e else self.falta(), "abierto": self.abierto_ahora(), "pendiente": bool(a_mano)}
