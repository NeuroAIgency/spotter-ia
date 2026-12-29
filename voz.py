import os, sys, time, wave; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); os.environ["SPOTTER_DATOS"] = str(D); import voces, idioma; idioma.poner("es")
C = next((d for d in D.rglob("supertonic") if d.is_dir() and "site-packages" not in str(d)), D / "voces" / "supertonic").parent
for v, t in (("Hombre 7", "Derecha 4, abre. 80."), ("Mujer 8", "[risa] Eso lo tenías controlado, ¿verdad?")):
    a = time.time(); voces.sintetizar(C, v, True, t, "x.wav", ritmo=1.15); w = wave.open("x.wav"); print("Spotter voz", v, round(w.getnframes() / w.getframerate(), 2), "s en", round(time.time() - a, 2))
import copiloto, emociones; print("Spotter módulos bien")
