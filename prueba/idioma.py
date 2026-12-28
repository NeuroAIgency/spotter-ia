"""Idiomas. El programa escribe en español por dentro y cada frase se traduce justo antes de decirla o enseñarla, con idiomas.json.
idioma.js hace lo mismo en la pantalla: si se cambia la forma de buscar aquí, hay que cambiarla allí."""
import functools
import json
import os
import re
from pathlib import Path

import ajustes

BASE = Path(__file__).resolve().parent
ARCHIVO = Path(os.environ.get("SPOTTER_DATOS", BASE)) / "idioma.txt"
# código: (cómo se llama, cómo se le dice a la IA, el modelo del clonador de voz)
LENGUAS = {"es": ("Español", "español de España", "spanish"), "en": ("English", "inglés", "english"), "pt": ("Português", "portugués de Brasil", "portuguese"),
           "fr": ("Français", "francés", "french"), "it": ("Italiano", "italiano", "italian"), "de": ("Deutsch", "alemán", "german")}
FRASE = re.compile(r"(?<=[.!?…])\s+(?=[¡¿«\"“A-ZÁÉÍÓÚÑ0-9▲▼])")
NUMERO = r"[\d.,:+−-]+"
MEDIDA = re.compile(NUMERO + r"\s?(km/h|km|s|GB|MB|[%°])?")
faltan = set()   # lo que no se ha sabido traducir, para las pruebas
_actual = {"codigo": "es", "exactas": {}, "patrones": []}


def codigo():
    return _actual["codigo"]


def elegido():
    guardado = ajustes.leer(ARCHIVO)
    return guardado if guardado in LENGUAS else None


def _primera_vez():
    """El idioma de Windows, pero solo para quien abre el programa por primera vez: a quien ya lo usaba no se le cambia."""
    if any((ARCHIVO.parent / nombre).exists() for nombre in ("registro.txt", "voz.json", "botones.json", "piloto.db")):
        return "es"
    try:
        import ctypes

        return {0x0A: "es", 0x09: "en", 0x16: "pt", 0x0C: "fr", 0x10: "it", 0x07: "de"}.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")
    except (AttributeError, OSError):
        return "es"


def _patron(texto, traducido):
    trozos = re.split(r"(\{\w+#?\})", texto)
    letras = max((t for t in trozos if not t.startswith("{")), key=len, default="")
    expresion = "".join(f"(?P<h{t[1:-1].rstrip('#')}>{NUMERO if t.endswith('#}') else '.+?'})" if re.fullmatch(r"\{\w+#?\}", t) else re.escape(t) for t in trozos)
    # Primero las que empiezan por palabras y, entre ellas, las más largas: son las que menos se confunden.
    return (not texto.startswith("{"), sum(len(t) for t in trozos if not t.startswith("{"))), letras, re.compile(expresion, re.S), re.sub(r"\{(\w+)#\}", r"{\1}", traducido)


def poner(nuevo):
    nuevo = nuevo if nuevo in LENGUAS else "es"
    exactas, patrones = {}, []
    if nuevo != "es":
        d = json.loads((BASE / "idiomas.json").read_text(encoding="utf-8"))
        cual = d["lenguas"].index(nuevo)
        for texto, lenguas in d["textos"].items():
            if re.search(r"\{\w+#?\}", texto) and "{equipo}" not in texto:
                patrones.append(_patron(texto, lenguas[cual]))
            else:
                exactas[texto] = lenguas[cual]
        patrones.sort(key=lambda p: p[0], reverse=True)
    _actual.update(codigo=nuevo, exactas=exactas, patrones=patrones)
    _traducir.cache_clear()


def guardar(nuevo):
    ajustes.guardar(ARCHIVO, nuevo)
    poner(nuevo)


def _numeros(texto):
    # Solo en inglés los decimales van con punto.
    return re.sub(r"(?<=\d),(?=\d)", ".", texto) if _actual["codigo"] == "en" else texto


def _entera(texto, hondo, suelta):
    """La frase tal cual, o con huecos. suelta: deja que en un hueco quepan varias frases."""
    if texto in _actual["exactas"]:
        return _actual["exactas"][texto]
    for _, letras, expresion, traducido in _actual["patrones"]:
        if letras not in texto:
            continue
        m = expresion.fullmatch(texto)
        if not m or not suelta and any(FRASE.search(g) for g in m.groups()):
            continue
        dentro = {k[1:]: _numeros(g) if re.fullmatch(NUMERO, g) else _buscar(g, hondo + 1)[0] for k, g in m.groupdict().items()}
        return re.sub(r"\{(\w+)\}", lambda h: dentro.get(h.group(1), h.group(0)), traducido)
    return None


def _buscar(texto, hondo=0):
    """(traducción, si se ha sabido)."""
    nucleo = texto.strip()
    if MEDIDA.fullmatch(nucleo) or not re.search(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2}", nucleo):
        return _numeros(texto), True
    antes, despues = texto[:len(texto) - len(texto.lstrip())], texto[len(texto.rstrip()):]
    r = _entera(nucleo, hondo, False)
    if r is None and hondo < 5:
        for separa in (FRASE, re.compile(r"\n"), re.compile(r" · ")):
            partes = separa.split(nucleo)
            if len(partes) > 1:
                cortes, hechas = separa.findall(nucleo), [_buscar(p, hondo + 1) for p in partes]
                if any(h[1] for h in hechas):
                    return antes + "".join(h[0] + c for h, c in zip(hechas, cortes + [""])) + despues, all(h[1] for h in hechas)
        r = _entera(nucleo, hondo, True)
    if r is None and hondo < 5:
        # Una enumeración solo vale si se conocen todas sus partes: así no se toca un nombre propio con comas.
        for corte in ("; ", ", ", " y "):
            partes = nucleo.split(corte)
            if len(partes) > 1:
                hechas = [_buscar(p, hondo + 1) for p in partes]
                if all(h[1] for h in hechas):
                    union = {"en": " and ", "pt": " e ", "fr": " et ", "it": " e ", "de": " und "}[_actual["codigo"]] if corte == " y " else corte
                    return antes + union.join(h[0] for h in hechas) + despues, True
    if r is not None:
        return antes + r + despues, True
    return (_numeros(texto) if len(nucleo) <= 14 else texto), False


@functools.lru_cache(4000)
def _traducir(texto):
    r, sabido = _buscar(texto)
    if not sabido:
        faltan.add(texto)
    return r


def t(texto):
    return texto if _actual["codigo"] == "es" or not isinstance(texto, str) or not texto else _traducir(texto)


poner(elegido() or _primera_vez())
