"""La ventana del programa: una página propia servida solo a este PC."""
import collections
import ctypes
import faulthandler
import json
import os
import random
import re
import secrets
import shutil
import struct
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

import actualizar
import permisos
import skins
import skins_lmu
import sobre_juego
import acrally
import actores
import ajustes
import banco
import calculadora
import botones
import casillas
import chat
import clonar
import compartir
import comentarios
import equipo
import idioma
import informe
import inmersion
import personalidades
import probados
import radio as sonido
import rapidas
from rivales import clave_de
import silueta
import simbolos
import simhub
import spotter
import tablero
import telemetria
import voces

PAGINA = spotter.BASE / "panel.html"
# Dentro de SimHub, el plugin arranca este programa y le pasa estos dos valores.
PADRE = int(os.environ.get("SPOTTER_PADRE", 0))
TOKEN = os.environ.get("SPOTTER_TOKEN") or secrets.token_urlsafe(24)
FICHA = spotter.DATOS / "motor.txt"
ENLACES = {"permiso": clonar.WEB_PERMISO, "clave": clonar.WEB_CLAVE, "capturas": "ms-settings:gaming-gamedvr", "skins": skins.WEB, "actores": "https://spotter-ia.github.io/#actores"}


DICHO = re.compile(r"^((?:Ingeniero|Spotter|Informe de la carrera|Informe del tramo)(?: \([\d.,]+ s\))?: )(.*)$", re.S)


class Registro:
    """Guarda lo que el programa escribe para enseñarlo en la ventana."""

    def __init__(self):
        self.lineas = collections.deque(maxlen=200)
        self.suelto = ""
        self.diario = informe.Diario(spotter.DATOS)

    def write(self, texto):
        *completas, self.suelto = (self.suelto + texto).split("\n")
        nuevas = [DICHO.sub(lambda m: m[1] + idioma.t(m[2]), l) for l in completas if l.strip()]
        self.lineas.extend(nuevas)
        for l in nuevas:
            spotter.CAJA.linea(l)
        if nuevas:
            self.diario.anotar(nuevas)
        return len(texto)

    def flush(self):
        pass


REGISTRO = Registro()


class CrearVoz:
    """Lleva al usuario paso a paso, diciendo siempre qué está pasando y cuánto tarda."""

    PASOS = (("instalar", "Instalar el clonador", "de 1 a 5 minutos, solo la primera vez"),
             ("permiso", "Permiso de Hugging Face", "unos 5 minutos, solo la primera vez"),
             ("modelo", "Descargar y comprobar el modelo", "220 MB, de 1 a 5 minutos, solo la primera vez"),
             ("grabar", "Grabar tu voz", "medio minuto"),
             ("crear", "Copiar la voz y probarla", "de 10 segundos a 1 minuto"))

    def __init__(self):
        self.paso, self.mensaje, self.error, self.cuenta, self.lista = "inicio", "", "", "", ""
        self.desde = None
        self.flujo, self.trozos, self.audio, self.nivel = None, [], None, 0.0

    @property
    def ocupado(self):
        return self.desde is not None and self.flujo is None

    def estado(self):
        orden = [p[0] for p in self.PASOS]
        actual = len(orden) if self.lista else orden.index(self.paso) if self.paso in orden else -1
        return {"paso": self.paso, "mensaje": self.mensaje, "error": self.error, "lista": self.lista, "ocupado": self.ocupado,
                "segundos": int(time.monotonic() - self.desde) if self.desde else 0, "texto": clonar.TEXTO, "cuenta": self.cuenta,
                "grabando": self.flujo is not None, "grabado": self.audio is not None, "nivel": round(min(1.0, self.nivel), 2),
                "pasos": [{"nombre": n, "tiempo": t, "estado": "hecho" if i < actual else "ahora" if i == actual else "falta"}
                          for i, (_, n, t) in enumerate(self.PASOS)]}

    def _ir(self, paso, mensaje):
        self.paso, self.mensaje = paso, mensaje
        print("Mi voz:", mensaje)

    def _en_segundo_plano(self, tarea):
        if self.desde is not None:
            return
        self.desde, self.error = time.monotonic(), ""

        def seguro():
            try:
                tarea()
            except Exception as e:
                self.error, self.mensaje = str(e), ""
                print("Mi voz, error:", e)
            finally:
                self.desde = None

        threading.Thread(target=seguro, daemon=True).start()

    def _modelo(self):
        self._ir("modelo", "Descargando el modelo y comprobando que puede clonar.")
        try:
            clonar.cargar()
        except RuntimeError:
            self.paso = "inicio"
            raise
        self._ir("grabar", "Todo preparado. Ya puedes grabar.")

    def preparar(self, _):
        def tarea():
            self.lista = ""
            self._ir("instalar", "Comprobando la instalación." if clonar.instalado() else "Instalando el clonador. No cierres SimHub.")
            try:
                clonar.instalar()
            except RuntimeError:
                self.paso = "inicio"
                raise
            self._ir("permiso", "Comprobando el permiso.")
            try:
                self.cuenta = clonar.comprobar_permiso()
            except PermissionError:
                self.mensaje = "Haz estos tres pasos. Solo hace falta una vez."
                return
            self._modelo()

        self._en_segundo_plano(tarea)

    def clave(self, datos):
        def tarea():
            self._ir("permiso", "Comprobando la clave.")
            try:
                self.cuenta = clonar.comprobar_permiso(str(datos.get("clave", "")))
            except PermissionError:
                raise RuntimeError("Pega la clave en la casilla.") from None
            self._modelo()

        self._en_segundo_plano(tarea)

    def _recoger(self, datos, *_):
        self.trozos.append(datos.copy())
        self.nivel = max(float(np.abs(datos).max()), self.nivel * 0.8)

    def grabar(self, _):
        if self.flujo:
            self.flujo.__exit__(None, None, None)
            self.flujo, self.desde = None, None
            audio = np.concatenate(self.trozos)[:, 0] if self.trozos else np.zeros(0, dtype="float32")
            try:
                self.audio = clonar.revisar(audio)
                self.mensaje = f"Grabación buena, {len(self.audio) / clonar.FRECUENCIA:.0f} segundos. Ponle nombre, marca la casilla y pulsa Crear voz."
            except ValueError as e:
                self.error, self.mensaje = str(e), ""
            return
        if self.desde is not None:
            return
        self.trozos, self.audio, self.error, self.lista, self.nivel = [], None, "", "", 0.0
        try:
            flujo = spotter.AUDIO.entrada(clonar.FRECUENCIA, self._recoger)
            flujo.__enter__()
        except spotter.audio.sd.PortAudioError as e:
            self.error = f"No puedo usar el micrófono: {e}"
            return
        self.flujo, self.desde, self.mensaje = flujo, time.monotonic(), "Grabando. Lee el texto entero y pulsa Parar."

    def crear(self, datos):
        if self.flujo or self.ocupado:
            return
        self.error = ""
        if self.audio is None:
            self.error = "Primero graba el texto."
            return
        if not datos.get("permiso"):
            self.error = "Marca la casilla: solo se puede clonar tu voz o la de alguien que te haya dado permiso."
            return
        try:
            nombre = clonar.nombre_valido(str(datos.get("nombre", "")))
        except ValueError as e:
            self.error = str(e)
            return

        def tarea():
            self._ir("crear", "Copiando la voz y diciendo una frase de prueba.")
            try:
                clonar.crear(spotter.CARPETA_VOCES, nombre, self.audio)
                spotter.guardar_voz(nombre, spotter.leer_voz()[1])
                self.mensaje = "Escucha: esta es tu voz."
                spotter.decir(None, clonar.PRUEBA, recordar=False, quien="ingeniero")
                spotter.AVISOS.preparar()
            finally:
                self.paso = "grabar"
            self.lista = nombre
            self._ir("grabar", f"Lista. El ingeniero ya habla con la voz «{nombre}».")

        self._en_segundo_plano(tarea)


CLON = CrearVoz()
ADMINISTRADOR = permisos.como_administrador()
ACTUALIZADOR = actualizar.Actualizador(spotter.DATOS, spotter.BASE)
PLUGIN = {"viejo": False, "error": ""}
SONIDO = {"mensaje": "", "ocupado": False}


def con_el_sonido(mensaje, tarea):
    """Pruebas y cambios de aparato, de uno en uno y contando el resultado en la pantalla."""
    if SONIDO["ocupado"]:
        return
    SONIDO.update(ocupado=True, mensaje=mensaje)

    def seguro():
        try:
            SONIDO["mensaje"] = tarea() or ""
        except Exception as e:
            SONIDO["mensaje"] = str(e)
        finally:
            SONIDO["ocupado"] = False

    threading.Thread(target=seguro, daemon=True).start()


def probar_salida():
    spotter.decir(None, "Prueba de radio. ¿Me oyes bien?", recordar=False, quien="ingeniero")
    return "Si no lo has oído, elige otra salida."


def refrescar_sonido():
    spotter.AUDIO.refrescar()
    return "Lista actualizada."


def en_marcha(tarea):
    def seguro():
        try:
            tarea()
        except Exception as e:
            print("No he podido:", e)

    threading.Thread(target=seguro, daemon=True).start()


def poner_voz(nombre, radio):
    spotter.guardar_voz(nombre, bool(radio))

    def muestra():
        spotter.decir(None, "Hola, así es como sueno. Te escucho.", quien="ingeniero")
        spotter.AVISOS.preparar()

    en_marcha(muestra)


def cambiar_idioma(nuevo):
    """La pantalla cambia al momento; la voz tarda lo que cueste grabar otra vez los avisos."""
    propia = ajustes.leer(spotter.PERSONALIDAD)
    preset = next((p for p in personalidades.PRESETS.values() if propia in (p, idioma.t(p))), None)
    idioma.guardar(nuevo)
    if preset:
        ajustes.guardar(spotter.PERSONALIDAD, idioma.t(preset))
    spotter.HISTORIAL.clear()  # lo hablado en el otro idioma le haría seguir en él

    def poner():
        spotter.COMENTARISTA.vaciar()
        spotter.COMENTARISTA.cargar_banco(spotter.quien_es_el_ingeniero())
        spotter.decir(None, "Hola, a partir de ahora te hablo en este idioma.", quien="ingeniero")
        spotter.AVISOS.preparar()

    en_marcha(poner)


def elegir_plan(paradas):
    """El piloto escoge sus paradas, y el ingeniero dice lo que piensa."""
    spotter.CARRERA.elegir(paradas)
    if not paradas:
        spotter.CARACTER.debate = None
        return

    def opinar():
        time.sleep(0.8)   # hasta que la carrera haya hecho las cuentas con lo elegido
        r = esquema()
        cual = lambda clave: next((x for x in r["planes"] if x.get(clave)), None) if r else None
        texto = spotter.CARACTER.opinar(cual("elegido"), cual("ingeniero"), time.monotonic())
        if texto and not spotter.SILENCIO.is_set():
            spotter.decir_y_apuntar(texto)

    en_marcha(opinar)


def ajustar(datos):
    voz, radio = spotter.leer_voz()
    if "voz" in datos or "radio" in datos:
        nueva = datos.get("voz", voz)
        if nueva in voces.lista(spotter.CARPETA_VOCES):
            poner_voz(nueva, datos.get("radio", radio))
    if datos.get("idioma") in idioma.LENGUAS and datos["idioma"] != idioma.codigo():
        cambiar_idioma(datos["idioma"])
    if "volumen" in datos:
        spotter.poner_volumen(datos["volumen"])
    if "rapidez" in datos and spotter.poner_rapidez(datos["rapidez"]):
        en_marcha(spotter.AVISOS.preparar)
    for sentido in ("entrada", "salida"):
        if "audio_" + sentido in datos:
            spotter.AUDIO.elegir(sentido, str(datos["audio_" + sentido]))
            con_el_sonido("Hablando..." if sentido == "salida" else "Di algo durante 3 segundos...",
                          probar_salida if sentido == "salida" else spotter.probar_microfono)
    if "parada_automatica" in datos:
        spotter.PARADA.poner_modo(bool(datos["parada_automatica"]))
    if isinstance(datos.get("parada"), dict):
        en_marcha(lambda: spotter.decir_y_apuntar(spotter.parada_de_la_ia(datos["parada"])))
    if isinstance(datos.get("plan"), list):
        elegir_plan(datos["plan"])
    if "reglaje_rally" in datos:
        spotter.REGLAJE.garaje.elegir(str(datos["reglaje_rally"]))
    if isinstance(datos.get("reglaje_poner"), list) and not spotter.REGLAJE.automatico:
        def poner_uno():
            antes = spotter.REGLAJE.orden
            texto = spotter.REGLAJE.aplicar([str(x) for x in datos["reglaje_poner"][:8]])
            # Uno a uno no hace falta que lo cuente todo: calla mientras lo pone, y no repite que entres en boxes.
            if not antes and not texto.startswith(("Lo estoy", "Lo pongo")):
                spotter.decir(None, texto)

        en_marcha(poner_uno)
    if "reglaje_automatico" in datos:
        spotter.REGLAJE.poner_modo(bool(datos["reglaje_automatico"]))
    if "actualizar_sola" in datos:
        ACTUALIZADOR.poner_sola(bool(datos["actualizar_sola"]))
    if "animaciones" in datos:
        ajustes.guardar(spotter.DATOS / "animaciones.txt", "si" if datos["animaciones"] else "no")
    if "silencio" in datos:
        (spotter.SILENCIO.set if datos["silencio"] else spotter.SILENCIO.clear)()
    if "avisos" in datos:
        ajustes.guardar_json(spotter.AJUSTES_AVISOS, bool(datos["avisos"]))
    if datos.get("nivel") in comentarios.NIVELES:
        ajustes.guardar(spotter.AJUSTES_NIVEL, datos["nivel"])
    if "personalidad" in datos:
        ajustes.guardar(spotter.PERSONALIDAD, str(datos["personalidad"])[:1500])
    if isinstance(datos.get("rasgos"), dict):
        ajustes.guardar_json(spotter.DATOS / "rasgos.json", personalidades.limpiar_rasgos({**spotter.rasgos_del_ingeniero(), **datos["rasgos"]}))
    if "personalidad" in datos or isinstance(datos.get("rasgos"), dict):
        spotter.COMENTARISTA.cargar_banco(spotter.quien_es_el_ingeniero())


def accion(datos):
    que = datos.get("que")
    if que == "presentarse":
        en_marcha(lambda: spotter.responder(None, "Preséntate y dime algo para arrancar."))
    elif que == "audio_salida":
        con_el_sonido("Hablando...", probar_salida)
    elif que == "audio_entrada":
        con_el_sonido("Di algo durante 3 segundos...", spotter.probar_microfono)
    elif que == "audio_lista":
        con_el_sonido("Buscando aparatos...", refrescar_sonido)
    elif que == "enlace" and datos.get("cual") in ENLACES:
        webbrowser.open(ENLACES[datos["cual"]])


def revision():
    """Todo lo que tiene que estar bien para que funcione, con lo que hay que hacer si no lo está."""
    filas = []

    def fila(nombre, estado, detalle, arreglo=None):
        filas.append({"nombre": nombre, "estado": estado, "detalle": detalle, "arreglo": arreglo})

    lector, sonido, nube = spotter.LECTOR, spotter.AUDIO.estado(), spotter.NUBE.estado
    fila("ChatGPT", "bien" if nube["estado"] == "bien" else "espera" if nube["estado"] in ("comprobando", "entrando") else "mal",
         nube["detalle"] + (f" La última respuesta tardó {rapidas.coma(nube['segundos'])} s." if nube["segundos"] else ""), "entrar" if nube["estado"] == "sesion" else None)
    if lector.datos is None:
        fila("SimHub", "mal", "No encuentro SimHub. Ábrelo. Si está abierto, su puerto web tiene que ser el 8888.")
    else:
        fila("SimHub", "bien", "Conectado.")
    if ADMINISTRADOR:
        fila("Permisos de SimHub", "mal", "SimHub está abierto como administrador. Así puede fallar el volante y la lectura de los juegos. Ciérralo y ábrelo normal; si se abre siempre así, quítalo en las propiedades de su icono, en Compatibilidad.")
    if not lector.jugando():
        fila("Juego", "espera", "Entra en un juego y sal a pista para comprobar sus datos.")
    else:
        juego = lector.datos.get("GameName")
        fila("Juego", "bien", f"Leyendo {juego}.")
        fila("Tipo de carrera", "bien", "Rally: sigo el tramo de la salida a la meta." if lector.rally else "Circuito: cuento vueltas.", "modo")
        if lector.rally:
            t = lector.tramo
            fila("Tramo", "aviso" if t.sin_datos else "bien" if t.largo else "espera",
                 "Este juego no manda el tiempo ni la distancia del tramo. WRC 7, 8, 9 y 10 solo dan velocidad, revoluciones y marcha." if t.sin_datos
                 else f"{t.nombre}, {rapidas.coma(t.largo / 1000)} km." if t.largo else "Todavía no sé qué tramo es. Sal a la línea de salida.")
        else:
            fila("Rivales", "bien" if len(lector.rivales) > 1 else "espera",
                 f"Veo {len(lector.rivales)} coches." if len(lector.rivales) > 1 else "Todavía no me llegan. Si hay más coches en pista, activa en SimHub la integración de este juego.")
            fila("Volante", "bien" if lector.giro is not None else "espera",
                 "Me llega el giro: puedo analizar si subvira o sobrevira." if lector.giro is not None else "Este juego no me da el giro del volante. El reglaje se guiará por lo que cuentes.")
    if acrally.es((lector.datos or {}).get("GameName")):
        reglajes = len(spotter.GARAJE.lista())
        fila("Assetto Corsa Rally", "bien" if spotter.RALLY_AC.visto and reglajes else "espera", "Leo el reloj y la posición del propio juego." if spotter.RALLY_AC.visto else "Sal a un tramo y empiezo a leer el reloj y la posición.")
        fila("Reglajes de AC Rally", "bien" if reglajes else "espera", f"Tienes {reglajes} de este coche." if reglajes else spotter.GARAJE.falta())
    elif spotter.REGLAJE.carpeta is None:
        fila("App de Assetto Corsa", "espera", "No está instalada. Solo hace falta para Assetto Corsa: abre INSTALAR.bat y dile dónde está el juego.")
    elif lector.jugando() and (lector.datos.get("GameName") or "").lower() == "assettocorsa":
        viva = spotter.REGLAJE.app() is not None
        fila("App de Assetto Corsa", "bien" if viva else "mal", "Conectada." if viva else
             "Instalada, pero no responde. Mira que Custom Shaders Patch esté activo y actualizado, y vuelve a entrar en la sesión.")
    else:
        fila("App de Assetto Corsa", "bien", "Instalada.")
    for sentido, nombre in (("entrada", "Micrófono"), ("salida", "Altavoces")):
        s = sonido[sentido]
        estado = "mal" if not s["lista"] else "aviso" if s["falta"] else "bien"
        fila(nombre, estado, "Windows no tiene ninguno conectado." if not s["lista"] else f"«{s['elegido']}» no está conectado. Mientras, uso el de Windows." if s["falta"]
             else s["elegido"] or "El que tenga puesto Windows.", "sonido" if estado != "bien" else None)
    hablar = spotter.BOTONES.asignados.get("hablar")
    fila("Botón de hablar", "bien" if hablar else "aviso", spotter.BOTONES.texto("hablar") if hablar else "Sin asignar aquí. Si lo tienes puesto en SimHub, está bien.",
         None if hablar else "botones")
    libre = shutil.disk_usage(spotter.DATOS).free / 1e9
    fila("Disco", "bien" if libre > 2 else "aviso", f"Quedan {libre:.0f} GB libres." if libre > 2 else f"Solo quedan {rapidas.coma(libre)} GB. Libera espacio.")
    return filas


def enviar_aviso(datos):
    juego = (spotter.LECTOR.datos or {}).get("GameName")
    return {"mensaje": informe.enviar(datos.get("tipo"), datos.get("texto", ""), datos.get("contacto", ""), juego, hacer_informe if datos.get("adjuntar") else None)}


def hacer_informe(destino=None):
    extra = {"datos_de_simhub": spotter.LECTOR.datos, "rivales": spotter.LECTOR.rivales, "assetto_corsa": spotter.REGLAJE.app(), "plan": spotter.CARRERA.plan,
             "analisis": spotter.CONDUCCION.resumen(), "sonido": spotter.AUDIO.estado(),
             "tramo": {k: v for k, v in vars(spotter.LECTOR.tramo).items()} if spotter.LECTOR.rally else None, "modos": spotter.LECTOR.modos}
    return informe.guardar(spotter.DATOS, revision(), extra, (TOKEN,), destino)


def guardar_informe(_=None):
    archivo = hacer_informe()
    informe.ensenar(archivo)
    return {"archivo": archivo.name}


def guardar_csv(datos):
    s, texto = spotter.PILOTO.csv(datos["id"])
    nombre = re.sub(r'[\\/:*?"<>|]', "", f"{time.strftime('%Y-%m-%d %H.%M', time.localtime(s['hora']))} {s['circuito']} {s['coche']}")[:120]
    archivo = informe.escritorio() / f"{nombre}.csv"
    archivo.write_text(texto, encoding="utf-8-sig")
    informe.ensenar(archivo)
    return {"archivo": archivo.name}


def actualizar_ahora():
    """La app se cambia al reabrirse el motor; el plugin necesita además cerrar SimHub."""
    if spotter.LECTOR.jugando():
        raise RuntimeError("Sal de la pista primero: el ingeniero se queda sin radio unos segundos.")
    if not PADRE:
        raise RuntimeError("Se instala solo la próxima vez que lo abras.")
    if PLUGIN["viejo"]:
        ACTUALIZADOR.cambiar_plugin()
    elif ACTUALIZADOR.estado["estado"] == "lista":
        (spotter.DATOS / "actualizar_ya.txt").write_text("si")
        print("Me reinicio para instalar la versión nueva.")
        threading.Timer(0.7, os._exit, (0,)).start()


def de_la_radio(datos):
    r = spotter.RADIO
    if isinstance(datos.get("ajuste"), dict):
        antes = (r.a["voz"]["spotter"], r.emisora())
        r.poner(datos["ajuste"])
        if "epoca" in datos["ajuste"]:
            spotter.cargar_copiloto()
        if r.emisora() != antes[1]:
            spotter.COPILOTO.poner({})   # sus notas ya están grabadas con el sonido de antes
        if (r.a["voz"]["spotter"], r.emisora()) != antes:
            en_marcha(spotter.AVISOS.preparar)
    oir = datos.get("oir")
    if oir == "ingeniero":
        en_marcha(lambda: spotter.decir(None, "Aquí tu ingeniero. Te recibo alto y claro.", False, quien="ingeniero"))
    elif oir == "copiloto":
        en_marcha(cantar_muestra)
    elif oir == "spotter":
        en_marcha(lambda: spotter.decir_como("spotter", "Coche a la izquierda."))
    if oir == "comisario" or datos.get("sancion"):
        en_marcha(lambda: spotter.comunicar("drive", bool(datos.get("sancion"))))
    if oir == "equipo" or datos.get("fiesta"):
        en_marcha(lambda: spotter.celebrar("victoria"))
    return {}


def del_rally(datos):
    if "ejercicio" in datos:
        texto = spotter.RALLY.empezar(str(datos["ejercicio"] or ""))
        if texto and not spotter.SILENCIO.is_set():
            en_marcha(lambda: spotter.decir_y_apuntar(texto))
    s = datos.get("superficie")
    if isinstance(s, dict):
        spotter.RALLY.elegir_superficie(str(s.get("juego") or ""), str(s.get("tramo") or ""), s.get("cual"))
    return {}


def los_probados(clave=None):
    """Los reglajes medidos de un coche en un circuito (el de ahora, si no se dice otro), con lo que lleva puesto al lado."""
    p, actual = spotter.PROBADOS, spotter.PILOTO.actual
    aqui = tuple(actual["clave"][1:4]) if actual and spotter.LECTOR.jugando() and not spotter.LECTOR.banco else None
    clave = clave or aqui
    lleva = spotter.REGLAJE.lleva() if spotter.LECTOR.jugando() and spotter.se_lee(spotter.LECTOR) else None
    marca, escrito = probados.huella(lleva[0]) if lleva else "", spotter.PILOTO.escrito
    lista = [{**{k: x[k] for k in ("id", "numero", "hora", "mas", "vueltas", "pista", "texto", "de", "vale", "ficha")}, "ritmo": escrito(x["ritmo"]), "mejor_vuelta": escrito(x["mejor_vuelta"]), "puesto": bool(marca) and x["huella"] == marca, "se_puede": bool(x["valores"])}
             for x in (p.de(*clave) if clave else [])]
    u = p.ultima if p.clave and clave == tuple(p.clave) else None
    numero = {x["id"]: x["numero"] for x in lista}
    return {"clave": clave, "aqui": aqui, "lista": lista, "ultima": u and {**u, "frase": probados.frase(u), "antes": numero.get(u["antes"]), "nuevo": numero.get(u["nuevo"]), "ritmo_antes": escrito(u["ritmo_antes"]), "ritmo_nuevo": escrito(u["ritmo_nuevo"])},
            "faltan": max(0, probados.MINIMO[False] - len(p.tanda)) if aqui and clave == aqui and p.anterior and (p.anterior, p.puesto) not in p.opinado else 0, "conectado": bool(lleva),
            "sitios": [{**s, "mejor": s["mejor"] and {**s["mejor"], "ritmo": escrito(s["mejor"]["ritmo"])}} for s in p.sitios()]}


def de_los_probados(datos):
    if datos.get("poner"):
        texto = spotter.poner_reglaje(int(datos["poner"]))
        en_marcha(lambda: spotter.decir_y_apuntar(texto))
        return {"dicho": texto}
    if datos.get("borrar"):
        spotter.PROBADOS.borrar(datos["borrar"])
    c = datos.get("de")
    return los_probados(tuple(str(x) for x in c)) if isinstance(c, list) and len(c) == 3 else {}


def del_banco(datos):
    """Los mandos del modo de prueba."""
    if "empezar" in datos:
        spotter.empezar_prueba(datos["empezar"])
    elif datos.get("parar"):
        spotter.terminar_prueba()
    elif spotter.LECTOR.banco:
        if datos.get("reiniciar"):
            spotter.empezar_prueba(spotter.LECTOR.banco.modo)
        elif datos.get("simular"):
            spotter.LECTOR.banco.simular(str(datos["simular"]))
        else:
            spotter.LECTOR.banco.poner(datos)
    return {}


COMO_TIEMPO = ("Time", "TimeLeft")
TEXTOS_DEL_PLUGIN = ("Plan", "Plan1", "Plan2", "Plan3", "Plan4", "RallyNota", "RallySiguiente", "UltimaFrase", "Curva")


def prevista(n, delta):
    """La vuelta que saldría a este ritmo: tu mejor vuelta y lo que le llevas."""
    mejor = simhub.segundos(n.get("BestLapTime")) or 0
    return round(mejor + (delta or 0), 3) if mejor else 0


def propiedades_de_prueba():
    """Lo que leería el dashboard en SimHub, con sus mismos nombres. Los tiempos, en segundos."""
    lector = spotter.LECTOR
    if not lector.banco or not lector.datos:
        return {"activo": bool(lector.banco)}
    n = lector.datos["NewData"]
    p = {"DataCorePlugin.GameData.NewData." + k: simhub.segundos(v) if isinstance(v, str) and k.endswith(COMO_TIEMPO) else v for k, v in n.items() if not isinstance(v, (list, dict))}
    p.update({"DataCorePlugin.Computed.Fuel_LitersPerLap": lector.consumo or 0, "DataCorePlugin.Computed.Fuel_RemainingLaps": (n.get("Fuel") or 0) / lector.consumo if lector.consumo else 0})
    delta = spotter.CONDUCCION.delta()
    p.update({"PersistantTrackerPlugin.SessionBestLiveDeltaSeconds": delta, "PersistantTrackerPlugin.AllTimeBestLiveDeltaSeconds": delta, "PersistantTrackerPlugin.EstimatedLapTime": prevista(n, delta)})
    for linea in resumen_simple().split("\n"):
        k, _, v = linea.partition("=")
        p["SpotterPlugin." + k] = float(v) if re.fullmatch(r"-?\d+(\.\d+)?", v) and k not in TEXTOS_DEL_PLUGIN else v
    coches = [{"nombre": o["Name"], "puesto": o["Position"], "yo": bool(o["IsPlayer"]), "boxes": o["IsCarInPitLane"], "hueco": o["RelativeGapToPlayer"], "ultima": simhub.segundos(o["LastLapTime"]), "mejor": simhub.segundos(o["BestLapTime"])} for o in lector.rivales]
    return {"activo": True, "props": p, "coches": coches}


_RECIBIDO = {"datos": None}


def pasarse(datos):
    """Notas y reglajes, con un código o en un archivo. Lo que llega se enseña primero y se usa solo si el piloto dice que sí."""
    de = spotter.PILOTO.nombre or ""
    fuera = lambda d: {"codigo": compartir.subir(d)} if datos.get("con_codigo") else {"dicho": f"Guardado en tu escritorio: {compartir.guardar(d, informe.escritorio()).name}"}
    if datos.get("guardar") == "notas":
        d = spotter.COPILOTO.para_compartir(str(datos.get("juego") or ""), str(datos.get("nombre") or ""), de)
        if not d:
            raise ValueError("Elige antes un tramo con notas.")
        return fuera(d)
    if datos.get("guardar") == "reglaje":
        c = spotter.REGLAJE.coche()
        a = spotter.PILOTO.actual
        mejor = spotter.PILOTO.record(*a["clave"][1:4]) if c and a else None
        return fuera(spotter.REGLAJE.para_compartir(de, mejor))
    if isinstance(datos.get("abrir"), str) or isinstance(datos.get("codigo"), str):
        _RECIBIDO["datos"] = None
        d = _RECIBIDO["datos"] = compartir.leer(datos["abrir"].encode("utf-8", "replace")) if "abrir" in datos else compartir.bajar(datos["codigo"])
        firma = f"De {d['de']}. " if d["de"] else ""
        if d["tipo"] == "notas":
            ya = spotter.COPILOTO.ver(d["juego"], d["nombre"])
            return {"trae": {"tipo": "notas", "titulo": f"{d['nombre']} · {d['juego']}", "detalle": f"{firma}{len(d['notas'])} notas, {rapidas.coma(d['largo'] / 1000)} kilómetros.", "aviso": "Ya tienes notas de este tramo. Si usas estas, se cambian." if ya else ""}}
        tiempo = f" Su mejor vuelta con él: {spotter.PILOTO.escrito(d['mejor'])}." if d["mejor"] else ""
        return {"trae": {"tipo": "reglaje", "titulo": f"{d['coche_nombre'] or d['coche']} · {d['pista']}", "detalle": f"{firma}{len(d['ajustes'])} ajustes.{tiempo}", "aviso": ""}}
    if datos.get("usar"):
        d = _RECIBIDO["datos"]
        if not d:
            raise ValueError("Abre antes el archivo.")
        if d["tipo"] == "notas":
            spotter.COPILOTO.recibir(d)
            _RECIBIDO["datos"] = None
            return {"dicho": "Hecho. La próxima vez que entres en ese tramo te las canto.", "notas": [d["juego"], d["nombre"]]}
        cuantos = spotter.REGLAJE.recibir(d)
        _RECIBIDO["datos"] = None
        otra = "" if d["pista"] == spotter.REGLAJE.propuesta["pista"] else " Ojo, lo hizo para otro circuito."
        return {"dicho": f"Son {cuantos} cambios. Míralos arriba y dale a Aplicar si te convencen.{otra}"}
    return {}


def notas_de(juego, nombre):
    """Las notas de un tramo, con el lado de la primera curva: con lo que diga el piloto de ella se sabe cuál es la derecha en ese juego."""
    r = spotter.COPILOTO.ver(str(juego or ""), str(nombre or ""))
    return {"notas": r}


def cantar_muestra(*cual):
    """Una nota suya, una recién escrita o las de muestra, tal como se oirán en el tramo."""
    for texto, onda, frecuencia in spotter.COPILOTO.oir(*cual):
        spotter.cantar(onda, frecuencia, texto)


def del_copiloto(datos):
    c = spotter.COPILOTO
    if isinstance(datos.get("ajuste"), dict):
        c.poner(datos["ajuste"])
    if isinstance(datos.get("reacciones"), dict):
        antes = spotter.EMOCIONES.estado()
        spotter.EMOCIONES.poner(datos["reacciones"])
        if any(antes[k] != spotter.EMOCIONES.estado()[k] for k in ("humor", "personaje", "texto", "rasgos")):
            spotter.cargar_copiloto()
        if spotter.COMENTARISTA.humor != spotter.EMOCIONES.humor:
            spotter.COMENTARISTA.humor = spotter.EMOCIONES.humor
            spotter.COMENTARISTA.cargar_banco(spotter.quien_es_el_ingeniero())
    if datos.get("calidad") in voces.PASOS:
        ajustes.guardar(spotter.DATOS / "calidad_voz.txt", voces.calidad(datos["calidad"]))
    if "probar" in datos:
        n, texto = datos.get("nota") if isinstance(datos.get("nota"), dict) else {}, " ".join(str(datos["probar"] or "").split())[:120]
        en_marcha(lambda: cantar_muestra(str(n.get("juego") or ""), str(n.get("nombre") or ""), n.get("i"), texto))
    if datos.get("probar_reaccion"):
        tipo = random.choice([t for t in spotter.emociones.FRASES if t != "pinchazo"])
        en_marcha(lambda: spotter.oir_reaccion(tipo))
    if datos.get("presentarse"):
        def presentarse():
            texto = spotter.preguntar_al_copiloto("Preséntate al piloto en una o dos frases, con tu carácter, y dile que estás listo.")
            print("Copiloto:", voces.sin_gestos(texto))
            spotter.decir(None, texto, False, quien="copiloto")
        en_marcha(presentarse)
    if datos.get("cuenta"):
        en_marcha(spotter.cuenta_atras)
    if isinstance(datos.get("dictar"), bool):
        en_marcha(lambda: spotter.poner_dictado(datos["dictar"]))
    if isinstance(datos.get("simbolos"), dict):
        c.poner_simbolos(datos["simbolos"])
    if isinstance(datos.get("editar"), dict):
        e = datos["editar"]
        c.editar(str(e.get("juego") or ""), str(e.get("nombre") or ""), e)
        return notas_de(e.get("juego"), e.get("nombre"))
    if isinstance(datos.get("ver"), dict):
        return notas_de(datos["ver"].get("juego"), datos["ver"].get("nombre"))
    return {}


def revisar(datos):
    if datos.get("que") == "actualizar":
        return actualizar_ahora()
    if datos.get("que") == "modo" and spotter.LECTOR.jugando():
        spotter.LECTOR.cambiar_modo()
        ajustes.guardar_json(spotter.AJUSTES_MODOS, spotter.LECTOR.modos)
    if datos.get("que") == "tablero":
        if datos.get("quitar"):
            tablero.quitar(spotter.DATOS)
        elif datos.get("de_prueba"):
            tablero.poner_prueba(spotter.DATOS, **eleccion_de_tablero(**{k: v for k, v in datos.items() if k not in ("que", "de_prueba")}))
        else:
            eleccion = eleccion_de_tablero(**{k: v for k, v in datos.items() if k != "que"})
            letras = tablero.poner(spotter.DATOS, **eleccion)
            ajustes.guardar_json(spotter.DATOS / "tablero.json", eleccion)
            (spotter.DATOS / "tablero_borrador.json").unlink(missing_ok=True)
            return {"letras": letras}
        return {}
    if datos.get("que") == "radio":
        return de_la_radio(datos)
    if datos.get("que") == "actores":
        a = actores.ACTUAL.en(spotter.CARPETA_VOCES)
        if datos.get("hacer") == "parar":
            a.parar = True
        elif datos.get("hacer") == "quitar":
            en_marcha(a.quitar)
        elif datos.get("hacer") == "bajar" and not a.fase:
            a.fase = "bajando"
            en_marcha(a.instalar)
        return {}
    if datos.get("que") == "chat":
        if isinstance(datos.get("ajuste"), dict):
            spotter.CHAT.poner(datos["ajuste"])
        if datos.get("rapido") in chat.RAPIDOS:
            spotter.ORDENES.put("chat_" + datos["rapido"])
        return {}
    if datos.get("que") == "rally":
        return del_rally(datos)
    if datos.get("que") == "probados":
        return de_los_probados(datos)
    if datos.get("que") == "banco":
        return del_banco(datos)
    if datos.get("que") == "caracter":
        if isinstance(datos.get("ajuste"), dict):
            spotter.CARACTER.poner(datos["ajuste"])
        if datos.get("pedir") in ("sistemas", "avisar"):   # lo mismo que diciéndolo por radio
            en_marcha(lambda: spotter.decir_y_apuntar(spotter.preparar({datos["pedir"]: True})))
        return {}
    if datos.get("que") == "compartir":
        return pasarse(datos)
    if datos.get("que") == "copiloto":
        return del_copiloto(datos)
    if datos.get("que") == "tablero_borrador":   # lo que se está cambiando y aún no está en SimHub
        ajustes.guardar_json(spotter.DATOS / "tablero_borrador.json", eleccion_de_tablero(**{k: v for k, v in datos.items() if k != "que"}))
        return {}
    if datos.get("que") == "calculadora":
        try:
            cuentas = calculadora.calcular(datos)
        except ValueError as e:
            return {"error": str(e)}   # le falta un dato: no es un fallo que apuntar
        spotter.CUENTAS.apuntar(datos)
        return {"cuentas": cuentas}
    if datos.get("que") == "clips":
        if datos.get("ver"):
            return abrir_archivo(spotter.CLIPS.video)
        spotter.CLIPS.poner(datos)
        if datos.get("probar") and not spotter.CLIPS.guardar(time.monotonic()):
            raise ValueError("Elige antes con qué programa grabas.")
        return {}
    if datos.get("que") == "sobre_juego":
        if datos.get("quitar"):
            sobre_juego.quitar(spotter.DATOS)
        else:
            ajustes.guardar(spotter.DATOS / "sobre_juego.txt", datos.get("fuerza") if datos.get("fuerza") in sobre_juego.FUERZAS else "normal")
            sobre_juego.poner(spotter.DATOS, datos.get("fuerza"))
    if datos.get("que") == "buscar":
        en_marcha(ACTUALIZADOR.buscar)
    if datos.get("que") == "aviso":
        return enviar_aviso(datos)
    if datos.get("que") == "informe":
        return guardar_informe()
    if datos.get("que") == "csv":
        return guardar_csv(datos)
    if datos.get("que") == "entrar":
        spotter.NUBE.entrar()
    elif datos.get("que") == "comprobar":
        en_marcha(spotter.NUBE.comprobar)


def hacer_equipo(datos):
    if datos.get("que") == "empezar":
        TALLER.empezar(datos["coche"])
    elif datos.get("que") == "terminar":
        return TALLER.terminar(datos)
    elif datos.get("que") == "quitar":
        return {"quitadas": TALLER.quitar()}
    elif datos.get("que") == "no_se_puede":
        TALLER.intentados.add(datos.get("coche"))
    else:
        return TALLER.guardar(datos)


def boton(datos):
    """Asignar botones desde la pantalla, y las acciones que llegan de los controles de SimHub."""
    cual = datos.get("accion")
    if str(cual).startswith("elegir_plan"):   # un toque en el esquema de paradas del dashboard
        r, n = esquema(), str(cual)[-1]
        if r and n.isdigit() and 0 < int(n) <= len(r["planes"]):
            plan = r["planes"][int(n) - 1]
            elegir_plan([] if plan.get("ingeniero") else [{"vuelta": s["vuelta"], "gomas": s["gomas"]} for s in plan["paradas"]])
            spotter.mostrar_paradas(4)
        return
    if cual == "ocultar_paradas":
        return spotter.mostrar_paradas(0)
    if cual not in botones.ACCIONES:
        return
    que = datos.get("que")
    if que == "asignar":
        spotter.BOTONES.asignar(cual)
    elif que == "cancelar":
        spotter.BOTONES.asignar(None)
    elif que == "quitar":
        spotter.BOTONES.quitar(cual, datos["cual"] if type(datos.get("cual")) is int else None)
    elif que in ("pasar", "dejar"):
        spotter.BOTONES.resolver(cual, que == "pasar")
    elif que == "soltar" or (cual == "hablar" and spotter.HABLAR.is_set()):
        # En SimHub, con pulsación corta en vez de mantenida, la segunda pulsación termina.
        spotter.soltar(cual)
    elif que == "pulsar":
        spotter.pulsar(cual)


def datos_de_carrera(plan):
    """Lo que calcula el ingeniero y SimHub no sabe por su cuenta."""
    lector = spotter.LECTOR
    d = {"Plan": "", "PuestoConGomas": 0, "PuestoSinGomas": 0, "Curva": "", "DondePierdes": ""}
    if not lector.jugando():
        return d
    if plan:
        d["Plan"] = rapidas.estrategia(lector, spotter.CARRERA)
    if lector.rivales and spotter.en_carrera(lector):
        litros = spotter.PARADA.puesta.get("litros")
        if litros is None:
            litros = (spotter.PARADA.del_plan(plan) or {}).get("litros", 0) if plan else 0
        for nombre, gomas in (("PuestoConGomas", "todas"), ("PuestoSinGomas", "ninguna")):
            salida = spotter.PARADA.puesto_al_salir(lector, {"gomas": gomas, "litros": litros})
            d[nombre] = salida["puesto_clase" if salida["clases"] else "puesto"] if salida else 0
    d["Curva"] = spotter.ULTIMA_CURVA["texto"] or ""
    peor = next(iter(spotter.CONDUCCION.resumen().get("donde_mas_pierde", [])), None)
    if peor:
        d["DondePierdes"] = f"{peor['donde']}: {rapidas.coma(peor['segundos'])} s" + (f", {peor['causa']}" if peor["causa"] else "")
    return d


_ESQUEMA = {"hora": -9.0, "datos": {}, "cuantos": 0}


def esquema_para_simhub(ahora):
    """El esquema de paradas en líneas cortas, una por plan, para que el dashboard lo dibuje. Se rehace cada dos segundos: el plugin pregunta más a menudo."""
    if ahora - _ESQUEMA["hora"] > 2:
        r = esquema()
        d = {"EsquemaAqui": 0, **{f"Plan{i}": "" for i in range(1, 5)}}
        if r:
            en = lambda v: round(100 * v / r["total"], 1)
            d["EsquemaAqui"] = round(en(r["posicion"]))
            for i, p in enumerate(r["planes"][:4], 1):
                mas = f"+{rapidas.coma(p['mas'])} s" if p["mas"] else "0 s"
                d[f"Plan{i}"] = "|".join((idioma.t(p["nombre"]), mas, f"P{p['sale']}" if p.get("sale") else "", "1" if p.get("elegido") else "0", ";".join(f"{en(t['desde'])},{en(t['hasta'])},{1 if t['nuevas'] else ''}" for t in p["tramos"][:4]),
                                          ";".join(f"{en(s['vuelta'])},V{s['vuelta']}" + (f" · {s['litros']} L" if s["litros"] else "") for s in p["paradas"][:3])))
        _ESQUEMA.update(hora=ahora, datos=d, cuantos=len(r["planes"]) if r else 0)
    return {**_ESQUEMA["datos"], "EsquemaALaVista": int(ahora < spotter.PARADAS_A_LA_VISTA["hasta"] and _ESQUEMA["cuantos"] > 1)}


def resumen_simple():
    """Lo que el plugin publica como propiedades de SimHub, una por línea."""
    plan = spotter.CARRERA.plan or {}
    dicho = next((l for l in reversed(REGISTRO.lineas) if l.startswith(("Ingeniero", "Spotter"))), "")
    parar = bool(plan.get("hay_que_parar"))
    datos = {"Estado": radio(), "Datos": spotter.LECTOR.estado, "UltimaFrase": dicho.partition(": ")[2],
             "HayQueParar": int(parar), "VueltaDeParada": plan.get("parar_al_final_de_la_vuelta", 0) if parar else 0,
             "Repostar": plan.get("repostar", 0) if parar else 0,
             "Volumen": spotter.VOLUMEN["valor"]}
    perfil = spotter.PILOTO.perfil()
    datos["Nota"] = perfil["nota"] or 0
    datos.update({"Nota" + f["id"].capitalize(): f["nota"] or 0 for f in perfil["facetas"]})
    datos["Record"] = spotter.PILOTO.record_actual() or ""
    datos["ParadaPuesta"] = spotter.PARADA.estado(spotter.LECTOR)["puesta"]
    m = spotter.PROBADOS.mejor(*spotter.PILOTO.actual["clave"][1:4]) if spotter.PILOTO.actual and spotter.LECTOR.jugando() and not spotter.LECTOR.banco else None
    datos["MejorReglaje"] = f"Reglaje {m['numero']}: {spotter.PILOTO.escrito(m['ritmo'])}" if m else ""
    datos["ReglajePropuesto"] = (spotter.REGLAJE.propuesta or {}).get("detalle", "")
    datos.update(datos_de_carrera(plan))
    datos.update(esquema_para_simhub(time.monotonic()))
    datos["RallyNota"], datos["RallyMetros"], datos["RallySimbolo"], datos["RallySiguiente"] = spotter.COPILOTO.proxima()
    datos["PaginaPedida"] = inmersion.pagina_pedida()
    datos.update(EntrenadorActivo=int(spotter.ENTRENADOR.is_set()), AvisosActivos=int(spotter.avisos_activos()),
                 NoMolestarActivo=int(spotter.SILENCIO.is_set()), ParadaAutomatica=int(spotter.PARADA.automatica))
    b = spotter.LECTOR.banco
    datos["Banco"] = int(bool(b))
    if b and (spotter.LECTOR.datos or {}).get("NewData"):
        # Con el modo de prueba, también lo que daría el juego: lo lee el dashboard de prueba.
        n = spotter.LECTOR.datos["NewData"]
        datos.update({"T_" + k: round(simhub.segundos(v), 3) if isinstance(v, str) and k.endswith(COMO_TIEMPO) else round(v, 3) if isinstance(v, float) else int(v) if isinstance(v, bool) else v for k, v in n.items() if v is not None and not isinstance(v, (list, dict))})
        delta = spotter.CONDUCCION.delta()
        datos.update(T_Fuel_LitersPerLap=spotter.LECTOR.consumo or 0, T_Fuel_RemainingLaps=round((n.get("Fuel") or 0) / spotter.LECTOR.consumo, 2) if spotter.LECTOR.consumo else 0, T_SessionBestLiveDeltaSeconds=delta or 0, T_AllTimeBestLiveDeltaSeconds=delta or 0, T_EstimatedLapTime=prevista(n, delta))
    for clave in ("Datos", "ParadaPuesta", "ReglajePropuesto", "MejorReglaje", "Plan", "Curva", "DondePierdes"):
        datos[clave] = idioma.t(datos[clave])
    return "\n".join(f"{k}={' '.join(str(v).split())}" for k, v in datos.items())


def clonado(datos):
    accion_clon = {"preparar": CLON.preparar, "clave": CLON.clave, "grabar": CLON.grabar, "crear": CLON.crear}.get(datos.get("que"))
    if accion_clon:
        accion_clon(datos)


def plano(valor, nombre, salida):
    """Convierte la telemetría anidada de SimHub en pares nombre-valor."""
    if isinstance(valor, dict):
        for k, v in valor.items():
            plano(v, f"{nombre}.{k}" if nombre else k, salida)
    elif isinstance(valor, list):
        if len(valor) <= 8 and all(not isinstance(v, (dict, list)) for v in valor):
            salida[nombre] = ", ".join(str(round(v, 3) if isinstance(v, float) else v) for v in valor)
        else:
            salida[nombre] = f"lista de {len(valor)} elementos"
    else:
        salida[nombre] = round(valor, 3) if isinstance(valor, float) else valor


def zonas_de_dano(lector, n):
    """{zona: cuánto}, vacío si está entero, o None si el juego no lo da."""
    if lector.banco:
        return {z: round(n[f"CarDamage{i}"]) for i, z in enumerate(("delante", "detras", "izquierda", "derecha", "centro"), 1) if n[f"CarDamage{i}"] >= 1}
    d = lector._danos(lector.datos, n)
    return {k: v for k, v in d.items() if k != "nota"} if isinstance(d, dict) else {} if d == "ninguno" else None


_MODELO = {"de": None, "es": None}


def modelo_del_coche(lector, n):
    """El modelo real que se puede enseñar: {id, nombre, exacto}. Solo Assetto Corsa los tiene legibles; en otro juego vale si allí está el mismo coche."""
    app = (spotter.REGLAJE.app() or {}).get("coche") if spotter.REGLAJE.carpeta else None
    de = (lector.datos.get("GameName"), n.get("CarModel"), n.get("CarId"), app)
    if _MODELO["de"] == de:
        return _MODELO["es"]
    r = None
    try:
        lista = TALLER.lista() if TALLER.coches_del_juego else []
        if lista and (lector.banco or (lector.datos.get("GameName") or "").lower() == "assettocorsa"):
            nombre = str(n.get("CarModel") or "").lower()
            de_id = lambda quien: next((c for c in lista if quien and c["id"].lower() == str(quien).lower()), None)
            r = de_id(app) or de_id(n.get("CarId")) or next((c for c in lista if nombre in (c["nombre"].lower(), c["id"].lower())), None) or de_id(TALLER.actual()[0])
            r = {**r, "exacto": True} if r else None
        elif lista:
            suyo = silueta.parecido(n.get("CarModel"), lista)
            r = next(({**c, "exacto": False} for c in lista if c["id"] == suyo), None)
    except (OSError, ValueError) as e:
        print("Modelo del coche:", e)
    _MODELO.update(de=de, es=r)
    return r


def donde_sale(lector, gomas, litros):
    """El sitio de la pista al que volvería si parase ahora, y a quién tendría cerca."""
    s = spotter.PARADA.puesto_al_salir(lector, {"gomas": gomas, "litros": litros})
    n = lector.datos["NewData"]
    ritmo = simhub.segundos(n.get("LastLapTime")) or simhub.segundos(n.get("BestLapTime"))
    if not s or ritmo <= 0:
        return None
    # A quién se encuentra en la pista, esté en su vuelta o no: por eso se mira la distancia dentro de la vuelta.
    mio, cerca = ((n.get("TrackPositionPercent") or 0) - s["pierdo"] / ritmo) % 1, []
    for o in lector.rivales:
        if not o.get("IsPlayer") and o.get("CurrentLapHighPrecision") is not None and not o.get("IsCarInPitLane") and not o.get("IsCarInPit"):
            cerca.append((((o["CurrentLapHighPrecision"] % 1 - mio + 0.5) % 1 - 0.5) * ritmo, o.get("Name")))
    delante, detras = min((x for x in cerca if x[0] >= 0), default=None), max((x for x in cerca if x[0] < 0), default=None)
    quien = lambda x: {"nombre": x[1], "segundos": round(abs(x[0]), 1)} if x and abs(x[0]) < 15 else None
    junto = min((abs(x[0]) for x in cerca), default=99)
    return {"pos": round(mio, 4), "puesto": s["puesto_clase"] if s["clases"] else s["puesto"], "delante": quien(delante), "detras": quien(detras), "como": "trafico" if junto < 1.2 else "cerca" if junto < 3 else "libre"}


def mapa_vivo():
    lector = spotter.LECTOR
    if not lector.jugando() or lector.rally or len(lector.rivales) < 2:
        return None
    g, n = lector.datos, lector.datos["NewData"]
    # Para mover los puntos entre dato y dato vale el tiempo de cualquiera.
    ritmo = simhub.segundos(n.get("LastLapTime")) or simhub.segundos(n.get("BestLapTime")) or min((s for o in lector.rivales if (s := simhub.segundos(o.get("LastLapTime"))) > 20), default=95.0)
    coches = [{"nombre": o.get("Name") or "", "puesto": o.get("Position"), "pos": round((n.get("TrackPositionPercent") or 0) if o.get("IsPlayer") else o["CurrentLapHighPrecision"] % 1, 4), "yo": bool(o.get("IsPlayer")), "coche": o.get("CarName") or "",
               "hueco": None if o.get("RelativeGapToPlayer") is None else round(o["RelativeGapToPlayer"], 1), "boxes": bool(o.get("IsCarInPitLane") or o.get("IsCarInPit")), "ultima": simhub.tiempo_vuelta(o.get("LastLapTime")), "mejor": simhub.tiempo_vuelta(o.get("BestLapTime")), "paradas": o.get("PitCount")}
              for o in lector.rivales if o.get("IsPlayer") or isinstance(o.get("CurrentLapHighPrecision"), (int, float)) and o.get("IsConnected", True)]
    zonas = None
    if spotter.en_carrera(lector) and not n.get("IsInPitLane"):
        litros = (spotter.PARADA.del_plan(spotter.CARRERA.plan) or {}).get("litros", 0) if spotter.CARRERA.plan else 0
        con, sin = donde_sale(lector, "todas", litros), donde_sale(lector, "ninguna", litros)
        zonas = {"con": con, "sin": sin} if con and sin else None
    return {"clave": "|".join(str(x) for x in (g.get("GameName"), n.get("TrackName"), n.get("TrackConfig"), g.get("SessionId") if lector.banco else "", len(spotter.PILOTO.actual["tiempos"]) > 0 if spotter.PILOTO.actual else "")), "ritmo": ritmo, "coches": coches, "zonas": zonas}


def dibujo_del_mapa():
    lector = spotter.LECTOR
    if lector.banco:
        return lector.banco.mapa()
    if not lector.jugando():
        return None
    juego, n = lector.datos.get("GameName"), lector.datos["NewData"]
    return spotter.PILOTO.mapas.leer(juego, " ".join(x for x in (n.get("TrackName"), n.get("TrackConfig")) if x), juego in ajustes.leer_json(spotter.DATOS / "espejos.json", [], list))


BANDERAS = {"None": "Ninguna", "Green": "Verde", "Yellow": "Amarilla", "Blue": "Azul", "Black": "Negra", "White": "Blanca", "Orange": "Naranja",
            "Checkered": "A cuadros"}


def carrera():
    lector = spotter.LECTOR
    if not lector.jugando():
        return None
    g, n = lector.datos, lector.datos["NewData"]
    ruedas = [{"goma": round(n.get("TyreWear" + r) or 0), "temp": round(n.get("TyreTemperature" + r) or 0),
               "presion": round(n.get("TyrePressure" + r) or 0, 1), "freno": round(n.get("BrakeTemperature" + r) or 0)}
              for r in ("FrontLeft", "FrontRight", "RearLeft", "RearRight")]
    distancia = lector.distancia_restante()
    queda = simhub.segundos(n.get("SessionTimeLeft"))
    hay = n.get("Fuel") or 0
    record = spotter.PILOTO.record_actual() if lector.rally else None
    return {
        "tramo": {**lector.tramo.pantalla(), "actual": simhub.tiempo_de(lector.tramo.tiempo), "ultima": spotter.PILOTO.ultimo_tiempo(), "mejor": record} if lector.rally else None,
        "juego": g.get("GameName"), "sesion": n.get("SessionTypeName"), "circuito": n.get("TrackName"),
        "coche": n.get("CarModel"), "posicion": n.get("Position"), "coches": len(lector.rivales) or None,
        "vuelta": n.get("CurrentLap"), "vueltas": n.get("TotalLaps"),
        "quedan_vueltas": round(distancia, 1) if distancia else None,
        "tiempo": simhub.duracion(queda) if 0 < queda < 172800 else None,
        "actual": simhub.tiempo_vuelta(n.get("CurrentLapTime")), "ultima": simhub.tiempo_vuelta(n.get("LastLapTime")),
        "mejor": simhub.tiempo_vuelta(n.get("BestLapTime")),
        "velocidad": round(n.get("SpeedLocal") or n.get("SpeedKmh") or 0), "unidad_velocidad": n.get("SpeedLocalUnit") or "KMH",
        "marcha": n.get("Gear"), "rpm": round(n.get("Rpms") or 0), "rpm_max": round(n.get("CarSettings_MaxRPM") or n.get("MaxRpm") or 0),
        "acelerador": n.get("Throttle") or 0, "freno": n.get("Brake") or 0, "embrague": n.get("Clutch") or 0,
        "combustible": round(hay, 1), "deposito": round(n.get("MaxFuel") or 0, 1),
        "consumo": round(lector.consumo, 2) if lector.consumo else None,
        "autonomia": round(hay / lector.consumo, 1) if lector.consumo else None,
        "ruedas": ruedas, "aire": round(n.get("AirTemperature") or 0), "pista": round(n.get("RoadTemperature") or 0),
        "bandera": BANDERAS.get(n.get("Flag_Name") or "None", n.get("Flag_Name")), "boxes": bool(n.get("IsInPitLane") or n.get("IsInPit")),
        "agua": round((((n.get("WaterTemperature") or 0) - 32) / 1.8 if n.get("TemperatureUnit") == "Fahrenheit" else n.get("WaterTemperature") or 0)), "danos": zonas_de_dano(lector, n), "modelo3d": modelo_del_coche(lector, n), "directo": directo(),
    }


DIRECTO = telemetria.Directo()


def directo():
    lector = spotter.LECTOR
    return DIRECTO.leer(lector, zonas_de_dano(lector, lector.datos["NewData"]) if lector.jugando() else None)


def conocidos():
    """Contra quién ha corrido, para la lista; y la carrera de ahora no cuenta como pasada."""
    p = spotter.PILOTO
    fichas = [f for f in p.rivales.conocidos(salvo=p.actual and p.actual["id"]) if f]
    for f in fichas:
        for c in f["carreras"]:
            c.update(su_tiempo=p.escrito(c["mejor"]), mi_tiempo=p.escrito(c["mi_mejor"]))
    return fichas


def eleccion_de_tablero(color=None, color2=None, nombre=None, dorsal=None, animado=True, paginas=None, propias=(), por_pagina=None, cambio_a=0, paradas_solas=True, **mas):
    """Lo elegido para el dashboard, siempre con algo que valga. Lo que no se haya tocado sale de la pestaña Equipo y del perfil."""
    e = TALLER.equipo
    suyos = [c for c in e.get("colores") or [] if tablero.es_color(c)] if e.get("nombre") else []
    propio = lambda c, i, serie: c if tablero.es_color(c) else suyos[i] if len(suyos) > i else serie
    limpio = lambda x, n: " ".join(str(x).split())[:n]
    propias = casillas.limpiar(propias)
    suyas = [p for p in dict.fromkeys(paginas if isinstance(paginas, list) else []) if p in tablero.PAGINAS or any(p == x["id"] for x in propias)]
    a = int(cambio_a) if str(cambio_a).isdigit() else 0
    return {"color": propio(color, 0, "#ffb000"), "color2": propio(color2, 1, "#2f6fd0"), "nombre": limpio(e.get("piloto") or spotter.PILOTO.nombre or "" if nombre is None else nombre, 18),
            "dorsal": limpio((e.get("dorsal") or "") if dorsal is None else dorsal, 3), "animado": animado not in (False, "0"),
            **{k: mas[k] if mas.get(k) in posibles else next(iter(posibles)) for k, posibles in (("letra_dorsal", tablero.LETRAS), ("letra_nombre", tablero.LETRAS), ("fondo", tablero.FONDOS), ("tema", tablero.TEMAS))},
            **tablero.ajustes_de_espera(mas), "por_pagina": tablero.ajustes_por_pagina(por_pagina, {*tablero.PAGINAS, *(x["id"] for x in propias)}),
            "cambio": mas["cambio"] if mas.get("cambio") in tablero.CAMBIOS else "barra", "cambio_a": a if 60 <= a <= 99 else 0, "paradas_solas": paradas_solas not in (False, "0"), "propias": propias, "aspecto": tablero.estilo_de_caja(mas.get("aspecto")),
            **{k: mas[k] if tablero.es_color(mas.get(k)) else "#" + serie for k, serie in (("cambio_color", tablero.ROJO), ("color_texto", tablero.CLARO))},
            "paginas": suyas or list(tablero.PAGINAS)}


def esquema():
    """Los planes de carrera posibles, con el puesto en el que saldría de cada uno con los huecos de ahora."""
    lector, boxes = spotter.LECTOR, spotter.PARADA
    if not lector.jugando() or not spotter.CARRERA.plan:
        return None
    deseo = lambda gomas, litros: {"gomas": "todas" if gomas else "ninguna", "litros": litros}
    r = spotter.CARRERA.esquema(lector, lambda gomas, litros: boxes.perdida(lector, deseo(gomas, litros))[0])
    for x in r["planes"] if r else []:
        salida = boxes.puesto_al_salir(lector, deseo(x["paradas"][0]["gomas"], x["paradas"][0]["litros"])) if x["paradas"] and lector.rivales else None
        x["sale"] = salida["puesto_clase" if salida["clases"] else "puesto"] if salida else None
    return r


def rivales():
    a, filas = spotter.PILOTO.actual, []
    fichas = spotter.PILOTO.rivales.en_pista(spotter.LECTOR, a and a["id"])
    for o in sorted(spotter.LECTOR.rivales, key=lambda o: o.get("Position") or 999):
        hueco, pista = o.get("GaptoPlayer"), o.get("RelativeGapToPlayer")
        f = None if o.get("IsPlayer") else fichas.get(clave_de(o.get("Name")))
        filas.append({"pos": o.get("Position"), "nombre": o.get("Name"), "coche": o.get("CarName"), "yo": bool(o.get("IsPlayer")),
                      "hueco": round(hueco, 1) if hueco is not None else None,
                      "pista": round(pista, 1) if pista is not None else None,
                      "ultima": simhub.tiempo_vuelta(o.get("LastLapTime")), "mejor": simhub.tiempo_vuelta(o.get("BestLapTime")),
                      "paradas": o.get("PitCount"), "boxes": bool(o.get("IsCarInPitLane") or o.get("IsCarInPit")),
                      "conocido": {k: f[k] for k in ("clave", "veces", "le_gano", "me_gana")} if f else None})
    return filas


def aqui():
    """Dónde está rodando ahora, para el esquema del circuito."""
    a = spotter.PILOTO.actual
    if not a or not spotter.LECTOR.jugando():
        return None
    return {"juego": a["clave"][1], "coche": a["clave"][2], "circuito": a["clave"][3], "vueltas": len(a["tiempos"]), "pos": round(spotter.CONDUCCION._pos or 0, 4)}


def a_ciegas(datos):
    """Los botones de la prueba a ciegas. Todo se dice también por radio."""
    c, que = spotter.CIEGO, datos.get("que")
    if que == "olvidar":
        return c.olvidar()
    texto = c.empezar(datos.get("vueltas")) if que == "empezar" else c.puntuar(datos.get("nota")) if que == "nota" else c.cancelar() if que == "cancelar" else c.quedarse(datos.get("cual")) if que == "quedarse" else ""
    if que == "quedarse" and datos.get("cual") == "B" and c.p.get("elegido") == "B":
        spotter.PILOTO.anotar_reglaje(c.p["detalle"])
    if texto:
        en_marcha(lambda: spotter.decir_y_apuntar(texto))


def abrir_archivo(ruta):
    if not ruta or not Path(ruta).exists():
        raise ValueError("Ese archivo ya no está.")
    if sys.platform == "win32":
        os.startfile(ruta)
    return {}


def skins_de_otros(datos):
    que = datos.get("que")
    if que == "estado":
        return {"puestas": SKINS.puestas(), "bajadas": SKINS.bajadas()}
    if que == "bajada":
        return SKINS.abrir_bajada(str(datos["nombre"]))
    if que == "instalar":
        return SKINS.instalar(datos["id"], datos["elegidas"])
    if que == "cerrar":
        SKINS.cerrar(datos["id"])
    elif que == "quitar":
        SKINS.quitar(datos["coche"], datos["skin"])
    return {}


def caja_negra(datos):
    c, que = spotter.CAJA, datos.get("que")
    if que == "guardar":
        if not c.guardar():
            raise ValueError("Todavía no tengo nada que guardar: sal a pista.")
    elif que == "ajuste":
        c.poner(datos)
    elif que == "borrar":
        c.borrar(str(datos["id"]))
    elif que == "video":
        return abrir_archivo(c.ruta_del_video(datos["id"]))
    elif que == "carpeta":
        return abrir_archivo(c.carpeta)
    elif que == "csv":
        nombre, texto = c.csv(str(datos["id"]))
        archivo = informe.escritorio() / f"{nombre}.csv"
        archivo.write_text(texto, encoding="utf-8-sig")
        return {"mensaje": f"Guardado en el Escritorio: {archivo.name}"}
    return {}


def recordar(datos):
    if "nombre" in datos:
        spotter.PILOTO.poner_nombre(datos["nombre"])
    elif datos.get("que") == "olvidar":
        spotter.PILOTO.olvidar(datos.get("id", 0))
    elif datos.get("que") == "anotar":
        spotter.PILOTO.recordar(datos.get("texto", ""))
    elif datos.get("que") == "reglaje":
        spotter.PILOTO.anotar_reglaje(datos.get("texto", ""))
    elif datos.get("que") == "sensacion":
        spotter.PILOTO.notar_reglaje(datos["id"], datos.get("texto", ""))
    elif datos.get("que") == "olvidar_rival":
        spotter.PILOTO.rivales.olvidar(str(datos["clave"]))
    elif datos.get("que") == "curva":
        juego, circuito = str(datos["juego"]), str(datos["circuito"])
        spotter.PILOTO.memoria.nombrar(juego, circuito, int(datos["metros"]), datos.get("texto"))
        a = spotter.PILOTO.actual
        if a and a["clave"][1] == juego and a["clave"][3] == circuito:
            spotter.CONDUCCION.nombres = spotter.PILOTO.memoria.nombres(juego, circuito)
    elif datos.get("que") == "espejo":
        archivo, juego = spotter.DATOS / "espejos.json", str(datos["juego"])
        espejos = ajustes.leer_json(archivo, [], list)
        ajustes.guardar_json(archivo, [j for j in espejos if j != juego] if juego in espejos else [*espejos, juego])


def radio():
    if spotter.BOTONES.asignando:
        return "elegir"
    if spotter.ESCUCHANDO.is_set():
        return "escuchando"
    if spotter.HABLANDO.locked():
        return "hablando"
    if spotter.PENSANDO.is_set() or spotter.ENTENDIENDO.is_set():
        return "pensando"
    return "lista"


def en_vivo():
    """Lo que mueve la pantalla: qué hace la radio, cómo suena la voz y qué pasa alrededor del coche."""
    voz = spotter.VOZ["spotter"] or spotter.VOZ["ingeniero"]
    sonando = bool(voz and "desde" in voz)
    e = "arrancando" if not spotter.LISTO.is_set() and not sonando else "hablando" if sonando else radio()
    if e == "hablando" and not sonando:
        e = "pensando"  # ya tiene la respuesta, pero la voz aún se está preparando
    n = (spotter.LECTOR.datos or {}).get("NewData") or {} if spotter.LECTOR.jugando() else {}
    bandera = next((c for campo, c in (("Flag_Checkered", "cuadros"), ("Flag_Black", "negra"), ("Flag_Orange", "naranja"), ("Flag_Yellow", "amarilla"),
                                       ("Flag_Blue", "azul")) if n.get(campo)), "")
    return {"e": e, "voz": voz["id"] if sonando else 0, "mic": round(min(1.0, spotter.MICRO["nivel"]), 2) if e == "escuchando" else 0, "aviso": spotter.MENSAJE["n"],
            "pregunta": spotter.MENSAJE["pregunta"] if e == "pensando" else "", "izq": (n.get("SpotterCarLeft") or 0) > 0, "der": (n.get("SpotterCarRight") or 0) > 0,
            "bandera": bandera, "boton": spotter.BOTONES.texto("hablar")}


def estado(pestana, bruto=False):
    voz, efecto = spotter.leer_voz()
    texto = spotter.leer_personalidad()
    r = {
        "conexion": spotter.LECTOR.estado, "leyendo": spotter.LECTOR.jugando(), "carrera": carrera(),
        "plan": spotter.CARRERA.plan, "parada": spotter.PARADA.estado(spotter.LECTOR), "rivales": rivales() if spotter.LECTOR.jugando() else [],
        "radio": radio(), "boton": spotter.BOTONES.texto("hablar"),
        "botones": {"asignando": spotter.BOTONES.asignando, "aviso": spotter.BOTONES.aviso, "maximo": botones.MAXIMO, "mandos": [m.get_name() for m in list(spotter.BOTONES.mandos.values())],
                    "lista": [{"id": a, "nombre": n, "nota": d, "grupo": botones.GRUPO.get(a, "Otros"), **spotter.BOTONES.ficha(a)}
                              for a, (n, d) in botones.ACCIONES.items()]}, "registro": list(REGISTRO.lineas)[-60:],
        "ajustes": {"voz": voz, "radio": efecto, "voces": voces.lista(spotter.CARPETA_VOCES),
                    "avisos": spotter.avisos_activos(), "volumen": spotter.VOLUMEN["valor"], "rapidez": spotter.RAPIDEZ["valor"], "silencio": spotter.SILENCIO.is_set(), "nivel": spotter.nivel_comentarios(), "personalidad": texto,
                    "presets": personalidades.PRESETS, "rasgos": spotter.rasgos_del_ingeniero(), "nombres_rasgos": {k: v[0] for k, v in personalidades.RASGOS.items()}, "frases": spotter.COMENTARISTA.estado_banco},
        "clon": CLON.estado(),
        "sonido": {**spotter.AUDIO.estado(), **SONIDO},
        "actualizacion": {**ACTUALIZADOR.resumen(), "plugin": PLUGIN["viejo"], "error": PLUGIN["error"]}, "nube": spotter.NUBE.estado, "animaciones": ajustes.leer(spotter.DATOS / "animaciones.txt", "si") != "no",
        "coche": {"analisis": spotter.CONDUCCION.resumen(), "progreso": spotter.CONDUCCION.progreso(), "entrenador": spotter.ENTRENADOR.is_set(), "aqui": aqui(), **spotter.REGLAJE.estado(), "en_rally": spotter.LECTOR.rally, "jugando": spotter.LECTOR.jugando() and not spotter.LECTOR.banco},
    }
    if not r["leyendo"]:
        # Sin juego, la pantalla principal cuenta qué falta en vez de enseñar un tablero vacío.
        r["previa"] = {"listo": spotter.LISTO.is_set(), "filas": revision()}
    r["banco"] = spotter.LECTOR.banco.estado() if spotter.LECTOR.banco else None
    if pestana == "carrera":
        r["mapa_vivo"] = mapa_vivo()
        r["esquema"] = esquema()
        r["calculadora"] = spotter.CUENTAS.estado()
    if pestana == "coche":
        r["ciego"] = spotter.CIEGO.estado(spotter.PILOTO.escrito)
        r["evolucion"] = spotter.PILOTO.evolucion_de_reglajes()
        r["probados"] = los_probados()
    if pestana == "ingeniero":
        r["clips"] = spotter.CLIPS.estado()
        r["caracter"] = spotter.CARACTER.a
        r["sobre_juego"] = {"puesto": sobre_juego.puesto(spotter.DATOS), "fuerza": ajustes.leer(spotter.DATOS / "sobre_juego.txt", "normal")}
    if pestana == "copiloto":
        r["copiloto"] = {**spotter.COPILOTO.estado(), "voces": voces.lista(spotter.CARPETA_VOCES), "reacciones": spotter.EMOCIONES.estado(), "calidad": voces.calidad(), "academia": spotter.RALLY.academia(), "personajes": personalidades.COPILOTOS, "epoca": spotter.RADIO.a["epoca"], "epocas": sonido.EPOCAS}
    if pestana == "ingeniero":
        r["actores"] = actores.ACTUAL.en(spotter.CARPETA_VOCES).estado()
    if pestana == "mesa":
        r["mesa"] = {**spotter.RADIO.estado(), "voces": voces.lista(spotter.CARPETA_VOCES), "aparatos": list(spotter.AUDIO.listas["salida"]), "con_radio": spotter.leer_voz()[1], "chat": spotter.CHAT.estado(spotter.LECTOR)}
    if pestana == "tablero":
        r["tablero"] = {**eleccion_de_tablero(**ajustes.leer_json(spotter.DATOS / "tablero.json", {}, dict)), "borrador": eleccion_de_tablero(**b) if (b := ajustes.leer_json(spotter.DATOS / "tablero_borrador.json", {}, dict)) else None, "puesto": tablero.puesto(spotter.DATOS), "todas": tablero.PAGINAS, "direccion": tablero.direccion(),
                        "letras": {k: m["nombre"] for k, m in tablero.LETRAS.items()}, "familias": {m["familia"]: k for k, m in tablero.LETRAS.items()}, "estilos": tablero.ESTILOS, "texturas": tablero.TEXTURAS, "movimientos": tablero.MOVIMIENTOS, "movimientos3d": tablero.MOVIMIENTOS_3D, "materiales": tablero.MATERIALES, "franjas": tablero.FRANJAS, "sitios": tablero.SITIOS, "sentidos": tablero.SENTIDOS, "logos": tablero.LOGOS, "de_pagina": tablero.DE_PAGINA, "fondos": tablero.FONDOS, "de_luz": list(tablero.DE_LUZ), "simbolos": [spotter.COPILOTO.simbolos, simbolos.estado()], "temas": tablero.TEMAS, "cambios": tablero.CAMBIOS, "formas": tablero.FORMAS, "medidas_de_caja": tablero.MEDIDAS_DE_CAJA, "colores_de_caja": tablero.COLORES_DE_CAJA, "letras_de_datos": tablero.LETRAS_DE_DATOS, "catalogo": casillas.catalogo()}
    if pestana == "piloto":
        r["rally"] = spotter.RALLY.perfil()
        r["relacion"] = spotter.CARACTER.estado(spotter.PILOTO.perfil())
        r["piloto"] = {**spotter.PILOTO.perfil(), "nombre": spotter.PILOTO.nombre, "notas": spotter.PILOTO.notas_personales(), "lista": spotter.PILOTO.sesiones()}
    r["equipo"] = {**TALLER.ficha(), "rally": SKINS.rally.lista() + SKINS.lmu.lista()} if pestana == "equipo" else TALLER.estado()
    if (spotter.LECTOR.datos or {}).get("NewData") and (spotter.LECTOR.datos["NewData"].get("SpeedKmh") or 0) > 5:
        r["equipo"]["falta"] = None  # pintar da un tirón: solo con el coche parado
    if pestana == "revision":
        r["revision"] = {"filas": revision(), "version": informe.NOMBRE}
        r["fiable"] = spotter.FIABLE.estado(spotter.LECTOR.jugando())
    if pestana == "telemetria":
        r["caja"] = spotter.CAJA.estado()
    if pestana == "telemetria" and bruto and spotter.LECTOR.datos:   # la lista entera, solo si la ha desplegado
        pares = {}
        plano(spotter.LECTOR.datos, "", pares)
        pares.update(spotter.LECTOR.mas.todo() if not spotter.LECTOR.banco else {})
        r["telemetria"] = pares
    return r


def idioma_js():
    """El idioma elegido y sus textos, delante del código que los usa."""
    d, cual = json.loads((spotter.BASE / "idiomas.json").read_text(encoding="utf-8")), idioma.codigo()
    textos = {} if cual == "es" else {k: v[d["lenguas"].index(cual)] for k, v in d["textos"].items()}
    cabeza = f"const IDIOMA = {json.dumps(cual)}, LENGUAS = {json.dumps({k: v[0] for k, v in idioma.LENGUAS.items()}, ensure_ascii=False)}, TEXTOS = {json.dumps(textos, ensure_ascii=False)};\n"
    return cabeza.encode("utf-8") + (spotter.BASE / "idioma.js").read_bytes()


ESTATICOS = ("/piloto.js", "/rivales.js", "/estrategia.js", "/reglajes.js", "/probados.js", "/fondos.js", "/video.js", "/numero3d.js", "/dorsales.js", "/vestir.js", "/tablero.js", "/editor.js", "/aspecto.js", "/simbolos.js", "/copiloto.js", "/academia.js", "/mesa.js", "/caracter.js", "/banco.js", "/coche3d.js", "/mapavivo.js", "/momentos.js", "/calculadora.js", "/ciego.js", "/medidores.js", "/caja.js", "/skins.js", "/capas.js", "/piezas.js", "/muneco.js", "/plantilla.js", "/esquema.js", "/sesiones.js", "/bola.js", "/vida.js", "/pintor.js", "/equipo.js", "/marca.js", "/estilos.js")


def plantilla_de_rally(q):
    if q["c"].startswith(skins_lmu.DELANTE):
        return SKINS.lmu.plantilla(q["c"])
    p = SKINS.rally.plantilla(q["c"])
    return p.read_bytes() if p else None


def piezas_de_lmu(q):
    if not q["c"].startswith(skins_lmu.DELANTE):
        return b"{}"
    if q.get("v", "").isdigit():   # la pantalla cuenta cómo le ha ido: si una plantilla no se entiende, aquí se ve
        print(f"Plantilla {q['c'][4:]}: {q['v']} piezas, {int(q.get('b') or 0)} con nombre, {'con' if q.get('s') == '1' else 'sin'} silueta")
    return json.dumps(SKINS.lmu.piezas(q["c"])).encode()


TALLER = equipo.Taller(spotter.DATOS, spotter.REGLAJE)
SKINS = skins.Skins(spotter.DATOS, TALLER)
DEL_EQUIPO = {"/api/skinfoto": lambda q: SKINS.foto(q["id"], q["n"]),
              "/api/coche": lambda q: TALLER.geometria(q["c"]), "/api/textura": lambda q: TALLER.textura(q["c"], q["n"], q.get("s", "")),
              "/api/silueta": lambda q: silueta.leer(TALLER, q["c"], spotter.DATOS / "coches3d"),
              "/api/plantilla": plantilla_de_rally,
              "/api/piezas": piezas_de_lmu,
              "/api/imagen": lambda q: TALLER.imagen(q["id"])}


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64  # la página pide todos sus archivos de golpe; con las 5 de serie se rechaza alguno y sale en blanco

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Peticion)
        self.visto = None
        self.adios = None

    def handle_error(self, request, client_address):
        # Cerrar la ventana a media respuesta es lo normal, no un fallo que apuntar.
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server_port}/?t={TOKEN}"


class Peticion(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def _responder(self, codigo, cuerpo=b"", tipo="application/json"):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _propia(self):
        # Ninguna otra web abierta en el PC debe poder hablar con el programa.
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def _autorizada(self, token):
        return self._propia() and secrets.compare_digest(str(token or ""), TOKEN)

    def do_GET(self):
        ruta, _, consulta = self.path.partition("?")
        if ruta == "/" and self._autorizada(consulta.removeprefix("t=")):
            return self._responder(200, PAGINA.read_bytes(), "text/html; charset=utf-8")
        if ruta == "/api/estado" and self._autorizada(self.headers.get("X-Token")):
            self.server.visto, self.server.adios = time.monotonic(), None
            return self._responder(200, json.dumps(estado(consulta.partition("&")[0].removeprefix("p="), consulta.endswith("&todo"))).encode("utf-8"))
        if ruta == "/api/directo" and self._autorizada(self.headers.get("X-Token")):
            self.server.visto = time.monotonic()
            return self._responder(200, json.dumps(directo()).encode("utf-8"))
        if ruta == "/api/vivo" and self._autorizada(self.headers.get("X-Token")):
            return self._en_directo()
        if ruta == "/api/sesion" and self._autorizada(self.headers.get("X-Token")):
            sesion = spotter.PILOTO.sesion(consulta.removeprefix("id=")) if consulta.removeprefix("id=").isdigit() else None
            return self._responder(200 if sesion else 404, json.dumps(sesion).encode("utf-8"))
        if ruta == "/api/tablero" and self._autorizada(self.headers.get("X-Token")):
            q = {k: v[0] for k, v in urllib.parse.parse_qs(consulta).items()}
            return self._responder(200, json.dumps(tablero.crear(**eleccion_de_tablero(**{**q, "nombre": q.get("nombre", ""), "dorsal": q.get("dorsal", ""), "paginas": q.get("paginas", "").split(","), "propias": ajustes.de_texto(q.get("propias", "[]"), [], list), "por_pagina": ajustes.de_texto(q.get("por_pagina", "{}"), {}, dict)}))[0]).encode("utf-8"))
        if ruta == "/api/caja" and self._autorizada(self.headers.get("X-Token")):
            d = spotter.CAJA.leer(consulta.removeprefix("id="))
            if d:
                d["mapa"] = spotter.PILOTO.mapas.leer(d["juego"], d["circuito"], d["juego"] in ajustes.leer_json(spotter.DATOS / "espejos.json", [], list))
            return self._responder(200 if d else 404, json.dumps(d).encode("utf-8"))
        if ruta == "/api/banco" and self._autorizada(self.headers.get("X-Token")):
            return self._responder(200, json.dumps(propiedades_de_prueba()).encode("utf-8"))
        if ruta == "/api/mapavivo" and self._autorizada(self.headers.get("X-Token")):
            m = dibujo_del_mapa()
            return self._responder(200 if m else 404, json.dumps(m).encode("utf-8"))
        if ruta == "/api/rivales" and self._autorizada(self.headers.get("X-Token")):
            return self._responder(200, json.dumps(conocidos()).encode("utf-8"))
        if ruta == "/api/circuito" and self._autorizada(self.headers.get("X-Token")):
            q = {k: v[0] for k, v in urllib.parse.parse_qs(consulta).items()}
            ficha = spotter.PILOTO.memoria.ficha(q.get("juego", ""), q.get("coche", ""), q.get("circuito", ""), spotter.PILOTO.escrito)
            if ficha:
                espejos = ajustes.leer_json(spotter.DATOS / "espejos.json", [], list)
                ficha["espejo"] = ficha["juego"] in espejos
                ficha["mapa"] = spotter.PILOTO.mapas.leer(ficha["juego"], ficha["circuito"], ficha["espejo"])
                ficha["velocidad"] = spotter.CONDUCCION.comparativa(ficha.pop("archivo"), ficha["rally"])
            return self._responder(200, json.dumps(ficha).encode("utf-8"))
        if ruta in DEL_EQUIPO and self._autorizada(self.headers.get("X-Token")):
            q = {k: v[0] for k, v in urllib.parse.parse_qs(consulta).items()}
            try:
                cuerpo = DEL_EQUIPO[ruta](q)
            except (OSError, ValueError, KeyError, struct.error) as e:
                print("Equipo:", e)
                return self._responder(400, json.dumps({"error": str(e)}).encode("utf-8"))
            return self._responder(200 if cuerpo is not None else 404, cuerpo or b"", "application/octet-stream")
        if ruta == "/idioma.js" and self._propia():
            return self._responder(200, idioma_js(), "text/javascript; charset=utf-8")
        if ruta in ESTATICOS and self._propia():
            return self._responder(200, (spotter.BASE / ruta[1:]).read_bytes(), "text/javascript; charset=utf-8")
        if ruta == "/api/tablerofoto" and self._autorizada(self.headers.get("X-Token")):
            cual = consulta.removeprefix("n=") if re.fullmatch(r"n=foto_[a-z0-9]{1,12}\.jpg", consulta) else "logo.png" if consulta == "n=logo.png" else "textura.jpg"
            foto = spotter.DATOS / "tablero" / cual
            return self._responder(200, foto.read_bytes(), "image/jpeg") if foto.is_file() else self._responder(204)
        if ruta.startswith("/letra_") and ruta[1:] in {m["archivo"] for m in tablero.LETRAS.values()} and self._propia():
            return self._responder(200, (spotter.BASE / ruta[1:]).read_bytes(), "font/ttf")
        if ruta == "/api/simple" and self._autorizada(self.headers.get("X-Token")):
            self.server.visto = time.monotonic()
            return self._responder(200, resumen_simple().encode("utf-8"), "text/plain; charset=utf-8")
        self._responder(403)

    def _en_directo(self):
        """Una línea cada vez que cambia algo, por la misma conexión: es más suave y gasta menos que preguntar sin parar."""
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        antes, voz, enviado = None, 0, 0.0
        try:
            while True:
                ahora, vivo = time.monotonic(), en_vivo()
                if vivo != antes or ahora - enviado > 1:
                    mandar = dict(vivo)
                    suena = spotter.VOZ["spotter"] or spotter.VOZ["ingeniero"]
                    if suena and suena["id"] == vivo["voz"] and "desde" in suena:
                        mandar["t"] = round(ahora - suena["desde"], 3)
                        if voz != suena["id"]:
                            voz = suena["id"]
                            mandar["sonido"] = {k: suena[k] for k in ("id", "quien", "texto", "dura", "cuadros")}
                    if antes is None or antes["aviso"] != vivo["aviso"]:
                        mandar["mensaje"] = spotter.MENSAJE["texto"] if antes is not None else ""
                    self.wfile.write(json.dumps(mandar).encode("utf-8") + b"\n")
                    self.wfile.flush()
                    antes, enviado = vivo, ahora
                time.sleep(0.04 if vivo["e"] in ("escuchando", "hablando") else 0.1)
        except OSError:
            pass  # han cerrado la ventana

    def _recibir_skin(self, largo, nombre):
        """Va directa al disco: puede pesar cientos de megas."""
        temporal = spotter.DATOS / f"skin_{secrets.token_hex(6)}.tmp"
        try:
            if not 0 < largo <= 1_000_000_000:
                self.close_connection = True
                raise ValueError("Ese archivo es demasiado grande.")
            with open(temporal, "wb") as f:
                while largo > 0 and (trozo := self.rfile.read(min(largo, 1 << 20))):
                    f.write(trozo)
                    largo -= len(trozo)
            r = SKINS.abrir(temporal, nombre)
        except (OSError, ValueError) as e:
            print("Skins:", e)
            r = {"error": str(e)}
        finally:
            temporal.unlink(missing_ok=True)
        self._responder(200, json.dumps(r).encode("utf-8"))

    def do_POST(self):
        largo = int(self.headers.get("Content-Length") or 0)
        if self.path.startswith("/api/pintura?") and self._autorizada(self.headers.get("X-Token")):
            q = {k: v[0] for k, v in urllib.parse.parse_qs(self.path.partition("?")[2]).items()}
            try:
                if largo > 4096 * 4096 * 4:
                    raise ValueError("Esa textura es demasiado grande.")
                TALLER.pintar(q["c"], q["n"], int(q["l"]), q.get("a") == "1", self.rfile.read(largo))
                return self._responder(200, b"{}")
            except (OSError, ValueError, KeyError) as e:
                print("Equipo:", e)
                self.close_connection = True
                return self._responder(200, json.dumps({"error": str(e)}).encode("utf-8"))
        if self.path.startswith("/api/pinturarally?") and self._autorizada(self.headers.get("X-Token")):
            q = {k: v[0] for k, v in urllib.parse.parse_qs(self.path.partition("?")[2]).items()}
            try:
                if largo > 4096 * 4096 * 4:
                    raise ValueError("Esa textura es demasiado grande.")
                if q["c"].startswith(skins_lmu.DELANTE):
                    hecha = SKINS.lmu.guardar(q["c"], q.get("n", ""), int(q["l"]), self.rfile.read(largo), q.get("p") == "1")
                    return self._responder(200, json.dumps({"skin": hecha}).encode("utf-8"))
                hecha = SKINS.rally.guardar(q["c"], q.get("n", ""), int(q["l"]), self.rfile.read(largo), self.headers.get("X-Icono"), q.get("p") == "1")
                return self._responder(200, json.dumps({"skin": hecha}).encode("utf-8"))
            except (OSError, ValueError, KeyError) as e:
                print("Skin sobre plantilla:", e)
                self.close_connection = True
                return self._responder(200, json.dumps({"error": str(e) if isinstance(e, ValueError) else "Windows no me deja escribir en la carpeta de skins del juego."}).encode("utf-8"))
        if self.path.startswith("/api/tableropieza?") and self._autorizada(self.headers.get("X-Token")):
            try:
                if largo > 40_000_000:
                    self.close_connection = True
                    raise ValueError("Esa pieza del dashboard no vale.")
                tablero.guardar_pieza(spotter.DATOS, urllib.parse.parse_qs(self.path.partition("?")[2]).get("n", [""])[0], self.rfile.read(largo))
                return self._responder(200, b"{}")
            except (OSError, ValueError) as e:
                return self._responder(200, json.dumps({"error": str(e)}).encode("utf-8"))
        if self.path.startswith("/api/skin?") and self._autorizada(self.headers.get("X-Token")):
            return self._recibir_skin(largo, urllib.parse.parse_qs(self.path.partition("?")[2]).get("n", [""])[0])
        try:
            datos = json.loads(self.rfile.read(min(largo, 8_000_000)) or b"{}")
        except ValueError:
            return self._responder(400)
        if self.path == "/api/tablero" and self._autorizada(self.headers.get("X-Token")) and isinstance(datos, dict):
            return self._responder(200, json.dumps(tablero.crear(**eleccion_de_tablero(**datos))[0]).encode("utf-8"))
        if self.path == "/api/adios" and self._autorizada(datos.get("t")):
            self.server.adios = time.monotonic()
            return self._responder(204)
        rutas = {"/api/ajuste": ajustar, "/api/accion": accion, "/api/clon": clonado, "/api/boton": boton,
                 "/api/piloto": recordar, "/api/ciego": a_ciegas, "/api/caja": caja_negra, "/api/skins": skins_de_otros, "/api/revision": revisar, "/api/equipo": hacer_equipo}
        if self.path not in rutas or not self._autorizada(self.headers.get("X-Token")):
            return self._responder(403)
        respuesta = None
        try:
            respuesta = rutas[self.path](datos)
        except Exception as e:
            print("No he podido:", e)
            respuesta = {"error": str(e)}
        self._responder(200, json.dumps(respuesta if isinstance(respuesta, dict) else {}).encode("utf-8"))


def abrir(url):
    """Abre la página como una ventana de aplicación con Edge o Chrome."""
    raices = [os.environ.get(v) for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    for relativa in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
        for raiz in filter(None, raices):
            exe = Path(raiz) / relativa
            if exe.exists():
                return subprocess.Popen([str(exe), f"--app={url}", f"--user-data-dir={spotter.DATOS / 'ventana'}",
                                         "--no-first-run", "--no-default-browser-check", "--disable-background-mode",
                                         "--disable-features=msEdgeFirstRunExperience", "--window-size=1240,900"])
    webbrowser.open(url)
    return None


def cerrada(servidor, proceso, ahora):
    """True cuando el usuario ya ha cerrado la ventana."""
    if servidor.visto is None:
        return False
    sin_noticias = ahora - servidor.visto
    if servidor.adios and ahora - servidor.adios > 5:
        return True
    if proceso is not None and proceso.poll() is not None and sin_noticias > 5:
        return True
    # Minimizada, la página puede llegar a preguntar solo una vez por minuto.
    return sin_noticias > 600


def motor():
    for intento in range(3):
        try:
            oido, boca = spotter.cargar_modelos()
            break
        except Exception:
            # Casi siempre es la descarga de la primera vez, sin Internet.
            print("No he podido cargar la voz o el reconocimiento." + (" Lo intento otra vez en 20 segundos." if intento < 2 else ""), traceback.format_exc())
            time.sleep(20)
    else:
        print("HA FALLADO. Cuéntalo en la pestaña Revisión, con el informe técnico marcado.")
        return
    try:
        spotter.escuchar(oido, boca)
    except Exception:
        print("HA FALLADO. Cuéntalo en la pestaña Revisión, con el informe técnico marcado.\n" + traceback.format_exc())


def al_dia():
    """Versiones nuevas. Lo del plugin se mira una vez: solo cambia al instalar."""
    PLUGIN["viejo"] = bool(PADRE) and ACTUALIZADOR.plugin_viejo()
    PLUGIN["error"] = ajustes.leer(spotter.DATOS / "plugin_error.txt").lstrip("\ufeff") if PLUGIN["viejo"] else ""
    threading.Thread(target=ACTUALIZADOR.vigilar, args=(spotter.LECTOR.jugando,), daemon=True).start()
    threading.Thread(target=spotter.CLIPS.vigilar, args=(lambda: spotter.LECTOR.jugando() and not spotter.LECTOR.banco,), daemon=True).start()


def apuntar_todo():
    """Lo que se escriba va a la pantalla y al disco, incluidos los fallos que cierran el programa de golpe."""
    global _grave
    sys.stdout = sys.stderr = REGISTRO
    print(f"--- Spotter IA {informe.NOMBRE}, arrancando ---")
    _grave = open(spotter.DATOS / "fallo_grave.txt", "w", encoding="utf-8")
    faulthandler.enable(_grave)


def ya_abierto():
    if sys.platform != "win32":
        return False
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    cerrojo = kernel.CreateMutexW(None, False, "SpotterIA")
    if ctypes.get_last_error() != 183:
        return False
    kernel.CloseHandle(ctypes.c_void_p(cerrojo))
    return True


def esperar_al_padre(pid):
    """Vuelve cuando SimHub se cierra."""
    if sys.platform == "win32":
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        proceso = kernel.OpenProcess(0x00100000, False, pid)
        if proceso:
            kernel.WaitForSingleObject(ctypes.c_void_p(proceso), 0xFFFFFFFF)
        return
    while True:
        try:
            os.kill(pid, 0)
        except OSError:
            return
        time.sleep(0.5)


def main_en_simhub():
    limite = time.monotonic() + 20
    while ya_abierto():
        # Al reiniciar SimHub, el motor anterior tarda un momento en apagarse.
        if time.monotonic() > limite:
            raise RuntimeError("El spotter ya está abierto en otra ventana. Ciérrala y reinicia SimHub.")
        time.sleep(0.5)
    servidor = Servidor()
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    apuntar_todo()
    threading.Thread(target=motor, daemon=True).start()
    al_dia()
    FICHA.write_text(f"{servidor.server_port} {TOKEN}", encoding="ascii")
    esperar_al_padre(PADRE)


def main():
    if ya_abierto():
        ctypes.windll.user32.MessageBoxW(None, "El programa ya está abierto.", "Spotter con IA", 0x40)
        return
    servidor = Servidor()
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    apuntar_todo()
    threading.Thread(target=motor, daemon=True).start()
    al_dia()
    proceso = abrir(servidor.url)
    while not cerrada(servidor, proceso, time.monotonic()):
        time.sleep(1)
    os._exit(0)


if __name__ == "__main__":
    if PADRE:
        try:
            main_en_simhub()
        except Exception as e:
            (spotter.DATOS / "motor_error.txt").write_text(f"{e}\n\n{traceback.format_exc()}", encoding="utf-8")
        os._exit(0)
    main()
