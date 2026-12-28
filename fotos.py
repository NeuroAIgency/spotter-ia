import urllib.request, urllib.parse, time
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8888/"
for u in ("", "Dash", "api/GetGameData"):
    try: r = urllib.request.urlopen(B + u, timeout=15).read(); print("==", u, len(r), r[:300])
    except Exception as e: print("==", u, e)
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge"); q = b.new_page(viewport={"width": 800, "height": 480}); q.on("pageerror", lambda e: print("error", e)); q.on("response", lambda r: r.status >= 400 and print(r.status, r.url))
    q.goto(B + "Dash"); time.sleep(5); q.screenshot(path=r"C:\fotos\lista.png"); print([a.get_attribute("href") for a in q.locator("a").all()][:60])
    for i in range(16):
        q.goto("about:blank"); q.goto(B + "Dash#" + urllib.parse.quote(f"Prueba E{i}")); time.sleep(5 if i else 14); q.screenshot(path=rf"C:\fotos\E{i}.png"); time.sleep(.8); q.screenshot(path=rf"C:\fotos\F{i}.png")
    for i in (0, 1): q.goto("about:blank"); q.goto(B + "Dash#" + urllib.parse.quote(f"Prueba B{i}")); time.sleep(5); q.screenshot(path=rf"C:\fotos\B{i}.png")
