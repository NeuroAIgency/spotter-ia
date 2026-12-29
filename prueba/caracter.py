"""El carácter del ingeniero: cómo está de ánimo, cuánta confianza tiene contigo, cuándo se calla, cuándo te calma y cuándo te lleva la contraria.

Todo sale de lo que pasa en pista y del historial: aquí no se inventa nada, y lo que no se sabe no se dice."""
import collections
import random
import statistics
import time

import ajustes
from memoria import causa_de

DE_SERIE = {"animo": True, "rectas": True, "calmar": True, "discutir": True, "inmersion": False}
DURA = {"alegria": 80, "frustracion": 110, "preocupacion": 100, "tension": 12}   # en cuántos segundos se queda a la mitad
# Lo que le hace cada cosa que pasa: alegría, frustración, preocupación.
LE_AFECTA = {"adelantamiento": (.35, -.25, -.1), "puesto_perdido": (-.2, .35, .05), "mejor_vuelta": (.35, -.2, 0), "record": (.6, -.4, 0), "golpe": (-.3, .15, .65), "contacto": (-.3, .1, .6), "salida_de_pista": (-.2, .15, .4),
             "percance_puestos": (-.1, .3, -.2), "percance_bien": (.2, -.1, -.4), "sancion": (-.3, .6, .1), "gomas_gastadas": (0, 0, .35), "plan_combustible": (0, 0, .2), "plan_gomas": (0, 0, .2), "salida": (.1, -.5, 0),
             "trompo": (-.2, .3, .35), "golpe_tramo": (-.3, .2, .7), "toque": (0, .1, .2), "por_poco": (0, 0, .3), "caida_dura": (0, .1, .35), "caida_mala": (0, .1, .35), "racha": (.4, -.3, -.2), "riesgo_pinchazo": (0, 0, .4), "agresivo": (0, 0, .3), "saltazo": (.25, 0, .1), "derrape": (.3, 0, 0), "motor_roto": (-.6, .6, .4), "pinchazo": (-.3, .4, .5), "temperatura": (0, 0, .5), "nervios": (0, 0, .35), "calmado": (.3, -.2, -.4)}
ERRORES = ("salida_de_pista", "contacto", "golpe", "trompo", "golpe_tramo")
ANIMOS = {"tranquilo": "Tranquilo", "tension": "En tensión", "alegria": "Contento", "frustracion": "Fastidiado", "preocupacion": "Preocupado"}
PARA_LA_IA = {"tension": "estás en tensión: frases más cortas y directas, sin bromas largas", "alegria": "estás contento y se te nota, sin pasarte", "frustracion": "estás fastidiado con cómo va, pero con él, no contra él: nunca le eches la culpa",
              "preocupacion": "estás preocupado por el coche o por él: tranquilo, claro y atento", "tranquilo": "estás tranquilo"}
# Con ese ánimo, a veces dice esto en lugar de lo de siempre.
SEGUN_ANIMO = {
    ("puesto_perdido", "frustracion"): ("Otro que pasa. Venga, se acabó regalar puestos.", "Me está doliendo a mí más que a ti. A por {piloto}."),
    ("puesto_perdido", "alegria"): ("Bah, ese puesto vuelve. Vas {posicion} y con ritmo."),
    ("adelantamiento", "frustracion"): ("¡Eso! Ya era hora. Vas {posicion}.", "¡Por fin! {piloto} detrás. Seguimos."),
    ("adelantamiento", "tension"): ("¡Bien! {posicion}. Sigue así.", "Hecho. {posicion}. Siguiente."),
    ("mejor_vuelta", "frustracion"): ("¿Ves cómo sí? {tiempo}, la mejor de hoy.",),
    ("ultima_vuelta", "tension"): ("Última. Vas {posicion}. Respira, que la tienes.", "Una más. {posicion}. No mires los espejos."),
    ("contacto", "preocupacion"): ("Otra vez no. ¿Estás bien? Mira si el coche va recto.",),
}
SEGUN_ANIMO = {k: v if isinstance(v, tuple) else (v,) for k, v in SEGUN_ANIMO.items()}
# Desde cuántos puntos: nombre y cómo se habla entonces.
CONFIANZA = ((0, "Os estáis conociendo", "aún no hay confianza: cercano, pero explica un poco más y pregunta cómo le gusta trabajar"), (20, "Ya hay confianza", "hay confianza: puedes bromear un poco y dar cosas por sabidas"),
             (80, "Sois un equipo", "sois un equipo: habla de «nosotros», recuerda cosas vividas y no expliques lo básico"), (220, "Uña y carne", "os conocéis de memoria: pocas palabras, sobreentendidos, y puedes ser muy franco"),
             (600, "Toda una vida juntos", "lleváis toda una vida: habla como con un amigo de siempre, con franqueza total"))


def confianza(vueltas, carreras, victorias, dias):
    """Puntos y nivel. Cuenta sobre todo correr carreras juntos, no dar vueltas."""
    puntos = vueltas / 25 + 3 * carreras + 4 * victorias + min(40, dias / 7)
    i = max(k for k, (desde, _, _) in enumerate(CONFIANZA) if puntos >= desde)
    sigue = CONFIANZA[i + 1][0] if i + 1 < len(CONFIANZA) else None
    return {"nivel": i, "nombre": CONFIANZA[i][1], "como": CONFIANZA[i][2], "avance": 1.0 if sigue is None else round((puntos - CONFIANZA[i][0]) / (sigue - CONFIANZA[i][0]), 3)}


class Nervios:
    """Manos y pies más nerviosos que en sus propias vueltas anteriores, o varios fallos seguidos."""

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.vueltas, self.cuenta, self.rato = [], 0, 0.0
        self.errores, self.dicho, self.alterado = [], -1e9, None
        self._giro, self._sentido, self._pico, self._freno, self._gas, self._antes, self._maximo = None, 0, 0.0, None, None, None, 0.0

    def muestra(self, n, giro, ahora):
        """Correcciones de volante, frenazos repetidos y golpes de gas."""
        pasa, self._antes = (ahora - self._antes if self._antes is not None else 0.0), ahora
        if (n.get("SpeedKmh") or 0) < 60 or pasa > 0.5:
            self._giro = None
            return
        self.rato += pasa
        if giro is not None:
            self._maximo = max(self._maximo, abs(giro))
            minimo = 0.05 * self._maximo
            if self._giro is None:
                self._giro = self._pico = giro
            # Un cambio de sentido cuenta cuando se ha movido lo bastante desde el último extremo.
            if (giro - self._pico) * (self._sentido or 1) > 0:
                self._pico = giro
            elif abs(giro - self._pico) > minimo > 0:
                self.cuenta += self._sentido != 0
                self._sentido, self._pico = (1 if giro > self._pico else -1), giro
        freno, gas = n.get("Brake") or 0, n.get("Throttle") or 0
        if freno < 6:
            self._freno = ahora if self._freno == "pisado" else self._freno
        elif freno > 22:
            if isinstance(self._freno, float) and ahora - self._freno < 1.2:
                self.cuenta += 3   # ha vuelto a frenar nada más soltar
            self._freno = "pisado"
        if gas > 85:
            if isinstance(self._gas, float) and ahora - self._gas < 0.8:
                self.cuenta += 2   # ha levantado y ha vuelto a pisar de golpe
            self._gas = "pisado"
        elif gas < 35:
            self._gas = ahora if self._gas == "pisado" else self._gas

    def vuelta(self):
        """Al cruzar la meta. Cuánto más nervioso ha ido que de costumbre: 1 es lo normal."""
        r, self.cuenta, rato, self.rato = self.cuenta, 0, self.rato, 0.0
        if rato < 25:
            return None
        esta, antes = r / rato, self.vueltas[-6:]
        self.vueltas = (self.vueltas + [esta])[-8:]
        return esta / statistics.median(antes) if len(antes) >= 3 and statistics.median(antes) > 0.02 else None

    def error(self, ahora):
        self.errores = [t for t in self.errores if ahora - t < 200] + [ahora]


class Caracter:
    def __init__(self, archivo, sql):
        self.archivo, self.sql = archivo, sql
        guardado = ajustes.leer_json(archivo, {}, dict)
        self.a = {k: guardado[k] if isinstance(guardado.get(k), bool) else v for k, v in DE_SERIE.items()}
        self.nivel = guardado.get("nivel") if isinstance(guardado.get("nivel"), int) else None
        self.siente, self._hora = dict.fromkeys(DURA, 0.0), None
        self.nervios, self.debate, self._cache = Nervios(), None, (0.0, None)
        self._sesion, self._hechas, self._sucia = None, None, False

    def poner(self, d):
        self.a.update({k: d[k] for k in DE_SERIE if isinstance(d.get(k), bool)})
        self._guardar()

    def _guardar(self):
        ajustes.guardar_json(self.archivo, {**self.a, "nivel": self.nivel})

    # --- el ánimo ---------------------------------------------------------------------------
    def pasa(self, tipo, ahora):
        for cual, cuanto in zip(("alegria", "frustracion", "preocupacion"), LE_AFECTA.get(tipo, (0, 0, 0))):
            self.siente[cual] = min(1.0, max(0.0, self.siente[cual] + cuanto))
        if tipo in ERRORES:
            self.nervios.error(ahora)
            self._sucia = True

    def _enfriar(self, ahora, tension):
        pasa, self._hora = (min(5.0, ahora - self._hora) if self._hora is not None else 0.0), ahora
        for k, dura in DURA.items():
            self.siente[k] *= 0.5 ** (pasa / dura)
        # La tensión no la dan los sucesos sino cómo está la carrera: se acerca a la que toca.
        self.siente["tension"] += (tension - self.siente["tension"]) * (1 - 0.5 ** (pasa / DURA["tension"]))

    @staticmethod
    def tension(lector, en_carrera):
        """De 0 a 1: el final cerca, alguien pegado y un buen puesto en juego."""
        n = (lector.datos or {}).get("NewData") or {}
        if not en_carrera or lector.rally:
            return 0.0
        queda, hechas = lector.distancia_restante(), n.get("CompletedLaps") or 0
        parte = hechas / (hechas + queda) if queda and hechas else 0.0
        _, delante, detras = lector.vecinos()
        cerca = [abs(o["RelativeGapToPlayer"]) for o in (delante, detras) if o and o.get("RelativeGapToPlayer") is not None]
        return min(1.0, 0.45 * parte ** 2 + (0.35 if cerca and min(cerca) < 1 else 0) + (0.15 if 0 < (n.get("Position") or 0) <= 3 else 0) + (0.2 if queda and queda <= 1 and hechas else 0))

    def como_esta(self):
        cual = max(self.siente, key=self.siente.get)
        return cual if self.a["animo"] and self.siente[cual] >= 0.3 else "tranquilo"

    def voz(self):
        """(velocidad, tono): se nota, pero poco. Una voz que cambia mucho suena a otra persona."""
        if not self.a["animo"]:
            return 1.0, 1.0
        s = self.siente
        return round(1 + 0.08 * s["tension"] + 0.04 * s["alegria"] - 0.05 * s["preocupacion"], 3), round(1 + 0.025 * s["alegria"] + 0.01 * s["tension"] - 0.015 * s["frustracion"], 3)

    def otra_frase(self, tipo, azar=random):
        """La que le sale según está, algunas veces."""
        opciones = SEGUN_ANIMO.get((tipo, self.como_esta()))
        return azar.choice(opciones) if opciones and azar.random() < 0.6 else None

    # --- cada lectura ------------------------------------------------------------------------
    def seguir(self, lector, ahora, en_carrera, vuelta_nueva):
        """Devuelve lo que haya que decir por los nervios: [{tipo, datos}]."""
        g = lector.datos or {}
        n = g.get("NewData") or {}
        if not lector.jugando() or g.get("GamePaused") or g.get("GameReplay") or g.get("GameInMenu"):
            self._hora = None
            self.estropear_debate()   # con la carrera en pausa, el reloj ya no sirve para comparar
            return []
        sesion = (g.get("GameName"), g.get("SessionId"), n.get("CarModel"), lector.rally)
        if sesion != self._sesion:
            self._sesion, self.debate, self._sucia = sesion, None, False
            self.nervios.reiniciar()
        self._enfriar(ahora, self.tension(lector, en_carrera))
        r, x = [], self.nervios
        if n.get("IsInPitLane") or n.get("IsInPit"):
            x.cuenta, x.rato = 0, 0.0
            return []
        x.muestra(n, lector.giro, ahora)
        cuanto = x.vuelta() if vuelta_nueva else None
        porque = "errores" if len([t for t in x.errores if ahora - t < 180]) >= 2 else "manos" if cuanto and cuanto > 1.5 else ""
        if porque and self.a["calmar"] and not lector.rally and ahora - x.dicho > 300 and (not x.errores or ahora - x.errores[-1] > 8):
            x.dicho, x.alterado, x.errores = ahora, 0, []
            r.append({"tipo": "nervios", "datos": {}})
        elif vuelta_nueva and x.alterado is not None:
            # Dos vueltas limpias después: ya está otra vez en su sitio.
            x.alterado = 0 if self._sucia or cuanto and cuanto > 1.3 else x.alterado + 1
            if x.alterado >= 2:
                x.alterado = None
                r.append({"tipo": "calmado", "datos": {}})
        if vuelta_nueva:
            self._sucia = False
        for s in r:
            self.pasa(s["tipo"], ahora)
        return r

    def mal_momento(self, lector, curvas, mejor, pos):
        """Por qué no es momento de hablarle: "curva", "pelea" o ""."""
        if not self.a["rectas"] or not lector.jugando():
            return ""
        n = lector.datos["NewData"]
        if lector.rally or n.get("IsInPitLane") or n.get("IsInPit") or (n.get("SpeedKmh") or 0) < 40:
            return ""
        if (n.get("Brake") or 0) > 10:
            return "curva"
        if curvas and mejor is not None and pos is not None:
            puntos = len(mejor.t) - 1
            ahora = mejor.t[int(pos * puntos)]
            for c in curvas:
                # Desde un segundo y medio antes de la curva, que es cuando se está buscando la frenada, hasta que sale de ella.
                if c["inicio"] <= pos <= c["fin"] or c["inicio"] > pos and mejor.t[int(c["inicio"] * puntos)] - ahora < 1.5:
                    return "curva"
        if "race" in (n.get("SessionTypeName") or "").lower():
            _, delante, detras = lector.vecinos()
            if any(o and o.get("RelativeGapToPlayer") is not None and abs(o["RelativeGapToPlayer"]) < 0.7 for o in (delante, detras)):
                return "pelea"
        return ""

    # --- llevar la contraria --------------------------------------------------------------------
    def opinar(self, elegido, mio, ahora):
        """Cuando el piloto escoge otro plan. elegido y mio: planes con su tiempo estimado hasta el final."""
        self.debate = None
        if not self.a["discutir"] or not elegido or not mio or elegido is mio:
            return ""
        mas = elegido["tiempo"] - mio["tiempo"]
        self.debate = {"desde": ahora, "suyo": elegido["tiempo"], "mio": mio["tiempo"], "limpia": True}
        como = f"Yo pararía en la {mio['paradas'][0]['vuelta']}" if mio["paradas"] else "Yo no pararía"
        cuanto = f"{abs(mas):.0f} segundos" if abs(mas) >= 1.5 else "un segundo"
        if mas > 0.7:
            return f"No lo veo. {como}: con lo tuyo me salen {cuanto} más. Pero mandas tú, vamos con tu plan." if mas >= 1.5 else f"{como}, pero por un segundo no vamos a discutir. Vamos con tu plan."
        if mas < -0.7:
            return "Pues tienes razón: el tuyo sale mejor que el mío. Vamos con ese."
        return "Por tiempo es casi lo mismo. Vamos con el tuyo."

    def objecion(self, deseo, plan):
        """Si lo que pide para la parada no cuadra con las cuentas. Se hace igual."""
        if not self.a["discutir"] or not plan or not plan.get("hay_que_parar"):
            return ""
        litros, hace_falta = deseo.get("litros"), plan.get("repostar") or 0
        if litros is not None and plan.get("motivo") == "combustible" and plan.get("paradas_minimas", 1) == 1 and litros < hace_falta - max(2, 0.07 * hace_falta):
            return f"Ojo, con eso no llegamos: a mí me salen {hace_falta}. Mandas tú, pero piénsalo."
        if deseo.get("gomas") == "ninguna" and str(plan.get("neumaticos") or "").startswith("cambiar"):
            return "Yo cambiaría las gomas: con estas no llegamos bien al final. Tú decides."
        return ""

    def estropear_debate(self):
        """Tras un golpe o una sanción ya no se sabe qué plan era mejor."""
        if self.debate:
            self.debate["limpia"] = False

    def veredicto(self, ahora):
        """En la meta: si acertó él, se reconoce."""
        d, self.debate = self.debate, None
        if not d or not d["limpia"] or abs(d["suyo"] - d["mio"]) < 3:
            return ""
        real = ahora - d["desde"]
        if d["suyo"] > d["mio"] and real <= d["mio"]:
            return "Y una cosa: con las paradas tenías razón tú y yo no. Me lo apunto."
        if d["suyo"] > d["mio"] and real >= d["suyo"]:
            return "Con las paradas nos hemos dejado unos segundos. La próxima lo hablamos antes."
        return ""

    # --- lo que sabe de él --------------------------------------------------------------------------
    def relacion(self):
        t = self.sql("SELECT COUNT(*) v, MIN(hora) h FROM vueltas")[0]
        c = self.sql("SELECT COUNT(*) n, SUM(puesto=1) g FROM sesiones WHERE acabada=1")[0]
        return {**confianza(t["v"], c["n"], c["g"] or 0, (time.time() - t["h"]) / 86400 if t["h"] else 0), "vueltas": t["v"], "carreras": c["n"], "victorias": c["g"] or 0, "desde": t["h"]}

    def subir_de_nivel(self):
        """Una frase la primera vez que hay más confianza que la última que se dijo."""
        r = self.relacion()
        if self.nivel is None or r["nivel"] < self.nivel or r["nivel"] == self.nivel:
            if self.nivel != r["nivel"]:
                self.nivel = r["nivel"]
                self._guardar()
            return ""
        self.nivel = r["nivel"]
        self._guardar()
        return {1: "Oye, que ya empezamos a conocernos. Me gusta cómo trabajas.", 2: f"{r['vueltas']} vueltas juntos. Esto ya es un equipo.", 3: "A estas alturas ya sé lo que vas a hacer antes que tú.", 4: "¿Te das cuenta de la de carreras que llevamos? No te cambiaría por nadie."}.get(r["nivel"], "")

    def maneras(self):
        """Lo que hace siempre, esté donde esté: de las últimas visitas a todos los circuitos."""
        if time.monotonic() - self._cache[0] < 30 and self._cache[1] is not None:
            return self._cache[1]
        filas = self.sql("SELECT c.*, s.circuito FROM curvas c JOIN sesiones s ON s.id=c.sesion WHERE c.sesion IN (SELECT DISTINCT sesion FROM curvas ORDER BY sesion DESC LIMIT 25)")
        pesos, sitios, total, entrada = collections.Counter(), collections.defaultdict(set), 0.0, 0.0
        vueltas = trompos = 0
        for f in filas:
            trompos += f["trompos"]
            if f["vueltas"] < 2:
                continue
            media = {k: f[k] / f["vueltas"] for k in ("segundos", "tarde", "antes", "lento", "entrada")}
            vueltas = max(vueltas, f["vueltas"])
            if media["segundos"] < 0.05:
                continue
            total += media["segundos"]
            entrada += min(media["segundos"], max(0, media["entrada"]))
            causa = causa_de(media)
            if causa:
                pesos[causa[0]] += media["segundos"]
                sitios[causa[0]].add(f["circuito"])
        r = []
        nombres = {"tarde": "Tardas en volver al gas a la salida", "antes": "Frenas antes de lo que podrías", "lento": "Pasas las curvas más despacio de lo que podrías", "pasado": "Entras pasado y luego lo pagas a la salida"}
        for causa, peso in pesos.most_common(2):
            if total > 0.5 and peso / total >= 0.25:
                n = len(sitios[causa])
                r.append({"que": nombres[causa], "cuanto": f"{round(100 * peso / total)} % de lo que pierdes" + (f", en {n} circuitos distintos" if n > 1 else "")})
        if total > 0.5 and not 0.3 < entrada / total < 0.7:
            r.append({"que": "Pierdes sobre todo al entrar" if entrada / total >= 0.7 else "Pierdes sobre todo al salir", "cuanto": f"{round(100 * max(entrada, total - entrada) / total)} % del tiempo que se te va"})
        total_vueltas = self.sql("SELECT COUNT(*) n FROM vueltas WHERE sesion IN (SELECT DISTINCT sesion FROM curvas ORDER BY sesion DESC LIMIT 25)")[0]["n"]
        if trompos >= 4 and total_vueltas:
            r.append({"que": "Te sales de vez en cuando", "cuanto": f"una vez cada {max(1, round(total_vueltas / trompos))} vueltas"})
        self._cache = (time.monotonic(), r)
        return r

    def fuertes(self, perfil):
        return [f["nombre"] for f in sorted((f for f in perfil["facetas"] if f["nota"] is not None and f["nota"] >= 75), key=lambda f: -f["nota"])[:2]]

    def ultimos(self):
        return [dict(f) for f in self.sql("SELECT hora, circuito, coche, puesto, coches, salida FROM sesiones WHERE acabada=1 AND puesto IS NOT NULL ORDER BY id DESC LIMIT 5")]

    def para_la_ia(self, perfil):
        r = {"como_estas_tu_ahora": PARA_LA_IA[self.como_esta()]} if self.a["animo"] else {}
        rel = self.relacion()
        if rel["vueltas"]:
            r["confianza_con_el_piloto"] = rel["como"]
        if maneras := self.maneras():
            r["lo_que_hace_siempre"] = [f"{m['que']}: {m['cuanto']}" for m in maneras]
        if fuertes := self.fuertes(perfil):
            r["lo_que_se_le_da_bien"] = fuertes
        if ultimos := self.ultimos():
            r["sus_ultimas_carreras"] = [f"{u['circuito']}: {u['puesto']} de {u['coches']}" for u in ultimos]
        return r

    def estado(self, perfil):
        cual = self.como_esta()
        return {**self.a, "esta": cual, "esta_nombre": ANIMOS[cual], "siente": {k: round(v, 2) for k, v in self.siente.items()}, "relacion": self.relacion(), "maneras": self.maneras(), "fuertes": self.fuertes(perfil), "ultimos": self.ultimos()}


DISCUTIR = """
OPINIÓN. Tienes criterio propio. Si te discute una decisión de estrategia, defiéndela con los datos que la sostienen, en una frase. Si da una razón que no habías
tenido en cuenta, o los datos se la dan, reconócelo sin rodeos («ahí tienes razón») y cambia. No le des la razón por quedar bien ni te enroques. La última palabra es suya.
"""
