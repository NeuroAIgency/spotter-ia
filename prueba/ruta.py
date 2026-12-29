"""Lo que el copiloto nota a lo largo de un tramo: la salida, las curvas que se enlazan bien, si se va demasiado al límite y lo que han sufrido las ruedas.

Se compara siempre con lo que ha hecho el propio piloto en ese tramo. Sin una pasada anterior, lo que necesita comparar se calla."""
import collections
import re

import numpy as np

LARGO = 8000              # metros desde los que un tramo se considera largo
SUFRE = {"toque": 1.0, "golpe_tramo": 3.0, "caida_dura": 1.5, "caida_mala": 1.0}
AGUANTA = 4.5             # golpes, sumados, desde los que conviene avisar del riesgo de pinchar
RACHAS = (5, 10, 15, 25)
# Los juegos que mandan la cuenta atrás de la salida, y dónde.
CUENTA_ATRAS = {"rbr": "StageStartCountdown", "grally": "mCountdown"}


class Ruta:
    def __init__(self):
        self.reiniciar(None)

    def reiniciar(self, intento):
        self.intento = intento
        self.racha, self.dichas, self._curva, self._entrada = 0, set(), 0, None
        self.golpes, self.avisado, self.agresivo = 0.0, False, False
        self.cruzado = self.rodado = self.a_tope = 0.0
        self._antes, self.salida = None, {}

    # --- cada lectura ------------------------------------------------------------------------
    def seguir(self, t, n, curvas, angulo, sucesos, ahora):
        """t: el tramo. curvas: [(principio, fin)] en metros. angulo: cuánto va cruzado, o None. sucesos: lo que acaba de pasar."""
        if t.fase != "marcha":
            if t.fase == "espera":
                self.intento = None
            return []
        if t.intento != self.intento:
            self.reiniciar(t.intento)
        pasa, self._antes = min(0.3, ahora - self._antes) if self._antes is not None else 0.0, ahora
        return self._salir(t, n) + self._enlazar(t, curvas, sucesos) + self._ruedas(sucesos) + self._al_limite(t, n, angulo, pasa)

    def _salir(self, t, n):
        """Lo que tarda en moverse y en llegar a 100, desde que el reloj echa a andar."""
        s, v = self.salida, n.get("SpeedKmh") or 0
        if not t.limpio or t.tiempo > 15:
            return []
        if "reaccion" not in s and v > 4:
            s["reaccion"] = t.tiempo
        if "cien" not in s and v >= 100:
            s["cien"] = t.tiempo
        return []

    def _enlazar(self, t, curvas, sucesos):
        """Una curva cuenta si se pasa igual o mejor que en la mejor pasada. Cualquier susto vuelve a cero."""
        if any(s in SUFRE or s in ("trompo", "por_poco") for s in sucesos) or t.recolocado:
            self.racha = 0
        if t.diferencia is None or not curvas:
            return []
        while self._curva < len(curvas) and t.metros > curvas[self._curva][1] + 25:
            if self._entrada is not None:
                self.racha = self.racha + 1 if t.diferencia - self._entrada <= 0.04 else 0
            self._entrada, self._curva = None, self._curva + 1
        if self._curva < len(curvas) and self._entrada is None and t.metros >= curvas[self._curva][0] - 40:
            self._entrada = t.diferencia if t.metros < curvas[self._curva][1] else None
        if self.racha in RACHAS and self.racha not in self.dichas:
            self.dichas.add(self.racha)
            return [{"tipo": "racha", "datos": {"curvas": self.racha}}]
        return []

    def _ruedas(self, sucesos):
        self.golpes += sum(SUFRE.get(s, 0) for s in sucesos)
        if self.golpes >= AGUANTA and not self.avisado:
            self.avisado = True
            return [{"tipo": "riesgo_pinchazo", "datos": {}}]
        return []

    def _al_limite(self, t, n, angulo, pasa):
        """En un tramo largo, ir siempre cruzado y con el pie a fondo se paga al final."""
        if (n.get("SpeedKmh") or 0) > 30:
            self.rodado += pasa
            self.cruzado += pasa if angulo is not None and abs(angulo) > 18 else 0
            self.a_tope += pasa if (n.get("Throttle") or 0) > 95 and (n.get("Brake") or 0) > 20 else 0
        if self.agresivo or not t.largo or t.largo < LARGO or not 0.25 < t.metros / t.largo < 0.7 or self.rodado < 60:
            return []
        if self.cruzado / self.rodado > 0.22 or self.golpes >= 3 or self.a_tope / self.rodado > 0.08:
            self.agresivo = True
            return [{"tipo": "agresivo", "datos": {"quedan": f"{round((t.largo - t.metros) / 1000)} kilómetros"}}]
        return []

    def de_la_salida(self, mejor):
        """En la meta: cómo fue el arranque. mejor: su mejor 0 a 100 con ese coche, o None."""
        s = self.salida
        if "cien" not in s or not 1.5 < s["cien"] < 14:
            return ""
        texto = f"En la salida, de 0 a 100 en {s['cien']:.1f} segundos".replace(".", ",")
        if mejor and s["cien"] < mejor - 0.05:
            return texto + ": tu mejor arranque con este coche."
        if s.get("reaccion", 0) > 0.6:
            return texto + f", y {s['reaccion']:.1f} de ellos hasta que se ha movido el coche.".replace(".", ",", 1)
        return ""


# --- la cuenta atrás ------------------------------------------------------------------------------------
class Cuenta:
    """Con la que da el juego, va clavada con el semáforo. A mano, desde que se pide."""
    PASOS = (10, 5, 4, 3, 2, 1, 0)

    def __init__(self):
        self.dicho, self.antes = None, None

    def mirar(self, queda):
        """queda: segundos que faltan según el juego, o None. Devuelve el número que toca decir ahora, o None."""
        antes, self.antes = self.antes, queda
        if queda is None or antes is None or not 0 < antes <= 31 or queda > antes or antes - queda > 1:
            if queda is None or queda > 11:
                self.dicho = None
            return None
        for p in self.PASOS:
            # Un poco antes: la palabra tiene que caer en el segundo, no empezar después.
            if antes > p + 0.12 >= queda and (self.dicho is None or p < self.dicho):
                self.dicho = p
                return p
        return None


PALABRAS = {10: "Diez segundos.", 5: "Cinco.", 4: "Cuatro.", 3: "Tres.", 2: "Dos.", 1: "Uno.", 0: "¡Ya! ¡Dale!"}
LA_CUENTA = "Diez segundos. Cinco. Cuatro. Tres. Dos. Uno. ¡Ya! ¡Dale!"


def montar_salida(numeros):
    """Doce segundos seguidos: el motor en la línea, el murmullo de la gente, un pitido por segundo y cada palabra clavada en el suyo."""
    f = numeros[0][1]
    azar, n = np.random.default_rng(), 13 * f + len(numeros[0][0])
    t = np.arange(n) / f

    def ruido(grave, agudo):
        x = np.fft.rfft(azar.normal(0, 1, n))
        hz = np.fft.rfftfreq(n, 1 / f)
        x[(hz < grave) | (hz > agudo)] = 0
        y = np.fft.irfft(x, n)
        return y / (np.abs(y).max() + 1e-9)

    sale = 12.0   # el segundo del «ya»
    gente = ruido(300, 1800) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.23 * t)) * (0.05 + 0.05 * np.clip((t - sale + 1) / 1.5, 0, 1))
    # El motor: al ralentí, dos acelerones y arriba del todo en los tres últimos segundos.
    vueltas = 32 + 70 * np.exp(-((t - 3.2) / 0.35) ** 2) + 60 * np.exp(-((t - 5.2) / 0.4) ** 2) + 95 / (1 + np.exp(-(t - sale + 2.6) * 4)) + 4 * np.sin(2 * np.pi * 7 * t)
    fase = 2 * np.pi * np.cumsum(vueltas) / f
    motor = np.tanh(1.8 * (np.sin(fase) + 0.6 * np.sin(2 * fase + 0.4) + 0.35 * np.sin(3 * fase))) * (0.05 + 0.0009 * vueltas) + ruido(60, 500) * 0.03
    mezcla = (gente + motor) * np.clip(t / 0.8, 0, 1) * np.clip((n / f - t) / 0.8, 0, 1)
    for s in range(8, 13):
        i, largo = int(s * f) - f, int((0.12 if s < 12 else 0.45) * f)
        k = np.arange(largo) / f
        mezcla[i + f:i + f + largo] += 0.16 * np.sin(2 * np.pi * (880 if s < 12 else 1320) * k) * np.minimum(1, np.minimum(k, k[::-1]) / 0.008)
    for falta, onda in ((k, numeros[k][0]) for k in PALABRAS):
        i = int((sale - falta) * f)
        voz = onda.astype(np.float64) / 32768
        trozo = mezcla[i:i + len(voz)]
        mezcla[i:i + len(voz)] = trozo * 0.55 + voz[:len(trozo)]   # el ambiente baja mientras habla
    return (np.tanh(mezcla * 1.1) * 30000).astype(np.int16), f


PROCEDIMIENTO = ("Primera metida, freno de mano puesto, y las vueltas arriba.", "Casco, cinturones, notas abiertas. Primera y freno de mano.", "Motor caliente, primera, y suelta cuando lo diga.")


# --- dictar notas -------------------------------------------------------------------------------------------
NUMEROS = {"uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6}
PELIGROS = {"cruce": r"\bcruce|desv[ií]o", "estrecho": r"estrech", "rasante": r"rasante|cresta|cambio de rasante", "salto": r"\bsalto", "roca": r"\broca|piedra", "puente": r"puente", "agua": r"\bagua|charco|vado", "barro": r"barro", "hielo": r"hielo|placa", "gravilla": r"gravilla|suelta|grava",
            "asfalto": r"asfalto", "tierra": r"\btierra", "publico": r"p[uú]blico|gente", "peligro": r"\bojo\b|cuidado|peligro|no cortes|no corta"}


# Cómo puede decir cada cosa de una curva. De lo más largo a lo más corto: «cierra al final» no es «cierra».
SE_DICE = (("cierra_fin", r"\b(se )?cierra (al|en el) final|cierra tarde"), ("abre_fin", r"\b(se )?abre (al|en el) final|abre tarde"), ("no_cortar", r"\bno (cortar|cortes|corta|se corta)\b"), ("cortar", r"\b(cortar|corta por dentro|se puede cortar)\b"),
           ("sobre", r"\b(sobre|en|con) (el |un )?(cambio de )?rasante"), ("ciega", r"\b(sin visibilidad|ciega|no se ve)\b"), ("contra", r"\bcontra ?peralte"), ("interior", r"\b(mant[eé]n|por|pegad[oa] al?) (el )?(interior|dentro)"), ("exterior", r"\b(mant[eé]n|por|pegad[oa] al?) (el )?(exterior|fuera)"),
           ("sucio", r"\b(muy )?suci[oa]\b|gravilla"), ("asfalto", r"\b(cambia|pasa|entra) (a|en) asfalto"), ("tierra", r"\b(cambia|pasa|entra) (a|en) tierra"), ("nieve", r"\b(cambia|pasa|entra) (a|en) nieve"), ("muy_larga", r"\bmuy larga"), ("larga", r"\blarga"), ("corta", r"\b(muy )?corta\b"),
           ("cierra", r"\b(que )?(se )?cierra"), ("abre", r"\b(que )?(se )?abre"), ("fondo", r"\ba fondo"), ("frena", r"\bfrena(da)?( fuerte)?\b"), ("ojo", r"\b(ojo|cuidado|atenci[oó]n)\b"))


def interpretar(texto, numeros="lenta1"):
    """Una nota dicha de viva voz. Si es una curva entera, se guarda como curva; si no, con sus palabras. None si es una orden, o nada."""
    t = " ".join(re.sub(r"[.,;:!¡?¿]", " ", texto.lower()).split())
    if not t:
        return None
    lado = "derecha" if re.search(r"\bderecha|\bdere\b", t) else "izquierda" if re.search(r"\bizquierda|\bizq", t) else None
    m = re.search(r"\b([1-6]|uno|una|dos|tres|cuatro|cinco|seis)\b", t)
    grado = 0 if "horquilla" in t else (int(m[1]) if m and m[1].isdigit() else NUMEROS[m[1]] if m else None)
    if grado and numeros == "rapida1":
        grado = 7 - grado
    # El que haya nombrado antes; «ojo» o «cuidado», solo si no dice de qué.
    halla = sorted((m.start(), k) for k, p in PELIGROS.items() if k != "peligro" and (m := re.search(p, t)))
    peligro = halla[0][1] if halla else "peligro" if re.search(PELIGROS["peligro"], t) else None
    dichos, queda = [], t
    for k, p in SE_DICE:
        if re.search(p, queda):
            dichos.append(k)
            queda = re.sub(p, " ", queda)
    # Lo que no es ni lado, ni número, ni nada de lo de arriba: si hay algo más, se guarda tal cual para no perder nada.
    resto = re.sub(r"\b(a|la|el|una|curva|de|y|con|en|que|derecha|izquierda|horquilla|[1-6]|uno|dos|tres|cuatro|cinco|seis)\b", " ", queda).split()
    if lado and grado is not None and not resto:
        return {"lado": lado, "grado": grado, **({"extra": dichos} if dichos else {})}
    if peligro == "rasante" and not resto[1:] and not lado:
        return {"rasante": True, **({"extra": [k for k in dichos if k in ("ciega", "ojo")]} if {"ciega", "ojo"} & set(dichos) else {})}
    if peligro == "salto" and not resto[1:] and not lado:
        return {"salto": True}
    limpio = " ".join(texto.split()).strip(" .")
    return {"texto": limpio[:80], **({"simbolo": peligro} if peligro else {})}


def orden_de_notas(texto):
    """Lo que se le puede pedir mientras se dictan notas."""
    t = texto.lower()
    if re.search(r"\b(borra|quita|elimina)\b.*\b([uú]ltima|esa|nota)\b", t):
        return "borrar"
    if re.search(r"\b(para|termina|acaba|deja)\b.*\b(notas|dictar|reconocimiento)\b", t):
        return "parar"
    return ""


def quiere(texto):
    """«cuenta» si pide la cuenta atrás, «notas» si quiere dictar, o ""."""
    t = texto.lower()
    if re.search(r"cuenta atr[aá]s|c[oó]ntame la salida", t):
        return "cuenta"
    if re.search(r"\b(vamos a|voy a|quiero|empieza a|apunta)\b.*\b(dictar|dictarte|tomar|apuntar)?\b.*\bnotas\b|\breconocimiento\b", t) and not re.search(r"comparti|borra|canta", t):
        return "notas"
    return ""


def estilo_de(angulo):
    """Cómo ha pasado una curva, por lo más cruzado que ha ido."""
    return None if angulo is None else "recto" if angulo < 10 else "cruzado" if angulo < 28 else "muy_cruzado"


ESTILOS = {"recto": "Sin cruzarlo", "cruzado": "Algo cruzado", "muy_cruzado": "Muy cruzado"}


def comparar_estilos(pasadas, sitios, tipos):
    """Por tipo de curva, con qué estilo le sale más rápido. Solo compara la misma curva hecha de dos maneras."""
    r = {}
    for tipo, grados in tipos.items():
        diferencias = collections.defaultdict(list)
        for i, s in enumerate(sitios):
            if s["grado"] not in grados:
                continue
            tiempos = collections.defaultdict(list)
            for p in pasadas:
                for x in p["c"]:
                    if x[0] == i and len(x) > 5 and x[5] is not None:
                        tiempos[estilo_de(x[5])].append(x[1])
            if len(tiempos) < 2:
                continue
            medias = {k: sum(v) / len(v) for k, v in tiempos.items()}
            for k, m in medias.items():
                otras = [v for q, v in medias.items() if q != k]
                diferencias[k].append(m - sum(otras) / len(otras))
        if diferencias:
            r[tipo] = {k: (sum(v), len(v)) for k, v in diferencias.items()}
    return r
