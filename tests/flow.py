import time, os, sys
from playwright.sync_api import sync_playwright
OUT = os.path.expanduser("~/Projects/alrafeeq/tests/shots/")
U = "http://127.0.0.1:8767/"
def settle(pg, t=2.5):
    time.sleep(t)
    try: pg.wait_for_function("() => !document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=30000)
    except Exception: pass
    time.sleep(1)
def full(pg, name, w=1440):
    settle(pg)
    h = pg.evaluate("""() => { const m = document.querySelector('[data-testid="stMain"]') || document.scrollingElement; return Math.max(m.scrollHeight, document.body.scrollHeight); }""")
    pg.set_viewport_size({"width": w, "height": min(h + 40, 14000)}); time.sleep(3)
    pg.screenshot(path=OUT + name + ".png", full_page=True)
    print(name, h, "exceptions:", pg.locator('[data-testid="stException"]').count(), "errors:", pg.locator('[data-testid="stAlertContentError"]').count(), flush=True)
    pg.set_viewport_size({"width": w, "height": 1000})
def click(pg, key, t=2.5):
    pg.locator(f"[class*='st-key-{key}'] button, [class*='st-key-{key}'] a").first.click(); settle(pg, t)
def nav(pg, page):
    click(pg, f"app_nav_{page}")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/brave-origin", headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, geolocation={"latitude": 24.46868, "longitude": 39.61116, "accuracy": 25},
                        permissions=["geolocation"], locale="en-US")
    pg = ctx.new_page(); errs = []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.goto(U, wait_until="networkidle"); pg.wait_for_selector(".st-key-app_topbar", timeout=60000); settle(pg, 3)
    pg.screenshot(path=OUT + "01_welcome.png"); print("welcome dialog:", pg.locator('[role="dialog"]').count())
    pg.locator(".st-key-app_gate_guest button").click(); settle(pg)
    full(pg, "02_home")
    nav(pg, "tourism"); click(pg, "tourism_plan_build", 4); full(pg, "03_tourism_draft")
    click(pg, "tourism_plan_save", 4); full(pg, "04_tourism_saved")
    click(pg, "tourism_journey_done_", 3)
    pg.get_by_role("tab").nth(2).click(); settle(pg, 6); full(pg, "05_tourism_routes")
    pg.get_by_role("tab", name="🛰️").first.click() if False else None
    nav(pg, "hajj"); click(pg, "hajj_open_button"); settle(pg, 2)
    pg.locator("button.rf-geo").first.click(); settle(pg, 4); full(pg, "06_hajj_health")
    pg.locator(".st-key-app_sos button").first.click(); settle(pg, 4); pg.screenshot(path=OUT + "07_sos_dialog.png"); print("sos dialog:", pg.locator('[role="dialog"]').count())
    pg.keyboard.press("Escape"); settle(pg)
    nav(pg, "umrah"); click(pg, "umrah_open_button"); settle(pg, 2); full(pg, "08_umrah")
    nav(pg, "community"); full(pg, "09_community")
    nav(pg, "assistant"); click(pg, "app_quick_1", 4); click(pg, "app_quick_0", 4); full(pg, "10_assistant")
    nav(pg, "journey"); full(pg, "11_journey")
    nav(pg, "business"); full(pg, "12_business")
    pg.locator(".st-key-app_sos button").first.click(); settle(pg, 2); pg.locator(".st-key-emergency_dialog_full button").first.click(); settle(pg, 3); full(pg, "13_emergency")
    pts_before = pg.locator(".pill").first.inner_text()
    pg.goto(U, wait_until="networkidle"); pg.wait_for_selector(".st-key-app_topbar"); settle(pg, 3)
    print("cookie keeps user:", pts_before, "->", pg.locator(".pill").first.inner_text(), "| welcome shown again:", pg.locator('[role="dialog"]').count())
    print("console errors:", [e for e in errs if "favicon" not in e][:6])
    ctx.close()
    ctx2 = b.new_context(viewport={"width": 412, "height": 900}, locale="ar-SA")
    m = ctx2.new_page(); m.goto(U, wait_until="networkidle"); m.wait_for_selector(".st-key-app_topbar", timeout=60000); settle(m, 3)
    m.screenshot(path=OUT + "14_mobile_ar_welcome.png")
    m.locator(".st-key-app_gate_guest button").click(); settle(m)
    full(m, "15_mobile_ar_home", 412)
    b.close()
