"""Headless run of every Al-Rafeeq page and the main flows with Streamlit's AppTest."""
import os, sys, tempfile, pathlib
APP = pathlib.Path(__file__).resolve().parents[1] / "app.py"
os.environ["RAFEEK_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
    os.environ.pop(k, None)
from streamlit.testing.v1 import AppTest

fails = 0
def check(at, label):
    global fails
    errs = [e.value for e in at.exception] + [x.body for x in at.error]
    if errs:
        fails += 1
        print("FAIL", label, [str(e)[:300] for e in errs[:2]])
    else:
        print("ok  ", label)

def fresh(page="home", **state):
    at = AppTest.from_file(str(APP), default_timeout=90)
    at.session_state["page"] = page
    at.session_state["show_welcome"] = False
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    return at

def btn(at, key):
    for b in at.button:
        if b.key == key:
            return b
    raise KeyError(key)

for page in ["home", "tourism", "umrah", "hajj", "business", "journey", "assistant", "community", "emergency", "account"]:
    check(fresh(page), f"page {page}")
for code in ["ar", "ur", "zh", "ko", "fa"]:
    at = fresh("home", lang=code); check(at, f"home in {code}")

# welcome gateway
at = AppTest.from_file(str(APP), default_timeout=90); at.run(); check(at, "first visit (welcome dialog)")

# Umrah + Hajj modules open
at = fresh("umrah", umrah_open=True); check(at, "umrah modules")
btn(at, "umrah_tawaf_count_add").click().run(); check(at, "umrah lap")
at = fresh("hajj", hajj_open=True); check(at, "hajj modules")
btn(at, "hajj_start_journey").click().run(); check(at, "hajj journey template")
print("   active hajj trip stops:", len(at.session_state["_dbg"] if False else []))

# Tourism builder → save → finish stops
at = fresh("tourism")
btn(at, "tourism_plan_build").click().run(); check(at, "tourism build plan")
draft = at.session_state["tourism_plan_draft"]
print("   draft:", draft["title"], len(draft["stops"]), "stops; hotel:", (draft["hotel"] or {}).get("name"))
btn(at, "tourism_plan_rm_0").click().run(); check(at, "remove stop")
at.selectbox(key="tourism_plan_addpick").set_value("elephant_rock").run()
btn(at, "tourism_plan_addbtn").click().run(); check(at, "add Elephant Rock")
print("   cities in draft:", sorted({s["city"] for s in at.session_state["tourism_plan_draft"]["stops"]}))
btn(at, "tourism_plan_save").click().run(); check(at, "save journey")
for i in range(3):
    keys = [b.key for b in at.button if b.key and b.key.startswith("tourism_journey_done_")]
    if not keys: break
    btn(at, keys[0]).click().run()
check(at, "finish 3 stops")
print("   points now:", at.session_state["points"])

# Routes in every mode (offline-safe)
for page, prefix in [("tourism", "tour_r"), ("business", "biz_r")]:
    at = fresh(page, tourism_tab=2, business_tab=1)
    check(at, f"{page} route panel")
at = fresh("umrah", umrah_open=True, umrah_tab=2); check(at, "umrah route panel")
at = fresh("hajj", hajj_open=True, hajj_tab=2); check(at, "hajj route panel")

# Emergency: health profile + dispatch
at = fresh("emergency", emergency_tab=1)
at.text_input(key="emergency_page_m_name").set_value("Test Pilgrim")
at.multiselect(key="emergency_page_m_cond").set_value(["Anemia", "Dizziness or fainting"])
at.text_input(key="emergency_page_m_cphone").set_value("+966500000000")
for b in at.button:
    if "health profile" in str(b.label).lower():
        b.click(); break
at.run(); check(at, "save health profile")
at = fresh("emergency"); check(at, "emergency dispatch")
codes = [c.value for c in at.code]
print("   alert text has anemia:", any("فقر دم" in c for c in codes), "| wa link:", any("wa.me/966500000000" in (getattr(l, "proto", None) and l.proto.url or "") for l in at.get("link_button")))

# Community
at = fresh("community")
at.session_state["community_stars"] = 4
at.text_area(key="community_comment").set_value("هادئ جداً بعد الفجر والخدمة ممتازة والمكان نظيف جداً").run()
btn(at, "community_submit").click().run(); check(at, "submit review")
print("   msg:", [s.value for s in at.success][:1], [s.value for s in at.info][:1])
btn(at, "community_support").click().run(); check(at, "recommend place")

# Assistant offline + actions
at = fresh("assistant")
for i in range(6):
    btn(at, f"app_quick_{i}").click().run()
check(at, "assistant quick asks")
chat = at.session_state["chat"]
print("   last answers:", [m["content"][:70].replace("\n", " ") for m in chat[-4:] if m["role"] == "assistant"])
print("   actions done:", [d for m in chat for d in m.get("done", [])])
at.chat_input(key="app_chat_input").set_value("أبي ٤ أيام في المدينة المنورة للتاريخ وميزانيتي 6000 ريال").run(); check(at, "arabic plan request")
d = at.session_state["tourism_plan_draft"]; print("   ->", at.session_state["chat"][-1].get("done"), "| draft:", d["title"], d["budget"], [s["name"] for s in d["stops"]][:6])

# Account: register
at = fresh("account")
at.text_input(key="app_account_rname").set_value("Tamim")
at.text_input(key="app_account_ruser").set_value("tamim_test")
at.text_input(key="app_account_rpass").set_value("secret123")
btn(at, "app_account_register").click().run(); check(at, "register")
print("   user now:", [b.label for b in at.button if b.key == "app_account"])

# ---- every widget key must start with the name of the file that owns it
ALLOWED = ("app_", "tourism_", "umrah_", "hajj_", "business_", "my_requests_", "community_", "emergency_")
bad = set()
def audit(at, label):
    for kind in ("button", "selectbox", "text_input", "text_area", "number_input", "checkbox", "radio", "multiselect", "toggle",
                 "date_input", "time_input", "chat_input", "button_group", "slider"):
        try:
            items = getattr(at, kind)
        except Exception:
            continue
        for w in items:
            k = getattr(w, "key", None)
            if k and not k.startswith(ALLOWED):
                bad.add((label, k))
for page, extra in [("home", {}), ("tourism", {}), ("tourism", {"tourism_tab": 1}), ("tourism", {"tourism_tab": 2}), ("tourism", {"tourism_tab": 3}),
                    ("umrah", {"umrah_open": True}), ("hajj", {"hajj_open": True}), ("business", {}), ("business", {"business_tab": 1}),
                    ("journey", {}), ("assistant", {}), ("community", {}), ("emergency", {}), ("account", {})]:
    at = fresh(page, **extra); audit(at, page)
print("key audit:", "all keys prefixed" if not bad else sorted(bad)[:15])
if bad:
    fails += 1
print("FAILS:", fails)
sys.exit(1 if fails else 0)
