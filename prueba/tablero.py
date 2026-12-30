"""El dashboard de Spotter IA para el volante, una pantalla aparte o el móvil: se dibuja aquí y SimHub lo abre como cualquier otro.

Diseño propio, 800 x 480. Abajo, en todas las páginas, la radio: qué hace el ingeniero y lo último que ha dicho.
Cada pieza lleva también un valor de ejemplo: es lo que a_la_vista la vista previa del programa y el editor de SimHub."""
import hashlib
import json
import re
import shutil
import socket
import uuid
import zipfile
from pathlib import Path

import idioma
from sobre_juego import MODELO, _degradado, _escribir, carpeta_de_simhub

NOMBRE = "Spotter IA - Dashboard"
ANCHO, ALTO = 800, 480
FONDO, CAJA, CARRIL, SUAVE, CLARO, ROJO, VERDE, AZUL = "0B0E12", "141920", "28313C", "9AA6B4", "EEF2F6", "FF5A4D", "3ECF6B", "4DA3FF"
# Las letras son de Google Fonts, de uso libre: las prepara marca/hacer_letras.py y sus licencias están en letras_licencias.txt.
LETRAS = json.loads(Path(__file__).with_name("letras.json").read_text(encoding="utf-8"))
ESTILOS = {"real": "3D real", "bloque": "3D macizo", "bisel": "3D pulido", "sombra": "Sombra", "contorno": "Contorno", "doble": "Doble contorno", "relieve": "Relieve", "neon": "Neón", "hueco": "Hueco", "luz": "Resplandor", "pegatina": "Pegatina", "placa": "Placa", "limpio": "Limpio"}
TEXTURAS = {"blanco": "Blanco", "uno": "Color 1", "dos": "Color 2", "fundido": "Fundido", "cromo": "Cromo", "oro": "Oro", "cepillado": "Aluminio", "carbono": "Carbono", "fuego": "Fuego", "hielo": "Hielo", "marmol": "Mármol", "camuflaje": "Camuflaje", "cuadros": "Cuadros",
            "rayas": "Rayas", "panal": "Panal", "trama": "Trama", "pintura": "Salpicaduras", "espacio": "Galaxia", "irisado": "Irisado", "cobre": "Cobre", "titanio": "Titanio quemado", "negro": "Negro mate", "oxido": "Óxido", "madera": "Madera", "escamas": "Escamas", "sol": "Rayos", "circuito": "Circuito impreso", "tartan": "Tartán", "topografico": "Curvas de nivel",
            "lava": "Lava", "diamante": "Diamante", "foto": "Tu imagen"}
MATERIALES = {"auto": "El de la textura", "mate": "Mate", "satinado": "Satinado", "metal": "Metal", "espejo": "Espejo"}
FRANJAS = {"colores": "Con tus colores", "oscura": "Oscura", "clara": "Clara", "llena": "Llena de color", "ninguna": "Sin franja"}
SITIOS = {"abajo": "Debajo del dorsal", "arriba": "Encima del dorsal", "junto": "Pegado al dorsal"}
# Lo que se ajusta con un deslizador: valor de serie, mínimo y máximo. Lo mismo para el dorsal que, acabado en «_nombre», para el nombre.
DE_PARTE = {"tam": (100, 50, 130), "separa": (0, -5, 40), "tex_tam": (100, 40, 300), "grosor": (100, 20, 300), "canto": (100, 0, 250), "inclina": (0, -30, 30)}
DE_FONDO = {"fondo_vel": (100, 50, 200), "fondo_brillo": (100, 30, 160), "fondo_cuantas": (100, 25, 200), "fondo_cola": (100, 40, 200), "fondo_grosor": (100, 50, 300)}
SENTIDOS = {"ambos": "A los dos lados", "izquierda": "Hacia la izquierda", "derecha": "Hacia la derecha"}
LOGOS = {"no": "Sin logo", "marca": "Spotter IA", "suyo": "Tu logo"}
# Cada página puede tener lo suyo. Vacío es lo general. «oscuro» y «cajas» van en tanto por ciento.
DE_PAGINA = {"fondo": "", "foto": "", "tema": "", "color": "", "color2": "", "color_texto": "", "oscuro": 45, "cajas": 85, "radio": True, "estilo": {}}
# Cómo son las cajas. Se elige para todas las páginas, para una o para un solo widget: lo que no se toca se hereda de lo de encima.
FORMAS = {"llena": "Llena", "marco": "Marco con título", "cristal": "Marco y relleno", "linea": "Raya debajo", "suelta": "Sin caja"}
LETRAS_DE_DATOS = ("cuadrada", "estrecha", "cartel", "ancha", "futuro", "espacio", "digital", "velocidad", "deporte", "clasica", "bloque", "plantilla", "corte", "circuito", "pixel", "comic")
MEDIDAS_DE_CAJA = {"esquinas": (8, 0, 40), "grosor": (2, 1, 8), "tam": (100, 60, 130)}
COLORES_DE_CAJA = {"numero": "Números", "titulo": "Títulos", "borde": "Borde", "caja": "Relleno", "acento": "Destacado"}
MOVIMIENTOS = {"brillo": "Brillo que pasa", "giro": "Se balancea", "latido": "Late", "flota": "Flota", "motor": "Vibra como un motor", "fallo": "Interferencias", "quieto": "Quieto"}
# Solo con el estilo «3D real»: el número gira en el espacio.
MOVIMIENTOS_3D = {"vuelta": "Vuelta completa", "peonza": "Peonza", "voltereta": "Voltereta", "orbita": "Cámara en órbita", "cifras": "Cifra a cifra", "ola": "Ola", "caida": "Cae y rebota", "acercar": "Se acerca y se aleja"}
# Los de luz se dibujan en la pantalla del programa (fondos.js) y llegan aquí hechos vídeo; los ligeros los mueve SimHub con cuatro piezas.
DE_LUZ = {"aristas": "Aristas", "estelas": "Estelas", "tunel": "Túnel de luz", "noche": "Pista de noche", "hiper": "Hipervelocidad", "chispas": "Chispas", "carbono": "Fibra de carbono", "bandera": "Bandera al viento", "panal": "Panal", "relieve": "Bloques", "humo": "Humo",
          "aurora": "Aurora", "lluvia": "Lluvia en el visor", "seda": "Seda", "laser": "Láseres", "ocaso": "Ocaso retro", "llamas": "Llamas", "foto": "Tu imagen"}
PIEZAS_DE_VIDEO = {"fondo.webm": 40_000_000, "fondo.mp4": 40_000_000, "fondo.jpg": 4_000_000, "numero.png": 6_000_000, "textura.jpg": 6_000_000, "logo.png": 3_000_000}
LIGEROS = {"franjas": "Franjas", "rafagas": "Ráfagas", "cuadros": "Bandera a cuadros", "flechas": "Flechas", "focos": "Focos", "ondas": "Ondas", "liso": "Liso"}
FONDOS = {**DE_LUZ, **LIGEROS}
# Fondo, cajas, carriles, letra pequeña y franja de la radio. El primero es el de siempre; los demás se cambian por él al acabar de dibujar.
TEMAS = {"noche": ("Noche", "0B0E12", "141920", "28313C", "9AA6B4", "11161C"), "negro": ("Negro puro", "000000", "0E0E10", "2A2A2E", "A6A6AE", "070708"), "azul": ("Azul marino", "06101F", "0E1B31", "24395C", "9FB2D1", "0A1527"),
         "verde": ("Verde inglés", "06130D", "0E2018", "23442F", "9FC2B0", "091A12"), "vino": ("Vino", "15090E", "251118", "4A2431", "CBA7B3", "1C0D13"), "morado": ("Morado", "0F0A1A", "1B1330", "382A5C", "B3A8D1", "140E24"), "grafito": ("Grafito", "17191C", "24272B", "40454C", "B7BDC5", "1D2023")}
CAMBIOS = {"no": "Nada", "barra": "La barra de arriba", "marco": "Los bordes", "fondo": "Toda la pantalla"}
PAGINAS = {"carrera": "Carrera", "coche": "Coche", "rivales": "Rivales", "mapa": "Mapa", "ingeniero": "Ingeniero", "rally": "Rally"}
RUEDAS = (("FrontLeft", "Delantera izq.", 88, 27.4, 86, 410), ("FrontRight", "Delantera der.", 91, 27.6, 84, 425),
          ("RearLeft", "Trasera izq.", 84, 26.9, 90, 320), ("RearRight", "Trasera der.", 86, 27.0, 89, 330))
J, C, P, S = "[DataCorePlugin.GameData.NewData.%s]", "[DataCorePlugin.Computed.%s]", "[PersistantTrackerPlugin.%s]", "[SpotterPlugin.%s]"
VUELTA = r"'m\\:ss\\.fff'"


def es_color(x):
    return isinstance(x, str) and bool(re.fullmatch(r"#[0-9a-fA-F]{6}", x))


def _luz(color):
    canal = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(int(color[i:i + 2], 16) / 255) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _entre(x, serie, minimo, maximo):
    try:
        return max(minimo, min(maximo, round(float(x))))
    except (TypeError, ValueError, OverflowError):
        return serie


def ajustes_de_espera(d):
    """Lo elegido para el dorsal, el nombre y su fondo, solo si vale."""
    r, uno = {}, lambda k, posibles, serie: d[k] if d.get(k) in posibles else serie
    for s, serie in (("", ("real", "blanco", "vuelta")), ("_nombre", ("limpio", "blanco", "quieto"))):
        r.update({k + s: uno(k + s, posibles, v) for (k, posibles), v in zip((("estilo", ESTILOS), ("textura", TEXTURAS), ("movimiento", {**MOVIMIENTOS_3D, **MOVIMIENTOS})), serie)})
        r.update({k + s: _entre(d.get(k + s), v[0], v[1], 200 if s and k == "tam" else v[2]) for k, v in DE_PARTE.items()})
        r["material" + s] = uno("material" + s, MATERIALES, "auto")
        r.update({k + s: d[k + s] if es_color(d.get(k + s)) else "" for k in ("color_a", "color_b", "color_lado")})
    r.update({k: _entre(d.get(k), *v) for k, v in DE_FONDO.items()})
    r.update({k: d[k] if es_color(d.get(k)) else "" for k in ("fondo_a", "fondo_b")})
    return {**r, "franja": uno("franja", FRANJAS, "colores"), "sitio_nombre": uno("sitio_nombre", SITIOS, "abajo"), "fondo_sentido": uno("fondo_sentido", SENTIDOS, "ambos"), "logo_espera": uno("logo_espera", LOGOS, "no"),
            **{k: d.get(k) in (True, 1, "1") for k in ("reloj_espera", "juego_espera")}, **{k: " ".join(str(d.get(k) or "").split())[:n] for k, n in (("texto_espera", 48), ("texto2_espera", 220))}}


def estilo_de_caja(d):
    """Solo lo que se ha tocado, y solo si vale."""
    d = d if isinstance(d, dict) else {}
    r = {k: d[k] for k, posibles in (("forma", FORMAS), ("letra", ("normal", *LETRAS_DE_DATOS))) if isinstance(d.get(k), str) and d[k] in posibles}
    r.update({k: _entre(d[k], *v) for k, v in MEDIDAS_DE_CAJA.items() if type(d.get(k)) in (int, float)})
    r.update({k: d[k] for k in COLORES_DE_CAJA if es_color(d.get(k))})
    return r


def ajustes_por_pagina(x, paginas):
    """Lo que cada página lleva distinto. De la que está como todas no se guarda nada."""
    r = {}
    for cual, d in x.items() if isinstance(x, dict) else ():
        if cual not in paginas or not isinstance(d, dict):
            continue
        q = {**DE_PAGINA, **{k: d[k] for k in ("color", "color2", "color_texto") if es_color(d.get(k))}, "oscuro": _entre(d.get("oscuro"), 45, 0, 90), "cajas": _entre(d.get("cajas"), 85, 30, 100), "radio": d.get("radio") is not False, "estilo": estilo_de_caja(d.get("estilo"))}
        q["tema"] = d["tema"] if d.get("tema") in TEMAS else ""
        fondo, foto = d.get("fondo"), d.get("foto")
        q["foto"] = foto if isinstance(foto, str) and re.fullmatch(r"[a-z0-9]{4,12}", foto) else ""
        q["fondo"] = fondo if fondo in DE_LUZ and fondo != "foto" or fondo == "foto" and q["foto"] or isinstance(fondo, str) and fondo[:2] == "t_" and fondo[2:] in TEXTURAS and fondo != "t_foto" else ""
        if q != DE_PAGINA:
            r[cual] = q
    return r


def _legible(color, caja=CAJA):
    """El mismo color, aclarado lo justo para que se lea sobre el fondo oscuro."""
    while (_luz(color) + 0.05) / (_luz(caja) + 0.05) < 4.5:
        color = "".join(f"{round(int(color[i:i + 2], 16) * 0.88 + 255 * 0.12):02X}" for i in (0, 2, 4))
    return color


def _tiempo(expresion):
    return f"if(timespantoseconds(isnull({expresion},secondstotimespan(0)))>0,format({expresion},{VUELTA}),'-')"


class Hoja:
    """Una página: va juntando piezas."""

    def __init__(self, acento, puro=None, segundo=None, nombre="", dorsal=""):
        self.piezas, self.acento, self.puro, self.segundo, self._n = [], acento, puro or acento, segundo or acento, 0
        self.nombre, self.dorsal, self.sobre = nombre, dorsal, FONDO if _luz(self.puro) > .18 else "FFFFFF"
        self.estilo, self.caja, self.luz_de_cambio, self.ya = {}, None, ("barra", "0>1", ROJO), "0>1"

    def _poner(self, tipo, x, y, w, h, ata=None, **mas):
        self._n += 1
        pieza = {"$type": f"{MODELO}{tipo}, SimHub.Plugins", "Name": f"{tipo}{self._n}", "Left": float(x), "Top": float(y), "Width": float(w), "Height": float(h), "Visible": True, **mas}
        if ata:
            pieza["Bindings"] = {k: {"Formula": {"Expression": f}, "Mode": 2, "TargetPropertyName": k} for k, f in ata.items()}
        self.piezas.append(pieza)
        return pieza

    def _con_forma(self, x, y, w, h, radio, relleno, ver, a_la_vista, fila=False):
        """Una caja con la forma y los colores que se hayan elegido. fila: es una línea de una tabla, y no lleva marco propio."""
        e, forma, suyo = self.estilo, self.estilo.get("forma", "llena"), self.estilo.get("caja", "")[1:].upper()
        fondo = "00FFFFFF" if forma in ("linea", "suelta") else "FF" + (FONDO if forma == "marco" and not suyo else suyo or relleno)
        p = self._poner("RectangleItem", x, y, w, h, {"Visible": ver} if ver else None, BackgroundColor="#" + fondo, IsRectangleItem=True, **({} if a_la_vista else {"Visible": False}))
        p["Name"], r = f"Caja{self._n}", 0 if forma == "linea" else min(e.get("esquinas", radio), int(min(w, h) / 2))
        borde = {k: r for k in ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight")} if r else {}
        if not fila and forma in ("marco", "cristal", "linea"):
            g = e.get("grosor", 2)
            borde.update({"BorderColor": "#FF" + (e.get("borde") or "#" + CLARO)[1:].upper(), **{k: g for k in (("BorderBottom",) if forma == "linea" else ("BorderTop", "BorderBottom", "BorderLeft", "BorderRight"))}})
        if borde:
            p["BorderStyle"] = borde
        return p

    def en_el_borde(self, y):
        """Si ese título va partiendo la raya de arriba de su caja."""
        return bool(self.caja) and self.estilo.get("forma") in ("marco", "cristal") and 0 <= y - self.caja[1] <= 10

    def muesca(self, texto):
        x, y, w, _ = self.caja
        letra = round(max(8, min(12, (w - 22) / (max(1, len(texto)) * .68))), 1)
        an = min(w - 14, len(texto) * letra * .68 + 10)
        self._poner("RectangleItem", round(x + (w - an) / 2, 1), y - 8, round(an, 1), 17, None, IsRectangleItem=True, BorderStyle={k: 4 for k in ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight")},
                    BackgroundColor="#FF" + self.estilo.get("caja", "#" + (FONDO if self.estilo["forma"] == "marco" else CAJA))[1:].upper())
        borde = self.estilo.get("borde")
        self.texto(x + 2, y - 9, w - 4, 18, texto, letra, SUAVE if self.estilo.get("titulo") or not borde else borde[1:].upper(), 1, None, True, dato=False)

    def rect(self, x, y, w, h, color=CAJA, radio=8, ver=None, a_la_vista=True, fila=False):
        if color == CAJA and radio:
            self.caja = None if fila else (x, y, w, h)
            if self.estilo:
                return self._con_forma(x, y, w, h, radio, CAJA, ver, a_la_vista, fila)
        borde = {"BorderStyle": {"RadiusTopLeft": radio, "RadiusTopRight": radio, "RadiusBottomLeft": radio, "RadiusBottomRight": radio}} if radio else {}
        return self._poner("RectangleItem", x, y, w, h, {"Visible": ver} if ver else None, BackgroundColor="#FF" + color, IsRectangleItem=True, **borde, **({} if a_la_vista else {"Visible": False}))

    def lamina(self, x, y, w, h, color, tapa, giro=0):
        """Un rectángulo de adorno, más o menos transparente (de 0 a 100) y girado."""
        return self._poner("RectangleItem", round(x, 1), y, w, h, None, BackgroundColor=f"#{round(tapa * 2.55):02X}{color}", IsRectangleItem=True, **({"Rotation": float(giro)} if giro else {}))

    def texto(self, x, y, w, h, texto, letra, color=CLARO, lado=0, formula=None, gorda=False, ajusta=False, arriba=False, tinta=None, ver=None, dato=True):
        """lado: 0 izquierda, 1 centro, 2 derecha. Los datos (en negrita, y que no sean una frase) llevan la letra y el tamaño elegidos."""
        familia, mas = "Segoe UI", {}
        if gorda and dato and not ajusta and self.estilo:
            m = LETRAS.get(self.estilo.get("letra"))
            letra = round(letra * self.estilo.get("tam", 100) / 100, 1)
            if m:   # al mismo ancho que la de siempre, para que quepa lo mismo
                letra = round(letra * min(1.25, .575 / max(m["anchos"][c] for c in "0123456789")), 1)
                letra = min(letra, round(h * .9 / m["alto"], 1))
                familia, mas = m["familia"], {"FontWeight": "Black" if m["peso"] >= 850 else "Normal", **({"FontStyle": "Italic"} if m["cursiva"] else {})}
        ata = {k: v for k, v in (("Text", formula), ("TextColor", tinta), ("Visible", ver)) if v}
        return self._poner("TextItem", x, y, w, h, ata, IsTextItem=True, Text=str(texto), Font=familia, FontSize=float(letra), TextColor="#FF" + color, BackgroundColor="#00FFFFFF",
                           HorizontalAlignment=lado, VerticalAlignment=0 if arriba else 1, **(mas or ({"FontWeight": "Bold"} if gorda else {})), **({"TextWrapping": 2} if ajusta else {}))

    def titulo(self, x, y, w, texto, lado=0):
        if self.en_el_borde(y):
            return self.muesca(idioma.t(texto).upper())
        self.texto(x, y, w, 20, idioma.t(texto).upper(), 13, SUAVE, lado)

    def dato(self, x, y, w, h, titulo, ejemplo, formula, letra=40, color=CLARO, tinta=None):
        self.rect(x, y, w, h)
        self.titulo(x + 12, y + 7, w - 24, titulo)
        baja = 12 if self.en_el_borde(y + 7) else 25
        self.texto(x + 12, y + baja, w - 24, h - baja - 5, ejemplo, letra, color, 1 if baja == 12 else 0, formula, True, tinta=tinta)

    def barra(self, x, y, w, h, valor, formula, color, tope=100, tope_formula=None):
        self._poner("LinearGaugeItem", x, y, w, h, {"Value": formula, **({"Maximum": tope_formula} if tope_formula else {})}, IsLinearGauge=True, GaugeOrientation=0, GaugeAlignment=0,
                    GaugeColor="#FF" + color, BackgroundColor="#FF" + CARRIL, Minimum=0.0, Maximum=float(tope), Value=float(valor))

    def boton(self, x, y, w, h, texto, accion):
        fuera, self.piezas = self.piezas, []
        self._con_forma(0, 0, w, h, 8, CARRIL, None, True) if self.estilo else self.rect(0, 0, w, h, CARRIL)
        self.texto(4, 0, w - 8, h, idioma.t(texto), 18, self.acento, 1, None, True, True)
        dentro, self.piezas = self.piezas, fuera
        self._poner("ButtonItem", x, y, w, h, SimulateKey=False, TriggerSimHubInputName="", TriggerAction="SpotterPlugin." + accion, PressedOpacity=60, BackgroundColor="#00FFFFFF", Childrens=dentro)

    # --- lo que se repite en todas las páginas --------------------------------------------------
    def marco(self, cambio="barra", cambio_a=0, cambio_color=ROJO, radio=True):
        rpm = f"isnull({J % 'Rpms'},0)/max(1,isnull({J % 'CarSettings_MaxRPM'},1))*100"
        # Cuándo cambiar: lo que diga SimHub para ese coche, o el tanto por ciento que se haya puesto a mano.
        ya = f"{rpm}>={cambio_a}" if cambio_a else f"isnull({J % 'CarSettings_RPMRedLineReached'},0)>0"
        self.luz_de_cambio, self.ya = (cambio, f"blink('spotter',70,{ya})", cambio_color), ya
        if cambio == "fondo":
            self.rect(0, 0, ANCHO, ALTO, cambio_color, 0, self.luz_de_cambio[1], False)
        self.barra(0, 0, ANCHO, 12, 78, rpm, self.acento)
        self.rect(0, 0, ANCHO, 12, cambio_color, 0, ya if cambio != "barra" else self.luz_de_cambio[1], False)
        if not radio:
            return
        # La radio.
        y = 414
        self.rect(0, y, ANCHO, ALTO - y, "11161C", 0)
        estado = f"isnull({S % 'Estado'},'')"
        self._poner("EllipseItem", 16, y + 15, 36, 36, {"FillColor": f"if({estado}='escuchando','#FF{ROJO}',if({estado}='hablando','#FF{self.acento}',if({estado}='pensando','#FF{AZUL}','#FF{CARRIL}')))"},
                    FillColor="#FF" + self.acento, EllipseColor="#FF" + CARRIL, EllipseThickness=3.0, BackgroundColor="#00FFFFFF")
        self.texto(68, y + 4, ANCHO - 84, 58, idioma.t("Vas 4. Müller detrás a ocho décimas y con gomas más nuevas."), 19, CLARO, 0, f"isnull({S % 'UltimaFrase'},'')", ajusta=True)

    def avisos(self):
        """Encima de todo: la luz de cambio, coche al lado y banderas."""
        cual, brilla, color = self.luz_de_cambio
        if cual == "fondo":   # por encima de las cajas, a medias: se ve de reojo y los datos se siguen leyendo
            self.rect(0, 0, ANCHO, ALTO, color, 0, brilla, False)["BackgroundColor"] = "#66" + color
        elif cual == "marco":
            for x, y, w, h in ((0, 0, ANCHO, 16), (0, ALTO - 16, ANCHO, 16), (0, 0, 16, ALTO), (ANCHO - 16, 0, 16, ALTO)):
                self.rect(x, y, w, h, color, 0, brilla, False)
        for dato, x, inicio, fin in (("SpotterCarLeft", 0, "0,0.5", "1,0.5"), ("SpotterCarRight", ANCHO - 90, "1,0.5", "0,0.5")):
            self._poner("GradientItem", x, 12, 90, 402, {"Visible": f"isnull({J % dato},0)>0"}, Color=_degradado(ROJO, 85, inicio, fin), BackgroundColor="#00FFFFFF", Visible=False)
        antes = []
        for dato, color, texto in (("Flag_Black", "F6F1EA", "Bandera negra"), ("Flag_Orange", "FF7A18", "Bandera naranja"), ("Flag_Yellow", "FFD21F", "Bandera amarilla"), ("Flag_Blue", AZUL, "Bandera azul"), ("Flag_Checkered", "F6F1EA", "Bandera a cuadros")):
            ver = " && ".join([f"isnull({J % dato},0)>0", *(f"isnull({J % x},0)<=0" for x in antes)])
            self.rect(0, 12, ANCHO, 34, color, 0, ver, False)
            self.texto(0, 12, ANCHO, 34, idioma.t(texto).upper(), 20, FONDO, 1, None, True, ver=ver)["Visible"] = False
            antes.append(dato)


def _marcha(h, x, y, w, alto):
    h.rect(x, y, w, alto)
    h.texto(x, y - 8, w, alto - 58, "4", 170, CLARO, 1, f"isnull({J % 'Gear'},'N')", True)
    h.texto(x, y + alto - 72, w, 46, "187", 40, h.acento, 1, f"format(isnull({J % 'SpeedLocal'},0),'0')", True)
    h.texto(x, y + alto - 28, w, 20, "km/h", 13, SUAVE, 1, f"if(isnull({J % 'SpeedLocalUnit'},'KMH')='MPH','mph','km/h')")


def carrera(h):
    pos, n, vuelta, total = (J % x for x in ("Position", "OpponentsCount", "CurrentLap", "TotalLaps"))
    h.dato(12, 24, 122, 92, "Puesto", "P4", f"if(isnull({pos},0)>0,'P'+format({pos},'0'),'-')", 44, h.acento)
    h.dato(142, 24, 122, 92, "Vuelta", "7/20", f"if(isnull({total},0)>1,format({vuelta},'0')+'/'+format({total},'0'),isnull({vuelta},'-'))", 34)
    for y, titulo, ejemplo, dato in ((124, "Última", "1:48.320", "LastLapTime"), (220, "Mejor", "1:47.600", "BestLapTime"), (316, "Actual", "0:41.250", "CurrentLapTime")):
        h.dato(12, y, 252, 88, titulo, ejemplo, _tiempo(J % dato), 42)
    _marcha(h, 272, 24, 256, 284)
    delta = f"isnull({P % 'SessionBestLiveDeltaSeconds'},0)"
    h.rect(272, 316, 256, 88)
    h.titulo(284, 323, 232, "Con tu mejor vuelta", 1)
    h.texto(272, 341, 256, 56, "-0.18", 44, VERDE, 1, f"format({delta},'+0.00;-0.00;0.00')", True, tinta=f"if({delta}<-0.005,'#FF{VERDE}',if({delta}>0.005,'#FF{ROJO}','#FF{CLARO}'))")
    quedan = f"isnull({C % 'Fuel_RemainingLaps'},0)"
    h.dato(536, 24, 122, 92, "Gasolina", "22.3", f"format(isnull({J % 'Fuel'},0),'0.0')", 34)
    h.dato(666, 24, 122, 92, "Para vueltas", "7.6", f"if({quedan}>0,format({quedan},'0.0'),'-')", 34, tinta=f"if({quedan}>0 && {quedan}<2,'#FF{ROJO}','#FF{CLARO}')")
    h.dato(536, 124, 252, 88, "Gasto por vuelta", "2.90", f"if(isnull({C % 'Fuel_LitersPerLap'},0)>0,format({C % 'Fuel_LitersPerLap'},'0.00'),'-')", 42)
    parar = f"isnull({S % 'HayQueParar'},0)>0"
    h.dato(536, 220, 252, 88, "Parar en la vuelta", "12", f"if({parar},{S % 'VueltaDeParada'},'-')", 42, h.acento)
    h.dato(536, 316, 122, 88, "Litros", "21", f"if({parar},{S % 'Repostar'},'-')", 38, h.acento)
    con = f"isnull({S % 'PuestoConGomas'},0)"
    h.dato(666, 316, 122, 88, "Saldrías", "P5", f"if({con}>0,'P'+format({con},'0'),'-')", 38, h.acento)


def coche(h):
    for i, (rueda, nombre, temp, presion, goma, freno) in enumerate(RUEDAS):
        x, y = 12 if i % 2 == 0 else 536, 24 if i < 2 else 220
        t, g = f"isnull({J % ('TyreTemperature' + rueda)},0)", f"isnull({J % ('TyreWear' + rueda)},0)"
        h.rect(x, y, 252, 184)
        h.titulo(x + 14, y + 8, 224, nombre)
        h.texto(x + 14, y + 28, 130, 62, f"{temp}°", 48, CLARO, 0, f"if({t}>0,format({t},'0')+'°','-')", True)
        h.texto(x + 128, y + 40, 110, 40, f"{goma} %", 26, SUAVE, 2, f"if({g}>0,format({g},'0')+' %','-')", True)
        h.barra(x + 14, y + 96, 224, 10, goma, g, VERDE)
        h.titulo(x + 14, y + 118, 110, "Presión")
        h.titulo(x + 128, y + 118, 110, "Freno", 2)
        p, f = f"isnull({J % ('TyrePressure' + rueda)},0)", f"isnull({J % ('BrakeTemperature' + rueda)},0)"
        h.texto(x + 14, y + 138, 110, 36, presion, 26, CLARO, 0, f"if({p}>0,format({p},'0.0'),'-')", True)
        h.texto(x + 128, y + 138, 110, 36, f"{freno}°", 26, CLARO, 2, f"if({f}>0,format({f},'0')+'°','-')", True)
    _marcha(h, 272, 24, 256, 230)
    for i, (titulo, ejemplo, dato, forma) in enumerate((("Agua", "92°", "WaterTemperature", "'0')+'°'"), ("Aceite", "104°", "OilTemperature", "'0')+'°'"), ("Asfalto", "31°", "RoadTemperature", "'0')+'°'"),
                                                        ("TC", "3", "TCLevel", "'0')"), ("ABS", "2", "ABSLevel", "'0')"), ("Reparto", "56.5", "BrakeBias", "'0.0')"))):
        x, y, v = 272 + 88 * (i % 3), 262 + 74 * (i // 3), f"isnull({J % dato},0)"
        h.rect(x, y, 80, 68)
        h.titulo(x, y + 5, 80, titulo, 1)
        h.texto(x, y + 24, 80, 40, ejemplo, 25, CLARO, 1, f"if({v}>0,format({v},{forma},'-')", True)


def rivales(h):
    for x, w, t, lado in ((24, 66, "Puesto", 0), (92, 300, "Piloto", 0), (396, 110, "En pista", 2), (518, 124, "Última", 2), (650, 124, "Mejor", 2)):
        h.titulo(x, 20, w, t, lado)
    gente = ((-3, "1", "Rossi", "-7.5", "1:48.000", "1:47.000"), (-2, "2", "Dupont", "-5.0", "1:48.100", "1:47.100"), (-1, "3", "García", "-2.5", "1:48.200", "1:47.200"), (0, "4", idioma.t("Tú"), "", "1:48.320", "1:47.600"),
             (1, "5", "Müller", "+0.8", "1:48.400", "1:47.400"), (2, "6", "Smith", "+5.0", "1:48.500", "1:47.500"), (3, "7", "Tanaka", "+8.2", "1:49.100", "1:48.300"))
    for i, (quien, puesto, nombre, hueco, ultima, mejor) in enumerate(gente):
        y, yo = 42 + i * 53, quien == 0
        cual = f"getopponentleaderboardposition_aheadbehind({quien})"
        esta = f"{cual}>0"
        h.rect(12, y, 776, 48, "2B2410" if yo else CAJA, 8, esta, fila=True)
        color, cerca = h.acento if yo else CLARO, f"abs(isnull(driverrelativegaptoplayer({cual}),99))<=1"
        h.texto(24, y, 60, 48, puesto, 26, color, 0, f"if({esta},isnull(driverposition({cual}),'-'),'')", True)
        h.texto(92, y, 300, 48, nombre, 22, color, 0, f"if({esta},isnull(drivername({cual}),'')+if(isnull(driveriscarinpitlane({cual}),false),'  ·  BOX',''),'')")
        if not yo:
            h.texto(396, y, 110, 48, hueco, 26, h.acento if hueco == "+0.8" else CLARO, 2, f"if({esta},format(isnull(driverrelativegaptoplayer({cual}),0),'+0.0;-0.0;0.0'),'')", True, tinta=f"if({cerca},'#FF{h.acento}','#FF{CLARO}')")
        for x, ejemplo, funcion in ((518, ultima, "driverlastlap"), (650, mejor, "driverbestlap")):
            h.texto(x, y, 124, 48, ejemplo, 21, color if yo else SUAVE, 2, f"if({esta},{_tiempo(f'{funcion}({cual})')},'')")


def mapa(h):
    punto = lambda color, radio, letra: {"LabelFont": "Segoe UI", "LabelFontSize": 15.0, "LabelColor": "#FF" + letra, "DotColor": "#FF" + color, "DotBorderThickness": 2.0, "DotBordercolor": "#FF" + FONDO, "DotRadius": radio}
    h.rect(12, 24, 516, 380)
    h._poner("GeneratedMapItem", 24, 36, 492, 356, BaseMapScale=1.0, SpeedUnzoomEnabled=False, CursorColor="#FF" + h.acento, DisplayScale=1.0, MapShadow=False, MinimumTrackWidth=5.0, PlayerPulse=False,
             OpponentStyle=punto(SUAVE, 24.0, FONDO), PlayerStyle=punto(h.acento, 30.0, FONDO), StartLine={"Color": "#FF" + CLARO, "Enabled": True, "Height": 26.0, "Width": 4.0},
             TrackBorderColor="#FF" + CARRIL, TrackBorderWidth=2.0, TrackColor="#FF" + SUAVE, TrackWidth=8.0, BackgroundColor="#00FFFFFF")
    for y, titulo, quien, nombre, hueco in ((24, "Por delante", -1, "García", "2.5"), (154, "Por detrás", 1, "Müller", "0.8")):
        cual = f"getopponentleaderboardposition_aheadbehind({quien})"
        h.rect(536, y, 252, 122)
        h.titulo(550, y + 8, 224, titulo)
        h.texto(550, y + 28, 224, 30, nombre, 21, CLARO, 0, f"if({cual}>0,isnull(drivername({cual}),''),'-')")
        h.texto(550, y + 58, 224, 56, hueco + " s", 42, h.acento if quien == 1 else CLARO, 0, f"if({cual}>0,format(abs(isnull(driverrelativegaptoplayer({cual}),0)),'0.0')+' s','')", True,
                tinta=f"if(abs(isnull(driverrelativegaptoplayer({cual}),99))<=1,'#FF{h.acento}','#FF{CLARO}')")
    pos = J % "Position"
    h.dato(536, 284, 122, 120, "Puesto", "P4", f"if(isnull({pos},0)>0,'P'+format({pos},'0'),'-')", 46, h.acento)
    h.dato(666, 284, 122, 120, "Vuelta", "7", f"isnull({J % 'CurrentLap'},'-')", 46)


def ingeniero(h):
    frase = lambda x, y, w, alto, titulo, ejemplo, dato: (h.rect(x, y, w, alto), h.titulo(x + 14, y + 8, w - 28, titulo),
                                                          h.texto(x + 14, y + 30, w - 28, alto - 36, idioma.t(ejemplo), 19, CLARO, 0, f"isnull({S % dato},'')", ajusta=True, arriba=True))
    frase(12, 24, 516, 92, "Plan del ingeniero", "Paramos al final de la vuelta 12. Repostamos 21. Gomas: no hace falta cambiarlos.", "Plan")
    frase(12, 124, 254, 100, "Dónde más pierdes", "Curva 5: 0,3 s, frenas 12 metros antes", "DondePierdes")
    frase(274, 124, 254, 100, "Entrenador", "Curva 5: aceleras 46 metros tarde.", "Curva")
    for y, titulo, dato, ejemplo in ((24, "Con gomas", "PuestoConGomas", "P6"), (124, "Sin gomas", "PuestoSinGomas", "P5")):
        v = f"isnull({S % dato},0)"
        h.dato(536, y, 122, 92 if y == 24 else 100, titulo, ejemplo, f"if({v}>0,'P'+format({v},'0'),'-')", 40, h.acento)
    h.dato(666, 24, 122, 92, "Tu nota", "83", f"if(isnull({S % 'Nota'},0)>0,{S % 'Nota'},'-')", 40)
    h.dato(666, 124, 122, 100, "Tu récord", "1:46.9", f"isnull({S % 'Record'},'-')", 24)
    for i, (texto, accion) in enumerate((("Hablar", "HablarUnToque"), ("Plan", "Estrategia"), ("Gasolina", "Gasolina"), ("Neumáticos", "Neumaticos"), ("¿En qué puesto salgo?", "EnQuePuestoSalgo"),
                                         ("Pon la parada del plan", "PonParadaDelPlan"), ("¿Dónde pierdo tiempo?", "DondePierdoTiempo"), ("Callar", "Callar"))):
        h.boton(12 + 196 * (i % 4), 232 + 88 * (i // 4), 188, 80, texto, accion)


# SimHub no traduce el reloj ni la posición de Assetto Corsa Rally: se cogen de sus datos en bruto.
EN_ACR, CRUDO = "[DataCorePlugin.CurrentGame]='AssettoCorsaRally'", "[DataCorePlugin.GameRawData.%s]"
AVANCE = f"if({EN_ACR},if(isnull({CRUDO % 'StaticInfo.TrackSplineLength'},0)>0,isnull({CRUDO % 'Graphics.DistanceTraveled'},0)/isnull({CRUDO % 'StaticInfo.TrackSplineLength'},1)*100,0),isnull({J % 'TrackPositionPercent'},0)*100)"
RELOJ = f"if({EN_ACR},isnull({CRUDO % 'Graphics.CurrentTime'},'-'),{_tiempo(J % 'CurrentLapTime')})"


def rally(h):
    _marcha(h, 12, 24, 252, 380)
    h.rect(272, 24, 516, 124)
    h.titulo(286, 32, 488, "Tiempo del tramo")
    h.texto(286, 52, 488, 92, "3:41.250", 72, h.acento, 0, RELOJ, True)
    avance = AVANCE
    h.rect(272, 156, 516, 82)
    h.titulo(286, 164, 380, "Lo que llevas de tramo")
    h.texto(660, 162, 114, 30, "62 %", 22, CLARO, 2, f"format({avance},'0')+' %'", True)
    h.barra(286, 204, 488, 16, 62, avance, h.acento)
    h.rect(272, 246, 516, 158)
    h.titulo(286, 254, 488, "Frenos")
    for i, (rueda, nombre, *_, freno) in enumerate(RUEDAS):
        x, y, f = 286 + 250 * (i % 2), 278 + 62 * (i // 2), f"isnull({J % ('BrakeTemperature' + rueda)},0)"
        h.texto(x, y, 130, 54, idioma.t(nombre), 16, SUAVE)
        h.texto(x + 128, y, 104, 54, f"{freno}°", 30, CLARO, 2, f"if({f}>0,format({f},'0')+'°','-')", True)


def _mueve(pieza, **formulas):
    """Ata propiedades a una cuenta con la hora. Va en JavaScript, que es donde SimHub deja leer los milisegundos."""
    pieza["Bindings"] = {k: {"Formula": {"Interpreter": 1, "Expression": f"return {f};"}, "Mode": 2, "TargetPropertyName": k} for k, f in formulas.items()}


def _ciclo(tarda, sale=0.0):
    """De 0 a 1 cada tantos segundos."""
    return f"((Date.now()/{round(tarda * 1000)}+{sale})%1)"


def _franjas(h, animado):
    # Cada una: color, ancho, cuánto tapa, segundos que tarda en cruzar y desde dónde sale (de 0 a 1).
    for color, ancho, tapa, tarda, sale in ((h.puro, 210, 55, 26, .02), (h.segundo, 150, 60, 26, .30), (h.puro, 70, 85, 26, .47), (h.segundo, 260, 35, 26, .62), (h.puro, 34, 95, 26, .90),
                                            (CLARO, 5, 70, 9, .15), (CLARO, 3, 45, 7, .55), (h.puro, 9, 100, 11, .8)):
        largo, p = ANCHO + 900, h.lamina(0, -160, ancho, 800, color, tapa, 24)
        p["Left"] = round(sale * largo - 450 - ancho / 2, 1)
        if animado:
            _mueve(p, Left=f"{_ciclo(tarda, sale)}*{largo}-{450 + ancho // 2}")


def _rafagas(h, animado):
    """Líneas tumbadas que pasan hacia atrás, unas más deprisa que otras."""
    for k in range(20):
        ancho, alto, sale = (90, 160, 260, 380)[k * 7 % 4], (2, 3, 5, 9, 16)[k * 3 % 5], round(k * .618 % 1, 3)
        p = h.lamina(0, 14 + k * 23, ancho, alto, (h.puro, h.segundo, CLARO, h.puro)[k % 4], (90, 80, 40, 60)[k % 4])
        p["Left"] = round((1 - sale) * (ANCHO + ancho) - ancho, 1)
        if animado:
            _mueve(p, Left=f"(1-{_ciclo(2.2 + k * 5 % 7 * .55, sale)})*{ANCHO + ancho}-{ancho}")


def _capa(h, x, y, w, alto, dibujar):
    """Varias piezas que se mueven juntas: así SimHub calcula una posición y no treinta."""
    fuera, h.piezas = h.piezas, []
    dibujar()
    dentro, h.piezas = h.piezas, fuera
    return h._poner("Layer", x, y, w, alto, Group=True, BackgroundColor="#00FFFFFF", Childrens=dentro)


def _cuadros(h, animado):
    lado = 80
    def dibujar():
        for fila in range(6):
            for col in range(fila % 2, ANCHO // lado + 4, 2):
                h.lamina(col * lado, fila * lado, lado, lado, h.puro if fila < 3 else h.segundo, 62 - fila * 6)
    p = _capa(h, -2 * lado, 0, ANCHO + 4 * lado, ALTO, dibujar)
    if animado:
        _mueve(p, Left=f"{_ciclo(5)}*{2 * lado}-{2 * lado}")


def _flechas(h, animado):
    paso = 220
    def dibujar():
        for k in range(ANCHO // paso + 3):
            for color, dx, ancho in ((h.puro, 0, 54), (h.segundo, 88, 26)):
                for y, giro in ((-60, -30), (225, 30)):
                    h.lamina(k * paso + dx, y, ancho, 330, color, 62, giro)
    p = _capa(h, -2 * paso, 0, ANCHO + 4 * paso, ALTO, dibujar)
    if animado:
        _mueve(p, Left=f"{_ciclo(3.6)}*{paso}-{2 * paso}")


def _focos(h, animado):
    for k, (x, color) in enumerate(((60, h.puro), (300, h.segundo), (500, h.puro), (740, h.segundo))):
        for ancho, tapa in ((150, 26), (70, 45)):
            p = h.lamina(x - ancho / 2, -420, ancho, 1300, color, tapa, (-22, 14, -10, 24)[k])
            if animado:
                _mueve(p, Rotation=f"Math.sin(Date.now()/{(2300, 3100, 2700, 1900)[k]}+{k * 1.7})*34")


def _ondas(h, animado):
    """Anillos quietos que se encienden por turno, de dentro a fuera."""
    for k in range(9):
        r = 60 + k * 62
        p = h._poner("EllipseItem", ANCHO / 2 - r, 165 - r, 2 * r, 2 * r, None, FillColor="#00FFFFFF", EllipseColor="#FF" + (h.puro, h.segundo)[k % 2], EllipseThickness=16.0, BackgroundColor="#00FFFFFF",
                     Opacity=float((80, 55, 30, 15, 60, 85, 50, 25, 12)[k]))
        if animado:
            _mueve(p, Opacity=f"10+80*Math.pow(Math.max(0,Math.sin(Date.now()/520-{round(k * .75, 2)})),2)")


DIBUJA_FONDO = {"franjas": _franjas, "rafagas": _rafagas, "cuadros": _cuadros, "flechas": _flechas, "focos": _focos, "ondas": _ondas, "liso": lambda h, animado: None}


# El juego que hay puesto en SimHub, en corto: para la etiqueta de la pantalla de espera.
SIGLAS = {"AssettoCorsa": "AC", "AssettoCorsaCompetizione": "ACC", "AssettoCorsaRally": "ACR", "AssettoCorsaEVO": "EVO", "IRacing": "iR", "LMU": "LMU", "RFactor2": "rF2", "Automobilista2": "AMS2", "RRRE": "RRE",
          "EAWRC23": "WRC", "CodemastersDirtRally2": "DR2", "RBR": "RBR", "BeamNgDrive": "BNG"}


def espera(h, nombre="", dorsal="", animado=True, fondo="aristas", video="", con_mp4=False, reloj_espera=False, juego_espera=False, logo_espera="no", texto_espera="", texto2_espera="", **_):
    """La pantalla de espera. El dorsal y el nombre los dibuja la pantalla del programa (dorsales.js): con un fondo de luz van dentro del vídeo, y con uno ligero, en una imagen encima.
    video: el nombre con el que se guarda. con_mp4: en el escritorio SimHub usa el reproductor de Windows, que siempre abre MP4 y WebM solo a veces, pero solo mira el
    campo del WebM. Ahí va el MP4: a los navegadores les da igual cómo se llame."""
    if fondo in DE_LUZ:
        # Debajo, la foto: es lo que se ve mientras carga el vídeo, si el aparato no lo abre o si no lo quiere en movimiento.
        h._poner("ImageItem", 0, 0, ANCHO, ALTO, None, Image="fondo", AutoSize=False, BackgroundColor="#00FFFFFF")
        if animado:
            h._poner("VideoItem", 0, 0, ANCHO, ALTO, None, WebMVideo=f"{video or 'fondo'}.{'mp4' if con_mp4 else 'webm'}", MP4VideoFallback=f"{video or 'fondo'}.mp4", LoopVideo=True, BackgroundColor="#00FFFFFF")
    else:
        DIBUJA_FONDO[fondo](h, animado)
        h._poner("GradientItem", 0, 0, ANCHO, ALTO, None, Color=_degradado(FONDO, 80, "0.5,1", "0.5,0"), BackgroundColor="#00FFFFFF")
        h._poner("ImageItem", 0, 0, ANCHO, ALTO, None, Image="numero", AutoSize=False, BackgroundColor="#00FFFFFF")
    if reloj_espera:
        h.texto(650, 12, 126, 30, "21:45", 22, CLARO, 2, "format([DataCorePlugin.CurrentDateTime],'HH:mm')", True)
    if juego_espera:
        juego = "'SIM'"
        for k, v in SIGLAS.items():
            juego = f"if([DataCorePlugin.CurrentGame]='{k}','{v}',{juego})"
        h.rect(24, 418, 62, 40, ROJO, 8)
        h.texto(24, 418, 62, 40, "AC", 20, "FFFFFF", 1, juego, True)
    if juego_espera or logo_espera != "no" or texto_espera or texto2_espera:
        return   # abajo ya hay de sobra
    h.texto(24, 436, 400, 30, "SPOTTER IA" if nombre or dorsal else "", 17, CLARO, 0, None, True)
    nota = f"isnull({S % 'Nota'},0)"
    h.texto(376, 436, 400, 30, idioma.t("Tu nota") + ": 83", 17, CLARO, 2, f"if({nota}>0,'{idioma.t('Tu nota')}: '+format({nota},'0'),'')", True)


def aviso_de_paradas(h):
    """Cuando el ingeniero tiene varios planes, el esquema sale solo encima de la página que haya. El programa dice cuándo y cuánto."""
    import casillas
    ver = f"isnull({S % 'EsquemaALaVista'},0)>0"
    h.rect(0, 12, ANCHO, 402, FONDO, 0, ver, False)   # aparte: SimHub recorta un poco las capas y por debajo asomaba la página
    def dibujar():
        casillas.paradas(h, 12, 12, ANCHO - 24, 326)
        h.texto(24, 344, 500, 44, idioma.t("Toca un plan y el ingeniero lo sigue."), 16, SUAVE)
        h.boton(ANCHO - 200, 346, 188, 44, "Cerrar", "OcultarEsquema")
    p = _capa(h, 0, 12, ANCHO, 402, dibujar)
    p.update(Visible=False, Bindings={"Visible": {"Formula": {"Expression": ver}, "Mode": 2, "TargetPropertyName": "Visible"}})


def _con_tema(panel, tema, texto):
    """Cambia los colores de la casa por los del tema, en las piezas y dentro de las fórmulas."""
    nuevos = dict(zip(TEMAS["noche"][1:], TEMAS[tema][1:]))
    nuevos[CLARO] = _legible(texto, TEMAS[tema][2])
    return json.loads(re.sub(r"(?<=#[0-9A-F]{2})(?:" + "|".join(nuevos) + r")\b", lambda m: nuevos[m.group()], json.dumps(panel)))


DIBUJOS = {"carrera": carrera, "coche": coche, "rivales": rivales, "mapa": mapa, "ingeniero": ingeniero, "rally": rally}


NOMBRE_PRUEBA = "Spotter IA - Prueba"
DEL_JUEGO = re.compile(r"\[(?:DataCorePlugin\.GameData\.NewData|DataCorePlugin\.Computed|PersistantTrackerPlugin)\.(\w+)\]")


def crear_de_prueba(**eleccion):
    """Las mismas páginas, leyendo los datos inventados del modo de prueba: SimHub no deja meter los suyos sin un juego abierto."""
    panel, ficha = crear(**eleccion)
    texto = DEL_JUEGO.sub(lambda m: f"[SpotterPlugin.T_{m[1]}]", json.dumps(panel))
    panel = json.loads(texto)
    paginas = panel["Screens"][1:]   # sin la de espera: no hay juego, y saldría siempre esa
    for i, p in enumerate(paginas):
        p.update(InGameScreen=True, IdleScreen=True, ScreenId=str(uuid.uuid5(uuid.NAMESPACE_URL, f"spotter-ia/prueba/{i}")))
    ficha = {**ficha, "Title": NOMBRE_PRUEBA, "ScreenCount": float(len(paginas)), "InGameScreensIndexs": list(range(len(paginas))), "IdleScreensIndexs": list(range(len(paginas))), "MainPreviewIndex": 0}
    panel.update(Id=str(uuid.uuid5(uuid.NAMESPACE_URL, "spotter-ia/prueba/panel")), Screens=paginas, Metadata=ficha)
    return panel, ficha


def _letras_que_lleva(eleccion):
    estilos = [eleccion.get("aspecto") or {}, *(p.get("estilo") or {} for p in (eleccion.get("por_pagina") or {}).values()), *(z[5] for p in eleccion.get("propias") or () for z in p["piezas"] if len(z) > 5)]
    return {e["letra"] for e in estilos if e.get("letra") in LETRAS}


def _poner_letras(simhub, eleccion):
    """SimHub busca las letras en DashFonts y las lee al arrancar. Devuelve si ha hecho falta poner alguna."""
    nuevas = False
    for m in (LETRAS[k] for k in _letras_que_lleva(eleccion)):
        destino = simhub / "DashFonts" / f"SpotterIA_{m['archivo']}"
        if not destino.is_file():
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(__file__).with_name(m["archivo"]), destino)
            nuevas = True
    return nuevas


def poner_prueba(datos, **eleccion):
    carpeta, hechas = carpeta_de_simhub(datos) / "DashTemplates" / NOMBRE_PRUEBA, Path(datos) / "tablero"
    panel, ficha = crear_de_prueba(**eleccion)
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        _poner_letras(carpeta_de_simhub(datos), eleccion)
        _imagenes(carpeta, panel, {**{x.name: x.read_bytes() for x in hechas.glob("sim_*.png")}, **fondos_de_pagina(hechas, eleccion.get("por_pagina"), eleccion.get("paginas"))}, NOMBRE_PRUEBA)
        _escribir(carpeta / (NOMBRE_PRUEBA + ".djson"), panel)
        _escribir(carpeta / (NOMBRE_PRUEBA + ".djson.metadata"), ficha)
    except PermissionError:
        raise RuntimeError("Windows no me deja escribir en la carpeta de SimHub.") from None


def _con_fondo(piezas, cual, cajas):
    """La imagen de la página, debajo de todo, y sus cajas a medio tapar para que se vea."""
    h = Hoja(CLARO)
    h._poner("ImageItem", 0, 0, ANCHO, ALTO, None, Image="pag_" + cual, AutoSize=False, BackgroundColor="#00FFFFFF")
    h.piezas[0]["Name"] = "FondoDeLaPagina"
    for p in piezas:
        if p["$type"].startswith(MODELO + "RectangleItem") and (p["BackgroundColor"] in ("#FF" + CAJA, "#FF11161C") or p["Name"].startswith("Caja") and p["BackgroundColor"].startswith("#FF")):
            p["BackgroundColor"] = f"#{round(cajas * 2.55):02X}{p['BackgroundColor'][3:]}"
    return h.piezas + piezas


def _tenir(piezas, estilo):
    """Los números, los títulos y lo destacado, del color elegido. También dentro de las fórmulas."""
    nuevos = {a: estilo[k][1:].upper() for a, k in ((CLARO, "numero"), (SUAVE, "titulo")) if k in estilo}
    if not nuevos:
        return piezas
    return json.loads(re.sub(r"(?<=#FF)(?:" + "|".join(nuevos) + r")\b", lambda m: nuevos[m.group()], json.dumps(piezas)))


def con_estilo(h, estilo, dibujar):
    """Dibuja algo con ese estilo y deja la hoja como estaba."""
    antes, fuera, h.piezas, h.caja = (h.estilo, h.acento), h.piezas, [], None
    h.estilo = estilo
    if "acento" in estilo:
        h.acento = _legible(estilo["acento"][1:].upper(), CAJA)
    dibujar()
    (h.estilo, h.acento), h.piezas = antes, fuera + _tenir(h.piezas, estilo)


def crear(color="#ffb000", color2="#2f6fd0", paginas=None, propias=(), por_pagina=None, tema="noche", color_texto="#" + CLARO, cambio="barra", cambio_a=0, cambio_color="#" + ROJO, paradas_solas=True, aspecto=None, **de_espera):
    import casillas   # usa las medidas y los colores de aquí
    puro, segundo, propias = color[1:].upper(), color2[1:].upper(), {p["id"]: p for p in propias}
    paginas = [p for p in dict.fromkeys(paginas or PAGINAS) if p in PAGINAS or p in propias] or ["carrera"]
    ident = lambda que: str(uuid.uuid5(uuid.NAMESPACE_URL, "spotter-ia/tablero/" + que))
    pantallas = []
    for cual in ["espera", *paginas]:
        suyo = {**DE_PAGINA, **((por_pagina or {}).get(cual) or {})}
        el_tema, el_texto, uno, dos = suyo["tema"] or tema, suyo["color_texto"] or color_texto, suyo["color"][1:].upper() or puro, suyo["color2"][1:].upper() or segundo
        h = Hoja(_legible(uno, TEMAS[el_tema][2]), uno, dos, de_espera.get("nombre", ""), de_espera.get("dorsal", ""))
        if cual == "espera":
            espera(h, **de_espera)
        else:
            con_radio, suyas = suyo["radio"] or cual not in propias, {**(aspecto or {}), **suyo["estilo"]}
            h.marco(cambio, cambio_a, cambio_color[1:].upper(), con_radio)
            if cual in propias:
                casillas.pagina(h, propias[cual]["piezas"], suyas, con_radio)
            else:
                con_estilo(h, suyas, lambda: DIBUJOS[cual](h))
            if paradas_solas and cual != "rally":
                aviso_de_paradas(h)
            h.avisos()
        if suyo["fondo"]:
            h.piezas = _con_fondo(h.piezas, cual, suyo["cajas"])
        pantallas.append(_con_tema({"Name": propias[cual]["nombre"] if cual in propias else idioma.t(PAGINAS.get(cual, "Espera")), "InGameScreen": cual != "espera", "IdleScreen": cual == "espera", "PitScreen": False, "ScreenId": ident(cual),
                          "IsForegroundLayer": False, "IsBackgroundLayer": False, "BackgroundColor": "#FF" + FONDO, "Items": h.piezas}, el_tema, el_texto[1:].upper()))
        if cual != "espera":   # cuando el ingeniero pide una página, las demás se apagan un momento y SimHub salta a ella
            pantallas[-1]["ScreenEnabledExpression"] = {"Expression": f"if(isnull({S % 'PaginaPedida'},0)=0,1,if(isnull({S % 'PaginaPedida'},0)={len(pantallas) - 1},1,0))"}
    ficha = {"Title": NOMBRE, "Author": "Spotter IA", "Description": "Carrera, coche, rivales, mapa, rally y tu ingeniero.", "ScreenCount": float(len(pantallas)), "InGameScreensIndexs": list(range(1, len(pantallas))),
             "IdleScreensIndexs": [0], "PitScreensIndexs": [], "MainPreviewIndex": 1, "IsOverlay": False, "Width": float(ANCHO), "Height": float(ALTO), "MetadataVersion": 2.0}
    panel = {"Version": 2, "Id": ident("panel"), "BaseHeight": ALTO, "BaseWidth": ANCHO, "BackgroundColor": "#FF" + TEMAS[tema][1], "Screens": pantallas, "ShowOnScreenControls": True, "IsOverlay": False,
            "EnableClickThroughOverlay": True, "EnableOnDashboardMessaging": True, "Metadata": ficha}
    return panel, ficha


def direccion():
    """Dónde lo abre un móvil de la misma red. Preguntar por la salida no manda nada: solo dice qué dirección usaría Windows."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return f"http://{s.getsockname()[0]}:8888/Dash"
    except OSError:
        return ""


def puesto(datos):
    try:
        return (carpeta_de_simhub(datos) / "DashTemplates" / NOMBRE / (NOMBRE + ".djson")).is_file()
    except (RuntimeError, OSError):
        return False


def cambia_solo(datos):
    """Si el dashboard que hay puesto ya entiende que le pidan una página."""
    try:
        return "PaginaPedida" in (carpeta_de_simhub(datos) / "DashTemplates" / NOMBRE / (NOMBRE + ".djson")).read_text(encoding="utf-8")
    except (RuntimeError, OSError):
        return False


def fondos_de_pagina(hechas, por_pagina, paginas):
    """Las imágenes de fondo de las páginas que la llevan."""
    r = {}
    for cual, x in (por_pagina or {}).items():
        if x.get("fondo") and cual in (paginas or PAGINAS):
            if not (hechas / f"pag_{cual}.jpg").is_file():
                raise RuntimeError("Falta dibujar el fondo. Vuelve a pulsar el botón.")
            r[f"pag_{cual}.jpg"] = (hechas / f"pag_{cual}.jpg").read_bytes()
    return r


def guardar_pieza(datos, nombre, cuerpo):
    """Lo que dibuja la pantalla del programa y necesita el dashboard: el vídeo del fondo y su foto."""
    firmas = {"webm": b"\x1a\x45\xdf\xa3", "mp4": b"ftyp", "jpg": b"\xff\xd8\xff", "png": b"\x89PNG"}
    tope = 60_000 if re.fullmatch(r"sim_[a-z0-9]{2,12}\.png", nombre) else 4_000_000 if re.fullmatch(r"(?:pag|foto)_[a-z0-9]{1,12}\.jpg", nombre) else PIEZAS_DE_VIDEO.get(nombre, 0)
    if not 0 < len(cuerpo) <= tope or firmas[nombre[-4:].strip(".")] not in cuerpo[:12]:
        raise ValueError("Esa pieza del dashboard no vale.")
    carpeta = Path(datos) / "tablero"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / nombre).write_bytes(cuerpo)
    if nombre == "fondo.jpg":   # es lo primero que llega: el MP4 de otra vez no vale para este fondo
        (carpeta / "fondo.mp4").unlink(missing_ok=True)


def _imagenes(carpeta, panel, imagenes, nombre=NOMBRE):
    """SimHub guarda las imágenes de un dashboard en un ZIP al lado, y en él apunta cuáles son."""
    zip_ = carpeta / (nombre + ".djson.ressources")
    panel["Images"] = [{"Name": n.rpartition(".")[0], "Extension": "." + n.rpartition(".")[2], "Modified": False, "Optimized": True, "Width": ANCHO, "Height": ALTO, "Length": len(b), "MD5": hashlib.md5(b).hexdigest()} for n, b in imagenes.items()]
    if not imagenes:
        return zip_.unlink(missing_ok=True)
    with zipfile.ZipFile(zip_, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in imagenes.items():
            z.writestr(n, b)


def poner(datos, **eleccion):
    """Escribe el dashboard en la carpeta de SimHub, con las piezas que ya ha mandado la pantalla. Devuelve si hay que reiniciar SimHub para que coja letras nuevas."""
    simhub = carpeta_de_simhub(datos)
    carpeta = simhub / "DashTemplates" / NOMBRE
    hechas, videos, imagenes = Path(datos) / "tablero", carpeta / "Videos", {}
    if eleccion.get("fondo", "aristas") in DE_LUZ:
        if not (hechas / "fondo.jpg").is_file() or eleccion.get("animado", True) and not (hechas / "fondo.webm").is_file():
            raise RuntimeError("Falta dibujar el fondo. Vuelve a pulsar el botón.")
        imagenes["fondo.jpg"] = (hechas / "fondo.jpg").read_bytes()
        # Con otro nombre cada vez: SimHub y los móviles se quedan con el vídeo viejo si se llama igual.
        eleccion["con_mp4"] = (hechas / "fondo.mp4").is_file()
        eleccion["video"] = "fondo_" + hashlib.md5(b"".join((hechas / n).read_bytes() for n in ("fondo.jpg", "fondo.webm") if (hechas / n).is_file())).hexdigest()[:8]
    elif (hechas / "numero.png").is_file():
        imagenes["numero.png"] = (hechas / "numero.png").read_bytes()
    imagenes.update(fondos_de_pagina(hechas, eleccion.get("por_pagina"), eleccion.get("paginas")))
    if any(z[0] == "nota_rally" for p in eleccion.get("propias") or () for z in p["piezas"]):
        imagenes.update({x.name: x.read_bytes() for x in hechas.glob("sim_*.png")})
    panel, ficha = crear(**eleccion)
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        letras = _poner_letras(simhub, eleccion)
        _imagenes(carpeta, panel, imagenes)
        nuevos = {}
        if eleccion.get("video") and eleccion.get("animado", True):
            videos.mkdir(exist_ok=True)
            for tipo in ("webm", "mp4"):
                if (hechas / f"fondo.{tipo}").is_file():
                    nuevos[f"{eleccion['video']}.{tipo}"] = hechas / f"fondo.{tipo}"
        for n, de in nuevos.items():
            shutil.copyfile(de, videos / n)
        for viejo in videos.glob("fondo_*") if videos.is_dir() else ():
            if viejo.name not in nuevos:
                try:
                    viejo.unlink()
                except OSError:
                    pass   # SimHub lo tiene abierto: se irá la próxima vez
        _escribir(carpeta / (NOMBRE + ".djson"), panel)
        _escribir(carpeta / (NOMBRE + ".djson.metadata"), ficha)
        en_uso = {"foto_espera.jpg", *(f"foto_{x.get('foto')}.jpg" for x in (eleccion.get("por_pagina") or {}).values())}
        for vieja in hechas.glob("foto_*.jpg"):   # fotos de fondos que ya no están
            if vieja.name not in en_uso:
                vieja.unlink(missing_ok=True)
        return letras
    except PermissionError:
        raise RuntimeError("Windows no me deja escribir en la carpeta de SimHub.") from None


def quitar(datos):
    for nombre in (NOMBRE, NOMBRE_PRUEBA):
        shutil.rmtree(carpeta_de_simhub(datos) / "DashTemplates" / nombre, ignore_errors=True)
