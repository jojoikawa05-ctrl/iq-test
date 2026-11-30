#!/usr/bin/env python3
"""Generate vertical (1080x1920) IQ / brain-teaser YouTube Shorts.

Each short: hook + puzzle -> 10 s countdown with ticks -> answer reveal with
explanation -> call to action. Audio (music bed, ticks, whoosh, ding) is
synthesised, so there are no copyright issues.

Usage: python3 make_shorts.py [out_dir] [puzzle_id ...]
"""
import math, os, subprocess, sys, wave, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
SR = 44100
_FD = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "assets", "fonts") + __import__("os").sep
FONT_BLACK = _FD + "Montserrat-Black.otf"
FONT_BOLD = _FD + "Montserrat-ExtraBold.otf"
FONT_SEMI = _FD + "Montserrat-SemiBold.otf"
FONT_EMOJI = _FD + "NotoColorEmoji.ttf"

YELLOW = (255, 214, 10)
WHITE = (255, 255, 255)
GREEN = (46, 230, 120)
RED = (255, 72, 88)
CYAN = (80, 220, 255)

_fonts = {}
def font(path, size):
    key = (path, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]

_emoji = {}
def emoji_img(ch, size):
    key = (ch, size)
    if key not in _emoji:
        f = ImageFont.truetype(FONT_EMOJI, 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
        im = im.crop(im.getbbox())
        s = size / max(im.size)
        _emoji[key] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return _emoji[key]

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease_out_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3

# ---------------------------------------------------------------- drawing
def text_sprite(txt, path, size, fill=WHITE, stroke=8, stroke_fill=(0, 0, 0)):
    f = font(path, size)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((-l + 2, -t + 2), txt, font=f, fill=fill,
                            stroke_width=stroke, stroke_fill=stroke_fill)
    return im

def fit(sp, max_w=1000):
    if sp.width <= max_w:
        return sp
    k = max_w / sp.width
    return sp.resize((max_w, int(sp.height * k)), Image.LANCZOS)

def row_sprite(tokens, size, gap=18, path=FONT_BLACK, stroke=8):
    """tokens: list of strings; single emoji chars rendered as emoji, others as text."""
    parts = []
    for tok in tokens:
        if isinstance(tok, tuple):          # (text, color)
            parts.append(text_sprite(tok[0], path, size, fill=tok[1], stroke=stroke))
        elif is_emoji(tok):
            parts.append(emoji_img(tok, int(size * 1.15)))
        else:
            parts.append(text_sprite(tok, path, size, stroke=stroke))
    w = sum(p.width for p in parts) + gap * (len(parts) - 1)
    h = max(p.height for p in parts)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = 0
    for p in parts:
        im.alpha_composite(p, (x, (h - p.height) // 2))
        x += p.width + gap
    return im

def is_emoji(s):
    return any(ord(c) > 0x2500 for c in s) and not any(c.isalnum() for c in s)

def paste_center(canvas, sprite, cx, cy, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    sp = sprite
    if abs(scale - 1.0) > 0.01:
        sp = sprite.resize((max(1, int(sprite.width * scale)), max(1, int(sprite.height * scale))), Image.BILINEAR)
    if alpha < 0.99:
        sp = sp.copy()
        a = sp.getchannel("A").point(lambda v: int(v * alpha))
        sp.putalpha(a)
    canvas.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)))

def rounded_panel(w, h, fill=(255, 255, 255, 28), outline=(255, 255, 255, 70), r=48, width=4):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill, outline=outline, width=width)
    return im

# ---------------------------------------------------------------- background
def make_background(seed, palette):
    top, bottom = palette
    y = np.linspace(0, 1, H)[:, None, None]
    g = (np.array(top)[None, None, :] * (1 - y) + np.array(bottom)[None, None, :] * y)
    g = np.repeat(g, W, axis=1).astype(np.uint8)
    bg = Image.fromarray(g, "RGB").convert("RGBA")
    # subtle grid
    d = ImageDraw.Draw(bg)
    for x in range(0, W, 90):
        d.line((x, 0, x, H), fill=(255, 255, 255, 10))
    for yy in range(0, H, 90):
        d.line((0, yy, W, yy), fill=(255, 255, 255, 10))
    blob = Image.new("RGBA", (420, 420), (0, 0, 0, 0))
    ImageDraw.Draw(blob).ellipse((60, 60, 360, 360), fill=(255, 255, 255, 38))
    blob = blob.filter(ImageFilter.GaussianBlur(60))
    rnd = random.Random(seed)
    blobs = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0.2, 0.6), rnd.uniform(0, 6.28)) for _ in range(5)]
    return bg, blob, blobs

def draw_background(bgdata, t):
    bg, blob, blobs = bgdata
    im = bg.copy()
    for (x, y, sp, ph) in blobs:
        bx = x + math.sin(t * sp + ph) * 120 - blob.width / 2
        by = y + math.cos(t * sp * 0.8 + ph) * 160 - blob.height / 2
        im.alpha_composite(blob, (int(bx), int(by)))
    return im

# ---------------------------------------------------------------- audio
def synth_audio(duration, events, seed=0, voice=None, music_vol=1.0):
    n = int(duration * SR)
    out = np.zeros(n)
    tt = np.arange(n) / SR
    # music bed: soft chord pad + gentle arpeggio (Am F C G)
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [261.63, 329.63, 392.0], [196.0, 246.94, 293.66]]
    bar = 2.0
    for i in range(int(duration / bar) + 1):
        ch = chords[i % 4]
        s, e = int(i * bar * SR), min(n, int((i + 1) * bar * SR))
        if s >= n:
            break
        seg = tt[s:e] - i * bar
        env = np.minimum(1, seg / 0.4) * np.minimum(1, (bar - seg) / 0.4)
        for f in ch:
            out[s:e] += 0.035 * env * (np.sin(2 * np.pi * f * seg) + 0.3 * np.sin(4 * np.pi * f * seg))
        for k in range(8):
            f = ch[k % 3] * (2 if k >= 3 else 1)
            ns = s + int(k * 0.25 * SR)
            ne = min(n, ns + int(0.24 * SR))
            if ns >= n:
                break
            st = tt[ns:ne] - tt[ns]
            out[ns:ne] += 0.03 * np.exp(-st * 9) * np.sin(2 * np.pi * f * st)
    out *= music_vol
    if voice is not None:
        v = np.zeros(n); m = min(n, len(voice)); v[:m] = voice[:m]
        L = int(0.3 * SR)
        c = np.concatenate([[0.0], np.cumsum(np.abs(v) > 0.01)])
        idx = np.arange(n)
        env = (c[np.minimum(idx + L // 2, n)] - c[np.maximum(idx - L // 2, 0)]) / L
        out *= 1 - 0.65 * np.clip(env * 4, 0, 1)
        out += v
    def add(start, sig):
        s = int(start * SR)
        e = min(n, s + len(sig))
        if s < n:
            out[s:e] += sig[: e - s]
    rnd = np.random.default_rng(seed)
    for kind, start in events:
        if kind in ("tick", "tick_hi"):
            L = int(0.06 * SR); st = np.arange(L) / SR
            f = 1900 if kind == "tick" else 2600
            add(start, (0.35 if kind == "tick" else 0.45) * np.exp(-st * 70) * np.sin(2 * np.pi * f * st))
        elif kind == "pop":
            L = int(0.12 * SR); st = np.arange(L) / SR
            f = 500 + 900 * st / 0.12
            add(start, 0.3 * np.exp(-st * 30) * np.sin(2 * np.pi * np.cumsum(f) / SR))
        elif kind == "whoosh":
            L = int(0.45 * SR); st = np.arange(L) / SR
            noise = rnd.normal(0, 1, L)
            k = np.ones(40) / 40
            noise = np.convolve(noise, k, mode="same")
            env = np.sin(np.pi * st / 0.45) ** 2
            add(start, 0.9 * env * noise)
        elif kind == "ding":
            L = int(1.4 * SR); st = np.arange(L) / SR
            sig = sum(a * np.sin(2 * np.pi * f * st) for f, a in ((1046.5, 0.3), (1318.5, 0.2), (1568, 0.15), (2093, 0.08)))
            add(start, sig * np.exp(-st * 3.2))
    out = np.tanh(out * 1.2) * 0.8
    return (out * 32767).astype(np.int16)

def write_wav(path, samples):
    st = np.stack([samples, samples], axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(st.tobytes())

# ---------------------------------------------------------------- short engine
T_TIMER = 2.6          # countdown starts
TIMER_LEN = 10
T_REVEAL = T_TIMER + TIMER_LEN
T_CTA = T_REVEAL + 5.2
DURATION = T_CTA + 2.3

def render_short(p, out_path, workdir):
    bgdata = make_background(p["seed"], p["palette"])
    hook = fit(text_sprite(p["hook"], FONT_BLACK, 84, fill=YELLOW, stroke=10))
    hook2 = text_sprite(p.get("sub", "Can you solve it?"), FONT_BOLD, 52, stroke=7)
    rows = [row_sprite(r, p.get("row_size", 110), gap=p.get("row_word_gap", 18)) for r in p.get("rows", [])]
    puzzle_top = p.get("puzzle_top", 520)
    row_gap = p.get("row_gap", 175)
    panel_h = max(len(rows), 1) * row_gap + 90
    panel = rounded_panel(980, panel_h)
    ans = text_sprite(p["answer"], FONT_BLACK, 104, fill=GREEN, stroke=10)
    ans_label = text_sprite("ANSWER", FONT_BOLD, 50, fill=WHITE, stroke=6)
    expl = [row_sprite(l, 50, gap=12, path=FONT_BOLD, stroke=6) if isinstance(l, list)
            else text_sprite(l, FONT_BOLD, 50, stroke=6) for l in p["explain"]]
    pause = text_sprite("Pause if you need more time", FONT_SEMI, 40, stroke=5)
    comment = text_sprite("Comment your answer below!", FONT_BOLD, 50, fill=CYAN, stroke=6)
    cta1 = text_sprite("Did you get it right?", FONT_BLACK, 74, fill=YELLOW, stroke=9)
    cta2 = text_sprite("Follow for a new", FONT_BOLD, 62, stroke=7)
    cta3 = text_sprite("brain test every day", FONT_BOLD, 62, stroke=7)
    num_sprites = {k: text_sprite(str(k), FONT_BLACK, 150, fill=WHITE, stroke=10) for k in range(0, TIMER_LEN + 1)}
    num_red = {k: text_sprite(str(k), FONT_BLACK, 150, fill=RED, stroke=10) for k in range(0, 4)}
    custom = p.get("custom")
    if custom:
        custom_state = custom["setup"]()

    events = [("pop", 0.05)]
    for i in range(len(rows)):
        events.append(("pop", 0.35 + i * 0.3))
    for k in range(TIMER_LEN):
        events.append(("tick_hi" if TIMER_LEN - k <= 3 else "tick", T_TIMER + k))
    events += [("whoosh", T_REVEAL - 0.15), ("ding", T_REVEAL + 0.1), ("pop", T_CTA)]
    wav = os.path.join(workdir, "a.wav")
    write_wav(wav, synth_audio(DURATION, events, p["seed"]))

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nframes = int(DURATION * FPS)
    for fi in range(nframes):
        t = fi / FPS
        im = draw_background(bgdata, t)
        in_cta = t >= T_CTA
        # hook (top)
        if not in_cta:
            s = ease_out_back(t / 0.45)
            wob = 1 + 0.025 * math.sin(t * 5) if t > 0.5 else 1
            paste_center(im, hook, W / 2, 190, s * wob)
            paste_center(im, hook2, W / 2, 300, ease_out_back((t - 0.2) / 0.45))
            # puzzle
            reveal_k = ease_out((t - T_REVEAL) / 0.5)
            shift = -reveal_k * p.get("reveal_shift", 120)
            if rows:
                paste_center(im, panel, W / 2, puzzle_top + panel_h / 2 - 45 + shift, ease_out((t - 0.2) / 0.4))
            for i, r in enumerate(rows):
                k = ease_out_back((t - 0.35 - i * 0.3) / 0.4)
                paste_center(im, r, W / 2, puzzle_top + i * row_gap + row_gap / 2 - 20 + shift, k)
            if custom:
                custom["draw"](im, t, custom_state, shift)
            # timer
            if T_TIMER <= t < T_REVEAL:
                el = t - T_TIMER
                left = TIMER_LEN - int(el)
                frac = 1 - el / TIMER_LEN
                bx, by, bw, bh = 110, 1440, 860, 34
                d = ImageDraw.Draw(im)
                d.rounded_rectangle((bx, by, bx + bw, by + bh), 17, fill=(0, 0, 0, 110))
                col = YELLOW if left > 3 else RED
                d.rounded_rectangle((bx, by, bx + max(bh, int(bw * frac)), by + bh), 17, fill=col)
                spr = num_red[left] if left <= 3 else num_sprites[left]
                pulse = 1 + 0.18 * max(0, 1 - (el % 1) / 0.25)
                paste_center(im, spr, W / 2, 1310, pulse)
                paste_center(im, comment, W / 2, 1545, ease_out((t - T_TIMER) / 0.4))
                paste_center(im, pause, W / 2, 1615, ease_out((t - T_TIMER - 0.3) / 0.4))
            # reveal
            if t >= T_REVEAL:
                base = p.get("answer_y", 1180)
                paste_center(im, ans_label, W / 2, base - 95, ease_out_back((t - T_REVEAL) / 0.4))
                paste_center(im, ans, W / 2, base, ease_out_back((t - T_REVEAL - 0.1) / 0.45) * (1 + 0.03 * math.sin(t * 6)))
                for i, e in enumerate(expl):
                    k = ease_out((t - T_REVEAL - 0.8 - i * 0.7) / 0.35)
                    paste_center(im, e, W / 2 + (1 - k) * 60, base + 130 + i * 78, 1, k)
        else:
            k = t - T_CTA
            paste_center(im, cta1, W / 2, 760, ease_out_back(k / 0.4))
            ok, no = emoji_img("✅", 150), emoji_img("❌", 150)
            paste_center(im, ok, W / 2 - 130, 960, ease_out_back((k - 0.2) / 0.4))
            paste_center(im, no, W / 2 + 130, 960, ease_out_back((k - 0.3) / 0.4))
            paste_center(im, cta2, W / 2, 1160, ease_out_back((k - 0.5) / 0.4))
            paste_center(im, cta3, W / 2, 1245, ease_out_back((k - 0.6) / 0.4))
            paste_center(im, emoji_img("🧠", 170), W / 2, 1450, ease_out_back((k - 0.8) / 0.4) * (1 + 0.05 * math.sin(k * 6)))
        proc.stdin.write(im.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()

# ---------------------------------------------------------------- odd-one-out custom puzzle
def odd_one_out(base, odd, cols=7, rows_n=6, pos=(4, 3), seed=1, cell=130, gy=400, cx=None):
    gx = (W if cx is None else 2 * cx) / 2 - cols * cell / 2
    def setup():
        return {"b": emoji_img(base, 104), "o": emoji_img(odd, 104)}
    def draw(im, t, st, shift, reveal=None):
        T_REVEAL_ = T_REVEAL if reveal is None else reveal
        for r in range(rows_n):
            for c in range(cols):
                k = ease_out_back((t - 0.2 - (r + c) * 0.035) / 0.35)
                sp = st["o"] if (c, r) == pos else st["b"]
                if cell != 130:
                    sp = sp.resize((int(sp.width * cell / 130), int(sp.height * cell / 130)))
                paste_center(im, sp, gx + c * cell + cell / 2, gy + r * cell + cell / 2, k)
        if t >= T_REVEAL_:
            k = ease_out_back((t - T_REVEAL_) / 0.4)
            cx, cy = gx + pos[0] * cell + cell / 2, gy + pos[1] * cell + cell / 2
            rad = 78 * k
            if rad > 2:
                d = ImageDraw.Draw(im)
                d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=RED, width=12)
    return {"setup": setup, "draw": draw}

# ---------------------------------------------------------------- puzzles
PUZZLES = {
    "01_fruit_equation": dict(
        seed=11, palette=((40, 20, 90), (10, 5, 35)),
        hook="ONLY 3% GET THIS RIGHT", sub="Solve the fruit equation",
        rows=[["🍎", "+", "🍎", "=", ("10", YELLOW)],
              ["🍎", "+", "🍌", "=", ("12", YELLOW)],
              ["🍌", "−", "🍇", "=", ("3", YELLOW)],
              ["🍇", "+", "🍎", "×", "🍌", "=", ("?", RED)]],
        row_size=100, puzzle_top=420, row_gap=170,
        answer="39", answer_y=1240, reveal_shift=60,
        explain=[["🍎", "= 5,", "🍌", "= 7,", "🍇", "= 4"], "Multiply first: 5 × 7 = 35", "35 + 4 = 39"],
    ),
    "02_number_sequence": dict(
        seed=22, palette=((10, 60, 90), (5, 15, 40)),
        hook="GENIUS LEVEL PATTERN", sub="What number comes next?",
        rows=[["2,", "6,", "12,"], ["20,", "30,", ("?", RED)]],
        row_size=150, puzzle_top=520, row_gap=230, row_word_gap=45,
        answer="42", answer_y=1150, reveal_shift=80,
        explain=["1×2, 2×3, 3×4, 4×5, 5×6...", "Next: 6 × 7 = 42"],
    ),
    "03_odd_emoji": dict(
        seed=33, palette=((90, 25, 60), (25, 5, 30)),
        hook="FIND THE ODD ONE OUT", sub="Only sharp eyes can see it",
        rows=[], custom=odd_one_out("😀", "😃", pos=(4, 3)),
        answer="HERE IT IS!", answer_y=1540, reveal_shift=0,
        explain=[],
    ),
    "04_viral_math": dict(
        seed=44, palette=((20, 70, 50), (5, 25, 20)),
        hook="90% GET THIS WRONG", sub="Most argued math problem",
        rows=[["8", "÷", "2", "(2+2)", "=", ("?", RED)]],
        row_size=130, puzzle_top=620, row_gap=240,
        answer="16", answer_y=1130, reveal_shift=80,
        explain=["Brackets first: 2 + 2 = 4", "Then left to right:", "8 ÷ 2 = 4,  4 × 4 = 16"],
    ),
    "05_trick_logic": dict(
        seed=55, palette=((90, 50, 10), (35, 10, 5)),
        hook="IQ TRAP QUESTION", sub="Don't fall for it...",
        rows=[["1", "=", ("5", YELLOW)], ["2", "=", ("10", YELLOW)], ["3", "=", ("15", YELLOW)],
              ["4", "=", ("20", YELLOW)], ["5", "=", ("?", RED)]],
        row_size=110, puzzle_top=400, row_gap=150,
        answer="1", answer_y=1290, reveal_shift=40,
        explain=["Look at the first line:", "1 = 5,  so  5 = 1"],
    ),
}

if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
    ids = sys.argv[2:] or list(PUZZLES)
    os.makedirs(out_dir, exist_ok=True)
    for pid in ids:
        wd = os.path.join(out_dir, ".tmp_" + pid)
        os.makedirs(wd, exist_ok=True)
        path = os.path.join(out_dir, pid + ".mp4")
        render_short(PUZZLES[pid], path, wd)
        os.remove(os.path.join(wd, "a.wav")); os.rmdir(wd)
        print("done", path, flush=True)
