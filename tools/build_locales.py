"""
Build locales/<code>.json for all 16 languages with Gemini.

    python tools/build_locales.py            # translate only what is missing
    python tools/build_locales.py --list     # just count the strings
    python tools/build_locales.py --langs ar,ur

Strings come from content.translatable(), every t("...") call in the code, and the EXTRA list below.
Needs GEMINI_API_KEY in the environment. English stays the source; a missing string shows in English.
"""
from __future__ import annotations

import ast
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LOCALES = ROOT / "locales"
EXTRA = [
    "All regions", "All cities", "All sites", "Landmarks", "Transport", "Hotels", "Hospitals", "Walk", "Car / taxi", "Bus · shuttle · train",
    "Explorer", "Silver Rafeeq", "Gold Rafeeq", "Partner hotels (demo)", "Haramain & city transport partners (demo)", "Museums & tours partners (demo)",
    "Home", "Tourism", "Umrah", "Hajj", "Business", "My Journey", "Ask Al-Rafeeq", "Assistant", "Community", "Active", "Paused", "Completed", "Draft",
    "Daily check-in", "Saved a trip plan", "Emergency profile completed", "Not set",
    "Plan by days, budget and interests — AlUla, Jeddah, Taif, NEOM, the Eastern Province.",
    "Steps and lap counter, the Haramain train, Rawdah booking, health and SOS.",
    "Hajj and Umrah: five days at the holy sites with reminders, routes, phrases and a health profile.",
    "Five days at the holy sites with reminders, routes, phrases and a health profile.",
    "Vision 2030 hubs, routes to meetings, executive hotels and Saudi etiquette.",
    "How do I get from Quba Mosque to the airport?", "Plan 5 days in Madinah for history and nature", "Add Elephant Rock to my trip",
    "How do I book Rawdah and the Umrah permit?", "What are the emergency numbers?", "How do my points and discounts work?",
    "Ahlan! I'm Al-Rafeeq. Ask me anything about your trip by typing or with the microphone. I can also change your plan — try “5 days in Madinah for history”.",
    "Your host offers Arabic coffee. What should you do?", "Politely refuse", "Accept with your right hand", "Ask for tea instead",
    "Which days are the weekend in Saudi Arabia?", "Saturday and Sunday", "Thursday and Friday", "Friday and Saturday",
    "The first meeting is mostly small talk. What does that mean?", "They are not interested", "They are building trust first", "You should leave early",
    "Username: at least 3 letters or numbers (dot and underscore allowed).", "Password: at least 6 characters.", "This username is taken.", "Account created.",
]
LANG_NAMES = {"ar": "Arabic (Modern Standard, as used in Saudi Arabia)", "ur": "Urdu", "id": "Indonesian", "ms": "Malay", "tr": "Turkish",
              "bn": "Bengali", "fa": "Persian (Farsi)", "hi": "Hindi", "fr": "French", "es": "Spanish", "de": "German", "ru": "Russian",
              "zh": "Simplified Chinese", "ja": "Japanese", "ko": "Korean"}
MODELS = ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash-lite"]


def code_strings() -> list[str]:
    out = []
    for path in sorted(ROOT.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("t", "t_in") and node.args:
                arg = node.args[0] if node.func.id == "t" else (node.args[1] if len(node.args) > 1 else None)
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    out.append(arg.value)
    return out


def all_strings() -> list[str]:
    import content
    seen, result = set(), []
    for s in content.translatable() + code_strings() + EXTRA:
        if s and s.strip() and s not in seen and any(ch.isalpha() for ch in s):
            seen.add(s)
            result.append(s)
    return result


def translate_chunk(client, types, strings: list[str], lang_name: str) -> dict:
    payload = {str(i): s for i, s in enumerate(strings)}
    system = (f"You translate the interface of 'Al-Rafeeq', a Saudi travel companion app for tourism, Umrah, Hajj and business, from English into {lang_name}. "
              "Return a JSON object with the same keys and the translated strings as values. Rules: keep every {placeholder} exactly as written; "
              "keep emojis, markdown (**bold**), numbers, prices like SAR 50, phone numbers and URLs; keep the brand 'Al-Rafeeq' "
              "(in Arabic script languages write الرفيق); keep official names Nusuk, KAFD, SAR, Haramain where they are names; "
              "use the standard Islamic terms Muslims use in that language for Hajj, Umrah, Tawaf, Sa'i, Ihram, Miqat, Rawdah, Jamarat, Zamzam; "
              "place names: use the usual local spelling in that language (e.g. Arabic: مسجد قباء, المدينة المنورة); short, warm, natural UI wording.")
    last = None
    for model in MODELS:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=model, contents=json.dumps(payload, ensure_ascii=False),
                    config=types.GenerateContentConfig(system_instruction=system, temperature=0.2, max_output_tokens=60000,
                                                       response_mime_type="application/json"))
                data = json.loads(resp.text)
                out = {}
                for k, v in data.items():
                    if k in payload and isinstance(v, str) and v.strip():
                        src = payload[k]
                        if all(("{" + p) in v for p in [x.split("}")[0] for x in src.split("{")[1:]]):
                            out[src] = v.strip()
                return out
            except Exception as exc:
                last = exc
                time.sleep(8 if "429" in str(exc) or "RESOURCE" in str(exc) else 3)
    raise RuntimeError(f"all models failed: {last}")


def main():
    strings = all_strings()
    if "--list" in sys.argv:
        words = sum(len(s.split()) for s in strings)
        print(len(strings), "strings,", words, "words")
        return
    langs = list(LANG_NAMES)
    if "--langs" in sys.argv:
        langs = sys.argv[sys.argv.index("--langs") + 1].split(",")
    if "--models" in sys.argv:
        MODELS[:] = sys.argv[sys.argv.index("--models") + 1].split(",")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(timeout=300000))
    LOCALES.mkdir(exist_ok=True)
    for code in langs:
        path = LOCALES / f"{code}.json"
        have = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        missing = [s for s in strings if s not in have]
        print(f"{code}: {len(have)} have, {len(missing)} missing", flush=True)
        for i in range(0, len(missing), 230):
            chunk = missing[i:i + 230]
            try:
                got = translate_chunk(client, types, chunk, LANG_NAMES[code])
            except Exception as exc:
                print(f"  {code} chunk {i}: FAILED {exc}", flush=True)
                continue
            have.update(got)
            path.write_text(json.dumps(have, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
            print(f"  {code} {i + len(chunk)}/{len(missing)} (+{len(got)})", flush=True)
            time.sleep(4)
    print("done")


if __name__ == "__main__":
    main()
