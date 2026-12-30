"""El tiempo que hace: si llueve, cuánto, cómo está la pista y si lleva las gomas que tocan.

Cada juego lo cuenta a su manera y en su sitio, o no lo cuenta. Lo que el juego no da lo puede decir el piloto por radio, y vale hasta que diga otra cosa."""
import re
import time

_S = "LMUNativeTelemetry.scoring.scoringInfo."
_LMU = {"lluvia": (_S + "mRaining", "Scoring.mScoringInfo.mRaining", "Data.mRaining"), "mojado": (_S + "mAvgPathWetness", "Scoring.mScoringInfo.mAvgPathWetness", "Data.mAvgPathWetness"), "nubes": (_S + "mDarkCloud", "Data.mDarkCloud")}
# Qué se le pide a cada juego, y dónde está. Varios sitios: el primero que conteste.
PIDE = {
    "lmu": _LMU, "lemansultimate": _LMU, "rfactor2": {k: tuple(x for x in v if not x.startswith("LMU")) for k, v in _LMU.items()},
    "assettocorsacompetizione": {"lluvia": "Graphics.rainIntensity", "mojado": "Graphics.trackGripStatus", "en10": "Graphics.rainIntensityIn10min", "en30": "Graphics.rainIntensityIn30min", "gomas": ("Graphics.RainTyres", "Graphics.rainTyres")},
    "iracing": {"lluvia": "Telemetry.Precipitation", "mojado": "Telemetry.TrackWetness"},
    "automobilista2": {"lluvia": "mRainDensity"},
}
CADA = 0.6                     # segundos entre un dato y el siguiente: el tiempo no cambia en un parpadeo
# De lo que manda cada uno a una escala de 0 a 1. Los de Competizione llegan como número o con su nombre.
ACC_LLUVIA = {"no_rain": 0.0, "drizzle": 0.1, "light_rain": 0.28, "medium_rain": 0.5, "heavy_rain": 0.75, "thunderstorm": 1.0}
ACC_PISTA = {"green": 0.0, "fast": 0.0, "optimum": 0.0, "greasy": 0.12, "damp": 0.3, "wet": 0.6, "flooded": 0.95}
IRACING_PISTA = (None, 0.0, 0.04, 0.12, 0.28, 0.5, 0.75, 1.0)
LLUEVE = ((0.03, ""), (0.25, "floja"), (0.6, "moderada"), (9, "fuerte"))
PISTA = ((0.06, "seca"), (0.25, "húmeda"), (0.6, "mojada"), (9, "muy mojada"))
FIRME = 5.0                    # segundos que tiene que durar algo para darlo por cierto
DESCANSO = 60.0                # entre un aviso y otro
DE_AGUA = re.compile(r"wet|rain|lluvia|pioggia|regen|pluie|inter|^w[hs]?$", re.I)
# Lo que cuenta el piloto cuando el juego no lo cuenta.
DICE_QUE_SI = re.compile(r"\b(est[aá] lloviendo|llueve|ha empezado a llover|empieza a llover|va(?:mos)? (?:con|en) (?:lluvia|agua|mojado)|(?:es|est[aá]) (?:en )?mojad[oa]|carrera en (?:agua|mojado|lluvia)|it'?s raining|track is wet|est[aá] a chover|il pleut|sta piovendo|es regnet)\b", re.I)
DICE_QUE_NO = re.compile(r"\b(ha (?:dejado|parado) de llover|ya no llueve|no (?:est[aá] )?llov?(?:iendo|er|ueve)|no llueve|(?:pista|est[aá]) (?:ya )?sec[ao]|carrera en seco|stopped raining|track is dry|parou de chover|il ne pleut plus|non piove pi[uù]|regnet nicht mehr)\b", re.I)


def _nivel(x, pasos):
    return next(nombre for tope, nombre in pasos if x < tope)


def _de_acc(valor, tabla):
    if isinstance(valor, str):
        return tabla.get(re.sub(r"^ACC_", "", valor.strip(), flags=re.I).lower())
    return list(tabla.values())[int(valor)] if isinstance(valor, (int, float)) and not isinstance(valor, bool) and 0 <= valor < len(tabla) else None


class Clima:
    def __init__(self):
        self.reiniciar(None)

    def reiniciar(self, sesion):
        self.sesion, self.valores, self._turno, self._pedido = sesion, {}, 0, -1e9
        self.dicho = None                 # lo que ha contado el piloto: True si llueve, False si no
        self._estado, self._candidato, self._desde = None, None, 0.0
        self._avisos, self._mojada_desde = {}, None

    # --- lo que llega del juego ---------------------------------------------------------------
    def siguiente(self, juego, ahora=None):
        """(nombre, dónde está) de lo que toca pedir ahora, o None. Uno cada vez, para no retrasar lo demás."""
        ahora = time.monotonic() if ahora is None else ahora
        pide = PIDE.get((juego or "").lower())
        if not pide or ahora - self._pedido < (CADA if self._turno >= len(pide) else 0.05):
            return None
        self._pedido, nombre = ahora, list(pide)[self._turno % len(pide)]
        self._turno += 1
        return nombre, pide[nombre]

    def recibir(self, juego, nombre, valor):
        juego = (juego or "").lower()
        if juego == "assettocorsacompetizione":
            valor = _de_acc(valor, ACC_PISTA if nombre == "mojado" else ACC_LLUVIA) if nombre != "gomas" else valor
        elif juego == "iracing" and nombre == "mojado":
            valor = IRACING_PISTA[int(valor)] if isinstance(valor, (int, float)) and 0 <= valor < 8 else None
        if isinstance(valor, bool) or isinstance(valor, (int, float)) and valor == valor:
            self.valores[nombre] = valor if nombre == "gomas" else max(0.0, min(1.0, float(valor)))

    def de_la_app(self, datos):
        """Assetto Corsa: lo cuenta nuestra app del juego, si tiene Custom Shaders Patch."""
        t = (datos or {}).get("tiempo")
        if isinstance(t, dict):
            for nombre, clave in (("lluvia", "lluvia"), ("mojado", "mojado")):
                if isinstance(t.get(clave), (int, float)):
                    self.valores[nombre] = max(0.0, min(1.0, float(t[clave])))

    # --- cómo está la cosa ----------------------------------------------------------------------
    @property
    def lo_da(self):
        return "lluvia" in self.valores or "mojado" in self.valores

    @property
    def lluvia(self):
        """De 0 a 1, o None si no se sabe."""
        if "lluvia" in self.valores:
            return self.valores["lluvia"]
        return None if self.dicho is None else 0.4 if self.dicho else 0.0

    def mojado(self, ahora=None):
        """Lo mojada que está la pista. Si el juego solo da la lluvia, se supone: llueve desde hace un rato, está mojada."""
        if "mojado" in self.valores:
            return self.valores["mojado"]
        if self.dicho is not None and "lluvia" not in self.valores:
            return 0.4 if self.dicho else 0.0
        if self.lluvia is None:
            return None
        ahora = time.monotonic() if ahora is None else ahora
        return min(0.6, self.lluvia) if self._mojada_desde is not None and ahora - self._mojada_desde > 60 else 0.1 if self.lluvia >= 0.03 else 0.0

    @property
    def mojada(self):
        """Si se conduce en mojado: con esto no se compara con las vueltas en seco."""
        return bool(self._estado and self._estado[1] in ("mojada", "muy mojada"))

    def gomas_de_agua(self, n):
        """True, False o None si no se sabe."""
        if "gomas" in self.valores:
            return bool(self.valores["gomas"])
        nombre = str(n.get("FrontTyreCompound") or "").strip()
        return bool(DE_AGUA.search(nombre)) if nombre else None

    def escuchar(self, texto):
        """Si el piloto cuenta el tiempo que hace. Devuelve si ha dicho algo de eso."""
        no, si = DICE_QUE_NO.search(texto or ""), DICE_QUE_SI.search(texto or "")
        if not no and not si or "?" in (texto or ""):
            return False
        self.dicho = not no
        if not self.lo_da:
            self._estado = self._candidato = ("moderada", "mojada") if self.dicho else ("", "seca")
        return True

    # --- cada lectura ------------------------------------------------------------------------------
    def seguir(self, lector, ahora):
        """Lo que acaba de cambiar: [{tipo, datos}]. Solo si dura, y sin repetirse."""
        g = lector.datos or {}
        n = g.get("NewData") or {}
        if g.get("SessionId") != self.sesion:
            dicho = self.dicho
            self.reiniciar(g.get("SessionId"))
            self.dicho = dicho if self.sesion is not None else None
        if self.lluvia is None and "mojado" not in self.valores:
            return []
        llueve = self.lluvia or 0.0
        self._mojada_desde = (self._mojada_desde if self._mojada_desde is not None else ahora) if llueve >= 0.03 else None
        ve = (_nivel(llueve, LLUEVE), _nivel(self.mojado(ahora) or 0.0, PISTA))
        if ve != self._candidato:
            self._candidato, self._desde = ve, ahora
        if self._estado is None and "mojado" not in self.valores and ahora - self._desde < 3:   # la lluvia ha llegado antes que la pista
            return []
        if ahora - self._desde < FIRME and self._estado is not None or ve == self._estado and not self._pendiente(n):
            return []
        antes, self._estado = self._estado, ve
        return self._sucesos(antes, ve, n, ahora)

    def _pendiente(self, n):
        """Si hay que mirar las gomas aunque el tiempo no haya cambiado."""
        g = self.gomas_de_agua(n)
        return g is not None and not (n.get("IsInPitLane") or n.get("IsInPit")) and (g is False and self._estado[1] in ("mojada", "muy mojada") or g and self._estado == ("", "seca"))

    def _sucesos(self, antes, ve, n, ahora):
        orden = [x[1] for x in LLUEVE]
        que = []
        if antes is None:
            if ve != ("", "seca"):
                que.append(("tiempo_de_agua", {"pista": ve[1]}))
        elif ve[0] and not antes[0]:
            que.append(("empieza_a_llover", {}))
        elif orden.index(ve[0]) > orden.index(antes[0]) and ve[0] == "fuerte":
            que.append(("arrecia", {}))
        elif antes[0] and not ve[0]:
            que.append(("deja_de_llover", {}))
        elif not ve[0] and antes[1] in ("mojada", "muy mojada") and ve[1] in ("húmeda", "seca"):
            que.append(("se_seca", {}))
        gomas = self.gomas_de_agua(n)
        if not que and gomas is not None and not (n.get("IsInPitLane") or n.get("IsInPit")):
            if gomas is False and ve[1] in ("mojada", "muy mojada"):
                que.append(("gomas_de_seco", {}))
            elif gomas and ve == ("", "seca"):
                que.append(("gomas_de_agua", {}))
        r = []
        for tipo, datos in que:
            # Lo de las gomas, una vez por juego de gomas: ya lo sabe.
            clave = (tipo, n.get("FrontTyreCompound")) if tipo.startswith("gomas") else tipo
            if ahora - self._avisos.get(clave, -1e9) >= (3600 if tipo.startswith("gomas") else DESCANSO):
                self._avisos[clave] = ahora
                r.append({"tipo": tipo, "datos": datos})
        return r

    # --- para contarlo ---------------------------------------------------------------------------------
    def para_la_ia(self, n):
        if self._estado is None:
            return None
        llueve, pista = self._estado
        r = {"llueve": llueve or "no", "pista": pista}
        gomas = self.gomas_de_agua(n)
        if gomas is not None:
            r["gomas_de_lluvia"] = "puestas" if gomas else "no las lleva"
        for clave, nombre in (("en10", "lluvia_en_10_minutos"), ("en30", "lluvia_en_30_minutos")):
            if clave in self.valores:
                r[nombre] = _nivel(self.valores[clave], LLUEVE) or "nada"
        if "mojado" not in self.valores:
            r["nota"] = "lo ha dicho el piloto: el juego no lo da" if "lluvia" not in self.valores else "el juego da la lluvia, pero no lo mojada que está la pista: es una suposición"
        if pista != "seca" or llueve:
            r["ten_en_cuenta"] = "En mojado se frena antes y más suave, se evitan los pianos y las pinturas, y la trazada buena se va fuera de la goma. No lo compares con tiempos en seco ni le pidas ritmo de seco."
        return r

    def pantalla(self):
        """Para la telemetría: {lluvia, mojado, nivel, pista}, o None."""
        if self._estado is None:
            return None
        m = self.mojado()
        return {"lluvia": round(100 * (self.lluvia or 0)), "mojado": None if m is None else round(100 * m), "llueve": self._estado[0], "pista": self._estado[1]}
