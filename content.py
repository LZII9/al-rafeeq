"""
content.py — every fact Al-Rafeeq shows, in plain lists and dictionaries.

The file is split into clear sections so each teammate knows where their data lives:

    1. SHARED     cities, places (landmarks, stations, hospitals), hotels, food, interests
    2. TOURISM    regions, daily costs, trip-builder settings
    3. UMRAH      six steps, Haramain railway, Rawdah & permits, the Umrah journey template
    4. HAJJ       five days, holy sites, transport tips, checklist, the Hajj journey template
    5. BUSINESS   Vision 2030, hubs, travel links, etiquette, quiz
    6. SAFETY     emergency numbers, SOS sentences, health-profile options
    7. MEDIA      photos and videos (Wikimedia Commons, with credits)
    8. ROUTES     route presets for the map panel in every mode

English is the source language. Visible text is translated at run time by i18n.t() using locales/<lang>.json.
Coordinates marked pin="exact" were checked against OpenStreetMap (Nominatim); pin="approx" is neighbourhood-level.
Prices are typical ranges in SAR, not quotes.
"""

# =============================================================================
# 1. SHARED
# =============================================================================
CITIES = {
    "Madinah": {"lat": 24.4686, "lon": 39.6142, "region": "Western Region", "ar": "المدينة المنورة", "emoji": "🕌",
                "blurb": "The calm city of the Prophet's Mosque, Quba Mosque, Mount Uhud and palm farms.",
                "best_time": "October to March (mild days, cool nights)", "daily_cost": 650,
                "weather": "Very hot, dry summers; winter nights can drop to about 10°C.",
                "pack": "Light clothes, a light jacket for winter nights, and the Nusuk app for the Rawdah booking."},
    "Makkah": {"lat": 21.4225, "lon": 39.8262, "region": "Western Region", "ar": "مكة المكرمة", "emoji": "🕋",
               "blurb": "Masjid al-Haram and the Kaaba, and the Hajj sites of Mina, Muzdalifah and Arafat. Only Muslims may enter.",
               "best_time": "Any time for Umrah; the last ten nights of Ramadan are the busiest", "daily_cost": 750,
               "weather": "Hot most of the year (often 30–45°C). Even winter afternoons are warm.",
               "pack": "Breathable clothes, an umbrella for shade, a refillable water bottle and comfortable sandals."},
    "Jeddah": {"lat": 21.5433, "lon": 39.1728, "region": "Western Region", "ar": "جدة", "emoji": "🌊",
               "blurb": "The Red Sea gateway with historic Al-Balad, a long corniche and great seafood.",
               "best_time": "November to March", "daily_cost": 600,
               "weather": "Hot and humid by the sea; pleasant from November to March.",
               "pack": "Cotton clothes, sunglasses and sunscreen."},
    "AlUla": {"lat": 26.6085, "lon": 37.9232, "region": "Western Region", "ar": "العلا", "emoji": "🏜️",
              "blurb": "Sandstone canyons, the Nabataean tombs of Hegra, Elephant Rock and starry desert nights.",
              "best_time": "October to April (summer days pass 40°C)", "daily_cost": 1300,
              "weather": "Desert climate: hot days, and winter nights near 5°C.",
              "pack": "Hiking shoes, a warm layer for the night, a hat and sunscreen."},
    "Taif": {"lat": 21.2703, "lon": 40.4158, "region": "Western Region", "ar": "الطائف", "emoji": "🌹",
             "blurb": "A cool mountain city of roses, fruit farms and the winding Al Hada road.",
             "best_time": "March to September (rose harvest in spring)", "daily_cost": 450,
             "weather": "Cooler than Makkah, with fresh evenings and some summer rain.",
             "pack": "A light sweater for the mountain evenings."},
    "NEOM": {"lat": 28.0307, "lon": 35.2420, "region": "Western Region", "ar": "نيوم", "emoji": "🌅",
             "blurb": "A vast new region on the Red Sea and the Gulf of Aqaba. Many projects are still being built — visit the public nature spots.",
             "best_time": "October to April", "daily_cost": 1100,
             "weather": "Mild winters by the Gulf of Aqaba; hot, dry summers inland.",
             "pack": "Swimwear, hiking shoes and a warm layer for desert nights. Check what is open before you go."},
    "Riyadh": {"lat": 24.7136, "lon": 46.6753, "region": "Central Region", "ar": "الرياض", "emoji": "🏙️",
               "blurb": "The capital: KAFD, Diriyah, Boulevard City and the Riyadh Metro.",
               "best_time": "November to March", "daily_cost": 700,
               "weather": "Dry: very hot summers and cool winter nights.",
               "pack": "Smart clothes for meetings and a warm layer in winter."},
    "Dammam": {"lat": 26.4368, "lon": 50.1040, "region": "Eastern Region", "ar": "الدمام", "emoji": "⚓",
               "blurb": "Capital of the Eastern Province, with a family corniche and the SAR East station.",
               "best_time": "November to March", "daily_cost": 520,
               "weather": "Hot and humid summers by the Gulf; mild winters.",
               "pack": "Light clothes and a jacket for air-conditioned malls and offices."},
    "Dhahran": {"lat": 26.3100, "lon": 50.1400, "region": "Eastern Region", "ar": "الظهران", "emoji": "🏛️",
                "blurb": "Home of Ithra and the birthplace of Saudi oil.",
                "best_time": "November to March", "daily_cost": 550,
                "weather": "Hot and humid summers; mild winters.",
                "pack": "Comfortable shoes for Ithra and a light jacket for cold air conditioning."},
    "Al Khobar": {"lat": 26.2990, "lon": 50.2080, "region": "Eastern Region", "ar": "الخبر", "emoji": "🌇",
                  "blurb": "A lively waterfront with cafes, the Water Tower and the causeway to Bahrain.",
                  "best_time": "November to March", "daily_cost": 580,
                  "weather": "Humid sea air; lovely winter evenings on the corniche.",
                  "pack": "Light clothes and sandals for the beach and corniche."},
    "Al-Ahsa": {"lat": 25.3800, "lon": 49.5880, "region": "Eastern Region", "ar": "الأحساء", "emoji": "🌴",
                "blurb": "A UNESCO palm oasis and the cool caves of Al-Qarah Mountain.",
                "best_time": "November to February", "daily_cost": 420,
                "weather": "Hot, dry summers in the oasis; cool winter mornings.",
                "pack": "Walking shoes for the caves and a hat for the palm farms."},
    "Jubail": {"lat": 27.0007, "lon": 49.6532, "region": "Eastern Region", "ar": "الجبيل", "emoji": "🏖️",
               "blurb": "Quiet beaches and the Fanateer Corniche in a tidy industrial city.",
               "best_time": "November to March", "daily_cost": 450,
               "weather": "Humid coast; warm most of the year.",
               "pack": "Swimwear for family beaches and plenty of sunscreen."},
}
REGIONS = ["Western Region", "Central Region", "Eastern Region"]

INTERESTS = ["Spiritual", "History", "Heritage", "Nature", "Culture", "Food", "Shopping", "Family", "Business"]
INTEREST_ICON = {"Spiritual": "🕌", "History": "📜", "Heritage": "🏛️", "Nature": "🏞️", "Culture": "🎭",
                 "Food": "🍽️", "Shopping": "🛍️", "Family": "👨‍👩‍👧", "Business": "💼"}

# kind: "landmark" | "transport" | "hospital".  ticket = SAR per person (0 = free).  visit = minutes.
PLACES = [
    # ---- Madinah
    {"id": "nabawi", "name": "Al-Masjid an-Nabawi", "city": "Madinah", "kind": "landmark", "tags": ["Spiritual", "History"],
     "lat": 24.46868, "lon": 39.61116, "pin": "exact", "ticket": 0, "visit": 120, "hours": "Open 24 hours",
     "tip": "Visit at Fajr or after Isha when it is calmer. Al-Rawdah visits need a booking in the Nusuk app."},
    {"id": "quba", "name": "Quba Mosque", "city": "Madinah", "kind": "landmark", "tags": ["Spiritual", "History"],
     "lat": 24.43942, "lon": 39.61746, "pin": "exact", "ticket": 0, "visit": 60, "hours": "Open for all prayers",
     "tip": "The first mosque in Islam. Walk the Quba Walkway from the Prophet's Mosque area, best after Fajr."},
    {"id": "qiblatayn", "name": "Masjid al-Qiblatayn", "city": "Madinah", "kind": "landmark", "tags": ["Spiritual", "History"],
     "lat": 24.48416, "lon": 39.57886, "pin": "exact", "ticket": 0, "visit": 30, "hours": "Open for all prayers",
     "tip": "The mosque of the two qiblas, where the direction of prayer changed to the Kaaba."},
    {"id": "uhud", "name": "Mount Uhud and the Martyrs' Site", "city": "Madinah", "kind": "landmark", "tags": ["History", "Nature"],
     "lat": 24.50400, "lon": 39.61250, "pin": "approx", "ticket": 0, "visit": 75, "hours": "Best early morning",
     "tip": "Climb the small Archers' Hill for the view and remember the Battle of Uhud."},
    {"id": "safiyyah", "name": "As-Safiyyah Museum and Park", "city": "Madinah", "kind": "landmark", "tags": ["Culture", "Family", "History"],
     "lat": 24.46376, "lon": 39.61099, "pin": "exact", "ticket": 20, "visit": 75, "hours": "Afternoon and evening",
     "tip": "A short walk south of the Prophet's Mosque. The garden is free; the museum tells the story of creation."},
    {"id": "dar_madinah", "name": "Dar Al Madinah Museum", "city": "Madinah", "kind": "landmark", "tags": ["History", "Culture"],
     "lat": 24.47667, "lon": 39.68769, "pin": "exact", "ticket": 30, "visit": 60, "hours": "Usually 11:00–18:00",
     "tip": "Models and maps of old Madinah — a good first stop to understand the city."},
    {"id": "quba_dates", "name": "Quba dates market", "city": "Madinah", "kind": "landmark", "tags": ["Food", "Shopping"],
     "lat": 24.44100, "lon": 39.61500, "pin": "approx", "ticket": 0, "visit": 40, "hours": "Morning and after Asr",
     "tip": "Taste and buy Ajwa and other Madinah dates near Quba Mosque."},
    {"id": "miqat_madinah", "name": "Dhul-Hulayfah Miqat Mosque (Abyar Ali)", "city": "Madinah", "kind": "landmark", "tags": ["Spiritual"],
     "lat": 24.41364, "lon": 39.54299, "pin": "exact", "ticket": 0, "visit": 40, "hours": "Open 24 hours",
     "tip": "The Miqat for pilgrims coming from Madinah: bathe, wear Ihram and make your intention here."},
    {"id": "med_airport", "name": "Prince Mohammad bin Abdulaziz International Airport (MED)", "city": "Madinah", "kind": "transport",
     "tags": [], "lat": 24.55549, "lon": 39.70609, "pin": "exact", "ticket": 0, "visit": 0, "hours": "24 hours",
     "tip": "Airport Express buses run to the Prophet's Mosque area; taxis and ride-hailing wait at arrivals."},
    {"id": "hhr_madinah", "name": "Madinah Haramain Station", "city": "Madinah", "kind": "transport", "tags": [],
     "lat": 24.47230, "lon": 39.69960, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Train times vary",
     "tip": "Haramain High-Speed Railway to Makkah, Jeddah and KAEC. Arrive 30 minutes early."},
    {"id": "h_kingfahd_med", "name": "King Fahd Hospital, Madinah", "city": "Madinah", "kind": "hospital", "tags": [],
     "lat": 24.49509, "lon": 39.56089, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Government hospital."},
    {"id": "h_mouwasat_med", "name": "Mouwasat Hospital, Madinah", "city": "Madinah", "kind": "hospital", "tags": [],
     "lat": 24.52384, "lon": 39.67680, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Private hospital."},
    {"id": "h_national_med", "name": "Madinah National Hospital", "city": "Madinah", "kind": "hospital", "tags": [],
     "lat": 24.44570, "lon": 39.64287, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Private hospital."},
    {"id": "h_ohud", "name": "Ohud Hospital, Madinah", "city": "Madinah", "kind": "hospital", "tags": [],
     "lat": 24.47036, "lon": 39.54696, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Government hospital."},

    # ---- Makkah and the holy sites
    {"id": "haram", "name": "Masjid al-Haram", "city": "Makkah", "kind": "landmark", "tags": ["Spiritual", "History"],
     "lat": 21.42256, "lon": 39.82617, "pin": "exact", "ticket": 0, "visit": 150, "hours": "Open 24 hours",
     "tip": "Use the upper floors and the roof for Tawaf when the courtyard is crowded."},
    {"id": "jabal_nour", "name": "Jabal al-Nour (Cave of Hira)", "city": "Makkah", "kind": "landmark", "tags": ["Spiritual", "History", "Nature"],
     "lat": 21.45778, "lon": 39.85973, "pin": "exact", "ticket": 0, "visit": 120, "hours": "Best after Fajr",
     "tip": "A steep climb of about one hour. Start early and carry water."},
    {"id": "hira_district", "name": "Hira Cultural District", "city": "Makkah", "kind": "landmark", "tags": ["Culture", "History", "Family"],
     "lat": 21.45685, "lon": 39.86845, "pin": "exact", "ticket": 40, "visit": 90, "hours": "Afternoon and evening",
     "tip": "A museum about the Revelation at the foot of Jabal al-Nour."},
    {"id": "mina", "name": "Mina", "city": "Makkah", "kind": "landmark", "tags": ["Spiritual"],
     "lat": 21.41336, "lon": 39.89251, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Hajj: 8–13 Dhul Hijjah",
     "tip": "The tent city of Hajj. Learn your camp number and the nearest metro station."},
    {"id": "jamarat", "name": "Jamarat Bridge", "city": "Makkah", "kind": "landmark", "tags": ["Spiritual"],
     "lat": 21.42200, "lon": 39.87270, "pin": "approx", "ticket": 0, "visit": 0, "hours": "Group stoning times",
     "tip": "Stoning of the pillars. Follow the time and level your Hajj company assigns."},
    {"id": "muzdalifah", "name": "Muzdalifah", "city": "Makkah", "kind": "landmark", "tags": ["Spiritual"],
     "lat": 21.38635, "lon": 39.91515, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Night of 9 Dhul Hijjah",
     "tip": "Spend the night under the sky and pick up small pebbles for the Jamarat."},
    {"id": "arafat", "name": "Arafat (Jabal al-Rahmah)", "city": "Makkah", "kind": "landmark", "tags": ["Spiritual"],
     "lat": 21.35490, "lon": 39.98390, "pin": "approx", "ticket": 0, "visit": 0, "hours": "Day of Arafah",
     "tip": "Being in Arafat on the 9th is the heart of Hajj. Stay in your camp's shade."},
    {"id": "nimrah", "name": "Masjid Nimrah", "city": "Makkah", "kind": "landmark", "tags": ["Spiritual"],
     "lat": 21.35296, "lon": 39.96630, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Day of Arafah",
     "tip": "The Arafah sermon is given here; part of the mosque lies outside Arafat's boundary."},
    {"id": "hhr_makkah", "name": "Makkah Haramain Station (Al-Rusaifah)", "city": "Makkah", "kind": "transport", "tags": [],
     "lat": 21.41766, "lon": 39.78853, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Train times vary",
     "tip": "About 15 minutes by taxi or bus to Masjid al-Haram, more after prayers."},
    {"id": "mashaaer_mina3", "name": "Mashaaer Metro — Mina 3 (Jamarat)", "city": "Makkah", "kind": "transport", "tags": [],
     "lat": 21.41840, "lon": 39.87064, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Hajj season only",
     "tip": "Runs only during Hajj, for pilgrims with the card from their Hajj company."},
    {"id": "h_ajyad", "name": "Ajyad Emergency Hospital", "city": "Makkah", "kind": "hospital", "tags": [],
     "lat": 21.41972, "lon": 39.82638, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours",
     "tip": "Right next to Masjid al-Haram (west plazas)."},
    {"id": "h_kamc", "name": "King Abdullah Medical City, Makkah", "city": "Makkah", "kind": "hospital", "tags": [],
     "lat": 21.38116, "lon": 39.88131, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Major referral hospital."},
    {"id": "h_mina_wadi", "name": "Mina Al-Wadi Hospital", "city": "Makkah", "kind": "hospital", "tags": [],
     "lat": 21.41317, "lon": 39.90177, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Hajj season", "tip": "Hospital inside Mina."},
    {"id": "h_arafat", "name": "Arafat General Hospital", "city": "Makkah", "kind": "hospital", "tags": [],
     "lat": 21.35007, "lon": 39.98363, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Hajj season", "tip": "Hospital in Arafat."},

    # ---- Jeddah
    {"id": "balad", "name": "Al-Balad (Historic Jeddah)", "city": "Jeddah", "kind": "landmark", "tags": ["Heritage", "History", "Shopping"],
     "lat": 21.48604, "lon": 39.18770, "pin": "exact", "ticket": 0, "visit": 120, "hours": "Best after Asr",
     "tip": "A UNESCO old town of coral-stone houses with wooden rawasheen balconies."},
    {"id": "fountain", "name": "King Fahd's Fountain", "city": "Jeddah", "kind": "landmark", "tags": ["Family", "Nature"],
     "lat": 21.51566, "lon": 39.14505, "pin": "exact", "ticket": 0, "visit": 45, "hours": "Evenings",
     "tip": "One of the tallest fountains in the world — best after sunset from the Corniche."},
    {"id": "jeddah_waterfront", "name": "Jeddah Waterfront", "city": "Jeddah", "kind": "landmark", "tags": ["Family", "Nature", "Food"],
     "lat": 21.59700, "lon": 39.10750, "pin": "approx", "ticket": 0, "visit": 90, "hours": "Evenings",
     "tip": "Family beaches, a long walking path and food trucks."},
    {"id": "red_sea_mall", "name": "Red Sea Mall", "city": "Jeddah", "kind": "landmark", "tags": ["Shopping", "Family", "Food"],
     "lat": 21.62775, "lon": 39.11133, "pin": "exact", "ticket": 0, "visit": 120, "hours": "Afternoon to late night",
     "tip": "Shopping and dining with air conditioning on hot afternoons."},
    {"id": "jeddah_port", "name": "Jeddah Islamic Port", "city": "Jeddah", "kind": "landmark", "tags": ["Business"],
     "lat": 21.46923, "lon": 39.16798, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Business hours",
     "tip": "The busiest commercial seaport on the Red Sea."},
    {"id": "jed_airport", "name": "King Abdulaziz International Airport (JED)", "city": "Jeddah", "kind": "transport", "tags": [],
     "lat": 21.68933, "lon": 39.16695, "pin": "exact", "ticket": 0, "visit": 0, "hours": "24 hours",
     "tip": "The main gateway for Hajj and Umrah. The airport has its own Haramain station."},
    {"id": "hhr_jed_airport", "name": "KAIA Airport Haramain Station", "city": "Jeddah", "kind": "transport", "tags": [],
     "lat": 21.65852, "lon": 39.17463, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Train times vary",
     "tip": "Trains from the airport to Makkah and Madinah."},
    {"id": "hhr_jeddah", "name": "Jeddah Haramain Station (Al-Sulaimaniyah)", "city": "Jeddah", "kind": "transport", "tags": [],
     "lat": 21.51100, "lon": 39.24200, "pin": "approx", "ticket": 0, "visit": 0, "hours": "Train times vary",
     "tip": "Central Jeddah station of the Haramain High-Speed Railway."},
    {"id": "hhr_kaec", "name": "King Abdullah Economic City Station", "city": "Jeddah", "kind": "transport", "tags": [],
     "lat": 22.42184, "lon": 39.19150, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Train times vary",
     "tip": "Coastal city near Rabigh on the Haramain line."},
    {"id": "h_kauh", "name": "King Abdulaziz University Hospital, Jeddah", "city": "Jeddah", "kind": "hospital", "tags": [],
     "lat": 21.49662, "lon": 39.23475, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "University hospital."},
    {"id": "h_fakeeh", "name": "Dr. Soliman Fakeeh Hospital, Jeddah", "city": "Jeddah", "kind": "hospital", "tags": [],
     "lat": 21.52566, "lon": 39.16785, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Private hospital."},

    # ---- AlUla
    {"id": "hegra", "name": "Hegra (Al-Hijr)", "city": "AlUla", "kind": "landmark", "tags": ["Heritage", "History", "Nature"],
     "lat": 26.79180, "lon": 37.95350, "pin": "approx", "ticket": 95, "visit": 180, "hours": "Timed tours",
     "tip": "Saudi Arabia's first UNESCO site. Book a timed tour on the Experience AlUla website."},
    {"id": "elephant_rock", "name": "Elephant Rock (Jabal AlFil)", "city": "AlUla", "kind": "landmark", "tags": ["Nature", "Family"],
     "lat": 26.65900, "lon": 37.99300, "pin": "approx", "ticket": 0, "visit": 90, "hours": "Afternoon to late night",
     "tip": "A 52 m rock arch about 20 minutes from the Old Town — come for sunset; lounges and fire pits around it."},
    {"id": "alula_oldtown", "name": "AlUla Old Town", "city": "AlUla", "kind": "landmark", "tags": ["Heritage", "History", "Food", "Shopping"],
     "lat": 26.61400, "lon": 37.92000, "pin": "approx", "ticket": 0, "visit": 90, "hours": "Evenings",
     "tip": "Mud-brick lanes with small shops and cafes. Lovely after sunset."},
    {"id": "maraya", "name": "Maraya", "city": "AlUla", "kind": "landmark", "tags": ["Culture"],
     "lat": 26.55270, "lon": 37.87050, "pin": "approx", "ticket": 0, "visit": 60, "hours": "Event days",
     "tip": "The world's largest mirrored building. Check the events calendar for concerts."},
    {"id": "ula_airport", "name": "AlUla International Airport (ULH)", "city": "AlUla", "kind": "transport", "tags": [],
     "lat": 26.48330, "lon": 38.11700, "pin": "approx", "ticket": 0, "visit": 0, "hours": "Flight days",
     "tip": "Flights are limited — book early in the winter season."},

    # ---- Taif
    {"id": "shubra", "name": "Shubra Palace", "city": "Taif", "kind": "landmark", "tags": ["Heritage", "History"],
     "lat": 21.28590, "lon": 40.41508, "pin": "exact", "ticket": 0, "visit": 60, "hours": "Check opening days",
     "tip": "A historic palace from the early 1900s with carved wooden windows."},
    {"id": "hada", "name": "Al Hada Mountain Road", "city": "Taif", "kind": "landmark", "tags": ["Nature"],
     "lat": 21.36861, "lon": 40.28472, "pin": "exact", "ticket": 0, "visit": 90, "hours": "Daytime",
     "tip": "A famous winding road with baboons and wide views. Drive slowly."},
    {"id": "rose_farms", "name": "Taif rose farms (Al Hada and Al Shafa)", "city": "Taif", "kind": "landmark", "tags": ["Nature", "Shopping", "Family"],
     "lat": 21.35000, "lon": 40.29000, "pin": "approx", "ticket": 20, "visit": 90, "hours": "Spring harvest",
     "tip": "Visit in March or April to see the rose harvest and rose-water making."},
    {"id": "okaz", "name": "Souq Okaz", "city": "Taif", "kind": "landmark", "tags": ["Culture", "Heritage"],
     "lat": 21.48133, "lon": 40.66302, "pin": "exact", "ticket": 25, "visit": 120, "hours": "Festival season",
     "tip": "A cultural festival of poetry and crafts, usually held in summer."},
    {"id": "tif_airport", "name": "Taif International Airport (TIF)", "city": "Taif", "kind": "transport", "tags": [],
     "lat": 21.48840, "lon": 40.54114, "pin": "exact", "ticket": 0, "visit": 0, "hours": "24 hours", "tip": "Domestic and regional flights."},
    {"id": "h_kingfaisal_taif", "name": "King Faisal Hospital, Taif", "city": "Taif", "kind": "hospital", "tags": [],
     "lat": 21.24426, "lon": 40.42074, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Government hospital."},

    # ---- NEOM and Tabuk region
    {"id": "tayeb_ism", "name": "Tayeb Al-Ism gorge", "city": "NEOM", "kind": "landmark", "tags": ["Nature"],
     "lat": 28.56978, "lon": 34.86165, "pin": "exact", "ticket": 0, "visit": 120, "hours": "Daytime",
     "tip": "Granite cliffs opening onto the Gulf of Aqaba. Go with a local guide and plenty of water."},
    {"id": "maqna", "name": "Maqna coast", "city": "NEOM", "kind": "landmark", "tags": ["Nature", "Family"],
     "lat": 28.40242, "lon": 34.74475, "pin": "exact", "ticket": 0, "visit": 120, "hours": "Daytime",
     "tip": "Turquoise water and palm groves on the Gulf of Aqaba."},
    {"id": "tabuk_castle", "name": "Tabuk Castle", "city": "NEOM", "kind": "landmark", "tags": ["History", "Heritage"],
     "lat": 28.38277, "lon": 36.55665, "pin": "exact", "ticket": 0, "visit": 60, "hours": "Check opening days",
     "tip": "A restored historic fort in Tabuk city, on the old pilgrim route."},
    {"id": "neom_airport", "name": "NEOM Bay Airport", "city": "NEOM", "kind": "transport", "tags": [],
     "lat": 27.92760, "lon": 35.29146, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Flight days",
     "tip": "Limited flights; check the schedule before you plan."},

    # ---- Riyadh
    {"id": "kafd", "name": "King Abdullah Financial District (KAFD)", "city": "Riyadh", "kind": "landmark", "tags": ["Business", "Shopping"],
     "lat": 24.76570, "lon": 46.64071, "pin": "exact", "ticket": 0, "visit": 90, "hours": "Business hours",
     "tip": "The financial district with a major Riyadh Metro station inside."},
    {"id": "kingdom_centre", "name": "Kingdom Centre", "city": "Riyadh", "kind": "landmark", "tags": ["Shopping", "Family"],
     "lat": 24.71138, "lon": 46.67435, "pin": "exact", "ticket": 70, "visit": 90, "hours": "Afternoon to late night",
     "tip": "Ride up to the Sky Bridge for the view over the city."},
    {"id": "turaif", "name": "At-Turaif, Diriyah", "city": "Riyadh", "kind": "landmark", "tags": ["Heritage", "History", "Culture"],
     "lat": 24.73300, "lon": 46.57338, "pin": "exact", "ticket": 100, "visit": 150, "hours": "Afternoon and evening",
     "tip": "UNESCO birthplace of the first Saudi state, with restaurants at Bujairi Terrace nearby."},
    {"id": "boulevard", "name": "Boulevard City", "city": "Riyadh", "kind": "landmark", "tags": ["Family", "Food", "Culture"],
     "lat": 24.76842, "lon": 46.60447, "pin": "exact", "ticket": 0, "visit": 150, "hours": "Evenings in Riyadh Season",
     "tip": "Shows, restaurants and lights — busiest during Riyadh Season."},
    {"id": "edge_world", "name": "Edge of the World", "city": "Riyadh", "kind": "landmark", "tags": ["Nature"],
     "lat": 24.95004, "lon": 46.00264, "pin": "exact", "ticket": 0, "visit": 180, "hours": "Winter afternoons",
     "tip": "Dramatic cliffs about two hours from Riyadh — go with a 4x4 tour; closed in bad weather."},
    {"id": "ruh_airport", "name": "King Khalid International Airport (RUH)", "city": "Riyadh", "kind": "transport", "tags": [],
     "lat": 24.95862, "lon": 46.71104, "pin": "exact", "ticket": 0, "visit": 0, "hours": "24 hours", "tip": "The Riyadh Metro links the airport to KAFD."},
    {"id": "sar_riyadh", "name": "Riyadh SAR Station", "city": "Riyadh", "kind": "transport", "tags": [],
     "lat": 24.65047, "lon": 46.74066, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Train times vary", "tip": "SAR East Train to Hofuf and Dammam."},
    {"id": "h_kfsh", "name": "King Faisal Specialist Hospital, Riyadh", "city": "Riyadh", "kind": "hospital", "tags": [],
     "lat": 24.67073, "lon": 46.67450, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Specialist hospital."},
    {"id": "h_kfmc", "name": "King Fahad Medical City, Riyadh", "city": "Riyadh", "kind": "hospital", "tags": [],
     "lat": 24.68810, "lon": 46.70488, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Major government hospital."},

    # ---- Dammam
    {"id": "dammam_corniche", "name": "Dammam Corniche", "city": "Dammam", "kind": "landmark", "tags": ["Family", "Nature"],
     "lat": 26.44200, "lon": 50.11400, "pin": "approx", "ticket": 0, "visit": 90, "hours": "Evenings",
     "tip": "Wide lawns, playgrounds and sea views — busy on weekend evenings."},
    {"id": "marjan", "name": "Marjan Island", "city": "Dammam", "kind": "landmark", "tags": ["Family", "Nature"],
     "lat": 26.45350, "lon": 50.11000, "pin": "approx", "ticket": 0, "visit": 60, "hours": "Evenings",
     "tip": "A small island park with walking paths and fountains."},
    {"id": "kingfahd_park", "name": "King Fahd Park", "city": "Dammam", "kind": "landmark", "tags": ["Family", "Nature"],
     "lat": 26.39358, "lon": 50.12521, "pin": "exact", "ticket": 0, "visit": 60, "hours": "Evenings",
     "tip": "One of the largest parks in the region — good for an evening walk."},
    {"id": "dmm_airport", "name": "King Fahd International Airport (DMM)", "city": "Dammam", "kind": "transport", "tags": [],
     "lat": 26.46740, "lon": 49.79888, "pin": "exact", "ticket": 0, "visit": 0, "hours": "24 hours", "tip": "About 45 minutes by car to Al Khobar."},
    {"id": "sar_dammam", "name": "Dammam SAR Station", "city": "Dammam", "kind": "transport", "tags": [],
     "lat": 26.40974, "lon": 50.12631, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Train times vary", "tip": "SAR East Train to Hofuf and Riyadh."},
    {"id": "h_dmc", "name": "Dammam Medical Complex", "city": "Dammam", "kind": "hospital", "tags": [],
     "lat": 26.43158, "lon": 50.08357, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Government hospital."},

    # ---- Dhahran
    {"id": "ithra", "name": "Ithra (King Abdulaziz Center for World Culture)", "city": "Dhahran", "kind": "landmark", "tags": ["Culture", "Family", "History"],
     "lat": 26.33541, "lon": 50.12058, "pin": "exact", "ticket": 35, "visit": 180, "hours": "Afternoon and evening",
     "tip": "Museum, library, cinema and science hall in one famous building. Plan half a day."},
    {"id": "prosperity_well", "name": "Prosperity Well (Dammam No. 7)", "city": "Dhahran", "kind": "landmark", "tags": ["History"],
     "lat": 26.33300, "lon": 50.11700, "pin": "approx", "ticket": 0, "visit": 20, "hours": "With your Ithra visit",
     "tip": "The first commercial oil well in Saudi Arabia, right beside Ithra."},
    {"id": "dhahran_mall", "name": "Mall of Dhahran", "city": "Dhahran", "kind": "landmark", "tags": ["Shopping", "Family", "Food"],
     "lat": 26.30602, "lon": 50.16999, "pin": "exact", "ticket": 0, "visit": 120, "hours": "Afternoon to late night",
     "tip": "A large mall for shopping and family entertainment."},
    {"id": "dtv", "name": "Dhahran Techno Valley and KFUPM", "city": "Dhahran", "kind": "landmark", "tags": ["Business"],
     "lat": 26.30566, "lon": 50.15130, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Business hours",
     "tip": "Research park beside King Fahd University of Petroleum and Minerals."},
    {"id": "h_jhah", "name": "Johns Hopkins Aramco Healthcare, Dhahran", "city": "Dhahran", "kind": "hospital", "tags": [],
     "lat": 26.31116, "lon": 50.13579, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Hospital in the Aramco area."},

    # ---- Al Khobar
    {"id": "water_tower", "name": "Al Khobar Water Tower and Corniche", "city": "Al Khobar", "kind": "landmark", "tags": ["Family", "Food"],
     "lat": 26.30778, "lon": 50.23189, "pin": "exact", "ticket": 0, "visit": 75, "hours": "Evenings",
     "tip": "Walk the corniche at sunset and see the landmark Water Tower."},
    {"id": "causeway", "name": "King Fahd Causeway (middle island)", "city": "Al Khobar", "kind": "landmark", "tags": ["Family"],
     "lat": 26.18720, "lon": 50.33300, "pin": "approx", "ticket": 0, "visit": 60, "hours": "Evenings",
     "tip": "The 25 km bridge to Bahrain, with a viewing tower and restaurants on the middle island."},
    {"id": "half_moon", "name": "Half Moon Bay", "city": "Al Khobar", "kind": "landmark", "tags": ["Nature", "Family"],
     "lat": 26.14000, "lon": 50.05000, "pin": "approx", "ticket": 0, "visit": 150, "hours": "Daytime",
     "tip": "Calm shallow water — a favourite family beach."},

    # ---- Al-Ahsa
    {"id": "qarah", "name": "Al-Qarah Mountain", "city": "Al-Ahsa", "kind": "landmark", "tags": ["Nature", "Family"],
     "lat": 25.40948, "lon": 49.68792, "pin": "exact", "ticket": 40, "visit": 90, "hours": "Daytime",
     "tip": "Cool limestone caves that stay pleasant even in summer."},
    {"id": "ibrahim_palace", "name": "Ibrahim Palace", "city": "Al-Ahsa", "kind": "landmark", "tags": ["History", "Heritage"],
     "lat": 25.37888, "lon": 49.58676, "pin": "exact", "ticket": 0, "visit": 45, "hours": "Check opening days",
     "tip": "An Ottoman-era fort in Hofuf with a domed mosque inside."},
    {"id": "qaisariah", "name": "Al-Qaisariah Souq", "city": "Al-Ahsa", "kind": "landmark", "tags": ["Shopping", "Food", "Heritage"],
     "lat": 25.37700, "lon": 49.58300, "pin": "approx", "ticket": 0, "visit": 60, "hours": "After Asr",
     "tip": "One of the oldest markets in the Gulf. Buy Khalas dates and traditional bishts."},
    {"id": "ahsa_oasis", "name": "Al-Ahsa Oasis palm farms", "city": "Al-Ahsa", "kind": "landmark", "tags": ["Nature", "Heritage"],
     "lat": 25.43000, "lon": 49.62000, "pin": "approx", "ticket": 0, "visit": 90, "hours": "Morning",
     "tip": "Millions of palm trees and old springs — a UNESCO World Heritage site."},
    {"id": "hof_airport", "name": "Al-Ahsa International Airport (HOF)", "city": "Al-Ahsa", "kind": "transport", "tags": [],
     "lat": 25.29084, "lon": 49.48621, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Flight days", "tip": "Domestic flights."},
    {"id": "sar_hofuf", "name": "Hofuf SAR Station", "city": "Al-Ahsa", "kind": "transport", "tags": [],
     "lat": 25.35100, "lon": 49.58100, "pin": "approx", "ticket": 0, "visit": 0, "hours": "Train times vary", "tip": "SAR East Train to Dammam and Riyadh."},
    {"id": "h_kfh_hofuf", "name": "King Fahad Hospital, Hofuf", "city": "Al-Ahsa", "kind": "hospital", "tags": [],
     "lat": 25.35661, "lon": 49.56321, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Government hospital."},

    # ---- Jubail
    {"id": "fanateer", "name": "Fanateer Beach and Corniche", "city": "Jubail", "kind": "landmark", "tags": ["Nature", "Family"],
     "lat": 27.06500, "lon": 49.55800, "pin": "approx", "ticket": 0, "visit": 90, "hours": "Evenings",
     "tip": "Clean beach, walking track and sea views in Jubail Industrial City."},
    {"id": "h_jubail", "name": "Al Jubail General Hospital", "city": "Jubail", "kind": "hospital", "tags": [],
     "lat": 26.99442, "lon": 49.65930, "pin": "exact", "ticket": 0, "visit": 0, "hours": "Emergency 24 hours", "tip": "Government hospital."},
]

# tier: "Budget" | "Comfort" | "Luxury".  price = typical SAR per room per night.
HOTELS = [
    {"name": "Dar Al Taqwa", "city": "Madinah", "tier": "Luxury", "stars": 5, "price": 950, "lat": 24.47120, "lon": 39.61185, "pin": "exact", "area": "Steps from the north courtyard"},
    {"name": "The Oberoi Madinah", "city": "Madinah", "tier": "Luxury", "stars": 5, "price": 1800, "lat": 24.47090, "lon": 39.61280, "pin": "approx", "area": "Faces the mosque courtyard"},
    {"name": "Sofitel Shahd Al Madinah", "city": "Madinah", "tier": "Luxury", "stars": 5, "price": 1100, "lat": 24.47211, "lon": 39.61149, "pin": "exact", "area": "King Fahd Road, north gates"},
    {"name": "Pullman Zamzam Madinah", "city": "Madinah", "tier": "Comfort", "stars": 5, "price": 750, "lat": 24.46448, "lon": 39.61179, "pin": "exact", "area": "South side, short walk to the mosque"},
    {"name": "Madinah Hilton", "city": "Madinah", "tier": "Comfort", "stars": 5, "price": 700, "lat": 24.46950, "lon": 39.61500, "pin": "approx", "area": "East side of the mosque"},
    {"name": "Millennium Al Aqeeq Hotel", "city": "Madinah", "tier": "Comfort", "stars": 5, "price": 650, "lat": 24.46970, "lon": 39.60780, "pin": "approx", "area": "West side of the mosque"},
    {"name": "Maden Taiba Hotel", "city": "Madinah", "tier": "Budget", "stars": 4, "price": 420, "lat": 24.47229, "lon": 39.60847, "pin": "exact", "area": "Said Bin Al Musayyib Street"},
    {"name": "Swissotel Makkah", "city": "Makkah", "tier": "Luxury", "stars": 5, "price": 1500, "lat": 21.41870, "lon": 39.82540, "pin": "approx", "area": "Abraj Al Bait, next to the Haram"},
    {"name": "Hilton Suites Makkah", "city": "Makkah", "tier": "Comfort", "stars": 5, "price": 900, "lat": 21.42120, "lon": 39.82200, "pin": "approx", "area": "Jabal Omar, close to the Haram"},
    {"name": "Novotel Makkah Thakher City", "city": "Makkah", "tier": "Comfort", "stars": 4, "price": 480, "lat": 21.41400, "lon": 39.81200, "pin": "approx", "area": "Thakher — shuttle buses to the Haram"},
    {"name": "Park Inn by Radisson Makkah Aziziyah", "city": "Makkah", "tier": "Budget", "stars": 4, "price": 320, "lat": 21.40400, "lon": 39.86400, "pin": "approx", "area": "Aziziyah, near Mina — shuttle to the Haram"},
    {"name": "The Ritz-Carlton Jeddah", "city": "Jeddah", "tier": "Luxury", "stars": 5, "price": 1600, "lat": 21.55300, "lon": 39.13850, "pin": "approx", "area": "Al Hamra Corniche with private gardens"},
    {"name": "Hilton Jeddah", "city": "Jeddah", "tier": "Comfort", "stars": 5, "price": 750, "lat": 21.60479, "lon": 39.10889, "pin": "exact", "area": "North Corniche, sea views"},
    {"name": "The Venue Jeddah Corniche", "city": "Jeddah", "tier": "Budget", "stars": 4, "price": 450, "lat": 21.59600, "lon": 39.10950, "pin": "approx", "area": "Corniche, near the sea"},
    {"name": "Banyan Tree AlUla", "city": "AlUla", "tier": "Luxury", "stars": 5, "price": 4500, "lat": 26.55600, "lon": 37.86600, "pin": "approx", "area": "Villas in Ashar Valley"},
    {"name": "Shaden Resort", "city": "AlUla", "tier": "Comfort", "stars": 5, "price": 1400, "lat": 26.54400, "lon": 37.95600, "pin": "approx", "area": "Desert resort south of town"},
    {"name": "InterContinental Taif", "city": "Taif", "tier": "Comfort", "stars": 5, "price": 650, "lat": 21.37107, "lon": 40.46189, "pin": "exact", "area": "Airport Road, north Taif"},
    {"name": "Awaliv International Hotel", "city": "Taif", "tier": "Budget", "stars": 4, "price": 380, "lat": 21.28810, "lon": 40.41939, "pin": "exact", "area": "City center near Shubra Palace"},
    {"name": "Hilton Garden Inn Tabuk", "city": "NEOM", "tier": "Comfort", "stars": 4, "price": 450, "lat": 28.40275, "lon": 36.59417, "pin": "exact", "area": "Tabuk city — base for the region"},
    {"name": "Four Seasons Hotel Riyadh", "city": "Riyadh", "tier": "Luxury", "stars": 5, "price": 1400, "lat": 24.71104, "lon": 46.67336, "pin": "exact", "area": "Kingdom Centre, Olaya"},
    {"name": "Hilton Riyadh Hotel & Residences", "city": "Riyadh", "tier": "Comfort", "stars": 5, "price": 750, "lat": 24.78519, "lon": 46.72818, "pin": "exact", "area": "Eastern Ring Road"},
    {"name": "Radisson Blu Hotel Riyadh", "city": "Riyadh", "tier": "Comfort", "stars": 5, "price": 600, "lat": 24.75231, "lon": 46.72505, "pin": "exact", "area": "Riyadh Convention & Exhibition Center"},
    {"name": "Rotana Corniche", "city": "Dammam", "tier": "Comfort", "stars": 4, "price": 480, "lat": 26.44550, "lon": 50.11500, "pin": "approx", "area": "Dammam Corniche"},
    {"name": "Novotel Dammam Business Park", "city": "Dammam", "tier": "Comfort", "stars": 4, "price": 520, "lat": 26.40763, "lon": 50.13807, "pin": "exact", "area": "King Fahd Road business park"},
    {"name": "Carlton Al Moaibed Hotel", "city": "Dammam", "tier": "Comfort", "stars": 4, "price": 450, "lat": 26.28500, "lon": 50.19900, "pin": "approx", "area": "Dammam–Al Khobar business area"},
    {"name": "EASTYARD Dammam", "city": "Dammam", "tier": "Budget", "stars": 3, "price": 320, "lat": 26.42500, "lon": 50.09000, "pin": "approx", "area": "Modern rooms for short stays"},
    {"name": "Braira Dammam Hotel", "city": "Dammam", "tier": "Budget", "stars": 4, "price": 350, "lat": 26.45000, "lon": 50.10200, "pin": "approx", "area": "Near the city center"},
    {"name": "DoubleTree by Hilton Dhahran", "city": "Dhahran", "tier": "Comfort", "stars": 4, "price": 550, "lat": 26.30433, "lon": 50.17476, "pin": "exact", "area": "King Saud Road"},
    {"name": "Aloft by Marriott Dhahran", "city": "Dhahran", "tier": "Budget", "stars": 4, "price": 400, "lat": 26.29900, "lon": 50.15800, "pin": "approx", "area": "Near Ithra and the business parks"},
    {"name": "Kempinski Al Othman Hotel Al Khobar", "city": "Al Khobar", "tier": "Luxury", "stars": 5, "price": 900, "lat": 26.31900, "lon": 50.20500, "pin": "approx", "area": "Garden resort, north Al Khobar"},
    {"name": "Grand Hyatt Al Khobar", "city": "Al Khobar", "tier": "Luxury", "stars": 5, "price": 1000, "lat": 26.24700, "lon": 50.21600, "pin": "approx", "area": "Seafront with a private beach"},
    {"name": "Sofitel Al Khobar The Corniche", "city": "Al Khobar", "tier": "Luxury", "stars": 5, "price": 850, "lat": 26.29250, "lon": 50.22150, "pin": "approx", "area": "On the Corniche"},
    {"name": "Mövenpick Beach Resort Al Khobar", "city": "Al Khobar", "tier": "Luxury", "stars": 5, "price": 950, "lat": 26.22000, "lon": 50.20100, "pin": "approx", "area": "Beach resort, south Al Khobar"},
    {"name": "Le Meridien Al Khobar", "city": "Al Khobar", "tier": "Comfort", "stars": 5, "price": 600, "lat": 26.30102, "lon": 50.22369, "pin": "exact", "area": "City center near the Corniche"},
    {"name": "Hilton Garden Inn Al Khobar", "city": "Al Khobar", "tier": "Budget", "stars": 4, "price": 420, "lat": 26.30684, "lon": 50.17578, "pin": "exact", "area": "King Saud Road"},
    {"name": "Centro Corniche Al Khobar", "city": "Al Khobar", "tier": "Budget", "stars": 3, "price": 380, "lat": 26.30537, "lon": 50.22365, "pin": "exact", "area": "Prince Turki Street, Corniche"},
    {"name": "InterContinental Al Ahsa", "city": "Al-Ahsa", "tier": "Comfort", "stars": 5, "price": 550, "lat": 25.38755, "lon": 49.58187, "pin": "exact", "area": "Hofuf, near the oasis"},
    {"name": "Jubail Inn Hotel", "city": "Jubail", "tier": "Budget", "stars": 3, "price": 330, "lat": 27.00900, "lon": 49.65900, "pin": "approx", "area": "Jubail city"},
]

MEALS = [
    {"city": "Madinah", "dish": "Ajwa dates", "tip": "Buy them fresh at the date market near Quba Mosque."},
    {"city": "Madinah", "dish": "Hijazi breakfast", "tip": "Ful beans, tamees bread and sweet tea after Fajr."},
    {"city": "Makkah", "dish": "Saleeg", "tip": "Creamy Hijazi rice with chicken — comfort food after a long day."},
    {"city": "Makkah", "dish": "Mutabbaq", "tip": "Crispy stuffed bread sold fresh in the evenings."},
    {"city": "Jeddah", "dish": "Fresh Red Sea fish", "tip": "Pick your fish at a corniche restaurant, grilled or fried."},
    {"city": "Jeddah", "dish": "Al Baik", "tip": "The famous fried-chicken chain from Jeddah — expect a queue."},
    {"city": "AlUla", "dish": "AlUla citrus and dates", "tip": "Local farms sell oranges, lemons and dates in winter."},
    {"city": "Taif", "dish": "Taif pomegranates and grapes", "tip": "Buy fruit from roadside farm stalls in season."},
    {"city": "NEOM", "dish": "Fresh Gulf of Aqaba fish", "tip": "Small coastal restaurants grill the catch of the day."},
    {"city": "Riyadh", "dish": "Najdi kabsa and jareesh", "tip": "Try them in a traditional restaurant in Diriyah."},
    {"city": "Dammam", "dish": "Fish machboos", "tip": "Spiced rice with Gulf fish at a family restaurant."},
    {"city": "Al Khobar", "dish": "Luqaimat with karak tea", "tip": "Sweet fried dough with date syrup on the corniche."},
    {"city": "Al-Ahsa", "dish": "Hasawi red rice", "tip": "A local rice grown in the oasis, served with meat."},
    {"city": "Jubail", "dish": "Seafood platter", "tip": "Simple fish restaurants near the corniche are good value."},
]

# =============================================================================
# 2. TOURISM
# =============================================================================
TIERS_COMFORT = ["Budget", "Comfort", "Luxury"]
FOOD_PER_DAY = {"Budget": 90, "Comfort": 180, "Luxury": 380}       # SAR per traveler per day
LOCAL_TRANSPORT_PER_DAY = {"Budget": 30, "Comfort": 90, "Luxury": 220}  # when legs are not priced one by one
SLOTS = ["09:00", "16:30", "20:00"]  # morning, after the midday heat, evening

# =============================================================================
# 3. UMRAH
# =============================================================================
UMRAH_STEPS = [
    {"n": 1, "icon": "🤍", "title": "Ihram at the Miqat",
     "text": "Bathe, wear Ihram (two white sheets for men, modest clothes for women), make the intention before the Miqat and start the Talbiyah."},
    {"n": 2, "icon": "🕋", "title": "Tawaf — seven circuits",
     "text": "Walk seven times around the Kaaba, counter-clockwise, starting and ending at the Black Stone line."},
    {"n": 3, "icon": "🙏", "title": "Two rak'ahs and Zamzam",
     "text": "Pray two rak'ahs behind Maqam Ibrahim if there is space (anywhere in the mosque is fine), then drink Zamzam."},
    {"n": 4, "icon": "⛰️", "title": "Sa'i — Safa to Marwah",
     "text": "Walk seven times between Safa and Marwah, starting at Safa and finishing at Marwah."},
    {"n": 5, "icon": "✂️", "title": "Halq or Taqsir",
     "text": "Men shave the head or trim evenly; women cut a fingertip length from the end of their hair."},
    {"n": 6, "icon": "✅", "title": "Umrah complete",
     "text": "Ihram restrictions end. Thank Allah and keep making dua."},
]
HHR_STATIONS = [
    {"name": "Makkah", "note": "Al-Rusaifah station, about 15 minutes to Masjid al-Haram"},
    {"name": "Jeddah", "note": "Al-Sulaimaniyah station in central Jeddah"},
    {"name": "King Abdulaziz International Airport", "note": "Inside the airport"},
    {"name": "King Abdullah Economic City", "note": "Coastal city near Rabigh"},
    {"name": "Madinah", "note": "About 15 minutes by car to the Prophet's Mosque"},
]
HHR_FACTS = [
    "Top speed 300 km per hour on a line of about 450 km.",
    "Madinah to Makkah takes about 2 hours 15 minutes to 2 hours 45 minutes.",
    "Book early around Ramadan, school holidays and the Hajj season.",
    "The train does not stop at the Miqat: wear Ihram in Madinah or at Dhul-Hulayfah before boarding.",
]
RAWDAH_TIPS = [
    "Book your visit to Al-Rawdah Al-Sharifah in the official Nusuk app before you go.",
    "Men and women have separate time slots; arrive at the gate on your permit a little early.",
    "Follow the live slot rules and entry windows shown in the app on the day of booking — they change in busy seasons.",
]
PERMIT_TIPS = [
    "Umrah permits are issued through the official Nusuk platform (app or website).",
    "Choose your date and time slot and keep the QR code ready on your phone.",
    "Al-Rafeeq is an independent guide: always confirm the rules in the official app.",
]
# Journey template: (day, time, place id, title shown on the step)
UMRAH_TEMPLATE = [
    (1, "05:00", "nabawi", "Fajr at the Prophet's Mosque"),
    (1, "16:30", "safiyyah", "As-Safiyyah Museum and Park"),
    (2, "07:00", "quba", "Walk to Quba Mosque and pray two rak'ahs"),
    (2, "17:00", "uhud", "Mount Uhud and the Martyrs' Site"),
    (3, "08:00", "miqat_madinah", "Ihram at Dhul-Hulayfah and intention for Umrah"),
    (3, "10:00", "hhr_madinah", "Haramain train to Makkah"),
    (3, "15:00", "haram", "Tawaf, Sa'i and Halq — Umrah complete"),
    (4, "06:00", "jabal_nour", "Jabal al-Nour at sunrise"),
    (4, "17:00", "hira_district", "Hira Cultural District"),
]

# =============================================================================
# 4. HAJJ
# =============================================================================
HOLY_SITES = ["Mina", "Arafat", "Muzdalifah", "Jamarat", "Masjid al-Haram"]
HAJJ_STEPS = [
    {"day": 1, "date": "8 Dhul Hijjah", "name": "Day of Tarwiyah", "site": "Mina", "title": "Enter Ihram and go to Mina",
     "text": "Put on Ihram for Hajj, say the Talbiyah and travel to your camp. Pray Dhuhr to the next Fajr there, shortening four-rak'ah prayers."},
    {"day": 2, "date": "9 Dhul Hijjah", "name": "Day of Arafah", "site": "Arafat", "title": "Stand at Arafat",
     "text": "Move to Arafat after sunrise. Pray Dhuhr and Asr together, then spend the afternoon in dua until sunset — the main pillar of Hajj."},
    {"day": 2, "date": "9 Dhul Hijjah", "name": "Day of Arafah", "site": "Muzdalifah", "title": "Night at Muzdalifah",
     "text": "After sunset go to Muzdalifah, pray Maghrib and Isha together, rest, and pick up small pebbles."},
    {"day": 3, "date": "10 Dhul Hijjah", "name": "Day of Eid", "site": "Jamarat", "title": "Stone Jamrat al-Aqabah",
     "text": "Throw seven pebbles at the big pillar, saying Allahu Akbar with each one."},
    {"day": 3, "date": "10 Dhul Hijjah", "name": "Day of Eid", "site": "Mina", "title": "Sacrifice, then shave or trim",
     "text": "The sacrifice is usually arranged through the official Adahi program or your Hajj company. Then shave or trim; most Ihram rules end."},
    {"day": 3, "date": "10 Dhul Hijjah", "name": "Day of Eid", "site": "Masjid al-Haram", "title": "Tawaf al-Ifadah and Sa'i",
     "text": "A pillar of Hajj. You may delay it to the days of Tashreeq if the crowd is too heavy."},
    {"day": 4, "date": "11 Dhul Hijjah", "name": "First day of Tashreeq", "site": "Jamarat", "title": "Stone all three Jamarat",
     "text": "After midday, seven pebbles at each pillar in order: small, middle, big. Make dua after the first two."},
    {"day": 4, "date": "11 Dhul Hijjah", "name": "First day of Tashreeq", "site": "Mina", "title": "Night in Mina",
     "text": "Rest in your camp, drink plenty of water and follow your group leader's timetable."},
    {"day": 5, "date": "12 Dhul Hijjah", "name": "Second day of Tashreeq", "site": "Jamarat", "title": "Stone the three Jamarat again",
     "text": "Then you may leave Mina before sunset, or stay and stone again on the 13th."},
    {"day": 5, "date": "12 Dhul Hijjah", "name": "Second day of Tashreeq", "site": "Masjid al-Haram", "title": "Farewell Tawaf",
     "text": "The last act before leaving Makkah. May Allah accept your Hajj."},
]
HAJJ_TRANSPORT_TIPS = [
    "The Mashaaer Metro links Mina, Muzdalifah and Arafat. It runs only during Hajj, with the card from your Hajj company.",
    "Most pilgrims move by their company's buses: learn your bus number and gathering point.",
    "Private cars are not allowed inside the holy sites during Hajj — plan on metro, buses or walking paths.",
    "Walking routes are long (several kilometers). Wear broken-in sandals and carry an umbrella.",
    "Stoning times are scheduled for each group to avoid crowding — follow yours.",
]
HAJJ_CHECKLIST = [
    "Hajj permit and Nusuk card", "Passport and visa (copies on your phone)", "Two sets of Ihram clothes",
    "Broken-in sandals", "Umbrella, sunscreen and a cooling spray", "Personal medicines and a doctor's note",
    "Unscented soap and toiletries", "Small bag for the pebbles", "Power bank and charger", "Health profile and emergency card filled in",
]
# Day 1 = 8 Dhul Hijjah. Hajj 1448 AH is expected around 14 May 2027 (8 Dhul Hijjah) — moon sighting decides.
HAJJ_DEFAULT_START = "2027-05-14"
HAJJ_TEMPLATE = [
    (1, "09:00", "mina", "Enter Ihram and travel to your camp in Mina"),
    (2, "08:00", "arafat", "Stand at Arafat until sunset"),
    (2, "19:30", "muzdalifah", "Night at Muzdalifah — collect pebbles"),
    (3, "07:00", "jamarat", "Stone Jamrat al-Aqabah"),
    (3, "11:00", "mina", "Sacrifice, then shave or trim"),
    (3, "16:00", "haram", "Tawaf al-Ifadah and Sa'i"),
    (4, "14:00", "jamarat", "Stone all three Jamarat"),
    (5, "14:00", "jamarat", "Stone all three Jamarat again"),
    (5, "20:00", "haram", "Farewell Tawaf"),
]

# =============================================================================
# 5. BUSINESS
# =============================================================================
VISION_PILLARS = [
    {"icon": "🌱", "title": "A vibrant society", "text": "Culture, entertainment, sport and heritage — more reasons to live in and visit Saudi Arabia."},
    {"icon": "📈", "title": "A thriving economy", "text": "New industries, more private companies and more foreign investment."},
    {"icon": "🏛️", "title": "An ambitious nation", "text": "Faster, digital government services and efficient institutions."},
]
GROWTH_SECTORS = ["Tourism and hospitality", "Technology and AI", "Logistics", "Mining", "Renewable energy",
                  "Entertainment and sport", "Financial services", "Health care"]
BUSINESS_HUBS = [
    {"city": "Riyadh", "hub": "King Abdullah Financial District (KAFD)", "place": "kafd",
     "why": "The capital and the center of finance, government and regional headquarters.",
     "sectors": "Finance, consulting, technology, government contracts",
     "tip": "The Riyadh Metro has a major station inside KAFD — often faster than driving at rush hour."},
    {"city": "Jeddah", "hub": "Jeddah Islamic Port and city center", "place": "jeddah_port",
     "why": "The Red Sea trade gateway.", "sectors": "Trade, logistics, retail, Hajj and Umrah services",
     "tip": "Many family-owned trading houses are based here — relationships matter."},
    {"city": "Dammam", "hub": "Eastern Province business corridor", "place": "sar_dammam",
     "why": "The energy heartland with King Abdulaziz Port.", "sectors": "Energy, petrochemicals, manufacturing, logistics",
     "tip": "Stay in Al Khobar for easy access to Dammam, Dhahran and the causeway to Bahrain."},
    {"city": "Dhahran", "hub": "Dhahran Techno Valley", "place": "dtv",
     "why": "Home of Saudi Aramco and a research park beside KFUPM.", "sectors": "Energy technology, research, engineering",
     "tip": "Security checks at large company sites take time — arrive 20 minutes early."},
    {"city": "Madinah", "hub": "Knowledge Economic City area", "place": "hhr_madinah",
     "why": "A growing district for knowledge-based business near the Haramain station.", "sectors": "Hospitality, heritage tourism, education",
     "tip": "Hospitality demand follows the Umrah seasons."},
    {"city": "AlUla", "hub": "Royal Commission for AlUla projects", "place": "alula_oldtown",
     "why": "A heritage and tourism destination still being developed.", "sectors": "Luxury tourism, hospitality, events",
     "tip": "Flights are limited — book early in winter."},
    {"city": "NEOM", "hub": "NEOM region", "place": "neom_airport",
     "why": "A giant new development on the Red Sea.", "sectors": "Construction, tourism, renewable energy",
     "tip": "Visits usually need an invitation from a project team."},
]
TRAVEL_LINKS = [
    {"route": "Riyadh ↔ Dammam", "mode": "SAR East Train", "time": "about 4 hours", "note": "Stops at Hofuf (Al-Ahsa) and Abqaiq."},
    {"route": "Dammam ↔ Al-Ahsa", "mode": "SAR East Train", "time": "about 1 hour 20 minutes", "note": "Easy day trip to Al-Qarah Mountain."},
    {"route": "Jeddah ↔ Makkah ↔ Madinah", "mode": "Haramain High-Speed Railway", "time": "Jeddah–Madinah about 2 hours", "note": "Jeddah airport has its own station."},
    {"route": "Riyadh ↔ Jeddah", "mode": "Domestic flight", "time": "about 1 hour 45 minutes", "note": "Many daily flights."},
    {"route": "Riyadh ↔ AlUla", "mode": "Domestic flight", "time": "about 1 hour 45 minutes", "note": "Fewer flights — book early."},
]
ETIQUETTE = [
    {"icon": "🤝", "title": "Relationships before contracts", "text": "First meetings are for getting to know each other. Trust comes first."},
    {"icon": "☕", "title": "Accept Arabic coffee and dates", "text": "Take the cup with your right hand; gently shake it when you have had enough."},
    {"icon": "⏳", "title": "Be patient with decisions", "text": "Senior leaders often decide. Follow up politely."},
    {"icon": "⏰", "title": "Be punctual yourself", "text": "Arrive on time even if the meeting starts a little later."},
    {"icon": "🕌", "title": "Plan around the five daily prayers", "text": "Offices pause for about 20–30 minutes at prayer times. Check that day's prayer times."},
    {"icon": "🗓️", "title": "Mind the weekend and Ramadan", "text": "The weekend is Friday and Saturday. In Ramadan meetings often move to the evening."},
]
PER_DIEM = {"Budget": 450, "Comfort": 900, "Luxury": 1800}  # hotel + meals + local transport per day

# =============================================================================
# 6. SAFETY
# =============================================================================
EMERGENCY_NUMBERS = [  # number, label, detail
    ("911", "Unified emergency", "Police, ambulance, civil defense — Makkah, Madinah, Riyadh and Eastern Province"),
    ("997", "Saudi Red Crescent ambulance", "Medical emergencies everywhere"),
    ("998", "Civil Defense", "Fire, floods, rescue"),
    ("999", "Police", "Where 911 is not available"),
    ("993", "Traffic Police", "Road accidents and traffic"),
    ("996", "Road Security", "Help on intercity highways"),
    ("937", "Ministry of Health · 24h", "Medical advice; find a hospitalised relative during Hajj"),
    ("1966", "Hajj & Umrah care · 24h", "Multilingual pilgrim care — from abroad +966 92 000 2814"),
    ("930", "Tourist care", "Help for visitors"),
    ("992", "Passports (Jawazat)", "Passport and visa matters"),
    ("920000560", "Najm", "Minor insured car accidents"),
]
REGIONS_WITH_911 = {"Makkah", "Madinah", "Riyadh", "Dammam", "Dhahran", "Al Khobar", "Al-Ahsa", "Jubail", "Jeddah", "Taif"}
CONDITIONS = ["Anemia", "Dizziness or fainting", "Diabetes", "High blood pressure", "Heart condition", "Asthma",
              "Epilepsy", "Kidney disease", "Pregnancy", "Limited mobility", "Severe allergy"]
BLOOD_TYPES = ["Not set", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
SOS_LINES = [  # English source (translated to the user's language) + Arabic for people nearby
    ("I need help. Please call an ambulance (997).", "أحتاج مساعدة. من فضلك اتصل بالإسعاف ٩٩٧."),
    ("I feel dizzy and may faint. Please help me sit in the shade.", "أشعر بدوخة وقد يُغمى عليّ. ساعدني أجلس في الظل من فضلك."),
    ("I am lost. Please take me to my hotel or camp.", "أنا تائه. من فضلك ساعدني أرجع إلى فندقي أو مخيمي."),
    ("I have lost a child. Please help me find them.", "فقدتُ طفلاً. من فضلك ساعدني في العثور عليه."),
    ("Please call my family on the number below.", "من فضلك اتصل بعائلتي على الرقم المكتوب."),
]
PHRASES = [  # English, Arabic, how to say it
    ("Hello, peace be upon you.", "السلام عليكم", "As-salamu alaykum"),
    ("Thank you very much.", "شكراً جزيلاً", "Shukran jazeelan"),
    ("Where is the hospital?", "أين المستشفى؟", "Ayna al-mustashfa?"),
    ("Where is my camp?", "أين مخيمي؟", "Ayna mukhayyami?"),
    ("I need water.", "أحتاج ماء", "Ahtaju maa'"),
    ("How much is this?", "بكم هذا؟", "Bikam hatha?"),
    ("Please take me to this hotel.", "من فضلك خذني إلى هذا الفندق", "Min fadlak khudhni ila hatha al-funduq"),
    ("Which way to the Haram?", "أين طريق الحرم؟", "Ayna tareeq al-haram?"),
]

# =============================================================================
# 7. MEDIA (Wikimedia Commons — credit shown under each item)
# =============================================================================
COMMONS = "https://upload.wikimedia.org/wikipedia/commons/"
VIDEOS = [
    {"title": "Masjid al-Haram in 4K", "city": "Makkah", "place": "haram",
     "url": COMMONS + "transcoded/f/f4/Great_Mosque_of_Mecca_%284k_video%29_-_May_27%2C_2014.webm/Great_Mosque_of_Mecca_%284k_video%29_-_May_27%2C_2014.webm.480p.vp9.webm",
     "page": "https://commons.wikimedia.org/wiki/File:Great_Mosque_of_Mecca_(4k_video)_-_May_27,_2014.webm", "by": "SHeGaRDeQ8i", "lic": "CC BY 3.0"},
    {"title": "The Kaaba at night", "city": "Makkah", "place": "haram",
     "url": COMMONS + "transcoded/3/37/Kaaba_at_Night_%28video%29_-_Sep_28%2C_2016.webm/Kaaba_at_Night_%28video%29_-_Sep_28%2C_2016.webm.480p.vp9.webm",
     "page": "https://commons.wikimedia.org/wiki/File:Kaaba_at_Night_(video)_-_Sep_28,_2016.webm", "by": "Hamza Khan", "lic": "CC BY 3.0"},
    {"title": "A step-by-step guide to Hajj", "city": "Makkah", "place": "mina",
     "url": COMMONS + "transcoded/e/e9/A_Step_by_Step_Guide_to_Hajj_%28Islamic_pilgrimages%29.webm/A_Step_by_Step_Guide_to_Hajj_%28Islamic_pilgrimages%29.webm.480p.vp9.webm",
     "page": "https://commons.wikimedia.org/wiki/File:A_Step_by_Step_Guide_to_Hajj_(Islamic_pilgrimages).webm", "by": "Darussalam Publishers & Distributors", "lic": "CC BY 3.0"},
]
PHOTOS = {  # key -> (Commons thumbnail URL, credit) ; media/img/<key>.jpg is used when present (offline)
    "alula_rock_hero": ("https://upload.wikimedia.org/wikipedia/commons/thumb/f/f6/Elephant_rock%2C_Al-%27Ula_%282024%29.jpg/1280px-Elephant_rock%2C_Al-%27Ula_%282024%29.jpg", "Saudi Press Agency · CC BY-SA 4.0"),
    "kaaba": ("https://upload.wikimedia.org/wikipedia/commons/thumb/6/63/Kaaba%2C_Makkah3.jpg/1280px-Kaaba%2C_Makkah3.jpg", "Moataz Egbaria · CC BY-SA 3.0"),
    "arafat": ("https://upload.wikimedia.org/wikipedia/commons/thumb/e/ef/Jabal-e-Rehmat_%28Mount_of_Mercy%29_Mount_Arafat.jpg/960px-Jabal-e-Rehmat_%28Mount_of_Mercy%29_Mount_Arafat.jpg", "Fahad Faisal · CC BY-SA 4.0"),
    "mina": ("https://upload.wikimedia.org/wikipedia/commons/thumb/0/00/Mina%27s_tents.JPG/1280px-Mina%27s_tents.JPG", "Arisdp · CC BY-SA 3.0"),
    "nabawi": ("https://upload.wikimedia.org/wikipedia/commons/thumb/0/0c/Masjid_Nabawi_The_Prophet%27s_Mosque%2C_Madina.jpg/1280px-Masjid_Nabawi_The_Prophet%27s_Mosque%2C_Madina.jpg", "Muhammad Mahdi Karim · GFDL 1.2"),
    "nabawi_umbrellas": ("https://upload.wikimedia.org/wikipedia/commons/thumb/c/c6/Umbrellas_at_Prophet%27s_Mosque_in_Medina.jpg/1280px-Umbrellas_at_Prophet%27s_Mosque_in_Medina.jpg", "Ahmed Sadoon · CC BY 2.0"),
    "nabawi_dusk": ("https://upload.wikimedia.org/wikipedia/commons/thumb/1/18/Masjid_Nabawi._Medina%2C_Saudi_Arabia-2.jpg/960px-Masjid_Nabawi._Medina%2C_Saudi_Arabia-2.jpg", "Vago · Public domain"),
    "quba": ("https://upload.wikimedia.org/wikipedia/commons/thumb/d/d4/Quba_Mosque_%282024%29.jpg/960px-Quba_Mosque_%282024%29.jpg", "Kaliper1 · CC BY-SA 4.0"),
    "kafd_night": ("https://upload.wikimedia.org/wikipedia/commons/thumb/8/86/King_Abdullah_Financial_District_%28KAFD%29%2C_Riyadh%2C_Saudi_Arabia%2C_2026.jpg/1280px-King_Abdullah_Financial_District_%28KAFD%29%2C_Riyadh%2C_Saudi_Arabia%2C_2026.jpg", "Wikimedia Commons · CC BY-SA 4.0"),
    "haramain_train": ("https://upload.wikimedia.org/wikipedia/commons/3/31/Talgo_350_SRO.jpg", "FlyAkwa · CC BY-SA 4.0"),
    "jeddah_old": ("https://upload.wikimedia.org/wikipedia/commons/thumb/e/ec/Old_Jeddah_-_55362214124.jpg/960px-Old_Jeddah_-_55362214124.jpg", "xiquinhosilva · CC BY 4.0"),
    "hegra": ("https://upload.wikimedia.org/wikipedia/commons/thumb/e/e0/Qasr_al-Farid%2C_Hegra_%28Madain_Salih%29%2C_1st_cent._CE%2C_Saudi_Arabia_%2825%29.jpg/960px-Qasr_al-Farid%2C_Hegra_%28Madain_Salih%29%2C_1st_cent._CE%2C_Saudi_Arabia_%2825%29.jpg", "Richard Mortel · CC BY 2.0"),
    "hada_road": ("https://upload.wikimedia.org/wikipedia/commons/thumb/c/c3/Al-Hada_mountain_road%2C_al-Taif%2C_Saudi_Arabia_%283%29.jpg/960px-Al-Hada_mountain_road%2C_al-Taif%2C_Saudi_Arabia_%283%29.jpg", "Richard Mortel · CC BY 2.0"),
    "riyadh_dusk": ("https://upload.wikimedia.org/wikipedia/commons/thumb/2/20/Riyadh_Skyline.jpg/1280px-Riyadh_Skyline.jpg", "B.alotaby · CC BY-SA 4.0"),
    "alula_oldtown": ("https://upload.wikimedia.org/wikipedia/commons/thumb/9/93/Al_Ula_old_town%2C_Saudi_Arabia_2011.jpg/960px-Al_Ula_old_town%2C_Saudi_Arabia_2011.jpg", "Pteropus conspicillatus · CC BY-SA 3.0"),
    "taif_roses": ("https://upload.wikimedia.org/wikipedia/commons/thumb/7/75/%D8%AD%D8%B5%D8%A7%D8%AF_%D8%A7%D9%84%D9%88%D8%B1%D8%AF_%D8%A7%D9%84%D8%B7%D8%A7%D8%A6%D9%81%D9%8A_%D9%81%D9%8A_%D8%A7%D9%84%D8%B3%D8%B9%D9%88%D8%AF%D9%8A%D8%A9_%D8%B3%D9%86%D8%A9_2026%D9%85.jpg/960px-%D8%AD%D8%B5%D8%A7%D8%AF_%D8%A7%D9%84%D9%88%D8%B1%D8%AF_%D8%A7%D9%84%D8%B7%D8%A7%D8%A6%D9%81%D9%8A_%D9%81%D9%8A_%D8%A7%D9%84%D8%B3%D8%B9%D9%88%D8%AF%D9%8A%D8%A9_%D8%B3%D9%86%D8%A9_2026%D9%85.jpg", "Saudi Press Agency · CC BY-SA 4.0"),
}
CITY_PHOTO = {"Madinah": "nabawi", "Makkah": "kaaba", "Jeddah": "jeddah_old", "AlUla": "alula_rock_hero", "Taif": "taif_roses",
              "NEOM": "hada_road", "Riyadh": "riyadh_dusk", "Dammam": "kafd_night", "Dhahran": "kafd_night",
              "Al Khobar": "kafd_night", "Al-Ahsa": "hegra", "Jubail": "jeddah_old"}

# =============================================================================
# 8. ROUTES — presets for the map panel in each mode: (origin id, destination id, transport)
# =============================================================================
ROUTE_PRESETS = {
    "tourism": [("nabawi", "quba", "walk"), ("quba", "med_airport", "car"), ("balad", "fountain", "car"),
                ("alula_oldtown", "elephant_rock", "car"), ("sar_dammam", "qarah", "bus")],
    "umrah": [("hhr_madinah", "hhr_makkah", "bus"), ("jed_airport", "haram", "car"), ("hhr_makkah", "haram", "car"),
              ("nabawi", "quba", "walk"), ("miqat_madinah", "hhr_madinah", "car")],
    "hajj": [("haram", "mina", "bus"), ("mina", "arafat", "bus"), ("arafat", "muzdalifah", "walk"),
             ("muzdalifah", "jamarat", "walk"), ("jamarat", "haram", "walk")],
    "business": [("ruh_airport", "kafd", "car"), ("sar_riyadh", "kafd", "car"), ("dmm_airport", "dtv", "car"),
                 ("jed_airport", "jeddah_port", "car"), ("sar_riyadh", "sar_dammam", "bus")],
}


# =============================================================================
# Lookups and the list of strings the translation tool should translate
# =============================================================================
PLACE_BY_ID = {p["id"]: p for p in PLACES}


def places_in(city=None, kind=None):
    out = []
    for p in PLACES:
        if (city is None or p["city"] == city) and (kind is None or p["kind"] == kind):
            out.append(p)
    return out


def hotels_in(city):
    return [h for h in HOTELS if h["city"] == city]


def translatable():
    """Every content string that is shown to travelers (used by tools/build_locales.py)."""
    out = []
    for name, c in CITIES.items():
        out += [name, c["blurb"], c["best_time"], c["weather"], c["pack"]]
    out += REGIONS + INTERESTS + TIERS_COMFORT + HOLY_SITES + GROWTH_SECTORS + HHR_FACTS + RAWDAH_TIPS + PERMIT_TIPS
    out += HAJJ_TRANSPORT_TIPS + HAJJ_CHECKLIST + CONDITIONS
    for p in PLACES:
        out += [p["name"], p["tip"], p["hours"]]
    for h in HOTELS:
        out.append(h["area"])
    for m in MEALS:
        out += [m["dish"], m["tip"]]
    for s in UMRAH_STEPS:
        out += [s["title"], s["text"]]
    for s in HHR_STATIONS:
        out += [s["name"], s["note"]]
    for _, _, _, title in UMRAH_TEMPLATE + HAJJ_TEMPLATE:
        out.append(title)
    for s in HAJJ_STEPS:
        out += [s["date"], s["name"], s["title"], s["text"]]
    for p in VISION_PILLARS + ETIQUETTE:
        out += [p["title"], p["text"]]
    for h in BUSINESS_HUBS:
        out += [h["hub"], h["why"], h["sectors"], h["tip"]]
    for l in TRAVEL_LINKS:
        out += [l["mode"], l["time"], l["note"]]
    for n, label, detail in EMERGENCY_NUMBERS:
        out += [label, detail]
    for en, _ar in SOS_LINES:
        out.append(en)
    for en, _ar, _say in PHRASES:
        out.append(en)
    for v in VIDEOS:
        out.append(v["title"])
    seen, result = set(), []
    for s in out:
        if s and s not in seen:
            seen.add(s)
            result.append(s)
    return result
