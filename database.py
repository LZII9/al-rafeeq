"""
database.py — Al-Rafeeq's SQLite storage (rafeek.db next to app.py).

Everything a traveler builds is saved here: the account (or guest profile), the health profile for emergencies,
trips with step-by-step progress and alarms, reviews and recommendations, points, vouchers, places that users
added, questions asked to the assistant, and caches for routes and translations.

Each function opens its own short connection, so it is safe with Streamlit's many threads.
Passwords are stored only as salted PBKDF2-SHA256 hashes.
"""
from __future__ import annotations

import datetime as dt
import functools
import hashlib
import hmac
import json
import os
import pathlib
import secrets
import sqlite3
from contextlib import contextmanager

try:
    APP_DIR = pathlib.Path(__file__).resolve().parent
except NameError:
    APP_DIR = pathlib.Path.cwd()
DB_PATH = pathlib.Path(os.environ.get("RAFEEK_DB", str(APP_DIR / "rafeek.db")))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE COLLATE NOCASE, password_hash TEXT,
  full_name TEXT DEFAULT '', lang TEXT DEFAULT 'en', points INTEGER DEFAULT 0, is_guest INTEGER DEFAULT 1,
  share_health_ai INTEGER DEFAULT 0, created_at TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER, created_at TEXT, expires_at TEXT);
CREATE TABLE IF NOT EXISTS medical(
  user_id INTEGER PRIMARY KEY, blood_type TEXT DEFAULT 'Not set', conditions TEXT DEFAULT '[]', allergies TEXT DEFAULT '',
  medications TEXT DEFAULT '', notes TEXT DEFAULT '', contact_name TEXT DEFAULT '', contact_phone TEXT DEFAULT '',
  group_name TEXT DEFAULT '', camp TEXT DEFAULT '', hotel TEXT DEFAULT '', nationality TEXT DEFAULT '', updated_at TEXT);
CREATE TABLE IF NOT EXISTS trips(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, mode TEXT, title TEXT, city TEXT, start_date TEXT,
  days INTEGER, travelers INTEGER DEFAULT 1, budget INTEGER DEFAULT 0, tier TEXT DEFAULT 'Comfort',
  transport TEXT DEFAULT 'car', interests TEXT DEFAULT '[]', hotel TEXT DEFAULT '', stops TEXT DEFAULT '[]',
  current_index INTEGER DEFAULT 0, status TEXT DEFAULT 'active', alarm_at TEXT DEFAULT '', alarm_note TEXT DEFAULT '',
  alarm_done INTEGER DEFAULT 0, rewarded INTEGER DEFAULT 0, rated INTEGER DEFAULT 0, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS reviews(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, place TEXT, city TEXT, stars INTEGER, pros TEXT DEFAULT '',
  comment TEXT DEFAULT '', video_url TEXT DEFAULT '', author TEXT DEFAULT '', lang TEXT DEFAULT 'en', created_at TEXT);
CREATE TABLE IF NOT EXISTS supports(user_id INTEGER, place TEXT, created_at TEXT, PRIMARY KEY(user_id, place));
CREATE TABLE IF NOT EXISTS points_log(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, points INTEGER, reason TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS claims(user_id INTEGER, kind TEXT, ref TEXT, created_at TEXT, PRIMARY KEY(user_id, kind, ref));
CREATE TABLE IF NOT EXISTS vouchers(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, partner TEXT, code TEXT, percent INTEGER, cost INTEGER, created_at TEXT);
CREATE TABLE IF NOT EXISTS custom_places(
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, city TEXT, tags TEXT DEFAULT '[]', lat REAL, lon REAL,
  ticket INTEGER DEFAULT 0, visit INTEGER DEFAULT 60, tip TEXT DEFAULT '', added_by INTEGER, created_at TEXT);
CREATE TABLE IF NOT EXISTS queries(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, lang TEXT, question TEXT, intent TEXT, source TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY, value TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS ix_trips_user ON trips(user_id, status);
CREATE INDEX IF NOT EXISTS ix_reviews_place ON reviews(place);
"""

TIERS = [  # minimum points, name, discount %, icon
    (0, "Explorer", 0, "🧭"),
    (100, "Silver Rafeeq", 10, "🥈"),
    (200, "Gold Rafeeq", 20, "🥇"),
]
VOUCHERS = [  # partner (demo), percent, cost in points
    ("Partner hotels (demo)", 10, 100),
    ("Haramain & city transport partners (demo)", 15, 150),
    ("Museums & tours partners (demo)", 20, 80),
]


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def _connect() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


@contextmanager
def db():
    con = _connect()
    try:
        yield con
        con.commit()
    finally:
        con.close()


@functools.lru_cache(maxsize=4)
def init_db(path: str = str(DB_PATH)) -> bool:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as con:
        try:
            con.execute("PRAGMA journal_mode=WAL")
        except sqlite3.DatabaseError:
            pass
        con.executescript(SCHEMA)
    return True


def _row(r) -> dict | None:
    return dict(r) if r is not None else None


# -----------------------------------------------------------------------------
# Accounts, guests and sessions
# -----------------------------------------------------------------------------
def hash_password(password: str, salt: str | None = None, rounds: int = 200_000) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), rounds).hex()
    return f"pbkdf2${rounds}${salt}${digest}"


def check_password(password: str, stored: str | None) -> bool:
    try:
        _, rounds, salt, digest = (stored or "").split("$")
        test = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(rounds)).hex()
        return hmac.compare_digest(test, digest)
    except Exception:
        return False


def create_guest(lang: str = "en") -> int:
    with db() as con:
        cur = con.execute("INSERT INTO users(lang, is_guest, created_at, last_seen) VALUES(?,?,?,?)", (lang, 1, now(), now()))
        return int(cur.lastrowid)


def get_user(uid: int) -> dict | None:
    with db() as con:
        return _row(con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone())


def update_user(uid: int, **fields) -> None:
    allowed = {"full_name", "lang", "share_health_ai", "last_seen"}
    items = [(k, v) for k, v in fields.items() if k in allowed]
    if not items:
        return
    with db() as con:
        con.execute(f"UPDATE users SET {', '.join(k + '=?' for k, _ in items)} WHERE id=?", [v for _, v in items] + [uid])


def username_taken(username: str) -> bool:
    with db() as con:
        return con.execute("SELECT 1 FROM users WHERE username=? COLLATE NOCASE", (username.strip(),)).fetchone() is not None


def register(guest_id: int, username: str, password: str, full_name: str = "") -> tuple[bool, str]:
    """Turn the current guest profile into a real account — all guest data stays."""
    username = username.strip()
    if len(username) < 3 or not username.replace("_", "").replace(".", "").isalnum():
        return False, "Username: at least 3 letters or numbers (dot and underscore allowed)."
    if len(password) < 6:
        return False, "Password: at least 6 characters."
    if username_taken(username):
        return False, "This username is taken."
    with db() as con:
        con.execute("UPDATE users SET username=?, password_hash=?, full_name=?, is_guest=0 WHERE id=?",
                    (username, hash_password(password), full_name.strip(), guest_id))
    return True, "Account created."


def login(username: str, password: str) -> int | None:
    with db() as con:
        row = con.execute("SELECT id, password_hash FROM users WHERE username=? COLLATE NOCASE", (username.strip(),)).fetchone()
    if row and check_password(password, row["password_hash"]):
        return int(row["id"])
    return None


def merge_guest(guest_id: int, user_id: int) -> None:
    """Move a guest's trips, reviews, points and health profile into the account they just signed in to."""
    if guest_id == user_id:
        return
    with db() as con:
        g = con.execute("SELECT points, is_guest FROM users WHERE id=?", (guest_id,)).fetchone()
        if not g or not g["is_guest"]:
            return
        for table in ("trips", "reviews", "points_log", "vouchers"):
            con.execute(f"UPDATE {table} SET user_id=? WHERE user_id=?", (user_id, guest_id))
        for table in ("supports", "claims"):
            con.execute(f"UPDATE OR IGNORE {table} SET user_id=? WHERE user_id=?", (user_id, guest_id))
            con.execute(f"DELETE FROM {table} WHERE user_id=?", (guest_id,))
        if con.execute("SELECT 1 FROM medical WHERE user_id=?", (user_id,)).fetchone() is None:
            con.execute("UPDATE medical SET user_id=? WHERE user_id=?", (user_id, guest_id))
        con.execute("DELETE FROM medical WHERE user_id=?", (guest_id,))
        con.execute("UPDATE users SET points = points + ? WHERE id=?", (g["points"] or 0, user_id))
        con.execute("DELETE FROM sessions WHERE user_id=?", (guest_id,))
        con.execute("DELETE FROM users WHERE id=?", (guest_id,))


def create_session(uid: int, days: int = 180) -> str:
    token = secrets.token_urlsafe(32)
    with db() as con:
        con.execute("INSERT INTO sessions VALUES(?,?,?,?)",
                    (token, uid, now(), (dt.datetime.now() + dt.timedelta(days=days)).isoformat(timespec="seconds")))
    return token


def user_for_session(token: str | None) -> int | None:
    if not token or len(token) < 20:
        return None
    with db() as con:
        row = con.execute("SELECT user_id, expires_at FROM sessions WHERE token=?", (token,)).fetchone()
    if row and row["expires_at"] > now():
        return int(row["user_id"])
    return None


def end_session(token: str | None) -> None:
    if token:
        with db() as con:
            con.execute("DELETE FROM sessions WHERE token=?", (token,))


# -----------------------------------------------------------------------------
# Points, tiers, check-ins, vouchers
# -----------------------------------------------------------------------------
def tier_for(points: int) -> dict:
    current = TIERS[0]
    for tier in TIERS:
        if points >= tier[0]:
            current = tier
    nxt = next((t for t in TIERS if t[0] > points), None)
    span = (nxt[0] - current[0]) if nxt else 1
    return {"name": current[1], "discount": current[2], "icon": current[3],
            "next_name": nxt[1] if nxt else None, "next_at": nxt[0] if nxt else None,
            "to_next": (nxt[0] - points) if nxt else 0, "next_discount": nxt[2] if nxt else current[2],
            "progress": min(1.0, (points - current[0]) / span) if nxt else 1.0}


def award(uid: int, points: int, reason: str, claim: tuple[str, str] | None = None) -> bool:
    """Give points once. With claim=(kind, ref) the same reward can never be claimed twice."""
    with db() as con:
        if claim:
            cur = con.execute("INSERT OR IGNORE INTO claims VALUES(?,?,?,?)", (uid, claim[0], str(claim[1]), now()))
            if cur.rowcount == 0:
                return False
        con.execute("UPDATE users SET points = points + ? WHERE id=?", (int(points), uid))
        con.execute("INSERT INTO points_log(user_id, points, reason, created_at) VALUES(?,?,?,?)", (uid, int(points), reason[:120], now()))
    return True


def points_log(uid: int, limit: int = 12) -> list[dict]:
    with db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM points_log WHERE user_id=? ORDER BY id DESC LIMIT ?", (uid, limit))]


def checked_in(uid: int, day: str) -> bool:
    with db() as con:
        return con.execute("SELECT 1 FROM claims WHERE user_id=? AND kind='checkin' AND ref=?", (uid, day)).fetchone() is not None


def checkin_streak(uid: int, today: dt.date) -> int:
    with db() as con:
        days = {r["ref"] for r in con.execute("SELECT ref FROM claims WHERE user_id=? AND kind='checkin'", (uid,))}
    count, day = 0, today
    if day.isoformat() not in days:
        day -= dt.timedelta(days=1)
    while day.isoformat() in days:
        count += 1
        day -= dt.timedelta(days=1)
    return count


def redeem(uid: int, partner: str, percent: int, cost: int) -> str | None:
    with db() as con:
        row = con.execute("SELECT points FROM users WHERE id=?", (uid,)).fetchone()
        if not row or row["points"] < cost:
            return None
        code = "RFQ-" + secrets.token_hex(3).upper() + f"-{percent}"
        con.execute("UPDATE users SET points = points - ? WHERE id=?", (cost, uid))
        con.execute("INSERT INTO points_log(user_id, points, reason, created_at) VALUES(?,?,?,?)", (uid, -cost, f"Voucher: {partner}", now()))
        con.execute("INSERT INTO vouchers(user_id, partner, code, percent, cost, created_at) VALUES(?,?,?,?,?,?)",
                    (uid, partner, code, percent, cost, now()))
    return code


def vouchers(uid: int) -> list[dict]:
    with db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM vouchers WHERE user_id=? ORDER BY id DESC", (uid,))]


# -----------------------------------------------------------------------------
# Health profile (user-declared, for emergency responders only)
# -----------------------------------------------------------------------------
MEDICAL_FIELDS = ["blood_type", "conditions", "allergies", "medications", "notes", "contact_name", "contact_phone",
                  "group_name", "camp", "hotel", "nationality"]


def get_medical(uid: int) -> dict:
    with db() as con:
        row = _row(con.execute("SELECT * FROM medical WHERE user_id=?", (uid,)).fetchone())
    if not row:
        row = {k: "" for k in MEDICAL_FIELDS}
        row["blood_type"], row["conditions"] = "Not set", "[]"
    try:
        row["conditions"] = json.loads(row.get("conditions") or "[]")
    except Exception:
        row["conditions"] = []
    return row


def save_medical(uid: int, data: dict) -> None:
    values = {k: data.get(k, "") for k in MEDICAL_FIELDS}
    values["conditions"] = json.dumps(list(data.get("conditions") or []), ensure_ascii=False)
    with db() as con:
        con.execute(
            f"INSERT INTO medical(user_id, {', '.join(MEDICAL_FIELDS)}, updated_at) VALUES(?, {', '.join('?' * len(MEDICAL_FIELDS))}, ?) "
            f"ON CONFLICT(user_id) DO UPDATE SET {', '.join(k + '=excluded.' + k for k in MEDICAL_FIELDS)}, updated_at=excluded.updated_at",
            [uid] + [values[k] for k in MEDICAL_FIELDS] + [now()])


# -----------------------------------------------------------------------------
# Trips (stops = list of dicts with day, time, name, lat, lon, city, ticket, done)
# -----------------------------------------------------------------------------
TRIP_JSON = ("interests", "stops")


def _trip(row) -> dict | None:
    if row is None:
        return None
    trip = dict(row)
    for key in TRIP_JSON:
        try:
            trip[key] = json.loads(trip.get(key) or "[]")
        except Exception:
            trip[key] = []
    try:
        trip["hotel"] = json.loads(trip["hotel"]) if trip.get("hotel") else None
    except Exception:
        trip["hotel"] = None
    return trip


def save_trip(uid: int, trip: dict) -> int:
    fields = {
        "mode": trip.get("mode", "tourism"), "title": trip.get("title", ""), "city": trip.get("city", ""),
        "start_date": trip.get("start_date", ""), "days": int(trip.get("days", 1)), "travelers": int(trip.get("travelers", 1)),
        "budget": int(trip.get("budget", 0)), "tier": trip.get("tier", "Comfort"), "transport": trip.get("transport", "car"),
        "interests": json.dumps(trip.get("interests", []), ensure_ascii=False),
        "hotel": json.dumps(trip["hotel"], ensure_ascii=False) if trip.get("hotel") else "",
        "stops": json.dumps(trip.get("stops", []), ensure_ascii=False), "current_index": int(trip.get("current_index", 0)),
        "status": trip.get("status", "active"), "alarm_at": trip.get("alarm_at", ""), "alarm_note": trip.get("alarm_note", ""),
        "alarm_done": int(trip.get("alarm_done", 0)), "rewarded": int(trip.get("rewarded", 0)), "rated": int(trip.get("rated", 0)),
    }
    with db() as con:
        if trip.get("id"):
            con.execute(f"UPDATE trips SET {', '.join(k + '=?' for k in fields)}, updated_at=? WHERE id=? AND user_id=?",
                        list(fields.values()) + [now(), trip["id"], uid])
            return int(trip["id"])
        if fields["status"] == "active":  # one active trip per mode
            con.execute("UPDATE trips SET status='paused', updated_at=? WHERE user_id=? AND mode=? AND status='active'",
                        (now(), uid, fields["mode"]))
        cur = con.execute(f"INSERT INTO trips(user_id, {', '.join(fields)}, created_at, updated_at) VALUES(?, {', '.join('?' * len(fields))}, ?, ?)",
                          [uid] + list(fields.values()) + [now(), now()])
        return int(cur.lastrowid)


def get_trip(uid: int, trip_id: int) -> dict | None:
    with db() as con:
        return _trip(con.execute("SELECT * FROM trips WHERE id=? AND user_id=?", (trip_id, uid)).fetchone())


def active_trip(uid: int, mode: str | None = None) -> dict | None:
    with db() as con:
        if mode:
            row = con.execute("SELECT * FROM trips WHERE user_id=? AND mode=? AND status='active' ORDER BY updated_at DESC LIMIT 1",
                              (uid, mode)).fetchone()
        else:
            row = con.execute("SELECT * FROM trips WHERE user_id=? AND status='active' ORDER BY updated_at DESC LIMIT 1", (uid,)).fetchone()
    return _trip(row)


def trips(uid: int) -> list[dict]:
    with db() as con:
        return [_trip(r) for r in con.execute("SELECT * FROM trips WHERE user_id=? ORDER BY updated_at DESC", (uid,))]


def set_trip_status(uid: int, trip_id: int, status: str) -> None:
    with db() as con:
        if status == "active":
            mode = con.execute("SELECT mode FROM trips WHERE id=? AND user_id=?", (trip_id, uid)).fetchone()
            if mode:
                con.execute("UPDATE trips SET status='paused' WHERE user_id=? AND mode=? AND status='active'", (uid, mode["mode"]))
        con.execute("UPDATE trips SET status=?, updated_at=? WHERE id=? AND user_id=?", (status, now(), trip_id, uid))


def delete_trip(uid: int, trip_id: int) -> None:
    with db() as con:
        con.execute("DELETE FROM trips WHERE id=? AND user_id=?", (trip_id, uid))


# -----------------------------------------------------------------------------
# Reviews, recommendations ("supporters") and places added by travelers
# -----------------------------------------------------------------------------
def add_review(uid: int, place: str, city: str, stars: int, pros: str, comment: str, video_url: str, author: str, lang: str) -> int:
    with db() as con:
        cur = con.execute("INSERT INTO reviews(user_id, place, city, stars, pros, comment, video_url, author, lang, created_at) "
                          "VALUES(?,?,?,?,?,?,?,?,?,?)",
                          (uid, place, city, int(stars), pros[:300], comment[:800], video_url[:300], author[:60], lang, now()))
        return int(cur.lastrowid)


def reviews(place: str | None = None, limit: int = 30) -> list[dict]:
    with db() as con:
        if place:
            rows = con.execute("SELECT * FROM reviews WHERE place=? ORDER BY id DESC LIMIT ?", (place, limit))
        else:
            rows = con.execute("SELECT * FROM reviews ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in rows]


def rating(place: str | None = None) -> tuple[float, int]:
    with db() as con:
        if place:
            row = con.execute("SELECT AVG(stars) a, COUNT(*) n FROM reviews WHERE place=?", (place,)).fetchone()
        else:
            row = con.execute("SELECT AVG(stars) a, COUNT(*) n FROM reviews").fetchone()
    return (round(row["a"], 1) if row["a"] else 0.0, int(row["n"]))


def top_places(limit: int = 6) -> list[dict]:
    with db() as con:
        return [dict(r) for r in con.execute(
            "SELECT place, city, AVG(stars) a, COUNT(*) n FROM reviews GROUP BY place ORDER BY a DESC, n DESC LIMIT ?", (limit,))]


def toggle_support(uid: int, place: str) -> bool:
    """Recommend / un-recommend a place. Returns True when the user now supports it."""
    with db() as con:
        if con.execute("SELECT 1 FROM supports WHERE user_id=? AND place=?", (uid, place)).fetchone():
            con.execute("DELETE FROM supports WHERE user_id=? AND place=?", (uid, place))
            return False
        con.execute("INSERT INTO supports VALUES(?,?,?)", (uid, place, now()))
        return True


def supporters(place: str) -> int:
    with db() as con:
        return int(con.execute("SELECT COUNT(*) FROM supports WHERE place=?", (place,)).fetchone()[0])


def supports(uid: int, place: str) -> bool:
    with db() as con:
        return con.execute("SELECT 1 FROM supports WHERE user_id=? AND place=?", (uid, place)).fetchone() is not None


def add_custom_place(uid: int, name: str, city: str, tags: list, lat: float, lon: float, ticket: int, visit: int, tip: str) -> int:
    with db() as con:
        cur = con.execute("INSERT INTO custom_places(name, city, tags, lat, lon, ticket, visit, tip, added_by, created_at) "
                          "VALUES(?,?,?,?,?,?,?,?,?,?)",
                          (name.strip()[:80], city, json.dumps(tags, ensure_ascii=False), float(lat), float(lon),
                           int(ticket), int(visit), tip.strip()[:300], uid, now()))
        return int(cur.lastrowid)


def custom_places(city: str | None = None) -> list[dict]:
    with db() as con:
        rows = con.execute("SELECT * FROM custom_places" + (" WHERE city=?" if city else "") + " ORDER BY id DESC",
                           (city,) if city else ())
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["tags"] = json.loads(d.get("tags") or "[]")
            except Exception:
                d["tags"] = []
            d.update({"id": f"custom_{d['id']}", "kind": "landmark", "pin": "user", "hours": "", "custom": True})
            out.append(d)
        return out


# -----------------------------------------------------------------------------
# Assistant memory (popular questions) and small caches
# -----------------------------------------------------------------------------
def log_query(uid: int, lang: str, question: str, intent: str, source: str) -> None:
    with db() as con:
        con.execute("INSERT INTO queries(user_id, lang, question, intent, source, created_at) VALUES(?,?,?,?,?,?)",
                    (uid, lang, question[:400], intent, source, now()))


def popular_intents(limit: int = 6) -> list[tuple[str, int]]:
    with db() as con:
        return [(r["intent"], r["n"]) for r in con.execute(
            "SELECT intent, COUNT(*) n FROM queries WHERE intent!='' GROUP BY intent ORDER BY n DESC LIMIT ?", (limit,))]


def cache_get(key: str, max_age_days: int = 30):
    with db() as con:
        row = con.execute("SELECT value, created_at FROM cache WHERE key=?", (key,)).fetchone()
    if not row:
        return None
    if row["created_at"] < (dt.datetime.now() - dt.timedelta(days=max_age_days)).isoformat():
        return None
    try:
        return json.loads(row["value"])
    except Exception:
        return None


def cache_set(key: str, value) -> None:
    with db() as con:
        con.execute("INSERT OR REPLACE INTO cache VALUES(?,?,?)", (key, json.dumps(value, ensure_ascii=False), now()))
