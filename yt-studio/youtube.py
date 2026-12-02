"""YouTube integration via the official APIs (Data API v3 + Analytics API v2), one OAuth token per channel.
Needs data/client_secret.json (OAuth client of type "Desktop app" from Google Cloud Console)."""
import datetime, json, os, threading
import db

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.readonly",
          "https://www.googleapis.com/auth/yt-analytics.readonly"]
CLIENT_SECRET = os.path.join(db.DATA, "client_secret.json")
TOKENS = os.path.join(db.DATA, "tokens"); os.makedirs(TOKENS, exist_ok=True)

def has_client_secret():
    return os.path.exists(CLIENT_SECRET)

def _token_path(slug):
    return os.path.join(TOKENS, f"{slug}.json")

def creds(slug):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    p = _token_path(slug)
    if not os.path.exists(p):
        return None
    c = Credentials.from_authorized_user_file(p, SCOPES)
    if c.expired and c.refresh_token:
        c.refresh(Request())
        open(p, "w").write(c.to_json())
    return c

def connect(channel):
    """Opens the Google sign-in page in the browser; the user picks the channel (brand account) there."""
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    if not has_client_secret():
        raise RuntimeError("Нет файла data/client_secret.json — см. инструкцию «Подключение YouTube».")
    flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET, SCOPES)
    c = flow.run_local_server(port=0, prompt="consent select_account",
                              success_message="Канал подключён. Можно закрыть эту вкладку и вернуться в YT Studio.")
    yt = build("youtube", "v3", credentials=c, cache_discovery=False)
    items = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
    if not items:
        raise RuntimeError("У выбранного аккаунта нет YouTube-канала.")
    ch = items[0]
    open(_token_path(channel["slug"]), "w").write(c.to_json())
    db.q("UPDATE channels SET yt_channel_id=?, yt_title=?, yt_thumb=? WHERE id=?",
         (ch["id"], ch["snippet"]["title"], ch["snippet"]["thumbnails"]["default"]["url"], channel["id"]))
    return {"yt_channel_id": ch["id"], "yt_title": ch["snippet"]["title"]}

def disconnect(channel):
    p = _token_path(channel["slug"])
    if os.path.exists(p):
        os.remove(p)
    db.q("UPDATE channels SET yt_channel_id=NULL, yt_title=NULL, yt_thumb=NULL WHERE id=?", (channel["id"],))

# ---------------------------------------------------------------- analytics
def refresh_stats(channel, days=28):
    from googleapiclient.discovery import build
    c = creds(channel["slug"])
    if not c:
        raise RuntimeError("Канал не подключён к YouTube.")
    yt = build("youtube", "v3", credentials=c, cache_discovery=False)
    ya = build("youtubeAnalytics", "v2", credentials=c, cache_discovery=False)
    info = yt.channels().list(part="statistics,contentDetails", mine=True).execute()["items"][0]
    st = info["statistics"]
    end = datetime.date.today(); start = end - datetime.timedelta(days=days)
    q = dict(ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat())
    daily = ya.reports().query(metrics="views,estimatedMinutesWatched,averageViewPercentage,subscribersGained,subscribersLost,likes,comments",
                               dimensions="day", sort="day", **q).execute()
    top = ya.reports().query(metrics="views,estimatedMinutesWatched,averageViewPercentage,subscribersGained",
                             dimensions="video", sort="-views", maxResults=10, **q).execute()
    ids = [r[0] for r in top.get("rows", [])]
    titles = {}
    if ids:
        for v in yt.videos().list(part="snippet", id=",".join(ids)).execute().get("items", []):
            titles[v["id"]] = v["snippet"]["title"]
    # recent uploads (incl. ones with no views yet)
    uploads = info["contentDetails"]["relatedPlaylists"]["uploads"]
    recent = []
    pl = yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=15).execute()
    rid = [i["contentDetails"]["videoId"] for i in pl.get("items", [])]
    if rid:
        for v in yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(rid)).execute().get("items", []):
            recent.append(dict(id=v["id"], title=v["snippet"]["title"], published=v["snippet"]["publishedAt"],
                               duration=v["contentDetails"]["duration"], views=int(v["statistics"].get("viewCount", 0)),
                               likes=int(v["statistics"].get("likeCount", 0)), comments=int(v["statistics"].get("commentCount", 0))))
    cols = [h["name"] for h in daily.get("columnHeaders", [])]
    data = dict(
        period=f"{start} — {end}",
        daily=[dict(zip(cols, r)) for r in daily.get("rows", [])],
        top=[dict(id=r[0], title=titles.get(r[0], r[0]), views=r[1], minutes=r[2], avg_view_pct=r[3], subs=r[4]) for r in top.get("rows", [])],
        recent=recent,
    )
    db.q("INSERT INTO snapshots (channel_id, taken, subscribers, views, videos, analytics) VALUES (?,?,?,?,?,?)",
         (channel["id"], db.now(), int(st.get("subscriberCount", 0)), int(st.get("viewCount", 0)), int(st.get("videoCount", 0)), json.dumps(data, ensure_ascii=False)))
    try:
        refresh_video_stats(channel, ya)
    except Exception as e:          # per-video numbers are a bonus; never break the channel snapshot
        print("video stats:", e)
    return latest(channel["id"])

def refresh_video_stats(channel, ya):
    """Lifetime numbers for every video this app uploaded to the channel (one Analytics query per 50 videos)."""
    vids = db.q("SELECT id, youtube_id FROM videos WHERE channel_id=? AND youtube_id IS NOT NULL", (channel["id"],))
    by_yt = {v["youtube_id"]: v["id"] for v in vids}
    ids = list(by_yt)
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        r = ya.reports().query(ids="channel==MINE", startDate="2015-01-01", endDate=datetime.date.today().isoformat(),
                               metrics="views,estimatedMinutesWatched,averageViewPercentage,averageViewDuration,likes,comments,subscribersGained",
                               dimensions="video", filters="video==" + ",".join(chunk), maxResults=50).execute()
        now = db.now()
        for row in r.get("rows", []):
            db.q("INSERT INTO video_stats (video_id, taken, views, minutes, avg_view_pct, avg_view_sec, likes, comments, subs) VALUES (?,?,?,?,?,?,?,?,?)",
                 (by_yt[row[0]], now, *row[1:]))

def video_stats(channel_id):
    """Latest numbers per uploaded video of a channel, with what we know about each video."""
    rows = db.q("""SELECT v.id, v.title, v.folder, v.created, v.publish_at, v.youtube_id, s.views, s.avg_view_pct, s.avg_view_sec,
                          s.likes, s.comments, s.subs, s.taken
                   FROM videos v LEFT JOIN video_stats s ON s.id = (SELECT MAX(id) FROM video_stats WHERE video_id=v.id)
                   WHERE v.channel_id=? AND v.youtube_id IS NOT NULL ORDER BY v.id DESC LIMIT 60""", (channel_id,))
    return rows

def latest(channel_id):
    s = db.q("SELECT * FROM snapshots WHERE channel_id=? ORDER BY id DESC LIMIT 1", (channel_id,), one=True)
    if not s:
        return None
    s["analytics"] = json.loads(s["analytics"] or "{}")
    prev = db.q("SELECT subscribers, views, taken FROM snapshots WHERE channel_id=? AND taken < ? ORDER BY id DESC LIMIT 1",
                (channel_id, s["taken"] - 20 * 3600), one=True)
    s["prev"] = prev
    return s

# ---------------------------------------------------------------- upload
def upload_body(video, publish_at=None):
    """Request body for videos.insert. publish_at (unix time, future) = scheduled: private now, public at that moment."""
    status = dict(privacyStatus=video["visibility"], selfDeclaredMadeForKids=False,
                  containsSyntheticMedia=bool(video["ai_disclosure"]))
    if publish_at:
        status["privacyStatus"] = "private"
        status["publishAt"] = datetime.datetime.fromtimestamp(publish_at, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return dict(
        snippet=dict(title=video["title"][:100], description=video["description"][:5000],
                     tags=[t.strip() for t in (video["tags"] or "").split(",") if t.strip()][:30], categoryId="27"),
        status=status,
    )

def upload(video, channel, path, publish_at=None, on_done=None):
    """Resumable upload in a background thread; progress stored in videos.upload_progress.
    on_done(ok: bool, info: str) is called at the end (used by the autopilot journal)."""
    def run():
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        try:
            c = creds(channel["slug"])
            if not c:
                raise RuntimeError("Канал не подключён к YouTube.")
            yt = build("youtube", "v3", credentials=c, cache_discovery=False)
            body = upload_body(video, publish_at)
            media = MediaFileUpload(path, mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
            req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
            resp = None
            while resp is None:
                status, resp = req.next_chunk()
                if status:
                    db.q("UPDATE videos SET upload_progress=? WHERE id=?", (status.progress(), video["id"]))
            db.q("UPDATE videos SET status='published', youtube_id=?, upload_progress=1, upload_error=NULL, publish_at=? WHERE id=?",
                 (resp["id"], publish_at, video["id"]))
            if on_done:
                on_done(True, resp["id"])
        except Exception as e:
            db.q("UPDATE videos SET upload_error=?, upload_progress=0 WHERE id=?", (str(e)[:500], video["id"]))
            if on_done:
                on_done(False, str(e)[:300])
    db.q("UPDATE videos SET upload_progress=0.001, upload_error=NULL WHERE id=?", (video["id"],))
    threading.Thread(target=run, daemon=True).start()
