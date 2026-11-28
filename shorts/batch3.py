#!/usr/bin/env python3
"""Batch 3: 28 IQuarium Shorts (8 three-level + 20 single), ocean branding, 2 per day.

Usage: python3 batch3.py OUT_DIR [video_id ...]
"""
import os, sys, json
from fractions import Fraction
from make_shorts import YELLOW, RED, odd_one_out
from make_multi import build

Y = lambda s: (s, YELLOW)
Q = ("?", RED)
PAL = [((0, 105, 150), (3, 18, 55)), ((0, 80, 120), (8, 10, 45)), ((10, 120, 140), (5, 25, 50)),
       ((30, 60, 140), (8, 8, 40)), ((0, 95, 110), (2, 20, 35)), ((40, 40, 120), (5, 10, 45))]

# ------------------------------------------------------------------ puzzle builders
def seqP(level, shown, ans, explain, rule, sub="What number comes next?"):
    toks = [f"{x}," for x in shown]
    half = (len(toks) + 1) // 2
    return dict(level=level, sub=sub, rows=[toks[:half], toks[half:] + [Q]], row_size=125, row_gap=205,
                row_word_gap=34, answer=str(ans), explain=explain,
                say_q=sub, say_a=f"{ans}. {rule}")

def eqP(level, items, exprs, sub="Solve the emoji equation"):
    """items: {emoji: (name, value)}; exprs: strings with emoji and + - *, last one is the question."""
    def val(e):
        s = e
        for k, (_, v) in items.items():
            s = s.replace(k, f"({v})")
        return eval(s)
    def toks(e):
        out = []
        for part in e.split():
            out.append({"*": "×", "-": "−"}.get(part, part))
        return out
    rows = [toks(e) + ["=", Y(str(val(e)))] for e in exprs[:-1]] + [toks(exprs[-1]) + ["=", Q]]
    ans = val(exprs[-1])
    vals = []
    for k, (_, v) in items.items():
        vals += [k, f"= {v},"]
    vals[-1] = vals[-1].rstrip(",")
    last = exprs[-1]
    calc = last
    for k, (_, v) in items.items():
        calc = calc.replace(k, str(v))
    calc = " ".join({"*": "×", "-": "−"}.get(p, p) for p in calc.split()) + f" = {ans}"
    names = ", ".join(f"{n} is {v}" for n, v in items.values())
    tip = " Multiply first!" if "*" in last and ("+" in last or "-" in last) else ""
    return dict(level=level, sub=sub, rows=rows, row_size=95, row_gap=160, answer=str(ans),
                explain=[vals, calc], say_q=sub + ".", say_a=f"{ans}. {names}.{tip}")

def rebusP(level, e1, e2, word, w1, w2):
    return dict(level=level, sub="Guess the word", rows=[[e1, "+", e2], ["=", Q]], row_size=140, row_gap=230,
                answer=word, explain=[f"{w1} + {w2}"],
                say_q="Guess the word.", say_a=f"{word.title()}! {w1} plus {w2}.")

def textP(level, sub, lines, last, answer, explain, say_q, say_a):
    return dict(level=level, sub=sub, rows=[[l] for l in lines] + [last], row_size=62, row_gap=105,
                answer=answer, explain=explain, say_q=say_q, say_a=say_a)

def oddP(level, base, oddc, pos, sub="Find the odd one"):
    return dict(level=level, sub=sub, custom=odd_one_out(base, oddc, pos=pos, cell=120, gy=470),
                odd_args=(base, oddc, pos), answer="FOUND IT?", answer_y=1345, reveal_shift=0, explain=[],
                say_q=sub + ".", say_a="Here it is! Did you spot it in time?")

def gridP(level, grid, ans, explain, rule, sub="Find the missing number"):
    rows = [[str(x) if x != "?" else Q for x in r] for r in grid]
    return dict(level=level, sub=sub, rows=rows, row_size=120, row_gap=175, row_word_gap=90,
                answer=str(ans), explain=explain, say_q=sub + ".", say_a=f"{ans}. {rule}")

def chainP(level, start, ops):
    v = Fraction(start); steps = [str(start)]
    for op, n in ops:
        v = {"×": v * n, "÷": v / n, "+": v + n, "−": v - n}[op]
        assert v.denominator == 1
        steps.append(str(v.numerator))
    ans = v.numerator
    toks = [f"{op}{n}" for op, n in ops]
    rows = [[str(start), "→"] + [x + " →" for x in toks[:2]], [x + " →" for x in toks[2:]] + [Q]]
    return dict(level=level, sub="Mental math chain", rows=rows, row_size=105, row_gap=190, row_word_gap=24,
                answer=str(ans), explain=[" → ".join(steps)],
                say_q="Mental math. Follow the chain.", say_a=f"{ans}. " + ", ".join(steps[1:]) + ".")

def balanceP(level, rows_def, ask, unit, answer, explain, say_a):
    rows = [list(r) for r in rows_def] + [ask.split() + ["=", Q, unit]]
    return dict(level=level, sub="How many to balance?", rows=rows, row_size=100, row_gap=165,
                answer=answer, explain=explain, say_q="How many to balance the scale?", say_a=say_a)

# ------------------------------------------------------------------ videos
OUTRO3 = "How many did you get right? Comment your score, and follow IQuarium for a new brain test every day!"
OUTRO1 = "Did you get it right? Comment your answer, and follow IQuarium for daily brain tests!"
V = {}

def three(key, pal, hook, intro, title, desc, ps):
    for p, lv in zip(ps, ["one", "two", "three"]):
        p["say_q"] = f"Level {lv}. " + p["say_q"]
    V[key] = dict(seed=500 + len(V), palette=PAL[pal], brand=True, hook=hook, intro=intro, outro=OUTRO3,
                  title=title, desc=desc, puzzles=ps)

def single(key, pal, hook, opener, title, desc, p, timer=8):
    p["say_q"] = opener + " " + p["say_q"]
    V[key] = dict(seed=500 + len(V), palette=PAL[pal], brand=True, hook=hook, intro="", outro=OUTRO1,
                  timer=timer, title=title, desc=desc, puzzles=[p])

three("t1", 0, "ONLY 2% SOLVE ALL 3", "Only two percent of people solve all three.",
      "Only 2% Solve All 3 Levels 🐠🧠", "Sequence, ocean emoji math and a power grid. Your score? 👇 #iqtest #puzzle #shorts", [
    seqP("EASY", [4, 8, 12, 16], 20, ["+4 each time"], "Add four each time."),
    eqP("MEDIUM", {"🐟": ("fish", 6), "🐙": ("octopus", 9), "🦀": ("crab", 4)},
        ["🐟 + 🐟", "🐟 + 🐙", "🐙 - 🦀", "🦀 + 🐟 * 🐙"]),
    gridP("HARD", [[2, 4, 8], [3, 9, 27], [4, 16, "?"]], 64, ["n, n², n³", "4 × 4 × 4 = 64"],
          "Each row is a number, its square, and its cube."),
])
three("t2", 1, "CAN YOU PASS ALL 3?", "Let's see if you can pass all three levels.",
      "Can You Pass All 3 Levels? ⭐🐟", "A word puzzle, a math chain and a famous riddle. Score? 👇 #riddles #iqtest #shorts", [
    rebusP("EASY", "⭐", "🐟", "STARFISH", "Star", "fish"),
    chainP("MEDIUM", 10, [("×", 2), ("−", 4), ("÷", 4), ("+", 7)]),
    textP("HARD", "Famous riddle", ["What comes once in a minute,", "twice in a moment,", "but never in a thousand years?"],
          ["Answer:", Q], "LETTER M", ["miNute, MoMent", "no M in \"thousand years\""],
          "What comes once in a minute, twice in a moment, but never in a thousand years?",
          "The letter M! One M in minute, two in moment, none in a thousand years."),
])
three("t3", 2, "90% FAIL LEVEL 3", "Ninety percent of people fail level three.",
      "90% Fail Level 3 🍉 Can You Pass?", "Odd fish, a fruit scale and a tricky pattern. Your score? 👇 #iqtest #brainteaser #shorts", [
    oddP("EASY", "🐟", "🐠", (5, 2), "Find the odd fish"),
    balanceP("MEDIUM", [["🍎", "🍎", "=", "🍌"], ["🍌", "🍎", "=", "🍉"]], "🍉 🍌", "🍎", "5 APPLES",
             [["🍌", "= 2", "🍎", ",", "🍉", "= 3", "🍎"], "3 + 2 = 5"],
             "Five apples. Banana is two apples, watermelon is three. Three plus two is five."),
    seqP("HARD", [1, 3, 6, 10, 15], 21, ["+2, +3, +4, +5, +6", "15 + 6 = 21"], "Add two, then three, then four, and so on."),
])
three("t4", 3, "ONLY GENIUSES GET 3/3", "Only geniuses get three out of three.",
      "Only Geniuses Get 3/3 🎹🍍", "A countdown pattern, a classic riddle and pineapple math. Score? 👇 #iqtest #riddles #shorts", [
    seqP("EASY", [100, 90, 81, 73], 66, ["−10, −9, −8, −7", "73 − 7 = 66"], "Subtract ten, then nine, then eight, then seven."),
    textP("MEDIUM", "Riddle", ["I have keys", "but I can't open locks.", "What am I?"], ["Answer:", Q], "A PIANO",
          ["Its keys play music,", "not open doors!"], "I have keys, but I can't open locks. What am I?",
          "A piano! It has keys, but they don't open anything."),
    eqP("HARD", {"🍍": ("pineapple", 10), "🥥": ("coconut", 7), "🫐": ("blueberry", 3)},
        ["🍍 + 🍍 + 🍍", "🍍 + 🥥 + 🥥", "🥥 - 🫐", "🫐 * 🍍 - 🥥"]),
])
three("t5", 4, "SMARTER THAN 95%?", "Are you smarter than ninety five percent of people?",
      "Are You Smarter Than 95%? 🌈", "A word puzzle, a doubling pattern and a brain-melting riddle 👇 #iqtest #riddles #shorts", [
    rebusP("EASY", "🌧️", "🎀", "RAINBOW", "Rain", "bow"),
    seqP("MEDIUM", [3, 5, 9, 17, 33], 65, ["×2 − 1", "33 × 2 − 1 = 65"], "Multiply by two, then subtract one."),
    textP("HARD", "Who is in the photo?", ["A man looks at a photo and says:", "\"Brothers and sisters I have none,",
          "but that man's father is my father's son.\""], ["Who is in the photo?", Q], "HIS SON",
          ["\"My father's son\" = me", "so that man's father is me"],
          "A man looks at a photo and says: brothers and sisters I have none, but that man's father is my father's son. Who is in the photo?",
          "His son! My father's son is the man himself. So that man's father is me. It's his son."),
])
three("t6", 5, "TEST YOUR BRAIN: 3 LEVELS", "Test your brain with three levels.",
      "Test Your Brain: 3 Levels 🏔️", "Math chain, a number grid and a mountain riddle. Score? 👇 #braintest #iqtest #puzzle #shorts", [
    chainP("EASY", 5, [("+", 5), ("×", 3), ("−", 10), ("÷", 4)]),
    gridP("MEDIUM", [[5, 3, 15], [4, 6, 24], [7, 2, "?"]], 14, ["First × second", "7 × 2 = 14"], "Multiply the first two numbers."),
    textP("HARD", "Trick question", ["Before Mount Everest was discovered,", "what was the highest", "mountain in the world?"],
          ["Answer:", Q], "EVEREST", ["It was still the highest,", "just not discovered yet!"],
          "Before Mount Everest was discovered, what was the highest mountain in the world?",
          "Mount Everest! It was already the highest, it just wasn't discovered yet."),
])
three("t7", 0, "ONLY 3% SOLVE ALL 3", "Only three percent of people solve all three.",
      "Only 3% Solve All 3 🦋🐳", "A word puzzle, whale math and a square pattern. Your score? 👇 #iqtest #emojiquiz #shorts", [
    rebusP("EASY", "🧈", "🪰", "BUTTERFLY", "Butter", "fly"),
    eqP("MEDIUM", {"🐳": ("whale", 15), "🐬": ("dolphin", 8), "🦈": ("shark", 4)},
        ["🐳 + 🐳 + 🐳", "🐳 - 🐬", "🐬 + 🦈", "🦈 * 🐬 - 🐳"]),
    seqP("HARD", [2, 5, 10, 17, 26], 37, ["n² + 1", "6 × 6 + 1 = 37"], "Square numbers plus one. Six squared plus one."),
])
three("t8", 2, "99% CAN'T GET 3/3", "Ninety nine percent can't get all three.",
      "99% Can't Get 3/3 🐋 IQ Test", "Odd whale, a footstep riddle and a genius grid. Your score? 👇 #iqtest #riddles #shorts", [
    oddP("EASY", "🐳", "🐋", (2, 4), "Find the odd whale"),
    textP("MEDIUM", "Riddle", ["The more you take,", "the more you leave behind.", "What am I?"], ["Answer:", Q], "FOOTSTEPS",
          ["Every step you take", "leaves one behind"], "The more you take, the more you leave behind. What am I?",
          "Footsteps! Every step you take leaves one behind."),
    gridP("HARD", [[3, 4, 25], [5, 12, 169], [6, 8, "?"]], 100, ["a² + b²", "36 + 64 = 100"],
          "Square both numbers and add them. Thirty six plus sixty four."),
])

single("s01", 1, "GUESS THE WORD", "Only smart people get this.", "Guess The Word: 🔥 + 🪰 = ?",
       "Fire plus fly equals what? Easy for smart people 😉 👇 #emojiquiz #guesstheword #shorts",
       rebusP("EASY", "🔥", "🪰", "FIREFLY", "Fire", "fly"))
single("s02", 3, "90% CAN'T GUESS IT", "Ninety percent can't guess it.", "90% Can't Guess This Word 🐝🍃",
       "Bee plus leaf equals...? Think about the sound! 👇 #emojiquiz #riddles #guesstheword #shorts",
       rebusP("MEDIUM", "🐝", "🍃", "BELIEF", "Bee", "leaf"))
single("s03", 4, "GUESS THE WORD", "Quick! Guess the word.", "Guess The Word In 8 Seconds ⚽",
       "Foot plus ball... too easy? Comment your answer! 👇 #emojiquiz #guesstheword #puzzle #shorts",
       rebusP("EASY", "🦶", "⚽", "FOOTBALL", "Foot", "ball"))
single("s04", 5, "GUESS THE WORD", "Can you guess the word?", "Can You Guess This Word? 🌙💡",
       "Moon plus light equals...? Comment before the timer ends! 👇 #emojiquiz #wordpuzzle #shorts",
       rebusP("EASY", "🌙", "💡", "MOONLIGHT", "Moon", "light"))
single("s05", 0, "RIDDLE TIME", "Riddle time!", "What Must Be Broken Before You Use It? 🥚",
       "A classic riddle that tricks most people. What's your answer? 👇 #riddles #riddle #iqtest #shorts",
       textP("EASY", "Riddle", ["What has to be broken", "before you can use it?"], ["Answer:", Q], "AN EGG",
             ["You break an egg", "before you can cook it"], "What has to be broken before you can use it?",
             "An egg! You have to break it before you can use it."))
single("s06", 2, "RIDDLE TIME", "Riddle time!", "What Gets Wetter The More It Dries? 🤔",
       "Most people overthink this riddle. Can you solve it? 👇 #riddles #brainteaser #iqtest #shorts",
       textP("EASY", "Riddle", ["What gets wetter", "the more it dries?"], ["Answer:", Q], "A TOWEL",
             ["It dries you,", "so it gets wet!"], "What gets wetter the more it dries?",
             "A towel! The more it dries you, the wetter it gets."))
single("s07", 1, "95% GET THIS WRONG", "Ninety five percent get this wrong.", "95% Get This Plane Riddle Wrong ✈️",
       "A plane crashes on the border. Where do they bury the survivors? 👇 #riddles #trickquestion #shorts",
       textP("MEDIUM", "Read carefully...", ["A plane crashes exactly on the", "border of the USA and Canada.",
             "Where do they bury the survivors?"], ["Answer:", Q], "NOWHERE", ["You don't bury survivors!"],
             "A plane crashes exactly on the border of the USA and Canada. Where do they bury the survivors?",
             "Nowhere! You don't bury survivors."))
single("s08", 3, "MOST PEOPLE SAY 2", "Most people say two.", "Most People Say 2... It's Wrong 🚢",
       "How many animals of each kind did Moses take on the ark? 👇 #trickquestion #riddles #iqtest #shorts",
       textP("MEDIUM", "Trick question", ["How many animals of each kind", "did Moses take on the ark?"], ["Answer:", Q],
             "ZERO", ["It was Noah,", "not Moses!"], "How many animals of each kind did Moses take on the ark?",
             "Zero! It was Noah who built the ark, not Moses."))
single("s09", 4, "IT'S NOT 25!", "It's not twenty five!", "30 ÷ ½ + 10 = ? It's Not 25! 🤯",
       "Dividing by a half is NOT the same as halving. Your answer? 👇 #math #mathtrick #iqtest #shorts",
       dict(level="HARD", sub="Solve it carefully", rows=[["30 ÷ ½ + 10 =", Q]], row_size=120, row_gap=240,
            answer="70", explain=["÷ ½ means × 2", "60 + 10 = 70"],
            say_q="Solve it carefully. Thirty divided by one half, plus ten.",
            say_a="Seventy! Dividing by a half means multiplying by two. Sixty plus ten."))
single("s10", 5, "GENIUS SEQUENCE", "Only geniuses see this pattern.", "Only Geniuses See This Pattern 🔢",
       "2, 4, 12, 48, 240... what comes next? Comment fast! 👇 #iqtest #numberpuzzle #genius #shorts",
       seqP("HARD", [2, 4, 12, 48, 240], 1440, ["×2, ×3, ×4, ×5, ×6", "240 × 6 = 1440"],
            "Multiply by two, then three, four, five, and six."))
single("s11", 0, "FIND THE ODD ONE", "Find the odd one in eight seconds.", "Find The Odd One In 8 Seconds 🐙",
       "Octopus or squid? Only sharp eyes can spot it in time 👀 👇 #findtheodd #eyetest #puzzle #shorts",
       oddP("EASY", "🐙", "🦑", (4, 4), "Find the odd one"))
single("s12", 2, "SHARP EYES TEST", "Only sharp eyes can find it.", "Sharp Eyes Test: Find The Odd Fruit 🍇",
       "Grapes or blueberries? Find the odd one before the timer ends! 👇 #findtheodd #eyetest #shorts",
       oddP("EASY", "🍇", "🫐", (1, 2), "Find the odd fruit"))
single("s13", 1, "ONLY 1% SOLVE THIS", "Only one percent solve this.", "Only 1% Solve This Ocean Puzzle 🦀",
       "Crab, shell and jellyfish math. Can you crack it? 👇 #emojiquiz #mathpuzzle #iqtest #shorts",
       eqP("HARD", {"🦀": ("crab", 8), "🐚": ("shell", 5), "🪼": ("jellyfish", 3)},
           ["🦀 + 🦀", "🦀 * 🐚", "🐚 - 🪼", "🪼 + 🦀 * 🐚 - 🦀"]))
single("s14", 3, "MOST SAY 1ST PLACE", "Most people say first place.", "You Pass 2nd Place. What Place Are You? 🏃",
       "A simple race question that tricks almost everyone. Answer? 👇 #trickquestion #riddles #shorts",
       textP("EASY", "Think fast", ["You're running a race and", "pass the person in 2nd place."], ["Your place:", Q],
             "2ND", ["You took their place,", "not first place!"],
             "You're running a race and you pass the person in second place. What place are you in now?",
             "Second place! You took their spot, not first place."))
single("s15", 4, "HEAVIER?", "Which is heavier?", "1 kg Feathers vs 1 kg Iron: Which Is Heavier? 🪶",
       "Feathers or iron? Most people answer too fast! 👇 #trickquestion #riddles #science #iqtest #shorts",
       textP("EASY", "Which is heavier?", ["1 kg of feathers", "or", "1 kg of iron?"], ["Heavier:", Q], "SAME",
             ["Both weigh 1 kg!"], "Which is heavier: one kilogram of feathers, or one kilogram of iron?",
             "They weigh the same! Both are one kilogram."))
single("s16", 5, "WHICH LETTER IS NEXT?", "Ninety percent can't find the next letter.", "90% Can't Find The Next Letter 🔠",
       "J, F, M, A, M, J, J... what comes next? Hint: think big! 👇 #iqtest #letterpuzzle #riddles #shorts",
       dict(level="HARD", sub="Which letter comes next?", rows=[["J,", "F,", "M,", "A,"], ["M,", "J,", "J,", Q]],
            row_size=125, row_gap=205, row_word_gap=34, answer="A", explain=["Months of the year!", "...June, July, August"],
            say_q="Which letter comes next?", say_a="A! These are the months of the year. June, July, August."))
single("s17", 0, "GENIUS ONLY", "Genius level only.", "Genius Level Pattern: 1, 4, 27, 256, ? 🧠",
       "This pattern grows insanely fast. Can you find the rule? 👇 #iqtest #genius #numberpuzzle #shorts",
       seqP("HARD", [1, 4, 27, 256], 3125, ["1¹, 2², 3³, 4⁴, 5⁵", "5×5×5×5×5 = 3125"],
            "Each number is raised to its own power. Five to the power of five."))
single("s18", 2, "BALANCE THE SCALE", "Balance the scale.", "How Many Fish Balance A Shark? 🦈",
       "Fish, octopus and shark on a scale. How many fish? 👇 #mathpuzzle #emojiquiz #logic #iqtest #shorts",
       balanceP("MEDIUM", [["🐟", "🐟", "🐟", "=", "🐙"], ["🐙", "🐙", "=", "🦈"]], "🦈", "🐟", "6 FISH",
                [["🐙", "= 3", "🐟"], ["🦈", "= 2 × 3 = 6", "🐟"]],
                "Six fish. One octopus is three fish, and a shark is two octopuses."))
single("s19", 1, "MOST SAY 1", "Most people say one.", "3 Apples, Take Away 2. How Many Do You Have? 🍎",
       "Most people say 1. Read the question again! 👇 #trickquestion #riddles #math #iqtest #puzzle #shorts",
       textP("EASY", "Read carefully...", ["There are 3 apples.", "You take away 2."], ["You have:", Q], "2",
             ["You took 2,", "so YOU have 2!"], "There are three apples and you take away two. How many apples do you have?",
             "Two! You took two apples, so you have two."))
single("s20", 3, "TRICK QUESTION", "Trick question.", "How Many Times Can You Subtract 10 From 100? 🤔",
       "Ten times? Think again! Comment your answer below 👇 #trickquestion #riddles #math #iqtest #shorts",
       textP("MEDIUM", "Trick question", ["How many times can you", "subtract 10 from 100?"], ["Answer:", Q], "ONCE",
             ["After that, it's", "subtracting from 90!"], "How many times can you subtract ten from one hundred?",
             "Only once! After that, you're subtracting from ninety."))

ORDER = ["t1", "s01", "s05", "t2", "s09", "s11", "t3", "s02", "s07", "s13", "t4", "s14", "s03", "t5",
         "s15", "s10", "t6", "s06", "s12", "s16", "t7", "s08", "s18", "s04", "t8", "s17", "s19", "s20"]
assert sorted(ORDER) == sorted(V), set(V) ^ set(ORDER)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    ids = sys.argv[2:] or ORDER
    os.makedirs(out, exist_ok=True)
    checks = {}
    for vid in ids:
        idx = ORDER.index(vid) + 1
        wd = os.path.join(out, ".tmp_" + vid); os.makedirs(wd, exist_ok=True)
        d, rev = build(V[vid], os.path.join(out, f"{idx:02d}_{vid}.mp4"), wd)
        os.remove(os.path.join(wd, "a.wav")); os.rmdir(wd)
        checks[vid] = rev
        print(f"done {vid} {d:.1f}s", flush=True)
        json.dump(checks, open(os.path.join(out, ".reveal_times.json"), "w"))
