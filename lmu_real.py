import os, sys, time, tempfile; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import simhub, emociones, lmu, estrategia
L = simhub.Lector(); E = emociones.Emociones(); E.poner({"cuanto": "mucho"}); C = estrategia.Carrera(); visto, dicho, agua = [], [], []; ini = time.time()
def cb(l):
    n = (l.datos or {}).get("NewData") or {}
    if l.jugando():
        dicho.extend((round(time.time() - ini), s["tipo"]) for s in E.mirar(l, time.monotonic()) if s["tipo"] in emociones.AVERIAS); C.seguir(l, time.monotonic()); agua.extend((round(time.time() - ini), x["tipo"], x["datos"]) for x in l.clima.seguir(l, time.monotonic()))
    if not visto or time.time() - visto[-1][0] > 6: visto.append((time.time(), (l.datos or {}).get("GameName"), l.jugando(), n.get("CarModel"), n.get("TrackName"), round(n.get("SpeedKmh") or 0), round(n.get("Rpms") or 0), n.get("CompletedLaps"), round(n.get("Fuel") or 0, 1), l.giro, l.sanciones, l.mas.queda, l.mas.por_vuelta))
L.arrancar(cb); time.sleep(75)
try:   # un clip desde el programa abierto, como con el boton Probar
    import urllib.request, json; puerto, token = (D / "motor.txt").read_text().split(); urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{puerto}/api/revision", json.dumps({"que": "clips", "probar": True}).encode(), {"X-Token": token, "Content-Type": "application/json"}), timeout=10).read()
except Exception as e: print("Spotter lmu clip FALLA", repr(e))
time.sleep(20)
for v in visto: print("Spotter lmu", v[1:])
print("Spotter lmu tiempo", agua, L.clima.valores, L.clima._estado, L._sitio); print("Spotter lmu averias", dicho); print("Spotter lmu resumen", L.resumen() if L.jugando() else L.estado); print("Spotter lmu plan", C.plan); sys.stdout.flush(); os._exit(0)
