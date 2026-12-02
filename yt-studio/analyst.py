"""Weekly channel report by Claude: what works, what doesn't, concrete tasks to grow the channel.
Its 'learnings' are fed back into topic planning and script writing, so the channel improves itself over time."""
import datetime, json, os, time
import db, profiles, claude_client, youtube, worker

REPORT_EVERY = 7 * 86400

SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "In Russian, 2-4 sentences: state of the channel in plain words, with key numbers."},
        "wins": {"type": "array", "items": {"type": "string"}, "description": "In Russian: what works, each with a number."},
        "problems": {"type": "array", "items": {"type": "string"}, "description": "In Russian: what doesn't work and why you think so."},
        "learnings": {"type": "array", "items": {"type": "string"},
                      "description": "In English, 3-8 short rules for future topics/scripts/titles of THIS channel, based on the data."},
        "tasks": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "In Russian, the task in a few words."},
                "detail": {"type": "string", "description": "In Russian: why and exactly how to do it."},
                "kind": {"type": "string", "enum": ["topic", "settings", "manual"],
                         "description": "topic = make a video on `topic`; settings = change channel profile/plan; manual = owner does it in YouTube Studio or elsewhere."},
                "topic": {"type": "string", "description": "For kind=topic: the video topic in Russian, else empty."},
            },
            "required": ["title", "detail", "kind", "topic"], "additionalProperties": False}},
    },
    "required": ["summary", "wins", "problems", "learnings", "tasks"], "additionalProperties": False,
}

SYSTEM = """You are the growth analyst for a small studio that runs faceless YouTube channels for its owner. Videos are made
automatically (AI voice over animated text/infographics) from topics in a content plan, so the levers you can pull are:
topics and angles, hooks and titles, video length and format, posting time and frequency, series and sequels of hits,
the channel profile (audience, tone, rules), and manual actions the owner can do in YouTube Studio (thumbnails for long videos,
playlists, community posts, pinned comments, replying to comments, end screens).

Analyse the data you get and write a short weekly report:
- Base every claim on the numbers. For Shorts the key signals are average view percentage (>70% is strong), views per video,
  likes/comments per 1000 views and subscribers gained; for long videos - average view duration and percentage.
- With very little data (few videos or views) say so honestly and give only cautious, testable advice.
- Tasks: 3-7, concrete and doable this week, most impactful first. Prefer 'topic' tasks for sequels/variations of what works.
- Only legitimate growth tactics allowed by YouTube policies: no buying views or subscribers, no sub4sub, no bots, no misleading
  titles or thumbnails, no reuploading others' content. Never promise income.
- The owner reads Russian: summary, wins, problems and tasks in Russian; learnings in English (they are fed to the script writer)."""

def _meta(slug, folder):
    try:
        with open(os.path.join(worker.CHANNELS_DIR, slug, folder, "meta.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}

def context(ch):
    prof = profiles.get(ch)
    snap = youtube.latest(ch["id"])
    lines = [f"Channel: {ch['name']} — {ch.get('topic') or '-'}",
             f"Profile: format {prof['format']}, ~{prof['duration']} s, voice {prof['voice']}, posts {prof['per_day']}/day at {prof['post_time']} ({prof['tz']}), "
             f"audience: {prof['audience'] or '-'}, tone: {prof['tone'] or '-'}, rules: {prof['rules'] or '-'}",
             f"Today: {datetime.date.today().isoformat()}"]
    if snap:
        a = snap.get("analytics") or {}
        daily = a.get("daily") or []
        lines.append(f"Channel totals: {snap['subscribers']} subscribers, {snap['views']} views, {snap['videos']} videos.")
        if snap.get("prev"):
            lines.append(f"Change since previous snapshot: subscribers {snap['subscribers'] - snap['prev']['subscribers']:+}, views {snap['views'] - snap['prev']['views']:+}.")
        if daily:
            tot = lambda k: sum(float(d.get(k) or 0) for d in daily)
            lines.append(f"Last {len(daily)} days: views {tot('views'):.0f}, watch minutes {tot('estimatedMinutesWatched'):.0f}, "
                         f"subs gained {tot('subscribersGained'):.0f}, lost {tot('subscribersLost'):.0f}, likes {tot('likes'):.0f}, comments {tot('comments'):.0f}.")
            lines.append("Daily views: " + ", ".join(f"{d.get('day')}: {d.get('views')}" for d in daily[-14:]))
        top = a.get("top") or []
        if top:
            lines.append("Top videos (28 days): " + "; ".join(f"{t.get('title')} — {t.get('views')} views, {round(t.get('avg_view_pct') or 0)}% viewed" for t in top[:10]))
    else:
        lines.append("No YouTube statistics yet (channel not connected or not refreshed).")
    vids = youtube.video_stats(ch["id"])
    if vids:
        lines.append("Videos made by the studio (newest first):")
        for v in vids[:40]:
            m = _meta(ch["slug"], v["folder"])
            when = datetime.datetime.fromtimestamp(v["publish_at"] or v["created"]).strftime("%Y-%m-%d %a %H:%M")
            stats = (f"{v['views']} views, {round(v['avg_view_pct'] or 0)}% viewed, {round(v['avg_view_sec'] or 0)} s avg, "
                     f"{v['likes']} likes, {v['comments']} comments, +{v['subs']} subs") if v["views"] is not None else "no stats yet"
            lines.append(f"- «{v['title']}» | {m.get('format', '?')} {m.get('duration', '?')} s | published {when} | {stats} | topic: {(m.get('prompt') or '')[:120]}")
    else:
        lines.append("The studio has not uploaded any videos to YouTube yet.")
    return "\n".join(lines)

def learnings(channel_id):
    r = db.q("SELECT data FROM reports WHERE channel_id=? ORDER BY id DESC LIMIT 1", (channel_id,), one=True)
    return json.loads(r["data"]).get("learnings", []) if r else []

def latest(channel_id):
    r = db.q("SELECT * FROM reports WHERE channel_id=? ORDER BY id DESC LIMIT 1", (channel_id,), one=True)
    if r:
        r["data"] = json.loads(r["data"])
    return r

def due(ch, now):
    r = db.q("SELECT created FROM reports WHERE channel_id=? ORDER BY id DESC LIMIT 1", (ch["id"],), one=True)
    return (not r or now - r["created"] >= REPORT_EVERY) and datetime.datetime.fromtimestamp(now).hour >= 9

def run(ch):
    """Makes a report with Claude, stores it and its tasks. Raises claude_client.ClaudeError."""
    data = claude_client.json_call(SYSTEM, context(ch), SCHEMA, effort="high")
    rid = db.q("INSERT INTO reports (channel_id, created, data) VALUES (?,?,?)", (ch["id"], time.time(), json.dumps(data, ensure_ascii=False)))
    db.q("UPDATE tasks SET status='dismissed' WHERE channel_id=? AND status='open'", (ch["id"],))   # old open tasks are superseded
    for t in data.get("tasks") or []:
        db.q("INSERT INTO tasks (channel_id, report_id, created, title, detail, kind, topic) VALUES (?,?,?,?,?,?,?)",
             (ch["id"], rid, time.time(), str(t.get("title") or "")[:200], str(t.get("detail") or "")[:2000],
              t.get("kind") if t.get("kind") in ("topic", "settings", "manual") else "manual", str(t.get("topic") or "")[:500]))
    return rid

def tasks(channel_id):
    return db.q("SELECT * FROM tasks WHERE channel_id=? AND status='open' ORDER BY id", (channel_id,))
