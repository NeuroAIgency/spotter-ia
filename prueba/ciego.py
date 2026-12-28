"""Prueba a ciegas: el reglaje que lleva contra el que se propone, sin que sepa cuál tiene puesto. Así no manda el efecto placebo.

Son cuatro tandas en dos parejas, cada una en un orden al azar: con las gomas y el asfalto cambiando, probar primero siempre el mismo haría trampa.
Al final se comparan los tiempos y lo que ha notado, y si la diferencia cabe en lo que varían sus vueltas, se dice que no la hay."""
import math
import random
import re
import statistics
import time

import ajustes

TANDAS = 4
VUELTAS = (3, 4, 5)
NOTAS = {"uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "um": 1, "dois": 2, "três": 3, "quatro": 4, "cinco": 5, "un": 1, "deux": 2, "trois": 3,
         "quatre": 4, "cinq": 5, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "eins": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5}
EN_PRUEBA = "Estamos en una prueba a ciegas. Acábala o cancélala antes de tocar el reglaje."
SIN_CAMBIOS = "El juego no ha aceptado los cambios."   # lo que contesta la app cuando ya llevaba ese reglaje: aquí es lo normal


def nota_de(texto):
    """La nota que dice de viva voz, del 1 al 5. None si no hay una sola."""
    vistas = {int(p) if p.isdigit() else NOTAS[p] for p in re.findall(r"\w+", str(texto).lower()) if p in NOTAS or p in "12345" and len(p) == 1}
    return vistas.pop() if len(vistas) == 1 else None


class Ciego:
    def __init__(self, archivo, reglaje, azar=random):
        self.archivo, self.reglaje, self.azar = archivo, reglaje, azar
        self.p = ajustes.leer_json(archivo, None, (dict, type(None)))
        self.orden = None      # lo mandado al juego y aún sin contestar

    @property
    def activa(self):
        return bool(self.p) and self.p["fase"] != "fin"

    def _guardar(self):
        if self.p:
            ajustes.guardar_json(self.archivo, self.p)
        else:
            self.archivo.unlink(missing_ok=True)

    # --- los pasos ---------------------------------------------------------------------------
    def empezar(self, vueltas=3):
        r = self.reglaje
        propuesta, coche = r.propuesta, r.coche()
        if self.activa:
            return EN_PRUEBA
        if not propuesta or not propuesta["aplicable"]:
            return "Primero necesito un cambio que probar. Pulsa «¿Qué le toco?» y vuelve."
        if not coche or (coche["coche"], coche["pista"]) != (propuesta["coche"], propuesta["pista"]):
            return "No veo el juego. Tiene que estar abierto y con la app Spotter IA."
        if coche.get("impuesto"):
            return "Esta sesión no deja cambiar el reglaje."
        parejas = [self.azar.sample("AB", 2) for _ in range(TANDAS // 2)]
        self.p = {"fase": "boxes", "tanda": 0, "orden": [x for pareja in parejas for x in pareja], "vueltas": vueltas if vueltas in VUELTAS else VUELTAS[0], "tiempos": [[] for _ in range(TANDAS)], "notas": [None] * TANDAS,
                  "coche": coche["coche"], "pista": coche["pista"], "detalle": propuesta["detalle"], "hora": time.time(),
                  "A": [{"name": c["name"], "value": c["antes"]} for c in propuesta["cambios"]], "B": [{"name": c["name"], "value": c["value"]} for c in propuesta["cambios"]]}
        self._guardar()
        self._poner(self.p["orden"][0])
        return "Empezamos la prueba a ciegas. Entra en boxes y abre el menú de reglajes, que lo pongo yo. No mires los números."

    def _poner(self, cual, motivo="ciego"):
        self.orden = {"id": f"{time.time():.3f}", "coche": self.p["coche"], "pista": self.p["pista"], "motivo": motivo, "ciego": True, "cambios": self.p[cual]}
        self.reglaje.mandar_a_ciegas(self.orden)

    def seguir(self):
        """Mira si el juego ya ha puesto el reglaje. Devuelve lo que hay que decir, o None."""
        if not self.orden and self.p and self.p["fase"] in ("boxes", "volviendo"):
            # El programa se había cerrado a medias.
            self._poner("A", "volver") if self.p["fase"] == "volviendo" else self._poner(self.p["orden"][self.p["tanda"]])
        if not self.orden:
            return None
        r = (self.reglaje.app() or {}).get("respuesta") or {}
        if r.get("id") != self.orden["id"]:
            return None
        orden, self.orden = self.orden, None
        self.reglaje.quitar_orden()
        if r.get("error") and r["error"] != SIN_CAMBIOS:
            self.p = None
            self._guardar()
            return f"He tenido que parar la prueba: {r['error']}"
        if orden["motivo"] == "volver":
            self.p = None
            self._guardar()
            return "Prueba cancelada. Llevas el reglaje que tenías."
        if orden["motivo"] == "quedarse":
            return "Hecho. Ya lo llevas puesto."
        self.p["fase"] = "rodando"
        self._guardar()
        return f"Listo. Sal y da {self.p['vueltas']} vueltas limpias."

    def vuelta(self, tiempo):
        """Una vuelta limpia. Devuelve lo que hay que decir, o None."""
        if not self.p or self.p["fase"] != "rodando":
            return None
        suyas = self.p["tiempos"][self.p["tanda"]]
        suyas.append(round(tiempo, 3))
        if len(suyas) >= self.p["vueltas"]:
            self.p["fase"] = "nota"
        self._guardar()
        return "Vale, con eso basta. Del 1 al 5, ¿cómo lo has notado?" if self.p["fase"] == "nota" else None

    def puntuar(self, nota):
        if not self.p or self.p["fase"] != "nota" or nota not in (1, 2, 3, 4, 5):
            return "Ahora no toca poner nota."
        self.p["notas"][self.p["tanda"]] = nota
        if self.p["tanda"] + 1 < TANDAS:
            self.p.update(tanda=self.p["tanda"] + 1, fase="boxes")
            self._guardar()
            self._poner(self.p["orden"][self.p["tanda"]])
            return f"Apuntado. Vuelve a boxes y abre el menú de reglajes: vamos con la tanda {self.p['tanda'] + 1} de {TANDAS}."
        self.p["fase"] = "fin"
        self.p["resultado"] = self.resultado()
        self._guardar()
        return "Se acabó la prueba. " + self.p["resultado"]["frase"]

    def cancelar(self):
        if not self.activa:
            return "No hay ninguna prueba en marcha."
        self.p["fase"] = "volviendo"
        self._guardar()
        self._poner("A", "volver")
        return "Cancelada. Entra en boxes y abre el menú de reglajes, y te dejo el que llevabas."

    def quedarse(self, cual):
        if not self.p or self.p["fase"] != "fin" or cual not in ("A", "B"):
            return "Acaba antes la prueba."
        self._poner(cual, "quedarse")
        self.p["elegido"], self.reglaje.propuesta = cual, None
        self._guardar()
        return "Entra en boxes y abre el menú de reglajes, que lo pongo yo."

    def olvidar(self):
        if self.p and self.p["fase"] == "fin":
            self.p = None
            self._guardar()

    # --- las cuentas -------------------------------------------------------------------------------
    def resultado(self):
        por = {}
        for cual in "AB":
            tandas = [i for i, x in enumerate(self.p["orden"]) if x == cual]
            tiempos = [t for i in tandas for t in self.p["tiempos"][i]]
            por[cual] = {"tiempos": tiempos, "media": statistics.mean(tiempos), "mejor": min(tiempos), "nota": statistics.mean(self.p["notas"][i] for i in tandas),
                         "varia": statistics.stdev(tiempos)}
        a, b = por["A"], por["B"]
        # Cada pareja se compara consigo misma: si la pista va a más, afecta a las dos por igual.
        medias = [statistics.mean(t) for t in self.p["tiempos"]]
        difs = [medias[i + self.p["orden"][i:i + 2].index("B")] - medias[i + self.p["orden"][i:i + 2].index("A")] for i in range(0, TANDAS, 2)]
        dif = statistics.mean(difs)
        ruido = math.sqrt(a["varia"] ** 2 / len(a["tiempos"]) + b["varia"] ** 2 / len(b["tiempos"]))
        claro = abs(dif) > max(0.05, 2.7 * ruido) and all(d * dif > 0 for d in difs)
        gusta = b["nota"] - a["nota"]
        s = f"{abs(dif):.2f}".replace(".", ",")
        if not claro:
            frase = f"No hay una diferencia clara: {s} segundos por vuelta, y tus tiempos ya varían más que eso."
            if abs(gusta) >= 1:
                frase += f" Aun así, te sentiste mejor con el {'nuevo' if gusta > 0 else 'de antes'}."
        else:
            frase = f"El {'nuevo' if dif < 0 else 'de antes'} es {s} segundos más rápido por vuelta"
            frase += "." if abs(gusta) < 0.5 else ", y también es el que mejor notaste." if (gusta > 0) == (dif < 0) else ". Pero el que mejor notaste es el otro: ahí te engañaba la sensación."
        return {"dif": round(dif, 3), "claro": claro, "ruido": round(ruido, 3), "frase": frase, **{c: {k: round(v, 3) if isinstance(v, float) else v for k, v in por[c].items()} for c in "AB"}}

    def estado(self, escribir):
        p = self.p
        if not p:
            return {"fase": "nada"}
        # Mientras dura, ni una pista de cuál lleva: ni el orden, ni los tiempos de otras tandas.
        e = {"fase": p["fase"], "tanda": p["tanda"] + 1, "tandas": TANDAS, "vueltas": p["vueltas"], "llevas": len(p["tiempos"][p["tanda"]]), "detalle": p["detalle"], "esperando": self.orden is not None}
        if p["fase"] == "fin":
            r = p["resultado"]
            e.update(frase=r["frase"], elegido=p.get("elegido"), orden=p["orden"], notas=p["notas"], tiempos=p["tiempos"],
                     lados={c: {"media": escribir(r[c]["media"]), "mejor": escribir(r[c]["mejor"]), "nota": r[c]["nota"], "tiempos": r[c]["tiempos"]} for c in "AB"})
        return e
