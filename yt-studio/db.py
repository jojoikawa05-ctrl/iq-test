"""SQLite storage: channels, jobs, videos."""
import json, os, sqlite3, threading, time

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
os.makedirs(DATA, exist_ok=True)
DB_PATH = os.path.join(DATA, "studio.sqlite")
_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS channels (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  topic TEXT DEFAULT '',
  color TEXT DEFAULT '#5b8cff',
  daily_limit INTEGER DEFAULT 2,
  created REAL
);
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  channel_id INTEGER NOT NULL,
  generator TEXT NOT NULL,
  params TEXT DEFAULT '{}',
  prompt TEXT DEFAULT '',
  status TEXT DEFAULT 'queued',      -- queued | running | done | failed | cancelled
  stage TEXT DEFAULT '',
  progress REAL DEFAULT 0,           -- 0..1
  eta REAL,                          -- seconds left (estimate)
  log TEXT DEFAULT '',
  video_id INTEGER,
  created REAL, started REAL, finished REAL
);
CREATE TABLE IF NOT EXISTS videos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  channel_id INTEGER NOT NULL,
  folder TEXT NOT NULL,              -- relative to channels/<slug>/
  title TEXT DEFAULT '',
  description TEXT DEFAULT '',
  tags TEXT DEFAULT '',
  visibility TEXT DEFAULT 'private', -- private | unlisted | public
  ai_disclosure INTEGER DEFAULT 1,
  status TEXT DEFAULT 'ready',       -- ready | approved | published
  youtube_id TEXT,
  created REAL
);
"""

def conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

_c = conn()
with _lock:
    _c.executescript(SCHEMA); _c.commit()

def q(sql, args=(), one=False):
    with _lock:
        cur = _c.execute(sql, args); _c.commit()
        rows = [dict(r) for r in cur.fetchall()]
        if sql.strip().upper().startswith("INSERT"):
            return cur.lastrowid
    return (rows[0] if rows else None) if one else rows

def now():
    return time.time()
