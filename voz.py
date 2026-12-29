import os, sys, time, wave; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); os.environ["SPOTTER_DATOS"] = str(D); import voces, idioma; idioma.poner("es")
C = next((d for d in D.rglob("supertonic") if d.is_dir() and "site-packages" not in str(d)), D / "voces" / "supertonic").parent
for v, t in (("Hombre 7", "Derecha 4, abre. 80."), ("Mujer 8", "[risa] Eso lo tenías controlado, ¿verdad?")):
    a = time.time(); voces.sintetizar(C, v, True, t, "x.wav", ritmo=1.15); w = wave.open("x.wav"); print("Spotter voz", v, round(w.getnframes() / w.getframerate(), 2), "s en", round(time.time() - a, 2))
import copiloto, emociones; print("Spotter módulos bien")
import threading, tempfile, json, urllib.request
os.environ["SPOTTER_DATOS"] = tempfile.mkdtemp(); os.chdir(D / "app")
for m in [m for m in sys.modules if getattr(sys.modules[m], "__file__", None) and str(D / "app") in str(sys.modules[m].__file__)]: del sys.modules[m]
import ventana, spotter
s = ventana.Servidor(); threading.Thread(target=s.serve_forever, daemon=True).start(); base, tok = s.url.split("?t="); base = base.rstrip("/")
def pide(r, d=None): return urllib.request.urlopen(urllib.request.Request(base + r, headers={"X-Token": tok}, data=None if d is None else json.dumps(d).encode()), timeout=20).read().decode()
print("Spotter simple", len(pide("/api/simple").split("\n")), "| estado", {p: len(pide("/api/estado?p=" + p)) for p in ("copiloto", "tablero", "carrera")}); print("Spotter guarda", pide("/api/revision", {"que": "copiloto", "ajuste": {"velocidad": 1.3}}), spotter.COPILOTO.ajuste["velocidad"]); sys.stdout.flush(); os._exit(0)
