import sys, os, json; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import tablero as t, sobre_juego as s
for n in ("fondo.webm", "fondo.mp4", "fondo.jpg"): t.guardar_pieza(D, n, (Path("media") / n).read_bytes())
print("Spotter reinicio:", t.poner(D, nombre="Manu Hidrx", dorsal="27", fondo="tunel", estilo="contorno", letra_dorsal="clasica")); c = t.carpeta_de_simhub(D)
print("Spotter archivos:", sorted(f.name for f in (c / "DashTemplates" / t.NOMBRE).rglob("*") if f.is_file()))
# En el escritorio, con el mismo motor que usan las pantallas de verdad: como si fuera un overlay que arranca solo.
f = c / "DashTemplates" / t.NOMBRE / (t.NOMBRE + ".djson"); d = json.loads(f.read_text(encoding="utf-8")); d["Screens"][0]["InGameScreen"] = True; f.write_text(json.dumps(d), encoding="utf-8")
s._escribir(c / "OverlayLayouts" / "Prueba.olayout", {"OverlayLayoutParts": [{"DashboardName": f"DashTemplates\\{t.NOMBRE}\\{t.NOMBRE}.djson", "Left": 150.0, "Top": 150.0, "Width": 800.0, "Height": 480.0, "Placed": True, "Transparent": False}], "AutoMode": 1})
for f in (c / "PluginsData" / "Common").glob("DashStudioSettings*.json"):
    try: d = json.loads(f.read_text(encoding="utf-8-sig"))
    except ValueError: continue
    if "LayoutParameters" in d: d["LayoutParameters"] = d["LayoutParameters"] or {}; d["LayoutParameters"]["Prueba"] = {"AutoStart": True, "GameParameters": {}}; f.write_text(json.dumps(d), encoding="utf-8"); print("Spotter autoarranque puesto")
