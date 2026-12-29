import pyautogui as p, time
p.FAILSAFE = False
def cierra():   # la bienvenida de SimHub tapa el aviso del plugin; su aspa cambia de sitio con la ventana
    for x in (928, 876): p.click(x, 17); time.sleep(1.5)
for k in range(3): time.sleep(8); p.click(796, 601)
time.sleep(5); p.screenshot(r"C:\fotos\2-plugin.png")
for k in range(2):
    p.click(954, 374); time.sleep(1); p.click(845, 471); time.sleep(4); cierra()
time.sleep(4); p.screenshot(r"C:\fotos\3-tras-plugin.png")
