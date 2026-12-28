# Nuestro dashboard en SimHub de verdad. A: tal cual, sin juego. B: con números puestos a mano en vez de los datos del juego, para probar cada fórmula.
import sys, os, json, re, copy; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import tablero as t
E = dict(color='#e10600', color2='#f2f2f2', nombre='Manu Hidrx', dorsal='27'); t.poner(D, **E); c = t.carpeta_de_simhub(D); print("puesto", t.puesto(D)); base, ficha = t.crear(**E)
V = {"Rpms": "6200", "CarSettings_MaxRPM": "8000", "Gear": "'4'", "SpeedLocal": "187.4", "SpeedLocalUnit": "'KMH'", "Position": "4", "OpponentsCount": "22", "CurrentLap": "7", "TotalLaps": "20", "Fuel": "22.34", "TrackPositionPercent": "0.62",
     "TCLevel": "3", "ABSLevel": "2", "BrakeBias": "56.5", "WaterTemperature": "92.3", "OilTemperature": "104.1", "RoadTemperature": "31.2", "SpotterCarLeft": "0", "SpotterCarRight": "0"}
def lit(m):
    g, n = m.groups()
    if g == "DataCorePlugin.GameData.NewData":
        if n.endswith("LapTime"): return "secondstotimespan(108.32)"
        if n.startswith("Flag_"): return "0"
        for k, v in (("TyreTemperature", "88.4"), ("TyreWear", "86.2"), ("TyrePressure", "27.43"), ("BrakeTemperature", "410.2")):
            if n.startswith(k): return v
        return V[n]
    if g == "DataCorePlugin.Computed": return {"Fuel_RemainingLaps": "7.63", "Fuel_LitersPerLap": "2.9"}[n]
    if g == "PersistantTrackerPlugin": return "(0-0.184)"
    return {"HayQueParar": "1", "VueltaDeParada": "12", "Repostar": "21", "PuestoConGomas": "6", "PuestoSinGomas": "5", "Nota": "83", "Estado": "'hablando'"}.get(n, "'texto de " + n + "'")
def cambiar(x, f):
    if isinstance(x, dict): return {k: (f(v) if k == "Expression" else cambiar(v, f)) for k, v in x.items()}
    return [cambiar(v, f) for v in x] if isinstance(x, list) else x
def poner(s):
    s = re.sub(r"\[([A-Za-z.]+)\.(\w+)\]", lit, s); s = re.sub(r"getopponentleaderboardposition_aheadbehind\(-?\d\)", "4", s)
    for f, v in (("drivername", "'Müller'"), ("driverrelativegaptoplayer", "(0-0.8)"), ("driverlastlap", "secondstotimespan(108.4)"), ("driverbestlap", "secondstotimespan(107.4)"), ("driveriscarinpitlane", "true"), ("driverposition", "5")): s = s.replace(f + "(4)", v)
    return s
for letra, f in (("A", lambda s: s), ("B", poner), ("C", lambda s: poner(s).replace("isnull(0,0)>0", "1>0") if "0,0)>0" in poner(s) else poner(s))):
    for i, p in enumerate(base["Screens"]):
        d = copy.deepcopy(base); s = cambiar(p, f); s["IdleScreen"] = s["InGameScreen"] = True; d["Screens"] = [s]; n = f"Prueba {letra}{i}"
        fi = {**ficha, "Title": n, "ScreenCount": 1.0, "InGameScreensIndexs": [0], "IdleScreensIndexs": [0], "MainPreviewIndex": 0}; d["Metadata"] = fi; d["Id"] = d["Id"][:-2] + f"{'ABC'.index(letra)}{i}"
        t._escribir(c / "DashTemplates" / n / (n + ".djson"), d); t._escribir(c / "DashTemplates" / n / (n + ".djson.metadata"), fi)

F, S, L = list(t.FONDOS), list(t.ESTILOS), list(t.LETRAS)
for i in range(16):
    e = dict(color=("#ffb000", "#e10600", "#1f5fd6", "#00a19b", "#7ed321", "#d6249f")[i % 6], color2=("#2f6fd0", "#f2f2f2", "#ff5a1f", "#c6ced8", "#12355b", "#3b1a7a")[i % 6], nombre="Manu Hidrx", dorsal="193" if i > 7 else "27",
             letra_dorsal=L[i], letra_nombre=L[(i * 5 + 1) % 16], estilo=S[i % 5], fondo=F[i % 7])
    t._poner_letras(c, e); d, fi = t.crear(**e); s = d["Screens"][0]; s["InGameScreen"] = True; d["Screens"] = [s]; n = f"Prueba E{i}"; fi = {**fi, "Title": n, "ScreenCount": 1.0, "InGameScreensIndexs": [0], "MainPreviewIndex": 0}; d["Metadata"] = fi; d["Id"] = d["Id"][:-2] + f"e{i:x}"
    t._escribir(c / "DashTemplates" / n / (n + ".djson"), d); t._escribir(c / "DashTemplates" / n / (n + ".djson.metadata"), fi)
print("Spotter letras:", sorted(x.name for x in (c / "DashFonts").glob("Spotter*")).__len__(), "| licencias:", (D / "app" / "letras_licencias.txt").is_file())
