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
        out.append(dict(id=k, label=g["label"], params=ps))
    return out
