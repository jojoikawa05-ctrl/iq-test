"""Shared bits for the 10-second hero test: script/voice timing, room background,
skill-style captions, finish pass, encoder."""
import math, os, subprocess, sys
import numpy as np
import skia
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "shorts"))
sys.path.insert(0, HERE)
from rig import paint, col, text, OUTLINE, FONT_BLACK, smooth, back_out, clamp
import make_multi
from make_shorts import synth_audio, write_wav, SR

W, H, FPS = 1080, 1920, 30

# ------------------------------------------------------------------ script
LINES = [  # (key, text, gap after)
    ("wait", "Wait...", 0.25),
    ("smarter", "you think you're smarter than me?", 0.55),
    ("ha", "Ha!", 0.35),
    ("okay", "Okay. One question. Ten seconds.", 0.5),
    ("go", "Go!", 0.6),
]

def build_audio(voice="am_puck", start=1.1):
    make_multi.VOICE = voice
    t, out = start, {}
    clips = []
    for key, txt, gap in LINES:
        a = make_multi.tts(txt)
        out[key] = (t, t + len(a) / SR, txt)
        clips.append((t, a))
        t += len(a) / SR + gap
    dur = t + 0.4
    v = np.zeros(int(dur * SR) + SR)
    for st, a in clips:
        s0 = int(st * SR); v[s0:s0 + len(a)] += a
    return out, v[: int(dur * SR)], dur

def mouth_env(voice, fps=FPS):
    hop = SR // fps
    n = len(voice) // hop
    rms = np.sqrt(np.mean(voice[: n * hop].reshape(n, hop) ** 2, axis=1))
    env = np.clip(rms * 7, 0, 1)
    return lambda t: float(env[min(n - 1, max(0, int(t * fps)))])

def write_audio(path, voice, dur, timing):
    ev = [("whoosh", timing["wait"][0] - 0.1), ("pop", timing["wait"][0]), ("pop", timing["ha"][0]),
          ("ding", timing["go"][0]), ("whoosh", timing["okay"][0] - 0.1)]
    write_wav(path, synth_audio(dur, ev, 7, voice=voice, music_vol=0.45))

# ------------------------------------------------------------------ background
BLUE = col(92, 104, 190)        # periwinkle shadow
BLUE_D = col(64, 72, 150)
WARM = col(250, 176, 140)       # salmon light
CREAM = col(252, 236, 214)

def room_picture():
    rec = skia.PictureRecorder()
    c = rec.beginRecording(skia.Rect(-400, -400, W + 400, H + 400))
    c.drawRect(skia.Rect(-400, -400, W + 400, 1380), paint(BLUE))
    # window
    l, t, r, b = 600, 260, 960, 760
    c.drawRect(skia.Rect(l, t, r, b), paint(col(40, 48, 110)))
    c.drawCircle(860, 360, 60, paint(col(255, 250, 225)))
    c.drawCircle(860, 360, 95, paint(col(255, 250, 225, 40)))
    for sx, sy in ((660, 320), (720, 450), (930, 520), (690, 640), (800, 600)):
        c.drawCircle(sx, sy, 3, paint(col(255, 255, 240)))
    c.drawRect(skia.Rect(l - 14, t - 14, r + 14, b + 14), paint(OUTLINE, 10))
    c.drawLine((l + r) / 2, t, (l + r) / 2, b, paint(OUTLINE, 10))
    c.drawLine(l, (t + b) / 2, r, (t + b) / 2, paint(OUTLINE, 10))
    # light shaft (hard diagonal edges) onto wall + floor
    shaft = skia.Path()
    shaft.moveTo(l, b); shaft.lineTo(r, b); shaft.lineTo(r - 260, 1900); shaft.lineTo(l - 520, 1900); shaft.close()
    p = paint(WARM); p.setAlphaf(0.35)
    c.drawPath(shaft, p)
    # shelf with books
    c.drawRect(skia.Rect(60, 520, 440, 540), paint(col(120, 70, 60)))
    x = 80
    for i, (w, h) in enumerate(((34, 120), (28, 100), (40, 130), (26, 90), (36, 115), (30, 105))):
        cc = [col(220, 80, 70), col(250, 200, 90), col(120, 180, 140), CREAM, col(200, 110, 160), col(230, 140, 90)][i]
        c.drawRect(skia.Rect(x, 520 - h, x + w, 520), paint(cc))
        c.drawRect(skia.Rect(x, 520 - h, x + w, 520), paint(OUTLINE, 4))
        x += w + 6
    # floor
    c.drawRect(skia.Rect(-400, 1380, W + 400, H + 400), paint(col(150, 96, 88)))
    for y in range(1420, H + 400, 70):
        c.drawLine(-400, y, W + 400, y, paint(col(120, 74, 70), 4))
    c.drawLine(-400, 1380, W + 400, 1380, paint(OUTLINE, 6))
    # desk lamp
    c.drawRect(skia.Rect(-60, 1180, 330, 1220), paint(col(120, 70, 60)))
    c.drawRect(skia.Rect(-60, 1180, 330, 1220), paint(OUTLINE, 5))
    # small lamp on the desk
    c.drawRect(skia.Rect(150, 1060, 165, 1180), paint(col(60, 50, 60)))
    lamp = skia.Path(); lamp.moveTo(100, 1070); lamp.lineTo(215, 1070); lamp.lineTo(185, 1000); lamp.lineTo(130, 1000); lamp.close()
    c.drawPath(lamp, paint(col(240, 190, 90))); c.drawPath(lamp, paint(OUTLINE, 5))
    c.drawCircle(158, 1090, 70, paint(col(255, 220, 160, 45)))
    return rec.finishRecordingAsPicture()

def room_live(c, t):
    # twinkling stars and lamp glint
    for i, (sx, sy) in enumerate(((660, 320), (720, 450), (930, 520), (690, 640), (800, 600))):
        a = 0.5 + 0.5 * math.sin(t * 3 + i * 1.7)
        c.drawCircle(sx, sy, 3 + 3 * a, paint(col(255, 255, 240), alpha=0.4 + 0.6 * a))
    # floating dust in light shaft
    for i in range(14):
        x = 450 + ((i * 97 + t * 18) % 420) - i * 14
        y = 900 + ((i * 131 + t * 25) % 800)
        c.drawCircle(x, y, 2.5, paint(col(255, 230, 200), alpha=0.5))

# ------------------------------------------------------------------ captions (skill style)
def caption_chunks(timing):
    chunks = []
    for key, (st, en, txt) in timing.items():
        words = txt.split()
        lens = [len(w) + 1 for w in words]
        tot = sum(lens)
        t = st
        group, gst = [], st
        for w, L in zip(words, lens):
            d = (en - st) * L / tot
            group.append(w)
            if len(group) == 3 or w[-1] in ".?!,":
                chunks.append((gst, t + d, " ".join(group))); group = []; gst = t + d
            t += d
        if group:
            chunks.append((gst, en, " ".join(group)))
    return chunks

def draw_caption(c, chunks, t):
    for st, en, s in chunks:
        if st <= t < en + 0.12:
            a = 0.45 if t - st < 3 / FPS else 1.0
            text(c, s.upper(), W / 2, 1640, 78, col(255, 226, 26), stroke=16, alpha=a)
            return

# ------------------------------------------------------------------ finish + encode
_rng = np.random.default_rng(3)
_vig = None

def finish(arr):
    global _vig
    if _vig is None:
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
        _vig = np.clip(1 - 0.28 * d ** 2, 0.6, 1)[..., None]
    rgb = arr[..., :3].astype(np.float32)
    rgb = rgb * _vig
    rgb = rgb * np.array([1.03, 1.0, 0.95]) + np.array([8, 4, 2])           # warm, lifted blacks
    g = _rng.normal(0, 3.5, (H // 2, W // 2)).repeat(2, 0).repeat(2, 1)[..., None]
    rgb += g
    return np.clip(rgb, 0, 255).astype(np.uint8)

def encoder(path, wav):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", path],
                            stdin=subprocess.PIPE)

class Spring:
    def __init__(self, x, k=120.0, zeta=0.5):
        self.x, self.v, self.k, self.c = x, 0.0, k, 2 * math.sqrt(k) * zeta
    def update(self, target, dt=1 / FPS, sub=4):
        h = dt / sub
        for _ in range(sub):
            self.v += (self.k * (target - self.x) - self.c * self.v) * h
            self.x += self.v * h
        return self.x
