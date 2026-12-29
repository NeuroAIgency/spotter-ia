"""Los pequeños detalles: saludar, acordarse de un cumpleaños o de una victoria, celebrar y despedirse. Y las sanciones, que las canta el comisario."""
import random
import time

import simhub

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
DIA = 86400


def hace_mucho(segundos):
    dias = segundos / DIA
    if dias < 45:
        return ""
    meses = round(dias / 30.4)
    return f"{meses} meses" if meses < 12 else "un año" if meses < 18 else f"{round(meses / 12)} años"


def saludo(ahora, nombre, cumple, ultima):
    """Al salir a pista por primera vez en el día. ultima: cuándo corrió la última vez, o None."""
    t = time.localtime(ahora)
    hora = "Buenos días" if 6 <= t.tm_hour < 13 else "Buenas tardes" if 13 <= t.tm_hour < 21 else "Buenas noches"
    texto = f"{hora}, {nombre}." if nombre else f"{hora}."
    if cumple and cumple == time.strftime("%d-%m", t):
        return texto + " ¡Y feliz cumpleaños! El regalo te lo haces tú en pista."
    mucho = hace_mucho(ahora - ultima) if ultima else ""
    if mucho:
        return texto + f" ¡Cuánto tiempo! Hace {mucho} que no salíamos."
    return texto + " " + random.choice(("Prueba de radio, ¿me recibes bien?", "Radio abierta. Cuando quieras.", "Todo listo por aquí. Vamos a ello."))


class Recuerdos:
    """Lo que el historial del piloto permite recordar en cada sitio."""

    def __init__(self, sql):
        self.sql = sql

    def ultima_vez(self, salvo=None):
        return self.sql("SELECT MAX(hora) h FROM sesiones WHERE id != ?", salvo or -1)[0]["h"]

    def primera_carrera(self, juego, coche):
        """Si nunca ha corrido una carrera con él, aunque lo haya probado."""
        antes = self.sql("SELECT COUNT(*) n FROM sesiones")[0]["n"]
        return antes >= 3 and not self.sql("SELECT COUNT(*) n FROM sesiones WHERE juego=? AND coche=? AND lower(tipo) LIKE '%race%'", juego, coche)[0]["n"]

    def victoria_aqui(self, juego, circuito):
        f = self.sql("SELECT hora, coche FROM sesiones WHERE juego=? AND circuito=? AND acabada=1 AND puesto=1 ORDER BY id DESC LIMIT 1", juego, circuito)
        return dict(f[0]) if f else None

    def visita_anterior(self, juego, circuito, salvo=None):
        return self.sql("SELECT MAX(hora) h FROM sesiones WHERE juego=? AND circuito=? AND id != ?", juego, circuito, salvo or -1)[0]["h"]

    def fecha_del_record(self, juego, coche, circuito, salvo=None):
        f = self.sql("SELECT v.hora FROM vueltas v JOIN sesiones s ON s.id=v.sesion WHERE valida=1 AND juego=? AND coche=? AND circuito=? AND s.id != ? ORDER BY tiempo LIMIT 1", juego, coche, circuito, salvo or -1)
        return f[0]["hora"] if f else None

    def al_llegar(self, juego, coche, circuito, carrera, ahora, salvo=None):
        """Una frase, la que más venga a cuento, o nada."""
        antes = self.visita_anterior(juego, circuito, salvo)
        mucho = hace_mucho(ahora - antes) if antes else ""
        gano = self.victoria_aqui(juego, circuito)
        if carrera and self.primera_carrera(juego, coche):
            return f"Primera carrera con el {coche}. Conócelo antes de apretarle."
        if mucho:
            return f"Hacía {mucho} que no veníamos a {circuito}. Las primeras vueltas, para acordarte."
        if gano and carrera:
            t = time.localtime(gano["hora"])
            return f"Aquí ganamos en {MESES[t.tm_mon - 1]}. Ya sabes cómo se hace."
        return ""


def record_antiguo(cuando, ahora):
    if not cuando or ahora - cuando < 45 * DIA:
        return ""
    return f"Ese tiempo llevaba ahí desde {MESES[time.localtime(cuando).tm_mon - 1]}."


# Lo que grita el resto del equipo: cada frase la dice una voz distinta, a la vez.
FIESTA = {
    "victoria": ("¡Sí, señor! ¡Victoria!", "¡Vamos, vamos, vamos!", "¡Qué carrera, qué carrera!", "¡Hemos ganado!"),
    "podio": ("¡Podio! ¡Bien hecho!", "¡Bravo, bravo!", "¡Al cajón!"),
    "remontada": ("¡Menuda remontada!", "¡Qué barbaridad!", "¡Increíble!"),
}


def que_celebrar(puesto, salida, coches):
    if not puesto or (coches or 0) < 4:
        return None   # ganar a dos rivales no saca a nadie al muro
    if puesto == 1:
        return "victoria"
    if puesto <= 3:
        return "podio"
    return "remontada" if salida and salida - puesto >= max(6, coches // 3) else None


def despedida(resumen):
    """Cuando deja la pista tras una carrera. Corta, según cómo ha ido."""
    puesto, ganados = resumen.get("puesto_final"), resumen.get("puestos_ganados") or 0
    if not isinstance(puesto, int):
        return ""
    if puesto == 1:
        return random.choice(("Disfrútalo, que hoy invitas tú. Hasta la próxima.", "Esta la enmarcamos. Descansa, que te lo has ganado."))
    if puesto <= 3:
        return random.choice(("Gran trabajo. Nos vemos en la próxima.", "Con esto me voy a dormir contento. Hasta luego."))
    if ganados >= 3:
        return "Hemos ido a más. Así da gusto. Hasta la próxima."
    if ganados <= -5:
        return random.choice(("Hoy no era el día. Mañana será otro. Descansa.", "Borrón y cuenta nueva. Nos vemos en la próxima."))
    return "Recojo esto y nos vemos en la próxima."


# --- los comisarios -----------------------------------------------------------------------------
QUE = {"drive": "Drive-through. Pasa por boxes sin parar", "stop": "Stop and go. Entra y detente en tu plaza", "tiempo": "Sanción de tiempo", "frenar": "Tienes que ceder tiempo. Levanta el pie", "pendientes": "Tienes una sanción por cumplir",
       "segundos": "Sanción de tiempo", "negra": "Bandera negra. Vuelve a boxes", "reparar": "Bandera negra con círculo naranja. Entra a reparar", "avisos": "Aviso por límites de pista", "anulada": "Vuelta anulada"}
GRAVES = ("drive", "stop", "tiempo", "pendientes", "segundos", "negra", "reparar")
ANTES = {"serio": ("Dirección de carrera. Coche {n}.", "Aquí dirección de carrera, para el coche {n}."), "seco": ("Coche {n}.",), "cercano": ("Hola, coche {n}, aquí los comisarios.", "Coche {n}, somos los comisarios.")}
DESPUES = {"serio": ("Fin de la comunicación.", ""), "seco": ("",), "cercano": ("Lo sentimos. Ánimo.", "Sin rencores.")}


class Comisario:
    def __init__(self):
        self.reiniciar()

    def reiniciar(self, sesion=None):
        self.sesion, self.previo, self._dicho, self._valida = sesion, None, {}, None

    def _una(self, que, ahora, espera):
        if ahora - self._dicho.get(que, -1e9) < espera:
            return False
        self._dicho[que] = ahora
        return True

    def mirar(self, lector, sanciones, ahora):
        """Qué acaba de pasar, o None. sanciones: lo que dice el juego, con los nombres de arriba."""
        g, n = lector.datos or {}, (lector.datos or {}).get("NewData") or {}
        if g.get("SessionId") != self.sesion:
            self.reiniciar(g.get("SessionId"))
        if not lector.jugando() or lector.rally or g.get("GamePaused") or g.get("GameReplay") or g.get("GameInMenu"):
            return None
        previo, self.previo = self.previo, {**{k: v for k, v in (sanciones or {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool)}, "negra": int(bool(n.get("Flag_Black"))), "reparar": int(bool(n.get("Flag_Orange")))}
        for k in (*GRAVES, "frenar", "avisos"):
            # Tiene que haberlo visto antes sin sanción: lo que ya estaba al sentarse no es nuevo.
            if previo is not None and k in previo and self.previo.get(k, 0) > max(0, previo[k]) and self._una(k, ahora, 40 if k == "avisos" else 15):
                return k
        valida, antes = n.get("IsLapValid"), self._valida
        self._valida = (n.get("CompletedLaps"), valida)
        if antes and antes[0] == self._valida[0] and antes[1] is True and valida is False and "race" not in (n.get("SessionTypeName") or "").lower() and self._una("anulada", ahora, 60):
            return "anulada"
        return None


def comunicado(que, dorsal, caracter):
    """Lo que dice el comisario."""
    antes = random.choice(ANTES[caracter]).format(n=dorsal) if dorsal else "Aquí dirección de carrera."
    despues = random.choice(DESPUES[caracter])
    return " ".join(x for x in (antes, QUE[que] + ".", despues if que in GRAVES else "") if x)
