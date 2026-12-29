"""Los reglajes de Assetto Corsa Competizione y de Le Mans Ultimate. Cada juego tiene su camino, pero los dos hablan igual que garaje.py:
cuentan el coche con sus ajustes y sus límites, y ponen lo que se les encarga.

ACC guarda cada reglaje en un archivo: los del piloto no se tocan, lo nuestro va en «Spotter IA». Le Mans Ultimate deja leer y cambiar el que lleva el
coche en el garaje, por la misma dirección local que su menú de boxes: se cambia de uno en uno y se comprueba que lo ha aceptado."""
import json
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import acrally
import ajustes
import equipo
import lmu

NUESTRO = "Spotter IA"
RUEDAS = ("LF", "RF", "LR", "RR")
clics = lambda n: "1 clic" if abs(n) == 1 else f"{abs(n)} clics"


class Garaje:
    """Lo común: quién está al volante, dónde, y lo que hay encargado."""
    juego = nombre_juego = ""
    juegos = ()
    cierra = "Lo pongo en cuanto pueda."

    def __init__(self):
        self.cerrojo = threading.RLock()
        self.activo, self.coche_, self.pista = False, "", ""
        self.pendiente, self.respuesta, self.fallo = None, None, ""

    def ver(self, datos):
        juego = ((datos or {}).get("GameName") or "").lower()
        if juego:
            self.activo = juego in self.juegos
        n = (datos or {}).get("NewData") if self.activo and (datos or {}).get("GameRunning") else None
        self._mirar(n)

    def _mirar(self, n):
        if n and n.get("CarModel"):
            self.coche_, self.pista = n["CarModel"], n.get("TrackName") or self.pista

    def coche_fijo(self):
        return self.coche()

    def encargar(self, orden, de):
        with self.cerrojo:
            self.pendiente, self.respuesta = {**orden, "de": de}, None

    def olvidar(self):
        with self.cerrojo:
            self.pendiente = None

    def seguir(self):
        with self.cerrojo:
            orden = self.pendiente
            if not orden or not self._puede():
                return
            self.pendiente = None
        try:
            self.respuesta = {"id": orden["id"], "hechos": self._poner(orden)}
        except ValueError as e:
            self.respuesta = {"id": orden["id"], "error": str(e)}
        except OSError as e:
            print("Reglaje:", repr(e))
            self.respuesta = {"id": orden["id"], "error": f"No he podido escribir el reglaje de {self.nombre_juego}. Pon los cambios a mano."}

    def lista(self):
        return []

    def elegir(self, nombre):
        raise ValueError("Ese reglaje ya no está en el juego.")

    def _puede(self):
        return True


# --- Assetto Corsa Competizione -----------------------------------------------------------------
LIMITES_ACC = json.loads(Path(__file__).with_name("acc_limites.json").read_text(encoding="utf-8"))   # sacados de miles de reglajes de verdad: lo que cada coche admite
_B, _M, _A, _D = ("basicSetup",), ("advancedSetup", "mechanicalBalance"), ("advancedSetup", "aeroBalance"), ("advancedSetup", "dampers")
# (nombre en el taller, dónde está, etiqueta). Por rueda y sueltos.
POR_RUEDA = (("PRESSURE", (*_B, "tyres", "tyrePressure")), ("CAMBER", (*_B, "alignment", "camber")), ("TOE_OUT", (*_B, "alignment", "toe")), ("SPRING_RATE", (*_M, "wheelRate")), ("DAMP_BUMP", (*_D, "bumpSlow")),
             ("DAMP_REBOUND", (*_D, "reboundSlow")), ("DAMP_FAST_BUMP", (*_D, "bumpFast")), ("DAMP_FAST_REBOUND", (*_D, "reboundFast")))
SUELTOS = (("ARB_FRONT", (*_M, "aRBFront"), None, ""), ("ARB_REAR", (*_M, "aRBRear"), None, ""), ("FRONT_BIAS", (*_M, "brakeBias"), None, ""), ("WING_1", (*_A, "splitter"), None, "Splitter"), ("WING_2", (*_A, "rearWing"), None, "Rear wing"),
           ("ROD_LENGTH_LF", (*_A, "rideHeight"), 0, ""), ("ROD_LENGTH_LR", (*_A, "rideHeight"), 2, ""), ("DIFF_PRELOAD", ("advancedSetup", "drivetrain", "preload"), None, ""))
LEJOS_DEL_CERO = 1000   # la caída se cuenta en clics desde la más negativa: así el taller ve que es negativa


def _dentro(d, camino):
    for k in camino:
        d = d[k]
    return d


def leer_acc(archivo):
    """(datos, cómo está escrito). El juego los guarda en UTF-8 o en UTF-16, según la versión."""
    crudo = Path(archivo).read_bytes()
    if len(crudo) > 200_000:
        raise ValueError("Ese reglaje no lo entiendo.")
    como = "utf-16" if crudo[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-16-le" if crudo[1:2] == b"\0" else "utf-8-sig" if crudo[:3] == b"\xef\xbb\xbf" else "utf-8"
    try:
        d = json.loads(crudo.decode(como))
        for _, camino in POR_RUEDA:
            if len(_dentro(d, camino)) != 4:
                raise KeyError
        for _, camino, i, _ in SUELTOS:
            v = _dentro(d, camino)
            float(v if i is None else v[i])
        return d, como
    except (ValueError, KeyError, TypeError, IndexError):
        raise ValueError("Ese reglaje no lo entiendo.") from None


class Acc(Garaje):
    juego, nombre_juego = "AssettoCorsaCompetizione", "Assetto Corsa Competizione"
    juegos = ("assettocorsacompetizione", "acc")

    def __init__(self, datos, raiz=None):
        super().__init__()
        self._raiz, self.eleccion = raiz, Path(datos) / "acc_reglaje.json"
        self.id_coche = self.id_pista = ""
        self._leido = {}

    @property
    def raiz(self):
        return self._raiz or equipo.documentos() / "Assetto Corsa Competizione" / "Setups"

    def _mirar(self, n):
        super()._mirar(n)
        if n and n.get("CarModel"):
            self.id_coche, self.id_pista = n.get("CarId") or n["CarModel"], n.get("TrackId") or n.get("TrackCode") or n.get("TrackName") or self.id_pista

    @staticmethod
    def _parecida(base, nombre):
        """La carpeta que se llama así, sin mirar mayúsculas, guiones ni espacios."""
        s = acrally.simple(nombre)
        return next((c for c in base.iterdir() if c.is_dir() and s and acrally.simple(c.name) == s), None) if base.is_dir() else None

    @property
    def carpeta(self):
        suya = self._parecida(self.raiz, self.id_coche)
        return suya and self._parecida(suya, self.id_pista)

    def _archivos(self):
        """Los de este circuito y, si no hay, los del mismo coche en otros."""
        try:
            aqui = self.carpeta
            suyos = list(aqui.glob("*.json")) if aqui else []
            if not suyos:
                coche = self._parecida(self.raiz, self.id_coche)
                suyos = list(coche.glob("*/*.json")) if coche else []
            return sorted(suyos, key=lambda a: -a.stat().st_mtime)
        except OSError:
            return []

    def _clave(self):
        return f"{acrally.simple(self.id_coche)}|{acrally.simple(self.id_pista)}"

    @staticmethod
    def _nombre(a):
        return a.stem

    def _elegido(self):
        todos = self._archivos()
        quiere = ajustes.leer_json(self.eleccion, {}, dict).get(self._clave())
        return next((a for a in todos if self._nombre(a) == quiere), None) or next(iter(todos), None)

    def elegir(self, nombre):
        if not any(self._nombre(a) == nombre for a in self._archivos()):
            raise ValueError("Ese reglaje ya no está en el juego.")
        self._recordar(nombre)

    def _recordar(self, nombre):
        ajustes.guardar_json(self.eleccion, {**ajustes.leer_json(self.eleccion, {}, dict), self._clave(): nombre})

    def en_ajustes(self, d):
        limites, salida = LIMITES_ACC.get(d.get("carName") or "", {}), []

        def mete(nombre, valor, clave, etiqueta="", rueda=None):
            lim = limites.get(clave)
            if lim is None or not isinstance(valor, int):
                return
            mas = -LEJOS_DEL_CERO if nombre.startswith("CAMBER") else 0
            ver = (lambda v: f"{20.3 + 0.1 * v:.1f}".replace(".", ",") + " psi") if nombre.startswith("PRESSURE") else (lambda v, m=mas: f"clic {int(v - m)}")
            salida.append({"name": nombre, "label": etiqueta or nombre, "value": valor + mas, "min": min(lim[0], valor) + mas, "max": max(lim[1], valor) + mas, "step": 1, "readOnly": False, "ver": ver,
                           **({"mult": 0.1, "units": "°"} if mas else {"mult": 0.2, "units": "%"} if nombre == "FRONT_BIAS" else {"mult": 1, "units": ""})})   # lo que vale un clic, para no pasarse
        for familia, camino in POR_RUEDA:
            for i, r in enumerate(RUEDAS):
                mete(f"{familia}_{r}", _dentro(d, camino)[i], f"{familia}_{'F' if i < 2 else 'R'}")
        for nombre, camino, i, etiqueta in SUELTOS:
            v = _dentro(d, camino)
            mete(nombre, v if i is None else v[i], nombre, etiqueta)
        return salida

    def coche(self):
        with self.cerrojo:
            a = self._elegido() if self.activo else None
            if not a:
                self.fallo = ""
                return None
            try:
                marca = (str(a), a.stat().st_mtime_ns)
                if self._leido.get("marca") != marca:
                    self._leido = {"marca": marca, "datos": leer_acc(a)}
                d, _ = self._leido["datos"]
                self.fallo = ""
            except (OSError, ValueError) as e:
                self.fallo = str(e) if isinstance(e, ValueError) else ""
                return None
            return {"coche": d.get("carName") or self.id_coche, "nombre": self.coche_, "pista": self.id_pista, "ajustes": self.en_ajustes(d), "editable": True, "impuesto": False, "rally": self._nombre(a), "respuesta": self.respuesta}

    def falta(self):
        if self.fallo:
            return self.fallo
        if not self.id_coche:
            return "Sal a pista con ese coche, que sepa cuál es."
        return "Aún no hay ningún reglaje guardado de este coche. Guarda uno en el juego, aunque sea el de serie con otro nombre, y parto de él."

    def _poner(self, orden):
        origen = next((a for a in self._archivos() if self._nombre(a) == orden["de"]), None)
        if not origen:
            raise ValueError("Ya no encuentro el reglaje del que partía. Pídeme otro.")
        d, como = leer_acc(origen)
        ahora, hechos = {x["name"]: x for x in self.en_ajustes(d)}, []
        sitios = {f"{f}_{r}": (c, i) for f, c in POR_RUEDA for i, r in enumerate(RUEDAS)}
        sitios.update({n: (c, i) for n, c, i, _ in SUELTOS})
        for c in orden["cambios"]:
            x = ahora.get(c["name"])
            if not x:
                continue
            valor = int(max(x["min"], min(x["max"], round(c["value"]))))
            crudo = valor + (LEJOS_DEL_CERO if c["name"].startswith("CAMBER") else 0)
            camino, i = sitios[c["name"]]
            if i is None:
                _dentro(d, camino[:-1])[camino[-1]] = crudo
            else:
                _dentro(d, camino)[i] = crudo
            hechos.append({"name": c["name"], "antes": x["value"], "ahora": valor})
        if not hechos:
            raise ValueError("Ese reglaje ya no tiene los ajustes que iba a cambiar. Pídeme otro.")
        carpeta = self.carpeta
        if not carpeta:
            coche = self._parecida(self.raiz, self.id_coche) or origen.parent.parent
            carpeta = coche / re.sub(r'[\\/:*?"<>|]', "_", self.id_pista)
            carpeta.mkdir(parents=True, exist_ok=True)
        destino = carpeta / (NUESTRO + ".json")
        temporal = destino.with_suffix(".nuevo")
        temporal.write_bytes(json.dumps(d, ensure_ascii=False, indent="\t").encode(como))
        temporal.replace(destino)
        self._recordar(NUESTRO)
        return hechos

    hecho = f"Hecho. Está guardado como {NUESTRO}. Cárgalo en el menú de reglajes, da tres vueltas y me cuentas."
    deshecho = f"Ya está como antes, y guardado como {NUESTRO}. Cárgalo en el juego."
    poniendo = "Lo estoy guardando."

    def estado(self):
        if not self.activo:
            return None
        e = self._elegido()
        return {"lista": [{"nombre": self._nombre(a), "hora": a.stat().st_mtime, "tramo": a.parent.name, "superficies": []} for a in self._archivos()[:60]], "elegido": self._nombre(e) if e else "", "coche": self.coche_, "falta": "" if e else self.falta(), "abierto": False,
                "pendiente": bool(self.pendiente), "frase": "Assetto Corsa Competizione: dime cuál llevas puesto y parto de él. El nuevo se guarda como Spotter IA, y lo cargas en el juego."}


# --- Le Mans Ultimate ---------------------------------------------------------------------------
EN_LMU = {"VM_FRONT_ANTISWAY": ("ARB_FRONT", ""), "VM_REAR_ANTISWAY": ("ARB_REAR", ""), "VM_FRONT_WING": ("WING_1", "Front wing"), "VM_REAR_WING": ("WING_2", "Rear wing"), "VM_BRAKE_BALANCE": ("FRONT_BIAS", ""), "VM_BRAKE_PRESSURE": ("BRAKE_POWER_MULT", ""),
          "VM_DIFF_PRELOAD": ("DIFF_PRELOAD", ""), "VM_DIFF_POWER": ("DIFF_POWER", ""), "VM_DIFF_COAST": ("DIFF_COAST", "")}
EN_LMU_RUEDA = {"PRESSURE": "PRESSURE", "CAMBER": "CAMBER", "SPRING": "SPRING_RATE", "RIDEHEIGHT": "ROD_LENGTH", "SLOWBUMP": "DAMP_BUMP", "SLOWREBOUND": "DAMP_REBOUND", "FASTBUMP": "DAMP_FAST_BUMP", "FASTREBOUND": "DAMP_FAST_REBOUND"}
LADO_LMU = {"FL": "LF", "FR": "RF", "RL": "LR", "RR": "RR"}
NO_SE_TOCA = re.compile(r"^\s*(n/?a|non-adjustable|fixed|standard|detached)\s*$", re.I)


def _cifra(texto):
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(texto))
    return float(m[0].replace(",", ".")) if m else None


DE_DURO_A_BLANDO = re.compile(r"\s*[BR]\s*\d")   # «B10», «R8»: clics desde lo más duro. El juego sube el clic y baja el número, pero endurece igual


class Lmu(Garaje):
    juego, nombre_juego = "LMU", "Le Mans Ultimate"
    juegos = lmu.JUEGOS
    BASE = "http://127.0.0.1:6397/rest/garage/"
    CADA = 10       # segundos entre lecturas: al juego no le gusta que le pregunten a cada momento
    cierra = "Entra en el garaje, que lo pongo yo."
    hecho = "Hecho. Está puesto en el coche. Da tres vueltas y me cuentas. Si te gusta, guárdalo en el juego."
    deshecho = "Ya está como antes."
    poniendo = "Lo estoy poniendo."

    def __init__(self, base=None):
        super().__init__()
        self.base, self._ultima, self._leido, self._crudo = base or self.BASE, -99.0, None, {}
        self._parado = None

    def _pedir(self, ruta, cuerpo=None):
        peticion = urllib.request.Request(self.base + ruta, method="GET" if cuerpo is None else "POST", headers={"Content-Type": "application/json"}, data=None if cuerpo is None else json.dumps(cuerpo).encode("utf-8"))
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(peticion, timeout=3) as r:
            texto = r.read(2_000_000)
        return json.loads(texto) if texto.strip() else None

    def _mirar(self, n):
        antes = (self.coche_, self.pista)
        super()._mirar(n)
        if (self.coche_, self.pista) != antes:
            self._leido, self._ultima = None, -99.0
        quieto = bool(n and n.get("IsInPit") and (n.get("SpeedKmh") or 0) < 1)
        self._parado = (self._parado or time.monotonic()) if quieto else None

    def _puede(self):
        """En el garaje y ya un rato: mientras carga el coche, mejor no preguntarle nada."""
        return self._parado is not None and time.monotonic() - self._parado > 5

    def _leer(self):
        d = self._pedir("getPlayerGarageData")
        if not isinstance(d, dict):
            raise ValueError("raro")
        salida, crudo = [], {}
        for clave, x in d.items():
            m = re.fullmatch(r"WM_([A-Z]+)-W_(FL|FR|RL|RR)", clave)
            nombre, etiqueta = EN_LMU.get(clave) or ((f"{EN_LMU_RUEDA[m[1]]}_{LADO_LMU[m[2]]}", "") if m and m[1] in EN_LMU_RUEDA else (None, ""))
            if not nombre or not isinstance(x, dict) or x.get("available") is False:
                continue
            valor, bajo, cuantos, texto = x.get("value"), x.get("minValue") or 0, x.get("maxValue"), str(x.get("stringValue") or "").strip()
            if type(valor) is not int or type(bajo) is not int or type(cuantos) is not int or cuantos - bajo < 2 or not bajo <= valor < cuantos or NO_SE_TOCA.match(texto) and valor == 0 and cuantos <= 2:
                continue
            # El reparto de frenada lo cuenta por detrás: subir el clic es menos freno delante.
            # «maxValue» es cuántos clics hay: el último es uno menos.
            alto, reves, mas = cuantos - 1, clave == "VM_BRAKE_BALANCE", -LEJOS_DEL_CERO if nombre.startswith("CAMBER") else 0
            hacia = (lambda v, a=alto, b=bajo, r=reves, m=mas: int(a + b - (v - m)) if r else int(v - m))
            propio = (alto + bajo - valor if reves else valor) + mas
            ver = (lambda v, p=propio, t=texto: t if v == p else f"{clics(v - p)} {'más' if v > p else 'menos'}")
            salida.append({"name": nombre, "label": etiqueta or nombre, "value": propio, "min": bajo + mas, "max": alto + mas, "step": 1, "mult": 1, "units": "", "readOnly": False, "ver": ver})
            crudo[nombre] = (clave, hacia, texto)
        return salida, crudo

    def coche(self, ya=False):
        with self.cerrojo:
            if not self.activo:
                return None
            if self._puede() and (ya or time.monotonic() - self._ultima > self.CADA):
                self._ultima = time.monotonic()
                try:
                    self._leido, self._crudo = self._leer()
                except (OSError, ValueError, urllib.error.URLError):
                    pass   # el juego está cargando, o esta versión no lo da
            if not self._leido:
                return None
            return {"coche": acrally.simple(self.coche_), "nombre": self.coche_, "pista": self.pista, "ajustes": self._leido, "editable": self._puede(), "impuesto": False, "rally": "el que llevas", "respuesta": self.respuesta}

    def coche_fijo(self):
        return self.coche()

    def falta(self):
        return "Entra en el garaje con ese coche y espera unos segundos, que pueda ver su reglaje."

    def _poner(self, orden):
        """De uno en uno, y mirando después si lo ha aceptado. Si alguno no, se deja todo como estaba."""
        self._leido, self._crudo = self._leer()
        ahora, puestos = {x["name"]: x for x in self._leido}, []
        cambios = [(ahora[c["name"]], int(max(ahora[c["name"]]["min"], min(ahora[c["name"]]["max"], round(c["value"]))))) for c in orden["cambios"] if c["name"] in ahora]
        if not cambios:
            raise ValueError("Ese reglaje ya no tiene los ajustes que iba a cambiar. Pídeme otro.")
        manda = lambda nombre, valor: (self._pedir(self._crudo[nombre][0], {"value": self._crudo[nombre][1](valor)}), time.sleep(0.15))
        try:
            for x, valor in cambios:
                manda(x["name"], valor)
                puestos.append((x, valor))
            time.sleep(0.4)
            nuevos, crudo = self._leer()
        except (OSError, ValueError):
            self._volver(puestos, manda)
            raise ValueError("Le Mans Ultimate no me deja cambiar el reglaje. Ponlo tú: tienes los cambios en pantalla.") from None
        tiene = {x["name"]: x["value"] for x in nuevos}
        # Además del clic, se mira que lo que enseña el juego vaya hacia donde tiene que ir.
        torcido = [x["name"] for x, v in cambios if tiene.get(x["name"]) != v or not self._bien(x["name"], x["value"], v, self._crudo[x["name"]][2], crudo[x["name"]][2])]
        if torcido:
            print("Reglaje de LMU, no ha aceptado:", torcido)
            self._volver(puestos, manda)
            raise ValueError("Le Mans Ultimate no ha aceptado todos los cambios, así que lo he dejado como estaba. Ponlo tú: los tienes en pantalla.")
        self._leido, self._crudo = nuevos, crudo
        return [{"name": x["name"], "antes": x["value"], "ahora": v} for x, v in cambios]

    @staticmethod
    def _bien(nombre, antes, ahora, texto_antes, texto_ahora):
        a, b = _cifra(texto_antes), _cifra(texto_ahora)
        if DE_DURO_A_BLANDO.match(str(texto_ahora)):
            return True
        if a is None or b is None or a == b or ahora == antes:
            return True
        # En el reparto, el juego enseña primero lo de delante.
        return (b > a) == (ahora > antes)

    def _volver(self, puestos, manda):
        for x, _ in puestos:
            try:
                manda(x["name"], x["value"])
            except (OSError, ValueError):
                print("Reglaje de LMU: no he podido dejar como estaba", x["name"])

    def estado(self):
        if not self.activo:
            return None
        c = self.coche()
        return {"lista": [], "elegido": "", "coche": self.coche_, "falta": "" if c else self.falta(), "abierto": True, "pendiente": bool(self.pendiente),
                "frase": "Conectado con Le Mans Ultimate. Listo para cambiar." if self._puede() else "Conectado con Le Mans Ultimate. Para aplicar, entra en el garaje."}
