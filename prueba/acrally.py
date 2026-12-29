"""Assetto Corsa Rally: lo que SimHub no da de este juego. No le llegan ni el reloj del tramo, ni por dónde va el coche, ni cuándo cruza la meta,
y con el juego en pausa o el coche parado dice que no hay nadie jugando.

El juego sí lo publica, en la misma memoria compartida que Assetto Corsa: se lee de ahí y se rellena lo que falta, así que el resto del programa no nota la diferencia."""
import ctypes
import re
import struct
import sys
import time
import unicodedata

import ajustes

JUEGO = "assettocorsarally"
PROGRAMA = "acr.exe"
QUIETO = 0.35        # segundos con el reloj clavado y el coche rodando: eso es la meta
RUEDA = 3.0          # metros
PAUSA_LARGA = 1800   # segundos que se espera a que vuelva de una pausa
TRAS_LA_META = 20    # después de la meta el juego deja de mandar datos y ya no vuelve a ese tramo
MODELOS = tuple(f"TyreTemperature{r}{z}" for r in ("FrontLeft", "FrontRight", "RearLeft", "RearRight") for z in ("Inner", "Middle", "Outer"))


def simple(nombre):
    """Solo letras y números. El juego llama «Hyundai i20N Rally2» en pista a lo que en sus archivos es «HyundaiI20NRally2»."""
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", str(nombre or "")).encode("ascii", "ignore").decode().lower())


def es(juego):
    return (juego or "").lower() == JUEGO


def reloj(texto):
    """«03:25.417», en milésimas, o None."""
    m = re.fullmatch(r"(?:(\d+):)?(\d{1,3}):(\d{2})\.(\d{3})", texto or "")
    return ((int(m[1] or 0) * 60 + int(m[2])) * 60 + int(m[3])) * 1000 + int(m[4]) if m else None


class Memoria:
    """Las páginas que publica el juego. Se abren solo para leer: crearlas nosotros antes que él podría estorbarle."""
    PAGINAS = {"Local\\acpmf_graphics": 268, "Local\\acpmf_static": 524}

    def __init__(self):
        self.vistas = {}
        self.k = None
        if sys.platform == "win32":
            self.k = ctypes.WinDLL("kernel32", use_last_error=True)
            self.k.OpenFileMappingW.restype = self.k.MapViewOfFile.restype = ctypes.c_void_p
            self.k.OpenFileMappingW.argtypes = (ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p)
            self.k.MapViewOfFile.argtypes = (ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t)
            self.k.UnmapViewOfFile.argtypes = self.k.CloseHandle.argtypes = (ctypes.c_void_p,)

    def _pagina(self, nombre, largo):
        if nombre not in self.vistas:
            asa = self.k.OpenFileMappingW(4, 0, nombre)   # 4: solo leer
            if not asa:
                return None
            vista = self.k.MapViewOfFile(asa, 4, 0, 0, largo)
            self.k.CloseHandle(asa)
            if not vista:
                return None
            self.vistas[nombre] = vista
        return ctypes.string_at(self.vistas[nombre], largo)

    def leer(self):
        if not self.k:
            return None
        g, s = (self._pagina(n, l) for n, l in self.PAGINAS.items())
        return descifrar(g, s) if g and s else None

    def soltar(self):
        for vista in self.vistas.values():
            self.k.UnmapViewOfFile(vista)
        self.vistas = {}


def descifrar(g, s):
    texto = lambda b, desde, letras: b[desde:desde + letras * 2].decode("utf-16-le", "replace").partition("\0")[0].strip()
    return {"reloj": reloj(texto(g, 12, 15)), "distancia": struct.unpack_from("<f", g, 156)[0], "sitio": list(struct.unpack_from("<3f", g, 256)),
            "coche": texto(s, 68, 33), "tramo": texto(s, 134, 33), "largo": struct.unpack_from("<f", s, 520)[0]}


class Completar:
    def __init__(self, archivo, leer=None):
        self.archivo = archivo                # {tramo: [salida, meta]}: en qué metro está cada línea, medido por el piloto
        self.memoria = Memoria()
        self.leer = leer or self.memoria.leer
        self.lineas = {k: v for k, v in ajustes.leer_json(archivo, {}, dict).items() if isinstance(v, list) and len(v) == 2}
        self.visto = False                    # si alguna vez ha llegado algo del juego
        self._nada()

    def _nada(self):
        self.tramo, self.ultimo, self.vivo_en = "", None, None
        self._salida()

    def _salida(self):
        self.ms, self.metro, self.cambio, self.entera = None, 0.0, None, False
        self.linea, self.final, self.metido = None, None, None

    def completar(self, datos, ahora):
        """Rellena la lectura de SimHub. Con otro juego no toca nada."""
        if not isinstance(datos, dict) or not es(datos.get("GameName")):
            if self.tramo or self.memoria.vistas:
                self._nada()
                self.memoria.soltar()
            return
        r = self.leer()
        if not r:
            return
        n, corre = datos.get("NewData"), bool(datos.get("GameRunning") and datos.get("NewData"))
        if corre:
            self.visto, self.vivo_en = True, ahora
            if (r["tramo"] or self.tramo) != self.tramo:
                self.tramo = r["tramo"]
                self._salida()
            self._seguir(r, ahora)
            self._rellenar(n, r)
            self.ultimo = dict(n)
        elif self.ultimo and self.vivo_en is not None and r["tramo"] and r["tramo"] == self.tramo and ahora - self.vivo_en < (TRAS_LA_META if self.final is not None else PAUSA_LARGA):
            # En pausa el juego manda ceros y SimHub cree que se ha cerrado. Sin esto, cada pausa sería un tramo abandonado.
            datos.update(GameRunning=True, GamePaused=True, NewData={**self.ultimo, "SpeedKmh": 0, "Throttle": 0})

    # --- la salida y la meta -------------------------------------------------------------------
    def _seguir(self, r, ahora):
        ms, metro = r["reloj"], r["distancia"]
        if ms is None or not (0 <= metro < 1e6):
            return
        if self.ms is None or ms < self.ms - 500:
            # Entra en el tramo, o repite la salida.
            self._salida()
            self.ms, self.metro, self.cambio, self.entera = ms, metro, ahora, ms < 3000
            self.linea = metro if ms < 3000 else None
            return
        if ms != self.ms:
            if self.ms == 0:
                self.linea = self.metro      # el reloj echa a andar al cruzar la línea
            self.ms, self.metro, self.cambio = ms, metro, ahora
            self.final = None                # si parecía la meta y sigue contando, no lo era
        elif self.final is None and ms > 3000 and ahora - self.cambio >= QUIETO and metro - self.metro >= RUEDA:
            self.final = ms
            self.metido = self.metro
            if self.entera and self.linea is not None and self.metido - self.linea > 200:
                self.lineas[self.tramo] = [round(self.linea, 1), round(self.metido, 1)]
                try:
                    ajustes.guardar_json(self.archivo, dict(list(self.lineas.items())[-400:]))
                except OSError as e:
                    print("Sin apuntar el largo del tramo:", e)

    def medidas(self, r):
        """(salida, largo) del tramo. El largo que da el juego cuenta la frenada de después de la meta, y en algún tramo es el de otro: vale hasta que se corre entero una vez."""
        sabido = self.lineas.get(self.tramo)
        salida = self.linea if self.linea is not None else sabido[0] if sabido else 0.0
        return salida, (sabido[1] - sabido[0] if sabido else max(0.0, (r["largo"] or 0.0) - salida))

    def _rellenar(self, n, r):
        salida, largo = self.medidas(r)
        if self.ms is not None:
            n["CurrentLapTime"] = en_texto(self.ms)
        n["CompletedLaps"], n["LastLapTime"] = (1, en_texto(self.final)) if self.final is not None else (0, "00:00:00")
        n["TrackLength"] = largo
        hecho = (self.metido if self.final is not None else r["distancia"]) - salida
        # Hasta que no acaba no está en la meta, aunque el largo que da el juego se quede corto.
        n["TrackPositionPercent"] = 1.0 if self.final is not None else max(0.0, min(0.999, hecho / largo)) if largo > 0 else 0.0
        if any(r["sitio"]):
            n["CarCoordinates"] = r["sitio"]
        for campo in MODELOS:
            n[campo] = 0     # no las da: a SimHub le salen bajo cero


def en_texto(ms):
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms % 60000 / 1000:06.3f}"
