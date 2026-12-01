"""Local settings (never leaves the laptop): Anthropic API key, model."""
import json, os
import db
PATH = os.path.join(db.DATA, "settings.json")
DEFAULTS = {"anthropic_api_key": "", "model": "claude-opus-5-5", "pin_hash": ""}

def load():
    try:
        return {**DEFAULTS, **json.load(open(PATH, encoding="utf-8"))}
    except Exception:
        return dict(DEFAULTS)

def save(**kw):
    s = load(); s.update({k: v for k, v in kw.items() if v is not None})
    json.dump(s, open(PATH, "w", encoding="utf-8"), indent=1)
    return s
