"""El copiloto: canta las notas de un tramo que el piloto ya ha hecho.

Los juegos no dan las notas, así que se sacan de su propia pasada: por dónde fue y cuánto giraba. La primera vez que se hace un tramo no hay nada que cantar.
Las notas se pueden corregir a mano, y cambiar cómo se dicen, la voz, la velocidad y con cuánta antelación.

Va en tres pasos que no se mezclan: cuaderno.py dice qué hay en la carretera y con qué palabras, interprete.py cómo se dice cada una, y aquí se decide cuándo y a qué ritmo."""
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
import cuaderno
import idioma
import interprete
import ruta
import simbolos
from cuaderno import JUNTAS, PALABRAS

PASO = 4                 # metros entre puntos al buscar las curvas
RADIOS = (16, 30, 50, 80, 125, 210, 420)   # hasta cuántos metros de radio es cada una: horquilla, 1, 2, 3, 4, 5 y 6
MAX_NOTAS = 400
DE_SERIE = {"activo": True, "voz": "", "velocidad": 1.15, "tono": 1.0, "radio": True, "antelacion": 2.5, "orden": "lado", "numeros": "lenta1", "distancias": True, "detalles": True, "rapidas": True, "salida": True, "fallos": False, "competicion": False, "solo_el": True, "palabras": {}, "giro": {},
            "estilo": "profesional", "detalle": 2, "expresividad": 1.0, "avisos": 1.0, "enfasis": 1.0, "pausas": 1.0, "naturalidad": 0.6}
PERDON = {"es": "no, perdón", "en": "no, sorry", "pt": "não, desculpa", "fr": "non, pardon", "it": "no, scusa", "de": "nein, Moment"}
A_QUIEN = re.compile(r"^\W*(?:oye|eh|a ver|hey|ei|dis|senti|hör mal)?\W*(?:(ingenier[oa]|engineer|engenheir[oa]|ingénieur|ingegnere|ingenieur|equipo|team)|(copi(?:loto)?|co-?driver|copilote|navigatore|beifahrer))\b", re.I)
CADA = 50                # metros entre velocidades en el ritmo de su pasada
ACELERA, FRENA = 4.0, 8.0   # metros por segundo al cuadrado: lo que gana y pierde un coche de rally, tirando a poco
EDITABLES = tuple(k for k in PALABRAS["es"] if k not in ("grados", "enlaza", "y", "seguida", "ya"))
VERSION = 2              # de cómo se sacan las notas: las de antes, si no las ha tocado, se vuelven a sacar en la siguiente pasada limpia
SEGUIDAS = 3             # curvas en la misma frase, como mucho: con más, la última se olvida
GRABA = 1.05             # lo más deprisa a lo que se graba una pieza
CORRE = 1.3              # lo más deprisa que puede hablar respecto a lo elegido sin que se deje de entender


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
            entra, medio, sale = trozo[:tercio].mean(), trozo[tercio:-tercio].mean() if len(trozo) > 2 * tercio else trozo.mean(), trozo[-tercio:].mean()
            metros = (j - i) * largo / puntos
            cierra, abre = bool(sale > 1.45 * entra and metros > 35), bool(entra > 1.55 * sale and metros > 35)
            # Al final: los dos primeros tercios son iguales y todo el cambio está en el último.
            tarde = metros > 60 and abs(medio - entra) < 0.22 * max(medio, entra)
            notas.append({"m": round(float(s[i] * largo)), "fin": round(float(s[j] * largo)), "lado": int(lado[i]), "grado": grado, "radio": round(float(1 / punta)), "abre": abre and not tarde, "cierra": cierra and not tarde, **({"cierra_fin": True} if cierra and tarde else {}), **({"abre_fin": True} if abre and tarde else {}),
                          "larga": bool(metros > 70 and gira > 55 and grado > 1), **({"muy_larga": True} if metros > 130 and gira > 80 and grado > 1 else {}), **({"corta": True} if metros < 26 and gira < 40 and 1 < grado < 6 else {}), "fondo": bool(grado >= 5 and np.interp(s[i:j + 1], c["pos"], c["gas"]).min() > 85)})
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
        self.trozos = {}                # las piezas ya grabadas, en limpio: con ellas se monta cualquier frase
        self.acabar = lambda x, frecuencia, radio: x   # el sonido del intercomunicador, que va al final y sobre la frase entera
        self._de_prueba = False
        self.dictando, self._ultima, self._fallan = False, None, 0   # dictando: el piloto va diciendo las notas
        self.simbolos = simbolos.limpiar(ajustes.leer_json(self.carpeta / "simbolos.json", {}, dict))
        self.toca = threading.Event()   # hay una nota esperando: quien esté hablando, que acabe
        self.revisar = None             # revisar(onda, frecuencia, texto): si una nota se oye como es. Solo hace falta con las voces de actores
        self.con_actor, self.quien = lambda: False, lambda: ""   # quién habla de verdad, para no mezclar las piezas de dos voces
        self._cortado, self._reanuda, self._quieto, self._tope, self._ancla = False, False, None, 0.0, 0.0
        self._orden, self._siguiente, self._intento, self._metros, self._hablando_hasta, self._generacion = 0, 0, None, 0.0, 0.0, 0
        threading.Thread(target=self._fabricar, daemon=True).start()
        threading.Thread(target=self._cantar, daemon=True).start()

    # --- ajustes ------------------------------------------------------------------------
    @staticmethod
    def _valido(d):
        r = {k: bool(d[k]) for k in ("activo", "radio", "distancias", "rapidas", "salida", "fallos", "competicion", "solo_el") if k in d}
        for k, a, b in (("velocidad", 0.8, 1.5), ("tono", 0.8, 1.25), ("antelacion", 1.0, 7.0), ("expresividad", 0.0, 1.6), ("avisos", 0.0, 1.6), ("enfasis", 0.0, 1.6), ("pausas", 0.4, 2.0), ("naturalidad", 0.0, 1.0)):
            if isinstance(d.get(k), (int, float)) and not isinstance(d[k], bool):
                r[k] = round(min(b, max(a, float(d[k]))), 2)
        if "detalle" in d or "detalles" in d:   # antes era sí o no
            r["detalle"] = d["detalle"] if d.get("detalle") in (1, 2, 3) and not isinstance(d["detalle"], bool) else 2 if d.get("detalles", True) else 1
        r.update(estilo=d["estilo"]) if d.get("estilo") in interprete.ESTILOS else None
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

    def aprender(self, juego, nombre, vuelta, largo, saltos=(), sucia=False, sustos=()):
        """Tras cada pasada buena. Si ya había notas y las ha tocado, no se le cambian: solo se añaden los saltos nuevos.
        sucia: con golpes o trompos salen curvas que no existen. Vale si no hay otra, y la primera limpia la cambia, aunque sea más lenta.
        sustos: los metros donde se ha dado un golpe o ha trompeado. Se recuerdan, y la próxima vez se le avisa antes."""
        if getattr(vuelta, "crudo", None) is None or not largo:
            return False
        clave = (juego or "", nombre or "")
        antes = self._leer(clave)
        sustos = sorted({round(m / 20) * 20 for m in (*sustos, *((antes or {}).get("sustos") or ()))})[-40:]
        notas = sacar_notas(vuelta, largo, saltos)
        if not notas:
            return False
        notas = cuaderno.enriquecer(notas, vuelta.crudo, largo, sustos)[:MAX_NOTAS]
        ritmo = ritmo_de(vuelta, largo)
        vieja = bool(antes) and antes.get("version", 1) < VERSION
        mejor = antes and (not sucia if antes.get("sucia") else not sucia and (vieja or vuelta.tiempo < antes.get("tiempo", 1e9)))
        if antes and (antes.get("tocada") or not mejor):
            nuevos = [m for m in saltos if not any(n.get("salto") and abs(n["m"] - m) < 40 for n in antes["notas"])]
            aprendido = not sucia and vieja or sustos != (antes.get("sustos") or [])
            if not nuevos and not aprendido and (sucia or antes.get("ritmo")):
                return False
            if aprendido:   # las suyas no se cambian: solo se les pone lo que se ha medido del terreno
                self._completar(antes["notas"], notas, terreno=not sucia)
            notas = sorted(antes["notas"] + [{"m": round(m), "fin": round(m), "salto": True} for m in nuevos], key=lambda n: n["m"])
            ficha = {**antes, "notas": notas, "ritmo": antes.get("ritmo") or ritmo, "sustos": sustos, "version": VERSION if not sucia else antes.get("version", 1)}
            if not nuevos:
                self._guardar(clave, ficha)
                return False
        else:
            ficha = {"juego": clave[0], "nombre": clave[1], "largo": round(largo), "tiempo": vuelta.tiempo, "tocada": False, "sucia": bool(sucia), "ritmo": ritmo, "sustos": sustos, "version": VERSION, "notas": notas}
        self._guardar(clave, ficha)
        return True

    @staticmethod
    def _completar(suyas, medidas, terreno):
        for n in suyas:
            igual = next((x for x in medidas if x.get("lado") == n.get("lado") and abs(x["m"] - n["m"]) < 30), None) if n.get("lado") and not n.get("texto") else None
            for k in (("sobre", "ciega", "contra", "frena", "ojo") if terreno else ("ojo",)) if igual else ():
                if igual.get(k):
                    n[k] = True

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
        return {"juego": f["juego"], "nombre": f["nombre"], "largo": f["largo"], "tocada": bool(f.get("tocada")), "de": f.get("de", ""), "giro": giro, "lado_primera": next((n["lado"] for n in f["notas"] if n.get("lado") and not n.get("texto")), None), "notas": [{"m": n["m"], "texto": self.decir(n, giro or 1), "mia": bool(n.get("texto")), "salto": bool(n.get("salto")), "curva": bool(n.get("lado")) and not n.get("texto"), "rasgos": cuaderno.rasgos(n), "extra": list(n.get("extra") or ()), "simbolo": simbolos.de(n), "izquierda": bool(n.get("lado")) and n["lado"] != (giro or 1)} for n in f["notas"]]}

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
            elif datos.get("rasgo") in cuaderno.RASGOS and not notas[i].get("texto"):
                self._alternar(notas[i], datos["rasgo"])
            elif texto:
                notas[i]["texto"] = texto
            else:
                notas[i].pop("texto", None)   # vacía: vuelve a la suya
        elif texto and isinstance(datos.get("m"), (int, float)) and 0 <= datos["m"] <= f["largo"] and len(notas) < MAX_NOTAS:
            notas.append({"m": round(datos["m"]), "fin": round(datos["m"]), "texto": texto})
        else:
            return
        self._guardar(clave, {**f, "tocada": True, "notas": sorted(notas, key=lambda n: n["m"])})

    @staticmethod
    def _alternar(n, k):
        """Pone o quita una cosa de una nota. Lo medido se puede quitar, y se queda quitado aunque se vuelva a medir."""
        extra, quita = [x for x in n.get("extra") or () if x != k], [x for x in n.get("quita") or () if x != k]
        if k in cuaderno.rasgos(n):
            quita += [k] if n.get(k) else []
        elif not n.get(k):
            extra.append(k)
            contrarios = {"no_cortar": "cortar", "cortar": "no_cortar", "interior": "exterior", "exterior": "interior", "cierra": "abre", "abre": "cierra", "cierra_fin": "abre_fin", "abre_fin": "cierra_fin", "corta": "larga", "larga": "corta"}
            if contrarios.get(k) in extra:
                extra.remove(contrarios[k])
        for nombre, v in (("extra", extra), ("quita", quita)):
            n.pop(nombre, None)
            if v:
                n[nombre] = v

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
    @property
    def cuaderno(self):
        return cuaderno.Cuaderno(self.ajuste, idioma.codigo())

    def palabra(self, cual):
        return self.cuaderno.palabra(cual)

    def decir(self, n, giro):
        return self.cuaderno.escribir(n, giro)

    def _de_muestra(self):
        """Un trozo de tramo con un poco de todo, para oír cómo queda lo que ha elegido."""
        return [{"m": 0, "fin": 40, "lado": 1, "grado": 1, "sobre": True, "cierra": True}, {"m": 60, "fin": 110, "lado": -1, "grado": 2, "larga": True}, {"m": 145, "fin": 180, "lado": 1, "grado": 4, "extra": ["no_cortar"]},
                {"m": 275, "fin": 320, "lado": 1, "grado": 6, "fondo": True}, {"m": 335, "fin": 370, "lado": -1, "grado": 5}, {"m": 455, "fin": 490, "lado": 1, "grado": 0, "frena": True}]

    def ejemplo(self):
        """Lo mismo, escrito."""
        return " ".join(x["texto"] for x in self._en_frases(self._de_muestra(), 1))

    def oir(self, juego="", nombre="", i=None, texto=""):
        """[(texto, sonido, frecuencia)]: cómo canta una nota suya, una escrita ahora o, sin decir cuál, las de muestra."""
        f = self._leer((juego, nombre)) if juego or nombre else None
        n = f["notas"][i] if f and isinstance(i, int) and 0 <= i < len(f["notas"]) else None
        giro = (self.giro_de(juego) if juego else None) or 1
        if n and texto and texto != self.decir(n, giro):
            n = None
        frases = self._en_frases([n] if n else [{"m": 0, "fin": 0, "texto": texto}] if texto else self._de_muestra(), giro)
        r = []
        for x in frases:
            self._grabar(x)
            r.append((x["texto"], *self._montada(x)))
        return r

    def _montar(self):
        """Las frases del tramo: las curvas seguidas van juntas, y tras una recta se dice cuánto hay hasta la siguiente."""
        f, giro = self.ficha, self.giro_de(self.clave[0]) if self.clave else None
        if not f or giro is None or not self.ajuste["activo"]:
            return []
        notas = [n for n in f["notas"] if self.ajuste["rapidas"] or not n.get("lado") or n.get("texto") or n.get("extra") or n["grado"] < 6]
        if self.ajuste["detalle"] < 2:
            notas = [n for n in notas if not n.get("compresion") and (not n.get("rasante") or n.get("ciega"))]
        return self._equivocar(self._en_frases(notas, giro), giro)

    def _en_frases(self, notas, giro):
        q, frases, une = self.cuaderno, [], ""
        for i, n in enumerate(notas):
            antes, sigue = notas[i - 1] if i else None, notas[i + 1]["m"] - n["fin"] if i + 1 < len(notas) else None
            hueco = n["m"] - antes["fin"] if antes else 999
            # Un rasante o un salto solo se canta para lo que viene detrás: va con su curva aunque esté algo más lejos.
            seguida = bool(frases) and hueco < (75 if antes and antes.get("rasante") else JUNTAS) and frases[-1]["curvas"] < SEGUIDAS and not n.get("texto")
            if seguida:
                une = cuaderno.conector(max(0, hueco), n["grado"], antes.get("grado", 3), une) if n.get("lado") and antes.get("lado") else "a" if n.get("lado") else ""
                x = frases[-1]
                x["nota"] = None
                piezas = q.piezas(n, giro, une, i)
                texto = q.escribir(n, giro, une)
                x["texto"] += f"{',' if ',' in x['texto'].rsplit('.', 1)[-1] or piezas[0]['clase'] == 'aviso' or not une else ''} {texto[0].lower() + texto[1:]}"
                x["piezas"] += piezas
                x["curvas"] += bool(n.get("lado"))
            else:
                une = ""
                frases.append({"m": n["m"], "texto": q.escribir(n, giro), "nota": n, "piezas": q.piezas(n, giro, "", i), "antes": self._frenada(n), "curvas": int(bool(n.get("lado"))), "adelanta": 0.0})
            if self.ajuste["distancias"] and sigue is not None and sigue >= (75 if n.get("rasante") else JUNTAS):
                metros = round(sigue / 10) * 10 if sigue < 100 else round(sigue / 50) * 50
                frases[-1]["texto"] += f". {metros}."
                frases[-1]["piezas"].append(q.metros(metros, i))
        return self._dirigir(frases)

    def _dirigir(self, frases):
        """A cada frase, lo apretado que va el tramo ahí, y a cada pieza su gesto."""
        for i, x in enumerate(frases):
            dura = 0.35 + 0.30 * sum(len(t.split()) for p in x["piezas"] for t, _ in p["palabras"])
            hay = self._entre(x["m"], frases[i + 1]["m"]) if i + 1 < len(frases) else 99.0
            grave = any(p.get("grado", 9) <= 2 for p in x["piezas"])
            x["tension"] = round(min(1.0, 0.75 * min(1.25, dura / max(0.4, hay)) + (0.15 if x["antes"] > 0.4 else 0.0) + (0.10 if grave else 0.0)), 2)
            x["gestos"] = interprete.dirigir(x["piezas"], self.ajuste, x["tension"], f"{x['texto']}{i}")
        return frases

    def _entre(self, a, b):
        """Segundos entre dos metros del tramo, a su ritmo."""
        if self._normal(a) is None:
            return (b - a) / 24
        return sum(min(25, b - m) / self._normal(m) for m in range(int(a), int(b), 25))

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
            n, x, q = frases[i]["nota"], frases[i], self.cuaderno
            mal = {"lado": -n["lado"], "grado": n["grado"]} if azar.random() < 0.4 else {"lado": n["lado"], "grado": n["grado"] + 1}
            bien = x["texto"]
            x["texto"] = f"{self.decir(mal, giro)}... {PERDON[idioma.codigo()]}, {bien[0].lower() + bien[1:]}"
            x["piezas"] = [*q.piezas(mal, giro), {"clase": "dato", "prio": 1, "palabras": [(PERDON[idioma.codigo()], "dato")], "nota": 0}, *x["piezas"]]
        return self._dirigir(frases)

    # --- las voces, hechas antes de salir --------------------------------------------------
    def _rehacer(self):
        with self.cerrojo:
            self.frases = self._montar()
            self._generacion += 1
            firma, voz = self._firma(), self._de_la_voz()
            for k in [k for k in self.sonidos if k[0] != firma]:
                del self.sonidos[k]
            for k in [k for k in self.trozos if k[0] != voz]:
                del self.trozos[k]
            for x in self.frases:
                self._orden += 1
                self.pedidas.put((self._orden, self._generacion, x))
            self._apretar()
            self._colocar(self._metros)

    def _de_la_voz(self):
        """De lo que depende cada pieza grabada. La radio no: se le pone después. La prisa tampoco: el motor, corriendo, se come palabras, así que se graba con calma."""
        a = self.ajuste
        return (a["voz"], min(GRABA, self._corre()), a["tono"], idioma.codigo())

    def _corre(self):
        return round(min(1.5, max(0.75, self.ajuste["velocidad"] * interprete.ESTILOS[self.ajuste["estilo"]]["ritmo"])), 2)

    def _firma(self):
        a = self.ajuste
        return (self._de_la_voz(), self._corre(), a["radio"], self.emisora(), a["estilo"], a["expresividad"], a["avisos"], a["enfasis"], a["pausas"], a["naturalidad"])

    def _pieza(self, pieza, gesto):
        """(cómo se llama en la caché, qué se le pide al motor)."""
        texto = interprete.para_el_motor(pieza, gesto, idioma.codigo())
        # Con naturalidad, lo que se repite mucho tiene dos tomas: no suena siempre el mismo «derecha cuatro».
        toma = interprete.hash_estable(f"{pieza['nota']}{gesto['db']:.2f}") % 2 if self.ajuste["naturalidad"] >= 0.5 and pieza["clase"] == "curva" else 0
        return (self._de_la_voz(), texto, gesto["animo"], toma), texto

    def _fabricar(self):
        while True:
            _, generacion, x = self.pedidas.get()
            if generacion != self._generacion or (self._firma(), x["texto"]) in self.sonidos:
                continue
            try:
                self._grabar(x)
                self.sonidos[(self._firma(), x["texto"])] = self._montada(x)
                with self.cerrojo:
                    self._apretar()
            except Exception as e:
                print("Sin la voz de una nota:", repr(e)[:200])

    def _grabar(self, x):
        """Las piezas de una frase. Van también con ella: si cambia la voz mientras tanto, lo que ya está hecho se puede seguir diciendo."""
        trozos = []
        for p, g in zip(x["piezas"], x["gestos"]):
            clave, texto = self._pieza(p, g)
            trozos.append(self.trozos.get(clave) or self._trozo(clave, texto, p, g))
            self.trozos[clave] = trozos[-1]
        x["trozos"] = trozos

    def _trozo(self, clave, texto, pieza, gesto):
        """Una pieza en limpio. Se comprueba que no haya salido muda ni a medias y, con voces de actor, que diga lo que era. Y se guarda, que hacerla cuesta."""
        import wave
        guardada = self.carpeta / "voces" / (hashlib.sha1(repr((clave, self.quien())).encode("utf-8")).hexdigest()[:20] + ".wav")
        try:
            with wave.open(str(guardada), "rb") as w:
                onda, frecuencia = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32768, w.getframerate()
                return onda, frecuencia, interprete.altura(onda, frecuencia)
        except (OSError, EOFError, wave.Error):
            pass
        silabas = sum(interprete.silabas_de(t, idioma.codigo())[0] for t, _ in pieza["palabras"])
        # Se le escucha lo que no puede fallar. Corriendo el tramo, solo a las voces de actor: ahí el ordenador tiene cosas mejores que hacer.
        actor = self.con_actor()
        importa = self.revisar and pieza["clase"] in ("curva", "metros", "aviso") and (actor or self._intento is None)
        dicho = " ".join(t for t, _ in pieza["palabras"])
        for vez in range(4):
            onda, frecuencia = self._pedir(texto, gesto, respaldo=actor and vez == 3)
            dura = len(onda) / frecuencia * clave[0][1]
            if 0.075 * silabas + 0.06 < dura < 0.42 * silabas + 0.6 and (vez == 3 or not importa or self.revisar(np.concatenate([np.zeros(frecuencia // 5), onda * 32767, np.zeros(frecuencia // 5)]).astype(np.int16), frecuencia, dicho)):
                break
        guardada.parent.mkdir(parents=True, exist_ok=True)
        viejas = sorted(guardada.parent.glob("*.wav"), key=lambda a: a.stat().st_mtime)
        for a in viejas[:max(0, len(viejas) - 2000)]:
            a.unlink(missing_ok=True)
        with wave.open(str(guardada), "wb") as w:
            w.setparams((1, 2, frecuencia, 0, "NONE", ""))
            w.writeframes((np.clip(onda, -1, 1) * 32767).astype(np.int16).tobytes())
        return onda, frecuencia, interprete.altura(onda, frecuencia)

    def _pedir(self, texto, gesto, respaldo):
        import wave
        with tempfile.TemporaryDirectory() as carpeta:
            destino = Path(carpeta) / "pieza.wav"
            self.hacer_voz(texto, {**self.ajuste, "radio": False, "velocidad": self._de_la_voz()[1], "animo": gesto["animo"], "respaldo": respaldo}, destino)
            with wave.open(str(destino), "rb") as w:
                return interprete.limpiar(np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32768, w.getframerate()), w.getframerate()

    def _montada(self, x, ritmo=1.0, corta=False):
        """La frase entera, interpretada y con su radio. corta: solo lo que no se puede callar."""
        van = [k for k, p in enumerate(x["piezas"]) if not corta or p["prio"] == 1]
        piezas, trozos = [(x["piezas"][k], x["gestos"][k]) for k in van], [x["trozos"][k] for k in van]
        f = max(q for _, q, _ in trozos)
        suya = self._altura()
        iguales = [(y if q == f else np.interp(np.arange(0, len(y), q / f), np.arange(len(y)), y), p, g, interprete.corregir(hz, suya)) for (y, q, hz), (p, g) in zip(trozos, piezas)]
        y = interprete.montar(iguales, f, idioma.codigo(), ritmo, self._corre() / self._de_la_voz()[1])
        y = self.acabar(y, f, self.ajuste["radio"])
        # Una nota de peligro se oye un poco más que las demás, sin llegar a gritar.
        y = y * 10 ** (1.8 * self.ajuste["avisos"] * max(g["urgencia"] for _, g in piezas) / 20)
        return (np.clip(0.97 * np.tanh(y / 0.97), -1, 1) * 32767).astype(np.int16), f

    def _altura(self):
        """El tono de esta voz: el del medio de todo lo que ha grabado."""
        hz = sorted(t[2] for t in list(self.trozos.values()) if t[2])
        return hz[len(hz) // 2] if hz else 0.0

    def _dura(self, x, corta=False):
        sonido = self.sonidos.get((self._firma(), x["texto"]))
        entera = len(sonido[0]) / sonido[1] if sonido else 0.35 + 0.30 * sum(len(t.split()) for p in x["piezas"] for t, _ in p["palabras"])
        if not corta:
            return entera
        parte = lambda q: sum(sum(interprete.silabas_de(t, idioma.codigo())[0] for t, _ in p["palabras"]) + 0.6 for p in q)
        return entera * parte([p for p in x["piezas"] if p["prio"] == 1]) / parte(x["piezas"])

    def _apretar(self):
        """Donde vienen muchas seguidas, las primeras se adelantan para que quepan todas. De la última a la primera."""
        for a, b in zip(self.frases[-2::-1], self.frases[:0:-1]):
            libre = self._entre(a["m"], b["m"]) + a["antes"] - b["antes"] - b["adelanta"]      # entre que tendría que acabar una y que acabar la otra
            a["adelanta"] = round(min(3.0, max(0.0, self._dura(b) + 0.12 - libre)), 2)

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
            hecha = (self._firma(), x["texto"]) in self.sonidos
            dura = self._dura(x)
            falta = self._tardara(x["m"], v) - 0.1   # el dato llega con una décima de retraso
            # Tras un golpe, la primera se dice ya: ha perdido el hilo.
            ya = self._reanuda and falta < 15
            if falta > self._antelacion(x, v) + dura and not ya:
                self._reanuda = self._reanuda and falta < 15
                return
            self._reanuda = False
            self._siguiente += 1
            if not hecha:
                continue
            ritmo, corta = self._ritmo(x, v, falta, ahora)
            real = self._dura(x, corta) / ritmo
            # Una nota que ya no llega a tiempo estorba más que ayuda.
            if falta > 0.25 * real and self._hablando_hasta - ahora < max(0.6, falta):
                try:
                    self.cola.put_nowait((x["texto"], x, ritmo, corta, ahora + falta))
                except queue.Full:
                    continue
                self.toca.set()
                self.ha_cantado = True
                self._hablando_hasta = max(ahora, self._hablando_hasta) + real

    def _antelacion(self, x, v):
        """Con cuánto tiempo de sobra tiene que acabar la nota. Más deprisa, antes: a 150 se frena mucho más lejos que a 60."""
        return self.ajuste["antelacion"] * (1 + 0.22 * min(1.0, max(-0.7, (v - 25) / 20))) + x["antes"] + x["adelanta"]

    def _ritmo(self, x, v, falta, ahora):
        """(a qué ritmo se dice, si se dice solo lo imprescindible), según lo que queda para la curva y para tener que cantar la siguiente."""
        empieza, dura = max(0.0, self._hablando_hasta - ahora), self._dura(x)
        libre = falta - empieza - 0.45 * self.ajuste["antelacion"]
        if self._siguiente < len(self.frases):
            y = self.frases[self._siguiente]
            libre = min(libre, self._tardara(y["m"], v) - self._antelacion(y, v) - self._dura(y) - empieza + 0.8)
        ritmo = min(CORRE, max(0.95, dura / max(0.3, libre)))
        if ritmo < CORRE or all(p["prio"] == 1 for p in x["piezas"]) or falta - empieza > dura / CORRE + 0.35 * self.ajuste["antelacion"]:
            return round(ritmo, 2), False
        corta = self._dura(x, True)
        return round(min(CORRE, max(1.0, corta / max(0.3, falta - empieza - 0.5))), 2), True

    def hueco(self, velocidad, ahora):
        """Los segundos libres que quedan hasta que tenga que volver a hablar."""
        if ahora < self._hablando_hasta or self.toca.is_set():
            return 0.0
        if self._siguiente >= len(self.frases) or not self.cantando:
            return 99.0
        x, v = self.frases[self._siguiente], max(0.0, velocidad / 3.6)
        return max(0.0, self._tardara(x["m"], v) - self._antelacion(x, v) - self._dura(x))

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
            texto, x, ritmo, corta, caduca = self.cola.get()
            if time.monotonic() > caduca:
                if self.cola.empty():
                    self.toca.clear()
                continue
            try:
                # A su ritmo de siempre ya está hecha; si hay que correr o abreviar, se monta ahora con las mismas piezas: unas centésimas.
                hecha = self.sonidos.get((self._firma(), texto)) if not corta and abs(ritmo - 1) < 0.04 else None
                self.sonar(*(hecha or self._montada(x, ritmo, corta)), " ".join(t for p in x["piezas"] if p["prio"] == 1 for t, _ in p["palabras"]).capitalize() if corta else texto)
            except Exception as e:
                print("No puedo cantar la nota:", e)

    def estado(self):
        hechas, todas = self.listas()
        return {**self.ajuste, "tramos": self.tramos(), "ahora": {"juego": self.clave[0], "nombre": self.clave[1], "notas": len(self.ficha["notas"]) if self.ficha else 0, "hechas": hechas, "todas": todas, "giro": self.giro_de(self.clave[0])} if self.clave and self.clave[1] else None,
                "serie": {k: PALABRAS[idioma.codigo()][k] for k in EDITABLES}, "estilos": {k: v["nombre"] for k, v in interprete.ESTILOS.items()}, "rasgos": {k: [self.cuaderno.palabra(k), k in cuaderno.SOLO_A_MANO] for k in cuaderno.RASGOS}, "dictando": self.dictando, "simbolos": self.simbolos, "de_serie": simbolos.estado()}
