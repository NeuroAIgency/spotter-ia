"""Los avisos de coches a los lados y banderas encima del juego: tres overlays de SimHub y una disposición que los coloca.

Son tres tiras estrechas y no una lámina entera: SimHub avisa de que un overlay grande gasta rendimiento, y así valen para cualquier monitor.
Leen los datos de SimHub directamente, así que funcionan aunque el motor esté cerrado."""
import json
import shutil
import sys
import uuid
from pathlib import Path

NOMBRE = "Spotter IA"
IZQUIERDA, DERECHA, BANDERA = "Spotter IA - Izquierda", "Spotter IA - Derecha", "Spotter IA - Bandera"
FUERZAS = {"suave": 45, "normal": 70, "fuerte": 100}
TOPE = 470_000  # puntos; a partir de 480.000 SimHub avisa
MODELO = "SimHub.Plugins.OutputPlugins.GraphicalDash.Models."
ROJO, AMARILLO, AZUL, NARANJA, BLANCO = "FF5A4D", "FFD21F", "2F8DFF", "FF7A18", "F6F1EA"
# De más a menos importante: solo se enseña una.
BANDERAS = (("Flag_Black", BLANCO, 0), ("Flag_Orange", NARANJA, 0), ("Flag_Yellow", AMARILLO, 400), ("Flag_Blue", AZUL, 400))


def _dato(nombre):
    return f"isnull([DataCorePlugin.GameData.NewData.{nombre}],0)>0"


def _pieza(tipo, nombre, x, y, ancho, alto, visible, **mas):
    return {"$type": f"{MODELO}{tipo}, SimHub.Plugins", "Name": nombre, "Left": float(x), "Top": float(y), "Width": float(ancho), "Height": float(alto), "Visible": False, **mas,
            "Bindings": {"Visible": {"Formula": {"Expression": visible}, "Mode": 2, "TargetPropertyName": "Visible"}}}


def _degradado(color, fuerza, inicio, fin):
    """De color a transparente, desde el borde hacia dentro."""
    tapa = format(round(255 * fuerza / 100), "02X")
    return {"LinearGradientBrush": {"@StartPoint": inicio, "@EndPoint": fin, "@MappingMode": "RelativeToBoundingBox", "@SpreadMethod": "Pad", "@Opacity": "1", "@xmlns": "http://schemas.microsoft.com/winfx/2006/xaml/presentation",
                                    "LinearGradientBrush.GradientStops": {"GradientStop": [{"@Color": f"#{tapa}{color}", "@Offset": "0"}, {"@Color": f"#00{color}", "@Offset": "1"}]}}}


def _panel(nombre, ancho, alto, piezas):
    ident = lambda que: str(uuid.uuid5(uuid.NAMESPACE_URL, "spotter-ia/" + nombre + "/" + que))
    panel = {"Version": 2, "Id": ident("panel"), "BaseHeight": alto, "BaseWidth": ancho, "BackgroundColor": "#00000000",
             "Screens": [{"Name": "Aviso", "InGameScreen": True, "IdleScreen": False, "PitScreen": False, "ScreenId": ident("pantalla"), "IsForegroundLayer": False, "IsBackgroundLayer": False,
                          "BackgroundColor": "#00000000", "Items": piezas}],
             "ShowOnScreenControls": False, "IsOverlay": True, "EnableClickThroughOverlay": True}
    ficha = {"Title": nombre, "Author": "Spotter IA", "Description": "Avisos del spotter encima del juego.", "ScreenCount": 1.0, "InGameScreensIndexs": [0], "IdleScreensIndexs": [], "PitScreensIndexs": [],
             "MainPreviewIndex": 0, "IsOverlay": True, "Width": float(ancho), "Height": float(alto), "MetadataVersion": 2.0}
    panel["Metadata"] = ficha
    return panel, ficha


def crear(ancho, alto, fuerza="normal"):
    """Los tres paneles y dónde van, para una pantalla de ese tamaño en puntos."""
    f = FUERZAS[fuerza]
    lado = min(round(alto * 0.15), TOPE // alto)
    franja = min(max(24, round(alto * 0.045)), TOPE // ancho)
    linea, raya = max(4, round(alto * 0.006)), max(6, round(alto * 0.009))
    solido = lambda color: f"#{round(255 * min(100, f + 20) / 100):02X}{color}"
    paneles = {}
    for nombre, dato, inicio, fin, borde in ((IZQUIERDA, "SpotterCarLeft", "0,0.5", "1,0.5", 0), (DERECHA, "SpotterCarRight", "1,0.5", "0,0.5", lado - linea)):
        paneles[nombre] = _panel(nombre, lado, alto, [
            _pieza("GradientItem", "Brillo", 0, 0, lado, alto, _dato(dato), Color=_degradado(ROJO, f, inicio, fin), BackgroundColor="#00FFFFFF"),
            _pieza("RectangleItem", "Borde", borde, 0, linea, alto, _dato(dato), BackgroundColor=solido(ROJO))])
    piezas, antes = [], []
    for dato, color, ritmo in BANDERAS:
        ver = " && ".join([_dato(dato), *(f"!({_dato(x)})" for x in antes)])
        ver = f"blink('spotter{dato}',{ritmo},{ver})" if ritmo else ver
        piezas += [_pieza("GradientItem", dato + " brillo", 0, 0, ancho, franja, ver, Color=_degradado(color, f, "0.5,0", "0.5,1"), BackgroundColor="#00FFFFFF"),
                   _pieza("RectangleItem", dato + " raya", 0, 0, ancho, raya, ver, BackgroundColor=solido(color))]
        antes.append(dato)
    paneles[BANDERA] = _panel(BANDERA, ancho, franja, piezas)
    sitios = {IZQUIERDA: (0, 0, lado, alto), DERECHA: (ancho - lado, 0, lado, alto), BANDERA: (0, 0, ancho, franja)}
    disposicion = {"OverlayLayoutParts": [{"DashboardName": f"DashTemplates\\{n}\\{n}.djson", "Left": float(x), "Top": float(y), "Width": float(w), "Height": float(h), "Placed": True, "Transparent": True}
                                          for n, (x, y, w, h) in sitios.items()], "AutoMode": 0}
    return paneles, disposicion


def pantalla():
    """El tamaño real del monitor principal, sin la ampliación de Windows."""
    if sys.platform == "win32":
        import ctypes

        class Modo(ctypes.Structure):
            _fields_ = [("a", ctypes.c_wchar * 32), ("b", ctypes.c_ushort * 4), ("c", ctypes.c_uint32), ("d", ctypes.c_byte * 16), ("e", ctypes.c_short * 5), ("f", ctypes.c_wchar * 32),
                        ("g", ctypes.c_ushort), ("bits", ctypes.c_uint32), ("ancho", ctypes.c_uint32), ("alto", ctypes.c_uint32), ("h", ctypes.c_uint32 * 10)]
        m = Modo()
        m.b[2] = ctypes.sizeof(Modo)
        if ctypes.windll.user32.EnumDisplaySettingsW(None, -1, ctypes.byref(m)) and m.ancho >= 640 and m.alto >= 480:
            return m.ancho, m.alto
    return 1920, 1080


def carpeta_de_simhub(datos):
    try:
        c = Path((Path(datos) / "simhub.txt").read_text(encoding="utf-8-sig").strip())
    except OSError:
        c = None
    if not c or not (c / "SimHubWPF.exe").is_file():
        raise RuntimeError("No sé dónde está SimHub. Abre INSTALAR.bat otra vez y vuelve aquí.")
    return c


def puesto(datos):
    try:
        return (carpeta_de_simhub(datos) / "OverlayLayouts" / (NOMBRE + ".olayout")).is_file()
    except (RuntimeError, OSError):
        return False


def _escribir(archivo, x):
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(json.dumps(x, indent=1), encoding="utf-8")


def poner(datos, fuerza="normal", tamano=None):
    if fuerza not in FUERZAS:
        fuerza = "normal"
    simhub = carpeta_de_simhub(datos)
    disposicion = simhub / "OverlayLayouts" / (NOMBRE + ".olayout")
    try:
        paneles, sitios = crear(*(tamano or pantalla()), fuerza)
        for n, (panel, ficha) in paneles.items():
            _escribir(simhub / "DashTemplates" / n / (n + ".djson"), panel)
            _escribir(simhub / "DashTemplates" / n / (n + ".djson.metadata"), ficha)
        if not disposicion.is_file():  # si ya la ha movido a su gusto, se respeta
            _escribir(disposicion, sitios)
    except PermissionError:
        raise RuntimeError("Windows no me deja escribir en la carpeta de SimHub.") from None


def quitar(datos):
    simhub = carpeta_de_simhub(datos)
    (simhub / "OverlayLayouts" / (NOMBRE + ".olayout")).unlink(missing_ok=True)
    for n in (IZQUIERDA, DERECHA, BANDERA):
        shutil.rmtree(simhub / "DashTemplates" / n, ignore_errors=True)
