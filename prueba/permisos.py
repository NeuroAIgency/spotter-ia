"""Si SimHub está abierto como administrador. No debe: deja de llevarse bien con el programa del volante y con la telemetría de los juegos."""
import sys


def como_administrador():
    """Verdadero solo si alguien lo ha elevado a propósito. Con el control de cuentas quitado todo va así, y no se puede evitar."""
    if sys.platform != "win32":
        return False
    import ctypes
    k, a = ctypes.WinDLL("kernel32"), ctypes.WinDLL("advapi32")
    k.GetCurrentProcess.restype = ctypes.c_void_p
    a.OpenProcessToken.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
    a.GetTokenInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    llave, tipo, largo = ctypes.c_void_p(), ctypes.c_uint32(), ctypes.c_uint32()
    if not a.OpenProcessToken(k.GetCurrentProcess(), 8, ctypes.byref(llave)):
        return False
    try:
        # 18 es TokenElevationType, y 2, "elevado teniendo también una llave normal".
        return bool(a.GetTokenInformation(llave, 18, ctypes.byref(tipo), 4, ctypes.byref(largo))) and tipo.value == 2
    finally:
        k.CloseHandle(llave)
