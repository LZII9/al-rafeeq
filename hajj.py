"""
hajj.py — Team Member 3: Hajj mode.

A reassuring introduction first. One button opens the four parts, each in its own tab:
    ❤️ Health & SOS   📅 Stages & tracker   🗺️ Routes, camp & budget   🗣️ Phrases & support

Simple on purpose: the health form, the SOS alert, the route panel and the journey engine are one call each.
Every widget key starts with "hajj_".
"""
import streamlit as st

import content as C
import database as db
import emergency
import maps
import planner
from i18n import t
from ui import H, box, button, cols, esc, page_hero, speak

INTRO = [
    ("🤍", "A journey of the heart", "Hajj is performed from 8 to 13 Dhul Hijjah in Makkah and the holy sites, with a licensed Hajj company."),
    ("❤️", "Health comes first", "Heat and crowds are the biggest risks. Save your health profile so responders know your conditions."),
    ("🚇", "Moving between the sites", "Mashaaer Metro, company buses and long walking paths link Mina, Arafat and Muzdalifah."),
]


def open_modules():
    st.session_state["hajj_open"] = True


# ---- the four tabs ----------------------------------------------------------------------
def show_health_tab():
    st.markdown("#### ❤️ " + t("Pilgrim health profile and Red Crescent alert"))
    st.write(t("Record conditions such as anemia, dizziness or diabetes. If you feel unwell, the red SOS button shows your GPS location and "
               "these details, ready for the Red Crescent (997)."))
    left, right = cols([1, 1.25], gap="large")
    with left:
        emergency.dispatch_panel("hajj_sos", compact=True)
    with right:
        emergency.medical_form("hajj_health")


def show_day(day, site):
    """One day of Hajj: only the activities at the chosen holy site (or all of them)."""
    rows = []
    for step in C.HAJJ_STEPS:
        if step["day"] == day:
            if site == "All sites" or step["site"] == site:
                rows.append(step)
    if not rows:
        return
    with st.container(border=True):
        first = rows[0]
        st.markdown(f"**{t('Day {d}', d=day)} · {t(first['date'])} · {t(first['name'])}**")
        for step in rows:
            st.markdown(f"📍 **{t(step['site'])}** — {t(step['title'])}")
            st.caption(t(step["text"]))


def show_checklist():
    st.markdown("#### ✅ " + t("Readiness checklist"))
    if "hajj_checklist_done" not in st.session_state:
        st.session_state["hajj_checklist_done"] = {}
    saved = st.session_state["hajj_checklist_done"]
    done = 0
    columns = st.columns(2)
    for index, item in enumerate(C.HAJJ_CHECKLIST):
        with columns[index % 2]:
            ticked = st.checkbox(t(item), value=saved.get(item, False), key=f"hajj_check_{index}")
        saved[item] = ticked
        if ticked:
            done = done + 1
    total = len(C.HAJJ_CHECKLIST)
    st.progress(done / total, text=t("{n} of {m} ready", n=done, m=total))
    if done == total:
        st.success(t("You are ready for Hajj. Labbayk Allahumma labbayk! 🤍"))


def show_stages_tab():
    st.markdown("#### 📅 " + t("The five days of Hajj"))
    site = st.segmented_control(t("Show activities at"), ["All sites"] + C.HOLY_SITES, default="All sites",
                                key="hajj_site_filter", format_func=t, required=True)
    for day in [1, 2, 3, 4, 5]:
        show_day(day, site or "All sites")

    st.markdown("#### 🧳 " + t("Track your Hajj with reminders"))
    if db.active_trip(int(st.session_state.uid), "hajj"):
        st.success(t("Your Hajj journey is active — see the card at the top of this page or open My Journey."))
    else:
        st.write(t("Start a ready-made Hajj journey: every stage from Mina to the Farewell Tawaf as a step with a time and a reminder. "
                   "Dates start on 8 Dhul Hijjah (expected 14 May 2027 — moon sighting decides); change them in My Journey."))
        button("🤍 " + t("Start my Hajj journey (+30 points)"), "hajj_start_journey", primary=True,
               on_click=planner.start_template, kwargs={"mode": "hajj"})
    show_checklist()


def show_routes_tab():
    st.markdown("#### 🚇 " + t("Getting around the holy sites"))
    with st.container(border=True):
        for tip in C.HAJJ_TRANSPORT_TIPS:
            st.write("• " + t(tip))
    maps.route_panel("hajj_route", C.ROUTE_PRESETS["hajj"], "🗺️ " + t("Route between the holy sites"))

    st.markdown("#### ⛺ " + t("Camp and budget"))
    st.caption(t("Hajj packages (camps in Mina and Arafat, transport and meals) are sold only by licensed companies on the official Nusuk Hajj platform. "
                 "Use this to estimate the extra days around Hajj."))
    c1, c2, c3 = cols(3, gap="small")
    with c1:
        package = st.number_input(t("Your Hajj package price (SAR)"), 0, 200000, 0, step=1000, key="hajj_package_price")
    with c2:
        extra_nights = st.number_input(t("Extra nights in Makkah or Madinah"), 0, 30, 4, key="hajj_extra_nights")
    with c3:
        comfort = st.segmented_control(t("Comfort"), C.TIERS_COMFORT, default="Comfort", key="hajj_comfort", format_func=t, required=True)
    comfort = comfort or "Comfort"
    hotel = planner.pick_hotel("Makkah", comfort)
    nightly = 600
    if hotel:
        nightly = hotel["price"]
    extras = extra_nights * (nightly + C.FOOD_PER_DAY[comfort])
    discount = db.tier_for(int(st.session_state.get("points", 0)))["discount"]
    k1, k2 = cols(2, gap="small")
    k1.metric(t("Estimated total"), f"SAR {package + extras:,.0f}", f"🏨 {hotel['name']}" if hotel else None, delta_color="off", delta_arrow="off")
    k2.metric(t("Extras after {p}% rewards discount", p=discount), f"SAR {package + extras * (100 - discount) / 100:,.0f}")


def show_phrases_tab():
    st.markdown("#### 🗣️ " + t("Helpful phrases"))
    st.caption(t("Each card shows your language, the Arabic and how to say it. Tap to listen."))
    columns = st.columns(2)
    for index, phrase in enumerate(C.PHRASES):
        english, arabic, say_it = phrase
        with columns[index % 2]:
            with st.container(border=True):
                st.markdown(f"**{t(english)}**")
                H(f'<div class="ar" style="font-size:1.5rem;font-weight:800;color:#0f172a">{esc(arabic)}</div>')
                st.caption(f"🔤 {say_it}")
                if st.toggle("🔊 " + t("Listen"), key=f"hajj_listen_{index}"):
                    speak(arabic, "ar", key=f"hajj_speak_{index}")
    st.markdown("#### 🧭 " + t("Support"))
    c1, c2, c3 = cols(3, gap="small")
    with c1:
        st.link_button("🕋 " + t("Nusuk Hajj (external official resource)") + " ↗", "https://hajj.nusuk.sa", key="hajj_link_nusuk", width="stretch")
    with c2:
        st.link_button("🏛️ " + t("Ministry of Hajj and Umrah (external official resource)") + " ↗", "https://www.haj.gov.sa", key="hajj_link_ministry", width="stretch")
    with c3:
        st.link_button("📞 1966 · " + t("Hajj & Umrah care · 24h"), "tel:1966", key="hajj_call_1966", width="stretch")


def show_page():
    """Draw the Hajj page. app.py calls this function."""
    page_hero("arafat", "🤍 " + t("Hajj"), t("Five days that change a life"),
              t("Mina, Arafat, Muzdalifah, the Jamarat and the Tawafs — with health safety, routes between the holy sites, reminders and phrases."),
              extra=f'<span class="ns-chip chip-dark">👥 {esc(t("Team Member 3"))} · hajj.py</span>')
    planner.journey_banner("hajj", "hajj_journey")

    cards = ""
    for icon, title, text in INTRO:
        cards += f'<div class="intro"><div class="i">{icon}</div><div class="h">{esc(t(title))}</div><div class="d">{esc(t(text))}</div></div>'
    H('<div class="intro-grid">' + cards + "</div>")

    if not st.session_state.get("hajj_open"):
        with box("hajj_open__reveal"):
            button("📖 " + t("Open the Hajj guide and health tools"), "hajj_open_button", primary=True, on_click=open_modules)
        return

    tab_names = ["❤️ " + t("Health & SOS"), "📅 " + t("Stages & tracker"), "🗺️ " + t("Routes, camp & budget"), "🗣️ " + t("Phrases & support")]
    start_tab = int(st.session_state.pop("hajj_tab", 0) or 0)
    tab_health, tab_stages, tab_routes, tab_phrases = st.tabs(tab_names, default=tab_names[start_tab])
    with tab_health:
        show_health_tab()
    with tab_stages:
        show_stages_tab()
    with tab_routes:
        show_routes_tab()
    with tab_phrases:
        show_phrases_tab()
