#!/usr/bin/env python3
"""Batch 2: 14 voiced Shorts (8 x three levels + 6 single puzzles) + upload texts.

Usage: python3 batch2.py OUT_DIR [video_id ...]
"""
import os, sys, json
from make_shorts import YELLOW, RED, odd_one_out
from make_multi import build

Y = lambda s: (s, YELLOW)
Q = ("?", RED)

def seq(a, b):          # two-row number sequence
    return dict(rows=[a, b + [Q]], row_size=130, row_gap=210, row_word_gap=36)

def odd(base, oddc, pos):
    return dict(custom=odd_one_out(base, oddc, pos=pos, cell=120, gy=470),
                answer="FOUND IT?", answer_y=1345, reveal_shift=0, explain=[])

def text(lines, last):
    return dict(rows=[[l] for l in lines] + [last], row_size=62, row_gap=105)

INTRO = {
    "a": "Only two percent of people can solve all three.",
    "b": "Ninety percent of people fail level three.",
    "c": "Let's see how smart you really are.",
}
OUTRO = "How many did you get right? Comment your score, and follow for a new brain test every day!"
OUTRO1 = "Did you get it right? Comment your answer, and follow for a new brain test every day!"

V = {}

V["b2_01"] = dict(seed=401, palette=((0, 90, 130), (5, 15, 50)), hook="ONLY 2% SOLVE ALL 3", intro=INTRO["a"], outro=OUTRO,
    title="Only 2% Can Solve All 3 Levels 🧠",
    desc="Can you beat all 3 levels? Comment your score! 👇 #iqtest #brainteaser #puzzle #shorts",
    puzzles=[
    dict(level="EASY", sub="What number comes next?", **seq(["3,", "6,", "12,"], ["24,"]),
         answer="48", explain=["Each number doubles", "24 × 2 = 48"],
         say_q="Level one. What number comes next?", say_a="Forty eight. Each number doubles."),
    dict(level="MEDIUM", sub="Solve the fruit equation",
         rows=[["🍓", "+", "🍓", "+", "🍓", "=", Y("21")], ["🍓", "+", "🍋", "+", "🍋", "=", Y("19")],
               ["🍋", "−", "🥝", "=", Y("2")], ["🥝", "+", "🍓", "×", "🍋", "=", Q]],
         row_size=95, row_gap=160, answer="46",
         explain=[["🍓", "= 7,", "🍋", "= 6,", "🥝", "= 4"], "4 + 7 × 6 = 46"],
         say_q="Level two. Solve the fruit equation.",
         say_a="Forty six. Strawberry is seven, lemon is six, kiwi is four. Multiply first!"),
    dict(level="HARD", sub="Find the hidden rule",
         rows=[["1 =", Y("3")], ["2 =", Y("3")], ["3 =", Y("5")], ["4 =", Y("4")], ["5 =", Y("4")], ["6 =", Q]],
         row_size=90, row_gap=118, answer="3", explain=["Count the letters:", "S-I-X = 3 letters"],
         say_q="Level three. Find the hidden rule.",
         say_a="Three! Count the letters. One has three letters, three has five. Six has three."),
])

V["b2_02"] = dict(seed=402, palette=((40, 20, 90), (10, 5, 35)), hook="90% FAIL LEVEL 3", intro=INTRO["b"], outro=OUTRO,
    title="90% Of People Fail Level 3 😱",
    desc="Sharp eyes, logic and a genius rule. How many did you get? 👇 #iqtest #riddles #shorts",
    puzzles=[
    dict(level="EASY", sub="Find the odd emoji", **odd("😄", "😆", (5, 1)),
         say_q="Level one. Find the odd emoji.", say_a="Here it is! Did you spot it?"),
    dict(level="MEDIUM", sub="Read carefully...",
         **text(["A farmer has 17 sheep.", "All but 9 run away."], ["How many are left?", Q]),
         answer="9", explain=["\"All but 9\" means", "9 sheep stay!"],
         say_q="Level two. A farmer has seventeen sheep. All but nine run away. How many are left?",
         say_a="Nine! All but nine means nine sheep stay."),
    dict(level="HARD", sub="Crack the code",
         rows=[["5 + 3 =", Y("28")], ["9 + 1 =", Y("810")], ["8 + 6 =", Y("214")], ["5 + 4 =", Q]],
         row_size=100, row_gap=150, answer="19", explain=["Difference, then sum:", "5−4 = 1,  5+4 = 9"],
         say_q="Level three. Only geniuses crack this code.",
         say_a="Nineteen. First write the difference, then the sum. One, then nine."),
])

V["b2_03"] = dict(seed=403, palette=((20, 70, 50), (5, 25, 20)), hook="ARE YOU A GENIUS?", intro=INTRO["c"], outro=OUTRO,
    title="Are You A Genius? 3 Level IQ Test 🤯",
    desc="Squares, math order and the hardest pattern ever. Your score? 👇 #iqtest #math #shorts",
    puzzles=[
    dict(level="EASY", sub="What number comes next?", **seq(["1,", "4,", "9,"], ["16,", "25,"]),
         answer="36", explain=["Square numbers:", "6 × 6 = 36"],
         say_q="Level one. What comes next?", say_a="Thirty six. These are square numbers."),
    dict(level="MEDIUM", sub="Solve without a calculator",
         rows=[["7 + 7 ÷ 7"], ["+ 7 × 7 − 7 =", Q]], row_size=110, row_gap=190, answer="50",
         explain=["Divide and multiply first:", "7 + 1 + 49 − 7 = 50"],
         say_q="Level two. Solve it without a calculator.",
         say_a="Fifty. Divide and multiply first. Seven plus one plus forty nine minus seven."),
    dict(level="HARD", sub="What comes next?",
         rows=[["1"], ["11"], ["21"], ["1211"], ["111221"], [Q]], row_size=80, row_gap=110,
         answer="312211", explain=["Read the line above out loud:", "three 1s, two 2s, one 1"],
         say_q="Level three. The hardest pattern on the internet.",
         say_a="Three one two two one one. Each line describes the one above. Three ones, two twos, one one."),
])

V["b2_04"] = dict(seed=404, palette=((90, 25, 60), (25, 5, 30)), hook="ONLY 1% GET ALL 3", intro=INTRO["a"], outro=OUTRO,
    title="Only 1% Get All 3 Right 🧩",
    desc="A letter pattern, a tricky riddle and a lake puzzle. Score? 👇 #riddles #iqtest #shorts",
    puzzles=[
    dict(level="EASY", sub="Which letter comes next?", **seq(["A,", "C,", "E,"], ["G,"]),
         answer="I", explain=["Skip one letter each time", "G, (H), I"],
         say_q="Level one. Which letter comes next?", say_a="I. Skip one letter each time."),
    dict(level="MEDIUM", sub="Riddle",
         **text(["Mary's father has 5 daughters:", "Nana, Nene, Nini, Nono."], ["The 5th daughter is", Q]),
         answer="MARY", explain=["It's Mary's father!"],
         say_q="Level two. Mary's father has five daughters. Nana, Nene, Nini, Nono. What's the name of the fifth?",
         say_a="Mary! It's Mary's father."),
    dict(level="HARD", sub="Think carefully",
         **text(["Lily pads double every day.", "They cover the lake in 48 days."], ["Half covered on day", Q]),
         answer="DAY 47", explain=["They double every day,", "so half is one day before"],
         say_q="Level three. Lily pads double every day. They cover the whole lake in forty eight days. When was it half covered?",
         say_a="Day forty seven. They double every day, so half is just one day before."),
])

V["b2_05"] = dict(seed=405, palette=((0, 90, 130), (5, 15, 50)), hook="SMARTER THAN 95%?", intro=INTRO["c"], outro=OUTRO,
    title="Are You Smarter Than 95%? 🚗⭐",
    desc="Emoji math, cars and a genius sequence. Comment your score! 👇 #emojiquiz #iqtest #shorts",
    puzzles=[
    dict(level="EASY", sub="Solve the emoji math",
         rows=[["⭐", "+", "⭐", "=", Y("8")], ["⭐", "+", "🌙", "=", Y("10")], ["🌙", "×", "⭐", "=", Q]],
         row_size=105, row_gap=170, answer="24", explain=[["⭐", "= 4,", "🌙", "= 6"], "6 × 4 = 24"],
         say_q="Level one. Solve the emoji math.", say_a="Twenty four. Star is four, moon is six."),
    dict(level="MEDIUM", sub="Solve the emoji equation",
         rows=[["🚗", "+", "🚗", "=", Y("20")], ["🚗", "+", "🚲", "=", Y("14")],
               ["🚲", "+", "🛴", "=", Y("7")], ["🛴", "+", "🚗", "×", "🚲", "=", Q]],
         row_size=95, row_gap=160, answer="43",
         explain=[["🚗", "= 10,", "🚲", "= 4,", "🛴", "= 3"], "3 + 10 × 4 = 43"],
         say_q="Level two. Solve the emoji equation.",
         say_a="Forty three. Car is ten, bike is four, scooter is three. Multiply first!"),
    dict(level="HARD", sub="What number comes next?", **seq(["2,", "12,", "36,"], ["80,", "150,"]),
         answer="252", explain=["n² × (n + 1)", "36 × 7 = 252"],
         say_q="Level three. What number comes next?",
         say_a="Two hundred fifty two. Square the position, then multiply by the next number. Thirty six times seven."),
])

V["b2_06"] = dict(seed=406, palette=((40, 20, 90), (10, 5, 35)), hook="TEST YOUR IQ: 3 LEVELS", intro=INTRO["c"], outro=OUTRO,
    title="Test Your IQ In 30 Seconds ⏱️",
    desc="Patterns, primes and clock math. How many did you solve? 👇 #iqtest #mathpuzzle #shorts",
    puzzles=[
    dict(level="EASY", sub="What number comes next?", **seq(["81,", "27,", "9,"], ["3,"]),
         answer="1", explain=["Divide by 3 each time", "3 ÷ 3 = 1"],
         say_q="Level one. What comes next?", say_a="One. Divide by three each time."),
    dict(level="MEDIUM", sub="What number comes next?", **seq(["2,", "3,", "5,"], ["7,", "11,"]),
         answer="13", explain=["Prime numbers!"],
         say_q="Level two. What number comes next?", say_a="Thirteen. These are prime numbers."),
    dict(level="HARD", sub="Find the hidden rule",
         rows=[["9 + 5 =", Y("2")], ["10 + 6 =", Y("4")], ["11 + 4 =", Y("3")], ["8 + 9 =", Q]],
         row_size=100, row_gap=150, answer="5", explain=["Think of a clock!", "8 + 9 = 17:00 = 5 o'clock"],
         say_q="Level three. Find the hidden rule.",
         say_a="Five! Think of a clock. Eight plus nine is seventeen, which is five o'clock."),
])

V["b2_07"] = dict(seed=407, palette=((90, 50, 10), (35, 10, 5)), hook="ONLY 3% SOLVE ALL 3", intro=INTRO["a"], outro=OUTRO,
    title="Only 3% Solve All 3 Puzzles 🐱",
    desc="Spot the cat, a percent trap and a clock riddle. Score? 👇 #brainteaser #iqtest #shorts",
    puzzles=[
    dict(level="EASY", sub="Find the odd cat", **odd("🐱", "😺", (1, 4)),
         say_q="Level one. Find the odd cat.", say_a="Here it is! Did you find it?"),
    dict(level="MEDIUM", sub="Quick math",
         rows=[["50% of 50%"], ["of 400 =", Q]], row_size=110, row_gap=190, answer="100",
         explain=["50% of 400 = 200", "50% of 200 = 100"],
         say_q="Level two. What is fifty percent of fifty percent of four hundred?",
         say_a="One hundred. Half of four hundred is two hundred, and half of that is one hundred."),
    dict(level="HARD", sub="Think carefully",
         **text(["A clock strikes 6 times", "in 5 seconds."], ["12 strikes take", Q]),
         answer="11 SEC", explain=["6 strikes = 5 gaps = 1 sec each", "12 strikes = 11 gaps"],
         say_q="Level three. A clock strikes six times in five seconds. How long does it take to strike twelve times?",
         say_a="Eleven seconds, not ten! Six strikes have five gaps. Twelve strikes have eleven gaps."),
])

V["b2_08"] = dict(seed=408, palette=((10, 60, 90), (5, 15, 40)), hook="99% FALL FOR LEVEL 2", intro=INTRO["b"], outro=OUTRO,
    title="99% Fall For Level 2 🤔",
    desc="A pattern, a trick question and factorials. Your score? 👇 #trickquestion #iqtest #shorts",
    puzzles=[
    dict(level="EASY", sub="What number comes next?", **seq(["5,", "10,", "20,"], ["35,", "55,"]),
         answer="80", explain=["+5, +10, +15, +20, +25", "55 + 25 = 80"],
         say_q="Level one. What comes next?", say_a="Eighty. Add five, then ten, then fifteen, and so on."),
    dict(level="MEDIUM", sub="Trick question", **text(["How many months", "have 28 days?"], ["Answer:", Q]),
         answer="12", explain=["Every month has", "at least 28 days!"],
         say_q="Level two. How many months have twenty eight days?",
         say_a="All twelve! Every month has at least twenty eight days."),
    dict(level="HARD", sub="What number comes next?", **seq(["1,", "2,", "6,"], ["24,", "120,"]),
         answer="720", explain=["×2, ×3, ×4, ×5, ×6", "120 × 6 = 720"],
         say_q="Level three. What number comes next?",
         say_a="Seven hundred twenty. Multiply by two, then three, then four, and so on."),
])

# ---- single-puzzle shorts
def single(seed, palette, hook, title, desc, p, timer=8):
    return dict(seed=seed, palette=palette, hook=hook, intro="", outro=OUTRO1, timer=timer,
                title=title, desc=desc, puzzles=[p])

V["b2_09"] = single(409, ((90, 25, 60), (25, 5, 30)), "80% GET THIS WRONG", "80% Get This Cat Riddle Wrong 🐱",
    "3 cats catch 3 mice in 3 min. How many cats for 100? 👇 #riddles #logic #iqtest #shorts",
    dict(level="HARD", sub="Think carefully",
         **text(["3 cats catch 3 mice in 3 min.", "How many cats catch", "100 mice in 100 min?"], ["Cats needed:", Q]),
         answer="3 CATS", explain=["Each cat: 1 mouse / 3 min", "3 cats × 33.3 = 100 mice"],
         say_q="Eighty percent get this wrong. Three cats catch three mice in three minutes. How many cats are needed to catch a hundred mice in a hundred minutes?",
         say_a="Still three cats! Each cat catches one mouse every three minutes. In a hundred minutes, three cats catch a hundred mice."))

V["b2_10"] = single(410, ((20, 70, 50), (5, 25, 20)), "THE INTERNET IS DIVIDED", "This Math Problem Divided The Internet 😱",
    "6 ÷ 2(1+2) = 1 or 9? Comment your answer and fight it out! 👇 #math #viralmath #shorts",
    dict(level="HARD", sub="Is it 1 or 9?", rows=[["6 ÷ 2(1+2) =", Q]], row_size=125, row_gap=240, answer="9",
         explain=["Brackets: 1 + 2 = 3", "Left to right: 6 ÷ 2 × 3 = 9"],
         say_q="This math problem divided the internet. Is it one, or nine?",
         say_a="Nine. Brackets first, then divide and multiply from left to right."))

V["b2_11"] = single(411, ((0, 90, 130), (5, 15, 50)), "MOST PEOPLE SAY 20¢", "Most People Get This Wrong 💸",
    "Pen + notebook = $1.20. Notebook is $1 more. Pen costs? 👇 #riddles #iqtest #math #shorts",
    dict(level="MEDIUM", sub="How much is the pen?",
         **text(["Pen + notebook = $1.20", "The notebook costs", "$1 more than the pen."], ["Pen =", Q]),
         answer="10 CENTS", explain=["Not 20 cents!", "$0.10 + $1.10 = $1.20"],
         say_q="Most people get this wrong. A pen and a notebook cost one dollar twenty. The notebook costs one dollar more than the pen. How much is the pen?",
         say_a="Ten cents! The notebook is one dollar ten, and together they make one dollar twenty."))

V["b2_12"] = single(412, ((40, 20, 90), (10, 5, 35)), "ENGINEERS GET THIS WRONG", "Even Engineers Get This Wrong 🏭",
    "5 machines, 5 widgets, 5 minutes. What about 100 machines? 👇 #logic #iqtest #puzzle #shorts",
    dict(level="HARD", sub="Think carefully",
         **text(["5 machines make 5 widgets", "in 5 minutes.", "100 machines make 100 widgets in"], ["Minutes:", Q]),
         answer="5 MIN", explain=["Each machine makes", "1 widget in 5 minutes"],
         say_q="Even engineers get this wrong. Five machines make five widgets in five minutes. How long do a hundred machines take to make a hundred widgets?",
         say_a="Five minutes! Each machine makes one widget in five minutes."))

V["b2_13"] = single(413, ((90, 50, 10), (35, 10, 5)), "IT'S NOT 2!", "Half Of 2 + 2 = ? It's Not 2! 🤯",
    "A simple question most people answer too fast. What's yours? 👇 #trickquestion #math #shorts",
    dict(level="EASY", sub="Don't answer too fast",
         rows=[["Half of 2 + 2 =", Q]], row_size=110, row_gap=240, answer="3", explain=["Half of 2 = 1", "1 + 2 = 3"],
         say_q="Don't answer too fast. What is half of two plus two?",
         say_a="Three! Half of two is one, and one plus two is three."))

V["b2_14"] = single(414, ((10, 60, 90), (5, 15, 40)), "FIND IT IN 8 SECONDS", "Find The Odd Emoji In 8 Seconds 👀",
    "Only people with sharp eyes can find it. Did you? 👇 #findtheodd #emojichallenge #shorts",
    dict(level="EASY", sub="Find the odd emoji", **odd("🙂", "🙃", (3, 2)),
         say_q="Only sharp eyes can find the odd emoji in eight seconds.", say_a="Here it is! Did you find it in time?"))

POOL = ["#quiz", "#puzzle", "#brain", "#iq", "#logic", "#fun", "#test", "#genius", "#mind"]
for _v in V.values():
    for tag in POOL:
        if tag in _v["desc"].split():
            continue
        if len(_v["desc"]) + 1 + len(tag) <= 100:
            _v["desc"] = _v["desc"].replace(" #shorts", f" {tag} #shorts")

ORDER = ["b2_01", "b2_09", "b2_02", "b2_10", "b2_03", "b2_11", "b2_04",
         "b2_12", "b2_05", "b2_13", "b2_06", "b2_14", "b2_07", "b2_08"]

def write_guide(path):
    out = ["# IQuarium — партия 2 (14 видео, по 1 в день)\n",
           "Описание = текст + хэштеги, до 100 символов. Время публикации: 14:00–18:00 по Нью-Йорку.\n"]
    for day, vid in enumerate(ORDER, 1):
        v = V[vid]
        out.append(f"\n## День {day:02d} — {day:02d}_{vid}.mp4\n**Название:** {v['title']} #shorts\n\n"
                   f"**Описание ({len(v['desc'])} символов):**\n```\n{v['desc']}\n```\n")
    open(path, "w").write("".join(out))

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    ids = sys.argv[2:] or ORDER
    os.makedirs(out, exist_ok=True)
    for vid in V:
        assert len(V[vid]["desc"]) <= 100, (vid, len(V[vid]["desc"]))
    write_guide(os.path.join(out, "UPLOAD_BATCH2.md"))
    checks = {}
    for vid in ids:
        day = ORDER.index(vid) + 1
        wd = os.path.join(out, ".tmp_" + vid); os.makedirs(wd, exist_ok=True)
        d, rev = build(V[vid], os.path.join(out, f"{day:02d}_{vid}.mp4"), wd)
        os.remove(os.path.join(wd, "a.wav")); os.rmdir(wd)
        checks[vid] = rev
        print(f"done {vid} {d:.1f}s", flush=True)
    json.dump(checks, open(os.path.join(out, ".reveal_times.json"), "w"))
