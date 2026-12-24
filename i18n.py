"""
i18n.py — 16 languages for Al-Rafeeq.

Use it everywhere text is shown:
    from i18n import t
    st.subheader(t("Plan my trip"))
    st.write(t("{n} days planned", n=5))

English is the source. Translations live in locales/<code>.json ({"English text": "translation"}).
A missing translation simply shows the English text, so the app never breaks.
Regenerate after adding text:  python tools/build_locales.py   (needs GEMINI_API_KEY)
"""
from __future__ import annotations

import functools
import json
import pathlib

import streamlit as st

# code, native name, English name, right-to-left, gTTS code (None = browser voice), browser speech code
LANGUAGES = [
    ("en", "English", "English", False, "en", "en-US"),
    ("ar", "العربية", "Arabic", True, "ar", "ar-SA"),
    ("ur", "اردو", "Urdu", True, "ur", "ur-PK"),
    ("id", "Bahasa Indonesia", "Indonesian", False, "id", "id-ID"),
    ("ms", "Bahasa Melayu", "Malay", False, "ms", "ms-MY"),
    ("tr", "Türkçe", "Turkish", False, "tr", "tr-TR"),
    ("bn", "বাংলা", "Bengali", False, "bn", "bn-BD"),
    ("fa", "فارسی", "Persian", True, None, "fa-IR"),
    ("hi", "हिन्दी", "Hindi", False, "hi", "hi-IN"),
    ("fr", "Français", "French", False, "fr", "fr-FR"),
    ("es", "Español", "Spanish", False, "es", "es-ES"),
    ("de", "Deutsch", "German", False, "de", "de-DE"),
    ("ru", "Русский", "Russian", False, "ru", "ru-RU"),
    ("zh", "中文", "Chinese", False, "zh-CN", "zh-CN"),
    ("ja", "日本語", "Japanese", False, "ja", "ja-JP"),
    ("ko", "한국어", "Korean", False, "ko", "ko-KR"),
]
CODES = [row[0] for row in LANGUAGES]
NATIVE = {row[0]: row[1] for row in LANGUAGES}
ENGLISH_NAME = {row[0]: row[2] for row in LANGUAGES}
RTL = {row[0] for row in LANGUAGES if row[3]}
GTTS = {row[0]: row[4] for row in LANGUAGES}
SPEECH = {row[0]: row[5] for row in LANGUAGES}

try:
    LOCALES = pathlib.Path(__file__).resolve().parent / "locales"
except NameError:
    LOCALES = pathlib.Path("locales").resolve()


@functools.lru_cache(maxsize=None)
def catalog(code: str) -> dict:
    """The translation table for one language (empty when the file is missing)."""
    path = LOCALES / f"{code}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def lang() -> str:
    code = st.session_state.get("lang", "en")
    return code if code in CODES else "en"


def is_rtl(code: str | None = None) -> bool:
    return (code or lang()) in RTL


def t(text: str, **fmt) -> str:
    """Translate an English string to the current language (falls back to English)."""
    code = lang()
    out = text if code == "en" else (catalog(code).get(text) or text)
    if fmt:
        try:
            return out.format(**fmt)
        except Exception:
            try:
                return text.format(**fmt)
            except Exception:
                return out
    return out


def t_in(code: str, text: str) -> str:
    """Translate into a specific language (used for show-cards in another language)."""
    if code == "en":
        return text
    return catalog(code).get(text) or text


def coverage(code: str, keys: list[str]) -> float:
    if code == "en" or not keys:
        return 1.0
    cat = catalog(code)
    return sum(1 for k in keys if k in cat) / len(keys)
