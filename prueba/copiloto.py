"""El copiloto: canta las notas de un tramo que el piloto ya ha hecho.

Los juegos no dan las notas, así que se sacan de su propia pasada: por dónde fue y cuánto giraba. La primera vez que se hace un tramo no hay nada que cantar.
Las notas se pueden corregir a mano, y cambiar cómo se dicen, la voz, la velocidad y con cuánta antelación."""
import copy
import hashlib
import queue
import random
import re
import tempfile
import threading
import time
from pathlib import Path

import numpy as np

import ajustes
import idioma
import ruta
import simbolos

PASO = 4                 # metros entre puntos al buscar las curvas
RADIOS = (16, 30, 50, 80, 125, 210, 420)   # hasta cuántos metros de radio es cada una: horquilla, 1, 2, 3, 4, 5 y 6
JUNTAS = 45              # dos curvas más cerca que esto se cantan de un tirón
MAX_NOTAS = 400
DE_SERIE = {"activo": True, "voz": "", "velocidad": 1.15, "tono": 1.0, "radio": True, "antelacion": 2.5, "orden": "lado", "numeros": "lenta1", "distancias": True, "detalles": True, "rapidas": True, "salida": True, "fallos": False, "competicion": False, "solo_el": True, "palabras": {}, "giro": {}}
# Lo que se dice, en cada idioma. En las palabras de cada grado, la primera es la horquilla y la última la de a fondo.
PALABRAS = {
    "es": {"derecha": "derecha", "izquierda": "izquierda", "horquilla": "horquilla", "abre": "abre", "cierra": "cierra", "larga": "larga", "a": "a", "salto": "salto", "fondo": "a fondo", "cuidado": "ojo", "grados": ("cerradísima", "muy cerrada", "cerrada", "media", "abierta", "rápida")},
    "en": {"derecha": "right", "izquierda": "left", "horquilla": "hairpin", "abre": "opens", "cierra": "tightens", "larga": "long", "a": "into", "salto": "jump", "fondo": "flat", "cuidado": "caution", "grados": ("very tight", "tight", "slow", "medium", "open", "fast")},
    "pt": {"derecha": "direita", "izquierda": "esquerda", "horquilla": "gancho", "abre": "abre", "cierra": "fecha", "larga": "longa", "a": "para", "salto": "salto", "fondo": "a fundo", "cuidado": "cuidado", "grados": ("fechadíssima", "muito fechada", "fechada", "média", "aberta", "rápida")},
    "fr": {"derecha": "droite", "izquierda": "gauche", "horquilla": "épingle", "abre": "ouvre", "cierra": "ferme", "larga": "longue", "a": "pour", "salto": "saut", "fondo": "à fond", "cuidado": "attention", "grados": ("très serrée", "serrée", "lente", "moyenne", "ouverte", "rapide")},
    "it": {"derecha": "destra", "izquierda": "sinistra", "horquilla": "tornante", "abre": "apre", "cierra": "chiude", "larga": "lunga", "a": "per", "salto": "dosso", "fondo": "in pieno", "cuidado": "attenzione", "grados": ("strettissima", "molto stretta", "stretta", "media", "aperta", "veloce")},
    "de": {"derecha": "rechts", "izquierda": "links", "horquilla": "Kehre", "abre": "öffnet", "cierra": "macht zu", "larga": "lang", "a": "in", "salto": "Sprung", "fondo": "voll", "cuidado": "Achtung", "grados": ("sehr eng", "eng", "langsam", "mittel", "offen", "schnell")},
}
PERDON = {"es": "no, perdón", "en": "no, sorry", "pt": "não, desculpa", "fr": "non, pardon", "it": "no, scusa", "de": "nein, Moment"}
A_QUIEN = re.compile(r"^\W*(?:oye|eh|a ver|hey|ei|dis|senti|hör mal)?\W*(?:(ingenier[oa]|engineer|engenheir[oa]|ingénieur|ingegnere|ingenieur|equipo|team)|(copi(?:loto)?|co-?driver|copilote|navigatore|beifahrer))\b", re.I)
CADA = 50                # metros entre velocidades en el ritmo de su pasada
ACELERA, FRENA = 4.0, 8.0   # metros por segundo al cuadrado: lo que gana y pierde un coche de rally, tirando a poco
EDITABLES = ("derecha", "izquierda", "horquilla", "abre", "cierra", "larga", "a", "salto", "fondo", "cuidado")


def para_quien(texto):
    """Si empieza llamando a uno: «ingeniero, ...» o «copi, ...»."""
    m = A_QUIEN.match(texto or "")
    return "" if not m else "ingeniero" if m[1] else "copiloto"


def trocear(texto, tope=90):
    """En frases que quepan entre nota y nota."""
    r = []
    for frase in re.split(r"(?<=[.!?…])\s+", " ".join(str(texto).split())):
        partes = re.split(r"(?<=[,;:])\s+", frase) if len(frase) > tope else [frase]
        for p in partes:
            if r and len(frase) > tope and len(r[-1]) + len(p) < tope and r[-1][-1] in ",;:":
                r[-1] += " " + p
            elif p:
                r.append(p)
    return r


def ritmo_de(vuelta, largo):
    """A cuánto iba, cada cincuenta metros: con eso se sabe cuánto tardará en llegar a cada curva."""
    m = np.arange(0, largo + CADA, CADA) / largo
    return [int(x) for x in np.interp(m, vuelta.crudo["pos"], vuelta.crudo["v"]).round()]


def _suave(x, n):
    n = max(1, int(n) | 1)
    return np.convolve(np.pad(x, n // 2, mode="edge"), np.ones(n) / n, "valid")


def sacar_notas(vuelta, largo, saltos=()):
    """Las curvas de una pasada: dónde empiezan, cuánto cierran y qué hay después. El lado es +1 o -1: cuál es la derecha depende del juego."""
    c = vuelta.crudo
    puntos = max(50, int(largo / PASO))
    s = np.linspace(0, 1, puntos)
    v = np.interp(s, c["pos"], c["v"]) / 3.6
    g = np.interp(s, c["pos"], c["guinada"])
    g = g / 57.29578 if np.percentile(np.abs(c["guinada"]), 95) > 3 else g   # unos juegos dan grados por segundo y otros radianes
    curva = np.where(v > 3, g / np.maximum(v, 3), 0.0)
    if "x" in c:
        # Con coordenadas se mide el dibujo de la carretera, no lo que cruza el coche: en tierra es muy distinto.
        x, z = _suave(np.interp(s, c["pos"], c["x"]), 5), _suave(np.interp(s, c["pos"], c["z"]), 5)
        dx, dz = np.gradient(x), np.gradient(z)
        rumbo = np.unwrap(np.arctan2(dz, dx))
        trazada = np.gradient(_suave(rumbo, 5)) / np.maximum(np.hypot(dx, dz), 0.5)
        # El signo, el de la guiñada: es el mismo dato en los dos casos y el piloto solo tiene que decir una vez cuál es la derecha.
        trazada *= np.sign(np.sum(_suave(curva, 9) * trazada)) or 1
        curva = trazada
    curva = _suave(curva, 5)
    minima, notas, i = 1 / RADIOS[-1], [], 0
    lado = np.where(np.abs(curva) > minima, np.sign(curva), 0)
    while i < puntos:
        if not lado[i]:
            i += 1
            continue
        j = i
        while j + 1 < puntos and (lado[j + 1] == lado[i] or lado[j + 1] == 0 and (lado[j + 2:j + 5] == lado[i]).any()):
            j += 1
        trozo = np.abs(curva[i:j + 1])
        gira = float(np.degrees(trozo.sum() * largo / puntos))
        if gira > 9:
            punta = _suave(trozo, 3).max()
            grado = next((k for k, r in enumerate(RADIOS[:-1]) if 1 / punta <= r), 6)
            if grado == 0 and gira < 95:
                grado = 1   # muy cerrada, pero no da la vuelta: no es una horquilla
            tercio = max(1, len(trozo) // 3)
            entra, sale = trozo[:tercio].mean(), trozo[-tercio:].mean()
            metros = (j - i) * largo / puntos
            notas.append({"m": round(float(s[i] * largo)), "fin": round(float(s[j] * largo)), "lado": int(lado[i]), "grado": grado, "radio": round(float(1 / punta)), "abre": bool(entra > 1.55 * sale and metros > 35), "cierra": bool(sale > 1.45 * entra and metros > 35),
                          "larga": bool(metros > 70 and gira > 55 and grado > 1), "fondo": bool(grado >= 5 and np.interp(s[i:j + 1], c["pos"], c["gas"]).min() > 85)})
        i = j + 1
    for m in saltos:
        if 0 < m < largo and not any(n.get("salto") and abs(n["m"] - m) < 40 for n in notas):
            notas.append({"m": round(m), "fin": round(m), "salto": True})
    notas.sort(key=lambda n: n["m"])
    return notas[:MAX_NOTAS]


class Copiloto:
    def __init__(self, carpeta, hacer_voz, sonar):
        """hacer_voz(texto, ajuste, destino): deja el sonido en un archivo. sonar(onda, frecuencia, texto): lo reproduce y espera a que acabe."""
        self.carpeta, self.hacer_voz, self.sonar = Path(carpeta), hacer_voz, sonar
        guardado = ajustes.leer_json(self.carpeta / "ajustes.json", {}, dict)
        self.ajuste = {**copy.deepcopy(DE_SERIE), **self._valido(guardado)}
        self.cerrojo = threading.Lock()
        self.clave, self.ficha, self.frases = None, None, []
        self.emisora = lambda: ""   # si cambia el sonido de la radio, hay que grabar otra vez
        self.mudo = self.ha_cantado = False   # mudo: en el ejercicio de memoria. ha_cantado: si ha dicho algo en esta pasada
        self.sonidos, self.pedidas, self.cola = {}, queue.PriorityQueue(), queue.Queue(maxsize=4)
        self._de_prueba = False
        self.dictando, self._ultima, self._fallan = False, None, 0   # dictando: el piloto va diciendo las notas
        self.simbolos = simbolos.limpiar(ajustes.leer_json(self.carpeta / "simbolos.json", {}, dict))
        self.toca = threading.Event()   # hay una nota esperando: quien esté hablando, que acabe
        self.revisar = None             # revisar(onda, frecuencia, texto): si una nota se oye como es. Solo hace falta con las voces de actores
        self.con_actor = lambda: False
        self._cortado, self._reanuda, self._quieto, self._tope, self._ancla = False, False, None, 0.0, 0.0
        self._orden, self._siguiente, self._intento, self._metros, self._hablando_hasta, self._generacion = 0, 0, None, 0.0, 0.0, 0
        threading.Thread(target=self._fabricar, daemon=True).start()
        threading.Thread(target=self._cantar, daemon=True).start()

    # --- ajustes ------------------------------------------------------------------------
    @staticmethod
    def _valido(d):
        r = {k: bool(d[k]) for k in ("activo", "radio", "distancias", "detalles", "rapidas", "salida", "fallos", "competicion", "solo_el") if k in d}
        for k, a, b in (("velocidad", 0.8, 1.5), ("tono", 0.8, 1.25), ("antelacion", 1.0, 7.0)):
            if isinstance(d.get(k), (int, float)) and not isinstance(d[k], bool):
                r[k] = round(min(b, max(a, float(d[k]))), 2)
        if d.get("orden") in ("lado", "numero"):
            r["orden"] = d["orden"]
        if d.get("numeros") in ("lenta1", "rapida1", "palabras"):
            r["numeros"] = d["numeros"]
        if isinstance(d.get("voz"), str):
            r["voz"] = d["voz"][:60]
        if isinstance(d.get("palabras"), dict):
            r["palabras"] = {k: " ".join(str(d["palabras"][k]).split())[:24] for k in EDITABLES if str(d["palabras"].get(k) or "").strip()}
        if isinstance(d.get("giro"), dict):
            r["giro"] = {str(k)[:60]: x for k, x in d["giro"].items() if x in (1, -1)}
        return r

    def poner(self, datos):
        with self.cerrojo:
            self.ajuste.update(self._valido(datos))
            self.carpeta.mkdir(parents=True, exist_ok=True)
            ajustes.guardar_json(self.carpeta / "ajustes.json", self.ajuste)
        self._rehacer()

    def giro_de(self, juego):
        """Qué signo es la derecha en ese juego. None si aún no lo ha dicho el piloto: sin saberlo no se canta nada."""
        return 1 if self._de_prueba and self.clave and juego == self.clave[0] else self.ajuste["giro"].get(juego or "")

    # --- las notas de cada tramo --------------------------------------------------------
    def _archivo(self, clave):
        return self.carpeta / (hashlib.sha1("|".join(clave).encode("utf-8")).hexdigest()[:16] + ".json")

    def cargar(self, juego, nombre):
        clave = (juego or "", nombre or "")
        if clave == self.clave:
            return
        with self.cerrojo:
            self.clave, self.ficha = clave, self._leer(clave)
        self._rehacer()

    def probar(self, juego, nombre="", notas=(), largo=0):
        """Unas notas solo para el modo de prueba: no se guardan. Sin juego, se quitan."""
        with self.cerrojo:
            self.clave = (juego, nombre) if juego else None
            self.ficha = {"juego": juego, "nombre": nombre, "largo": round(largo), "tiempo": 0, "tocada": True, "notas": list(notas)} if juego else None
        self._de_prueba = bool(juego)
        self._rehacer()

    def _leer(self, clave):
        f = ajustes.leer_json(self._archivo(clave), {}, dict)
        return f if isinstance(f.get("notas"), list) and f.get("largo") else None

    def aprender(self, juego, nombre, vuelta, largo, saltos=(), sucia=False):
        """Tras cada pasada buena. Si ya había notas y las ha tocado, no se le cambian: solo se añaden los saltos nuevos.
        sucia: con golpes o trompos salen curvas que no existen. Vale si no hay otra, y la primera limpia la cambia, aunque sea más lenta."""
        if getattr(vuelta, "crudo", None) is None or not largo:
            return False
        clave, notas = (juego or "", nombre or ""), sacar_notas(vuelta, largo, saltos)
        if not notas:
            return False
        antes = self._leer(clave)
        ritmo = ritmo_de(vuelta, largo)
        mejor = antes and (not sucia if antes.get("sucia") else not sucia and vuelta.tiempo < antes.get("tiempo", 1e9))
        if antes and (antes.get("tocada") or not mejor):
            nuevos = [m for m in saltos if not any(n.get("salto") and abs(n["m"] - m) < 40 for n in antes["notas"])]
            if not nuevos and (sucia or antes.get("ritmo")):
                return False
            notas = sorted(antes["notas"] + [{"m": round(m), "fin": round(m), "salto": True} for m in nuevos], key=lambda n: n["m"])
            ficha = {**antes, "notas": notas, "ritmo": antes.get("ritmo") or ritmo}
            if not nuevos:
                self._guardar(clave, ficha)
                return False
        else:
            ficha = {"juego": clave[0], "nombre": clave[1], "largo": round(largo), "tiempo": vuelta.tiempo, "tocada": False, "sucia": bool(sucia), "ritmo": ritmo, "notas": notas}
        self._guardar(clave, ficha)
        return True

    def _guardar(self, clave, ficha):
        self.carpeta.mkdir(parents=True, exist_ok=True)
        ajustes.guardar_json(self._archivo(clave), ficha)
        if clave == self.clave:
            with self.cerrojo:
                self.ficha = ficha
            self._rehacer()

    def tramos(self):
        """Los tramos con notas, para la pantalla."""
        r = []
        for a in self.carpeta.glob("*.json"):
            f = ajustes.leer_json(a, {}, dict)
            if isinstance(f.get("notas"), list) and f.get("nombre"):
                r.append({"juego": f.get("juego", ""), "nombre": f["nombre"], "notas": len(f["notas"]), "largo": f.get("largo", 0), "tocada": bool(f.get("tocada"))})
        return sorted(r, key=lambda f: (f["juego"], f["nombre"]))

    def ver(self, juego, nombre):
        clave = (juego or "", nombre or "")
        f = self.ficha if clave == self.clave else self._leer(clave)
        if not f:
            return None
        giro = self.giro_de(juego)
        return {"juego": f["juego"], "nombre": f["nombre"], "largo": f["largo"], "tocada": bool(f.get("tocada")), "de": f.get("de", ""), "giro": giro, "lado_primera": next((n["lado"] for n in f["notas"] if n.get("lado") and not n.get("texto")), None), "notas": [{"m": n["m"], "texto": self.decir(n, giro or 1), "mia": bool(n.get("texto")), "salto": bool(n.get("salto")), "simbolo": simbolos.de(n), "izquierda": bool(n.get("lado")) and n["lado"] != (giro or 1)} for n in f["notas"]]}

    def editar(self, juego, nombre, datos):
        """Cambiar, quitar o añadir una nota, o volver a las de su pasada."""
        clave = (juego or "", nombre or "")
        f = self._leer(clave)
        if not f:
            return
        notas = [dict(n) for n in f["notas"]]
        i, texto = datos.get("nota"), " ".join(str(datos.get("texto") or "").split())[:80]
        if datos.get("borrar_todas"):
            self._archivo(clave).unlink(missing_ok=True)
            if clave == self.clave:
                with self.cerrojo:
                    self.ficha = None
                self._rehacer()
            return
        if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(notas):
            if datos.get("quitar"):
                notas.pop(i)
            elif texto:
                notas[i]["texto"] = texto
            else:
                notas[i].pop("texto", None)   # vacía: vuelve a la suya
        elif texto and isinstance(datos.get("m"), (int, float)) and 0 <= datos["m"] <= f["largo"] and len(notas) < MAX_NOTAS:
            notas.append({"m": round(datos["m"]), "fin": round(datos["m"]), "texto": texto})
        else:
            return
        self._guardar(clave, {**f, "tocada": True, "notas": sorted(notas, key=lambda n: n["m"])})

    # --- dictarlas mientras se reconoce el tramo ----------------------------------------------
    def dictar(self, t, metros, texto):
        """La nota que acaba de decir, en el sitio donde ha pulsado el botón. Devuelve lo apuntado, para repetírselo, o None."""
        juego, nombre = t.clave[0], t.clave[2]
        nota, giro = ruta.interpretar(texto, self.ajuste["numeros"]), self.giro_de(juego)
        if not nota or not t.largo:
            return None
        nueva = {"m": round(metros), "fin": round(metros), **{k: v for k, v in nota.items() if k not in ("lado", "grado")}}
        if "lado" in nota:
            if giro is None:
                nueva["texto"] = " ".join(texto.split()).strip(" .")[:80]   # sin saber cuál es la derecha en este juego, se guarda como la ha dicho
                nueva = {k: v for k, v in nueva.items() if k in ("m", "fin", "texto")}
            else:
                nueva.update(lado=giro if nota["lado"] == "derecha" else -giro, grado=nota["grado"], fin=round(metros) + 30)
        clave = (juego or "", nombre or "")
        f = self._leer(clave) or {"juego": clave[0], "nombre": clave[1], "largo": round(t.largo), "tiempo": 0, "tocada": True, "notas": []}
        # Si ya había una de lo mismo en ese sitio, la sustituye.
        curva = "lado" in nota
        resto = [n for n in f["notas"] if abs(n["m"] - nueva["m"]) > 25 or bool(n.get("lado")) != curva]
        if len(resto) >= MAX_NOTAS:
            return None
        self._ultima = (clave, nueva["m"])
        self._guardar(clave, {**f, "tocada": True, "notas": sorted(resto + [nueva], key=lambda n: n["m"])})
        return self.decir(nueva, giro or 1)

    def borrar_ultima(self):
        if not self._ultima:
            return False
        (clave, m), self._ultima = self._ultima, None
        f = self._leer(clave)
        if not f:
            return False
        self._guardar(clave, {**f, "notas": [n for n in f["notas"] if n["m"] != m]})
        return True

    def poner_simbolos(self, d):
        self.simbolos = simbolos.limpiar(d)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        ajustes.guardar_json(self.carpeta / "simbolos.json", self.simbolos)

    def proxima(self):
        """La nota que viene, para el dashboard: (texto, metros que faltan, símbolo, la de después)."""
        f, giro = self.ficha, self.giro_de(self.clave[0]) if self.clave else None
        if not f or giro is None or self._intento is None:
            return "", 0, "", ""
        quedan = [n for n in f["notas"] if n["m"] > self._metros - 5][:2]
        if not quedan:
            return "", 0, "", ""
        n = quedan[0]
        cual = simbolos.de(n)
        return self.decir(n, giro), max(0, round(n["m"] - self._metros)), cual + ("i" if n.get("lado") and n["lado"] != giro else ""), self.decir(quedan[1], giro) if len(quedan) > 1 else ""

    def para_compartir(self, juego, nombre, de):
        f = self._leer((juego or "", nombre or ""))
        return {"tipo": "notas", "de": de, "juego": f["juego"], "nombre": f["nombre"], "largo": f["largo"], "giro": self.giro_de(f["juego"]), "notas": f["notas"]} if f else None

    def recibir(self, d):
        """Las notas de otra persona. Se quedan como están, aunque el piloto mejore su tiempo: son las que ha elegido."""
        if d["giro"] and self.giro_de(d["juego"]) is None:
            self.poner({"giro": {**self.ajuste["giro"], d["juego"]: d["giro"]}})   # ya viene dicho cuál es la derecha
        self._guardar((d["juego"], d["nombre"]), {"juego": d["juego"], "nombre": d["nombre"], "largo": d["largo"], "tiempo": 0, "tocada": True, "de": d["de"], "notas": d["notas"]})

    # --- de la nota a la frase ------------------------------------------------------------
    def palabra(self, cual):
        return self.ajuste["palabras"].get(cual) or PALABRAS[idioma.codigo()][cual]

    def decir(self, n, giro):
        if n.get("texto"):
            return n["texto"]
        if n.get("salto"):
            return self.palabra("salto").capitalize()
        a, grado = self.ajuste, n["grado"]
        lado = self.palabra("derecha" if n["lado"] == giro else "izquierda")
        if grado == 0:
            cual = self.palabra("horquilla")
        elif a["numeros"] == "palabras":
            cual = PALABRAS[idioma.codigo()]["grados"][grado - 1]
        else:
            cual = str(grado if a["numeros"] == "lenta1" else 7 - grado)
        texto = f"{cual} {lado}" if a["orden"] == "numero" or grado == 0 else f"{lado} {cual}"
        if a["detalles"]:
            detalle = [self.palabra(k) for k in ("larga", "abre", "cierra", "fondo") if n.get(k)]
            texto += (", " + ", ".join(detalle[:2])) if detalle else ""
        return texto[0].upper() + texto[1:]

    def ejemplo(self):
        """Dos curvas para oír cómo queda lo que ha elegido."""
        a, b = ({"lado": 1, "grado": 4, "abre": True}, {"lado": -1, "grado": 2, "cierra": True})
        return f"{self.decir(a, 1)}{'. 80' if self.ajuste['distancias'] else ''}. {self.decir(b, 1)}."

    def _montar(self):
        """Las frases del tramo: las curvas seguidas van juntas, y tras una recta se dice cuánto hay hasta la siguiente."""
        f, giro = self.ficha, self.giro_de(self.clave[0]) if self.clave else None
        if not f or giro is None or not self.ajuste["activo"]:
            return []
        notas = [n for n in f["notas"] if self.ajuste["rapidas"] or n.get("texto") or n.get("salto") or n["grado"] < 6]
        frases = []
        for i, n in enumerate(notas):
            texto, sigue = self.decir(n, giro), notas[i + 1]["m"] - n["fin"] if i + 1 < len(notas) else None
            seguida = i and n["m"] - notas[i - 1]["fin"] < JUNTAS and len(frases[-1]["texto"]) < 60
            if seguida:
                frases[-1]["nota"] = None
                frases[-1]["texto"] += f" {self.palabra('a')} {texto[0].lower() + texto[1:]}"
            else:
                frases.append({"m": n["m"], "texto": texto, "nota": n, "antes": self._frenada(n)})
            if self.ajuste["distancias"] and sigue is not None and sigue >= JUNTAS:
                metros = round(sigue / 10) * 10 if sigue < 100 else round(sigue / 50) * 50
                frases[-1]["texto"] += f". {metros}."
        return self._equivocar(frases, giro)

    def _normal(self, m):
        """La velocidad de su pasada en ese metro, en metros por segundo. None si no se sabe."""
        r = (self.ficha or {}).get("ritmo")
        if not isinstance(r, list) or len(r) < 2:
            return None
        i, resto = divmod(max(0.0, m) / CADA, 1)
        i = min(int(i), len(r) - 2)
        return max(5.0, (r[i] * (1 - resto) + r[i + 1] * resto) / 3.6)

    def _frenada(self, n):
        """Lo que hay que adelantar la nota de una curva lenta tras un sitio rápido: hay que oírla antes de frenar, no al girar."""
        if not n.get("lado") or self._normal(n["m"]) is None:
            return 0.0
        llega = max(self._normal(n["m"] - d) for d in range(0, 201, 25))
        curva = min(self._normal(m) for m in range(n["m"], max(n["fin"], n["m"]) + 20, 10))
        return round(min(2.0, max(0.0, (llega - curva) / 7 - 1.2)), 2)

    def _equivocar(self, frases, giro):
        """Un copiloto de carne y hueso se lía alguna vez. Se corrige en la misma frase, y solo donde sobra carretera para oírlo entero."""
        if not self.ajuste["fallos"] or self.ajuste["competicion"]:
            return frases
        sitio = [i for i, x in enumerate(frases) if i and x["nota"] and x["nota"].get("lado") and 2 <= x["nota"]["grado"] <= 5 and not x["nota"].get("texto") and x["m"] - frases[i - 1]["m"] > 220]
        azar = random.Random(self._fallan)
        for i in azar.sample(sitio, min(len(sitio), 1 + (len(frases) > 40) + (len(frases) > 90))):
            n = frases[i]["nota"]
            mal = {"lado": -n["lado"], "grado": n["grado"]} if azar.random() < 0.4 else {"lado": n["lado"], "grado": n["grado"] + 1}
            bien = frases[i]["texto"]
            frases[i]["texto"] = f"{self.decir(mal, giro)}... {PERDON[idioma.codigo()]}, {bien[0].lower() + bien[1:]}"
        return frases

    # --- las voces, hechas antes de salir --------------------------------------------------
    def _rehacer(self):
        with self.cerrojo:
            self.frases = self._montar()
            self._generacion += 1
            firma = self._firma()
            for k in [k for k in self.sonidos if k[0] != firma]:
                del self.sonidos[k]
            for x in self.frases:
                self._orden += 1
                self.pedidas.put((self._orden, self._generacion, x["texto"]))
            self._colocar(self._metros)

    def _firma(self):
        a = self.ajuste
        return (a["voz"], a["velocidad"], a["tono"], a["radio"], idioma.codigo(), self.emisora())

    def _fabricar(self):
        while True:
            _, generacion, texto = self.pedidas.get()
            if generacion != self._generacion:
                continue
            clave = (self._firma(), texto)
            if clave in self.sonidos:
                continue
            try:
                self.sonidos[clave] = self._nota(clave[0], texto)
            except Exception as e:
                print("Sin la voz de una nota:", repr(e)[:200])

    def _nota(self, firma, texto):
        """Con una voz de actor se comprueba que haya dicho lo que era: una nota mal cantada es peor que ninguna. Y se guarda, que hacerla cuesta."""
        if not self.con_actor():
            return self.voz(texto)
        import wave
        guardada = self.carpeta / "voces" / (hashlib.sha1(repr((firma, texto)).encode("utf-8")).hexdigest()[:20] + ".wav")
        try:
            with wave.open(str(guardada), "rb") as w:
                return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16), w.getframerate()
        except (OSError, EOFError, wave.Error):
            pass
        for _ in range(3):
            onda, frecuencia = self.voz(texto)
            if not self.revisar or self.revisar(onda, frecuencia, texto):
                break
        else:
            return self.voz(texto, respaldo=True)
        guardada.parent.mkdir(parents=True, exist_ok=True)
        viejas = sorted(guardada.parent.glob("*.wav"), key=lambda a: a.stat().st_mtime)
        for a in viejas[:max(0, len(viejas) - 1500)]:
            a.unlink(missing_ok=True)
        with wave.open(str(guardada), "wb") as w:
            w.setparams((1, 2, frecuencia, 0, "NONE", ""))
            w.writeframes(onda.astype(np.int16).tobytes())
        return onda, frecuencia

    def voz(self, texto, **cambios):
        """cambios: lo que va distinto de sus ajustes, como la velocidad cuando charla en vez de cantar."""
        import wave
        with tempfile.TemporaryDirectory() as carpeta:
            destino = Path(carpeta) / "nota.wav"
            self.hacer_voz(texto, {**self.ajuste, **cambios}, destino)
            with wave.open(str(destino), "rb") as w:
                onda, frecuencia = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16), w.getframerate()
        # Sin el silencio de los extremos: en una nota, medio segundo es media curva.
        fuerte = np.flatnonzero(np.abs(onda.astype(np.int32)) > 500)
        return (onda[max(0, fuerte[0] - frecuencia // 50):fuerte[-1] + frecuencia // 11] if len(fuerte) else onda), frecuencia

    def listas(self):
        firma = self._firma()
        return sum((firma, x["texto"]) in self.sonidos for x in self.frases), len(self.frases)

    # --- en marcha -------------------------------------------------------------------------
    def _colocar(self, metros):
        self._siguiente = next((i for i, x in enumerate(self.frases) if x["m"] > metros + 5), len(self.frases))

    def _tardara(self, hasta, v):
        """Segundos hasta ese metro, acelerando y frenando como en su pasada. Con la velocidad de ahora sin más, al salir de una horquilla o de una
        cuneta parecería que la curva siguiente está lejísimos, y la nota llegaría tarde."""
        m, t = self._metros, 0.0
        aqui = self._normal(m)
        ritmo = min(1.2, max(0.8, v / aqui)) if aqui and v > 0.5 * aqui else 1.0
        fijo = max(v, 17.0)     # sin su ritmo: lo que lleva, o 60 por hora si va parado
        while m < hasta and t < 30:
            paso = min(10.0, hasta - m)
            meta = self._normal(m + paso) * ritmo if aqui else fijo
            v = min(meta, (v * v + 2 * ACELERA * paso) ** 0.5) if meta > v else max(meta, max(0.0, v * v - 2 * FRENA * paso) ** 0.5)
            t += paso / max(3.0, v)
            m += paso
        return t

    def _parada(self, metros, velocidad):
        """Un golpe, un trompo o una cuneta: se calla mientras maniobra y, en cuanto vuelve a rodar hacia delante, sigue por la curva que toque.
        Devuelve si está callado por eso."""
        if metros < self._tope - 15:
            self._cortado = True
        if velocidad < 10 and metros > 30:
            self._quieto = self._quieto if self._quieto is not None else self._ahora
            self._cortado = self._cortado or self._ahora - self._quieto > 0.8
        else:
            self._quieto = None
        if not self._cortado:
            self._tope = max(self._tope, metros)
            return False
        if self._reanuda is False:   # acaba de pasar: lo que estuviera en cola ya no vale
            while not self.cola.empty():
                try:
                    self.cola.get_nowait()
                except queue.Empty:
                    break
            self.toca.clear()
            self._hablando_hasta, self._reanuda, self._ancla = 0.0, True, metros
        if velocidad < 12 or metros < self._ancla:   # aún maniobra, o va marcha atrás
            self._ancla = metros
            return True
        if metros < self._ancla + 5:
            return True
        self._cortado, self._tope = False, metros
        self._colocar(metros)
        return False

    def seguir(self, t, velocidad, ahora):
        """En cada lectura del tramo."""
        if t.clave:
            self.cargar(t.clave[0], t.clave[2])
        if t.fase == "meta" and self._intento is not None and self.ajuste["fallos"]:
            self._fallan += 1   # en la próxima pasada, en otro sitio
            self._intento = None
            self._rehacer()
        if t.fase != "marcha" or not t.medible or not self.frases:
            self._metros = 0.0 if t.fase == "espera" else self._metros
            self._intento = None
            return
        if self.mudo:
            self._intento, self.ha_cantado = None, self.ha_cantado and t.metros > 100
            return
        if t.intento != self._intento:
            self.ha_cantado, self._intento = False, t.intento
            self._cortado, self._reanuda, self._quieto, self._tope = False, False, None, t.metros
            self._colocar(t.metros)
        self._metros, self._ahora = t.metros, ahora
        if self._parada(t.metros, velocidad):
            return
        v = max(0.0, velocidad / 3.6)
        while self._siguiente < len(self.frases):
            x = self.frases[self._siguiente]
            sonido = self.sonidos.get((self._firma(), x["texto"]))
            dura = len(sonido[0]) / sonido[1] if sonido else 1.5
            falta = self._tardara(x["m"], v) - 0.1   # el dato llega con una décima de retraso
            # Tras un golpe, la primera se dice ya: ha perdido el hilo.
            ya = self._reanuda and falta < 15
            if falta > self.ajuste["antelacion"] + x.get("antes", 0) + dura and not ya:
                self._reanuda = self._reanuda and falta < 15
                return
            self._reanuda = False
            self._siguiente += 1
            # Una nota que ya no llega a tiempo estorba más que ayuda.
            if sonido and falta > 0.25 * dura and self._hablando_hasta - ahora < max(0.6, falta):
                try:
                    self.cola.put_nowait((x["texto"], *sonido, ahora + falta))
                except queue.Full:
                    continue
                self.toca.set()
                self.ha_cantado = True
                self._hablando_hasta = max(ahora, self._hablando_hasta) + dura

    def hueco(self, velocidad, ahora):
        """Los segundos libres que quedan hasta que tenga que volver a hablar."""
        if ahora < self._hablando_hasta or self.toca.is_set():
            return 0.0
        if self._siguiente >= len(self.frases) or not self.cantando:
            return 99.0
        x = self.frases[self._siguiente]
        sonido = self.sonidos.get((self._firma(), x["texto"]))
        return max(0.0, self._tardara(x["m"], max(0.0, velocidad / 3.6)) - self.ajuste["antelacion"] - x.get("antes", 0) - (len(sonido[0]) / sonido[1] if sonido else 1.5))

    def lo_que_viene(self):
        """Para que pueda hablar del tramo sabiendo lo que tiene en las notas."""
        giro = self.giro_de(self.clave[0]) if self.clave else None
        if not self.ficha or giro is None:
            return {}
        quedan = [n for n in self.ficha["notas"] if n["m"] > self._metros][:6] if self._intento is not None else self.ficha["notas"][:6]
        return {"notas_del_tramo": len(self.ficha["notas"]), "proximas_notas": [{"metros": round(n["m"] - (self._metros if self._intento is not None else 0)), "nota": self.decir(n, giro)} for n in quedan]}

    @property
    def cantando(self):
        return bool(self.frases) and self._intento is not None

    def _cantar(self):
        while True:
            texto, onda, frecuencia, caduca = self.cola.get()
            if time.monotonic() > caduca:
                if self.cola.empty():
                    self.toca.clear()
                continue
            try:
                self.sonar(onda, frecuencia, texto)
            except Exception as e:
                print("No puedo cantar la nota:", e)

    def estado(self):
        hechas, todas = self.listas()
        return {**self.ajuste, "tramos": self.tramos(), "ahora": {"juego": self.clave[0], "nombre": self.clave[1], "notas": len(self.ficha["notas"]) if self.ficha else 0, "hechas": hechas, "todas": todas, "giro": self.giro_de(self.clave[0])} if self.clave and self.clave[1] else None,
                "serie": {k: PALABRAS[idioma.codigo()][k] for k in EDITABLES}, "dictando": self.dictando, "simbolos": self.simbolos, "de_serie": simbolos.estado()}
