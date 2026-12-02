"""Universal generator: any channel + any topic -> script (Claude) -> voice (Kokoro) -> animated video.

Usage: python render_video.py OUT.mp4 JOB_ID
Prints 'STAGE <name>' and 'PROGRESS <done> <total>' lines for the job queue. Writes OUT.mp4 and OUT.mp4.json
(title, description, tags, pinned comment, script) which the worker stores as the video's meta.
Drawing uses Skia in its native BGRA premultiplied format - other pixel formats are ~500x slower."""
import json, math, os, re, subprocess, sys, time, wave
import numpy as np
import skia
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import db, profiles, scriptwriter  # noqa: E402

FONTS = os.path.join(REPO, "assets", "fonts")
TTS_DIR = os.path.join(REPO, "shorts", "tts")
F_BLACK, F_BOLD, F_SEMI = "Montserrat-Black.otf", "Montserrat-ExtraBold.otf", "Montserrat-SemiBold.otf"
FPS, SR = 30, 44100
LEAD, GAP, TAIL = 0.3, 0.35, 0.9

def say(*a):
    print(*a, flush=True)

# ------------------------------------------------------------------ math / colour
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3

def back(x):
    x = clamp(x); c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def hex_rgb(h):
    h = (h or "").lstrip("#")
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return (91, 140, 255)

def mix(a, b, k):
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))

def C(rgb, a=255):
    return skia.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(a))

def palette(color, style):
    acc = hex_rgb(color)
    lum = 0.299 * acc[0] + 0.587 * acc[1] + 0.114 * acc[2]
    yellowish = acc[0] > 180 and acc[1] > 150 and acc[2] < 120
    if style == "light":
        accent = mix(acc, (0, 0, 0), 0.35 if lum > 150 else 0.05)
        return dict(bg_top=(248, 247, 243), bg_bot=mix(acc, (255, 255, 255), 0.84), fg=(22, 22, 34), dim=(90, 90, 110),
                    panel=(255, 255, 255), line=accent, accent=accent, hi=accent, outline=(255, 255, 255), grid=False)
    accent = mix(acc, (255, 255, 255), 0.25) if lum < 90 else acc
    return dict(bg_top=mix(acc, (6, 6, 12), 0.78), bg_bot=(6, 6, 12), fg=(255, 255, 255), dim=(170, 170, 195),
                panel=mix(acc, (12, 12, 20), 0.86), line=accent, accent=accent,
                hi=(80, 220, 255) if yellowish else (255, 214, 10), outline=(0, 0, 0), grid=True)

# ------------------------------------------------------------------ skia helpers
_tf, _em = {}, {}

def font(name, size):
    if name not in _tf:
        _tf[name] = skia.Typeface.MakeFromFile(os.path.join(FONTS, name))
    f = skia.Font(_tf[name], size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f

def paint(rgb, a=1.0, stroke=0):
    p = skia.Paint(AntiAlias=True, Color=C(rgb))
    p.setAlphaf(clamp(a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeJoin(skia.Paint.kRound_Join)
    return p

def bgra_image(rgba):
    """uint8 RGBA (straight alpha) -> skia image in the fast native format."""
    a = rgba.astype(np.float32)
    al = a[..., 3:4] / 255.0
    out = np.empty_like(rgba)
    out[..., 0] = (a[..., 2] * al[..., 0]).astype(np.uint8)
    out[..., 1] = (a[..., 1] * al[..., 0]).astype(np.uint8)
    out[..., 2] = (a[..., 0] * al[..., 0]).astype(np.uint8)
    out[..., 3] = rgba[..., 3]
    return skia.Image.fromarray(np.ascontiguousarray(out), colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType)

def emoji(ch, size):
    key = (ch, size)
    if key not in _em:
        img = None
        try:
            f = ImageFont.truetype(os.path.join(FONTS, "NotoColorEmoji.ttf"), 109)
            im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((110, 110), ch, font=f, embedded_color=True, anchor="mm")
            box = im.getbbox()
            if box:
                im = im.crop(box)
                k = size / max(im.size)
                im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
                img = bgra_image(np.array(im))
        except Exception:
            img = None
        _em[key] = img
    return _em[key]

def draw_image(c, img, x, y, scale=1.0, alpha=1.0):
    if img is None or scale <= 0.01 or alpha <= 0.01:
        return
    c.save(); c.translate(x, y); c.scale(scale, scale)
    p = skia.Paint(AntiAlias=True); p.setAlphaf(clamp(alpha))
    c.drawImage(img, -img.width() / 2, -img.height() / 2, skia.SamplingOptions(skia.FilterMode.kLinear), p)
    c.restore()

def wrap(text, name, size, max_w, max_lines, min_size=30):
    words = text.split()
    while True:
        f = font(name, size)
        lines, cur = [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if not cur or f.measureText(t) <= max_w:
                cur = t
            else:
                lines.append(cur); cur = w
        if cur:
            lines.append(cur)
        fits = len(lines) <= max_lines and all(f.measureText(l) <= max_w for l in lines)
        if fits or size <= min_size:
            return lines, size
        size = max(min_size, int(size * 0.9))

def draw_lines(c, P, lines, name, size, x, cy, rgb, alpha=1.0, align="center", outline=True, lh=1.13):
    if alpha <= 0.01 or not lines:
        return
    f = font(name, size)
    y = cy - len(lines) * size * lh / 2 + size * 0.78
    for ln in lines:
        w = f.measureText(ln)
        x0 = x - w / 2 if align == "center" else x
        blob = skia.TextBlob.MakeFromString(ln, f)
        if outline and P["outline"]:
            c.drawTextBlob(blob, x0, y, paint(P["outline"], alpha, stroke=max(4, size * 0.13)))
        c.drawTextBlob(blob, x0, y, paint(rgb, alpha))
        y += size * lh

def block_h(lines, size, lh=1.13):
    return len(lines) * size * lh

def panel(c, P, l, t, r, b, alpha, line_rgb=None, rad=34):
    if alpha <= 0.01:
        return
    rect = skia.Rect(l, t, r, b)
    c.drawRoundRect(rect, rad, rad, paint(P["panel"], alpha))
    c.drawRoundRect(rect, rad, rad, paint(line_rgb or P["line"], alpha * 0.9, stroke=4))

# ------------------------------------------------------------------ layout & background
def layout(fmt):
    if fmt == "short":   # keep text away from the Shorts UI: right 14 %, bottom 22 %
        return dict(W=1080, H=1920, cx=500, cw=860, cy=760, cap_y=1330, title=104, body=54, cap=60, cap_words=3, upper=True)
    return dict(W=1920, H=1080, cx=960, cw=1500, cy=470, cap_y=955, title=96, body=50, cap=50, cap_words=6, upper=False)

def background(L, P, margin):
    W, H = L["W"] + 2 * margin, L["H"] + 2 * margin
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    img = np.array(P["bg_top"], np.float32) * (1 - y) + np.array(P["bg_bot"], np.float32) * y
    img = np.repeat(img, W, axis=1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rnd = np.random.default_rng(7)
    for _ in range(4):
        bx, by, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0.25, 0.45) * min(W, H)
        d = np.clip(1 - np.sqrt((xx - bx) ** 2 + (yy - by) ** 2) / r, 0, 1) ** 2
        img += d[..., None] * (np.array(P["accent"], np.float32) - img) * 0.22
    if P["grid"]:
        img[::90, :, :] += 7; img[:, ::90, :] += 7
    rgba = np.concatenate([np.clip(img, 0, 255).astype(np.uint8), np.full((H, W, 1), 255, np.uint8)], axis=2)
    return bgra_image(rgba)

# ------------------------------------------------------------------ audio
_kokoro = None

def tts(text, voice, speed):
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(os.path.join(TTS_DIR, "model.onnx"), os.path.join(TTS_DIR, "voices.npz"))
    a, sr = _kokoro.create(text, voice=voice, speed=speed, lang="en-us")
    a = np.asarray(a, dtype=np.float64)
    nz = np.where(np.abs(a) > 0.01)[0]
    if len(nz):
        a = a[max(0, nz[0] - 300): nz[-1] + 1500]
    a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
    return a * (0.8 / (np.abs(a).max() + 1e-9))

def sfx(kind, rnd):
    if kind == "whoosh":
        n = int(0.45 * SR); st = np.arange(n) / SR
        noise = np.convolve(rnd.normal(0, 1, n), np.ones(40) / 40, mode="same")
        return 0.5 * np.sin(np.pi * st / 0.45) ** 2 * noise
    if kind == "pop":
        n = int(0.12 * SR); st = np.arange(n) / SR
        return 0.22 * np.exp(-st * 30) * np.sin(2 * np.pi * np.cumsum(500 + 900 * st / 0.12) / SR)
    n = int(1.2 * SR); st = np.arange(n) / SR                         # ding
    return 0.5 * np.exp(-st * 3.2) * sum(a * np.sin(2 * np.pi * f * st) for f, a in ((1046.5, .3), (1318.5, .2), (1568, .15)))

def mix_audio(total, voice, events):
    n = int(total * SR)
    t = np.arange(n) / SR
    music = np.zeros(n)
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [261.63, 329.63, 392.0], [196.0, 246.94, 293.66]]
    bar = 2.4
    for i in range(int(total / bar) + 1):
        s, e = int(i * bar * SR), min(n, int((i + 1) * bar * SR))
        if s >= n:
            break
        seg = t[s:e] - i * bar
        env = np.minimum(1, seg / 0.5) * np.minimum(1, (bar - seg) / 0.5)
        for f in chords[i % 4]:
            music[s:e] += 0.028 * env * (np.sin(2 * np.pi * f * seg) + 0.25 * np.sin(4 * np.pi * f * seg))
    v = np.zeros(n); m = min(n, len(voice)); v[:m] = voice[:m]
    win = int(0.3 * SR)
    c = np.concatenate([[0.0], np.cumsum(np.abs(v) > 0.01)])
    idx = np.arange(n)
    act = (c[np.minimum(idx + win // 2, n)] - c[np.maximum(idx - win // 2, 0)]) / win
    out = music * (1 - 0.7 * np.clip(act * 4, 0, 1)) + v
    rnd = np.random.default_rng(1)
    for kind, start in events:
        s = int(max(0, start) * SR); sig = sfx(kind, rnd); e = min(n, s + len(sig))
        if s < n:
            out[s:e] += sig[: e - s]
    out = np.tanh(out * 1.1) * 0.9
    return (out * 32767).astype(np.int16)

def write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.stack([samples, samples], axis=1).tobytes())

def video_codec():
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=256x256:d=0.2",
                            "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True, timeout=30)
        if r.returncode == 0:
            return ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "23", "-b:v", "0", "-maxrate", "14M", "-bufsize", "28M"]
    except Exception:
        pass
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21"]

# ------------------------------------------------------------------ scenes
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")

def count_up(s, k):
    m = NUM.search(s)
    if not m or k >= 1:
        return s
    raw = m.group(0)
    if re.fullmatch(r"1[0-9]{3}|20[0-9]{2}", raw):     # a year: show as is, no count-up
        return s
    val = float(raw.replace(",", "")) * ease_out(k)
    dec = len(raw.split(".")[1]) if "." in raw else 0
    txt = f"{val:,.{dec}f}" if "," in raw else f"{val:.{dec}f}"
    return s[:m.start()] + txt + s[m.end():]

def prepare(sc, L):
    """Pre-wrap all text of a scene once."""
    cw, kind = L["cw"], sc["kind"]
    sc["_e"] = emoji(sc["emoji"], 200) if sc["emoji"] else None
    if kind == "title":
        sc["_h"] = wrap(sc["heading"], F_BLACK, L["title"], cw, 4)
    elif kind == "bullets":
        sc["_h"] = wrap(sc["heading"], F_BLACK, int(L["title"] * 0.7), cw, 2)
        sc["_i"] = [wrap(it, F_BOLD, L["body"], cw - 150, 2) for it in sc["items"]]
    elif kind == "big_number":
        sc["_h"] = wrap(sc["heading"], F_BLACK, int(L["title"] * 0.62), cw, 2)
        size = 300 if L["W"] < L["H"] else 240
        while size > 90 and font(F_BLACK, size).measureText(sc["number"]) > cw:
            size = int(size * 0.92)
        sc["_n"] = size
        sc["_l"] = wrap(sc["items"][0] if sc["items"] else "", F_BOLD, int(L["body"] * 1.1), cw, 2)
    elif kind == "compare":
        sc["_h"] = wrap(sc["heading"], F_BLACK, int(L["title"] * 0.66), cw, 2)
        pw = cw - 80 if L["W"] < L["H"] else cw / 2 - 120
        sc["_ab"] = [wrap(t, F_BOLD, int(L["body"] * 1.1), pw, 3) for t in sc["items"][:2]]
    elif kind == "quote":
        sc["_h"] = wrap("“" + sc["heading"].strip("\"“”") + "”", F_SEMI, int(L["title"] * 0.7), cw, 5)
        sc["_a"] = wrap(("— " + sc["items"][0]) if sc["items"] else "", F_BOLD, int(L["body"] * 0.9), cw, 1)
    elif kind == "question":
        sc["_h"] = wrap(sc["heading"], F_BLACK, int(L["title"] * 0.9), cw, 4)
    else:  # fact
        sc["_h"] = wrap(sc["heading"], F_BLACK, int(L["title"] * 0.78), cw, 3)
        sc["_b"] = wrap(sc["items"][0] if sc["items"] else "", F_SEMI, L["body"], cw - 80, 4)

def draw_scene(c, P, L, sc, lt):
    d = sc["t1"] - sc["t0"]
    vd = sc["vd"]
    out = clamp((d - lt) / 0.3)
    k = back(lt / 0.45)
    a = clamp(lt / 0.25) * out
    cx, cy, cw = L["cx"], L["cy"], L["cw"]
    kind = sc["kind"]
    if kind == "title":
        lines, size = sc["_h"]
        hh = block_h(lines, size)
        if sc["_e"] is not None:
            draw_image(c, sc["_e"], cx, cy - hh / 2 - 150, 0.6 + 0.4 * k, a)
        draw_lines(c, P, lines, F_BLACK, size, cx, cy + 40 * (1 - ease_out(lt / 0.4)), P["fg"], a)
        bw = 260 * ease_out((lt - 0.2) / 0.5)
        c.drawRoundRect(skia.Rect(cx - bw / 2, cy + hh / 2 + 34, cx + bw / 2, cy + hh / 2 + 48), 7, 7, paint(P["accent"], a))
    elif kind == "bullets":
        hl, hs = sc["_h"]
        rows = [max(block_h(*it) + 44, 110) for it in sc["_i"]]
        total = block_h(hl, hs) + 40 + sum(rows) + 22 * (len(rows) - 1)
        y = cy - total / 2
        draw_lines(c, P, hl, F_BLACK, hs, cx, y + block_h(hl, hs) / 2, P["fg"], a)
        y += block_h(hl, hs) + 40
        step = max(0.45, vd * 0.75 / max(1, len(rows)))
        for i, ((ln, s), rh) in enumerate(zip(sc["_i"], rows)):
            ki = (lt - 0.25 - i * step) / 0.35
            if ki > 0:
                ai = clamp(ki) * out
                dx = -70 * (1 - ease_out(ki))
                l, r = cx - cw / 2 + dx, cx + cw / 2 + dx
                panel(c, P, l, y, r, y + rh, ai)
                c.drawCircle(l + 60, y + rh / 2, 30, paint(P["accent"], ai))
                draw_lines(c, P, [str(i + 1)], F_BLACK, 36, l + 60, y + rh / 2, P["bg_bot"], ai, outline=False)
                draw_lines(c, P, ln, F_BOLD, s, l + 115, y + rh / 2, P["fg"], ai, align="left")
            y += rh + 22
    elif kind == "big_number":
        hl, hs = sc["_h"]
        draw_lines(c, P, hl, F_BLACK, hs, cx, cy - sc["_n"] * 0.55 - block_h(hl, hs) / 2 - 30, P["fg"], a)
        num = count_up(sc["number"], lt / 1.1)
        draw_lines(c, P, [num], F_BLACK, int(sc["_n"] * (0.85 + 0.15 * k)), cx, cy + 20, P["accent"], a)
        ll, ls = sc["_l"]
        draw_lines(c, P, ll, F_BOLD, ls, cx, cy + sc["_n"] * 0.55 + block_h(ll, ls) / 2 + 40, P["dim"] if P["grid"] else P["fg"], a * clamp((lt - 0.8) / 0.4))
    elif kind == "compare":
        hl, hs = sc["_h"]
        vertical = L["W"] < L["H"]
        ph = max(block_h(*sc["_ab"][0]), block_h(*sc["_ab"][1])) + 90
        if vertical:
            top = cy - ph - 40
            draw_lines(c, P, hl, F_BLACK, hs, cx, top - block_h(hl, hs) / 2 - 50, P["fg"], a)
            boxes = [(cx - cw / 2, top, cx + cw / 2, top + ph), (cx - cw / 2, cy + 40, cx + cw / 2, cy + 40 + ph)]
            vs = (cx, cy)
        else:
            top = cy - ph / 2 + 40
            draw_lines(c, P, hl, F_BLACK, hs, cx, top - block_h(hl, hs) / 2 - 50, P["fg"], a)
            boxes = [(cx - cw / 2, top, cx - 60, top + ph), (cx + 60, top, cx + cw / 2, top + ph)]
            vs = (cx, top + ph / 2)
        for i, ((l, t, r, b), (ln, s)) in enumerate(zip(boxes, sc["_ab"])):
            ki = (lt - (0.2 if i == 0 else max(0.6, vd * 0.45))) / 0.35
            if ki > 0:
                ai = clamp(ki) * out
                panel(c, P, l, t, r, b, ai, P["accent"] if i == 0 else P["hi"])
                draw_lines(c, P, ln, F_BOLD, s, (l + r) / 2, (t + b) / 2, P["fg"], ai)
        kv = back((lt - 0.4) / 0.4)
        if kv > 0:
            c.drawCircle(vs[0], vs[1], 62 * kv, paint(P["hi"], a))
            draw_lines(c, P, ["VS"], F_BLACK, int(48 * kv) + 1, vs[0], vs[1], P["bg_bot"], a, outline=False)
    elif kind == "quote":
        hl, hs = sc["_h"]
        draw_lines(c, P, ["“"], F_BLACK, 360, cx, cy - block_h(hl, hs) / 2 - 90, P["accent"], a * 0.9, outline=False)
        draw_lines(c, P, hl, F_SEMI, hs, cx, cy + 30, P["fg"], a)
        al, as_ = sc["_a"]
        draw_lines(c, P, al, F_BOLD, as_, cx, cy + block_h(hl, hs) / 2 + 90, P["accent"], a * clamp((lt - 0.6) / 0.4))
    elif kind == "question":
        pulse = 1 + 0.04 * math.sin(lt * 4)
        draw_lines(c, P, ["?"], F_BLACK, int(760 * pulse), cx, cy, P["accent"], a * 0.22, outline=False)
        if sc["_e"] is not None:
            draw_image(c, sc["_e"], cx, cy - block_h(*sc["_h"]) / 2 - 130, 0.55 * (0.6 + 0.4 * k), a)
        draw_lines(c, P, sc["_h"][0], F_BLACK, sc["_h"][1], cx, cy, P["fg"], a)
    else:  # fact
        hl, hs = sc["_h"]
        bl, bs = sc["_b"]
        bh = block_h(bl, bs) + 70 if bl else 0
        total = (200 if sc["_e"] is not None else 0) + block_h(hl, hs) + (40 + bh if bh else 0)
        y = cy - total / 2
        if sc["_e"] is not None:
            draw_image(c, sc["_e"], cx, y + 85, 0.6 + 0.4 * k, a); y += 200
        draw_lines(c, P, hl, F_BLACK, hs, cx, y + block_h(hl, hs) / 2, P["fg"], a)
        y += block_h(hl, hs) + 40
        if bh:
            kb = clamp((lt - 0.45) / 0.35) * out
            panel(c, P, cx - cw / 2, y + 30 * (1 - ease_out(kb)), cx + cw / 2, y + bh + 30 * (1 - ease_out(kb)), kb)
            draw_lines(c, P, bl, F_SEMI, bs, cx, y + bh / 2 + 30 * (1 - ease_out(kb)), P["fg"], kb)

def caption_chunks(scenes, max_words):
    chunks = []
    for sc in scenes:
        words = sc["narration"].split()
        total = sum(len(w) + 1 for w in words)
        t, cur = sc["vs"], []
        for w in words:
            d = sc["vd"] * (len(w) + 1) / total
            cur.append((w, t, t + d)); t += d
            if len(cur) >= max_words or w[-1] in ".?!,:;":
                chunks.append(cur); cur = []
        if cur:
            chunks.append(cur)
    return chunks

def draw_caption(c, P, L, chunks, t):
    for ch in chunks:
        if ch[0][1] <= t < ch[-1][2] + 0.05:
            cur = next((i for i, w in enumerate(ch) if w[1] <= t < w[2]), len(ch) - 1)
            words = [w[0].upper() if L["upper"] else w[0] for w in ch]
            size = L["cap"]
            f = font(F_BLACK, size)
            space = f.measureText(" ")
            widths = [f.measureText(w) for w in words]
            total = sum(widths) + space * (len(words) - 1)
            while total > L["cw"] and size > 30:
                size = int(size * 0.9); f = font(F_BLACK, size); space = f.measureText(" ")
                widths = [f.measureText(w) for w in words]; total = sum(widths) + space * (len(words) - 1)
            k = 0.9 + 0.1 * back((t - ch[0][1]) / 0.15)
            c.save(); c.translate(L["cx"], L["cap_y"]); c.scale(k, k)
            x = -total / 2
            if not P["grid"]:   # light style: soft plate behind captions
                c.drawRoundRect(skia.Rect(x - 24, -size * 0.95, x + total + 24, size * 0.5), 18, 18, paint((255, 255, 255), 0.85))
            for i, (w, ww) in enumerate(zip(words, widths)):
                blob = skia.TextBlob.MakeFromString(w, f)
                if P["grid"]:
                    c.drawTextBlob(blob, x, size * 0.3, paint((0, 0, 0), 1, stroke=size * 0.18))
                c.drawTextBlob(blob, x, size * 0.3, paint(P["hi"] if i == cur else P["fg"]))
                x += ww + space
            c.restore()
            return

# ------------------------------------------------------------------ main
def main():
    out, jid = sys.argv[1], int(sys.argv[2])
    job = db.q("SELECT * FROM jobs WHERE id=?", (jid,), one=True)
    ch = db.q("SELECT * FROM channels WHERE id=?", (job["channel_id"],), one=True)
    prof = profiles.get(ch)
    params = json.loads(job["params"] or "{}")

    say("STAGE script")
    say("Сценарий пишет " + ("Claude" if scriptwriter.has_claude() else "программа по вашему тексту (без Claude)"))
    try:
        script = scriptwriter.write(ch, prof, job["prompt"], params.get("date", ""), params.get("note", ""))
    except scriptwriter.ScriptError as e:
        say("ОШИБКА:", e); sys.exit(2)
    scenes = script["scenes"]
    say(f"Сценарий: «{script['title']}», сцен: {len(scenes)}")

    say("STAGE voice")
    speed = 1.05 if prof["format"] == "short" else 1.0
    t, parts, events = LEAD, [], []
    for i, sc in enumerate(scenes):
        a = tts(sc["narration"], prof["voice"], speed)
        sc["t0"], sc["vs"], sc["vd"] = t - (0.15 if i else LEAD), t, len(a) / SR
        parts.append((t, a))
        if i:
            events.append(("whoosh", t - 0.3))
        if sc["kind"] == "bullets":
            step = max(0.45, sc["vd"] * 0.75 / max(1, len(sc["items"])))
            events += [("pop", sc["t0"] + 0.25 + j * step) for j in range(len(sc["items"]))]
        if sc["kind"] == "big_number":
            events.append(("ding", sc["t0"] + 1.1))
        t += sc["vd"] + GAP
        sc["t1"] = t - 0.15
        say(f"PROGRESS {i + 1} {len(scenes) * 4}")
    total = t + TAIL
    scenes[-1]["t1"] = total
    voice = np.zeros(int(total * SR) + 1)
    for start, a in parts:
        s = int(start * SR); voice[s:s + len(a)] += a
    wav = out + ".wav"
    write_wav(wav, mix_audio(total, voice, events))
    if prof["format"] == "short" and total > 59.5:
        say(f"Внимание: озвучка длиннее 60 с ({total:.1f} с) — YouTube не примет это как Shorts. Уменьшите длительность в профиле.")

    say("STAGE render")
    L = layout(prof["format"])
    P = palette(ch.get("color"), prof["style"])
    W, H = L["W"], L["H"]
    for sc in scenes:
        prepare(sc, L)
    margin = 60
    bg = background(L, P, margin)
    chunks = caption_chunks(scenes, L["cap_words"])
    surf = skia.Surface.MakeRasterN32Premul(W, H)
    c = surf.getCanvas()
    frame = np.zeros((H, W, 4), np.uint8)
    info = skia.ImageInfo.Make(W, H, skia.kBGRA_8888_ColorType, skia.kPremul_AlphaType)
    n = int(total * FPS)
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-i", wav, *video_codec(), "-pix_fmt", "yuv420p",
                             "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                             "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    name_font = font(F_BOLD, 34)
    t0 = time.time()
    si = 0
    for fi in range(n):
        tt = fi / FPS
        ox = int(margin * 0.7 * math.sin(tt * 0.13)); oy = int(margin * 0.7 * math.cos(tt * 0.1))
        c.drawImage(bg, -margin + ox, -margin + oy)
        while si < len(scenes) - 1 and tt >= scenes[si + 1]["t0"]:
            si += 1
        for j in (si - 1, si):          # previous scene may still be fading out
            if 0 <= j < len(scenes) and scenes[j]["t0"] <= tt < scenes[j]["t1"]:
                draw_scene(c, P, L, scenes[j], tt - scenes[j]["t0"])
        draw_caption(c, P, L, chunks, tt)
        bar_y = 40 if W < H else 26
        c.drawRoundRect(skia.Rect(60, bar_y, W - 60, bar_y + 8), 4, 4, paint(P["fg"], 0.15))
        c.drawRoundRect(skia.Rect(60, bar_y, 60 + (W - 120) * tt / total, bar_y + 8), 4, 4, paint(P["accent"]))
        c.drawCircle(78, bar_y + 46, 10, paint(P["accent"]))
        c.drawString(ch["name"], 100, bar_y + 58, name_font, paint(P["fg"], 0.75))
        surf.readPixels(info, frame)
        proc.stdin.write(frame.tobytes())
        if fi % 15 == 0:
            say(f"PROGRESS {len(scenes) + int(fi / n * len(scenes) * 3)} {len(scenes) * 4}")
    proc.stdin.close()
    rc = proc.wait()
    os.remove(wav)
    if rc != 0:
        say("ОШИБКА: ffmpeg не смог собрать видео"); sys.exit(3)
    say(f"Готово: {total:.1f} с видео за {time.time() - t0:.0f} с рендера")
    meta = dict(title=script["title"], description=script["description"], tags=", ".join(script["tags"]),
                pinned_comment=script["pinned_comment"], format=prof["format"], duration=round(total, 1),
                script=[{k: v for k, v in sc.items() if not k.startswith("_")} for sc in scenes])
    with open(out + ".json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
