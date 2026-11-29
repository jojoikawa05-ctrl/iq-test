#!/usr/bin/env python3
"""IQuarium Short hosted by the Vyro mascot (1080x1920): intro, 2 puzzles with timer, reactions, outro."""
import math, os, re, sys
import numpy as np
import skia
from PIL import Image
from scene_common import (W, H, FPS, room_picture, room_live, finish, encoder, Spring, smooth, back_out, clamp)
from rig import paint, col, text, image_from_pil
import make_multi
from make_shorts import synth_audio, write_wav, SR, row_sprite, text_sprite, fit, FONT_BLACK, FONT_BOLD, YELLOW, GREEN, RED, WHITE
import rig5 as R
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "shorts"))
from batch3 import eqP, seqP

OUT = sys.argv[1] if len(sys.argv) > 1 else "vyro_ep.mp4"
TIMER = 6
P1 = eqP("MEDIUM", {"🐟": ("fish", 6), "🐙": ("octopus", 9), "🦀": ("crab", 4)}, ["🐟 + 🐟", "🐟 + 🐙", "🐙 - 🦀", "🦀 + 🐟 * 🐙"])
P2 = seqP("HARD", [2, 5, 10, 17, 26], 37, ["n² + 1", "6 × 6 + 1 = 37"], "Square numbers plus one.")
make_multi.VOICE = "am_puck"

# ---------------------------------------------------------------- timeline
segs = []; t = 0.4
def line(kind, txt, gap=0.3, **kw):
    global t
    a = make_multi.tts(txt); s = dict(kind=kind, txt=txt, a=a, t0=t, t1=t + len(a) / SR, **kw)
    segs.append(s); t = s["t1"] + gap; return s
intro = line("intro", "Hey! I'm Vyro. Only two percent solve both of these. Ready?", 0.4)
q1 = line("q", "Level one. Solve the ocean equation!", 0.2, p=P1, n=1)
tm1 = (t, t + TIMER); t += TIMER + 0.2
a1 = line("a", "Fifty eight! Multiply first, then add.", 0.6, p=P1)
q2 = line("q", "Level two. What number comes next?", 0.2, p=P2, n=2)
tm2 = (t, t + TIMER); t += TIMER + 0.2
a2 = line("a", "Thirty seven! Square it, plus one.", 0.6, p=P2)
outro = line("outro", "How many did you get? Comment your score, and follow IQuarium!", 0.6)
DUR = t + 0.3
voice = np.zeros(int(DUR * SR) + SR)
for s in segs:
    i0 = int(s["t0"] * SR); voice[i0:i0 + len(s["a"])] += s["a"]
voice = voice[: int(DUR * SR)]
hop = SR // FPS; nfr = len(voice) // hop
envA = np.clip(np.sqrt(np.mean(voice[: nfr * hop].reshape(nfr, hop) ** 2, axis=1)) * 7, 0, 1)
env = lambda x: float(envA[min(nfr - 1, max(0, int(x * FPS)))])
WORDS = []
for s in segs:
    ws = s["txt"].split(); tot = sum(len(w) + 1 for w in ws); x = s["t0"]
    for w in ws:
        d = (s["t1"] - s["t0"]) * (len(w) + 1) / tot
        v = re.findall(r"[aeiouy]", w.lower())
        WORDS.append((x, x + d, w, {"o": "O", "u": "O", "e": "E", "i": "E", "y": "E"}.get(v[0] if v else "a", "A"))); x += d
def vis(x):
    return next((v for a, b, _, v in WORDS if a <= x < b), None)

ev = [("pop", q1["t0"]), ("pop", q2["t0"]), ("whoosh", a1["t0"] - 0.15), ("ding", a1["t0"]), ("whoosh", a2["t0"] - 0.15), ("ding", a2["t0"]),
      ("whoosh", q2["t0"] - 0.2), ("pop", outro["t0"])]
for (s0, s1) in (tm1, tm2):
    for k in range(TIMER):
        ev.append(("tick_hi" if TIMER - k <= 3 else "tick", s0 + k))
wav = OUT + ".wav"
write_wav(wav, synth_audio(DUR, ev, 11, voice=voice, music_vol=0.4))

# ---------------------------------------------------------------- puzzle sprites
def panel_img(p):
    rows = [row_sprite(r, 88, gap=p.get("row_word_gap", 16)) for r in p["rows"]]
    gap = 128 if len(rows) > 2 else 170
    w = 940; h = len(rows) * gap + 80
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    from PIL import ImageDraw
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), 40, fill=(255, 255, 255, 40), outline=(255, 255, 255, 110), width=4)
    for i, r in enumerate(rows):
        r = fit(r, 880); im.alpha_composite(r, ((w - r.width) // 2, 40 + i * gap + (gap - r.height) // 2))
    return image_from_pil(im)
PANEL = {1: panel_img(P1), 2: panel_img(P2)}
ANS = {1: image_from_pil(text_sprite(P1["answer"], FONT_BLACK, 130, fill=GREEN, stroke=12)),
       2: image_from_pil(text_sprite(P2["answer"], FONT_BLACK, 130, fill=GREEN, stroke=12))}
SUB = {1: image_from_pil(fit(text_sprite("LEVEL 1  •  MEDIUM", FONT_BLACK, 58, fill=YELLOW, stroke=9))),
       2: image_from_pil(fit(text_sprite("LEVEL 2  •  HARD", FONT_BLACK, 58, fill=RED, stroke=9)))}
EXPL = {k: [image_from_pil(fit(row_sprite(l, 62, gap=10, path=FONT_BOLD, stroke=8) if isinstance(l, list) else text_sprite(l, FONT_BOLD, 62, stroke=8), 640))
            for l in p["explain"]] for k, p in ((1, P1), (2, P2))}
TITLE = image_from_pil(fit(text_sprite("ONLY 2% SOLVE BOTH", FONT_BLACK, 84, fill=YELLOW, stroke=11)))
samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
def blit(c, img, x, y, s=1.0, a=1.0):
    if s <= 0.01 or a <= 0.01:
        return
    c.save(); c.translate(x, y); c.scale(s, s); pp = skia.Paint(AntiAlias=True); pp.setAlphaf(min(1, a))
    c.drawImage(img, -img.width() / 2, -img.height() / 2, samp, pp); c.restore()

# ---------------------------------------------------------------- acting
REST = dict(sL=6, eL=0, wL=0, hL="relax", sR=6, eR=0, wR=0, hR="relax", eyes="neutral", tilt=0, look=(0, 0))
BEATS = [
    (0.0, dict(sR=150, eR=25, hR="wave", eyes="happy", tilt=4)),
    (intro["t0"] + 1.4, dict(sR=6, eR=0, hR="relax", eyes="neutral", tilt=0)),
    (intro["t0"] + 2.0, dict(sR=40, eR=125, hR="peace", tilt=3)),
    (intro["t1"] - 0.5, dict(sR=6, eR=0, hR="relax", sL=30, eL=125, hL="open", eyes="neutral", tilt=-3)),
    (q1["t0"], dict(sL=6, eL=0, hL="relax", sR=40, eR=125, hR="one", tilt=2)),
    (tm1[0], dict(sL=28, eL=-100, hL="fist", sR=28, eR=-100, hR="fist", eyes="squint", tilt=-6, look=(-6, -4))),
    (a1["t0"] - 0.1, dict(sL=6, eL=0, hL="relax", sR=40, eR=110, hR="thumb", eyes="happy", tilt=4, look=(0, 0))),
    (a1["t1"], dict(sR=6, eR=0, hR="relax", eyes="neutral", tilt=0)),
    (q2["t0"], dict(sR=40, eR=125, hR="peace", tilt=-2)),
    (tm2[0], dict(sL=28, eL=-100, hL="fist", sR=28, eR=-100, hR="fist", eyes="tired", tilt=6, look=(6, -4))),
    (a2["t0"] - 0.1, dict(sL=25, eL=135, hL="open", sR=25, eR=135, hR="open", eyes="surprised", tilt=-3, look=(0, 0))),
    (a2["t0"] + 1.0, dict(sL=6, eL=0, hL="relax", sR=40, eR=110, hR="thumb", eyes="happy", tilt=3)),
    (outro["t0"], dict(sR=150, eR=25, hR="wave", eyes="neutral", tilt=2)),
    (outro["t1"] - 1.2, dict(sR=155, eR=15, hR="fist", eyes="happy")),
]
def pose_at(x):
    p = dict(REST)
    for t0, d in BEATS:
        if x >= t0:
            p.update(d)
    return p
ANG = ("sL", "eL", "wL", "sR", "eR", "wR")
SP = {k: Spring(REST[k], 45, 0.72) for k in ANG}
tilt_s, hop_s = Spring(0, 40, 0.78), Spring(0, 120, 0.55)
blinks = [2.2, 7.5, 12.8, 18.4, 24.0, 29.5]

pic = room_picture()
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
FLOOR, S, HX = 1900, 0.82, 790
for fi in range(int(DUR * FPS)):
    x = fi / FPS
    p = pose_at(x)
    st = {k: SP[k].update(p[k]) for k in ANG}
    for k in ("hL", "hR", "eyes", "look"):
        st[k] = p[k]
    e = env(x)
    st["tilt"] = tilt_s.update(p["tilt"] + 16 * (e - env(x - 0.14)) + 0.8 * math.sin(x * 0.7))
    st["lean"] = 0.5 * math.sin(x * 0.9)
    st["breath"] = math.sin(x * 2.1)
    v = vis(x)
    if v and e > 0.06:
        st["mouth"] = {"O": "O", "E": "E"}.get(v, "A" if e > 0.45 else "mid")
    elif v:
        st["mouth"] = "closed"
    else:
        st["mouth"] = {"happy": "smile_open", "surprised": "O", "squint": "closed", "tired": "frown"}.get(p["eyes"], "smile")
    st["blink"] = any(b <= x < b + 0.12 for b in blinks) and p["eyes"] in ("neutral", "squint", "tired")
    hop = 0.0
    for s in (a1, a2):
        if s["t0"] <= x < s["t0"] + 0.5:
            hop = -26 * math.sin((x - s["t0"]) / 0.5 * math.pi)
    hy = hop_s.update(hop)

    c = surf.getCanvas(); c.clear(skia.ColorBLACK)
    c.save(); c.translate(W / 2, H / 2); c.scale(1.08, 1.08); c.translate(-W / 2, -H / 2 - 40)
    c.drawPicture(pic); room_live(c, x); c.restore()
    c.drawRect(skia.Rect(0, 0, W, H), paint(col(10, 12, 40, 70)))
    # ---- overlay: title / puzzle / timer / answer
    cur = next((s for s in reversed(segs) if x >= s["t0"] - 0.05), segs[0])
    if cur["kind"] == "intro" or x < q1["t0"]:
        blit(c, TITLE, W / 2, 430, back_out((x - 0.2) / 0.4))
        blit(c, PANEL[1], W / 2, 820, 0.55 * back_out((x - 0.6) / 0.4), 0.35)
    elif cur["kind"] != "outro":
        n = cur["p"] is P2 and 2 or 1
        qs = q1 if n == 1 else q2; tm = tm1 if n == 1 else tm2; an = a1 if n == 1 else a2
        k = back_out((x - qs["t0"]) / 0.4)
        blit(c, SUB[n], W / 2, 190, k)
        shift = -130 * smooth((x - an["t0"]) / 0.4)
        blit(c, PANEL[n], W / 2, 560 + shift, k)
        if tm[0] <= x < tm[1]:
            el = x - tm[0]; left = TIMER - int(el)
            cx, cy, r = 940, 330, 78
            c.drawCircle(cx, cy, r, paint(col(0, 0, 0, 120)))
            c.drawArc(skia.Rect(cx - r, cy - r, cx + r, cy + r), -90, 360 * (1 - el / TIMER), False,
                      paint(col(255, 214, 10) if left > 3 else col(255, 72, 88), 14))
            text(c, str(left), cx, cy + 30, 86, col(255, 255, 255) if left > 3 else col(255, 90, 100), stroke=8)
            text(c, "COMMENT YOUR ANSWER!", W / 2 - 120, 1010, 50, col(90, 220, 255), stroke=9)
        if x >= an["t0"]:
            ka = back_out((x - an["t0"]) / 0.4)
            blit(c, ANS[n], W / 2 - 150, 900, ka)
            for i, ex in enumerate(EXPL[n]):
                blit(c, ex, W / 2 - 150, 1040 + i * 80, 1, smooth((x - an["t0"] - 0.6 - i * 0.5) / 0.3))
    else:
        k = x - outro["t0"]
        text(c, "HOW MANY DID", W / 2 - 140, 560, 84, col(255, 214, 10), stroke=11, alpha=min(1, k * 3))
        text(c, "YOU GET RIGHT?", W / 2 - 140, 660, 84, col(255, 214, 10), stroke=11, alpha=min(1, k * 3))
        for j, sc in enumerate(("0/2", "1/2", "2/2")):
            text(c, sc, 170 + j * 230, 800, 80, [col(255, 72, 88), col(255, 214, 10), col(46, 230, 120)][j], stroke=10,
                 alpha=clamp((k - 0.4 - j * 0.15) * 4, 0, 1))
    # ---- Vyro
    c.drawOval(skia.Rect(HX - 140, FLOOR - 16, HX + 140, FLOOR + 16), paint(col(20, 10, 20, 90)))
    c.save(); c.translate(HX, FLOOR + hy); c.scale(S, S * (1 + 0.003 * st["breath"])); c.translate(-R.CX, -1164)
    R.draw(c, st); c.restore()
    arr = finish(surf.makeImageSnapshot().toarray())
    # speech captions (after the finish, crisp), left side next to Vyro
    cap = skia.Surface.MakeRaster(info); cc = cap.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    for s in segs:
        if s["t0"] <= x < s["t1"] + 0.15:
            ws = [w for a, b, w, _ in WORDS if s["t0"] - 0.01 <= a < s["t1"]]
            ts = [a for a, b, w, _ in WORDS if s["t0"] - 0.01 <= a < s["t1"]]
            i = max(0, sum(1 for a in ts if a <= x) - 1) // 2 * 2
            text(cc, " ".join(ws[i:i + 2]).upper(), 330, 1500, 70, col(255, 226, 26), stroke=15)
            break
    ca = cap.makeImageSnapshot().toarray().astype(np.float32)
    al = ca[..., 3:4] / 255.0
    arr = (arr * (1 - al) + ca[..., :3]).clip(0, 255).astype(np.uint8)
    proc.stdin.write(arr.tobytes())
proc.stdin.close(); proc.wait(); os.remove(wav)
print("done", round(DUR, 1))
