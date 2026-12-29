"""Los reglajes que ha probado el piloto en cada circuito con cada coche: cuánto corre con cada uno, si el nuevo mejora al de antes y cuál es el mejor de cada sitio.

Cada vuelta limpia se apunta al reglaje que llevaba. En Assetto Corsa se leen sus valores, así que sirve también para los que ponga el piloto a mano y se puede
volver a poner cualquiera. En los demás juegos solo se sabe lo que se haya apuntado, con palabras.

Una vuelta suelta no dice nada: se compara el ritmo de varias, y si la diferencia cabe en lo que ya varían, se dice que no la hay."""
import hashlib
import json
import math
import re
import statistics
import time

import numpy as np

MINIMO = {False: 3, True: 2}       # vueltas limpias (o pasadas, en rally) para opinar de un reglaje
CON_DUDA = 7                       # si con las primeras no está claro, se espera hasta aquí antes de decir que da igual
# Cuántas veces tiene que pasar la diferencia a lo que bailan sus vueltas, según las que haya (t de Student al 1 %). Con pocas, muchas: si no, se ven mejoras donde no las hay.
# Y un poco más, porque se mira después de cada vuelta y no una sola vez.
EXIGE = {2: 11.0, 3: 6.5, 4: 5.2, 5: 4.5, 6: 4.1, 7: 3.9, 8: 3.75, 9: 3.6, 10: 3.55}
POR_LITRO = 0.0003                 # lo que cuesta un litro de más, en parte del tiempo de vuelta: unas tres décimas cada diez litros
GRUPOS = (("lentas", 0, 100), ("medias", 100, 170), ("rápidas", 170, 999))
OTRO_CALOR = 8                     # grados de asfalto de diferencia desde los que conviene avisar
SIN_MEJORAR = 2                    # correcciones seguidas sin ganar nada: ahí se para
PIDE_MEJOR = re.compile(r"\b(mejor|bueno|[oó]ptimo)\b.{0,30}\b(reglaje|set[\s-]?up)\b|\b(reglaje|set[\s-]?up)\b.{0,40}\b(mejor|funcion[oó]|fue|iba|[oó]ptimo|bueno)\b", re.I)
PIDE_PONERLO = re.compile(r"\b(pon\w*|carga\w*|m[eé]te\w*|usa|quiero|vuelve)\b", re.I)


def huella(valores):
    return hashlib.sha1(json.dumps(sorted((k, round(float(v), 4)) for k, v in valores.items())).encode()).hexdigest()[:16] if valores else ""


def corregido(tiempo, gasolina, referencia):
    """El tiempo que habría hecho con la misma gasolina que la otra tanda."""
    return tiempo * (1 - POR_LITRO * (gasolina - referencia)) if gasolina is not None and referencia is not None else tiempo


def ritmo(tiempos):
    """(ritmo, cuánto varía, vueltas que cuentan): la media de sus vueltas, sin las que salieron mal.
    No se cogen solo las más rápidas: el que más vueltas tuviera saldría ganando siempre."""
    if not tiempos:
        return None
    usadas = [t for t in tiempos if t <= 1.025 * min(tiempos)]
    return statistics.mean(usadas), (statistics.stdev(usadas) if len(usadas) > 1 else 0.0), len(usadas)


def segundos(x):
    return f"{abs(x):.2f}".replace(".", ",")


class Probados:
    def __init__(self, sql, cambiar):
        self.sql, self.cambiar = sql, cambiar
        sql("CREATE TABLE IF NOT EXISTS probados (id INTEGER PRIMARY KEY, hora REAL, juego TEXT, coche TEXT, circuito TEXT, huella TEXT, valores TEXT, texto TEXT, de TEXT, ficha TEXT, UNIQUE (juego, coche, circuito, huella))")
        sql("CREATE TABLE IF NOT EXISTS probados_vueltas (reglaje INTEGER, hora REAL, tiempo REAL, gasolina REAL, aire REAL, pista REAL)")
        sql("CREATE INDEX IF NOT EXISTS por_reglaje ON probados_vueltas (reglaje)")
        self.olvidar_sesion()

    def olvidar_sesion(self):
        self.clave, self.puesto, self.anterior, self.ultima, self.bueno = None, None, None, None, None
        self.trazas, self.opinado, self.fallos, self.tandas, self.curvas = {}, set(), 0, {}, []

    # --- cada vuelta --------------------------------------------------------------------------
    def vuelta(self, clave, marca, valores, texto, de, vuelta, n, curvas, rally, ahora=None, ficha=()):
        """clave: juego, coche y circuito. marca: qué reglaje lleva. Devuelve la comparación con el de antes, si ya se puede hacer, o None."""
        ahora = time.time() if ahora is None else ahora
        if clave != self.clave:
            self.olvidar_sesion()
            self.clave = clave
        if not marca or not vuelta.valida or getattr(vuelta, "crudo", None) is None and not rally:
            return None
        f = self.sql("SELECT id FROM probados WHERE juego=? AND coche=? AND circuito=? AND huella=?", *clave, marca)
        cual = f[0]["id"] if f else self.cambiar("INSERT INTO probados (hora, juego, coche, circuito, huella, valores, texto, de, ficha) VALUES (?,?,?,?,?,?,?,?,?)", ahora, *clave, marca, json.dumps(valores) if valores else None, texto, de, json.dumps(list(ficha), ensure_ascii=False))
        if cual != self.puesto:
            self._cambia(cual, rally)
        gasolina, pista = n.get("Fuel") or None, n.get("RoadTemperature") or None
        dato = {"tiempo": float(vuelta.tiempo), "gasolina": gasolina, "pista": pista}
        self.tanda.append(dato)
        self.cambiar("INSERT INTO probados_vueltas VALUES (?,?,?,?,?,?)", cual, ahora, float(vuelta.tiempo), gasolina, n.get("AirTemperature") or None, pista)
        if getattr(vuelta, "crudo", None) is not None:
            self._trazar(cual, vuelta)
        self.curvas = curvas
        return self.comparar(rally)

    @property
    def tanda(self):
        """Las vueltas de hoy con el que lleva puesto."""
        return self.tandas.setdefault(self.puesto, []) if self.puesto is not None else []

    def _cambia(self, cual, rally):
        """Con cuál se va a comparar: con el bueno de hasta ahora. Uno que no mejoró, o que casi no rodó, no pasa a ser la referencia."""
        u, viejo = self.ultima, self.puesto
        fallido = u and u["nuevo"] == viejo and u["como"] != "mejor"
        if viejo is not None and len(self.tanda) >= MINIMO[rally] and not fallido:
            self.anterior = viejo
        if self.anterior == cual:
            self.anterior = None   # ha vuelto al bueno: no hay nada que comparar
            self.bueno = cual
        elif self.anterior is None and self.bueno not in (None, cual) and fallido:
            self.anterior = self.bueno
        self.puesto = cual
        self.opinado.discard((self.anterior, cual))

    def _trazar(self, cual, vuelta):
        """Por dónde va ganando el tiempo: de cada reglaje, la media de sus tres mejores vueltas de hoy."""
        suyas = self.trazas.setdefault(cual, [])
        suyas.append((float(vuelta.tiempo), vuelta.t, vuelta.v))
        suyas.sort(key=lambda x: x[0])
        del suyas[3:]

    # --- el nuevo contra el de antes ----------------------------------------------------------------
    def comparar(self, rally=False):
        """Con vueltas de los dos en esta misma sesión, que es cuando la pista y las manos son las mismas."""
        par = (self.anterior, self.puesto)
        if None in par or par in self.opinado:
            return None
        a, b = self.tandas.get(self.anterior, []), self.tanda
        if len(a) < MINIMO[rally] or len(b) < MINIMO[rally]:
            return None
        llevaba = [x["gasolina"] for x in a if x["gasolina"]]
        ref = statistics.median(llevaba) if llevaba and all(x["gasolina"] for x in b) else None
        ra, rb = (ritmo([corregido(x["tiempo"], x["gasolina"], ref) for x in l]) for l in (a, b))
        dif = rb[0] - ra[0]
        libres = max(2, ra[2] + rb[2] - 2)
        juntos = math.sqrt(((ra[2] - 1) * ra[1] ** 2 + (rb[2] - 1) * rb[1] ** 2) / libres)
        ruido = max(juntos, 0.0002 * ra[0]) * math.sqrt(1 / ra[2] + 1 / rb[2])
        margen = EXIGE.get(libres, 3.3) * ruido
        claro = abs(dif) > max(0.0006 * ra[0], margen)
        if not claro and len(b) < CON_DUDA:
            return None   # aún no: unas vueltas más pueden aclararlo
        self.opinado.add(par)
        mejora = "mejor" if claro and dif < 0 else "peor" if claro else "igual"
        self.fallos = 0 if mejora == "mejor" else self.fallos + 1
        donde = self._donde(*par)
        r = {"antes": par[0], "nuevo": par[1], "dif": round(dif, 3), "margen": round(margen, 3), "como": mejora, "ritmo_antes": round(ra[0], 3), "ritmo_nuevo": round(rb[0], 3), "vueltas": [len(a), len(b)], "donde": donde,
             "calor": self._calor(a, b), "gasolina": ref is not None}
        self.ultima = r
        return r

    @staticmethod
    def _calor(a, b):
        ca, cb = ([x["pista"] for x in l if x["pista"]] for l in (a, b))
        return round(statistics.mean(cb) - statistics.mean(ca)) if ca and cb else 0

    def _donde(self, antes, nuevo):
        """Segundos que gana (negativo) o pierde el nuevo en las curvas lentas, medias y rápidas, y en las rectas."""
        A, B = self.trazas.get(antes), self.trazas.get(nuevo)
        if not A or not B or not self.curvas or len(A[0][1]) != len(B[0][1]):
            return {}
        ta, va, tb = np.mean([x[1] for x in A], axis=0), np.mean([x[2] for x in A], axis=0), np.mean([x[1] for x in B], axis=0)
        return self._repartir(ta, va, tb, self.curvas)

    @staticmethod
    def _repartir(ta, va, tb, curvas):
        n, dif = len(ta) - 1, tb - ta
        r, en_curvas = {}, 0.0
        for i, c in enumerate(curvas):
            desde = max(c["inicio"] - 0.02, curvas[i - 1]["fin"] if i else 0.0)
            hasta = min(c["fin"] + 0.02, curvas[i + 1]["inicio"] if i + 1 < len(curvas) else 1.0)
            a, b = int(max(0, desde) * n), int(min(1, hasta) * n)
            if b <= a:
                continue
            gana, minima = float(dif[b] - dif[a]), float(va[a:b + 1].min())
            tipo = next(k for k, x, y in GRUPOS if x <= minima < y)
            r[tipo] = r.get(tipo, 0.0) + gana
            en_curvas += gana
        r["rectas"] = float(dif[-1]) - en_curvas
        return {k: round(v, 3) for k, v in r.items()}

    # --- el mejor de cada sitio ------------------------------------------------------------------------
    def de(self, juego, coche, circuito, rally=False):
        """Todos los probados ahí, del más rápido al más lento. Los que tienen pocas vueltas van al final, sin puesto."""
        filas = self.sql("SELECT * FROM probados WHERE juego=? AND coche=? AND circuito=? ORDER BY id", juego, coche, circuito)
        if not filas:
            return []
        marcas = ",".join("?" * len(filas))
        vueltas = {}
        for v in self.sql(f"SELECT * FROM probados_vueltas WHERE reglaje IN ({marcas})", *[f["id"] for f in filas]):
            vueltas.setdefault(v["reglaje"], []).append(v)
        litros = [v["gasolina"] for l in vueltas.values() for v in l if v["gasolina"]]
        ref, r = (statistics.median(litros) if litros else None), []
        for i, f in enumerate(filas, 1):
            suyas = vueltas.get(f["id"], [])
            m = ritmo([corregido(v["tiempo"], v["gasolina"], ref) for v in suyas])
            if not m:
                continue
            calor = [v["pista"] for v in suyas if v["pista"]]
            r.append({"id": f["id"], "numero": i, "hora": max(v["hora"] for v in suyas), "ritmo": round(m[0], 3), "mejor_vuelta": min(v["tiempo"] for v in suyas), "varia": round(m[1], 3), "vueltas": len(suyas), "pista": round(statistics.mean(calor)) if calor else None,
                      "valores": json.loads(f["valores"]) if f["valores"] else None, "texto": f["texto"] or "", "de": f["de"] or "", "huella": f["huella"], "ficha": json.loads(f["ficha"] or "[]"),
                      # Sin valores ni nada apuntado no se sabe qué reglaje era: no puede ser el bueno de ningún sitio.
                      "vale": len(suyas) >= MINIMO[rally] and bool(f["valores"] or f["texto"])})
        r.sort(key=lambda x: (not x["vale"], x["ritmo"]))
        # Por unas milésimas no se le quita el puesto al que ya lo tenía.
        empatan = [x for x in r if x["vale"] and x["ritmo"] - r[0]["ritmo"] < 0.0006 * r[0]["ritmo"]]
        if empatan:
            bueno = min(empatan, key=lambda x: x["id"])
            r.remove(bueno)
            r.insert(0, bueno)
        for x in r:
            x["mas"] = max(0.0, round(x["ritmo"] - r[0]["ritmo"], 3))
        return r

    def mejor(self, juego, coche, circuito, rally=False):
        l = self.de(juego, coche, circuito, rally)
        return l[0] if l and l[0]["vale"] else None

    def sitios(self, cuantos=60):
        """Un renglón por coche y circuito, con su ganador."""
        r = []
        for f in self.sql("SELECT juego, coche, circuito, COUNT(*) n, MAX(id) u FROM probados GROUP BY juego, coche, circuito ORDER BY u DESC LIMIT ?", cuantos):
            m = self.mejor(f["juego"], f["coche"], f["circuito"])
            r.append({"juego": f["juego"], "coche": f["coche"], "circuito": f["circuito"], "probados": f["n"], "mejor": m and {k: m[k] for k in ("id", "numero", "ritmo", "hora", "vueltas", "pista")}})
        return r

    def de_otro_circuito(self, juego, coche, circuito):
        """Con ese coche, el circuito donde más se ha afinado: solo como punto de partida."""
        l = [(len(d), d[0], f["circuito"]) for f in self.sql("SELECT DISTINCT circuito FROM probados WHERE juego=? AND coche=? AND circuito != ? AND valores IS NOT NULL", juego, coche, circuito) if (d := [x for x in self.de(juego, coche, f["circuito"]) if x["vale"]])]
        return max(l, key=lambda x: (x[0], x[1]["vueltas"])) if l else None

    def uno(self, cual):
        f = self.sql("SELECT * FROM probados WHERE id=?", int(cual))
        return {**dict(f[0]), "valores": json.loads(f[0]["valores"]) if f[0]["valores"] else None} if f else None

    def borrar(self, cual):
        self.cambiar("DELETE FROM probados_vueltas WHERE reglaje=?", int(cual))
        self.cambiar("DELETE FROM probados WHERE id=?", int(cual))
        if int(cual) in (self.puesto, self.anterior):
            self.olvidar_sesion()

    def para_la_ia(self, clave, escrito, rally=False):
        l = self.de(*clave, rally)
        r = {}
        if l:
            r["reglajes_probados_aqui_con_este_coche"] = [{"numero": x["numero"], "ritmo": escrito(x["ritmo"]), "segundos_mas_que_el_mejor": x["mas"], "vueltas": x["vueltas"], "asfalto_a": x["pista"], "que_se_cambio": x["texto"][:200], **({"es_el_mejor_de_aqui": True} if i == 0 and x["vale"] else {})} for i, x in enumerate(l[:5])]
        if self.ultima:
            u = self.ultima
            r["ultimo_reglaje_frente_al_anterior"] = {"resultado": u["como"], "segundos_por_vuelta": u["dif"], "por_zonas_en_negativo_lo_que_gana": u["donde"]}
        return r


# --- contarlo ------------------------------------------------------------------------------------------
def frase(r):
    """El resultado, en una o dos frases: cuánto y dónde."""
    s = segundos(r["dif"])
    if r["como"] == "igual":
        texto = f"Entre este reglaje y el de antes no hay una diferencia clara: {s} segundos, y tus vueltas ya varían más que eso."
    else:
        texto = f"El reglaje nuevo {'mejora' if r['como'] == 'mejor' else 'es peor'}: {s} segundos {'más rápido' if r['dif'] < 0 else 'más lento'} por vuelta."
        nombres = {"lentas": "las curvas lentas", "medias": "las curvas medias", "rápidas": "las curvas rápidas", "rectas": "las rectas"}
        zonas = sorted(((v, k) for k, v in r["donde"].items() if abs(v) >= 0.05), key=lambda x: x[0])
        gana, pierde = [x for x in zonas if x[0] < 0][:1], [x for x in reversed(zonas) if x[0] > 0][:1]
        if gana:
            texto += f" Ganas {segundos(gana[0][0])} en {nombres[gana[0][1]]}."
        if pierde:
            texto += f" Pierdes {segundos(pierde[0][0])} en {nombres[pierde[0][1]]}."
    if abs(r["calor"]) >= OTRO_CALOR:
        texto += f" Ojo, el asfalto está {abs(r['calor'])} grados más {'caliente' if r['calor'] > 0 else 'frío'} que antes, y eso también cuenta."
    return texto


def al_llegar(m, lleva, circuito, escrito, hace, pista=None, se_puede=False):
    """Al salir en un circuito: qué reglaje le fue mejor ahí. lleva: si ya es el que tiene puesto."""
    if lleva:
        return f"Ya llevas el reglaje que mejor te ha ido en {circuito}. Ritmo de {escrito(m['ritmo'])}."
    texto = f"En {circuito}, con este coche, el que mejor te ha ido es el reglaje {m['numero']}. Lo llevaste {hace}. Ritmo de {escrito(m['ritmo'])}."
    if pista and m["pista"] and abs(pista - m["pista"]) >= OTRO_CALOR:
        texto += f" Aquel día el asfalto estaba a {m['pista']} grados, y hoy a {round(pista)}."
    return texto + (" Si lo quieres, di «ponme el mejor reglaje»." if se_puede else "")
