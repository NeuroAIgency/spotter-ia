"""La caja negra: los últimos minutos de telemetría y de radio, siempre en memoria. Al disco solo van cuando pasa algo o cuando se piden.

El vídeo no lo graba el programa: si el piloto tiene puesto un grabador para los clips, se le pide que guarde a la vez y se busca el archivo."""
import collections
import gzip
import json
import math
import re
import threading
import time
from pathlib import Path

import ajustes

MINUTOS = (2, 5, 10)
COLETA = 15          # segundos que se siguen apuntando después de lo que ha pasado
DESCANSO = 40        # entre una caja automática y otra
CABEN = 25           # las automáticas más viejas se van borrando; las pedidas a mano, no
COLUMNAS = ("t", "vuelta", "pos", "puesto", "v", "marcha", "rpm", "gas", "freno", "volante", "lateral", "gasolina", "goma", "dano", "izq", "der", "delante", "detras", "boxes")
MOTIVOS = {"golpe": "Golpe con daños", "contacto": "Golpe", "salida_de_pista": "Salida de pista", "a_mano": "Guardada por ti"}
ORDINAL = {1: "primera", 2: "segunda", 3: "tercera", 4: "cuarta", 5: "quinta", 6: "sexta", 7: "séptima", 8: "octava"}
LINEA = re.compile(r"^(Tú|Ingeniero|Spotter)(?: \([\d.,]+ s\))?: (.+)$", re.S)
LO_PIDE = re.compile(r"\b(caja negra|black box|caixa[- ]preta|bo[iî]te noire|scatola nera|blackbox)\b", re.I)


def lo_pide(texto):
    return bool(LO_PIDE.search(texto or ""))


def _marcha(x):
    x = str(x or "N").strip().upper()
    return -1 if x == "R" else int(x) if x.isdigit() else 0


def _n(x, cifras=1):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, cifras) if math.isfinite(x) else None


class Caja:
    def __init__(self, carpeta, video=None, hora=time.time):
        """video: función que pide al grabador que guarde y devuelve si se le ha podido pedir."""
        self.carpeta, self._video, self._hora = Path(carpeta), video, hora
        g = ajustes.leer_json(self.carpeta / "ajustes.json", {}, dict)
        self.ajuste = {"minutos": g.get("minutos") if g.get("minutos") in MINUTOS else 5, "sola": g.get("sola") is not False, "video": g.get("video") is not False}
        self._muestras, self._sucesos = collections.deque(), collections.deque(maxlen=600)
        self._sesion, self._vecinos = None, (None, None)
        self._pendiente, self._ultima, self._ahora = None, -1e9, 0.0
        self.cerrojo, self._lista = threading.Lock(), None

    def poner(self, datos):
        if datos.get("minutos") in MINUTOS:
            self.ajuste["minutos"] = datos["minutos"]
        for k in ("sola", "video"):
            if k in datos:
                self.ajuste[k] = bool(datos[k])
        self.carpeta.mkdir(parents=True, exist_ok=True)
        ajustes.guardar_json(self.carpeta / "ajustes.json", self.ajuste)

    # --- mientras corre --------------------------------------------------------------------
    def apuntar(self, lector, ahora):
        """En cada lectura. Tiene que ser barato: son veinte por segundo."""
        self._ahora = ahora
        g = lector.datos or {}
        if lector.jugando() and not (g.get("GamePaused") or g.get("GameReplay") or g.get("GameInMenu")):
            n = g["NewData"]
            sesion = (g.get("SessionId"), g.get("GameName"), n.get("CarModel"), n.get("TrackName"), n.get("TrackConfig"))
            if sesion != self._sesion:
                self._sesion = sesion
                self._muestras.clear()
                self._sucesos.clear()
                self._pendiente = None
            vecinos = lector.vecinos()[1:] if lector.rivales else (None, None)
            huecos = [_n(abs(o["RelativeGapToPlayer"]), 2) if o and o.get("RelativeGapToPlayer") is not None else None for o in vecinos]
            nombres = tuple(o.get("Name") if o else None for o in vecinos)
            for lado, antes, quien in zip(("Delante", "Detrás"), self._vecinos, nombres):
                if quien and quien != antes:
                    self._sucesos.append((ahora, "vecino", f"{lado}: {quien}"))
            self._vecinos = nombres
            gomas = [n.get("TyreWear" + r) or 0 for r in ("FrontLeft", "FrontRight", "RearLeft", "RearRight")]
            self._muestras.append((ahora, n.get("CurrentLap") or 0, _n(n.get("TrackPositionPercent"), 4), n.get("Position") or 0, _n(n.get("SpeedKmh")) or 0, _marcha(n.get("Gear")), round(n.get("Rpms") or 0),
                                   round(n.get("Throttle") or 0), round(n.get("Brake") or 0), _n(lector.giro, 3) if getattr(lector, "giro", None) is not None else None, _n(n.get("AccelerationSway"), 2),
                                   _n(n.get("Fuel"), 2), round(min(gomas)) if all(gomas) else None, _n(max((n.get(f"CarDamage{i}") or 0 for i in range(1, 6)), default=0)), int((n.get("SpotterCarLeft") or 0) > 0),
                                   int((n.get("SpotterCarRight") or 0) > 0), huecos[0], huecos[1], int(bool(n.get("IsInPitLane") or n.get("IsInPit")))))
            limite = ahora - self.ajuste["minutos"] * 60
            while self._muestras and self._muestras[0][0] < limite:
                self._muestras.popleft()
        if self._pendiente and ahora >= self._pendiente["fin"]:
            p, self._pendiente = self._pendiente, None
            self._cerrar(p)

    def linea(self, texto, ahora=None):
        """Cada línea del registro. Lo que se ha dicho por radio, y también los avisos del propio programa."""
        m = LINEA.match(texto)
        self._sucesos.append((time.monotonic() if ahora is None else ahora, m[1] if m else "programa", (m[2] if m else texto)[:400]))

    def suceso(self, tipo, ahora, cuando=None):
        """Algo que merece una caja por sí solo. cuando: el instante exacto, si se sabe."""
        if tipo not in MOTIVOS or tipo == "a_mano" or not self.ajuste["sola"] or self._pendiente or ahora - self._ultima < DESCANSO:
            return
        self._pendiente = {"motivo": tipo, "momento": ahora if cuando is None or ahora - cuando > 3 else cuando, "fin": ahora + COLETA}

    def guardar(self, ahora=None):
        """A mano, con lo que haya hasta ahora mismo. Devuelve si había algo."""
        if len(self._muestras) < 20:
            return False
        ahora = self._ahora if ahora is None else ahora
        self._pendiente = None
        self._cerrar({"motivo": "a_mano", "momento": ahora})
        return True

    def _cerrar(self, p):
        muestras, sucesos, sesion = list(self._muestras), list(self._sucesos), self._sesion
        if len(muestras) < 20:
            return
        if p["motivo"] != "a_mano" and any(m[-1] for m in muestras if 0 <= m[0] - p["momento"] < 2):
            return   # al volver a boxes con el menú, el coche se para de golpe: no es un choque
        self._ultima = p["momento"]
        pedido = bool(self.ajuste["video"] and self._video and self._video())
        threading.Thread(target=self._escribir, args=(p, muestras, sucesos, sesion, self._hora(), pedido), daemon=True).start()

    def _escribir(self, p, muestras, sucesos, sesion, hora, pedido):
        try:
            t0, momento = muestras[0][0], p["momento"]
            _, juego, coche, circuito, variante = sesion
            datos = {"hora": hora, "motivo": p["motivo"], "juego": juego, "coche": coche, "circuito": " ".join(x for x in (circuito, variante) if x), "momento": round(momento - t0, 2), "dura": round(muestras[-1][0] - t0, 1),
                     "columnas": COLUMNAS, "datos": {c: [round(m[i] - t0, 2) if i == 0 else m[i] for m in muestras] for i, c in enumerate(COLUMNAS)},
                     "sucesos": [[round(t - t0, 2), quien, texto] for t, quien, texto in sucesos if t >= t0 - 1], "que_paso": que_paso(muestras, sucesos, momento) if p["motivo"] != "a_mano" else ""}
            with self.cerrojo:
                self.carpeta.mkdir(parents=True, exist_ok=True)
                ident = time.strftime("%Y%m%d_%H%M%S", time.localtime(hora))
                while (self.carpeta / f"{ident}.json.gz").exists():
                    ident += "b"
                temporal = self.carpeta / f"{ident}.tmp"
                with gzip.open(temporal, "wt", encoding="utf-8", compresslevel=5) as f:
                    json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))
                temporal.replace(self.carpeta / f"{ident}.json.gz")
                indice = [{"id": ident, **{k: datos[k] for k in ("hora", "motivo", "juego", "coche", "circuito", "dura", "que_paso")}, "video": "", "pidio_video": pedido}] + self._indice()
                solas = [x for x in indice if x["motivo"] != "a_mano"]
                for vieja in solas[CABEN:]:
                    (self.carpeta / f"{vieja['id']}.json.gz").unlink(missing_ok=True)
                    indice.remove(vieja)
                self._guardar_indice(indice)
            print(f"Caja negra guardada: {MOTIVOS[p['motivo']]}.")
        except OSError as e:
            print("Caja negra: no he podido guardarla.", e)

    # --- las guardadas -----------------------------------------------------------------------------
    def _indice(self):
        if self._lista is None:
            self._lista = [x for x in ajustes.leer_json(self.carpeta / "indice.json", [], list) if (self.carpeta / f"{x.get('id')}.json.gz").is_file()]
        return self._lista

    def _guardar_indice(self, indice):
        self._lista = indice
        ajustes.guardar_json(self.carpeta / "indice.json", indice)

    def con_video(self, desde, ruta):
        """El grabador ha dejado su archivo: se apunta en la caja que lo pidió."""
        with self.cerrojo:
            indice = self._indice()
            for x in indice:
                if x["pidio_video"] and not x["video"] and abs(x["hora"] - desde) < 30:
                    x["video"] = str(ruta)
                    return self._guardar_indice(indice)

    def lista(self):
        return [{**{k: v for k, v in x.items() if k not in ("video", "pidio_video")}, "video": bool(x["video"]), "titulo": MOTIVOS.get(x["motivo"], "")} for x in self._indice()]

    def leer(self, ident):
        x = next((x for x in self._indice() if x["id"] == ident), None)
        if not x:
            return None
        with gzip.open(self.carpeta / f"{x['id']}.json.gz", "rt", encoding="utf-8") as f:
            return {"id": x["id"], "titulo": MOTIVOS.get(x["motivo"], ""), "video": bool(x["video"]), **json.load(f)}

    def ruta_del_video(self, ident):
        return next((x["video"] for x in self._indice() if x["id"] == ident), "")

    def borrar(self, ident):
        with self.cerrojo:
            indice = self._indice()
            if any(x["id"] == ident for x in indice):
                (self.carpeta / f"{ident}.json.gz").unlink(missing_ok=True)
                self._guardar_indice([x for x in indice if x["id"] != ident])

    def csv(self, ident):
        """(nombre del archivo, texto), con punto y coma y coma decimal: así lo abre Excel en español."""
        d = self.leer(ident)
        if not d:
            raise ValueError("Esa caja ya no está.")
        celda = lambda v: "" if v is None else str(v).replace(".", ",")
        filas = [";".join(d["columnas"])] + [";".join(celda(v) for v in f) for f in zip(*(d["datos"][c] for c in d["columnas"]))]
        filas += ["", "segundo;quién;qué"] + [f"{celda(t)};{q};" + x.replace(";", ",").replace("\n", " ") for t, q, x in d["sucesos"]]
        return f"Caja negra {ident}", "\n".join(filas)

    def estado(self):
        seguido = round(self._muestras[-1][0] - self._muestras[0][0]) if len(self._muestras) > 1 else 0
        return {**self.ajuste, "grabando": seguido, "lista": self.lista()}


def que_paso(muestras, sucesos, momento):
    """Dos frases con lo que se ve en los datos justo alrededor, sin suponer de quién fue la culpa."""
    cerca = [m for m in muestras if -1.5 <= m[0] - momento <= 1.0]
    antes = next((m for m in reversed(muestras) if m[0] <= momento - 1.2), cerca[0] if cerca else None)
    if not cerca or not antes:
        return ""
    i = {c: k for k, c in enumerate(COLUMNAS)}
    v = lambda m, c: m[i[c]]
    marcha = {-1: "marcha atrás", 0: "punto muerto"}.get(v(antes, "marcha"), ORDINAL.get(v(antes, "marcha"), "la más larga"))
    texto = f"Ibas a {round(v(antes, 'v'))} por hora, en {marcha}, " + ("a fondo" if v(antes, "gas") >= 95 else "frenando" if v(antes, "freno") > 10 else "sin gas" if v(antes, "gas") < 5 else "a medio gas") + "."
    # El cambio más brusco en un cuarto de segundo.
    peor = max(((b, a) for k, a in enumerate(cerca) for b in cerca[k + 1:k + 6] if b[0] - a[0] <= 0.3), key=lambda x: abs(v(x[0], "v") - v(x[1], "v")), default=None)
    if peor and abs(v(peor[0], "v") - v(peor[1], "v")) >= 15:
        texto += f" La velocidad pasó de {round(v(peor[1], 'v'))} a {round(v(peor[0], 'v'))} en {_coma(peor[0][0] - peor[1][0])} segundos."
    lados = [t for c, t in (("izq", "a la izquierda"), ("der", "a la derecha")) if any(v(m, c) for m in cerca)]
    if lados:
        texto += f" Tenías un coche {' y otro '.join(lados)}."
    nombre = lambda lado: next((q.partition(": ")[2] for t, quien, q in reversed(sucesos) if quien == "vecino" and t <= momento and q.startswith(lado)), "")
    detras = v(antes, "detras")
    if detras is not None and detras <= 1.0 and nombre("Detrás"):
        texto += f" {nombre('Detrás')} iba a {_coma(detras)} segundos por detrás."
    delante = v(antes, "delante")
    if delante is not None and delante <= 1.0 and nombre("Delante"):
        texto += f" {nombre('Delante')} iba a {_coma(delante)} segundos por delante."
    dano = max(v(m, "dano") or 0 for m in cerca) - (v(antes, "dano") or 0)
    return texto + (" El coche sufrió daños." if dano >= 1 else "")


def _coma(x):
    return f"{x:.1f}".replace(".", ",")
