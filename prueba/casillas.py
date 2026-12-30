"""Los widgets del dashboard: los que se ponen a mano en las páginas propias.

Una página propia es una rejilla de 12 por 6 casillas, por encima de la radio. Cada widget sabe dibujarse en el hueco que le den.
La lista la lee también la pantalla del programa, que es donde se colocan."""
import re

import idioma
from tablero import ANCHO, AVANCE, AZUL, CAJA, CARRIL, CLARO, FONDO, J, C, P, ROJO, RELOJ, RUEDAS, S, SUAVE, VERDE, _mueve, _tiempo

COLUMNAS, FILAS, HUECO, IZQ, TECHO = 12, 6, 8, 12, 24
CASILLA_X, CASILLA_Y = (ANCHO - 2 * IZQ + HUECO) / COLUMNAS, (380 + HUECO) / FILAS
MAX_PAGINAS, MAX_WIDGETS = 8, 24
UNA_PAGINA = re.compile(r"m[0-9a-z]{1,8}")
GRUPOS = {"carrera": "Carrera", "tiempos": "Tiempos", "coche": "Coche", "ruedas": "Ruedas", "rivales": "Rivales", "ingeniero": "Ingeniero", "botones": "Botones", "lmu": "Le Mans Ultimate", "adorno": "Adorno"}
WIDGETS = {}


def sitio(x, y, w, h):
    """De casillas a puntos."""
    return round(IZQ + x * CASILLA_X, 1), round(TECHO + y * CASILLA_Y, 1), round(w * CASILLA_X - HUECO, 1), round(h * CASILLA_Y - HUECO, 1)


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
        _rotulo(hoja, x + 10, y + 5, an - 20, nombre, 12)
        alto = max(8, min(60, al - 36))
        hoja.barra(x + 10, y + 26 + (al - 34 - alto) / 2, an - 20, alto, valor, formula, hoja.acento if color == "acento" else color, tope, tope_formula)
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
for ident, nombre, ejemplo, de in (("lmu_tc_desliza", "TC, deslizamiento", "4", "mTCSlip"), ("lmu_tc_corte", "TC, corte", "5", "mTCCut"), ("lmu_migracion", "Migración de frenada", "2", "mMigration"), ("lmu_barra_del", "Barra delantera", "3", "mFrontAntiSway"), ("lmu_barra_tras", "Barra trasera", "2", "mRearAntiSway")):
    dato(ident, "lmu", nombre, ejemplo, f"if(isnull({L % (de + 'Max')},0)>0,format({L % de},'0'),'-')")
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
        h.rect(x, y0, w, al, CARRIL if yo else CAJA, 6, esta)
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
        h.rect(x, y0, w, al, CAJA, 6, esta)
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


PLANTILLAS = {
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
            if not isinstance(z, list) or len(z) != 5 or z[0] not in WIDGETS or not all(type(v) is int for v in z[1:]) or len(piezas) == MAX_WIDGETS:
                continue
            _, x, y, w, h = z
            suyas = {(a, b) for a in range(x, x + w) for b in range(y, y + h)} if 0 < w <= COLUMNAS and 0 < h <= FILAS else set()
            if suyas and x >= 0 and y >= 0 and x + w <= COLUMNAS and y + h <= FILAS and not suyas & ocupadas:
                ocupadas |= suyas
                piezas.append(list(z))
        buenas.append({"id": ident, "nombre": " ".join(str(p.get("nombre") or "").split())[:16] or idioma.t("Mi página"), "piezas": piezas})
    return buenas


def pagina(h, piezas):
    for cual, *hueco in piezas:
        WIDGETS[cual]["dibuja"](h, *sitio(*hueco))


def catalogo():
    """Para el editor: qué widgets hay y cómo son de grandes."""
    return {"grupos": GRUPOS, "widgets": {k: {c: v[c] for c in ("grupo", "nombre", "w", "h", "min")} for k, v in WIDGETS.items()}, "plantillas": {k: {"nombre": a, "piezas": b} for k, (a, b) in PLANTILLAS.items()}, "columnas": COLUMNAS, "filas": FILAS}
