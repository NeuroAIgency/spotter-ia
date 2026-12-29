"""El equipo del piloto y sus skins: se diseña una vez y se crea para cada coche de Assetto Corsa. Pinta la pantalla (pintor.js); aquí se lee y se guarda."""
import base64
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
import unicodedata
from pathlib import Path

import numpy as np

import ajustes
import dds
import modelo

MARCA = "spotter.json"   # dentro de cada skin nuestra: sin él, la carpeta es de otro y no se toca
IMAGEN, MAXIMO_IMAGENES, MAXIMO_FOTOS = 4_000_000, 60, 400
TAMANOS = (1024, 2048, 4096)


def nombre_de_carpeta(texto):
    limpio = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return "spotter_" + (re.sub(r"[^a-z0-9]+", "_", limpio).strip("_")[:40] or "equipo")


def documentos():
    if sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as clave:
                return Path(os.path.expandvars(winreg.QueryValueEx(clave, "Personal")[0]))
        except OSError:
            pass
    return Path.home() / "Documents"


class Taller:
    def __init__(self, datos, reglaje):
        self.archivo, self.imagenes, self.reglaje = Path(datos) / "equipo.json", Path(datos) / "equipo_imagenes", reglaje
        self.cerrojo = threading.Lock()
        self._modelo = None       # (coche, fecha, Modelo): abrir uno grande tarda, y se piden de él muchas cosas seguidas
        self._lista = (0.0, [])
        self.obra = None          # la skin que se está guardando
        self.orden = None         # lo que se le ha pedido al juego que enseñe
        self.intentados = set()   # coches ya pintados solos en esta sesión, o que no se han podido

    # --- dónde está el juego ---------------------------------------------------------------
    @property
    def coches_del_juego(self):
        app = self.reglaje.carpeta  # .../assettocorsa/apps/lua/SpotterIA
        ruta = app.parents[2] / "content" / "cars" if app and len(app.parents) > 2 else None
        return ruta if ruta and ruta.is_dir() else None

    def _carpeta(self, coche):
        raiz = self.coches_del_juego
        if not raiz or not coche or coche.startswith(".") or Path(coche).name != coche or not (raiz / coche).is_dir():
            raise ValueError("No encuentro ese coche en Assetto Corsa.")
        return raiz / coche

    def actual(self):
        """El coche que lleva ahora o, si no está jugando, el último con el que ha corrido."""
        app = self.reglaje.app()
        if app and app.get("coche"):
            return app["coche"], True
        try:
            texto = (documentos() / "Assetto Corsa" / "cfg" / "race.ini").read_text(encoding="utf-8", errors="replace")
            m = re.search(r"^\s*MODEL\s*=\s*(\S+)", texto.partition("[RACE]")[2], re.M)
            return (m.group(1), False) if m else (None, False)
        except OSError:
            return None, False

    def lista(self):
        raiz = self.coches_del_juego
        if not raiz:
            return []
        if time.monotonic() - self._lista[0] > 60 or not self._lista[1]:
            coches = []
            for carpeta in sorted(raiz.iterdir()):
                if carpeta.is_dir() and any(carpeta.glob("*.kn5")):
                    ficha = modelo.leer_json(carpeta / "ui" / "ui_car.json")
                    coches.append({"id": carpeta.name, "nombre": str(ficha.get("name") or carpeta.name).strip()[:80]})
            self._lista = (time.monotonic(), sorted(coches, key=lambda c: c["nombre"].lower()))
        return self._lista[1]

    # --- el equipo --------------------------------------------------------------------------
    @property
    def guardado(self):
        """{actual, automatica, disenos: {id: diseño}}"""
        return ajustes.leer_json(self.archivo, {}, dict)

    @property
    def equipo(self):
        g = self.guardado
        d = (g.get("disenos") or {}).get(g.get("actual"))
        return d if isinstance(d, dict) else {}

    def quitar(self):
        """Fuera la skin de este diseño, de todos los coches. Solo las que llevan nuestra marca."""
        nombre, cuantas = str(self.equipo.get("nombre") or "").strip(), 0
        if not nombre:
            raise ValueError("Este diseño no tiene nombre.")
        patron = re.compile(re.escape(nombre_de_carpeta(nombre)) + r"(_\d+)?")
        for skin in self.coches_del_juego.glob("*/skins/spotter_*"):
            if patron.fullmatch(skin.name) and (skin / MARCA).exists():
                shutil.rmtree(skin)
                cuantas += 1
        self.intentados.clear()
        return cuantas

    def guardar(self, datos):
        if isinstance(datos.get("equipo"), dict):
            texto = json.dumps(datos["equipo"], ensure_ascii=False)
            if len(texto) > 1_000_000:
                raise ValueError("El equipo ocupa demasiado.")
            ajustes.guardar(self.archivo, texto)
        if datos.get("olvidar_foto"):
            self._apuntar_fotos([f for f in self.fotos() if f["id"] != datos["olvidar_foto"]])
        if datos.get("fotos") or datos.get("olvidar_foto"):
            return {"fotos": self.fotos()}
        return self._imagen(datos["imagen"], " ".join(str(datos.get("nombre") or "").split())[:60]) if datos.get("imagen") else {}

    # --- las fotos del piloto: se quedan en este PC hasta que él las quite ---------------------
    def fotos(self):
        """La más nueva, primero. La primera vez salen las que ya había usado."""
        lista = ajustes.leer_json(self.imagenes / "fotos.json", None, list)
        if lista is None:
            lista = [{"id": a.stem, "nombre": ""} for a in sorted(self.imagenes.glob("*.png"), key=lambda a: a.stat().st_mtime, reverse=True)]
            if lista:
                self._apuntar_fotos(lista)
        return [{"id": f["id"], "nombre": str(f.get("nombre") or "")} for f in lista if isinstance(f, dict) and re.fullmatch(r"[0-9a-f]{16}", str(f.get("id"))) and (self.imagenes / f"{f['id']}.png").is_file()]

    def _apuntar_fotos(self, lista):
        self.imagenes.mkdir(exist_ok=True)
        ajustes.guardar_json(self.imagenes / "fotos.json", lista[:MAXIMO_FOTOS])

    def _imagen(self, texto, nombre=""):
        """Se guarda con la huella de su contenido como nombre: la misma imagen dos veces no ocupa el doble."""
        crudo = base64.b64decode(str(texto).partition(",")[2])
        if len(crudo) > IMAGEN or not crudo.startswith(b"\x89PNG"):
            raise ValueError("Esa imagen no me vale. Prueba con un PNG o un JPG más pequeño.")
        self.imagenes.mkdir(exist_ok=True)
        antes = self.fotos()
        clave = hashlib.sha1(crudo).hexdigest()[:16]
        (self.imagenes / f"{clave}.png").write_bytes(crudo)
        self._apuntar_fotos([{"id": clave, "nombre": nombre or next((f["nombre"] for f in antes if f["id"] == clave), "")}] + [f for f in antes if f["id"] != clave])
        # Las que ya no usa el equipo ni están entre sus fotos, fuera, pero con margen: puede deshacer.
        usadas, todas = json.dumps([self.guardado, self.fotos()]), sorted(self.imagenes.glob("*.png"), key=lambda a: a.stat().st_mtime)
        for vieja in [a for a in todas if a.stem not in usadas and a.stem != clave][:max(0, len(todas) - MAXIMO_IMAGENES)]:
            vieja.unlink()
        return {"imagen": clave}

    def imagen(self, clave):
        archivo = self.imagenes / f"{clave}.png"
        return archivo.read_bytes() if re.fullmatch(r"[0-9a-f]{16}", clave or "") and archivo.exists() else None

    def _skin(self, coche, nombre):
        """La carpeta de la skin de este equipo. Si ya hay una con ese nombre que no es nuestra, se usa otra."""
        base = self._carpeta(coche) / "skins"
        for n in range(1, 50):
            carpeta = base / (nombre_de_carpeta(nombre) + (f"_{n}" if n > 1 else ""))
            if not carpeta.exists() or (carpeta / MARCA).exists():
                return carpeta
        raise ValueError("No encuentro un nombre libre para la skin.")

    # --- lo que necesita la pantalla para pintar ----------------------------------------------
    def _abrir(self, coche):
        archivo = modelo.principal(self._carpeta(coche))
        if archivo is None:
            raise ValueError("Este coche no tiene modelo.")
        fecha = archivo.stat().st_mtime
        with self.cerrojo:
            if not self._modelo or self._modelo[:2] != (coche, fecha):
                self._modelo = None  # el anterior puede ocupar cientos de megas: fuera antes de abrir otro
                self._modelo = (coche, fecha, modelo.Modelo(archivo))
            return self._modelo[2]

    def _skins(self, coche):
        """Las skins que trae el coche, sin las nuestras: {nombre: {textura en minúsculas: archivo}}."""
        base = self._carpeta(coche) / "skins"
        if not base.is_dir():
            return {}
        return {s.name: {f.name.lower(): f for f in s.iterdir() if f.is_file()} for s in sorted(base.iterdir())
                if s.is_dir() and not (s / MARCA).exists()}

    def geometria(self, coche):
        """Un solo bloque: largo de la ficha, ficha en JSON y puntos (posición, normal y textura)."""
        m, skins = self._abrir(coche), self._skins(coche)
        ficha, puntos = m.preparar({t for s in skins.values() for t in s})
        for f in ficha["materiales"]:
            # Dónde buscar una base sin dibujos si la de serie ya viene decorada.
            f["bases"] = [n for n, s in skins.items() if f["textura"].lower() in s][:8] if f["pintable"] else []
        texto = json.dumps(ficha).encode("utf-8")
        texto += b" " * (-len(texto) % 4)
        return len(texto).to_bytes(4, "little") + texto + puntos

    def textura(self, coche, nombre, skin=""):
        if skin:
            archivo = self._skins(coche).get(skin, {}).get(nombre.lower())
            return archivo.read_bytes() if archivo else None
        dentro = self._abrir(coche).texturas.get(nombre.lower())
        return bytes(dentro[1]) if dentro else None

    # --- crear la skin --------------------------------------------------------------------------
    def empezar(self, coche):
        """Se monta en una carpeta aparte y se cambia de golpe al final: el juego nunca ve una skin a medias."""
        nombre = str(self.equipo.get("nombre") or "").strip()
        if not nombre:
            raise ValueError("Ponle un nombre al equipo.")
        destino = self._skin(coche, nombre)
        temporal = destino.with_name(destino.name + ".creando")
        shutil.rmtree(temporal, ignore_errors=True)
        temporal.mkdir(parents=True)
        self.obra = {"coche": coche, "destino": destino, "temporal": temporal, "texturas": []}

    def pintar(self, coche, nombre, lado, con_alfa, cuerpo):
        obra = self.obra
        if not obra or obra["coche"] != coche or lado not in TAMANOS or len(cuerpo) != lado * lado * 4:
            raise ValueError("La textura no ha llegado entera.")
        real = self._abrir(coche).texturas.get(nombre.lower())
        if real is None or Path(real[0]).name != real[0] or re.search(r'[\\/:*?"<>|]', real[0]):
            raise ValueError("Esa textura no es de este coche.")
        (obra["temporal"] / real[0]).write_bytes(dds.escribir(np.frombuffer(cuerpo, np.uint8).reshape(lado, lado, 4), con_alfa))
        obra["texturas"].append(real[0])

    def terminar(self, datos):
        obra, equipo = self.obra, self.equipo
        if not obra or obra["coche"] != datos.get("coche") or not obra["texturas"]:
            raise ValueError("No ha llegado ninguna textura.")
        t = obra["temporal"]
        for nombre, clave in (("preview.jpg", "foto"), ("livery.png", "icono")):
            (t / nombre).write_bytes(base64.b64decode(str(datos.get(clave) or "").partition(",")[2]))
        ficha = {"skinname": equipo["nombre"], "drivername": equipo.get("piloto", ""), "country": "", "team": equipo["nombre"], "number": str(equipo.get("dorsal", "")), "priority": 0}
        (t / "ui_skin.json").write_text(json.dumps(ficha, ensure_ascii=False, indent=2), encoding="utf-8")
        (t / MARCA).write_text(json.dumps({"hecha": time.time(), "texturas": obra["texturas"]}), encoding="utf-8")
        self._completar(obra)
        viejo = obra["destino"].with_name(obra["destino"].name + ".vieja")
        shutil.rmtree(viejo, ignore_errors=True)
        try:
            if obra["destino"].exists():
                obra["destino"].rename(viejo)
            t.rename(obra["destino"])
        except OSError:
            # Con el juego abierto Windows puede no dejar mover la carpeta: se cambian los archivos uno a uno.
            obra["destino"].mkdir(exist_ok=True)
            for f in t.iterdir():
                shutil.copyfile(f, obra["destino"] / f.name)
            shutil.rmtree(t, ignore_errors=True)
        shutil.rmtree(viejo, ignore_errors=True)
        self.obra = None
        self.intentados.add(obra["coche"])
        en_marcha = self._ensenar(obra["coche"], obra["destino"], obra["texturas"])
        print(f"Skin creada: {obra['coche']}, {obra['destino'].name}, {', '.join(obra['texturas'])}")
        return {"carpeta": obra["destino"].name, "en_marcha": en_marcha}

    def _completar(self, obra):
        """Muchos coches llevan en el modelo matrículas o llantas de relleno, y las buenas en sus skins: se copian de la primera."""
        skins = self._skins(obra["coche"])
        if not skins:
            return
        del_modelo, hechas = self._abrir(obra["coche"]).texturas, {t.lower() for t in obra["texturas"]}
        for nombre, archivo in next(iter(skins.values())).items():
            if nombre in del_modelo and nombre not in hechas:
                shutil.copyfile(archivo, obra["temporal"] / archivo.name)

    # --- verla sin salir de la sesión --------------------------------------------------------------
    def _ensenar(self, coche, carpeta, texturas):
        """Si está jugando con ese coche, la app se la pone al momento. Los nombres cambian cada vez: el juego recuerda las que ya ha cargado."""
        app = self.reglaje.app()
        if not app or app.get("coche") != coche:
            return False
        sitio = self.reglaje.carpeta
        clave = f"{time.time():.3f}"
        for viejo in sitio.glob("skin_*.dds"):
            try:
                viejo.unlink()
            except OSError:
                pass  # el juego aún la tiene abierta
        puestas = {}
        for n, nombre in enumerate(texturas):
            copia = sitio / f"skin_{clave.replace('.', '_')}_{n}.dds"
            shutil.copyfile(carpeta / nombre, copia)
            puestas[nombre] = copia.as_posix()
        self.orden = clave
        ajustes.guardar_json(sitio / "skin.json", {"id": clave, "coche": coche, "texturas": puestas})
        return True

    def estado(self):
        """Lo que mira la pantalla cada medio segundo: tiene que ser barato."""
        coche, jugando = self.actual()
        r = ((self.reglaje.app() or {}).get("skin") or {}) if self.orden else {}
        equipo = self.equipo
        falta = None
        if jugando and self.guardado.get("automatica") and equipo.get("nombre") and coche not in self.intentados and self.coches_del_juego:
            try:
                if (self._skin(coche, equipo["nombre"]) / MARCA).exists():
                    self.intentados.add(coche)
                else:
                    falta = coche
            except ValueError:
                self.intentados.add(coche)
        return {"hay_juego": self.coches_del_juego is not None, "coche": coche, "jugando": jugando, "falta": falta,
                "vestido": None if r.get("id") != self.orden or not self.orden else r.get("error") or "bien"}

    def ficha(self):
        return {"equipo": self.guardado, "coches": self.lista(), **self.estado()}
