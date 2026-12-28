"""Memoria de cada circuito o tramo con cada coche: en qué curvas pierde, por qué, y qué ha cambiado desde la última vez.

Las curvas se guardan por los metros desde meta, no por su número: si otro día se detecta una curva más, la cinco de hoy
puede ser la seis de antes. Una visita son todas las sesiones seguidas en el mismo sitio, aunque se cierre el juego entre medias."""
from tramo import coma, lugar

ENTRE_VISITAS = 6 * 3600
MISMA_CURVA = 40        # metros que puede bailar el vértice de una vuelta a otra
TROMPO = 1.5            # segundos: eso no es trazar mal, es haberse ido, y falsearía la media
FALLA, BIEN = {False: 0.10, True: 0.25}, {False: 0.05, True: 0.12}   # en circuito y en rally, segundos de media
VUELTAS = {False: 3, True: 1}
CAUSAS = {"tarde": ("aceleras {} metros tarde", "acelerabas {} metros tarde"), "antes": ("frenas {} metros antes", "frenabas {} metros antes"),
          "lento": ("pasas {} por hora más lento", "pasabas {} por hora más lento"), "pasado": ("entras pasado y aceleras {} metros tarde", "entrabas pasado y acelerabas {} metros tarde")}


def numero_hablado(segundos):
    decimas = round(segundos * 10)
    return "menos de una décima" if decimas < 1 else "una décima" if decimas == 1 else f"{decimas} décimas" if decimas < 10 else f"{coma(segundos)} segundos"


def hace(segundos):
    dias = round(segundos / 86400)
    if dias < 1:
        return "hace unas horas"
    if dias == 1:
        return "ayer"
    if dias < 12:
        return f"hace {dias} días"
    return f"hace {round(dias / 7)} semanas" if dias < 60 else f"hace {round(dias / 30)} meses"


def causa_de(c):
    """De los promedios de una curva, lo que más pesa: (clave, cuánto). Los mismos pesos que usa el entrenador."""
    tarde, antes, lento = c["tarde"], c["antes"], c["lento"]
    if tarde > 10 and lento < -3:
        return "pasado", round(tarde)
    peso, clave, cuanto = max((tarde / 60, "tarde", tarde), (antes / 90, "antes", antes), (lento / 12, "lento", lento))
    return (clave, round(cuanto)) if peso > 0.08 and round(cuanto) >= 1 else None


def frase_causa(causa, pasado=False):
    return CAUSAS[causa[0]][pasado].format(causa[1]) if causa else ""


def juntar(filas):
    """Suma filas de la misma curva. Las medias no cuentan los trompos."""
    n = sum(f["vueltas"] for f in filas)
    media = lambda k: sum(f[k] for f in filas) / n if n else 0.0
    return {"vueltas": n, "trompos": sum(f["trompos"] for f in filas), "media": media("segundos"), "tarde": media("tarde"), "antes": media("antes"), "lento": media("lento"), "entrada": media("entrada")}


class Memoria:
    def __init__(self, sql, cambiar, varios):
        self._sql, self._cambiar, self._varios = sql, cambiar, varios

    # --- los nombres que les pone el piloto ------------------------------------------------
    def nombres(self, juego, circuito):
        return [(f["metros"], f["nombre"]) for f in self._sql("SELECT metros, nombre FROM nombres WHERE juego=? AND circuito=?", juego, circuito)]

    def nombrar(self, juego, circuito, metros, nombre):
        """Vale para todos los coches. Sin nombre, vuelve a su número."""
        self._cambiar("DELETE FROM nombres WHERE juego=? AND circuito=? AND ABS(metros-?) <= 60", juego, circuito, metros)
        nombre = " ".join(str(nombre or "").split())[:24]
        if nombre:
            self._cambiar("INSERT INTO nombres VALUES (?,?,?,?)", juego, circuito, metros, nombre)

    def apuntar(self, sesion, medidas, largo, archivo=None):
        filas = [(sesion, m["metros"], m["sitio"], *((0, 0.0, 1, 0.0, 0.0, 0.0, 0.0) if m["perdido"] > TROMPO else (1, m["perdido"], 0, m["tarde"], m["antes"], m["lento"], m.get("entrada", 0.0)))) for m in medidas]
        if filas:
            self._varios("INSERT INTO curvas (sesion, metros, sitio, vueltas, segundos, trompos, tarde, antes, lento, entrada) VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(sesion, metros) DO UPDATE SET sitio=excluded.sitio, vueltas=vueltas+excluded.vueltas, "
                         "segundos=segundos+excluded.segundos, trompos=trompos+excluded.trompos, tarde=tarde+excluded.tarde, antes=antes+excluded.antes, lento=lento+excluded.lento, entrada=entrada+excluded.entrada", filas)
        if medidas and largo:
            self._cambiar("UPDATE sesiones SET largo=?, archivo=? WHERE id=? AND (largo IS NOT ? OR archivo IS NOT ?)", largo, archivo, sesion, largo, archivo)

    def visitas(self, juego, coche, circuito):
        """De la más antigua a la última: cuándo, vueltas, mejor tiempo y sus curvas."""
        sesiones = self._sql("SELECT s.id, s.hora, s.tipo, s.largo, s.archivo, MAX(v.hora) fin, COUNT(v.id) n, MIN(CASE WHEN v.valida THEN v.tiempo END) mejor FROM sesiones s "
                             "JOIN vueltas v ON v.sesion=s.id WHERE s.juego=? AND s.coche=? AND s.circuito=? GROUP BY s.id ORDER BY s.hora", juego, coche, circuito)
        r = []
        for s in sesiones:
            if not r or s["hora"] - r[-1]["fin"] > ENTRE_VISITAS:
                r.append({"hora": s["hora"], "fin": s["hora"], "vueltas": 0, "mejor": None, "sesiones": [], "largo": None, "archivo": None, "rally": s["tipo"] == "Rally"})
            v = r[-1]
            v["fin"], v["vueltas"] = max(v["fin"], s["fin"] or 0), v["vueltas"] + s["n"]
            v["mejor"] = min((x for x in (v["mejor"], s["mejor"]) if x), default=None)
            v["largo"], v["archivo"] = s["largo"] or v["largo"], s["archivo"] or v["archivo"]
            v["sesiones"].append(s["id"])
        return r

    def comparar(self, juego, coche, circuito, cuantas=8):
        """Curva a curva, cómo ha ido en cada visita. None si todavía no hay nada guardado."""
        visitas = self.visitas(juego, coche, circuito)[-cuantas:]
        filas = []
        for i, v in enumerate(visitas):
            for s in v["sesiones"]:
                filas += [{**dict(f), "visita": i} for f in self._sql("SELECT * FROM curvas WHERE sesion=?", s)]
        if not filas:
            return None
        rally, grupos = visitas[-1]["rally"], []
        for f in sorted(filas, key=lambda f: f["metros"]):
            if grupos and f["metros"] - grupos[-1][-1]["metros"] <= MISMA_CURVA and f["metros"] - grupos[-1][0]["metros"] <= 2 * MISMA_CURVA:
                grupos[-1].append(f)
            else:
                grupos.append([f])
        curvas, bautizadas = [], self.nombres(juego, circuito)
        for g in grupos:
            por_visita = [juntar([f for f in g if f["visita"] == i]) for i in range(len(visitas))]
            nueva = max(g, key=lambda f: (f["visita"], f["sesion"], f["vueltas"]))
            curvas.append({"sitio": nueva["sitio"], "metros": round(sum(f["metros"] for f in g) / len(g)), "visitas": [p if p["vueltas"] >= VUELTAS[rally] else None for p in por_visita],
                           "trompos": por_visita[-1]["trompos"]})
            curvas[-1]["nombre"] = next((n for m, n in bautizadas if abs(m - curvas[-1]["metros"]) <= 60), None)
            curvas[-1]["como"] = f"curva {curvas[-1]['nombre']}" if curvas[-1]["nombre"] and not rally else lugar(nueva["sitio"], rally)
        for c in curvas:
            hoy, antes = c["visitas"][-1], next((v for v in reversed(c["visitas"][:-1]) if v), None)
            c["hoy"], c["antes"] = hoy, antes
            mal, bien = FALLA[rally], BIEN[rally]
            c["estado"] = (None if not hoy else ("sigue" if antes and antes["media"] >= mal else "nueva" if antes else "falla") if hoy["media"] >= mal
                           else "corregida" if antes and antes["media"] >= mal and hoy["media"] <= bien else "bien")
        return {"visitas": visitas, "curvas": curvas, "rally": rally, "largo": next((v["largo"] for v in reversed(visitas) if v["largo"]), None)}

    # --- dicho por radio --------------------------------------------------------------
    def al_llegar(self, clave, ahora):
        """Lo que fallaba la última vez, para tenerlo presente antes de salir."""
        r = self.comparar(*clave)
        if not r or ahora - r["visitas"][-1]["fin"] < ENTRE_VISITAS:
            return ""
        malas = sorted((c for c in r["curvas"] if c["hoy"] and c["hoy"]["media"] >= FALLA[r["rally"]]), key=lambda c: -c["hoy"]["media"])[:2]
        if not malas:
            return ""
        sitio, porque = malas[0]["como"], frase_causa(causa_de(malas[0]["hoy"]), True)
        texto = f"{'El' if r['rally'] else 'La'} {sitio} era donde más perdías, {hace(ahora - r['visitas'][-1]['fin'])}" + (f": {porque}." if porque else ".")
        if len(malas) > 1:
            texto += f" Y después, {'el' if r['rally'] else 'la'} {malas[1]['como']}."
        return texto

    def balance(self, clave):
        """Con unas vueltas hechas: qué ha arreglado desde la otra vez y qué se le va ahora."""
        r = self.comparar(*clave)
        if not r or not any(c["antes"] for c in r["curvas"]):
            return ""
        el, de = ("El" if r["rally"] else "La"), lambda e: sorted((c for c in r["curvas"] if c["estado"] == e), key=lambda c: -(c["antes"] if e == "corregida" else c["hoy"])["media"])
        frases = []
        for c in de("corregida")[:1]:
            frases.append(f"{el} {c['como']} ya {'lo' if r['rally'] else 'la'} tienes: antes perdías {numero_hablado(c['antes']['media'])}.")
        for c in de("nueva")[:1]:
            porque = frase_causa(causa_de(c["hoy"]))
            frases.append(f"Ahora se te va en {el.lower()} {c['como']}" + (f": {porque}." if porque else "."))
        if len(frases) < 2:
            for c in de("sigue")[:1]:
                porque = frase_causa(causa_de(c["hoy"]))
                frases.append(f"{el} {c['como']} se te sigue resistiendo" + (f": {porque}." if porque else "."))
        return " ".join(frases)

    # --- para la IA y para la pantalla ---------------------------------------------------
    def para_la_ia(self, clave, ahora):
        r = self.comparar(*clave)
        if not r:
            return None
        def una(c):
            x = {"sitio": c["como"], "estado": {"corregida": "la fallaba y ya no", "nueva": "antes la hacía bien y ahora pierde", "sigue": "la fallaba y la sigue fallando", "falla": "pierde aquí"}[c["estado"]]}
            if c["hoy"]:
                x["pierde_de_media_segundos"], x["por_que"] = round(c["hoy"]["media"], 2), frase_causa(causa_de(c["hoy"]))
            if c["antes"]:
                x["antes_perdia_segundos"], x["antes_por_que"] = round(c["antes"]["media"], 2), frase_causa(causa_de(c["antes"]), True)
            if c["trompos"]:
                x["veces_que_se_ha_ido_aqui"] = c["trompos"]
            return {k: v for k, v in x.items() if v not in ("", None)}
        curvas = sorted((c for c in r["curvas"] if c["estado"] and c["estado"] != "bien"), key=lambda c: -max((c["hoy"] or {}).get("media", 0), (c["antes"] or {}).get("media", 0)))[:8]
        otros = []
        for f in self._sql("SELECT DISTINCT coche FROM sesiones s WHERE juego=? AND circuito=? AND coche != ? AND EXISTS (SELECT 1 FROM curvas c WHERE c.sesion=s.id) LIMIT 4", clave[0], clave[2], clave[1]):
            o = self.comparar(clave[0], f["coche"], clave[2], 3)
            malas = sorted((c for c in o["curvas"] if c["estado"] in ("sigue", "nueva", "falla")), key=lambda c: -c["hoy"]["media"])[:3]
            if malas:
                otros.append({"coche": f["coche"], "pierde_en": [c["como"] + (f" ({frase_causa(causa_de(c['hoy']))})" if causa_de(c["hoy"]) else "") for c in malas]})
        visitas = r["visitas"]
        return {"visitas_a_este_sitio": len(visitas), **({"la_anterior": hace(ahora - visitas[-2]["fin"])} if len(visitas) > 1 else {}), "curvas": [una(c) for c in curvas], **({"con_otros_coches": otros} if otros else {})}

    @staticmethod
    def color(hoy, rally):
        return None if not hoy else "rojo" if hoy["media"] >= FALLA[rally] else "verde" if hoy["media"] <= BIEN[rally] else "ambar"

    def ficha(self, juego, coche, circuito, escrito):
        r = self.comparar(juego, coche, circuito)
        if not r:
            return None
        largo = r["largo"] or max(c["metros"] for c in r["curvas"]) * 1.05
        return {"juego": juego, "archivo": next((v["archivo"] for v in reversed(r["visitas"]) if v["archivo"]), None), "circuito": circuito, "coche": coche, "rally": r["rally"], "largo": round(largo), "frase": self.balance((juego, coche, circuito)),
                "visitas": [{"hora": v["hora"], "vueltas": v["vueltas"], "mejor": escrito(v["mejor"])} for v in r["visitas"]],
                "curvas": [{"nombre": c["como"][0].upper() + c["como"][1:], "propio": c["nombre"] or "", "metros": c["metros"], "color": self.color(c["hoy"], r["rally"]), "numero": coma(c["sitio"] / 10) if r["rally"] else str(c["sitio"]), "donde": round(min(1, c["metros"] / largo), 4), "estado": c["estado"],
                            "hoy": round(max(0, c["hoy"]["media"]), 3) if c["hoy"] else None, "antes": round(max(0, c["antes"]["media"]), 3) if c["antes"] else None,
                            "entrada": round(max(0, c["hoy"]["entrada"]), 3) if c["hoy"] else None, "salida": round(max(0, c["hoy"]["media"] - c["hoy"]["entrada"]), 3) if c["hoy"] else None,
                            "causa": frase_causa(causa_de(c["hoy"])) if c["hoy"] and c["hoy"]["media"] >= BIEN[r["rally"]] else "", "trompos": c["trompos"]} for c in r["curvas"]]}
