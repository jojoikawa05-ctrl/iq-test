#!/usr/bin/env python3
"""Adult-animation-style rig test: walk-in with planted feet, head turns, bendy arm acting,
viseme lip sync, jittery pupils, squash/stretch jump. 1080x1920."""
import math, os, re, sys
import numpy as np
import skia
from scene_common import (W, H, FPS, build_audio, mouth_env, write_audio, room_picture, room_live,
                          caption_chunks, finish, encoder, Spring, smooth, back_out, clamp)
from rig import paint, col, text
from hero_rm import HeroRM

OUT = sys.argv[1] if len(sys.argv) > 1 else "rm_test.mp4"
timing, voice, DUR0 = build_audio(start=3.2)
T = {k: v[0] for k, v in timing.items()}; E = {k: v[1] for k, v in timing.items()}
DUR = DUR0
env = mouth_env(voice)
wav = OUT + ".wav"
write_audio(wav, voice, DUR, timing)
chunks = caption_chunks(timing)
WORDS = []
for key, (st_, en_, txt) in timing.items():
    ws = txt.split(); tot = sum(len(w) + 1 for w in ws); t = st_
    for w in ws:
        d = (en_ - st_) * (len(w) + 1) / tot
        v = re.findall(r"[aeiou]", w.lower())
        WORDS.append((t, t + d, {"o": "O", "u": "O", "e": "E", "i": "E"}.get(v[0] if v else "a", "A"))); t += d
vis = lambda t: next((v for a, b, v in WORDS if a <= t < b), "A")

# ------------------------------------------------------------------ acting beats
SH = -760   # shoulder height (local)
IDLE = dict(handL=(-140, -430), handR=(140, -430), gestL="open", gestR="open", eye="norm", mouth="smile",
            brow=0.0, lid=0.0, turn=0.0, look_x=0.0, look_y=0.0, elbowL=1, elbowR=1)
BEATS = [
    (0.0, dict(turn=0.75, mouth="smile")),
    (2.5, dict(turn=0.3)),
    (2.9, dict(turn=0.0)),
    (T["wait"] - 0.1, dict(handL=(-130, -720), handR=(130, -720), eye="shock", mouth="shock", brow=1.0, turn=-0.15)),
    (T["smarter"], dict(handR=(260, -640), gestR="point", handL=(-150, -440), brow=-1.0, lid=0.35, mouth="talk", turn=0.25, look_x=0.3)),
    (E["smarter"] + 0.1, dict(handL=(-200, -500), handR=(200, -500), gestL="fist", gestR="fist", elbowL=-1, elbowR=-1,
                              brow=-1.0, lid=0.4, mouth="frown", turn=0.0)),
    (T["ha"], dict(handL=(-90, -560), handR=(90, -560), gestL="open", gestR="open", eye="happy", mouth="laugh", brow=0.8, turn=-0.2)),
    (T["okay"], dict(handR=(170, -950), gestR="point", elbowR=-1, handL=(-140, -440), eye="norm", mouth="talk", brow=0.5, lid=0.15, turn=0.35)),
    (E["okay"], dict(handR=(30, -830), gestR="fist", handL=(-30, -620), gestL="fist", elbowL=-1, mouth="smirk", brow=0.3,
                     look_x=0.7, look_y=-0.8, turn=-0.4)),
    (T["go"], dict(handR=(170, -1020), gestR="fist", handL=(-160, -470), mouth="talk", brow=1.0, eye="norm", turn=0.1)),
]
def beat_at(t):
    st = dict(IDLE)
    nxt = None
    for t0, d in BEATS:
        if t >= t0:
            st.update(d)
        elif nxt is None:
            nxt = t0
    return st, nxt

# ------------------------------------------------------------------ walk (planted feet)
X0, X1, WALK_END = -250.0, 540.0, 2.6
STRIDE = 230.0
def root_x(t):
    return X0 + (X1 - X0) * smooth(t / WALK_END)
def feet(t, walk):
    x = root_x(t)
    out = []
    for side, off in ((-1, 0.0), (1, 0.5)):
        u = (x / STRIDE + off) % 1.0; n = math.floor(x / STRIDE + off)
        if u < 0.5:
            wfx, lift = (n + 0.25 - off) * STRIDE, 0.0
        else:
            k = smooth((u - 0.5) / 0.5)
            wfx = (n + 0.25 - off) * STRIDE + k * STRIDE; lift = math.sin(math.pi * k) * 50
        idle_fx = x + side * 62
        fx = idle_fx * (1 - walk) + (wfx + side * 40) * walk
        out.append((fx - x, -lift * walk))
    return out

hero = HeroRM()
pic = room_picture()
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surf = skia.Surface.MakeRaster(info)
proc = encoder(OUT, wav)
sp = {k: Spring(v, 130, 0.45) for k, v in dict(Lx=-140, Ly=-430, Rx=140, Ry=-430).items()}
turn_s, rot_s, lean_s, sway_s = Spring(0.75, 60, 0.7), Spring(0, 90, 0.45), Spring(0, 70, 0.5), Spring(0, 50, 0.25)
jump_s, squash_s, walk_s = Spring(0, 170, 0.45), Spring(1, 160, 0.35), Spring(1, 40, 1.0)
rng = np.random.default_rng(2)
jit = (0, 0)
blinks = [1.6, T["smarter"] + 0.4, T["okay"] + 0.9, DUR - 0.8]
FLOOR = 1780
S = 1.18
prev_x = root_x(0)
for fi in range(int(DUR * FPS)):
    t = fi / FPS
    st, nxt = beat_at(t)
    # anticipation before each beat: hands dip back slightly
    if nxt is not None and nxt - 0.1 <= t < nxt:
        for k in ("handL", "handR"):
            st[k] = (st[k][0], st[k][1] + 25)
    x = root_x(t)
    walk = walk_s.update(1.0 if t < WALK_END - 0.15 else 0.0)
    fL, fR = feet(t, clamp(walk))
    st["footL"], st["footR"] = fL, fR
    st["dir"] = 1
    st["hip_y"] = -10 * clamp(walk) * abs(math.cos(math.pi * x / STRIDE * 2)) + math.sin(t * 2.2) * 2
    swing = 26 * clamp(walk) * math.sin(2 * math.pi * x / STRIDE)
    hl, hr = st["handL"], st["handR"]
    st["handL"] = (sp["Lx"].update(hl[0] + swing + 4 * math.sin(t * 1.2)), sp["Ly"].update(hl[1] + 4 * math.sin(t * 1.5)))
    st["handR"] = (sp["Rx"].update(hr[0] - swing - 4 * math.sin(t * 1.2)), sp["Ry"].update(hr[1] + 4 * math.sin(t * 1.4 + 1)))
    st["turn"] = turn_s.update(st["turn"])
    e = env(t)
    st["open"] = e; st["vis"] = vis(t)
    if st["mouth"] == "talk" and e < 0.05 and t < T["go"]:
        st["mouth"] = "flat" if st["brow"] < 0 else "smile"
    st["head_rot"] = rot_s.update(25 * (e - env(t - 0.12)) + 2 * math.sin(t * 0.7) + (6 if T["ha"] <= t < E["ha"] + 0.3 else 0))
    st["hair_sway"] = sway_s.update(-rot_s.v * 0.6)
    st["breath"] = math.sin(t * 2.2)
    lean_t = 4 * clamp(walk) + (-5 if T["wait"] - 0.1 <= t < E["wait"] + 0.2 else 0) + (-4 if T["ha"] <= t < E["ha"] + 0.3 else 0)
    st["lean"] = lean_s.update(lean_t)
    # jumps: laugh hops + 'Go!' jump with anticipation
    j = 0.0; sq = 1.0
    if T["ha"] <= t < E["ha"] + 0.3:
        j = -30 * abs(math.sin((t - T["ha"]) * 10))
    if T["go"] - 0.12 <= t < T["go"] + 0.55:
        k = t - (T["go"] - 0.12)
        if k < 0.12:
            j, sq = 26 * math.sin(k / 0.12 * math.pi / 2), 0.9
        else:
            u = (k - 0.12) / 0.43
            j, sq = -110 * math.sin(math.pi * min(1, u)), 1.08 if u < 0.5 else 1.0
    jy = jump_s.update(j); st["squash"] = squash_s.update(sq)
    # pupils shimmer (re-drawn every 3 frames like hand-timed animation)
    if fi % 3 == 0:
        jit = (rng.uniform(-1.6, 1.6), rng.uniform(-1.2, 1.2))
    st["jit"] = jit
    st["blink"] = 1.0 if any(b <= t < b + 0.12 for b in blinks) and st["eye"] not in ("happy",) else 0.0

    c = surf.getCanvas(); c.clear(skia.ColorBLACK)
    z = 1.0 + 0.25 * smooth((t - 2.6) / 1.2) + (0.3 if T["wait"] <= t < E["wait"] + 0.2 else 0) * back_out((t - T["wait"]) / 0.2)
    if t >= T["okay"]:
        z += 0.15 * smooth((t - T["okay"]) / 2)
    fx = clamp(x, 540 - 200, 540 + 200)
    fy = 1100 - 160 * smooth((t - 2.6) / 1.2)
    hw, hh = W / 2 / z, H / 2 / z
    fx, fy = clamp(fx, hw, W - hw), clamp(fy, hh, H - hh)
    if T["ha"] <= t < T["ha"] + 0.25:
        fx += math.sin(t * 80) * 5
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
    c.drawPicture(pic); room_live(c, t)
    k = 1 + jy / 300
    c.drawOval(skia.Rect(x - 170 * k, FLOOR - 20, x + 170 * k, FLOOR + 20), paint(col(30, 15, 25, 70)))
    c.save(); c.translate(x, FLOOR + jy); c.scale(S, S)
    hero.draw(c, st)
    c.restore(); c.restore()
    arr = finish(surf.makeImageSnapshot().toarray())
    cap = skia.Surface.MakeRaster(info); cc = cap.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    for a_, b_, s_ in chunks:
        if a_ <= t < b_ + 0.12:
            text(cc, s_.upper(), W / 2, 1660, 78, col(255, 226, 26), stroke=16, alpha=0.45 if t - a_ < 0.1 else 1.0)
            break
    ca = cap.makeImageSnapshot().toarray().astype(np.float32)
    al = ca[..., 3:4] / 255.0
    arr = (arr * (1 - al) + ca[..., :3]).clip(0, 255).astype(np.uint8)
    proc.stdin.write(arr.tobytes())
proc.stdin.close(); proc.wait(); os.remove(wav)
print("done", round(DUR, 1))
