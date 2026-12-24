You are a principal Streamlit engineer and product designer. Build "Al-Rafeeq" (الرفيق), a calm, modern Saudi travel companion for Tourism, Umrah, Hajj and Business. Deliver complete, runnable code — no placeholders, no "...", no skipped files — plus requirements.txt and a short README. It must run with `pip install -r requirements.txt` and `streamlit run app.py` on Python 3.12–3.14 and Streamlit ≥ 1.56, and keep working without internet or API keys (features that need the internet degrade gracefully with a clear note).

## 0. Engineering & Code Simplicity Principles (Principal Engineer Standard)
- **Keep mode modules simple and readable:** `tourism.py`, `umrah.py`, `hajj.py`, `business.py`, and `my_requests.py` must be written in clean, straightforward, beginner-friendly Streamlit Python. Use flat control flow, clear function names, standard `st.tabs` / `st.columns` / `st.expander`, and direct calls to shared helpers.
- **No over-engineering in mode files:** Avoid complex OOP hierarchies, metaclasses, dynamic factories, cryptic list comprehensions, or tangled callback chains inside the four mode files. Put heavy/reusable logic (SQLite, pydeck/routing, CSS cards, i18n, SOS) in their dedicated shared modules so each mode file stays short, clean, and easy for a teammate to read and edit.
- **Resilient API usage:** Target Streamlit ≥ 1.56 (`st.dialog`, `st.context.cookies`, `@st.fragment`, `st.feedback`, `st.chat_input(accept_audio=True)`), and include safe `hasattr` / `try-except` fallbacks for `st.components.v2` → `st.components.v1` and `st.iframe` → `st.components.v1.iframe` so minor API differences never crash the app.
- **Delivery:** If writing files directly to disk, create every file completely. If outputting in chat, deliver in clean sequential batches if needed so zero files are truncated or abbreviated.

## 1. Architecture (one direction: app.py imports everything; nothing imports app.py)
- `app.py` — `st.set_page_config` (first call), theme CSS, sign-in/guest gateway, header, floating red SOS button, Home, AI assistant page, router, footer. Wrap each page render in `try/except` so one bug never breaks the app.
- `tourism.py`, `umrah.py`, `hajj.py`, `business.py` — the four modes (designed as independent, easy-to-read modules); `my_requests.py` — trip requests and "My Journey". Every widget key must start with its file name (e.g. `umrah_tawaf_count`, `hajj_site_filter`, `tourism_city_select`).
- `content.py` — all static data in plain lists/dicts, sectioned: `shared` · `tourism` · `umrah` · `hajj` · `business` · `safety` · `media` · `routes`.
- `database.py` — SQLite; `ai_engine.py` — assistant; `maps.py` — routing + maps; `emergency.py` — SOS + health profile; `community.py` — reviews/videos/rewards; `i18n.py` + `locales/<code>.json` — translations; `ui.py` — CSS and small reusable UI components.
- Clean, not cluttered: Home shows short overview cards for the four modes and swipeable city strips. Each mode opens on its own page; inside, content is split into tabs — never one endless page.

## 2. Accounts without friction
- First visit: a welcome dialog (`st.dialog`) with a language picker, "Continue as guest" (primary) and Sign in / Create account. Nothing is ever blocked behind sign-in.
- Guests get a real database profile and a session cookie (set via a lightweight components snippet; read back with `st.context.cookies`), so a reload keeps their data. Registering converts the guest row; signing in merges the guest's trips, points, reviews and health profile into the account. Passwords: salted PBKDF2-SHA256 only.

## 3. Sixteen languages
English (source), Arabic, Urdu, Persian (RTL), Indonesian, Malay, Turkish, Bengali, Hindi, French, Spanish, German, Russian, Chinese, Japanese, Korean. Every visible string goes through `t("English text")`; ship pre-populated `locales/<code>.json` files (plus an optional script using Gemini to generate/update translations; missing key → fallback to English). Flip the layout to RTL (`dir="rtl"` plus RTL CSS rules for Streamlit containers/tabs/inputs) for `ar`/`ur`/`fa`, load the right font per script, no `letter-spacing` on joined scripts, and `word-break: keep-all` for CJK.

## 4. Floating red SOS (top corner, soft rounded, on every page)
- Opens a dialog: real browser GPS (`navigator.geolocation` via Streamlit component, no extra package; manual coordinate/city fallback), the traveler's declared health profile (e.g. anemia, dizziness, diabetes, blood type, allergies, medicines, family contact, group/camp), and a ready Arabic alert with a Google Maps link to their position.
- One-tap `tel:` buttons for 997 (Red Crescent), 911 (Makkah, Madinah, Riyadh, Eastern Province), 937 (MoH advice); "send alert to family" via `wa.me` / `sms:` links; nearest hospitals from a curated, geocoded list.
- Be honest in the UI: the app prepares the alert, a human presses Call/Send — it cannot dispatch 997 itself.
- Never diagnose, never suggest medicines or doses. The AI may see the health profile only if the user explicitly turns that toggle on.
- Emergency page: full number directory (911, 997, 998, 999, 993, 996, 937, 1966 / +966 92 000 2814, 930, 992, Najm 920000560), health profile form, bilingual show-card (Arabic + the user's language, with audio), steps for a lost child, a lost passport and heat illness.

## 5. Routes, hotels and budget — in all four modes
- A shared reusable panel in `maps.py` / `ui.py` called cleanly from each mode with one simple function call: quick route presets per mode, From/To (any landmark, station, hotel or "My location (GPS)"), and transport: Walk / Car·taxi / Bus·shuttle·train.
- Real geometry and times from OpenStreetMap routing (`routing.openstreetmap.de`, car and foot), cached in SQLite; bus/train legs use the Haramain railway, SAR East line or Mashaaer Metro where they apply; offline → labelled estimate.
- Show straight-line (Haversine) vs route distance, time, cost range, a compare-all-modes row (fastest/cheapest badges), the three nearest hotels with prices, and a budget (travelers, nights, round trip) after the rewards discount.
- Tab 1: interactive 3D pydeck map (`PathLayer` route, extruded `ColumnLayer` stops, GPS dot, CARTO basemap, pitch ~48°). Use `width_min_pixels` for path width (do NOT pass `width_units` unquoted — pydeck reads it as an expression and paints the whole map). Tab 2: Google satellite embed (`st.iframe` / `components.v1.iframe`) plus links to Google directions, 3D satellite and Street View.

## 6. Trip builder and "My Journey"
- Pick city, days (1–14), start date, travelers, comfort, total budget, interests (spiritual, history, heritage, nature, culture, food, shopping, family, business) and transport. Build a day-by-day plan: best-matching places, ordered by nearest-neighbour from the hotel, spread over all days, each at its best time (sunsets and corniches in the evening).
- Remove any stop; add any landmark (also in another city — it becomes a new day); add a new place that isn't listed (saved for everyone, +15 points). Hotel, food, tickets, local transport and total recalculate instantly vs the budget.
- Save → active journey in SQLite. Returning to the mode shows the live journey card first: current stop, Saudi-time clock and countdown (`@st.fragment(run_every="30s")`), progress, hotel, transport, budget left, a reminder you can set (toast + generated beep), "Directions to this stop", and "I finished this place" → next stop (+10 points).
- Last stop done → celebration, star rating + review (+points), "continue to another trip?" (AlUla, NEOM, Jeddah, Makkah…).
- Ready-made Umrah journey (Madinah days, Ihram at Dhul-Hulayfah, Haramain train, Tawaf/Sa'i/Halq) and Hajj journey (8–12 Dhul Hijjah stages; default start 14 May 2027, editable — moon sighting decides).

## 7. Mode pages (keep each mode file clean, modular, and easy to follow)
- `umrah.py` and `hajj.py`: a short, warm intro and a clear button that reveals four clean `st.tabs`:
  - **Umrah:** (1) Health & SOS · (2) Six steps + simple Tawaf/Sa'i counter + Rawdah/permit notes (Nusuk) · (3) Haramain stations + shared route panel · (4) Start journey / continue to tourism or business.
  - **Hajj:** (1) Health & SOS · (2) Five-day stages with a holy-site filter + tracker + checklist · (3) Mashaaer tips + shared route panel + camp/extra-nights budget · (4) Phrases (user language + Arabic + audio) and official links.
- `tourism.py`: four clean `st.tabs`: (1) Plan my trip · (2) City guide (attractions with ratings and recommendations, hotels, food, weather/packing) · (3) Shared routes, hotels & budget · (4) 3D explorer of cities, landmarks, stations, hotels, hospitals.
- `business.py`: four clean `st.tabs`: (1) Vision 2030 and hubs (KAFD, Jeddah port, Dammam/Al Khobar, Dhahran Techno Valley, Madinah, AlUla, NEOM) with a hub map · (2) Shared route panel + business-trip budget + executive hotels · (3) Business trip builder · (4) Etiquette + simple interactive quiz.

## 8. Assistant (Gemini via `google-genai`, with offline fallback)
- `st.chat_input(accept_audio=True)`: typed or spoken questions; Gemini transcribes and answers in the user's language.
- System prompt includes the user's trips, progress, city (from GPS), points and language. Try a list of models and fall back to lighter ones on HTTP 429 (free tier allows ~20 requests/day per model).
- The assistant can act: `plan_trip` / `add_stop` / `remove_stop` / `set_budget` / `open_page`, returned in an `<<ACTIONS>>` line and executed by the app; the offline guide detects the same intents (English, Arabic and Arabic-Indic digits).
- Voice translator tab: text or recording → any of the 16 languages → spoken with `gTTS` (browser `speechSynthesis` fallback offline; note `gTTS` has no Persian). Ready phrases work offline.

## 9. Community and rewards
- Reviews for any city, landmark or hotel: stars (`st.feedback`), positives, comment in any language, optional video link (YouTube/Vimeo/Wikimedia only); average rating, "recommend" count, positives chips; landmark videos from Wikimedia Commons with credits.
- Points: review +50 (+25 for 40+ characters, once per place), recommend +5, daily check-in +20, saved trip +30, finished stop +10, finished trip +50, emergency profile +20. Tiers: Explorer, Silver (100+, 10% off estimates), Gold (200+, 20%). Vouchers clearly labelled as demo partners — never imply a real Booking.com deal.

## 10. Look, accuracy, and verification
- Warm sand background, deep emerald primary, bronze/gold accents, rounded cards, Saudi geometric emblem, sticky header, photo heroes with credits. Theme native widgets with `.streamlit/config.toml` (`primaryColor`) plus a runtime CSS fallback; target buttons with `.stButton button` (since help tooltips wrap the button).
- Verify coordinates with OpenStreetMap/Nominatim and mark the rest "approximate"; label official platforms (Nusuk, Haramain railway, SAR, Visit Saudi, Vision 2030, Saudi Red Crescent) as external official resources; prices and times are typical ranges.
- Include headless tests using `streamlit.testing.v1.AppTest` covering every page, the builder, saving, finishing stops, reviews, assistant actions, and registration, plus README instructions for testing in a real browser with GPS permission granted.
