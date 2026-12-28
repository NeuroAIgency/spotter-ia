"""El esquema de paradas: varias formas de acabar la carrera, puestas una al lado de otra y con lo que se tarda en cada una.

Los tiempos son una estimación con lo medido hoy: el ritmo, lo que se frenan las gomas por vuelta y lo que cuesta parar aquí."""
import math
import statistics

import simhub

GOMA_MINIMA = 25


def ritmo(vueltas):
    """(segundos por vuelta con las gomas de ahora, segundos que se pierden por cada vuelta de uso, si eso último está medido)."""
    tanda = []
    for v in vueltas:
        t = simhub.segundos(v["tiempo"])
        if v["boxes"]:
            tanda = []
        elif t > 0:
            tanda.append(t)
    todas = [simhub.segundos(v["tiempo"]) for v in vueltas if not v["boxes"] and simhub.segundos(v["tiempo"]) > 0]
    if len(todas) < 2:
        return None
    mejor = min(todas)
    base = statistics.median([t for t in tanda or todas if t <= 1.04 * mejor][-4:] or [mejor])
    limpia = [t for t in tanda if t <= 1.04 * mejor]
    if len(limpia) < 6:
        return base, 0.0, False
    pendientes = [(b - a) / (j - i) for i, a in enumerate(limpia) for j, b in enumerate(limpia) if j - i >= 2]
    return base, max(0.0, min(0.6, statistics.median(pendientes))), True


def opciones(plan, d):
    """d: posicion, total, hechas, edad (vueltas de las gomas), base, frena, medido, goma, desgaste, combustible, consumo, deposito y pierde(gomas, litros)."""
    if not plan or not d or d["total"] - d["posicion"] <= 1.05:
        return []
    fin, ahora, inicio = d["total"], d["posicion"], d["hechas"] + 1
    margen = d["consumo"] * 0.7

    def evaluar(nombre, paradas):
        """paradas: [(vuelta, si cambia gomas)]. None si no se puede hacer."""
        t, edad, goma, gasolina, desde, nuevas, tramos = 0.0, d["edad"], d["goma"], d["combustible"], ahora, False, []
        for i, (hasta, gomas) in enumerate([*paradas, (fin, None)]):
            n = hasta - desde
            if n <= 0.02:
                return None
            gasolina -= n * d["consumo"]
            if goma and d["desgaste"]:
                goma -= n * d["desgaste"]
            if gasolina < -0.01 or goma is not None and d["desgaste"] and goma < GOMA_MINIMA - 5:
                return None
            # Cada vuelta cuesta lo de ahora más lo que las gomas hayan envejecido, o menos si son más nuevas.
            t += n * d["base"] + d["frena"] * (n * (edad - d["edad"]) + n * (n - 1) / 2)
            tramos.append({"desde": round(desde, 2), "hasta": round(hasta, 2), "nuevas": nuevas, "goma": round(goma) if goma and d["desgaste"] else None})
            edad += n
            if gomas is None:
                break
            siguiente = paradas[i + 1][0] if i + 1 < len(paradas) else fin
            quiere = (siguiente - hasta) * d["consumo"] + (margen if siguiente == fin else d["consumo"] * 0.3)
            litros = max(0.0, min(quiere, d["deposito"] or quiere) - gasolina)
            if d["deposito"] and quiere > d["deposito"] + 0.01:
                return None
            t += d["pierde"](gomas, litros)
            gasolina += litros
            tramos[-1]["litros"] = math.ceil(litros)
            if gomas:
                edad, goma, nuevas = 0, 100 if goma is not None else None, True
            desde = hasta
        return {"nombre": nombre, "paradas": [{"vuelta": v, "gomas": g, "litros": tramos[i]["litros"]} for i, (v, g) in enumerate(paradas)], "tramos": tramos, "tiempo": t}

    elegidas, r = d.get("elegidas"), []
    poner = lambda clave, nombre, paradas: r.append((clave, evaluar(nombre, paradas)))
    if plan.get("hay_que_parar"):
        primera, ultima = plan["ventana_de_parada"]
        ideal, cambia = plan["parar_al_final_de_la_vuelta"], plan.get("neumaticos", "").startswith("cambiar")
        poner("ingeniero", "Una parada", [(ideal, cambia)])
        if primera < ideal:
            poner("", "Parar antes", [(primera, cambia)])
        if ultima > ideal:
            poner("", "Apurar", [(ultima, cambia)])
        poner("", "Sin cambiar gomas" if cambia else "Con gomas nuevas", [(ideal, not cambia)])
        medio = [min(max(inicio, round(ahora + (fin - ahora) * k / 3)), math.floor(fin) - 1) for k in (1, 2)]
        if fin - ahora >= 9 and medio[0] < medio[1]:
            poner("", "Dos paradas", [(medio[0], True), (medio[1], True)])
    else:
        poner("ingeniero", "Sin parar", [])
        medio = round(ahora + (fin - ahora) / 2)
        if fin - ahora >= 8 and inicio <= medio < math.floor(fin):
            poner("", "Una parada, con gomas nuevas", [(medio, True)])
    if elegidas:
        r.insert(0, ("elegido", evaluar("Tu plan", [(p["vuelta"], p["gomas"]) for p in elegidas])))
    vistos, buenos = {}, []
    for clave, x in r:
        if not x:
            continue
        firma = tuple((p["vuelta"], p["gomas"]) for p in x["paradas"])
        if firma in vistos:
            vistos[firma]["ingeniero"] |= clave == "ingeniero"
            continue
        x["elegido"], x["ingeniero"] = clave == "elegido", clave == "ingeniero"
        vistos[firma] = x
        buenos.append(x)
    if not buenos:
        return []
    if not any(x["elegido"] for x in buenos):
        for x in buenos:
            x["elegido"] = x["ingeniero"]
    rapido, empatan = min(x["tiempo"] for x in buenos), sum(x["tiempo"] < min(y["tiempo"] for y in buenos) + 0.5 for x in buenos)
    for x in buenos:
        # Con medio segundo de diferencia en toda una carrera, decir que uno es el más rápido sería inventar.
        x["mas"], x["rapido"] = round(x["tiempo"] - rapido, 1), x["tiempo"] == rapido and len(buenos) > 1 and empatan == 1
        x["tiempo"] = round(x["tiempo"], 1)
    # Arriba lo que se va a hacer; debajo, lo demás del más rápido al más lento.
    return sorted(buenos, key=lambda x: (not x["elegido"], not x["ingeniero"], x["tiempo"]))[:5]
