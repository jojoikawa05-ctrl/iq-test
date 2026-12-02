"""Content plan: what goes out on which channel on which day. Claude can suggest topics for the coming days."""
import datetime, json, time
import db, profiles, claude_client, youtube, analyst

STATUSES = {"idea": "идея", "approved": "одобрено", "queued": "делается", "done": "готово",
            "failed": "ошибка", "skipped": "пропущено"}

SCHEMA = {
    "type": "object",
    "properties": {"ideas": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "day": {"type": "string", "description": "YYYY-MM-DD, one of the dates you were given"},
            "topic": {"type": "string", "description": "In Russian: what the video is about and its angle, 1-2 sentences"},
            "title": {"type": "string", "description": "Working YouTube title in the channel language, max 70 characters"},
            "why": {"type": "string", "description": "In Russian: one short sentence why this should work for this channel"},
        },
        "required": ["day", "topic", "title", "why"], "additionalProperties": False}}},
    "required": ["ideas"], "additionalProperties": False,
}

SYSTEM = """You are the content strategist for a small studio that runs several faceless YouTube channels for its owner.
Videos are produced automatically: an AI voice reads a script over animated text and infographics (no footage, no faces).
Plan videos that this format can do well: clear stories, surprising facts, explainers, comparisons, numbers, what-if scenarios.

Planning rules:
- Fit the channel's niche, audience and rules exactly. Every idea must be original - not a copy of a known video.
- Variety: mix angles and sub-topics, never repeat or closely rephrase a topic that is already published or planned.
- If channel analytics are given, lean towards what already performs (topics, angles, title styles) and say so in "why";
  if there is no data, say it is a test of a direction.
- Titles create curiosity without lying or clickbait that the video can't deliver.
- No medical, legal or financial promises, nothing hateful, dangerous or misleading - follow YouTube policies.
- Use only the dates you are given, exactly the requested number of ideas per date.
- The owner reads Russian: write "topic" and "why" in Russian, "title" in the channel language."""

def _today():
    return datetime.date.today()

def sync_status(row):
    """Plan items follow the state of the job that makes their video."""
    if row["job_id"] and row["status"] in ("queued", "failed", "done"):
        j = db.q("SELECT status, video_id, log FROM jobs WHERE id=?", (row["job_id"],), one=True)
        if j:
            new = {"queued": "queued", "running": "queued", "done": "done", "failed": "failed", "cancelled": "approved"}[j["status"]]
            if new != row["status"] or (j["video_id"] and j["video_id"] != row["video_id"]):
                db.q("UPDATE plan SET status=?, video_id=? WHERE id=?", (new, j["video_id"], row["id"]))
                row["status"], row["video_id"] = new, j["video_id"]
            if new == "failed":
                lines = [l for l in (j["log"] or "").splitlines() if l.strip()]
                row["error"] = next((l for l in reversed(lines) if l.startswith("ОШИБКА")), lines[-1] if lines else "")
            if new == "approved":
                db.q("UPDATE plan SET job_id=NULL WHERE id=?", (row["id"],)); row["job_id"] = None
    return row

def items(channel_id, days_back=7, days_ahead=60):
    lo = (_today() - datetime.timedelta(days=days_back)).isoformat()
    hi = (_today() + datetime.timedelta(days=days_ahead)).isoformat()
    rows = db.q("SELECT * FROM plan WHERE channel_id=? AND day BETWEEN ? AND ? ORDER BY day, time, id", (channel_id, lo, hi))
    return [sync_status(r) for r in rows]

def add(channel_id, day, time_, topic, note="", status="approved", source="owner"):
    return db.q("INSERT INTO plan (channel_id, day, time, topic, note, status, source, created) VALUES (?,?,?,?,?,?,?,?)",
                (channel_id, day, time_, topic.strip(), note.strip(), status, source, time.time()))

def make_video(item):
    """Queue the universal generator for a plan item. Returns job id."""
    params = {"date": item["day"], "plan_id": item["id"], "note": item["note"] or ""}
    jid = db.q("INSERT INTO jobs (channel_id, generator, params, prompt, created) VALUES (?,?,?,?,?)",
               (item["channel_id"], "ai_video", json.dumps(params, ensure_ascii=False), item["topic"], time.time()))
    db.q("UPDATE plan SET status='queued', job_id=? WHERE id=?", (jid, item["id"]))
    return jid

def suggest(ch, days=7):
    """Ask Claude for ideas for the next `days` days; stores them as 'idea' items. Returns the new rows."""
    prof = profiles.get(ch)
    start = _today() + datetime.timedelta(days=1)
    dates = [(start + datetime.timedelta(days=i)).isoformat() for i in range(days)]
    taken = {}
    for r in db.q("SELECT day FROM plan WHERE channel_id=? AND status!='skipped' AND day>=?", (ch["id"], dates[0])):
        taken[r["day"]] = taken.get(r["day"], 0) + 1
    need = {d: prof["per_day"] - taken.get(d, 0) for d in dates}
    need = {d: n for d, n in need.items() if n > 0}
    if not need:
        raise claude_client.ClaudeError("На эти дни план уже заполнен. Удалите или пропустите лишние пункты, если хотите новые идеи.")
    planned = [r["topic"] for r in db.q("SELECT topic FROM plan WHERE channel_id=? ORDER BY id DESC LIMIT 60", (ch["id"],))]
    published = [r["title"] for r in db.q("SELECT title FROM videos WHERE channel_id=? ORDER BY id DESC LIMIT 60", (ch["id"],)) if r["title"]]
    stats = "no YouTube data yet (channel not connected or no snapshot)"
    snap = youtube.latest(ch["id"]) if ch.get("yt_channel_id") else None
    if snap:
        a = snap.get("analytics") or {}
        top = [f"{v.get('title')} - {v.get('views')} views, avg viewed {round(v.get('avg_view_pct') or 0)}%" for v in (a.get("top") or [])[:10]]
        stats = f"subscribers {snap.get('subscribers')}, total views {snap.get('views')}; top videos last 28 days:\n" + "\n".join(top)
    fmt = "YouTube Shorts (vertical, under 60 s)" if prof["format"] == "short" else f"long videos of about {prof['duration'] // 60} minutes"
    brief = "\n".join([
        f"Channel: {ch['name']}", f"Niche: {ch.get('topic') or '-'}", f"Format: {fmt}", "Channel language: English",
        f"Audience: {prof['audience'] or '-'}", f"Tone: {prof['tone'] or '-'}", f"Owner's rules: {prof['rules'] or '-'}",
        f"Analytics: {stats}",
        "Lessons from the latest analytics report:\n" + ("\n".join("- " + l for l in analyst.learnings(ch["id"])) or "- none yet"),
        "Already published or produced (do not repeat):\n" + ("\n".join("- " + t for t in published) or "- nothing yet"),
        "Already planned (do not repeat):\n" + ("\n".join("- " + t for t in planned) or "- nothing yet"),
        "Ideas needed (date: count):\n" + "\n".join(f"- {d}: {n}" for d, n in need.items()),
    ])
    data = claude_client.json_call(SYSTEM, brief, SCHEMA, effort="medium")
    left = dict(need)
    new = []
    for idea in data.get("ideas") or []:
        day = idea.get("day") if left.get(idea.get("day"), 0) > 0 else next((d for d, n in left.items() if n > 0), None)
        topic = str(idea.get("topic") or "").strip()
        if not day or not topic:
            continue
        left[day] -= 1
        note = " — ".join(x for x in (str(idea.get("title") or "").strip(), str(idea.get("why") or "").strip()) if x)
        new.append(add(ch["id"], day, prof["post_time"], topic, note, status="idea", source="claude"))
    if not new:
        raise claude_client.ClaudeError("Claude не предложил ни одной темы — попробуйте ещё раз.")
    return new
