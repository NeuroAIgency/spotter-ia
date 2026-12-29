"""Pasarse notas de rally y reglajes con otra gente, con un código o en un archivo .spotter.

Lo que llega lo ha escrito otra persona: solo se coge lo que se reconoce, campo a campo, y nada se aplica sin que el piloto lo vea antes."""
import json
import math
import re
import urllib.error
import urllib.request

import cuaderno
import simbolos

VERSION = 1
SERVICIO = "https://spotter-ia-compartir.ivanpn98.workers.dev"
MAXIMO = 60_000
DETALLES = ("abre", "cierra", "larga", "fondo", "muy_larga", "corta", "cierra_fin", "abre_fin", "sobre", "ciega", "contra", "frena")


def limpio(texto, largo):
    return " ".join(re.sub(r"[\x00-\x1f\x7f<>]", " ", str(texto if texto is not None else "")).split())[:largo]


def _numero(x, a, b):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and a <= x <= b


def _notas(d):
    if not _numero(d.get("largo"), 200, 100_000) or not isinstance(d.get("notas"), list) or not 0 < len(d["notas"]) <= 400:
        raise ValueError("Esas notas no valen.")
    r = []
    for n in d["notas"]:
        if not isinstance(n, dict) or not _numero(n.get("m"), 0, d["largo"] + 50) or not _numero(n.get("fin"), 0, d["largo"] + 50):
            raise ValueError("Esas notas no valen.")
        x, texto = {"m": round(n["m"]), "fin": round(n["fin"])}, limpio(n.get("texto"), 80)
        if texto:
            x["texto"] = texto
        if n.get("simbolo") in simbolos.TIPOS:
            x["simbolo"] = n["simbolo"]
        for k in ("salto", "rasante", "compresion"):
            if n.get(k) is True:
                x[k] = True
        if n.get("rasante") is True and n.get("ciega") is True:
            x["ciega"] = True
        if n.get("lado") in (1, -1) and type(n.get("grado")) is int and 0 <= n["grado"] <= 6:
            x.update(lado=n["lado"], grado=n["grado"], **{k: True for k in DETALLES if n.get(k) is True})
        for k in ("extra", "quita"):
            suyos = [r_ for r_ in dict.fromkeys(n[k]) if isinstance(r_, str) and r_ in cuaderno.RASGOS] if isinstance(n.get(k), list) else []
            if suyos and ("lado" in x or "salto" in x or "rasante" in x or "compresion" in x):
                x[k] = suyos
        if len(x) == 2 + ("simbolo" in x):
            raise ValueError("Esas notas no valen.")
        r.append(x)
    return {"largo": round(d["largo"]), "giro": d["giro"] if d.get("giro") in (1, -1) else None, "notas": sorted(r, key=lambda n: n["m"])}


def _reglaje(d):
    a = d.get("ajustes")
    if not isinstance(a, dict) or not 0 < len(a) <= 120 or not all(isinstance(k, str) and re.fullmatch(r"[A-Z0-9_]{2,40}", k) and _numero(v, -1e6, 1e6) for k, v in a.items()):
        raise ValueError("Ese reglaje no vale.")
    coche, pista = limpio(d.get("coche"), 80), limpio(d.get("pista"), 80)
    if not coche or not pista:
        raise ValueError("Ese reglaje no vale.")
    return {"coche": coche, "pista": pista, "coche_nombre": limpio(d.get("coche_nombre"), 80), "mejor": d["mejor"] if _numero(d.get("mejor"), 1, 36_000) else None, "ajustes": dict(a)}


def revisar(d):
    """Deja solo lo que vale, o dice que no vale."""
    if not isinstance(d, dict) or d.get("tipo") not in ("notas", "reglaje"):
        raise ValueError("Ese archivo no es de Spotter IA.")
    if type(d.get("v")) is int and d["v"] > VERSION:
        raise ValueError("Ese archivo es de una versión más nueva. Actualiza el programa y vuelve a probar.")
    juego = limpio(d.get("juego"), 60)
    if not juego:
        raise ValueError("Ese archivo no es de Spotter IA.")
    return {"v": VERSION, "tipo": d["tipo"], "de": limpio(d.get("de"), 40), "juego": juego, "nombre": limpio(d.get("nombre"), 120), **(_notas(d) if d["tipo"] == "notas" else _reglaje(d))}


def leer(cuerpo):
    if len(cuerpo) > MAXIMO:
        raise ValueError("Ese archivo no es de Spotter IA.")
    try:
        return revisar(json.loads(cuerpo.decode("utf-8-sig")))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        raise ValueError("Ese archivo no es de Spotter IA.") from None


def _pedir(ruta, cuerpo=None):
    peticion = urllib.request.Request(SERVICIO + ruta, data=cuerpo, headers={"Content-Type": "application/json", "User-Agent": "SpotterIA"})
    try:
        with urllib.request.urlopen(peticion, timeout=15) as r:
            return r.read(MAXIMO + 1)
    except urllib.error.HTTPError as e:
        try:
            porque = str(json.loads(e.read(2000))["error"])[:200]
        except (ValueError, KeyError, TypeError, OSError):
            porque = "El servicio de códigos no contesta. Prueba más tarde o usa un archivo."
        raise ValueError(porque) from None
    except OSError:
        raise ValueError("No puedo llegar al servicio de códigos. Mira tu conexión, o usa un archivo.") from None


def subir(datos):
    """Lo guarda en internet y devuelve el código. Solo lo ve quien tenga el código."""
    r = json.loads(_pedir("/v1/compartir", json.dumps(revisar(datos), ensure_ascii=False).encode("utf-8")))
    return str(r["codigo"])[:12]


def bajar(codigo):
    codigo = re.sub(r"[^0-9A-Z]", "", str(codigo).upper())
    if len(codigo) != 8:
        raise ValueError("Un código tiene ocho letras y números.")
    return leer(_pedir("/v1/c/" + codigo))


def guardar(datos, carpeta):
    """Lo deja en el escritorio, con un nombre que diga qué es."""
    datos = revisar(datos)
    que = f"Notas {datos['nombre']}" if datos["tipo"] == "notas" else f"Reglaje {datos['coche_nombre'] or datos['coche']} {datos['pista']}"
    archivo = carpeta / (" ".join(re.sub(r'[\\/:*?"<>|.\x00-\x1f]', " ", que).split())[:90] + ".spotter")
    archivo.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return archivo
