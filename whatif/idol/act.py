"""Acting: every control runs through its own spring, so bodies overshoot and settle; eyes lead, head follows, chest last."""
import math, numpy as np; from idol import V, Q, sin, cos, pi, rad
DT = 1 / 24
F = dict(gx=(9, .9), gy=(9, .9), yaw=(2.3, .62), pitch=(2.6, .6), roll=(2.1, .6), twist=(1.5, .65), lean=(1.6, .6), side=(1.3, .7), hx=(1.2, .8), crouch=(2.4, .55), shrug=(3., .6), scale=(3.4, .34))
class Live:
    def __init__(s, idol, keys, at, yaw=0, seed=1, talk=None):
        s.a = idol; s.at = at; s.yaw = yaw; s.r = np.random.RandomState(seed); s.x = {}; s.keys = sorted(keys, key=lambda k: k[0]); s.talk = talk; s.ph = seed * 1.7; s.blinks = []; t = .6 + s.r.rand(); 
        while t < 60: s.blinks.append(t); t += s.r.uniform(1.6, 3.6)
        s.sac = [(i * .55 + s.r.uniform(0, .3), s.r.normal(0, .035), s.r.normal(0, .025)) for i in range(120)]; g = 0
        for t, k in s.keys: # people blink when they shift their gaze
            if "gx" in k and abs(k["gx"] - g) > .3: s.blinks.append(t + .02)
            g = k.get("gx", g)
    def now(s, t):
        o = {}
        for u, k in s.keys:
            if u <= t + 1e-6: o.update(k)
        return o
    def sp(s, n, target, f, z):
        x, v = s.x.get(n, (np.array(target, float), np.zeros_like(np.array(target, float)))); w = 2 * pi * f
        for _ in range(6): v = v + (w * w * (np.array(target, float) - x) - 2 * z * w * v) * DT / 6; x = x + v * DT / 6
        s.x[n] = (x, v); return x
    def step(s, t, dt=1, ease=True):
        a, k, p = s.a, s.now(t), s.ph; g = lambda n, d=0.: float(s.sp(n, k.get(n, d), *F.get(n, (5, .8)))); br = sin(t * 2.4 + p); sl = sin(t * .9 + p); n2 = sin(t * 1.7 + 2 * p) * .6 + sin(t * 2.9 + p) * .4
        a.stand(t + p, spread=k.get("spread", .095), sway=1.3, turn=k.get("turn", 12), crouch=g("crouch")); a.hip = a.hip + V((g("hx") + .010 * sl, 0, 0)); a.fk(); a.plant(); [a.rot(q + "Foot", 0, 0, e * k.get("turn", 12)) for q, e in (("Left", 1), ("Right", -1))]
        lean, side, tw = g("lean"), g("side"), g("twist"); a.rot("Spine", lean * .5 + .8 * br, side * .5 + 1.2 * sl, tw * .3); a.rot("Spine1", lean * .3, side * .3, tw * .3); a.rot("Spine2", lean * .2 - 1.1 * br, side * .2, tw * .4 + 1.2 * n2); sh = g("shrug") + .10 * br; a.rot("LeftShoulder", 0, -16 * sh, 0); a.rot("RightShoulder", 0, 16 * sh, 0)
        yaw, pit, rol = g("yaw"), g("pitch"), g("roll"); tk = s.talk(t) if s.talk else dict(A=0, O=0, E=0, amp=0); nod = float(s.sp("nod", tk["amp"], 3.2, .5)); a.face_to(yaw + 1.6 * n2, pit - lean * .6 + 4.5 * nod + 1.0 * br * .4, rol + 1.3 * sl + 2 * nod * sin(t * 3 + p))
        for q, e in (("Left", 1), ("Right", -1)):
            h = k.get("hand" + q[0]); w = float(s.sp("w" + q[0], 1. if h else 0., 3., .75)); H = s.x.get("last" + q[0])
            if h: s.x["last" + q[0]] = H = h
            if H and w > .01:
                pl = H[2] or (e, .2, -.7); tgt = V(s.sp("h" + q[0], a.pos[H[0]] + V(H[1]), 2.3, .66)) + V((.006 * sin(t * 3.1 + e), .004 * br, .008 * sin(t * 2.3 + p + e) + .012 * nod)); pm = s.sp("p" + q[0], H[3] or (0, .6, -.6), 3.2, .85); a.arm_to(q, tgt, w=min(1, max(0, w)), pole=tuple(s.sp("e" + q[0], pl, 3.0, .85)), palm=tuple(pm)); c = float(s.sp("c" + q[0], H[4] if len(H) > 4 else .3, 4., .8)); 
                cur = (a.g[q + "Hand"] @ V((e, 0, 0))).normalized(); up = V(s.sp("u" + q[0], H[6] if len(H) > 6 else (e, 0, .01), 3.2, .85)); k6 = float(s.sp("k" + q[0], .8 if len(H) > 6 else 0., 3.2, .85)); full = cur.rotation_difference(up.normalized()); a._down(q + "Hand", Q().slerp(full, min(1, max(0, k6)) * min(1, max(0, w))))
                a.fingers(q, c + .05 * sin(t * 2 + e) + .1 * nod, H[5] if len(H) > 5 else .2, .2); H = None
            else: a.fingers(q, .26 + .05 * sin(t * 1.3 + p + e), .1, .2)
        j = max((x for x in s.sac if x[0] <= t), default=(0, 0, 0), key=lambda x: x[0]); gx, gy = g("gx") + j[1], g("gy") + j[2]; b = max([0] + [max(0, 1 - abs(t - u - .04) / .10) for u in s.blinks]) if not k.get("noblink") else 0
        face = {}
        for n in ("smile", "laugh", "brow", "angry", "sad", "wide", "joy", "lid", "O", "open", "E", "wince"): face[n] = max(-1, float(s.sp("f_" + n, k.get(n, 0.), 6.5, .62)))
        quiet = 1 - .75 * min(1, tk["amp"] * 2); f = face; m = {"Fcl_MTH_A": f["open"] * quiet + tk["A"], "Fcl_MTH_O": f["O"] * quiet + tk["O"], "Fcl_MTH_E": f["E"] * quiet + tk["E"], "Fcl_MTH_Fun": max(0, f["smile"]) * (1 - .5 * tk["amp"]), "Fcl_MTH_Sorrow": max(0, -f["smile"]) * quiet, "Fcl_MTH_Joy": f["laugh"] * quiet, "Fcl_BRW_Surprised": max(0, f["brow"] + .35 * nod), "Fcl_BRW_Angry": max(0, f["angry"]), "Fcl_EYE_Angry": max(0, f["angry"]) * .6, "Fcl_BRW_Sorrow": max(0, f["sad"]), "Fcl_EYE_Sorrow": max(0, f["sad"]) * .5, "Fcl_EYE_Surprised": max(0, f["wide"]) * (1 - b), "Fcl_EYE_Joy": min(1, max(0, f["joy"])), "Fcl_BRW_Joy": max(0, f["joy"]) * .6, "Fcl_EYE_Close": min(1, max(b * (1 - min(1, max(0, f["joy"]))), f["lid"], f["wince"]))}
        a.look(gaze=(gx, gy)); a.m = {q: x for q, x in m.items() if abs(x) > .004}; sc = float(s.sp("scale", k.get("scale", 1.), *F["scale"])); a.apply(*s.at, s.yaw, sc, dt=dt); return sc
class Talk:
    """Mouth shapes from the sound itself: loudness opens the jaw, brightness chooses wide or round lips."""
    def __init__(s, lines, SR=24000):
        s.fr = {}
        for t0, x in lines:
            n = SR // 24; k = len(x) // n + 1
            for i in range(k):
                w = x[i * n:(i + 1) * n + n // 2]
                if len(w) < 200: continue
                e = float(np.sqrt((w ** 2).mean())); sp = np.abs(np.fft.rfft(w * np.hanning(len(w)))); f = np.fft.rfftfreq(len(w), 1 / SR); lo = sp[(f > 250) & (f < 900)].sum(); hi = sp[(f > 1400) & (f < 3200)].sum(); s.fr[round(t0 * 24) + i] = (min(1, e / .13), hi / (lo + hi + 1e-6))
    def __call__(s, t):
        q = t * 24; i = round(q); v = [s.fr.get(j, (0, .3)) for j in (i - 1, i, i + 1)]; amp = .2 * v[0][0] + .55 * v[1][0] + .25 * v[2][0]; br = sum(x[1] for x in v) / 3; e = min(1, max(0, (br - .24) / .22)); return dict(amp=amp, A=amp * .72 * (1 - .5 * e), O=amp * .60 * max(0, 1 - e * 1.8), E=amp * .75 * e)
