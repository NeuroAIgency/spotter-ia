"""Texturas DDS: escribirlas comprimidas (DXT1 y DXT5) y sacar el color medio de una sin descomprimirla entera."""
import struct

import numpy as np

LOTE = 1 << 16


def _bloques(rgba):
    alto, ancho = rgba.shape[:2]
    if alto % 4 or ancho % 4:
        rgba = np.pad(rgba, ((0, -alto % 4), (0, -ancho % 4), (0, 0)), "edge")
        alto, ancho = rgba.shape[:2]
    return rgba.reshape(alto // 4, 4, ancho // 4, 4, 4).swapaxes(1, 2).reshape(-1, 16, 4)


def _color(b):
    """Cada bloque de 16 puntos se guarda con dos colores y una mezcla de ambos por punto."""
    x = b[:, :, :3].astype(np.float32)
    media = x.mean(1, keepdims=True)
    d = x - media
    eje = np.ptp(x, axis=1) + 1e-3
    # El eje por el que más varían los colores del bloque, con unas pocas iteraciones.
    signo = np.sign(np.einsum("nij,ni->nj", d, d[np.arange(len(d)), :, np.argmax(eje, 1)]))
    eje = eje * np.where(signo == 0, 1, signo)
    for _ in range(3):
        eje = np.einsum("nij,ni->nj", d, np.einsum("nij,nj->ni", d, eje))
        eje /= np.linalg.norm(eje, axis=1, keepdims=True) + 1e-9
    t = np.einsum("nij,nj->ni", d, eje)
    puntas = np.stack([media[:, 0] + eje * t.max(1, keepdims=True), media[:, 0] + eje * t.min(1, keepdims=True)], 1)
    q = np.round(np.clip(puntas, 0, 255) * np.array([31, 63, 31], np.float32) / 255).astype(np.uint32)
    c = (q[:, :, 0] << 11 | q[:, :, 1] << 5 | q[:, :, 2]).astype(np.uint16)
    girar = c[:, 0] < c[:, 1]
    c[girar], q[girar] = c[girar][:, ::-1], q[girar][:, ::-1]
    real = q.astype(np.float32) * 255 / np.array([31, 63, 31], np.float32)
    paleta = np.stack([real[:, 0], real[:, 1], (2 * real[:, 0] + real[:, 1]) / 3, (real[:, 0] + 2 * real[:, 1]) / 3], 1)
    cual = ((x[:, :, None] - paleta[:, None]) ** 2).sum(3).argmin(2).astype(np.uint32)
    cual[c[:, 0] == c[:, 1]] = 0
    bits = (cual << (2 * np.arange(16, dtype=np.uint32))).sum(1, dtype=np.uint32)
    salida = np.zeros(len(b), dtype=[("c", "<u2", 2), ("i", "<u4")])
    salida["c"], salida["i"] = c, bits
    return salida


def _alfa(b):
    a = b[:, :, 3].astype(np.float32)
    alto, bajo = a.max(1), a.min(1)
    paso = np.where(alto > bajo, alto - bajo, 1)
    # Orden de DXT5: 0 = el mayor, 1 = el menor y del 2 al 7 de mayor a menor.
    k = np.round((alto[:, None] - a) * 7 / paso[:, None]).astype(np.uint64)
    indice = np.where(k == 0, 0, np.where(k == 7, 1, k + 1)).astype(np.uint64)
    indice[alto == bajo] = 0
    bits = (indice << (3 * np.arange(16, dtype=np.uint64))).sum(1, dtype=np.uint64)
    return (alto.astype(np.uint64) | bajo.astype(np.uint64) << np.uint64(8) | bits << np.uint64(16)).astype("<u8")


def _nivel(rgba, con_alfa):
    trozos, todos = [], _bloques(rgba)
    for i in range(0, len(todos), LOTE):
        b = todos[i:i + LOTE]
        color = _color(b)
        if con_alfa:
            junto = np.zeros(len(b), dtype=[("a", "<u8"), ("c", color.dtype)])
            junto["a"], junto["c"] = _alfa(b), color
            color = junto
        trozos.append(color.tobytes())
    return b"".join(trozos)


def escribir(rgba, con_alfa=False):
    """rgba: alto x ancho x 4, de 0 a 255. Con todos los tamaños reducidos, para que de lejos no parpadee."""
    alto, ancho = rgba.shape[:2]
    niveles, actual = [], rgba
    while True:
        niveles.append(_nivel(actual, con_alfa))
        h, w = actual.shape[:2]
        if h == 1 and w == 1:
            break
        a = actual[:max(1, h // 2 * 2), :max(1, w // 2 * 2)].astype(np.uint16)
        if h > 1:
            a = (a[0::2] + a[1::2])
        if w > 1:
            a = (a[:, 0::2] + a[:, 1::2])
        actual = ((a + 1) // (2 if h == 1 or w == 1 else 4)).astype(np.uint8)
    cabecera = struct.pack("<4s7I44x", b"DDS ", 124, 0x000A1007, alto, ancho, len(niveles[0]), 0, len(niveles))
    formato = struct.pack("<2I4s5I", 32, 4, b"DXT5" if con_alfa else b"DXT1", 0, 0, 0, 0, 0)
    return cabecera + formato + struct.pack("<5I", 0x00401008, 0, 0, 0, 0) + b"".join(niveles)


def color_medio(datos):
    """(r, g, b, a) de 0 a 1, o None si no sé leer ese formato. Mira un tamaño reducido: basta y es inmediato."""
    if len(datos) < 128 or bytes(datos[:4]) != b"DDS ":
        return None
    alto, ancho, _, _, niveles = struct.unpack_from("<5I", datos, 12)
    banderas, codigo, bits, *mascaras = struct.unpack_from("<I4s5I", datos, 80)
    tipo = bytes(codigo)
    if not alto or not ancho:
        return None
    try:
        if banderas & 4 and tipo in (b"DXT1", b"DXT3", b"DXT5"):
            octetos, inicio = 8 if tipo == b"DXT1" else 16, 128
            medida = lambda: max(1, (ancho + 3) // 4) * max(1, (alto + 3) // 4)
            for _ in range(max(1, niveles) - 1):
                if max(ancho, alto) <= 64:
                    break
                inicio += medida() * octetos
                ancho, alto = max(1, ancho // 2), max(1, alto // 2)
            b = np.frombuffer(datos, np.uint8, medida() * octetos, inicio).reshape(-1, octetos)
            c = b[:, -8:-4].copy().view("<u2").astype(np.uint32)
            rgb = [((c >> 11) / 31).mean(), ((c >> 5 & 63) / 63).mean(), ((c & 31) / 31).mean()]
            alfa = 1.0 if tipo == b"DXT1" else float(b[:, :2].mean() / 255) if tipo == b"DXT5" else float(b[:, :8].mean() / 255)
            return *map(float, rgb), alfa
        if bits in (8, 16, 24, 32) and not banderas & 4:
            n = min(ancho * alto, 1 << 20)
            crudo = np.frombuffer(datos, np.uint8, n * bits // 8, 128).reshape(n, -1)
            valor = sum(crudo[:, i].astype(np.uint32) << (8 * i) for i in range(bits // 8))
            canal = lambda m: float((valor & m).mean() / m) if m else None
            r, g, b_, a = map(canal, mascaras)
            if r is None:
                return None
            return r, r if g is None else g, r if b_ is None else b_, 1.0 if a is None else a
    except ValueError:
        pass
    return None
