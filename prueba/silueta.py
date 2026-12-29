"""El modelo real del coche, preparado para verlo por dentro en la pestaña Carrera: solo la forma, con cada triángulo marcado según qué pieza es.

Solo se puede con Assetto Corsa, que guarda los coches en un formato que sabemos leer. Se prepara una vez por coche y se guarda en el PC del piloto."""
import re
import struct
from pathlib import Path

import numpy as np

import modelo

VERSION = 1
MAXIMO = 160_000     # triángulos: por encima se usa la versión ligera que traen casi todos los coches
DELANTE, DETRAS, IZQUIERDA, DERECHA, CENTRO, GOMA, FRENO, MOTOR, LLANTA, CRISTAL = 0, 1, 2, 3, 4, 5, 9, 13, 14, 15
ES_GOMA, ES_FRENO, ES_MOTOR = re.compile(r"tyre|tire|rubber|pneu|goma|slick", re.I), re.compile(r"brake|disc|disk|calip|rotor|freno", re.I), re.compile(r"engine|motor(?!sport)|turbo|exhaust|gearbox|intake", re.I)
RUEDAS = ("LF", "RF", "LR", "RR")
PALABRA = re.compile(r"[a-z]+|\d+")


def ligero(carpeta, entero):
    return next((a for a in sorted(Path(carpeta).glob("*.kn5")) if re.search(r"lod[_-]?b$", a.stem, re.I) and a != entero), None)


def _sacar(archivo):
    """(posiciones, normales, piezas), con x a la derecha, y arriba, z hacia atrás y el suelo en cero."""
    m = modelo.Modelo(archivo)
    ejes, centro = m._orientar()
    ruedas = [(m.ruedas[r] - centro) @ ejes for r in RUEDAS] if len(m.ruedas) == 4 else None
    trozos = []
    for malla in m.mallas:
        if malla["interior"]:
            continue
        nombre = m.materiales[malla["material"]]["nombre"]
        p, n = (malla["puntos"][:, :3] - centro) @ ejes, malla["puntos"][:, 3:6] @ ejes
        medio = p.reshape(-1, 3, 3).mean(axis=1)
        trozos.append((p, n, medio, nombre))
    if not trozos:
        raise ValueError("este coche no tiene piezas que se puedan dibujar")
    todo = np.concatenate([t[0] for t in trozos])
    suelo = float(np.percentile(todo[:, 1], 0.2))
    ancho = float(np.percentile(np.abs(todo[:, 0]), 99.5))
    if ruedas is None:
        largo = float(np.ptp(todo[:, 2]))
        ruedas = [np.array([x * ancho * 0.85, suelo + 0.33, z * largo * 0.3]) for z in (-1, 1) for x in (-1, 1)]
    alante, atras = (ruedas[0][2] + ruedas[1][2]) / 2, (ruedas[2][2] + ruedas[3][2]) / 2
    pos, nor, que = [], [], []
    for p, n, c, nombre in trozos:
        pieza = np.where(c[:, 2] < alante + 0.28, DELANTE, np.where(c[:, 2] > atras - 0.15, DETRAS, np.where(np.abs(c[:, 0]) < ancho * 0.62, CENTRO, np.where(c[:, 0] < 0, IZQUIERDA, DERECHA))))
        if modelo.CRISTAL.search(nombre):
            pieza[:] = CRISTAL
        elif ES_MOTOR.search(nombre):
            pieza[:] = MOTOR
        for k, r in enumerate(ruedas):
            radio = max(0.2, float(r[1]) - suelo)
            lejos = np.hypot(c[:, 1] - r[1], c[:, 2] - r[2])
            # Lo que está dentro del cilindro de la rueda. Los pasos de rueda quedan fuera por poco.
            dentro = (lejos < radio * 1.02) & (np.abs(c[:, 0] - r[0]) < 0.24)
            if ES_FRENO.search(nombre):
                pieza[dentro] = FRENO + k
            elif ES_GOMA.search(nombre):
                pieza[dentro] = GOMA + k
            elif re.search(r"rim|wheel|llanta|cerchi|hub|bolt|nut", nombre, re.I):
                pieza[dentro] = LLANTA
                pieza[dentro & (lejos > radio * 0.84)] = GOMA + k   # hay coches con la rueda entera en un solo material
        pos.append(p)
        nor.append(n)
        que.append(np.repeat(pieza, 3))
    pos, nor, que = np.concatenate(pos), np.concatenate(nor), np.concatenate(que).astype(np.uint8)
    pos = pos - np.array([0, suelo, (alante + atras) / 2], dtype=np.float32)
    ruedas = [[round(float(r[0]), 3), round(float(r[1]) - suelo, 3), round(float(r[2]) - (alante + atras) / 2, 3)] for r in ruedas]
    return pos.astype("<f4"), nor, que, ruedas


def hacer(carpeta):
    entero = modelo.principal(carpeta)
    if entero is None:
        raise ValueError("Este coche no tiene modelo.")
    pos, nor, que, ruedas = _sacar(entero)
    if len(pos) / 3 > MAXIMO and (otro := ligero(carpeta, entero)):
        try:
            q = _sacar(otro)
            # Si a la ligera le faltan las gomas, no sirve para esto.
            if len({int(x) for x in np.unique(q[2])} & set(range(GOMA, GOMA + 4))) == 4 or not (que == GOMA).any():
                pos, nor, que, ruedas = q
        except (ValueError, struct.error):
            pass
    if len(pos) / 3 > MAXIMO:
        # Sigue pesando mucho: fuera los triángulos más pequeños, que a este tamaño no se ven.
        t = pos.reshape(-1, 3, 3)
        area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
        area[(que[::3] >= GOMA) & (que[::3] < FRENO)] += 1   # las gomas, enteras: con huecos se nota
        quedan = np.sort(np.argsort(-area)[:MAXIMO])
        i = (quedan[:, None] * 3 + np.arange(3)).ravel()
        pos, nor, que = pos[i], nor[i], que[i]
    orden = np.argsort(que[::3], kind="stable")
    i = (orden[:, None] * 3 + np.arange(3)).ravel()
    pos, nor, que = pos[i], nor[i], que[i]
    piezas = {int(k): [int(np.argmax(que == k)), int((que == k).sum())] for k in np.unique(que)}
    n = nor / np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-6)
    bloque = np.zeros(len(pos), dtype=[("p", "<f4", 3), ("n", "i1", 3), ("q", "u1")])
    bloque["p"], bloque["n"], bloque["q"] = pos, np.round(n * 127), que
    return {"ruedas": ruedas, "piezas": piezas, "largo": round(float(np.ptp(pos[:, 2])), 2), "alto": round(float(pos[:, 1].max()), 2)}, bloque.tobytes()


def leer(taller, coche, cache):
    """Lo preparado de ese coche: largo de la ficha, ficha en JSON y puntos."""
    import json
    carpeta = taller._carpeta(coche)
    entero = modelo.principal(carpeta)
    if entero is None:
        raise ValueError("Este coche no tiene modelo.")
    archivo = Path(cache) / f"{coche}_{int(entero.stat().st_mtime)}_{VERSION}.bin"
    if archivo.exists():
        return archivo.read_bytes()
    ficha, puntos = hacer(carpeta)
    texto = json.dumps(ficha).encode("utf-8")
    texto += b" " * (-len(texto) % 4)
    todo = len(texto).to_bytes(4, "little") + texto + puntos
    Path(cache).mkdir(parents=True, exist_ok=True)
    for viejo in Path(cache).glob(f"{coche}_*.bin"):
        viejo.unlink(missing_ok=True)
    guardados = sorted(Path(cache).glob("*.bin"), key=lambda a: a.stat().st_mtime)
    for viejo in guardados[:max(0, len(guardados) - 11)]:
        viejo.unlink(missing_ok=True)
    temporal = archivo.with_suffix(".tmp")
    temporal.write_bytes(todo)
    temporal.replace(archivo)
    return todo


def parecido(nombre, lista):
    """El mismo coche entre los de Assetto Corsa, por su nombre. Tienen que coincidir todas las palabras y algún número: mejor ninguno que otro."""
    suyas = set(PALABRA.findall(str(nombre or "").lower())) - {"the", "car", "coche"}
    if len(suyas) < 2 or not any(p.isdigit() for p in suyas):
        return None
    mejores = []
    for c in lista:
        p = set(PALABRA.findall(c["nombre"].lower()))
        if suyas <= p:
            mejores.append((len(p - suyas), c["nombre"], c["id"]))
    return min(mejores)[2] if mejores and min(mejores)[0] <= 1 else None
