"""El cuaderno de notas del copiloto: qué hay en la carretera y con qué palabras se dice. Cómo suena es cosa de interprete.py.

Solo se apunta lo que se puede medir en la pasada: el dibujo de la curva, la altura del terreno, la inclinación del coche y la velocidad. Lo que ningún juego cuenta
(si se puede cortar, si está sucio, por dónde ir o si cambia el piso) no se inventa: lo pone el piloto en la nota o lo dicta."""
import re

import numpy as np

import numeros

# Cada cosa que se puede decir de una curva o de un sitio: de qué tipo es y desde qué nivel de detalle se canta. Lo que pone el piloto a mano se dice siempre.
RASGOS = {
    "frena": ("aviso", 1), "ojo": ("aviso", 1), "larga": ("forma", 2), "muy_larga": ("forma", 2), "corta": ("forma", 3),
    "sobre": ("terreno", 2), "cierra": ("trazado", 1), "cierra_fin": ("trazado", 1), "abre": ("trazado", 2), "abre_fin": ("trazado", 3), "contra": ("terreno", 2), "ciega": ("peligro", 1),
    "no_cortar": ("peligro", 1), "cortar": ("orden", 2), "interior": ("orden", 2), "exterior": ("orden", 2), "sucio": ("peligro", 1), "asfalto": ("terreno", 1), "tierra": ("terreno", 1), "nieve": ("terreno", 1), "fondo": ("orden", 2),
}
# Los que pone el piloto, porque ningún juego los manda. Los demás también los puede añadir o quitar.
SOLO_A_MANO = ("no_cortar", "cortar", "interior", "exterior", "sucio", "asfalto", "tierra", "nieve")
CUANTOS = {1: 1, 2: 2, 3: 4}      # adjetivos por curva según el detalle: más no da tiempo a oírlos
JUNTAS = 45                       # dos curvas más cerca que esto se cantan de un tirón
PALABRAS = {
    "es": {"derecha": "derecha", "izquierda": "izquierda", "horquilla": "horquilla", "abre": "abre", "cierra": "se cierra", "larga": "larga", "a": "para", "salto": "salto", "fondo": "a fondo", "cuidado": "ojo", "grados": ("cerradísima", "muy cerrada", "cerrada", "media", "abierta", "rápida"),
           "muy_larga": "muy larga", "corta": "corta", "cierra_fin": "cierra al final", "abre_fin": "abre al final", "rasante": "rasante", "sobre": "sobre rasante", "ciega": "sin visibilidad", "compresion": "compresión", "contra": "contraperalte", "no_cortar": "no cortar", "cortar": "cortar", "sucio": "muy sucio",
           "interior": "mantén interior", "exterior": "mantén exterior", "frena": "frena", "asfalto": "cambia a asfalto", "tierra": "cambia a tierra", "nieve": "cambia a nieve", "enlaza": "enlaza", "y": "y", "seguida": "seguida de", "ya": "inmediatamente"},
    "en": {"derecha": "right", "izquierda": "left", "horquilla": "hairpin", "abre": "opens", "cierra": "tightens", "larga": "long", "a": "into", "salto": "jump", "fondo": "flat", "cuidado": "caution", "grados": ("very tight", "tight", "slow", "medium", "open", "fast"),
           "muy_larga": "very long", "corta": "short", "cierra_fin": "tightens late", "abre_fin": "opens late", "rasante": "crest", "sobre": "over crest", "ciega": "blind", "compresion": "compression", "contra": "off camber", "no_cortar": "don't cut", "cortar": "cut", "sucio": "very dirty",
           "interior": "keep in", "exterior": "keep out", "frena": "brake", "asfalto": "onto tarmac", "tierra": "onto gravel", "nieve": "onto snow", "enlaza": "links", "y": "and", "seguida": "then", "ya": "immediate"},
    "pt": {"derecha": "direita", "izquierda": "esquerda", "horquilla": "gancho", "abre": "abre", "cierra": "fecha", "larga": "longa", "a": "para", "salto": "salto", "fondo": "a fundo", "cuidado": "cuidado", "grados": ("fechadíssima", "muito fechada", "fechada", "média", "aberta", "rápida"),
           "muy_larga": "muito longa", "corta": "curta", "cierra_fin": "fecha no fim", "abre_fin": "abre no fim", "rasante": "lomba", "sobre": "sobre lomba", "ciega": "sem visibilidade", "compresion": "compressão", "contra": "contra-inclinada", "no_cortar": "não cortar", "cortar": "cortar", "sucio": "muito sujo",
           "interior": "mantém por dentro", "exterior": "mantém por fora", "frena": "trava", "asfalto": "passa a asfalto", "tierra": "passa a terra", "nieve": "passa a neve", "enlaza": "liga", "y": "e", "seguida": "seguida de", "ya": "imediatamente"},
    "fr": {"derecha": "droite", "izquierda": "gauche", "horquilla": "épingle", "abre": "ouvre", "cierra": "ferme", "larga": "longue", "a": "pour", "salto": "saut", "fondo": "à fond", "cuidado": "attention", "grados": ("très serrée", "serrée", "lente", "moyenne", "ouverte", "rapide"),
           "muy_larga": "très longue", "corta": "courte", "cierra_fin": "ferme à la fin", "abre_fin": "ouvre à la fin", "rasante": "sommet", "sobre": "sur sommet", "ciega": "sans visibilité", "compresion": "compression", "contra": "en dévers", "no_cortar": "ne pas couper", "cortar": "couper", "sucio": "très sale",
           "interior": "garde l'intérieur", "exterior": "garde l'extérieur", "frena": "freine", "asfalto": "passe sur asphalte", "tierra": "passe sur terre", "nieve": "passe sur neige", "enlaza": "enchaîne", "y": "et", "seguida": "suivi de", "ya": "immédiat"},
    "it": {"derecha": "destra", "izquierda": "sinistra", "horquilla": "tornante", "abre": "apre", "cierra": "chiude", "larga": "lunga", "a": "per", "salto": "salto", "fondo": "in pieno", "cuidado": "attenzione", "grados": ("strettissima", "molto stretta", "stretta", "media", "aperta", "veloce"),
           "muy_larga": "lunghissima", "corta": "corta", "cierra_fin": "chiude in fondo", "abre_fin": "apre in fondo", "rasante": "dosso", "sobre": "su dosso", "ciega": "senza visibilità", "compresion": "compressione", "contra": "contropendenza", "no_cortar": "non tagliare", "cortar": "taglia", "sucio": "molto sporco",
           "interior": "tieni dentro", "exterior": "tieni fuori", "frena": "frena", "asfalto": "passa ad asfalto", "tierra": "passa a terra", "nieve": "passa a neve", "enlaza": "lega", "y": "e", "seguida": "poi", "ya": "subito"},
    "de": {"derecha": "rechts", "izquierda": "links", "horquilla": "Kehre", "abre": "öffnet", "cierra": "macht zu", "larga": "lang", "a": "in", "salto": "Sprung", "fondo": "voll", "cuidado": "Achtung", "grados": ("sehr eng", "eng", "langsam", "mittel", "offen", "schnell"),
           "muy_larga": "sehr lang", "corta": "kurz", "cierra_fin": "macht spät zu", "abre_fin": "öffnet spät", "rasante": "Kuppe", "sobre": "über Kuppe", "ciega": "ohne Sicht", "compresion": "Kompression", "contra": "hängt nach außen", "no_cortar": "nicht schneiden", "cortar": "schneiden", "sucio": "sehr dreckig",
           "interior": "innen halten", "exterior": "außen halten", "frena": "bremsen", "asfalto": "auf Asphalt", "tierra": "auf Schotter", "nieve": "auf Schnee", "enlaza": "gleich", "y": "und", "seguida": "dann", "ya": "sofort"},
}
DE_LA_CURVA = {"ojo": "cuidado"}     # el rasgo y su palabra no siempre se llaman igual


# --- el terreno, medido en la pasada ----------------------------------------------------------------
def _suave(x, n):
    n = max(1, int(n) | 1)
    return np.convolve(np.pad(x, n // 2, mode="edge"), np.ones(n) / n, "valid")


def terreno(crudo, largo, paso=4):
    """Rasantes y compresiones, con la altura. {"rasantes": [(metros, ciega)], "compresiones": [metros]}, o vacío si el juego no la da."""
    if "y" not in crudo or largo < 200 or np.ptp(crudo["y"]) < 1.5:
        return {"rasantes": [], "compresiones": []}
    s = np.arange(0, largo, paso) / largo
    h = _suave(np.interp(s, crudo["pos"], crudo["y"]), 5)
    v = np.interp(s, crudo["pos"], crudo["v"]) / 3.6
    lejos = max(1, round(24 / paso))
    pendiente = np.gradient(h, paso)
    cambia = np.zeros(len(h))            # cuánto cambia la cuesta de 24 metros antes a 24 después
    cambia[lejos:-lejos] = pendiente[2 * lejos:] - pendiente[:-2 * lejos]
    # Lo que se despega el coche, en g: lo que en marcha se nota como que se queda ligero o se aplasta.
    nota = v ** 2 * np.abs(cambia) / (2 * lejos * paso) / 9.81

    def picos(x, minimo):
        r = []
        for i in np.argsort(-x):
            if x[i] < minimo:
                break
            if all(abs(i - j) * paso > 60 for j in r):
                r.append(int(i))
        return sorted(r)

    rasantes = [(round(i * paso), _ciega(h, i, paso)) for i in picos(-cambia, 0.065) if nota[i] > 0.12 or -cambia[i] > 0.11]
    compresiones = [round(i * paso) for i in picos(cambia, 0.09) if nota[i] > 0.17]
    return {"rasantes": rasantes, "compresiones": compresiones}


def _ciega(h, i, paso, ojos=1.25, objeto=1.0, minimo=35):
    """Si al llegar se deja de ver la carretera: desde 30 metros antes, si algo de un metro de alto queda tapado nada más pasarlo."""
    desde = max(0, i - round(30 / paso))
    alto, tope = h[desde] + ojos, -9.0
    for j in range(desde + 1, min(len(h), desde + round(130 / paso))):
        d = (j - desde) * paso
        if (h[j] + objeto - alto) / d < tope - 1e-9 and j > i:
            return bool(d < 30 + minimo)
        tope = max(tope, (h[j] - alto) / d)
    return False


def peraltes(crudo, largo, curvas):
    """Las curvas que se inclinan hacia fuera. El coche ya balancea solo al apoyarse, siempre hacia fuera y en proporción a lo que gira: eso se descuenta, y lo que queda es la carretera."""
    if "roll" not in crudo or len(crudo["roll"]) < 200:
        return set()
    roll, lat = np.asarray(crudo["roll"], float), np.radians(crudo["guinada"]) * crudo["v"] / 3.6 if np.percentile(np.abs(crudo["guinada"]), 95) > 3 else crudo["guinada"] * crudo["v"] / 3.6
    bien = np.isfinite(roll) & (np.abs(roll) < 25) & (crudo["v"] > 30)
    if bien.sum() < 200 or np.std(lat[bien]) < 0.8 or np.std(roll[bien]) < 0.2:
        return set()
    b, a = np.polyfit(lat[bien], roll[bien], 1)
    if np.corrcoef(lat[bien], roll[bien])[0, 1] ** 2 < 0.12:
        return set()      # el balanceo no sigue a la curva: con estos datos no se puede saber
    resto, r = roll - (a + b * lat), set()
    for k, n in enumerate(curvas):
        en = bien & (crudo["pos"] * largo >= n["m"]) & (crudo["pos"] * largo <= max(n["fin"], n["m"] + 15))
        if en.sum() >= 6 and np.median(resto[en]) * np.sign(b) * np.sign(np.median(lat[en])) > 3.5:
            r.add(k)
    return r


def enriquecer(notas, crudo, largo, sustos=()):
    """Le pone a cada curva lo que se ha podido medir, y apunta los sitios que se cantan aunque no haya curva. sustos: los metros donde ya se ha dado un golpe o ha trompeado."""
    curvas, t = [n for n in notas if n.get("lado")], terreno(crudo, largo)
    for k in peraltes(crudo, largo, curvas):
        curvas[k]["contra"] = True
    saltos = [n["m"] for n in notas if n.get("salto")]
    for m, ciega in t["rasantes"]:
        if any(abs(m - x) < 40 for x in saltos):
            continue
        en = next((n for n in curvas if n["m"] - 12 <= m <= max(n["fin"] - 0.25 * (n["fin"] - n["m"]), n["m"] + 10)), None)
        sigue = next((n for n in curvas if 0 < n["m"] - m < 90), None)
        if en:
            en["sobre"] = True
            if ciega and en["grado"] < 5:
                en["ciega"] = True
        elif ciega or sigue and sigue["grado"] < 5:
            notas.append({"m": m, "fin": m, "rasante": True, **({"ciega": True} if ciega else {}), **({"ojo": True} if sigue and sigue["grado"] <= 3 else {})})
    for m in t["compresiones"]:
        if not any(abs(m - x) < 40 for x in saltos):
            notas.append({"m": m, "fin": m, "compresion": True})
    v = lambda m: float(np.interp(m / largo, crudo["pos"], crudo["v"]))
    for i, n in enumerate(curvas):
        llega, minima = max(v(max(0, n["m"] - d)) for d in range(20, 181, 20)), min(v(m) for m in range(int(n["m"]), int(max(n["fin"], n["m"] + 10)) + 15, 5))
        # Solo la frenada de verdad, tras una recta. Si se dijera en cada curva cerrada, dejaría de avisar de nada.
        if n["grado"] <= 2 and llega > 100 and llega - minima > 60 and (not i or n["m"] - curvas[i - 1]["fin"] > 90):
            n["frena"] = True
        if any(n["m"] - 40 <= x <= n["fin"] + 30 for x in sustos):
            n["ojo"] = True
    notas.sort(key=lambda n: (n["m"], bool(n.get("lado"))))
    return notas


# --- de la nota a las palabras ------------------------------------------------------------------------
def rasgos(n, detalle=3):
    """Lo que se canta de esa nota, ordenado: primero los avisos, y luego lo más importante. A mano manda el piloto: lo que añade va siempre y lo que quita no sale."""
    extra, quita = [k for k in n.get("extra") or () if k in RASGOS], set(n.get("quita") or ())
    suyos = [k for k in RASGOS if (n.get(k) or k in extra) and k not in quita]
    if "muy_larga" in suyos and "larga" in suyos:
        suyos.remove("larga")
    if "no_cortar" in suyos and "cortar" in suyos:
        suyos.remove("cortar")
    solos = [k for k in suyos if k not in extra and RASGOS[k][0] != "aviso"]
    # Con poco sitio, lo que cambia cómo se toma la curva va antes que lo que solo la describe.
    importa = sorted((k for k in solos if RASGOS[k][1] <= detalle), key=lambda k: ({"peligro": 0, "trazado": 1, "terreno": 2, "forma": 3, "orden": 4}[RASGOS[k][0]], RASGOS[k][1]))
    entran = {*extra, *importa[:CUANTOS[detalle]], *(k for k in suyos if RASGOS[k][0] == "aviso")}
    if "frena" in entran and "ojo" in entran and "ojo" not in extra:
        entran.discard("ojo")
    return [k for k in suyos if k in entran]


def conector(hueco, grado, antes, anterior):
    """La palabra que une dos curvas, según los metros que las separan de verdad y lo que se acaba de usar. antes: el grado de la primera."""
    if hueco < 12:
        cual = "ya" if grado <= 2 else "enlaza" if grado >= 4 and antes >= 4 else "a"
    elif hueco < 28:
        cual = "enlaza" if grado >= 5 and antes >= 5 else "a"
    else:
        cual = "y"
    if cual == anterior:      # dos seguidas iguales suenan a lista
        cual = {"a": "seguida" if hueco > 8 else "y", "y": "a", "enlaza": "y", "ya": "a"}[cual]
    return cual


class Cuaderno:
    """Escribe las notas con las palabras y el orden que ha elegido el piloto."""

    def __init__(self, ajuste, lengua):
        self.a, self.lengua, self.serie = ajuste, lengua, PALABRAS[lengua]

    def palabra(self, cual):
        cual = DE_LA_CURVA.get(cual, cual)
        return self.a["palabras"].get(cual) or self.serie[cual]

    def _curva(self, n, giro):
        """(lado, cuál, si el número va delante)."""
        lado, a, grado = self.palabra("derecha" if n["lado"] == giro else "izquierda"), self.a, n["grado"]
        if grado == 0:
            return lado, self.palabra("horquilla"), True
        cual = self.serie["grados"][grado - 1] if a["numeros"] == "palabras" else str(grado if a["numeros"] == "lenta1" else 7 - grado)
        return lado, cual, a["orden"] == "numero"

    def _une(self, une, n, giro):
        if not une:
            return ""
        t = self.palabra("a") if une == "a" else self.serie[une]
        return "e" if t == "y" and n.get("lado") and re.match("h?i", " ".join(self._nucleo(n, giro)).lower()) else t

    def _nucleo(self, n, giro):
        lado, cual, delante = self._curva(n, giro)
        return (cual, lado) if delante else (lado, cual)

    def escribir(self, n, giro, une=""):
        """La nota en una línea, para la pantalla."""
        if n.get("texto"):
            return n["texto"]
        une = self._une(une, n, giro)
        r = rasgos(n, self.a["detalle"])
        avisos, resto = [self.palabra(k) for k in r if RASGOS[k][0] == "aviso"], [k for k in r if RASGOS[k][0] != "aviso"]
        if n.get("lado"):
            lado, cual, delante = self._curva(n, giro)
            forma = [self.palabra(k) for k in resto if RASGOS[k][0] == "forma"]
            nucleo = " ".join([*((cual, lado) if delante else (lado, cual)), *forma])
        else:
            nucleo = self.palabra("salto" if n.get("salto") else "rasante" if n.get("rasante") else "compresion")
            resto = [k for k in resto if RASGOS[k][0] != "forma"]
        texto = ", ".join([*avisos, f"{une} {nucleo}".strip(), *(self.palabra(k) for k in resto if RASGOS[k][0] != "forma")])
        return texto[0].upper() + texto[1:]

    # --- en piezas, para decirla ---------------------------------------------------------------------
    def piezas(self, n, giro, une="", i=0):
        """La nota en trozos de los que se dicen sin respirar. Cada palabra lleva su papel, y cada trozo lo que importa: 1 es lo que no se puede quitar."""
        habla = lambda t: numeros.en_palabras(str(t), self.lengua)
        P = lambda clase, prio, *palabras, **mas: {"clase": clase, "prio": prio, "palabras": [(habla(t), papel) for t, papel in palabras if t], "nota": i, **mas}
        enlace = (self._une(une, n, giro), "enlace")
        if n.get("texto"):
            r = []
            for k, trozo in enumerate(x.strip(" .!¡") for x in re.split(r"[,;:.!¡…]+", n["texto"]) if x.strip(" .!¡")):
                peligro = self._es_aviso(trozo)
                r.append(P("aviso" if peligro else "curva" if k == 0 or any(w in trozo.lower() for w in (self.palabra("derecha"), self.palabra("izquierda"))) else "dato", 1, enlace if not k else ("", ""), (trozo, "aviso" if peligro else "lado"), grado=3))
            return r
        rs, r = rasgos(n, self.a["detalle"]), []
        for k in rs:      # el aviso va por delante de la palabra que une: «¡ojo!, para derecha dos»
            if RASGOS[k][0] == "aviso":
                r.append(P("aviso", 1, (self.palabra(k), "aviso"), que=k))
        if n.get("lado"):
            lado, cual, delante = self._curva(n, giro)
            nucleo = [(cual, "grado"), (lado, "lado")] if delante else [(lado, "lado"), (cual, "grado")]
            r.append(P("curva", 1, enlace, *nucleo, *((self.palabra(k), "forma") for k in rs if RASGOS[k][0] == "forma"), grado=n["grado"]))
        else:
            r.append(P("aviso" if n.get("salto") else "dato", 1 if n.get("salto") else 2, enlace, (self.palabra("salto" if n.get("salto") else "rasante" if n.get("rasante") else "compresion"), "aviso" if n.get("salto") else "dato")))
        for k in rs:
            clase = RASGOS[k][0]
            if clase in ("aviso", "forma"):
                continue
            critica = clase == "peligro" or k in ("cierra", "cierra_fin")
            r.append(P("peligro" if clase == "peligro" else "dato", 1 if critica else 3 if k in ("abre", "abre_fin", "fondo") else 2, (self.palabra(k), "peligro" if clase == "peligro" else "dato"), que=k))
        return r

    def metros(self, cuantos, i=0):
        return {"clase": "metros", "prio": 3, "palabras": [(numeros.en_palabras(str(cuantos), self.lengua), "metros")], "nota": i}

    def _es_aviso(self, trozo):
        t = trozo.lower()
        return any(self.palabra(k).lower() in t for k in ("cuidado", "frena", "no_cortar", "ciega", "salto"))
