import pyautogui as p, time
p.FAILSAFE = False
def cierra():   # la bienvenida de SimHub tapa el aviso del plugin; su aspa cambia de sitio con la ventana
    def abierta():   # sus tres botones azules
        f = p.screenshot(); return sum(1 for x in range(400, 900, 10) if (lambda c: c[2] > 140 and c[0] < 60)(f.getpixel((x, 240)))) > 25
    for x in (928, 876, 928, 876):
        if abierta(): p.click(x, 17); time.sleep(2)
for k in range(3): time.sleep(8); p.click(796, 601)
time.sleep(5); p.screenshot(r"C:\fotos\2-plugin.png")
cierra(); time.sleep(2); p.click(954, 374); time.sleep(1); p.click(845, 471)
time.sleep(4); p.screenshot(r"C:\fotos\3-tras-plugin.png")
