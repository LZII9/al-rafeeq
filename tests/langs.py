import time, os
from playwright.sync_api import sync_playwright
OUT = os.path.expanduser("~/Projects/alrafeeq/tests/shots/")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/brave-origin", headless=True)
    for code, page in [("ur", "tourism"), ("zh", "hajj"), ("ar", "emergency")]:
        ctx = b.new_context(viewport={"width": 1440, "height": 1000}, locale=code, geolocation={"latitude": 21.4225, "longitude": 39.8262}, permissions=["geolocation"])
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:8767/?page={page}", wait_until="domcontentloaded"); pg.wait_for_selector(".st-key-app_topbar", timeout=60000); time.sleep(5)
        if pg.locator(".st-key-app_gate_guest button").count(): pg.locator(".st-key-app_gate_guest button").first.click(); time.sleep(4)
        if page == "hajj":
            pg.locator(".st-key-hajj_open_button button").first.click(); time.sleep(4)
        pg.screenshot(path=OUT + f"lang_{code}_{page}.png")
        print(code, page, "exceptions", pg.locator('[data-testid="stException"]').count())
        ctx.close()
    b.close()
