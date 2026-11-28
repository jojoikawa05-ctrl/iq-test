#!/usr/bin/env python3
"""IQuarium channel avatar (800x800) and banner (2560x1440, text inside the 1546x423 safe area)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from make_shorts import text_sprite, emoji_img, FONT_BLACK, FONT_BOLD, paste_center, fit

YEL = (255, 214, 10)
AQUA = (90, 230, 255)
WHITE = (255, 255, 255)
TAGLINE = "A NEW IQ TEST EVERY DAY"
os.makedirs("branding", exist_ok=True)
rng = np.random.default_rng(7)

def ocean(w, h):
    y = np.linspace(0, 1, h)[:, None, None]
    top, bot = np.array((0, 120, 170)), np.array((5, 15, 55))
    g = np.repeat(top * (1 - y) + bot * y, w, axis=1).astype(np.uint8)
    im = Image.fromarray(g, "RGB").convert("RGBA")
    # light rays from the surface
    rays = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(rays)
    for _ in range(7):
        x = rng.uniform(0, w); sp = rng.uniform(0.15, 0.35) * w
        d.polygon([(x, 0), (x + w * 0.05, 0), (x + sp, h), (x + sp - w * 0.12, h)], fill=(255, 255, 255, 18))
    im.alpha_composite(rays.filter(ImageFilter.GaussianBlur(w / 80)))
    return im

def bubbles(im, n, rmin, rmax, avoid=None):
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = rng.uniform(0, im.width), rng.uniform(0, im.height)
        if avoid and avoid[0] < x < avoid[2] and avoid[1] < y < avoid[3]:
            continue
        r = rng.uniform(rmin, rmax)
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, 110), width=max(2, int(r / 6)))
        d.ellipse((x - r * 0.45, y - r * 0.55, x - r * 0.1, y - r * 0.2), fill=(255, 255, 255, 150))

def glow(im, cx, cy, r, col):
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(r / 2.5)))

def logo(size, stroke):
    """'IQ' in yellow + 'uarium' in aqua."""
    a = text_sprite("IQ", FONT_BLACK, size, fill=YEL, stroke=stroke)
    b = text_sprite("uarium", FONT_BLACK, size, fill=AQUA, stroke=stroke)
    im = Image.new("RGBA", (a.width + b.width - stroke * 2, max(a.height, b.height)), (0, 0, 0, 0))
    im.alpha_composite(a, (0, im.height - a.height))
    im.alpha_composite(b, (a.width - stroke * 2, im.height - b.height))
    return im

def fishbowl(d_size):
    """Round glass bowl with water and a brain inside."""
    s = d_size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, s - 1, s - 1), fill=(120, 220, 255, 45), outline=(220, 250, 255, 230), width=s // 40)
    water = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(water).ellipse((s * 0.03, s * 0.03, s * 0.97, s * 0.97), fill=(30, 170, 230, 150))
    mask = Image.new("L", (s, s), 0); ImageDraw.Draw(mask).rectangle((0, s * 0.28, s, s), fill=255)
    water.putalpha(Image.composite(water.getchannel("A"), Image.new("L", (s, s), 0), mask))
    im.alpha_composite(water)
    d = ImageDraw.Draw(im)
    d.arc((s * 0.08, s * 0.08, s * 0.92, s * 0.92), 200, 250, fill=(255, 255, 255, 200), width=s // 30)  # shine
    d.line((s * 0.1, s * 0.28, s * 0.9, s * 0.28), fill=(220, 250, 255, 200), width=s // 70)         # water line
    paste_center(im, emoji_img("🧠", int(s * 0.5)), s / 2, s * 0.6)
    paste_center(im, emoji_img("🐠", int(s * 0.2)), s * 0.78, s * 0.82)
    for (bx, by, br) in ((0.3, 0.38, 0.035), (0.36, 0.3, 0.025), (0.7, 0.42, 0.03)):
        x, y, r = bx * s, by * s, br * s
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, 220), width=max(2, s // 150))
    return im

# ---------------- avatar (YouTube shows it as a circle)
a = ocean(800, 800)
bubbles(a, 25, 6, 18, avoid=(120, 60, 680, 640))
glow(a, 400, 330, 260, (255, 214, 10, 70))
paste_center(a, fishbowl(460), 400, 320)
paste_center(a, fit(logo(110, 12), 560), 400, 620)
a.convert("RGB").save("branding/avatar_800.png")

# ---------------- banner
b = ocean(2560, 1440); cx, cy = 1280, 720
bubbles(b, 90, 8, 30, avoid=(cx - 820, cy - 240, cx + 820, cy + 240))
glow(b, cx, cy, 560, (255, 214, 10, 45))
for e in ["🐠", "🐟", "🐡", "🐙", "🧩", "❓", "🔢", "💡", "🐠", "🦀", "⏱️", "🐳"]:
    for _ in range(2):
        x, y = rng.uniform(100, 2460), rng.uniform(100, 1340)
        if abs(x - cx) < 880 and abs(y - cy) < 280:
            continue
        sp = emoji_img(e, int(rng.uniform(90, 150))).rotate(rng.uniform(-15, 15), expand=True)
        sp.putalpha(sp.getchannel("A").point(lambda v: int(v * 0.6)))
        paste_center(b, sp, x, y)
bowl = fishbowl(330)
title = logo(190, 16)
tag = text_sprite(TAGLINE, FONT_BOLD, 66, fill=WHITE, stroke=8)
total = bowl.width + 50 + title.width
x0 = cx - total / 2
paste_center(b, bowl, x0 + bowl.width / 2, cy)
tx = x0 + bowl.width + 50 + title.width / 2
paste_center(b, title, tx, cy - 55)
paste_center(b, tag, tx, cy + 100)
b.convert("RGB").save("branding/banner_2560x1440.png")
print("saved branding/avatar_800.png, branding/banner_2560x1440.png")
