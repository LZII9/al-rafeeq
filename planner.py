"""
planner.py — the shared trip engine behind Tourism, Business, Umrah, Hajj and My Journey.

The mode files stay short and simple: they only call trip_builder(), journey_banner(), start_template(),
steps_html() and trip_map() from here.

1. Trip builder: city, days, budget, interests and comfort → a day-by-day plan with hotel, food, transport and tickets.
   Remove any stop, add any place (also in another city, e.g. Elephant Rock in AlUla), or add a new place that is not
   listed yet (it is saved for every traveler). The budget recalculates each time.
2. Saved journeys (SQLite): coming back to a mode shows the active journey at the top — current stop, live Saudi clock,
   countdown, a reminder you can set, and "I finished this place" which moves you to the next stop.
3. End of the trip: a celebration, a rating that earns points, and "continue to another trip".
4. Ready-made Umrah and Hajj journeys with every ritual as a step.
"""
from __future__ import annotations

import datetime as dt
import math
from zoneinfo import ZoneInfo

import streamlit as st

import content as C
import database as db
import maps
from i18n import t
from ui import H, beep, box, button, cols, esc, link, money, section_head, stretch

RIYADH = ZoneInfo("Asia/Riyadh")
MODE_ICON = {"tourism": "🧭", "umrah": "🕋", "hajj": "🤍", "business": "💼"}
MODE_NAME = {"tourism": "Tourism", "umrah": "Umrah", "hajj": "Hajj", "business": "Business"}
NEXT_TRIPS = ["AlUla", "NEOM", "Jeddah", "Makkah", "Taif", "Riyadh"]


def _uid() -> int:
    return int(st.session_state.uid)


def now_riyadh() -> dt.datetime:
    return dt.datetime.now(RIYADH)


# =============================================================================
# Planning and costs
# =============================================================================
def candidate_places(city: str, mode: str) -> list[dict]:
    out = []
    for p in C.places_in(city, "landmark") + db.custom_places(city):
        if mode != "hajj" and p.get("visit", 60) == 0:
            continue
        if mode in ("tourism", "business") and p["id"].startswith("miqat"):
            continue
        if mode == "business" and "Business" not in p.get("tags", []) and "Shopping" not in p.get("tags", []) and "Culture" not in p.get("tags", []):
            continue
        out.append(p)
    return out


def stop_from(p: dict, day: int, time: str, title: str = "") -> dict:
    return {"id": p["id"], "name": title or p["name"], "place": p["name"], "city": p["city"], "lat": p["lat"], "lon": p["lon"],
            "day": int(day), "time": time, "ticket": int(p.get("ticket", 0) or 0), "visit": int(p.get("visit", 60) or 60),
            "custom": bool(p.get("custom")), "done": False}


def pick_hotel(city: str, tier: str) -> dict | None:
    hs = C.hotels_in(city)
    if not hs:
        return None
    same = [h for h in hs if h["tier"] == tier]
    return min(same or hs, key=lambda h: (abs(C.TIERS_COMFORT.index(h["tier"]) - C.TIERS_COMFORT.index(tier)), h["price"]))


def time_preference(p: dict) -> int:
    """0 = morning, 1 = afternoon, 2 = evening — read from the place's opening hint and tip."""
    text = f"{p.get('hours', '')} {p.get('tip', '')}".lower()
    if any(w in text for w in ("sunset", "evening", "late night", "after sunset", "after asr")):
        return 2 if "afternoon" not in text else 1
    if "afternoon" in text:
        return 1
    return 0


def plan(mode: str, city: str, days: int, interests: list, tier: str, travelers: int, budget: int, start: str, transport: str) -> dict:
    places = candidate_places(city, mode)
    wanted = set(interests or [])

    def score(p):
        s = len(wanted & set(p.get("tags", [])))
        return (-s, -int("Spiritual" in p.get("tags", []) and city in ("Madinah", "Makkah")), p["name"])

    places.sort(key=score)
    chosen = places[: days * len(C.SLOTS)]
    hotel = pick_hotel(city, tier)
    # Visit order: start at the hotel and always go to the nearest place not yet visited, so each day stays in one area.
    here = {"lat": hotel["lat"], "lon": hotel["lon"]} if hotel else {"lat": C.CITIES[city]["lat"], "lon": C.CITIES[city]["lon"]}
    ordered = []
    while chosen:
        nxt = min(chosen, key=lambda q: maps.haversine(here, q))
        ordered.append(nxt)
        chosen.remove(nxt)
        here = nxt
    # Spread the stops over all the days (fewer places than slots → lighter days, never empty ones at the end),
    # then give each stop its best time of day: sunsets and corniches in the evening, mosques and hikes in the morning.
    stops, n = [], len(ordered)
    by_day = {}
    for i, p in enumerate(ordered):
        day = (i * days) // max(1, n) + 1 if n >= days else i + 1
        by_day.setdefault(day, []).append(p)
    for day, group in sorted(by_day.items()):
        free = list(range(len(C.SLOTS)))
        for p in sorted(group, key=time_preference):
            want = time_preference(p)
            slot = next((x for x in free if x >= want), free[-1])
            free.remove(slot)
            stops.append(stop_from(p, day, C.SLOTS[slot]))
    stops.sort(key=lambda x: (x["day"], x["time"]))
    return {"mode": mode, "title": f"{days} {t('days')} · {t(city)}", "city": city, "days": days, "travelers": travelers,
            "budget": budget, "tier": tier, "transport": transport, "interests": list(interests or []), "start_date": start,
            "hotel": hotel, "stops": stops, "current_index": 0, "status": "draft"}


def quick_fare(a: dict, b: dict, transport: str) -> float:
    d = maps.haversine(a, b)
    if d < 0.05:
        return 0.0
    if a["city"] != b["city"]:
        rail = maps._rail(a, b)
        if rail:
            return (rail["fare_lo"] + rail["fare_hi"]) / 2
        return 450.0 if d > 400 else 30 + 0.3 * d * 1.25
    if transport == "walk" and d < 2.5:
        return 0.0
    if transport == "bus":
        return 6.0
    return maps._taxi_fare(d * 1.35)


def costs(trip: dict, discount: int) -> dict:
    travelers = max(1, int(trip.get("travelers", 1)))
    days = max(1, int(trip.get("days", 1)))
    nights = max(1, days - 1)
    rooms = math.ceil(travelers / 2)
    hotel = trip["hotel"]["price"] * nights * rooms if trip.get("hotel") else 0
    food = C.FOOD_PER_DAY.get(trip.get("tier", "Comfort"), 180) * travelers * days
    tickets = sum(s.get("ticket", 0) for s in trip["stops"]) * travelers
    stops = sorted(trip["stops"], key=lambda s: (s["day"], s["time"]))
    legs = 0.0
    for a, b in zip(stops, stops[1:]):
        fare = quick_fare(a, b, trip.get("transport", "car"))
        legs += fare * (1 if trip.get("transport") == "car" and a["city"] == b["city"] else travelers)
    if trip.get("hotel") and stops:
        first = stops[0]
        legs += quick_fare({"lat": trip["hotel"]["lat"], "lon": trip["hotel"]["lon"], "city": trip["city"]}, first, trip.get("transport", "car")) * days
    total = hotel + food + tickets + legs
    final = total * (100 - discount) / 100
    return {"hotel": hotel, "food": food, "tickets": tickets, "transport": legs, "total": total, "final": final,
            "saved": total - final, "nights": nights, "rooms": rooms}


def scheduled(trip: dict, stop: dict) -> dt.datetime | None:
    try:
        start = dt.date.fromisoformat(trip.get("start_date") or "")
        hh, mm = (int(x) for x in stop["time"].split(":"))
        return dt.datetime.combine(start + dt.timedelta(days=int(stop["day"]) - 1), dt.time(hh, mm), tzinfo=RIYADH)
    except Exception:
        return None


def sort_stops(trip: dict) -> None:
    trip["stops"].sort(key=lambda s: (int(s["day"]), s["time"]))
    trip["days"] = max([trip.get("days", 1)] + [int(s["day"]) for s in trip["stops"]])


# =============================================================================
# Saving, templates, progress
# =============================================================================
def save_new(trip: dict) -> int:
    trip = dict(trip)
    trip["status"] = "active"
    sort_stops(trip)
    tid = db.save_trip(_uid(), trip)
    if db.award(_uid(), 30, "Saved a trip plan", claim=("trip_saved", str(tid))):
        st.session_state.toast = "🧳 +30 " + t("points") + " · " + t("Your journey is saved")
    return tid


def start_template(mode: str) -> int:
    template = C.UMRAH_TEMPLATE if mode == "umrah" else C.HAJJ_TEMPLATE
    stops = [stop_from(C.PLACE_BY_ID[pid], day, time, title) for day, time, pid, title in template]
    city = "Makkah" if mode == "hajj" else "Madinah"
    start = C.HAJJ_DEFAULT_START if mode == "hajj" else (now_riyadh().date() + dt.timedelta(days=7)).isoformat()
    trip = {"mode": mode, "title": t("My Hajj journey") if mode == "hajj" else t("Umrah · Madinah then Makkah"), "city": city,
            "days": max(s["day"] for s in stops), "travelers": 1, "budget": 0, "tier": "Comfort", "transport": "bus",
            "interests": ["Spiritual"], "start_date": start, "hotel": pick_hotel(city, "Comfort"), "stops": stops}
    return save_new(trip)


def complete_current(trip_id: int) -> None:
    trip = db.get_trip(_uid(), trip_id)
    if not trip:
        return
    stops = trip["stops"]
    idx = next((i for i, s in enumerate(stops) if not s.get("done")), None)
    if idx is None:
        return
    stops[idx]["done"] = True
    stops[idx]["done_at"] = now_riyadh().isoformat(timespec="minutes")
    trip["current_index"] = idx + 1
    db.award(_uid(), 10, f"Finished: {stops[idx]['name']}", claim=("stop", f"{trip_id}:{idx}"))
    if all(s.get("done") for s in stops):
        trip["status"] = "completed"
        db.award(_uid(), 50, f"Finished trip: {trip['title']}", claim=("trip_done", str(trip_id)))
        st.session_state.celebrate = trip_id
        st.session_state.toast = "🎉 +60 " + t("points") + " · " + t("Journey complete!")
    else:
        st.session_state.toast = "✅ +10 " + t("points") + " · " + t("Next: {p}", p=t(stops[idx + 1]["name"]) if not stops[idx + 1].get("custom") else stops[idx + 1]["name"])
    db.save_trip(_uid(), trip)


def undo_last(trip_id: int) -> None:
    trip = db.get_trip(_uid(), trip_id)
    if not trip:
        return
    done = [i for i, s in enumerate(trip["stops"]) if s.get("done")]
    if done:
        trip["stops"][done[-1]]["done"] = False
        trip["current_index"] = done[-1]
        trip["status"] = "active"
        db.save_trip(_uid(), trip)


def set_alarm(trip_id: int, key: str) -> None:
    trip = db.get_trip(_uid(), trip_id)
    when = st.session_state.get(f"{key}_time")
    day = st.session_state.get(f"{key}_date")
    if not trip or when is None or day is None:
        return
    trip["alarm_at"] = dt.datetime.combine(day, when, tzinfo=RIYADH).isoformat(timespec="minutes")
    trip["alarm_note"] = (st.session_state.get(f"{key}_note") or "").strip()
    trip["alarm_done"] = 0
    db.save_trip(_uid(), trip)
    st.session_state.toast = "⏰ " + t("Reminder set for {d} {h}", d=day.isoformat(), h=when.strftime("%H:%M"))


def dismiss_alarm(trip_id: int) -> None:
    trip = db.get_trip(_uid(), trip_id)
    if trip:
        trip["alarm_done"] = 1
        db.save_trip(_uid(), trip)


# =============================================================================
# The live journey card (shown at the top of each mode)
# =============================================================================
def _stop_name(s: dict) -> str:
    return s["name"] if s.get("custom") else t(s["name"])


@st.fragment(run_every="30s")
def live_card(trip_id: int, prefix: str) -> None:
    trip = db.get_trip(_uid(), trip_id)
    if not trip:
        return
    stops = trip["stops"]
    done = sum(1 for s in stops if s.get("done"))
    nxt = next((s for s in stops if not s.get("done")), None)
    now = now_riyadh()
    when = scheduled(trip, nxt) if nxt else None
    if when:
        delta = (when - now).total_seconds() / 60
        if delta > 0:
            countdown = t("starts in {x}", x=maps.fmt_min(delta)) if delta < 60 * 48 else t("on {d}", d=when.strftime("%d %b"))
        else:
            countdown = t("scheduled {x} ago", x=maps.fmt_min(-delta)) if -delta < 600 else t("waiting for you")
    else:
        countdown = t("day {d} · {h}", d=nxt["day"], h=nxt["time"]) if nxt else ""
    hotel = trip["hotel"]["name"] if trip.get("hotel") else t("No hotel chosen")
    info = db.tier_for(int((db.get_user(_uid()) or {}).get("points") or 0))
    cost = costs(trip, info["discount"])
    left = (trip["budget"] - cost["final"]) if trip.get("budget") else None
    facts = [f"🏨 {esc(hotel)}", f"{maps.MODES.get(trip.get('transport', 'car'), '🚗')} {esc(t(maps.MODE_LABEL.get(trip.get('transport', 'car'), 'Car / taxi')))}",
             f"💰 {money(cost['final'])}" + (f" · {esc(t('left'))} {money(left)}" if left is not None else "")]
    if trip.get("alarm_at") and not trip.get("alarm_done"):
        facts.append(f"⏰ {esc(trip['alarm_at'][5:16].replace('T', ' '))}")
    H(f"""<div class="journey"><div class="top"><div>
      <div class="k">{MODE_ICON.get(trip['mode'], '🧳')} {esc(t('Your active journey'))} · {esc(trip['title'])}</div>
      <div class="now">{('📍 ' + esc(_stop_name(nxt))) if nxt else '🎉 ' + esc(t('All stops done'))}</div>
      <div class="sub">{esc(t(nxt['city'])) + ' · ' + esc(countdown) if nxt else ''}</div></div>
      <div class="clock"><b>{now.strftime('%H:%M')}</b><span>{esc(t('Saudi time'))} · {now.strftime('%a %d %b')}</span></div></div>
      <div class="bar"><i style="--w:{(done / max(1, len(stops))) * 100:.0f}%"></i></div>
      <div class="facts"><span>✅ {done}/{len(stops)} {esc(t('stops'))}</span>{''.join(f'<span>{f}</span>' for f in facts)}</div></div>""")
    if trip.get("alarm_at") and not trip.get("alarm_done"):
        try:
            due = dt.datetime.fromisoformat(trip["alarm_at"])
        except Exception:
            due = None
        if due and now >= due:
            H(f'<div class="alarm">⏰ {esc(t("Reminder"))}: {esc(trip.get("alarm_note") or t("Time for your next stop"))}</div>')
            shown = st.session_state.setdefault("_alarms_rung", set())
            tag = f"{trip_id}:{trip['alarm_at']}"
            if tag not in shown:
                shown.add(tag)
                st.toast("⏰ " + (trip.get("alarm_note") or t("Time for your next stop")))
                st.audio(beep(), format="audio/wav", autoplay=True)
            st.button("🔕 " + t("Dismiss reminder"), key=f"{prefix}_alarm_off_{trip_id}", on_click=dismiss_alarm, args=(trip_id,))


def journey_banner(mode: str | None, prefix: str) -> dict | None:
    """Active journey for a mode (or any mode). Returns the trip, or None."""
    celebrate(prefix)
    trip = db.active_trip(_uid(), mode)
    if not trip:
        return None
    live_card(trip["id"], prefix)
    stops = trip["stops"]
    idx = next((i for i, s in enumerate(stops) if not s.get("done")), None)
    c1, c2, c3, c4 = cols([1.3, 1, 1, 1], gap="small")
    with c1:
        button("✅ " + t("I finished this place"), f"{prefix}_done_{trip['id']}", primary=True, on_click=complete_current,
               kwargs={"trip_id": trip["id"]}, disabled=idx is None)
    with c2:
        if idx is not None:
            here = stops[idx - 1] if idx > 0 else ({"lat": trip["hotel"]["lat"], "lon": trip["hotel"]["lon"]} if trip.get("hotel") else stops[idx])
            target = stops[idx]
            link("🧭 " + t("Directions to this stop") + " ↗",
                 f"https://www.google.com/maps/dir/?api=1&origin={here['lat']:.6f},{here['lon']:.6f}&destination={target['lat']:.6f},{target['lon']:.6f}"
                 f"&travelmode={maps.GMODE.get(trip.get('transport', 'car'), 'driving')}", f"{prefix}_dir_{trip['id']}")
    with c3:
        with st.popover("⏰ " + t("Set a reminder"), **stretch(st.popover)):
            key = f"{prefix}_al_{trip['id']}"
            st.date_input(t("Day"), value=now_riyadh().date(), key=f"{key}_date")
            st.time_input(t("Time (Saudi time)"), value=(now_riyadh() + dt.timedelta(minutes=30)).time().replace(second=0, microsecond=0), key=f"{key}_time",
                          step=dt.timedelta(minutes=5))
            st.text_input(t("Note"), placeholder=t("e.g. leave for Quba before Fajr"), key=f"{key}_note")
            st.button(t("Save reminder"), key=f"{key}_save", type="primary", on_click=set_alarm, args=(trip["id"], key))
    with c4:
        if st.session_state.get("page") != "journey":
            button("🧳 " + t("Open My Journey"), f"{prefix}_open_{trip['id']}", on_click=open_journey, kwargs={"trip_id": trip["id"]})
        else:
            button("↩️ " + t("Undo last step"), f"{prefix}_undo_{trip['id']}", on_click=undo_last, kwargs={"trip_id": trip["id"]})
    return trip


def open_journey(trip_id: int) -> None:
    st.session_state.page = "journey"
    st.session_state.journey_id = trip_id


def close_celebration() -> None:
    st.session_state.celebrate = None


def celebrate(prefix: str) -> None:
    tid = st.session_state.get("celebrate")
    if not tid:
        return
    trip = db.get_trip(_uid(), tid)
    if not trip:
        st.session_state.celebrate = None
        return
    st.balloons()
    with st.container(border=True):
        st.markdown("### 🎉 " + t("Your {c} journey is complete!", c=t(trip["city"])))
        st.write(t("May it be accepted and full of good memories. How was it? Your rating helps other travelers and earns points."))
        c1, c2 = cols([1, 1.4], gap="large")
        with c1:
            st.feedback("stars", key=f"{prefix}_celebrate_stars_{tid}")
            st.text_area(t("Tell other travelers (optional)"), key=f"{prefix}_celebrate_text_{tid}", max_chars=600)
            if st.button("⭐ " + t("Send my rating"), key=f"{prefix}_celebrate_send_{tid}", type="primary"):
                raw = st.session_state.get(f"{prefix}_celebrate_stars_{tid}")
                text = (st.session_state.get(f"{prefix}_celebrate_text_{tid}") or "").strip() or t("Rated after finishing the journey.")
                if raw is not None:
                    user = db.get_user(_uid()) or {}
                    db.add_review(_uid(), trip["city"], trip["city"], int(raw) + 1, "", text, "", user.get("full_name") or t("Traveler"), st.session_state.get("lang", "en"))
                    db.award(_uid(), 50 + (25 if len(text) >= 40 else 0), f"Review: {trip['city']}", claim=("review", trip["city"]))
                    trip["rated"] = 1
                    db.save_trip(_uid(), trip)
                    st.session_state.celebrate = None
                    st.session_state.toast = "⭐ " + t("Thank you for your rating!")
                    st.rerun()
                else:
                    st.warning(t("Tap the stars first."))
        with c2:
            st.markdown("**" + t("Would you like to continue to another trip?") + "**")
            nc = cols(3, gap="small")
            for i, city in enumerate([c for c in NEXT_TRIPS if c != trip["city"]][:6]):
                with nc[i % 3]:
                    button(f"{C.CITIES[city]['emoji']} {t(city)}", f"{prefix}_celebrate_next_{tid}_{city}", on_click=_continue_to, kwargs={"city": city})
            button(t("Not now"), f"{prefix}_celebrate_close_{tid}", on_click=close_celebration)


def _continue_to(city: str) -> None:
    st.session_state.celebrate = None
    st.session_state.page = "tourism"
    st.session_state.tourism_tab = 0
    st.session_state["tourism_plan_city"] = city
    st.session_state.pop("tourism_plan_draft", None)


# =============================================================================
# Trip builder (Tourism and Business)
# =============================================================================
def _remove(prefix: str, index: int) -> None:
    draft = st.session_state.get(f"{prefix}_draft")
    if draft and 0 <= index < len(draft["stops"]):
        draft["stops"].pop(index)


def _add(prefix: str) -> None:
    ss = st.session_state
    draft = ss.get(f"{prefix}_draft")
    pid = ss.get(f"{prefix}_addpick")
    p = maps.point(pid) if pid else None
    if not draft or not p:
        return
    day_choice = ss.get(f"{prefix}_addday", "new")
    if day_choice == "new":
        day = max([s["day"] for s in draft["stops"]] + [0]) + 1
    else:
        day = int(day_choice)
    taken = {s["time"] for s in draft["stops"] if s["day"] == day}
    slot = next((s for s in C.SLOTS if s not in taken), "18:00")
    draft["stops"].append(stop_from(p, day, slot))
    sort_stops(draft)
    ss.toast = "➕ " + t("Added {p} on day {d}", p=t(p["name"]) if not p.get("custom") else p["name"], d=day)


def _add_custom(prefix: str) -> None:
    ss = st.session_state
    name = (ss.get(f"{prefix}_cname") or "").strip()
    city = ss.get(f"{prefix}_ccity")
    if len(name) < 3 or city not in C.CITIES:
        ss.toast = "⚠️ " + t("Write a name (3+ letters) and pick a city.")
        return
    g = ss.get("gps") if ss.get(f"{prefix}_cgps") else None
    lat, lon = (g["lat"], g["lon"]) if g else (C.CITIES[city]["lat"], C.CITIES[city]["lon"])
    new_id = db.add_custom_place(_uid(), name, city, list(ss.get(f"{prefix}_ctags") or []), lat, lon,
                                 int(ss.get(f"{prefix}_cticket") or 0), 60, ss.get(f"{prefix}_ctip") or "")
    ss[f"{prefix}_addpick"] = f"custom_{new_id}"
    _add(prefix)
    db.award(_uid(), 15, f"Added a new place: {name}", claim=("custom_place", str(new_id)))


def reset_draft(prefix: str) -> None:
    st.session_state.pop(f"{prefix}_draft", None)


def trip_builder(mode: str, prefix: str, cities: list[str]) -> None:
    ss = st.session_state
    draft = ss.get(f"{prefix}_draft")
    info = db.tier_for(int((db.get_user(_uid()) or {}).get("points") or 0))
    if not draft:
        with st.container(border=True):
            c1, c2, c3 = cols(3, gap="medium")
            with c1:
                if ss.get(f"{prefix}_city") not in cities:
                    ss[f"{prefix}_city"] = cities[0]
                city = st.selectbox(t("City"), cities, key=f"{prefix}_city", format_func=lambda c: f"{C.CITIES[c]['emoji']} {t(c)}")
                days = st.number_input(t("How many days?"), 1, 14, 5 if mode == "tourism" else 3, key=f"{prefix}_days")
            with c2:
                start = st.date_input(t("Start date"), value=now_riyadh().date() + dt.timedelta(days=7), key=f"{prefix}_start")
                travelers = st.number_input(t("Travelers"), 1, 30, 2, key=f"{prefix}_trav")
            with c3:
                tier = st.segmented_control(t("Comfort"), C.TIERS_COMFORT, default="Comfort", key=f"{prefix}_tier", format_func=t, required=True)
                budget = st.number_input(t("Total budget (SAR)"), 0, 500000, 5000, step=500, key=f"{prefix}_budget")
            default_int = ["Spiritual", "History", "Heritage"] if mode == "tourism" else ["Business", "Culture"]
            interests = st.pills(t("What do you enjoy?"), C.INTERESTS, selection_mode="multi", default=default_int, key=f"{prefix}_int",
                                 format_func=lambda i: f"{C.INTEREST_ICON[i]} {t(i)}")
            transport = st.segmented_control(t("Getting around"), list(maps.MODES), default="car", key=f"{prefix}_tr", required=True,
                                             format_func=lambda m: f"{maps.MODES[m]} {t(maps.MODE_LABEL[m])}")
            st.caption(f"{C.CITIES[city]['emoji']} {t(C.CITIES[city]['blurb'])} · {t('Best time')}: {t(C.CITIES[city]['best_time'])}")
            if st.button("✨ " + t("Build my plan"), key=f"{prefix}_build", type="primary", **stretch(st.button)):
                ss[f"{prefix}_draft"] = plan(mode, city, int(days), interests or [], tier or "Comfort", int(travelers), int(budget),
                                             start.isoformat(), transport or "car")
                st.rerun()
        return

    # ---- the draft
    sort_stops(draft)
    cost = costs(draft, info["discount"])
    over = draft["budget"] and cost["final"] > draft["budget"]
    st.markdown(f"### {MODE_ICON[mode]} {esc(draft['title'])}")
    k1, k2, k3, k4 = cols(4, gap="small")
    k1.metric(t("Stops"), len(draft["stops"]), t("{d} days", d=draft["days"]), delta_color="off", delta_arrow="off")
    k2.metric(t("Estimated total"), money(cost["total"]))
    k3.metric(t("After {p}% rewards discount", p=info["discount"]), money(cost["final"]), f"-{money(cost['saved'])}" if cost["saved"] else None,
              delta_color="inverse")
    k4.metric(t("Your budget"), money(draft["budget"]) if draft["budget"] else "—",
              (t("over by {x}", x=money(cost["final"] - draft["budget"])) if over else t("within budget")) if draft["budget"] else None,
              delta_color="inverse" if over else "normal")
    if over:
        st.warning(t("Over budget: try the Budget comfort level, fewer paid tickets, or walking/bus between nearby stops."))
    with st.expander("💰 " + t("See the cost breakdown")):
        hotel = draft["hotel"]
        st.write(f"🏨 {t('Hotel')}: **{hotel['name'] if hotel else '—'}** · {cost['rooms']} {t('room(s)')} × {cost['nights']} {t('nights')} = **{money(cost['hotel'])}**")
        st.write(f"🍽️ {t('Food')}: **{money(cost['food'])}** · 🎟️ {t('Tickets')}: **{money(cost['tickets'])}** · 🚕 {t('Local transport')}: **{money(cost['transport'])}**")
        alts = [h for h in C.hotels_in(draft["city"])]
        if alts:
            names = [h["name"] for h in alts]
            cur = names.index(hotel["name"]) if hotel and hotel["name"] in names else 0
            pick = st.selectbox(t("Change hotel"), names, index=cur, key=f"{prefix}_hotelpick",
                                format_func=lambda n: next(f"{h['name']} · {t(h['tier'])} · {money(h['price'])}/{t('night')}" for h in alts if h["name"] == n))
            if not hotel or pick != hotel["name"]:
                draft["hotel"] = next(h for h in alts if h["name"] == pick)
                st.rerun()

    left, right = cols([1.15, 1], gap="large")
    with left:
        st.markdown("**" + t("Your plan, day by day") + "**")
        last_day = None
        for i, s in enumerate(draft["stops"]):
            if s["day"] != last_day:
                last_day = s["day"]
                when = scheduled(draft, s)
                st.markdown(f"**{t('Day {d}', d=s['day'])}**" + (f" · {when.strftime('%a %d %b')}" if when else "") + f" · {t(s['city'])}")
            r1, r2 = cols([5, 1], gap="small", align="center")
            with r1:
                ticket = f" · 🎟️ SAR {s['ticket']}" if s.get("ticket") else ""
                st.markdown(f"`{s['time']}` {_stop_name(s)}{ticket}")
            with r2:
                st.button("✕", key=f"{prefix}_rm_{i}", on_click=_remove, args=(prefix, i), help=t("Remove this stop"))
        if not draft["stops"]:
            st.info(t("No stops yet — add places below."))
    with right:
        pts = [s for s in draft["stops"]]
        if pts:
            path = [[s["lon"], s["lat"]] for s in pts]
            markers = [{"lon": s["lon"], "lat": s["lat"], "name": _stop_name(s), "detail": f"{t('Day {d}', d=s['day'])} · {s['time']}",
                        "color": [196, 127, 26] if s["city"] != draft["city"] else [15, 107, 79], "label": str(i + 1)} for i, s in enumerate(pts)]
            if draft.get("hotel"):
                h = draft["hotel"]
                markers.append({"lon": h["lon"], "lat": h["lat"], "name": "🏨 " + h["name"], "detail": money(h["price"]) + " / " + t("night"),
                                "color": [47, 111, 208], "scale": 0.6, "label": "H"})
            maps.show_deck(maps.deck([{"path": path, "color": [15, 107, 79], "width": 4, "name": t("Your plan"), "detail": ""}], markers),
                           key=f"{prefix}_plandeck", height=380)

    with st.container(border=True):
        st.markdown("**➕ " + t("Add a place") + "**")
        pool = [p for p in maps.all_points(include_hotels=False, include_hospitals=False) if p.get("kind") == "landmark"]
        pool.sort(key=lambda p: (p["city"] != draft["city"], p["city"], p["name"]))
        ids = [p["id"] for p in pool]
        if st.session_state.get(f"{prefix}_addpick") not in ids:
            st.session_state[f"{prefix}_addpick"] = ids[0]
        a1, a2, a3 = cols([2.2, 1, 1], gap="small", align="bottom")
        with a1:
            st.selectbox(t("Any landmark — also in another city"), ids, key=f"{prefix}_addpick", format_func=lambda pid: maps._label(maps.point(pid)))
        days_opts = sorted({s["day"] for s in draft["stops"]}) + ["new"]
        with a2:
            st.selectbox(t("Day"), days_opts, key=f"{prefix}_addday", format_func=lambda d: t("New day") if d == "new" else t("Day {d}", d=d))
        with a3:
            button("➕ " + t("Add"), f"{prefix}_addbtn", on_click=_add, kwargs={"prefix": prefix})
        with st.expander("✨ " + t("Add a new place that is not listed (+15 points)")):
            n1, n2 = cols(2, gap="small")
            with n1:
                st.text_input(t("Place name"), key=f"{prefix}_cname")
                st.selectbox(t("City"), list(C.CITIES), key=f"{prefix}_ccity", format_func=t)
                st.number_input(t("Ticket price (SAR)"), 0, 2000, 0, key=f"{prefix}_cticket")
            with n2:
                st.pills(t("Type"), C.INTERESTS, selection_mode="multi", key=f"{prefix}_ctags", format_func=t)
                st.text_input(t("Tip for other travelers"), key=f"{prefix}_ctip")
                st.toggle(t("Use my GPS location for this place"), key=f"{prefix}_cgps", disabled=not st.session_state.get("gps"))
            button(t("Save the place and add it"), f"{prefix}_caddbtn", on_click=_add_custom, kwargs={"prefix": prefix})
    s1, s2 = cols([1.4, 1], gap="small")
    with s1:
        with box(f"{prefix}_save__gold"):
            if button("💾 " + t("Save and start this journey (+30 points)"), f"{prefix}_save", disabled=not draft["stops"]):
                save_new(draft)
                st.session_state.pop(f"{prefix}_draft", None)
                st.rerun()
    with s2:
        button("↺ " + t("Start over"), f"{prefix}_reset", on_click=reset_draft, kwargs={"prefix": prefix})


# =============================================================================
# My Journey page
# =============================================================================
def steps_html(trip: dict) -> str:
    stops = trip["stops"]
    idx = next((i for i, s in enumerate(stops) if not s.get("done")), None)
    rows = []
    for i, s in enumerate(stops):
        cls = "done" if s.get("done") else ("now" if i == idx else "")
        when = scheduled(trip, s)
        rows.append(f'<div class="step {cls}"><div class="dot">{"✓" if s.get("done") else i + 1}</div><div><div class="n">{esc(_stop_name(s))}</div>'
                    f'<div class="m">{esc(t("Day {d}", d=s["day"]))} · {esc(t(s["city"]))}' + (f' · {when.strftime("%a %d %b")}' if when else "") +
                    f'</div></div><div class="tm">{esc(s["time"])}</div></div>')
    return '<div class="steps">' + "".join(rows) + "</div>"


def trip_map(trip: dict, key: str, height: int = 420) -> None:
    """3D map of a saved journey: done stops in green, the rest in bronze, joined in order."""
    stops = trip["stops"]
    if not stops:
        return
    path = [[s["lon"], s["lat"]] for s in stops]
    markers = []
    for i, s in enumerate(stops):
        markers.append({"lon": s["lon"], "lat": s["lat"], "name": _stop_name(s), "detail": f"{t('Day {d}', d=s['day'])} · {s['time']}",
                        "color": [15, 107, 79] if s.get("done") else [196, 127, 26], "label": str(i + 1)})
    maps.show_deck(maps.deck([{"path": path, "color": [15, 107, 79], "width": 4, "name": trip["title"], "detail": ""}], markers),
                   key=key, height=height)


def trip_label(trip: dict) -> str:
    return f"{MODE_ICON.get(trip['mode'], '🧳')} {t(MODE_NAME.get(trip['mode'], 'Tourism'))} · {trip['title']}"
