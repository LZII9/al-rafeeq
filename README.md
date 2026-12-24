# Al-Rafeeq · الرفيق — Smart Saudi Companion

Tourism, Umrah, Hajj and Business in one calm Streamlit app: real walking/driving routes in 3D, a saved journey that
moves with you, an AI assistant that speaks 16 languages (text and voice), a red SOS button with GPS and a health
profile, and community reviews with points and vouchers.

## Run it
```bash
pip install -r requirements.txt
streamlit run app.py
```
Windows: double-click `Run Al-Rafeeq (Windows).bat`.

Optional AI (answers, voice questions, free translation) — create `.streamlit/secrets.toml`:
```toml
GEMINI_API_KEY = "your-key"
```
Without a key or internet, the assistant answers from Al-Rafeeq's built-in offline guide and still edits your trip.

## Files
| File | Owner | What it does |
|---|---|---|
| `app.py` | shell | page config, sign-in / guest gateway, header, red SOS button, home, AI assistant page, router, footer |
| `tourism.py` | Team Member 1 | trip builder, city guide, routes/hotels/budget, 3D explorer |
| `umrah.py` | Team Member 2 | intro → 4 tabs: health & SOS, steps + lap counter, routes/hotel/budget, continue your trip |
| `hajj.py` | Team Member 3 | intro → 4 tabs: health & SOS, stages + tracker + checklist, routes/camp/budget, phrases |
| `business.py` | Team Member 4 | Vision 2030 & hubs, routes to meetings, business-trip budget, etiquette quiz |
| `my_requests.py` | Section 5 | "My Journey": every saved trip, the live card, steps, map, resume / pause / delete |
| `planner.py` | shared | trip engine: plans, costs, live clock and reminders, "I finished this place", end-of-trip loop, trip builder |
| `content.py` | everyone | all data, split into shared · tourism · umrah · hajj · business · safety · media · routes |
| `database.py` | shared | SQLite `rafeek.db`: accounts, guests, health profiles, trips, reviews, points, vouchers, caches |
| `maps.py` | shared | OpenStreetMap routing (walk, car), bus/Haramain/SAR East/Mashaaer legs, pydeck 3D maps, satellite view |
| `ai_engine.py` | shared | Gemini assistant (text + voice), offline guide, trip actions, translator |
| `emergency.py` | shared | SOS dialog, health profile, Red Crescent alert, emergency page |
| `community.py` | shared | reviews, recommendations, videos, rewards, vouchers |
| `i18n.py` + `locales/` | shared | 16 languages; `t("English text")` everywhere |
| `ui.py` | shared | style (RTL for Arabic, Urdu, Persian), GPS / cookie / voice components |

Add a string? Wrap it in `t("...")`, then run `python tools/build_locales.py` with `GEMINI_API_KEY` set
(missing translations simply show in English).

Rules for the five team files (`tourism.py`, `umrah.py`, `hajj.py`, `business.py`, `my_requests.py`): short, flat,
beginner-friendly code; named functions instead of lambdas; heavy logic lives in the shared modules; every widget key
starts with the file name (`tourism_…`, `umrah_…`, `hajj_…`, `business_…`, `my_requests_…`; shared modules use
`app_`, `community_`, `emergency_`). The test suite checks every key.

## Tests
Headless (no browser needed) — every page, the trip builder, saving, finishing stops, reviews, the assistant's
actions, registration, five languages, and the widget-key rule:
```bash
python tests/apptest_all.py
```
In a real browser with GPS (needs `pip install playwright` and a Chromium-based browser):
```bash
streamlit run app.py --server.port 8767          # in one terminal
python tests/flow.py                              # clicks through every page; grants GPS at Al-Masjid an-Nabawi
python tests/langs.py                             # screenshots in Urdu, Chinese and Arabic (RTL)
```
Edit `executable_path` in `tests/flow.py` to your browser (Chrome/Edge/Brave) or remove it to use Playwright's own.
By hand: open the app, press the red **SOS** button, choose **Use my location** and allow location when the browser
asks (works on `localhost`; on other addresses browsers require HTTPS). No GPS? Use "Set my location by hand".

## Honest limits
- Al-Rafeeq cannot contact 997 or 911 by itself. The SOS button finds your GPS position, adds your declared health
  profile and prepares the alert; you (or someone near you) press **Call** or **Send** (WhatsApp/SMS to family).
- The health profile is for responders only — the app never diagnoses or suggests medicines.
- Vouchers are demo partners for this student project, not real discounts.
- Routes come from the free OpenStreetMap routing service (FOSSGIS); offline, distances fall back to clearly labelled
  estimates. Fares, times and hotel prices are typical ranges, not quotes.
- Some pins are marked "approximate"; open them in Google Maps for the exact address.
- Permits, tickets and bookings are issued only by the official platforms (Nusuk, Haramain railway, SAR, Visit Saudi).

Photos and videos: Wikimedia Commons contributors (credited in the app). Maps © OpenStreetMap contributors, © CARTO.
