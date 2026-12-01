"""YT Studio (local): FastAPI backend + static UI."""
import json, os, re, shutil
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import db, worker, youtube, assistant, settings, threading, time
from fastapi.responses import StreamingResponse
from generators import GENERATORS, public_list

app = FastAPI(title="YT Studio")
WEB = os.path.join(db.ROOT, "web")

DEFAULT_CHANNELS = [("iquarium", "IQuarium", "IQ-тесты и головоломки", "#2fb6e8"),
                    ("garage_chronicles", "Garage Chronicles", "Истории легендарных машин", "#ff4632"),
                    ("promptonaire", "Promptonaire", "ИИ и заработок", "#3cff96"),
                    ("whatifology", "Whatifology", "Анимированные истории", "#ffc846")]
if not db.q("SELECT id FROM channels LIMIT 1"):
    for slug, name, topic, color in DEFAULT_CHANNELS:
        db.q("INSERT INTO channels (slug, name, topic, color, created) VALUES (?,?,?,?,?)", (slug, name, topic, color, db.now()))
        worker.channel_dir(slug, "ready"); worker.channel_dir(slug, "published")

class ChannelIn(BaseModel):
    name: str
    topic: str = ""
    color: str = "#5b8cff"
    daily_limit: int = 2

class JobIn(BaseModel):
    channel_id: int
    generator: str
    params: dict = {}
    prompt: str = ""

class VideoIn(BaseModel):
    title: str
    description: str = ""
    tags: str = ""
    visibility: str = "private"
    ai_disclosure: bool = True
    status: str = "ready"

@app.get("/api/health")
def health():
    import shutil, importlib.util
    tts = os.path.join(db.ROOT, "..", "shorts", "tts")
    checks = [
        ("FFmpeg", shutil.which("ffmpeg") is not None, "в PowerShell: winget install Gyan.FFmpeg, затем перезапусти программу"),
        ("Библиотеки Python", all(importlib.util.find_spec(m) for m in ("skia", "kokoro_onnx", "scipy", "soundfile")),
         "pip install -r yt-studio\\requirements.txt"),
        ("Голос (Kokoro)", os.path.exists(os.path.join(tts, "model.onnx")) and os.path.exists(os.path.join(tts, "voices.npz")),
         "python shorts\\setup_tts.py  (скачает ~330 МБ)"),
    ]
    return [dict(name=n, ok=bool(ok), fix=f) for n, ok, f in checks]

@app.get("/api/channels")
def channels():
    rows = db.q("SELECT * FROM channels ORDER BY id")
    for r in rows:
        r["counts"] = {s: db.q("SELECT COUNT(*) n FROM videos WHERE channel_id=? AND status=?", (r["id"], s), one=True)["n"]
                       for s in ("ready", "approved", "published")}
    return rows

@app.post("/api/channels")
def add_channel(c: ChannelIn):
    slug = re.sub(r"[^a-z0-9]+", "_", c.name.lower()).strip("_") or "channel"
    if db.q("SELECT id FROM channels WHERE slug=?", (slug,), one=True):
        raise HTTPException(400, "Канал с таким именем уже есть")
    cid = db.q("INSERT INTO channels (slug, name, topic, color, daily_limit, created) VALUES (?,?,?,?,?,?)",
               (slug, c.name, c.topic, c.color, c.daily_limit, db.now()))
    worker.channel_dir(slug, "ready"); worker.channel_dir(slug, "published")
    return {"id": cid}

@app.get("/api/generators")
def generators():
    return public_list()

@app.post("/api/jobs")
def add_job(j: JobIn):
    if j.generator not in GENERATORS:
        raise HTTPException(400, "Нет такого генератора")
    if not db.q("SELECT id FROM channels WHERE id=?", (j.channel_id,), one=True):
        raise HTTPException(400, "Нет такого канала")
    jid = db.q("INSERT INTO jobs (channel_id, generator, params, prompt, created) VALUES (?,?,?,?,?)",
               (j.channel_id, j.generator, json.dumps(j.params), j.prompt, db.now()))
    return {"id": jid}

@app.get("/api/jobs")
def jobs(limit: int = 30):
    return db.q("SELECT j.*, c.name channel, c.color FROM jobs j JOIN channels c ON c.id=j.channel_id ORDER BY j.id DESC LIMIT ?", (limit,))

@app.post("/api/jobs/{jid}/cancel")
def cancel_job(jid: int):
    worker.cancel(jid); return {"ok": True}

@app.get("/api/videos")
def videos(channel_id: int):
    rows = db.q("SELECT * FROM videos WHERE channel_id=? ORDER BY id DESC", (channel_id,))
    for r in rows:
        r["url"] = f"/api/videos/{r['id']}/file"
    return rows

@app.put("/api/videos/{vid}")
def edit_video(vid: int, v: VideoIn):
    if len(v.title) > 100:
        raise HTTPException(400, "Название длиннее 100 символов (лимит YouTube)")
    db.q("UPDATE videos SET title=?, description=?, tags=?, visibility=?, ai_disclosure=?, status=? WHERE id=?",
         (v.title, v.description, v.tags, v.visibility, int(v.ai_disclosure), v.status, vid))
    return {"ok": True}

@app.get("/api/videos/{vid}/file")
def video_file(vid: int):
    v = db.q("SELECT v.*, c.slug FROM videos v JOIN channels c ON c.id=v.channel_id WHERE v.id=?", (vid,), one=True)
    if not v:
        raise HTTPException(404)
    path = os.path.join(worker.CHANNELS_DIR, v["slug"], v["folder"], "video.mp4")
    if not os.path.exists(path):
        raise HTTPException(404, "Файл не найден")
    return FileResponse(path, media_type="video/mp4")

@app.get("/api/videos/{vid}/open")
def open_folder(vid: int):
    v = db.q("SELECT v.*, c.slug FROM videos v JOIN channels c ON c.id=v.channel_id WHERE v.id=?", (vid,), one=True)
    path = os.path.join(worker.CHANNELS_DIR, v["slug"], v["folder"])
    try:
        os.startfile(path)                       # Windows
    except AttributeError:
        pass
    return {"path": path}

def _channel(cid):
    ch = db.q("SELECT * FROM channels WHERE id=?", (cid,), one=True)
    if not ch:
        raise HTTPException(404, "Нет такого канала")
    return ch

@app.get("/api/settings")
def get_settings():
    s = settings.load()
    return dict(model=s["model"], has_api_key=bool(s["anthropic_api_key"]), has_client_secret=youtube.has_client_secret())

class SettingsIn(BaseModel):
    anthropic_api_key: str | None = None
    model: str | None = None

@app.post("/api/settings")
def set_settings(s: SettingsIn):
    settings.save(anthropic_api_key=s.anthropic_api_key or None, model=s.model or None)
    return get_settings()

class SecretIn(BaseModel):
    content: str

@app.post("/api/youtube/client_secret")
def save_secret(s: SecretIn):
    try:
        j = json.loads(s.content)
        assert "installed" in j or "web" in j
    except Exception:
        raise HTTPException(400, "Это не похоже на client_secret.json из Google Cloud (тип «Desktop app»).")
    open(youtube.CLIENT_SECRET, "w").write(s.content)
    return {"ok": True}

@app.post("/api/channels/{cid}/connect")
def yt_connect(cid: int):
    try:
        return youtube.connect(_channel(cid))
    except Exception as e:
        raise HTTPException(400, str(e))

@app.post("/api/channels/{cid}/disconnect")
def yt_disconnect(cid: int):
    youtube.disconnect(_channel(cid)); return {"ok": True}

@app.get("/api/channels/{cid}/stats")
def yt_stats(cid: int):
    return youtube.latest(cid) or {}

@app.post("/api/channels/{cid}/stats/refresh")
def yt_stats_refresh(cid: int):
    try:
        return youtube.refresh_stats(_channel(cid))
    except Exception as e:
        raise HTTPException(400, str(e))

@app.post("/api/videos/{vid}/upload")
def yt_upload(vid: int):
    v = db.q("SELECT v.*, c.slug FROM videos v JOIN channels c ON c.id=v.channel_id WHERE v.id=?", (vid,), one=True)
    if not v:
        raise HTTPException(404)
    if v["status"] not in ("approved",):
        raise HTTPException(400, "Сначала проверь и одобри видео (кнопка «Сохранить и одобрить»).")
    ch = _channel(v["channel_id"])
    if not ch["yt_channel_id"]:
        raise HTTPException(400, "Этот канал ещё не подключён к YouTube.")
    today = time.time() - 86400
    n = db.q("SELECT COUNT(*) n FROM videos WHERE channel_id=? AND status='published' AND created>?", (ch["id"], today), one=True)["n"]
    if n >= (ch["daily_limit"] or 2):
        raise HTTPException(400, f"Лимит канала: {ch['daily_limit']} видео в день. Запланируй на завтра — так лучше для качества.")
    path = os.path.join(worker.CHANNELS_DIR, v["slug"], v["folder"], "video.mp4")
    youtube.upload(v, ch, path)
    return {"ok": True}

class ChatIn(BaseModel):
    text: str

@app.get("/api/assistant/history")
def chat_history():
    return assistant.history(60)

@app.post("/api/assistant/chat")
def chat(c: ChatIn):
    return StreamingResponse(assistant.stream_reply(c.text), media_type="text/plain; charset=utf-8")

@app.post("/api/assistant/clear")
def chat_clear():
    assistant.clear(); return {"ok": True}

def _auto_stats():
    while True:
        for ch in db.q("SELECT * FROM channels WHERE yt_channel_id IS NOT NULL"):
            last = youtube.latest(ch["id"])
            if not last or time.time() - last["taken"] > 6 * 3600:
                try:
                    youtube.refresh_stats(ch)
                except Exception:
                    pass
        time.sleep(1800)
threading.Thread(target=_auto_stats, daemon=True).start()

app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
worker.start()
