"""
ai_engine.py — the Al-Rafeeq assistant.

- answer(): Google Gemini (google-genai SDK) when GEMINI_API_KEY is set, with the traveler's trip, city, points,
  language and (only if they allow it) health profile in the instructions. Falls back to a built-in offline guide.
- Voice: answer_audio() sends a recorded question to Gemini, which writes what was said and answers it.
- Actions: the assistant can change the trip ("add Elephant Rock", "5 days in Madinah for nature and history",
  "budget 4000", "remove Mount Uhud"). Gemini returns them in an <<ACTIONS>> block; the offline guide detects them itself.
- translate(): any text to any of the 16 languages (Gemini), with built-in phrases offline.
- Every question is logged (without health data) so popular topics can improve the guide over time.
"""
from __future__ import annotations

import json
import os
import re

import streamlit as st

import content as C
import database as db
from i18n import ENGLISH_NAME, catalog, lang, t, t_in

AI_MODELS = ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"]


def _secret(name: str) -> str:
    try:
        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:
        pass
    return os.environ.get(name, "")


def settings() -> tuple[str, str]:
    key = _secret("GEMINI_API_KEY") or _secret("GOOGLE_API_KEY")
    model = _secret("RAFEEQ_GEMINI_MODEL") or st.session_state.get("_ai_model_ok") or AI_MODELS[0]
    return key, model


@st.cache_resource(show_spinner=False)
def _client(api_key: str):
    from google import genai
    from google.genai import types

    return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=45000))


def _generate(contents, system: str, max_tokens: int = 4096) -> tuple[str | None, str]:
    key, model = settings()
    if not key:
        return None, "no key"
    try:
        from google.genai import types
    except Exception:
        return None, "google-genai not installed"
    config = types.GenerateContentConfig(system_instruction=system, temperature=0.4, max_output_tokens=max_tokens)
    status = "AI unavailable"
    for name in [model] + [m for m in AI_MODELS if m != model]:
        try:
            resp = _client(key).models.generate_content(model=name, contents=contents, config=config)
            text = (getattr(resp, "text", None) or "").strip()
            if text:
                st.session_state._ai_model_ok = name
                return text, "online"
            status = "empty answer"
        except Exception as exc:
            status = f"AI unavailable ({type(exc).__name__})"
            if "API key" in str(exc) or "PERMISSION_DENIED" in str(exc):
                break
    return None, status


# -----------------------------------------------------------------------------
# Context for the model
# -----------------------------------------------------------------------------
def context(user: dict, med: dict | None, gps_city: str | None, page: str) -> str:
    info = db.tier_for(int(user.get("points") or 0))
    lines = [f"Traveler: {user.get('full_name') or 'guest'}; language: {ENGLISH_NAME.get(lang(), 'English')}; page: {page}",
             f"Points: {user.get('points', 0)} ({info['name']}, {info['discount']}% off estimates)"]
    if gps_city:
        lines.append(f"GPS says the traveler is near: {gps_city}")
    for trip in db.trips(user["id"])[:4]:
        if trip["status"] not in ("active", "paused"):
            continue
        stops = trip["stops"]
        done = sum(1 for s in stops if s.get("done"))
        nxt = next((s for s in stops if not s.get("done")), None)
        lines.append(f"{trip['status'].title()} {trip['mode']} trip '{trip['title']}': {trip['days']} days, {trip['travelers']} traveler(s), "
                     f"budget SAR {trip['budget']}, {done}/{len(stops)} stops done"
                     + (f", next: {nxt['name']} ({nxt['city']}, day {nxt['day']} {nxt['time']})" if nxt else ""))
        lines.append("  Stops: " + "; ".join(f"D{s['day']} {s['time']} {s['name']}" for s in stops[:24]))
    if med and user.get("share_health_ai"):
        cond = ", ".join(med.get("conditions") or []) or "none declared"
        lines.append(f"Health profile shared by the traveler: conditions {cond}; blood type {med.get('blood_type')}; "
                     f"allergies {med.get('allergies') or 'none'}")
    return "\n".join(lines)


def system_prompt(ctx: str) -> str:
    places = "; ".join(f"{p['name']} ({p['city']})" for p in C.PLACES if p["kind"] == "landmark")
    hotels = "; ".join(f"{h['name']} ({h['city']}, {h['tier']}, ~SAR {h['price']})" for h in C.HOTELS)
    nums = "; ".join(f"{n} {label}" for n, label, _ in C.EMERGENCY_NUMBERS)
    return f"""You are Al-Rafeeq (الرفيق), the friendly travel companion inside a Saudi travel app for tourism, Umrah, Hajj and business.
Always answer in {ENGLISH_NAME.get(lang(), 'English')} unless the traveler writes in another language — then use theirs.
Be warm, brief and practical: short paragraphs or bullets. Use the traveler context so answers fit their exact plan.

TRAVELER CONTEXT
{ctx}

FACTS
- Emergency numbers: {nums}. For any emergency lead with 911 (Makkah, Madinah, Riyadh, Eastern Province) or 997 (ambulance everywhere).
- Umrah permits and Al-Rawdah visits are booked in the official Nusuk app (nusuk.sa). Haramain High-Speed Railway: Makkah, Jeddah,
  KAIA airport, KAEC, Madinah; Madinah–Makkah about 2h15–2h45; the train does not stop at the Miqat (wear Ihram before boarding).
- SAR East Train: Riyadh – Hofuf – Dammam. Mashaaer Metro runs only in Hajj season.
- Places in the app: {places}.
- Hotels in the app: {hotels}.
- Points: 50 per review (+25 for 40+ characters), 20 daily check-in, 30 for saving a trip, 10 per completed stop, 50 for finishing a trip.
  Tiers: Explorer 0%, Silver Rafeeq (100+) 10%, Gold Rafeeq (200+) 20% off estimates.

HEALTH
- You may give general travel-health preparation tips (water, shade, rest, carry your medicines and doctor's note, tell your group leader).
- Never diagnose, never suggest medicines or doses, never change treatment. For symptoms say: call 997 / 911, or 937 for medical advice.

ACTIONS
If the traveler asks to change their trip, do it by ending your reply with one line exactly like:
<<ACTIONS>>[{{"type":"plan_trip","city":"Madinah","days":5,"interests":["Nature","History"],"budget":5000}}]
Allowed types: plan_trip (city, days, interests, budget, mode "tourism"/"business"), add_stop (place), remove_stop (place),
set_budget (budget), open_page (page: tourism, umrah, hajj, business, journey, community, emergency).
Use place names exactly as in the list above. Only add actions the traveler asked for."""


# -----------------------------------------------------------------------------
# Offline guide
# -----------------------------------------------------------------------------
def _has(q: str, *words: str) -> bool:
    return any(w in q for w in words)


def _names(p: dict) -> list[str]:
    """English name, its Arabic translation and every other translation, lower-cased."""
    out = [p["name"].lower()]
    for code in ("ar", "ur", "id", "ms", "tr", "fr"):
        tr = catalog(code).get(p["name"])
        if tr:
            out.append(tr.lower())
    short = re.sub(r"\s*\(.*?\)", "", p["name"]).lower()
    if short not in out:
        out.append(short)
    return out


def find_place(text: str) -> dict | None:
    q = text.lower()
    best, best_len = None, 0
    for p in C.PLACES + db.custom_places():
        if p.get("kind") not in ("landmark", None):
            continue
        for n in _names(p):
            if len(n) >= 4 and n in q and len(n) > best_len:
                best, best_len = p, len(n)
    return best


def find_city(text: str) -> str | None:
    q = text.lower()
    for c, info in C.CITIES.items():
        names = [c.lower(), info["ar"]] + [(catalog(code).get(c) or "").lower() for code in ("ur", "id", "tr", "fr", "ms")]
        if any(n and n in q for n in names):
            return c
    if "medina" in q or "madina" in q:
        return "Madinah"
    if "mecca" in q or "makka" in q:
        return "Makkah"
    return None


_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def detect_actions(question: str) -> tuple[list[dict], str]:
    question = question.translate(_DIGITS)
    q = question.lower()
    city = find_city(question)
    days = re.search(r"(\d{1,2})\s*(days?|nights?|أيام|يوم|ايام|ليال|hari|gün|jours?|días?|tage?|дн|দিন|दिन|天|日|일|روز)", q)
    budget = re.search(r"(?:budget|ميزاني|ميزانيه|anggaran|bütçe|presupuesto|бюджет|预算|予算|예산|بجٹ|بودجه)\D{0,15}(\d[\d,\.]{2,})", q)
    interests = [i for i in C.INTERESTS if i.lower() in q or (catalog("ar").get(i) or "@@") in question]
    if days and city:
        act = {"type": "plan_trip", "city": city, "days": int(days.group(1)), "interests": interests or ["Spiritual", "History", "Heritage"]}
        if budget:
            act["budget"] = int(re.sub(r"[^\d]", "", budget.group(1)))
        return [act], "plan_trip"
    if _has(q, "add ", "أضف", "اضف", "ضيف", "tambah", "ekle", "ajoute", "añade", "hinzu") and find_place(question):
        return [{"type": "add_stop", "place": find_place(question)["name"]}], "add_stop"
    if _has(q, "remove", "delete", "احذف", "شيل", "hapus", "kaldır", "supprime", "quita", "entfern") and find_place(question):
        return [{"type": "remove_stop", "place": find_place(question)["name"]}], "remove_stop"
    if budget:
        return [{"type": "set_budget", "budget": int(re.sub(r"[^\d]", "", budget.group(1)))}], "set_budget"
    return [], ""


def offline_reply(question: str, user: dict) -> tuple[str, str]:
    """Rule-based answers that always work, even without internet or an API key. Returns (answer, intent)."""
    q = question.lower()
    info = db.tier_for(int(user.get("points") or 0))
    city = find_city(question) or st.session_state.get("active_city", "Madinah")
    if _has(q, "emergenc", "ambulance", "911", "997", "help me", "faint", "dizzy", "chest", "طوارئ", "إسعاف", "اسعاف", "دوخة", "دوخه", "ساعدني", "darurat", "acil", "urgence"):
        return (t("🆘 Emergency first: call **911** (Makkah, Madinah, Riyadh, Eastern Province) or **997** for an ambulance anywhere.") + "\n\n" +
                t("Tap the red **SOS** button at the top: it shows your location, your health profile and one-tap call buttons.") + "\n\n" +
                "- 998 · " + t("Civil Defense") + "\n- 999 · " + t("Police") + "\n- 937 · " + t("Ministry of Health · 24h") +
                "\n- 1966 · " + t("Hajj & Umrah care · 24h"), "emergency")
    if _has(q, "anemia", "anaemia", "diabet", "pressure", "asthma", "فقر دم", "سكري", "ضغط", "ربو", "heart", "قلب"):
        return (t("General preparation (not medical advice): carry your medicines and a doctor's note, drink water often, rest in the shade, "
                  "eat regular meals, and tell your group leader about your condition. Fill in your health profile so the SOS card can show it.") +
                "\n\n" + t("Feeling unwell? Call 937 for medical advice, or 997 in an emergency."), "health")
    if (_has(q, "quba", "قباء") and _has(q, "airport", "مطار", "med")):
        return (t("Quba Mosque → Madinah airport: about 20 km, 25–35 min by Uber, Careem, Bolt or taxi (about SAR 45–70). "
                  "There is no single direct bus; the budget way is a taxi to the Prophet's Mosque area, then the Airport Express bus.") +
                "\n\n" + t("Open the map panel in Tourism or Umrah to see the route and compare walk, car and bus."), "route")
    if _has(q, "point", "discount", "reward", "voucher", "نقاط", "خصم", "مكاف", "poin", "puan"):
        nxt = (t("You need {n} more points for {tier}.", n=info["to_next"], tier=t(info["next_name"])) if info["next_name"] else t("You are at the top tier!"))
        return (t("⭐ You have **{p} points** — {tier}, {d}% off trip estimates.", p=user.get("points", 0), tier=t(info["name"]), d=info["discount"]) + " " + nxt +
                "\n\n" + t("Earn points: review a place (+50, +25 for detail), daily check-in (+20), save a trip (+30), finish a stop (+10), finish a trip (+50)."), "points")
    if _has(q, "permit", "rawdah", "nusuk", "تصريح", "روضة", "الروضة", "نسك", "izin"):
        return (t("Umrah permits and Al-Rawdah visits are booked in the official Nusuk app (nusuk.sa). Pick a date and slot, keep the QR code on your phone, "
                  "and follow the live slot rules shown in the app on the day."), "permits")
    if _has(q, "train", "rail", "haramain", "قطار", "kereta", "tren", "zug"):
        return (t("Haramain High-Speed Railway: Makkah, Jeddah, King Abdulaziz Airport, KAEC and Madinah at up to 300 km/h — Madinah to Makkah about 2h15–2h45. "
                  "Wear Ihram before boarding if you go for Umrah. In the east, the SAR East Train links Riyadh, Hofuf and Dammam."), "train")
    if _has(q, "hotel", "stay", "فندق", "فنادق", "otel", "hôtel"):
        hs = C.hotels_in(city)
        if not hs:
            return t("I don't have hotels for {c} yet.", c=t(city)), "hotels"
        return ("🏨 **" + t("Hotels in {c}", c=t(city)) + "**\n\n" + "\n".join(
            f"- **{h['name']}** — {'★' * h['stars']}, {t(h['tier'])}, ~SAR {h['price']}/{t('night')} · {t(h['area'])}" for h in hs), "hotels")
    if _has(q, "etiquette", "business", "meeting", "اجتماع", "أعمال", "اعمال"):
        return ("🤝 " + "\n".join(f"- **{t(e['title'])}** — {t(e['text'])}" for e in C.ETIQUETTE), "etiquette")
    if _has(q, "weather", "pack", "طقس", "شنطة", "cuaca", "hava"):
        return (f"🌤️ **{t(city)}** — {t(C.CITIES[city]['weather'])}\n\n🎒 {t(C.CITIES[city]['pack'])}", "weather")
    if _has(q, "hajj", "arafat", "mina", "حج", "عرفة", "منى", "haji"):
        return ("🤍 " + "\n".join(f"- **{t(s['date'])}** · {t(s['site'])} — {t(s['title'])}" for s in C.HAJJ_STEPS), "hajj")
    if _has(q, "umrah", "tawaf", "sa'i", "عمرة", "طواف", "سعي", "umroh"):
        return ("🕋 " + "\n".join(f"{s['n']}. **{t(s['title'])}** — {t(s['text'])}" for s in C.UMRAH_STEPS), "umrah")
    place = find_place(question)
    if place:
        return (f"📍 **{t(place['name'])}** ({t(place['city'])}) — {t(place['tip'])}\n\n🕒 {t(place['hours'])}" +
                (f" · 🎟️ ~SAR {place['ticket']}" if place.get("ticket") else ""), "place")
    if find_city(question) or _has(q, "visit", "see", "do in", "زيارة", "أزور", "مدينة"):
        c = C.CITIES[city]
        picks = [t(p["name"]) for p in C.places_in(city, "landmark")][:5]
        return (f"{c['emoji']} **{t(city)}** — {t(c['blurb'])}\n\n" + t("Top picks") + ": " + ", ".join(picks) + "\n\n" +
                t("Best time") + ": " + t(c["best_time"]), "city")
    return (t("I can help with cities, hotels, routes (walk, car, bus), permits, Hajj and Umrah steps, etiquette, emergencies and your points. "
              "I can also change your trip — try “5 days in Madinah for history” or “add Elephant Rock”."), "help")


# -----------------------------------------------------------------------------
# Public API
# -----------------------------------------------------------------------------
_ACT = re.compile(r"<<ACTIONS>>\s*(\[.*\])\s*$", re.S)


def _split_actions(text: str) -> tuple[str, list[dict]]:
    m = _ACT.search(text)
    if not m:
        return text, []
    try:
        acts = json.loads(m.group(1))
        acts = [a for a in acts if isinstance(a, dict) and a.get("type")]
    except Exception:
        acts = []
    return text[:m.start()].rstrip(), acts


def _history(messages: list[dict]):
    from google.genai import types

    out = []
    for m in messages[-10:]:
        if m["role"] in ("user", "assistant") and m.get("content") and not m.get("welcome"):
            out.append(types.Content(role="user" if m["role"] == "user" else "model", parts=[types.Part.from_text(text=m["content"])]))
    return out


def answer(question: str, user: dict, med: dict | None, gps_city: str | None, page: str, messages: list[dict]) -> dict:
    """Returns {"text", "actions", "source", "note"}."""
    ctx = context(user, med, gps_city, page)
    key, _ = settings()
    text, status, actions = None, "offline", []
    if key:
        try:
            from google.genai import types

            contents = _history(messages)
            if not contents or contents[-1].role != "user":
                contents.append(types.Content(role="user", parts=[types.Part.from_text(text=question)]))
            text, status = _generate(contents, system_prompt(ctx))
        except Exception as exc:
            text, status = None, f"AI unavailable ({type(exc).__name__})"
    intent = ""
    if text:
        text, actions = _split_actions(text)
        intent = "ai"
    else:
        text, intent = offline_reply(question, user)
        actions, act_intent = detect_actions(question)
        intent = act_intent or intent
    db.log_query(user["id"], lang(), question, intent, "gemini" if status == "online" else "offline")
    note = "" if status == "online" else (t("Answered by Al-Rafeeq's offline guide") + (f" · {status}" if key else ""))
    return {"text": text, "actions": actions, "source": status, "note": note}


def answer_audio(audio_bytes: bytes, mime: str, user: dict, med: dict | None, gps_city: str | None, page: str) -> dict:
    """Voice question → Gemini writes the words and answers. Without a key we cannot transcribe."""
    key, _ = settings()
    if not key:
        return {"transcript": "", "text": t("Voice questions need the AI key (GEMINI_API_KEY). Please type your question instead."),
                "actions": [], "source": "offline", "note": ""}
    try:
        from google.genai import types

        parts = [types.Part.from_bytes(data=audio_bytes, mime_type=mime or "audio/wav"),
                 types.Part.from_text(text="Write the traveler's exact words on the first line as 'TRANSCRIPT: ...', then answer them.")]
        text, status = _generate([types.Content(role="user", parts=parts)], system_prompt(context(user, med, gps_city, page)))
    except Exception as exc:
        text, status = None, type(exc).__name__
    if not text:
        return {"transcript": "", "text": t("Sorry — I could not hear that clearly. Please try again or type."), "actions": [], "source": status, "note": ""}
    transcript = ""
    m = re.match(r"\s*TRANSCRIPT:\s*(.+?)\n", text)
    if m:
        transcript, text = m.group(1).strip(), text[m.end():].strip()
    text, actions = _split_actions(text)
    db.log_query(user["id"], lang(), transcript or "(voice)", "voice", "gemini")
    return {"transcript": transcript, "text": text, "actions": actions, "source": status, "note": ""}


def translate(text: str, target: str) -> tuple[str | None, str]:
    """Translate any text into one of the 16 languages. Returns (translation, source)."""
    text = text.strip()
    if not text:
        return None, ""
    for en, _ar, *_ in C.PHRASES + [(e, a) for e, a in C.SOS_LINES]:
        if text.lower() == en.lower():
            return (t_in(target, en) if target != "ar" else _ar), "phrasebook"
    hit = db.cache_get(f"tr:{target}:{text}", max_age_days=365)
    if hit:
        return hit, "cache"
    out, status = _generate(text, f"Translate the user's text into {ENGLISH_NAME.get(target, target)}. "
                                  "Reply with the translation only — no quotes, no notes. Keep names and numbers.", 1024)
    if out:
        db.cache_set(f"tr:{target}:{text}", out)
        return out, "ai"
    return None, status
