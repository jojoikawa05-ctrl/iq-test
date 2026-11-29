#!/usr/bin/env python3
"""Cut-out puppet from the user's own drawing: calm, natural acting (pose -> ease -> hold),
head expressions + lip sync + blinks, arms on shoulder/elbow joints, gesture hands."""
import json, math, os, re, sys
import numpy as np
import skia
from PIL import Image
from scene_common import (W, H, FPS, build_audio, mouth_env, write_audio, room_picture, room_live,
                          caption_chunks, finish, encoder, Spring, smooth, back_out, clamp)
from rig import image_from_pil, paint, col, text

OUT = sys.argv[1] if len(sys.argv) > 1 else "puppet.mp4"
HERE = os.path.dirname(os.path.abspath(__file__))
from puppet_rig import *

# ---------------------------------------------------------------- audio / timing
timing, voice, DUR = build_audio()
T = {k: v[0] for k, v in timing.items()}; E = {k: v[1] for k, v in timing.items()}
env = mouth_env(voice)
wav = OUT + ".wav"
write_audio(wav, voice, DUR, timing)
chunks = caption_chunks(timing)
WORDS = []
for key, (a_, b_, txt) in timing.items():
    ws = txt.split(); tot = sum(len(w) + 1 for w in ws); t = a_
    for w in ws:
        d = (b_ - a_) * (len(w) + 1) / tot
        v = re.findall(r"[aeiou]", w.lower())
        WORDS.append((t, t + d, {"o": "O", "u": "O", "e": "E", "i": "E"}.get(v[0] if v else "a", "A"))); t += d
vis = lambda t: next((v for a, b, v in WORDS if a <= t < b), "A")

# ---------------------------------------------------------------- acting: (time, pose dict)
# sL/sR shoulder raise (deg outward), eL/eR elbow bend (deg, + = forearm swings up/outward, - = inward)
REST = dict(sL=4, eL=0, sR=4, eR=0, gL="idle", gR="idle", head="talk", lean=0.0, tilt=0.0)
BEATS = [
    (0.0, {}),
    (T["wait"] - 0.15, dict(sL=18, eL=150, sR=18, eR=150, head="e3", lean=-2.5, tilt=-4)),
    (T["smarter"], dict(sL=4, eL=0, sR=40, eR=18, gR="point", head="talk", lean=1.5, tilt=3)),
    (E["smarter"] + 0.15, dict(sL=24, eL=-88, sR=24, eR=-88, gR="idle", head="e4", lean=0, tilt=2)),
    (T["ha"], dict(head="e2", tilt=6, lean=-1.5)),
    (T["okay"], dict(sL=4, eL=0, sR=26, eR=128, head="talk", tilt=-2, lean=0)),
    (E["okay"] + 0.05, dict(sR=4, eR=0, head="e5", tilt=-5)),
    (T["go"] - 0.05, dict(sR=118, eR=46, gR="fist", head="talk", tilt=2, lean=1)),
]
def pose_at(t):
    p = dict(REST)
    for t0, d in BEATS:
        if t >= t0:
            p.update(d)
    return p

# ---------------------------------------------------------------- render setup
pic = room_picture()
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
# calm springs: slightly under-damped (small, quick settle) - no constant wobble
SP = {k: Spring(REST[k], 55, 0.72) for k in ("sL", "eL", "sR", "eR")}
lean_s, tilt_s, bob_s = Spring(0, 40, 0.8), Spring(0, 45, 0.75), Spring(0, 120, 0.6)
S_BODY = 0.95                       # body px -> world px
FLOOR = 1800
blinks = [0.9, 3.0, 6.4, 8.6]

for fi in range(int(DUR * FPS)):
    t = fi / FPS
    p = pose_at(t)
    ang = {k: SP[k].update(p[k]) for k in SP}
    e = env(t)
    breath = math.sin(t * 2.0)
    lean = lean_s.update(p["lean"])
    nod = 22 * (e - env(t - 0.14))
    tilt = tilt_s.update(p["tilt"] + nod)
    hop = 0.0
    if T["ha"] <= t < E["ha"] + 0.25:
        hop = -14 * abs(math.sin((t - T["ha"]) * 9))
    if T["go"] - 0.05 <= t < T["go"] + 0.4:
        k = (t - T["go"] + 0.05) / 0.45
        hop = -30 * math.sin(math.pi * k)
    bob = bob_s.update(hop)
    # head choice
    hk = p["head"]
    if hk == "talk":
        v = vis(t)
        if e < 0.06:
            hk = "m0"
        elif v == "O":
            hk = "m4"
        elif v == "E":
            hk = "m5" if e > 0.35 else "m2"
        else:
            hk = "m1" if e < 0.3 else ("m2" if e < 0.55 else "m3")

    c = surf.getCanvas(); c.clear(skia.ColorBLACK)
    # camera: gentle push-ins, one punch on "Wait"
    z = 1.35 + 0.08 * smooth(t / 3)
    if t >= T["wait"] - 0.05:
        z += 0.25 * back_out((t - T["wait"] + 0.05) / 0.3) * (1 - smooth((t - E["wait"] - 0.3) / 0.6))
    if t >= T["okay"]:
        z += 0.15 * smooth((t - T["okay"]) / 2.5) - 0.3 * smooth((t - T["go"] + 0.3) / 0.4)
    fx, fy = 540, 1060 - 60 * smooth(t / 3)
    hw, hh = W / 2 / z, H / 2 / z
    fx, fy = clamp(fx, hw, W - hw), clamp(fy, hh, H - hh)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
    c.drawPicture(pic); room_live(c, t)
    c.drawOval(skia.Rect(540 - 190, FLOOR - 22, 540 + 190, FLOOR + 22), paint(col(30, 15, 25, 80)))
    # body space: feet at FLOOR, centred
    c.save(); c.translate(540 - BW / 2 * S_BODY, FLOOR - BH * S_BODY + bob); c.scale(S_BODY, S_BODY)
    hipx, hipy = BW / 2, 760
    c.translate(hipx, hipy); c.rotate(lean); c.scale(1.0, 1 + 0.004 * breath); c.translate(-hipx, -hipy)
    draw_piece(c, TORSO)
    # head on the neck pivot
    img, hx, hy = HEADS[hk]
    npx, npy = BW / 2 + 4, rig["neck_y"]
    c.save(); c.translate(npx, npy - 2 * breath); c.rotate(tilt); c.translate(-npx, -npy)
    c.save(); c.translate(hx, hy); c.scale(HS, HS); draw_piece(c, img)
    # blink (only on open-eyed heads)
    if hk.startswith("m") or hk in ("e0", "e1", "e4"):
        bl = max([max(0.0, 1 - abs(t - b) / 0.07) for b in blinks] + [0])
        if bl > 0.05:
            ox = OFF[int(hk[1])][0] - OFF[0][0] if hk.startswith("e") else -OFF[0][0]
            for ex, ey, rx, ry in EYES:
                ex += ox
                lid = skia.Rect(ex - rx - 4, ey - ry - 6, ex + rx + 4, ey - ry - 6 + (2 * ry + 10) * bl)
                c.drawRect(lid, paint(col(*SKIN)))
                c.drawLine(ex - rx, lid.bottom(), ex + rx, lid.bottom() - 2, paint(col(30, 20, 24), 6))
    c.restore(); c.restore()
    draw_arm(c, "L", ang["sL"], ang["eL"], p["gL"])
    draw_arm(c, "R", ang["sR"], ang["eR"], p["gR"])
    c.restore(); c.restore()
    arr = finish(surf.makeImageSnapshot().toarray())
    cap = skia.Surface.MakeRaster(info); cc = cap.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    for a_, b_, s_ in chunks:
        if a_ <= t < b_ + 0.12:
            text(cc, s_.upper(), W / 2, 1700, 76, col(255, 226, 26), stroke=16, alpha=0.45 if t - a_ < 0.1 else 1.0)
            break
    ca = cap.makeImageSnapshot().toarray().astype(np.float32)
    al = ca[..., 3:4] / 255.0
    arr = (arr * (1 - al) + ca[..., :3]).clip(0, 255).astype(np.uint8)
    proc.stdin.write(arr.tobytes())
proc.stdin.close(); proc.wait(); os.remove(wav)
print("done", round(DUR, 1))
