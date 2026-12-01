"""Erstellt die README-Screenshots aus dem Demo-Modus (braucht: pip install playwright && playwright install chromium)."""
import os, subprocess, sys, time
from playwright.sync_api import sync_playwright

HIER = os.path.dirname(os.path.abspath(__file__)); ZIEL = os.path.join(HIER, "..", "docs", "screenshots"); os.makedirs(ZIEL, exist_ok=True)
srv = subprocess.Popen([sys.executable, os.path.join(HIER, "demo.py")], env={**os.environ, "DEMO_PORT": "3999"})
time.sleep(4)
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context(viewport={"width": 1366, "height": 900}, http_credentials={"username": "demo", "password": "demo"}, device_scale_factor=1.5)
        pg = c.new_page(); U = "http://localhost:3999"
        for name, pfad, voll in [("uebersicht", "/", True), ("verlauf", "/verlauf", False), ("kosten", "/kosten?z=woche", True), ("gelernt", "/lernen", False), ("ordnung", "/ordnung", False), ("einstellungen", "/einstellungen", False)]:
            pg.goto(U + pfad); pg.wait_for_timeout(900); pg.screenshot(path=f"{ZIEL}/{name}.png", full_page=voll)
        pg.goto(U + "/suche"); pg.fill("#frage", "Wo finde ich die Lohnsteuerbescheinigungen für 2025?"); pg.keyboard.press("Enter")
        pg.wait_for_selector(".karteikarte"); pg.wait_for_timeout(800); pg.screenshot(path=f"{ZIEL}/ki-suche.png")
        m = b.new_context(viewport={"width": 390, "height": 844}, http_credentials={"username": "demo", "password": "demo"}, device_scale_factor=2)
        mp = m.new_page(); mp.goto(U + "/"); mp.wait_for_timeout(900); mp.screenshot(path=f"{ZIEL}/handy.png")
        b.close()
finally:
    srv.terminate()
print("Screenshots in", ZIEL)
