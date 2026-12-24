"""
maps.py — routes and maps for every mode.

- plan_leg(a, b, mode): a real walking or driving route from OpenStreetMap routing (cached in the database),
  bus / shuttle / train legs for the Haramain railway, the SAR East line and the Mashaaer Metro, and a clearly
  labelled estimate when the routing service is offline.
- deck(): an interactive 3D map (pydeck) — the route as a path, stops as extruded columns, your GPS position.
- route_panel(): the "Routes, hotels & budget" panel used in Tourism, Umrah, Hajj and Business.
- explorer(): a 3D map of every city, landmark, station, hotel and hospital.
"""
from __future__ import annotations

import json
import math
import time
import urllib.request

import pydeck as pdk
import streamlit as st

import content as C
import database as db
from i18n import t
from ui import H, box, cols, esc, gps, iframe, link, money, stretch

UA = {"User-Agent": "AlRafeeq/1.0 (student travel guide; route preview)"}
MODES = {"walk": "🚶", "car": "🚗", "bus": "🚌"}
MODE_LABEL = {"walk": "Walk", "car": "Car / taxi", "bus": "Bus · shuttle · train"}
GMODE = {"walk": "walking", "car": "driving", "bus": "transit"}
COLORS = {"Landmarks": [196, 127, 26], "Transport": [47, 111, 208], "Hotels": [11, 110, 79], "Hospitals": [190, 18, 60]}
HOLY_IDS = {"mina", "jamarat", "muzdalifah", "arafat", "nimrah", "mashaaer_mina3"}
HHR_LINE = ["hhr_makkah", "hhr_jeddah", "hhr_jed_airport", "hhr_kaec", "hhr_madinah"]
HHR_CITY = {"Makkah": "hhr_makkah", "Jeddah": "hhr_jeddah", "Madinah": "hhr_madinah"}
SAR_LINE = ["sar_riyadh", "sar_hofuf", "sar_dammam"]
SAR_CITY = {"Riyadh": "sar_riyadh", "Al-Ahsa": "sar_hofuf", "Dammam": "sar_dammam", "Dhahran": "sar_dammam",
            "Al Khobar": "sar_dammam", "Jubail": "sar_dammam"}
RAIL = {  # (minutes station to station, fare low, fare high)
    frozenset({"hhr_makkah", "hhr_jeddah"}): (35, 50, 90), frozenset({"hhr_makkah", "hhr_madinah"}): (150, 150, 260),
    frozenset({"hhr_jeddah", "hhr_madinah"}): (120, 120, 220), frozenset({"hhr_makkah", "hhr_jed_airport"}): (45, 60, 110),
    frozenset({"hhr_jed_airport", "hhr_madinah"}): (110, 120, 220), frozenset({"sar_riyadh", "sar_hofuf"}): (170, 70, 120),
    frozenset({"sar_hofuf", "sar_dammam"}): (80, 40, 70), frozenset({"sar_riyadh", "sar_dammam"}): (255, 95, 160),
}


# -----------------------------------------------------------------------------
# Points
# -----------------------------------------------------------------------------
def all_points(include_hotels: bool = True, include_hospitals: bool = True) -> list[dict]:
    pts = [p for p in C.PLACES if include_hospitals or p["kind"] != "hospital"]
    pts = pts + db.custom_places()
    if include_hotels:
        for h in C.HOTELS:
            pts.append({"id": "hotel:" + h["name"], "name": h["name"], "city": h["city"], "kind": "hotel", "lat": h["lat"],
                        "lon": h["lon"], "pin": h["pin"], "tip": h["area"], "price": h["price"], "stars": h["stars"], "tier": h["tier"]})
    return pts


def point(pid: str) -> dict | None:
    if pid == "__gps__":
        g = st.session_state.get("gps")
        if not g:
            return None
        city = nearest_city(g["lat"], g["lon"])
        return {"id": "__gps__", "name": t("My location"), "city": city, "kind": "gps", "lat": g["lat"], "lon": g["lon"], "tip": ""}
    if pid in C.PLACE_BY_ID:
        return C.PLACE_BY_ID[pid]
    for p in all_points():
        if p["id"] == pid:
            return p
    return None


def haversine(a: dict, b: dict) -> float:
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dp, dl = p2 - p1, math.radians(b["lon"] - a["lon"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def nearest_city(lat: float, lon: float) -> str:
    here = {"lat": lat, "lon": lon}
    return min(C.CITIES, key=lambda c: haversine(here, C.CITIES[c]))


def nearest(kind: str, lat: float, lon: float, n: int = 3) -> list[tuple[dict, float]]:
    here = {"lat": lat, "lon": lon}
    pool = C.HOTELS if kind == "hotel" else [p for p in C.PLACES if p["kind"] == kind]
    ranked = sorted(((p, haversine(here, p)) for p in pool), key=lambda x: x[1])
    return ranked[:n]


def fmt_min(minutes: float) -> str:
    m = max(1, int(round(minutes)))
    if m < 60:
        return t("{n} min", n=m)
    h, r = divmod(m, 60)
    return t("{h} h {m} min", h=h, m=r) if r else t("{h} h", h=h)


# -----------------------------------------------------------------------------
# Routing
# -----------------------------------------------------------------------------
def osrm(a: dict, b: dict, profile: str) -> dict | None:
    """Real route from routing.openstreetmap.de (car or foot). Cached for 60 days; None when offline."""
    key = f"osrm:{profile}:{a['lat']:.5f},{a['lon']:.5f}:{b['lat']:.5f},{b['lon']:.5f}"
    hit = db.cache_get(key, max_age_days=60)
    if hit:
        return hit
    if st.session_state.get("_osrm_down_until", 0) > time.time():
        return None
    far = haversine(a, b) > 60
    url = (f"https://routing.openstreetmap.de/routed-{profile}/route/v1/driving/{a['lon']:.6f},{a['lat']:.6f};"
           f"{b['lon']:.6f},{b['lat']:.6f}?overview={'simplified' if far else 'full'}&geometries=geojson")
    try:
        data = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=6))
        route = data["routes"][0]
        out = {"km": route["distance"] / 1000, "minutes": route["duration"] / 60, "path": route["geometry"]["coordinates"]}
        db.cache_set(key, out)
        return out
    except Exception:
        st.session_state._osrm_down_until = time.time() + 120  # stop retrying for two minutes
        return None


def _taxi_fare(km: float) -> float:
    return 9 + 1.75 * km if km <= 60 else 1.45 * km


def _station_path(line: list[str], s1: str, s2: str) -> list[list[float]]:
    i, j = line.index(s1), line.index(s2)
    seq = line[i:j + 1] if i <= j else list(reversed(line[j:i + 1]))
    return [[C.PLACE_BY_ID[s]["lon"], C.PLACE_BY_ID[s]["lat"]] for s in seq]


def _rail(a: dict, b: dict) -> dict | None:
    for line, city_map, name, book in ((HHR_LINE, HHR_CITY, "Haramain High-Speed Railway", "sar.hhr.sa"),
                                       (SAR_LINE, SAR_CITY, "SAR East Train", "sar.com.sa")):
        s1 = a["id"] if a.get("id") in line else city_map.get(a["city"])
        s2 = b["id"] if b.get("id") in line else city_map.get(b["city"])
        if a.get("id") == "jed_airport" and line is HHR_LINE:
            s1 = "hhr_jed_airport"
        if b.get("id") == "jed_airport" and line is HHR_LINE:
            s2 = "hhr_jed_airport"
        if s1 and s2 and s1 != s2 and frozenset({s1, s2}) in RAIL:
            minutes, lo, hi = RAIL[frozenset({s1, s2})]
            st1, st2 = C.PLACE_BY_ID[s1], C.PLACE_BY_ID[s2]
            access = haversine(a, st1) * 1.4 / 30 * 60 + haversine(st2, b) * 1.4 / 30 * 60
            taxi = (_taxi_fare(haversine(a, st1) * 1.4) if haversine(a, st1) > 0.6 else 0) + \
                   (_taxi_fare(haversine(st2, b) * 1.4) if haversine(st2, b) > 0.6 else 0)
            path = [[a["lon"], a["lat"]]] + _station_path(line, s1, s2) + [[b["lon"], b["lat"]]]
            km = sum(haversine({"lat": p[1], "lon": p[0]}, {"lat": q[1], "lon": q[0]}) for p, q in zip(path, path[1:]))
            return {"km": km, "minutes": minutes + access + 25, "fare_lo": lo + taxi, "fare_hi": hi + taxi, "path": path,
                    "source": t("Rail timetable estimate"), "rail": True,
                    "note": t("{line}: board at {s1}, get off at {s2}. Book on {site}.", line=t(name), s1=t(st1["name"]),
                              s2=t(st2["name"]), site=book)}
    return None


def plan_leg(a: dict, b: dict, mode: str) -> dict:
    straight = haversine(a, b)
    if mode == "walk":
        r = osrm(a, b, "foot") if straight <= 25 else None
        km = r["km"] if r else straight * 1.3
        out = {"km": km, "minutes": (r["minutes"] if r else km / 4.8 * 60), "fare_lo": 0, "fare_hi": 0,
               "path": r["path"] if r else [[a["lon"], a["lat"]], [b["lon"], b["lat"]]],
               "source": t("OpenStreetMap walking route") if r else t("Estimate (straight line × 1.3)"),
               "note": t("Walk in the cooler hours and carry water.") if straight <= 6 else t("Too far to walk comfortably — take a car or bus.")}
        if a.get("id") in HOLY_IDS and b.get("id") in HOLY_IDS:
            out["note"] = t("Pilgrim walkways link the holy sites — follow your group and the signs.")
        return out
    car = osrm(a, b, "car") if straight <= 1200 else None
    car_km = car["km"] if car else straight * (1.35 if straight < 30 else 1.22)
    car_min = (car["minutes"] * 1.15 + 3) if car else (car_km / (32 if car_km < 30 else 88) * 60 + 5)
    car_path = car["path"] if car else [[a["lon"], a["lat"]], [b["lon"], b["lat"]]]
    src = t("OpenStreetMap driving route") if car else t("Estimate (straight line × detour factor)")
    if mode == "car":
        fare = _taxi_fare(car_km)
        note = t("Uber, Careem, Bolt or a taxi. Prices rise near the Haram after prayers.")
        if a.get("id") in HOLY_IDS or b.get("id") in HOLY_IDS:
            note = t("Private cars are not allowed in the holy sites during Hajj.")
        return {"km": car_km, "minutes": car_min, "fare_lo": fare * 0.85, "fare_hi": fare * 1.25, "path": car_path, "source": src, "note": note}
    # bus / shuttle / train
    if a.get("id") in HOLY_IDS and b.get("id") in HOLY_IDS:
        return {"km": car_km, "minutes": max(12, car_min * 0.8) + 15, "fare_lo": 0, "fare_hi": 0, "path": car_path, "source": src,
                "note": t("Mashaaer Metro or your Hajj company's bus — included in your Hajj package.")}
    rail = _rail(a, b) if a["city"] != b["city"] or a.get("id") in HHR_LINE + SAR_LINE or b.get("id") in HHR_LINE + SAR_LINE else None
    if rail:
        return rail
    if straight > 60:
        return {"km": car_km, "minutes": car_min * 1.3 + 30, "fare_lo": 30 + 0.25 * car_km, "fare_hi": 45 + 0.35 * car_km,
                "path": car_path, "source": src, "note": t("Intercity bus (SAPTCO) — the cheapest long-distance option.")}
    return {"km": car_km, "minutes": car_min * 1.6 + 12, "fare_lo": 4, "fare_hi": 10, "path": car_path, "source": src,
            "note": t("City bus or hotel shuttle — check the line and the last departure time.")}


# -----------------------------------------------------------------------------
# 3D map
# -----------------------------------------------------------------------------
def view_for(coords: list[list[float]], pitch: int = 48) -> pdk.ViewState:
    lons = [c[0] for c in coords]
    lats = [c[1] for c in coords]
    span = max(max(lats) - min(lats), (max(lons) - min(lons)) * 0.92, 0.003)
    zoom = max(4.2, min(16.0, math.log2(360 / span) - 1.25))
    return pdk.ViewState(latitude=(max(lats) + min(lats)) / 2, longitude=(max(lons) + min(lons)) / 2, zoom=zoom, pitch=pitch, bearing=-12)


def deck(paths: list[dict], markers: list[dict], gps_point: dict | None = None, pitch: int = 48) -> pdk.Deck:
    coords = [c for p in paths for c in p["path"]] + [[m["lon"], m["lat"]] for m in markers]
    if gps_point:
        coords.append([gps_point["lon"], gps_point["lat"]])
    view = view_for(coords or [[45, 24]], pitch)
    span_km = 111 * 360 / (2 ** (view.zoom + 1.25))
    radius = max(18.0, span_km * 11)
    elev = max(60.0, span_km * 55)
    for m in markers:
        m.setdefault("elev", elev * m.get("scale", 1.0))
        m.setdefault("z", m["elev"] + elev * 0.12)
    layers = []
    if paths:
        layers.append(pdk.Layer("PathLayer", data=[{**p, "path": p["path"]} for p in paths], get_path="path", get_color="color",
                                get_width="width", width_scale=1, width_min_pixels=4, width_max_pixels=12, pickable=True))
    if markers:
        layers.append(pdk.Layer("ColumnLayer", data=markers, get_position="[lon, lat]", get_elevation="elev", radius=radius,
                                get_fill_color="color", pickable=True, extruded=True, auto_highlight=True))
        layers.append(pdk.Layer("TextLayer", data=[m for m in markers if m.get("label")], get_position="[lon, lat, z]",
                                get_text="label", get_size=15, get_color=[15, 23, 42], get_background_color=[255, 255, 255, 230],
                                background=True, get_text_anchor="'middle'", get_alignment_baseline="'bottom'", font_weight=800))
    if gps_point:
        layers.append(pdk.Layer("ScatterplotLayer", data=[{**gps_point, "name": t("My location"), "detail": t("Accuracy about {m} m", m=gps_point.get("acc", 0))}],
                                get_position="[lon, lat]", get_radius=max(30, gps_point.get("acc", 50)), radius_min_pixels=7,
                                get_fill_color=[37, 99, 235, 120], get_line_color=[255, 255, 255], stroked=True, line_width_min_pixels=2, pickable=True))
    return pdk.Deck(layers=layers, initial_view_state=view, map_provider="carto", map_style=pdk.map_styles.CARTO_LIGHT,
                    tooltip={"html": "<b>{name}</b><br/>{detail}",
                             "style": {"backgroundColor": "#ffffff", "color": "#0f172a", "borderRadius": "10px", "fontSize": "13px",
                                       "boxShadow": "0 8px 24px rgba(15,23,42,.18)", "padding": "8px 10px"}})


def show_deck(d: pdk.Deck, key: str, height: int = 460) -> None:
    with box(f"{key}__mapframe"):
        st.pydeck_chart(d, height=height, key=key, **stretch(st.pydeck_chart))


def satellite(lat: float, lon: float, key: str, zoom: int = 16, height: int = 430) -> None:
    url = f"https://maps.google.com/maps?q={lat:.6f},{lon:.6f}&t=k&z={zoom}&ie=UTF8&iwloc=&output=embed"
    with box(f"{key}_satellite__mapframe"):
        iframe(url, height)


def google_links(a: dict, b: dict, mode: str, key: str) -> None:
    c1, c2, c3 = cols(3, gap="small")
    with c1:
        link("🧭 " + t("Turn-by-turn in Google Maps") + " ↗",
             f"https://www.google.com/maps/dir/?api=1&origin={a['lat']:.6f},{a['lon']:.6f}&destination={b['lat']:.6f},{b['lon']:.6f}&travelmode={GMODE[mode]}",
             f"{key}_gdir")
    with c2:
        link("🛰️ " + t("Satellite and 3D in Google Maps") + " ↗",
             f"https://www.google.com/maps/@?api=1&map_action=map&center={b['lat']:.6f},{b['lon']:.6f}&zoom=18&basemap=satellite", f"{key}_g3d")
    with c3:
        link("👁️ " + t("Street View") + " ↗",
             f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={b['lat']:.6f},{b['lon']:.6f}", f"{key}_gsv")


# -----------------------------------------------------------------------------
# The shared "Routes, hotels & budget" panel
# -----------------------------------------------------------------------------
def _label(p: dict) -> str:
    icon = {"landmark": "📍", "transport": "🚉", "hotel": "🏨", "hospital": "🏥", "gps": "📡"}.get(p.get("kind"), "📍")
    name = p["name"] if p.get("kind") == "hotel" or p.get("custom") else t(p["name"])
    return f"{icon} {name} — {t(p['city'])}"


def _apply_preset(prefix: str, presets: list) -> None:
    i = st.session_state.get(f"{prefix}_preset")
    if i is None:
        return
    a, b, mode = presets[i]
    st.session_state[f"{prefix}_from"] = a
    st.session_state[f"{prefix}_to"] = b
    st.session_state[f"{prefix}_mode"] = mode


def route_panel(prefix: str, presets: list, title: str = "") -> dict | None:
    ss = st.session_state
    pts = all_points(include_hotels=True, include_hospitals=False)
    ids = ["__gps__"] + [p["id"] for p in pts]
    labels = {p["id"]: _label(p) for p in pts}
    labels["__gps__"] = "📡 " + t("My location (GPS)")
    if ss.get(f"{prefix}_from") not in ids:
        ss[f"{prefix}_from"] = presets[0][0]
    if ss.get(f"{prefix}_to") not in ids:
        ss[f"{prefix}_to"] = presets[0][1]
    if ss.get(f"{prefix}_mode") not in MODES:
        ss[f"{prefix}_mode"] = presets[0][2]

    if title:
        st.markdown(f"#### {title}")
    st.pills(t("Quick routes"), list(range(len(presets))), key=f"{prefix}_preset", on_change=_apply_preset, args=(prefix, presets),
             format_func=lambda i: f"{t(C.PLACE_BY_ID[presets[i][0]]['name'])} → {t(C.PLACE_BY_ID[presets[i][1]]['name'])}")
    c1, c2, c3 = cols([1.2, 1.2, 1.1], gap="small", align="bottom")
    with c1:
        st.selectbox(t("From"), ids, key=f"{prefix}_from", format_func=lambda i: labels.get(i, i))
    with c2:
        st.selectbox(t("To"), ids, key=f"{prefix}_to", format_func=lambda i: labels.get(i, i))
    with c3:
        st.segmented_control(t("Travel by"), list(MODES), key=f"{prefix}_mode", required=True,
                             format_func=lambda m: f"{MODES[m]} {t(MODE_LABEL[m])}")
    if "__gps__" in (ss[f"{prefix}_from"], ss[f"{prefix}_to"]):
        g1, _ = cols([1, 2])
        with g1:
            gps(f"{prefix}_gpsbtn")
    a, b = point(ss[f"{prefix}_from"]), point(ss[f"{prefix}_to"])
    if a is None or b is None:
        st.info("📡 " + t("Tap “Use my location” and allow location in your browser, or pick a place from the list."))
        return None
    if a["id"] == b["id"]:
        st.info(t("Pick two different places to draw a route."))
        return None
    mode = ss[f"{prefix}_mode"] or "car"
    with st.spinner(t("Finding the best route…")):
        legs = {m: plan_leg(a, b, m) for m in MODES}
    leg = legs[mode]
    straight = haversine(a, b)
    H(f"""<div class="stats">
      <div class="stat main"><div class="k">{esc(t('Straight-line distance'))}</div><div class="v">{straight:,.1f} km</div>
      <div class="s">{esc(t('As the crow flies (Haversine)'))}</div></div>
      <div class="stat"><div class="k">{esc(t('Route distance'))}</div><div class="v">{leg['km']:,.1f} km</div><div class="s">{esc(leg['source'])}</div></div>
      <div class="stat"><div class="k">{esc(t('Travel time'))}</div><div class="v">{esc(fmt_min(leg['minutes']))}</div>
      <div class="s">{esc(t(MODE_LABEL[mode]))}</div></div>
      <div class="stat"><div class="k">{esc(t('Cost per person'))}</div><div class="v">{esc(t('Free') if leg['fare_hi'] == 0 else money(leg['fare_lo']) + '–' + str(round(leg['fare_hi'])))}</div>
      <div class="s">{esc(t('Typical range'))}</div></div></div>""")
    tab3d, tabsat = st.tabs(["🧭 " + t("Interactive 3D map"), "🛰️ " + t("Satellite view")])
    hotels = nearest("hotel", b["lat"], b["lon"], 3)
    with tab3d:
        markers = [{"lon": a["lon"], "lat": a["lat"], "name": labels.get(a["id"], a["name"]), "detail": t("Start"), "color": [15, 107, 79], "label": "A"},
                   {"lon": b["lon"], "lat": b["lat"], "name": labels.get(b["id"], b["name"]), "detail": t("Destination"), "color": [196, 127, 26], "label": "B"}]
        for h, d in hotels:
            if d < 8:
                markers.append({"lon": h["lon"], "lat": h["lat"], "name": "🏨 " + h["name"], "scale": 0.45, "color": [11, 110, 79, 170],
                                "detail": f"{'★' * h['stars']} · {money(h['price'])} / {t('night')} · {d:.1f} km"})
        color = {"walk": [15, 107, 79], "car": [196, 127, 26], "bus": [47, 111, 208]}[mode]
        show_deck(deck([{"path": leg["path"], "color": color, "width": 6, "name": t(MODE_LABEL[mode]), "detail": fmt_min(leg["minutes"])}],
                       markers, ss.get("gps") if "__gps__" in (a["id"], b["id"]) else None), key=f"{prefix}_deck")
        st.caption(t("Drag to move · right-drag or Ctrl-drag to tilt and rotate · hover a column for details."))
    with tabsat:
        satellite(b["lat"], b["lon"], prefix, 17 if straight < 30 else 15)
    google_links(a, b, mode, prefix)

    st.markdown("**" + t("Compare the ways to get there") + "**")
    fastest = min(legs, key=lambda m: legs[m]["minutes"])
    cheapest = min(legs, key=lambda m: (legs[m]["fare_hi"], legs[m]["minutes"]))
    cards = []
    for m, l in legs.items():
        badges = (f'<span class="badge fast">{esc(t("fastest"))}</span>' if m == fastest else "") + \
                 (f'<span class="badge cheap">{esc(t("cheapest"))}</span>' if m == cheapest else "")
        cost = t("Free") if l["fare_hi"] == 0 else f"{money(l['fare_lo'])}–{round(l['fare_hi'])}"
        cards.append(f'<div class="opt{" on" if m == mode else ""}"><div class="t">{MODES[m]} {esc(t(MODE_LABEL[m]))}{badges}</div>'
                     f'<div class="r"><span>{esc(t("Time"))}</span><b>{esc(fmt_min(l["minutes"]))}</b></div>'
                     f'<div class="r"><span>{esc(t("Cost"))}</span><b>{esc(cost)}</b></div>'
                     f'<div class="r"><span>{esc(t("Distance"))}</span><b>{l["km"]:,.1f} km</b></div><div class="n">{esc(l["note"])}</div></div>')
    H('<div class="opts">' + "".join(cards) + "</div>")
    if straight > 400:
        st.caption("✈️ " + t("Over 400 km: a domestic flight (Saudia, flynas, flyadeal) takes 1–2 hours plus about 2 hours at the airports."))

    st.markdown("**" + t("Hotels near your destination and budget") + "**")
    H('<div class="hotels">' + "".join(
        f'<div class="hotel"><div class="n">🏨 {esc(h["name"])}</div><div class="m">{"★" * h["stars"]} · {esc(t(h["tier"]))} · {d:.1f} km · '
        f'{esc(t(h["area"]))}</div><div class="p">{money(h["price"])} / {esc(t("night"))}</div></div>' for h, d in hotels) + "</div>")
    b1, b2, b3 = cols(3, gap="small")
    with b1:
        travelers = st.number_input(t("Travelers"), 1, 30, 2, key=f"{prefix}_trav")
    with b2:
        nights = st.number_input(t("Nights near the destination"), 0, 30, 1, key=f"{prefix}_nights")
    with b3:
        round_trip = st.toggle(t("Round trip"), value=True, key=f"{prefix}_round")
    fare_mid = (leg["fare_lo"] + leg["fare_hi"]) / 2
    transport_cost = fare_mid * (1 if mode == "car" else travelers) * (2 if round_trip else 1)
    if mode == "car":
        transport_cost *= max(1, math.ceil(travelers / 4))
    hotel_cost = hotels[0][0]["price"] * nights * max(1, math.ceil(travelers / 2)) if hotels else 0
    info = db.tier_for(int(st.session_state.get("points", 0)))
    total = transport_cost + hotel_cost
    final = total * (100 - info["discount"]) / 100
    k1, k2, k3 = cols(3, gap="small")
    k1.metric(t("Transport"), money(transport_cost))
    k2.metric(t("Hotel"), money(hotel_cost))
    k3.metric(t("Total after {p}% rewards discount", p=info["discount"]), money(final), f"-{money(total - final)}" if info["discount"] else None,
              delta_color="inverse")
    return {"a": a, "b": b, "mode": mode, "leg": leg, "total": final}


# -----------------------------------------------------------------------------
# Explorer: every city, landmark, station, hotel and hospital in 3D
# -----------------------------------------------------------------------------
def explorer(prefix: str, default_city: str = "All cities") -> None:
    c1, c2, c3 = cols([1.1, 1, 1.6], gap="small")
    with c1:
        region = st.selectbox(t("Region"), ["All regions"] + C.REGIONS, key=f"{prefix}_region", format_func=t)
    cities = ["All cities"] + [c for c, i in C.CITIES.items() if region == "All regions" or i["region"] == region]
    with c2:
        if st.session_state.get(f"{prefix}_city_{region}") not in cities:
            st.session_state[f"{prefix}_city_{region}"] = default_city if default_city in cities else "All cities"
        city = st.selectbox(t("City"), cities, key=f"{prefix}_city_{region}", format_func=t)
    with c3:
        layers = st.pills(t("Show"), list(COLORS), selection_mode="multi", default=["Landmarks", "Transport", "Hotels"],
                          key=f"{prefix}_layers", format_func=t)
    kind_of = {"landmark": "Landmarks", "transport": "Transport", "hotel": "Hotels", "hospital": "Hospitals"}
    rows = []
    for p in all_points():
        cat = kind_of.get(p.get("kind"), "Landmarks")
        if cat not in (layers or []):
            continue
        if region != "All regions" and C.CITIES[p["city"]]["region"] != region:
            continue
        if city != "All cities" and p["city"] != city:
            continue
        avg, n = db.rating(p["name"])
        detail = (t(p.get("tip", "")) if p.get("kind") != "hotel" else f"{'★' * p['stars']} · {money(p['price'])} / {t('night')} · {t(p['tip'])}")
        if n:
            detail += f" · ⭐ {avg} ({n})"
        if p.get("pin") == "approx":
            detail += " · " + t("approximate pin")
        rows.append({"lon": p["lon"], "lat": p["lat"], "name": (p["name"] if p.get("kind") == "hotel" or p.get("custom") else t(p["name"])) + f" — {t(p['city'])}",
                     "detail": detail, "color": COLORS[cat], "scale": {"Hotels": .55, "Transport": .8, "Hospitals": .7}.get(cat, 1.0)})
    if not rows:
        st.info(t("Nothing to show — switch on at least one layer."))
        return
    show_deck(deck([], rows, pitch=40 if city != "All cities" else 30), key=f"{prefix}_explorer", height=520)
    H('<div class="ns-chips">' + "".join(
        f'<span class="ns-chip"><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:rgb({c[0]},{c[1]},{c[2]})"></span>'
        f'{esc(t(k))}: {sum(1 for r in rows if r["color"] == c)}</span>' for k, c in COLORS.items() if k in (layers or [])) + "</div>")
