"""Avatar (800x800) + banner (2560x1440) for the 3 new channels."""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shorts"))
from make_shorts import text_sprite, emoji_img, FONT_BLACK, FONT_BOLD, paste_center, fit

CH = {
 "ai_money": dict(name="PROMPTONAIRE", tag="REAL WAYS PEOPLE MAKE MONEY WITH AI", icon="🤖", icon2="💸",
                  top=(8, 20, 40), bot=(10, 60, 50), acc=(60, 255, 150)),
 "auto": dict(name="GARAGE CHRONICLES", tag="THE STORIES BEHIND LEGENDARY CARS", icon="🏎️", icon2="🔥",
              top=(30, 10, 12), bot=(8, 8, 10), acc=(255, 70, 50)),
 "stories": dict(name="WHATIFOLOGY", tag="ANIMATED WHAT-IF STORIES & STRANGE HISTORY", icon="📜", icon2="✨",
                 top=(40, 20, 70), bot=(12, 8, 30), acc=(255, 200, 70)),
}

def bg(w, h, top, bot, acc, seed):
    y = np.linspace(0, 1, h)[:, None, None]
    g = np.repeat(np.array(top) * (1 - y) + np.array(bot) * y, w, axis=1).astype(np.uint8)
    im = Image.fromarray(g, "RGB").convert("RGBA")
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(glow)
    d.ellipse((w * 0.25, h * 0.15, w * 0.75, h * 0.85), fill=acc + (60,))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(w / 10)))
    d = ImageDraw.Draw(im); rng = np.random.default_rng(seed)
    for _ in range(int(w * h / 9000)):
        x, yy = rng.uniform(0, w), rng.uniform(0, h); r = rng.uniform(1, 3)
        d.ellipse((x - r, yy - r, x + r, yy + r), fill=(255, 255, 255, int(rng.uniform(30, 110))))
    return im

for i, (key, c) in enumerate(CH.items()):
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), key); os.makedirs(out, exist_ok=True)
    a = bg(800, 800, c["top"], c["bot"], c["acc"], i)
    paste_center(a, emoji_img(c["icon"], 330), 400, 330)
    paste_center(a, emoji_img(c["icon2"], 130), 590, 190)
    paste_center(a, fit(text_sprite(c["name"], FONT_BLACK, 96, fill=c["acc"], stroke=12), 700), 400, 640)
    a.convert("RGB").save(os.path.join(out, "avatar_800.png"))
    b = bg(2560, 1440, c["top"], c["bot"], c["acc"], i + 10)
    title = text_sprite(c["name"], FONT_BLACK, 170, fill=c["acc"], stroke=16)
    ic = emoji_img(c["icon"], 220)
    tot = ic.width + 50 + title.width; x0 = 1280 - tot / 2
    paste_center(b, ic, x0 + ic.width / 2, 700)
    paste_center(b, title, x0 + ic.width + 50 + title.width / 2, 660)
    paste_center(b, fit(text_sprite(c["tag"], FONT_BOLD, 60, stroke=8), title.width), x0 + ic.width + 50 + title.width / 2, 800)
    b.convert("RGB").save(os.path.join(out, "banner_2560x1440.png"))
    print(key)
