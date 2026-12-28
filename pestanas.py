import pyautogui as p, time
p.FAILSAFE = False
s = lambda n: p.screenshot(rf"C:\fotos\{n}.png")
p.click(877, 17); time.sleep(4); s("4-cerrada"); p.click(143, 250); time.sleep(7); s("5-dashstudio")
for i, (x, y) in enumerate(((345, 62), (420, 62), (500, 62), (580, 62))):
    p.click(x, y); time.sleep(3); s(f"6-{i}")
p.hotkey("win", "d"); time.sleep(4); s("7-escritorio")
