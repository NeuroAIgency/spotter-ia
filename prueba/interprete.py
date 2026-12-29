"""Cómo se dice una nota. Aquí no se decide qué se canta (eso es del cuaderno), solo cómo: qué se alarga, qué se aprieta, dónde se respira y hacia dónde va el tono.

Los motores de voz no admiten SSML ni nada parecido, así que cada nota se pide por piezas cortas y la interpretación se hace después, sobre el sonido:
se busca la vocal que lleva el peso, se estira solo ella, se mueve el tono sin cambiar la voz y se juntan las piezas con sus pausas."""
import re

import numpy as np

# Cómo es cada copiloto: cuánto corre, cuánto respira, cuánto mueve el tono, cuánto alarga, cuánto aprieta los avisos y el pie desde el que habla.
ESTILOS = {
    "clasico": {"nombre": "Clásico", "ritmo": 0.95, "pausas": 1.25, "tono": 0.75, "alarga": 1.25, "avisos": 0.8, "base": 0.0, "tension": 0.8},
    "profesional": {"nombre": "Profesional", "ritmo": 1.0, "pausas": 1.0, "tono": 1.0, "alarga": 1.0, "avisos": 1.0, "base": 0.0, "tension": 1.0},
    "agresivo": {"nombre": "Agresivo", "ritmo": 1.07, "pausas": 0.7, "tono": 1.25, "alarga": 0.8, "avisos": 1.35, "base": 0.6, "tension": 1.3},
    "calmado": {"nombre": "Calmado", "ritmo": 0.93, "pausas": 1.3, "tono": 0.65, "alarga": 1.1, "avisos": 0.6, "base": -0.5, "tension": 0.6},
}
NIVEL = 0.16
VOCALES = "aeiouyáéíóúàèìòùâêîôûäëïöüãõœæ"
# Las palabras de las notas en las que la regla general se equivoca: (sílabas, cuál lleva el acento).
ACENTOS = {"en": {"right": (1, 0), "left": (1, 0), "hairpin": (2, 0), "tightens": (2, 0), "opens": (2, 0), "caution": (2, 0), "immediate": (4, 1), "crest": (1, 0), "three": (1, 0), "five": (1, 0), "one": (1, 0), "six": (1, 0), "eighty": (2, 0), "hundred": (2, 0), "fifty": (2, 0), "forty": (2, 0), "seventy": (3, 0), "sixty": (2, 0), "ninety": (2, 0), "care": (1, 0), "brake": (1, 0), "blind": (1, 0), "inside": (2, 1), "outside": (2, 1), "over": (2, 0), "into": (2, 0), "camber": (2, 0), "dirty": (2, 0)},
           "de": {"rechts": (1, 0), "links": (1, 0), "kehre": (2, 0), "achtung": (2, 0), "kuppe": (2, 0), "sofort": (2, 1), "schneiden": (2, 0), "bremsen": (2, 0), "hundert": (2, 0), "zwei": (1, 0), "drei": (1, 0), "eins": (1, 0), "vier": (1, 0)}}


# --- sílabas ------------------------------------------------------------------------------------
def silabas(palabra, lengua="es"):
    """(cuántas tiene, cuál lleva el acento). Aproximado: solo sirve para saber hacia dónde mirar en el sonido."""
    p = re.sub(r"[^\w]", "", palabra.lower())
    if p in ACENTOS.get(lengua, {}):
        return ACENTOS[lengua][p]
    if lengua in ("en", "fr") and len(p) > 3 and p.endswith("e") and p[-2] not in VOCALES:
        p = p[:-1]
    if lengua == "fr":
        p = re.sub(r"(?<=[^aeiouy])es$|ent$", "", p) or p
    if lengua == "es":
        p = re.sub(r"(?<=[qg])u(?=[eiéí])", "", p)
        grupos = [(m.start(), m[0]) for m in re.finditer(r"[iuü]?[aeoáéó][iuy]?|[iíuú]+|y$|^y$", p)]
    else:
        grupos = [(m.start(), m[0]) for m in re.finditer(f"[{VOCALES}]+", p)]
    n = max(1, len(grupos))
    con_tilde = next((i for i, (_, g) in enumerate(grupos) if re.search("[áéíóúàèìòùâêô]", g)), None) if lengua in ("es", "it", "pt") else None
    if con_tilde is not None:
        return n, con_tilde
    if n == 1 or lengua == "en" or lengua == "de":
        return n, 0
    if lengua == "fr" or lengua in ("es", "pt") and p[-1] not in "aeouns" and p[-1:] not in "aeiou":
        return n, n - 1
    return n, n - 2


def _energia(x, f):
    """La fuerza de la voz cada 5 milésimas, en la banda de las vocales."""
    paso = max(1, int(f * 0.005))
    e = np.fft.rfft(x)
    hz = np.fft.rfftfreq(len(x), 1 / f)
    e[(hz < 250) | (hz > 2800)] = 0
    y = np.fft.irfft(e, len(x))
    n = len(y) // paso
    r = np.sqrt((y[:n * paso].reshape(n, paso) ** 2).mean(1) + 1e-12)
    v = np.hanning(9)
    return np.convolve(r, v / v.sum(), "same"), paso


def nucleos(x, f, cuantas):
    """En qué muestra está el centro de cada sílaba. Se eligen los picos de fuerza que mejor se reparten la pieza."""
    e, paso = _energia(x, f)
    if len(e) < 4 or cuantas < 1:
        return []
    n = len(e)
    picos = [i for i in range(1, n - 1) if e[i] >= e[i - 1] and e[i] > e[i + 1] and e[i] > 0.12 * e.max()]
    # También vale el sitio donde tocaría aunque no haya pico: entre vocales seguidas no lo hay.
    toca = [(k + 0.5) / cuantas * n for k in range(cuantas)]
    candidatos = sorted(set(picos) | {int(t) for t in toca})
    ancho = n / cuantas
    vale = lambda i, k: np.log(e[i] / e.max() + 0.02) * 0.6 - 1.6 * ((i - toca[k]) / ancho) ** 2 + (0.5 if i in picos else 0.0)
    mejor = {(-1, None): (0.0, [])}
    for k in range(cuantas):
        nuevo = {}
        for i in candidatos:
            previos = [(v + vale(i, k) - 1.2 * max(0.0, 0.55 - (i - (r[-1] if r else i - ancho)) / ancho) ** 2 * 4, r) for (_, _j), (v, r) in mejor.items() if not r or r[-1] < i]
            if previos:
                v, r = max(previos, key=lambda q: q[0])
                nuevo[(k, i)] = (v, r + [i])
        if not nuevo:
            return [int(t * paso) for t in toca]
        mejor = nuevo
    return [i * paso for i in max(mejor.values(), key=lambda q: q[0])[1]]


def vocal(x, f, centro):
    """De dónde a dónde dura la vocal que hay en ese punto."""
    e, paso = _energia(x, f)
    i = min(len(e) - 1, max(0, centro // paso))
    a = b = i
    while a > 0 and e[a - 1] > 0.62 * e[i] and i - a < 14:
        a -= 1
    while b < len(e) - 1 and e[b + 1] > 0.62 * e[i] and b - i < 18:
        b += 1
    return a * paso, (b + 1) * paso


# --- deformar el sonido -----------------------------------------------------------------------------
def deformar(x, f, ritmo, tono):
    """La misma voz con otro ritmo y otro tono en cada punto. ritmo y tono: [(muestra, valor)], y entre punto y punto se pasa poco a poco.
    ritmo: 1 igual, 0,5 dura el doble. tono: semitonos."""
    if all(abs(v - 1) < 0.02 for _, v in ritmo) and all(abs(v) < 0.08 for _, v in tono) or len(x) < int(0.06 * f):
        return x
    L = int(0.042 * f) // 8 * 8
    salto, busca, D = L // 2, int(0.009 * f), 4
    malla = np.arange(0, len(x) + salto, salto)
    r = np.clip(np.interp(malla, *zip(*ritmo)), 0.35, 2.2)
    destino = np.concatenate([[0], np.cumsum(salto / r[:-1])])     # dónde cae cada punto de la malla en lo que sale
    total = int(np.interp(len(x), malla, destino))
    p = lambda m: 2.0 ** (np.interp(m, *zip(*tono)) / 12)
    margen = 2 * L + busca + 8
    y = np.concatenate([np.zeros(margen), x, np.zeros(margen * 2)])
    grueso = np.convolve(y, np.ones(D) / D, "same")[::D]
    ventana, en = np.hanning(L), np.arange(L) - L // 2
    fuera, peso, sigue = np.zeros(total + 2 * L), np.zeros(total + 2 * L), None
    for k in range(0, total + salto, salto):
        centro = float(np.interp(k, destino, malla))
        q = float(p(centro))
        if sigue is not None:
            # Se busca, cerca de donde toca, el trozo cuya onda encaja con la que venía sonando.
            j0, i0, n = int((centro - busca + margen) / D), int((sigue + margen) / D), int(salto * 1.2 / D)
            zona, quiere = grueso[j0 - n // 2:j0 + n // 2 + 2 * busca // D], grueso[i0 - n // 2:i0 - n // 2 + n]
            if len(quiere) == n and len(zona) > n and np.abs(quiere).max() > 1e-4:
                c = np.correlate(zona, quiere, "valid")
                suma = np.concatenate([[0], np.cumsum(zona ** 2)])
                c = c / np.sqrt(suma[n:] - suma[:-n] + 1e-6)[:len(c)]
                centro = centro - busca + int(np.argmax(c)) * D
        donde = centro + en * q + margen
        i = donde.astype(int)
        i = np.clip(i, 0, len(y) - 2)
        grano = y[i] + (y[i + 1] - y[i]) * (donde - i)
        fuera[k:k + L] += grano * ventana
        peso[k:k + L] += ventana
        sigue = centro + salto * q
    fuera, peso = fuera[L // 2:L // 2 + total], peso[L // 2:L // 2 + total]
    return fuera / np.maximum(peso, 0.3)


def altura(x, f):
    """El tono medio de una pieza, en hercios, o 0 si no se distingue."""
    d = max(1, int(f // 8000))
    y, g = (np.convolve(x, np.ones(d) / d, "same")[::d] if d > 1 else x), f / d
    L, r = int(0.045 * g), []
    a, b, tope = int(g / 380), int(g / 65), np.abs(y).max() + 1e-9
    for i in range(0, len(y) - L, L // 3):
        z = y[i:i + L] - y[i:i + L].mean()
        if np.sqrt(np.mean(z ** 2)) < 0.12 * tope:
            continue
        c = np.correlate(z, z, "full")[L - 1:]
        c = c / (np.arange(L, 0, -1) / L) / (c[0] + 1e-9)
        k = a + int(np.argmax(c[a:b]))
        if c[k] > 0.62:
            # El primer pico casi tan alto como el mayor: así no se confunde con la octava de abajo.
            antes = next((j for j in range(a + 1, k) if c[j] > 0.88 * c[k] and c[j] >= c[j - 1] and c[j] >= c[j + 1]), k)
            r.append(g / antes)
    return float(np.median(r)) if len(r) > 2 else 0.0


def limpiar(x, f):
    """Sin el silencio de los extremos."""
    e = np.abs(x)
    fuerte = np.flatnonzero(e > 0.018 * (e.max() + 1e-9))
    if not len(fuerte):
        return x
    x = x[max(0, fuerte[0] - int(0.02 * f)):fuerte[-1] + int(0.03 * f)].copy()
    n = min(len(x) // 2, int(0.008 * f))
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x


# --- la dirección: cómo va cada pieza ----------------------------------------------------------------
# Lo que se alarga el lado según lo cerrada que es la curva: en una horquilla da tiempo y hace falta; en una de seis, ni lo uno ni lo otro.
ALARGA = {0: 1.0, 1: 1.0, 2: 0.8, 3: 0.5, 4: 0.28, 5: 0.1, 6: 0.0}
RESPIRA = {"aviso": 0.10, "peligro": 0.09, "curva": 0.07, "dato": 0.06, "metros": 0.17}     # segundos antes de cada tipo de pieza


def _azar(semilla):
    """Siempre el mismo para la misma nota: así lo que se oye en las pruebas es lo que se oirá en el tramo."""
    return np.random.default_rng(abs(hash_estable(semilla)) % 2 ** 32)


def hash_estable(t):
    r = 2166136261
    for c in str(t).encode("utf-8"):
        r = (r ^ c) * 16777619 % 2 ** 32
    return r


def dirigir(piezas, ajuste, tension=0.4, semilla=""):
    """Un gesto por pieza: {ritmo, db, tono: (al empezar, al acabar), alarga: {palabra: cuánto}, aprieta: {palabra: db}, antes: segundos, signo, urgencia, animo}.
    tension: de 0 a 1, lo apretado que va el tramo ahí."""
    e, azar, r, n = ESTILOS[ajuste["estilo"]], _azar(semilla), [], len(piezas)
    mueve, avisos, enfasis, natural = ajuste["expresividad"] * e["tono"], ajuste["avisos"] * e["avisos"], ajuste["enfasis"], ajuste["naturalidad"]
    aprieta = min(1.0, max(0.0, tension * e["tension"]))
    respira = ajuste["pausas"] * e["pausas"] * (1.15 - 0.6 * aprieta)
    for i, p in enumerate(piezas):
        clase, ultima = p["clase"], i == n - 1
        sigue = piezas[i + 1]["clase"] if not ultima else ""
        alerta = clase in ("aviso", "peligro")
        # La línea va bajando de la primera a la última: así se oye que son una sola cosa y dónde acaba.
        pie = e["base"] * mueve + mueve * (1.0 - 1.9 * (i / (n - 1) if n > 1 else 0.6)) + 0.7 * mueve * aprieta
        tono, db, ritmo = [pie, pie + 0.7 * mueve], 0.0, 1.0 + 0.10 * (aprieta - 0.4)
        if ultima:
            tono[1] = pie - 2.4 * mueve
        elif sigue in ("aviso", "peligro"):
            tono[1] = pie + 2.0 * mueve          # sube: algo viene
        if alerta:
            tono = [pie + 1.6 * avisos * mueve, pie + (0.4 if ultima else 1.2) * avisos * mueve]
            db += (3.4 if clase == "aviso" else 2.4) * avisos
            ritmo *= 1.03
        elif clase == "metros":
            tono, db, ritmo = [pie - 0.4 * mueve, pie - 1.6 * mueve if ultima else pie + 0.3 * mueve], -1.4, ritmo * 0.99
        elif clase == "dato":
            db -= 0.5
            ritmo *= 1.04
        alarga, fuerte = {}, {}
        for k, (_, papel) in enumerate(p["palabras"]):
            if papel == "lado":
                cuanto = ALARGA.get(p.get("grado", 3), 0.3) * e["alarga"] * enfasis * (1.15 - 0.75 * aprieta)
                alarga[k] = 1 + 1.3 * min(1.5, max(0.0, cuanto)) * ajuste["expresividad"] ** 0.5
            elif papel == "grado":
                alarga[k], fuerte[k] = 1 + 0.45 * enfasis * (1.1 - 0.5 * aprieta), 2.0 * enfasis
            elif papel in ("aviso", "peligro"):
                alarga[k] = 1 + 0.35 * avisos
            elif papel == "enlace":
                fuerte[k] = -1.5
        antes = 0.0 if not i else RESPIRA[clase] * respira * (1.5 if piezas[i - 1]["clase"] == "metros" else 1.0) * (0.25 if any(q == "enlace" for _, q in p["palabras"]) and clase == "curva" else 1.0)
        # Nadie dice dos veces igual lo mismo.
        tono = [t + natural * azar.normal(0, 0.28) for t in tono]
        r.append({"ritmo": ritmo * (1 + natural * azar.normal(0, 0.025)), "db": db + natural * azar.normal(0, 0.35), "tono": tuple(tono), "alarga": alarga, "aprieta": fuerte, "antes": antes * (1 + natural * azar.normal(0, 0.14)),
                  "signo": "!" if alerta and avisos > 0.35 else "." if ultima else ",", "urgencia": round(min(1.0, (0.55 if alerta else 0.0) + 0.45 * aprieta), 2), "animo": "aviso" if alerta and avisos > 0.35 else "notas"})
    return r


def para_el_motor(pieza, gesto, lengua, estira=True):
    """Lo que se le manda al motor de voz, que no es lo que se enseña: con el signo que le da la entonación de partida y la vocal repetida donde se alarga."""
    palabras = []
    for k, (t, papel) in enumerate(pieza["palabras"]):
        if estira and lengua in ("es", "pt", "it") and papel == "lado" and gesto["alarga"].get(k, 1) > 1.45 and " " not in t:
            # La u de «qui» o «gue» no suena, y en «ie» la que lleva el peso es la e.
            grupos = [m for m in re.finditer(r"(?<=[qg])u(?=[eiéí])|[iuü]?[aeoáéó][iuy]?|[iíuú]+", t.lower()) if not (m[0] == "u" and m.start() and t[m.start() - 1].lower() in "qg" and t[m.end():m.end() + 1].lower() in tuple("eiéí"))]
            _, acento = silabas(t, lengua)
            if acento < len(grupos):
                g = grupos[acento]
                j = g.start() + next((i for i, x in enumerate(g[0]) if x in "aeoáéó"), 0)
                t = t[:j] + t[j] * 2 + t[j:]
        palabras.append(t)
    texto = " ".join(palabras)
    texto = texto[0].upper() + texto[1:]
    s = gesto["signo"]
    return f"¡{texto}!" if s == "!" and lengua == "es" else texto + s


def interpretar(x, f, pieza, gesto, lengua, ritmo=1.0):
    """Una pieza ya grabada, dicha como toca. ritmo: lo que haya que correr ahora mismo, según cómo vaya el coche."""
    cuentas = [silabas_de(t, lengua) for t, _ in pieza["palabras"]]
    centros = nucleos(x, f, sum(a for a, _ in cuentas))
    base = gesto["ritmo"] * ritmo
    marcas, fuerza, i = [(0, base)], [(0, 0.0)], 0
    for k, (cuantas, acento) in enumerate(cuentas):
        if i + acento < len(centros):
            a, b = vocal(x, f, centros[i + acento])
            cuanto = gesto["alarga"].get(k, 1.0)
            # Con prisa se alarga menos: lo primero es llegar.
            cuanto = 1 + (cuanto - 1) * min(1.0, max(0.0, 1.9 - 0.9 * ritmo ** 2))
            if cuanto > 1.04 and a > marcas[-1][0]:
                c = max(0.38, 1 / cuanto) * base
                orilla = int(0.012 * f)
                marcas += [(max(marcas[-1][0] + 1, a - orilla), base), (a + orilla, c), (max(a + orilla + 1, b - orilla), c), (b + orilla, base)]
            if gesto["aprieta"].get(k):
                p0, p1 = (centros[i] if i else 0), centros[min(len(centros) - 1, i + cuantas - 1)]
                ancho = int(0.05 * f)
                fuerza += [(max(fuerza[-1][0] + 1, p0 - ancho), 0.0), (max(fuerza[-1][0] + 2, p0), gesto["aprieta"][k]), (max(fuerza[-1][0] + 3, p1), gesto["aprieta"][k]), (max(fuerza[-1][0] + 4, p1 + ancho), 0.0)]
        i += cuantas
    marcas.append((max(len(x), marcas[-1][0] + 1), marcas[-1][1] if len(marcas) == 1 else base))
    fuerza.append((max(len(x), fuerza[-1][0] + 1), 0.0))
    # El final se cae o se queda arriba en el último tercio, no en línea recta: es lo que hace una persona.
    a, b = gesto["tono"]
    n = len(x)
    y = x * 10 ** (np.interp(np.arange(n), *zip(*fuerza)) / 20)
    return deformar(y, f, marcas, [(0, a), (int(0.55 * n), a + 0.25 * (b - a)), (n, b)])


def silabas_de(texto, lengua):
    """Varias palabras dichas de un tirón: el acento que manda es el de la última."""
    n, acento = 0, 0
    for p in re.findall(r"[^\W_]+(?:'[^\W_]+)?", texto):
        a, b = silabas(p, lengua)
        acento = n + b
        n += a
    return max(1, n), acento


def corregir(hz, suya):
    """Semitonos para llevar una pieza a la altura de la voz. El motor graba cada una a la suya, y juntas parecerían recortes de varias personas."""
    if hz <= 0 or suya <= 0:
        return 0.0
    d = 12 * np.log2(suya / hz)
    if abs(d) > 9:      # una octava de más o de menos no es la voz: es que se ha medido mal
        d -= 12 * np.sign(d)
    return float(max(-6.0, min(6.0, 0.85 * d))) if abs(d) < 9 else 0.0


def montar(piezas, f, lengua, ritmo=1.0, corre=1.0):
    """[(sonido, pieza, gesto, semitonos de corrección)] -> la frase entera. Todas al mismo nivel y a la misma altura de partida: lo que suba o baje cada una lo dice su gesto.
    ritmo: la prisa de ahora mismo. corre: lo que ha elegido el piloto y no se le ha pedido al motor."""
    partes, orilla = [], int(0.004 * f)
    for x, p, g, corrige in piezas:
        y = interpretar(x, f, p, {**g, "ritmo": g["ritmo"] * corre, "tono": tuple(t + corrige for t in g["tono"])}, lengua, ritmo)
        y = y * NIVEL / (np.sqrt(np.mean(y ** 2)) + 1e-9) * 10 ** (g["db"] / 20)
        n = min(orilla, len(y) // 2)
        y[:n] *= np.linspace(0, 1, n)
        y[-n:] *= np.linspace(1, 0, n)
        partes += [np.zeros(int(g["antes"] / max(0.8, ritmo ** 1.5) * f)), y]
    x = np.concatenate(partes) if partes else np.zeros(1)
    return 0.92 * np.tanh(x / 0.92)
