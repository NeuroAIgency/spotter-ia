import sys, os, json, re; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import tablero as t, casillas as k, sobre_juego as s
for n in ("fondo.jpg", "fondo.webm", "fondo.mp4"): t.guardar_pieza(D, n, (Path("media") / n).read_bytes())
c = t.carpeta_de_simhub(D); print("Spotter pone:", t.poner(D, nombre="Manu Hidrx", dorsal="27", fondo="tunel"))
# El motor, con un esquema de paradas de mentira: en esta máquina no hay carrera.
v = D / "app" / "ventana.py"; x = v.read_text(encoding="utf-8"); a = "def resumen_simple():\n"; assert x.count(a) == 1
v.write_text(x.replace(a, '''def esquema_para_simhub(ahora):
    return {"EsquemaAqui": 26, "Plan1": "Tu plan|+1,7 s|P5|1|26,75,;75,100,1|75,V15 · 13 L", "Plan2": "Parar antes|0 s|P4|0|26,40,;40,100,1|40,V8 · 13 L", "Plan3": "Apurar|+3,0 s|P6|0|26,85,;85,100,1|85,V17 · 13 L", "Plan4": "Dos paradas|+32,1 s|P9|0|26,45,;45,70,1;70,100,1|45,V9 · 3 L;70,V14 · 10 L", "EsquemaALaVista": 1}


''' + a), encoding="utf-8")
paginas, falta = [], list(k.WIDGETS)
while falta:
    p = []
    for w in list(falta):
        m = k.WIDGETS[w]
        for y in range(k.FILAS - m["h"] + 1):
            for x in range(k.COLUMNAS - m["w"] + 1):
                z = [w, x, y, m["w"], m["h"]]
                if len(p) < 24 and w in falta and not any(z[1] < o[1] + o[3] and o[1] < z[1] + z[3] and z[2] < o[2] + o[4] and o[2] < z[2] + z[4] for o in p): p.append(z); falta.remove(w)
    paginas.append(p)
def guarda(nombre, pid, propias, **mas):
    d, f = t.crear(paginas=[pid], propias=propias, dorsal="27", nombre="Hidrx", **mas); q = d["Screens"][1]; q.update(InGameScreen=True, IdleScreen=True); d["Screens"] = [q]; f.update(Title=nombre, ScreenCount=1.0, InGameScreensIndexs=[0], IdleScreensIndexs=[0], MainPreviewIndex=0); d["Metadata"] = f; d["Id"] = "00000000-0000-0000-0000-%012d" % (abs(hash(nombre)) % 10**12)
    e = c / "DashTemplates" / nombre; e.mkdir(exist_ok=True); t._imagenes(e, d, {f"pag_{x}.jpg": (Path("media") / f"pag_{x}.jpg").read_bytes() for x, y in (mas.get("por_pagina") or {}).items() if y.get("fondo")}, nombre); s._escribir(e / (nombre + ".djson"), d); s._escribir(e / (nombre + ".djson.metadata"), f)
for i, p in enumerate(paginas): guarda(f"Prueba W{i}", "m1", k.limpiar([{"id": "m1", "nombre": "x", "piezas": p}]), paradas_solas=False, tema=list(t.TEMAS)[i % 7], cambio=list(t.CAMBIOS)[i % 4])
# Pedir una página: el archivo pagina.txt hace de ingeniero.
with open(D / "app" / "inmersion.py", "a", encoding="utf-8") as f: f.write("""

def pagina_pedida(ahora=None):
    import os, pathlib
    f = pathlib.Path(os.environ["LOCALAPPDATA"]) / "SpotterIA" / "pagina.txt"
    return int(f.read_text()) if f.exists() else 0
""")
x = v.read_text(encoding="utf-8"); a = 'spotter.COPILOTO.proxima()'; assert x.count(a) == 1; v.write_text(x.replace(a, '("Izquierda 2, cierra", 140, "c2i", "Ojo, piedras")'), encoding="utf-8")
d, f = t.crear(paginas=["mr", "coche", "rivales"], propias=[{"id": "mr", "nombre": "Rally", "piezas": k.PLANTILLAS["rally"][1]}], paradas_solas=False, dorsal="27", nombre="Hidrx")
d["Screens"] = d["Screens"][1:]
for q in d["Screens"]: q.update(InGameScreen=True, IdleScreen=True)
f.update(Title="Prueba Paginas", ScreenCount=3.0, InGameScreensIndexs=[0, 1, 2], IdleScreensIndexs=[0, 1, 2], MainPreviewIndex=0); d["Metadata"] = f; d["Id"] = "00000000-0000-0000-0000-000000003636"
e = c / "DashTemplates" / "Prueba Paginas"; e.mkdir(exist_ok=True); t._imagenes(e, d, {x.name: x.read_bytes() for x in Path("media").glob("sim_*.png")}); (e / (t.NOMBRE + ".djson.ressources")).replace(e / "Prueba Paginas.djson.ressources"); s._escribir(e / "Prueba Paginas.djson", d); s._escribir(e / "Prueba Paginas.djson.metadata", f)
PP = t.ajustes_por_pagina({"carrera": {"fondo": "aurora"}, "coche": {"fondo": "t_carbono", "tema": "vino", "color": "#ff2d8a"}}, t.PAGINAS)
for n in ("pag_carrera.jpg", "pag_coche.jpg"): t.guardar_pieza(D, n, (Path("media") / n).read_bytes())
V = k.limpiar([{"id": f"m{i}", "nombre": k.PLANTILLAS[x][0], "piezas": k.PLANTILLAS[x][1]} for i, x in enumerate(k.VOLANTE)])
t.poner_prueba(D, paginas=["m0", "carrera"], propias=V, paradas_solas=False, por_pagina={"carrera": PP["carrera"], **t.ajustes_por_pagina({"m0": k.ASPECTOS["volante"]["pagina"]}, {"m0"})})
# El modo de prueba, encendido solo al arrancar el motor.
x = v.read_text(encoding="utf-8"); a = "    try:\n        spotter.escuchar(oido, boca)"; assert x.count(a) == 1; v.write_text(x.replace(a, "    en_marcha(lambda: (time.sleep(25), spotter.empezar_prueba('carrera')))\n" + a), encoding="utf-8")
guarda("Prueba Rally", "rally", [], paradas_solas=False); guarda("Prueba Paradas", "carrera", [], por_pagina={"carrera": PP["carrera"]}); guarda("Prueba Carrera", "carrera", [], paradas_solas=False, tema="azul"); guarda("Prueba Resistencia", "m1", [{"id": "m1", "nombre": "x", "piezas": k.PLANTILLAS["resistencia"][1]}], paradas_solas=False)
# Las páginas de volante y los aspectos, con letras propias.
V = k.limpiar([{"id": f"m{i}", "nombre": k.PLANTILLAS[x][0], "piezas": k.PLANTILLAS[x][1]} for i, x in enumerate(k.VOLANTE)]); PV = t.ajustes_por_pagina({f"m{i}": k.ASPECTOS["volante"]["pagina"] for i in range(3)}, {"m0", "m1", "m2"})
for i in range(3): guarda(f"Prueba V{i}", f"m{i}", V, paradas_solas=False, por_pagina=PV)
for i, (a_, p_) in enumerate((("neon", "coche"), ("clasico", "ingeniero"), ("limpio", "carrera"), ("cristal", "rally"))): guarda(f"Prueba A{i}", p_, [], paradas_solas=False, aspecto=k.ASPECTOS[a_]["estilo"])
print("Spotter letras", t._poner_letras(c, {"propias": [{"piezas": [["agua", 0, 0, 1, 1, {"letra": x}] for x in t.LETRAS_DE_DATOS]}]}), len(list((c / "DashFonts").glob("SpotterIA_*"))))
Path("paginas.txt").write_text("\n".join([f"Prueba W{i}" for i in range(len(paginas))] + ["Prueba Paradas", "Prueba Carrera", "Prueba Resistencia"])); print("Spotter paginas", len(paginas))
s._escribir(c / "OverlayLayouts" / "Prueba.olayout", {"OverlayLayoutParts": [{"DashboardName": f"DashTemplates\\{n}\\{n}.djson", "Left": x, "Top": 20.0, "Width": 500.0, "Height": 300.0, "Placed": True, "Transparent": False} for n, x in (("Prueba Paradas", 10.0), ("Prueba Resistencia", 515.0))], "AutoMode": 1})
for f in (c / "PluginsData" / "Common").glob("DashStudioSettings*.json"):
    try: d = json.loads(f.read_text(encoding="utf-8-sig"))
    except ValueError: continue
    if "LayoutParameters" in d: d["LayoutParameters"] = d["LayoutParameters"] or {}; d["LayoutParameters"]["Prueba"] = {"AutoStart": True, "GameParameters": {}}; f.write_text(json.dumps(d), encoding="utf-8"); print("Spotter autoarranque puesto")
