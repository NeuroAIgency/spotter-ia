"""Lee volante, mandos y teclado, y reparte cada pulsación a la acción que tenga asignada."""
import ctypes
import os
import threading
import time

import ajustes

ACCIONES = {
    "hablar": ("Hablar con el ingeniero", "Mantener pulsado"),
    "volumen_mas": ("Subir la voz", "Vale una ruleta"),
    "volumen_menos": ("Bajar la voz", "Vale una ruleta"),
    "callar": ("Que se calle ahora", "Corta lo que esté diciendo"),
    "repetir": ("Repetir lo último", ""),
    "silencio": ("No molestar", "Activa o quita los comentarios que hace por su cuenta"),
    "avisos": ("Avisos de spotter", "Activa o quita los avisos de coches a los lados y banderas"),
    "clip": ("Guardar lo último en vídeo", "Elige tu grabador en la pestaña Ingeniero"),
    "caja": ("Guardar la caja negra", "Los últimos minutos de telemetría y radio"),
    "gasolina": ("¿Cómo voy de gasolina?", "Al instante, sin gastar ChatGPT"),
    "neumaticos": ("¿Cómo van las gomas?", "Al instante, sin gastar ChatGPT"),
    "rivales": ("¿A quién tengo cerca?", "Al instante, sin gastar ChatGPT"),
    "estrategia": ("¿Cuál es el plan?", "Al instante, sin gastar ChatGPT"),
    "paradas": ("Ver el esquema de paradas", "Sale unos segundos en el dashboard"),
    "parte": ("Parte de carrera", "Lo piensa ChatGPT"),
    "parada_poner": ("Pon la parada del plan", "La deja puesta en el menú del juego"),
    "parada_gomas": ("Parada: con gomas", ""),
    "parada_sin_gomas": ("Parada: sin gomas", ""),
    "litros_mas": ("Parada: un litro más", "Vale una ruleta"),
    "litros_menos": ("Parada: un litro menos", "Vale una ruleta"),
    "puesto_salida": ("¿En qué puesto salgo?", "Compara parar con gomas y sin gomas"),
    "parada_modo": ("¿Quién prepara la parada?", "Cambia entre la IA y tú"),
    "cuenta": ("Rally: cuenta atrás", "Diez segundos con el copiloto, para salir tú cuando quieras"),
    "dictar": ("Rally: dictar notas", "Empieza o termina. Mientras, el botón de hablar apunta la nota donde lo pulses"),
    "chat_perdon": ("Chat: perdona", "Se lo escribe al que tengas más cerca, en su idioma"),
    "chat_gracias": ("Chat: gracias", "Al que tengas más cerca"),
    "chat_pasa": ("Chat: puedes pasar", "Al de detrás"),
    "chat_boxes": ("Chat: entro en boxes", "Al de detrás"),
    "entrenador": ("Entrenador curva a curva", "En práctica, te corrige al salir de cada curva"),
    "conduccion": ("¿Dónde pierdo tiempo?", "Lo piensa ChatGPT con tus últimas vueltas"),
    "setup": ("¿Qué le toco al coche?", "Cambios para lo que más falla, con lo medido"),
    "setup_crear": ("Créame un reglaje", "Repasa todo: equilibrio en cada tipo de curva, caídas y presiones"),
    "setup_aplicar": ("Aplicar los cambios", "Pone en el juego lo que ha propuesto"),
    "setup_deshacer": ("Deshacer los cambios", "Vuelve a como estaba antes"),
    "setup_mejor": ("¿Qué reglaje fue mejor aquí?", "El que más ha corrido con este coche en este circuito"),
    "setup_modo": ("¿Quién ajusta el coche?", "Cambia entre la IA y tú"),
}


GRUPOS = (("Radio", ("hablar", "volumen_mas", "volumen_menos", "callar", "repetir", "silencio", "avisos", "clip", "caja")),
          ("Preguntas", ("gasolina", "neumaticos", "rivales", "estrategia", "paradas", "parte")),
          ("Parada en boxes", ("parada_poner", "parada_gomas", "parada_sin_gomas", "litros_mas", "litros_menos", "puesto_salida", "parada_modo")),
          ("Chat del juego", ("chat_perdon", "chat_gracias", "chat_pasa", "chat_boxes")),
          ("Rally", ("cuenta", "dictar")),
          ("Coche y conducción", ("entrenador", "conduccion", "setup", "setup_crear", "setup_aplicar", "setup_deshacer", "setup_mejor", "setup_modo")))
MAXIMO = 6   # botones distintos para una misma acción
GRUPO = {accion: grupo for grupo, acciones in GRUPOS for accion in acciones}


def describir(entrada):
    if not entrada:
        return ""
    if entrada[0] == "tecla":
        return f"tecla {nombre_tecla(entrada[1])}"
    if entrada[0] == "boton":
        return f"botón {entrada[2] + 1} de {entrada[1]}"
    lado = {(0, 1): "arriba", (0, -1): "abajo", (1, 0): "derecha", (-1, 0): "izquierda"}.get(tuple(entrada[3:5]), "")
    return f"cruceta {lado} de {entrada[1]}".replace("  ", " ")


def nombre_tecla(codigo):
    conocidas = {8: "Retroceso", 9: "Tabulador", 13: "Intro", 27: "Escape", 32: "Espacio", 33: "Re Pág", 34: "Av Pág",
                 35: "Fin", 36: "Inicio", 37: "izquierda", 38: "arriba", 39: "derecha", 40: "abajo", 45: "Insert", 46: "Supr"}
    if codigo in conocidas:
        return conocidas[codigo]
    if 0x30 <= codigo <= 0x39 or 0x41 <= codigo <= 0x5A:
        return chr(codigo)
    if 0x60 <= codigo <= 0x69:
        return f"{codigo - 0x60} del bloque numérico"
    if 0x70 <= codigo <= 0x87:
        return f"F{codigo - 0x6F}"
    return f"número {codigo}"


def teclas_pulsadas():
    estado = ctypes.windll.user32.GetAsyncKeyState
    # Del 1 al 7 son botones del ratón. De 16 a 18 se repiten como tecla izquierda o derecha.
    return {("tecla", c) for c in range(8, 255) if c not in (16, 17, 18) and estado(c) & 0x8000}


class Botones:
    def __init__(self, archivo, antiguo, al_pulsar, al_soltar):
        self.archivo, self.antiguo = archivo, antiguo
        self.al_pulsar, self.al_soltar = al_pulsar, al_soltar
        self.asignados = {}
        self.asignando = None
        self.limite = None
        self.conflictos = {}   # {acción: (botón, la que ya lo tiene)}: se queda en rojo hasta que se decida
        self.aviso = ""
        self.pulsadas = set()
        self.mandos = {}
        self.cerrojo = threading.Lock()

    def cargar(self):
        guardado = ajustes.leer_json(self.archivo, {}, dict)
        # Antes se guardaba un solo botón por acción: ["boton", "Volante", 3] en vez de una lista de ellos.
        self.asignados = {a: [tuple(x) for x in ([e] if isinstance(e[0], str) else e) if isinstance(x, list) and x][:MAXIMO] for a, e in guardado.items() if a in ACCIONES and isinstance(e, list) and e}
        if not self.archivo.exists():
            # Versiones anteriores solo guardaban el botón de hablar.
            viejo = ajustes.leer_json(self.antiguo, [], list)
            self.asignados = {"hablar": [tuple(viejo)]} if viejo else {}
        self.asignados = {a: e for a, e in self.asignados.items() if e}
        if "hablar" not in self.asignados:
            self.asignando = "hablar"

    def _guardar(self):
        ajustes.guardar_json(self.archivo, self.asignados)

    def asignar(self, accion):
        self.asignando = accion if accion in ACCIONES else None
        # Si se olvida a medias, la siguiente pulsación en carrera no debe cambiar nada.
        self.limite = time.monotonic() + 15

    def quitar(self, accion, cual=None):
        """Uno, por su sitio en la lista, o todos."""
        with self.cerrojo:
            suyos = self.asignados.get(accion) or []
            if cual is None:
                quedan = []
            else:
                quedan = [e for i, e in enumerate(suyos) if i != cual]
            if quedan != suyos:
                self._cambiar({**self.asignados, accion: quedan})

    def _cambiar(self, asignados):
        self.asignados = {a: e for a, e in asignados.items() if e}
        # Un choque deja de serlo en cuanto la otra acción suelta ese botón.
        self.conflictos = {a: (e, de) for a, (e, de) in self.conflictos.items() if e in self.asignados.get(de, ())}
        self._guardar()

    def resolver(self, accion, pasarlo):
        """Con un botón que ya usaba otra acción: se lo queda esta, o se deja como estaba."""
        with self.cerrojo:
            entrada, de = self.conflictos.pop(accion, (None, None))
            if entrada and pasarlo:
                otros = {a: [x for x in e if x != entrada] for a, e in self.asignados.items()}
                otros[accion] = (otros.get(accion) or [])[:MAXIMO - 1] + [entrada]
                self._cambiar(otros)
            self.aviso = ""

    def texto(self, accion):
        """El primero de sus botones: para una frase, basta."""
        return describir(next(iter(self.asignados.get(accion) or ()), None))

    def ficha(self, accion):
        """Para la pantalla: sus botones, y el que choca si lo hay."""
        choca = self.conflictos.get(accion)
        presta = {e: a for a, (e, de) in self.conflictos.items() if de == accion}
        return {"botones": [{"texto": describir(e), "choca": e in presta} for e in self.asignados.get(accion) or ()], "choca": {"texto": describir(choca[0]), "con": ACCIONES[choca[1]][0]} if choca else None}

    def pulsar(self, entrada):
        if entrada in self.pulsadas:
            return
        self.pulsadas.add(entrada)
        if self.asignando:
            with self.cerrojo:
                accion, self.asignando = self.asignando, None
                self.conflictos.pop(accion, None)
                de = next((a for a, e in self.asignados.items() if entrada in e), None)
                # Un mismo botón no puede hacer dos cosas: no se le quita a nadie sin preguntar.
                if de and de != accion:
                    self.conflictos[accion] = (entrada, de)
                    self.aviso = f"El {describir(entrada)} ya lo usa «{ACCIONES[de][0]}»."
                elif not de and len(self.asignados.get(accion) or ()) < MAXIMO:
                    self.aviso = ""
                    self._cambiar({**self.asignados, accion: (self.asignados.get(accion) or []) + [entrada]})
            print(self.aviso if accion in self.conflictos else f"{ACCIONES[accion][0]}: {describir(entrada)}")
            return
        for accion, suyos in list(self.asignados.items()):
            if entrada in suyos:
                self.al_pulsar(accion)

    def soltar(self, entrada):
        if entrada not in self.pulsadas:
            return
        self.pulsadas.discard(entrada)
        for accion, suyos in list(self.asignados.items()):
            # Con dos botones pulsados para lo mismo, no se suelta hasta soltar los dos.
            if entrada in suyos and not self.pulsadas & set(suyos):
                self.al_soltar(accion)

    def evento(self, pygame, e):
        # Con eventos no se pierden los pulsos de las ruletas, que duran milésimas.
        if e.type == pygame.JOYDEVICEADDED:
            m = pygame.joystick.Joystick(e.device_index)
            self.mandos[m.get_instance_id()] = m
            print(f"Mando detectado: {m.get_name()} ({m.get_numbuttons()} botones)")
            return
        if e.type == pygame.JOYDEVICEREMOVED:
            m = self.mandos.pop(e.instance_id, None)
            for entrada in [p for p in self.pulsadas if m and p[0] != "tecla" and p[1] == m.get_name()]:
                self.soltar(entrada)
            return
        if e.type not in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP, pygame.JOYHATMOTION) or e.instance_id not in self.mandos:
            return
        nombre = self.mandos[e.instance_id].get_name()
        if e.type == pygame.JOYBUTTONDOWN:
            self.pulsar(("boton", nombre, e.button))
        elif e.type == pygame.JOYBUTTONUP:
            self.soltar(("boton", nombre, e.button))
        else:
            for entrada in [p for p in self.pulsadas if p[0] == "cruceta" and p[1:3] == (nombre, e.hat)]:
                self.soltar(entrada)
            if tuple(e.value) != (0, 0):
                self.pulsar(("cruceta", nombre, e.hat, *e.value))

    def bucle(self):
        os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"
        os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
        import pygame

        pygame.init()
        teclas = teclas_pulsadas()
        while True:
            for e in pygame.event.get():
                self.evento(pygame, e)
            ahora = teclas_pulsadas()
            for t in ahora - teclas:
                self.pulsar(t)
            for t in teclas - ahora:
                self.soltar(t)
            teclas = ahora
            if self.asignando and self.limite and time.monotonic() > self.limite:
                self.asignando = None
            time.sleep(0.01)
