#!/usr/bin/env python3
"""Arrange rendered videos into per-batch folders named by publish date + title,
with an ОПИСАНИЯ.txt (title + description with hashtags, <=100 chars) in each folder.

Usage: python3 organize.py BATCH_NO START_DATE SRC_DIR   (uses batch metadata below)
"""
import datetime as dt, os, re, shutil, subprocess, sys

POOL = ["#quiz", "#puzzle", "#brain", "#iq", "#logic", "#fun", "#test", "#genius", "#mind"]

def pad(desc):
    for tag in POOL:
        if tag not in desc.split() and len(desc) + 1 + len(tag) <= 100:
            desc = desc.replace(" #shorts", f" {tag} #shorts")
    assert len(desc) <= 100, desc
    return desc

def safe_name(title):
    t = re.sub(r'[<>:"/\\|?*]', "", title)                       # Windows-illegal
    t = "".join(c for c in t if ord(c) < 0x2000 or c in "÷×")     # drop emoji
    return re.sub(r"\s+", " ", t).strip()

BATCH1 = [  # (source file, title, description)
    ("m01_3_levels.mp4", "Only 2% Can Solve All 3 🧠 IQ Test",
     "3 levels: easy, medium, HARD. How many can you solve? 👇 #iqtest #brainteaser #puzzle #shorts"),
    ("01_fruit_equation.mp4", "Only 3% Can Solve This Fruit Puzzle 🍎",
     "Can you solve this fruit equation? Most get it wrong! 👇 #iqtest #mathpuzzle #riddles #shorts"),
    ("m02_3_levels.mp4", "Are You Smarter Than 95% Of People? 🤔",
     "A pattern, the bat & ball trick and a viral math problem. Score? 👇 #iqtest #riddles #shorts"),
    ("02_number_sequence.mp4", "What Number Comes Next? Genius Test 🔢",
     "2, 6, 12, 20, 30... only geniuses see the pattern! 👇 #iqtest #numberpuzzle #logic #shorts"),
    ("04_viral_math.mp4", "90% Get This Math Problem Wrong 😱",
     "8 ÷ 2(2+2) = 1 or 16? Comment your answer! 👇 #math #viralmath #iqtest #brainteaser #shorts"),
    ("m03_3_levels.mp4", "Test Your Brain: 3 Levels 🧩 Can You Pass?",
     "Odd emoji, a fruit equation and an IQ trap. Your score? 👇 #braintest #emojiquiz #iqtest #shorts"),
    ("03_odd_emoji.mp4", "Find The Odd Emoji In 10 Seconds 👀",
     "Only people with sharp eyes can find it. Did you? 👇 #findtheodd #emojichallenge #shorts"),
    ("05_trick_logic.mp4", "IQ Trap: 99% Fall For This 🤯",
     "1=5, 2=10, 3=15, 4=20, 5=? Don't fall for the trap! 👇 #iqtest #trickquestion #logic #shorts"),
]

def batch2_items():
    import batch2
    return [(f"{i:02d}_{vid}.mp4", batch2.V[vid]["title"], batch2.V[vid]["desc"])
            for i, vid in enumerate(batch2.ORDER, 1)]

def organize(no, start, src, items, dest_root, git=True):
    start = dt.date.fromisoformat(start)
    end = start + dt.timedelta(days=len(items) - 1)
    folder = os.path.join(dest_root, f"Batch {no:02d} ({start:%d.%m} - {end:%d.%m.%Y})")
    os.makedirs(folder, exist_ok=True)
    lines = [f"IQuarium — партия {no}: {len(items)} видео, по одному в день\r\n",
             "Публиковать в 14:00–18:00 по Нью-Йорку (21:00–01:00 МСК)\r\n"]
    for i, (f, title, desc) in enumerate(items):
        day = start + dt.timedelta(days=i)
        desc = pad(desc)
        name = f"{day:%Y-%m-%d} - {safe_name(title)}.mp4"
        s, d = os.path.join(src, f), os.path.join(folder, name)
        if git:
            subprocess.run(["git", "mv", s, d], check=True)
        else:
            shutil.copy(s, d)
        lines.append(f"\r\n==============================\r\n{day:%d.%m.%Y}  |  {name}\r\n\r\n"
                     f"НАЗВАНИЕ:\r\n{title} #shorts\r\n\r\nОПИСАНИЕ ({len(desc)} символов):\r\n{desc}\r\n")
    with open(os.path.join(folder, "ОПИСАНИЯ.txt"), "w", encoding="utf-8-sig") as fh:
        fh.write("".join(lines))
    return folder

if __name__ == "__main__":
    no, start, src = int(sys.argv[1]), sys.argv[2], sys.argv[3]
    items = {1: BATCH1, 2: None}.get(no) or batch2_items()
    print(organize(no, start, src, items, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "videos")))
