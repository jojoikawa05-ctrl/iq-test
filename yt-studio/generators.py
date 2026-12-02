"""Registry of video generators. Each generator is a command that writes an mp4 and prints
'STAGE <name>' and 'PROGRESS <done> <total>' lines on stdout. New generators = new entries here."""
import os, sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PY = sys.executable

def _octo_episodes():
    sys.path.insert(0, os.path.join(REPO, "cartoon"))
    try:
        from octo_eps import EPISODES
        return {k: v["title"] for k, v in EPISODES.items()}
    except Exception:
        return {}

GENERATORS = {
    "ai_video": dict(
        label="Claude · видео на любую тему (для любого канала)",
        params=[dict(name="date", label="Дата публикации (необязательно)", type="date")],
        prompt=dict(label="Тема видео", required=True,
                    placeholder="Например: почему кошки всегда падают на лапы. Можно по-русски — Claude напишет сценарий на языке канала."),
        cmd=lambda out, p: [PY, os.path.join(REPO, "yt-studio", "render_video.py"), out, str(p.get("_job", ""))],
        cwd=os.path.join(REPO, "yt-studio"),
        meta=lambda p: dict(title="", description="", tags=""),
    ),
    "octo_episode": dict(
        label="Professor Octo — IQ Short (2 задачи)",
        params=[dict(name="episode", label="Выпуск", type="select", options=_octo_episodes)],
        cmd=lambda out, p: [PY, os.path.join(REPO, "cartoon", "octo_episode.py"), out, p.get("episode", "01")],
        cwd=os.path.join(REPO, "cartoon"),
        meta=lambda p: _octo_meta(p.get("episode", "01")),
    ),
    "demo": dict(
        label="Тест (5 сек, проверка очереди)",
        params=[],
        cmd=lambda out, p: [PY, os.path.join(REPO, "yt-studio", "demo_gen.py"), out],
        cwd=REPO,
        meta=lambda p: dict(title="Test video", description="Queue test", tags=""),
    ),
}

def _octo_meta(ep):
    sys.path.insert(0, os.path.join(REPO, "cartoon")); sys.path.insert(0, os.path.join(REPO, "shorts"))
    from octo_eps import EPISODES
    from organize import pad
    e = EPISODES[ep]
    return dict(title=e["title"] + " #shorts", description=pad(e["desc"]) + "\n\n" + "", tags="iq test,brain teaser,puzzle,riddles,shorts",
                pinned_comment=e["comment"])

def public_list():
    out = []
    for k, g in GENERATORS.items():
        ps = []
        for p in g["params"]:
            p = dict(p)
            if callable(p.get("options")):
                p["options"] = p["options"]()
            ps.append(p)
        out.append(dict(id=k, label=g["label"], params=ps,
                        prompt=g.get("prompt") or dict(label="Запрос / заметка (что сделать)", required=False, placeholder="")))
    return out
