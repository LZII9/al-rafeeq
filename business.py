"""
business.py — Team Member 4: Business mode.

    hero → your active business trip (if any) → four tabs:
    🇸🇦 Vision 2030 & hubs   🗺️ Routes, hotels & budget   🗓️ Plan a business trip   🤝 Etiquette & quiz

Simple on purpose: the route panel, the hub map and the trip builder are one call each.
Every widget key starts with "business_".
"""
import streamlit as st

import content as C
import database as db
import maps
import planner
from i18n import t
from ui import H, cols, esc, money, page_hero

BUSINESS_CITIES = ["Riyadh", "Jeddah", "Dammam", "Al Khobar", "Dhahran", "Madinah", "AlUla", "NEOM"]

QUIZ = [
    {"question": "Your host offers Arabic coffee. What should you do?",
     "options": ["Politely refuse", "Accept with your right hand", "Ask for tea instead"], "answer": "Accept with your right hand"},
    {"question": "Which days are the weekend in Saudi Arabia?",
     "options": ["Saturday and Sunday", "Thursday and Friday", "Friday and Saturday"], "answer": "Friday and Saturday"},
    {"question": "The first meeting is mostly small talk. What does that mean?",
     "options": ["They are not interested", "They are building trust first", "You should leave early"], "answer": "They are building trust first"},
]


def find_hub(city):
    for hub in C.BUSINESS_HUBS:
        if hub["city"] == city:
            return hub
    return C.BUSINESS_HUBS[0]


def show_hub_map(hub):
    place = C.PLACE_BY_ID[hub["place"]]
    markers = [{"lon": place["lon"], "lat": place["lat"], "name": t(hub["hub"]), "detail": t(hub["sectors"]), "color": [196, 127, 26], "label": "★"}]
    for hotel in C.hotels_in(hub["city"]):
        markers.append({"lon": hotel["lon"], "lat": hotel["lat"], "name": "🏨 " + hotel["name"],
                        "detail": f"{'★' * hotel['stars']} · {money(hotel['price'])} / {t('night')}", "color": [11, 110, 79], "scale": 0.55})
    maps.show_deck(maps.deck([], markers, pitch=45), key="business_hub_map", height=330)


def show_hubs_tab():
    st.markdown("#### 🇸🇦 " + t("Vision 2030 in three ideas"))
    columns = st.columns(3)
    for index, pillar in enumerate(C.VISION_PILLARS):
        with columns[index]:
            with st.container(border=True):
                st.markdown(f"**{pillar['icon']} {t(pillar['title'])}**")
                st.write(t(pillar["text"]))
    chips = ""
    for sector in C.GROWTH_SECTORS:
        chips += f'<span class="ns-chip chip-green">✔ {esc(t(sector))}</span>'
    H('<div class="ns-chips">' + chips + "</div>")

    st.markdown("#### 🏙️ " + t("Major commercial hubs"))
    hub_cities = []
    for hub in C.BUSINESS_HUBS:
        hub_cities.append(hub["city"])
    chosen = st.segmented_control(t("Focus on a hub"), hub_cities, default=hub_cities[0], key="business_hub_focus", format_func=t, required=True)
    hub = find_hub(chosen or hub_cities[0])
    left, right = cols([1, 1.2], gap="large")
    with left:
        with st.container(border=True):
            st.markdown(f"### {t(hub['city'])}")
            st.markdown(f"**{t(hub['hub'])}**")
            st.write(t(hub["why"]))
            st.write(f"**{t('Key sectors')}:** {t(hub['sectors'])}")
            st.info("💡 " + t(hub["tip"]))
    with right:
        show_hub_map(hub)

    st.markdown("#### 🚆 " + t("Getting between hubs"))
    for travel in C.TRAVEL_LINKS:
        with st.container(border=True):
            c1, c2, c3 = st.columns([2, 2, 1])
            c1.markdown(f"**{travel['route']}**")
            c1.caption(t(travel["note"]))
            c2.write(t(travel["mode"]))
            c3.write(t(travel["time"]))


def show_routes_tab():
    maps.route_panel("business_route", C.ROUTE_PRESETS["business"], "🗺️ " + t("Route to your meeting"))
    st.markdown("#### 💼 " + t("Business trip budget"))
    c1, c2, c3, c4 = cols(4, gap="small")
    with c1:
        city = st.selectbox(t("City"), BUSINESS_CITIES, key="business_budget_city", format_func=t)
    with c2:
        days = st.number_input(t("Days"), 1, 30, 3, key="business_budget_days")
    with c3:
        people = st.number_input(t("People"), 1, 20, 1, key="business_budget_people")
    with c4:
        comfort = st.segmented_control(t("Comfort"), C.TIERS_COMFORT, default="Comfort", key="business_budget_comfort", format_func=t, required=True)
    per_day = C.PER_DIEM[comfort or "Comfort"]
    total = per_day * days * people
    discount = db.tier_for(int(st.session_state.get("points", 0)))["discount"]
    final = total * (100 - discount) / 100
    k1, k2, k3 = cols(3, gap="small")
    k1.metric(t("Per person per day"), money(per_day))
    k2.metric(t("Estimated total"), money(total))
    k3.metric(t("After {p}% rewards discount", p=discount), money(final), f"-{money(total - final)}" if discount else None, delta_color="inverse")

    cards = ""
    for hotel in C.hotels_in(city):
        if hotel["tier"] in ("Comfort", "Luxury"):
            cards += (f'<div class="hotel"><div class="n">🏨 {esc(hotel["name"])}</div><div class="m">{"★" * hotel["stars"]} · {esc(t(hotel["area"]))}</div>'
                      f'<div class="p">{money(hotel["price"])} / {esc(t("night"))}</div></div>')
    if cards:
        st.markdown("**" + t("Executive hotels in {c}", c=t(city)) + "**")
        H('<div class="hotels">' + cards + "</div>")


def show_etiquette_tab():
    st.markdown("#### 🤝 " + t("Saudi business etiquette"))
    columns = st.columns(2)
    for index, rule in enumerate(C.ETIQUETTE):
        with columns[index % 2]:
            with st.container(border=True):
                st.markdown(f"**{rule['icon']} {t(rule['title'])}**")
                st.write(t(rule["text"]))

    st.markdown("#### 🎯 " + t("Quick etiquette check"))
    with st.container(border=True):
        answers = []
        for index, item in enumerate(QUIZ):
            answers.append(st.radio(t(item["question"]), item["options"], index=None, key=f"business_quiz_{index}", format_func=t))
        if st.button(t("Check my answers"), key="business_quiz_check", type="primary"):
            score = 0
            for index, item in enumerate(QUIZ):
                if answers[index] == item["answer"]:
                    score = score + 1
            if score == len(QUIZ):
                st.success(t("{s} / {n} — excellent, you are ready for business in Saudi Arabia!", s=score, n=len(QUIZ)))
            else:
                st.warning(t("{s} / {n} — read the etiquette cards and try again.", s=score, n=len(QUIZ)))

    st.markdown("**" + t("External official resources") + "**")
    c1, c2, c3, c4 = st.columns(4)
    c1.link_button("Vision 2030 ↗", "https://www.vision2030.gov.sa", key="business_link_vision", width="stretch")
    c2.link_button("Invest Saudi (MISA) ↗", "https://misa.gov.sa", key="business_link_misa", width="stretch")
    c3.link_button("Saudi Arabia Railways (SAR) ↗", "https://www.sar.com.sa", key="business_link_sar", width="stretch")
    c4.link_button(t("Saudi visa platform") + " ↗", "https://visa.mofa.gov.sa", key="business_link_visa", width="stretch")


def show_page():
    """Draw the Business page. app.py calls this function."""
    page_hero("kafd_night", "💼 " + t("Business"), t("Do business the Saudi way"),
              t("Vision 2030 themes, commercial hubs, routes to your meetings, executive hotels, budgets and the etiquette that builds trust."),
              extra=f'<span class="ns-chip chip-dark">👥 {esc(t("Team Member 4"))} · business.py</span>')
    planner.journey_banner("business", "business_journey")

    tab_names = ["🇸🇦 " + t("Vision 2030 & hubs"), "🗺️ " + t("Routes, hotels & budget"), "🗓️ " + t("Plan a business trip"), "🤝 " + t("Etiquette & quiz")]
    start_tab = int(st.session_state.pop("business_tab", 0) or 0)
    tab_hubs, tab_routes, tab_plan, tab_etiquette = st.tabs(tab_names, default=tab_names[start_tab])
    with tab_hubs:
        show_hubs_tab()
    with tab_routes:
        show_routes_tab()
    with tab_plan:
        st.caption(t("Pick a city and days — Al-Rafeeq suggests business districts, culture for the evenings and an executive hotel, then tracks the trip for you."))
        planner.trip_builder("business", "business_plan", BUSINESS_CITIES)
    with tab_etiquette:
        show_etiquette_tab()
