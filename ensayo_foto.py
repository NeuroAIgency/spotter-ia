import time, subprocess, shutil, os, sys, pyautogui as g
from pathlib import Path; from playwright.sync_api import sync_playwright
g.FAILSAFE = False; S = Path(os.environ["ProgramFiles(x86)"]) / "SimHub"; O = Path(r"C:\fotos")
for i in range(4): g.screenshot(str(O / f"ensayo_wpf_{i}.png")); time.sleep(.7)
cpu = lambda: float(subprocess.run(["powershell", "-c", "(Get-Process SimHubWPF).CPU.ToString([Globalization.CultureInfo]::InvariantCulture)"], capture_output=True, text=True).stdout.strip() or 0)
ram = lambda: subprocess.run(["powershell", "-c", "[int]((Get-Process SimHubWPF).WorkingSet64/1MB)"], capture_output=True, text=True).stdout.strip()
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge"); q = b.new_page(viewport={"width": 800, "height": 480}); q.goto("http://127.0.0.1:8888/Dash#Ensayo"); time.sleep(8)
    for i in range(4): q.screenshot(path=str(O / f"ensayo_web_{i}.png")); time.sleep(.5)
    (O / "ensayo.html").write_text(q.content(), encoding="utf-8"); q.close()
    for n in ("", "prop", "isnull", "js"):
        q = b.new_page(viewport={"width": 800, "height": 480})
        if n: q.goto("http://127.0.0.1:8888/Dash#Ensayo%20coste%20" + n)
        time.sleep(10); a, t0 = cpu(), time.time(); time.sleep(15); z = cpu(); cambios = q.evaluate("async()=>{let n=0;const o=new MutationObserver(()=>n++);o.observe(document.documentElement,{subtree:true,childList:true,characterData:true,attributes:true});await new Promise(r=>setTimeout(r,4000));return n/4}"); print(f"Spotter coste {n or 'nada'}: {100 * (z - a) / (time.time() - t0):.0f} % de un nucleo, {ram()} MB, {cambios:.0f} cambios/s"); q.screenshot(path=str(O / f"coste_{n or 'nada'}.png")); q.close()
    b.close()
X = O / "simhub"; X.mkdir(exist_ok=True); shutil.copytree(S / "Web", X / "Web", dirs_exist_ok=True)
for n in ("SimHub.Plugins.dll", "SimHub.Plugins.Web.dll", "GameReaderCommon.dll", "SimHubWPF.exe"): (S / n).is_file() and shutil.copy(S / n, X)
(X / "lista.txt").write_text("\n".join(str(f.relative_to(S)) for f in S.rglob("*") if f.is_file()), encoding="utf-8")
