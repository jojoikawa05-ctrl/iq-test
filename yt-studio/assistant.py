"""In-app Claude assistant: sees your channels, analytics snapshots and video library, gives advice."""
import json, time
import anthropic
import db, settings, youtube, analyst, planner

SYSTEM = """You are the YouTube growth strategist inside "YT Studio", a local app the user runs to manage several of their own YouTube channels.
Reply in Russian, in plain language, concise and concrete. The user is a beginner creator who wants the channels to grow and earn.

What you can see: a CONTEXT block with each channel (topic, connected or not), the latest analytics snapshot (28-day daily stats,
top videos, recent uploads with views/likes/comments), changes since the previous snapshot, the local video library (ready/approved/published),
lifetime numbers of every video the studio uploaded, the latest weekly report with its open tasks, and the content plan.

How to help:
- Diagnose with numbers: name the metric, its value and what it means (e.g. average view % for Shorts, views per upload, subs per 1000 views).
- Recommend specific next videos (title, hook for the first 2 seconds, format, length) and what to stop doing.
- Suggest posting schedules, titles, descriptions, thumbnails, pinned comments, cross-promotion between the user's channels, and new content ideas.
- Be honest: if data is missing or too small to judge, say so and say what to watch. Never promise income.
- Only recommend growth tactics allowed by YouTube policies. Never suggest buying views/subs, sub4sub, bots, misleading metadata,
  reuploading others' content, or ways to hide that channels are related. If the user asks for those, explain the risk briefly and offer a legitimate alternative.
- When the app can do something (generate a video in the queue, edit metadata, upload a draft), say which button/section to use."""

def _client():
    key = settings.load().get("anthropic_api_key") or None
    return anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()

def context():
    out = []
    for ch in db.q("SELECT * FROM channels ORDER BY id"):
        c = dict(name=ch["name"], topic=ch["topic"], youtube=ch["yt_title"] or "не подключён")
        s = youtube.latest(ch["id"])
        if s:
            a = s["analytics"]
            c["stats"] = dict(subscribers=s["subscribers"], total_views=s["views"], videos=s["videos"], period=a.get("period"),
                              daily=a.get("daily", [])[-28:], top_videos=a.get("top", []), recent_uploads=a.get("recent", []))
            if s.get("prev"):
                c["since_prev_snapshot"] = dict(subs=s["subscribers"] - s["prev"]["subscribers"], views=s["views"] - s["prev"]["views"])
        vids = db.q("SELECT title, status, created FROM videos WHERE channel_id=? ORDER BY id DESC LIMIT 15", (ch["id"],))
        c["library"] = [dict(title=v["title"], status=v["status"]) for v in vids]
        c["uploaded_video_stats"] = [dict(title=v["title"], views=v["views"], avg_view_pct=v["avg_view_pct"], likes=v["likes"],
                                          comments=v["comments"], subs=v["subs"]) for v in youtube.video_stats(ch["id"])[:20]]
        rep = analyst.latest(ch["id"])
        if rep:
            c["latest_report"] = dict(date=time.strftime("%Y-%m-%d", time.localtime(rep["created"])), summary=rep["data"].get("summary"),
                                      learnings=rep["data"].get("learnings"), open_tasks=[t["title"] for t in analyst.tasks(ch["id"])])
        c["content_plan"] = [dict(day=i["day"], topic=i["topic"][:120], status=i["status"]) for i in planner.items(ch["id"], days_back=3, days_ahead=14)]
        out.append(c)
    return json.dumps(dict(today=time.strftime("%Y-%m-%d"), channels=out), ensure_ascii=False)

def history(limit=30):
    return db.q("SELECT role, content FROM chat ORDER BY id DESC LIMIT ?", (limit,))[::-1]

def stream_reply(user_text):
    """Yields text chunks; stores both turns."""
    db.q("INSERT INTO chat (role, content, created) VALUES ('user', ?, ?)", (user_text, db.now()))
    msgs = []
    for m in history():                       # keep strict user/assistant alternation
        if msgs and msgs[-1]["role"] == m["role"]:
            msgs[-1]["content"] += "\n\n" + m["content"]
        else:
            msgs.append({"role": m["role"], "content": m["content"]})
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)
    # live context goes into the newest user turn, the stable system prompt stays cacheable
    msgs[-1] = {"role": "user", "content": [
        {"type": "text", "text": f"<context>\n{context()}\n</context>"},
        {"type": "text", "text": user_text}]}
    model = settings.load().get("model") or "claude-opus-5-5"
    full = []
    try:
        with _client().beta.messages.stream(
            model=model, max_tokens=16000, system=SYSTEM, messages=msgs,
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        ) as stream:
            for text in stream.text_stream:
                full.append(text); yield text
            final = stream.get_final_message()
            if final.stop_reason == "refusal":
                msg = "\n\n(Ассистент не может ответить на этот запрос.)"
                full.append(msg); yield msg
            elif final.stop_reason == "max_tokens":
                msg = "\n\n(Ответ обрезан — попросите продолжить.)"
                full.append(msg); yield msg
    except TypeError as e:
        if "authentication" not in str(e):
            raise
        msg = "Ассистент ещё не настроен: открой «⚙ Настройки» и вставь Claude API-ключ (console.anthropic.com → API Keys)."
        full.append(msg); yield msg
    except anthropic.AuthenticationError:
        msg = "Нет доступа к Claude: проверьте API-ключ в «Настройках»."
        full.append(msg); yield msg
    except anthropic.RateLimitError:
        msg = "Слишком много запросов к Claude, попробуйте через минуту."
        full.append(msg); yield msg
    except anthropic.APIConnectionError:
        msg = "Нет соединения с Claude — проверьте интернет."
        full.append(msg); yield msg
    except anthropic.APIStatusError as e:
        msg = f"Ошибка Claude API ({e.status_code}): {e.message}"
        full.append(msg); yield msg
    db.q("INSERT INTO chat (role, content, created) VALUES ('assistant', ?, ?)", ("".join(full), db.now()))

def clear():
    db.q("DELETE FROM chat")
