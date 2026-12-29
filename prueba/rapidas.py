"""Respuestas inmediatas a los botones, sin pasar por la IA."""
import re

import lmu

SIN_DATOS = "Todavía no me llegan datos del juego."


def coma(numero):
    return f"{numero:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def gasolina(lector, carrera):
    n = lector.datos["NewData"]
    hay, consumo = n.get("Fuel") or 0, carrera.consumo(lector)
    unidad = "galones" if "Gal" in str(n.get("FuelUnit")) else "litros"
    texto = f"Quedan {coma(hay)} {unidad}"
    if not consumo:
        return texto + ". Aún no sé cuánto gastas por vuelta."
    texto += f", para {coma(hay / consumo)} vueltas."
    mas = getattr(lector, "mas", None)
    if mas is not None and mas.queda is not None and lmu.es(lector.datos.get("GameName")):
        texto += f" De energía, el {round(mas.queda)} por ciento" + (f", para {coma(mas.queda / mas.por_vuelta)} vueltas." if mas.por_vuelta else ".")
    plan = carrera.plan
    if plan and "combustible_que_falta_para_acabar" in plan:
        texto += f" Faltan {coma(plan['combustible_que_falta_para_acabar'])} para acabar."
    elif plan and plan.get("combustible_que_sobra", -1) >= 0:
        texto += f" Llegas, y sobran {coma(plan['combustible_que_sobra'])}."
    return texto


def deposito(lector, carrera):
    n = lector.datos["NewData"]
    hay = n.get("Fuel") or 0
    return f"Quedan {coma(hay)} {'galones' if 'Gal' in str(n.get('FuelUnit')) else 'litros'}." if hay else "Este juego no me da la gasolina."


def neumaticos(lector, carrera):
    n = lector.datos["NewData"]
    di, dd, ti, td = (round(n.get("TyreWear" + r) or 0) for r in ("FrontLeft", "FrontRight", "RearLeft", "RearRight"))
    if not (di and dd and ti and td):
        return "Este juego no me está dando el estado de las gomas."
    return f"Goma que queda: delante, {di} izquierda y {dd} derecha. Detrás, {ti} y {td} por ciento."


def rivales(lector, carrera):
    _, delante, detras = lector.vecinos()
    partes = []
    for lado, rival in (("Delante", delante), ("Detrás", detras)):
        hueco = rival.get("RelativeGapToPlayer") if rival else None
        if hueco is not None:
            partes.append(f"{lado}, {rival.get('Name')} a {coma(abs(hueco))} segundos.")
    return " ".join(partes) or "No veo a nadie cerca."


def estrategia(lector, carrera):
    plan = carrera.plan
    if not plan:
        return "Aún no tengo plan: necesito estar en carrera y un par de vueltas."
    if not plan["hay_que_parar"]:
        if "vais_muy_justos_hay_que_ahorrar" in plan:
            return "No paramos, pero vas muy justo de gasolina. Hay que ahorrar."
        return "No hace falta parar."
    texto = f"Paramos al final de la vuelta {plan['parar_al_final_de_la_vuelta']}."
    if plan.get("repostar"):
        texto += f" Repostamos {plan['repostar']}."
    if plan.get("neumaticos"):
        texto += f" Gomas: {plan['neumaticos']}."
    return texto


FRASES = {"gasolina": gasolina, "neumaticos": neumaticos, "rivales": rivales, "estrategia": estrategia}
# En un tramo no hay rivales ni plan: lo que importa es cómo va contra el reloj.
EN_RALLY = {"gasolina": deposito, "neumaticos": neumaticos, "rivales": lambda lector, carrera: lector.tramo.frase(), "estrategia": lambda lector, carrera: lector.tramo.frase()}


def frase(cual, lector, carrera):
    return (EN_RALLY if lector.rally else FRASES)[cual](lector, carrera)


# Cuando ChatGPT no contesta, lo que se puede saber sin él se dice igual.
SIN_IA = (("gasolina", r"gasolina|combust|dep[oó]sito|fuel|lit(ro|re|er)s?|\bllego\b|llegamos|\bgas\b|essence|carburant|benzina|sprit|kraftstoff|tanque|r[ée]servoir"),
          ("estrategia", r"\bparo\b|paramos|parada|box|estrat|strat|\bplan|\bstop|\bpits?\b|arr[êe]t|sost[ae]"),
          ("neumaticos", r"\bgom(as?|m[ae])\b|neum[aá]ticos?|ruedas?|ty?i?res?\b|pneus?|reifen"),
          ("rivales", r"delante|detr[aá]s|riva[li]|qui[eé]n|distancia|hueco|segundos|ahead|behind|\bwho\b|\bgap|frente|atr[áa]s|quem|devant|derri[èe]re|\bqui\b|davanti|dietro|\bchi\b|\bvor|hinter|\bwer\b"))


def sin_ia(pregunta, lector, carrera):
    if not lector.jugando():
        return None
    cual = next((c for c, patron in SIN_IA if re.search(patron, pregunta, re.I)), None)
    if not cual and lector.rally and re.search(r"tramo|tiempo|kil[oó]metro|c[oó]mo voy|queda|stage|how am i|especial|sp[ée]ciale|prova|pr[üu]fung", pregunta, re.I):
        cual = "estrategia"
    return frase(cual, lector, carrera) if cual else None


def responder(cual, lector, carrera):
    return frase(cual, lector, carrera) if lector.jugando() else SIN_DATOS
