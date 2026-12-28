"""Dibuja el logo de Spotter IA y lo escribe en SVG y en prueba/marca.js. La letra es Saira (licencia OFL), convertida a trazos.
Uso: python hacer_logo.py ../../spotter-ia-web/fuentes/saira-e700.woff2"""
import json
import math
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from shapely.geometry import LineString, Point

AMBAR, TINTA, HUESO = "#ffb000", "#0b0d10", "#f4f1ea"
INCLINA = math.tan(math.radians(12))
AQUI = Path(__file__).parent


def redondear(puntos, radio):
    """Un trazado de rectas y curvas, como el de un circuito: cada esquina se cambia por un arco."""
    salida = [puntos[0]]
    for a, b, c in zip(puntos, puntos[1:], puntos[2:]):
        u, v = [(p[0] - b[0], p[1] - b[1]) for p in (a, c)]
        lu, lv = math.hypot(*u), math.hypot(*v)
        d = min(radio, lu * .49, lv * .49)
        p, q = (b[0] + u[0] / lu * d, b[1] + u[1] / lu * d), (b[0] + v[0] / lv * d, b[1] + v[1] / lv * d)
        salida += [((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * b[0] + t * t * q[0], (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * b[1] + t * t * q[1]) for t in [i / 14 for i in range(15)]]
    return salida + [puntos[-1]]


def camino(poligono, mover=lambda x, y: (x, y)):
    return "".join("M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in (mover(*p) for p in list(anillo.coords)[:-1])) + "Z" for anillo in [poligono.exterior, *poligono.interiors])


# La S es la pista; la bola, el coche. Alto 100, de 0 arriba a 100 abajo.
TRAZO = 21
pista = LineString(redondear([(74, 10.5), (12, 10.5), (12, 50), (92, 50), (92, 89.5), (4, 89.5)], 19)).buffer(TRAZO / 2, cap_style="flat", join_style="round", quad_segs=12)
bola = Point(95, 14.5).buffer(14.5, quad_segs=24)
pista = pista.difference(Point(95, 14.5).buffer(20.5, quad_segs=24))
torcer = lambda x, y: (x + (100 - y) * INCLINA, y)
SIMBOLO = {"pista": camino(pista, torcer), "bola": camino(bola, lambda x, y: (x + (100 - 14.5) * INCLINA, y)), "ancho": 130.0, "alto": 100.0}


def letras(texto, alto, x0, y0):
    """Texto en mayúsculas, inclinado, con la línea de base en y0 y las letras de ese alto."""
    f = TTFont(sys.argv[1])
    g, m, h = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    k = alto / f["OS/2"].sCapHeight
    trozos, x = [], x0
    for c in texto:
        if c == " ":
            x += alto * .34
            continue
        pluma = SVGPathPen(g, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        g[m[ord(c)]].draw(TransformPen(pluma, (k, 0, k * INCLINA, -k, x, y0)))
        trozos.append(pluma.getCommands())
        x += h[m[ord(c)]][0] * k + alto * .02
    return "".join(trozos), x


spotter, x = letras("SPOTTER", 62, 0, 81)
ia, fin = letras("IA", 62, x + 15, 81)
LETRAS = {"spotter": spotter, "ia": ia, "ancho": round(fin + 14, 1)}


def svg(archivo, dentro, ancho, alto=100, fondo=None):
    marco = f'<rect width="{ancho}" height="{alto}" fill="{fondo}"/>' if fondo else ""
    (AQUI / archivo).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" role="img" aria-label="Spotter IA">{marco}{dentro}</svg>\n', encoding="utf-8")


simbolo = lambda a, b: f'<path fill="{a}" d="{SIMBOLO["pista"]}"/><path fill="{b}" d="{SIMBOLO["bola"]}"/>'
palabra = lambda a, b, x: f'<g transform="translate({x} 0)"><path fill="{a}" d="{LETRAS["spotter"]}"/><path fill="{b}" d="{LETRAS["ia"]}"/></g>'
SEP = 158
svg("simbolo.svg", simbolo(TINTA, AMBAR), 130)
svg("simbolo-claro.svg", simbolo(HUESO, AMBAR), 130)
svg("logo.svg", simbolo(TINTA, AMBAR) + palabra(TINTA, AMBAR, SEP), SEP + LETRAS["ancho"])
svg("logo-claro.svg", simbolo(HUESO, AMBAR) + palabra(HUESO, AMBAR, SEP), SEP + LETRAS["ancho"])
svg("logo-un-color.svg", simbolo("currentColor", "currentColor") + palabra("currentColor", "currentColor", SEP), SEP + LETRAS["ancho"])
svg("icono.svg", f'<rect width="200" height="200" rx="44" fill="{TINTA}"/><g transform="translate(31 47) scale(1.06)">{simbolo(HUESO, AMBAR)}</g>', 200, 200)
(AQUI.parent / "prueba" / "marca.js").write_text("// El logo, en trazos. Lo escribe marca/hacer_logo.py.\nconst MARCA = " + json.dumps({**SIMBOLO, **{"letras": LETRAS, "separa": SEP}}) + ";\n", encoding="utf-8")
print("ancho del logo", SEP + LETRAS["ancho"])
