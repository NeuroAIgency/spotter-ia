"""Los símbolos de las notas de rally: uno por cada tipo de curva y de peligro. Cada uno son unos trazos en una hoja de 100 por 100, y se pueden volver a dibujar.

Las curvas se dibujan siempre hacia la derecha: la izquierda es la misma, en espejo."""
import math
import re

# id: nombre y color de serie.
TIPOS = {"horquilla": ("Horquilla", "#ff5a4d"), "c1": ("Curva de 1", "#ff5a4d"), "c2": ("Curva de 2", "#ff8a3d"), "c3": ("Curva de 3", "#ffb000"), "c4": ("Curva de 4", "#ffd24a"), "c5": ("Curva de 5", "#9bd64a"), "c6": ("Curva de 6", "#3ecf6b"),
         "salto": ("Salto", "#4fb3ff"), "rasante": ("Rasante", "#4fb3ff"), "compresion": ("Compresión", "#4fb3ff"), "cruce": ("Cruce", "#eef2f6"), "estrecho": ("Estrecho", "#ffb000"), "puente": ("Puente", "#eef2f6"), "roca": ("Piedras", "#c9a27a"), "agua": ("Agua", "#4fb3ff"),
         "barro": ("Barro", "#b07a4a"), "hielo": ("Hielo", "#a8e4ff"), "gravilla": ("Gravilla", "#c9b48f"), "asfalto": ("Pasa a asfalto", "#9aa6b4"), "tierra": ("Pasa a tierra", "#d69a5b"), "publico": ("Público", "#eef2f6"), "peligro": ("Peligro", "#ff5a4d")}
MAX_TRAZOS, MAX_PUNTOS = 14, 80


def _r(p):
    return [round(p[0], 1), round(p[1], 1)]


def _flecha(puntos, largo=19, abre=40):
    """La línea y su punta, abierta por igual a los dos lados de por donde llega."""
    (x0, y0), (x, y) = puntos[-2], puntos[-1]
    a = math.atan2(y - y0, x - x0)
    ala = lambda s: (x - largo * math.cos(a + s * math.radians(abre)), y - largo * math.sin(a + s * math.radians(abre)))
    return [[_r(p) for p in puntos], [_r(ala(1)), _r((x, y)), _r(ala(-1))]]


def _curva(grados, radio, entra, sale):
    """La carretera desde abajo, girando hacia la derecha, centrada en la hoja."""
    puntos, x, y = [(0.0, 0.0), (0.0, -entra)], 0.0, -entra
    n = max(4, grados // 6)
    for i in range(1, n + 1):
        a = math.radians(grados * i / n)
        puntos.append((x + radio * (1 - math.cos(a)), y - radio * math.sin(a)))
    a, (fx, fy) = math.radians(grados), puntos[-1]
    puntos.append((fx + sale * math.sin(a), fy - sale * math.cos(a)))
    linea, punta = _flecha(puntos)
    todos = linea + punta
    dx, dy = (50 - (min(p[k] for p in todos) + max(p[k] for p in todos)) / 2 for k in (0, 1))
    return [[_r((p[0] + dx, p[1] + dy)) for p in trazo] for trazo in (linea, punta)]


def _arco(x, y, r, desde, hasta, n=16, ry=None):
    return [_r((x + r * math.cos(math.radians(desde + (hasta - desde) * i / n)), y - (ry or r) * math.sin(math.radians(desde + (hasta - desde) * i / n)))) for i in range(n + 1)]


def _onda(y, alto=6, x0=10, x1=90, vueltas=2, n=32):
    return [_r((x0 + (x1 - x0) * i / n, y - alto * math.sin(2 * math.pi * vueltas * i / n))) for i in range(n + 1)]


def _vuelo(x0, y0, x1, y1, alto, n=16):
    """Una parábola: lo que hace un coche en el aire."""
    return [(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - 4 * alto * u * (1 - u)) for u in (i / n for i in range(n + 1))]


def _copo(grados):
    """Un brazo del copo, de punta a punta, con sus dos horquillas."""
    a = math.radians(grados)
    en = lambda d, s=0: _r((50 + d * math.cos(a) - s * math.sin(a), 50 - d * math.sin(a) - s * math.cos(a)))
    return [[en(-42), en(42)]] + [[en(k * 41, 12), en(k * 27), en(k * 41, -12)] for k in (1, -1)]


_CARRETERA = [[[20, 92], [38, 8]], [[80, 92], [62, 8]]]
DE_SERIE = {
    "horquilla": _curva(180, 20, 44, 34), "c1": _curva(135, 21, 40, 26), "c2": _curva(105, 24, 40, 24), "c3": _curva(82, 28, 38, 24), "c4": _curva(60, 36, 34, 26), "c5": _curva(38, 54, 30, 26), "c6": _curva(18, 90, 34, 24),
    "salto": [[[5, 90], [24, 90], [42, 72]], [[72, 90], [95, 90]], *_flecha(_vuelo(30, 46, 84, 70, 38, 22), 20)],
    "rasante": [_arco(50, 88, 42, 180, 0, 24, 34), *_flecha([(50, 42), (50, 8)], 18)],
    "compresion": [_arco(50, 38, 42, 180, 360, 24, 34), *_flecha([(50, 6), (50, 46)], 18)],
    "cruce": [[[50, 92], [50, 8]], [[8, 50], [92, 50]]],
    "estrecho": [[[16, 92], [16, 68], [38, 44], [38, 8]], [[84, 92], [84, 68], [62, 44], [62, 8]]],
    "puente": [[[6, 36], [94, 36]], [[14, 36], [14, 82]], [[86, 36], [86, 82]], _arco(50, 82, 25, 180, 0)],
    "roca": [[[8, 84], [20, 54], [40, 44], [58, 60], [62, 84], [8, 84]], [[62, 84], [68, 66], [82, 62], [93, 84], [62, 84]], [[52, 34], [60, 18], [76, 22], [78, 38], [64, 44], [52, 34]]],
    "agua": [_onda(30), _onda(52), _onda(74)],
    "barro": [_arco(50, 42, 30, 0, 360, 32), _arco(50, 42, 10, 0, 360, 16), _onda(86, 5), [[8, 62], [14, 54]], [[6, 40], [10, 34]], [[92, 62], [86, 54]], [[94, 40], [90, 34]]],
    "hielo": [t for a in (90, 30, 150) for t in _copo(a)],
    "gravilla": [_arco(x, y, r, 0, 360, 12) for x, y, r in ((24, 26, 9), (56, 18, 3), (82, 34, 10), (50, 46, 8), (18, 60, 3), (74, 66, 3), (36, 80, 10), (62, 90, 3), (90, 86, 3))],
    "asfalto": [*_CARRETERA, [[50, 88], [50, 70]], [[50, 55], [50, 41]], [[50, 28], [50, 18]]],
    "tierra": [*_CARRETERA, *[_arco(x, y, 2.5, 0, 360, 8) for x, y in ((40, 82), (58, 68), (45, 52), (55, 36), (49, 20))]],
    "publico": [_arco(27, 32, 11, 0, 360, 18), _arco(27, 86, 18, 180, 0, 16, 30), _arco(73, 32, 11, 0, 360, 18), _arco(73, 86, 18, 180, 0, 16, 30)],
    "peligro": [[[50, 12], [94, 86], [6, 86], [50, 12]], [[50, 38], [50, 60]], [[50, 73], [50, 74]]]}


def de(n):
    """El símbolo que le toca a una nota."""
    if n.get("simbolo") in TIPOS:
        return n["simbolo"]
    if n.get("salto"):
        return "salto"
    if n.get("rasante"):
        return "rasante"
    if n.get("compresion"):
        return "compresion"
    if n.get("lado"):
        return "horquilla" if n["grado"] == 0 else f"c{n['grado']}"
    return ""


def limpiar(d):
    """Lo que ha dibujado el piloto, solo si vale."""
    r = {}
    for k, s in (d if isinstance(d, dict) else {}).items():
        if k not in TIPOS or not isinstance(s, dict):
            continue
        color = s.get("color") if isinstance(s.get("color"), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", s["color"]) else TIPOS[k][1]
        trazos = []
        for t in s.get("trazos") if isinstance(s.get("trazos"), list) else []:
            if isinstance(t, list) and 1 < len(t) <= MAX_PUNTOS and len(trazos) < MAX_TRAZOS and all(isinstance(p, list) and len(p) == 2 and all(type(v) in (int, float) and 0 <= v <= 100 for v in p) for p in t):
                trazos.append(t)
        if trazos:
            r[k] = {"color": color, "trazos": trazos}
    return r


def estado():
    return {k: {"nombre": nombre, "color": color, "trazos": DE_SERIE[k]} for k, (nombre, color) in TIPOS.items()}


assert set(DE_SERIE) == set(TIPOS)
