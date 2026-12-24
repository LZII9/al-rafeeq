"""
emergency.py — the red SOS button, the health profile and the Emergency & Traveler Assistance page.

Honest by design: Al-Rafeeq cannot call 997 by itself. It gets the traveler's real GPS position, adds the health
profile they declared (conditions such as anemia or dizziness, blood type, medicines, family contact), and prepares
an alert in Arabic and in their language — then one tap calls 997 / 911 or sends the alert to family by WhatsApp or SMS.
The health profile is never used to diagnose or advise treatment.
"""
from __future__ import annotations

import re
from urllib.parse import quote

import streamlit as st

import content as C
import database as db
import maps
from i18n import is_rtl, lang, t, t_in
from ui import H, box, button, cols, esc, gps, link, maps_point, maps_search, section_head, speak, stretch


def _uid() -> int:
    return int(st.session_state.uid)


# -----------------------------------------------------------------------------
# Health profile form (used in Hajj, Umrah and on the Emergency page)
# -----------------------------------------------------------------------------
def medical_form(prefix: str) -> None:
    med = db.get_medical(_uid())
    user = db.get_user(_uid()) or {}
    st.caption("🔒 " + t("Saved only in this app's database, to show responders in an emergency. Al-Rafeeq never diagnoses or gives treatment advice."))
    with st.form(f"{prefix}_medform", border=False):
        c1, c2 = cols(2, gap="medium")
        with c1:
            name = st.text_input(t("Full name"), value=user.get("full_name") or "", key=f"{prefix}_m_name")
            cond = st.multiselect(t("Health conditions to tell responders"), C.CONDITIONS, default=[c for c in med["conditions"] if c in C.CONDITIONS],
                                  format_func=t, key=f"{prefix}_m_cond")
            blood = st.selectbox(t("Blood type"), C.BLOOD_TYPES, index=C.BLOOD_TYPES.index(med["blood_type"]) if med["blood_type"] in C.BLOOD_TYPES else 0,
                                 format_func=t, key=f"{prefix}_m_blood")
            allergies = st.text_input(t("Allergies"), value=med["allergies"], key=f"{prefix}_m_allergy")
            meds = st.text_input(t("Medicines you take (as prescribed)"), value=med["medications"], key=f"{prefix}_m_meds")
        with c2:
            contact = st.text_input(t("Family contact name"), value=med["contact_name"], key=f"{prefix}_m_cname")
            phone = st.text_input(t("Family contact phone (with country code)"), value=med["contact_phone"], placeholder="+966 5x xxx xxxx", key=f"{prefix}_m_cphone")
            group = st.text_input(t("Hajj/Umrah company or group"), value=med["group_name"], key=f"{prefix}_m_group")
            camp = st.text_input(t("Camp number or hotel room"), value=med["camp"], key=f"{prefix}_m_camp")
            hotel = st.text_input(t("Hotel"), value=med["hotel"], key=f"{prefix}_m_hotel")
        share = st.toggle(t("Let the AI assistant see my health profile (for preparation tips only)"), value=bool(user.get("share_health_ai")),
                          key=f"{prefix}_m_share")
        saved = st.form_submit_button("💾 " + t("Save my health profile"), key=f"{prefix}_medform_save", type="primary", **stretch(st.form_submit_button))
    if saved:
        db.save_medical(_uid(), {"blood_type": blood, "conditions": cond, "allergies": allergies, "medications": meds,
                                 "contact_name": contact, "contact_phone": phone, "group_name": group, "camp": camp, "hotel": hotel})
        db.update_user(_uid(), full_name=name.strip(), share_health_ai=1 if share else 0)
        if db.award(_uid(), 20, "Emergency profile completed", claim=("health_profile", "1")):
            st.session_state.toast = "🆔 +20 " + t("points") + " · " + t("Emergency profile completed")
        else:
            st.session_state.toast = "🆔 " + t("Health profile saved")
        st.rerun()


def id_card_html(user: dict, med: dict) -> str:
    def v(x):
        return esc(x) if x else "—"

    cond = ", ".join(t(c) for c in med.get("conditions") or []) or "—"
    blood = med.get("blood_type") if med.get("blood_type") not in (None, "", "Not set") else "?"
    return f"""<div class="idcard"><div class="top"><div><div class="title">{esc(t('Emergency health card'))}</div>
      <div class="title ar">بطاقة الطوارئ الصحية — الرفيق</div></div><div class="blood" title="{esc(t('Blood type'))}">{esc(blood)}</div></div>
      <div class="name">{v(user.get('full_name')) if user.get('full_name') else esc(t('Your name'))}</div>
      <div class="grid">
      <div class="f"><div class="k">{esc(t('Health conditions'))}</div><div class="v">{esc(cond)}</div></div>
      <div class="f"><div class="k">{esc(t('Allergies'))}</div><div class="v">{v(med.get('allergies'))}</div></div>
      <div class="f"><div class="k">{esc(t('Medicines'))}</div><div class="v">{v(med.get('medications'))}</div></div>
      <div class="f"><div class="k">{esc(t('Family contact'))}</div><div class="v">{v(med.get('contact_name'))} <span class="ltr">{v(med.get('contact_phone'))}</span></div></div>
      <div class="f"><div class="k">{esc(t('Group / company'))}</div><div class="v">{v(med.get('group_name'))}</div></div>
      <div class="f"><div class="k">{esc(t('Camp / hotel'))}</div><div class="v">{v(med.get('camp'))} {v(med.get('hotel'))}</div></div>
      </div></div>"""


# -----------------------------------------------------------------------------
# Dispatch alert
# -----------------------------------------------------------------------------
_COND_AR = {"Anemia": "فقر دم", "Dizziness or fainting": "دوخة أو إغماء", "Diabetes": "سكري", "High blood pressure": "ضغط دم مرتفع",
            "Heart condition": "مرض في القلب", "Asthma": "ربو", "Epilepsy": "صرع", "Kidney disease": "مرض في الكلى", "Pregnancy": "حمل",
            "Limited mobility": "صعوبة في الحركة", "Severe allergy": "حساسية شديدة"}


def dispatch_texts(user: dict, med: dict, g: dict | None, city: str) -> tuple[str, str]:
    """(Arabic alert for responders, alert in the traveler's language)."""
    loc = f"https://maps.google.com/?q={g['lat']:.6f},{g['lon']:.6f}" if g else ""
    cond = med.get("conditions") or []
    name = user.get("full_name") or ""
    ar = ["🆘 طلب مساعدة طبية عاجلة — تطبيق الرفيق"]
    if name:
        ar.append(f"الاسم: {name}")
    if cond:
        ar.append("الحالة الصحية: " + "، ".join(_COND_AR.get(c, c) for c in cond))
    if med.get("blood_type") and med["blood_type"] != "Not set":
        ar.append(f"فصيلة الدم: {med['blood_type']}")
    if med.get("allergies"):
        ar.append(f"حساسية: {med['allergies']}")
    if med.get("medications"):
        ar.append(f"أدوية: {med['medications']}")
    ar.append(f"الموقع: {loc} (دقة ±{g.get('acc', 0)} م)" if g else f"المدينة: {C.CITIES.get(city, {}).get('ar', city)}")
    if med.get("group_name") or med.get("camp"):
        ar.append(f"الحملة/المخيم: {med.get('group_name', '')} {med.get('camp', '')}".strip())
    if med.get("contact_phone"):
        ar.append(f"رقم العائلة: {med.get('contact_name', '')} {med['contact_phone']}".strip())
    local = [t("🆘 Urgent medical help needed — Al-Rafeeq app")]
    if name:
        local.append(t("Name") + f": {name}")
    if cond:
        local.append(t("Health conditions") + ": " + ", ".join(t(c) for c in cond))
    if med.get("blood_type") and med["blood_type"] != "Not set":
        local.append(t("Blood type") + f": {med['blood_type']}")
    if med.get("allergies"):
        local.append(t("Allergies") + f": {med['allergies']}")
    local.append((t("Location") + f": {loc} (±{g.get('acc', 0)} m)") if g else (t("City") + f": {t(city)}"))
    if med.get("contact_phone"):
        local.append(t("Family contact") + f": {med.get('contact_name', '')} {med['contact_phone']}")
    return "\n".join(ar), "\n".join(local)


def dispatch_panel(prefix: str, compact: bool = False) -> None:
    uid = _uid()
    user = db.get_user(uid) or {}
    med = db.get_medical(uid)
    g1, g2 = cols([1, 1.4], gap="small", align="center")
    with g1:
        g = gps(f"{prefix}_gps")
    with g2:
        if g:
            near = maps.nearest_city(g["lat"], g["lon"])
            st.success("📡 " + t("Location found near {c} (±{m} m).", c=t(near), m=g.get("acc", 0)))
        else:
            st.info(t("Allow location so responders can find you. Without it, the alert uses your city."))
    city = maps.nearest_city(g["lat"], g["lon"]) if g else st.session_state.get("active_city", "Madinah")
    ar_text, local_text = dispatch_texts(user, med, g, city)
    cond = med.get("conditions") or []
    H(f"""<div class="dispatch"><div class="h">🚑 {esc(t('Ready for Saudi Red Crescent (997)'))}</div>
      <div class="row">{''.join(f'<span>{esc(t(c))}</span>' for c in cond) or '<span>' + esc(t('No health conditions saved')) + '</span>'}
      <span>🩸 {esc(med.get('blood_type') if med.get('blood_type') != 'Not set' else '?')}</span>
      <span>📍 {esc(f"{g['lat']:.5f}, {g['lon']:.5f}" if g else t(city))}</span></div>
      <div class="ar" dir="rtl">{esc(ar_text).replace(chr(10), '<br>')}</div></div>""")
    c1, c2, c3 = cols(3, gap="small")
    with c1:
        with box(f"{prefix}_997__red"):
            link("📞 " + t("Call 997 ambulance"), "tel:997", f"{prefix}_call997")
    with c2:
        with box(f"{prefix}_911__red"):
            link("📞 " + t("Call 911 unified emergency"), "tel:911", f"{prefix}_call911")
    with c3:
        with box(f"{prefix}_937__soft"):
            link("📞 " + t("Call 937 medical advice"), "tel:937", f"{prefix}_call937")
    phone = "".join(ch for ch in (med.get("contact_phone") or "") if ch.isdigit())
    d1, d2, d3 = cols(3, gap="small")
    message = ar_text + "\n\n" + local_text if lang() != "ar" else ar_text
    with d1:
        with box(f"{prefix}_wa__soft"):
            if phone:
                link("💬 " + t("Send alert to my family on WhatsApp"), f"https://wa.me/{phone}?text={quote(message)}", f"{prefix}_wa")
            else:
                st.button("💬 " + t("Add a family phone to send alerts"), key=f"{prefix}_wa_off", disabled=True, **stretch(st.button))
    with d2:
        with box(f"{prefix}_sms__soft"):
            link("✉️ " + t("Send alert by SMS"), f"sms:{('+' + phone) if phone else ''}?body={quote(message)}", f"{prefix}_sms")
    with d3:
        with box(f"{prefix}_asefny__soft"):
            link("📲 " + t("Asefny app (Red Crescent)") + " ↗", "https://www.srca.org.sa", f"{prefix}_asefny")
    with st.expander("📋 " + t("Copy the alert text")):
        st.code(message, language=None)
    st.caption(t("Al-Rafeeq prepares the alert — you or someone near you presses Call or Send. It cannot contact emergency services by itself."))
    if not compact:
        hs = maps.nearest("hospital", g["lat"], g["lon"], 3) if g else [(p, 0.0) for p in C.places_in(city, "hospital")][:3]
        if hs:
            st.markdown("**" + t("Nearest hospitals") + "**")
            hc = cols(len(hs), gap="small")
            for col, (h, d) in zip(hc, hs):
                with col:
                    with box(f"{prefix}_h_{h['id']}__soft"):
                        link(f"🏥 {t(h['name'])}" + (f" · {d:.1f} km" if d else ""), maps_point(h["lat"], h["lon"]), f"{prefix}_h_{h['id']}")


@st.dialog("🆘 SOS", width="large")
def sos_dialog() -> None:
    st.markdown("### " + t("Emergency — help is one tap away"))
    dispatch_panel("emergency_dialog", compact=True)
    c1, c2 = cols(2, gap="small")
    with c1:
        if st.button("🆔 " + t("Edit my health profile"), key="emergency_dialog_edit", **stretch(st.button)):
            st.session_state.page = "emergency"
            st.session_state.emergency_tab = 1
            st.rerun()
    with c2:
        if st.button("➡️ " + t("Open the full Emergency page"), key="emergency_dialog_full", type="primary", **stretch(st.button)):
            st.session_state.page = "emergency"
            st.rerun()


# -----------------------------------------------------------------------------
# Full page
# -----------------------------------------------------------------------------
def page() -> None:
    uid = _uid()
    user = db.get_user(uid) or {}
    med = db.get_medical(uid)
    H(f'<div class="page-hero sos"><div><span class="ns-chip chip-dark">🆘 {esc(t("Emergency & Traveler Assistance"))}</span>'
      f'<div class="ns-h1" role="heading" aria-level="1">{esc(t("Help is one tap away"))}</div>'
      f'<p class="ns-lead">{esc(t("Your live location and health profile, official Saudi numbers, a show-card in Arabic and your language, and clear steps for hard moments."))}</p></div></div>')
    H(f'<div class="big911"><a class="num" href="tel:911">911</a><div><div class="t">{esc(t("Unified emergency number — police, ambulance, civil defense"))}</div>'
      f'<div class="d">{esc(t("911 covers the Makkah, Madinah, Riyadh and Eastern Province regions. Keep the direct numbers below ready everywhere — especially in Taif’s highlands, AlUla and NEOM."))}</div></div></div>')
    def iso(text: str) -> str:  # keep phone numbers left-to-right inside Arabic, Urdu and Persian text
        return re.sub(r"(\+?\d[\d ]{5,}\d)", r'<span class="ltr">\1</span>', esc(text))

    cards = "".join(f'<a class="dnum{" wide" if len(n) > 4 else ""}" href="tel:{n}"><span class="n">{n}</span><span class="l">{esc(t(lbl))}</span>'
                    f'<span class="x">{iso(t(x))}</span></a>' for n, lbl, x in C.EMERGENCY_NUMBERS)
    H(f'<div class="dir">{cards}</div>')

    tab_names = ["🚑 " + t("Send an alert"), "🆔 " + t("Health profile"), "🗣️ " + t("Show-card"), "🧭 " + t("What to do")]
    default = tab_names[int(st.session_state.pop("emergency_tab", 0) or 0)]
    t1, t2, t3, t4 = st.tabs(tab_names, default=default)
    with t1:
        dispatch_panel("emergency_page")
    with t2:
        a, b = cols([1, 1.25], gap="large")
        with a:
            H(id_card_html(user, med))
        with b:
            medical_form("emergency_page")
    with t3:
        choice = st.radio(t("Sentence"), [en for en, _ar in C.SOS_LINES], format_func=t, key="emergency_sentence", label_visibility="collapsed")
        en, ar = next(x for x in C.SOS_LINES if x[0] == choice)
        target = st.selectbox(t("Also show it in"), ["(mine)", "en", "ur", "id", "ms", "tr", "bn", "fa", "hi", "fr", "es", "de", "ru", "zh", "ja", "ko"],
                              format_func=lambda c: t("My language") if c == "(mine)" else c.upper(), key="emergency_showcard_language")
        code = lang() if target == "(mine)" else target
        mine = t_in(code, en)
        who = ""
        if user.get("full_name") or med.get("contact_phone"):
            who = (f'<span class="who">{esc(user.get("full_name") or "")}' + (f' · {esc(t("Camp"))} {esc(med["camp"])}' if med.get("camp") else "")
                   + (f' · <span class="ltr">{esc(med["contact_phone"])}</span>' if med.get("contact_phone") else "") + "</span>")
        H(f'<div class="showcard"><span class="ar" dir="rtl">{esc(ar)}</span>' + ("" if code == "ar" else f'<span class="en">{esc(mine)}</span>') + f"{who}</div>")
        s1, s2 = cols(2, gap="small")
        with s1:
            speak(ar, "ar", key="emergency_speak_ar")
        with s2:
            if code != "ar":
                speak(mine, code, key="emergency_speak_mine")
    with t4:
        h1, h2, h3 = cols(3, gap="medium")
        with h1:
            H(f"""<div class="help-card"><div class="h">👧 {esc(t('Lost child at the Two Holy Mosques'))}</div><ol>
              <li>{esc(t('Stay where you are and tell the nearest guard or usher at once.'))}</li>
              <li>{esc(t('Go to the lost-children / guest-care point — staff register and reunite children.'))}</li>
              <li>{esc(t('Call 911 (or 999) with a description and where you last saw them.'))}</li>
              <li>{esc(t('Before you go in: put a wristband with your phone number on every child.'))}</li></ol></div>""")
        with h2:
            H(f"""<div class="help-card"><div class="h">🛂 {esc(t('Lost passport'))}</div><ol>
              <li>{esc(t('Report it at the nearest police station and get a written police report.'))}</li>
              <li>{esc(t('Contact your consulate in Jeddah (or embassy in Riyadh) for an emergency travel document.'))}</li>
              <li>{esc(t('Visit Passports (Jawazat, 992) to update your visa record.'))}</li>
              <li>{esc(t('Keep photos of your passport and visa on your phone.'))}</li></ol></div>""")
        with h3:
            H(f"""<div class="help-card"><div class="h">🏥 {esc(t('Health during Hajj and Umrah'))}</div><ul>
              <li>{esc(t('Field hospitals and clinics run in Mina, Arafat and around the Grand Mosque in season; emergency clinics also work inside the two Holy Mosques.'))}</li>
              <li>{esc(t('Heat stress: shade, water and cool cloths — call 997 if someone is confused or stops sweating.'))}</li>
              <li>{esc(t('Looking for a hospitalised relative? Call 937 (24h) or 1966.'))}</li></ul></div>""")
        g = st.session_state.get("gps")
        q1, q2 = cols(2, gap="small")
        with q1:
            with box("emergency_near_hospitals__soft"):
                link("🏥 " + t("Hospitals near me") + " ↗", f"https://www.google.com/maps/search/hospital/@{g['lat']:.5f},{g['lon']:.5f},15z" if g
                     else maps_search(f"hospital {st.session_state.get('active_city', 'Madinah')} Saudi Arabia"), "emergency_near_hospitals")
        with q2:
            with box("emergency_near_police__soft"):
                link("🚓 " + t("Police near me") + " ↗", f"https://www.google.com/maps/search/police/@{g['lat']:.5f},{g['lon']:.5f},15z" if g
                     else maps_search(f"police station {st.session_state.get('active_city', 'Madinah')} Saudi Arabia"), "emergency_near_police")
