"""
tourism.py — Team Member 1: Tourism mode.

    hero → your active tourism journey (if any) → four tabs:
    🗓️ Plan my trip   🏙️ City guide   🗺️ Routes, hotels & budget   🧭 Explore the map

Simple on purpose: data comes from content.py, text goes through t(), and the heavy parts are one call each
(planner.trip_builder, maps.route_panel, maps.explorer). Every widget key starts with "tourism_".
"""
import streamlit as st

import content as C
import database as db
import maps
import planner
from i18n import t
from ui import H, cols, esc, img_url, maps_point, money, page_hero


def open_reviews(place):
    """Jump to Community → Reviews with this place selected."""
    st.session_state["review_place"] = place
    st.session_state["page"] = "community"


def city_name(city):
    return C.CITIES[city]["emoji"] + " " + t(city)


def show_city_header(city):
    info = C.CITIES[city]
    average, count = db.rating(city)
    if count:
        rating = "⭐ " + str(average) + " · " + str(count)
    else:
        rating = t("No reviews yet")
    photo = C.CITY_PHOTO.get(city, "hegra")
    H(f"""<div class="page-hero" style="min-height:200px"><div class="bg" style="background-image:url('{img_url(photo)}')"></div><div>
      <span class="ns-chip chip-dark">{info['emoji']} {esc(t(info['region']))}</span>
      <div class="ns-h2" style="color:#fff">{esc(t(city))} · <span class="ar">{esc(info['ar'])}</span></div>
      <p class="ns-lead">{esc(t(info['blurb']))}</p>
      <span class="ns-chip chip-dark">🗓️ {esc(t(info['best_time']))}</span>
      <span class="ns-chip chip-dark">{esc(rating)}</span></div></div>""")


def show_attraction(place):
    with st.container(border=True):
        if place.get("custom"):
            st.markdown(f"**{place['name']}**")
            st.write(place["tip"])
        else:
            st.markdown(f"**{t(place['name'])}**")
            st.write(t(place["tip"]))
        tags = []
        for tag in place.get("tags", []):
            tags.append(C.INTEREST_ICON.get(tag, "•") + " " + t(tag))
        if tags:
            st.caption(" ".join(tags))
        if place.get("ticket"):
            price = "~SAR " + str(place["ticket"])
        else:
            price = t("Free")
        average, count = db.rating(place["name"])
        if count:
            stars = f"⭐ {average} ({count})"
        else:
            stars = t("No reviews yet")
        st.caption(f"🎟️ {price} · 🕒 {t(place.get('hours') or '')} · {stars} · 👍 {db.supporters(place['name'])}")
        b1, b2 = st.columns(2)
        with b1:
            st.button("⭐ " + t("Reviews"), key=f"tourism_reviews_{place['id']}", on_click=open_reviews, args=(place["name"],), width="stretch")
        with b2:
            st.link_button("📍 " + t("Map"), maps_point(place["lat"], place["lon"]), width="stretch")


def show_city_guide():
    region = st.segmented_control(t("Region"), C.REGIONS, default="Western Region", key="tourism_region", format_func=t, required=True)
    cities = []
    for city, info in C.CITIES.items():
        if info["region"] == (region or "Western Region"):
            cities.append(city)
    city = st.selectbox(t("City"), cities, key=f"tourism_city_{region}", format_func=city_name)
    st.session_state["active_city"] = city
    show_city_header(city)

    st.markdown("#### 📍 " + t("Top attractions"))
    places = C.places_in(city, "landmark") + db.custom_places(city)
    columns = st.columns(3)
    for index, place in enumerate(places):
        with columns[index % 3]:
            show_attraction(place)

    left, right = cols(2, gap="large")
    with left:
        st.markdown("#### 🏨 " + t("Hotel choices"))
        hotels = C.hotels_in(city)
        for hotel in hotels:
            st.markdown(f"**{hotel['name']}** · {'★' * hotel['stars']}")
            st.caption(f"{t(hotel['tier'])} · {money(hotel['price'])} / {t('night')} · {t(hotel['area'])}")
        if not hotels:
            st.caption(t("No hotels listed yet for this city."))
    with right:
        st.markdown("#### 🍽️ " + t("What to eat"))
        for meal in C.MEALS:
            if meal["city"] == city:
                st.markdown(f"**{t(meal['dish'])}**")
                st.caption(t(meal["tip"]))
        st.markdown("#### 🌤️ " + t("Weather and packing"))
        st.write(t(C.CITIES[city]["weather"]))
        st.caption("🎒 " + t(C.CITIES[city]["pack"]))


def show_page():
    """Draw the Tourism page. app.py calls this function."""
    page_hero("alula_rock_hero", "🧭 " + t("Tourism"), t("Western and Eastern Saudi Arabia, one calm guide"),
              t("Plan by days, budget and interests, explore each city, and see every route in 3D with real travel times."),
              extra=f'<span class="ns-chip chip-dark">👥 {esc(t("Team Member 1"))} · tourism.py</span>')
    planner.journey_banner("tourism", "tourism_journey")

    tab_names = ["🗓️ " + t("Plan my trip"), "🏙️ " + t("City guide"), "🗺️ " + t("Routes, hotels & budget"), "🧭 " + t("Explore the map")]
    start_tab = int(st.session_state.pop("tourism_tab", 0) or 0)
    tab_plan, tab_guide, tab_routes, tab_map = st.tabs(tab_names, default=tab_names[start_tab])
    with tab_plan:
        st.caption(t("Choose a city, days, budget and what you enjoy — Al-Rafeeq builds a day-by-day plan you can edit, then saves it as your journey."))
        planner.trip_builder("tourism", "tourism_plan", list(C.CITIES))
    with tab_guide:
        show_city_guide()
    with tab_routes:
        maps.route_panel("tourism_route", C.ROUTE_PRESETS["tourism"])
    with tab_map:
        maps.explorer("tourism_explorer", st.session_state.get("active_city", "All cities"))
