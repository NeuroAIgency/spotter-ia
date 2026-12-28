"""Lo usa INSTALAR.bat en los pasos que tardan: hace el trabajo y, mientras, un coche da vueltas y el reloj avanza.

    python avance.py "Que se esta haciendo" [--mide carpeta] [--copiar] -- programa argumentos

Solo la biblioteca de Python, porque se usa antes de instalar nada, y solo ASCII: la ventana negra de Windows no siempre sabe mas."""
import os
import re
import subprocess
import sys
import threading
import time

COCHE, PISTA, CADA = "-=[o]>", 26, 0.12


def reloj(segundos):
    return f"{int(segundos) // 60:02d}:{int(segundos) % 60:02d}"


def dibujo(vuelta, segundos, que, megas=None):
    """El coche entra por la izquierda, sale por la derecha y vuelve a empezar."""
    hueco = len(COCHE)
    x = vuelta % (PISTA + hueco)
    pista = ("." * (PISTA + 2 * hueco))[:x] + COCHE + "." * (PISTA + 2 * hueco)
    linea = f"  |{pista[hueco:hueco + PISTA]}| {reloj(segundos)}  "
    return (linea + (f"{megas} MB  " if megas else "") + que)[:78]


def pesa(carpeta):
    total = 0
    for raiz, _, archivos in os.walk(carpeta):
        for a in archivos:
            try:
                total += os.path.getsize(os.path.join(raiz, a))
            except OSError:
                pass
    return total // 1_000_000


class Raton:
    """En la ventana clasica, un clic dentro la deja congelada hasta pulsar una tecla: se quita mientras se trabaja."""
    def __enter__(self):
        self.antes = None
        try:
            import ctypes
            self.k = ctypes.WinDLL("kernel32", use_last_error=True)
            self.k.GetStdHandle.restype = ctypes.c_void_p
            self.k.GetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
            self.k.SetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            self.entrada, modo = self.k.GetStdHandle(-10 & 0xFFFFFFFF), ctypes.c_uint32()
            if self.k.GetConsoleMode(self.entrada, ctypes.byref(modo)):
                self.antes = modo.value
                self.k.SetConsoleMode(self.entrada, (modo.value | 0x80) & ~0x40)
        except (ImportError, AttributeError, OSError):
            pass
        return self

    def __exit__(self, *_):
        if self.antes is not None:
            self.k.SetConsoleMode(self.entrada, self.antes)


def hacer(que, orden, mide=None):
    visible, dicho, megas = sys.stdout.isatty(), [], [None]
    cerrojo, inicio = threading.Lock(), time.monotonic()

    def escribir(texto):
        sys.stdout.write(texto.encode(sys.stdout.encoding or "ascii", "replace").decode(sys.stdout.encoding or "ascii"))
        sys.stdout.flush()

    try:
        p = subprocess.Popen(orden, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"})
    except OSError as e:
        print(f"  No se ha podido abrir {orden[0]}: {e}")
        return 1

    def escuchar():
        for linea in p.stdout:
            texto = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", linea.decode("utf-8", "replace")).rstrip().rpartition("\r")[2].rstrip()
            if texto and not re.search(r"\d%\|", texto):  # las barras de otros programas no se mezclan con la nuestra
                with cerrojo:
                    dicho.append(texto)

    def pesar():
        base = pesa(mide)
        while p.poll() is None:
            megas[0] = max(0, pesa(mide) - base)
            time.sleep(2)

    oyente = threading.Thread(target=escuchar, daemon=True)
    oyente.start()
    if mide:
        threading.Thread(target=pesar, daemon=True).start()

    def soltar():
        with cerrojo:
            lineas, dicho[:] = dicho[:], []
        if lineas:
            escribir(("\r" + " " * 79 + "\r" if visible else "") + "".join(f"  {l}\n" for l in lineas))

    vuelta = 0
    while p.poll() is None:
        soltar()
        if visible:
            escribir("\r" + dibujo(vuelta, time.monotonic() - inicio, que, megas[0]).ljust(79))
        vuelta += 1
        time.sleep(CADA)
    oyente.join(3)
    soltar()
    if visible:
        escribir("\r" + " " * 79 + "\r")
    if p.returncode == 0:
        escribir(f"  Hecho en {reloj(time.monotonic() - inicio)}\n")
    return p.returncode


if __name__ == "__main__":
    corte = sys.argv.index("--")
    antes, orden = sys.argv[1:corte], sys.argv[corte + 1:]
    mide = antes[antes.index("--mide") + 1] if "--mide" in antes else None
    try:
        if "--copiar" in antes:  # en este paso puede hacer falta copiar una direccion con el raton
            sys.exit(hacer(antes[0], orden, mide))
        with Raton():
            sys.exit(hacer(antes[0], orden, mide))
    except KeyboardInterrupt:
        sys.exit(1)
