import urllib.request, urllib.parse, time
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8888/"
for u in ("", "Dash", "api/GetGameData"):
    try: r = urllib.request.urlopen(B + u, timeout=15).read(); print("==", u, len(r), r[:300])
    except Exception as e: print("==", u, e)
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge"); q = b.new_page(viewport={"width": 800, "height": 480}); q.on("pageerror", lambda e: print("error", e)); q.on("response", lambda r: r.status >= 400 and print(r.status, r.url))
    q.goto(B + "Dash"); time.sleep(5); q.screenshot(path=r"C:\fotos\lista.png"); print([a.get_attribute("href") for a in q.locator("a").all()][:60])
    q.goto(B + "Dash#" + urllib.parse.quote("Prueba A0")); time.sleep(12)
    for k in range(6): q.screenshot(path=rf"C:\fotos\M{k}.png"); time.sleep(.7)
    a = [q.evaluate("[...document.querySelectorAll('*')].filter(e => /px/.test(e.style.left)).slice(0, 8).map(e => e.style.left)") if i % 1 == 0 and not time.sleep(.05) else 0 for i in range(20)]; print("Spotter movimiento", [x[:3] for x in a])
    for l in "ABC":
        for i in range(7):
            q.goto("about:blank"); q.goto(B + "Dash#" + urllib.parse.quote(f"Prueba {l}{i}")); time.sleep(6 if i else 12); q.screenshot(path=rf"C:\fotos\{l}{i}.png")
