import urllib.parse, time, pyautogui as g
from pathlib import Path
from playwright.sync_api import sync_playwright
g.FAILSAFE = False; g.press("esc"); time.sleep(1)
for i in range(2): g.screenshot(rf"C:\fotos\escritorio{i}.png"); time.sleep(.9)
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    for i, n in enumerate(Path("paginas.txt").read_text().split("\n")):
        q = b.new_page(viewport={"width": 800, "height": 480}); q.goto("http://127.0.0.1:8888/Dash#" + urllib.parse.quote(n)); time.sleep(7); q.screenshot(path=rf"C:\fotos\p{i:02d}.png")
        if n == "Prueba Paradas": q.mouse.click(300, 160); time.sleep(1); q.screenshot(path=r"C:\fotos\toque.png")
        q.close()
    import os; P = Path(os.environ["LOCALAPPDATA"]) / "SpotterIA" / "pagina.txt"; q = b.new_page(viewport={"width": 800, "height": 480}); q.goto("http://127.0.0.1:8888/Dash#" + urllib.parse.quote("Prueba Paginas")); time.sleep(9); q.screenshot(path=r"C:\fotos\pag_0.png")
    for i, cual in enumerate((3, 0, 2, 0, 1, 0), 1): P.write_text(str(cual)); time.sleep(4); q.screenshot(path=rf"C:\fotos\pag_{i}_pido{cual}.png")
    b.close()
import urllib.request
try: print("Spotter motor", [l for l in Path.home().joinpath("AppData/Local/SpotterIA/registro.txt").read_text(encoding="utf-8").split("\n")[-12:]])
except OSError as e: print(e)
import json, time
D = Path.home() / "AppData/Local/SpotterIA"; print("Spotter version", [l for l in (D / "registro.txt").read_text(encoding="utf-8").split("\n") if "Traceback" in l or "Error" in l][-5:])
