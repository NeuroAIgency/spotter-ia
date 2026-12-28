import pyautogui as p, time
p.FAILSAFE = False
p.screenshot(r"C:\fotos\4-arranque.png"); p.click(168, 250); time.sleep(6); p.screenshot(r"C:\fotos\5-dashstudio.png")
for x in (400, 500, 600, 700):
    p.click(x, 75); time.sleep(3); p.screenshot(rf"C:\fotos\6-pestana-{x}.png")
