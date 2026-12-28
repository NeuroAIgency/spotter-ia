# Overlay de verdad, con las condiciones siempre ciertas para poder verlo sin un juego.
import sys, os, json; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import sobre_juego as s, permisos
print("pantalla", s.pantalla(), "| elevado", permisos.como_administrador()); s.poner(D, "normal"); c = s.carpeta_de_simhub(D); print("simhub", c, "| puesto", s.puesto(D))
if len(sys.argv) > 1:
    for n in (s.IZQUIERDA, s.DERECHA, s.BANDERA):
        f = c / "DashTemplates" / n / (n + ".djson"); d = json.loads(f.read_text(encoding="utf-8"))
        for p in d["Screens"][0]["Items"]: p["Bindings"]["Visible"]["Formula"]["Expression"] = "isnull([DataCorePlugin.GameData.NewData.Flag_Yellow],0)>=0" if "Flag" not in p["Name"] or "Yellow" in p["Name"] else "isnull([DataCorePlugin.GameData.NewData.Flag_Blue],0)>0"
        f.write_text(json.dumps(d), encoding="utf-8")
    f = c / "OverlayLayouts" / (s.NOMBRE + ".olayout"); d = json.loads(f.read_text(encoding="utf-8")); d["AutoMode"] = 1; f.write_text(json.dumps(d), encoding="utf-8")
    for f in (c / "PluginsData" / "Common").glob("DashStudioSettings*.json"):
        try: d = json.loads(f.read_text(encoding="utf-8-sig"))
        except ValueError: continue
        print(f.name, list(d)[:45])
        if "LayoutParameters" in d: d["LayoutParameters"] = d["LayoutParameters"] or {}; d["LayoutParameters"][s.NOMBRE] = {"AutoStart": True, "GameParameters": {}}; f.write_text(json.dumps(d), encoding="utf-8"); print("  autoarranque puesto")
