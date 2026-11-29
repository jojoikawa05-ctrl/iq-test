#!/usr/bin/env python3
"""Variant B v2: redrawn hero with natural acting (anticipation, overlap, twist, visemes)."""
import math, os, re, sys
import numpy as np
import skia
from scene_common import (W, H, FPS, build_audio, mouth_env, write_audio, room_picture, room_live,
                          caption_chunks, draw_caption, finish, encoder, Spring, smooth, back_out, clamp)
from rig import paint, col
from teen2 import Teen2

OUT = sys.argv[1] if len(sys.argv) > 1 else "variant_b2.mp4"
timing, voice, DUR = build_audio()
env = mouth_env(voice)
wav = OUT + ".wav"
write_audio(wav, voice, DUR, timing)
T = {k: v[0] for k, v in timing.items()}
E = {k: v[1] for k, v in timing.items()}
chunks = caption_chunks(timing)

# word-level timing -> viseme from the word's main vowel
WORDS = []
for key, (st, en, txt) in timing.items():
    words = txt.split(); tot = sum(len(w) + 1 for w in words); t = st
    for w in words:
        d = (en - st) * (len(w) + 1) / tot
        v = re.findall(r"[aeiou]", w.lower())
        vis = {"a": "A", "e": "E", "i": "E", "o": "O", "u": "O"}.get(v[0] if v else "a")
        WORDS.append((t, t + d, vis)); t += d
def viseme(t):
    for a, b, v in WORDS:
        if a <= t < b:
            return v
    return "A"

IDLE_L, IDLE_R = (-160, -500), (160, -500)
BEATS = []   # (start, hand L, hand R, gest L, gest R, face, head rot, twist)
def beat(t0, hL, hR, gL, gR, face, rot=0.0, twist=0.0):
    BEATS.append((t0, hL, hR, gL, gR, face, rot, twist))
beat(0.0, IDLE_L, IDLE_R, "relaxed", "relaxed", dict(mouth="smile"), 0, 0)
beat(T["wait"] - 0.08, (-130, -760), (130, -760), "open", "open", dict(eye="wide", brow="up", mouth="o"), -7, 0)
beat(T["smarter"], (-170, -560), (330, -820), "fist", "point", dict(brow="angry", eye="narrow", mouth="talk"), 4, 0.6)
beat(E["smarter"] + 0.1, (-185, -610), (185, -610), "fist", "fist", dict(brow="angry", eye="narrow", mouth="flat", look_x=0.3), 3, 0)
beat(T["ha"], (-80, -640), (80, -640), "open", "open", dict(eye="happy", brow="up", mouth="laugh", blush=1), 9, 0)
beat(T["okay"], IDLE_L, (190, -1010), "relaxed", "one", dict(mouth="talk", brow="raise1"), -3, 0.5)
beat(E["okay"], (-30, -700), (40, -905), "fist", "fist", dict(mouth="smirk", brow="raise1", look_x=0.6, look_y=-0.6), -6, 0.2)
beat(T["go"], (-175, -560), (230, -1110), "fist", "fist", dict(mouth="talk", brow="up", eye="wide"), 3, 0.5)

def current(t):
    b = BEATS[0]
    for x in BEATS:
        if t >= x[0]:
            b = x
    nxt = next((x for x in BEATS if x[0] > t), None)
    return b, nxt

CAM = [(0.0, 1.0, 540, 1100), (T["wait"] - 0.1, 1.08, 540, 1060), (T["wait"], 1.7, 560, 760),
       (T["smarter"] + 0.3, 1.35, 620, 880), (T["ha"], 1.2, 540, 980), (T["okay"], 1.35, 560, 860),
       (E["okay"], 1.6, 560, 780), (T["go"], 1.65, 580, 760), (DUR, 1.7, 580, 750)]
def cam_at(t):
    for (t0, z0, x0, y0), (t1, z1, x1, y1) in zip(CAM, CAM[1:]):
        if t0 <= t <= t1:
            k = smooth((t - t0) / max(1e-6, t1 - t0)) if t1 - t0 > 0.3 else back_out((t - t0) / 0.18)
            k = clamp(k, 0, 1.08)
            return z0 + (z1 - z0) * k, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
    return CAM[-1][1:]

S, FLOOR = 0.98, 1760
hero = Teen2()
pic = room_picture()
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
hand = {k: Spring(v, 120, 0.48) for k, v in dict(Lx=IDLE_L[0], Ly=IDLE_L[1], Rx=IDLE_R[0], Ry=IDLE_R[1]).items()}
rot_s, lean_s, hair_s, tuft_s = Spring(0, 90, 0.5), Spring(0, 60, 0.5), Spring(0, 45, 0.2), Spring(0, 55, 0.22)
twist_s, hem_s, bounce = Spring(0, 70, 0.55), Spring(0, 40, 0.25), Spring(0, 150, 0.35)
blinks = [0.75, 3.95, 7.0, 9.3]
prev_lean = 0
for fi in range(int(DUR * FPS)):
    t = fi / FPS
    (t0, hL, hR, gL, gR, face, rot, twist), nxt = current(t)
    # anticipation: in the 0.12 s before the next beat, hands dip opposite to where they are going
    if nxt and nxt[0] - 0.12 <= t < nxt[0]:
        k = 1 - (nxt[0] - t) / 0.12
        hL = (hL[0] - (nxt[1][0] - hL[0]) * 0.12 * k, hL[1] - (nxt[1][1] - hL[1]) * 0.12 * k)
        hR = (hR[0] - (nxt[2][0] - hR[0]) * 0.12 * k, hR[1] - (nxt[2][1] - hR[1]) * 0.12 * k)
    st = dict(face)
    # idle drift so hands never freeze
    dl = (6 * math.sin(t * 1.1), 5 * math.sin(t * 1.4 + 1))
    st["handL"] = (hand["Lx"].update(hL[0] + dl[0]), hand["Ly"].update(hL[1] + dl[1]))
    st["handR"] = (hand["Rx"].update(hR[0] - dl[0]), hand["Ry"].update(hR[1] + dl[1]))
    st["gestL"], st["gestR"] = gL, gR
    e = env(t)
    nod = 30 * (e - env(t - 0.12))
    hr = rot_s.update(rot + 1.6 * math.sin(t * 0.7) + nod)
    st["head_rot"] = hr
    st["hair"] = hair_s.update(-rot_s.v * 0.5)
    st["tuft"] = tuft_s.update(-rot_s.v * 0.4)
    st["twist"] = twist_s.update(twist + 0.15 * math.sin(t * 0.8))
    st["breath"] = math.sin(t * 2.2)
    st["hip_tilt"] = math.sin(t * 0.8) * 0.6
    st["talk"] = e
    st["viseme"] = viseme(t)
    if st.get("mouth") == "talk" and e < 0.05 and t < T["go"]:
        st["mouth"] = "flat" if st.get("brow") == "angry" else "smile"
    eye = st.get("eye", "open")
    st["blink"] = max([max(0, 1 - abs(t - b) / 0.07) for b in blinks] + [0]) if eye in ("open", "narrow") else 0
    by = bounce.update(-34 * abs(math.sin((t - T["ha"]) * 10)) if T["ha"] <= t < E["ha"] + 0.3 else
                       (-46 if T["go"] <= t < T["go"] + 0.14 else 0))
    lean_t = 0.6 * math.sin(t * 0.9) + (-3.5 if T["wait"] - 0.05 <= t < E["wait"] + 0.2 else 0)
    ln = lean_s.update(lean_t)
    st["hem"] = hem_s.update(-(ln - prev_lean) * 60 - bounce.v * 0.02); prev_lean = ln
    st["jaw"] = 0.0

    c = surf.getCanvas(); c.clear(skia.ColorBLACK)
    z, fx, fy = cam_at(t)
    if T["ha"] <= t < T["ha"] + 0.25:
        fx += math.sin(t * 80) * 6
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
    c.drawPicture(pic); room_live(c, t)
    k = 1 + by / 400
    c.drawOval(skia.Rect(540 - 190 * k, FLOOR - 22, 540 + 190 * k, FLOOR + 22), paint(col(40, 20, 30, 70)))
    c.save(); c.translate(540, FLOOR); c.rotate(ln)
    sq = 1 + (0.03 if (T["ha"] <= t < E["ha"] + 0.3 and by > -8) else 0)
    c.scale(S * sq, S * (1 + 0.006 * st["breath"]) / sq); c.translate(0, by / S)
    hero.draw(c, st)
    c.restore(); c.restore()
    arr = finish(surf.makeImageSnapshot().toarray())
    cap = skia.Surface.MakeRaster(info); cc = cap.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    draw_caption(cc, chunks, t)
    ca = cap.makeImageSnapshot().toarray().astype(np.float32)
    a = ca[..., 3:4] / 255.0
    arr = (arr * (1 - a) + ca[..., :3]).clip(0, 255).astype(np.uint8)
    proc.stdin.write(arr.tobytes())
proc.stdin.close(); proc.wait(); os.remove(wav)
print("done", round(DUR, 1))
