#!/usr/bin/env python3
"""Variant B: the same hero redrawn fully in code, with free arm acting (10 s, 1080x1920)."""
import math, os, sys
import numpy as np
import skia
from scene_common import (W, H, FPS, build_audio, mouth_env, write_audio, room_picture, room_live,
                          caption_chunks, draw_caption, finish, encoder, Spring, smooth, back_out, clamp)
from rig import paint, col
from teen import Teen

OUT = sys.argv[1] if len(sys.argv) > 1 else "variant_b.mp4"
timing, voice, DUR = build_audio()
env = mouth_env(voice)
wav = OUT + ".wav"
write_audio(wav, voice, DUR, timing)
T = {k: v[0] for k, v in timing.items()}
E = {k: v[1] for k, v in timing.items()}
chunks = caption_chunks(timing)

IDLE = {"L": (-170, -450), "R": (170, -450)}
def acting(t):
    """returns hand targets, gestures, face"""
    hL, hR = IDLE["L"], IDLE["R"]
    gL = gR = "fist"
    face = dict(eye="open", brow="neutral", mouth="smile", look_x=0, look_y=0)
    rot = 0.0
    if T["wait"] - 0.08 <= t < E["wait"] + 0.25:
        hL, hR, gL, gR = (-120, -790), (120, -790), "open", "open"
        face.update(eye="wide", brow="up", mouth="o"); rot = -6
    elif T["smarter"] <= t < E["smarter"] + 0.1:
        hR, gR = (360, -850), "point"
        hL = (-130, -600)
        face.update(brow="angry", mouth="talk", eye="narrow"); rot = 4
    elif E["smarter"] + 0.1 <= t < T["ha"]:
        hL, hR = (-185, -600), (185, -600)                # hands on hips
        face.update(brow="angry", mouth="flat", eye="narrow", look_x=0.3); rot = 3
    elif T["ha"] <= t < E["ha"] + 0.3:
        hL, hR, gL, gR = (-70, -640), (70, -640), "open", "open"
        face.update(eye="happy", brow="up", mouth="laugh", blush=1); rot = 9
    elif T["okay"] <= t < E["okay"]:
        hR, gR = (200, -1090), "one"
        face.update(mouth="talk", brow="raise1", eye="open"); rot = -2
    elif E["okay"] <= t < T["go"]:
        hR, gR = (40, -930), "fist"                       # hand to chin: thinking
        hL = (-20, -700)
        face.update(mouth="smirk", brow="raise1", look_x=0.6, look_y=-0.6); rot = -5
    elif t >= T["go"]:
        hR, gR = (230, -1180), "fist"
        face.update(mouth="talk", brow="up", eye="wide"); rot = 3
    else:
        face.update(mouth="smile")
    if face["mouth"] == "talk" and env(t) < 0.05 and not (T["go"] <= t):
        face["mouth"] = "smile" if face["brow"] != "angry" else "flat"
    return hL, hR, gL, gR, face, rot

CAM = [(0.0, 1.0, 540, 1100), (T["wait"] - 0.1, 1.08, 540, 1060), (T["wait"], 1.75, 560, 740),
       (T["smarter"] + 0.3, 1.4, 600, 860), (T["ha"], 1.2, 540, 980), (T["okay"], 1.35, 560, 860),
       (E["okay"], 1.6, 560, 780), (T["go"], 1.75, 580, 720), (DUR, 1.8, 580, 720)]

def cam_at(t):
    for (t0, z0, x0, y0), (t1, z1, x1, y1) in zip(CAM, CAM[1:]):
        if t0 <= t <= t1:
            k = smooth((t - t0) / max(1e-6, t1 - t0)) if t1 - t0 > 0.3 else back_out((t - t0) / 0.18)
            k = clamp(k, 0, 1.08)
            return z0 + (z1 - z0) * k, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
    return CAM[-1][1:]

S = 0.98
FLOOR = 1760
teen = Teen()
pic = room_picture()
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
sp = {k: Spring(v, 150, 0.42) for k, v in dict(Lx=-170, Ly=-450, Rx=170, Ry=-450).items()}
rot_s, lean_s, tuft_s, bounce = Spring(0, 110, 0.45), Spring(0, 70, 0.5), Spring(0, 60, 0.22), Spring(0, 160, 0.35)
blinks = [0.7, 3.95, 7.1, 9.0]
for fi in range(int(DUR * FPS)):
    t = fi / FPS
    hL, hR, gL, gR, face, rot = acting(t)
    st = {}
    st["handL"] = (sp["Lx"].update(hL[0]), sp["Ly"].update(hL[1]))
    st["handR"] = (sp["Rx"].update(hR[0]), sp["Ry"].update(hR[1]))
    st["gestL"], st["gestR"] = gL, gR
    nod = 30 * (env(t) - env(t - 0.12))
    hr = rot_s.update(rot + 1.5 * math.sin(t * 0.7) + nod)
    st["head_rot"] = hr
    st["tuft"] = tuft_s.update(-rot_s.v * 0.3)
    st["breath"] = math.sin(t * 2.3)
    st["talk"] = env(t)
    st.update(face)
    st["blink"] = max([max(0, 1 - abs(t - b) / 0.07) for b in blinks] + [0]) if face["eye"] in ("open", "narrow") else 0
    by = bounce.update(-30 * abs(math.sin((t - T["ha"]) * 11)) if T["ha"] <= t < E["ha"] + 0.3 else
                       (-40 if T["go"] <= t < T["go"] + 0.15 else 0))
    ln = lean_s.update(0.6 * math.sin(t * 0.9) + (-3 if T["wait"] <= t < E["wait"] + 0.2 else 0))

    c = surf.getCanvas()
    c.clear(skia.ColorBLACK)
    z, fx, fy = cam_at(t)
    if T["ha"] <= t < T["ha"] + 0.25:
        fx += math.sin(t * 80) * 6
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
    c.drawPicture(pic); room_live(c, t)
    c.drawOval(skia.Rect(540 - 190, FLOOR - 22, 540 + 190, FLOOR + 22), paint(col(40, 20, 30, 70)))
    c.save(); c.translate(540, FLOOR + by * 0.0); c.rotate(ln); c.scale(S, S * (1 + 0.006 * st["breath"]))
    c.translate(0, by / S)
    teen.draw(c, st)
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
