"""Pegar un texto en el programa que esté delante. Solo Windows, y solo lo usa chat.py después de comprobar que delante está el juego."""
import contextlib
import ctypes
import time

_u = _k = None


def _libs():
    global _u, _k
    if _u is None:
        _u, _k = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
        _k.GlobalAlloc.restype = _k.GlobalLock.restype = _u.GetClipboardData.restype = _u.SetClipboardData.restype = ctypes.c_void_p
        _k.GlobalAlloc.argtypes = (ctypes.c_uint, ctypes.c_size_t)
        _k.GlobalLock.argtypes = _k.GlobalUnlock.argtypes = _k.GlobalFree.argtypes = (ctypes.c_void_p,)
        _u.SetClipboardData.argtypes = (ctypes.c_uint, ctypes.c_void_p)
        _u.OpenClipboard.argtypes = (ctypes.c_void_p,)
    return _u, _k


def _abrir(u):
    for _ in range(20):
        if u.OpenClipboard(None):
            return
        time.sleep(0.02)
    raise OSError("El portapapeles está ocupado.")


def leer():
    u, k = _libs()
    _abrir(u)
    try:
        h = u.GetClipboardData(13)
        if not h:
            return None
        p = k.GlobalLock(h)
        try:
            return ctypes.wstring_at(p) if p else None
        finally:
            k.GlobalUnlock(h)
    finally:
        u.CloseClipboard()


def poner(texto):
    u, k = _libs()
    datos = (texto + "\0").encode("utf-16-le")
    _abrir(u)
    try:
        u.EmptyClipboard()
        h = k.GlobalAlloc(2, len(datos))
        ctypes.memmove(k.GlobalLock(h), datos, len(datos))
        k.GlobalUnlock(h)
        if not u.SetClipboardData(13, h):
            k.GlobalFree(h)
            raise OSError("No he podido usar el portapapeles.")
    finally:
        u.CloseClipboard()


@contextlib.contextmanager
def portapapeles(texto):
    """Lo que tuviera copiado el piloto vuelve a su sitio al acabar."""
    antes = leer()
    poner(texto)
    try:
        yield
    finally:
        time.sleep(0.3)
        if antes is not None and leer() == texto:
            poner(antes)


class _Tecla(ctypes.Structure):
    _fields_ = [("vk", ctypes.c_ushort), ("scan", ctypes.c_ushort), ("marcas", ctypes.c_ulong), ("hora", ctypes.c_ulong), ("extra", ctypes.c_size_t)]


class _Entrada(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("tecla", _Tecla), ("hueco", ctypes.c_byte * 32)]

    _fields_ = [("tipo", ctypes.c_ulong), ("u", _U)]


def _pulsar(vk, soltar=False):
    u, _ = _libs()
    e = _Entrada(1)
    e.u.tecla = _Tecla(vk, u.MapVirtualKeyW(vk, 0), 2 if soltar else 0, 0, 0)
    u.SendInput(1, ctypes.byref(e), ctypes.sizeof(_Entrada))


def pegar():
    for vk, soltar in ((0x11, False), (0x56, False), (0x56, True), (0x11, True)):
        _pulsar(vk, soltar)
        time.sleep(0.02)


def intro():
    _pulsar(0x0D)
    time.sleep(0.1)
    _pulsar(0x0D, True)
