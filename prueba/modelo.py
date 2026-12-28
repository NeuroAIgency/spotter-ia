"""Lee el modelo 3D de un coche de Assetto Corsa (.kn5) para poder pintarlo: piezas, materiales y texturas."""
import json
import re
import struct
from pathlib import Path

import numpy as np

import dds

CIFRADO = b"__AC_SHADERS_PATCH_KN5ENC_v1__"
NODO, MALLA, CON_HUESOS = 1, 2, 3
# Piezas que el juego cambia por otras según el momento: dibujarlas todas a la vez saldría mal.
SOBRAN = re.compile(r"_BLUR|_DAMAGE|DAMAGE_|^COCKPIT_LR$|^STEER_LR$|^DRIVER|SHADOW", re.I)
INTERIOR = re.compile(r"^(COCKPIT|STEER|INTERIOR|CINTURE|SEATBELT)", re.I)
CARROCERIA = re.compile(r"car[_ ]?paint|(?:^|[^a-z])body(?:[^a-z]|$)|chassis|carros|livery|skin|exterior", re.I)
OTRA_COSA = re.compile(r"rim|wheel|tyre|tire|brake|calip|disc|glass|window|vetr|light|lamp|badge|logo|plate|mirror|seat|interior|cockpit|dash|carpet|leather|belt|"
                       r"driver|steer|engine|exhaust|grill|plastic|chrome|rubber|shadow|carbon|metal(?!lic)|mesh|suspension|cloth|alcantara|^int", re.I)
CRISTAL = re.compile(r"glass|window|vetr|windshield|windscreen", re.I)
MAXIMO = 400_000  # triángulos; por encima se deja fuera el interior


class Protegido(ValueError):
    pass


class _Cursor:
    def __init__(self, datos):
        self.b, self.p = datos, 0

    def leer(self, formato):
        v = struct.unpack_from("<" + formato, self.b, self.p)
        self.p += struct.calcsize("<" + formato)
        return v

    def entero(self):
        return self.leer("i")[0]

    def trozo(self, n):
        if n < 0 or self.p + n > len(self.b):
            raise ValueError("el archivo del coche está cortado")
        self.p += n
        return self.b[self.p - n:self.p]

    def texto(self):
        return bytes(self.trozo(self.entero())).decode("utf-8", "replace")


def principal(carpeta):
    """El .kn5 del coche entero: el que se llama igual, el lod_a o el más grande. collider.kn5 es solo la caja de choques."""
    todos = [a for a in Path(carpeta).glob("*.kn5") if a.stem.lower() != "collider"]
    if not todos:
        return None
    igual = [a for a in todos if a.stem.lower() == Path(carpeta).name.lower()]
    lods = [a for a in todos if re.search(r"lod[_-]?a$", a.stem, re.I)]
    return (igual or lods or sorted((a for a in todos if not re.search(r"lod[_-]?[b-e]$", a.stem, re.I)), key=lambda a: -a.stat().st_size) or todos)[0]


class Modelo:
    def __init__(self, archivo):
        datos = Path(archivo).read_bytes()
        if CIFRADO in datos:
            raise Protegido("Quien hizo este coche lo protegió y no deja leer el modelo. Prueba con otro.")
        c = _Cursor(memoryview(datos))
        if bytes(c.trozo(6)) != b"sc6969":
            raise ValueError("este archivo no es un coche de Assetto Corsa")
        if c.entero() > 5:
            c.entero()
        self.texturas = {}   # nombre en minúsculas: (nombre, datos). El juego no distingue mayúsculas
        for _ in range(c.entero()):
            c.entero()
            nombre, contenido = c.texto(), c.trozo(c.entero())
            if len(contenido) >= len(self.texturas.get(nombre.lower(), ("", b""))[1]):
                self.texturas[nombre.lower()] = (nombre, contenido)
        self.materiales = []
        for _ in range(c.entero()):
            nombre, sombreador, mezcla, recorte, _ = c.texto(), c.texto(), *c.leer("BB"), c.entero()
            propiedades = {}
            for _ in range(c.entero()):
                clave = c.texto()
                propiedades[clave] = c.leer("10f")[0]
            huecos = {}
            for _ in range(c.entero()):
                hueco = c.texto()
                c.entero()
                huecos[hueco] = c.texto()
            self.materiales.append({"nombre": nombre, "sombreador": sombreador, "alfa": bool(mezcla or recorte), "mezcla": bool(mezcla),
                                    "propiedades": propiedades, "texturas": huecos})
        self.mallas, self.ruedas = [], {}
        self._nodo(c, np.eye(4), False, False)

    def _nodo(self, c, mundo, sobra, interior):
        tipo, nombre, hijos = c.entero(), c.texto(), c.entero()
        activo = c.leer("B")[0]
        sobra = sobra or not activo or bool(SOBRAN.search(nombre))
        interior = interior or bool(INTERIOR.match(nombre))
        if tipo == NODO:
            mundo = np.array(c.leer("16f")).reshape(4, 4) @ mundo  # vectores fila: el desplazamiento va en la última
            if nombre.upper() in ("WHEEL_LF", "WHEEL_RF", "WHEEL_LR", "WHEEL_RR"):
                self.ruedas.setdefault(nombre.upper()[-2:], mundo[3, :3].copy())
        elif tipo in (MALLA, CON_HUESOS):
            c.leer("BBB")
            if tipo == CON_HUESOS:
                for _ in range(c.entero()):
                    c.texto()
                    c.leer("16f")
            cuantos, ancho = c.entero(), 11 if tipo == MALLA else 19
            crudo = c.trozo(cuantos * ancho * 4)
            indices = c.trozo(c.entero() * 2)
            material = c.leer("ii")[0]
            dibujar = 1
            if tipo == MALLA:
                dibujar = c.leer("2f4fB")[-1]
            else:
                c.leer("2f")
            if tipo == MALLA and dibujar and not sobra and cuantos and 0 <= material < len(self.materiales):
                v = np.frombuffer(crudo, "<f4").reshape(-1, 11)[:, :8].astype(np.float32)
                i = np.frombuffer(indices, "<u2")
                i = i[:len(i) // 3 * 3]
                if len(i) and i.max() < cuantos:
                    v[:, :3] = v[:, :3] @ mundo[:3, :3].astype(np.float32) + mundo[3, :3].astype(np.float32)
                    v[:, 3:6] = v[:, 3:6] @ mundo[:3, :3].astype(np.float32)
                    self.mallas.append({"material": material, "puntos": v[i], "interior": interior})
        else:
            raise ValueError("no entiendo una pieza de este coche")
        for _ in range(hijos):
            self._nodo(c, mundo, sobra, interior)

    def _orientar(self):
        """Los ejes salen de las ruedas, que dicen cuál es la izquierda y cuál es la delantera: x a la derecha, y arriba, z hacia atrás."""
        r = self.ruedas
        unidad = lambda v: v / np.linalg.norm(v)
        if len(r) == 4 and np.linalg.norm(r["RF"] - r["LF"]) > 0.3 and np.linalg.norm(r["LR"] - r["LF"]) > 0.3:
            atras = unidad((r["LR"] + r["RR"]) - (r["LF"] + r["RF"]))
            derecha = (r["RF"] + r["RR"]) - (r["LF"] + r["LR"])
            derecha = unidad(derecha - atras * derecha.dot(atras))
            centro = (r["LF"] + r["RF"] + r["LR"] + r["RR"]) / 4
        else:
            atras, derecha, centro = np.array([0., 0., -1.]), np.array([-1., 0., 0.]), np.zeros(3)
        arriba = np.cross(atras, derecha)
        if arriba[1] < 0:
            arriba = -arriba
        return np.stack([derecha, arriba, atras], axis=1).astype(np.float32), (centro * [1, 0, 1]).astype(np.float32)

    def preparar(self, cambiadas=()):
        """(ficha, geometría) para la pantalla. cambiadas: texturas que alguna skin del coche sustituye, la mejor pista de cuál es la pintura."""
        ejes, centro = self._orientar()
        mallas = self.mallas
        if sum(len(m["puntos"]) for m in mallas) / 3 > MAXIMO:
            mallas = [m for m in mallas if not m["interior"]]
        fichas, bloques, inicio = [], [], 0
        for k, material in enumerate(self.materiales):
            suyas = [m["puntos"] for m in mallas if m["material"] == k]
            if not suyas:
                continue
            p = np.concatenate(suyas)
            p = np.concatenate([(p[:, :3] - centro) @ ejes, p[:, 3:6] @ ejes, p[:, 6:8]], axis=1)
            # Cada triángulo, dentro de la textura: algunos coches lo llevan una o más casillas al lado.
            uv = p[:, 6:8].reshape(-1, 3, 2)
            uv -= np.floor(uv.mean(axis=1, keepdims=True))
            t = p[:, :3].reshape(-1, 3, 3)
            area = float(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2)
            fichas.append({**self._ficha(material, cambiadas), "area": round(area, 3), "inicio": inicio, "cuenta": len(p),
                           "interior": all(m["interior"] for m in mallas if m["material"] == k)})
            bloques.append(p.astype("<f4"))
            inicio += len(p)
        if not bloques:
            raise ValueError("este coche no tiene piezas que se puedan dibujar")
        self._elegir(fichas)
        ruedas = {n: [round(float(x), 4) for x in (v - centro) @ ejes] for n, v in self.ruedas.items()}
        return {"materiales": fichas, "ruedas": ruedas}, np.concatenate(bloques).tobytes()

    def _ficha(self, material, cambiadas):
        nombre, textura = material["nombre"], material["texturas"].get("txDiffuse", "")
        color = dds.color_medio(self.texturas.get(textura.lower(), ("", b""))[1]) or (0.5, 0.5, 0.5, 1.0)
        detalle = material["texturas"].get("txDetail", "")
        if material["propiedades"].get("useDetail", 0) > 0 and color[3] < 0.5:
            tinte = dds.color_medio(self.texturas.get(detalle.lower(), ("", b""))[1])
            color = tuple(a * b for a, b in zip(color, tinte)) if tinte else color
        cristal = bool(CRISTAL.search(nombre))
        banda = 2 if OTRA_COSA.search(nombre) or cristal else 0 if CARROCERIA.search(nombre) else 1
        return {"nombre": nombre, "textura": self.texturas.get(textura.lower(), (textura,))[0], "alfa": material["alfa"], "color": [round(x, 3) for x in color[:3]],
                "cristal": cristal or material["mezcla"], "banda": banda, "de_skin": textura.lower() in cambiadas or detalle.lower() in cambiadas,
                "pintable": bool(textura) and textura.lower() in self.texturas and not cristal and not material["mezcla"]}

    @staticmethod
    def _elegir(fichas):
        """Qué piezas se pintan de serie. El piloto puede cambiarlo."""
        posibles = [f for f in fichas if f["pintable"] and not f["interior"] and f["area"] > 0.02]
        buenas = [f for f in posibles if f["banda"] == 0 and f["area"] > 0.2]
        if not buenas:
            resto = sorted((f for f in posibles if f["banda"] == 1), key=lambda f: (-f["de_skin"], -f["area"])) or sorted(posibles, key=lambda f: (-f["de_skin"], -f["area"]))
            buenas = resto[:1]
        for f in posibles:
            # Lo que comparte textura con la carrocería, y lo grande que las skins del coche también cambian.
            if f not in buenas and f["banda"] < 2 and (f["de_skin"] and f["area"] > 0.4 or any(f["textura"] == b["textura"] for b in buenas)):
                buenas = buenas + [f]
        for f in fichas:
            f["pintar"] = f in buenas
            f["pintable"] = f in posibles


def leer_json(archivo):
    """Los ui_*.json de los mods vienen con tabuladores, saltos de línea sueltos y codificaciones varias."""
    try:
        crudo = Path(archivo).read_bytes()
    except OSError:
        return {}
    for codificacion in ("utf-8-sig", "cp1252"):
        try:
            datos = json.loads(crudo.decode(codificacion), strict=False)
            return datos if isinstance(datos, dict) else {}
        except ValueError:
            continue
    return {}
