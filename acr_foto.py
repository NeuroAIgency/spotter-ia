import time, urllib.parse
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge"); q = b.new_page(viewport={"width": 800, "height": 480}); q.goto("http://127.0.0.1:8888/Dash#" + urllib.parse.quote("Prueba Rally")); time.sleep(8)
    for i in range(2): q.screenshot(path=rf"C:\fotos\acr_dash{i}.png"); time.sleep(1.5)
    b.close()
