import os, sys, time, subprocess, threading; from pathlib import Path
D = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA"; sys.path.insert(0, str(D / "app")); import chat, teclado, actores
I = chat.IRacing()
try: I.mandar("3", "x", "no debe salir"); print("Spotter chat MAL: ha escrito sin iRacing")
except chat.NoSePuede as e: print("Spotter chat sin iRacing:", e)
teclado.poner("lo que tenía copiado el piloto ñ"); py = sys.argv[1]; exe = str(Path(py).with_name("iRacingSim64DX11.exe")); __import__("shutil").copyfile(py, exe); p = subprocess.Popen([exe, "iracing_falso.py"]); time.sleep(5)
import ctypes; u = ctypes.windll.user32; u.SetCursorPos(500, 370); u.mouse_event(2, 0, 0, 0, 0); u.mouse_event(4, 0, 0, 0, 0); time.sleep(1); print("Spotter chat delante", I.delante())
for t in ("Blue flag, you are a lap down. Please let me pass", "Danke für den Platz, más tarde ñ"): I.mandar("3", "Max", t); time.sleep(1)
print("Spotter chat escrito", Path("chat_falso.txt").read_text(encoding="utf-8").split("\n"), "| portapapeles:", teclado.leer()); p.kill()
A = actores.ACTUAL.en(D / "voces"); a = time.time(); A.instalar(); print("Spotter actores", round(time.time() - a), "s", A.estado(), "| queda", A.carpeta.exists())
# Con el motor ya bajado, a mano: que hable y que muera con el programa.
real = actores.Actores.medir; actores.Actores.medir = lambda s: (0.1, "gráfica de pega"); A.instalar(); print("Spotter actores forzado", A.listo(), A.fallo); a = time.time(); r = A.hablar("Andrés", "¡Cuidado, frena!"); print("Spotter actores habla", r and round(len(r[0]) / r[1], 1), "s en", round(time.time() - a, 1), "registro:", [l for l in (A.carpeta / "motor.log").read_text(errors="replace").split("\n") if "ulkan" in l][:4]); sys.stdout.flush(); print("Spotter motor vivo", b"tts-server" in subprocess.run(["tasklist"], capture_output=True).stdout, flush=True); os._exit(0)
