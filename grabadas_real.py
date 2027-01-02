import os, sys, tempfile, time; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; os.environ["SPOTTER_DATOS"] = tempfile.mkdtemp(); sys.path.insert(0, str(D / "app"))
import numpy as np, grabadas, copiloto, idioma
idioma.poner("es"); G = grabadas.ACTUAL.en(tempfile.mkdtemp()); C = copiloto.Copiloto(Path(tempfile.mkdtemp()), lambda *a: None, lambda *a: None); F = C._en_frases(C._de_muestra(), 1)
for n in grabadas.VOCES:
    t = time.time(); b = G.bajar(n); V = G.voz(n); y = V.montar(V.notas_de(F[0]["piezas"])); print("Spotter voz grabada", n, b, round(time.time() - t, 1), "s, dura", round(len(y) / 48000, 1), "pico", round(float(np.abs(y).max()), 2))
