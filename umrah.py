"""
umrah.py — Team Member 2: Umrah mode.

A calm introduction first. One button opens the four parts, each in its own tab (never one long page):
    ❤️ Health & SOS   🕋 Steps & lap counter   🗺️ Routes, hotel & budget   ➡️ Continue your trip

Simple on purpose: the health form, the SOS alert, the route panel and the journey engine are one call each.
Every widget key starts with "umrah_".
"""
import streamlit as st

import content as C
import emergency
import maps
import planner
from i18n import t
from ui import H, box, button, cols, esc, page_hero

INTRO = [
    ("🤍", "Before you travel", "Book your Umrah permit and Rawdah visit in the Nusuk app, and fill in your health profile."),
    ("🕋", "In Makkah", "Ihram at the Miqat, seven laps of Tawaf, two rak'ahs, seven laps of Sa'i, then shave or trim."),
    ("🚄", "Between the holy cities", "The Haramain train links Madinah and Makkah in under three hours."),
]


# ---- small actions used by the buttons -------------------------------------------------
def open_modules():
    st.session_state["umrah_open"] = True


def change_laps(counter_key, change):
    """Add or remove one lap (always between 0 and 7)."""
    laps = st.session_state[counter_key] + change
    if laps < 0:
        laps = 0
    if laps > 7:
        laps = 7
    st.session_state[counter_key] = laps


def reset_laps(counter_key):
    st.session_state[counter_key] = 0


def go_to(page):
    st.session_state["page"] = page


# ---- lap counter ------------------------------------------------------------------------
def lap_message(counter_key, laps):
    if counter_key == "umrah_tawaf_count":
        if laps == 0:
            return t("Start at the Black Stone line (green light on the wall). Keep the Kaaba on your left.")
        if laps < 7:
            return t("Lap {n} done — {left} to go.", n=laps, left=7 - laps)
        return t("Tawaf complete! Pray two rak'ahs and drink Zamzam.")
    if laps == 0:
        return t("Start at Safa, face the Kaaba, make dua, then walk to Marwah.")
    if laps == 7:
        return t("Sa'i complete at Marwah! Now shave or trim to finish your Umrah.")
    if laps % 2 == 1:
        return t("Lap {n} done — you are at Marwah. Next: back to Safa.", n=laps)
    return t("Lap {n} done — you are at Safa. Next: to Marwah.", n=laps)


def show_counter(title, counter_key):
    if counter_key not in st.session_state:
        st.session_state[counter_key] = 0
    laps = st.session_state[counter_key]
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.metric(t("Laps completed"), f"{laps} / 7")
        st.progress(laps / 7)
        c1, c2, c3 = st.columns(3)
        with c1:
            st.button("➕ " + t("Lap done"), key=f"{counter_key}_add", type="primary", disabled=laps >= 7,
                      on_click=change_laps, args=(counter_key, 1), width="stretch")
        with c2:
            st.button("↩️ " + t("Undo"), key=f"{counter_key}_undo", disabled=laps <= 0,
                      on_click=change_laps, args=(counter_key, -1), width="stretch")
        with c3:
            st.button("🔄 " + t("Reset"), key=f"{counter_key}_reset", on_click=reset_laps, args=(counter_key,), width="stretch")
        if laps == 7:
            st.success(lap_message(counter_key, laps))
        else:
            st.info(lap_message(counter_key, laps))


# ---- the four tabs ----------------------------------------------------------------------
def show_health_tab():
    st.markdown("#### ❤️ " + t("Your health profile for emergencies"))
    st.write(t("Tell responders about conditions such as anemia or dizziness. With your GPS, the red SOS button prepares a Red Crescent (997) alert in seconds."))
    left, right = cols([1, 1.25], gap="large")
    with left:
        emergency.dispatch_panel("umrah_sos", compact=True)
    with right:
        emergency.medical_form("umrah_health")


def show_steps_tab():
    st.markdown("#### 🕋 " + t("The six essential Umrah steps"))
    columns = st.columns(3)
    for step in C.UMRAH_STEPS:
        with columns[(step["n"] - 1) % 3]:
            with st.container(border=True):
                st.markdown(f"**{step['n']}. {step['icon']} {t(step['title'])}**")
                st.write(t(step["text"]))

    st.markdown("#### 🔢 " + t("Tawaf and Sa'i lap counter"))
    left, right = st.columns(2)
    with left:
        show_counter("🕋 " + t("Tawaf around the Kaaba"), "umrah_tawaf_count")
    with right:
        show_counter("⛰️ " + t("Sa'i between Safa and Marwah"), "umrah_sai_count")
    if st.session_state["umrah_tawaf_count"] == 7 and st.session_state["umrah_sai_count"] == 7:
        st.success(t("Both counters are complete. May Allah accept your Umrah! 🤍"))

    st.markdown("#### 🌿 " + t("Al-Rawdah Al-Sharifah and Umrah permits"))
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.markdown("**" + t("Visiting Al-Rawdah Al-Sharifah") + "**")
            for tip in C.RAWDAH_TIPS:
                st.write("• " + t(tip))
    with right:
        with st.container(border=True):
            st.markdown("**" + t("Umrah permit") + "**")
            for tip in C.PERMIT_TIPS:
                st.write("• " + t(tip))
    st.link_button("📱 " + t("Nusuk — official Umrah and Rawdah booking (external official resource)") + " ↗",
                   "https://www.nusuk.sa", key="umrah_link_nusuk", type="primary")


def show_routes_tab():
    st.markdown("#### 🚄 " + t("Haramain High-Speed Railway"))
    columns = st.columns(5)
    for index, station in enumerate(C.HHR_STATIONS):
        with columns[index]:
            with st.container(border=True):
                st.markdown(f"**{index + 1}. {t(station['name'])}**")
                st.caption(t(station["note"]))
    for fact in C.HHR_FACTS:
        st.write("• " + t(fact))
    st.link_button("🚄 " + t("Haramain Railway tickets (external official resource)") + " ↗", "https://sar.hhr.sa", key="umrah_link_hhr")
    st.divider()
    maps.route_panel("umrah_route", C.ROUTE_PRESETS["umrah"], "🗺️ " + t("Route, transport, hotel and budget"))


def show_continue_tab():
    st.markdown("#### 🧳 " + t("Follow your Umrah step by step"))
    st.write(t("Start a ready-made journey: two days in Madinah, Ihram at Dhul-Hulayfah, the train to Makkah and your Umrah — "
               "each step with a time, a reminder and an “I finished” button. You can edit it in My Journey."))
    button("🕋 " + t("Start my Umrah journey (+30 points)"), "umrah_start_journey", primary=True,
           on_click=planner.start_template, kwargs={"mode": "umrah"})
    st.markdown("#### ➡️ " + t("After your Umrah"))
    c1, c2, c3 = cols(3, gap="small")
    with c1:
        button("🧭 " + t("Continue with tourism (AlUla, Jeddah, Taif…)"), "umrah_go_tourism", on_click=go_to, kwargs={"page": "tourism"})
    with c2:
        button("💼 " + t("Continue with business"), "umrah_go_business", on_click=go_to, kwargs={"page": "business"})
    with c3:
        button("🤍 " + t("Plan Hajj"), "umrah_go_hajj", on_click=go_to, kwargs={"page": "hajj"})


def show_page():
    """Draw the Umrah page. app.py calls this function."""
    page_hero("kaaba", "🕋 " + t("Umrah"), t("Your Umrah, calm and step by step"),
              t("Everything you need from the Miqat to the last lap — health safety, steps, the Haramain train, hotels and budget."),
              extra=f'<span class="ns-chip chip-dark">👥 {esc(t("Team Member 2"))} · umrah.py</span>')
    planner.journey_banner("umrah", "umrah_journey")

    cards = ""
    for icon, title, text in INTRO:
        cards += f'<div class="intro"><div class="i">{icon}</div><div class="h">{esc(t(title))}</div><div class="d">{esc(t(text))}</div></div>'
    H('<div class="intro-grid">' + cards + "</div>")

    if not st.session_state.get("umrah_open"):
        with box("umrah_open__reveal"):
            button("📖 " + t("Open the Umrah modules and content"), "umrah_open_button", primary=True, on_click=open_modules)
        return

    tab_names = ["❤️ " + t("Health & SOS"), "🕋 " + t("Steps & lap counter"), "🗺️ " + t("Routes, hotel & budget"), "➡️ " + t("Continue your trip")]
    start_tab = int(st.session_state.pop("umrah_tab", 1) or 0)
    tab_health, tab_steps, tab_routes, tab_next = st.tabs(tab_names, default=tab_names[start_tab])
    with tab_health:
        show_health_tab()
    with tab_steps:
        show_steps_tab()
    with tab_routes:
        show_routes_tab()
    with tab_next:
        show_continue_tab()
