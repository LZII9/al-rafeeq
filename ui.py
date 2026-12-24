"""
ui.py — Al-Rafeeq's look and small shared widgets.

- H(), box(), cols(), button(), link(): safe wrappers around Streamlit (HTML lines are stripped so Markdown never
  turns indentation into code blocks; keyed containers get the CSS class st-key-<key>).
- build_css(lang): warm sand, deep emerald and bronze, with the right font and direction for each of the 16 languages.
- gps(): a real browser-GPS button (Streamlit components v2, no extra package).
- set_cookie(): remembers the visitor's session in the browser.
- speak(): gTTS audio, or the browser's own voice when gTTS is offline or has no voice for the language.
- beep(): a short alarm sound generated in Python.
"""
from __future__ import annotations

import base64
import functools
import html as _html
import inspect
import io
import json
import math
import pathlib
import re
import struct
import wave
from urllib.parse import quote_plus

import streamlit as st

from content import PHOTOS
from i18n import GTTS, SPEECH, is_rtl, lang, t

esc = _html.escape
try:
    APP_DIR = pathlib.Path(__file__).resolve().parent
except NameError:
    APP_DIR = pathlib.Path.cwd()
MEDIA = APP_DIR / "media"


# =============================================================================
# Streamlit wrappers
# =============================================================================
def _accepts(fn, name: str) -> bool:
    try:
        return name in inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False


def stretch(fn) -> dict:
    if _accepts(fn, "width"):
        return {"width": "stretch"}
    if _accepts(fn, "use_container_width"):
        return {"use_container_width": True}
    return {}


def H(markup: str) -> None:
    clean = "\n".join(line.strip() for line in markup.strip().splitlines() if line.strip())
    st.markdown(clean, unsafe_allow_html=True)


def box(key: str, border: bool = False):
    return st.container(key=key, border=border) if border else st.container(key=key)


def cols(spec, gap: str = "medium", align: str | None = None):
    kw = {"gap": gap}
    if align:
        kw["vertical_alignment"] = align
    return st.columns(spec, **kw)


def button(label: str, key: str, *, primary: bool = False, on_click=None, kwargs=None, disabled: bool = False,
           help: str | None = None) -> bool:
    kw = dict(key=key, type="primary" if primary else "secondary", disabled=disabled, **stretch(st.button))
    if on_click is not None:
        kw["on_click"] = on_click
        kw["kwargs"] = kwargs or {}
    if help:
        kw["help"] = help
    return st.button(label, **kw)


def link(label: str, url: str, key: str) -> None:
    st.link_button(label, url, key=key, **stretch(st.link_button))


def maps_search(query: str) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(query)


def maps_point(lat: float, lon: float) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}"


def money(amount: float) -> str:
    return f"SAR {round(amount):,}"


def stars(n: float) -> str:
    full = int(round(n))
    return "★" * full + "☆" * (5 - full)


# =============================================================================
# Photos (bundled copies in media/img are used offline)
# =============================================================================
@functools.lru_cache(maxsize=None)
def _data_uri(path: str, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(pathlib.Path(path).read_bytes()).decode("ascii")


def img_url(key: str) -> str:
    local = MEDIA / "img" / f"{key}.jpg"
    if local.is_file():
        return _data_uri(str(local), "image/jpeg")
    return PHOTOS[key][0]


def credit(key: str) -> str:
    return t("Photo") + ": " + PHOTOS[key][1] + " · Wikimedia Commons"


def photo(key: str, caption: str = "", icon: str = "📍") -> str:
    cap = f'<div class="ph-cap">{icon} {esc(caption)}</div>' if caption else ""
    return (f'<div class="ph" role="img" aria-label="{esc(caption or key)}" title="{esc(credit(key))}">'
            f'<div class="ph-img" style="background-image:url(\'{img_url(key)}\')"></div>{cap}</div>')


def section_head(eyebrow: str, title: str, sub: str = "") -> None:
    sub_html = f'<p class="sec-sub">{esc(sub)}</p>' if sub else ""
    H(f'<div class="sec-head"><div class="ns-eyebrow">{esc(eyebrow)}</div>'
      f'<div class="ns-h2" role="heading" aria-level="2">{esc(title)}</div>{sub_html}</div>')


def page_hero(photo_key: str | None, chip: str, title: str, lead: str, extra: str = "", tone: str = "") -> None:
    bg = (f'<div class="bg" style="background-image:url(\'{img_url(photo_key)}\')"></div>' if photo_key else "")
    title_attr = f' title="{esc(credit(photo_key))}"' if photo_key else ""
    H(f'<div class="page-hero {tone}"{title_attr}>{bg}<div><span class="ns-chip chip-dark">{esc(chip)}</span>{extra}'
      f'<div class="ns-h1" role="heading" aria-level="1">{esc(title)}</div><p class="ns-lead">{esc(lead)}</p></div></div>')


def chips(items) -> str:
    return '<div class="ns-chips">' + "".join(f'<span class="ns-chip">{esc(x)}</span>' for x in items) + "</div>"


def toast_pending() -> None:
    msg = st.session_state.pop("toast", None)
    if msg:
        st.toast(msg)


# =============================================================================
# Browser components (Streamlit components v2 — run in the page, no iframe, no package)
# =============================================================================
_GEO_JS = """
export default function(component) {
  const { data, setStateValue, parentElement } = component;
  let btn = parentElement.querySelector('button.rf-geo');
  if (!btn) { btn = document.createElement('button'); btn.className = 'rf-geo'; parentElement.appendChild(btn); }
  btn.textContent = '📍 ' + data.label;
  btn.onclick = () => {
    if (!navigator.geolocation) { setStateValue('location', {error: 'unsupported', ts: Date.now()}); return; }
    btn.disabled = true; btn.textContent = '⏳ ' + data.busy;
    navigator.geolocation.getCurrentPosition(
      (p) => { btn.disabled = false; btn.textContent = '✅ ' + data.done;
               setStateValue('location', {lat: p.coords.latitude, lon: p.coords.longitude, acc: Math.round(p.coords.accuracy), ts: Date.now()}); },
      (e) => { btn.disabled = false; btn.textContent = '📍 ' + data.label;
               setStateValue('location', {error: (e && e.message) || 'denied', ts: Date.now()}); },
      {enableHighAccuracy: true, timeout: 15000, maximumAge: 60000});
  };
}
"""
_GEO_CSS = """
button.rf-geo{width:100%; min-height:44px; border-radius:14px; border:1px solid #cfe9dd; cursor:pointer; font-weight:800; font-size:15px;
  background:linear-gradient(135deg,#14855f,#0f6b4f); color:#fff; box-shadow:0 12px 24px -14px rgba(15,107,79,.95); font-family:inherit;}
button.rf-geo:hover{filter:brightness(1.07);} button.rf-geo:disabled{opacity:.7; cursor:wait;}
"""
_COOKIE_JS = """
export default function(component) {
  const { data } = component;
  if (data && data.name) {
    document.cookie = data.name + '=' + encodeURIComponent(data.value || '') + '; Max-Age=' + data.maxAge + '; Path=/; SameSite=Lax';
  }
}
"""
_SPEAK_JS = """
export default function(component) {
  const { data, parentElement } = component;
  let b = parentElement.querySelector('button.rf-say');
  if (!b) { b = document.createElement('button'); b.className = 'rf-say'; parentElement.appendChild(b); }
  b.textContent = '🔊 ' + data.label;
  const ok = 'speechSynthesis' in window;
  b.disabled = !ok;
  b.onclick = () => {
    const u = new SpeechSynthesisUtterance(data.text); u.lang = data.code; u.rate = 0.92;
    const voices = speechSynthesis.getVoices();
    const v = voices.find(x => x.lang && x.lang.toLowerCase().startsWith(data.code.slice(0, 2).toLowerCase()));
    if (v) u.voice = v;
    speechSynthesis.cancel(); speechSynthesis.speak(u);
  };
}
"""
_SPEAK_CSS = """
button.rf-say{width:100%; min-height:40px; border-radius:999px; border:1px solid #efe3cb; background:#faf6ee; color:#8c6c37;
  font-weight:800; cursor:pointer; font-family:inherit;} button.rf-say:disabled{opacity:.5;}
"""


@functools.lru_cache(maxsize=1)
def _components():
    try:
        import streamlit.components.v2 as v2

        return {
            "geo": v2.component("alrafeeq_geo", js=_GEO_JS, css=_GEO_CSS),
            "cookie": v2.component("alrafeeq_cookie", js=_COOKIE_JS),
            "speak": v2.component("alrafeeq_speak", js=_SPEAK_JS, css=_SPEAK_CSS),
        }
    except Exception:
        return {}


def _noop():
    return None


def iframe(src: str, height: int) -> None:
    """st.iframe on new Streamlit; components.v1 on older versions (URL → iframe, HTML → html)."""
    if hasattr(st, "iframe"):
        st.iframe(src, height=height)
        return
    import streamlit.components.v1 as v1

    if src.startswith("http"):
        v1.iframe(src, height=height)
    else:
        v1.html(src, height=height)


def _set_manual_location(key: str) -> None:
    """Fallback when GPS is blocked or unavailable: use the chosen city (or typed coordinates)."""
    from content import CITIES

    ss = st.session_state
    lat, lon = ss.get(f"{key}_manual_lat"), ss.get(f"{key}_manual_lon")
    if lat and lon:
        ss.gps = {"lat": float(lat), "lon": float(lon), "acc": 50, "ts": "manual-coords", "manual": True}
        return
    city = ss.get(f"{key}_manual_city") or "Madinah"
    ss.gps = {"lat": CITIES[city]["lat"], "lon": CITIES[city]["lon"], "acc": 3000, "ts": f"manual-{city}", "manual": True}


def manual_location(key: str) -> None:
    from content import CITIES

    with st.expander("✍️ " + t("No GPS? Set my location by hand")):
        st.selectbox(t("City"), list(CITIES), key=f"{key}_manual_city", format_func=t)
        c1, c2 = st.columns(2)
        with c1:
            st.number_input(t("Latitude (optional)"), value=None, format="%.5f", key=f"{key}_manual_lat")
        with c2:
            st.number_input(t("Longitude (optional)"), value=None, format="%.5f", key=f"{key}_manual_lon")
        st.button(t("Use this location"), key=f"{key}_manual_set", on_click=_set_manual_location, args=(key,))


def gps(key: str) -> dict | None:
    """'Use my location' (real browser GPS through components v2) plus a manual fallback. Result saved in st.session_state.gps."""
    comp = _components().get("geo")
    loc = None
    if comp is not None:
        try:
            res = comp(key=key, data={"label": t("Use my location"), "busy": t("Finding you…"), "done": t("Location found")},
                       on_location_change=_noop)
            loc = getattr(res, "location", None)
        except Exception:
            loc = None
    else:
        st.caption("📍 " + t("Automatic location needs Streamlit 1.51 or newer — set your place by hand below."))
    if isinstance(loc, dict):
        if loc.get("lat") is not None:
            if loc.get("ts") != (st.session_state.get("gps") or {}).get("ts"):
                st.session_state.gps = {"lat": float(loc["lat"]), "lon": float(loc["lon"]), "acc": int(loc.get("acc") or 0), "ts": loc.get("ts")}
        elif loc.get("error"):
            st.caption("⚠️ " + t("Location is blocked or unavailable. Allow location in your browser, or pick your place from the list."))
    manual_location(key)
    return st.session_state.get("gps")


def set_cookie(name: str, value: str, max_age: int = 180 * 86400) -> None:
    """Remember the visitor in this browser (components v2; components v1 iframe script on older Streamlit)."""
    comp = _components().get("cookie")
    try:
        with box("app_cookiejar"):
            if comp is not None:
                comp(key=f"app_cookie_{name}_{value[:6]}", data={"name": name, "value": value, "maxAge": max_age})
            else:
                import streamlit.components.v1 as v1

                v1.html(f"<script>window.parent.document.cookie = {json.dumps(name + '=' + value)} + "
                        f"'; Max-Age={int(max_age)}; Path=/; SameSite=Lax';</script>", height=0)
    except Exception:
        pass


@st.cache_data(show_spinner=False, max_entries=256)
def tts_bytes(text: str, code: str) -> bytes | None:
    gcode = GTTS.get(code)
    if not gcode or not text.strip():
        return None
    try:
        from gtts import gTTS

        buf = io.BytesIO()
        gTTS(text=text[:900], lang=gcode).write_to_fp(buf)
        return buf.getvalue() or None
    except Exception:
        return None


def speak(text: str, code: str | None = None, key: str = "say") -> None:
    """Play text aloud: gTTS MP3 when online, otherwise the browser's built-in voice."""
    code = code or lang()
    data = tts_bytes(text, code)
    if data:
        st.audio(data, format="audio/mpeg")
        return
    comp = _components().get("speak")
    voice = {"text": text, "code": SPEECH.get(code, "en-US"), "label": t("Listen")}
    try:
        if comp is not None:
            comp(key=key, data=voice)
        else:  # older Streamlit: the same browser voice inside a small iframe
            import streamlit.components.v1 as v1

            v1.html(f"""<button id="b" style="width:100%;min-height:40px;border-radius:999px;border:1px solid #efe3cb;background:#faf6ee;
                color:#8c6c37;font-weight:800;cursor:pointer">🔊 {esc(voice['label'])}</button><script>
                document.getElementById('b').onclick = () => {{ const u = new SpeechSynthesisUtterance({json.dumps(text)});
                u.lang = {json.dumps(voice['code'])}; speechSynthesis.cancel(); speechSynthesis.speak(u); }};</script>""", height=52)
        return
    except Exception:
        pass
    st.caption("🔇 " + t("Audio is not available here."))


@functools.lru_cache(maxsize=1)
def beep() -> bytes:
    """Three soft alarm tones as a WAV file (made in Python, no asset needed)."""
    rate, out = 16000, io.BytesIO()
    frames = bytearray()
    for freq in (880, 0, 988, 0, 1175):
        for i in range(int(rate * (0.22 if freq else 0.08))):
            v = 0 if not freq else int(9000 * math.sin(2 * math.pi * freq * i / rate) * min(1, i / 400, (rate * 0.22 - i) / 400))
            frames += struct.pack("<h", v)
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return out.getvalue()


def scroll_top(nonce: int) -> None:
    if not nonce:
        return
    script = f"""<script>/* {nonce} */
      const d = window.parent.document;
      for (const s of ['[data-testid="stMain"]', 'section.main', '[data-testid="stAppViewContainer"]']) {{
        const el = d.querySelector(s); if (el && el.scrollTo) el.scrollTo({{top: 0, behavior: 'smooth'}});
      }}
      window.parent.scrollTo({{top: 0, behavior: 'smooth'}});
    </script>"""
    try:
        with box("app_scrollfix"):
            iframe(script, 1)
    except Exception:
        pass


# =============================================================================
# Style
# =============================================================================
_PATTERN = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='64' height='64' viewBox='0 0 64 64'%3E"
            "%3Cg fill='none' stroke='%23{c}' stroke-opacity='{o}' stroke-width='1'%3E%3Crect x='18' y='18' width='28' height='28'/%3E"
            "%3Crect x='18' y='18' width='28' height='28' transform='rotate(45 32 32)'/%3E%3Ccircle cx='32' cy='32' r='6'/%3E%3C/g%3E%3C/svg%3E")

_SCRIPT_FONT = {  # extra Google font per language script (loaded only for that language)
    "ar": "", "ur": "family=Noto+Naskh+Arabic:wght@400;600;700&", "fa": "family=Vazirmatn:wght@400;600;800&",
    "bn": "family=Noto+Sans+Bengali:wght@400;600;800&", "hi": "family=Noto+Sans+Devanagari:wght@400;600;800&",
    "ru": "family=Noto+Sans:wght@400;600;800&", "zh": "family=Noto+Sans+SC:wght@400;600;800&",
    "ja": "family=Noto+Sans+JP:wght@400;600;800&", "ko": "family=Noto+Sans+KR:wght@400;600;800&",
}
_FONT_STACK = {
    "ar": '"IBM Plex Sans Arabic", "Plus Jakarta Sans", Tahoma, sans-serif',
    "ur": '"Noto Naskh Arabic", "IBM Plex Sans Arabic", Tahoma, sans-serif',
    "fa": '"Vazirmatn", "IBM Plex Sans Arabic", Tahoma, sans-serif',
    "bn": '"Plus Jakarta Sans", "Noto Sans Bengali", sans-serif',
    "hi": '"Plus Jakarta Sans", "Noto Sans Devanagari", sans-serif',
    "ru": '"Noto Sans", "Plus Jakarta Sans", sans-serif',
    "zh": '"Plus Jakarta Sans", "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif',
    "ja": '"Plus Jakarta Sans", "Noto Sans JP", "Hiragino Sans", "Yu Gothic", sans-serif',
    "ko": '"Plus Jakarta Sans", "Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif',
}
_DEFAULT_FONT = '"Plus Jakarta Sans", "IBM Plex Sans Arabic", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'
_NO_SPACING = {"ar", "ur", "fa", "bn", "hi", "zh", "ja", "ko"}

_CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Reem+Kufi:wght@500;600;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap');
__EXTRAFONT__
:root{
  --gold:#b5945b; --gold-d:#8c6c37; --gold-l:#efe3cb; --gold-ll:#faf6ee; --gold-glow:#d4b67f;
  --green:#0f6b4f; --green-2:#14855f; --green-l:#e7f4ee; --ink:#0f172a; --ink-2:#1e293b; --slate:#475569; --muted:#5b6576;
  --line:#ebe4d6; --bg:#f7f5f0; --card:#fff; --rose:#be123c; --rose-l:#fff1f2;
  --shadow-sm:0 1px 2px rgba(15,23,42,.05), 0 6px 18px -10px rgba(15,23,42,.18);
  --shadow-md:0 2px 6px rgba(15,23,42,.04), 0 22px 44px -24px rgba(15,23,42,.32);
  --font:__FONT__; --ls:__LS__; --to-end:__TOEND__; --dirx:__DIRX__;
  --ease:cubic-bezier(.2,.8,.2,1); --spring:cubic-bezier(.34,1.56,.64,1);
}
html, body, .stApp{font-family:var(--font);}
.stApp{color:var(--ink); background:radial-gradient(1100px 520px at 105% -8%, rgba(181,148,91,.16), transparent 62%),
  radial-gradient(900px 480px at -12% 6%, rgba(15,107,79,.09), transparent 60%), var(--bg);}
.stApp p, .stApp li, .stApp label, .stApp button, .stApp summary, .stApp a, .stApp input, .stApp textarea,
.stApp [data-testid="stMarkdownContainer"]{font-family:var(--font);}
[data-testid="stAppViewContainer"]{direction:__DIR__;}
.stMarkdown, [data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"]{text-align:start;}
__WORDBREAK__
header[data-testid="stHeader"], [data-testid="stDecoration"], #MainMenu, footer, [data-testid="stToolbar"]{display:none !important;}
[data-testid="stMainBlockContainer"], .block-container{max-width:1240px; padding:1rem 1.5rem 3.5rem !important;}
[data-testid="stHeadingWithActionElements"] a, [data-testid="stHeaderActionElements"]{display:none !important;}
.stApp a{color:inherit;} ::selection{background:rgba(181,148,91,.28);}
.ar{font-family:"IBM Plex Sans Arabic", var(--font); direction:rtl; unicode-bidi:isolate;}
.ltr{direction:ltr; unicode-bidi:isolate; white-space:nowrap;}
@keyframes rise{from{opacity:0; transform:translateY(10px);} to{opacity:1; transform:none;}}
.st-key-app_pagebody{animation:rise .45s var(--ease) both;}
.st-key-app_cookiejar, .st-key-app_scrollfix{position:absolute !important; width:1px; height:0 !important; overflow:hidden; opacity:0; pointer-events:none;}

/* right-to-left polish for Arabic, Urdu and Persian (direction is set on the app container above) */
__RTLROOT__ input, __RTLROOT__ textarea, __RTLROOT__ [data-baseweb="select"] > div{direction:rtl; text-align:right;}
__RTLROOT__ [data-testid="stTabs"] [role="tablist"]{direction:rtl;}
__RTLROOT__ [data-testid="stMetric"], __RTLROOT__ [data-testid="stExpander"] summary, __RTLROOT__ [data-testid="stAlert"]{direction:rtl; text-align:right;}
__RTLROOT__ [data-testid="stNumberInput"] input{direction:ltr; text-align:right;}
__RTLROOT__ [data-testid="stChatInput"] textarea{direction:rtl;}
__RTLROOT__ .ltr, __RTLROOT__ code{direction:ltr; unicode-bidi:isolate;}

/* typography */
.ns-eyebrow{display:inline-flex; align-items:center; gap:.55rem; font-size:.76rem; font-weight:800; letter-spacing:var(--ls); text-transform:uppercase; color:var(--gold-d);}
.ns-eyebrow::before{content:""; width:24px; height:2px; border-radius:2px; background:linear-gradient(var(--to-end), var(--gold), transparent);}
.ns-h1{font-size:clamp(1.9rem,3.2vw,2.9rem); line-height:1.18; font-weight:800; color:var(--ink); margin:.6rem 0 .7rem;}
.ns-h2{font-size:clamp(1.4rem,2.1vw,1.95rem); line-height:1.25; font-weight:800; color:var(--ink); margin:.4rem 0 .5rem;}
.ns-lead{font-size:1.04rem; line-height:1.78; color:var(--slate); margin:0 0 .9rem;}
.sec-head{margin:2rem 0 .9rem;} .sec-sub{color:var(--muted); font-size:.98rem; line-height:1.7; margin:0; max-width:760px;}
.ns-chips{display:flex; flex-wrap:wrap; gap:.45rem; margin:.3rem 0 .9rem;}
.ns-chip{display:inline-flex; align-items:center; gap:.4rem; padding:.34rem .78rem; border-radius:999px; font-size:.8rem; font-weight:700;
  background:var(--gold-ll); color:var(--gold-d); border:1px solid var(--gold-l); white-space:nowrap;}
.chip-green{background:var(--green-l); color:var(--green); border-color:#cfe9dd;}
.chip-dark{background:rgba(255,255,255,.13); color:#f3ead8; border-color:rgba(255,255,255,.24); backdrop-filter:blur(6px);}
.chip-rose{background:var(--rose-l); color:var(--rose); border-color:#fecdd3;}

/* top bar */
.st-key-app_topbar{background:rgba(255,255,255,.9); backdrop-filter:saturate(1.4) blur(14px); border:1px solid var(--line); border-radius:24px;
  padding:10px 16px 8px !important; box-shadow:var(--shadow-sm); gap:.35rem !important;}
.st-key-app_brandrow{padding-inline-end:118px;}
.brand{display:flex; align-items:center; gap:.75rem; min-height:50px;}
.brand .emblem{width:48px; height:48px; flex:none; filter:drop-shadow(0 6px 12px rgba(181,148,91,.38)); transition:transform 1s var(--ease);}
.brand:hover .emblem{transform:rotate(90deg);}
.brand-words{display:flex; flex-direction:column; line-height:1;}
.brand-ar{font-family:"Reem Kufi","IBM Plex Sans Arabic",serif; font-size:1.75rem; font-weight:700; color:var(--gold); direction:rtl;}
.brand-en{font-family:"Plus Jakarta Sans",sans-serif; font-size:.82rem; font-weight:800; color:var(--gold); letter-spacing:.2em; margin-top:.2rem; direction:ltr;}
.brand-tag{padding:.26rem .62rem; border-radius:999px; background:var(--green-l); color:var(--green); font-size:.72rem; font-weight:800; border:1px solid #cfe9dd; white-space:nowrap;}
.pill{display:inline-flex; align-items:center; gap:.4rem; padding:.42rem .8rem; border-radius:999px; font-weight:800; font-size:.82rem; white-space:nowrap;
  background:linear-gradient(135deg,#fff,var(--gold-ll)); border:1px solid var(--gold-l); color:var(--gold-d);}
.st-key-app_langsel div[data-baseweb="select"] > div{min-height:40px; border-radius:999px !important; background:#fff !important;}
.st-key-app_account_box .stButton button{border-radius:999px !important; min-height:40px;}
.st-key-app_navbar{border-top:1px solid var(--line); padding-top:6px !important;}
.st-key-app_navbar .stButton button{background:transparent !important; border:1px solid transparent !important; box-shadow:none !important;
  color:var(--slate) !important; border-radius:13px !important; min-height:42px; padding:.3rem .35rem !important;}
.st-key-app_navbar .stButton button p{font-size:.86rem !important; font-weight:700 !important; white-space:nowrap;}
.st-key-app_navbar .stButton button:hover{background:var(--gold-ll) !important; color:var(--gold-d) !important; transform:none;}
.st-key-app_navbar .stButton button[kind="primary"]{background:linear-gradient(180deg,#fff,var(--green-l)) !important; border-color:#cfe9dd !important;
  box-shadow:inset 0 -3px 0 var(--gold), 0 8px 18px -12px rgba(15,107,79,.7) !important;}
.st-key-app_navbar .stButton button[kind="primary"] p{color:var(--green) !important;}

/* floating SOS — red, soft rounded, always in the top corner */
.st-key-app_sosfab{position:fixed !important; top:14px; inset-inline-end:16px; z-index:1002; width:auto !important;}
.st-key-app_sosfab .stButton button{background:linear-gradient(135deg,#ef4444,#be123c) !important; color:#fff !important; border:0 !important;
  border-radius:20px !important; min-height:50px; padding:.4rem 1.05rem !important; animation:sosglow 2.2s infinite;
  box-shadow:0 14px 28px -12px rgba(190,18,60,.95), inset 0 1px 0 rgba(255,255,255,.3) !important;}
.st-key-app_sosfab .stButton button p{color:#fff !important; font-weight:800 !important; font-size:.95rem !important; white-space:nowrap;}
.st-key-app_sosfab .stButton button:hover{transform:translateY(-2px) scale(1.03); filter:brightness(1.05);}
@keyframes sosglow{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.55), 0 14px 28px -12px rgba(190,18,60,.95);}
  60%{box-shadow:0 0 0 12px rgba(239,68,68,0), 0 14px 28px -12px rgba(190,18,60,.95);}}

/* buttons */
.stButton button, [data-testid^="stBaseLinkButton"], [data-testid="stFormSubmitButton"] > button{border-radius:14px !important; border:1px solid var(--line) !important;
  background:#fff !important; color:var(--ink-2) !important; box-shadow:0 1px 0 rgba(15,23,42,.04) !important; min-height:44px;
  transition:transform .2s, box-shadow .2s, border-color .2s, background .2s;}
.stButton button p, [data-testid^="stBaseLinkButton"] p{font-weight:700 !important;}
.stButton button:hover, [data-testid^="stBaseLinkButton"]:hover{border-color:var(--gold) !important; color:var(--gold-d) !important; transform:translateY(-1px);
  box-shadow:0 10px 20px -14px rgba(140,108,55,.8) !important;}
.stButton button:disabled{opacity:.55; transform:none !important;}
.stButton button[kind="primary"], [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"], [data-testid="stBaseLinkButton-primary"]{
  background:linear-gradient(135deg,var(--green-2),var(--green)) !important; color:#fff !important; border:0 !important;
  box-shadow:0 12px 24px -14px rgba(15,107,79,.95), inset 0 1px 0 rgba(255,255,255,.22) !important;}
.stButton button[kind="primary"] p, [data-testid="stBaseButton-primaryFormSubmit"] p, [data-testid="stBaseLinkButton-primary"] p{color:#fff !important;}
[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"], [data-testid="stFormSubmitButton"] [data-testid="stBaseButton-primaryFormSubmit"]{
  background:linear-gradient(135deg,var(--green-2),var(--green)) !important; color:#fff !important; border:0 !important;
  box-shadow:0 12px 24px -14px rgba(15,107,79,.95) !important;}
[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] p{color:#fff !important;}
.stButton button[kind="primary"]:hover{filter:brightness(1.07); color:#fff !important;}
[class*="__gold"] .stButton button{background:linear-gradient(135deg,var(--gold-glow),var(--gold-d)) !important; color:#fff !important; border:0 !important; border-radius:999px !important;}
[class*="__gold"] .stButton button p{color:#fff !important;}
[class*="__red"] .stButton button, [class*="__red"] [data-testid^="stBaseLinkButton"]{background:linear-gradient(135deg,#ef4444,#be123c) !important; border:0 !important;}
[class*="__red"] .stButton button p, [class*="__red"] [data-testid^="stBaseLinkButton"] p{color:#fff !important;}
[class*="__soft"] .stButton button, [class*="__soft"] [data-testid^="stBaseLinkButton"]{background:var(--rose-l) !important; border-color:#fecdd3 !important;}
[class*="__soft"] .stButton button p, [class*="__soft"] [data-testid^="stBaseLinkButton"] p{color:#9f1239 !important;}

/* native widgets */
.st-key-app_pagebody [data-testid="stVerticalBlockBorderWrapper"]{background:#fff; border-color:var(--line) !important; border-radius:20px !important; box-shadow:var(--shadow-sm);}
[data-testid="stMetric"]{background:linear-gradient(160deg,#fff,var(--gold-ll)); border:1px solid var(--line); border-radius:18px; padding:12px 16px; box-shadow:var(--shadow-sm);}
[data-testid="stMetricLabel"] p{font-weight:800 !important; color:var(--muted) !important; font-size:.76rem !important; letter-spacing:var(--ls); text-transform:uppercase;}
[data-testid="stMetricValue"]{color:var(--ink) !important; font-weight:800 !important;}
[data-testid="stExpander"] details{background:#fff; border:1px solid var(--line) !important; border-radius:16px !important; box-shadow:var(--shadow-sm);}
[data-testid="stExpander"] summary p{font-weight:700 !important; color:var(--ink) !important;}
[data-testid="stAlert"]{border-radius:16px !important;}
[data-testid="stTabs"] [role="tablist"]{gap:.35rem; border-bottom:1px solid var(--line); flex-wrap:wrap;}
[data-testid="stTabs"] button[role="tab"]{border-radius:12px 12px 0 0; padding:.5rem .9rem;}
[data-testid="stTabs"] button[role="tab"] p{font-weight:800 !important; font-size:.95rem !important;}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"]{background:var(--green-l);}
div[data-baseweb="select"] > div, [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stTextArea"] textarea{border-radius:12px !important;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p{color:var(--muted) !important;}
[data-testid="stChatMessage"]{background:#fff; border:1px solid var(--line); border-radius:18px; padding:.8rem 1rem; box-shadow:var(--shadow-sm);}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"]{unicode-bidi:plaintext;}
hr{border-color:var(--line) !important;}
[data-testid="stDialog"] [role="dialog"]{border-radius:24px !important;}

/* home */
.st-key-app_hero{position:relative; overflow:hidden; border-radius:32px; border:1px solid var(--line); box-shadow:var(--shadow-md);
  background:linear-gradient(135deg,#fff 0%,#fbf7ef 55%,#f2ebdc 100%); padding:clamp(18px,3vw,38px) !important; margin-top:.4rem;}
.st-key-app_hero::before{content:""; position:absolute; inset:0; background-image:url("__PATTERN_GOLD__"); opacity:.9; pointer-events:none;
  mask-image:linear-gradient(var(--to-end), transparent 0%, #000 70%); -webkit-mask-image:linear-gradient(var(--to-end), transparent 0%, #000 70%);}
.st-key-app_hero > div{position:relative; z-index:1;}
.collage{display:grid; grid-template-columns:1.35fr 1fr; grid-template-rows:1fr 1fr; gap:12px; height:410px;}
.ph{position:relative; border-radius:22px; overflow:hidden; isolation:isolate; background:linear-gradient(135deg,#dcc7a3,#8c6c37); box-shadow:var(--shadow-md);
  transition:transform .5s var(--ease);}
.collage .ph:first-child{grid-row:1 / span 2;}
.ph-img{position:absolute; inset:0; background-size:cover; background-position:center; transition:transform 1.4s var(--ease);}
.ph::after{content:""; position:absolute; inset:0; background:linear-gradient(180deg, transparent 55%, rgba(8,12,22,.55)); pointer-events:none;}
.ph:hover{transform:translateY(-6px);} .ph:hover .ph-img{transform:scale(1.06);}
.ph-cap{position:absolute; inset-inline-start:12px; bottom:12px; z-index:2; display:inline-flex; gap:.4rem; align-items:center; padding:.38rem .75rem;
  border-radius:999px; background:rgba(255,255,255,.93); color:var(--ink); font-size:.78rem; font-weight:700;}
.kpis{display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.6rem; margin:1rem 0 .9rem;}
.kpi{background:rgba(255,255,255,.86); border:1px solid var(--line); border-radius:18px; padding:.75rem .85rem; transition:transform .3s var(--spring);}
.kpi:hover{transform:translateY(-3px);}
.kpi b{display:block; font-size:1.35rem; font-weight:800; color:var(--green); line-height:1.15;}
.kpi span{font-size:.75rem; color:var(--muted); font-weight:700; line-height:1.3; display:block; margin-top:.2rem;}
.mode-card{position:relative; height:270px; border-radius:24px; overflow:hidden; isolation:isolate; box-shadow:var(--shadow-md); transition:transform .5s var(--spring), box-shadow .4s;}
.mode-card:hover{transform:translateY(-8px); box-shadow:0 34px 60px -30px rgba(15,23,42,.6);}
.mode-card .ph-img{z-index:-2;} .mode-card:hover .ph-img{transform:scale(1.06);}
.mode-card::after{content:""; position:absolute; inset:0; z-index:-1; background:linear-gradient(180deg, rgba(8,12,22,.05) 10%, rgba(8,12,22,.88));}
.mode-body{position:absolute; inset-inline:0; bottom:0; padding:20px; color:#fff;}
.mode-icon{width:44px; height:44px; border-radius:14px; display:grid; place-items:center; font-size:1.3rem; margin-bottom:.55rem; background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.25);}
.mode-title{font-size:1.3rem; font-weight:800;} .mode-desc{font-size:.86rem; line-height:1.55; color:rgba(255,255,255,.9); margin-top:.2rem;}
.strip{display:flex; gap:12px; overflow-x:auto; padding:4px 2px 12px; scroll-snap-type:x mandatory; scrollbar-width:thin;}
.strip .card{flex:0 0 220px; scroll-snap-align:start; background:#fff; border:1px solid var(--line); border-radius:20px; overflow:hidden; box-shadow:var(--shadow-sm);
  transition:transform .35s var(--spring);}
.strip .card:hover{transform:translateY(-5px);}
.strip .card .im{height:120px; background-size:cover; background-position:center; background-color:#d9c6a5;}
.strip .card .bd{padding:11px 13px 13px;} .strip .card .n{font-weight:800; color:var(--ink); font-size:.96rem; line-height:1.3;}
.strip .card .c{font-size:.78rem; color:var(--gold-d); font-weight:700; margin-top:.15rem;} .strip .card .d{font-size:.8rem; color:var(--slate); line-height:1.5; margin-top:.3rem;}

/* page heroes */
.page-hero{position:relative; overflow:hidden; isolation:isolate; min-height:230px; border-radius:30px; padding:clamp(20px,3vw,40px);
  display:flex; align-items:flex-end; color:#fff; box-shadow:var(--shadow-md); margin:.4rem 0 1.2rem;}
.page-hero .bg{position:absolute; inset:0; z-index:-2; background-size:cover; background-position:center; transform:scale(1.03); transition:transform 6s ease-out;}
.page-hero:hover .bg{transform:scale(1.08);}
.page-hero::before{content:""; position:absolute; inset:0; z-index:-1; background:linear-gradient(var(--to-end), rgba(8,12,22,.88) 0%, rgba(8,12,22,.55) 50%, rgba(8,12,22,.12) 100%);}
.page-hero .ns-h1{color:#fff; max-width:780px;} .page-hero .ns-lead{color:rgba(255,255,255,.9); max-width:720px; margin:0;}
.page-hero.sos{background:linear-gradient(135deg,#e11d48,#7f1d1d);} .page-hero.sos::before{background:url("__PATTERN_LIGHT__");}
.page-hero.green{background:linear-gradient(135deg,#13805c,#0b3d2e);} .page-hero.green::before{background:url("__PATTERN_LIGHT__");}
.page-hero .ns-chip + .ns-chip{margin-inline-start:.4rem;}

/* mode intro + reveal */
.intro-grid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; margin:.4rem 0 1rem;}
.intro{background:#fff; border:1px solid var(--line); border-radius:20px; padding:16px 18px; box-shadow:var(--shadow-sm);}
.intro .i{font-size:1.4rem;} .intro .h{font-weight:800; color:var(--ink); margin:.35rem 0 .25rem;} .intro .d{font-size:.88rem; color:var(--slate); line-height:1.6;}
[class*="__reveal"] .stButton button{min-height:56px; border-radius:18px !important; font-size:1.02rem;}

/* journey banner */
.journey{position:relative; overflow:hidden; border-radius:26px; padding:20px 22px; color:#fff; margin:.2rem 0 1rem;
  background:radial-gradient(520px 200px at 100% 0%, rgba(212,182,127,.4), transparent 60%), linear-gradient(150deg,#13805c,#0b3d2e);
  box-shadow:0 26px 50px -30px rgba(15,107,79,.95);}
.journey::before{content:""; position:absolute; inset:0; background-image:url("__PATTERN_LIGHT__"); opacity:.7;}
.journey > *{position:relative;}
.journey .top{display:flex; justify-content:space-between; gap:1rem; flex-wrap:wrap; align-items:flex-start;}
.journey .k{font-size:.7rem; font-weight:800; letter-spacing:var(--ls); text-transform:uppercase; color:#a7f3d0;}
.journey .now{font-size:1.5rem; font-weight:800; margin:.25rem 0 .2rem; line-height:1.25;}
.journey .sub{color:#d1fae5; font-size:.92rem; line-height:1.6;}
.journey .clock{text-align:end;} .journey .clock b{display:block; font-size:2rem; font-weight:800; line-height:1; direction:ltr;}
.journey .clock span{font-size:.78rem; color:#a7f3d0; font-weight:700;}
.journey .bar{height:9px; border-radius:999px; background:rgba(255,255,255,.18); overflow:hidden; margin:.9rem 0 .5rem;}
.journey .bar i{display:block; height:100%; border-radius:999px; background:linear-gradient(var(--to-end),var(--gold-glow),#fff); width:var(--w);}
.journey .facts{display:flex; flex-wrap:wrap; gap:.45rem;}
.journey .facts span{padding:.3rem .7rem; border-radius:999px; background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.2); font-size:.8rem; font-weight:700;}
.alarm{display:flex; gap:.7rem; align-items:center; padding:.8rem 1rem; border-radius:16px; background:#fff7ed; border:1px solid #fed7aa; color:#9a3412; font-weight:800; margin:.4rem 0;}
.steps{display:grid; gap:8px; margin:.4rem 0;}
.step{display:grid; grid-template-columns:auto 1fr auto; gap:12px; align-items:center; padding:10px 14px; border-radius:16px; background:#fff; border:1px solid var(--line);}
.step .dot{width:28px; height:28px; border-radius:50%; display:grid; place-items:center; font-weight:800; font-size:.8rem; background:var(--gold-ll); color:var(--gold-d); border:1px solid var(--gold-l);}
.step.done{opacity:.6;} .step.done .dot{background:var(--green); color:#fff; border-color:var(--green);}
.step.now{border:2px solid var(--green); box-shadow:0 0 0 4px rgba(15,107,79,.1);} .step.now .dot{background:var(--gold); color:#fff;}
.step .n{font-weight:800; color:var(--ink);} .step .m{font-size:.8rem; color:var(--muted);} .step .tm{font-weight:800; color:var(--green); direction:ltr;}

/* maps */
[class*="__mapframe"]{background:#fff; border:1px solid var(--line); border-radius:22px; padding:8px !important; box-shadow:var(--shadow-md);}
.stats{display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin:.5rem 0 .8rem;}
.stat{background:#fff; border:1px solid var(--line); border-radius:18px; padding:12px 14px; box-shadow:var(--shadow-sm);}
.stat .k{font-size:.7rem; font-weight:800; letter-spacing:var(--ls); text-transform:uppercase; color:var(--muted);}
.stat .v{font-size:1.3rem; font-weight:800; color:var(--ink); margin:.2rem 0 .05rem; line-height:1.2;} .stat .s{font-size:.78rem; color:var(--slate); line-height:1.45;}
.stat.main{background:linear-gradient(150deg,#13805c,#0b4f3b); border:0;} .stat.main .k{color:#a7f3d0;} .stat.main .v{color:#fff;} .stat.main .s{color:#d1fae5;}
.opts{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; margin:.4rem 0 .6rem;}
.opt{background:#fff; border:1px solid var(--line); border-radius:18px; padding:12px 14px; box-shadow:var(--shadow-sm);}
.opt.on{border:2px solid var(--green); box-shadow:0 0 0 4px rgba(15,107,79,.1), var(--shadow-sm);}
.opt .t{font-weight:800; color:var(--ink);} .opt .r{display:flex; justify-content:space-between; gap:.5rem; margin-top:.35rem; font-size:.86rem; color:var(--slate);}
.opt .r b{color:var(--ink);} .opt .n{font-size:.78rem; color:var(--muted); line-height:1.5; margin-top:.35rem;}
.badge{display:inline-block; margin-inline-start:.35rem; padding:.1rem .45rem; border-radius:999px; font-size:.66rem; font-weight:800; vertical-align:2px;}
.badge.fast{background:var(--green-l); color:var(--green);} .badge.cheap{background:var(--gold-ll); color:var(--gold-d); border:1px solid var(--gold-l);}
.hotels{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px;}
.hotel{background:#fff; border:1px solid var(--line); border-radius:16px; padding:12px 14px;}
.hotel .n{font-weight:800; color:var(--ink); line-height:1.35;} .hotel .m{font-size:.8rem; color:var(--muted); line-height:1.5; margin-top:.2rem;}
.hotel .p{font-weight:800; color:var(--green); margin-top:.35rem;}

/* emergency */
.big911{display:grid; grid-template-columns:auto 1fr; gap:1.1rem; align-items:center; padding:20px 22px; border-radius:24px; color:#fff;
  background:radial-gradient(500px 200px at 0% 0%, rgba(255,255,255,.18), transparent 60%), linear-gradient(135deg,#e11d48,#9f1239); box-shadow:0 26px 50px -28px rgba(159,18,57,.9);}
.big911 .num{font-size:3.1rem; font-weight:800; line-height:1; text-decoration:none; color:#fff !important; background:rgba(255,255,255,.14);
  border:1px solid rgba(255,255,255,.3); border-radius:20px; padding:.5rem 1rem; direction:ltr;}
.big911 .t{font-size:1.08rem; font-weight:800;} .big911 .d{font-size:.9rem; line-height:1.6; color:#ffe4e6; margin-top:.2rem;}
.dir{display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin-top:.8rem;}
.dnum{display:flex; flex-direction:column; gap:.15rem; padding:12px 14px; border-radius:18px; background:#fff; border:1px solid var(--line); text-decoration:none !important;
  box-shadow:var(--shadow-sm); transition:transform .25s var(--spring), border-color .2s; min-height:98px;}
.dnum:hover{transform:translateY(-4px); border-color:#fda4af;}
.dnum .n{font-size:1.45rem; font-weight:800; color:var(--rose); line-height:1.1; direction:ltr; text-align:start;} .dnum.wide .n{font-size:1.1rem;}
.dnum .l{font-size:.86rem; font-weight:800; color:var(--ink);} .dnum .x{font-size:.75rem; color:var(--muted); line-height:1.45;}
.dispatch{border-radius:24px; border:2px solid #fecdd3; background:#fff; padding:18px 20px; box-shadow:0 24px 44px -28px rgba(190,18,60,.55);}
.dispatch .h{font-weight:800; color:#9f1239; font-size:1.05rem;} .dispatch .row{display:flex; flex-wrap:wrap; gap:.4rem; margin:.6rem 0;}
.dispatch .row span{padding:.3rem .7rem; border-radius:999px; background:var(--rose-l); color:#9f1239; font-weight:700; font-size:.82rem; border:1px solid #fecdd3;}
.dispatch .ar{font-size:1.25rem; font-weight:800; color:#881337; line-height:1.7; margin-top:.4rem;}
.idcard{position:relative; overflow:hidden; border-radius:22px; padding:18px 20px; color:#fff; min-height:210px;
  background:radial-gradient(400px 180px at 100% 0%, rgba(212,182,127,.35), transparent 60%), linear-gradient(150deg,#0f6b4f,#0b3d2e); box-shadow:0 26px 50px -28px rgba(15,107,79,.9);}
.idcard::before{content:""; position:absolute; inset:0; background-image:url("__PATTERN_LIGHT__"); opacity:.8;} .idcard > *{position:relative;}
.idcard .top{display:flex; justify-content:space-between; align-items:center; gap:1rem;}
.idcard .title{font-size:.7rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:#e9d8b4;}
.idcard .name{font-size:1.5rem; font-weight:800; margin:.5rem 0 .7rem;}
.idcard .grid{display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.55rem 1rem;}
.idcard .f .k{font-size:.66rem; font-weight:800; letter-spacing:.08em; text-transform:uppercase; color:#a7f3d0;} .idcard .f .v{font-size:.96rem; font-weight:700; word-break:break-word;}
.idcard .blood{display:inline-grid; place-items:center; min-width:58px; height:58px; border-radius:16px; background:#fff; color:var(--rose); font-weight:800; font-size:1.25rem;}
.showcard{border-radius:24px; border:3px solid var(--rose); background:#fff; padding:20px; text-align:center; box-shadow:0 26px 50px -30px rgba(190,18,60,.7);}
.showcard .ar{display:block; font-size:clamp(1.5rem,3vw,2.3rem); font-weight:800; color:#881337; line-height:1.5;}
.showcard .en{display:block; font-size:clamp(1.02rem,2vw,1.3rem); font-weight:800; color:var(--ink); margin-top:.5rem; unicode-bidi:plaintext;}
.showcard .who{display:block; margin-top:.8rem; padding-top:.8rem; border-top:1px dashed #fecdd3; color:var(--slate); font-weight:600;}
.help-card{background:#fff; border:1px solid var(--line); border-radius:20px; padding:16px 18px; box-shadow:var(--shadow-sm); height:100%;}
.help-card .h{font-weight:800; color:var(--ink); margin-bottom:.45rem;} .help-card ol, .help-card ul{margin:0; padding-inline-start:1.2rem; color:var(--slate); font-size:.9rem; line-height:1.7;}

/* community and rewards */
.wallet{position:relative; overflow:hidden; border-radius:26px; padding:22px 24px; color:#fff;
  background:radial-gradient(600px 220px at 100% 0%, rgba(212,182,127,.45), transparent 60%), linear-gradient(150deg,#111a2e,#0b1220); box-shadow:0 30px 60px -34px rgba(2,6,23,.9);}
.wallet::before{content:""; position:absolute; inset:0; background-image:url("__PATTERN_LIGHT__");} .wallet > *{position:relative;}
.wallet .k{font-size:.7rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:#e9d8b4;}
.wallet .pts{font-size:3rem; font-weight:800; line-height:1; margin:.35rem 0 .3rem;}
.wallet .tier{display:inline-flex; gap:.4rem; padding:.38rem .8rem; border-radius:999px; font-weight:800; font-size:.86rem; background:linear-gradient(135deg,var(--gold-glow),var(--gold-d));}
.track{height:10px; border-radius:999px; background:rgba(255,255,255,.16); overflow:hidden; margin:.9rem 0 .35rem;}
.track i{display:block; height:100%; border-radius:999px; background:linear-gradient(var(--to-end),var(--gold-glow),#34d399); width:var(--w);}
.ladder{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px;}
.rung{border-radius:18px; padding:14px; background:#fff; border:1px solid var(--line); text-align:center;}
.rung.on{border:2px solid var(--green); box-shadow:0 0 0 4px rgba(15,107,79,.1);} .rung .i{font-size:1.5rem;} .rung .n{font-weight:800; color:var(--ink);}
.rung .p{font-size:1.1rem; font-weight:800; color:var(--green);} .rung .d{font-size:.78rem; color:var(--muted); font-weight:700;}
.review{background:#fff; border:1px solid var(--line); border-radius:18px; padding:12px 16px; box-shadow:var(--shadow-sm); margin-bottom:10px;}
.review .top{display:flex; justify-content:space-between; gap:.6rem; flex-wrap:wrap;} .review .p{font-weight:800; color:var(--ink);}
.review .s{color:#d4a017; letter-spacing:.06em; white-space:nowrap;} .review .pros{color:var(--green); font-weight:700; font-size:.86rem; margin-top:.3rem; unicode-bidi:plaintext;}
.review .c{color:var(--slate); line-height:1.6; margin-top:.25rem; font-size:.92rem; unicode-bidi:plaintext; text-align:start;}
.review .m{font-size:.74rem; color:var(--muted); font-weight:700; margin-top:.3rem;}
.voucher{display:flex; justify-content:space-between; gap:1rem; align-items:center; padding:12px 16px; border-radius:16px; border:2px dashed var(--gold); background:var(--gold-ll); margin-bottom:8px;}
.voucher b{font-family:ui-monospace, monospace; color:var(--gold-d); font-size:1.05rem; direction:ltr;}
.empty{padding:16px; border-radius:16px; border:1px dashed var(--gold-l); background:var(--gold-ll); color:var(--gold-d); font-weight:600; text-align:center;}

/* assistant */
.ctx{display:flex; flex-wrap:wrap; gap:.45rem; margin:.2rem 0 .7rem;}
.mode{display:inline-flex; align-items:center; gap:.45rem; padding:.34rem .78rem; border-radius:999px; font-size:.8rem; font-weight:800;}
.mode.on{background:var(--green-l); color:var(--green); border:1px solid #cfe9dd;} .mode.off{background:var(--gold-ll); color:var(--gold-d); border:1px solid var(--gold-l);}
.mode i{width:8px; height:8px; border-radius:50%; background:currentColor; display:inline-block;}
.st-key-app_quickask .stButton button{border-radius:999px !important; min-height:40px; background:var(--gold-ll) !important; border-color:var(--gold-l) !important;}
.st-key-app_quickask .stButton button p{font-size:.84rem !important; color:var(--gold-d) !important;}

/* gateway */
.gate{text-align:center; padding:.2rem 0 .6rem;}
.gate .emblem{width:70px; height:70px; margin:0 auto; display:block;}
.gate .w{font-size:1.35rem; font-weight:800; color:var(--ink); margin-top:.4rem;} .gate .s{color:var(--slate); line-height:1.6; font-size:.95rem;}

/* footer */
.footer{margin-top:2.6rem; padding:26px 28px; border-radius:28px; color:#cbd5e1; display:grid; grid-template-columns:1.3fr 1fr; gap:1.5rem; align-items:center;
  background:radial-gradient(600px 200px at 0% 0%, rgba(181,148,91,.22), transparent 60%), linear-gradient(160deg,#0b1220,#1e293b);}
.footer .brand-en{color:#e9d8b4;} .footer p{margin:.6rem 0 0; font-size:.86rem; line-height:1.7; color:#cbd5e1;}
.footer small{display:block; color:#94a3b8; font-size:.74rem; line-height:1.6; margin-top:.5rem;}
.f-links{display:flex; flex-wrap:wrap; gap:.45rem; justify-content:flex-end;}
.f-links a{padding:.42rem .8rem; border-radius:999px; border:1px solid rgba(255,255,255,.16); color:#f3ead8 !important; text-decoration:none; font-size:.8rem; font-weight:700;}
.f-links a:hover{background:rgba(255,255,255,.08); border-color:var(--gold-glow);}
.f-links .lbl{width:100%; text-align:end; font-size:.68rem; font-weight:800; letter-spacing:.1em; text-transform:uppercase; color:#94a3b8;}

@media (min-width: 900px){
  .stLayoutWrapper:has(> .st-key-app_topbar), [data-testid="stLayoutWrapper"]:has(> .st-key-app_topbar){position:sticky; top:8px; z-index:999;}
}
@media (max-width: 1100px){ .kpis, .stats{grid-template-columns:repeat(2,minmax(0,1fr));} .dir{grid-template-columns:repeat(3,minmax(0,1fr));} .hotels{grid-template-columns:1fr 1fr;} }
@media (max-width: 760px){
  [data-testid="stMainBlockContainer"], .block-container{padding:.6rem .7rem 2.5rem !important;}
  .st-key-app_brandrow{padding-inline-end:0;} .st-key-app_topbar{padding-top:64px !important;}
  .st-key-app_navbar [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important; overflow-x:auto; gap:.3rem !important; scrollbar-width:none;}
  .st-key-app_navbar [data-testid="stColumn"]{flex:0 0 auto !important; width:auto !important; min-width:auto !important;}
  .collage{height:300px;} .intro-grid, .opts, .hotels, .dir, .ladder{grid-template-columns:1fr;} .big911{grid-template-columns:1fr;}
  .footer{grid-template-columns:1fr;} .f-links{justify-content:flex-start;}
}
@media (prefers-reduced-motion: reduce){ *, *::before, *::after{animation:none !important; transition:none !important;} }
"""


@functools.lru_cache(maxsize=1)
def _bundled_fonts() -> str:
    css_file = MEDIA / "fonts" / "fonts.css"
    if not css_file.is_file():
        return ""

    def inline(match):
        font = MEDIA / "fonts" / match.group(1)
        return _data_uri(str(font), "font/woff2") if font.is_file() else match.group(0)

    return re.sub(r"FONT:([\w.-]+)", inline, css_file.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=20)
def build_css(code: str) -> str:
    rtl = is_rtl(code)
    css = _CSS
    faces = _bundled_fonts()
    if faces:  # bundled Latin + Arabic fonts work offline; other scripts load from Google when online
        css = css.replace(css.strip().splitlines()[0], faces)
    extra = _SCRIPT_FONT.get(code, "")
    css = (css.replace("__EXTRAFONT__", f"@import url('https://fonts.googleapis.com/css2?{extra}display=swap');" if extra else "")
              .replace("__FONT__", _FONT_STACK.get(code, _DEFAULT_FONT))
              .replace("__LS__", "0" if code in _NO_SPACING else ".12em")
              .replace("__TOEND__", "to left" if rtl else "to right")
              .replace("__DIRX__", "-1" if rtl else "1")
              .replace("__DIR__", "rtl" if rtl else "ltr")
              .replace("__RTLROOT__", ".stApp" if rtl else ".rafeeq-ltr-page")
              .replace("__WORDBREAK__", ".stApp{word-break:keep-all; overflow-wrap:anywhere;}" if code in ("ko", "ja", "zh") else "")
              .replace("__PATTERN_GOLD__", _PATTERN.format(c="b5945b", o=".16"))
              .replace("__PATTERN_LIGHT__", _PATTERN.format(c="e9d8b4", o=".08")))
    return f"<style>{css}</style>"


EMBLEM_SVG = """<svg class="emblem" viewBox="0 0 64 64" role="img" aria-label="Al-Rafeeq emblem">
<defs><linearGradient id="rfGold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#dcc08a"/><stop offset="1" stop-color="#8c6c37"/></linearGradient></defs>
<g fill="none" stroke="url(#rfGold)" stroke-width="2.6" stroke-linejoin="round"><rect x="15" y="15" width="34" height="34" rx="3"/>
<rect x="15" y="15" width="34" height="34" rx="3" transform="rotate(45 32 32)"/><circle cx="32" cy="32" r="10.5"/></g>
<path d="M32 22.5 L34.8 32 L32 41.5 L29.2 32 Z" fill="url(#rfGold)"/><path d="M22.5 32 L32 29.2 L41.5 32 L32 34.8 Z" fill="#0f6b4f" opacity=".85"/>
<circle cx="32" cy="32" r="2.2" fill="#ffffff"/></svg>"""
BRAND_HTML = '<div class="brand-words"><div class="brand-ar">الرفيق</div><div class="brand-en">AL-RAFEEQ</div></div>'
