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
from fin import Finn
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
intro = line("intro", "Hey! I'm Finn, the smartest fish in IQuarium. Only two percent solve both. Ready?", 0.4)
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

# ---------------------------------------------------------------- acting (fish)
REST = dict(fin=10, wave=0, eyes="neutral", brow=0.0, tilt=0, look=(0, 0), excite=0.0)
BEATS = [
    (0.0, dict(wave=1, eyes="happy", tilt=-4, excite=1)),
    (intro["t0"] + 1.6, dict(wave=0, fin=10, eyes="neutral", brow=0.3, tilt=0, excite=0)),
    (intro["t1"] - 0.6, dict(fin=-70, eyes="wide", brow=1, tilt=-3)),
    (q1["t0"], dict(fin=-100, eyes="neutral", brow=0.4, tilt=2)),
    (tm1[0], dict(fin=-150, eyes="squint", brow=-0.6, tilt=6, look=(0.3, -0.8))),
    (a1["t0"] - 0.1, dict(fin=-60, wave=1, eyes="happy", brow=0.6, tilt=-5, look=(0, 0), excite=1)),
    (a1["t1"], dict(wave=0, fin=10, eyes="neutral", brow=0.2, tilt=0, excite=0)),
    (q2["t0"], dict(fin=-100, eyes="neutral", brow=0.6, tilt=2)),
    (tm2[0], dict(fin=-150, eyes="sad", brow=-0.3, tilt=-6, look=(-0.4, -0.7))),
    (a2["t0"] - 0.1, dict(fin=-80, eyes="wide", brow=1, tilt=-4, look=(0, 0), excite=1)),
    (a2["t0"] + 1.0, dict(fin=-60, wave=1, eyes="happy", brow=0.6, tilt=3)),
    (outro["t0"], dict(wave=1, eyes="neutral", brow=0.3, tilt=0, excite=0.5)),
    (outro["t1"] - 1.2, dict(wave=0, fin=-120, eyes="happy", excite=1)),
]
def pose_at(x):
    p = dict(REST)
    for t0, d in BEATS:
        if x >= t0:
            p.update(d)
    return p
fin_s, tilt_s, hop_s, ex_s = Spring(10, 60, 0.6), Spring(0, 40, 0.75), Spring(0, 120, 0.5), Spring(0, 20, 1.0)
blinks = [2.2, 7.5, 12.8, 18.4, 24.0, 29.5]
finn = Finn()

def underwater():
    rec = skia.PictureRecorder(); c = rec.beginRecording(skia.Rect(0, 0, W, H))
    sh = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)], [col(40, 170, 220), col(10, 60, 130), col(6, 30, 80)])
    pp = skia.Paint(); pp.setShader(sh); c.drawRect(skia.Rect(0, 0, W, H), pp)
    sand = skia.Path(); sand.moveTo(0, 1700); sand.cubicTo(300, 1640, 700, 1760, 1080, 1680); sand.lineTo(1080, 1920); sand.lineTo(0, 1920); sand.close()
    c.drawPath(sand, paint(col(232, 196, 140))); c.drawPath(sand, paint(col(38, 30, 52), 6))
    for x, y, r in ((160, 1760, 28), (420, 1800, 18), (880, 1750, 34), (700, 1840, 20)):
        c.drawOval(skia.Rect(x - r * 1.6, y - r, x + r * 1.6, y + r), paint(col(150, 140, 150))); c.drawOval(skia.Rect(x - r * 1.6, y - r, x + r * 1.6, y + r), paint(col(38, 30, 52), 5))
    return rec.finishRecordingAsPicture()
UW = underwater()
rng = np.random.default_rng(3)
BUB = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(4, 16), rng.uniform(60, 140)) for _ in range(40)]
WEEDS = [(60, 1720, 380, 0.0), (130, 1740, 300, 1.3), (960, 1700, 420, 2.1), (1030, 1720, 300, 0.7), (870, 1730, 260, 3.0)]
def draw_bg(c, x):
    c.drawPicture(UW)
    for i in range(5):                                  # light rays
        rx = 120 + i * 230 + 40 * math.sin(x * 0.3 + i)
        ray = skia.Path(); ray.moveTo(rx, 0); ray.lineTo(rx + 90, 0); ray.lineTo(rx + 260, 1700); ray.lineTo(rx + 120, 1700); ray.close()
        c.drawPath(ray, paint(col(255, 255, 255, 14)))
    for bx, by, r, sp in BUB:
        y = (by - x * sp) % (H + 100) - 50
        xx = bx + 10 * math.sin(x * 2 + by)
        c.drawCircle(xx, y, r, paint(col(255, 255, 255, 120), 3))
    for wx, wy, h, ph in WEEDS:
        pth = skia.Path(); pth.moveTo(wx, wy)
        for k in range(1, 7):
            yy = wy - h * k / 6; sw = math.sin(x * 1.4 + ph + k * 0.6) * 18 * k / 6
            pth.lineTo(wx + sw, yy)
        c.drawPath(pth, paint(col(38, 30, 52), 30)); c.drawPath(pth, paint(col(60, 180, 110), 20))
    # small background fish
    for k, (y0, sp, s_) in enumerate(((560, 70, 0.25), (1150, -55, 0.2))):
        xx = (x * sp + k * 500) % (W + 300) - 150
        c.save(); c.translate(xx, y0 + 15 * math.sin(x * 1.5 + k)); c.scale(s_ if sp > 0 else -s_, s_)
        c.drawOval(skia.Rect(-120, -70, 120, 70), paint(col(255, 230, 90, 170)))
        tl = skia.Path(); tl.moveTo(-110, 0); tl.lineTo(-190, -60); tl.lineTo(-190, 60); tl.close(); c.drawPath(tl, paint(col(255, 200, 60, 170)))
        c.restore()

info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
FLOOR, S, HX = 1900, 0.82, 790
for fi in range(int(DUR * FPS)):
    x = fi / FPS
    p = pose_at(x)
    e = env(x)
    exc = ex_s.update(p["excite"])
    finang = p["fin"] + (35 * math.sin(x * 14) - 40 if p["wave"] else 0)
    st = dict(eyes=p["eyes"], brow=p["brow"], look=p["look"])
    st["finR"] = fin_s.update(finang)
    st["wag"] = 12 * math.sin(x * (5 + 5 * exc))
    tilt = tilt_s.update(p["tilt"] + 18 * (e - env(x - 0.14)))
    st["sq"] = 1 + 0.03 * math.sin(x * 2.3) + 0.05 * e
    v = vis(x)
    if v and e > 0.06:
        st["mouth"] = v; st["open"] = min(1, e * 1.6)
    elif v:
        st["mouth"] = "closed"
    else:
        st["mouth"] = {"happy": "laugh" if exc > 0.5 else "smile", "wide": "O", "squint": "smirk", "sad": "frown"}.get(p["eyes"], "smile")
        st["open"] = 0.6
    st["blink"] = 1.0 if (any(b <= x < b + 0.12 for b in blinks) and p["eyes"] in ("neutral", "squint", "sad")) else 0.0
    st["blush"] = exc
    hop = 0.0
    for s_ in (a1, a2):
        if s_["t0"] <= x < s_["t0"] + 0.7:
            hop = -60 * math.sin((x - s_["t0"]) / 0.7 * math.pi)
    hy = hop_s.update(hop)
    c = surf.getCanvas(); c.clear(skia.ColorBLACK)
    draw_bg(c, x)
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
            text(c, "COMMENT YOUR ANSWER!", W / 2, 1010, 50, col(90, 220, 255), stroke=9)
        if x >= an["t0"]:
            ka = back_out((x - an["t0"]) / 0.4)
            blit(c, ANS[n], W / 2, 900, ka)
            for i, ex in enumerate(EXPL[n]):
                blit(c, ex, W / 2, 1040 + i * 80, 1, smooth((x - an["t0"] - 0.6 - i * 0.5) / 0.3))
    else:
        k = x - outro["t0"]
        text(c, "HOW MANY DID", W / 2, 560, 84, col(255, 214, 10), stroke=11, alpha=min(1, k * 3))
        text(c, "YOU GET RIGHT?", W / 2, 660, 84, col(255, 214, 10), stroke=11, alpha=min(1, k * 3))
        for j, sc in enumerate(("0/2", "1/2", "2/2")):
            text(c, sc, 310 + j * 230, 800, 80, [col(255, 72, 88), col(255, 214, 10), col(46, 230, 120)][j], stroke=10,
                 alpha=clamp((k - 0.4 - j * 0.15) * 4, 0, 1))
    # ---- Finn (swims gently in place, bottom-left)
    fx = 330 + 30 * math.sin(x * 0.6); fy = 1430 + 22 * math.sin(x * 1.7) + hy
    c.drawOval(skia.Rect(fx - 160, 1730, fx + 160, 1760), paint(col(20, 30, 60, 60)))
    c.save(); c.translate(fx, fy); c.rotate(tilt + 3 * math.sin(x * 1.1)); c.scale(1.05, 1.05)
    finn.draw(c, st, x); c.restore()
    arr = finish(surf.makeImageSnapshot().toarray())
    # speech captions (after the finish, crisp), left side next to Vyro
    cap = skia.Surface.MakeRaster(info); cc = cap.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    for s in segs:
        if s["t0"] <= x < s["t1"] + 0.15:
            ws = [w for a, b, w, _ in WORDS if s["t0"] - 0.01 <= a < s["t1"]]
            ts = [a for a, b, w, _ in WORDS if s["t0"] - 0.01 <= a < s["t1"]]
            i = max(0, sum(1 for a in ts if a <= x) - 1) // 2 * 2
            text(cc, " ".join(ws[i:i + 2]).upper(), W / 2 + 150, 1240, 70, col(255, 226, 26), stroke=15)
            break
    ca = cap.makeImageSnapshot().toarray().astype(np.float32)
    al = ca[..., 3:4] / 255.0
    arr = (arr * (1 - al) + ca[..., :3]).clip(0, 255).astype(np.uint8)
    proc.stdin.write(arr.tobytes())
proc.stdin.close(); proc.wait(); os.remove(wav)
print("done", round(DUR, 1))
