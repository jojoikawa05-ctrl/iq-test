#!/usr/bin/env python3
"""Cut-out rig from separately drawn parts: calm, natural acting."""
import math, os, re, sys
import numpy as np
import skia
from scene_common import (W, H, FPS, build_audio, mouth_env, write_audio, room_picture, room_live,
                          caption_chunks, finish, encoder, Spring, smooth, back_out, clamp)
from rig import paint, col, text
import puppet2 as R

OUT = sys.argv[1] if len(sys.argv) > 1 else "p2.mp4"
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

REST = dict(sL=4, eL=0, wL=0, hL="relax", sR=4, eR=0, wR=0, hR="relax", tilt=0, lean=0)
BEATS = [
    (0.0, {}),
    (T["wait"] - 0.2, dict(sL=20, eL=140, hL="open", sR=20, eR=140, hR="open", tilt=-4, lean=-1.5)),
    (T["smarter"] + 0.1, dict(sL=4, eL=0, hL="relax", sR=55, eR=25, wR=-70, hR="point", tilt=3, lean=1)),
    (E["smarter"] + 0.15, dict(sL=35, eL=-95, hL="hip", sR=35, eR=-95, wR=0, hR="hip", tilt=2, lean=0)),
    (T["ha"], dict(tilt=6, lean=-1)),
    (T["okay"], dict(sL=4, eL=0, hL="relax", sR=30, eR=120, hR="open", tilt=-2, lean=0)),
    (E["okay"] + 0.1, dict(sR=4, eR=0, hR="relax", tilt=-4)),
    (T["go"] - 0.15, dict(sR=160, eR=10, hR="fist", tilt=2)),
]
def pose_at(t):
    p = dict(REST); nxt = None
    for t0, d in BEATS:
        if t >= t0: p.update(d)
        elif nxt is None: nxt = t0
    return p, nxt

pic = room_picture()
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
ANG = ("sL", "eL", "wL", "sR", "eR", "wR")
SP = {k: Spring(REST[k], 42, 0.78) for k in ANG}         # calm: quick ease, tiny settle
tilt_s, lean_s, hop_s = Spring(0, 40, 0.8), Spring(0, 35, 0.85), Spring(0, 110, 0.7)
blinks = [1.0, 3.1, 6.3, 8.7]
S = 0.5; FLOOR = 1830
for fi in range(int(DUR * FPS)):
    t = fi / FPS
    p, nxt = pose_at(t)
    st = {k: SP[k].update(p[k]) for k in ANG}
    st["hL"], st["hR"] = p["hL"], p["hR"]
    e = env(t)
    st["tilt"] = tilt_s.update(p["tilt"] + 18 * (e - env(t - 0.14)) + 0.8 * math.sin(t * 0.6))
    st["lean"] = lean_s.update(p["lean"])
    st["breath"] = math.sin(t * 2.0)
    hop = -18 * abs(math.sin((t - T["ha"]) * 9)) if T["ha"] <= t < E["ha"] + 0.2 else 0
    hy = hop_s.update(hop)
    talking = any(a - 0.02 <= t < b + 0.04 for a, b, _ in WORDS)
    if talking and e > 0.05:
        v = vis(t)
        st["mouth_i"] = 6 if v == "O" else (5 if v == "E" and e > 0.3 else (1 if e < 0.3 else (2 if e < 0.55 else 3)))
    elif talking:
        st["mouth_i"] = 0
    if T["ha"] <= t < E["ha"] + 0.25:
        st["mouth_i"] = 4
    st["blink"] = any(b <= t < b + 0.12 for b in blinks)

    c = surf.getCanvas(); c.clear(skia.ColorBLACK)
    z = 1.0 + 0.06 * smooth(t / 3) + 0.06 * smooth((t - T["smarter"]) / 0.8) - 0.06 * smooth((t - T["ha"]) / 0.6) \
        + 0.12 * smooth((t - T["okay"]) / 2) - 0.12 * smooth((t - T["go"] + 0.4) / 0.4)
    fx, fy = 540, 1060 - 140 * smooth((t - T["smarter"]) / 0.8) + 140 * smooth((t - T["ha"]) / 0.6)
    hw, hh = W / 2 / z, H / 2 / z
    fx, fy = clamp(fx, hw, W - hw), clamp(fy, hh, H - hh)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
    c.drawPicture(pic); room_live(c, t)
    c.drawOval(skia.Rect(540 - 200, FLOOR - 22, 540 + 200, FLOOR + 22), paint(col(30, 15, 25, 80)))
    c.save(); c.translate(540 - R.TW / 2 * S, FLOOR - R.FOOT_Y * S + hy); c.scale(S, S * (1 + 0.003 * st["breath"]))
    R.draw(c, st)
    c.restore(); c.restore()
    arr = finish(surf.makeImageSnapshot().toarray())
    cap = skia.Surface.MakeRaster(info); cc = cap.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    for a_, b_, s_ in chunks:
        if a_ <= t < b_ + 0.12:
            text(cc, s_.upper(), W / 2, 1720, 76, col(255, 226, 26), stroke=16, alpha=0.45 if t - a_ < 0.1 else 1.0)
            break
    ca = cap.makeImageSnapshot().toarray().astype(np.float32)
    al = ca[..., 3:4] / 255.0
    arr = (arr * (1 - al) + ca[..., :3]).clip(0, 255).astype(np.uint8)
    proc.stdin.write(arr.tobytes())
proc.stdin.close(); proc.wait(); os.remove(wav)
print("done", round(DUR, 1))
