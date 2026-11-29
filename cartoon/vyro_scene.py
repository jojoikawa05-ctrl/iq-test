#!/usr/bin/env python3
"""Vyro test scene (1080x1920): side walk-in from the drawn walk cycle, turn to camera,
then rig acting with face swaps, lip sync, blinks and calm spring motion."""
import math, os, re, sys
import numpy as np
import skia
from scene_common import (W, H, FPS, room_picture, room_live, finish, encoder, Spring, smooth, back_out, clamp)
from rig import paint, col, text
import make_multi
from make_shorts import synth_audio, write_wav, SR
import rig5 as R

OUT = sys.argv[1] if len(sys.argv) > 1 else "vyro.mp4"
WALK_END = 2.4
LINES = [("Hey! I'm Vyro.", 0.35), ("Think you're smart?", 0.3), ("Only one percent pass my IQ test.", 0.35),
         ("Wanna try?", 0.25), ("Let's go!", 0.5)]
make_multi.VOICE = "am_puck"
t = WALK_END + 0.55; clips = []; timing = []
for txt, gap in LINES:
    a = make_multi.tts(txt); timing.append((t, t + len(a) / SR, txt)); clips.append((t, a)); t += len(a) / SR + gap
DUR = t + 0.5
voice = np.zeros(int(DUR * SR) + SR)
for st, a in clips:
    s0 = int(st * SR); voice[s0:s0 + len(a)] += a
voice = voice[: int(DUR * SR)]
hop = SR // FPS; nfr = len(voice) // hop
env_arr = np.clip(np.sqrt(np.mean(voice[: nfr * hop].reshape(nfr, hop) ** 2, axis=1)) * 7, 0, 1)
env = lambda tt: float(env_arr[min(nfr - 1, max(0, int(tt * FPS)))])
WORDS = []
for a_, b_, txt in timing:
    ws = txt.split(); tot = sum(len(w) + 1 for w in ws); tt = a_
    for w in ws:
        d = (b_ - a_) * (len(w) + 1) / tot
        v = re.findall(r"[aeiouy]", w.lower())
        WORDS.append((tt, tt + d, {"o": "O", "u": "O", "e": "E", "i": "E", "y": "E"}.get(v[0] if v else "a", "A"))); tt += d
vis = lambda tt: next((v for a, b, v in WORDS if a <= tt < b), None)
T = [x[0] for x in timing]; E = [x[1] for x in timing]

ev = [("whoosh", WALK_END - 0.05), ("pop", T[0]), ("pop", T[2]), ("ding", T[4])]
for k in range(int(WALK_END / 0.42)):
    ev.append(("tick", 0.2 + k * 0.42))
wav = OUT + ".wav"
write_wav(wav, synth_audio(DUR, ev, 5, voice=voice, music_vol=0.4))

# acting beats (front view)
REST = dict(sL=6, eL=0, wL=0, hL="relax", sR=6, eR=0, wR=0, hR="relax", eyes="neutral", tilt=0, lean=0, look=(0, 0))
BEATS = [
    (WALK_END, dict(eyes="neutral")),
    (T[0] - 0.25, dict(sR=150, eR=25, hR="wave", eyes="happy", tilt=4)),
    (E[0] + 0.1, dict(sR=6, eR=0, hR="relax", eyes="neutral", tilt=0)),
    (T[1], dict(sL=28, eL=-100, hL="fist", sR=28, eR=-100, hR="fist", eyes="squint", tilt=-5)),
    (T[2], dict(sL=6, eL=0, hL="relax", sR=40, eR=125, hR="one", eyes="neutral", tilt=3)),
    (E[2] - 0.4, dict(eyes="tired", tilt=6)),
    (T[3], dict(sR=40, eR=110, hR="thumb", eyes="neutral", tilt=-3, look=(4, 0))),
    (T[4] - 0.15, dict(sR=155, eR=15, hR="fist", sL=6, eyes="happy", tilt=2, look=(0, 0))),
]
def pose_at(tt):
    p = dict(REST)
    for t0, d in BEATS:
        if tt >= t0:
            p.update(d)
    return p

ANG = ("sL", "eL", "wL", "sR", "eR", "wR")
SP = {k: Spring(REST[k], 45, 0.72) for k in ANG}
tilt_s, lean_s, hop_s = Spring(0, 40, 0.78), Spring(0, 35, 0.85), Spring(0, 120, 0.55)
blinks = [3.6, 6.1, 8.4]
pic = room_picture()
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
FLOOR, S = 1840, 1.12                 # rig px -> world px
X0, X1 = -200, 540
last_swap = None; pop = Spring(1, 260, 0.4)
for fi in range(int(DUR * FPS)):
    tt = fi / FPS
    c = surf.getCanvas(); c.clear(skia.ColorBLACK)
    # camera: wide while walking, gentle push-in while talking
    z = 1.0 + 0.22 * smooth((tt - WALK_END - 0.3) / 1.2) + 0.08 * smooth((tt - T[2]) / 3)
    fx = 540; fy = 1120 - 180 * smooth((tt - WALK_END - 0.3) / 1.2)
    hw, hh = W / 2 / z, H / 2 / z
    fx, fy = clamp(fx, hw, W - hw), clamp(fy, hh, H - hh)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
    c.drawPicture(pic); room_live(c, tt)
    if tt < WALK_END:
        k = tt / WALK_END
        x = X0 + (X1 - X0) * (k * 0.85 + 0.15 * smooth(k))          # ease out at the end
        frame = int(tt * 12)
        c.drawOval(skia.Rect(x - 170, FLOOR - 20, x + 170, FLOOR + 20), paint(col(30, 15, 25, 80)))
        c.save(); c.translate(x, FLOOR); c.scale(S, S); R.draw_walk(c, frame, 1158); c.restore()
    else:
        if last_swap is None:
            pop.x = 0.82; last_swap = tt                 # turn: quick squash-in
        p = pose_at(tt)
        st = {k: SP[k].update(p[k]) for k in ANG}
        for k in ("hL", "hR", "eyes", "look"):
            st[k] = p[k]
        e = env(tt)
        st["tilt"] = tilt_s.update(p["tilt"] + 16 * (e - env(tt - 0.14)) + 0.8 * math.sin(tt * 0.7))
        st["lean"] = lean_s.update(p["lean"] + 0.5 * math.sin(tt * 0.9))
        st["breath"] = math.sin(tt * 2.1)
        v = vis(tt)
        if v and e > 0.06:
            st["mouth"] = {"O": "O", "E": "E"}.get(v, "A" if e > 0.45 else "mid")
        elif v:
            st["mouth"] = "closed"
        else:
            st["mouth"] = "smile" if p["eyes"] in ("happy", "neutral") else "closed"
        if T[4] <= tt < E[4] + 0.4 and e > 0.06:
            st["mouth"] = "laugh"
        st["blink"] = any(b <= tt < b + 0.12 for b in blinks) and p["eyes"] in ("neutral", "tired", "squint")
        hop = -22 * math.sin(min(1, (tt - T[4] + 0.05) / 0.45) * math.pi) if T[4] - 0.05 <= tt < T[4] + 0.4 else 0
        hy = hop_s.update(hop)
        sx = pop.update(1.0)
        c.drawOval(skia.Rect(540 - 190, FLOOR - 22, 540 + 190, FLOOR + 22), paint(col(30, 15, 25, 80)))
        c.save(); c.translate(540, FLOOR + hy); c.scale(S * sx, S * (2 - sx) * (1 + 0.003 * st["breath"]))
        c.translate(-R.CX, -1164)
        R.draw(c, st)
        c.restore()
    c.restore()
    arr = finish(surf.makeImageSnapshot().toarray())
    cap = skia.Surface.MakeRaster(info); cc = cap.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    for a_, b_, txt in timing:
        if a_ <= tt < b_ + 0.15:
            ws = txt.split(); per = (b_ - a_) / len(ws); i = int((tt - a_) / per) // 3 * 3
            text(cc, " ".join(ws[i:i + 3]).upper(), W / 2, 1760, 74, col(255, 226, 26), stroke=16)
            break
    ca = cap.makeImageSnapshot().toarray().astype(np.float32)
    al = ca[..., 3:4] / 255.0
    arr = (arr * (1 - al) + ca[..., :3]).clip(0, 255).astype(np.uint8)
    proc.stdin.write(arr.tobytes())
proc.stdin.close(); proc.wait(); os.remove(wav)
print("done", round(DUR, 1))
