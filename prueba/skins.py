"""Poner en Assetto Corsa las skins que el piloto se baja de internet: del ZIP a la carpeta del coche, sin buscar nada.

El archivo viene de fuera: de él solo salen imágenes y fichas de skin, con nombres y tamaños comprobados. Nada que se pueda ejecutar."""
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import zipfile
from pathlib import Path, PurePosixPath

import ajustes
import modelo
import skins_lmu
import skins_rally

COMPRIMIDOS = (".zip", ".7z", ".rar")
VALEN = (".dds", ".png", ".jpg", ".jpeg", ".json", ".ini", ".tga", ".bmp")
IMAGENES = (".dds", ".tga", ".bmp")
TOPE_ARCHIVO, TOPE_TODO, TOPE_CUANTOS = 200_000_000, 3_000_000_000, 4000
WEB = "https://www.overtake.gg/downloads/categories/ac-skins.7/"
DE_WINDOWS = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", re.I)


def nombre_limpio(texto):
    """Un nombre de carpeta que Windows acepte y que no salga de su sitio."""
    limpio = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(texto)).strip(" .")[:80]
    return "_" + limpio if DE_WINDOWS.match(limpio) else limpio or "skin"


def descargas():
    if sys.platform == "win32":
        import os
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as clave:
                return Path(os.path.expandvars(winreg.QueryValueEx(clave, "{374DE290-123F-4565-9164-39C4925E467B}")[0]))
        except OSError:
            pass
    return Path.home() / "Downloads"


def _con_zip(archivo, destino):
    total = 0
    with zipfile.ZipFile(archivo) as z:
        dentro = [i for i in z.infolist() if not i.is_dir()]
        if len(dentro) > TOPE_CUANTOS:
            raise ValueError("Ese archivo tiene demasiadas cosas dentro.")
        for i in dentro:
            ruta = PurePosixPath(i.filename.replace("\\", "/"))
            if ruta.suffix.lower() not in VALEN or ruta.is_absolute() or ".." in ruta.parts or "__MACOSX" in ruta.parts:
                continue
            if i.flag_bits & 1:
                raise ValueError("Ese archivo lleva contraseña. Descomprímelo tú y vuelve a comprimirlo sin ella.")
            if i.file_size > TOPE_ARCHIVO or total + i.file_size > TOPE_TODO:
                raise ValueError("Ese archivo es demasiado grande.")
            sitio = destino.joinpath(*(nombre_limpio(p) for p in ruta.parts))
            sitio.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as de, open(sitio, "wb") as a:
                escrito = 0
                while trozo := de.read(1 << 20):   # el tamaño que dice el ZIP puede mentir: se cuenta lo que sale
                    escrito += len(trozo)
                    if escrito > TOPE_ARCHIVO:
                        raise ValueError("Ese archivo es demasiado grande.")
                    a.write(trozo)
            total += escrito


def _con_tar(archivo, destino):
    """7z y rar: Windows 10 y 11 traen un tar que los abre. Se saca todo a una carpeta aparte y se pasa solo lo que vale."""
    tar = Path(r"C:\Windows\System32\tar.exe") if sys.platform == "win32" else "/usr/bin/tar"
    aparte = destino.with_name(destino.name + "_todo")
    aparte.mkdir()
    try:
        try:
            r = subprocess.run([str(tar), "-xf", str(archivo), "-C", str(aparte)], capture_output=True, timeout=300, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired):
            r = None
        total, raiz = 0, aparte.resolve()
        for f in aparte.rglob("*"):
            if f.is_symlink() or not f.is_file() or f.suffix.lower() not in VALEN or raiz not in f.resolve().parents:
                continue
            total += f.stat().st_size
            if f.stat().st_size > TOPE_ARCHIVO or total > TOPE_TODO:
                raise ValueError("Ese archivo es demasiado grande.")
            sitio = destino.joinpath(*(nombre_limpio(p) for p in f.relative_to(aparte).parts))
            sitio.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(f, sitio)
        if not total or not r or r.returncode:
            raise ValueError("No puedo abrir ese archivo. Descomprímelo tú, comprímelo en ZIP y vuelve a probar.")
    finally:
        shutil.rmtree(aparte, ignore_errors=True)


class Skins:
    def __init__(self, datos, taller, rally=None, lmu=None):
        self.archivo, self.taller, self.rally = Path(datos) / "skins_puestas.json", taller, rally or skins_rally.SkinsRally()
        self.lmu = lmu or skins_lmu.SkinsLmu(datos)
        self.vistas = {}      # id -> {"carpeta", "nombre", "skins": [...]}
        self.cerrojo = threading.Lock()
        self._texturas = {}   # coche -> nombres de textura que usan sus skins

    # --- mirar qué trae --------------------------------------------------------------------------------
    def abrir(self, archivo, nombre):
        """Descomprime y dice qué skins hay dentro y para qué coche parece cada una."""
        if not self.taller.coches_del_juego and not self.rally.lista() and not self.lmu.lista():
            raise ValueError("No encuentro Assetto Corsa, Assetto Corsa Rally ni Le Mans Ultimate. Para el primero, abre INSTALAR.bat y dile dónde está; los otros, ábrelos una vez.")
        nombre = Path(str(nombre).replace("\\", "/")).name
        if Path(nombre).suffix.lower() not in COMPRIMIDOS:
            raise ValueError("Tiene que ser un archivo ZIP, 7z o RAR.")
        carpeta = Path(tempfile.mkdtemp(prefix="spotter_skin_"))
        dentro = carpeta / "dentro"
        dentro.mkdir()
        try:
            _con_zip(archivo, dentro) if zipfile.is_zipfile(archivo) else _con_tar(archivo, dentro)
            skins = self._buscar(dentro, nombre_limpio(Path(nombre).stem))
            if not skins:
                raise ValueError("No veo ninguna skin de coche ahí dentro.")
        except zipfile.BadZipFile:
            shutil.rmtree(carpeta, ignore_errors=True)
            raise ValueError("Ese archivo está dañado. Bájalo otra vez.") from None
        except Exception:
            shutil.rmtree(carpeta, ignore_errors=True)
            raise
        ident = uuid.uuid4().hex[:12]
        with self.cerrojo:
            for viejo in list(self.vistas)[:-3]:
                self.cerrar(viejo)
            self.vistas[ident] = {"carpeta": carpeta, "nombre": nombre, "skins": skins}
        return self._contar(ident)

    def _buscar(self, dentro, nombre):
        """Una skin es una carpeta con texturas sueltas. Si la ruta dice el coche (.../coche/skins/skin), mejor; si no, se deduce."""
        hay = {}
        for f in dentro.rglob("*"):
            if f.is_file() and f.suffix.lower() in IMAGENES:
                hay.setdefault(f.parent, []).append(f)
        coches = {c["id"].lower(): c["id"] for c in self.taller.lista()}
        skins = []
        for carpeta in sorted(hay):
            partes = carpeta.relative_to(dentro).parts
            suyos = {f.name.lower() for f in carpeta.iterdir() if f.is_file()}
            if skins_rally.PINTURA in suyos:
                # De Assetto Corsa Rally: se reconoce por cómo se llama la pintura.
                quien, seguro = self.rally.de_quien((nombre, *partes)) if self.rally.lista() else ("", False)
                suya = partes[-1] if partes else nombre
                skins.append({"carpeta": carpeta, "id": suya, "nombre": suya[:80], "pista": "", "coche": quien, "seguro": seguro, "candidatos": [], "texturas": len(hay[carpeta]), "rally": True,
                              "pesa": sum(f.stat().st_size for f in carpeta.iterdir() if f.is_file())})
                continue
            if any(n.endswith("_region.tga") for n in suyos) or skins_lmu.PINTURA in suyos:
                # De Le Mans Ultimate: dos TGA. No dice de qué coche es, y al juego le da igual: se ve en el que tengas abierto.
                skins.append({"carpeta": carpeta, "id": nombre, "nombre": (partes[-1] if partes else nombre)[:80], "pista": "", "coche": skins_lmu.DELANTE, "seguro": True, "candidatos": [], "texturas": len(hay[carpeta]), "lmu": True,
                              "pesa": sum(f.stat().st_size for f in carpeta.iterdir() if f.is_file())})
                continue
            if "extension" in {p.lower() for p in partes}:
                continue
            pista = next((partes[i - 1] for i in range(len(partes) - 1, 0, -1) if partes[i].lower() == "skins"), "")
            if not pista and not any((carpeta / n).is_file() for n in ("ui_skin.json", "livery.png", "preview.jpg")) and len(hay[carpeta]) < 2 and not self._candidatos(hay[carpeta])[0]:
                continue   # unas imágenes sueltas no son una skin
            orden, seguro = self._candidatos(hay[carpeta])[0], bool(pista and pista.lower() in coches)
            ficha = modelo.leer_json(carpeta / "ui_skin.json") if (carpeta / "ui_skin.json").is_file() else {}
            suya = partes[-1] if partes and partes[-1].lower() not in ("skins", "skin") else nombre
            skins.append({"carpeta": carpeta, "id": nombre_limpio(suya), "nombre": str(ficha.get("skinname") or suya)[:80], "pista": pista, "coche": coches.get(pista.lower()) or (orden[0] if orden else ""), "seguro": seguro,
                          "candidatos": orden[:6], "texturas": len(hay[carpeta]), "pesa": sum(f.stat().st_size for f in carpeta.iterdir() if f.is_file())})
        return skins[:60]

    def _de_coche(self, coche):
        """Los nombres de textura que cambian las skins que ya tiene ese coche."""
        if coche not in self._texturas:
            nombres = set()
            for skin in list((self.taller.coches_del_juego / coche / "skins").glob("*"))[:12]:
                if skin.is_dir():
                    nombres |= {f.name.lower() for f in skin.iterdir() if f.suffix.lower() in IMAGENES}
            self._texturas[coche] = nombres
        return self._texturas[coche]

    def _candidatos(self, archivos):
        """(coches ordenados por cuántas de estas texturas usan, y la puntuación del primero)"""
        suyas = {f.name.lower() for f in archivos}
        puntos = []
        for c in self.taller.lista():
            comunes = suyas & self._de_coche(c["id"])
            if comunes:
                puntos.append((len(comunes) / len(suyas), len(comunes), c["id"]))
        puntos.sort(key=lambda x: (-x[0], -x[1], x[2]))
        return [p[2] for p in puntos if p[0] >= 0.3], puntos[0][0] if puntos else 0

    def _contar(self, ident):
        nombres = {c["id"]: c["nombre"] for c in self.taller.lista() + self.rally.lista()}
        if self.lmu.destino:
            nombres[skins_lmu.DELANTE] = "Le Mans Ultimate"
        v = self.vistas[ident]
        return {"id": ident, "archivo": v["nombre"], "skins": [{"n": i, "nombre": s["nombre"], "coche": s["coche"], "seguro": s["seguro"], "falta": s["pista"] if s["pista"] and not s["seguro"] else "",
                                                                "candidatos": s["candidatos"], "texturas": s["texturas"], "pesa": s["pesa"], "foto": bool(self._foto(s)), "rally": bool(s.get("rally")), "lmu": bool(s.get("lmu"))} for i, s in enumerate(v["skins"])],
                "coches": [{"id": k, "nombre": n} for k, n in nombres.items()]}

    @staticmethod
    def _foto(s):
        return next((s["carpeta"] / n for n in ("preview.jpg", "preview.jpeg", "preview.png", "livery.png", "icon.png") if (s["carpeta"] / n).is_file()), None)

    def foto(self, ident, n):
        try:
            f = self._foto(self.vistas[ident]["skins"][int(n)])
        except (KeyError, IndexError, ValueError):
            return None
        return f.read_bytes() if f and f.stat().st_size < 20_000_000 else None

    def cerrar(self, ident):
        v = self.vistas.pop(ident, None)
        if v:
            shutil.rmtree(v["carpeta"], ignore_errors=True)

    # --- ponerlas ------------------------------------------------------------------------------------------
    def instalar(self, ident, elegidas):
        """elegidas: [{n, coche}]. Nunca pisa una skin que ya esté: la nueva lleva un número detrás."""
        v = self.vistas.get(ident)
        if not v:
            raise ValueError("Vuelve a elegir el archivo.")
        puestas = []
        for e in elegidas:
            s, coche = v["skins"][int(e["n"])], str(e.get("coche") or "")
            if bool(s.get("lmu")) != coche.startswith(skins_lmu.DELANTE):
                raise ValueError("Esa skin es de Le Mans Ultimate." if s.get("lmu") else "Esa skin no es de Le Mans Ultimate.")
            if s.get("lmu"):
                try:
                    self.lmu.poner(s["nombre"], s["carpeta"])
                except OSError as error:
                    raise ValueError(f"No he podido copiarla: {error.strerror}") from None
                puestas.append({"coche": coche, "skin": skins_lmu.PINTURA, "nombre": s["nombre"], "ya": False})
                continue
            if bool(s.get("rally")) != coche.startswith(skins_rally.DELANTE):
                raise ValueError("Esa skin es de Assetto Corsa Rally: elige un coche de ese juego." if s.get("rally") else "Esa skin es de Assetto Corsa: elige un coche de ese juego.")
            if s.get("rally"):
                try:
                    puesta, ya = self.rally.poner(coche, s["id"], s["carpeta"])
                except OSError as error:
                    raise ValueError(f"No he podido copiarla: {error.strerror}") from None
                puestas.append({"coche": coche, "skin": puesta, "nombre": s["nombre"], "ya": ya})
                continue
            skins = self.taller._carpeta(coche) / "skins"
            skins.mkdir(exist_ok=True)
            igual = self._la_misma(skins, s["carpeta"])
            if igual:
                puestas.append({"coche": coche, "skin": igual, "nombre": s["nombre"], "ya": True})
                continue
            nombre, k = s["id"], 2
            while (skins / nombre).exists():
                nombre, k = f"{s['id']}_{k}", k + 1
            temporal = skins / (nombre + ".poniendo")
            shutil.rmtree(temporal, ignore_errors=True)
            try:
                temporal.mkdir()
                for f in s["carpeta"].iterdir():
                    if f.is_file():
                        shutil.copyfile(f, temporal / f.name)
                temporal.rename(skins / nombre)
            except OSError as error:
                shutil.rmtree(temporal, ignore_errors=True)
                raise ValueError("Windows no me deja escribir en la carpeta de Assetto Corsa." if isinstance(error, PermissionError) else f"No he podido copiarla: {error.strerror}") from None
            puestas.append({"coche": coche, "skin": nombre, "nombre": s["nombre"], "ya": False})
        nuevas = [{**{k: p[k] for k in ("coche", "skin", "nombre")}, "hora": time.time()} for p in puestas if not p["ya"] and not p["coche"].startswith(skins_lmu.DELANTE)]   # la de Le Mans se cambia, no se quita
        ajustes.guardar_json(self.archivo, (nuevas + ajustes.leer_json(self.archivo, [], list))[:300])
        for p in nuevas:
            self._texturas.pop(p["coche"], None)
            print(f"Skin puesta: {p['coche']}, {p['skin']}")
        self.cerrar(ident)
        return {"puestas": puestas}

    @staticmethod
    def _la_misma(skins, nueva):
        medidas = lambda c: {f.name.lower(): f.stat().st_size for f in c.iterdir() if f.is_file() and f.suffix.lower() in IMAGENES}
        suyas = medidas(nueva)
        return next((s.name for s in skins.iterdir() if s.is_dir() and not s.name.endswith(".poniendo") and medidas(s) == suyas and all((s / n).read_bytes() == (nueva / n).read_bytes() for n in (f.name for f in nueva.iterdir() if f.suffix.lower() in IMAGENES) if (s / n).is_file())), "")

    def puestas(self):
        nombres = {c["id"]: c["nombre"] for c in self.taller.lista() + self.rally.lista()}
        return [{**p, "de": nombres.get(p["coche"], p["coche"])} for p in ajustes.leer_json(self.archivo, [], list) if (sitio := self._donde(p["coche"], p["skin"])) and sitio.is_dir()]

    def _donde(self, coche, skin):
        if coche.startswith(skins_rally.DELANTE):
            return self.rally.raiz / coche.removeprefix(skins_rally.DELANTE) / skin if self.rally.raiz else None
        raiz = self.taller.coches_del_juego
        return raiz / coche / "skins" / skin if raiz else None

    def quitar(self, coche, skin):
        """Solo las que ha puesto el programa."""
        lista = ajustes.leer_json(self.archivo, [], list)
        if not any(p["coche"] == coche and p["skin"] == skin for p in lista) or Path(skin).name != skin:
            raise ValueError("Esa skin no la he puesto yo.")
        shutil.rmtree(self._donde(coche, skin))
        ajustes.guardar_json(self.archivo, [p for p in lista if (p["coche"], p["skin"]) != (coche, skin)])

    # --- lo que se acaba de bajar --------------------------------------------------------------------------------
    def bajadas(self, dias=14):
        """Los archivos comprimidos recientes de Descargas. Solo se miran por fuera: el nombre, la fecha y, en los ZIP, si traen texturas."""
        limite, salida = time.time() - dias * 86400, []
        try:
            archivos = [(f.stat().st_mtime, f) for f in descargas().iterdir() if f.suffix.lower() in COMPRIMIDOS and f.is_file()]
        except OSError:
            return []
        for hora, f in sorted(archivos, reverse=True):
            if hora < limite or len(salida) >= 12:
                break
            if f.suffix.lower() == ".zip":
                try:
                    with zipfile.ZipFile(f) as z:
                        if not any(n.lower().endswith(IMAGENES) for n in z.namelist()):
                            continue
                except (OSError, zipfile.BadZipFile):
                    continue
            salida.append({"nombre": f.name, "hora": hora, "pesa": f.stat().st_size})
        return salida

    def abrir_bajada(self, nombre):
        if Path(nombre).name != nombre or not (descargas() / nombre).is_file():
            raise ValueError("Ese archivo ya no está en Descargas.")
        return self.abrir(descargas() / nombre, nombre)
