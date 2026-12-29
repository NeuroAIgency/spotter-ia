import pyautogui as p, time
p.FAILSAFE = False
def azules():   # los tres botones azules de la bienvenida de SimHub, que tapa el aviso del plugin
    f = p.screenshot(); return [x for x in range(280, 1000) if (lambda c: c[2] > 140 and c[0] < 60)(f.getpixel((x, 240)))]
corre = [0]   # cuánto se ha movido la ventana respecto a donde se midieron los clics
def cierra():   # el aspa está a la derecha del último botón, y la ventana cambia de sitio en cada arranque
    for _ in range(5):
        a = azules()
        if len(a) < 300: return print("Spotter bienvenida cerrada")
        corre[0] = max(a) + 18 - 902; p.click(max(a) + 18, 17); time.sleep(2.5)
for k in range(3): time.sleep(8); p.click(796, 601)
time.sleep(5); p.screenshot(r"C:\fotos\2-plugin.png")
cierra(); time.sleep(2); print("Spotter ventana corrida", corre[0]); p.click(954 + corre[0], 374); time.sleep(1); p.screenshot(r"C:\fotos\2b-plugin.png"); p.click(845 + corre[0], 471)
time.sleep(4); p.screenshot(r"C:\fotos\3-tras-plugin.png")
# SimHub reinicia sus complementos al aceptar: hasta que el nuestro no esté en marcha no se sigue, o no lo deja guardado.
import os, pathlib
R = pathlib.Path(os.environ["LOCALAPPDATA"]) / "SpotterIA" / "registro.txt"; t = time.time()
while time.time() - t < 90 and not R.exists(): time.sleep(2)
print("Spotter arranca en SimHub:", R.exists(), round(time.time() - t), "s"); time.sleep(15); p.screenshot(r"C:\fotos\4-en-marcha.png")
