import pyautogui as p, time
p.FAILSAFE = False
s = lambda n: p.screenshot(rf"C:\fotos\{n}.png")
s("4-a"); p.click(822, 601); time.sleep(5); s("4-b"); p.click(903, 17); time.sleep(4); s("4-c"); p.click(958, 374); time.sleep(1); p.click(845, 471); time.sleep(8); s("4-d")
p.click(169, 250); time.sleep(8); s("5-a")
for i, x in enumerate((400, 480, 560, 640)): p.click(x, 75); time.sleep(4); s(f"6-{i}")
