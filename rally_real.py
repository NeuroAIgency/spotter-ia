import os, sys, time, json, tempfile, subprocess, threading; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import simhub, acrally, garaje
print("Spotter acr abierto", garaje.abierto()); L = simhub.Lector(); T = Path(tempfile.mkdtemp()); A = acrally.Completar(T / "t.json"); L.completar = A.completar; visto, sucesos = [], []; ini = time.time()
def cb(l):
    n = (l.datos or {}).get("NewData") or {}
    if l.jugando(): sucesos.extend((x, round(time.time() - ini, 1)) for x in l.tramo.sucesos)
    if not visto or time.time() - visto[-1][0] > 4: visto.append((time.time(), (l.datos or {}).get("GameName"), l.jugando(), (l.datos or {}).get("GamePaused"), l.tramo.fase, round(l.tramo.tiempo, 2), round(l.tramo.pos, 3), n.get("CarModel"), n.get("CurrentLapTime"), round(n.get("SpeedKmh") or 0)))
L.arrancar(cb); time.sleep(22)
import urllib.request
for p in ("DataCorePlugin.CurrentGame", "DataCorePlugin.GameRawData.Graphics.CurrentTime", "DataCorePlugin.GameRawData.Graphics.DistanceTraveled", "DataCorePlugin.GameRawData.StaticInfo.TrackSplineLength"):
    try: print("Spotter acr propiedad", p, urllib.request.urlopen("http://127.0.0.1:8888/api/GetProperty/" + p, timeout=5).read()[:80])
    except Exception as e: print("Spotter acr propiedad", p, repr(e))
subprocess.run([sys.argv[1], "acr_foto.py"]); time.sleep(65)
for v in visto: print("Spotter acr", v[1:])
print("Spotter acr sucesos", sucesos, "final", L.tramo.final, "aprende", A.lineas, "abierto", garaje.abierto(), "estado", L.estado); sys.stdout.flush(); os._exit(0)
