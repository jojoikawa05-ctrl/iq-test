"""Autopilot: for every channel with autopilot on, once a minute
  1. keeps the content plan filled for the next days (Claude suggests topics),
  2. starts making each planned video LEAD_HOURS before its publish time,
  3. uploads finished videos to YouTube scheduled for the planned time (private until then).
Mode "approve": Claude's ideas and finished videos wait for the owner's OK. Mode "auto": no waiting.
Everything it does is written to the events journal the owner sees in the app (also on the phone)."""
import datetime, json, os, threading, time, traceback
from zoneinfo import ZoneInfo
import db, profiles, planner, claude_client, youtube, worker, analyst

LEAD_HOURS = 12            # start making a video this long before its publish time
PLAN_AHEAD_DAYS = 3        # keep this many future days planned
PLAN_RETRY = 6 * 3600      # ask Claude for a channel's plan at most this often
UPLOAD_RETRY = 3600        # retry a failed upload after this long
MAX_UPLOADS_PER_DAY = 6    # default YouTube API quota is ~6 uploads/day for the whole project
OVERDUE_LIMIT = 24 * 3600  # a planned slot older than this is skipped instead of produced
TICK = 60

# ---------------------------------------------------------------- journal / small key-value memory
def log(channel_id, text, level="info"):
    db.q("INSERT INTO events (created, channel_id, level, text) VALUES (?,?,?,?)", (time.time(), channel_id, level, text))

def once(key, channel_id, text, level="info"):
    """Log a message only once per key (for 'waiting for ...' situations)."""
    if not kv_get("said:" + key):
        kv_set("said:" + key, "1"); log(channel_id, text, level)

def kv_get(k):
    r = db.q("SELECT v FROM kv WHERE k=?", (k,), one=True)
    return r["v"] if r else None

def kv_set(k, v):
    db.q("INSERT INTO kv (k, v) VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))

def events(limit=60):
    return db.q("SELECT e.*, c.name channel, c.color FROM events e LEFT JOIN channels c ON c.id=e.channel_id ORDER BY e.id DESC LIMIT ?", (limit,))

# ---------------------------------------------------------------- time
def publish_ts(item, prof):
    """Unix time of a plan item's publish moment in the channel's time zone."""
    day = datetime.date.fromisoformat(item["day"])
    hh, mm = (item["time"] or prof["post_time"]).split(":")
    t = datetime.time(int(hh), int(mm))
    if prof["tz"] == "local":
        return datetime.datetime.combine(day, t).timestamp()
    return datetime.datetime.combine(day, t, tzinfo=ZoneInfo(prof["tz"])).timestamp()

def fmt_local(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%d.%m %H:%M")

# ---------------------------------------------------------------- steps
def fill_plan(ch, prof, mode, now):
    if not claude_client.available():
        once(f"noclaude:{ch['id']}", ch["id"], "Автопилот не может сам придумывать темы: нет Claude API-ключа (⚙). "
             "Добавляйте темы в план вручную — остальное автопилот сделает.", "warn")
        return
    start = datetime.date.today() + datetime.timedelta(days=1)
    days = [(start + datetime.timedelta(days=i)).isoformat() for i in range(PLAN_AHEAD_DAYS)]
    have = {d: 0 for d in days}
    for r in db.q("SELECT day FROM plan WHERE channel_id=? AND status!='skipped' AND day BETWEEN ? AND ?", (ch["id"], days[0], days[-1])):
        have[r["day"]] += 1
    if all(n >= prof["per_day"] for n in have.values()):
        return
    last = float(kv_get(f"suggest:{ch['id']}") or 0)
    if now - last < PLAN_RETRY:
        return
    kv_set(f"suggest:{ch['id']}", now)
    try:
        new = planner.suggest(ch, days=PLAN_AHEAD_DAYS)
    except claude_client.ClaudeError as e:
        log(ch["id"], f"Claude не смог предложить темы: {e}", "error"); return
    if mode == "auto":
        for pid in new:
            db.q("UPDATE plan SET status='approved' WHERE id=?", (pid,))
        log(ch["id"], f"Claude добавил в план тем: {len(new)} (одобрены автоматически).")
    else:
        log(ch["id"], f"Claude предложил тем: {len(new)}. Одобрите нужные в «📅 План».", "action")

def produce(ch, prof, mode, items, now):
    for it in items:
        if it["status"] == "failed" and it["job_id"]:
            once(f"fail:{it['job_id']}", ch["id"], f"Не получилось сделать видео «{it['topic'][:60]}»: {(it.get('error') or 'ошибка').rstrip('.')}. "
                 "Исправьте тему в «📅 План» и нажмите «Ещё раз».", "error")
        if it["status"] != "approved":
            if it["status"] == "idea" and mode == "approve" and publish_ts(it, prof) - now < LEAD_HOURS * 3600:
                once(f"idea:{it['id']}", ch["id"], f"Тема на {fmt_local(publish_ts(it, prof))} ждёт одобрения: «{it['topic'][:80]}»", "action")
            continue
        ts = publish_ts(it, prof)
        if ts < now - OVERDUE_LIMIT:
            db.q("UPDATE plan SET status='skipped' WHERE id=?", (it["id"],))
            log(ch["id"], f"Пропущено (время публикации давно прошло): «{it['topic'][:80]}»", "warn"); continue
        if ts - now <= LEAD_HOURS * 3600:
            jid = planner.make_video(it)
            log(ch["id"], f"Начал делать видео к {fmt_local(ts)}: «{it['topic'][:80]}» (задание #{jid}).")

def uploads_last_day(now, add=False):
    """Autopilot uploads in the last 24 h (kept in kv); add=True records one more."""
    stamps = [t for t in json.loads(kv_get("uploads") or "[]") if now - t < 86400]
    if add:
        stamps.append(now)
    kv_set("uploads", json.dumps(stamps))
    return len(stamps)

def publish(ch, prof, mode, items, now):
    for it in items:
        if it["status"] != "done" or not it["video_id"]:
            continue
        v = db.q("SELECT * FROM videos WHERE id=?", (it["video_id"],), one=True)
        if not v or v["youtube_id"] or (0 < (v["upload_progress"] or 0) < 1):
            continue
        if not ch["yt_channel_id"]:
            once(f"noyt:{v['id']}", ch["id"], f"Видео «{v['title'][:70]}» готово, но канал не подключён к YouTube — загрузите вручную или подключите канал.", "warn")
            continue
        if v["status"] != "approved":
            if mode == "auto":
                db.q("UPDATE videos SET status='approved' WHERE id=?", (v["id"],)); v["status"] = "approved"
            else:
                once(f"approve:{v['id']}", ch["id"], f"Видео «{v['title'][:70]}» готово — посмотрите и нажмите «Сохранить и одобрить», "
                     "тогда автопилот загрузит его к нужному времени.", "action")
                continue
        if v["upload_error"] and now - float(kv_get(f"upfail:{v['id']}") or 0) < UPLOAD_RETRY:
            continue
        if uploads_last_day(now) >= MAX_UPLOADS_PER_DAY:
            once(f"quota:{datetime.date.today()}", None, "Достигнут суточный лимит загрузок YouTube API (~6 видео в день на все каналы). "
                 "Остальные видео загрузятся завтра.", "warn")
            return
        ts = publish_ts(it, prof)
        at = ts if ts > now + 15 * 60 else None
        if not at:
            db.q("UPDATE videos SET visibility='public' WHERE id=?", (v["id"],)); v["visibility"] = "public"
        path = os.path.join(worker.CHANNELS_DIR, ch["slug"], v["folder"], "video.mp4")
        title = v["title"][:70]

        def done(ok, info, cid=ch["id"], vid=v["id"], title=title, at=at):
            if ok:
                log(cid, f"Загружено на YouTube: «{title}» — " + (f"выйдет {fmt_local(at)} (по времени ноутбука)." if at else "опубликовано сразу."))
            else:
                kv_set(f"upfail:{vid}", time.time())
                log(cid, f"Не удалось загрузить «{title}»: {info}. Повторю через час.", "error")
        log(ch["id"], f"Загружаю на YouTube: «{title}»" + (f", публикация {fmt_local(at)}" if at else ", публикация сразу"))
        uploads_last_day(now, add=True)
        youtube.upload(v, ch, path, publish_at=at, on_done=done)

def weekly_report(ch, now):
    """Once a week (after 09:00) for channels connected to YouTube: Claude's report + tasks; its lessons feed planning."""
    if not ch["yt_channel_id"] or not claude_client.available() or not analyst.due(ch, now):
        return
    if now - float(kv_get(f"report_try:{ch['id']}") or 0) < PLAN_RETRY:
        return
    kv_set(f"report_try:{ch['id']}", now)
    try:
        youtube.refresh_stats(ch)
    except Exception as e:
        log(ch["id"], f"Не удалось обновить статистику YouTube: {e}", "warn")
    try:
        analyst.run(ch)
        log(ch["id"], f"Готов еженедельный отчёт Claude и задачи: {len(analyst.tasks(ch['id']))}. Смотрите «📈 Отчёт».", "action")
    except claude_client.ClaudeError as e:
        log(ch["id"], f"Claude не смог сделать отчёт: {e}", "error")

def tick(now=None):
    now = now or time.time()
    active = False
    for ch in db.q("SELECT * FROM channels ORDER BY id"):
        prof = profiles.get(ch)
        mode = prof["autopilot"]
        if mode == "off":
            continue
        active = True
        try:
            weekly_report(ch, now)
            fill_plan(ch, prof, mode, now)
            items = planner.items(ch["id"], days_back=2, days_ahead=PLAN_AHEAD_DAYS + 1)
            produce(ch, prof, mode, items, now)
            items = planner.items(ch["id"], days_back=2, days_ahead=PLAN_AHEAD_DAYS + 1)
            publish(ch, prof, mode, items, now)
        except Exception as e:
            log(ch["id"], f"Сбой автопилота: {e}", "error")
            traceback.print_exc()
    return active

# ---------------------------------------------------------------- keep the laptop awake while the autopilot works
def keep_awake(on):
    try:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0))
    except Exception:
        pass

def loop():
    time.sleep(10)
    while True:
        try:
            keep_awake(tick())
        except Exception:
            traceback.print_exc()
        time.sleep(TICK)

def start():
    threading.Thread(target=loop, daemon=True, name="autopilot").start()
