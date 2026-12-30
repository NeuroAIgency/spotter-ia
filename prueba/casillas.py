"""Los widgets del dashboard: los que se ponen a mano en las páginas propias.

Una página propia es una rejilla de 12 por 6 casillas, por encima de la radio. Cada widget sabe dibujarse en el hueco que le den.
La lista la lee también la pantalla del programa, que es donde se colocan."""
import re

import idioma
from tablero import ALTO, ANCHO, AVANCE, AZUL, CAJA, CARRIL, CLARO, FONDO, J, C, P, ROJO, RELOJ, RUEDAS, S, SUAVE, VERDE, _mueve, _tiempo, con_estilo, estilo_de_caja

COLUMNAS, FILAS, HUECO, IZQ, TECHO = 12, 6, 8, 12, 24
CASILLA_X, CASILLA_Y = (ANCHO - 2 * IZQ + HUECO) / COLUMNAS, (380 + HUECO) / FILAS
CASILLA_Y_SOLA = (ALTO - TECHO - 12 + HUECO) / FILAS   # sin la franja de la radio, las casillas son más altas
MAX_PAGINAS, MAX_WIDGETS = 8, 24
UNA_PAGINA = re.compile(r"m[0-9a-z]{1,8}")
GRUPOS = {"carrera": "Carrera", "tiempos": "Tiempos", "coche": "Coche", "ruedas": "Ruedas", "rivales": "Rivales", "ingeniero": "Ingeniero", "botones": "Botones", "lmu": "Le Mans Ultimate", "adorno": "Adorno"}
WIDGETS = {}


def sitio(x, y, w, h, con_radio=True):
    """De casillas a puntos."""
    cy = CASILLA_Y if con_radio else CASILLA_Y_SOLA
    return round(IZQ + x * CASILLA_X, 1), round(TECHO + y * cy, 1), round(w * CASILLA_X - HUECO, 1), round(h * cy - HUECO, 1)


def widget(ident, grupo, nombre, w, h, minimo=(1, 1)):
    def apuntar(dibuja):
        WIDGETS[ident] = {"grupo": grupo, "nombre": nombre, "w": w, "h": h, "min": minimo, "dibuja": dibuja}
        return dibuja
    return apuntar


def _letra(texto, w, h, tope=150):
    """La letra más grande que cabe: una cifra ancha mide seis décimas de su alto."""
    return round(max(11, min(tope, h * .80, w / (max(1, len(str(texto))) * .60))), 1)


def _rotulo(h, x, y, w, titulo, tope, lado=0):
    """El título de una caja, más pequeño si en ese idioma no cabe. Devuelve su letra."""
    texto = idioma.t(titulo).upper()
    if h.en_el_borde(y):
        h.muesca(texto)
        return 0
    t = round(max(8, min(tope, w / (len(texto) * .66))), 1)
    h.texto(x, y, w, tope + 6, texto, t, SUAVE, lado)
    return tope


def _valor(h, x, y, w, alto, titulo, ejemplo, formula, color=CLARO, tinta=None):
    """La caja de siempre: el título arriba y el dato llenando lo que queda."""
    h.rect(x, y, w, alto)
    arriba = _rotulo(h, x + 6, y + 4, w - 12, titulo, 11 if alto < 60 else 13 if alto < 130 else 15, 1) + 9
    h.texto(x + 4, y + arriba, w - 8, alto - arriba - 5, ejemplo, _letra(ejemplo, w - 16, alto - arriba - 5), color, 1, formula, True, tinta=tinta)


def dato(ident, grupo, nombre, ejemplo, formula, w=2, h=1, color=None, tinta=None, titulo=None):
    def dibuja(hoja, x, y, an, al):
        _valor(hoja, x, y, an, al, titulo or nombre, ejemplo, formula(hoja) if callable(formula) else formula, hoja.acento if color == "acento" else color or CLARO, tinta(hoja) if callable(tinta) else tinta)
    WIDGETS[ident] = {"grupo": grupo, "nombre": nombre, "w": w, "h": h, "min": (1, 1), "dibuja": dibuja}


def barra(ident, grupo, nombre, valor, formula, color, w=4, h=1, tope=100, tope_formula=None):
    def dibuja(hoja, x, y, an, al):
        hoja.rect(x, y, an, al)
        baja = 26 if _rotulo(hoja, x + 10, y + 5, an - 20, nombre, 12) else 14
        alto = max(8, min(60, al - baja - 10))
        hoja.barra(x + 10, y + baja + (al - baja - 8 - alto) / 2, an - 20, alto, valor, formula, hoja.acento if color == "acento" else color, tope, tope_formula)
    WIDGETS[ident] = {"grupo": grupo, "nombre": nombre, "w": w, "h": h, "min": (2, 1), "dibuja": dibuja}


def n(dato, forma="0", fin="", siempre=False):
    """Un número del juego, o un guion si no lo da."""
    v = f"isnull({dato},0)"
    f = f"format({v},'{forma}')" + (f"+'{fin}'" if fin else "")
    return f if siempre else f"if({v}>0,{f},'-')"


# --- carrera -------------------------------------------------------------------------------------
_total, _vuelta, _quedan = J % "TotalLaps", J % "CurrentLap", f"isnull({C % 'Fuel_RemainingLaps'},0)"
dato("puesto", "carrera", "Puesto", "P4", "if(isnull({0},0)>0,'P'+format({0},'0'),'-')".format(J % "Position"), 2, 2, "acento")
dato("puesto_clase", "carrera", "Puesto en tu clase", "P2", "if(isnull({0},0)>0,'P'+format(isnull({0},0),'0'),'-')".format("driverclassposition(getplayerleaderboardposition())"), 2, 2, "acento")
dato("vuelta", "carrera", "Vuelta", "7/20", f"if(isnull({_total},0)>1,format({_vuelta},'0')+'/'+format({_total},'0'),isnull({_vuelta},'-'))", 2, 2)
dato("vueltas_quedan", "carrera", "Vueltas que quedan", "13", n(J % "RemainingLaps"))
dato("tiempo_queda", "carrera", "Tiempo que queda", "24:10", f"if(timespantoseconds(isnull({J % 'SessionTimeLeft'},secondstotimespan(0)))>0,format({J % 'SessionTimeLeft'},if(timespantoseconds({J % 'SessionTimeLeft'})>=3600,'h\\\\:mm\\\\:ss','mm\\\\:ss')),'-')")
dato("coches", "carrera", "Coches", "22", n(J % "OpponentsCount"))
dato("hora", "carrera", "Hora", "21:45", "format([DataCorePlugin.CurrentDateTime],'HH:mm')")
dato("velocidad", "carrera", "Velocidad", "187", f"format(isnull({J % 'SpeedLocal'},0),'0')", 3, 2)
dato("marcha", "carrera", "Marcha", "4", f"isnull({J % 'Gear'},'N')", 3, 4)
dato("rpm", "carrera", "Revoluciones", "6850", n(J % "Rpms"), 3, 1)
dato("velocidad_max", "carrera", "Velocidad máxima", "263", n(J % "MaxSpeedLocal"))
RPM = f"isnull({J % 'Rpms'},0)/max(1,isnull({J % 'CarSettings_MaxRPM'},1))*100"
barra("rpm_barra", "carrera", "Barra de revoluciones", 78, RPM, "acento", 12, 1)


@widget("marcha_velocidad", "carrera", "Marcha y velocidad", 4, 4, (2, 2))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    arriba = alto * .66
    h.texto(x, y, w, arriba, "4", _letra("4", w, arriba * 1.15, 210), CLARO, 1, f"isnull({J % 'Gear'},'N')", True)
    h.texto(x, y + arriba - 4, w, alto - arriba, "187", _letra("1874", w, (alto - arriba) * .95, 60), h.acento, 1, f"format(isnull({J % 'SpeedLocal'},0),'0')", True)


@widget("luces", "carrera", "Luces de cambio", 12, 1, (4, 1))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    cuantas, d = 15, min(alto - 18, (w - 20) / 15 - 5)
    paso = (w - 20) / cuantas
    for i in range(cuantas):
        color = VERDE if i < 5 else "FFD21F" if i < 10 else ROJO
        desde = 60 + i * 2.4
        h._poner("EllipseItem", x + 10 + i * paso + (paso - d) / 2, y + (alto - d) / 2, d, d, {"FillColor": f"if({RPM}>=96 && blink('cambio',90,{RPM}>=96),'#FF{AZUL}',if({RPM}>={desde:.1f},'#FF{color}','#FF{CARRIL}'))"},
                 FillColor="#FF" + (color if i < 9 else CARRIL), EllipseColor="#FF" + CARRIL, EllipseThickness=1.0, BackgroundColor="#00FFFFFF")


# --- tiempos -------------------------------------------------------------------------------------
for ident, nombre, ejemplo, de in (("ultima", "Última", "1:48.320", "LastLapTime"), ("mejor", "Mejor", "1:47.600", "BestLapTime"), ("actual", "Actual", "0:41.250", "CurrentLapTime")):
    dato(ident, "tiempos", nombre, ejemplo, RELOJ if ident == "actual" else _tiempo(J % de), 4, 1)
_delta = lambda d: (f"format({d},'+0.00;-0.00;0.00')", f"if({d}<-0.005,'#FF{VERDE}',if({d}>0.005,'#FF{ROJO}','#FF{CLARO}'))")
for ident, nombre, ejemplo, de in (("delta", "Con tu mejor vuelta", "-0.18", "SessionBestLiveDeltaSeconds"), ("delta_record", "Con tu récord", "+0.42", "AllTimeBestLiveDeltaSeconds")):
    _f, _t = _delta(f"isnull({P % de},0)")
    dato(ident, "tiempos", nombre, ejemplo, _f, 4, 1, VERDE if ejemplo[0] == "-" else ROJO, _t)
for i, (u, m) in enumerate((("0:31.120", "0:30.980"), ("0:42.310", "0:42.000"), ("0:34.890", "0:34.620")), 1):
    dato(f"sector{i}", "tiempos", f"Sector {i}", u, _tiempo(J % f"Sector{i}LastLapTime"), 4, 1)
    dato(f"sector{i}_mejor", "tiempos", f"Mejor sector {i}", m, _tiempo(J % f"Sector{i}BestTime"), 4, 1, "acento")


@widget("delta_barra", "tiempos", "Barra de diferencia", 6, 1, (4, 1))
def _(h, x, y, w, alto):
    d, medio = f"isnull({P % 'SessionBestLiveDeltaSeconds'},0)", w / 2
    h.rect(x, y, w, alto)
    h.rect(x + 8, y + 8, w - 16, alto - 16, CARRIL, 4)
    largo = medio - 10
    js = f"(Math.max(-1,Math.min(1,$prop('PersistantTrackerPlugin.SessionBestLiveDeltaSeconds')||0)))"
    for color, izquierda, mide in ((VERDE, f"{x + medio:.1f}-Math.max(0,-{js})*{largo:.1f}", f"Math.max(0,-{js})*{largo:.1f}"), (ROJO, f"{x + medio:.1f}", f"Math.max(0,{js})*{largo:.1f}")):
        p = h.rect(x + medio - (largo * .18 if color == VERDE else 0), y + 8, largo * .18 if color == VERDE else 0, alto - 16, color, 0)
        _mueve(p, Left=izquierda, Width=mide)
    h.texto(x, y, w, alto, "-0.18", _letra("-0.180", w * .4, alto * .8, 40), CLARO, 1, _delta(d)[0], True)


# --- coche ---------------------------------------------------------------------------------------
_corta = f"if({_quedan}>0 && {_quedan}<2,'#FF{ROJO}','#FF{CLARO}')"
dato("gasolina", "coche", "Gasolina", "22.3", n(J % "Fuel", "0.0", siempre=True), 2, 2)
dato("gasolina_vueltas", "coche", "Para vueltas", "7.6", f"if({_quedan}>0,format({_quedan},'0.0'),'-')", 2, 2, None, _corta)
dato("gasto", "coche", "Gasto por vuelta", "2.90", n(C % "Fuel_LitersPerLap", "0.00"), 3)
barra("gasolina_barra", "coche", "Depósito", 45, f"isnull({J % 'FuelPercent'},0)", "acento")
for ident, nombre, ejemplo, de, forma, fin in (("agua", "Agua", "92°", "WaterTemperature", "0", "°"), ("aceite", "Aceite", "104°", "OilTemperature", "0", "°"), ("presion_aceite", "Presión de aceite", "4.8", "OilPressure", "0.0", ""), ("asfalto", "Asfalto", "31°", "RoadTemperature", "0", "°"),
                                                ("aire", "Aire", "24°", "AirTemperature", "0", "°"), ("tc", "TC", "3", "TCLevel", "0", ""), ("abs", "ABS", "2", "ABSLevel", "0", ""), ("reparto", "Reparto", "56.5", "BrakeBias", "0.0", ""), ("mapa_motor", "Mapa motor", "1", "EngineMap", "0", ""),
                                                ("turbo", "Turbo", "1.2", "TurboBar", "0.0", ""), ("danos", "Daños", "8 %", "CarDamagesMax", "0", " %"), ("ers", "Batería", "64 %", "ERSPercent", "0", " %")):
    dato(ident, "coche", nombre, ejemplo, n(J % de, forma, fin))
_si = lambda d, si, no: f"if(isnull({J % d},0)>0,'{si}','{no}')"
for ident, nombre, de, ejemplo in (("limitador", "Limitador", "PitLimiterOn", "ON"), ("drs", "DRS", "DRSEnabled", "ON")):
    dato(ident, "coche", nombre, ejemplo, _si(de, "ON", "-"), 2, 1, VERDE)


@widget("pedales", "coche", "Pedales", 2, 3, (1, 2))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    for i, (color, de, ejemplo) in enumerate(((AZUL, "Clutch", 0), (ROJO, "Brake", 15), (VERDE, "Throttle", 80))):
        an, x0, todo = (w - 32) / 3, x + 8 + i * ((w - 32) / 3 + 8), alto - 16
        h.rect(x0, y + 8, an, todo, CARRIL, 4)
        js = f"Math.max(0,Math.min(100,$prop('DataCorePlugin.GameData.NewData.{de}')||0))/100*{todo:.1f}"
        _mueve(h.rect(x0, y + 8 + todo * (1 - ejemplo / 100), an, todo * ejemplo / 100, color, 4), Top=f"{y + 8 + todo:.1f}-{js}", Height=js)


# --- lo que solo da Le Mans Ultimate ---------------------------------------------------------------
L = "[DataCorePlugin.GameRawData.PlayerNativeTelemetry.%s]"
_energia = f"isnull({L % 'mVirtualEnergy'},0)*if(isnull({L % 'mVirtualEnergy'},0)<=1.5,100,1)"
dato("lmu_energia", "lmu", "Energía virtual", "62 %", f"if({_energia}>0,format({_energia},'0')+' %','-')", 3, 2, "acento")
barra("lmu_energia_barra", "lmu", "Energía virtual", 62, _energia, "acento")
for ident, nombre, ejemplo, de, titulo in (("lmu_tc_desliza", "TC, deslizamiento", "4", "mTCSlip", "TC slip"), ("lmu_tc_corte", "TC, corte", "5", "mTCCut", "TC cut"), ("lmu_migracion", "Migración de frenada", "2", "mMigration", None), ("lmu_barra_del", "Barra delantera", "3", "mFrontAntiSway", None), ("lmu_barra_tras", "Barra trasera", "2", "mRearAntiSway", None)):
    dato(ident, "lmu", nombre, ejemplo, f"if(isnull({L % (de + 'Max')},0)>0,format({L % de},'0'),'-')", titulo=titulo)
dato("lmu_limites", "lmu", "Avisos de límites", "2", f"format(isnull({L % 'mTrackLimitsSteps'},0),'0')", 2, 1, None, f"if(isnull({L % 'mTrackLimitsSteps'},0)>0,'#FF{ROJO}','#FF{CLARO}')")
dato("lmu_recupera", "lmu", "Recupera, kW", "120", n(L % "mRegen"))
dato("lmu_motor", "lmu", "Motor eléctrico", "78°", n(L % "mElectricBoostMotorTemperature", "0", "°"))


# --- ruedas --------------------------------------------------------------------------------------
def _cuatro(h, x, y, w, alto, nombre, pinta):
    h.rect(x, y, w, alto)
    _rotulo(h, x + 8, y + 5, w - 16, nombre, 12, 1)
    an, al = (w - 24) / 2, (alto - 40) / 2
    for i, r in enumerate(RUEDAS):
        x0, y0 = x + 8 + (i % 2) * (an + 8), y + 26 + (i // 2) * (al + 6)
        h.rect(x0, y0, an, al, CARRIL, 6)
        pinta(x0, y0, an, al, r)


def ruedas(ident, nombre, cual, de, forma="0", fin="", tintas=None):
    def dibuja(h, x, y, w, alto):
        def pinta(x0, y0, an, al, r):
            v, ejemplo = f"isnull({J % (de + r[0])},0)", format(r[cual], ".1f" if "." in forma else ".0f") + fin
            h.texto(x0, y0, an, al, ejemplo, _letra(ejemplo, an - 8, al, 44), CLARO, 1, n(J % (de + r[0]), forma, fin), True, tinta=tintas(v) if tintas else None)
        _cuatro(h, x, y, w, alto, nombre, pinta)
    WIDGETS[ident] = {"grupo": "ruedas", "nombre": nombre, "w": 3, "h": 3, "min": (2, 2), "dibuja": dibuja}


ruedas("goma_temperatura", "Temperatura de las gomas", 2, "TyreTemperature", "0", "°", lambda v: f"if({v}<=0,'#FF{CLARO}',if({v}<70,'#FF{AZUL}',if({v}>105,'#FF{ROJO}','#FF{VERDE}')))")
ruedas("goma_desgaste", "Goma que queda", 4, "TyreWear", "0", " %", lambda v: f"if({v}<=0,'#FF{CLARO}',if({v}<40,'#FF{ROJO}',if({v}<65,'#FFFFB000','#FF{VERDE}')))")
ruedas("goma_presion", "Presión de las gomas", 3, "TyrePressure", "0.0")
ruedas("frenos", "Temperatura de los frenos", 5, "BrakeTemperature", "0", "°", lambda v: f"if({v}>750,'#FF{ROJO}','#FF{CLARO}')")


# --- rivales -------------------------------------------------------------------------------------
def rival(ident, nombre, quien, ejemplo, hueco):
    cual = f"getopponentleaderboardposition_aheadbehind({quien})"
    def dibuja(h, x, y, w, alto):
        h.rect(x, y, w, alto)
        _rotulo(h, x + 10, y + 4, w - 20, nombre, 12)
        media = (alto - 24) / 2 if alto > 80 else 0
        if media:
            h.texto(x + 10, y + 20, w - 20, media, ejemplo, _letra("M" * 12, w, media * .8, 26), CLARO, 0, f"if({cual}>0,isnull(drivername({cual}),''),'-')")
        h.texto(x + 10, y + 20 + media, w - 20, alto - 24 - media, hueco + " s", _letra("00.0 s", w - 20, alto - 26 - media, 70), h.acento if quien == 1 else CLARO, 0, f"if({cual}>0,format(abs(isnull(driverrelativegaptoplayer({cual}),0)),'0.0')+' s','-')", True,
                tinta=f"if(abs(isnull(driverrelativegaptoplayer({cual}),99))<=1,'#FF{h.acento}','#FF{CLARO}')")
    WIDGETS[ident] = {"grupo": "rivales", "nombre": nombre, "w": 4, "h": 2, "min": (2, 1), "dibuja": dibuja}


rival("delante", "Por delante", -1, "García", "2.5")
rival("detras", "Por detrás", 1, "Müller", "0.8")
GENTE = ((-3, "1", "Rossi", "-7.5"), (-2, "2", "Dupont", "-5.0"), (-1, "3", "García", "-2.5"), (0, "4", "Tú", ""), (1, "5", "Müller", "+0.8"), (2, "6", "Smith", "+5.0"), (3, "7", "Tanaka", "+8.2"))


@widget("cerca", "rivales", "Los que tienes cerca", 6, 5, (4, 2))
def _(h, x, y, w, alto):
    caben = max(3, min(7, int((alto + 4) // 42)))
    lado = (caben - 1) // 2
    filas = [g for g in GENTE if -(caben - 1 - lado) <= g[0] <= lado]
    al = (alto + 4) / len(filas) - 4
    for i, (quien, puesto, nombre, hueco) in enumerate(filas):
        cual, y0, yo = f"getopponentleaderboardposition_aheadbehind({quien})", y + i * (al + 4), quien == 0
        esta, color, letra = f"{cual}>0", h.acento if yo else CLARO, min(24, al * .5)
        h.rect(x, y0, w, al, CARRIL if yo else CAJA, 6, esta, fila=True)
        h.texto(x + 10, y0, 44, al, puesto, letra, color, 0, f"if({esta},isnull(driverposition({cual}),'-'),'')", True)
        h.texto(x + 54, y0, w - 150, al, idioma.t(nombre) if yo else nombre, letra * .86, color, 0, f"if({esta},isnull(drivername({cual}),''),'')")
        if not yo:
            h.texto(x + w - 96, y0, 86, al, hueco, letra, CLARO, 2, f"if({esta},format(isnull(driverrelativegaptoplayer({cual}),0),'+0.0;-0.0;0.0'),'')", True)


@widget("clasificacion", "rivales", "Clasificación", 5, 5, (4, 2))
def _(h, x, y, w, alto):
    caben = max(3, min(12, int((alto + 3) // 34)))
    al, todos = (alto + 3) / caben - 3, ("Rossi", "Dupont", "García", idioma.t("Tú"), "Müller", "Smith", "Tanaka", "Silva", "Novak", "Weber", "Costa", "Moreau")
    for i in range(caben):
        y0, letra = y + i * (al + 3), min(22, al * .52)
        esta, yo = f"isnull(drivername({i + 1}),'')<>''", f"isnull(driverisplayer({i + 1}),false)"
        tinta = f"if({yo},'#FF{h.acento}','#FF{CLARO}')"
        h.rect(x, y0, w, al, CAJA, 6, esta, fila=True)
        h.texto(x + 8, y0, 34, al, i + 1, letra, h.acento if i == 3 else CLARO, 0, f"if({esta},'{i + 1}','')", True, tinta=tinta)
        h.texto(x + 44, y0, w - 146, al, todos[i], letra * .88, h.acento if i == 3 else CLARO, 0, f"isnull(drivername({i + 1}),'')", tinta=tinta)
        h.texto(x + w - 104, y0, 96, al, f"1:{47.6 + i * .145:.3f}", letra * .84, SUAVE, 2, f"if({esta},{_tiempo(f'driverbestlap({i + 1})')},'')")


@widget("mapa", "rivales", "Mapa", 6, 5, (3, 3))
def _(h, x, y, w, alto):
    punto = lambda color, radio: {"LabelFont": "Segoe UI", "LabelFontSize": 14.0, "LabelColor": "#FF" + FONDO, "DotColor": "#FF" + color, "DotBorderThickness": 2.0, "DotBordercolor": "#FF" + FONDO, "DotRadius": radio}
    h.rect(x, y, w, alto)
    h._poner("GeneratedMapItem", x + 10, y + 10, w - 20, alto - 20, BaseMapScale=1.0, SpeedUnzoomEnabled=False, CursorColor="#FF" + h.acento, DisplayScale=1.0, MapShadow=False, MinimumTrackWidth=5.0, PlayerPulse=False, OpponentStyle=punto(SUAVE, 22.0), PlayerStyle=punto(h.acento, 28.0),
             StartLine={"Color": "#FF" + CLARO, "Enabled": True, "Height": 24.0, "Width": 4.0}, TrackBorderColor="#FF" + CARRIL, TrackBorderWidth=2.0, TrackColor="#FF" + SUAVE, TrackWidth=8.0, BackgroundColor="#00FFFFFF")


# --- ingeniero -----------------------------------------------------------------------------------
def frase(ident, nombre, ejemplo, de):
    def dibuja(h, x, y, w, alto):
        h.rect(x, y, w, alto)
        _rotulo(h, x + 10, y + 5, w - 20, nombre, 12)
        letra = 15 if alto < 60 else 18 if alto < 130 else 22
        h.texto(x + 10, y + 23, w - 20, alto - 27, idioma.t(ejemplo), letra, CLARO, 0, f"isnull({S % de},'')", ajusta=True, arriba=True)
    WIDGETS[ident] = {"grupo": "ingeniero", "nombre": nombre, "w": 6, "h": 2, "min": (3, 1), "dibuja": dibuja}


@widget("paradas", "ingeniero", "Esquema de paradas", 12, 4, (6, 2))
def paradas(h, x, y, w, alto, tocar=True):
    """Los planes que calcula el ingeniero, dibujados. Cada plan llega en una línea: nombre|tiempo de más|puesto|elegido|desde,hasta,nuevas;...|sitio,rótulo;..."""
    caben = max(2, min(4, int((alto - 26 + 6) // 58)))
    h.rect(x, y, w, alto)
    h.texto(x + 12, y + 5, w - 24, 18, idioma.t("Esquema de paradas").upper(), 12, SUAVE)
    al, x0, ancho = (alto - 32) / caben, x + w * .23, w * .56
    ejemplo = (("Una parada", "+1.7 s", "P5", 1, ((50, 75, 0), (75, 100, 1)), ((75, "V15 · 13 L"),)), ("Parar antes", "0 s", "P5", 0, ((50, 52, 0), (52, 100, 1)), ((52, "V10 · 13 L"),)),
               ("Apurar", "+3.0 s", "P5", 0, ((50, 80, 0), (80, 100, 1)), ((80, "V16 · 13 L"),)), ("Dos paradas", "+32.1 s", "P7", 0, ((50, 65, 0), (65, 85, 1), (85, 100, 1)), ((65, "V13 · 3 L"), (85, "V17 · 10 L"))))
    for i in range(caben):
        nombre, mas, sale, elegido, tramos, marcas = ejemplo[i]
        y0, parte = y + 26 + i * al, lambda k, i=i: f"(($prop('SpotterPlugin.Plan{i + 1}')||'').split('|')[{k}]||'')"
        gordo, hay, alta = al * .40, f"($prop('SpotterPlugin.Plan{i + 1}')||'')!=''", y0 + al * .10
        fila = h.rect(x + 5, y0, w - 10, al - 4, CARRIL, 8, a_la_vista=elegido)
        fila["BackgroundColor"] = "#66" + CARRIL
        _mueve(fila, Visible=f"{parte(3)}=='1'")
        def escribe(px, py, pw, ph, texto, letra, color, lado, formula, gorda=True):
            _mueve(h.texto(px, py, pw, ph, texto, letra, color, lado, None, gorda), Text=formula)
        escribe(x + 14, y0, w * .23 - 18, al - 4, idioma.t(nombre), min(19, al * .32), CLARO, 0, parte(0))
        _mueve(h.rect(x0, alta, ancho * .5, gordo, CARRIL, 4), Width=f"({hay}?($prop('SpotterPlugin.EsquemaAqui')||0)/100*{ancho:.1f}:0)")
        for k in range(4):
            tramo = lambda q, k=k: f"parseFloat((({parte(4)}.split(';')[{k}]||'').split(',')[{q}])||0)"
            de, a, nuevas = tramos[k] if k < len(tramos) else (100, 100, 1)
            p = h.rect(x0 + de / 100 * ancho, alta, max(0, (a - de) / 100 * ancho - 2), gordo, "8F5F00" if nuevas else "256ABF", 4)
            _mueve(p, Left=f"{x0:.1f}+{tramo(0)}/100*{ancho:.1f}", Width=f"Math.max(0,({tramo(1)}-{tramo(0)})/100*{ancho:.1f}-2)", BackgroundColor=f"({tramo(2)}?'#FF8F5F00':'#FF256ABF')")
        for k in range(3):
            marca = lambda q, k=k: f"(({parte(5)}.split(';')[{k}]||'').split(',')[{q}]||'')"
            en, rotulo = marcas[k] if k < len(marcas) else (0, "")
            p = h.texto(x0 + en / 100 * ancho - 60, alta + gordo, 120, al * .34, rotulo, min(15, al * .24), SUAVE, 1)
            _mueve(p, Left=f"{x0:.1f}+parseFloat({marca(0)}||0)/100*{ancho:.1f}-60", Text=marca(1))
        escribe(x + w * .80, y0, w * .12, al - 4, mas, min(20, al * .34), VERDE if mas == "0 s" else CLARO, 2, parte(1))
        escribe(x + w * .925, y0, w * .065, al - 4, sale, min(18, al * .30), h.acento, 1, parte(2))
        if tocar:
            h._poner("ButtonItem", x + 5, y0, w - 10, al - 4, SimulateKey=False, TriggerSimHubInputName="", TriggerAction=f"SpotterPlugin.ElegirPlan{i + 1}", PressedOpacity=60, BackgroundColor="#00FFFFFF", Childrens=[])


for ident, nombre, ejemplo, de in (("plan", "Plan del ingeniero", "Paramos al final de la vuelta 12. Repostamos 21. Gomas: no hace falta cambiarlos.", "Plan"), ("donde_pierdes", "Dónde más pierdes", "Curva 5: 0,3 s, frenas 12 metros antes", "DondePierdes"),
                                   ("entrenador", "Entrenador", "Curva 5: aceleras 46 metros tarde.", "Curva"), ("reglaje", "Reglaje propuesto", "Baja un punto la barra delantera.", "ReglajePropuesto"), ("mejor_reglaje", "Mejor reglaje aquí", "Reglaje 2: 1:47.483", "MejorReglaje"), ("parada_puesta", "Parada puesta en el juego", "Cuatro gomas y 32 litros", "ParadaPuesta"),
                                   ("ultima_frase", "Lo último que ha dicho", "Coche detrás a ocho décimas.", "UltimaFrase")):
    frase(ident, nombre, ejemplo, de)
_parar = f"isnull({S % 'HayQueParar'},0)>0"
dato("parada_vuelta", "ingeniero", "Parar en la vuelta", "12", f"if({_parar},{S % 'VueltaDeParada'},'-')", 3, 2, "acento")
dato("parada_litros", "ingeniero", "Litros a repostar", "21", f"if({_parar},{S % 'Repostar'},'-')", 3, 2, "acento")
for ident, nombre, ejemplo, de in (("con_gomas", "Con gomas", "P6", "PuestoConGomas"), ("sin_gomas", "Sin gomas", "P5", "PuestoSinGomas")):
    dato(ident, "ingeniero", nombre, ejemplo, "if(isnull({0},0)>0,'P'+format({0},'0'),'-')".format(S % de), 2, 2, "acento")
dato("nota", "ingeniero", "Tu nota", "83", n(S % "Nota"), 2, 2)
dato("record", "ingeniero", "Tu récord", "1:46.9", f"isnull({S % 'Record'},'-')", 3, 1)
for ident, nombre, ejemplo in (("Ritmo", "Ritmo", 92), ("Consistencia", "Consistencia", 84), ("Frenada", "Frenada", 71), ("Neumaticos", "Neumáticos", 78), ("Defensa", "Defensa", 57), ("Adelantamientos", "Adelantamientos", 66)):
    barra("nota_" + ident.lower(), "ingeniero", nombre, ejemplo, f"isnull({S % ('Nota' + ident)},0)", "acento", 4, 1)


@widget("notas", "ingeniero", "Todas tus notas", 5, 4, (3, 3))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    al = (alto - 14) / 6
    for i, (de, nombre, v) in enumerate((("Ritmo", "Ritmo", 92), ("Consistencia", "Consistencia", 84), ("Frenada", "Frenada", 71), ("Neumaticos", "Neumáticos", 78), ("Defensa", "Defensa", 57), ("Adelantamientos", "Adelantamientos", 66))):
        y0, f = y + 7 + i * al, f"isnull({S % ('Nota' + de)},0)"
        h.texto(x + 12, y0, w * .46, al, idioma.t(nombre), min(16, al * .52), SUAVE)
        h.barra(x + w * .50, y0 + al / 2 - 5, w * .32, 10, v, f, h.acento)
        h.texto(x + w * .84, y0, w * .13, al, v, min(18, al * .58), CLARO, 2, f"if({f}>0,format({f},'0'),'-')", True)


@widget("radio", "ingeniero", "Estado de la radio", 3, 1, (2, 1))
def _(h, x, y, w, alto):
    e = f"isnull({S % 'Estado'},'')"
    h.rect(x, y, w, alto)
    h._poner("EllipseItem", x + 12, y + alto / 2 - 11, 22, 22, {"FillColor": f"if({e}='escuchando','#FF{ROJO}',if({e}='hablando','#FF{h.acento}',if({e}='pensando','#FF{AZUL}','#FF{CARRIL}')))"}, FillColor="#FF" + h.acento, EllipseColor="#FF" + CARRIL, EllipseThickness=2.0, BackgroundColor="#00FFFFFF")
    h.texto(x + 44, y, w - 50, alto, idioma.t("hablando"), 17, CLARO, 0, f"if({e}='escuchando','{idioma.t('escuchando')}',if({e}='hablando','{idioma.t('hablando')}',if({e}='pensando','{idioma.t('pensando')}','{idioma.t('lista')}')))", True)


# --- botones: todo lo que se le puede pedir, tocando la pantalla ----------------------------------
for accion, nombre in (("HablarUnToque", "Hablar"), ("Callar", "Callar"), ("Repetir", "Repetir"), ("NoMolestar", "No molestar"), ("AvisosSpotter", "Avisos del spotter"), ("SubirVoz", "Voz +"), ("BajarVoz", "Voz -"), ("Estrategia", "Plan"), ("VerEsquema", "Ver las paradas"), ("Gasolina", "Gasolina"),
                       ("Neumaticos", "Neumáticos"), ("Rivales", "Rivales"), ("ParteDeCarrera", "Parte de carrera"), ("EnQuePuestoSalgo", "¿En qué puesto salgo?"), ("PonParadaDelPlan", "Pon la parada del plan"), ("ParadaConGomas", "Parada con gomas"), ("ParadaSinGomas", "Parada sin gomas"),
                       ("ParadaLitroMas", "Un litro más"), ("ParadaLitroMenos", "Un litro menos"), ("QuienPreparaLaParada", "¿Quién prepara la parada?"), ("Entrenador", "Entrenador"), ("DondePierdoTiempo", "¿Dónde pierdo tiempo?"), ("QueLeToco", "¿Qué le toco?"), ("CrearReglaje", "Crear reglaje"),
                       ("AplicarReglaje", "Aplicar reglaje"), ("DeshacerReglaje", "Deshacer reglaje"), ("QuienAjusta", "¿Quién ajusta el coche?"), ("GuardarClip", "Guardar el clip"), ("GuardarCaja", "Guardar la caja negra")):
    WIDGETS["b_" + accion] = {"grupo": "botones", "nombre": nombre, "w": 3, "h": 1, "min": (1, 1), "dibuja": lambda h, x, y, w, alto, a=accion, t=nombre: h.boton(x, y, w, alto, t, a)}


# --- como las pantallas de los volantes de verdad ------------------------------------------------------
AMARILLO = "FFE11A"


def _varios(h, x, y, w, alto, trozos):
    """Varios datos en una caja, cada uno con su letrero debajo. trozos: [(letrero, ejemplo, fórmula, cuánto ocupa)]"""
    todo, x0 = sum(t[3] for t in trozos), x + 8
    for nombre, ejemplo, formula, parte in trozos:
        an, texto, pie = (w - 16) * parte / todo, idioma.t(nombre).upper(), 12 if alto > 48 else 9
        h.texto(x0, y + 5, an, alto - pie - 10, ejemplo, _letra(ejemplo, an - 6, (alto - pie - 10) * 1.1, 70), CLARO, 1, formula, True)
        h.texto(x0, y + alto - pie - 7, an, pie + 4, texto, round(max(8, min(pie, an / (len(texto) * .66))), 1), SUAVE, 1)
        x0 += an


@widget("sesion", "carrera", "Sesión: tiempo, puesto, vuelta y hora", 5, 1, (4, 1))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    _varios(h, x, y, w, alto, [("Queda", "24:10", "if(timespantoseconds(isnull({0},secondstotimespan(0)))>0,format({0},if(timespantoseconds({0})>=3600,'h\\\\:mm','mm\\\\:ss')),'-')".format(J % "SessionTimeLeft"), 5),
                               ("Puesto", "4/22", f"if(isnull({J % 'Position'},0)>0,format({J % 'Position'},'0')+'/'+format(isnull({J % 'OpponentsCount'},0),'0'),'-')", 5), ("Vuelta", "7", n(J % "CurrentLap"), 3), ("Hora", "21:45", "format([DataCorePlugin.CurrentDateTime],'HH:mm')", 5)])


@widget("combustible", "coche", "Combustible: litros, media y vueltas", 5, 1, (3, 1))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    if h.estilo.get("forma") in ("marco", "cristal"):
        _rotulo(h, x + 6, y + 4, w - 12, "Gasolina", 12)
    _varios(h, x, y, w, alto, [("Litros", "22.3", n(J % "Fuel", "0.0", siempre=True), 4), ("Media", "2.90", n(C % "Fuel_LitersPerLap", "0.00"), 4), ("Vueltas", "7.6", f"if({_quedan}>0,format({_quedan},'0.0'),'-')", 4)])


@widget("tiempos_bloque", "tiempos", "Tiempos: prevista, última y mejor", 4, 4, (3, 2))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    arriba = 10 if _rotulo(h, x + 6, y + 4, w - 12, "Tiempos", 12, 1) == 0 else 24
    al = (alto - arriba - 6) / 3
    for i, (nombre, ejemplo, dato_, color, tinta) in enumerate((("Prevista", "1:47.420", P % "EstimatedLapTime", AMARILLO, None), ("Última", "1:48.320", J % "LastLapTime", CLARO, None), ("Mejor", "1:47.600", J % "BestLapTime", CLARO, None))):
        y0, pie = y + arriba + i * al, 13 if al > 44 else 0
        h.texto(x + 10, y0, w - 20, al - pie, ejemplo, _letra("0:00.000", w - 20, (al - pie) * 1.12, 60), color, 2, _tiempo(dato_), True, tinta=tinta)
        if pie:
            h.texto(x + 10, y0 + al - pie - 3, w - 20, 16, idioma.t(nombre).upper(), 11, SUAVE, 2)


@widget("ruedas_bloque", "ruedas", "Ruedas: presión, temperatura, goma y freno", 5, 4, (4, 3))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    arriba = 12 if _rotulo(h, x + 6, y + 4, w - 12, "Ruedas", 12, 1) == 0 else 24
    an, al = (w - 12) / 2, (alto - arriba - 6) / 2
    h.rect(x + w / 2 - .5, y + arriba, 1, alto - arriba - 8, CARRIL, 0)
    h.rect(x + 8, y + arriba + al, w - 16, 1, CARRIL, 0)
    for i, (rueda, _nombre, temp, presion, goma, freno) in enumerate(RUEDAS):
        izq, delante = i % 2 == 0, i < 2
        x0, y0 = x + 6 + (i % 2) * an, y + arriba + (i // 2) * al
        t, p, g, f = (f"isnull({J % (d + rueda)},0)" for d in ("TyreTemperature", "TyrePressure", "TyreWear", "BrakeTemperature"))
        gordo = al * .44
        yp, yd = (y0 + 2, y0 + 2 + gordo) if delante else (y0 + al - gordo - 2, y0 + 4)
        h.texto(x0 + 4, yp, an - 8, gordo, f"{presion}", _letra("00.0", an - 16, gordo * 1.2, 48), CLARO, 1, n(J % ("TyrePressure" + rueda), "0.0"), True)
        # La goma, dibujada: su color es la temperatura; al lado, el disco.
        hd, wg = al - gordo - 10, min(26, an * .16)
        cx = x0 + an / 2
        gx, dx = (cx - wg / 2 - 4, cx + wg / 2 + 1) if izq else (cx - wg / 2 + 4, cx - wg / 2 - 4)
        tinta = lambda v, frio, caliente: f"if({v}<=0,'#FF{CARRIL}',if({v}<{frio},'#FF{AZUL}',if({v}>{caliente},'#FF{ROJO}','#FF{VERDE}')))"
        for px, pw, v, limites, color in ((gx, wg, t, (70, 105), VERDE), (dx, 5, f, (200, 750), VERDE)):
            q = h.rect(round(px, 1), yd, pw, hd, color, 4 if pw > 6 else 2)
            q["Bindings"] = {"BackgroundColor": {"Formula": {"Expression": tinta(v, *limites)}, "Mode": 2, "TargetPropertyName": "BackgroundColor"}}
        lado = (an - wg) / 2 - 12
        chica = max(10, min(17, hd * .42, lado / 2.75))
        fuera_, dentro_ = (x0 + 1, cx + wg / 2 + 9) if izq else (cx + wg / 2 + 8, x0 + 1)
        for yy, texto, formula in ((yd, f"{temp}°", n(J % ("TyreTemperature" + rueda), "0", "°")), (yd + hd / 2, f"{goma} %", n(J % ("TyreWear" + rueda), "0", " %"))):
            h.texto(fuera_, yy, lado, hd / 2, texto, chica, CLARO, 2 if izq else 0, formula, True)
        h.texto(dentro_, yd, lado, hd, f"{freno}°", chica, SUAVE, 0 if izq else 2, n(J % ("BrakeTemperature" + rueda), "0", "°"), True)


@widget("marcha_bloque", "carrera", "Marcha que cambia de color", 3, 5, (2, 2))
def _(h, x, y, w, alto):
    """Se llena de color al tocar cambiar, con el limitador y con el contacto quitado: se ve sin mirar."""
    parado = f"(isnull({J % 'EngineIgnitionOn'},1)<=0 && isnull({J % 'Rpms'},0)<50)"
    limita = f"isnull({J % 'PitLimiterOn'},0)>0"
    h.rect(x, y, w, alto)
    r = min(h.estilo.get("esquinas", 8), 40)
    for ver, color in ((h.ya, h.luz_de_cambio[2]), (limita, "FFB000"), (parado, "E0141E")):
        h.rect(x, y, w, alto, color, r, ver, False)
    arriba, no = alto * .68, f"if({parado},0,1)"
    h.texto(x, y, w, arriba, "4", _letra("4", w, arriba * 1.15, 230), CLARO, 1, f"isnull({J % 'Gear'},'N')", True, ver=f"{no}=1")
    h.texto(x, y + arriba - 4, w, alto - arriba, "187", _letra("1874", w, (alto - arriba) * .9, 60), CLARO, 1, f"format(isnull({J % 'SpeedLocal'},0),'0')", True, ver=f"{no}=1")
    for i, palabra in enumerate(("Motor", "apagado")):
        t = idioma.t(palabra).upper()
        h.texto(x, y + alto * (.22 + .24 * i), w, alto * .24, t, _letra(t, w - 10, alto * .22, 60), "FFFFFF", 1, None, True, ver=parado)["Visible"] = False


@widget("testigos", "coche", "Testigos: limitador, TC, ABS y DRS", 4, 1, (3, 1))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    an = (w - 16 - 3 * 6) / 4
    for i, (texto, de, color) in enumerate((("PIT", "PitLimiterOn", "FFB000"), ("TC", "TCActive", AZUL), ("ABS", "ABSActive", "FF7A18"), ("DRS", "DRSEnabled", VERDE))):
        x0, si = x + 8 + i * (an + 6), f"isnull({J % de},0)>0"
        q = h.rect(x0, y + 8, an, alto - 16, CARRIL, 6)
        q["Bindings"] = {"BackgroundColor": {"Formula": {"Expression": f"if({si},'#FF{color}','#FF{CARRIL}')"}, "Mode": 2, "TargetPropertyName": "BackgroundColor"}}
        if i == 1:
            q["BackgroundColor"] = "#FF" + color
        h.texto(x0, y + 8, an, alto - 16, texto, _letra("ABS", an - 8, alto - 16, 22), FONDO if i == 1 else SUAVE, 1, None, True, tinta=f"if({si},'#FF{FONDO}','#FF{SUAVE}')", dato=False)


@widget("exterior", "carrera", "Aire y asfalto", 3, 1, (2, 1))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    _varios(h, x, y, w, alto, [("Aire", "24°", n(J % "AirTemperature", "0", "°"), 1), ("Asfalto", "31°", n(J % "RoadTemperature", "0", "°"), 1)])


@widget("relativo", "rivales", "Relativo: quién va cerca, con sus tiempos", 9, 5, (6, 3))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    baja = _rotulo(h, x + 6, y + 4, w - 12, "Relativo", 12, 1) == 0
    pie, cab = 30, 28 if baja else 40
    columnas = [("Piloto", 48, w * .40 - 48, 0), ("En pista", w * .40, w * .16, 2), ("Mejor", w * .57, w * .20, 2), ("Última", w * .78, w * .22 - 10, 2)]
    for nombre, dx, an, lado in columnas:
        h.texto(x + dx, y + cab - 18, an, 16, idioma.t(nombre).upper(), 11, SUAVE, lado)
    caben = max(3, min(7, int((alto - cab - pie - 8) // 26)))
    al, medio = (alto - cab - pie - 8) / caben, (caben - 1) // 2
    ultimas, mejores = ("1:48.000", "1:48.100", "1:48.200", "1:48.320", "1:48.400", "1:48.500", "1:49.100"), ("1:47.000", "1:47.100", "1:47.200", "1:47.600", "1:47.400", "1:47.500", "1:48.300")
    for i, (quien, puesto, nombre, hueco) in enumerate(g for g in GENTE if -(caben - 1 - medio) <= g[0] <= medio):
        cual, y0, yo, letra = f"getopponentleaderboardposition_aheadbehind({quien})", y + cab + i * al, quien == 0, min(20, al * .58)
        esta, color = f"{cual}>0", h.acento if yo else CLARO
        if i % 2 == 0:
            h.rect(x + 6, y0, w - 12, al, CARRIL, 3)["BackgroundColor"] = "#70" + CARRIL
        h.rect(x + 10, y0 + 2, 30, al - 4, h.acento if yo else SUAVE, 5, esta)
        h.texto(x + 10, y0, 30, al, puesto, min(17, al * .56), FONDO, 1, f"if({esta},isnull(driverposition({cual}),'-'),'')", True, dato=False)
        celdas = ((idioma.t(nombre) if yo else nombre, f"if({esta},isnull(drivername({cual}),''),'')"), (hueco or "0.0", f"if({esta},format(isnull(driverrelativegaptoplayer({cual}),0),'+0.0;-0.0;0.0'),'')"),
                  (mejores[quien + 3], f"if({esta},{_tiempo(f'driverbestlap({cual})')},'')"), (ultimas[quien + 3], f"if({esta},{_tiempo(f'driverlastlap({cual})')},'')"))
        for (_n, dx, an, lado), (ejemplo, formula) in zip(columnas, celdas):
            h.texto(x + dx, y0, an, al, ejemplo, round(min(letra, an / (8 * .58)) if dx > 48 else letra, 1), color, lado, formula, True)
    # La vuelta más rápida de la sesión.
    y0, rapido = y + alto - pie - 4, "getbestlapopponentleaderboardposition()"
    h.rect(x + 6, y0, w - 12, pie - 2, "8E1FB8", max(3, min(h.estilo.get("esquinas", 8), 14) - 4))
    h.texto(x + 14, y0, w * .28, pie - 2, idioma.t("Vuelta rápida"), 12, "FFFFFF", 0)
    h.texto(x + w * .30, y0, w * .38, pie - 2, "Rossi", 16, "FFFFFF", 0, f"if({rapido}>0,isnull(drivername({rapido}),''),'')", True, dato=False)
    h.texto(x + w * .68, y0, w * .32 - 16, pie - 2, "1:47.000", 17, "FFFFFF", 2, f"if({rapido}>0,{_tiempo(f'driverbestlap({rapido})')},'')", True, dato=False)


# --- adorno --------------------------------------------------------------------------------------
@widget("dorsal", "adorno", "Tu dorsal", 3, 2)
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto, h.puro)
    h.texto(x, y, w, alto, h.dorsal or "27", _letra(h.dorsal or "27", w - 10, alto), h.sobre, 1, None, True)


@widget("nombre", "adorno", "Tu nombre", 5, 1, (2, 1))
def _(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    h.rect(x, y, 6, alto, h.puro, 0)
    h.rect(x + 6, y, 4, alto, h.segundo, 0)
    nombre = (h.nombre or "SPOTTER IA").upper()
    h.texto(x + 16, y, w - 22, alto, nombre, _letra(nombre, w - 24, alto, 40), CLARO, 0, None, True)


@widget("franja", "adorno", "Franja con tus colores", 12, 1)
def _(h, x, y, w, alto):
    h.rect(x, y, w * .7, alto, h.puro, 0)
    h.rect(x + w * .7 + 4, y, w * .2 - 4, alto, h.segundo, 0)
    h.rect(x + w * .9 + 4, y, w * .1 - 4, alto, CLARO, 0)


@widget("tramo", "carrera", "Tramo recorrido", 8, 1, (3, 1))
def _(h, x, y, w, alto):
    avance = AVANCE
    h.rect(x, y, w, alto)
    h.texto(x + 10, y + 5, w - 100, 18, idioma.t("Tramo recorrido").upper(), 12, SUAVE)
    h.texto(x + w - 90, y + 3, 80, 22, "62 %", 17, CLARO, 2, f"format({avance},'0')+' %'", True)
    grueso = max(8, min(50, alto - 38))
    h.barra(x + 10, y + 28 + (alto - 36 - grueso) / 2, w - 20, grueso, 62, avance, h.acento)


@widget("nota_rally", "carrera", "Próxima nota de rally", 6, 3, (3, 2))
def _(h, x, y, w, alto):
    import simbolos
    h.rect(x, y, w, alto)
    lado = min(alto - 16, w * .42)
    # Sueltas, sin capa: SimHub no mueve con su capa las imágenes que lleva dentro.
    for k in simbolos.TIPOS:
        for m in ("", "i") if k == "horquilla" or re.fullmatch(r"c[1-6]", k) else ("",):
            h._poner("ImageItem", round(x + 8, 1), round(y + (alto - lado) / 2, 1), lado, lado, {"Visible": f"isnull({S % 'RallySimbolo'},'')='{k}{m}'"}, Image=f"sim_{k}{m}", AutoSize=False, BackgroundColor="#00FFFFFF", Visible=k + m == "c3")
    dx, an = x + lado + 16, w - lado - 26
    h.texto(dx, y + 6, an, alto * .54, idioma.t("Derecha 3"), round(max(12, min(alto * .20, an / 7.5)), 1), CLARO, 0, f"isnull({S % 'RallyNota'},'')", True, True)
    h.texto(dx, y + alto * .56, an, alto * .22, "120 m", _letra("120 m", an, alto * .24, 40), h.acento, 0, f"if(isnull({S % 'RallyMetros'},0)>0,format({S % 'RallyMetros'},'0')+' m','')", True)
    h.texto(dx, y + alto * .78, an, alto * .18, idioma.t("Izquierda 5, abre"), max(11, min(20, alto * .11)), SUAVE, 0, f"isnull({S % 'RallySiguiente'},'')")


_AZULADO, _ROJIZO, _VERDOSO = ({"numero": k, "borde": k} for k in ("#37c8f5", "#ff3b3b", "#4be01c"))
_ABAJO = [["tc", 0, 5, 1, 1, _AZULADO], ["lmu_tc_corte", 1, 5, 1, 1, _AZULADO], ["lmu_tc_desliza", 2, 5, 1, 1, _AZULADO], ["reparto", 3, 5, 2, 1, _ROJIZO], ["mapa_motor", 5, 5, 2, 1, _VERDOSO], ["combustible", 7, 5, 5, 1]]
_LADO = [["marcha_bloque", 9, 0, 3, 4], ["exterior", 9, 4, 3, 1]]
# Aspectos hechos: cómo quedan las cajas de una vez. Los colores son el punto de partida, y luego se cambian.
ASPECTOS = {"casa": {"nombre": "El de siempre", "estilo": {}},
            "volante": {"nombre": "Volante de carreras", "estilo": {"forma": "marco", "esquinas": 14, "grosor": 2, "letra": "normal"}, "pagina": {"estilo": {"forma": "marco", "esquinas": 14, "grosor": 2}, "tema": "negro", "radio": False}},
            "neon": {"nombre": "Neón", "estilo": {"forma": "marco", "esquinas": 6, "grosor": 3, "letra": "futuro", "borde": "#ff2f7a", "titulo": "#4dff1f"}},
            "clasico": {"nombre": "Digital", "estilo": {"forma": "linea", "grosor": 3, "letra": "digital", "borde": "#ffb000"}},
            "limpio": {"nombre": "Limpio", "estilo": {"forma": "suelta", "letra": "estrecha", "tam": 115}},
            "bloques": {"nombre": "Bloques", "estilo": {"forma": "llena", "esquinas": 0, "letra": "cartel"}},
            "cristal": {"nombre": "Cristal", "estilo": {"forma": "cristal", "esquinas": 18, "grosor": 1, "borde": "#5d7388", "letra": "cuadrada"}}}
VOLANTE = ("volante", "volante_relativo", "volante_mapa")
PLANTILLAS = {
    "volante": ("Volante", [["testigos", 0, 0, 4, 1], ["ruedas_bloque", 0, 1, 4, 4], ["marcha_bloque", 4, 0, 3, 4], ["exterior", 4, 4, 3, 1], ["sesion", 7, 0, 5, 1], ["tiempos_bloque", 7, 1, 5, 4], *_ABAJO]),
    "volante_relativo": ("Relativo", [["relativo", 0, 0, 9, 5], *_LADO, *_ABAJO]),
    "volante_mapa": ("Mapa de pista", [["mapa", 0, 0, 9, 4], ["sesion", 0, 4, 9, 1], *_LADO, *_ABAJO]),
    "vacia": ("En blanco", []),
    "sprint": ("Carrera corta", [["luces", 0, 0, 12, 1], ["puesto", 0, 1, 3, 2], ["vuelta", 0, 3, 3, 2], ["marcha_velocidad", 3, 1, 6, 4], ["delante", 9, 1, 3, 2], ["detras", 9, 3, 3, 2], ["delta_barra", 0, 5, 12, 1]]),
    "resistencia": ("Resistencia", [["paradas", 0, 0, 12, 3], ["gasolina", 0, 3, 2, 2], ["gasolina_vueltas", 2, 3, 2, 2], ["marcha_velocidad", 4, 3, 4, 3], ["goma_desgaste", 8, 3, 4, 3], ["tiempo_queda", 0, 5, 4, 1]]),
    "clasificacion": ("Clasificación", [["delta", 0, 0, 6, 2], ["mejor", 6, 0, 6, 1], ["ultima", 6, 1, 6, 1], ["sector1", 0, 2, 4, 1], ["sector2", 4, 2, 4, 1], ["sector3", 8, 2, 4, 1], ["marcha_velocidad", 0, 3, 4, 3], ["goma_temperatura", 4, 3, 4, 3], ["goma_presion", 8, 3, 4, 3]]),
    "duelo": ("Duelo", [["cerca", 0, 0, 6, 6], ["mapa", 6, 0, 6, 4], ["ultima_frase", 6, 4, 6, 2]]),
    # Las de siempre, hechas con widgets: para quien quiera partir de una y cambiarla.
    "carrera": ("Carrera", [["puesto", 0, 0, 2, 2], ["vuelta", 2, 0, 2, 2], ["ultima", 0, 2, 4, 1], ["mejor", 0, 3, 4, 1], ["actual", 0, 4, 4, 2], ["marcha_velocidad", 4, 0, 4, 4], ["delta", 4, 4, 4, 2], ["gasolina", 8, 0, 2, 2], ["gasolina_vueltas", 10, 0, 2, 2], ["gasto", 8, 2, 4, 1], ["parada_vuelta", 8, 3, 4, 1], ["parada_litros", 8, 4, 2, 2], ["con_gomas", 10, 4, 2, 2]]),
    "coche": ("Coche", [["goma_temperatura", 0, 0, 4, 3], ["goma_desgaste", 0, 3, 4, 3], ["goma_presion", 8, 0, 4, 3], ["frenos", 8, 3, 4, 3], ["marcha_velocidad", 4, 0, 4, 3], ["agua", 4, 3, 2, 1], ["aceite", 6, 3, 2, 1], ["tc", 4, 4, 2, 1], ["abs", 6, 4, 2, 1], ["reparto", 4, 5, 2, 1], ["asfalto", 6, 5, 2, 1]]),
    "rivales": ("Rivales", [["clasificacion", 0, 0, 6, 6], ["cerca", 6, 0, 6, 6]]),
    "mapa": ("Mapa", [["mapa", 0, 0, 8, 6], ["delante", 8, 0, 4, 2], ["detras", 8, 2, 4, 2], ["puesto", 8, 4, 2, 2], ["vuelta", 10, 4, 2, 2]]),
    "ingeniero": ("Ingeniero", [["plan", 0, 0, 8, 2], ["parada_vuelta", 8, 0, 2, 2], ["parada_litros", 10, 0, 2, 2], ["donde_pierdes", 0, 2, 6, 2], ["entrenador", 6, 2, 6, 2], ["b_HablarUnToque", 0, 4, 3, 1], ["b_Estrategia", 3, 4, 3, 1], ["b_Gasolina", 6, 4, 3, 1], ["b_Neumaticos", 9, 4, 3, 1], ["b_EnQuePuestoSalgo", 0, 5, 3, 1], ["b_PonParadaDelPlan", 3, 5, 3, 1], ["b_DondePierdoTiempo", 6, 5, 3, 1], ["b_Callar", 9, 5, 3, 1]]),
    "rally": ("Rally", [["marcha_velocidad", 0, 0, 4, 6], ["actual", 4, 0, 8, 2], ["tramo", 4, 2, 8, 1], ["nota_rally", 4, 3, 8, 3]]),
}


def limpiar(paginas):
    """Lo que llega de la pantalla, solo si vale: páginas con nombre y widgets que existen, dentro de la rejilla y sin pisarse."""
    buenas = []
    for p in paginas if isinstance(paginas, list) else []:
        if not isinstance(p, dict) or len(buenas) == MAX_PAGINAS:
            continue
        ident = p.get("id") if isinstance(p.get("id"), str) and UNA_PAGINA.fullmatch(p["id"]) else ""
        if not ident or any(b["id"] == ident for b in buenas):
            continue
        ocupadas, piezas = set(), []
        for z in p.get("piezas") if isinstance(p.get("piezas"), list) else []:
            if not isinstance(z, list) or len(z) not in (5, 6) or z[0] not in WIDGETS or not all(type(v) is int for v in z[1:5]) or len(piezas) == MAX_WIDGETS:
                continue
            _, x, y, w, h = z[:5]
            suyas = {(a, b) for a in range(x, x + w) for b in range(y, y + h)} if 0 < w <= COLUMNAS and 0 < h <= FILAS else set()
            if suyas and x >= 0 and y >= 0 and x + w <= COLUMNAS and y + h <= FILAS and not suyas & ocupadas:
                ocupadas |= suyas
                suyo = estilo_de_caja(z[5]) if len(z) == 6 else {}
                piezas.append([*z[:5], suyo] if suyo else z[:5])
        buenas.append({"id": ident, "nombre": " ".join(str(p.get("nombre") or "").split())[:16] or idioma.t("Mi página"), "piezas": piezas})
    return buenas


def pagina(h, piezas, estilo=None, con_radio=True):
    """estilo: el de la página. Cada widget puede llevar encima el suyo; si solo cambia los números, lo destacado va con ellos."""
    for cual, x, y, w, alto, *suyo in piezas:
        suyo = suyo[0] if suyo else {}
        if "numero" in suyo and "acento" not in suyo:
            suyo = {**suyo, "acento": suyo["numero"]}
        con_estilo(h, {**(estilo or {}), **suyo}, lambda: WIDGETS[cual]["dibuja"](h, *sitio(x, y, w, alto, con_radio)))


def catalogo():
    """Para el editor: qué widgets hay y cómo son de grandes."""
    return {"grupos": GRUPOS, "widgets": {k: {c: v[c] for c in ("grupo", "nombre", "w", "h", "min")} for k, v in WIDGETS.items()}, "plantillas": {k: {"nombre": a, "piezas": b, **(ASPECTOS["volante"]["pagina"] if k in VOLANTE else {})} for k, (a, b) in PLANTILLAS.items()}, "columnas": COLUMNAS, "filas": FILAS, "alto": [380 + HUECO, ALTO - TECHO - 12 + HUECO], "aspectos": ASPECTOS, "volante": VOLANTE}
