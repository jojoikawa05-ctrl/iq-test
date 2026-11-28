#!/usr/bin/env python3
"""Channel avatar (800x800) and banner (2560x1440, text inside 1546x423 safe area)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from make_shorts import text_sprite, emoji_img, FONT_BLACK, FONT_BOLD, YELLOW, WHITE, paste_center, fit

NAME = os.environ.get("CHANNEL_NAME", "BRAIN BLITZ")
TAGLINE = "A NEW IQ TEST EVERY DAY"
os.makedirs("branding", exist_ok=True)

def grad(w, h, top=(40, 20, 90), bot=(10, 5, 35)):
    y = np.linspace(0, 1, h)[:, None, None]
    g = np.repeat(np.array(top) * (1 - y) + np.array(bot) * y, w, axis=1).astype(np.uint8)
    im = Image.fromarray(g, "RGB").convert("RGBA"); d = ImageDraw.Draw(im)
    for x in range(0, w, 90): d.line((x, 0, x, h), fill=(255, 255, 255, 12))
    for yy in range(0, h, 90): d.line((0, yy, w, yy), fill=(255, 255, 255, 12))
    return im

def glow(im, cx, cy, r, col=(255, 214, 10, 90)):
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(r / 2.5)))

# avatar (shown as a circle: keep everything inside the circle)
a = grad(800, 800); glow(a, 400, 330, 230)
paste_center(a, emoji_img("🧠", 320), 400, 330)
paste_center(a, emoji_img("⚡", 140), 580, 200)
paste_center(a, fit(text_sprite(NAME, FONT_BLACK, 96, fill=YELLOW, stroke=12), 540), 400, 585)
a.convert("RGB").save("branding/avatar_800.png")

# banner
b = grad(2560, 1440, (50, 22, 110), (12, 6, 40)); cx, cy = 1280, 720
glow(b, cx, cy, 520, (255, 214, 10, 55))
rng = np.random.default_rng(3)
for e in ["🍎", "🧩", "🔢", "❓", "🧠", "⏱️", "🍌", "💡", "🐱", "➗"]:
    for _ in range(2):
        x, y = rng.uniform(80, 2480), rng.uniform(80, 1360)
        if abs(x - cx) < 850 and abs(y - cy) < 260:
            continue
        sp = emoji_img(e, int(rng.uniform(90, 150))).rotate(rng.uniform(-20, 20), expand=True)
        sp.putalpha(sp.getchannel("A").point(lambda v: int(v * 0.55)))
        paste_center(b, sp, x, y)
title = text_sprite(NAME, FONT_BLACK, 170, fill=YELLOW, stroke=16)
brain = emoji_img("🧠", 190)
total = brain.width + 40 + title.width
x0 = cx - total / 2
paste_center(b, brain, x0 + brain.width / 2, cy - 30)
paste_center(b, title, x0 + brain.width + 40 + title.width / 2, cy - 60)
paste_center(b, text_sprite(TAGLINE, FONT_BOLD, 64, fill=WHITE, stroke=8), x0 + brain.width + 40 + title.width / 2, cy + 95)
b.convert("RGB").save("branding/banner_2560x1440.png")
print("saved branding/avatar_800.png, branding/banner_2560x1440.png")
