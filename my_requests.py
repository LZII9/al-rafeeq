"""
my_requests.py — Section 5: "My Journey" (all the traveler's trip requests in one place).

Simple on purpose: the trip engine (planning, costs, the live card, reminders, the end-of-trip loop) lives in
planner.py; this page only shows the journeys and lets the traveler resume, pause or delete them.
Every widget key starts with "my_requests_".
"""
import streamlit as st

import content as C
import database as db
import planner
from i18n import t
from ui import H, button, cols, esc, money, page_hero, section_head


def go_to(page, tab_key, tab_index):
    """Open another page on a chosen tab (used by the buttons below)."""
    st.session_state["page"] = page
    st.session_state[tab_key] = tab_index


def resume_trip(trip_id):
    db.set_trip_status(int(st.session_state.uid), trip_id, "active")


def pause_trip(trip_id):
    db.set_trip_status(int(st.session_state.uid), trip_id, "paused")


def delete_trip(trip_id):
    db.delete_trip(int(st.session_state.uid), trip_id)


def show_empty_state():
    planner.celebrate("my_requests")
    H(f'<div class="empty">{esc(t("No active journey yet. Plan one in Tourism or Business, or start a ready-made Umrah or Hajj journey."))}</div>')
    c1, c2, c3, c4 = cols(4, gap="small")
    with c1:
        button("🧭 " + t("Plan a tourism trip"), "my_requests_go_tourism", primary=True, on_click=go_to, kwargs={"page": "tourism", "tab_key": "tourism_tab", "tab_index": 0})
    with c2:
        button("🕋 " + t("Start my Umrah journey"), "my_requests_start_umrah", on_click=planner.start_template, kwargs={"mode": "umrah"})
    with c3:
        button("🤍 " + t("Start my Hajj journey"), "my_requests_start_hajj", on_click=planner.start_template, kwargs={"mode": "hajj"})
    with c4:
        button("💼 " + t("Plan a business trip"), "my_requests_go_business", on_click=go_to, kwargs={"page": "business", "tab_key": "business_tab", "tab_index": 2})


def show_active_journey(active_trips):
    # Pick which active journey to show (one per mode can be active at the same time)
    ids = []
    for trip in active_trips:
        ids.append(trip["id"])
    if st.session_state.get("journey_id") not in ids:
        st.session_state["journey_id"] = ids[0]
    if len(active_trips) > 1:
        labels = {}
        for trip in active_trips:
            labels[trip["id"]] = planner.trip_label(trip)
        st.segmented_control(t("Active journeys"), ids, key="my_requests_pick", required=True, default=st.session_state["journey_id"],
                             format_func=labels.get)
        if st.session_state.get("my_requests_pick") in ids:
            st.session_state["journey_id"] = st.session_state["my_requests_pick"]

    chosen = active_trips[0]
    for trip in active_trips:
        if trip["id"] == st.session_state["journey_id"]:
            chosen = trip

    # The live card with "I finished this place", directions and the reminder
    trip = planner.journey_banner(chosen["mode"], "my_requests") or chosen

    left, right = cols([1, 1.2], gap="large")
    with left:
        st.markdown("**" + t("Steps") + "**")
        H(planner.steps_html(trip))
    with right:
        planner.trip_map(trip, "my_requests_map")
        points = int(st.session_state.get("points", 0))
        discount = db.tier_for(points)["discount"]
        cost = planner.costs(trip, discount)
        m1, m2 = cols(2, gap="small")
        m1.metric(t("Estimated cost"), money(cost["total"]))
        m2.metric(t("After {p}% rewards discount", p=discount), money(cost["final"]))
        with st.expander("🌤️ " + t("Weather and packing for your cities")):
            shown = []
            for stop in trip["stops"]:
                city = stop["city"]
                if city in shown:
                    continue
                shown.append(city)
                st.write(f"**{t(city)}** — {t(C.CITIES[city]['weather'])} 🎒 {t(C.CITIES[city]['pack'])}")


def show_all_trips(all_trips):
    section_head(t("All my trips"), t("Saved, paused and finished journeys"))
    for trip in all_trips:
        done = 0
        for stop in trip["stops"]:
            if stop.get("done"):
                done = done + 1
        with st.container(border=True):
            c1, c2, c3, c4 = cols([3, 1, 1, 1], gap="small", align="center")
            with c1:
                st.markdown(f"**{planner.trip_label(trip)}** · {t(trip['status'].title())}")
                st.caption(f"{done}/{len(trip['stops'])} {t('stops')} · {t('updated')} {trip['updated_at'][:10]}")
            with c2:
                if trip["status"] != "active":
                    st.button(t("Resume"), key=f"my_requests_resume_{trip['id']}", on_click=resume_trip, args=(trip["id"],))
            with c3:
                if trip["status"] == "active":
                    st.button(t("Pause"), key=f"my_requests_pause_{trip['id']}", on_click=pause_trip, args=(trip["id"],))
            with c4:
                with st.popover("🗑️ " + t("Delete")):
                    st.write(t("Delete this trip for good?"))
                    st.button(t("Yes, delete"), key=f"my_requests_delete_{trip['id']}", type="primary", on_click=delete_trip, args=(trip["id"],))


def show_page():
    """Draw the My Journey page. app.py calls this function."""
    page_hero("haramain_train", "🧳 " + t("My Journey"), t("Every trip you plan, saved and ready"),
              t("Your active journeys with live time, reminders and step-by-step progress — Tourism, Umrah, Hajj and Business."),
              extra=f'<span class="ns-chip chip-dark">👥 {esc(t("Section 5"))} · my_requests.py</span>')
    all_trips = db.trips(int(st.session_state.uid))
    active_trips = []
    for trip in all_trips:
        if trip["status"] == "active":
            active_trips.append(trip)
    if active_trips:
        show_active_journey(active_trips)
    else:
        show_empty_state()
    if all_trips:
        show_all_trips(all_trips)
