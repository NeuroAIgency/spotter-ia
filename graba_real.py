import os, sys, time, subprocess; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import av, numpy as np, grabadora, grabadora_proceso as G
def dice(*a): print("Spotter graba", *a, flush=True)
try: dice("pantallas", G.pantallas(), "del juego", G.del_juego())
except Exception as e: dice("pantallas FALLA", repr(e))
try:
    g = G.abrir_pantalla(G.del_juego()); f = next(g); dice("ddagrab", f)
except Exception as e: dice("ddagrab no va aqui:", repr(e)[:200])
import soundcard; dice("soundcard", soundcard.__name__, [str(x) for x in soundcard.all_speakers()])
g = grabadora.Grabadora(lambda: Path(r"C:\\fotos")); g.encender(); time.sleep(70); dice("estado", g.estado())
t = time.time()
try:
    ruta, dura, suena = g.guardar(); dice("guardado", ruta.name, dura, "suena", suena, "tarda", round(time.time() - t, 2), "MB", round(ruta.stat().st_size / 1e6, 1))
    with av.open(str(ruta)) as c:
        v = c.streams.video[0]; T, L = [], []
        for f in c.decode(video=0): T.append(float(f.pts * f.time_base)); L.append(f.to_ndarray(format="gray")[::20, ::20].mean())
        dice("video", v.codec_context.name, v.width, v.height, len(T), "de", round(T[0], 2), "a", round(T[-1], 2), "salto mayor", round(float(np.diff(T).max()), 2), "luz", round(float(np.mean(L)), 1))
except Exception as e: dice("FALLA", repr(e))
import ctypes; dice("prioridad", hex(ctypes.windll.kernel32.GetPriorityClass(int(g.proceso._handle)))); r = subprocess.run(["powershell", "-c", f"(Get-Process -Id {g.proceso.pid}).CPU"], capture_output=True, text=True); dice("cpu en segundos", r.stdout.strip()); dice("registro", g.final_del_registro()); g.apagar(); os._exit(0)
