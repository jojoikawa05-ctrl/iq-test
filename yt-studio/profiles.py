"""Channel profile: how videos for a channel look and sound (stored as JSON in channels.profile)."""
import json, re
import db

VOICES = {"am_michael": "Michael — мужской, уверенный", "am_adam": "Adam — мужской, спокойный",
          "am_puck": "Puck — мужской, живой", "af_heart": "Heart — женский, тёплый"}
FORMATS = {"short": "Shorts 9:16 (до 60 с)", "long": "Длинное видео 16:9"}
STYLES = {"dark": "Тёмный неон", "light": "Светлый"}
LANGUAGES = {"en": "English"}          # installed Kokoro voices are American English
AUTOPILOT = {"off": "Выключен", "approve": "С моим одобрением", "auto": "Полный автопилот"}
TIMEZONES = {"local": "Время ноутбука", "America/New_York": "США, Нью-Йорк (восток)", "America/Chicago": "США, Чикаго (центр)",
             "America/Los_Angeles": "США, Лос-Анджелес (запад)", "Europe/London": "Лондон", "Europe/Moscow": "Москва",
             "Asia/Tashkent": "Ташкент", "Asia/Almaty": "Алматы"}
DEFAULT = dict(language="en", format="short", duration=45, voice="am_michael", style="dark",
               audience="", tone="", rules="", cta="Follow for more!", post_time="18:00", per_day=1,
               tz="America/New_York", autopilot="off")
LIMITS = {"short": (15, 58, 45), "long": (60, 900, 300)}   # min, max, default seconds

def normalize(p):
    out = dict(DEFAULT)
    out.update({k: v for k, v in (p or {}).items() if k in DEFAULT})
    for key, allowed in (("format", FORMATS), ("voice", VOICES), ("style", STYLES), ("language", LANGUAGES),
                         ("autopilot", AUTOPILOT), ("tz", TIMEZONES)):
        if out[key] not in allowed:
            out[key] = DEFAULT[key]
    lo, hi, default = LIMITS[out["format"]]
    try:
        d = int(out["duration"])
    except (TypeError, ValueError):
        d = default
    if out["format"] == "long" and d < lo:
        d = default
    out["duration"] = max(lo, min(hi, d))
    for key in ("audience", "tone", "rules", "cta"):
        out[key] = str(out[key] or "").strip()[:1000]
    m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", str(out["post_time"]).strip())
    out["post_time"] = f"{int(m.group(1)):02d}:{m.group(2)}" if m else DEFAULT["post_time"]
    try:
        out["per_day"] = max(1, min(3, int(out["per_day"])))
    except (TypeError, ValueError):
        out["per_day"] = 1
    return out

def get(ch):
    try:
        raw = json.loads(ch.get("profile") or "{}")
    except ValueError:
        raw = {}
    return normalize(raw)

def save(cid, data):
    p = normalize(data)
    db.q("UPDATE channels SET profile=? WHERE id=?", (json.dumps(p, ensure_ascii=False), cid))
    return p

def options():
    return dict(voices=VOICES, formats=FORMATS, styles=STYLES, languages=LANGUAGES, autopilot=AUTOPILOT, timezones=TIMEZONES,
                limits={k: dict(min=v[0], max=v[1], default=v[2]) for k, v in LIMITS.items()})
