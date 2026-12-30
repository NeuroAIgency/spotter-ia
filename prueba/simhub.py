import http.client
import percance
import ruta
import json
import math
import threading
import time
import traceback

import clima
import lmu
import tramo

PUERTO = 8888
DATOS = "/api/GetGamedata"
CLASIFICACION = "/api/GetLeaderboarddata"
CONSUMO = "/api/GetProperty/DataCorePlugin.Computed.Fuel_LitersPerLap"
# Dónde guarda cada juego el giro del volante dentro de sus datos en bruto.
VOLANTE = {"assettocorsa": "Physics.SteerAngle", "assettocorsarally": "Physics.SteerAngle", "iracing": "Telemetry.SteeringWheelAngle", "automobilista2": "mUnfilteredSteering",
           "rrre": "SteerInputRaw", "rfactor2": "CurrentPlayerTelemetry.mUnfilteredSteering", "lmu": ("PlayerNativeTelemetry.mUnfilteredSteering", "CurrentPlayerTelemetry.mUnfilteredSteering")}   # varios: el primero que conteste
# Dónde guarda cada juego las sanciones. Si no lo da, no se dice nada: solo se cantan las que el juego confirma.
DATOS_DE_SANCION = {
    "rrre": {"drive": "Penalties.DriveThrough", "stop": "Penalties.StopAndGo", "tiempo": "Penalties.TimeDeduction", "frenar": "Penalties.SlowDown", "avisos": "CutTrackWarnings"},
    "raceroom": {"drive": "Penalties.DriveThrough", "stop": "Penalties.StopAndGo", "tiempo": "Penalties.TimeDeduction", "frenar": "Penalties.SlowDown", "avisos": "CutTrackWarnings"},
    "lmu": {"pendientes": ("PlayerNativeScoring.mNumPenalties", "CurrentPlayer.mNumPenalties")}, "rfactor2": {"pendientes": "CurrentPlayer.mNumPenalties"}, "assettocorsa": {"segundos": "Graphics.PenaltyTime"},
}
RUEDAS = {"FrontLeft": "delantera_izquierda", "FrontRight": "delantera_derecha",
          "RearLeft": "trasera_izquierda", "RearRight": "trasera_derecha"}


def segundos(texto):
    """SimHub manda los tiempos como [d.]hh:mm:ss[.fff]."""
    if not texto:
        return 0.0
    signo = -1 if texto.startswith("-") else 1
    h, m, s = texto.lstrip("-").split(":")
    dias, _, h = h.rpartition(".")
    return signo * (int(dias or 0) * 86400 + int(h) * 3600 + int(m) * 60 + float(s))


def tiempo_de(s):
    milesimas = round(s * 1000)
    return f"{milesimas // 60000}:{milesimas % 60000 / 1000:06.3f}" if milesimas > 0 else None


def tiempo_vuelta(texto):
    return tiempo_de(segundos(texto))


def hablado(s):
    return f"{int(s // 60)} {int(s % 60):02d} con {int(s * 10 % 10)}"


def duracion(s):
    return f"{int(s // 3600)} h {int(s % 3600 // 60)} min" if s >= 3600 else f"{int(s // 60)} min {int(s % 60)} s"


def sin_vacios(d):
    return {k: v for k, v in d.items() if v not in (None, "", {}, [])}


class Lector:
    def __init__(self, puerto=PUERTO):
        self.puerto = puerto
        self.datos = None
        self.rivales = []
        self.consumo = None
        self.giro = None
        self.sanciones, self._sanciones_en = {}, 0.0
        self.clima = clima.Clima()   # si llueve y cómo está la pista
        self.mas = lmu.Mas()   # lo que solo da Le Mans Ultimate
        self._sitio = {}       # de los datos que cambian de sitio según la versión de SimHub, dónde estaba
        self.posicion = 0.0  # tal como la da el juego, sin alinear con el contador
        self._cruce, self._contadas = None, None
        self._otros_en = 0.0
        self.estado = "buscando SimHub..."
        self._sesion = None
        self._total_inicial = 0
        self._por_tiempo = False
        self._raro = ""
        self.modos = {}  # {juego: "rally" o "circuito"}: lo que ha corregido el piloto
        self.tramo = tramo.Tramo()
        self.banco = None   # con el modo de prueba, de aquí salen los datos en vez de SimHub
        self.cuenta_atras = None   # segundos hasta la salida del tramo, en los juegos que lo dan
        self.completar = None   # quien pone lo que SimHub no da de algún juego
        self.limpiar = None   # quien tapa los datos imposibles antes de usarlos

    def arrancar(self, al_recibir):
        threading.Thread(target=self._bucle, args=(al_recibir,), daemon=True).start()

    def _bucle(self, al_recibir):
        conexion = None
        while True:
            try:
                if self.banco:
                    self._del_banco(al_recibir)
                    time.sleep(0.05)
                    continue
                if conexion is None:
                    conexion = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=2)
                empieza = time.monotonic()
                conexion.request("GET", DATOS)
                self.recibir(json.loads(conexion.getresponse().read()))
                # SimHub 9.13 y siguientes lo dan igual en todos los juegos. Con uno más viejo, se busca en los datos de cada uno.
                comun = (self.datos.get("NewData") or {}).get("SteeringInput") if self.jugando() else None
                volante = None if comun is not None else VOLANTE.get((self.datos.get("GameName") or "").lower()) if self.jugando() else None
                if volante:
                    giro = self._en_bruto(conexion, volante)
                    self.giro = giro if isinstance(giro, (int, float)) else None
                else:
                    self.giro = comun if isinstance(comun, (int, float)) and not isinstance(comun, bool) else None
                atras = ruta.CUENTA_ATRAS.get((self.datos.get("GameName") or "").lower()) if self.jugando() and self.rally and self.tramo.fase == "espera" else None
                self.cuenta_atras = None
                if atras:
                    conexion.request("GET", "/api/GetProperty/DataCorePlugin.GameRawData." + atras)
                    cuerpo = conexion.getresponse().read()
                    try:
                        queda = json.loads(cuerpo)
                        self.cuenta_atras = float(queda) if isinstance(queda, (int, float)) and not isinstance(queda, bool) else None
                    except ValueError:
                        pass
                de = DATOS_DE_SANCION.get((self.datos.get("GameName") or "").lower()) if self.jugando() else None
                if de and time.monotonic() - self._sanciones_en >= 1:
                    self._sanciones_en, self.sanciones = time.monotonic(), {}
                    for nombre, donde in de.items():
                        valor = self._en_bruto(conexion, donde)
                        if valor is not None:   # ese juego, o esa versión, no lo da
                            self.sanciones[nombre] = valor
                if self.jugando():
                    toca = None if self.mas.leer(self.datos.get("GameName")) else self.mas.siguiente(self.datos.get("GameName"))
                    if toca:
                        self.mas.recibir(toca[0], self._en_bruto(conexion, toca[1]))
                    self.mas.seguir(self.datos)
                toca = self.clima.siguiente(self.datos.get("GameName")) if self.jugando() else None
                if toca:
                    self.clima.recibir(self.datos.get("GameName"), toca[0], self._en_bruto(conexion, toca[1]))
                if self.jugando() and time.monotonic() - self._otros_en >= 0.5:
                    self.actualizar_rivales()
                al_recibir(self)
                # Veinte lecturas por segundo contando lo que tarda cada una: un golpe o un salto duran un instante.
                time.sleep(max(0.01, 0.05 - (time.monotonic() - empieza)) if self.jugando() else 0.5)
            except (OSError, http.client.HTTPException, ValueError):
                if conexion:
                    conexion.close()
                conexion, self.datos = None, None
                self.estado = "no encuentro SimHub. Ábrelo y déjalo abierto."
                time.sleep(2)
            except Exception as e:
                # Un dato con una forma inesperada no debe dejar al spotter ciego el resto de la carrera.
                if repr(e) != self._raro:
                    self._raro = repr(e)
                    print("Dato inesperado del juego:", self._raro, traceback.format_exc()[-600:])
                time.sleep(0.2)

    def _del_banco(self, al_recibir):
        datos, coches, self.giro, self.sanciones, consumo = self.banco.leer()
        self.cuenta_atras = None
        self.recibir(datos)   # al cambiar de sesión vacía los rivales: se ponen después
        self.rivales, self.consumo = coches, consumo
        al_recibir(self)

    def recibir(self, datos):
        if self.completar:
            self.completar(datos, time.monotonic())
        if self.limpiar:
            self.limpiar(datos, time.monotonic())
        self.datos = datos
        if not self.jugando():
            self.tramo.apagar()
            self.estado = "SimHub conectado, esperando a que salgas a pista."
            return
        self.estado = f"leyendo {datos.get('GameName')}"
        n, juego = datos["NewData"], datos.get("GameName") or ""
        if tramo.es_rally(juego, n.get("TotalLaps"), self.modos.get(juego)):
            self.estado += ", modo rally"
            self.posicion, self._cruce, self._contadas = n.get("TrackPositionPercent") or 0.0, None, None
            self.tramo.recibir(datos, segundos(n.get("CurrentLapTime")), segundos(n.get("LastLapTime")), time.monotonic(), not tramo.es_rally(juego, 0))
        else:
            self.tramo.apagar()
            self._alinear(n)
        if datos.get("SessionId") != self._sesion:
            self._sesion, self._total_inicial = datos.get("SessionId"), datos["NewData"].get("TotalLaps", 0)
            self._por_tiempo = False
            self.rivales, self.consumo = [], None
        elif datos["NewData"].get("TotalLaps", 0) != self._total_inicial:
            # iRacing, en carreras por tiempo, da como total las vueltas ya hechas, que van subiendo.
            self._por_tiempo = True

    def _alinear(self, n):
        """El contador de vueltas y la posición no cambian a la vez al cruzar la meta. Sin esto, durante ese rato
        parece que falta o sobra una vuelta entera."""
        antes, self.posicion = self.posicion, n.get("TrackPositionPercent") or 0.0
        contadas, self._contadas = self._contadas, n.get("CompletedLaps", 0)
        cruza, cuenta = antes > 0.9 and self.posicion < 0.1, contadas is not None and self._contadas > contadas
        if cruza and not cuenta and self._cruce != "falta cruzar":
            self._cruce = "falta contar"
        elif cuenta and not cruza and self.posicion > 0.9:
            self._cruce = "falta cruzar"
        elif self._cruce == "falta contar" and (cuenta or self.posicion > 0.1) or self._cruce == "falta cruzar" and self.posicion < 0.9:
            self._cruce = None
        if self._cruce:
            n["TrackPositionPercent"] = 0.9999 if self._cruce == "falta contar" else 0.0

    @property
    def rally(self):
        return self.tramo.activo

    def cambiar_modo(self):
        """El piloto dice que no es lo que he detectado. Si vuelve a lo automático, no hace falta recordarlo."""
        juego, nuevo = self.datos.get("GameName") or "", "circuito" if self.rally else "rally"
        self.modos.pop(juego, None)
        if tramo.es_rally(juego, self.datos["NewData"].get("TotalLaps")) != (nuevo == "rally"):
            self.modos[juego] = nuevo

    def jugando(self):
        d = self.datos
        return bool(d and d.get("GameRunning") and d.get("NewData"))

    def _pedir(self, ruta):
        conexion = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=2)
        try:
            conexion.request("GET", ruta)
            cuerpo = conexion.getresponse().read()
            return json.loads(cuerpo) if cuerpo else None
        except (OSError, http.client.HTTPException, ValueError):
            return None
        finally:
            conexion.close()

    def _en_bruto(self, conexion, donde):
        """Un dato de los que da el juego sin que SimHub lo toque. donde: su sitio, o varios si depende de la versión de SimHub."""
        sitios = (donde,) if isinstance(donde, str) else (self._sitio[donde],) if donde in self._sitio else donde
        for sitio in sitios:
            conexion.request("GET", "/api/GetProperty/DataCorePlugin.GameRawData." + sitio)
            cuerpo = conexion.getresponse().read()
            try:
                valor = json.loads(cuerpo)
            except ValueError:
                continue
            if valor is not None:
                if len(sitios) > 1:
                    self._sitio[donde] = sitio
                return valor
        return None

    def actualizar_rivales(self):
        """La clasificación y el consumo pesan más y cambian despacio: se piden aparte."""
        self._otros_en = time.monotonic()
        self.rivales = (self._pedir(CLASIFICACION) or {}).get("Opponents") or []
        consumo = self._pedir(CONSUMO)
        self.consumo = consumo if isinstance(consumo, (int, float)) and consumo > 0 else None

    def vecinos(self):
        """Yo y los coches que van físicamente justo delante y justo detrás."""
        yo = next((o for o in self.rivales if o.get("IsPlayer")), None)
        en_pista = [o for o in self.rivales if not o.get("IsPlayer") and o.get("IsConnected", True)
                    and o.get("RelativeDistanceToPlayer") is not None and not o.get("IsCarInPitLane")
                    and not o.get("IsCarInPit") and not o.get("IsCarInGarage")]
        # En SimHub la distancia es negativa si el rival va por delante.
        delante = max((o for o in en_pista if o["RelativeDistanceToPlayer"] <= 0),
                      key=lambda o: o["RelativeDistanceToPlayer"], default=None)
        detras = min((o for o in en_pista if o["RelativeDistanceToPlayer"] > 0),
                     key=lambda o: o["RelativeDistanceToPlayer"], default=None)
        return yo, delante, detras

    def rival_en_puesto(self, puesto):
        return next((o for o in self.rivales if o.get("Position") == puesto and not o.get("IsPlayer")), None)

    def distancia_restante(self):
        """Vueltas que quedan hasta la meta, con decimales, o None si no se sabe."""
        n = self.datos["NewData"]
        hecho = n.get("TrackPositionPercent") or 0.0
        total = n.get("TotalLaps", 0)
        queda = segundos(n.get("SessionTimeLeft"))
        if total > 1 and not self._por_tiempo:
            quedan = n.get("RemainingLaps", 0)
            if quedan <= 1 and queda > 300 and "iracing" in (self.datos.get("GameName") or "").lower():
                return None
            return max(0.0, quedan - hecho)
        mejor, ultima = segundos(n.get("BestLapTime")), segundos(n.get("LastLapTime"))
        ritmo = ultima if ultima > 0 and (mejor <= 0 or ultima < mejor * 1.1) else mejor
        if queda <= 0 or queda > 172800 or ritmo <= 0:
            return None
        esta = 1 - hecho
        return esta + math.ceil(max(0.0, queda - esta * ritmo) / ritmo)

    def resumen(self):
        if not self.jugando():
            return {"estado": "No hay datos del juego: " + self.estado}
        g, n = self.datos, self.datos["NewData"]
        if self.rally:
            return self._resumen_del_tramo(g, n)
        carrera = "race" in (n.get("SessionTypeName") or "").lower()
        distancia = self.distancia_restante() if carrera else None
        queda = segundos(n.get("SessionTimeLeft"))
        r = {
            "juego": g.get("GameName"),
            "sesion": n.get("SessionTypeName"),
            "circuito": n.get("TrackName"),
            "coche": n.get("CarModel"),
            "posicion": n.get("Position") or None,
            "vuelta_actual": n.get("CurrentLap"),
            "vueltas_hasta_el_final": math.ceil(distancia) if distancia is not None else None,
            "tiempo_restante_de_sesion": duracion(queda) if 0 < queda < 172800 else None,
            "ultima_vuelta": tiempo_vuelta(n.get("LastLapTime")),
            "mejor_vuelta": tiempo_vuelta(n.get("BestLapTime")),
            "en_boxes": bool(n.get("IsInPitLane") or n.get("IsInPit")),
            "bandera": n.get("Flag_Name"),
            "temperatura_aire": round(n.get("AirTemperature") or 0) or None,
            "temperatura_pista": round(n.get("RoadTemperature") or 0) or None,
            "tiempo_que_hace": self.clima.para_la_ia(n),
            "combustible": self._combustible(n, distancia),
            "energia_virtual": self.mas.resumen() if lmu.es(g.get("GameName")) else None,
            "solo_en_le_mans_ultimate": self.mas.para_la_ia(n.get("SessionTypeName")) if lmu.es(g.get("GameName")) else None,
            "neumaticos": self._neumaticos(g, n),
            "danos": self._danos(g, n),
        }
        r.update(self._rivales(carrera))
        return sin_vacios(r)

    def _resumen_del_tramo(self, g, n):
        t = self.tramo
        km = lambda metros: round(metros / 1000, 1) or None
        neumaticos = self._neumaticos(g, n)
        return sin_vacios({
            "modo": "rally", "juego": g.get("GameName"), "tramo": t.nombre, "coche": t.clave[1],
            "como_va": {"espera": "esperando la salida", "marcha": "corriendo el tramo", "meta": "tramo acabado"}[t.fase],
            "longitud_km": km(t.largo), "km_hechos": km(t.metros) if t.fase == "marcha" else None, "km_que_quedan": km(t.queda or 0) if t.fase == "marcha" else None,
            "tiempo_que_lleva": tiempo_de(t.tiempo) if t.fase == "marcha" else None, "tiempo_del_tramo": tiempo_de(t.final) if t.fase == "meta" else None,
            "frente_a_su_mejor_tiempo": tramo.en_palabras(t.diferencia) if t.diferencia is not None else None,
            "veces_recolocado_en_la_pista": t.recolocado or None,
            "sin_datos": "este juego no da el tiempo ni la distancia del tramo" if t.sin_datos else None,
            "combustible_que_queda": round(n.get("Fuel") or 0, 1) or None, "temperatura_aire": round(n.get("AirTemperature") or 0) or None, "tiempo_que_hace": self.clima.para_la_ia(n),
            "neumaticos": neumaticos if any(isinstance(r, dict) for r in neumaticos.values()) else None, "danos": self._danos(g, n)})

    def _combustible(self, n, distancia):
        unidad = {"Liters": "litros"}.get(n.get("FuelUnit"), n.get("FuelUnit") or "litros")
        hay, consumo = n.get("Fuel") or 0, self.consumo
        c = {"unidad": unidad, "queda": round(hay, 1)}
        if consumo:
            c["consumo_por_vuelta"] = round(consumo, 2)
            c["vueltas_que_puedes_dar"] = round(hay / consumo, 1)
            if distancia:
                falta = distancia * consumo - hay
                c["llegas_al_final"] = falta <= 0
                c["te_sobra" if falta <= 0 else "te_falta"] = round(abs(falta), 1)
                c["consumo_maximo_para_llegar"] = round(hay / distancia, 2)
        else:
            c["nota"] = "consumo aún sin calcular, hacen falta un par de vueltas"
        return c

    def _neumaticos(self, g, n):
        ruedas = {}
        for clave, nombre in RUEDAS.items():
            goma = n.get("TyreWear" + clave) or 0
            ruedas[nombre] = sin_vacios({
                "goma_restante_por_ciento": round(goma) if goma > 0 else None,
                "temperatura": round(n.get("TyreTemperature" + clave) or 0) or None,
                "presion": round(n.get("TyrePressure" + clave) or 0, 1) or None,
            })
        ruedas = sin_vacios(ruedas)
        if ruedas and "racing" in (g.get("GameName") or "").lower():
            ruedas["nota"] = "en iRacing el desgaste solo se actualiza al parar en boxes"
        return ruedas

    def _danos(self, g, n):
        juego, d = (g.get("GameName") or "").lower(), [n.get(f"CarDamage{i}") or 0 for i in range(1, 6)]
        if juego == "assettocorsa":
            zonas = dict(zip(("delante", "detras", "izquierda", "derecha", "centro"), d))
        elif juego == "automobilista2":
            zonas = dict(zip(("motor", "aerodinamica", "frenos", "suspension"), d))
        elif juego == "rrre":
            # RaceRoom da 1 = intacto y -1 = no disponible.
            zonas = {z: (1 - v) * 100 for z, v in zip(("aerodinamica", "motor", "transmision"), d) if v >= 0}
        elif lmu.es(juego):
            return self.mas.danos()
        else:
            return "este juego no informa de los daños"
        tocadas = {z: round(v) for z, v in zonas.items() if v >= 1}
        if tocadas and juego == "assettocorsa":
            tocadas["nota"] = "escala propia del juego, no es un porcentaje: más número, más golpe"
        return tocadas or "ninguno"

    def _rivales(self, carrera):
        lista = self.rivales
        yo, delante, detras = self.vecinos()
        otros = [o for o in lista if not o.get("IsPlayer") and o.get("IsConnected", True)]
        if not yo or not otros:
            return {"rivales": "sin datos de rivales"}

        def ficha(o):
            pista, total = o.get("RelativeGapToPlayer"), o.get("GaptoPlayer")
            f = {"posicion": o.get("Position") or None, "piloto": o.get("Name"), "coche": o.get("CarName"),
                 "ultima_vuelta": tiempo_vuelta(o.get("LastLapTime")), "mejor_vuelta": tiempo_vuelta(o.get("BestLapTime")),
                 "en_boxes": o.get("IsCarInPitLane") or o.get("IsCarInPit") or None, "paradas": o.get("PitCount")}
            if o.get("CarClass") and o.get("CarClass") != yo.get("CarClass"):
                f["otra_clase"] = o["CarClass"]
            if carrera and total is not None:
                f["segundos_en_carrera"] = round(abs(total), 1)
            if pista is not None:
                f["segundos_en_pista"] = round(abs(pista), 1)
            a, b = o.get("CurrentLapHighPrecision"), yo.get("CurrentLapHighPrecision")
            if carrera and a is not None and b is not None and abs(a - b) >= 1:
                f["vueltas_de_diferencia"] = f"{int(abs(a - b))} {'por delante' if a > b else 'por detrás'}"
            return sin_vacios(f)

        puesto = yo.get("Position") or 0
        por_puesto = {o.get("Position"): o for o in otros if o.get("Position")}
        r = {"mi_posicion_en_mi_clase": yo.get("PositionInClass") or None if any(
                o.get("CarClass") != yo.get("CarClass") for o in otros) else None,
             "total_de_coches": len(otros) + 1}
        if puesto:
            r["un_puesto_por_delante"] = ficha(por_puesto[puesto - 1]) if puesto - 1 in por_puesto else None
            r["un_puesto_por_detras"] = ficha(por_puesto[puesto + 1]) if puesto + 1 in por_puesto else None
        r["coche_fisicamente_delante_en_pista"] = ficha(delante) if delante else None
        r["coche_fisicamente_detras_en_pista"] = ficha(detras) if detras else None
        r["clasificacion"] = [f"{o['Position']}. {o.get('Name')}" + (" (yo)" if o.get("IsPlayer") else "")
                              for o in sorted(lista, key=lambda o: o.get("Position") or 999) if o.get("Position")][:40]
        return r


IZQUIERDA, DERECHA = "Coche a la izquierda", "Coche a la derecha"
AMBOS, LIBRE = "Coches a los dos lados", "Libre"
AZUL, AMARILLA = "Bandera azul", "Bandera amarilla"
GASOLINA = "Te queda gasolina para dos vueltas"
SIGUE = {IZQUIERDA: "Sigue a la izquierda", DERECHA: "Sigue a la derecha", AMBOS: "Siguen a los dos lados"}
NEGRA, REPARAR, DESPEJADA = "Bandera negra", "Bandera de reparación, entra a boxes", "Pista despejada"
QUITA_LIMITADOR, FRENA_BOXES = "Quita el limitador", "Vas rápido en boxes"
FRASES = (IZQUIERDA, DERECHA, AMBOS, LIBRE, *SIGUE.values(), AZUL, AMARILLA, DESPEJADA, NEGRA, REPARAR, GASOLINA, QUITA_LIMITADOR, FRENA_BOXES, percance.ESPERA_COCHE, percance.VIA_LIBRE)
RECORDAR_LADO = 5  # segundos con un coche al lado antes de recordarlo


class Avisador:
    """Decide qué avisar al instante, sin IA."""

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.dicho = self.visto = None
        self.desde = self.dicho_en = 0.0
        self.amarilla_hasta = None
        self.pasando = {}
        self.ultima = {}
        self.banderas = {}
        self.gasolina = False

    def _cada(self, frase, ahora, espera):
        if ahora - self.ultima.get(frase, -99) <= espera:
            return False
        self.ultima[frase] = ahora
        return True

    def _aguanta(self, que, pasa, ahora, segundos):
        """Verdadero cuando lleva ese rato pasando: un dato suelto no cuenta."""
        if not pasa:
            self.pasando.pop(que, None)
            return False
        return ahora - self.pasando.setdefault(que, ahora) >= segundos

    def decidir(self, lector, ahora):
        g = lector.datos
        if not lector.jugando() or g.get("GameInMenu") or g.get("GamePaused") or g.get("GameReplay"):
            self.reiniciar()
            return None
        if lector.rally:
            return None  # se corre solo: ni coches a los lados, ni banderas, ni boxes
        n = g["NewData"]
        if n.get("IsInPitLane") or n.get("IsInPit"):
            self.dicho = self.visto = self.amarilla_hasta = None
            tope = n.get("PitLimiterSpeedMs") or 0
            corre = n.get("IsInPitLane") and not n.get("PitLimiterOn") and tope > 5 and (n.get("SpeedKmh") or 0) / 3.6 > tope + 1.5
            return FRENA_BOXES if self._aguanta("rapido", corre, ahora, 0.4) and self._cada(FRENA_BOXES, ahora, 6) else None

        izq, der = (n.get("SpotterCarLeft") or 0) > 0, (n.get("SpotterCarRight") or 0) > 0
        lado = AMBOS if izq and der else IZQUIERDA if izq else DERECHA if der else None
        if lado != self.visto:
            self.visto, self.desde = lado, ahora
        # Para decir "libre" se espera más: un parpadeo del dato no debe dar vía libre.
        if lado != self.dicho and ahora - self.desde >= (0.05 if lado else 0.6):
            self.dicho, self.dicho_en = lado, ahora
            return lado or LIBRE
        if lado and lado == self.dicho and ahora - self.dicho_en >= RECORDAR_LADO:
            self.dicho_en = ahora
            return SIGUE[lado]

        for clave, frase in (("Flag_Black", NEGRA), ("Flag_Orange", REPARAR), ("Flag_Yellow", AMARILLA), ("Flag_Blue", AZUL)):
            puesta, antes = bool(n.get(clave)), self.banderas.get(clave, False)
            self.banderas[clave] = puesta
            if puesta and not antes and self._cada(frase, ahora, 15):
                if frase == AMARILLA:
                    self.amarilla_hasta = ahora
                return frase
        if n.get("Flag_Yellow") and self.amarilla_hasta is not None:
            self.amarilla_hasta = ahora
        elif self.amarilla_hasta is not None and ahora - self.amarilla_hasta > 2:
            self.amarilla_hasta = None
            self.ultima.pop(AMARILLA, None)  # si vuelve a salir, hay que decirlo
            return DESPEJADA
        if self._aguanta("limitador", bool(n.get("PitLimiterOn")) and (n.get("Throttle") or 0) > 60, ahora, 1.5) and self._cada(QUITA_LIMITADOR, ahora, 10):
            return QUITA_LIMITADOR

        vueltas = n.get("CarSettings_FuelAlertFuelRemainingLaps") or 0
        if vueltas > 3:
            self.gasolina = False
        elif 0 < vueltas <= 2 and not self.gasolina and "race" in (n.get("SessionTypeName") or "").lower():
            restante = lector.distancia_restante()
            if restante is None or restante > vueltas:
                self.gasolina = True
                return GASOLINA
        return None
