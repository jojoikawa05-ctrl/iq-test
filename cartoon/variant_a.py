#!/usr/bin/env python3
"""Variant A: cut-out puppet built from the user's own character sheet (10 s, 1080x1920)."""
import math, os, sys
import numpy as np
import skia
from PIL import Image, ImageDraw, ImageFilter
from scene_common import (W, H, FPS, build_audio, mouth_env, write_audio, room_picture, room_live,
                          caption_chunks, draw_caption, finish, encoder, Spring, smooth, back_out, clamp)
from rig import image_from_pil, paint, col

OUT = sys.argv[1] if len(sys.argv) > 1 else "variant_a.mp4"
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda n: Image.open(os.path.join(HERE, "parts", n)).convert("RGBA")
UP = 2

def up(im):
    im = im.resize((im.width * UP, im.height * UP), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))

# ---------------------------------------------------------------- parts
BODY_NECK = (197, 193)        # in body canvas px
HEAD_NECK = (107, 160)        # in head cell px
MOUTH_AT = (113, 135)         # head_0 mouth centre

body = P("body_full.png")
arr = np.array(body); arr[:186, :, 3] = 0
fade = np.linspace(0, 1, 6)
for i, k in enumerate(fade):
    arr[186 + i, :, 3] = (arr[186 + i, :, 3] * k).astype(np.uint8)
body = Image.fromarray(arr)

def head_cut(im):
    a = np.array(im)
    top = a[:45]
    top[(top[..., :3].min(axis=2) > 200), 3] = 0          # stray pale specks above the hair
    a[170:, :, 3] = 0
    for i, k in enumerate(np.linspace(1, 0, 8)):
        a[162 + i, :, 3] = (a[162 + i, :, 3] * k).astype(np.uint8)
    return Image.fromarray(a)

heads = [head_cut(P(f"head_{i}.png")) for i in range(8)]
# mouthless head 0 for lip sync
h0 = heads[0].copy()
skin = h0.getpixel((MOUTH_AT[0], MOUTH_AT[1] - 9))
ImageDraw.Draw(h0).ellipse((MOUTH_AT[0] - 17, MOUTH_AT[1] - 6, MOUTH_AT[0] + 17, MOUTH_AT[1] + 7), fill=skin)
mouths = {k: P(f"mouth_{k}.png") for k in (2, 3, 6)}

def head_with_mouth(k):
    h = h0.copy()
    m = mouths[k]
    s = 0.44
    m = m.resize((int(m.width * s), int(m.height * s)), Image.LANCZOS)
    h.alpha_composite(m, (MOUTH_AT[0] - m.width // 2, MOUTH_AT[1] - 3))
    return h

SK = {f"h{i}": image_from_pil(up(h)) for i, h in enumerate(heads)}
for k in (2, 3, 6):
    SK[f"m{k}"] = image_from_pil(up(head_with_mouth(k)))
BODY = image_from_pil(up(body))

# ---------------------------------------------------------------- timing
timing, voice, DUR = build_audio()
env = mouth_env(voice)
wav = OUT + ".wav"
write_audio(wav, voice, DUR, timing)
T = {k: v[0] for k, v in timing.items()}
E = {k: v[1] for k, v in timing.items()}
chunks = caption_chunks(timing)

def talking(t):
    return any(T[k] <= t < E[k] for k in ("smarter", "okay", "go"))

def head_key(t):
    if T["wait"] - 0.05 <= t < E["wait"] + 0.2:
        return "h3"
    if E["smarter"] + 0.05 <= t < T["ha"]:
        return "h4"
    if T["ha"] <= t < E["ha"] + 0.3:
        return "h2"
    if E["okay"] + 0.05 <= t < T["go"]:
        return "h5"
    if talking(t):
        e = env(t)
        if e < 0.08:
            return "h0"
        return "m6" if e < 0.3 else ("m2" if e < 0.6 else "m3")
    for b in (0.7, 3.9, 9.0):
        if b <= t < b + 0.13:
            return "h7"
    return "h0"

# ---------------------------------------------------------------- camera keys: (time, zoom, fx, fy)
CAM = [(0.0, 1.0, 540, 1100), (T["wait"] - 0.1, 1.08, 540, 1060), (T["wait"], 1.75, 560, 740),
       (T["smarter"] + 0.3, 1.55, 520, 820), (T["ha"], 1.2, 540, 980), (T["okay"], 1.35, 540, 900),
       (E["okay"], 1.6, 560, 780), (T["go"], 2.0, 560, 730), (DUR, 2.05, 560, 730)]

def cam_at(t):
    for (t0, z0, x0, y0), (t1, z1, x1, y1) in zip(CAM, CAM[1:]):
        if t0 <= t <= t1:
            k = smooth((t - t0) / max(1e-6, t1 - t0)) if t1 - t0 > 0.3 else back_out((t - t0) / 0.18)
            k = clamp(k, 0, 1.08)
            return z0 + (z1 - z0) * k, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
    return CAM[-1][1:]

# ---------------------------------------------------------------- render
S = 1.35
FLOOR = 1760
bx0 = 540 - 160 * S
by0 = FLOOR - 910 * S
neck_w = (bx0 + BODY_NECK[0] * S, by0 + BODY_NECK[1] * S)
pic = room_picture()
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
head_rot, head_y, lean, pop = Spring(0, 110, 0.45), Spring(0, 140, 0.4), Spring(0, 70, 0.5), Spring(1, 260, 0.35)
last_key = None
samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
for fi in range(int(DUR * FPS)):
    t = fi / FPS
    key = head_key(t)
    if key[0] != (last_key or key)[0] or (key[1] != (last_key or key)[1] and key.startswith("h")):
        pop.x = 1.05                                  # expression snap overshoot
    last_key = key
    # targets
    rot_t = 1.5 * math.sin(t * 0.7) + 25 * (env(t) - env(t - 0.12))
    lean_t = 0.5 * math.sin(t * 0.9)
    y_t = 0
    if T["wait"] - 0.05 <= t < E["wait"] + 0.25:
        rot_t -= 7; lean_t -= 2.5
    if E["smarter"] - 0.6 <= t < T["ha"]:
        rot_t += 5
    if T["ha"] <= t < E["ha"] + 0.3:
        rot_t += 8; y_t = -26 * abs(math.sin((t - T["ha"]) * 11))
    if E["okay"] + 0.05 <= t < T["go"]:
        rot_t -= 4
    hr, hy_, ln, sc = head_rot.update(rot_t), head_y.update(y_t), lean.update(lean_t), pop.update(1.0)
    breath = 1 + 0.008 * math.sin(t * 2.3)

    c = surf.getCanvas()
    c.clear(skia.ColorBLACK)
    z, fx, fy = cam_at(t)
    if T["ha"] <= t < T["ha"] + 0.25:
        fx += math.sin(t * 80) * 6
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
    c.drawPicture(pic); room_live(c, t)
    c.drawOval(skia.Rect(540 - 190, FLOOR - 22, 540 + 190, FLOOR + 22), paint(col(40, 20, 30, 70)))
    # whole figure leans around the feet
    c.save(); c.translate(540, FLOOR); c.rotate(ln); c.scale(1, breath); c.translate(-540, -FLOOR)
    c.save(); c.translate(bx0, by0); c.scale(S / UP, S / UP)
    c.drawImage(BODY, 0, 0, samp, skia.Paint(AntiAlias=True))
    c.restore()
    img = SK[key]
    c.save(); c.translate(neck_w[0], neck_w[1] + hy_); c.rotate(hr); c.scale(S / UP * sc, S / UP * sc)
    c.drawImage(img, -HEAD_NECK[0] * UP, -HEAD_NECK[1] * UP, samp, skia.Paint(AntiAlias=True))
    c.restore(); c.restore(); c.restore()
    arr = finish(surf.makeImageSnapshot().toarray())
    # captions after the finish so the text stays crisp
    cap = skia.Surface.MakeRaster(info); cc = cap.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    draw_caption(cc, chunks, t)
    ca = cap.makeImageSnapshot().toarray().astype(np.float32)
    a = ca[..., 3:4] / 255.0
    arr = (arr * (1 - a) + ca[..., :3] * 1.0).clip(0, 255).astype(np.uint8)
    proc.stdin.write(arr.tobytes())
proc.stdin.close(); proc.wait(); os.remove(wav)
print("done", round(DUR, 1))
