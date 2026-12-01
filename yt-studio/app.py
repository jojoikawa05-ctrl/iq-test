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

# ---------------------------------------------------------------- phone access (same Wi-Fi) protected by a PIN
import hashlib, secrets, socket
from fastapi import Request
from fastapi.responses import JSONResponse, HTMLResponse
_sessions = set()
def _hash(pin):
    return hashlib.sha256(("ytstudio:" + pin).encode()).hexdigest()
def _is_local(req):
    return req.client is not None and req.client.host in ("127.0.0.1", "::1", "localhost")
OPEN_PATHS = ("/login", "/api/login", "/manifest.json", "/icons/")

@app.middleware("http")
async def pin_guard(request: Request, call_next):
    if _is_local(request) or request.url.path.startswith(OPEN_PATHS):
        return await call_next(request)
    if request.cookies.get("yts") in _sessions:
        return await call_next(request)
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Нужен вход по PIN"}, status_code=401)
    return HTMLResponse(LOGIN_HTML)

LOGIN_HTML = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta name=apple-mobile-web-app-capable content=yes><meta name=apple-mobile-web-app-status-bar-style content=black-translucent>
<link rel=apple-touch-icon href=/icons/apple-touch-icon.png><link rel=manifest href=/manifest.json><title>YT Studio</title>
<style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#07070d;color:#eef0ff;font:17px system-ui}
.b{width:min(340px,90vw);text-align:center}h1{font-weight:800;letter-spacing:2px}h1 span{color:#00f0ff}
input{width:100%;box-sizing:border-box;font-size:28px;text-align:center;letter-spacing:10px;padding:12px;background:#0f0f18;color:#fff;border:1px solid #00f0ff;margin:14px 0}
button{width:100%;padding:14px;background:#ff0033;color:#fff;border:0;font-weight:800;letter-spacing:2px;font-size:16px}p{color:#ff5a6a}</style></head>
<body><div class=b><h1>YT<span>//</span>STUDIO</h1><div>Введите PIN</div><input id=p type=password inputmode=numeric autofocus><button onclick=go()>ВОЙТИ</button><p id=e></p></div>
<script>async function go(){const r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pin:document.getElementById('p').value})});
if(r.ok)location.href='/';else document.getElementById('e').textContent=(await r.json()).detail}
document.getElementById('p').addEventListener('keydown',e=>{if(e.key=='Enter')go()})</script></body></html>"""

class PinIn(BaseModel):
    pin: str

@app.post("/api/login")
def login(p: PinIn):
    h = settings.load().get("pin_hash")
    if not h:
        raise HTTPException(400, "PIN ещё не задан: на ноутбуке откройте ⚙ Настройки → PIN для телефона.")
    if _hash(p.pin) != h:
        raise HTTPException(401, "Неверный PIN")
    tok = secrets.token_urlsafe(24); _sessions.add(tok)
    r = JSONResponse({"ok": True}); r.set_cookie("yts", tok, max_age=60 * 60 * 24 * 30, httponly=True, samesite="lax")
    return r

def _lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]; s.close(); return ip
    except Exception:
        return "127.0.0.1"

@app.get("/api/phone")
def phone():
    import qrcode, qrcode.image.svg, io
    url = f"http://{_lan_ip()}:8000"
    buf = io.BytesIO(); qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=8).save(buf)
    return dict(url=url, qr_svg=buf.getvalue().decode(), pin_set=bool(settings.load().get("pin_hash")))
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
    return dict(model=s["model"], has_api_key=bool(s["anthropic_api_key"]), has_client_secret=youtube.has_client_secret(), pin_set=bool(s.get("pin_hash")))

class SettingsIn(BaseModel):
    anthropic_api_key: str | None = None
    model: str | None = None
    pin: str | None = None

@app.post("/api/settings")
def set_settings(s: SettingsIn, request: Request):
    if not _is_local(request) and (s.pin or s.anthropic_api_key):
        raise HTTPException(403, "Ключ и PIN меняются только на ноутбуке.")
    if s.pin is not None and s.pin != "" and (not s.pin.isdigit() or len(s.pin) < 4):
        raise HTTPException(400, "PIN — минимум 4 цифры.")
    settings.save(anthropic_api_key=s.anthropic_api_key or None, model=s.model or None,
                  pin_hash=_hash(s.pin) if s.pin else None)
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
