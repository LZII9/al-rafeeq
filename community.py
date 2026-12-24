"""
community.py — Community reviews, videos and rewards.

- Reviews: pick any city, landmark or hotel; see the average stars, how many travelers recommend it, the positives
  people mention and their videos; write your own review (Arabic or English or any language) and earn points.
- Videos: landmark videos from Wikimedia Commons (credited) plus videos travelers attached to reviews.
- Rewards: points wallet, tiers (Explorer, Silver 10%, Gold 20%), daily check-in, and demo partner vouchers.
"""
from __future__ import annotations

import datetime as dt
import re

import streamlit as st

import content as C
import database as db
from i18n import lang, t
from ui import H, box, button, cols, esc, money, page_hero, section_head, stars

REVIEW_POINTS, DETAIL_BONUS, SUPPORT_POINTS, CHECKIN_POINTS = 50, 25, 5, 20


def _uid() -> int:
    return int(st.session_state.uid)


def review_targets() -> list[tuple[str, str, str]]:
    """(label, place name, city) for every city, landmark, traveler-added place and hotel."""
    out = [(f"🏙️ {t(c)}", c, c) for c in C.CITIES]
    out += [(f"📍 {t(p['name'])} — {t(p['city'])}", p["name"], p["city"]) for p in C.PLACES if p["kind"] == "landmark"]
    out += [(f"✨ {p['name']} — {t(p['city'])}", p["name"], p["city"]) for p in db.custom_places()]
    out += [(f"🏨 {h['name']} — {t(h['city'])}", h["name"], h["city"]) for h in C.HOTELS]
    return out


def _video_ok(url: str) -> bool:
    return bool(re.match(r"^https://(www\.)?(youtube\.com|youtu\.be|upload\.wikimedia\.org|commons\.wikimedia\.org|vimeo\.com)/", url or ""))


def submit_review(place: str, city: str) -> None:
    ss = st.session_state
    raw = ss.get("community_stars")
    comment = (ss.get("community_comment") or "").strip()
    pros = (ss.get("community_pros") or "").strip()
    video = (ss.get("community_video") or "").strip()
    if raw is None:
        ss.community_msg = ("warning", t("Tap the stars to rate from 1 to 5."))
        return
    if len(comment) < 10:
        ss.community_msg = ("warning", t("Write at least 10 characters so other travelers learn something useful."))
        return
    if video and not _video_ok(video):
        ss.community_msg = ("warning", t("Video links must be from YouTube, Vimeo or Wikimedia Commons."))
        return
    user = db.get_user(_uid()) or {}
    db.add_review(_uid(), place, city, int(raw) + 1, pros, comment, video, user.get("full_name") or t("Traveler"), lang())
    pts = REVIEW_POINTS + (DETAIL_BONUS if len(comment) >= 40 else 0)
    if db.award(_uid(), pts, f"Review: {place}", claim=("review", place)):
        ss.community_msg = ("success", t("⭐ Review saved and +{p} points!", p=pts))
    else:
        ss.community_msg = ("info", t("Review saved — thank you! Points for this place were already claimed."))
    ss.community_comment = ""
    ss.community_pros = ""
    ss.community_video = ""
    ss.community_stars = None


def toggle_support(place: str) -> None:
    now_on = db.toggle_support(_uid(), place)
    if now_on and db.award(_uid(), SUPPORT_POINTS, f"Recommended: {place}", claim=("support", place)):
        st.session_state.toast = f"👍 +{SUPPORT_POINTS} " + t("points")


def do_checkin() -> None:
    day = dt.date.today().isoformat()
    if db.award(_uid(), CHECKIN_POINTS, "Daily check-in", claim=("checkin", day)):
        st.session_state.toast = f"☀️ +{CHECKIN_POINTS} " + t("points") + " · " + t("Daily check-in")


def checkin_button(key: str) -> None:
    day = dt.date.today()
    if db.checked_in(_uid(), day.isoformat()):
        button("✅ " + t("Checked in today · streak {n} day(s)", n=db.checkin_streak(_uid(), day)), key, disabled=True)
    else:
        with box(f"{key}__gold"):
            button("☀️ " + t("Daily check-in · +{p} points", p=CHECKIN_POINTS), key, on_click=do_checkin)


def open_tourism() -> None:
    st.session_state.page = "tourism"
    st.session_state.tourism_tab = 0


def wallet_html(points: int) -> str:
    info = db.tier_for(points)
    nxt = t("{n} points to {tier} ({d}% off)", n=info["to_next"], tier=t(info["next_name"]), d=info["next_discount"]) if info["next_name"] \
        else t("Top tier — 20% off every estimate")
    return (f'<div class="wallet"><div class="k">{esc(t("Your Al-Rafeeq wallet"))}</div><div class="pts">{points}</div>'
            f'<span class="tier">{info["icon"]} {esc(t(info["name"]))} · {info["discount"]}% {esc(t("off trip estimates"))}</span>'
            f'<div class="track"><i style="--w:{info["progress"] * 100:.0f}%"></i></div><div class="k">{esc(nxt)}</div></div>')


def reviews_tab() -> None:
    ss = st.session_state
    targets = review_targets()
    labels = [x[0] for x in targets]
    wanted = ss.pop("review_place", None)
    if wanted:
        for lbl, name, _c in targets:
            if name == wanted:
                ss.community_place = lbl
    if ss.get("community_place") not in labels:
        ss.community_place = labels[0]
    st.selectbox(t("Choose a city, landmark or hotel"), labels, key="community_place")
    _, place, city = targets[labels.index(ss.community_place)]
    avg, n = db.rating(place)
    sup = db.supporters(place)
    mine = db.supports(_uid(), place)
    rows = db.reviews(place, 40)
    pros = [r["pros"] for r in rows if r.get("pros")][:6]
    a, b, c = cols([1, 1, 1.2], gap="small", align="center")
    a.metric(t("Average rating"), f"⭐ {avg}" if n else "—", t("{n} review(s)", n=n), delta_color="off", delta_arrow="off")
    b.metric(t("Travelers who recommend it"), f"👍 {sup}")
    with c:
        button(("💚 " + t("You recommend this place")) if mine else ("👍 " + t("Recommend this place · +{p} points", p=SUPPORT_POINTS)),
               "community_support", primary=not mine, on_click=toggle_support, kwargs={"place": place})
    if pros:
        H('<div class="ns-chips">' + "".join(f'<span class="ns-chip chip-green">✔ {esc(p)}</span>' for p in pros) + "</div>")
    left, right = cols([1.1, 1], gap="large")
    with left:
        with st.container(border=True):
            st.markdown("**" + t("Write a review") + "**")
            st.feedback("stars", key="community_stars")
            st.text_input(t("What did you like most? (positives)"), key="community_pros", max_chars=300,
                          placeholder=t("e.g. calm at Fajr, clean, easy wheelchair access"))
            st.text_area(t("Your review (any language)"), key="community_comment", max_chars=800,
                         placeholder=t("What should other travelers know?"))
            st.text_input(t("Video link (optional — YouTube, Vimeo or Wikimedia Commons)"), key="community_video", placeholder="https://")
            st.caption(t("10+ characters earn {a} points · 40+ characters add a {b}-point bonus · once per place", a=REVIEW_POINTS, b=DETAIL_BONUS))
            button("⭐ " + t("Submit review"), "community_submit", primary=True, on_click=submit_review, kwargs={"place": place, "city": city})
            msg = ss.pop("community_msg", None)
            if msg:
                getattr(st, msg[0])(msg[1])
    with right:
        st.markdown("**" + t("Traveler experiences") + "**")
        if not rows:
            H(f'<div class="empty">{esc(t("No reviews yet — be the first and earn up to 75 points."))}</div>')
        for r in rows[:8]:
            H(f'<div class="review"><div class="top"><span class="p">{esc(r["author"] or t("Traveler"))}</span><span class="s">{stars(r["stars"])}</span></div>'
              + (f'<div class="pros" dir="auto">✔ {esc(r["pros"])}</div>' if r.get("pros") else "")
              + f'<div class="c" dir="auto">{esc(r["comment"])}</div><div class="m">{esc(r["created_at"][:10])}</div></div>')
            if r.get("video_url") and _video_ok(r["video_url"]):
                st.video(r["video_url"])


def videos_tab() -> None:
    st.caption(t("Landmark videos from Wikimedia Commons (free licenses) and videos travelers attached to their reviews."))
    vc = cols(len(C.VIDEOS), gap="medium")
    for col, v in zip(vc, C.VIDEOS):
        with col:
            st.video(v["url"])
            st.markdown(f"**{t(v['title'])}** · {t(v['city'])}")
            st.caption(f"{v['by']} · {v['lic']} · [Wikimedia Commons]({v['page']})")
    shared = [r for r in db.reviews(None, 60) if r.get("video_url") and _video_ok(r["video_url"])]
    if shared:
        st.markdown("**" + t("Videos from travelers") + "**")
        sc = cols(3, gap="medium")
        for i, r in enumerate(shared[:6]):
            with sc[i % 3]:
                st.video(r["video_url"])
                st.caption(f"{r['place']} · {stars(r['stars'])} · {r['author']}")


def rewards_tab() -> None:
    user = db.get_user(_uid()) or {}
    pts = int(user.get("points") or 0)
    info = db.tier_for(pts)
    a, b = cols([1.1, 1], gap="large")
    with a:
        H(wallet_html(pts))
        k1, k2 = cols(2, gap="small")
        with k1:
            checkin_button("community_checkin")
        with k2:
            button("🧳 " + t("Plan and save a trip · +30"), "community_plan_trip", on_click=open_tourism)
    with b:
        H('<div class="ladder">' + "".join(
            f'<div class="rung{" on" if tr[1] == info["name"] else ""}"><div class="i">{tr[3]}</div><div class="n">{esc(t(tr[1]))}</div>'
            f'<div class="d">{tr[0]}+ {esc(t("points"))}</div><div class="p">{tr[2]}% {esc(t("off"))}</div></div>' for tr in db.TIERS) + "</div>")
        H(f'<div class="help-card" style="margin-top:10px"><div class="h">{esc(t("How to earn"))}</div><ul>'
          f'<li>✍️ {esc(t("Review a place: +50 (40+ characters: +25 more)"))}</li><li>👍 {esc(t("Recommend a place: +5"))}</li>'
          f'<li>☀️ {esc(t("Daily check-in: +20"))}</li><li>🧳 {esc(t("Save a trip plan: +30"))}</li>'
          f'<li>✅ {esc(t("Finish a stop: +10 · finish a whole trip: +50"))}</li><li>🆔 {esc(t("Complete your emergency profile: +20"))}</li></ul></div>')
    section_head(t("Partner vouchers"), t("Turn points into discount codes"),
                 t("Demo partners for this student project — codes show how a real partnership with hotels, transport and tours would work."))
    vc = cols(len(db.VOUCHERS), gap="medium")
    for i, (col, (partner, pct, cost)) in enumerate(zip(vc, db.VOUCHERS)):
        with col:
            with st.container(border=True):
                st.markdown(f"**{t(partner)}**")
                st.markdown(f"### {pct}% {t('off')}")
                st.caption(t("{c} points", c=cost))
                if st.button(t("Redeem"), key=f"community_redeem_{i}", disabled=pts < cost, type="primary"):
                    code = db.redeem(_uid(), partner, pct, cost)
                    if code:
                        st.session_state.toast = "🎁 " + code
                        st.rerun()
    mine = db.vouchers(_uid())
    if mine:
        st.markdown("**" + t("Your vouchers") + "**")
        H("".join(f'<div class="voucher"><span>{esc(t(v["partner"]))} · {v["percent"]}%</span><b>{esc(v["code"])}</b></div>' for v in mine))
    log = db.points_log(_uid(), 10)
    if log:
        with st.expander(t("Recent points activity")):
            for e in log:
                st.write(f"{e['created_at'][:10]} · **{e['points']:+d}** · {t(e['reason']) if ':' not in e['reason'] else e['reason']}")


def page() -> None:
    page_hero("jeddah_old", "⭐ " + t("Community"), t("Reviews, videos and rewards"),
              t("See what travelers loved, watch the places, share your own experience and turn points into discounts."))
    tabs = ["⭐ " + t("Reviews"), "🎬 " + t("Videos"), "🎁 " + t("Rewards")]
    default = tabs[0] if st.session_state.get("review_place") else tabs[int(st.session_state.pop("community_tab", 0) or 0)]
    t1, t2, t3 = st.tabs(tabs, default=default)
    with t1:
        reviews_tab()
    with t2:
        videos_tab()
    with t3:
        rewards_tab()
