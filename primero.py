import pyautogui as p, time
p.FAILSAFE = False
for _ in range(3): time.sleep(8); p.click(796, 601)
time.sleep(5); p.screenshot(r"C:\fotos\2-plugin.png")
p.click(954, 374); time.sleep(1); p.click(845, 471); time.sleep(6); p.screenshot(r"C:\fotos\3-tras-plugin.png")
