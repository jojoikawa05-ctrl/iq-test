#!/usr/bin/env python3
"""Variant A v2: built from the user's green-screen ChatGPT sheets.
Shots alternate wide pose / close-up talking head / hand insert, with pose snaps on springs,
lip sync from the mouth sheet, code-drawn blinks, blurred set behind close-ups and zoom-whips."""
import math, os, re, sys
import numpy as np
import skia
from PIL import Image, ImageFilter
from scene_common import (W, H, FPS, build_audio, mouth_env, room_picture, room_live, caption_chunks,
                          draw_caption, finish, encoder, Spring, smooth, back_out, clamp)
from make_shorts import synth_audio, write_wav, SR
from rig import image_from_pil, paint, col

OUT = sys.argv[1] if len(sys.argv) > 1 else "variant_a2.mp4"
HERE = os.path.dirname(os.path.abspath(__file__))
def load(n):
    return Image.open(os.path.join(HERE, "parts2", n + ".png")).convert("RGBA")
def sk(im):
    return image_from_pil(im)

# ---------------------------------------------------------------- assets
IDLE = load("body_idle")
POSES = [load(f"poses_{i}") for i in range(6)]       # wave, point, surprised, hips, think, fist
MOUTH = [load(f"mouths_{i}") for i in range(6)]      # closed, slight, half, A, O, E
EXPR = [load(f"expressions_{i}") for i in range(6)]  # neutral, smile, laugh, shocked, angry, think
HANDS = [load(f"hands_{i}") for i in range(6)]       # open, fist, point, thumbs, peace, relaxed
OFF = [(2, 0), (6, -2), (4, -2), (4, 0), (6, 0), (6, 0)]   # expression -> close-up base alignment

def closeup_expr(i):
    """Expression head composited onto the close-up shoulders (cut above the collar)."""
    base = MOUTH[0].copy()
    e = np.array(EXPR[i]); e[350:, :, 3] = 0
    for k, a in enumerate(np.linspace(1, 0, 10)):
        e[340 + k, :, 3] = (e[340 + k, :, 3] * a).astype(np.uint8)
    base.alpha_composite(Image.fromarray(e), OFF[i])
    return base

CU = {f"m{i}": sk(m) for i, m in enumerate(MOUTH)}
CU.update({f"e{i}": sk(closeup_expr(i)) for i in range(6)})
SK_POSE = [sk(p) for p in POSES]
SK_IDLE = sk(IDLE)
SK_HANDS = [sk(h) for h in HANDS]
SKIN = tuple(int(v) for v in np.array(MOUTH[0])[205, 233, :3])
EYES = [(186, 214, 30, 25), (280, 212, 27, 25)]             # close-up eye centres + radii

# ---------------------------------------------------------------- audio / timing
timing, voice, DUR0 = build_audio()
T = {k: v[0] for k, v in timing.items()}
E = {k: v[1] for k, v in timing.items()}
DUR = DUR0 + 0.9                                           # room for the thumbs-up insert
voice = np.concatenate([voice, np.zeros(int(0.9 * SR) + SR)])[: int(DUR * SR)]
env = mouth_env(voice)
chunks = caption_chunks(timing)
WORDS = []
for key, (st, en, txt) in timing.items():
    ws = txt.split(); tot = sum(len(w) + 1 for w in ws); t = st
    for w in ws:
        d = (en - st) * (len(w) + 1) / tot
        v = re.findall(r"[aeiou]", w.lower())
        WORDS.append((t, t + d, {"o": "O", "u": "O", "e": "E", "i": "E"}.get(v[0] if v else "a", "A"))); t += d
def viseme(t):
    return next((v for a, b, v in WORDS if a <= t < b), "A")

# shots: (start, kind, arg, camera (z0, z1), focus (x0,y0)->(x1,y1))
mid_smarter = T["smarter"] + (E["smarter"] - T["smarter"]) * 0.48
SHOTS = [
    (0.0, "idle", None, (1.0, 1.06), ((540, 1080), (540, 1040))),
    (T["wait"] - 0.08, "pose", 2, (1.25, 1.4), ((540, 980), (540, 900))),
    (T["smarter"], "close", "talk", (1.0, 1.05), None),
    (mid_smarter, "pose", 1, (1.45, 1.6), ((500, 900), (470, 860))),
    (E["smarter"] + 0.1, "close", "e4", (1.08, 1.12), None),
    (T["ha"] - 0.05, "close", "e2", (1.12, 1.0), None),
    (T["okay"] - 0.05, "pose", 0, (1.3, 1.36), ((520, 930), (520, 900))),
    (T["okay"] + 0.55, "close", "talk", (1.0, 1.06), None),
    (E["okay"] + 0.05, "pose", 4, (1.15, 1.3), ((540, 1000), (550, 900))),
    (T["go"] - 0.05, "pose", 5, (1.2, 1.35), ((560, 940), (560, 880))),
    (DUR0 - 0.2, "insert", 3, (1.0, 1.0), None),
]
CUTS = [s[0] for s in SHOTS[1:]]

def shot_at(t):
    cur = SHOTS[0]
    for s in SHOTS:
        if t >= s[0]:
            cur = s
    nxt = next((s[0] for s in SHOTS if s[0] > t), DUR)
    return cur, (t - cur[0]) / max(1e-6, nxt - cur[0]), t - cur[0]

# ---------------------------------------------------------------- sound
ev = [("whoosh", c - 0.08) for c in CUTS]
ev += [("pop", T["wait"]), ("pop", T["ha"]), ("ding", T["go"]), ("ding", DUR0 - 0.1)]
wav = OUT + ".wav"
write_wav(wav, synth_audio(DUR, ev, 9, voice=voice, music_vol=0.45))

# ---------------------------------------------------------------- backgrounds
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
bgs = skia.Surface.MakeRaster(info); bgc = bgs.getCanvas(); bgc.drawPicture(room_picture())
bg_arr = bgs.makeImageSnapshot().toarray()
BG = sk(Image.fromarray(bg_arr, "RGBA"))
BG_BLUR = sk(Image.fromarray(bg_arr, "RGBA").filter(ImageFilter.GaussianBlur(14)))
samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)

def draw_img(c, img, x, y, s, anchor=(0.5, 1.0), rot=0.0, sy=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s * sy)
    c.drawImage(img, -img.width() * anchor[0], -img.height() * anchor[1], samp, skia.Paint(AntiAlias=True))
    c.restore()

# ---------------------------------------------------------------- render
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
pop, wob, bob, tilt = Spring(1, 230, 0.32), Spring(0, 200, 0.3), Spring(0, 150, 0.4), Spring(0, 90, 0.45)
last_shot = None
blinks = [0.8, T["smarter"] + 0.5, T["okay"] + 1.1, 5.0]
FLOOR = 1790
for fi in range(int(DUR * FPS)):
    t = fi / FPS
    shot, prog, local = shot_at(t)
    if shot is not last_shot:
        pop.x = 1.06; wob.x = (-3 if fi % 2 else 3)                    # snap with overshoot
        last_shot = shot
    ps, wb = pop.update(1.0), wob.update(0.0)
    breath = 1 + 0.008 * math.sin(t * 2.3)
    sway = 0.5 * math.sin(t * 0.9)
    e = env(t)
    jump = 0.0
    if T["ha"] <= t < E["ha"] + 0.35:
        jump = -28 * abs(math.sin((t - T["ha"]) * 11))
    if T["go"] - 0.05 <= t < T["go"] + 0.6:
        k = t - T["go"] + 0.05
        jump = 22 * math.sin(k / 0.12 * math.pi) if k < 0.12 else -70 * math.sin(min(1, (k - 0.12) / 0.45) * math.pi)
    by = bob.update(jump)
    tl = tilt.update(30 * (e - env(t - 0.12)) + 1.2 * math.sin(t * 0.7))
    kind, arg, (z0, z1), foc = shot[1], shot[2], shot[3], shot[4]
    z = z0 + (z1 - z0) * smooth(prog)

    c = surf.getCanvas(); c.clear(skia.ColorBLACK)
    if kind in ("idle", "pose"):
        (fx0, fy0), (fx1, fy1) = foc
        fx, fy = fx0 + (fx1 - fx0) * smooth(prog), fy0 + (fy1 - fy0) * smooth(prog)
        if T["ha"] <= t < T["ha"] + 0.25:
            fx += math.sin(t * 80) * 6
        hw, hh = W / 2 / z, H / 2 / z                      # clamp camera inside the set
        fx, fy = clamp(fx, hw, W - hw), clamp(fy, hh, H - hh)
        c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
        c.drawImage(BG, 0, 0, samp, skia.Paint()); room_live(c, t)
        c.drawOval(skia.Rect(540 - 200, FLOOR - 24, 540 + 200, FLOOR + 24), paint(col(30, 15, 25, 80)))
        if kind == "idle":
            draw_img(c, SK_IDLE, 540, FLOOR + by, 0.9 * ps, rot=sway + wb, sy=breath)
        else:
            draw_img(c, SK_POSE[arg], 540, FLOOR + by, 1.9 * ps, rot=sway + wb, sy=breath)
        c.restore()
    elif kind == "close":
        c.save(); c.translate(W / 2, H / 2); c.scale(1.35, 1.35); c.translate(-W / 2 - 40 * math.sin(t * 0.3), -H / 2 + 100)
        c.drawImage(BG_BLUR, 0, 0, samp, skia.Paint()); c.restore()
        if arg == "talk":
            v = viseme(t)
            if e < 0.06:
                key = "m0"
            elif v == "O":
                key = "m4"
            elif v == "E":
                key = "m5" if e > 0.35 else "m2"
            else:
                key = "m1" if e < 0.3 else ("m2" if e < 0.55 else "m3")
        else:
            key = arg
        img = CU[key]
        s = 2.6 * z * ps
        hx, hy = 540 + 10 * math.sin(t * 0.6), H + 120 + by * 0.6
        c.save(); c.translate(hx, hy); c.rotate(tl + wb * 0.5); c.scale(s, s * breath)
        c.drawImage(img, -img.width() / 2, -img.height(), samp, skia.Paint(AntiAlias=True))
        # code-drawn blink on open-eyed heads
        if key.startswith("m") or key in ("e0", "e1", "e4"):
            bl = max([max(0.0, 1 - abs(t - b) / 0.07) for b in blinks] + [0])
            if bl > 0.05:
                for ex, ey, rx, ry in EYES:
                    lx, ly = ex - img.width() / 2, ey - img.height()
                    lid = skia.Rect(lx - rx - 4, ly - ry - 6, lx + rx + 4, ly - ry - 6 + (2 * ry + 10) * bl)
                    c.drawRect(lid, paint(col(*SKIN)))
                    c.drawLine(lx - rx, lid.bottom(), lx + rx, lid.bottom() - 2, paint(col(30, 20, 24), 6))
        c.restore()
    else:  # insert: thumbs up flies in
        c.drawImage(BG_BLUR, 0, 0, samp, skia.Paint())
        k = back_out(local / 0.35)
        img = SK_HANDS[arg]
        draw_img(c, img, 540 + (1 - k) * 700, 1250 + by * 0.3, 2.6 * (0.6 + 0.4 * k), anchor=(0.5, 0.5), rot=-8 * (1 - k) + wb)
        # sparkle glint
        g = 0.5 + 0.5 * math.sin(local * 14)
        cx, cy = 500, 760
        for a in range(4):
            r = 40 + 26 * g
            c.drawLine(cx - r * math.cos(a * math.pi / 4), cy - r * math.sin(a * math.pi / 4),
                       cx + r * math.cos(a * math.pi / 4), cy + r * math.sin(a * math.pi / 4), paint(col(255, 240, 190), 6))
    arr = surf.makeImageSnapshot().toarray()
    # zoom-whip around cuts (5 frames)
    whip = 0.0
    for ct in CUTS:
        d = (t - ct) * FPS
        if -2.5 <= d < 2.5:
            whip = max(whip, 1 - abs(d) / 2.5)
    if whip > 0.05:
        im = Image.fromarray(arr[..., :3])
        sc = 1 + 0.12 * whip
        big = im.resize((int(W * sc), int(H * sc)), Image.BILINEAR)
        ox, oy = (big.width - W) // 2, (big.height - H) // 2
        im = big.crop((ox, oy, ox + W, oy + H)).filter(ImageFilter.GaussianBlur(10 * whip))
        arr = np.dstack([np.array(im), np.full((H, W), 255, np.uint8)])
    out = finish(arr)
    cap = skia.Surface.MakeRaster(info); cc = cap.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    for st_, en_, txt_ in chunks:
        if st_ <= t < en_ + 0.12:
            al = 0.45 if t - st_ < 3 / FPS else 1.0
            from rig import text as _text
            _text(cc, txt_.upper(), W / 2, 470 if kind == "close" else 1640, 78, col(255, 226, 26), stroke=16, alpha=al)
            break
    ca = cap.makeImageSnapshot().toarray().astype(np.float32)
    a = ca[..., 3:4] / 255.0
    out = (out * (1 - a) + ca[..., :3]).clip(0, 255).astype(np.uint8)
    proc.stdin.write(out.tobytes())
proc.stdin.close(); proc.wait(); os.remove(wav)
print("done", round(DUR, 1))
