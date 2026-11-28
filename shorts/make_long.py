#!/usr/bin/env python3
"""Long-form 16:9 IQ test video (30 questions, easy -> genius) + thumbnail + upload texts.

Usage: python3 make_long.py OUT_DIR
"""
import math, os, re, subprocess, sys, random
import numpy as np
from PIL import Image, ImageDraw
import make_shorts as ms
ms.W, ms.H = 1920, 1080
from make_shorts import (SR, FONT_BLACK, FONT_BOLD, FONT_SEMI, YELLOW, WHITE, GREEN, RED, CYAN,
                         text_sprite, row_sprite, fit, paste_center, rounded_panel, emoji_img,
                         make_background, draw_background, synth_audio, write_wav, ease_out, ease_out_back,
                         odd_one_out)
from make_multi import tts, caption_chunks
import batch2

W, H, FPS = 1920, 1080, 30
TIMER = 10
PREVIEW = "--preview" in sys.argv
LEVEL_COL = {"EASY": GREEN, "MEDIUM": YELLOW, "HARD": RED}
ODD = {"b2_02": ("😄", "😆", (5, 1)), "b2_07": ("🐱", "😺", (1, 4)), "b2_14": ("🙂", "🙃", (3, 2))}
SECTIONS = [("EASY", "LEVEL 1", "Easy questions", "Level one. Easy questions. Let's warm up!"),
            ("MEDIUM", "LEVEL 2", "Medium questions", "Level two. Medium questions. Now it gets harder."),
            ("HARD", "LEVEL 3", "Genius questions", "Level three. Genius questions. Only the best survive!")]
INTRO = ("Welcome to IQuarium! This is a thirty question IQ test, from easy to genius. "
         "You get ten seconds for each question. Grab a pen, keep score, and let's dive in!")
OUTRO = ("Count your points! Zero to ten, you're a goldfish. Eleven to twenty, a dolphin. "
         "Twenty one to twenty six, a shark. And twenty seven or more, you're a blue whale genius! "
         "Comment your score, and subscribe to IQuarium for a new brain test every day!")
RANKS = [("🐠", "0 – 10", "GOLDFISH", (255, 150, 60)), ("🐬", "11 – 20", "DOLPHIN", CYAN),
         ("🦈", "21 – 26", "SHARK", YELLOW), ("🐋", "27 – 30", "BLUE WHALE GENIUS", GREEN)]

def collect():
    qs = {"EASY": [], "MEDIUM": [], "HARD": []}
    for key in batch2.ORDER:
        for p in batch2.V[key]["puzzles"]:
            p = dict(p)
            if key == "b2_12":
                p["level"] = "MEDIUM"
            say = re.sub(r"^Level (one|two|three)\. ", "", p["say_q"])
            say = say.replace(" in eight seconds", "")
            p["say_q"] = say
            if p.get("custom"):
                base, odd, pos = ODD[key]
                p["custom"] = odd_one_out(base, odd, pos=pos, cell=100, gy=250, cx=640)
            qs[p["level"]].append(p)
    rnd = random.Random(7)
    for k in qs:
        rnd.shuffle(qs[k])
        assert len(qs[k]) == 10, (k, len(qs[k]))
        odd = [p for p in qs[k] if p.get("custom")]
        rest = [p for p in qs[k] if not p.get("custom")]
        for slot, p in zip([1, 5, 9], odd):
            rest.insert(slot, p)
        qs[k] = rest
        if PREVIEW:
            qs[k] = [p for p in qs[k] if p.get("custom")][:1] + [p for p in qs[k] if not p.get("custom")][:2]
    return qs

def mmss(t):
    t = int(t)
    return f"{t // 60}:{t % 60:02d}"

def build(out_dir):
    qs = collect()
    # ---------------------------------------------------------- timeline + audio
    lines, events, segs, chapters = [], [], [], []
    ia = tts(INTRO)
    lines.append((0.6, ia)); events.append(("pop", 0.05))
    intro_end = 0.6 + len(ia) / SR + 1.0
    chapters.append((0, "Intro"))
    t = intro_end
    qn = 0
    for lvl, big, small, say in SECTIONS:
        sa = tts(say)
        sec = dict(kind="section", start=t, lvl=lvl, big=big, small=small, at=t + 0.4, dur=len(sa) / SR)
        sec["end"] = sec["at"] + sec["dur"] + 0.8
        lines.append((sec["at"], sa)); events += [("whoosh", t), ("ding", t + 0.2)]
        segs.append(sec)
        t = sec["end"]
        for i, p in enumerate(qs[lvl]):
            qn += 1
            if qn % 5 == 1:
                chapters.append((t if i else sec["start"], f"{small.split()[0]} questions {qn}–{qn + 4}"))
            qa, ra = tts(p["say_q"]), tts(p["say_a"])
            s = dict(kind="q", p=p, n=qn, start=t, q_text=p["say_q"], a_text=p["say_a"])
            s["q_at"] = t + 0.4
            s["timer"] = s["q_at"] + len(qa) / SR + 0.3
            s["reveal"] = s["timer"] + TIMER
            s["a_at"] = s["reveal"] + 0.5
            s["end"] = s["a_at"] + len(ra) / SR + 1.0
            s["qdur"], s["adur"] = len(qa) / SR, len(ra) / SR
            lines += [(s["q_at"], qa), (s["a_at"], ra)]
            events.append(("whoosh", t))
            for k in range(TIMER):
                events.append(("tick_hi" if TIMER - k <= 3 else "tick", s["timer"] + k))
            events += [("whoosh", s["reveal"] - 0.15), ("ding", s["reveal"] + 0.1)]
            segs.append(s)
            t = s["end"]
    oa = tts(OUTRO)
    outro = dict(start=t, at=t + 0.6, dur=len(oa) / SR)
    chapters.append((t, "Your result: what's your IQuarium rank?"))
    lines.append((outro["at"], oa)); events.append(("ding", t + 0.1))
    duration = outro["at"] + outro["dur"] + 4.0
    voice = np.zeros(int(duration * SR) + SR)
    for st, a in lines:
        s0 = int(st * SR); voice[s0:s0 + len(a)] += a
    wav = os.path.join(out_dir, ".long.wav")
    write_wav(wav, synth_audio(duration, events, 999, voice=voice, music_vol=0.6))
    print("audio ready", round(duration, 1), flush=True)

    # ---------------------------------------------------------- captions
    chunks = caption_chunks(INTRO, 0.6, len(ia) / SR, max_words=5)
    for s in segs:
        if s["kind"] == "q":
            chunks += caption_chunks(s["q_text"], s["q_at"], s["qdur"], max_words=5)
            chunks += caption_chunks(s["a_text"], s["a_at"], s["adur"], max_words=5)
        else:
            chunks += caption_chunks(SECTIONS[[x[0] for x in SECTIONS].index(s["lvl"])][3], s["at"], s["dur"], 5)
    chunks += caption_chunks(OUTRO, outro["at"], outro["dur"], max_words=5)
    cap_cache = {}

    def draw_caption(im, t):
        for ch in chunks:
            if ch[0][1] <= t < ch[-1][2] + 0.05:
                cur = next((i for i, w in enumerate(ch) if w[1] <= t < w[2]), len(ch) - 1)
                key = (id(ch), cur)
                if key not in cap_cache:
                    toks = [(w[0].upper(), YELLOW if i == cur else WHITE) for i, w in enumerate(ch)]
                    cap_cache[key] = fit(row_sprite(toks, 52, gap=16, stroke=8), 1700)
                paste_center(im, cap_cache[key], W / 2, 1010)
                return

    # ---------------------------------------------------------- sprites
    bgdata = make_background(11, ((0, 100, 145), (3, 15, 50)))
    logo = row_sprite(["🐠", ("IQuarium", CYAN)], 46, gap=12, stroke=7)
    lvl_chip = {k: text_sprite(k, FONT_BLACK, 44, fill=LEVEL_COL[k], stroke=7) for k in LEVEL_COL}
    sub_cache, q_cache = {}, {}
    ans_label = text_sprite("ANSWER", FONT_BOLD, 50, stroke=6)
    pause = text_sprite("Pause the video if you need more time", FONT_SEMI, 34, stroke=5)
    write = text_sprite("Write down your answer!", FONT_BLACK, 46, fill=CYAN, stroke=7)
    nums = {k: text_sprite(str(k), FONT_BLACK, 170, fill=WHITE if k > 3 else RED, stroke=10) for k in range(TIMER + 1)}
    for s in segs:
        if s["kind"] != "q":
            s["big_sp"] = text_sprite(s["big"], FONT_BLACK, 190, fill=LEVEL_COL[s["lvl"]], stroke=16)
            s["small_sp"] = text_sprite(s["small"].upper(), FONT_BLACK, 80, stroke=10)
            continue
        p = s["p"]
        s["qlabel"] = text_sprite(f"QUESTION {s['n']} / 30", FONT_BLACK, 54, fill=YELLOW, stroke=8)
        s["sub"] = fit(text_sprite(p["sub"], FONT_BOLD, 54, stroke=7), 1100)
        rows = [fit(row_sprite(r, p.get("row_size", 110), gap=p.get("row_word_gap", 18)), 1080) for r in p.get("rows", [])]
        gap = p.get("row_gap", 170)
        total = len(rows) * gap + 90
        k = min(1.0, 680 / total) if rows else 1.0
        s["rows"] = [r.resize((int(r.width * k), int(r.height * k))) if k < 1 else r for r in rows]
        s["gap"] = gap * k
        s["panel_h"] = int(len(rows) * s["gap"] + 90 * k)
        s["panel"] = rounded_panel(1160, s["panel_h"]) if rows else None
        s["ans"] = fit(text_sprite(p["answer"], FONT_BLACK, 120, fill=GREEN, stroke=10), 760)
        s["expl"] = [fit(row_sprite(l, 56, gap=12, path=FONT_BOLD, stroke=7) if isinstance(l, list)
                         else text_sprite(l, FONT_BOLD, 56, stroke=7), 760) for l in p.get("explain", [])]
        if p.get("custom"):
            s["cstate"] = p["custom"]["setup"]()
    title1 = text_sprite("IQ TEST", FONT_BLACK, 230, fill=YELLOW, stroke=18)
    title2 = text_sprite("30 QUESTIONS  •  EASY → GENIUS", FONT_BLACK, 70, stroke=10)
    title3 = text_sprite("Grab a pen and keep score!", FONT_BOLD, 56, fill=CYAN, stroke=8)
    res1 = text_sprite("YOUR RESULT", FONT_BLACK, 110, fill=YELLOW, stroke=12)
    rank_sp = [row_sprite([e, (rng, WHITE), (name, col)], 70, gap=40, stroke=9) for e, rng, name, col in RANKS]
    sub_sp = text_sprite("SUBSCRIBE FOR DAILY BRAIN TESTS", FONT_BLACK, 60, fill=RED, stroke=9)
    brng = np.random.default_rng(3)
    bubs = [(brng.uniform(30, W - 30), brng.uniform(50, 130), brng.uniform(5, 15), brng.uniform(0, H + 200),
             brng.uniform(0, 6.28)) for _ in range(28)]

    # ---------------------------------------------------------- render
    out_mp4 = os.path.join(out_dir, "long.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "21",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nfr = int(duration * FPS)
    for fi in range(nfr):
        t = fi / FPS
        im = draw_background(bgdata, t)
        bd = ImageDraw.Draw(im)
        for (bx0, sp, r, ph, wph) in bubs:
            by0 = H + 100 - ((t * sp + ph) % (H + 200))
            bx1 = bx0 + 18 * math.sin(t * 1.5 + wph)
            bd.ellipse((bx1 - r, by0 - r, bx1 + r, by0 + r), outline=(255, 255, 255, 70), width=3)
        seg = next((s for s in segs if s["start"] <= t < s["end"]), None)
        if t < intro_end:
            paste_center(im, emoji_img("🧠", 180), W / 2 - 600, 330, ease_out_back((t - 0.2) / 0.5))
            paste_center(im, emoji_img("🐠", 160), W / 2 + 600, 330, ease_out_back((t - 0.4) / 0.5) * (1 + 0.05 * math.sin(t * 4)))
            paste_center(im, title1, W / 2, 330, ease_out_back(t / 0.5))
            paste_center(im, title2, W / 2, 530, ease_out_back((t - 0.5) / 0.5))
            paste_center(im, title3, W / 2, 650, ease_out_back((t - 1.0) / 0.5))
            paste_center(im, logo, W / 2, 790, ease_out((t - 1.4) / 0.5))
        elif seg and seg["kind"] == "section":
            lt = t - seg["start"]
            paste_center(im, seg["big_sp"], W / 2, 420, ease_out_back(lt / 0.5))
            paste_center(im, seg["small_sp"], W / 2, 610, ease_out_back((lt - 0.2) / 0.5))
        elif seg:
            p, lt = seg["p"], t - seg["start"]
            out_k = ease_out((t - (seg["end"] - 0.25)) / 0.25)
            dx = -out_k * W
            paste_center(im, logo, 170, 58)
            paste_center(im, seg["qlabel"], W / 2, 58, ease_out_back(lt / 0.4))
            paste_center(im, lvl_chip[p["level"]], W - 170, 58)
            bd.rounded_rectangle((80, 100, W - 80, 110), 5, fill=(0, 0, 0, 90))
            prog = (seg["n"] - 1 + min(1, lt / (seg["end"] - seg["start"]))) / 30
            bd.rounded_rectangle((80, 100, 80 + int((W - 160) * prog), 110), 5, fill=YELLOW)
            paste_center(im, seg["sub"], 640 + dx, 175, ease_out_back((lt - 0.1) / 0.4))
            cy = 575
            if seg["panel"] is not None:
                paste_center(im, seg["panel"], 640 + dx, cy, ease_out((lt - 0.15) / 0.35))
                top = cy - seg["panel_h"] / 2 + 45 * (seg["gap"] / max(1, p.get("row_gap", 170)))
                for i, r in enumerate(seg["rows"]):
                    paste_center(im, r, 640 + dx, top + i * seg["gap"] + seg["gap"] / 2 - 10,
                                 ease_out_back((lt - 0.3 - i * 0.2) / 0.4))
            if p.get("custom"):
                p["custom"]["draw"](im, lt, seg["cstate"], 0, reveal=seg["reveal"] - seg["start"])
            if seg["timer"] <= t < seg["reveal"]:
                el = t - seg["timer"]
                left = TIMER - int(el)
                cx, cyy, R = 1500, 440, 170
                bd.ellipse((cx - R, cyy - R, cx + R, cyy + R), fill=(0, 0, 0, 90))
                bd.arc((cx - R, cyy - R, cx + R, cyy + R), -90, -90 + 360 * (1 - el / TIMER),
                       fill=YELLOW if left > 3 else RED, width=22)
                paste_center(im, nums[left], cx, cyy, 1 + 0.15 * max(0, 1 - (el % 1) / 0.25))
                paste_center(im, write, cx, 700, ease_out_back(el / 0.3))
                paste_center(im, pause, cx, 770, ease_out(el / 0.5))
            if t >= seg["reveal"]:
                lr = t - seg["reveal"]
                paste_center(im, ans_label, 1500 + dx, 300, ease_out_back(lr / 0.4))
                paste_center(im, seg["ans"], 1500 + dx, 410, ease_out_back((lr - 0.1) / 0.45))
                for i, e in enumerate(seg["expl"]):
                    k = ease_out((lr - 0.7 - i * 0.6) / 0.35)
                    paste_center(im, e, 1500 + dx + (1 - k) * 60, 545 + i * 82, 1, k)
        else:
            k = t - outro["start"]
            paste_center(im, res1, W / 2, 150, ease_out_back(k / 0.5))
            for i, sp in enumerate(rank_sp):
                paste_center(im, sp, W / 2, 310 + i * 140, ease_out_back((k - 0.5 - i * 0.4) / 0.4))
            paste_center(im, sub_sp, W / 2, 880, ease_out_back((k - 2.5) / 0.4) * (1 + 0.03 * math.sin(k * 5)))
        draw_caption(im, t)
        proc.stdin.write(im.convert("RGB").tobytes())
        if fi % 1800 == 0:
            print(f"frame {fi}/{nfr}", flush=True)
    proc.stdin.close(); proc.wait()
    os.remove(wav)
    return duration, chapters, segs

def thumbnail(path):
    ms.W, ms.H = 1280, 720
    bg = make_background(5, ((0, 120, 170), (3, 15, 50)))[0].copy()
    d = ImageDraw.Draw(bg)
    rnd = random.Random(2)
    for _ in range(30):
        x, y, r = rnd.uniform(0, 1280), rnd.uniform(0, 720), rnd.uniform(6, 20)
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, 90), width=3)
    paste_center(bg, text_sprite("IQ TEST", FONT_BLACK, 150, fill=YELLOW, stroke=14), 370, 170)
    paste_center(bg, text_sprite("30 QUESTIONS", FONT_BLACK, 76, stroke=10), 370, 320)
    paste_center(bg, text_sprite("ONLY 1% GET 30/30", FONT_BLACK, 56, fill=RED, stroke=9), 370, 440)
    panel = rounded_panel(470, 400, fill=(255, 255, 255, 40), outline=(255, 255, 255, 120), r=36, width=5)
    paste_center(bg, panel, 1000, 320)
    paste_center(bg, row_sprite(["🍎", "+", "🍎", "=", ("10", YELLOW)], 70), 1000, 200)
    paste_center(bg, row_sprite(["🍎", "+", "🍌", "=", ("12", YELLOW)], 70), 1000, 310)
    paste_center(bg, row_sprite(["🍌", "×", "🍎", "=", ("?", RED)], 70), 1000, 420)
    paste_center(bg, emoji_img("🧠", 170), 1130, 600)
    paste_center(bg, emoji_img("🐠", 120), 850, 610)
    paste_center(bg, row_sprite(["🐠", ("IQuarium", CYAN)], 46, gap=10, stroke=7), 250, 650)
    bg.convert("RGB").save(path, quality=92)
    ms.W, ms.H = 1920, 1080

def texts(path, duration, chapters):
    ch = "\n".join(f"{mmss(t)} {name}" for t, name in chapters)
    title = "IQ TEST: 30 Questions From Easy To Genius 🧠 Only 1% Get 30/30!"
    desc = f"""How smart are you really? 🧠 Take this 30-question IQ test with riddles, math puzzles, emoji equations and logic traps, from easy to genius level!

⏱️ 10 seconds per question. Grab a pen, keep score and comment your result!
🐠 0–10 Goldfish | 🐬 11–20 Dolphin | 🦈 21–26 Shark | 🐋 27–30 Blue Whale Genius

⏰ CHAPTERS
{ch}

🔔 Subscribe to IQuarium for a new brain test every day!
Just for fun, this is not a clinical IQ test.

#iqtest #brainteasers #puzzles #riddles #mathpuzzles"""
    comment = ("What was your score? 🧠 Reply with your number!\n"
               "🐠 0–10 Goldfish\n🐬 11–20 Dolphin\n🦈 21–26 Shark\n🐋 27–30 Blue Whale Genius\n\n"
               "Which question was the hardest for you? 🤔")
    tags = ("iq test, iq test 30 questions, brain teasers, riddles, math puzzles, logic puzzles, emoji quiz, "
            "genius test, how smart are you, brain test, quiz, iquarium")
    body = f"""IQuarium — длинное видео: IQ TEST (30 вопросов)
Длительность: {mmss(duration)}
Публикация: суббота, 13:00–15:00 по Нью-Йорку (21:00–23:00 МСК)
Обложка: thumbnail.png (загрузить как «Значок»)

==============================
НАЗВАНИЕ:
{title}

==============================
ОПИСАНИЕ (скопировать целиком):
{desc}

==============================
ПЕРВЫЙ КОММЕНТАРИЙ (оставить от имени канала и ЗАКРЕПИТЬ):
{comment}

==============================
ТЕГИ (YouTube Studio → Теги):
{tags}

==============================
НАСТРОЙКИ:
- Аудитория: «Не для детей»
- Категория: Образование (Education)
- Язык видео: английский
- Конечная заставка: добавить «Подписаться» + «Лучшее для зрителя» на последние 20 секунд
"""
    with open(path, "w", encoding="utf-8-sig") as fh:
        fh.write(body.replace("\n", "\r\n"))

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "long_out"
    os.makedirs(out, exist_ok=True)
    thumbnail(os.path.join(out, "thumbnail.png"))
    if "--thumb-only" in sys.argv:
        sys.exit()
    d, chapters, _ = build(out)
    texts(os.path.join(out, "ОПИСАНИЕ.txt"), d, chapters)
    print("done", round(d, 1))
