"""Cambios de reglaje: lo que calcula el taller, quién los aplica y cómo se deshacen."""
import json
import math
import re
import time
from pathlib import Path

import ajustes
import taller
from taller import eje_del_aleron

NOMBRE = "Spotter IA"
MARCA = "SINTOMAS:"
RECUERDO = "RECUERDA:"
PARADA = "PARADA:"
INTOCABLES = ("FUEL", "TYRES", "ENGINE_LIMITER", "BALLAST", "RESTRICTOR")
PAREJAS = {"_LF": "_RF", "_LR": "_RR"}
NOMBRES = {
    "ARB_FRONT": "barra estabilizadora delantera", "ARB_REAR": "barra estabilizadora trasera", "CAMBER": "caída",
    "PRESSURE": "presión", "TOE_OUT": "convergencia", "SPRING_RATE": "muelle", "DAMP_BUMP": "amortiguador en compresión",
    "DAMP_REBOUND": "amortiguador en extensión", "DAMP_FAST_BUMP": "amortiguador rápido en compresión",
    "DAMP_FAST_REBOUND": "amortiguador rápido en extensión", "ROD_LENGTH": "altura", "PACKER_RANGE": "tope de suspensión",
    "BUMP_STOP_RATE": "dureza del tope", "DIFF_POWER": "diferencial en aceleración", "DIFF_COAST": "diferencial en retención", "DIFF_PRELOAD": "precarga del diferencial",
    "FRONT_BIAS": "reparto de frenada", "BRAKE_POWER_MULT": "potencia de frenada", "FINAL_RATIO": "relación final",
    "STEER_ASSIST": "asistencia de dirección", "DIFF_PRELOAD_DELANTE": "precarga del diferencial delantero", "DIFF_PRELOAD_CENTRO": "precarga del diferencial central", "HANDBRAKE": "fuerza del freno de mano"}

# Zonas del coche. Un reglaje de verdad reparte los cambios entre varias.
AREAS = (("alerones", ("WING",)), ("muelles y alturas", ("SPRING_RATE", "ROD_LENGTH", "PACKER_RANGE", "BUMP_STOP")), ("amortiguadores", ("DAMP",)),
         ("caídas y convergencias", ("CAMBER", "TOE_OUT")), ("presiones", ("PRESSURE",)), ("diferencial", ("DIFF",)),
         ("frenos", ("FRONT_BIAS", "BRAKE", "HANDBRAKE")), ("cambio de marchas", ("FINAL", "GEAR", "INTERNAL_GEAR")), ("barras estabilizadoras", ("ARB",)))
MAXIMO, TOPE = 16, 6   # por si acaso: el taller ya se queda muy por debajo
SIN_VERLO = ("", "")   # un cambio que ha puesto el piloto a mano, en un juego que no deja leer el reglaje
PIDE_COMPLETO = re.compile(r"\b(cr[eé]a\w*|haz\w*|hacer\w*|prep[aá]ra\w*|m[oó]nta\w*|(dame|quiero|necesito)\b.{0,15}\b(un|otro))\b.{0,40}\b(reglajes?|set[\s-]?ups?)\b"
                           r"|\b(reglaje|set[\s-]?up)\b.{0,25}\b(completo|entero|complejo|nuevo|desde cero|a fondo)\b"
                           r"|\b(create|make|build|give|cri[ae]|crie|fa[çz]a?|cr[ée]e\w*|fais|crea\w*|fammi|erstell\w*|mach|bau)\b.{0,30}\b(set[\s-]?up|r[ée]glages?|assetto)\b", re.I)

def partir(ajuste):
    if ajuste[-3:] in ("_LF", "_RF"):
        return ajuste[:-3], "delante"
    if ajuste[-3:] in ("_LR", "_RR"):
        return ajuste[:-3], "detrás"
    return ajuste, ""


def area(ajuste):
    return next((n for n, prefijos in AREAS if ajuste.startswith(prefijos)), "otros")


def pide_completo(pregunta):
    return bool(PIDE_COMPLETO.search(pregunta))


def nombre_humano(ajuste, etiqueta=""):
    base, eje = partir(ajuste)
    if base.startswith("WING"):
        cual = {"delante": "delantero", "detrás": "trasero"}.get(eje_del_aleron(etiqueta))
        return "alerón " + (cual or (etiqueta if etiqueta and etiqueta != ajuste else base[-1]).strip())
    nombre = NOMBRES.get(base) or (etiqueta or base.replace("_", " ")).strip().lower()
    return f"{nombre} {eje}".strip()


def separar(texto):
    """Divide la respuesta de la IA en lo que se dice, los síntomas del coche (None si no habla de reglaje), lo que quiere recordar y la parada."""
    listas, hay = {MARCA: [], RECUERDO: [], PARADA: []}, set()
    trozos = re.split(f"({MARCA}|{RECUERDO}|{PARADA})", texto)
    dicho = trozos[0].strip()
    for marca, resto in zip(trozos[1::2], trozos[2::2]):
        m = re.search(r"\[.*\]", resto, re.S)
        try:
            lista = json.loads(m.group(0)) if m else []
        except ValueError:
            lista = []
        hay.add(marca)
        listas[marca] += lista if isinstance(lista, list) else []
    return dicho, taller.validar(listas[MARCA]) if MARCA in hay else None, [r for r in listas[RECUERDO] if isinstance(r, str)], \
        next((p for p in listas[PARADA] if isinstance(p, dict)), None)


def numero(x):
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",") if x % 1 else str(int(x))


class Reglaje:
    def __init__(self, archivo_modo, archivo_ruta):
        self.archivo_modo, self.archivo_ruta = archivo_modo, archivo_ruta
        self.archivo_base = Path(archivo_modo).with_name("reglaje_base.json")
        self.usadas = {}        # lo que movió la última propuesta, para no insistir en lo mismo si no funcionó
        self.propuesta = None   # {"cambios": [...], "texto": str, "aplicable": bool}
        self._visto = None      # el último reglaje que se ha podido leer: ((coche, pista), lo que devuelve lleva())
        self.orden = None       # lo que se ha mandado al juego y aún no ha contestado
        self.ultimo = None      # lo último aplicado, para deshacer
        self.garajes = []       # los juegos que no van por la app de Assetto Corsa (garaje.py y garajes.py)
        self.bloqueado = lambda: ""   # con una prueba a ciegas en marcha, por qué no se puede tocar nada

    # --- quién aplica ---------------------------------------------------------
    @property
    def automatico(self):
        return ajustes.leer(self.archivo_modo) == "ia"

    def poner_modo(self, automatico):
        ajustes.guardar(self.archivo_modo, "ia" if automatico else "yo")

    def limpiar(self):
        """Una orden de otro día no debe aplicarse sola al abrir el juego."""
        if self.carpeta:
            for archivo in ("orden.json", "parada.json", "chat.json"):
                (self.carpeta / archivo).unlink(missing_ok=True)

    # --- conexión con la app de Assetto Corsa -----------------------------------
    @property
    def carpeta(self):
        if not self.archivo_ruta.exists():
            return None
        ruta = Path(self.archivo_ruta.read_text(encoding="utf-8-sig").strip())
        return ruta if ruta.is_dir() else None

    @property
    def garaje(self):
        """El del juego de ahora o, sin ninguno en marcha, el que tenga algo a medias."""
        return next((g for g in self.garajes if g.activo), None) or next((g for g in self.garajes if g.pendiente), None) or next(iter(self.garajes), None)

    @garaje.setter
    def garaje(self, uno):
        self.garajes = [uno] if uno else []

    @property
    def en_garaje(self):
        return bool(self.garaje and self.garaje.activo)

    def falta(self):
        return self.garaje.falta() if self.en_garaje else "Entra en Assetto Corsa con ese coche, ve a boxes y vuelve a darle."

    def app(self):
        """Lo que cuenta la app del juego, o None si no está en marcha."""
        carpeta = self.carpeta
        if not carpeta:
            return None
        archivo = carpeta / "estado.json"
        try:
            if time.time() - archivo.stat().st_mtime > 12:
                return None
            datos = json.loads(archivo.read_text(encoding="utf-8"))
            return datos if isinstance(datos, dict) else None
        except (OSError, ValueError):
            return None

    def coche(self):
        """Igual, pero solo si se puede leer el reglaje."""
        if self.en_garaje:
            return self.garaje.coche()
        datos = self.app()
        return datos if datos and datos.get("ajustes") else None

    def _mandar(self, coche, cambios, motivo):
        self.orden = {"id": f"{time.time():.3f}", "coche": coche["coche"], "pista": coche["pista"], "motivo": motivo,
                      "cambios": [{"name": c["name"], "value": c["value"]} for c in cambios]}
        if coche.get("rally"):
            self.orden["rally"] = True
            self.garaje.encargar(self.orden, coche["rally"])
        else:
            self._escribir(self.orden)

    def _escribir(self, orden):
        # Se escribe aparte y se cambia de golpe para que el juego nunca lea medio archivo.
        temporal = self.carpeta / "orden.tmp"
        temporal.write_text(json.dumps(orden), encoding="utf-8")
        temporal.replace(self.carpeta / "orden.json")

    def mandar_a_ciegas(self, orden):
        self.orden = None
        self._escribir(orden)

    def quitar_orden(self):
        if self.carpeta:
            (self.carpeta / "orden.json").unlink(missing_ok=True)

    # --- propuestas -------------------------------------------------------------
    def para_la_ia(self, crear=False, carrera=False, rally=False, mojado=False):
        texto = f"""
REGLAJE. Los cambios del coche no los decides tú: los calcula el programa con la telemetría y con lo que diga el piloto, y los cuenta él
después de tu frase. Tú solo traduces lo que nota. Si se queja de cómo va el coche, o pide un reglaje o que le cambies algo, di en una o
dos frases qué has entendido y qué se busca, sin nombrar piezas ni números, y añade una última línea que empiece por {MARCA} con una
lista JSON. Cada elemento es una de estas cosas:
- {{"que": "subvira" o "sobrevira", "fase": "entrada", "medio" o "salida", "curvas": "lentas", "medias" o "rápidas", "cuanto": de 1 a 3}}.
  Subvira: no gira, se va de morro, empuja. Sobrevira: se va de atrás, la trasera está nerviosa, trompea. Si no dice la fase o el tipo de
  curva, no pongas ese campo: no lo supongas. Al frenar o al meter volante es entrada; al dar gas, salida.
- {{"que": "pianos"}} si salta en pianos o baches. {{"que": "toca_suelo"}}. {{"que": "falta_punta"}} si le falta velocidad en recta.
  {{"que": "falta_apoyo"}} si quiere más agarre en rápidas. {{"que": "bloquea_delante"}} o {{"que": "bloquea_detras"}} si bloquea al frenar.
- {{"que": "pedido", "pieza": "...", "eje": "delante" o "detrás", "sentido": "más" o "menos", "cuanto": pasos}} si pide un cambio concreto.
  Piezas: {", ".join(taller.PIEZAS)}. "más" es más duro, más alto, más carga, más presión, más bloqueo, más caída negativa
  o el reparto más adelante.
El bloque "conduccion" ya lo usa el programa por su cuenta: no lo copies aquí. Pon solo lo que haya dicho él con sus palabras. Si pide un reglaje o qué tocar sin decir qué nota, pon {MARCA} [] y el programa usará lo medido.
Si lo que cuenta es un fallo suyo de conducción, o no pide tocar el coche, no pongas esa línea.
"""
        if self.ultimo and self.ultimo.get("detalle"):
            texto += f"Lo último que se le puso al coche, y ya lleva: {self.ultimo['detalle']}.\n"
        if rally:
            texto += 'Es rally: los baches, los saltos y las roderas también van como {"que": "pianos"}. Pregúntale por la superficie si no la sabes.\n'
        if mojado:
            texto += 'La pista está mojada. Si pide un reglaje, o que lo prepare para la lluvia, añade {"que": "falta_apoyo"} y dile que en mojado también ayudan las gomas de lluvia y frenar antes.\n'
        if carrera:
            texto += "Está en carrera: el reglaje no se puede cambiar hasta que acabe. Avísale de que será para después.\n"
        return texto

    @staticmethod
    def _editables(coche):
        return [a for a in coche["ajustes"] if not a.get("readOnly") and a["step"] > 0 and a["max"] > a["min"]
                and not a["name"].startswith(INTOCABLES)]

    # --- el reglaje del que partió el piloto ------------------------------------------
    def _valores(self, coche):
        return {a["name"]: a["value"] for a in self._editables(coche)}

    def _base(self, coche):
        """Mientras el coche lleve lo último que se le puso, la referencia sigue siendo el reglaje original. Si el piloto ha cargado
        otro o lo ha tocado a mano, la referencia pasa a ser ese."""
        guardado = ajustes.leer_json(self.archivo_base, {}, dict).get(f"{coche['coche']}|{coche['pista']}")
        actual = self._valores(coche)
        try:
            if guardado and all(abs(actual[n] - v) < 1e-6 for n, v in guardado["puesto"].items()):
                return guardado["base"]
        except (KeyError, TypeError):
            pass
        return actual

    def _recordar_base(self, coche, base):
        todo = ajustes.leer_json(self.archivo_base, {}, dict)
        todo[f"{coche['coche']}|{coche['pista']}"] = {"base": base, "puesto": self._valores(coche)}
        ajustes.guardar_json(self.archivo_base, dict(list(todo.items())[-40:]))

    # --- propuestas -------------------------------------------------------------
    def preparar(self, sintomas, completo, medido, gomas, rally=False):
        """Calcula los cambios con lo medido y lo que dice el piloto. Devuelve lo que hay que decir."""
        if self.bloqueado():
            return self.bloqueado()
        coche = self.coche()
        mismo = bool(self.ultimo and self.ultimo["donde"] == ((coche["coche"], coche["pista"]) if coche else SIN_VERLO))
        plan = taller.calcular(self._editables(coche) if coche else None, medido, gomas, sintomas, completo,
                               self._base(coche) if coche else None, self.ultimo.get("usadas") if mismo else None, rally)
        if not plan["cambios"]:
            return plan["motivo"]
        texto = self.proponer(plan["cambios"])
        if texto and self.propuesta:
            self.propuesta["busca"], self.usadas = plan["busca"], plan["usadas"]
        return texto or plan["motivo"] or "No encuentro un cambio que valga en este coche."

    def proponer(self, cambios):
        """Valida lo que pide la IA. Devuelve la frase que lo explica, o None si no queda nada válido."""
        coche = self.coche()
        if not coche:
            libres = [{"nombre": c["ajuste"][:60], "cambio": c["cambio"][:60], "por": self._motivo(c)} for c in cambios[:MAXIMO]
                      if isinstance(c.get("ajuste"), str) and isinstance(c.get("cambio"), str)]
            if not libres:
                return None
            frases = [f"{c['nombre']}, {c['cambio']}" for c in libres]
            self.propuesta = {"aplicable": False, "cambios": libres, "texto": "; ".join(frases), "detalle": "; ".join(frases), "hora": time.time()}
            resto = len(frases) - 3
            return "Cambia esto: " + "; ".join(frases[:3]) + (f"; y {resto} más, los tienes en pantalla." if resto > 0 else ".")
        disponibles = {a["name"]: a for a in self._editables(coche)}
        maximo = MAXIMO
        buenos, vistos, ejes = [], set(), 0
        for c in cambios:
            ajuste, pasos = c.get("ajuste"), c.get("pasos")
            if ejes >= maximo or not isinstance(ajuste, str) or isinstance(pasos, bool) or not isinstance(pasos, (int, float)):
                continue
            for derecha, izquierda in (("_RF", "_LF"), ("_RR", "_LR")):
                if ajuste.endswith(derecha) and ajuste[:-3] + izquierda in disponibles:
                    ajuste = ajuste[:-3] + izquierda
            pasos = max(-TOPE, min(TOPE, round(pasos)))
            parte = []
            for nombre in [ajuste] + ([ajuste[:-3] + PAREJAS[ajuste[-3:]]] if ajuste[-3:] in PAREJAS else []):
                a = disponibles.get(nombre)
                if a is None or nombre in vistos:
                    continue
                valor = max(a["min"], min(a["max"], a["value"] + pasos * a["step"]))
                if abs(valor - a["value"]) > 1e-9:
                    vistos.add(nombre)
                    parte.append({"name": nombre, "nombre": nombre_humano(nombre, a["label"]), "antes": a["value"], "value": valor,
                                  "por": self._motivo(c), "area": area(nombre), "de": self._ver(a, a["value"]), "a": self._ver(a, valor)})
            if parte:
                ejes += 1
                buenos += parte
        if not buenos:
            return None
        orden = [n for n, _ in AREAS] + ["otros"]
        buenos.sort(key=lambda c: orden.index(c["area"]))
        self.propuesta = {"aplicable": True, "cambios": buenos, "texto": self.contar(buenos), "detalle": self.detallar(buenos), "coche": coche["coche"],
                          "pista": coche["pista"], "hora": time.time()}
        if self.automatico:
            return f"{self.propuesta['texto']} {self.aplicar()}"
        return f"{self.propuesta['texto']} Ponlo tú, o dale a aplicar y lo pongo yo."

    def poner_gasolina(self, litros):
        """Solo la gasolina, en el menú de reglajes. Devuelve qué ha pasado, o None si aquí no se puede tocar."""
        coche = self.coche()
        a = next((a for a in (coche or {}).get("ajustes", ()) if a["name"].startswith("FUEL") and not a.get("readOnly")), None)
        if not a or coche.get("impuesto") or self.orden or self.bloqueado():
            return None
        valor = max(a["min"], min(a["max"], math.ceil(litros)))
        if abs(valor - a["value"]) < 0.5:
            return f"La gasolina ya está bien: {numero(valor)} litros."
        self._mandar(coche, [{"name": a["name"], "value": valor}], "gasolina")
        self.orden["litros"] = valor
        return f"Pongo {numero(valor)} litros." if coche["editable"] else f"Pongo {numero(valor)} litros en cuanto abras el menú de reglajes."

    # --- de otra persona ------------------------------------------------------------
    def para_compartir(self, de, mejor):
        coche = self.coche()
        if not coche:
            raise ValueError(self.garaje.falta() if self.en_garaje else "Para compartir tu reglaje, entra en Assetto Corsa con ese coche y ábrelo en boxes.")
        return {"tipo": "reglaje", "de": de, "juego": self.garaje.juego if coche.get("rally") else "AssettoCorsa", "nombre": coche.get("nombre") or coche["coche"], "coche": coche["coche"], "coche_nombre": coche.get("nombre") or "", "pista": coche["pista"], "mejor": mejor, "ajustes": self._valores(coche)}

    def recibir(self, d):
        """Lo deja como propuesta: el piloto ve cada cambio y decide si lo pone. Lo que no exista en su coche o se salga de lo permitido no se toca."""
        coche = self.coche()
        nombres = {"AssettoCorsa": "Assetto Corsa", **{g.juego: g.nombre_juego for g in self.garajes}}
        if d["juego"] not in nombres:
            raise ValueError("Los reglajes de ese juego no los sé poner.")
        if d["juego"] != (self.garaje.juego if self.en_garaje else "AssettoCorsa"):
            raise ValueError(f"Ese reglaje es de {nombres[d['juego']]}. Abre ese juego y vuelve a darle.")
        if not coche:
            raise ValueError(self.falta())
        if coche["coche"] != d["coche"]:
            raise ValueError(f"Ese reglaje es para {d['coche_nombre'] or d['coche']}, y ahora llevas otro coche.")
        cuantos = self._hacia(coche, d["ajustes"])
        if not cuantos:
            raise ValueError("Ya llevas ese mismo reglaje.")
        self.usadas = {}
        return cuantos

    # --- los que ya ha probado ------------------------------------------------------------
    def _hacia(self, coche, valores, busca=()):
        """Deja propuesto lo que hay que cambiar para acabar con esos valores. Devuelve cuántos cambios son."""
        cambios = []
        for a in self._editables(coche):
            if a["name"] not in valores:
                continue
            valor = min(a["max"], max(a["min"], valores[a["name"]]))
            valor = min(a["max"], a["min"] + round((valor - a["min"]) / a["step"]) * a["step"])
            if abs(valor - a["value"]) > 1e-6:
                cambios.append({"name": a["name"], "nombre": nombre_humano(a["name"], a["label"]), "antes": a["value"], "value": valor, "por": "", "area": area(a["name"]), "de": self._ver(a, a["value"]), "a": self._ver(a, valor)})
        if not cambios:
            return 0
        orden = [n for n, _ in AREAS] + ["otros"]
        cambios.sort(key=lambda c: orden.index(c["area"]))
        self.propuesta = {"aplicable": True, "cambios": cambios, "texto": self.contar(cambios), "detalle": self.detallar(cambios), "coche": coche["coche"], "pista": coche["pista"], "hora": time.time(), "busca": list(busca)}
        return len({c["nombre"] for c in cambios})

    def lleva(self):
        """(valores, ficha para enseñar) del reglaje que lleva ahora, o None si no se puede leer.
        En pista el juego puede no dar los ajustes: vale lo último que se vio en boxes con ese coche y en ese circuito."""
        coche, app = self.coche(), self.app()
        if not coche:
            return self._visto[1] if app and self._visto and self._visto[0] == (app.get("coche"), app.get("pista")) else None
        orden = [n for n, _ in AREAS] + ["otros"]
        ficha = {nombre_humano(a["name"], a["label"]): (area(a["name"]), self._ver(a, a["value"])) for a in self._editables(coche)}
        self._visto = ((coche["coche"], coche["pista"]), (self._valores(coche), sorted(([zona, nombre, valor] for nombre, (zona, valor) in ficha.items()), key=lambda f: orden.index(f[0]))))
        return self._visto[1]

    def volver_a(self, valores):
        """Propone un reglaje guardado. Lo que ese coche no tenga, no se toca."""
        coche = self.coche()
        if self.bloqueado():
            raise ValueError(self.bloqueado())
        if not coche:
            raise ValueError(self.falta())
        self.usadas = {}
        return self._hacia(coche, valores)

    def corregir(self, bueno, medido, gomas, malas):
        """El siguiente paso cuando el último no ha funcionado: se parte del mejor que hay y se prueba otra cosa, sin tocar lo que ya se vio que empeora.
        Devuelve (cuántos cambios respecto a lo que lleva, si además de volver prueba algo nuevo)."""
        coche = self.coche()
        if not coche or self.bloqueado():
            return 0, False
        partida = [{**a, "value": bueno.get(a["name"], a["value"])} for a in self._editables(coche)]
        plan = taller.calcular([a for a in partida if a["name"] not in malas], medido, gomas, [], False, bueno)
        nuevos = self._en_pasos(plan["cambios"], partida)
        self.usadas = plan["usadas"]
        return self._hacia(coche, {**bueno, **nuevos}, plan["busca"] if nuevos else ()), bool(nuevos)

    @staticmethod
    def _en_pasos(cambios, ajustes_):
        """{ajuste: valor} de lo que pide el taller, con la rueda de al lado igual."""
        por, r = {a["name"]: a for a in ajustes_}, {}
        for c in cambios:
            nombre, pasos = c.get("ajuste"), c.get("pasos")
            if nombre not in por or not isinstance(pasos, (int, float)):
                continue
            for x in [nombre] + ([nombre[:-3] + PAREJAS[nombre[-3:]]] if nombre[-3:] in PAREJAS else []):
                if x in por:
                    a = por[x]
                    r[x] = max(a["min"], min(a["max"], a["value"] + max(-TOPE, min(TOPE, round(pasos))) * a["step"]))
        return {k: v for k, v in r.items() if abs(v - por[k]["value"]) > 1e-9}

    @staticmethod
    def _ver(a, valor):
        if a.get("ver"):
            return a["ver"](valor)
        if a.get("items") and 0 <= valor < len(a["items"]):
            return a["items"][int(valor)]
        return numero(round(valor * a["mult"], 3)) + ("" if not a["units"] else a["units"] if a["units"] in ("%", "°") else " " + a["units"])

    @staticmethod
    def _motivo(cambio):
        return " ".join(cambio["por"].split())[:80] if isinstance(cambio.get("por"), str) else ""

    @staticmethod
    def detallar(cambios):
        cuanto = lambda c: c["a"] if c["a"].endswith((" más", " menos")) else f"de {c['de']} a {c['a']}"   # «2 clics más» ya lo dice todo
        return "; ".join({c["nombre"]: f"{c['nombre']}, {cuanto(c)}" for c in cambios}.values())

    @classmethod
    def contar(cls, cambios):
        """Lo que se dice por radio. Una lista larga no hay quien la siga conduciendo: se dicen las zonas y el resto va en pantalla."""
        cuantos = len({c["nombre"] for c in cambios})
        if cuantos <= 3:
            return f"Cambio {cls.detallar(cambios)}."
        zonas = list(dict.fromkeys(c["area"] for c in cambios))
        return f"Son {cuantos} cambios, en {', '.join(zonas[:-1]) + ' y ' + zonas[-1] if len(zonas) > 1 else zonas[0]}. Los tienes en pantalla."

    @staticmethod
    def _clave(cambio):
        return cambio.get("name") or cambio["nombre"]

    def _quitar_de_la_lista(self, p, van):
        """Deja en pantalla solo lo que falta por poner. Devuelve cuántos cambios quedan, contando como uno las dos ruedas de un eje."""
        p.setdefault("todos", p["cambios"])
        p["cambios"] = [c for c in p["cambios"] if self._clave(c) not in van]
        if not p["cambios"]:
            self.propuesta = None
            return 0
        p["detalle"] = self.detallar(p["cambios"]) if p["aplicable"] else "; ".join(f"{c['nombre']}, {c['cambio']}" for c in p["cambios"])
        p["texto"] = self.contar(p["cambios"]) if p["aplicable"] else p["detalle"]
        return len({c["nombre"] for c in p["cambios"]})

    def aplicar(self, cuales=None):
        """cuales: los que ha elegido, si los va poniendo de uno en uno. Sin decirlo, todos."""
        p, coche = self.propuesta, self.coche()
        if self.bloqueado():
            return self.bloqueado()
        if not p:
            return "No tengo ningún cambio pendiente."
        van = [c for c in p["cambios"] if cuales is None or self._clave(c) in cuales]
        if not van:
            return "Ese cambio ya no está en la lista."
        if not p["aplicable"]:   # lo ha puesto él, y lo dice: desde aquí se sigue afinando
            p["hechos"] = [*p.get("hechos", ()), *(f"{c['nombre']}, {c['cambio']}" for c in van)]
            self.ultimo = {"hechos": [], "donde": SIN_VERLO, "detalle": "; ".join(p["hechos"]), "usadas": self.usadas}
            quedan = self._quitar_de_la_lista(p, {self._clave(c) for c in van})
            return (f"Apuntado. Quedan {quedan}." if quedan > 1 else "Apuntado. Queda uno.") if quedan else "Apuntado. Da tres vueltas y me cuentas cómo va ahora."
        if not coche:
            return self.garaje.falta() if self.en_garaje else "No veo el juego. Tiene que estar abierto y con la app Spotter IA."
        if (coche["coche"], coche["pista"]) != (p["coche"], p["pista"]):
            self.propuesta = None
            return "Ese cambio era para otro coche o circuito. Pídeme uno nuevo."
        if coche.get("impuesto"):
            return "Esta sesión no deja cambiar el reglaje."
        base = self._base(coche)
        if cuales is not None and self.orden and self.orden["motivo"] == "aplicar" and self.orden.get("lista") == p["hora"]:   # aún no ha podido poner los de antes: van juntos
            ya = {c["name"] for c in self.orden["cambios"]}
            van = [c for c in p["cambios"] if c in van or c["name"] in ya]
        self._mandar(coche, van, "aplicar")
        usadas = self.usadas if cuales is None else {k: v for k, v in self.usadas.items() if any(c["name"].startswith(k[0]) for c in van)}
        self.orden.update(detalle=self.detallar(van), base=base, usadas=usadas, lista=p["hora"])
        if coche.get("rally"):
            return self.garaje.poniendo if coche["editable"] else self.garaje.cierra
        return "Lo estoy poniendo." if coche["editable"] else "Entra en boxes y abre el menú de reglajes, que lo pongo yo."

    def deshacer(self):
        if self.bloqueado():
            return self.bloqueado()
        if self.orden and self.orden.get("rally"):
            self.garaje.olvidar()
            self.orden = None
            return "Cancelado, no toco nada."
        if self.orden:
            self._escribir({**self.orden, "id": self.orden["id"] + "x", "cancelada": True})
            self.orden = None
            return "Cancelado, no toco nada."
        coche = self.coche()
        if not self.ultimo or self.ultimo["donde"] == SIN_VERLO:
            return "No hay ningún cambio mío que deshacer."
        if not coche or (coche["coche"], coche["pista"]) != self.ultimo["donde"]:
            return "Ese cambio era de otro coche o circuito."
        base = self._base(coche)
        self._mandar(coche, [{"name": h["name"], "value": h["antes"]} for h in self.ultimo["hechos"]], "deshacer")
        self.orden["base"] = base
        if coche.get("rally"):
            return "Lo dejo como estaba." if coche["editable"] else self.garaje.cierra
        return "Lo dejo como estaba." if coche["editable"] else "Entra en boxes y abre el menú de reglajes, y lo dejo como estaba."

    def novedades(self):
        """Mira si el juego ha contestado. Devuelve lo que hay que decir, o None."""
        if not self.orden:
            return None
        rally = self.orden.get("rally")
        coche = self.garaje.coche_fijo() if rally else self.coche()
        r = (self.garaje.respuesta if rally else (coche or {}).get("respuesta")) or {}
        if r.get("id") != self.orden["id"]:
            return None
        orden, self.orden = self.orden, None
        motivo, detalle = orden["motivo"], orden.get("detalle", "")
        if not rally:
            (self.carpeta / "orden.json").unlink(missing_ok=True)
        if r.get("error"):
            return r["error"]
        if not coche:
            return None
        if motivo == "gasolina":
            return f"Gasolina puesta: {numero(orden['litros'])} litros."
        if orden.get("base"):
            self._recordar_base(coche, orden["base"])
        p = self.propuesta
        if motivo == "deshacer":
            if p and self.ultimo and p["hora"] == self.ultimo.get("lista"):   # los que se habían puesto de esta lista vuelven a ella
                p.update(cambios=p["todos"], hechos=[], texto=self.contar(p["todos"]), detalle=self.detallar(p["todos"]))
            self.ultimo = None
            return self.garaje.deshecho if rally else f"Ya está como antes, y guardado como {NOMBRE}."
        # De uno en uno, «Deshacer» los quita todos: de cada ajuste vale lo que había antes del primero.
        antes = self.ultimo if self.ultimo and self.ultimo.get("lista") == orden.get("lista") else {"hechos": [], "usadas": {}, "detalle": ""}
        ya = {h["name"] for h in antes["hechos"]}
        self.ultimo = {"hechos": [*antes["hechos"], *(h for h in r["hechos"] if h["name"] not in ya)], "donde": (coche["coche"], coche["pista"]), "detalle": "; ".join(x for x in (antes["detalle"], detalle) if x),
                       "usadas": {**antes["usadas"], **(orden.get("usadas") or {})}, "lista": orden.get("lista")}
        quedan = self._quitar_de_la_lista(p, {c["name"] for c in orden["cambios"]}) if p and p["hora"] == orden.get("lista") else 0
        if quedan:
            return f"Hecho. Quedan {quedan}." if quedan > 1 else "Hecho. Queda uno."
        if rally:
            return self.garaje.hecho
        return f"Hecho. Está puesto y guardado como {NOMBRE}. Sal, da tres vueltas y me cuentas."

    def estado(self):
        coche = self.coche()
        return {"automatico": self.automatico, "instalada": self.carpeta is not None, "conectado": bool(coche),
                "editable": bool(coche and coche["editable"]), "impuesto": bool(coche and coche.get("impuesto")),
                "propuesta": self.propuesta, "esperando": self.orden is not None, "en_espera": [c["name"] for c in self.orden["cambios"]] if self.orden and self.orden["motivo"] == "aplicar" else [], "deshacer": self.ultimo is not None and self.ultimo["donde"] != SIN_VERLO,
                "coche": coche.get("nombre") if coche else None, "rally": self.garaje.estado() if self.garaje else None, "pista": coche.get("pista") if coche else None}
