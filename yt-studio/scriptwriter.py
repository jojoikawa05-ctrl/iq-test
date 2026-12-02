"""Video script for a channel + topic: written by Claude (structured JSON), or — without an API key —
built from the owner's own narration text (every sentence becomes a scene)."""
import re
import claude_client

KINDS = ["title", "bullets", "big_number", "compare", "quote", "question", "fact"]
ScriptError = claude_client.ClaudeError     # message is shown to the owner in the job queue

_SCENE = {
    "type": "object",
    "properties": {
        "narration": {"type": "string", "description": "What the voice says in this scene. Plain spoken text, no emoji/markdown."},
        "kind": {"type": "string", "enum": KINDS},
        "heading": {"type": "string", "description": "Main on-screen text, max 8 words."},
        "items": {"type": "array", "items": {"type": "string"}, "description": "Extra on-screen lines for the chosen kind, else empty."},
        "number": {"type": "string", "description": "Only for big_number, e.g. '73%' or '$1,200'; else empty."},
        "emoji": {"type": "string", "description": "One fitting emoji or empty string."},
    },
    "required": ["narration", "kind", "heading", "items", "number", "emoji"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "pinned_comment": {"type": "string"},
        "scenes": {"type": "array", "items": _SCENE},
    },
    "required": ["title", "description", "tags", "pinned_comment", "scenes"],
    "additionalProperties": False,
}

SYSTEM = """You are the head writer of a small studio that makes faceless animated YouTube videos for its owner's channels.
The studio app renders every scene automatically as animated on-screen text and simple infographics (one optional emoji per scene,
no footage, no photos) while an AI voice reads the narration. Write the script for the channel and topic you are given.

How a good script for this format works:
- Scene 1 is the hook: a surprising claim, a question or clear stakes, at most 12 spoken words. No greetings, no "in this video".
- One idea per scene. Narration per scene: 1-3 short spoken sentences (Shorts: 8-22 words; long videos: up to 45 words).
  Plain spoken English, numbers as digits, no emoji, symbols or markdown in narration.
- The total narration length should be close to the target word count you are given.
- Pick the visual kind that fits each scene:
  title: big headline in heading (+ optional emoji). Use for the hook and for new sections.
  bullets: heading + 2-4 items, max 6 words each.
  big_number: one striking number in "number" (like "73%", "$1,200", "8 billion"), heading above it, items[0] = short label under it.
  compare: heading + exactly 2 items to contrast, max 8 words each.
  quote: heading = a short, real, verifiable quote; items[0] = who said it. Never invent quotes - if unsure, use another kind.
  question: heading = a question to the viewer.
  fact: heading = key phrase (max 8 words), items[0] = one supporting sentence (max 18 words).
- heading is on-screen text: punchy, max 8 words, not a copy of the narration. Leave unused fields as "" or [].
- Vary the kinds; do not use the same kind more than twice in a row.
- The last scene pays off the hook and ends with the owner's call to action.
- Accuracy matters more than drama: no made-up statistics, no exaggeration. If a fact is uncertain, phrase it carefully or skip it.
  No medical, legal or financial promises. Original content only; follow YouTube policies (no misleading titles or thumbnails,
  nothing hateful or dangerous).
- title: max 70 characters, creates curiosity without lying. description: 2-4 sentences, then 3-5 relevant hashtags.
  tags: 8-15 search phrases. pinned_comment: a short question that invites viewers to reply.
- The owner often writes the request in Russian. Always write everything (narration, on-screen text, title, description, tags)
  in the channel language."""

def has_claude():
    return claude_client.available()

def write(channel, profile, topic, date="", note=""):
    topic = (topic or "").strip()
    if not topic:
        raise ScriptError("Не указана тема видео.")
    if has_claude():
        if note:
            topic += f"\n\nNote from the content plan (working title / why): {note}"
        return _clean(_claude(channel, profile, topic, date), profile)
    return _clean(from_text(topic), profile)

# ------------------------------------------------------------------ Claude
def _brief(channel, profile, topic, date):
    words = int(profile["duration"] * 2.5)
    fmt = (f"YouTube Shorts, vertical 9:16, about {profile['duration']} seconds of narration (about {words} words, 6-10 scenes)"
           if profile["format"] == "short" else
           f"Long YouTube video, horizontal 16:9, about {profile['duration'] // 60} minutes of narration "
           f"(about {words} words, {max(10, profile['duration'] // 12)}-{max(14, profile['duration'] // 8)} scenes)")
    lines = [f"Channel: {channel['name']}",
             f"What the channel is about: {channel.get('topic') or '-'}",
             f"Channel language: English",
             f"Audience: {profile['audience'] or '-'}",
             f"Tone of voice: {profile['tone'] or '-'}",
             f"Channel rules from the owner: {profile['rules'] or '-'}",
             f"Format: {fmt}",
             f"Planned publish date: {date or 'not set'}",
             f"Call to action for the last scene: {profile['cta'] or 'Follow for more!'}",
             "Lessons from this channel's analytics (follow them):\n" + ("\n".join("- " + l for l in _learnings(channel)) or "- none yet"),
             "",
             f"Video topic / request from the owner:\n{topic}"]
    return "\n".join(lines)

def _learnings(channel):
    try:
        import analyst
        return analyst.learnings(channel["id"])
    except Exception:
        return []

def _claude(channel, profile, topic, date):
    return claude_client.json_call(SYSTEM, _brief(channel, profile, topic, date), SCHEMA)

# ------------------------------------------------------------------ without Claude: owner's own text
def from_text(text):
    if re.search(r"[А-Яа-яЁё]", text):
        raise ScriptError("Без Claude API-ключа текст озвучки нужно писать по-английски (голоса английские). "
                          "Или вставьте ключ в «⚙ Настройках» — тогда Claude сам напишет сценарий по теме на русском.")
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]
    if len(sentences) < 3:
        raise ScriptError("Без Claude API-ключа программа не умеет придумывать сценарий сама. Вставьте ключ в «⚙ Настройках» "
                          "или напишите в поле «Тема» весь текст озвучки (минимум 3 предложения, каждое станет сценой).")
    scenes = []
    for i, s in enumerate(sentences):
        kind = "title" if i == 0 else "question" if s.endswith("?") else "big_number" if re.search(r"\d", s) else "fact"
        num = re.search(r"[$€£]?\d[\d,.]*\s?(%|percent|million|billion|thousand)?", s)
        scenes.append(dict(narration=s, kind=kind, heading=_short(s, 110), items=[], emoji="",
                           number=num.group(0).strip().rstrip(",.") if (kind == "big_number" and num) else ""))
    return dict(title=_short(sentences[0], 90), description=" ".join(sentences[:2]), tags=[],
                pinned_comment="What do you think? Tell me in the comments!", scenes=scenes)

def _short(s, limit=48):
    s = s.strip().rstrip(".")
    if len(s) <= limit:
        return s
    out = ""
    for w in s.split():
        if len(out) + len(w) + 1 > limit - 1:
            break
        out = (out + " " + w).strip()
    return out + "…"

# ------------------------------------------------------------------ cleanup (whatever the source)
def _clean(s, profile):
    scenes = []
    for sc in (s.get("scenes") or [])[:80]:
        nar = re.sub(r"\s+", " ", str(sc.get("narration") or "")).strip()
        if not nar:
            continue
        kind = sc.get("kind") if sc.get("kind") in KINDS else "fact"
        items = [str(x).strip() for x in (sc.get("items") or []) if str(x).strip()][:4]
        if kind == "compare" and len(items) < 2:
            kind = "fact"
        if kind == "big_number" and not str(sc.get("number") or "").strip():
            kind = "fact"
        scenes.append(dict(narration=nar, kind=kind, heading=str(sc.get("heading") or "").strip()[:120] or _short(nar),
                           items=items, number=str(sc.get("number") or "").strip()[:24], emoji=str(sc.get("emoji") or "").strip()[:8]))
    if not scenes:
        raise ScriptError("В сценарии нет ни одной сцены с текстом озвучки.")
    title = re.sub(r"\s+", " ", str(s.get("title") or scenes[0]["heading"])).strip()[:100]
    desc = str(s.get("description") or "").strip()
    if profile["format"] == "short" and "#shorts" not in desc.lower():
        desc = (desc + "\n\n#shorts").strip()
    tags, total = [], 0
    for t in s.get("tags") or []:
        t = str(t).replace(",", " ").strip()
        if t and total + len(t) + 1 <= 450:
            tags.append(t); total += len(t) + 1
    return dict(title=title, description=desc[:4900], tags=tags,
                pinned_comment=str(s.get("pinned_comment") or "").strip()[:500], scenes=scenes)
