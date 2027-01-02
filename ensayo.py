"""Un tablero con todo lo que quiere usar el editor nuevo, para ver cuál hace de verdad SimHub en su ventana y en el móvil."""
import os, sys, json, io, hashlib; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import tablero as t, sobre_juego as s
from PIL import Image, ImageDraw
c = t.carpeta_de_simhub(D); M = t.MODELO
def png(i): b = io.BytesIO(); i.save(b, "PNG"); return b.getvalue()
def aguja(): i = Image.new("RGBA", (20, 120)); ImageDraw.Draw(i).polygon([(10, 0), (16, 120), (4, 120)], fill=(255, 90, 77, 255)); return png(i)
def cara(txt, col): i = Image.new("RGBA", (120, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(i); [d.ellipse([k, k, 120 - k, 120 - k], outline=col + (255 - k * 8,)) for k in range(20)]; d.text((50, 45), txt, fill=col, font_size=40); return png(i)
IM = {"aguja.png": aguja(), "cara_1.png": cara("1", (62, 207, 107)), "cara_2.png": cara("2", (77, 163, 255)), "cara_3.png": cara("3", (255, 210, 31))}
js = lambda f: {"Formula": {"Interpreter": 1, "Expression": f"return {f};"}, "Mode": 2}
nc = lambda f: {"Formula": {"Expression": f}, "Mode": 2}
def ata(p, **k):
    p.setdefault("Bindings", {}).update({n: {**v, "TargetPropertyName": n} for n, v in k.items()}); return p
R = lambda r: {k: r for k in ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight")}
SEN = lambda seg, fase=0: f"(0.5+0.5*Math.sin(Date.now()/{seg * 1000}*6.2832+{fase}))"
h = t.Hoja("FFB000")
T = lambda x, y, txt, tam=13, **k: h._poner("TextItem", x, y, k.pop("w", 190), k.pop("h", 20), None, IsTextItem=True, Text=txt, Font="Segoe UI", FontSize=float(tam), TextColor=k.pop("color", "#FF9AA6B4"), BackgroundColor="#00FFFFFF", HorizontalAlignment=0, VerticalAlignment=1, **k)
T(10, 2, "1 brillo con BlurRadius"); ata(h._poner("RectangleItem", 25, 35, 130, 50, None, IsRectangleItem=True, BackgroundColor="#FF3ECF6B", BlurRadius=24.0, BorderStyle=R(12)), BlurRadius=js(f"6+30*{SEN(1.5)}")); h._poner("RectangleItem", 30, 40, 120, 40, None, IsRectangleItem=True, BackgroundColor="#FF141920", BorderStyle={**R(10), "BorderColor": "#FF3ECF6B", "BorderTop": 2, "BorderBottom": 2, "BorderLeft": 2, "BorderRight": 2})
T(200, 2, "2 texto neon / sombra"); ata(T(200, 25, "218", 48, color="#FFFFFFFF", h=60, w=90, ShowShadow=True, ShadowColor="#FFFF2D8A", ShadowDepth=0, ShadowBlur=20, ShadowOpacity=100.0), ShadowBlur=js(f"Math.round(4+26*{SEN(1.5)})")); T(300, 25, "4", 48, color="#FFFFB000", h=60, w=60, ShowShadow=True, ShadowColor="#FF000000", ShadowDepth=6, ShadowBlur=4, ShadowDirection=315, ShadowOpacity=100.0)
T(400, 2, "3 contorno"); p = T(400, 25, "R", 54, color="#FFFFFFFF", h=60, w=60); p["$type"] = f"{M}OutlinedTextItem, SimHub.Plugins"; p.update(StrokeThickness=3.0, StrokeColor="#FFFF5A4D", FillColor="#FF0B0E12")
T(500, 2, "4 degradado girado, esquinas"); ata(h._poner("GradientItem", 520, 35, 110, 50, None, Color=s._degradado("FF7A18", 100, "0,0", "1,1"), BackgroundColor="#00FFFFFF", BorderStyle={**R(16), "BorderColor": "#FFFFFFFF", "BorderTop": 1, "BorderBottom": 1, "BorderLeft": 1, "BorderRight": 1}), Rotation=js(f"-12+24*{SEN(2)}"))
T(680, 2, "5 imagen atada"); ata(h._poner("ImageItem", 690, 25, 70, 70, None, Image="cara_1", AutoSize=False, BackgroundColor="#00FFFFFF"), Image=js("'cara_'+(1+Math.floor(Date.now()/800)%3)"))
T(10, 110, "6 arco"); ata(h._poner("CircularGaugeItem", 20, 135, 120, 120, None, StrokeThickness=14.0, Value=60.0, MinValue=0.0, MaxValue=100.0, MinAngle=0.0, MaxAngle=270.0, Rotation=-135.0, CircleGaugeColor="#FF3ECF6B", CircleGaugeBackgroundColor="#FF28313C", BackgroundColor="#00FFFFFF"), Value=js(f"100*{SEN(3)}"), CircleGaugeColor=js(f"{SEN(3)}>.7?'#FFFF5A4D':'#FF3ECF6B'"))
T(160, 110, "7 dial"); ata(h._poner("DialGaugeItem", 160, 135, 150, 150, None, Value=5.0, Minimum=0.0, Maximum=10.0, BackgroundColor="#00FFFFFF"), Value=js(f"10*{SEN(3)}"))
T(330, 110, "8 aguja con imagen"); h._poner("EllipseItem", 335, 135, 130, 130, None, FillColor="#FF141920", EllipseColor="#FF9AA6B4", EllipseThickness=2.0, BackgroundColor="#00FFFFFF"); ata(h._poner("GaugeNeedleItem", 335, 135, 130, 130, None, NeedleImage="aguja", AutoSize=True, AutoSizeScale=.45, NeedleImageOffset=0.0, Minimum=0.0, Maximum=100.0, MinimumAngle=-135.0, MaximumAngle=135.0, Value=50.0, BackgroundColor="#00FFFFFF"), Value=js(f"100*{SEN(3)}"))
T(490, 110, "9 grafica"); ata(h._poner("ChartItem", 490, 135, 140, 70, None, Minimum=0.0, Maximum=100.0, UseMinimum=True, UseMaximum=True, PointsCount=100.0, LineColor="#FF4DA3FF", LineTickness=2, BackgroundColor="#FF141920"), CurrentValue=js(f"100*{SEN(1)}"))
T(650, 110, "10 aguja rect. girada"); ata(h._poner("RectangleItem", 715, 135, 6, 120, None, IsRectangleItem=True, BackgroundColor="#FFFF5A4D"), Rotation=js(f"270*{SEN(3)}-135"))
def dentro():
    h.rect(0, 0, 130, 60, "28313C", 8); T(8, 6, "GRUPO", 14, color="#FFFFFFFF", w=80); h.barra(8, 36, 110, 12, 60, "50", "FFB000")
def caja(tipo, x, y, w, a, **k):
    fuera, h.piezas = h.piezas, []; dentro(); d, h.piezas = h.piezas, fuera; return h._poner(tipo, x, y, w, a, None, Childrens=d, BackgroundColor="#00FFFFFF", **k)
T(10, 290, "11 boton de contenedor: mueve, gira, tapa"); ata(caja("ButtonItem", 20, 320, 130, 60, SimulateKey=False, TriggerSimHubInputName="", TriggerAction="", PressedOpacity=100), Left=js(f"20+70*{SEN(2)}"), Rotation=js(f"-10+20*{SEN(2, 1)}"), Opacity=js(f"40+60*{SEN(1)}"))
T(270, 290, "12 Layer: gira y tapa"); ata(caja("Layer", 280, 320, 130, 60, Group=True), Rotation=js(f"-10+20*{SEN(2, 1)}"), Opacity=js(f"40+60*{SEN(1)}"))
T(440, 290, "12b Layer: Left atado"); ata(caja("Layer", 450, 320, 130, 60, Group=True), Left=js(f"450+70*{SEN(2)}"), Top=js(f"310+20*{SEN(2)}"))
T(640, 290, "13 tamano de letra y caja"); ata(T(640, 315, "4", 40, color="#FFFFFFFF", h=80, w=90), FontSize=js(f"30+40*{SEN(1)}")); ata(h._poner("RectangleItem", 740, 320, 30, 30, None, IsRectangleItem=True, BackgroundColor="#FF4DA3FF", BorderStyle=R(6)), Width=js(f"10+40*{SEN(1)}"), Height=js(f"10+40*{SEN(1)}"))
T(10, 400, "14 borde atado"); q = h._poner("RectangleItem", 20, 425, 100, 40, None, IsRectangleItem=True, BackgroundColor="#FF141920", BorderStyle={**R(8), "BorderColor": "#FF3ECF6B", "BorderTop": 2, "BorderBottom": 2, "BorderLeft": 2, "BorderRight": 2}); q["BorderStyle"]["Bindings"] = {"BorderColor": {**js(f"{SEN(1)}>.5?'#FFFF5A4D':'#FF3ECF6B'"), "TargetPropertyName": "BorderColor"}}
T(150, 400, "15 ancho fijo"); T(150, 420, "1:47.382", 30, color="#FFFFFFFF", h=44, w=200, UseMonospacedText=True, CharWidth=18.0, SpecialCharsWidth=9.0)
T(370, 400, "16 recorte: texto sale"); T(370, 425, "ancho corto con texto largo", 20, color="#FFFFFFFF", w=90, h=30)
T(520, 400, "17 color con opacidad"); ata(h._poner("RectangleItem", 530, 425, 100, 40, None, IsRectangleItem=True, BackgroundColor="#FFFFD21F"), BackgroundColor=js(f"'#'+('0'+Math.round(255*{SEN(1)}).toString(16)).slice(-2)+'FFD21F'"))
T(660, 400, "18 imagen con giro y tapa"); ata(h._poner("ImageItem", 690, 420, 56, 56, None, Image="cara_2", AutoSize=False, BackgroundColor="#00FFFFFF"), Rotation=js("Date.now()/20%360"), Opacity=js(f"100*{SEN(1)}"))
def guarda(nombre, piezas, imagenes):
    d, f = t.crear(paginas=["carrera"], paradas_solas=False); q = d["Screens"][1]; q.update(InGameScreen=True, IdleScreen=True, Items=piezas); q.pop("ScreenEnabledExpression", 0); d["Screens"] = [q]; f.update(Title=nombre, ScreenCount=1.0, InGameScreensIndexs=[0], IdleScreensIndexs=[0], MainPreviewIndex=0); d["Metadata"] = f; d["Id"] = "00000000-0000-0000-0001-%012d" % (int(hashlib.md5(nombre.encode()).hexdigest()[:8], 16))
    e = c / "DashTemplates" / nombre; e.mkdir(exist_ok=True); t._imagenes(e, d, imagenes, nombre); s._escribir(e / (nombre + ".djson"), d); s._escribir(e / (nombre + ".djson.metadata"), f)
guarda("Ensayo", h.piezas, IM)
for cual, hace in (("js", lambda i: js(f"Math.round(1000*{SEN(1, i)})")), ("prop", lambda i: nc("[SpotterPlugin.T_Rpms]")), ("isnull", lambda i: nc(f"isnull([SpotterPlugin.T_Rpms],{i})"))):
    h = t.Hoja("FFB000")
    for i in range(300): ata(T(4 + i % 15 * 53, 4 + i // 15 * 23, str(i), 14, w=50, color="#FFFFFFFF"), Text=hace(i))
    guarda(f"Ensayo coste {cual}", h.piezas, {})
# en la ventana de SimHub (WPF), como superposición
s._escribir(c / "OverlayLayouts" / "Prueba.olayout", {"OverlayLayoutParts": [{"DashboardName": r"DashTemplates\Ensayo\Ensayo.djson", "Left": 10.0, "Top": 10.0, "Width": 800.0, "Height": 480.0, "Placed": True, "Transparent": False}], "AutoMode": 1})
print("Spotter ensayo puesto")
