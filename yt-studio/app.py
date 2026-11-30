"""YT Studio (local): FastAPI backend + static UI."""
import json, os, re, shutil
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import db, worker
from generators import GENERATORS, public_list

app = FastAPI(title="YT Studio")
WEB = os.path.join(db.ROOT, "web")

DEFAULT_CHANNELS = [("iquarium", "IQuarium", "IQ-тесты и головоломки", "#2fb6e8"),
                    ("torque_tales", "Torque Tales", "Истории легендарных машин", "#ff4632"),
                    ("ai_money_lab", "AI Money Lab", "ИИ и заработок", "#3cff96"),
                    ("what_if_tales", "What If Tales", "Анимированные истории", "#ffc846")]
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

app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
worker.start()
