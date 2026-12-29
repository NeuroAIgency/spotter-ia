import os, sys, time, tempfile, threading; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; os.environ["SPOTTER_DATOS"] = tempfile.mkdtemp(); sys.path.insert(0, str(D / "app"))
import numpy as np, spotter as S, banco, conduccion, copiloto, cuaderno, idioma
S.CARPETA_VOCES = next((p for p in (D / "voces", D / "app" / "voces") if p.is_dir()), S.CARPETA_VOCES); idioma.poner("es"); C = S.COPILOTO; C.poner({"voz": "Hombre 7"}); p = banco.Banco("rally").pista
V = conduccion.Vuelta([(s, t, v * 3.6, 80, 0, 0, np.degrees(c * v), 0, 0) for s, t, v, c in zip(p.s, p.t, p.v, p.curva)], p.dura, None, True, 1000); V.crudo["y"] = np.interp(V.crudo["pos"], p.s, p.alto)
t = time.time(); r = C.oir(); print("Spotter copi muestra", len(r), "frases en", round(time.time() - t, 1), "s:", r[0][0], "| dura", round(len(r[0][1]) / r[0][2], 1), "pico", int(np.abs(r[0][1]).max()))
C.probar(banco.JUEGO, "t", cuaderno.enriquecer(copiloto.sacar_notas(V, p.largo), V.crudo, p.largo), p.largo); t = time.time(); uno = None
while C.listas()[0] < C.listas()[1] and time.time() - t < 240:
    if C.listas()[0] and not uno: uno = round(time.time() - t, 1)
    time.sleep(.05)
m = []
for x in C.frases:
    for k in ((1.0,), (1.25,), (1.1, True)):
        if "trozos" in x: a = time.time(); C._montada(x, *k); m.append(1000 * (time.time() - a))
print("Spotter copi tramo", C.listas(), "primera a los", uno, "s, todas a los", round(time.time() - t, 1), "s | montar", round(float(np.mean(m))), "ms, la peor", round(max(m)), "ms"); print("Spotter copi notas", [x["texto"] for x in C.frases[:4]]); sys.stdout.flush(); os._exit(0)
