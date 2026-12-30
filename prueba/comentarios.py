"""Lo que el ingeniero dice por su cuenta."""
import hashlib
import json
import random
import string
import threading
import time

import ajustes
import emociones
import idioma
import simhub
import voces

# tipo: (prioridad, qué pasa, huecos permitidos, frases de reserva)
SUCESOS = {
    "salida": (2, "Se acaba de dar la salida de la carrera", (), (
        "¡Venga, que ya estamos! Cabeza en las primeras curvas.", "¡Semáforo verde! Sin prisas, que esto es largo.")),
    "adelantamiento": (2, "El piloto acaba de adelantar a otro", ("piloto", "posicion"), (
        "¡Toma ya! {piloto} fuera, vas {posicion}.", "¡Qué adelantamiento! Ya eres {posicion}.",
        "Limpio y por dentro. {piloto} ni lo ha visto.")),
    "puesto_perdido": (2, "Otro piloto acaba de adelantarle", ("piloto", "posicion"), (
        "Nos ha pasado {piloto}. Tranquilo, que se la devolvemos.", "Vamos {posicion}. No pasa nada, pégate a {piloto}.")),
    "mejor_vuelta": (1, "Acaba de hacer su mejor vuelta personal", ("tiempo",), (
        "¡Vueltón! {tiempo}, tu mejor de hoy.", "Eso es, {tiempo}. Así sí.")),
    "cazando": (1, "Tiene al de delante a menos de un segundo", ("piloto",), (
        "Tienes a {piloto} a tiro, menos de un segundo.", "Ya hueles a {piloto}. Paciencia y busca el hueco.")),
    "presion": (1, "El de detrás está a menos de un segundo", ("piloto",), (
        "Ojo, {piloto} detrás y muy cerca.", "{piloto} te está respirando en la nuca. Cubre el interior.")),
    "rival_a_boxes": (1, "Un rival cercano entra a boxes", ("piloto",), (
        "{piloto} entra a boxes. Aprieta ahora.", "Se mete {piloto} en el pit. Pista libre, a volar.")),
    "plan_combustible": (3, "Con la gasolina que tiene no llega al final y le propones parada", ("vuelta", "cantidad"), (
        "Atento: con esta gasolina no llegamos. Paramos en la vuelta {vuelta} y cargamos {cantidad}.",
        "Te cuento el plan: entra al final de la vuelta {vuelta}, metemos {cantidad} y hasta meta.")),
    "plan_gomas": (3, "Las gomas no aguantan hasta el final y le propones parada", ("vuelta",), (
        "Las gomas no llegan. Paramos en la vuelta {vuelta} y ponemos nuevas.",)),
    "plan_sin_paradas": (2, "Llega al final sin parar", (), (
        "Buenas noticias: llegamos con lo que hay, no paramos.", "Cuentas hechas: ni una parada. Cuida las gomas.")),
    "entra_ya": (3, "Tiene que entrar a boxes al final de esta vuelta", (), (
        "Box, box. Entra al final de esta vuelta.", "Esta vuelta entramos. Box, box.")),
    "salida_de_boxes": (1, "Acaba de salir de boxes", (), (
        "Ya estás fuera. Ojo con las gomas frías.", "Buena parada. Primera vuelta con calma.")),
    "gomas_gastadas": (2, "Los neumáticos están muy gastados", ("porcentaje",), (
        "Las gomas están al {porcentaje} por ciento. Mímalas.",)),
    "golpe": (3, "El coche acaba de recibir un golpe con daños", (), (
        "¡Ay, ese golpe! ¿Estás bien? El coche está tocado, dime si va raro.", "Hemos pillado daños. Respira y mira si va recto.")),
    "sancion": (3, "Los comisarios le acaban de sancionar y él también lo ha oído por la radio. Dile si lo ha oído, reacciona y que la cumpla", (), (
        "¿Has oído, figura? Nos han sancionado. Cúmplela cuanto antes.", "Ya has oído a los comisarios. Nos ha caído una. Cabeza fría.", "¿Lo has oído? Pues eso. A cumplirla y a seguir.")),
    "contacto": (3, "Le acaban de dar un golpe o ha chocado. Primero pregunta por él y dale calma; ni una palabra de puestos", (), (
        "¡Vaya golpe! ¿Estás bien? Tranquilo, mira si el coche va recto.", "¡Menudo topetazo! Calma, sujeta el coche y sigue.")),
    "salida_de_pista": (3, "Se ha salido de pista o ha trompeado. Dale calma y que vuelva con cuidado; ni una palabra de puestos", (), (
        "Tranquilo, no pasa nada. Vuelve a pista con cuidado.", "Calma. Mira que no venga nadie y vuelve.")),
    "percance_puestos": (3, "Ya vuelve a rodar tras un golpe o una salida y ha perdido puestos. Dile dónde está y anímale", ("posicion", "puestos"), (
        "Ya estás rodando. Hemos perdido {puestos}, vas {posicion}. Queda carrera.", "Venga, que seguimos. Vas {posicion}, {puestos} menos. A por ellos.")),
    "percance_bien": (2, "Ya vuelve a rodar tras un golpe o una salida, sin perder puestos", (), (
        "Ya está, y no hemos perdido ningún puesto. Sigue a lo tuyo.", "Salvado. Mismo puesto, coge ritmo otra vez.")),
    "ultima_vuelta": (3, "Empieza la última vuelta", ("posicion",), (
        "¡Última vuelta! Vas {posicion}, tráelo a casa.", "Queda una. Sin tonterías, que vas {posicion}.")),
    "meta": (2, "Acaba de cruzar la meta", ("posicion",), (
        "¡Bandera a cuadros! Acabas {posicion}. Buen trabajo.", "Se acabó. {posicion} en meta, para celebrar o aprender.")),
    "nervios": (2, "Va más nervioso que de costumbre: corrige mucho con el volante o lleva varios fallos seguidos. Cálmale sin reñirle, con una idea sencilla", (), (
        "Oye, respira. Suelta los hombros y haz una vuelta tranquila, sin mirar el tiempo.", "Te noto mucha tensión. Frena un poco antes, manos suaves, y el tiempo vendrá solo.", "Calma. Una curva detrás de otra. Olvida lo que ha pasado.")),
    "calmado": (1, "Se había puesto nervioso y ya vuelve a conducir limpio", (), (
        "Eso es. Ya estás otra vez en tu sitio.", "Mucho mejor. Así, suave.")),
    "limites_de_pista": (3, "Se ha salido de los límites de pista y va sumando puntos: al llegar al máximo, sanción", ("puntos", "maximo"), (
        "Ojo con los límites de pista: llevas {puntos} de {maximo}.", "Te lo han apuntado: {puntos} de {maximo} en límites de pista.")),
    "limites_a_punto": (3, "Una salida más de los límites de pista y le sancionan", ("puntos", "maximo"), (
        "Límites de pista: {puntos} de {maximo}. Una más y nos sancionan.", "Ni una salida más. Estás a {puntos} de {maximo} en límites de pista.")),
    "dan_lluvia": (3, "La previsión da lluvia para esta carrera", ("cuando", "porcentaje"), (
        "Dan lluvia {cuando}, un {porcentaje} por ciento. Tenlo en cuenta para las gomas.",)),
    "tiempo_de_agua": (3, "Empieza la sesión en mojado o lloviendo. Díselo y que salga con cuidado", ("pista",), (
        "Ojo, que hoy toca agua: la pista está {pista}. Frena antes y suave, y nada de pianos.", "Pista {pista}. Las primeras curvas, a tantear.")),
    "empieza_a_llover": (3, "Acaba de empezar a llover", (), (
        "Empieza a llover. Frena un poco antes y dime cómo la notas.", "Caen gotas. Suave con el gas, que esto cambia rápido.")),
    "arrecia": (3, "Llueve bastante más que antes", (), (
        "Está cayendo fuerte. Cuidado con los charcos y con el aquaplaning.", "Aprieta la lluvia. Fuera de los pianos, y frenadas con margen.")),
    "deja_de_llover": (2, "Ha dejado de llover, pero la pista sigue mojada", (), (
        "Ya no llueve. La pista tarda en secarse: busca el carril bueno.", "Ha parado de llover. Sigue con cuidado, que aún hay agua.")),
    "se_seca": (2, "La pista se está secando", (), (
        "La pista se seca. Ve atento al carril seco, que ahí hay tiempo.", "Esto se está secando. Vigila las gomas, que sufren en seco.")),
    "gomas_de_seco": (3, "La pista está mojada y lleva gomas de seco. Dile que valore entrar a por las de lluvia", (), (
        "Vamos con gomas de seco y la pista está mojada. Si esto sigue así, entramos a por las de lluvia. Tú dirás.",)),
    "gomas_de_agua": (3, "La pista está seca y lleva gomas de lluvia, que se van a deshacer. Dile que valore cambiarlas", (), (
        "La pista ya está seca y llevamos las de lluvia. Se van a deshacer: piensa en cambiarlas.",)),
    # Rally: poco y corto, que el copiloto va cantando notas.
    "tramo_parcial": (1, "Rally: va por un punto del tramo (por ejemplo, la mitad) y se compara con su mejor tiempo", ("punto", "diferencia"), (
        "{punto}: {diferencia}.",)),
    "tramo_mitad": (1, "Rally: va por la mitad del tramo", ("quedan",), (
        "Mitad del tramo. Quedan {quedan}.",)),
    "tramo_ultimo_km": (1, "Rally: empieza el último kilómetro del tramo", (), (
        "Último kilómetro. Tráelo entero.", "Queda un kilómetro. Sin regalar nada.")),
}
# Las reacciones: qué ha pasado lo dice emociones.py.
SUCESOS.update({t: (3 if t in emociones.AVERIAS + ("golpe_tramo", "trompo", "riesgo_pinchazo") else 2, emociones.QUE_PASA[t], emociones.HUECOS.get(t, ()), f[0]) for t, f in emociones.FRASES.items()})
HUMOR = {"normal": "natural, como una persona que va sentada al lado", "gracioso": "con gracia y algo de guasa", "negro": "con humor negro sobre vosotros dos y el coche, sin insultar a nadie"}
NIVELES = {"mudo": (99, 0), "callado": (3, 0), "normal": (1, 6), "charlatan": (1, 3)}  # prioridad mínima, parte cada N vueltas


def huecos(frase):
    return {campo for _, campo, _, _ in string.Formatter().parse(frase) if campo is not None}


def validar_banco(banco):
    """Se queda solo con las frases que se pueden rellenar sin fallar."""
    bueno = {}
    for tipo, (_, _, permitidos, _) in SUCESOS.items():
        frases = []
        for f in banco.get(tipo) or []:
            try:
                if isinstance(f, str) and 0 < len(f) <= 180 and huecos(f) <= set(permitidos):
                    frases.append(f)
            except ValueError:
                pass
        if frases:
            bueno[tipo] = frases
    return bueno


def pedido_de_banco(personalidad, humor="gracioso", solo=None):
    lista = "\n".join(f'- "{t}": {d}. Huecos: {", ".join("{%s}" % h for h in p) or "ninguno"}'
                      for t, (_, d, p, _) in SUCESOS.items() if not solo or t in solo)
    return f"""Eres {'el copiloto de rally' if solo else 'el ingeniero de pista'} de un piloto en un simulador. Este es tu personaje:
{personalidad}

Escribe lo que dirías por radio, en {idioma.LENGUAS[idioma.codigo()][1]}, ante cada suceso. Cinco frases distintas por suceso, cortas
(como mucho 120 caracteres), habladas, con tu carácter y sin repetir la misma muletilla en todas.
Los huecos entre llaves se rellenan solos; usa únicamente los indicados en cada suceso y no inventes datos.
{{posicion}} es un número: escribe por ejemplo "vas el {{posicion}}". {{cantidad}} ya incluye la unidad.
En los saltos, derrapes, golpes, trompos y averías reacciona en el momento y sin pensar, {HUMOR[humor]}. Ahí, y solo ahí, puedes empezar
alguna frase con [risa], [suspiro] o [aire], que se oyen como tales.

Sucesos:
{lista}

Responde solo con un objeto JSON: cada clave es el nombre del suceso y su valor una lista de cinco frases.
No ejecutes comandos ni leas archivos."""


class Comentarista:
    def __init__(self, carpeta, decir, pedir, ocupado, apuntar):
        self.carpeta, self.decir, self.pedir, self.ocupado, self.apuntar = carpeta, decir, pedir, ocupado, apuntar
        self.banco = {}
        self.cola = []
        self.cerrojo = threading.Lock()
        self.ultimas = {}
        self.ultima_vez = -1e9
        self.ultimo_parte = 0
        self.estado_banco = "frases de serie"
        self._personaje = None
        self.humor, self.solo = "gracioso", None   # solo: los sucesos que comenta, si no son todos
        self.animo = None      # animo(tipo): otra frase, según cómo esté el ingeniero
        self.momento = None    # momento(): "curva" o "pelea" si no conviene hablarle ahora
        self.quien = lambda: "Ingeniero"   # en un tramo de rally, el copiloto
        self.urgente = False   # si lo que se está diciendo no puede esperar

    # --- frases -------------------------------------------------------------
    def cargar_banco(self, personalidad):
        """Usa el banco guardado de ese personaje o pide uno nuevo en segundo plano."""
        huella = hashlib.sha1((personalidad + "|reacciones2|" + self.humor + ("" if idioma.codigo() == "es" else idioma.codigo())).encode("utf-8")).hexdigest()[:12]
        self._personaje = huella
        ruta = self.carpeta / f"frases_{huella}.json"
        if ruta.exists():
            self.banco = validar_banco(ajustes.leer_json(ruta, {}, dict))
            if self.banco:
                self.estado_banco = "frases con su personalidad"
                return
        self.banco = {}
        self.estado_banco = "preparando las frases de su personalidad..."

        def tarea():
            try:
                texto = self.pedir(pedido_de_banco(personalidad, self.humor, self.solo))
                banco = validar_banco(json.loads(texto[texto.index("{"):texto.rindex("}") + 1]))
                if not banco:
                    raise ValueError("respuesta sin frases")
                ajustes.guardar_json(ruta, banco)
                if self._personaje == huella:
                    self.banco, self.estado_banco = banco, "frases con su personalidad"
            except Exception as e:
                if self._personaje == huella:
                    self.estado_banco = "frases de serie (no se han podido crear las suyas)"
                print("Frases del personaje:", str(e)[:200])

        threading.Thread(target=tarea, daemon=True).start()

    def frase(self, tipo, datos):
        opciones = self.banco.get(tipo) or list(SUCESOS[tipo][3])
        if tipo in emociones.FRASES:
            opciones = list(self.banco.get(tipo) or []) + emociones.frases(tipo, self.humor)
        libres = [f for f in opciones if f != self.ultimas.get(tipo)] or opciones
        elegida = self.ultimas[tipo] = self.animo and self.animo(tipo) or random.choice(libres)
        valores = dict(datos)
        if "tiempo" in valores:
            valores["tiempo"] = simhub.hablado(simhub.segundos(valores["tiempo"]))
        return elegida.format(**valores)

    # --- cola de voz ----------------------------------------------------------
    def anotar(self, sucesos, nivel, unidad="litros", ahora=None):
        ahora = time.monotonic() if ahora is None else ahora
        minima = NIVELES.get(nivel, NIVELES["normal"])[0]
        for s in sucesos:
            tipo, datos = s["tipo"], dict(s["datos"])
            prioridad = SUCESOS[tipo][0]
            if prioridad < minima:
                continue
            if "litros" in datos:
                datos["cantidad"] = f"{datos.pop('litros')} {unidad}"
            self.encolar(prioridad, self.frase(tipo, datos), ahora, tipo)

    def encolar(self, prioridad, texto, ahora=None, tipo=""):
        with self.cerrojo:
            self.cola.append((prioridad, time.monotonic() if ahora is None else ahora, texto, tipo))

    def quitar(self, tipos):
        """Lo que estaba esperando turno y ya no viene a cuento."""
        with self.cerrojo:
            self.cola = [c for c in self.cola if c[3] not in tipos]

    def vaciar(self):
        with self.cerrojo:
            self.cola = []

    def siguiente(self, ahora):
        """La frase más importante que sigue teniendo sentido decir, o None si no toca."""
        with self.cerrojo:
            # Lo urgente aguanta 40 segundos; un adelantamiento contado tarde ya no vale.
            self.cola = [c for c in self.cola if ahora - c[1] <= (40 if c[0] >= 3 else 12)]
            if not self.cola or self.ocupado() or (ahora - self.ultima_vez < 6 and max(c[0] for c in self.cola) < 3):
                return None
            elegido = max(self.cola, key=lambda c: (c[0], -c[1]))
            porque = self.momento() if self.momento and elegido[0] < 3 else ""
            # Se espera a la recta, pero no tanto que ya no venga a cuento; y con alguien pegado, solo lo que tenga que ver con eso.
            if porque == "curva" and ahora - elegido[1] < 8 or porque == "pelea" and elegido[0] < 2 and elegido[3] not in ("cazando", "presion"):
                return None
            self.cola.remove(elegido)
            self.urgente = elegido[0] >= 3
            return elegido[2]

    def tocar_parte(self, nivel, vuelta):
        cada = NIVELES.get(nivel, NIVELES["normal"])[1]
        if vuelta < self.ultimo_parte:
            self.ultimo_parte = 0
        if cada and vuelta - self.ultimo_parte >= cada:
            self.ultimo_parte = vuelta
            return True
        return False

    def bucle(self):
        while True:
            time.sleep(0.2)
            texto = self.siguiente(time.monotonic())
            if not texto:
                continue
            print(self.quien() + ":", voces.sin_gestos(texto))
            self.apuntar("Tú", texto)
            try:
                self.decir(texto)
            except Exception as e:
                print("No he podido hablar:", e)
            self.ultima_vez = time.monotonic()
