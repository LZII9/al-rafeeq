# -*- coding: utf-8 -*-
"""
Al-Rafeeq · الرفيق — the smart Saudi companion for Tourism, Umrah, Hajj and Business.

Run:
    pip install -r requirements.txt
    streamlit run app.py

Files (one direction: app.py imports the others; nothing imports app.py)
    app.py         shell: page config, sign-in / guest gateway, header, red SOS button, home, AI assistant, router, footer
    ui.py          style (16 languages, RTL), GPS / cookie / voice components, small helpers
    i18n.py        translations (locales/<lang>.json) — t("English text")
    database.py    SQLite: accounts, guests, health profiles, trips and progress, reviews, points, vouchers, caches
    content.py     all data, in sections: shared · tourism · umrah · hajj · business · safety · media · routes
    maps.py        real routes (walk, car, bus/train), 3D maps (pydeck), satellite view, the route/hotel/budget panel
    ai_engine.py   Gemini assistant with voice + offline guide + trip actions + translator
    emergency.py   SOS dialog, health profile, Red Crescent alert, emergency page
    community.py   reviews, recommendations, videos, rewards and vouchers
    tourism.py · umrah.py · hajj.py · business.py   the four modes (team members 1–4)
    my_requests.py trip requests and "My Journey" (section 5)

Optional: GEMINI_API_KEY in .streamlit/secrets.toml or the environment turns on AI answers, voice questions and free translation.
Al-Rafeeq is an independent student project. Nusuk, the Haramain railway, SAR, Visit Saudi and Vision 2030 are linked as
external official resources.
"""
from __future__ import annotations

import streamlit as st

try:  # Al-Rafeeq's widget colours (same as .streamlit/config.toml) when no theme was configured
    from streamlit import config as _cfg

    if not _cfg.get_option("theme.primaryColor"):
        for _k, _v in {"theme.base": "light", "theme.primaryColor": "#0f6b4f", "theme.backgroundColor": "#f7f5f0",
                       "theme.secondaryBackgroundColor": "#f4eee2", "theme.textColor": "#0f172a", "theme.borderColor": "#ebe4d6"}.items():
            _cfg.set_option(_k, _v, where_defined="app.py")
except Exception:
    pass

st.set_page_config(page_title="Al-Rafeeq · الرفيق", page_icon="🧭", layout="wide", initial_sidebar_state="collapsed")

import datetime as dt  # noqa: E402

import ai_engine as ai  # noqa: E402
import business  # noqa: E402
import community  # noqa: E402
import content as C  # noqa: E402
import database as db  # noqa: E402
import emergency  # noqa: E402
import hajj  # noqa: E402
import maps  # noqa: E402
import my_requests  # noqa: E402
import planner  # noqa: E402
import tourism  # noqa: E402
import umrah  # noqa: E402
from i18n import CODES, NATIVE, lang, t, t_in  # noqa: E402
from ui import (BRAND_HTML, EMBLEM_SVG, H, box, build_css, button, cols, esc, img_url, page_hero, photo,  # noqa: E402
                scroll_top, set_cookie, speak, stretch, toast_pending)

COOKIE = "rafeeq_sid"
PAGES = [  # id, icon, label
    ("home", "🏠", "Home"), ("tourism", "🧭", "Tourism"), ("umrah", "🕋", "Umrah"), ("hajj", "🤍", "Hajj"),
    ("business", "💼", "Business"), ("journey", "🧳", "My Journey"), ("assistant", "💬", "Assistant"), ("community", "⭐", "Community"),
]
PAGE_IDS = [p[0] for p in PAGES] + ["emergency", "account"]


# =============================================================================
# Session: who is this traveler?
# =============================================================================
def _browser_lang() -> str:
    try:
        loc = (st.context.locale or "en").lower()
    except Exception:
        loc = "en"
    code = loc.split("-")[0]
    return code if code in CODES else "en"


def _cookie() -> str | None:
    try:
        return st.context.cookies.get(COOKIE)
    except Exception:
        return None


def start_session(uid: int, token: str, remember: bool = True) -> None:
    ss = st.session_state
    ss.uid, ss.sid = uid, token
    if remember:
        ss.need_cookie = token
    user = db.get_user(uid) or {}
    if user.get("lang") in CODES:
        ss.lang = user["lang"]


def load_user() -> dict:
    ss = st.session_state
    db.init_db()
    if not ss.get("uid"):
        token = _cookie()
        uid = db.user_for_session(token)
        if uid and db.get_user(uid):
            start_session(uid, token, remember=False)
        else:
            code = _browser_lang()
            uid = db.create_guest(code)
            ss.lang = code
            start_session(uid, db.create_session(uid))
            ss.show_welcome = True
    user = db.get_user(ss.uid)
    if user is None:  # account removed in another tab
        ss.uid = None
        return load_user()
    ss.setdefault("lang", user.get("lang") or "en")
    ss.points = int(user.get("points") or 0)
    return user


def defaults() -> None:
    ss = st.session_state
    for key, value in {"page": "home", "active_city": "Madinah", "chat": [], "chat_pending": None, "scroll": 0, "gps": None}.items():
        ss.setdefault(key, value)
    if not ss.get("_url_read"):
        ss._url_read = True
        try:
            wanted = st.query_params.get("page")
            if wanted in PAGE_IDS:
                ss.page = wanted
        except Exception:
            pass


def go(page: str, **extra) -> None:
    for k, v in extra.items():
        st.session_state[k] = v
    st.session_state.page = page


def sync_page() -> None:
    ss = st.session_state
    if ss.page not in PAGE_IDS:
        ss.page = "home"
    if ss.page != ss.get("_shown"):
        ss._shown = ss.page
        ss.scroll += 1
    try:
        if st.query_params.get("page") != ss.page:
            st.query_params["page"] = ss.page
    except Exception:
        pass


def set_lang_from_gate() -> None:
    st.session_state.app_lang = st.session_state.get("app_gate_lang")
    set_lang_from_widget()


def set_lang_from_widget() -> None:
    code = st.session_state.get("app_lang")
    if code in CODES:
        st.session_state.lang = code
        db.update_user(int(st.session_state.uid), lang=code)


# =============================================================================
# Sign in, register, or continue as guest (never blocks the app)
# =============================================================================
def do_login(prefix: str) -> None:
    ss = st.session_state
    uid = db.login(ss.get(f"{prefix}_user", ""), ss.get(f"{prefix}_pass", ""))
    if not uid:
        ss[f"{prefix}_msg"] = ("error", t("Wrong username or password."))
        return
    guest = db.get_user(int(ss.uid)) or {}
    if guest.get("is_guest"):
        db.merge_guest(int(ss.uid), uid)
    db.end_session(ss.get("sid"))
    start_session(uid, db.create_session(uid))
    ss.show_welcome = False
    ss.toast = "👋 " + t("Welcome back!")


def do_register(prefix: str) -> None:
    ss = st.session_state
    ok, msg = db.register(int(ss.uid), ss.get(f"{prefix}_ruser", ""), ss.get(f"{prefix}_rpass", ""), ss.get(f"{prefix}_rname", ""))
    if not ok:
        ss[f"{prefix}_msg"] = ("error", t(msg))
        return
    ss.show_welcome = False
    ss.toast = "✅ " + t("Account created — your trips, points and profile are saved.")


def do_logout() -> None:
    ss = st.session_state
    db.end_session(ss.get("sid"))
    uid = db.create_guest(lang())
    start_session(uid, db.create_session(uid))
    ss.chat = []
    ss.gps = None
    ss.toast = t("Signed out. You are browsing as a guest.")


def auth_forms(prefix: str) -> None:
    ss = st.session_state
    tab_in, tab_up = st.tabs(["🔑 " + t("Sign in"), "✨ " + t("Create account")])
    with tab_in:
        st.text_input(t("Username"), key=f"{prefix}_user")
        st.text_input(t("Password"), type="password", key=f"{prefix}_pass")
        st.button(t("Sign in"), key=f"{prefix}_login", type="primary", on_click=do_login, args=(prefix,), **stretch(st.button))
    with tab_up:
        st.text_input(t("Your name"), key=f"{prefix}_rname")
        st.text_input(t("Username"), key=f"{prefix}_ruser", help=t("At least 3 letters or numbers."))
        st.text_input(t("Password"), type="password", key=f"{prefix}_rpass", help=t("At least 6 characters."))
        st.caption(t("Everything you did as a guest (trips, points, health profile) moves into your account."))
        st.button(t("Create account"), key=f"{prefix}_register", type="primary", on_click=do_register, args=(prefix,), **stretch(st.button))
    msg = ss.pop(f"{prefix}_msg", None)
    if msg:
        getattr(st, msg[0])(msg[1])


def welcome_dialog() -> None:
    def close():
        st.session_state.show_welcome = False

    def body():
        H(f'<div class="gate">{EMBLEM_SVG}<div class="w">{esc(t("Welcome to Al-Rafeeq"))}</div>'
          f'<div class="s">{esc(t("Your companion for tourism, Umrah, Hajj and business in Saudi Arabia. Explore right away as a guest, or sign in to keep everything on any device."))}</div></div>')
        if st.session_state.get("app_gate_lang") not in CODES:
            st.session_state.app_gate_lang = lang()
        st.selectbox("🌐 " + t("Language"), CODES, key="app_gate_lang", format_func=lambda c: NATIVE[c], on_change=set_lang_from_gate)
        if st.button("🚀 " + t("Continue as guest"), key="app_gate_guest", type="primary", **stretch(st.button)):
            close()
            st.rerun()
        with st.expander("🔑 " + t("Sign in or create an account")):
            auth_forms("app_gate")
        if not st.session_state.get("show_welcome", True):
            st.rerun()

    st.dialog(t("Welcome"), width="medium", on_dismiss=close)(body)()


# =============================================================================
# Header, SOS button, footer
# =============================================================================
def render_header(user: dict) -> None:
    ss = st.session_state
    info = db.tier_for(int(user.get("points") or 0))
    if ss.get("app_lang") != ss.lang:
        ss.app_lang = ss.lang
    with box("app_topbar"):
        with box("app_brandrow"):
            left, mid, right = cols([2.6, 1.1, 1.6], gap="small", align="center")
            with left:
                H(f'<div class="brand">{EMBLEM_SVG}{BRAND_HTML}<span class="brand-tag">{esc(t("Smart Saudi companion"))}</span></div>')
            with mid:
                with box("app_langsel"):
                    st.selectbox(t("Language"), CODES, key="app_lang", format_func=lambda c: f"🌐 {NATIVE[c]}", on_change=set_lang_from_widget,
                                 label_visibility="collapsed")
            with right:
                r1, r2 = cols([1, 1.15], gap="small", align="center")
                with r1:
                    H(f'<span class="pill">⭐ {int(user.get("points") or 0)} · {info["icon"]} {esc(t(info["name"]))}</span>')
                with r2:
                    with box("app_account_box"):
                        label = ("👤 " + (user.get("full_name") or user.get("username"))) if not user.get("is_guest") else "👤 " + t("Guest · Sign in")
                        button(label[:26], "app_account", on_click=go, kwargs={"page": "account"})
        with box("app_navbar"):
            ncols = cols(len(PAGES), gap="small")
            for col, (pid, icon, label) in zip(ncols, PAGES):
                with col:
                    button(f"{icon} {t(label)}", f"app_nav_{pid}", primary=ss.page == pid, on_click=go, kwargs={"page": pid})
    with box("app_sosfab"):
        if st.button("🆘 SOS", key="app_sos", help=t("Emergency: your location, health profile and one-tap calls")):
            emergency.sos_dialog()


def render_footer() -> None:
    links = [("Nusuk", "https://www.nusuk.sa"), ("Haramain High-Speed Railway", "https://sar.hhr.sa"), ("Saudi Arabia Railways (SAR)", "https://www.sar.com.sa"),
             ("Visit Saudi", "https://www.visitsaudi.com"), ("Vision 2030", "https://www.vision2030.gov.sa"), ("Saudi Red Crescent", "https://www.srca.org.sa")]
    credits = " · ".join(f"{esc(v[1])}" for v in list(C.PHOTOS.values())[:6])
    H(f"""<div class="footer"><div><div class="brand">{EMBLEM_SVG}{BRAND_HTML}</div>
      <p>{esc(t("Al-Rafeeq is an independent student travel companion. Permits, tickets and bookings are issued only by the official platforms — always confirm live rules there. Costs and times are estimates."))}</p>
      <small>{esc(t("Photos and videos: Wikimedia Commons contributors"))} ({credits} …). {esc(t("Maps: © OpenStreetMap contributors, © CARTO, routing by FOSSGIS. Satellite view: Google Maps."))}</small></div>
      <div class="f-links"><span class="lbl">{esc(t("External official resources"))}</span>{''.join(f'<a href="{u}" target="_blank" rel="noopener">{esc(n)} ↗</a>' for n, u in links)}</div></div>""")


# =============================================================================
# Home
# =============================================================================
MODE_CARDS = [  # page, photo, icon, title, description
    ("tourism", "alula_oldtown", "🧭", "Tourism", "Plan by days, budget and interests — AlUla, Jeddah, Taif, NEOM, the Eastern Province."),
    ("umrah", "kaaba", "🕋", "Umrah", "Steps and lap counter, the Haramain train, Rawdah booking, health and SOS."),
    ("hajj", "mina", "🤍", "Hajj", "Five days at the holy sites with reminders, routes, phrases and a health profile."),
    ("business", "riyadh_dusk", "💼", "Business", "Vision 2030 hubs, routes to meetings, executive hotels and Saudi etiquette."),
]


def page_home(user: dict) -> None:
    ss = st.session_state
    pts = int(user.get("points") or 0)
    info = db.tier_for(pts)
    trips = [tr for tr in db.trips(int(ss.uid)) if tr["status"] == "active"]
    avg, n_reviews = db.rating()
    name = user.get("full_name") or ""
    with box("app_hero"):
        c1, c2 = cols([1.08, 1], gap="large", align="center")
        with c1:
            H(f"""<div class="ns-eyebrow">{esc(t("Ahlan wa sahlan"))} · أهلاً وسهلاً{(' · ' + esc(name)) if name else ''}</div>
              <div class="ns-h1" role="heading" aria-level="1">{esc(t("Your companion for Saudi Arabia"))}</div>
              <p class="ns-lead">{esc(t("Tourism, Umrah, Hajj and business in one calm place: real routes in 3D, a saved journey that moves with you, an assistant that speaks your language, and help one tap away."))}</p>
              <div class="kpis"><div class="kpi"><b>{pts}</b><span>{esc(t("Al-Rafeeq points"))}</span></div>
              <div class="kpi"><b>{info['discount']}%</b><span>{info['icon']} {esc(t(info['name']))}</span></div>
              <div class="kpi"><b>{len(trips)}</b><span>{esc(t("active journeys"))}</span></div>
              <div class="kpi"><b>{('⭐ ' + str(avg)) if n_reviews else '—'}</b><span>{esc(t("{n} traveler reviews", n=n_reviews))}</span></div></div>""")
            b1, b2 = cols(2, gap="small")
            with b1:
                community.checkin_button("app_home_checkin")
            with b2:
                button("🧳 " + t("Plan my trip"), "app_home_plan", primary=True, on_click=go, kwargs={"page": "tourism", "tourism_tab": 0})
        with c2:
            H(f'<div class="collage">{photo("nabawi", t("Al-Masjid an-Nabawi"), "🕌")}{photo("alula_rock_hero", t("Elephant Rock (Jabal AlFil)"), "🏜️")}'
              f'{photo("kafd_night", t("King Abdullah Financial District (KAFD)"), "🏙️")}</div>')
    if trips:
        st.markdown("")
        planner.journey_banner(None, "app_home_journey")

    from ui import section_head

    section_head(t("Four modes"), t("Choose how you travel"), t("Each mode has its own clean space — open one, and everything inside is organised in tabs."))
    mc = cols(4, gap="medium")
    for col, (pid, ph, icon, title, desc) in zip(mc, MODE_CARDS):
        with col:
            H(f'<div class="mode-card" title="{esc(t(title))}"><div class="ph-img" style="background-image:url(\'{img_url(ph)}\')"></div>'
              f'<div class="mode-body"><div class="mode-icon">{icon}</div><div class="mode-title">{esc(t(title))}</div><div class="mode-desc">{esc(t(desc))}</div></div></div>')
            button(t("Open {m}", m=t(title)) + " →", f"app_home_mode_{pid}", on_click=go, kwargs={"page": pid})

    section_head(t("Cities"), t("Where will you go?"), t("Swipe through the cities Al-Rafeeq knows best."))
    cards = []
    for c, info_c in C.CITIES.items():
        a, n = db.rating(c)
        cards.append(f'<div class="card"><div class="im" style="background-image:url(\'{img_url(C.CITY_PHOTO.get(c, "hegra"))}\')"></div><div class="bd">'
                     f'<div class="n">{info_c["emoji"]} {esc(t(c))}</div><div class="c">{esc(t(info_c["region"]))}' + (f' · ⭐ {a}' if n else '') +
                     f'</div><div class="d">{esc(t(info_c["blurb"]))}</div></div></div>')
    H('<div class="strip">' + "".join(cards) + "</div>")
    top = db.top_places(8)
    if top:
        section_head(t("Loved by travelers"), t("Top-rated places this season"))
        H('<div class="strip">' + "".join(
            f'<div class="card"><div class="im" style="background-image:url(\'{img_url(C.CITY_PHOTO.get(r["city"], "hegra"))}\')"></div><div class="bd">'
            f'<div class="n">{esc(t(r["place"]))}</div><div class="c">⭐ {r["a"]:.1f} · {r["n"]} · {esc(t(r["city"]))}</div></div></div>' for r in top) + "</div>")
    q1, q2, q3 = cols(3, gap="medium")
    with q1:
        button("💬 " + t("Ask Al-Rafeeq by text or voice"), "app_home_ai", on_click=go, kwargs={"page": "assistant"})
    with q2:
        button("⭐ " + t("Reviews, videos and rewards"), "app_home_community", on_click=go, kwargs={"page": "community"})
    with q3:
        with box("app_home_sos__red"):
            button("🆘 " + t("Emergency and health profile"), "app_home_sos", on_click=go, kwargs={"page": "emergency"})


# =============================================================================
# Assistant: chat (text or voice), trip actions, voice translator
# =============================================================================
QUICK = ["How do I get from Quba Mosque to the airport?", "Plan 5 days in Madinah for history and nature", "Add Elephant Rock to my trip",
         "How do I book Rawdah and the Umrah permit?", "What are the emergency numbers?", "How do my points and discounts work?"]
WELCOME = "Ahlan! I'm Al-Rafeeq. Ask me anything about your trip by typing or with the microphone. I can also change your plan — try “5 days in Madinah for history”."


def run_actions(actions: list[dict]) -> list[str]:
    ss = st.session_state
    uid = int(ss.uid)
    done = []
    for a in actions[:4]:
        kind = a.get("type")
        try:
            if kind == "plan_trip" and a.get("city") in C.CITIES:
                mode = "business" if a.get("mode") == "business" else "tourism"
                prefix = "business_plan" if mode == "business" else "tourism_plan"
                interests = [i for i in (a.get("interests") or []) if i in C.INTERESTS] or ["Spiritual", "History", "Heritage"]
                ss[f"{prefix}_draft"] = planner.plan(mode, a["city"], max(1, min(14, int(a.get("days") or 3))), interests, "Comfort", 2,
                                                         int(a.get("budget") or 5000), (dt.date.today() + dt.timedelta(days=7)).isoformat(), "car")
                ss[f"{mode}_tab"] = 0 if mode == "tourism" else 2
                done.append("🗓️ " + t("A {d}-day plan for {c} is ready in {m} → Plan.", d=int(a.get("days") or 3), c=t(a["city"]), m=t(mode.title())))
            elif kind in ("add_stop", "remove_stop"):
                place = ai.find_place(str(a.get("place", ""))) or next((p for p in C.PLACES if p["name"].lower() == str(a.get("place", "")).lower()), None)
                if not place:
                    continue
                draft = ss.get("tourism_plan_draft")
                trip = None if draft else db.active_trip(uid, "tourism")
                target = draft or trip
                if kind == "add_stop":
                    if target is None:
                        draft = planner.plan("tourism", place["city"], 1, [], "Comfort", 2, 3000, (dt.date.today() + dt.timedelta(days=7)).isoformat(), "car")
                        draft["stops"] = [planner.stop_from(place, 1, "16:30")]
                        ss["tourism_plan_draft"] = draft
                        target = draft
                    else:
                        other_city = place["city"] != target["city"]
                        day = (max([s["day"] for s in target["stops"]] + [0]) + 1) if other_city or not target["stops"] else target["stops"][-1]["day"]
                        target["stops"].append(planner.stop_from(place, day, "16:30"))
                        planner.sort_stops(target)
                    done.append("➕ " + t("Added {p} to your trip.", p=t(place["name"])))
                else:
                    if target is None:
                        continue
                    before = len(target["stops"])
                    target["stops"] = [s for s in target["stops"] if s.get("place", s["name"]) != place["name"] or s.get("done")]
                    if len(target["stops"]) < before:
                        done.append("➖ " + t("Removed {p} from your trip.", p=t(place["name"])))
                if trip is not None:
                    db.save_trip(uid, trip)
                ss.tourism_tab = 0
            elif kind == "set_budget" and int(a.get("budget") or 0) > 0:
                draft = ss.get("tourism_plan_draft")
                if draft:
                    draft["budget"] = int(a["budget"])
                else:
                    trip = db.active_trip(uid, "tourism")
                    if trip:
                        trip["budget"] = int(a["budget"])
                        db.save_trip(uid, trip)
                done.append("💰 " + t("Budget set to SAR {b}.", b=f"{int(a['budget']):,}"))
            elif kind == "open_page" and a.get("page") in PAGE_IDS:
                ss.chat_open_page = a["page"]
        except Exception:
            continue
    return done


def _queue(q: str) -> None:
    st.session_state.chat_pending = t(q)


def _clear_chat() -> None:
    st.session_state.chat = []


def page_assistant(user: dict) -> None:
    ss = st.session_state
    page_hero("nabawi_umbrellas", "💬 " + t("Ask Al-Rafeeq"), t("A companion that knows your plan"),
              t("Type or speak in your language. Al-Rafeeq answers with your trip, city and points in mind — and can change your plan for you."))
    key, model = ai.settings()
    g = ss.get("gps")
    gps_city = maps.nearest_city(g["lat"], g["lon"]) if g else None
    trips = [tr for tr in db.trips(int(ss.uid)) if tr["status"] == "active"]
    mode_html = (f'<span class="mode on"><i></i>{esc(t("AI mode"))} · Gemini</span>' if key
                 else f'<span class="mode off"><i></i>{esc(t("Offline guide — add GEMINI_API_KEY for AI answers and voice"))}</span>')
    H(f'<div class="ctx">{mode_html}<span class="ns-chip chip-green">📍 {esc(t(gps_city or ss.active_city))}</span>'
      f'<span class="ns-chip">🧳 {len(trips)} {esc(t("active journeys"))}</span><span class="ns-chip">⭐ {user.get("points", 0)}</span>'
      f'<span class="ns-chip">🌐 {esc(NATIVE[lang()])}</span></div>')
    tab_chat, tab_tr = st.tabs(["💬 " + t("Chat"), "🌍 " + t("Voice translator")])
    with tab_chat:
        with box("app_quickask"):
            qc = cols(3, gap="small")
            for i, q in enumerate(QUICK):
                with qc[i % 3]:
                    button(t(q), f"app_quick_{i}", on_click=_queue, kwargs={"q": q})
        log = st.container()
        if not ss.chat:
            ss.chat = [{"role": "assistant", "content": t(WELCOME), "welcome": True}]
        with log:
            for i, m in enumerate(ss.chat):
                with st.chat_message(m["role"], avatar="🧭" if m["role"] == "assistant" else "🧳"):
                    st.markdown(m["content"])
                    for d in m.get("done", []):
                        st.success(d)
                    if m.get("note"):
                        st.caption(m["note"])
        typed = st.chat_input(t("Ask Al-Rafeeq — type or tap the microphone…"), key="app_chat_input", accept_audio=True)
        question, audio = None, None
        if typed is not None:
            if isinstance(typed, str):
                question = typed.strip() or None
            else:
                question = (getattr(typed, "text", "") or "").strip() or None
                audio = getattr(typed, "audio", None)
        if not question and not audio and ss.chat_pending:
            question = ss.chat_pending
        ss.chat_pending = None
        if question or audio:
            med = db.get_medical(int(ss.uid))
            with log:
                if question:
                    ss.chat.append({"role": "user", "content": question})
                    with st.chat_message("user", avatar="🧳"):
                        st.markdown(question)
                with st.chat_message("assistant", avatar="🧭"):
                    with st.spinner(t("Al-Rafeeq is thinking…")):
                        if audio is not None and not question:
                            res = ai.answer_audio(audio.getvalue(), getattr(audio, "type", "audio/wav"), user, med, gps_city, ss.page)
                            heard = res.get("transcript") or t("(voice message)")
                            ss.chat.insert(len(ss.chat), {"role": "user", "content": "🎙️ " + heard})
                        else:
                            res = ai.answer(question, user, med, gps_city, ss.page, ss.chat)
                    done = run_actions(res.get("actions") or [])
                    st.markdown(res["text"])
                    for d in done:
                        st.success(d)
                    if res.get("note"):
                        st.caption(res["note"])
            ss.chat.append({"role": "assistant", "content": res["text"], "note": res.get("note", ""), "done": done})
            if done:
                st.rerun()
        last = next((m for m in reversed(ss.chat) if m["role"] == "assistant" and not m.get("welcome")), None)
        a1, a2, a3 = cols([1, 1, 1], gap="small")
        with a1:
            if last and st.toggle("🔊 " + t("Read the last answer aloud"), key="app_read_last"):
                speak(last["content"].replace("*", "")[:800], lang(), key="app_chat_speak_last")
        with a2:
            target = ss.pop("chat_open_page", None)
            if target:
                button("➡️ " + t("Open {p}", p=t(dict((p[0], p[2]) for p in PAGES).get(target, target.title()))), "app_chat_go", primary=True,
                       on_click=go, kwargs={"page": target})
            elif ss.get("tourism_plan_draft"):
                button("🗓️ " + t("Open my plan in Tourism"), "app_chat_plan", primary=True, on_click=go, kwargs={"page": "tourism", "tourism_tab": 0})
        with a3:
            button("🧹 " + t("New chat"), "app_chat_clear", on_click=_clear_chat)
    with tab_tr:
        translator()


def translator() -> None:
    ss = st.session_state
    st.caption(t("Say or type a sentence, pick a language, and Al-Rafeeq translates it and reads it aloud — perfect for taxis, shops and hospitals."))
    c1, c2 = cols([2, 1], gap="small", align="bottom")
    with c1:
        st.text_input(t("Text to translate"), key="app_translator_text", placeholder=t("e.g. Please take me to Quba Mosque"))
    with c2:
        st.selectbox(t("Into"), CODES, index=CODES.index("ar") if lang() != "ar" else 0, key="app_translator_target", format_func=lambda c: NATIVE[c])
    rec = st.audio_input(t("…or record your sentence"), key="app_translator_audio")
    if st.button("🌍 " + t("Translate"), key="app_translator_go", type="primary"):
        text = (ss.get("app_translator_text") or "").strip()
        if rec is not None and not text:
            key, _ = ai.settings()
            if key:
                res = ai.answer_audio(rec.getvalue(), "audio/wav", db.get_user(int(ss.uid)) or {"id": ss.uid}, None, None, "translator")
                text = res.get("transcript") or ""
            else:
                st.warning(t("Voice needs the AI key; please type the sentence."))
        if text:
            out, src = ai.translate(text, ss.app_translator_target)
            ss.app_translator_result = (out, src, ss.app_translator_target, text)
    res = ss.get("app_translator_result")
    if res:
        out, src, code, text = res
        if out:
            H(f'<div class="showcard"><span class="en" dir="auto">{esc(text)}</span><span class="ar" dir="auto" style="color:#0b3d2e">{esc(out)}</span></div>')
            speak(out, code, key="app_translator_speak")
        else:
            st.info(t("Translation of free text needs the AI key or internet. Here are ready phrases you can use offline:"))
    st.markdown("**" + t("Ready phrases") + "**")
    code = ss.get("app_translator_target", "ar")
    rows = [(t(en), (ar if code == "ar" else t_in(code, en)), say) for en, ar, say in C.PHRASES]
    for mine, theirs, say in rows:
        st.markdown(f"- **{mine}** → {theirs}" + (f"  _({say})_" if code == "ar" else ""))


# =============================================================================
# Account
# =============================================================================
def page_account(user: dict) -> None:
    ss = st.session_state
    page_hero(None, "👤 " + t("Account"), t("Your profile and privacy"),
              t("Sign in to keep your trips, points and health profile on any device. Guests keep everything on this browser."), tone="green")
    a, b = cols([1, 1], gap="large")
    with a:
        with st.container(border=True):
            if user.get("is_guest"):
                st.markdown("**" + t("You are browsing as a guest") + "**")
                st.caption(t("Create an account to save your guest data for good."))
                auth_forms("app_account")
            else:
                st.markdown(f"### 👤 {user.get('full_name') or user.get('username')}")
                st.caption(f"@{user.get('username')} · {t('member since')} {str(user.get('created_at'))[:10]}")
                name = st.text_input(t("Your name"), value=user.get("full_name") or "", key="app_account_name")
                if st.button(t("Save"), key="app_account_save"):
                    db.update_user(int(ss.uid), full_name=name.strip())
                    st.rerun()
                st.button("🚪 " + t("Sign out"), key="app_account_logout", on_click=do_logout)
    with b:
        with st.container(border=True):
            st.markdown("**" + t("What Al-Rafeeq stores") + "**")
            st.write("• " + t("Your trips and progress, reviews, points and vouchers."))
            st.write("• " + t("Your health profile — only to show responders in an emergency."))
            st.write("• " + t("Questions to the assistant (without health data) so popular topics can improve the guide."))
            st.caption(t("Location is used only on your screen and for routing; it is not saved."))
            share = st.toggle(t("Let the AI assistant see my health profile"), value=bool(user.get("share_health_ai")), key="app_account_share")
            if share != bool(user.get("share_health_ai")):
                db.update_user(int(ss.uid), share_health_ai=1 if share else 0)
                st.rerun()


# =============================================================================
# Router
# =============================================================================
def main() -> None:
    user = load_user()
    defaults()
    sync_page()
    H(build_css(lang()))
    if st.session_state.get("need_cookie"):
        set_cookie(COOKIE, st.session_state.need_cookie)
        st.session_state.need_cookie = None
    render_header(user)
    if st.session_state.get("show_welcome"):
        welcome_dialog()
    toast_pending()
    page = st.session_state.page
    with box("app_pagebody"):
        try:
            if page == "home":
                page_home(user)
            elif page == "tourism":
                tourism.show_page()
            elif page == "umrah":
                umrah.show_page()
            elif page == "hajj":
                hajj.show_page()
            elif page == "business":
                business.show_page()
            elif page == "journey":
                my_requests.show_page()
            elif page == "assistant":
                page_assistant(user)
            elif page == "community":
                community.page()
            elif page == "emergency":
                emergency.page()
            elif page == "account":
                page_account(user)
        except Exception as exc:  # one section's bug never takes the whole app down (st.rerun is not an Exception)
            st.error(t("This section hit a problem — the rest of Al-Rafeeq keeps working.") + f" {type(exc).__name__}: {exc}")
            with st.expander(t("Details for the developer")):
                st.exception(exc)
    toast_pending()
    render_footer()
    scroll_top(st.session_state.scroll)


main()
