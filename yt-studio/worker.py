"""Background job runner: one job at a time, parses STAGE/PROGRESS lines, estimates time left,
files the finished video into channels/<slug>/ready/<date>_<job>/ with meta.json."""
import json, os, re, shutil, subprocess, threading, time, datetime
import db
from generators import GENERATORS

CHANNELS_DIR = os.path.join(db.ROOT, "channels")
TMP = os.path.join(db.DATA, "tmp"); os.makedirs(TMP, exist_ok=True)
_procs = {}

def channel_dir(slug, sub=""):
    d = os.path.join(CHANNELS_DIR, slug, sub)
    os.makedirs(d, exist_ok=True)
    return d

def _run(job):
    jid = job["id"]
    ch = db.q("SELECT * FROM channels WHERE id=?", (job["channel_id"],), one=True)
    g = GENERATORS[job["generator"]]
    params = json.loads(job["params"] or "{}")
    out = os.path.join(TMP, f"job{jid}.mp4")
    db.q("UPDATE jobs SET status='running', started=?, stage='старт', progress=0 WHERE id=?", (db.now(), jid))
    t0 = time.time(); hist = []; log = []
    try:
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        p = subprocess.Popen(g["cmd"](out, dict(params, _job=jid)), cwd=g["cwd"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                             text=True, encoding="utf-8", errors="replace", bufsize=1)
        _procs[jid] = p
        for line in p.stdout:
            line = line.strip()
            m = re.match(r"PROGRESS (\d+) (\d+)", line)
            if m:
                a, b = int(m.group(1)), max(1, int(m.group(2)))
                frac = a / b; now = time.time(); hist.append((now, frac)); hist[:] = hist[-20:]
                eta = None
                if len(hist) >= 2 and hist[-1][1] > hist[0][1]:
                    rate = (hist[-1][1] - hist[0][1]) / (hist[-1][0] - hist[0][0])
                    eta = (1 - frac) / rate + 8          # + encode/filing overhead
                db.q("UPDATE jobs SET progress=?, eta=? WHERE id=?", (frac, eta, jid))
                continue
            m = re.match(r"STAGE (\S+)", line)
            if m:
                names = {"script": "сценарий", "voice": "озвучка", "render": "рендер"}
                db.q("UPDATE jobs SET stage=? WHERE id=?", (names.get(m.group(1), m.group(1)), jid)); continue
            if line and "Fontconfig" not in line:
                log.append(line); log[:] = log[-40:]
        rc = p.wait()
        _procs.pop(jid, None)
        if db.q("SELECT status FROM jobs WHERE id=?", (jid,), one=True)["status"] == "cancelled":
            return
        if rc != 0 or not os.path.exists(out):
            raise RuntimeError(f"генератор завершился с кодом {rc}")
        db.q("UPDATE jobs SET stage='сохранение', progress=1 WHERE id=?", (jid,))
        stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
        folder = f"{stamp}_job{jid}"
        dest = channel_dir(ch["slug"], os.path.join("ready", folder))
        shutil.move(out, os.path.join(dest, "video.mp4"))
        meta = g["meta"](params)
        side = out + ".json"                      # generators may report title/description/script themselves
        if os.path.exists(side):
            with open(side, encoding="utf-8") as f:
                meta.update(json.load(f))
            os.remove(side)
        meta.update(prompt=job["prompt"], generator=job["generator"], params=params)
        json.dump(meta, open(os.path.join(dest, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        vid = db.q("INSERT INTO videos (channel_id, folder, title, description, tags, created) VALUES (?,?,?,?,?,?)",
                   (ch["id"], os.path.join("ready", folder), meta.get("title", ""), meta.get("description", ""), meta.get("tags", ""), db.now()))
        db.q("UPDATE jobs SET status='done', stage='готово', progress=1, eta=0, finished=?, video_id=?, log=? WHERE id=?",
             (db.now(), vid, "\n".join(log[-10:]), jid))
    except Exception as e:
        db.q("UPDATE jobs SET status='failed', stage='ошибка', finished=?, log=? WHERE id=?",
             (db.now(), "\n".join(log[-30:] + [str(e)]), jid))

def cancel(jid):
    db.q("UPDATE jobs SET status='cancelled', stage='отменено' WHERE id=? AND status IN ('queued','running')", (jid,))
    p = _procs.get(jid)
    if p:
        p.kill()

def loop():
    db.q("UPDATE jobs SET status='failed', stage='прервано (перезапуск)' WHERE status='running'")
    while True:
        job = db.q("SELECT * FROM jobs WHERE status='queued' ORDER BY id LIMIT 1", one=True)
        if job:
            _run(job)
        else:
            time.sleep(1)

def start():
    threading.Thread(target=loop, daemon=True).start()
