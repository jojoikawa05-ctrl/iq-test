#!/usr/bin/env python3
"""Multi-puzzle voiced Shorts: 3 levels (easy/medium/hard) in one video,
AI voiceover (Kokoro TTS) + word-highlighted captions.

Usage: python3 make_multi.py OUT_DIR [video_id ...]
Needs TTS files in $TTS_DIR (model.onnx, voices.npz) - see setup_tts.sh
"""
import os, sys, subprocess, math
import numpy as np
from PIL import ImageDraw
from make_shorts import (W, H, FPS, SR, FONT_BLACK, FONT_BOLD, FONT_SEMI, YELLOW, WHITE, GREEN, RED, CYAN,
                         text_sprite, row_sprite, fit, paste_center, rounded_panel, emoji_img,
                         make_background, draw_background, synth_audio, write_wav,
                         ease_out, ease_out_back, odd_one_out)
import make_shorts

TTS_DIR = os.environ.get("TTS_DIR", os.path.join(os.path.dirname(__file__), "tts"))
VOICE = os.environ.get("VOICE", "am_michael")
TIMER = 5
LEVEL_COL = {"EASY": GREEN, "MEDIUM": YELLOW, "HARD": RED}

_tts = None
def tts(text):
    global _tts
    if _tts is None:
        from kokoro_onnx import Kokoro
        _tts = Kokoro(os.path.join(TTS_DIR, "model.onnx"), os.path.join(TTS_DIR, "voices.npz"))
    a, sr = _tts.create(text, voice=VOICE, speed=1.08, lang="en-us")
    a = np.asarray(a, dtype=np.float64)
    nz = np.where(np.abs(a) > 0.01)[0]          # trim silence
    if len(nz):
        a = a[max(0, nz[0] - 500): nz[-1] + 1500]
    a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
    return a * (0.75 / (np.abs(a).max() + 1e-9))

# ------------------------------------------------------------- captions
def caption_chunks(text, start, dur, max_words=3):
    words = text.split()
    total = sum(len(w) + 1 for w in words)
    chunks, cur, t = [], [], start
    timings = []
    for w in words:
        d = dur * (len(w) + 1) / total
        timings.append((w, t, t + d)); t += d
    for w in timings:
        cur.append(w)
        if len(cur) >= max_words or w[0][-1] in ".?!,":
            chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    return chunks

def draw_caption(im, chunks, t, cache):
    for ch in chunks:
        if ch[0][1] <= t < ch[-1][2] + 0.05:
            cur = next((i for i, w in enumerate(ch) if w[1] <= t < w[2]), len(ch) - 1)
            key = (id(ch), cur)
            if key not in cache:
                toks = [(w[0].upper(), YELLOW if i == cur else WHITE) for i, w in enumerate(ch)]
                cache[key] = fit(row_sprite(toks, 66, gap=20, stroke=10), 1000)
            k = ease_out_back((t - ch[0][1]) / 0.15)
            paste_center(im, cache[key], W / 2, 1545, 0.85 + 0.15 * k)
            return

# ------------------------------------------------------------- video builder
def build(video, out_path, workdir):
    global TIMER
    TIMER = video.get("timer", 5)
    lines, events = [], []          # lines: (start, audio)
    segs = []
    t = 0.0
    for i, p in enumerate(video["puzzles"]):
        q_text = (video["intro"] + " " if i == 0 else "") + p["say_q"]
        qa = tts(q_text)
        ra = tts(p["say_a"])
        s = dict(p=p, start=t, q_text=q_text, a_text=p["say_a"])
        s["q_at"] = t + 0.25
        s["timer"] = s["q_at"] + len(qa) / SR + 0.3
        s["reveal"] = s["timer"] + TIMER
        s["a_at"] = s["reveal"] + 0.45
        s["end"] = s["a_at"] + len(ra) / SR + 0.9
        s["qdur"], s["adur"] = len(qa) / SR, len(ra) / SR
        lines += [(s["q_at"], qa), (s["a_at"], ra)]
        events.append(("whoosh", t) if i else ("pop", 0.05))
        for r in range(len(p.get("rows", []))):
            events.append(("pop", t + 0.3 + r * 0.25))
        for k in range(TIMER):
            events.append(("tick_hi" if TIMER - k <= 3 else "tick", s["timer"] + k))
        events += [("whoosh", s["reveal"] - 0.15), ("ding", s["reveal"] + 0.1)]
        segs.append(s)
        t = s["end"]
    oa = tts(video["outro"])
    outro = dict(start=t, at=t + 0.3, dur=len(oa) / SR)
    lines.append((outro["at"], oa))
    events.append(("pop", t))
    duration = outro["at"] + outro["dur"] + 1.2

    voice = np.zeros(int(duration * SR) + SR)
    for st, a in lines:
        s0 = int(st * SR); voice[s0:s0 + len(a)] += a
    wav = os.path.join(workdir, "a.wav")
    write_wav(wav, synth_audio(duration, events, video["seed"], voice=voice, music_vol=0.8))

    # captions
    chunks = []
    for s in segs:
        chunks += caption_chunks(s["q_text"], s["q_at"], s["qdur"])
        chunks += caption_chunks(s["a_text"], s["a_at"], s["adur"])
    chunks += caption_chunks(video["outro"], outro["at"], outro["dur"])
    cap_cache = {}

    # static sprites
    bgdata = make_background(video["seed"], video["palette"])
    hook = fit(text_sprite(video["hook"], FONT_BLACK, 80, fill=YELLOW, stroke=10))
    n = len(segs)
    for s in segs:
        p = s["p"]
        lvl = f"LEVEL {segs.index(s) + 1}/{n}  •  {p['level']}" if n > 1 else f"{p['level']} LEVEL"
        s["level"] = text_sprite(lvl, FONT_BLACK, 50,
                                 fill=LEVEL_COL[p["level"]], stroke=7)
        s["sub"] = fit(text_sprite(p["sub"], FONT_BOLD, 50, stroke=7))
        s["rows"] = [fit(row_sprite(r, p.get("row_size", 110), gap=p.get("row_word_gap", 18)), 960)
                     for r in p.get("rows", [])]
        s["row_gap"] = p.get("row_gap", 170)
        s["panel_h"] = max(len(s["rows"]), 1) * s["row_gap"] + 90
        s["panel"] = rounded_panel(1000, s["panel_h"])
        s["ans"] = fit(text_sprite(p["answer"], FONT_BLACK, 110, fill=GREEN, stroke=10))
        s["expl"] = [fit(row_sprite(l, 52, gap=12, path=FONT_BOLD, stroke=7) if isinstance(l, list)
                         else text_sprite(l, FONT_BOLD, 52, stroke=7)) for l in p.get("explain", [])]
        s["custom"] = p.get("custom")
        if "answer_y" not in p and not s["custom"]:      # automatic layout
            nr, gap = len(s["rows"]), s["row_gap"]
            top = p.get("puzzle_top") or max(470, int(840 - nr * gap / 2))
            bottom = top + nr * gap + 45
            ne = len(s["expl"])
            max_ans = 1320 - 76 * max(0, ne - 1) if ne else 1400
            shift = max(0, min(bottom + 140 - max_ans, top - 45 - 285))
            p["puzzle_top"], p["reveal_shift"], p["answer_y"] = top, shift, bottom - shift + 140
        if s["custom"]:
            s["cstate"] = s["custom"]["setup"]()
    ans_label = text_sprite("ANSWER", FONT_BOLD, 50, stroke=6)
    comment = text_sprite("Comment your answer!", FONT_BLACK, 60, fill=CYAN, stroke=9)
    nums = {k: text_sprite(str(k), FONT_BLACK, 150, fill=WHITE if k > 3 else RED, stroke=10) for k in range(TIMER + 1)}
    cta1 = text_sprite("How many did" if n > 1 else "Did you get", FONT_BLACK, 80, fill=YELLOW, stroke=10)
    cta1b = text_sprite("you get right?" if n > 1 else "it right?", FONT_BLACK, 80, fill=YELLOW, stroke=10)
    scores = [text_sprite(f"{k}/{n}", FONT_BLACK, 90, fill=c, stroke=10)
              for k, c in zip(range(n + 1), [RED, (255, 140, 60), YELLOW, GREEN, GREEN])]
    brand = video.get("brand", False)
    cta2 = text_sprite("Follow IQuarium for daily tests" if brand else "Follow for a new brain test daily",
                       FONT_BOLD, 52, stroke=7)
    logo = row_sprite(["🐠", ("IQuarium", CYAN)], 40, gap=10, path=FONT_BLACK, stroke=6)
    brng = np.random.default_rng(video["seed"])
    bubs = [(brng.uniform(30, W - 30), brng.uniform(60, 160), brng.uniform(5, 16), brng.uniform(0, H + 200),
             brng.uniform(0, 6.28)) for _ in range(22)]

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(int(duration * FPS)):
        t = fi / FPS
        im = draw_background(bgdata, t)
        if brand:
            bd = ImageDraw.Draw(im)
            for (bx0, sp, r, ph, wph) in bubs:
                by0 = H + 100 - ((t * sp + ph) % (H + 200))
                bx1 = bx0 + 18 * math.sin(t * 1.5 + wph)
                bd.ellipse((bx1 - r, by0 - r, bx1 + r, by0 + r), outline=(255, 255, 255, 70), width=3)
                bd.ellipse((bx1 - r * 0.5, by0 - r * 0.55, bx1 - r * 0.1, by0 - r * 0.15), fill=(255, 255, 255, 90))
            paste_center(im, logo, W / 2, 52)
        paste_center(im, hook, W / 2, 150, ease_out_back((t + 1) / 0.4))
        seg = next((s for s in segs if s["start"] <= t < s["end"]), None)
        if seg:
            p, lt = seg["p"], t - seg["start"]
            off = 1.2 if seg is segs[0] else 0.0      # first frame already shows the puzzle
            ea = lt + off
            out_k = ease_out((t - (seg["end"] - 0.25)) / 0.25)       # slide out
            dx = -out_k * W
            # progress dots
            for j in range(n if n > 1 else 0):
                cx = W / 2 + (j - (n - 1) / 2) * 56
                col = GREEN if segs[j]["end"] <= t else (YELLOW if segs[j] is seg else (255, 255, 255, 90))
                ImageDraw.Draw(im).ellipse((cx - 14, 236, cx + 14, 264), fill=col)
            fade = 1 - ease_out((t - seg["reveal"]) / 0.3)
            paste_center(im, seg["level"], W / 2 + dx, 320, ease_out_back(ea / 0.4), fade)
            paste_center(im, seg["sub"], W / 2 + dx, 400, ease_out_back((ea - 0.1) / 0.4), fade)
            rk = ease_out((t - seg["reveal"]) / 0.5)
            shift = -rk * p.get("reveal_shift", 100)
            top = p.get("puzzle_top", 480)
            if seg["rows"]:
                paste_center(im, seg["panel"], W / 2 + dx, top + seg["panel_h"] / 2 - 45 + shift,
                             ease_out((ea - 0.15) / 0.35))
            for i, r in enumerate(seg["rows"]):
                paste_center(im, r, W / 2 + dx, top + i * seg["row_gap"] + seg["row_gap"] / 2 - 20 + shift,
                             ease_out_back((ea - 0.3 - i * 0.25) / 0.4))
            if seg["custom"]:
                seg["custom"]["draw"](im, ea, seg["cstate"], shift, reveal=seg["reveal"] - seg["start"] + off)
            if seg["timer"] <= t < seg["reveal"]:
                el = t - seg["timer"]
                left = TIMER - int(el)
                bx, by, bw, bh = 140, 1420, 800, 32
                d = ImageDraw.Draw(im)
                d.rounded_rectangle((bx, by, bx + bw, by + bh), 16, fill=(0, 0, 0, 110))
                d.rounded_rectangle((bx, by, bx + max(bh, int(bw * (1 - el / TIMER))), by + bh), 16,
                                    fill=YELLOW if left > 3 else RED)
                paste_center(im, nums[left], W / 2, 1300, 1 + 0.18 * max(0, 1 - (el % 1) / 0.25))
                paste_center(im, comment, W / 2, 1545, ease_out_back(el / 0.3))
            if t >= seg["reveal"]:
                base = p.get("answer_y", 1150)
                lr = t - seg["reveal"]
                paste_center(im, ans_label, W / 2 + dx, base - 95, ease_out_back(lr / 0.4))
                paste_center(im, seg["ans"], W / 2 + dx, base, ease_out_back((lr - 0.1) / 0.45))
                for i, e in enumerate(seg["expl"]):
                    k = ease_out((lr - 0.7 - i * 0.6) / 0.35)
                    paste_center(im, e, W / 2 + dx + (1 - k) * 60, base + 120 + i * 76, 1, k)
        else:
            k = t - outro["start"]
            paste_center(im, cta1, W / 2, 600, ease_out_back(k / 0.4))
            paste_center(im, cta1b, W / 2, 700, ease_out_back((k - 0.1) / 0.4))
            if n == 1:
                scores = [emoji_img("✅", 150), emoji_img("❌", 150)]
            for j, sp in enumerate(scores):
                cx = W / 2 + (j - (len(scores) - 1) / 2) * 220
                paste_center(im, sp, cx, 880, ease_out_back((k - 0.3 - j * 0.12) / 0.4))
            paste_center(im, cta2, W / 2, 1060, ease_out_back((k - 0.8) / 0.4))
            paste_center(im, emoji_img("🐠" if brand else "🧠", 190), W / 2, 1270,
                         ease_out_back((k - 1.0) / 0.4) * (1 + 0.05 * math.sin(k * 6)))
        draw_caption(im, chunks, t, cap_cache)
        proc.stdin.write(im.convert("RGB").tobytes())
    proc.stdin.close(); proc.wait()
    return duration, [s["reveal"] + 3.0 for s in segs]

# ------------------------------------------------------------- content
def P(**kw):
    return kw

VIDEOS = {
    "m01_3_levels": dict(
        seed=101, palette=((40, 20, 90), (10, 5, 35)),
        hook="ONLY 2% SOLVE ALL 3",
        intro="Only two percent of people can solve all three.",
        outro="How many did you get right? Comment your score, and follow for a new brain test every day!",
        puzzles=[
            P(level="EASY", sub="What number comes next?",
              rows=[["1,", "1,", "2,", "3,"], ["5,", "8,", ("?", RED)]], row_size=140, row_gap=220, row_word_gap=40,
              puzzle_top=500, answer="13", answer_y=1130, reveal_shift=90,
              explain=["Add the two numbers before:", "5 + 8 = 13"],
              say_q="Level one. What number comes next?",
              say_a="Thirteen. Each number is the sum of the two before it."),
            P(level="MEDIUM", sub="Solve the emoji equation",
              rows=[["🐱", "+", "🐱", "+", "🐱", "=", ("15", YELLOW)],
                    ["🐱", "+", "🐶", "+", "🐶", "=", ("25", YELLOW)],
                    ["🐶", "−", "🐭", "=", ("7", YELLOW)],
                    ["🐭", "+", "🐱", "×", "🐶", "=", ("?", RED)]],
              row_size=95, row_gap=160, puzzle_top=470, answer="53", answer_y=1160, reveal_shift=90,
              explain=[["🐱", "= 5,", "🐶", "= 10,", "🐭", "= 3"], "3 + 5 × 10 = 53"],
              say_q="Level two. Solve the emoji equation.",
              say_a="Fifty three. Cat is five, dog is ten, mouse is three. Multiply first, then add."),
            P(level="HARD", sub="Find the hidden rule",
              rows=[["2 + 3 =", ("10", YELLOW)], ["7 + 2 =", ("63", YELLOW)], ["6 + 5 =", ("66", YELLOW)],
                    ["8 + 4 =", ("96", YELLOW)], ["9 + 7 =", ("?", RED)]],
              row_size=100, row_gap=135, puzzle_top=460, answer="144", answer_y=1200, reveal_shift=110,
              explain=["a × (a + b)", "9 × 16 = 144"],
              say_q="Level three. Only geniuses find the hidden rule.",
              say_a="One hundred forty four. Multiply the first number by the sum. Nine times sixteen."),
        ]),
    "m02_3_levels": dict(
        seed=202, palette=((10, 60, 90), (5, 15, 40)),
        hook="ARE YOU SMARTER THAN 95%?",
        intro="Ninety five percent of people fail at least one of these.",
        outro="How many did you get right? Write your score in the comments, and follow for more!",
        puzzles=[
            P(level="EASY", sub="What number comes next?",
              rows=[["2,", "6,", "12,"], ["20,", "30,", ("?", RED)]], row_size=140, row_gap=220, row_word_gap=40,
              puzzle_top=500, answer="42", answer_y=1130, reveal_shift=90,
              explain=["1×2, 2×3, 3×4, 4×5, 5×6", "6 × 7 = 42"],
              say_q="Level one. What comes next?",
              say_a="Forty two. One times two, two times three, and so on. Six times seven is forty two."),
            P(level="MEDIUM", sub="How much does the ball cost?",
              rows=[["A bat + a ball = $1.10"], ["The bat costs $1 more"], ["than the ball."],
                    ["Ball = ", ("?", RED)]],
              row_size=66, row_gap=120, puzzle_top=500, answer="5 CENTS", answer_y=1120, reveal_shift=60,
              explain=["Not 10 cents!", "$1.05 + $0.05 = $1.10"],
              say_q="Level two. A bat and a ball cost one dollar ten. The bat costs one dollar more than the ball. How much is the ball?",
              say_a="Five cents, not ten! The bat is one dollar five, the ball is five cents."),
            P(level="HARD", sub="The most argued math problem",
              rows=[["8 ÷ 2(2+2) =", ("?", RED)]], row_size=120, row_gap=240,
              puzzle_top=620, answer="16", answer_y=1080, reveal_shift=80,
              explain=["Brackets first: 2 + 2 = 4", "Then left to right: 4 × 4"],
              say_q="Level three. The math problem that broke the internet.",
              say_a="Sixteen. Brackets first, then divide and multiply from left to right."),
        ]),
    "m03_3_levels": dict(
        seed=303, palette=((90, 25, 60), (25, 5, 30)),
        hook="TEST YOUR BRAIN: 3 LEVELS",
        intro="Let's test your brain with three levels.",
        outro="How many did you get? Comment your score, and follow for a new brain test every day!",
        puzzles=[
            P(level="EASY", sub="Find the odd emoji",
              custom=odd_one_out("😐", "😑", pos=(2, 4), cell=120, gy=470), answer="FOUND IT?", answer_y=1345, reveal_shift=0,
              say_q="Level one. Find the odd emoji.",
              say_a="Here it is! Did you spot it in time?"),
            P(level="MEDIUM", sub="Solve the fruit equation",
              rows=[["🍎", "+", "🍎", "=", ("10", YELLOW)], ["🍎", "+", "🍌", "=", ("12", YELLOW)],
                    ["🍌", "−", "🍇", "=", ("3", YELLOW)], ["🍇", "+", "🍎", "×", "🍌", "=", ("?", RED)]],
              row_size=95, row_gap=160, puzzle_top=470, answer="39", answer_y=1160, reveal_shift=90,
              explain=[["🍎", "= 5,", "🍌", "= 7,", "🍇", "= 4"], "4 + 5 × 7 = 39"],
              say_q="Level two. Solve the fruit equation.",
              say_a="Thirty nine. Apple is five, banana is seven, grapes are four. Multiply first!"),
            P(level="HARD", sub="Don't fall for the trap",
              rows=[["1 =", ("5", YELLOW)], ["2 =", ("10", YELLOW)], ["3 =", ("15", YELLOW)],
                    ["4 =", ("20", YELLOW)], ["5 =", ("?", RED)]],
              row_size=100, row_gap=135, puzzle_top=460, answer="1", answer_y=1200, reveal_shift=110,
              explain=["Look at line one:", "1 = 5, so 5 = 1"],
              say_q="Level three. Don't fall for the trap.",
              say_a="The answer is one! Look at the first line. If one equals five, then five equals one."),
        ]),
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    ids = sys.argv[2:] or list(VIDEOS)
    os.makedirs(out, exist_ok=True)
    for vid in ids:
        wd = os.path.join(out, ".tmp_" + vid); os.makedirs(wd, exist_ok=True)
        d, _ = build(VIDEOS[vid], os.path.join(out, vid + ".mp4"), wd)
        os.remove(os.path.join(wd, "a.wav")); os.rmdir(wd)
        print(f"done {vid} {d:.1f}s", flush=True)
