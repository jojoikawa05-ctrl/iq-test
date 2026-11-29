"""Episode content for Professor Octo shorts (2 puzzles each) + upload texts."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shorts"))
from batch3 import eqP, seqP, gridP, chainP, rebusP, textP

def ep(hook, intro, p1, q1, a1, p2, q2, a2, title, desc, comment):
    return dict(hook=hook, intro=intro, p1=p1, q1=q1, a1=a1, p2=p2, q2=q2, a2=a2, title=title, desc=desc, comment=comment)

EPISODES = {
 "01": ep("ONLY 2% SOLVE BOTH", "Greetings! I'm Professor Octo. Only two percent of humans solve both. Ready?",
   eqP("MEDIUM", {"🐟": ("fish", 6), "🐙": ("octopus", 9), "🦀": ("crab", 4)}, ["🐟 + 🐟", "🐟 + 🐙", "🐙 - 🦀", "🦀 + 🐟 * 🐙"]),
   "Level one. Solve the ocean equation!", "Fifty eight! Multiply first, then add. Elementary!",
   seqP("HARD", [2, 5, 10, 17, 26], 37, ["n² + 1", "6 × 6 + 1 = 37"], ""), "Level two. What number comes next?",
   "Thirty seven! Square it, plus one.",
   "Only 2% Solve Both 🐙🧠", "Professor Octo's IQ test: emoji math + a genius pattern. Score? 👇 #iqtest #puzzle #shorts",
   "What was your score, 0/2, 1/2 or 2/2? 🐙 Professor Octo is watching 👀"),
 "02": ep("GENIUS TEST: 2 LEVELS", "Ahoy, humans! Professor Octo here. Let's test your brain!",
   rebusP("EASY", "🧈", "🪰", "BUTTERFLY", "Butter", "fly"), "Level one. Guess the word!", "Butterfly! Butter plus fly. Too easy!",
   gridP("HARD", [[3, 4, 25], [5, 12, 169], [6, 8, "?"]], 100, ["a² + b²", "36 + 64 = 100"], ""),
   "Level two. Find the missing number!", "One hundred! Square both numbers and add them.",
   "Can You Beat Professor Octo? 🐙", "A word puzzle and a genius number grid. How many did you get? 👇 #iqtest #riddles #shorts",
   "Be honest: did you get the grid? 🐙 Comment your score!"),
 "03": ep("90% FAIL LEVEL 2", "Hello again! Ninety percent of humans fail level two. Will you?",
   seqP("MEDIUM", [3, 5, 9, 17, 33], 65, ["×2 − 1", "33 × 2 − 1 = 65"], ""), "Level one. What comes next?",
   "Sixty five! Double it, then minus one.",
   textP("HARD", "Riddle", ["The more you take,", "the more you leave behind.", "What am I?"], ["Answer:", ("?", (255, 72, 88))],
         "FOOTSTEPS", ["Every step you take", "leaves one behind"], "", ""),
   "Level two. A riddle. The more you take, the more you leave behind. What am I?",
   "Footsteps! Every step you take leaves one behind.",
   "90% Fail Level 2 🐙 Riddle Test", "A number pattern and a classic riddle from Professor Octo. Score? 👇 #riddles #iqtest #shorts",
   "Did the riddle trick you? 🐙 Tell me in the comments!"),
 "04": ep("ONLY 1% GET 2/2", "Greetings, brains! Only one percent get both right. Let's see!",
   eqP("MEDIUM", {"🐳": ("whale", 15), "🐬": ("dolphin", 8), "🦈": ("shark", 4)}, ["🐳 + 🐳 + 🐳", "🐳 - 🐬", "🐬 + 🦈", "🦈 * 🐬 - 🐳"]),
   "Level one. Solve the sea creature equation!", "Seventeen! Four times eight, minus fifteen.",
   seqP("HARD", [1, 4, 27, 256], 3125, ["1¹, 2², 3³, 4⁴, 5⁵", "5×5×5×5×5 = 3125"], ""), "Level two. Genius pattern. What's next?",
   "Three thousand one hundred twenty five! Each number to its own power.",
   "Only 1% Get 2/2 🐳🧠", "Whale math and an insane power pattern. Can you beat Professor Octo? 👇 #iqtest #math #shorts",
   "Did anyone get 3125? 🐙 Genius check in the comments!"),
 "05": ep("TEST YOUR BRAIN", "Professor Octo, reporting for brain duty! Two puzzles. Go!",
   rebusP("EASY", "🌧️", "🎀", "RAINBOW", "Rain", "bow"), "Level one. Guess the word!", "Rainbow! Rain plus bow.",
   chainP("HARD", 10, [("×", 2), ("−", 4), ("÷", 4), ("+", 7)]), "Level two. Mental math chain. No calculator!",
   "Eleven! Twenty, sixteen, four, eleven.",
   "Test Your Brain With Professor Octo 🐙", "A word puzzle and a mental math chain. How fast were you? 👇 #brainteaser #iqtest #shorts",
   "Did you do the chain in your head? 🐙 Be honest!"),
}
