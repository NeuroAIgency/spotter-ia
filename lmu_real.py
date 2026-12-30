import os, sys, time, tempfile; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import simhub, emociones, lmu, estrategia
L = simhub.Lector(); E = emociones.Emociones(); E.poner({"cuanto": "mucho"}); C = estrategia.Carrera(); visto, dicho, agua, mios = [], [], [], []; ini = time.time()
def cb(l):
    n = (l.datos or {}).get("NewData") or {}
    if l.jugando():
        dicho.extend((round(time.time() - ini), s["tipo"]) for s in E.mirar(l, time.monotonic()) if s["tipo"] in emociones.AVERIAS); C.seguir(l, time.monotonic()); agua.extend((round(time.time() - ini), x["tipo"], x["datos"]) for x in l.clima.seguir(l, time.monotonic())); mios.extend((round(time.time() - ini), x["tipo"], x["datos"]) for x in l.mas.sucesos(l.datos, time.monotonic(), True))
    if not visto or time.time() - visto[-1][0] > 6: visto.append((time.time(), (l.datos or {}).get("GameName"), l.jugando(), n.get("CarModel"), n.get("TrackName"), round(n.get("SpeedKmh") or 0), round(n.get("Rpms") or 0), n.get("CompletedLaps"), round(n.get("Fuel") or 0, 1), l.giro, l.sanciones, l.mas.queda, l.mas.por_vuelta))
L.arrancar(cb); time.sleep(75)
try:   # un clip desde el programa abierto, como con el boton Probar
    import urllib.request, json; puerto, token = (D / "motor.txt").read_text().split(); urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{puerto}/api/revision", json.dumps({"que": "clips", "probar": True}).encode(), {"X-Token": token, "Content-Type": "application/json"}), timeout=10).read()
except Exception as e: print("Spotter lmu clip FALLA", repr(e))
try:
    r = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{puerto}/api/revision", json.dumps({"que": "calculadora", "limite": "energia", "largo": "60", "unidad": "minutos", "vuelta": "1:52,0", "litros": "2,8", "energia": "4,2", "margen": "1", "formacion": True}).encode(), {"X-Token": token, "Content-Type": "application/json"}), timeout=10).read(); c = json.loads(r)["cuentas"]; print("Spotter lmu calculadora", c["vueltas"], "vueltas", c["litros"], "litros", c["paradas"], "parada", c["relacion"], "| energia que lee", L.mas.queda, L.mas.gastos)
except Exception as e: print("Spotter lmu calculadora FALLA", repr(e))
time.sleep(20)
for v in visto: print("Spotter lmu", v[1:])
import json; print("Spotter lmu memoria", json.dumps(L.mas.pantalla("Race"), ensure_ascii=True)); print("Spotter lmu avisos", mios, "| datos en la lista", len(L.mas.todo()), "| de la app", L.mas.valores.get("pinchada2")); m_ = L.mas.memoria; t_ = time.time(); [m_.leer() for _ in range(200)]; print("Spotter lmu lee en", round((time.time() - t_) * 5, 2), "ms"); print("Spotter lmu tiempo", agua, L.clima.valores, L.clima._estado, L._sitio); print("Spotter lmu averias", dicho); print("Spotter lmu resumen", L.resumen() if L.jugando() else L.estado); print("Spotter lmu plan", C.plan); sys.stdout.flush(); os._exit(0)
