"""Las skins de Le Mans Ultimate. El juego tiene un solo hueco para la propia: customskin.tga, y al lado el mapa que dice qué parte es pintura, carbono o pegatina.
Trae una plantilla de Photoshop de cada coche: de ella salen el despiece y lo que no se debe tapar, el carbono y las placas."""
import json
import re
import shutil
import struct
import threading
import time
import zlib
from pathlib import Path

import numpy as np

import equipo
import psd
import skins_rally

DELANTE = "lmu:"
STEAM = "2399420"
PINTURA, REGIONES = "customskin.tga", "customskin_region.tga"
LADO = 4096
VERSION = 3            # si cambia lo que se saca de una plantilla, se vuelve a sacar
# El color de cada acabado en el mapa. Al elegir el material en el juego, se elige para uno de estos.
ACABADOS = {"pintura": (0, 0, 0), "carbono": (255, 0, 0), "uno": (0, 255, 0), "dos": (0, 0, 255), "pegatina": (255, 255, 255)}
ORDEN = tuple(ACABADOS)
CLASES = {"HYPER": "Hypercar", "LMP2": "LMP2", "LMP3": "LMP3", "GT3": "LMGT3", "GTE": "LMGTE"}
NOMBRES = {"AstonMartinVantage": "Aston Martin Vantage", "BMWM4LMGT3": "BMW M4 LMGT3", "CorvetteZ06LMGT3": "Corvette Z06 LMGT3", "Ferrari296LMGT3": "Ferrari 296 LMGT3", "FordMustangLMGT3": "Ford Mustang LMGT3", "LamborghiniHuracan": "Lamborghini Huracán", "LexusRCF": "Lexus RC F",
           "McLaren720EVO": "McLaren 720S Evo", "MercedesAMG": "Mercedes-AMG LMGT3", "Porsche911LMGT3R": "Porsche 911 LMGT3 R", "CorvetteC8R": "Corvette C8.R", "Ferrari488": "Ferrari 488 GTE", "PorscheRSR": "Porsche 911 RSR", "AlpineA424": "Alpine A424", "AstonMartinValkyrie": "Aston Martin Valkyrie",
           "BMWMHybrid": "BMW M Hybrid V8", "CadillacVSeries": "Cadillac V-Series.R", "Ferrari499P": "Ferrari 499P", "GenesisGMR001": "Genesis GMR-001", "GlickenhausSCG007": "Glickenhaus SCG 007", "IsottaFraschiniTipo6": "Isotta Fraschini Tipo 6", "LamborghiniSC63": "Lamborghini SC63",
           "Peugeot9x8": "Peugeot 9X8", "Porsche963": "Porsche 963", "ToyotaGR010": "Toyota GR010", "ToyotaTR010": "Toyota TR010", "Vanwall680": "Vanwall Vandervell 680", "Oreca07": "Oreca 07", "ADESSAD25": "Adess AD25", "DuqueineD09": "Duqueine D09", "GinettaG61Evo": "Ginetta G61 Evo", "LigierJSP325": "Ligier JS P325"}
ALAMBRE = re.compile(r"wire|\buvw?\b|_uv\b", re.I)
MASCARA = re.compile(r"^\s*ma(?:sk|ks)\b", re.I)
GRUPO = re.compile(r"^\s*regions?\s*$", re.I)
REGION = re.compile(r"^\s*region\s*\d+\s*$", re.I)


PIEZAS = json.loads(Path(__file__).with_name("lmu_piezas.json").read_text(encoding="utf-8"))
_SOBRA = re.compile(r"template|lmgt3|lmp2|lmp3|gte|gt3|hyper|wec|elms|evo|20\d\d|[^a-z0-9]")


def _parecido(plantilla, nombre):
    """(si es el mismo coche, si coincide la clase, si coincide lo de evo, lo cerca que está el año). Los coches repiten despiece de un año a otro, salvo que cambien de versión."""
    a, b = plantilla.lower(), nombre.lower()
    c, e = (_SOBRA.sub("", t).replace("tr010", "gr010").replace("porschersr", "porsche911rsr") for t in (a, b))
    if not (c == e or len(min(c, e, key=len)) >= 8 and (c.startswith(e) or e.startswith(c))):
        return 0, 0, 0, 0
    ano = lambda t: int(m[0]) if (m := re.search(r"20\d\d", t)) else 2025
    return 1, int(("gte" in a) == ("gte" in b)), int(("evo" in a) == ("evo" in b)), -abs(ano(a) - ano(b))


def nombre_de(archivo):
    """«Template_GT3_FordMustang_EVO_LMGT3.psd» → «Ford Mustang LMGT3 Evo · LMGT3». Los nombres del juego no son regulares."""
    trozos = [t.strip() for t in Path(archivo).stem.split("_") if t.strip()][1:]
    if len(trozos) < 2:
        return Path(archivo).stem
    clase, coche, mas = trozos[0].upper(), "", []
    for t in trozos[1:]:
        if re.fullmatch(r"\d{4}", t) or t.upper() in ("EVO", "ELMS"):
            mas.append("Evo" if t.upper() == "EVO" else t.upper())
        else:
            coche += t
    return " ".join([NOMBRES.get(coche) or skins_rally.palabras(coche), *mas])


def png(puntos):
    """Un PNG de los de siempre, sin más ayuda que la del propio Python."""
    alto, ancho, canales = puntos.shape
    filas = np.zeros((alto, 1 + ancho * canales), np.uint8)
    filas[:, 1:] = puntos.reshape(alto, -1)
    trozo = lambda tipo, d: struct.pack(">I", len(d)) + tipo + d + struct.pack(">I", zlib.crc32(tipo + d))
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 6 if canales == 4 else 2, 0, 0, 0)) + trozo(b"IDAT", zlib.compress(filas.tobytes(), 3)) + trozo(b"IEND", b"")


def tga(puntos):
    """Sin comprimir, 24 bits y de abajo arriba: como los que ya funcionan en el juego."""
    alto, ancho, _ = puntos.shape
    return struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, ancho, alto, 24, 0) + puntos[::-1, :, ::-1].tobytes()


def a_medida(x, lado):
    """Al tamaño que toque, sin mezclar puntos vecinos: en el mapa de acabados un color intermedio no significa nada."""
    if x.shape[0] == lado and x.shape[1] == lado:
        return x
    f, c = (np.arange(lado) * x.shape[0] // lado), (np.arange(lado) * x.shape[1] // lado)
    return x[f][:, c]


def solo_lineas(color, tapa):
    """Cuánto de línea tiene cada punto, de 0 a 255. La malla puede venir sobre transparente, sobre negro o sobre blanco."""
    if tapa.mean() < 0.6:
        x = tapa * 255
    else:
        c = color.astype(np.int16)
        muestra = (c[::16, ::16].reshape(-1, 3) // 8).astype(np.int32)
        clave = muestra[:, 0] * 1024 + muestra[:, 1] * 32 + muestra[:, 2]
        comun = np.bincount(clave).argmax()
        fondo = np.array([comun // 1024, comun // 32 % 32, comun % 32], np.int16) * 8 + 4
        x = np.clip(np.abs(c - fondo).max(axis=2).astype(np.float32) - 8, 0, None) * tapa
    fuerte = np.percentile(x[x > 12], 80) if (x > 12).any() else 255   # las finas llegan muy flojas: se suben todas igual
    return np.clip(x * (255 / max(20.0, float(fuerte))), 0, 255).astype(np.uint8)


def silueta(capas, lineas):
    """Dónde hay carrocería, según la capa que tapa el resto de la hoja; o None si no la trae o no cuadra con la malla."""
    malla = lineas[::4, ::4] > 60
    if not malla.any():
        return None
    for tapa in capas:
        for dentro in (tapa <= 0.5, tapa > 0.5):   # hay plantillas que tapan el fondo y otras que marcan el coche
            if 0.15 < dentro[::4, ::4].mean() < 0.9 and dentro[::4, ::4][malla].mean() > 0.93:
                return dentro
    return None


def desmontar(archivo):
    """De una plantilla: (líneas del despiece, dónde hay carrocería o None, acabado de cada punto, dibujo de lo que trae, dónde lo hay, niveles)."""
    p = psd.Psd(Path(archivo).read_bytes())
    capas = p.capas
    grupo = next((c for c in capas if c.grupo and GRUPO.search(c.nombre)), None)
    regiones = [c for c in grupo.hijas if not c.grupo] if grupo else [c for c in capas if not c.grupo and REGION.search(c.nombre)]
    lisa = lambda c: not c.grupo and not c.ajuste
    alambre = next((c for c in capas if lisa(c) and ALAMBRE.search(c.nombre)), None)
    if not alambre and grupo and capas and capas[-1] is not grupo and lisa(capas[-1]):
        alambre = capas[-1]
    if not alambre:
        raise psd.NoVale("No encuentro el despiece en la plantilla de este coche.")
    pintado = p.pintar(alambre)
    if pintado is None:
        raise psd.NoVale("No encuentro el despiece en la plantilla de este coche.")
    lineas = solo_lineas(*pintado)
    tapaderas = [q[1] for c in capas if lisa(c) and MASCARA.search(c.nombre) and (q := p.pintar(c)) is not None]
    dentro = silueta(tapaderas, lineas)
    acabado = np.zeros((p.alto, p.ancho), np.uint8)   # sin nada dicho, pintura
    for r in regiones:
        q = p.pintar(r)
        if q is None:
            continue
        donde = q[1] > 0.5
        if donde.any():
            # Cada región va de un solo color liso. El número de su nombre no dice cuál es.
            suyo = np.median(q[0][donde][::max(1, int(donde.sum()) // 5000)], axis=0)
            acabado[donde] = min(range(len(ORDEN)), key=lambda k: float(np.abs(suyo - ACABADOS[ORDEN[k]]).sum()))
    guias = {id(c) for c in (grupo, alambre, *regiones) if c}
    contenido = [c for c in capas if id(c) not in guias and not (lisa(c) and MASCARA.search(c.nombre))]
    # Los niveles van aparte: se aplican al final también a lo que pinte el piloto.
    niveles = next((c.ajuste[3:5] for c in contenido if isinstance(c.ajuste, tuple) and c.visible), (0, 255))
    color, tapa = p.componer([c for c in contenido if not c.ajuste])
    return lineas, dentro, acabado, np.clip(color, 0, 255).astype(np.uint8), tapa > 0.5, niveles


class SkinsLmu:
    def __init__(self, datos, juego=None):
        self.guardadas, self._juego, self._mirado = Path(datos) / "plantillas_lmu", juego, juego is not None
        self._lista, self.cerrojo = (-99.0, []), threading.Lock()

    @property
    def juego(self):
        if not self._mirado:
            self._mirado = True
            for b in skins_rally.bibliotecas():
                carpeta = b / "steamapps" / "common" / "Le Mans Ultimate"
                if (b / "steamapps" / f"appmanifest_{STEAM}.acf").is_file() and carpeta.is_dir():
                    self._juego = carpeta
                    break
        return self._juego

    @property
    def plantillas(self):
        if not self.juego:
            return None
        return next((p for p in (self.juego / "Support" / "LiveryTemplates", self.juego / "support" / "LiveryTemplates") if p.is_dir()), None)

    @property
    def destino(self):
        return self.juego / "UserData" / "Liveries" if self.juego else None

    def lista(self):
        if time.monotonic() - self._lista[0] > 20:
            hay = sorted(self.plantillas.glob("*.psd"), key=lambda a: nombre_de(a).lower()) if self.plantillas else []
            self._lista = (time.monotonic(), [{"id": DELANTE + a.stem, "nombre": nombre_de(a), "clase": CLASES.get(a.stem.split("_")[1].upper() if a.stem.count("_") else "", "Otros"), "juego": "lmu"} for a in hay])
        return self._lista[1]

    def _archivo(self, coche):
        nombre = str(coche).removeprefix(DELANTE)
        if not any(c["id"] == DELANTE + nombre for c in self.lista()):
            raise ValueError("No encuentro la plantilla de ese coche en Le Mans Ultimate.")
        return self.plantillas / (nombre + ".psd")

    def _abrir(self, coche):
        """Lo que se saca de la plantilla. Tarda unos segundos, así que queda guardado."""
        archivo = self._archivo(coche)
        hecho = self.guardadas / f"{re.sub(r'[^A-Za-z0-9]+', '_', archivo.stem)}.npz"
        firma = np.array([VERSION, archivo.stat().st_size, int(archivo.stat().st_mtime)], np.int64)
        with self.cerrojo:
            try:
                with np.load(hecho) as z:
                    if np.array_equal(z["firma"], firma):
                        return {k: z[k] for k in ("lineas", "dentro", "acabado", "color", "hay", "niveles")}
            except (OSError, ValueError, KeyError, EOFError):
                pass
            try:
                lineas, dentro, acabado, color, hay, niveles = desmontar(archivo)
            except (struct.error, IndexError, zlib.error, MemoryError):
                raise psd.NoVale("La plantilla de ese coche está dañada. En Steam, comprueba los archivos del juego.") from None
            fijo = hay & ((acabado == ORDEN.index("carbono")) | (acabado == ORDEN.index("pegatina")))
            r = {"lineas": a_medida(lineas, LADO), "dentro": a_medida(dentro, LADO) if dentro is not None else np.zeros((1, 1), bool), "acabado": a_medida(acabado, LADO), "color": a_medida(color * fijo[..., None], LADO), "hay": a_medida(fijo, LADO), "niveles": np.array(niveles, np.int64)}
            self.guardadas.mkdir(parents=True, exist_ok=True)
            temporal = hecho.with_suffix(".tmp.npz")
            np.savez_compressed(temporal, firma=firma, **r)
            temporal.replace(hecho)
            return r

    def plantilla(self, coche):
        """El despiece, en PNG: en el rojo, las líneas; en el verde, dónde hay carrocería; en el azul, si eso último se sabe."""
        t = self._abrir(coche)
        sabe = t["dentro"].shape == t["lineas"].shape
        verde = t["dentro"].astype(np.uint8) * 255 if sabe else np.zeros_like(t["lineas"])
        return png(np.dstack([t["lineas"], verde, np.full_like(verde, 255 if sabe else 0)]))

    def piezas(self, coche):
        """Cómo se llama cada pieza: {frente, piezas: [[clave, x, y, lado]]} en milésimas de la hoja, o vacío si no conocemos esa plantilla."""
        archivo = self._archivo(coche)
        mejor = max(PIEZAS, key=lambda n: _parecido(archivo.stem, n))
        if _parecido(archivo.stem, mejor)[0] == 0:
            return {}
        return {**PIEZAS[mejor], "cuerpo": "gt" if archivo.stem.split("_")[1:2] and archivo.stem.split("_")[1].upper() in ("GT3", "GTE") else "prototipo"}

    def guardar(self, coche, nombre, lado, cuerpo, conservar):
        """cuerpo: la pintura en RGBA. En la transparencia va el acabado que se haya elegido para esa pieza: 255, el de la plantilla; 254, 253..., los de ORDEN."""
        if lado != LADO or len(cuerpo) != lado * lado * 4:
            raise ValueError("La pintura no ha llegado entera.")
        if not self.destino:
            raise ValueError("No encuentro Le Mans Ultimate.")
        t = self._abrir(coche)
        puntos = np.frombuffer(cuerpo, np.uint8).reshape(lado, lado, 4)
        pintura, elegido, acabado = puntos[..., :3].copy(), puntos[..., 3], t["acabado"].copy()
        for k in range(len(ORDEN)):
            acabado[elegido == 254 - k] = k
        if conservar:
            fijo = t["hay"] & (elegido == 255)
            pintura[fijo] = t["color"][fijo]
        a, b = (int(x) for x in t["niveles"])
        if (a, b) != (0, 255) and 0 <= a < b <= 255:
            pintura = (a + np.arange(256) * (b - a) / 255).round().astype(np.uint8)[pintura]
        mapa = np.array([ACABADOS[k] for k in ORDEN], np.uint8)[acabado]
        self._poner({PINTURA: tga(pintura), REGIONES: tga(mapa)}, coche, nombre)
        return nombre

    def _poner(self, archivos, coche, nombre):
        self.destino.mkdir(parents=True, exist_ok=True)
        marca = self.destino / "spotter_ia.json"
        nuestra = marca.is_file()
        if not nuestra:   # la que tuviera, a salvo: el juego solo tiene un hueco
            viejas = [self.destino / n for n in (PINTURA, REGIONES) if (self.destino / n).is_file()]
            if viejas:
                copia = self.destino / "Backups" / time.strftime("%Y-%m-%d_%H-%M-%S")
                copia.mkdir(parents=True, exist_ok=True)
                for v in viejas:
                    shutil.copyfile(v, copia / v.name)
        for n, datos in archivos.items():
            temporal = self.destino / (n + ".nuevo")
            temporal.write_bytes(datos)
            temporal.replace(self.destino / n)
        if REGIONES not in archivos:
            (self.destino / REGIONES).unlink(missing_ok=True)
        marca.write_text(json.dumps({"coche": str(coche), "nombre": nombre, "hecha": time.time()}, ensure_ascii=False), encoding="utf-8")
        print(f"Skin puesta en Le Mans Ultimate: {nombre}")

    def de_carpeta(self, carpeta):
        """Los dos archivos de una skin bajada, o None si ahí no hay. Vale con cualquier nombre: el mapa es el que acaba en _region."""
        tgas = [f for f in Path(carpeta).iterdir() if f.is_file() and f.suffix.lower() == ".tga"]
        mapa = next((f for f in tgas if f.stem.lower().endswith("_region")), None)
        pintura = next((f for f in tgas if mapa and f.stem.lower() == mapa.stem.lower()[:-7]), None) or next((f for f in tgas if f.name.lower() == PINTURA), None)
        return {PINTURA: pintura, **({REGIONES: mapa} if mapa else {})} if pintura else None

    def poner(self, nombre, carpeta):
        suyos = self.de_carpeta(carpeta)
        if not suyos or not self.destino:
            raise ValueError("No encuentro Le Mans Ultimate." if suyos else "Ahí no hay una skin de Le Mans Ultimate.")
        self._poner({n: f.read_bytes() for n, f in suyos.items()}, DELANTE, nombre)
