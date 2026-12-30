"""Graba la pantalla y el sonido del PC, y guarda en memoria solo el último minuto. Va en un proceso aparte y con menos prioridad que el juego.

Habla con grabadora.py por líneas de JSON. Al disco solo va lo que se pide guardar."""
import ctypes
import io
import json
import os
import shutil
import sys
import threading
import time
from collections import deque
from fractions import Fraction
from pathlib import Path

import av
import numpy as np

FOTOGRAMAS, HZ, SOBRA = 30, 48000, 6
RELOJ = Fraction(1, 90000)
ahora = time.perf_counter
# Primero la tarjeta gráfica, que comprime sin quitarle nada al juego. El último siempre está.
COMPRESORES = (("h264_nvenc", 4096, "bgra", {"preset": "p4", "rc": "vbr", "delay": "0", "forced-idr": "1"}), ("hevc_nvenc", 8192, "bgra", {"preset": "p4", "rc": "vbr", "delay": "0", "forced-idr": "1"}),
               ("h264_amf", 4096, "nv12", {"usage": "lowlatency", "quality": "balanced"}), ("hevc_amf", 8192, "nv12", {"usage": "lowlatency", "quality": "balanced"}),
               ("h264_qsv", 4096, "nv12", {"preset": "veryfast", "async_depth": "1"}), ("h264_mf", 1920, "nv12", {}), ("libx264", 1920, "yuv420p", {"preset": "ultrafast", "tune": "zerolatency"}))


def contar(que, **datos):
    print(json.dumps({"que": que, **datos}), flush=True)


# --- qué pantalla ------------------------------------------------------------------------------------
def pantallas():
    """Los monitores de la tarjeta principal: {monitor: puesto}. Es como los cuenta la captura de Windows."""
    dxgi = ctypes.WinDLL("dxgi")
    iid = (ctypes.c_ubyte * 16)(*bytes.fromhex("78ae0a776ff2ba4da829253c83d1b387"))
    llama = lambda cosa, puesto, *args: ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *(type(a) for a in args))(ctypes.cast(ctypes.cast(cosa, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))[puesto])(cosa, *args)
    fabrica, tarjeta, r = ctypes.c_void_p(), ctypes.c_void_p(), {}
    if dxgi.CreateDXGIFactory1(iid, ctypes.byref(fabrica)) or llama(fabrica, 7, ctypes.c_uint(0), ctypes.cast(ctypes.byref(tarjeta), ctypes.c_void_p)):
        return r
    for i in range(16):
        salida, ficha = ctypes.c_void_p(), (ctypes.c_ubyte * 96)()
        if llama(tarjeta, 7, ctypes.c_uint(i), ctypes.cast(ctypes.byref(salida), ctypes.c_void_p)):
            break
        if not llama(salida, 7, ctypes.cast(ficha, ctypes.c_void_p)):
            r[int.from_bytes(bytes(ficha[88:92]), "little")] = i
        llama(salida, 2)
    llama(tarjeta, 2), llama(fabrica, 2)
    return r


def del_juego():
    """El monitor de la ventana que está delante: (monitor, x, y, ancho, alto, si la ventana lo llena)."""
    from ctypes import wintypes as w

    class Ficha(ctypes.Structure):
        _fields_ = [("cbSize", w.DWORD), ("todo", w.RECT), ("util", w.RECT), ("dwFlags", w.DWORD)]

    u = ctypes.WinDLL("user32")
    u.GetForegroundWindow.restype = u.MonitorFromWindow.restype = ctypes.c_void_p
    u.MonitorFromWindow.argtypes, u.GetMonitorInfoW.argtypes, u.GetWindowRect.argtypes = [ctypes.c_void_p, w.DWORD], [ctypes.c_void_p, ctypes.c_void_p], [ctypes.c_void_p, ctypes.c_void_p]
    ventana = u.GetForegroundWindow()
    monitor, f, v = u.MonitorFromWindow(ventana, 1), Ficha(ctypes.sizeof(Ficha)), w.RECT()
    u.GetMonitorInfoW(monitor, ctypes.byref(f))
    u.GetWindowRect(ventana, ctypes.byref(v))
    t = f.todo
    return monitor, t.left, t.top, t.right - t.left, t.bottom - t.top, v.left <= t.left and v.top <= t.top and v.right >= t.right and v.bottom >= t.bottom


def abrir_pantalla(donde, despacio=False):
    """Genera los fotogramas de ese monitor. La manera rápida ve también los juegos a pantalla completa; la otra vale para cualquier PC."""
    monitor, x, y, ancho, alto, _ = donde
    if despacio:
        with av.open("desktop", format="gdigrab", options={"framerate": str(FOTOGRAMAS), "draw_mouse": "0", "offset_x": str(x), "offset_y": str(y), "video_size": f"{ancho}x{alto}"}) as c:
            yield from c.decode(video=0)
        return
    puesto = pantallas()[monitor & 0xFFFFFFFF]
    g = av.filter.Graph()
    pasos = [g.add("ddagrab", f"output_idx={puesto}:framerate={FOTOGRAMAS}:draw_mouse=0"), g.add("hwdownload"), g.add("format", "bgra"), g.add("buffersink")]
    for a, b in zip(pasos, pasos[1:]):
        a.link_to(b)
    g.configure()
    while True:
        try:
            yield g.pull()
        except (BlockingIOError, av.error.BlockingIOError):
            time.sleep(0.004)


# --- sonido --------------------------------------------------------------------------------------------
def oir():
    """Genera lo que suena por los altavoces, en trozos de una décima."""
    import soundcard

    altavoz = soundcard.default_speaker()
    with soundcard.get_microphone(altavoz.id, include_loopback=True).recorder(samplerate=HZ, channels=2, blocksize=HZ // 20) as r:
        while True:
            yield r.record(numframes=HZ // 10)


class Sonido:
    def __init__(self):
        self.trozos, self.hay, self._sigue, self._n = deque(), False, 0.0, 0

    def poner(self, x, t):
        """Los trozos van seguidos, aunque lleguen a saltos. Solo se recolocan si se han separado de verdad de la hora."""
        x = np.asarray(x, np.float32).reshape(len(x), -1)
        x = x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, axis=1)
        inicio = t - len(x) / HZ
        if not self.trozos or abs(inicio - self._sigue) > 0.12:
            self._sigue = inicio
        self.trozos.append((self._sigue, (np.clip(x, -1, 1) * 32767).astype(np.int16)))
        self._sigue += len(x) / HZ
        while self.trozos and self.trozos[0][0] < t - 75:
            self.trozos.popleft()

    def seguir(self):
        while True:
            try:
                for x in oir():
                    self.hay = True
                    self.poner(x, ahora())
            except Exception as e:   # sin altavoces, o los ha cambiado: el vídeo sigue, y se vuelve a probar
                print("Sonido:", type(e).__name__, e, file=sys.stderr, flush=True)
            self.hay = False
            time.sleep(5)

    def entre(self, a, b):
        """Todo lo que ha sonado entre esas horas; donde no hay nada, silencio."""
        r = np.zeros((max(1, int((b - a) * HZ)), 2), np.int16)
        for t, x in list(self.trozos):
            i = round((t - a) * HZ)
            d, h = max(0, i), min(len(r), i + len(x))
            if h > d:
                r[d:h] = x[d - i:h - i]
        return r


# --- vídeo ---------------------------------------------------------------------------------------------
class Compresor:
    def __init__(self, ancho, alto, descartados=()):
        for nombre, tope, formato, opciones in COMPRESORES:
            if nombre in descartados or nombre not in av.codecs_available or ancho > tope and tope > 1920:
                continue
            k = min(1.0, tope / ancho)
            w, h = int(ancho * k) // 2 * 2, int(alto * k) // 2 * 2
            try:
                c = av.CodecContext.create(nombre, "w")
                c.width, c.height, c.pix_fmt, c.time_base, c.framerate = w, h, formato, RELOJ, Fraction(FOTOGRAMAS)
                c.bit_rate = int(min(40e6, max(6e6, w * h * FOTOGRAMAS * 0.12)))
                c.gop_size, c.max_b_frames, c.options = FOTOGRAMAS * 2, 0, opciones
                c.open()
            except Exception as e:
                print(f"{nombre}: {type(e).__name__} {e}", file=sys.stderr, flush=True)
                continue
            self.c, self.nombre, self.ancho, self.alto, self.formato = c, nombre, w, h, formato
            return
        raise RuntimeError("ningún compresor de vídeo funciona en este PC")

    def meter(self, f, t):
        if (f.width, f.height, f.format.name) != (self.ancho, self.alto, self.formato):
            f = f.reformat(self.ancho, self.alto, self.formato)
        f.pts, f.time_base = int(t / RELOJ), RELOJ
        return [(p.pts * float(RELOJ), bool(p.is_keyframe), bytes(p)) for p in self.c.encode(f)]


class Grabadora:
    def __init__(self, segundos=60):
        self.segundos, self.paquetes, self.cerrojo = segundos, deque(), threading.Lock()
        self.sonido, self.compresor, self.descartados = Sonido(), None, set()
        self.cero, self.negros, self.medida = ahora(), 0, None

    def seguir(self):
        despacio, fallos = False, 0
        while True:
            donde, vistos = del_juego(), 0
            try:
                for f in abrir_pantalla(donde, despacio):
                    vistos += 1
                    self._fotograma(f, "despacio" if despacio else "rápido")
                    if vistos % (FOTOGRAMAS * 3) == 0:
                        self._mirar(f)
                        if self.negros and self.negros % 3 == 0:   # por aquí solo se ve negro: se prueba de la otra manera
                            despacio = not despacio
                            break
                        if (otra := del_juego())[5] and otra[:5] != donde[:5]:   # el juego está en otro monitor
                            break
                fallos = 0
            except Exception as e:
                print(f"Captura: {type(e).__name__} {e}", file=sys.stderr, flush=True)
                fallos = 0 if vistos > FOTOGRAMAS * 5 else fallos + 1
                if fallos >= 3:
                    if despacio:
                        contar("fallo", texto=f"Windows no me deja ver la pantalla: {type(e).__name__}: {str(e)[:150]}")
                        time.sleep(20)
                    despacio, fallos = True, 0
                time.sleep(0.4)

    def _fotograma(self, f, como):
        if self.compresor is None or self.medida != (f.width, f.height):
            self.compresor, self.medida = Compresor(f.width, f.height, self.descartados), (f.width, f.height)
            with self.cerrojo:
                self.paquetes.clear()   # lo de antes tiene otra medida: no puede ir en el mismo vídeo
            contar("lista", como=como, compresor=self.compresor.nombre, ancho=self.compresor.ancho, alto=self.compresor.alto)
        try:
            nuevos = self.compresor.meter(f, ahora() - self.cero)
        except Exception as e:
            print(f"{self.compresor.nombre}: {type(e).__name__} {e}", file=sys.stderr, flush=True)
            self.descartados.add(self.compresor.nombre)
            self.compresor = None
            return
        with self.cerrojo:
            self.paquetes.extend(nuevos)
            while self.paquetes and self.paquetes[-1][0] - self.paquetes[0][0] > self.segundos + SOBRA:
                self.paquetes.popleft()

    def _mirar(self, f):
        """Si el juego va a pantalla completa exclusiva, hay PC en los que solo se ve negro."""
        p = f.planes[0]
        negro = f.format.name.startswith("bgr") and np.frombuffer(p, np.uint8).reshape(-1, p.line_size)[::37, :f.width * 4].reshape(-1, 4)[:, :3].max() < 20
        self.negros = self.negros + 1 if negro else 0
        if self.negros in (0, 5) and (self.negros or getattr(self, "avisado", False)):
            self.avisado = bool(self.negros)
            contar("negro", si=self.avisado)

    def guardar(self, ruta):
        with self.cerrojo:
            todo, c = list(self.paquetes), self.compresor
        fin = todo[-1][0] if todo else 0
        claves = [i for i, p in enumerate(todo) if p[1]]
        if not claves or c is None:
            raise RuntimeError("todavía no tengo nada grabado")
        # Se corta en el último fotograma entero de antes del minuto: puede salir un segundo de más, nunca de menos.
        i = max((i for i in claves if todo[i][0] <= fin - self.segundos), default=claves[0])
        todo = todo[i:]
        a, b = todo[0][0], fin + 1 / FOTOGRAMAS
        crudo = b"".join(p[2] for p in todo)
        cabecera = bytes(c.c.extradata or b"")
        if cabecera.startswith(b"\0\0") and not any(crudo.find(m, 0, 400) >= 0 for m in ((b"\0\0\1\x67", b"\0\0\1\x27") if c.nombre.startswith(("h264", "lib")) else (b"\0\0\1\x40",))):
            crudo = cabecera + crudo
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(ruta.parent).free < 1e9:
            raise RuntimeError("queda menos de 1 GB libre en el disco")
        temporal = ruta.with_suffix(".parte")
        try:
            with av.open(io.BytesIO(crudo), format="hevc" if c.nombre.startswith("hevc") else "h264") as entra, av.open(str(temporal), "w", format="mp4", options={"movflags": "+faststart"}) as sale:
                v = sale.add_stream_from_template(entra.streams.video[0])
                v.time_base = RELOJ
                s = sale.add_stream("aac", rate=HZ, layout="stereo", bit_rate=192000)
                sonido, n = self.sonido.entre(a + self.cero, b + self.cero), 0
                for p, (t, *_ ) in zip((p for p in entra.demux(video=0) if p.size), todo):
                    p.stream, p.time_base = v, RELOJ
                    p.pts = p.dts = int((t - a) / RELOJ)
                    p.duration = int(90000 / FOTOGRAMAS)
                    sale.mux(p)
                    while n < len(sonido) and n / HZ < t - a + 0.5:
                        n = self._sonido(sale, s, sonido, n)
                while n < len(sonido):
                    n = self._sonido(sale, s, sonido, n)
                sale.mux(s.encode(None))
            os.replace(temporal, ruta)
        finally:
            temporal.unlink(missing_ok=True)
        return b - a, bool(np.abs(sonido[::50].astype(np.int32)).max() > 30)

    @staticmethod
    def _sonido(sale, s, sonido, n):
        trozo = sonido[n:n + 1024]
        f = av.AudioFrame.from_ndarray(trozo.reshape(1, -1), format="s16", layout="stereo")
        f.sample_rate, f.pts, f.time_base = HZ, n, Fraction(1, HZ)
        sale.mux(s.encode(f))
        return n + len(trozo)


def principal():
    if sys.platform == "win32":
        try:
            ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)   # las medidas de verdad, no las que Windows ajusta
        except (OSError, AttributeError):
            pass
    g = Grabadora()
    threading.Thread(target=g.sonido.seguir, daemon=True).start()
    threading.Thread(target=g.seguir, daemon=True).start()
    for linea in sys.stdin:
        orden = json.loads(linea)
        if orden.get("que") == "guardar":
            try:
                dura, suena = g.guardar(orden["ruta"])
                contar("guardado", ruta=orden["ruta"], dura=round(dura, 1), suena=suena)
            except Exception as e:
                print("Guardar:", type(e).__name__, e, file=sys.stderr, flush=True)
                contar("sin_guardar", texto=str(e)[:200])
    os._exit(0)   # el programa se ha cerrado: la captura no espera a nadie


if __name__ == "__main__":
    principal()
