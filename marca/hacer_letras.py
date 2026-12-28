"""Copia a prueba/ las letras del dashboard y mide cada una, para que el dorsal y el nombre quepan y queden centrados.

Se usan tal cual las publican sus autores (OFL o Apache): no se recortan ni se les cambia el nombre."""
import json
import shutil
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

AQUI = Path(__file__).parent
LETRAS = {"velocidad": ("Velocidad", "Kanit-BlackItalic"), "clasica": ("Clásica", "RacingSansOne-Regular"), "estela": ("Estela", "FasterOne-Regular"), "comic": ("Cómic", "Bangers-Regular"),
          "pincel": ("Pincel", "Knewave-Regular"), "rotulador": ("Rotulador", "PermanentMarker-Regular"), "firma": ("Firma", "RockSalt-Regular"), "gorda": ("Gorda", "BowlbyOne-Regular"),
          "bloque": ("Bloque", "Bungee-Regular"), "plantilla": ("Plantilla", "BlackOpsOne-Regular"), "cuadrada": ("Cuadrada", "RussoOne-Regular"), "estrecha": ("Estrecha", "SquadaOne-Regular"),
          "lineas": ("Líneas", "Monoton-Regular"), "afilada": ("Afilada", "Shojumaru-Regular"), "pintura": ("Pintura", "RubikWetPaint-Regular"), "futuro": ("Futuro", "Audiowide-Regular"),
          "neones": ("Tubo", "BungeeShade-Regular"), "filo": ("Filo", "BungeeInline-Regular"), "cartel": ("Cartel", "Anton-Regular"), "digital": ("Digital", "Quantico-BoldItalic"), "ancha": ("Ancha", "Goldman-Bold"),
          "pixel": ("Píxel", "PressStart2P-Regular"), "fallo": ("Interferencia", "RubikGlitch-Regular"), "metal": ("Metal", "MetalMania-Regular"), "oeste": ("Oeste", "Rye-Regular"), "deporte": ("Deporte", "FugazOne-Regular"),
          "corte": ("Corte", "SairaStencilOne-Regular"), "tinta": ("Tinta", "Ultra-Regular"), "terror": ("Terror", "Nosifer-Regular"), "suave": ("Suave", "Sansita-BlackItalic"), "dados": ("Bloques", "Slackey-Regular"),
          "circuito": ("Circuito", "Wallpoet-Regular"), "tebeo": ("Tebeo", "LuckiestGuy-Regular"), "espacio": ("Órbita", "ZenDots-Regular")}
SIGNOS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚÜÑÇÀÈÌÒÙÂÊÎÔÛÄÖÃÕ .-_'&!#/+"
origen, destino = Path(sys.argv[1]), AQUI.parent / "prueba"
medidas, licencias = {}, []
for clave, (nombre, archivo) in LETRAS.items():
    t = TTFont(origen / f"{archivo}.ttf")
    em, mapa, ancho, hhea, os2 = t["head"].unitsPerEm, t.getBestCmap(), t["hmtx"], t["hhea"], t["OS/2"]
    # La caja de la línea: Windows y los navegadores usan estas alturas, y según una marca de la letra, unas u otras.
    sube, baja = (os2.sTypoAscender, -os2.sTypoDescender) if os2.fsSelection & 128 else (hhea.ascent, -hhea.descent)
    glifos, cajas = t.getGlyphSet(), []
    from fontTools.pens.boundsPen import BoundsPen
    for c in "0123456789HX":
        p = BoundsPen(glifos)
        glifos[mapa[ord(c)]].draw(p)
        cajas.append((p.bounds[1], p.bounds[3], c))
    n = [b for b in cajas if b[2].isdigit()]
    alto = lambda g: (min(b[0] for b in g), max(b[1] for b in g))
    (a0, a1), (l0, l1) = alto(n), alto([b for b in cajas if not b[2].isdigit()])
    centro = (sube - baja) / 2   # la altura que queda en mitad de la línea
    familia = next(str(x) for i in (16, 1) for x in t["name"].names if x.nameID == i and x.platformID == 3)
    medidas[clave] = {"nombre": nombre, "familia": familia, "archivo": f"letra_{clave}.ttf", "peso": os2.usWeightClass, "cursiva": bool(os2.fsSelection & 1), "linea": round((sube + baja) / em, 4),
                      "alto": round((a1 - a0) / em, 4), "centro": round(((a0 + a1) / 2 - centro) / em, 4), "alto_letras": round((l1 - l0) / em, 4), "centro_letras": round(((l0 + l1) / 2 - centro) / em, 4),
                      "anchos": {c: round(ancho[mapa[ord(c)]][0] / em, 3) for c in SIGNOS if ord(c) in mapa}}
    shutil.copy(origen / f"{archivo}.ttf", destino / f"letra_{clave}.ttf")
    licencias.append(f"{'=' * 90}\n{familia} ({archivo}.ttf), de Google Fonts\n{'=' * 90}\n" + (origen / f"{archivo}.txt").read_text(encoding="utf-8"))
    print(clave, familia, os2.usWeightClass, medidas[clave]["alto"], medidas[clave]["centro"], "sin", [c for c in SIGNOS if ord(c) not in mapa])
(destino / "letras.json").write_text(json.dumps(medidas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
(destino / "letras_licencias.txt").write_text("\n\n".join(licencias), encoding="utf-8")
