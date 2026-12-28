import urllib.parse, time, pyautogui as g
from playwright.sync_api import sync_playwright
g.FAILSAFE = False
for i in range(3): g.screenshot(rf"C:\fotos\escritorio{i}.png"); time.sleep(.9)
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge"); q = b.new_page(viewport={"width": 800, "height": 480}); q.on("response", lambda r: (r.status >= 400 or "video" in r.url) and print("Spotter red", r.status, r.url[-90:]))
    q.goto("http://127.0.0.1:8888/Dash#" + urllib.parse.quote("Spotter IA - Dashboard")); time.sleep(12)
    for i in range(4): q.screenshot(path=rf"C:\fotos\web{i}.png"); time.sleep(.7)
    v = "[...document.querySelectorAll('video')].map(v => [v.currentTime.toFixed(1), v.videoWidth, v.paused, v.loop, v.currentSrc.slice(-40), v.error && v.error.message])"
    for i in range(10): print("Spotter vídeo", q.evaluate(v)); time.sleep(.8)
    b.close()
