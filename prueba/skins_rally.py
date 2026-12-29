"""Las skins de Assetto Corsa Rally. El juego las lee de Documentos, una carpeta por coche y dentro una por skin, y trae una plantilla de cada coche:
el despiece de la carrocería en plano. Aquí se buscan los coches, se ponen las bajadas y se guardan las pintadas (plantilla.js)."""
import base64
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

import numpy as np

import acrally
import ajustes
import dds
import equipo

DELANTE = "acr:"       # así se distinguen sus coches de los de Assetto Corsa
PINTURA = "body_livery_albedo.dds"
SUYAS = ("livery.json", "icon.png", PINTURA, "body_livery_roughness.dds", "body_livery_metallic.dds", "body_livery_coat_mask.dds", "window_livery_albedo.dds")
MAXIMO = 25            # las que admite el juego por coche
STEAM = "3917090"


NOMBRES = {acrally.simple(n): n for n in ("Alfa Romeo Giulia GTA Junior 1300", "Alpine A110 1800", "Audi Quattro Gr4", "Citroën Xsara WRC", "Fiat 124 Abarth", "Fiat 131 Abarth", "Hyundai i20N Rally2", "Lancia Delta HF Integrale Evo", "Lancia Delta S4 Evo2 Group S",
                                               "Lancia Delta S4 Group B", "Lancia Fulvia Coupé HF", "Lancia Rally 037 Evo2", "Lancia Stratos HF", "Mini Cooper S 1275", "Peugeot 206 WRC", "Peugeot 208 Rally4", "Peugeot 306 II Maxi", "Škoda Fabia RS Rally2",
                                               "Subaru Impreza S3", "VW Polo GTI R5")}


def palabras(nombre):
    """«HyundaiI20NRally2» → «Hyundai i20N Rally2». De uno que no esté en la lista, con las palabras separadas."""
    if acrally.simple(nombre) in NOMBRES:
        return NOMBRES[acrally.simple(nombre)]
    return re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[a-z])(?=\d{2,})", " ", nombre).strip()


def bibliotecas():
    """Las carpetas donde Steam tiene juegos."""
    if sys.platform != "win32":
        return []
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as clave:
            raiz = Path(winreg.QueryValueEx(clave, "SteamPath")[0])
    except OSError:
        return []
    try:
        texto = (raiz / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf-8", errors="replace")
    except OSError:
        texto = ""
    return [raiz] + [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', texto)]


class SkinsRally:
    def __init__(self, documentos=None, juego=None):
        self._documentos, self._juego, self._mirado = documentos, juego, juego is not None
        self._lista = (-99.0, [])

    @property
    def raiz(self):
        base = (self._documentos or equipo.documentos()) / "My Games" / "acr"
        return base / "Liveries" if base.is_dir() else None

    @property
    def juego(self):
        if not self._mirado:
            self._mirado = True
            for b in bibliotecas():
                try:
                    m = re.search(r'"installdir"\s+"([^"]+)"', (b / "steamapps" / f"appmanifest_{STEAM}.acf").read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    continue
                if m and (b / "steamapps" / "common" / m[1] / "acr").is_dir():
                    self._juego = b / "steamapps" / "common" / m[1]
                    break
        return self._juego

    @property
    def plantillas(self):
        p = self.juego / "acr" / "Content" / "LiveryTemplates" if self.juego else None
        return p if p and p.is_dir() else None

    def lista(self):
        """[{id, nombre}] de los coches que se pueden vestir: los que tienen carpeta de skins o plantilla."""
        if not self.raiz:
            return []
        if time.monotonic() - self._lista[0] > 20:
            vistos = {}
            for base in filter(None, (self.raiz, self.plantillas)):
                if base.is_dir():
                    for c in base.iterdir():
                        if c.is_dir() and not c.name.startswith(("_", ".")):
                            vistos.setdefault(acrally.simple(c.name), c.name)
            self._lista = (time.monotonic(), [{"id": DELANTE + n, "nombre": palabras(n) + " · AC Rally"} for n in sorted(vistos.values(), key=str.lower)])
        return self._lista[1]

    def carpeta(self, coche):
        nombre = str(coche).removeprefix(DELANTE)
        if not any(c["id"] == DELANTE + nombre for c in self.lista()):
            raise ValueError("No encuentro ese coche en Assetto Corsa Rally.")
        return self.raiz / nombre

    def plantilla(self, coche):
        """El dibujo de las piezas de ese coche, en PNG, o None si no lo trae."""
        self.carpeta(coche)
        nombre = str(coche).removeprefix(DELANTE)
        base = next((c for c in self.plantillas.iterdir() if c.is_dir() and acrally.simple(c.name) == acrally.simple(nombre)), None) if self.plantillas else None
        dibujos = sorted(p for p in base.glob("*.png") if "window" not in p.name.lower()) if base else []
        return next((p for p in dibujos if "body" in p.name.lower()), dibujos[0] if dibujos else None)

    def de_quien(self, partes, archivos=()):
        """El coche que nombra la ruta de una skin bajada: (id, si es seguro)."""
        por = {acrally.simple(c["id"].removeprefix(DELANTE)): c["id"] for c in self.lista()}
        for p in reversed(partes):
            if acrally.simple(p) in por:
                return por[acrally.simple(p)], True
        # Si no hay una carpeta con su nombre, se mira si alguna lo lleva dentro: «Skoda Fabia RS verde».
        junto = " ".join(partes).lower()
        puntos = []
        for c in self.lista():
            suyas = [t for t in re.findall(r"[a-z]+|\d+", palabras(c["id"].removeprefix(DELANTE)).lower()) if len(t) > 2 and t not in ("rally", "wrc", "evo")]
            hay = sum(len(t) for t in suyas if t in junto)
            puntos.append((hay, -len("".join(suyas)), c["id"]))
        puntos.sort(reverse=True)
        return (puntos[0][2], False) if puntos and puntos[0][0] >= 3 and (len(puntos) < 2 or puntos[0][0] > puntos[1][0]) else ("", False)

    def _sitio(self, coche, nombre):
        """Un nombre libre en la carpeta de ese coche."""
        base = self.carpeta(coche)
        puestas = [c for c in base.iterdir() if c.is_dir() and not c.name.startswith("_")] if base.is_dir() else []
        if len(puestas) >= MAXIMO:
            raise ValueError(f"Ese coche ya tiene {MAXIMO} skins, que son las que admite el juego. Quita alguna.")
        nombre = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", nombre).strip(" ._")[:50] or "skin"
        libre, k = nombre, 2
        while (base / libre).exists():
            libre, k = f"{nombre} {k}", k + 1
        return base / libre

    def poner(self, coche, nombre, de):
        """Copia una bajada. Solo los archivos que usa el juego. Devuelve cómo ha quedado y si ya estaba."""
        suyos = {f.name.lower(): f for f in Path(de).iterdir() if f.is_file() and f.name.lower() in SUYAS}
        base = self.carpeta(coche)
        for c in base.iterdir() if base.is_dir() else ():
            if c.is_dir() and all((c / n).is_file() and (c / n).stat().st_size == f.stat().st_size and (c / n).read_bytes() == f.read_bytes() for n, f in suyos.items()):
                return c.name, True
        destino = self._sitio(coche, nombre)
        temporal = destino.with_name("_" + destino.name)
        shutil.rmtree(temporal, ignore_errors=True)
        temporal.mkdir(parents=True)
        for n, f in suyos.items():
            shutil.copyfile(f, temporal / n)
        if "livery.json" not in suyos:
            (temporal / "livery.json").write_text(json.dumps({"UseStickers": True}, indent=2), encoding="utf-8")
        temporal.rename(destino)
        return destino.name, False

    def guardar(self, coche, nombre, lado, cuerpo, icono, placas):
        """La que se acaba de pintar. Si ya había una nuestra con ese nombre, se cambia por esta."""
        if lado not in (2048, 4096) or len(cuerpo) != lado * lado * 4:
            raise ValueError("La pintura no ha llegado entera.")
        limpio = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", nombre).strip(" ._")[:50]
        if not limpio:
            raise ValueError("Ponle un nombre a la skin.")
        destino = self.carpeta(coche) / limpio
        if destino.exists() and not (destino / equipo.MARCA).exists() or not destino.exists():
            destino = self._sitio(coche, limpio)
        destino.mkdir(parents=True, exist_ok=True)
        pintado = dds.escribir(np.frombuffer(cuerpo, np.uint8).reshape(lado, lado, 4), True)
        temporal = destino / (PINTURA + ".nuevo")
        temporal.write_bytes(pintado)
        temporal.replace(destino / PINTURA)
        # Sin BOM: con él, el juego no la entiende.
        (destino / "livery.json").write_text(json.dumps({"UseStickers": bool(placas)}, indent=2), encoding="utf-8")
        foto = base64.b64decode(str(icono or "").partition(",")[2])
        if foto.startswith(b"\x89PNG"):
            (destino / "icon.png").write_bytes(foto)
        (destino / equipo.MARCA).write_text(json.dumps({"hecha": time.time()}), encoding="utf-8")
        print(f"Skin creada: {str(coche).removeprefix(DELANTE)} de AC Rally, {destino.name}")
        return destino.name
