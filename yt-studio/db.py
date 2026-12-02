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

MIGRATIONS = [
    "ALTER TABLE channels ADD COLUMN yt_channel_id TEXT",
    "ALTER TABLE channels ADD COLUMN yt_title TEXT",
    "ALTER TABLE channels ADD COLUMN yt_thumb TEXT",
    "ALTER TABLE videos ADD COLUMN upload_progress REAL DEFAULT 0",
    "ALTER TABLE videos ADD COLUMN upload_error TEXT",
    """CREATE TABLE IF NOT EXISTS snapshots (
        id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id INTEGER, taken REAL,
        subscribers INTEGER, views INTEGER, videos INTEGER, analytics TEXT)""",
    """CREATE TABLE IF NOT EXISTS chat (
        id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, content TEXT, created REAL)""",
    "ALTER TABLE channels ADD COLUMN profile TEXT DEFAULT '{}'",
    """CREATE TABLE IF NOT EXISTS plan (
        id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id INTEGER NOT NULL,
        day TEXT NOT NULL,                 -- YYYY-MM-DD
        time TEXT DEFAULT '',              -- HH:MM, laptop local time
        topic TEXT NOT NULL, note TEXT DEFAULT '',
        status TEXT DEFAULT 'idea',        -- idea | approved | queued | done | failed | skipped
        source TEXT DEFAULT 'owner',       -- owner | claude
        job_id INTEGER, video_id INTEGER, created REAL)""",
    "ALTER TABLE videos ADD COLUMN publish_at REAL",
    """CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created REAL, channel_id INTEGER, level TEXT, text TEXT)""",
    "CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)",
    """CREATE TABLE IF NOT EXISTS video_stats (
        id INTEGER PRIMARY KEY AUTOINCREMENT, video_id INTEGER, taken REAL, views INTEGER, minutes REAL,
        avg_view_pct REAL, avg_view_sec REAL, likes INTEGER, comments INTEGER, subs INTEGER)""",
    """CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id INTEGER, created REAL, data TEXT)""",
    """CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id INTEGER, report_id INTEGER, created REAL,
        title TEXT, detail TEXT, kind TEXT, topic TEXT, status TEXT DEFAULT 'open')""",
]

def conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

_c = conn()
with _lock:
    _c.executescript(SCHEMA); _c.commit()
    for m in MIGRATIONS:
        try:
            _c.execute(m); _c.commit()
        except sqlite3.OperationalError:
            pass

def q(sql, args=(), one=False):
    with _lock:
        cur = _c.execute(sql, args); _c.commit()
        rows = [dict(r) for r in cur.fetchall()]
        if sql.strip().upper().startswith("INSERT"):
            return cur.lastrowid
    return (rows[0] if rows else None) if one else rows

def now():
    return time.time()
