"""Cambios de reglaje: qué propone el ingeniero, quién los aplica y cómo se deshacen."""
import json
import re
import time
from pathlib import Path

import ajustes

NOMBRE = "Spotter IA"
MARCA = "CAMBIOS:"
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
    "STEER_ASSIST": "asistencia de dirección"}

# Zonas del coche. Un reglaje de verdad reparte los cambios entre varias.
AREAS = (("alerones", ("WING",)), ("muelles y alturas", ("SPRING_RATE", "ROD_LENGTH", "PACKER_RANGE", "BUMP_STOP")), ("amortiguadores", ("DAMP",)),
         ("caídas y convergencias", ("CAMBER", "TOE_OUT")), ("presiones", ("PRESSURE",)), ("diferencial", ("DIFF",)),
         ("frenos", ("FRONT_BIAS", "BRAKE")), ("cambio de marchas", ("FINAL", "GEAR", "INTERNAL_GEAR")), ("barras estabilizadoras", ("ARB",)))
MAXIMO = {False: 6, True: 14}   # ajustes por propuesta: consulta normal y reglaje completo
TOPE = {False: 3, True: 5}      # pasos por ajuste
PIDE_COMPLETO = re.compile(r"\b(cr[eé]a\w*|haz\w*|hacer\w*|prep[aá]ra\w*|m[oó]nta\w*|(dame|quiero|necesito)\b.{0,15}\b(un|otro))\b.{0,40}\b(reglajes?|set[\s-]?ups?)\b"
                           r"|\b(reglaje|set[\s-]?up)\b.{0,25}\b(completo|entero|complejo|nuevo|desde cero|a fondo)\b", re.I)

# Qué pasa al SUBIR el número de cada ajuste. Sin esto la IA acierta la zona pero a veces la mueve al revés.
EFECTOS = {
    "ARB_FRONT": "subvira más, responde antes", "ARB_REAR": "subvira menos, trasera más nerviosa y con menos tracción",
    "SPRING_RATE delante": "menos agarre delante, subvira más; aguanta mejor el morro al frenar",
    "SPRING_RATE detrás": "menos agarre y tracción detrás, sobrevira más",
    "ROD_LENGTH delante": "morro más alto: subvira más, menos riesgo de tocar el suelo",
    "ROD_LENGTH detrás": "trasera más alta: gira más y es menos estable",
    "PACKER_RANGE": "más recorrido libre antes del tope: más agarre en apoyo, más riesgo de tocar el suelo",
    "BUMP_STOP_RATE": "tope más duro: ese eje pierde agarre de golpe al llegar a él",
    "DAMP_BUMP delante": "el morro baja más despacio al frenar: subvira más al entrar",
    "DAMP_BUMP detrás": "la trasera se asienta más despacio al acelerar: menos tracción al salir",
    "DAMP_REBOUND delante": "el morro se levanta más despacio al acelerar: subvira menos al salir",
    "DAMP_REBOUND detrás": "la trasera se levanta más despacio al frenar: transición más lenta al entrar",
    "DAMP_FAST_BUMP": "ese eje va más seco en baches y pianos, con menos agarre sobre ellos",
    "DAMP_FAST_REBOUND": "ese eje tarda más en volver a apoyar tras baches y pianos",
    "CAMBER": "menos caída negativa: menos agarre de ese eje en apoyo, interior menos caliente",
    "TOE_OUT delante": "más abierta: entra mejor en curva, menos estable en recta",
    "TOE_OUT detrás": "más abierta: trasera más suelta e inestable (bajar la hace más estable y con más tracción)",
    "PRESSURE": "sube la temperatura del centro frente a los bordes",
    "DIFF_POWER": "más bloqueo al acelerar: subvira más a gas y, si patina, la trasera se va más de golpe (bajar: salida más progresiva)",
    "DIFF_COAST": "más bloqueo al soltar gas: más estable al entrar pero subvira más (bajar: gira más al entrar)",
    "DIFF_PRELOAD": "más estable al pasar de freno a gas, pero subvira más",
    "FRONT_BIAS": "más freno delante: más estable al frenar, subvira más al entrar",
    "BRAKE_POWER_MULT": "frena más fuerte y bloquea antes"}
ALERONES = {"delante": "más giro en curvas RÁPIDAS (en lentas no se nota)", "detrás": "trasera más estable en curvas RÁPIDAS y menos velocidad punta"}

GUIA = """Cómo decidir:
- Mira en qué fase y a qué velocidad falla. Entrada: frenos, diferencial en retención, amortiguadores, convergencia. A mitad de curva: muelles,
  alturas, caídas, barras. Salida: diferencial en aceleración, muelles y amortiguadores traseros. Solo en rápidas: alerones. Velocidad punta: alerones y marchas.
- Cada ajuste de la lista dice qué pasa al SUBIR su número; bajarlo hace lo contrario. Repasa uno por uno que vaya en la dirección que buscas.
  No pongas ninguno que empeore algo de lo que se queja el piloto o de lo que sale en "conduccion".
- Los cambios se ayudan entre sí, no se anulan. Las barras son un retoque fino, no la respuesta a todo: no propongas solo barras.
- Gomas, orientativo: interior de 5 a 12 grados más caliente que el exterior está bien (si es más, sobra caída negativa; si es menos, falta). Centro a menos de
  3 grados de la media de los bordes está bien (si es más caliente, sobra presión; si es más frío, falta). Si está bien, no lo toques. Mira cada eje por separado.
- No digas que has medido algo que no está en los datos. Si el fallo es de los hábitos del piloto o de una sola curva, es de conducción: dilo y no toques
  el coche."""


def efecto(ajuste, etiqueta=""):
    base, eje = partir(ajuste)
    if base.startswith("WING"):
        return ALERONES.get(eje_del_aleron(etiqueta), "más carga en ese alerón: más agarre en curvas rápidas y menos punta")
    return EFECTOS.get(f"{base} {eje}") or EFECTOS.get(base, "")


def partir(ajuste):
    if ajuste[-3:] in ("_LF", "_RF"):
        return ajuste[:-3], "delante"
    if ajuste[-3:] in ("_LR", "_RR"):
        return ajuste[:-3], "detrás"
    return ajuste, ""


def eje_del_aleron(etiqueta):
    """El número del alerón no dice cuál es: cambia con cada coche. Solo vale el nombre que le pone el juego."""
    t = etiqueta.lower()
    return "delante" if re.search(r"front|delant|splitter|canard", t) else "detrás" if re.search(r"rear|tras|gurney", t) else ""


def area(ajuste):
    return next((n for n, prefijos in AREAS if ajuste.startswith(prefijos)), "otros")


def al_reves(ajuste, pasos, gomas):
    """Si las temperaturas medidas dicen lo contrario que el cambio. La IA a veces confunde el signo de la caída."""
    base, eje = partir(ajuste)
    ruedas = [r for nombre, r in gomas.items() if nombre.startswith({"delante": "delant", "detrás": "tras"}.get(eje, "-"))]
    if not ruedas or base not in ("CAMBER", "PRESSURE"):
        return False
    media = lambda dato: sum(r[dato] for r in ruedas) / len(ruedas)
    if base == "CAMBER":
        return pasos < 0 and media("interior_menos_exterior") > 12 or pasos > 0 and media("interior_menos_exterior") < 5
    return pasos > 0 and media("centro_menos_media_de_bordes") > 3 or pasos < 0 and media("centro_menos_media_de_bordes") < -3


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
    """Divide la respuesta de la IA en lo que se dice, los cambios del coche, lo que quiere recordar y la parada."""
    listas = {MARCA: [], RECUERDO: [], PARADA: []}
    trozos = re.split(f"({MARCA}|{RECUERDO}|{PARADA})", texto)
    dicho = trozos[0].strip()
    for marca, resto in zip(trozos[1::2], trozos[2::2]):
        m = re.search(r"\[.*\]", resto, re.S)
        try:
            lista = json.loads(m.group(0)) if m else []
        except ValueError:
            lista = []
        listas[marca] += lista if isinstance(lista, list) else []
    return dicho, [c for c in listas[MARCA] if isinstance(c, dict)], [r for r in listas[RECUERDO] if isinstance(r, str)], \
        next((p for p in listas[PARADA] if isinstance(p, dict)), None)


def numero(x):
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",") if x % 1 else str(int(x))


class Reglaje:
    def __init__(self, archivo_modo, archivo_ruta):
        self.archivo_modo, self.archivo_ruta = archivo_modo, archivo_ruta
        self.propuesta = None   # {"cambios": [...], "texto": str, "aplicable": bool}
        self.orden = None       # lo que se ha mandado al juego y aún no ha contestado
        self.ultimo = None      # lo último aplicado, para deshacer

    # --- quién aplica ---------------------------------------------------------
    @property
    def automatico(self):
        return ajustes.leer(self.archivo_modo) == "ia"

    def poner_modo(self, automatico):
        ajustes.guardar(self.archivo_modo, "ia" if automatico else "yo")

    def limpiar(self):
        """Una orden de otro día no debe aplicarse sola al abrir el juego."""
        if self.carpeta:
            for archivo in ("orden.json", "parada.json"):
                (self.carpeta / archivo).unlink(missing_ok=True)

    # --- conexión con la app de Assetto Corsa -----------------------------------
    @property
    def carpeta(self):
        if not self.archivo_ruta.exists():
            return None
        ruta = Path(self.archivo_ruta.read_text(encoding="utf-8-sig").strip())
        return ruta if ruta.is_dir() else None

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
        datos = self.app()
        return datos if datos and datos.get("ajustes") else None

    def _mandar(self, coche, cambios, motivo):
        self.orden = {"id": f"{time.time():.3f}", "coche": coche["coche"], "pista": coche["pista"], "motivo": motivo,
                      "cambios": [{"name": c["name"], "value": c["value"]} for c in cambios]}
        self._escribir(self.orden)

    def _escribir(self, orden):
        # Se escribe aparte y se cambia de golpe para que el juego nunca lea medio archivo.
        temporal = self.carpeta / "orden.tmp"
        temporal.write_text(json.dumps(orden), encoding="utf-8")
        temporal.replace(self.carpeta / "orden.json")

    # --- propuestas -------------------------------------------------------------
    def para_la_ia(self, crear=False, carrera=False):
        maximo, pasos = MAXIMO[crear], TOPE[crear]
        coche = self.coche()
        texto = ("\nREGLAJE. Si el piloto se queja de cómo va el coche, o pide un reglaje o cambiarlo, decide los cambios con lo que "
                 "dice y con el bloque \"conduccion\". Di en una o dos frases qué notas y qué buscas, sin recitar los números de los "
                 f"cambios, y añade una última línea que empiece por {MARCA} con una lista JSON de como mucho {maximo} cambios. "
                 "Si no toca cambiar el coche, no pongas esa línea.\n" + GUIA + "\n")
        if crear:
            texto += (f"Quiere un reglaje COMPLETO: entre 8 y {maximo} cambios, en al menos cuatro zonas distintas (todas las que el coche deje tocar y "
                      "tengan sentido), que formen un conjunto pensado para este coche, este circuito y lo que cuenta el piloto. Con problemas de entrada o de salida, piensa "
                      "también en amortiguadores y reparto de frenada. Si aún no hay "
                      "datos de sus vueltas, parte de lo que se sabe de ese circuito y ese tipo de coche, y di que es un punto de partida.\n")
        else:
            texto += "Lo normal son de 3 a 6 cambios en dos o tres zonas que ataquen el problema juntas. Uno solo, únicamente si es un detalle.\n"
        if self.ultimo:
            texto += f"Lo último que le pusiste al coche, y ya lleva: {self.ultimo['detalle']}. No lo repitas sin más: si no bastó, prueba en otra zona.\n"
        if carrera:
            texto += "Está en carrera: el reglaje no se puede cambiar hasta que acabe. Avísale de que será para después.\n"
        if not coche:
            return texto + ('No puedes ver el reglaje actual. Formato: [{"ajuste": "alerón trasero", '
                            '"cambio": "dos clics más", "por": "más apoyo en rápidas"}]\n')
        lista = []
        for a in self._editables(coche):
            fin = a["name"][-3:]
            if fin in ("_RF", "_RR") and any(x["name"] == a["name"][:-3] + ("_LF" if fin == "_RF" else "_LR") for x in coche["ajustes"]):
                continue
            actual = a["items"][int(a["value"])] if a.get("items") and 0 <= a["value"] < len(a["items"]) else numero(a["value"] * a["mult"]) + a["units"]
            abajo, arriba = round((a["value"] - a["min"]) / a["step"]), round((a["max"] - a["value"]) / a["step"])
            lista.append(f'{a["name"]} | {area(a["name"])} | {nombre_humano(a["name"], a["label"])} | ahora {actual} | paso {numero(a["step"] * a["mult"])} '
                         f'| puede bajar {abajo} y subir {arriba}' + (f' | al subir: {efecto(a["name"], a["label"])}' if efecto(a["name"], a["label"]) else ""))
        return texto + (f'Formato: [{{"ajuste": "WING_1", "pasos": 2, "por": "más apoyo en rápidas"}}]. "por" es el motivo, en menos de '
                        f'ocho palabras. Los pasos positivos suben el número; como mucho {pasos} por ajuste y 3 en presiones. '
                        "Los que acaban en _LF o _LR cambian las dos ruedas del eje. Usa solo nombres de esta lista:\n" + "\n".join(lista) + "\n")

    @staticmethod
    def _editables(coche):
        return [a for a in coche["ajustes"] if not a.get("readOnly") and a["step"] > 0 and a["max"] > a["min"]
                and not a["name"].startswith(INTOCABLES)]

    def falta_repartir(self, cambios, crear=False):
        """Lo que hay que decirle a la IA si se ha quedado corta, o None. Solo cuenta lo que de verdad se puede tocar."""
        coche = self.coche()
        nombres = {a["name"] for a in self._editables(coche)} if coche else None
        pedidos = [str(c.get("ajuste", "")) for c in cambios]
        if nombres is None:
            if len(cambios) >= (6 if crear else 2) or not crear and not all("barra" in p.lower() for p in pedidos):
                return None
            return "Te has quedado corto. Reparte los cambios entre varias zonas del coche, no solo las barras."
        hay = {area(n) for n in nombres}
        tocadas = {area(p) for p in pedidos if p in nombres}
        if len(tocadas) >= min(4, len(hay)) if crear else tocadas != {"barras estabilizadoras"} or len(hay) == 1:
            return None
        return (f"Te has quedado corto: solo tocas {', '.join(sorted(tocadas)) or 'ajustes que no existen'}. Este coche también deja tocar "
                f"{', '.join(sorted(hay - tocadas))}. Repite la respuesta entera con un conjunto de cambios más completo.")

    def proponer(self, cambios, crear=False, gomas=None):
        """Valida lo que pide la IA. Devuelve la frase que lo explica, o None si no queda nada válido."""
        coche = self.coche()
        if not coche:
            libres = [{"nombre": c["ajuste"][:60], "cambio": c["cambio"][:60], "por": self._motivo(c)} for c in cambios[:MAXIMO[crear]]
                      if isinstance(c.get("ajuste"), str) and isinstance(c.get("cambio"), str)]
            if not libres:
                return None
            frases = [f"{c['nombre']}, {c['cambio']}" for c in libres]
            self.propuesta = {"aplicable": False, "cambios": libres, "texto": "; ".join(frases), "detalle": "; ".join(frases), "hora": time.time()}
            resto = len(frases) - 3
            return "Cambia esto: " + "; ".join(frases[:3]) + (f"; y {resto} más, los tienes en pantalla." if resto > 0 else ".")
        disponibles = {a["name"]: a for a in self._editables(coche)}
        maximo = MAXIMO[crear]
        buenos, vistos, ejes = [], set(), 0
        for c in cambios:
            ajuste, pasos = c.get("ajuste"), c.get("pasos")
            if ejes >= maximo or not isinstance(ajuste, str) or isinstance(pasos, bool) or not isinstance(pasos, (int, float)):
                continue
            for derecha, izquierda in (("_RF", "_LF"), ("_RR", "_LR")):
                if ajuste.endswith(derecha) and ajuste[:-3] + izquierda in disponibles:
                    ajuste = ajuste[:-3] + izquierda
            tope = 3 if ajuste.startswith("PRESSURE") else TOPE[crear]
            pasos = max(-tope, min(tope, round(pasos)))
            if al_reves(ajuste, pasos, gomas or {}):
                continue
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

    @staticmethod
    def _ver(a, valor):
        if a.get("items") and 0 <= valor < len(a["items"]):
            return a["items"][int(valor)]
        return numero(round(valor * a["mult"], 3)) + ("" if not a["units"] else a["units"] if a["units"] in ("%", "°") else " " + a["units"])

    @staticmethod
    def _motivo(cambio):
        return " ".join(cambio["por"].split())[:80] if isinstance(cambio.get("por"), str) else ""

    @staticmethod
    def detallar(cambios):
        return "; ".join({c["nombre"]: f"{c['nombre']}, de {c['de']} a {c['a']}" for c in cambios}.values())

    @classmethod
    def contar(cls, cambios):
        """Lo que se dice por radio. Una lista larga no hay quien la siga conduciendo: se dicen las zonas y el resto va en pantalla."""
        cuantos = len({c["nombre"] for c in cambios})
        if cuantos <= 3:
            return f"Cambio {cls.detallar(cambios)}."
        zonas = list(dict.fromkeys(c["area"] for c in cambios))
        return f"Son {cuantos} cambios, en {', '.join(zonas[:-1]) + ' y ' + zonas[-1] if len(zonas) > 1 else zonas[0]}. Los tienes en pantalla."

    def aplicar(self):
        p, coche = self.propuesta, self.coche()
        if not p:
            return "No tengo ningún cambio pendiente."
        if not p["aplicable"]:
            return "En este juego no puedo tocar el reglaje. Tienes que ponerlo tú."
        if not coche:
            return "No veo el juego. Tiene que estar abierto y con la app Spotter IA."
        if (coche["coche"], coche["pista"]) != (p["coche"], p["pista"]):
            self.propuesta = None
            return "Ese cambio era para otro coche o circuito. Pídeme uno nuevo."
        if coche.get("impuesto"):
            return "Esta sesión no deja cambiar el reglaje."
        self._mandar(coche, p["cambios"], "aplicar")
        self.orden["detalle"] = p["detalle"]
        return "Lo estoy poniendo." if coche["editable"] else "Entra en boxes y abre el menú de reglajes, que lo pongo yo."

    def deshacer(self):
        if self.orden:
            self._escribir({**self.orden, "id": self.orden["id"] + "x", "cancelada": True})
            self.orden = None
            return "Cancelado, no toco nada."
        coche = self.coche()
        if not self.ultimo:
            return "No hay ningún cambio mío que deshacer."
        if not coche or (coche["coche"], coche["pista"]) != self.ultimo["donde"]:
            return "Ese cambio era de otro coche o circuito."
        self._mandar(coche, [{"name": h["name"], "value": h["antes"]} for h in self.ultimo["hechos"]], "deshacer")
        return "Lo dejo como estaba." if coche["editable"] else "Entra en boxes y abre el menú de reglajes, y lo dejo como estaba."

    def novedades(self):
        """Mira si el juego ha contestado. Devuelve lo que hay que decir, o None."""
        if not self.orden:
            return None
        coche = self.coche()
        r = (coche or {}).get("respuesta") or {}
        if r.get("id") != self.orden["id"]:
            return None
        motivo, detalle, self.orden = self.orden["motivo"], self.orden.get("detalle", ""), None
        (self.carpeta / "orden.json").unlink(missing_ok=True)
        if r.get("error"):
            return r["error"]
        if motivo == "deshacer":
            self.ultimo = None
            return f"Ya está como antes, y guardado como {NOMBRE}."
        self.ultimo = {"hechos": r["hechos"], "donde": (coche["coche"], coche["pista"]), "detalle": detalle}
        self.propuesta = None
        return f"Hecho. Está puesto y guardado como {NOMBRE}. Sal, da tres vueltas y me cuentas."

    def estado(self):
        coche = self.coche()
        return {"automatico": self.automatico, "instalada": self.carpeta is not None, "conectado": bool(coche),
                "editable": bool(coche and coche["editable"]), "impuesto": bool(coche and coche.get("impuesto")),
                "propuesta": self.propuesta, "esperando": self.orden is not None, "deshacer": self.ultimo is not None,
                "coche": coche.get("nombre") if coche else None, "pista": coche.get("pista") if coche else None}
