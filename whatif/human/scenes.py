"""Opening of episode 1 with anatomical, bone-animated characters. scenes.py still <shot> <dir> <sec...> | part <shot> <i> <n> <dir>"""
from motion import *; import kit
kit.outline = lambda o, w=0: o  # no ink: clean Blender look
import opening as op; from opening import car, heli, drop, COLS, FPS
SHOTS = [("stomp", 0, 3.0), ("heli", 3.0, 5.9), ("shoe", 5.9, 8.6), ("arena", 8.6, 12.0), ("door", 12.0, 16.4), ("grow", 16.4, 19.6)]
K = 1.42  # our people are 1.4 high, the sets were built for 2.0
bl = kit.blinkat; cam = kit.cam; shoot = kit.shoot
def talk(t, a, b): return max(0, (.55 + .45 * sin(t * 23)) * abs(sin(t * 13.5 + .6))) if a <= t <= b else 0
def kids(*n): return [Actor(x) for x in n]
def heli_at(h, a, r, z, t, i, wob=0, c=(0, 0)): o, ro, tr = h; o.location = (c[0] + (r + wob) * cos(a), c[1] + r * sin(a), z + .1 * sin(t * 2.3 + i * 2) + wob); o.rotation_euler = (.22, wob * 3 * sin(t * 25), a + pi); ro.rotation_euler[2] = t * 31 + i; tr.rotation_euler[0] = t * 40
def shot_stomp():
    op.city(); P = Actor("jersey"); st = P.stride("Walk") * K; sp = .62; r = random.Random(2); cars = [(car(COLS[i % 7], 1.05), r.choice((-.36, .36)), -3.1 + i * .30, r.uniform(-1, 1)) for i in range(17)]; hs = [heli(), heli("#8F4B3E")]; d = P.clips["Walk"][1]; ph0 = .10
    zs = []
    for i in range(48): P.reset(); P.clip("Walk", d * i / 48); zs.append((P.pos["LeftFoot"].z, P.pos["RightFoot"].z, P.pos["LeftFoot"].y, P.pos["RightFoot"].y))
    hits = []  # moments when a foot lands
    for k in (0, 1):
        for i in range(48):
            if zs[i][k + 2] == min(z[k + 2] for z in zs): [hits.append(((i / 48 + n) * d / sp - ph0 + .06, k)) for n in range(4)]
    hits = sorted(h for h in hits if h[0] > -.2)
    def f(t):
        y = 1.55 - st / d * sp * (t + ph0); im = max([math.exp(-(t - h) * 7) if t >= h else 0 for h, _ in hits] + [0]); P.reset(); P.clip("Walk", t + ph0, speed=sp); P.rot("Spine1", 3 + 4 * im, 0, 0); P.face_to(7 * sin(t * 1.9), 20 - 5 * ease(t - 1.6), 0); P.fingers("Left", .2, .3); P.fingers("Right", .2, .3)
        P.look(gaze=(.45 * sin(t * 2.2), -.55), wide=.5, brow=.5, angry=-.5, open=.22 + .25 * im, width=.75, smile=-.4, blink=bl(t, (1.2, 2.5))); P.apply(0, y, 0, 0, K)
        for i, (c, x, cy, dy) in enumerate(cars):
            z = 0; tu = 0
            for h, k in hits:
                if t >= h: zz, q = drop(t, h + .02, v=1.25 / (1 + abs(cy - y) * .9)); z = max(z, zz); tu += q * dy * .10 / (1 + abs(cy - y))
            c.location = (x + tu * .3, cy + (.25 if x > 0 else -.25) * t, z); c.rotation_euler = (z * 2.2 * dy, z * 3 * dy, (pi if x > 0 else 0) + tu)
        for i, h in enumerate(hs): heli_at(h, t * 1.3 + i * 3, .95, 1.9, t, i, c=(0, y))
        g = ease(seg(t, .5, 2.3)); s = im * .035; cam((.62 - .25 * g + s * sin(t * 70), -2.55 - .75 * g, .13 + .15 * g + s * sin(t * 83)), (.0, lerp(y - .2, y, g), lerp(.62, 1.18, g)), lerp(24, 25, g), roll=lerp(-5, 2.5, g))
    return f
def shot_heli():
    op.city(); P = Actor("jersey"); hs = [heli(), heli("#8F4B3E"), heli("#5A6E3A")]; [h[0].__setattr__("scale", (.9,) * 3) for h in hs]
    def f(t):
        A = lambda i: t * 1.9 + .3 + i * 2.1; a0 = A(0); sw = seg(t, 1.15, 1.75); s2 = seg(t, 1.95, 2.5); wv = lambda q: sin(pi * ease(q)); fx = cos(a0); P.stand(t, spread=.12, sway=1.6)
        H = P.pos["Head"]; ang = ease(seg(t, .9, 1.2))
        if sw > 0: P.arm_to("Left", H + V((.30 + .10 * cos(sw * 9), -.26, .02 + .20 * sin(sw * pi))), w=wv(min(1, sw * 1.0)), palm=(-.4, -1, 0)); P.rot("Spine1", 0, 0, 14 * wv(sw))
        if s2 > 0: P.arm_to("Right", H + V((-.30 - .10 * cos(s2 * 9), -.26, .02 + .20 * sin(s2 * pi))), w=wv(s2), palm=(.4, -1, 0)); P.rot("Spine1", 0, 0, -14 * wv(s2))
        P.fingers("Left", .1, 1); P.fingers("Right", .1, 1); P.plant(); P.face_to(30 * fx, -7 + 6 * sin(a0), 5 * sin(t * 3)); P.look(gaze=(.7 * fx, .25), brow=lerp(.6, -.4, ang), angry=lerp(-.7, 1.0, ang), lid=.12 * ang, wide=.4 * (1 - ang), smile=-.5, open=.35 * wv(sw) + .35 * wv(s2), width=.9, blink=bl(t, (.6, 1.85))); P.apply(0, 0, 0, 0, K)
        for i, h in enumerate(hs): heli_at(h, A(i), .72, 1.62 - .1 * i, t, i, wob=.22 * (wv(sw) if i == 1 else wv(s2) if i == 2 else 0))
        g = t / 2.9; cam((-.65 + .9 * g, -2.75 + .3 * g, 1.28), (.0, 0, 1.40), 37, roll=1.6 * sin(t * 1.3))
    return f
def shot_shoe():
    op.city(); P = Actor("jersey"); r = random.Random(4); cars = [(car(COLS[(i * 3) % 7], 1.05), (-.33, -.12, .1, .3)[i % 4], -1.02 - (i // 4) * .27 - r.uniform(0, .05), r.random() * 6) for i in range(16)]
    def f(t):
        k = ease(seg(t, .35, 1.15)); lift = sin(pi * seg(t, 1.75, 2.35)); tap = max(0, sin(t * 10)) * (t < .4); P.stand(t, spread=.13, sway=.5, crouch=.34 * k); P.hip.y += .10 * k; P.hip.x += .04 * k; P.fk()
        fl = V((.17, .10, P.rest["LeftFoot"].translation.z)); fr = V((-.05, -.34, P.rest["RightFoot"].translation.z + .09 * lift)); P.rot("Spine", 20 * k); P.rot("Spine1", 14 * k); P.rot("Spine2", 8 * k); P.legs_to(fl, fr); P.rot("RightFoot", -9 * tap - 16 * lift, 0, 0)
        for q, s in (("Left", 1), ("Right", -1)): kn = P.pos[q + "Leg"]; P.arm_to(q, kn + V((s * .035, -.045, .055)), w=k, pole=(s * 1., .7, 0), palm=(-s * .2, .5, -1)); P.fingers(q, .3, .5)
        P.face_to(5 * sin(t * 2.4), 8 * k + 10, 7 * sin(t * 2.1) * k); P.look(gaze=(-.05 + .25 * sin(t * 4), -.85), wide=.5 + .4 * (t > 1.7), brow=.7, angry=-.8, open=.18 + .5 * ease(seg(t, 1.6, 1.8)), width=.75, smile=-.6, blink=bl(t, (1.35,))); P.apply(0, 0, 0, 0, K)
        for i, (c, x, y, ph) in enumerate(cars): j = max(0, sin(t * 11 + ph)) * .022 * ((t * 1.6 + ph) % 2 < 1.2); c.location = (x, y - .25 * (1 - ease(seg(t, 0, .4 + i * .02))), j); c.rotation_euler = (j * 3, 0, pi)
        g = t / 2.7; cam((-1.05 + .3 * g, -3.0 + .2 * g, .72), (.0, -.35, lerp(1.0, .52, ease(seg(t, .3, 1.2)))), lerp(50, 32, ease(seg(t, .3, 1.2))), roll=-3)
    return f
def crowd_meshes(n=4):
    out = []
    for w in ("kid1", "kid2", "dax", "kid3", "kid4"):
        a = Actor(w); a.light_weight(); F = []
        for i in range(n):
            t = i / n * 2 * pi; a.stand(i * .4, spread=.1); H = a.pos["Head"]
            for q, s in (("Left", 1), ("Right", -1)): a.arm_to(q, H + V((s * (.20 + .05 * sin(t)), -.06, .26 + .05 * cos(t + s))), palm=(0, -1, 0)); a.fingers(q, .1, .8)
            a.look(smile=1, open=.4 + .4 * abs(sin(t)), brow=.6, blink=1. if i == 2 else 0); a.apply(); F.append(a.bake(w + str(i)))
        a.stand(.3); a.look(wide=1, open=.8, width=.6, brow=1, angry=-.4); H = a.pos["Head"]; [a.arm_to(q, H + V((s * .13, -.17, .02)), palm=(-s, 0, 0)) for q, s in (("Left", 1), ("Right", -1))]; a.apply(); F.append(a.bake(w + "shock")); a.remove(); out.append(F)
    return out
def arena_set():
    """The old arena without its peg crowd."""
    keep = random.Random.__init__; f = op.shot_arena; src = {}; import inspect
    code = inspect.getsource(f).split("    P = Puppet")[0].replace("def shot_arena():", "def _a():"); a = code.index("        for i in range(24):"); b = code.index("    for q in (-1, 1): [obj(\"lp\""); ns = dict(op.__dict__); exec(code[:a] + code[b:], ns); ns["_a"]()
def shot_arena():
    arena_set(); M = crowd_meshes(); r = random.Random(8); crowd = []
    for k in range(6):
        for i in range(24): F = r.choice(M); o = link(bpy.data.objects.new("c", F[0])); o.location = ((i - 11.5) * .62 + r.uniform(-.1, .1), 4.45 + k * .7, .24 + k * .34); o.scale = (.72 * r.uniform(.9, 1.08),) * 3; o.rotation_euler = (0, 0, r.uniform(-.2, .2)); crowd.append((o, F, r.random() * 6, r.uniform(5, 8), o.location.z))
    P = Actor("jersey"); mic = empty(); obj("mb", cone(.017, .023, .15, 16), mat("#2A2833", .4), mic, (0, 0, 0)); obj("mh", ball(.036, 18), mat("#9BA1B0", .35, spec=.8), mic, (0, 0, .088)); W = ((.1, .45), (.5, .85), (.95, 1.3), (1.4, 1.95))
    def f(t):
        tk = max([sin(pi * seg(t, a, b)) ** .6 if a < t < b else 0 for a, b in W]); n = sum(t > a for a, _ in W); sh = ease(seg(t, 2.32, 2.5)); an = sin(pi * seg(t, 2.25, 2.5)); g1 = back(seg(t, 2.5, 2.8)) * .45 * (t > 2.5) + back(seg(t, 2.85, 3.2)) * .55 * (t > 2.85); P.stand(t, spread=.10, sway=2.0 * (1 - sh), grow=1 + 1.0 * g1, arms=1 + .35 * g1, spine=1 + .35 * g1, crouch=.10 * an)
        C = P.pos["Spine2"]; P.rot("Spine1", 3 * tk, 0, 7 * sin(t * 2.1) * (1 - sh)); H = P.pos["Head"]; mp = H + V((-.02, -.215, -.045)); hand = mp + V((-.035, -.015, -.065)); P.face_to(12 * sin(t * 2.0) * (1 - sh), -4 * tk + 16 * sh, 6 * sin(t * 2.9) * (1 - sh)); ges = [V((.34, -.16, -.10)), V((.38, -.10, .02)), V((.26, -.30, -.12)), V((.42, -.06, .10))][max(0, n - 1)]; prev = [V((.24, -.10, -.32)), V((.34, -.16, -.10)), V((.38, -.10, .02)), V((.26, -.30, -.12)), V((.42, -.06, .10))][max(0, n - 1)]; a0 = W[max(0, n - 1)][0]; gk = back(seg(t, a0, a0 + .22))
        P.arm_to("Right", hand.lerp(P.pos["Spine2"] + V((-.36, -.12, .06)), sh), palm=(.6, -.3, 0)); P.fingers("Right", .85, 0, .9); P.arm_to("Left", (P.pos["Spine2"] + prev.lerp(ges, gk) + V((0, 0, .06))).lerp(P.pos["Spine2"] + V((.36, -.12, .06)), sh), palm=(-.3, -.6, .8)); P.fingers("Left", .12, .8)
        P.look(gaze=(.35 * sin(t * 2.0) * (1 - sh), -.8 * sh), lid=.26 * (1 - sh), low=.12 * (1 - sh), wide=sh, brow=lerp(.1, 1, sh), angry=-.4 * sh, smile=.9 * (1 - sh), side=.7 * (1 - sh), open=lerp(tk * .75, .9, sh), width=lerp(1, .65, sh), blink=bl(t, (.42, 1.36, 2.3))); P.apply(0, 0, 0, 0, K); hw = P.pos["RightHand"] + P.g["RightHand"] @ (P.rest["RightHandMiddle1"].translation - P.rest["RightHand"].translation) * .8; mic.location = (hw + V((.012, -.015, .035))) * K; mic.scale = (K,) * 3; d = (P.pos["Head"] + V((0, -.12, .05)) - hw).normalized() if sh < .5 else V((.1, -.3, 1)).normalized(); mic.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        for o, F, ph, v, z in crowd:
            if sh > .5: o.data = F[4]; o.location.z = z + max(0, sin(t * 9 + ph)) * .02
            else: a = t * v + ph; o.data = F[int(a / pi * 2) % 4]; o.location.z = z + abs(sin(a)) * .09
        g = ease(t / 2.3); u = ease(seg(t, 2.4, 3.1)); cam((-1.15 + 1.0 * g, -3.1 + .45 * g - 1.7 * u, 1.1 - .2 * u), (0, 0, 1.18 + .42 * u), 36 - 6 * u, roll=2 - 3 * g)
    return f
def shot_door():
    import inspect; code = inspect.getsource(op.shot_door).split("    P = Puppet")[0].replace("def shot_door():", "def _d():") + "    return D\n"; ns = dict(op.__dict__); exec(code, ns); D = ns["_d"](); P, A, B, C = kids("hero", "priya", "kid1", "kid2"); dW = P.clips["Walk"][1]; sp = 1.18; v = P.stride("Walk") * K / dW * sp; T0 = .35; T1 = 3.35; yE = -.75
    def f(t):
        D.rotation_euler[2] = -back(seg(t, .2, .75)) * rad(108); tw = min(t, T1); y = yE + v * (T1 - tw); k = ease(seg(t, T1 - .18, T1 + .22)); P.reset(); push = 1 - ease(seg(t, .55, 1.0)); q = max(0, t - T1)
        if k < 1: P.clip("Walk", t, speed=sp)
        if k > 0:
            g0, h0 = {n: x.copy() for n, x in P.g.items()}, P.hip.copy(); P.stand(t, sway=1.2)
            if k < 1: P.g = {n: g0[n].slerp(P.g[n], k) for n in P.g}; P.hip = h0.lerp(P.hip, k); P.fk()
        else: P.stretch = {}
        w = ease(seg(t, T1 - .1, T1 + .2)); H = P.pos["Head"]; P.arm_to("Right", H + V((-.30 + .07 * sin(q * 15), -.10, .16)), w=w, palm=(.1, -1, 0)); 
        if push > 0 and t > .1: P.arm_to("Right", P.pos["Spine2"] + V((-.12, -.36, .05)), w=push, palm=(0, -1, 0))
        P.fingers("Right", .08, 1); P.fingers("Left", .3, .1); P.face_to(16 * sin(t * 2.1) * (1 - w), -3, 6 * w * sin(t * 4)); P.look(gaze=(.6 * sin(t * 2.1) * (1 - w), 0), smile=1, open=.25 + .45 * w, brow=.4, low=.25, blink=bl(t, (1.3, 2.9))); P.apply(0, y, 0, 0, K)
        for p, x, yy, s, base in ((A, -1.12, .55, 0, 62), (B, 1.2, .95, 2, -62), (C, 1.15, 2.0, 4, -66)):
            n = ease(seg(t, T1 - (yy - yE) / v - 1.25, T1 - (yy - yE) / v - .85)); a = math.degrees(math.atan2(0 - x, -(y - yy))); a = max(-150, min(150, a)); p.stand(t + s, sway=1.6); H = p.pos["Head"]; q_ = "Left" if x < 0 else "Right"; sg = 1 if x < 0 else -1; body = base; p.face_to(max(-70, min(70, a - body)), 0, 4 * sin(t * 1.7 + s), k=.5); H = p.pos["Head"]; p.arm_to(q_, H + V((sg * (.27 + .06 * sin(t * 13 + s)), -.12, .10)), w=n, palm=(0, -1, 0)); p.fingers(q_, lerp(.3, .08, n), n); p.look(gaze=(max(-1, min(1, (a - body) / 90)) * .4, 0), smile=.4 + .6 * n, open=.5 * n * (.6 + .4 * sin(t * 9 + s)), brow=.5 * n, blink=bl(t, (.7 + s * .3, 2.6 + s * .15))); p.apply(x, yy, 0, body, K * (1, .97, .95)[s // 2])
        g = ease(t / 4.4); cam((.3 - .3 * g, lerp(-2.4, -4.0, g), lerp(1.30, 1.42, g)), (0, lerp(2.0, yE, g), lerp(1.25, 1.2, g)), 31, roll=1.2 * sin(t))
    return f
LZ = 3.18; TOP = {}
def shot_grow():
    op.hall(); P, A = kids("hero", "priya"); hx, hy = -.42, -.8; pv = empty(None, (hx, hy - .05, 3.15)); obj("cord", cone(.012, .012, .34, 8), mat("#33313D"), pv, (0, 0, -.17)); obj("hl", lathe([(.30, -.16), (.28, -.10), (.16, .0), (.05, .06), (.02, .08)], 32), mat("#E8453C", .4), pv, (0, 0, -.36)); obj("bu", ball(.075, 16), mat("#FFF3C0", emit=7), pv, (0, 0, -.46)); G = ((.75, .20), (1.40, .24), (1.95, .30))
    def f(t):
        g = imp = 0
        for t0, a in G:
            if t > t0: q = t - t0; g += a * (1 + .5 * math.exp(-q * 8) * sin(q * 24)) * min(1, q / .10); imp = max(imp, math.exp(-q * 6))
        an = max([sin(pi * seg(t, t0 - .16, t0 + .02)) for t0, _ in G]); bk = max(0, t - 2.07); sc = ease(seg(t, .72, .95)); hd = ease(seg(t, 2.15, 2.45)); P.stand(t, spread=.09 + .03 * sc, sway=1.6 * (1 - sc), grow=1 + 1.25 * g, arms=1 + .55 * g, spine=1 + .5 * g, crouch=.09 * an + .075 * back(min(1, bk / .16)) * (bk > 0)); S = P.pos["Spine2"]
        P.arm_to("Left", S + V((.17 + .05 * sin(t * 8), -.33, .02 + .05 * sin(t * 11))), w=1 - sc, palm=(-.3, 0, 1)); P.arm_to("Right", S + V((-.26, -.20, -.12)), w=.8 * (1 - sc), palm=(.4, -.3, .8))
        for q, s in (("Left", 1), ("Right", -1)):
            P.arm_to(q, P.pos["Spine2"] + V((s * (.40 + .05 * imp), -.10, -.06 + .16 * imp)), w=sc * (1 - hd), palm=(0, -.4, -1))
            if hd: P.arm_to(q, P.pos["Head"] + V((s * .15, -.02, .33)), w=hd, pole=(s * 1, .1, -.3), palm=(-s * .3, 0, -1))
            P.fingers(q, lerp(.15, .05, sc), .3 + .7 * sc)
        P.face_to(lerp(30, 5 * sin(t * 7), sc), 0 if t < .72 else (24 if t < 1.85 else -8 * (1 - hd) + 14 * hd), 5 * sin(t * 6) * sc); tk = talk(t, 0, .62)
        P.look(gaze=(.5, 0) if t < .72 else (0, -.85) if t < 1.85 else (0, .7 * (1 - hd)) if t < 2.4 else (.7, -.5), lid=.28 * (1 - sc), low=.15 * (1 - sc), wide=sc * (1 - hd), brow=lerp(.1, 1, sc), angry=-.6 * sc, smile=lerp(.9, -.4, sc), side=.8 * (1 - sc), open=tk * .6 if t < .7 else .55 + .4 * imp if t < 2.1 else .35, width=lerp(1, .7, sc), blink=max(bl(t, (.25, 1.28)), 1 if 2.08 < t < 2.3 else 0)); P.apply(hx, hy, 0, lerp(24, 6, sc), K); top = (P.pos["Head"].z + .34) * K; TOP[round(t, 3)] = top
        pv.location.z = LZ; pv.rotation_euler = (.75 * math.exp(-bk * 1.1) * sin(bk * 7.5) if bk else 0, .3 * math.exp(-bk * 1.1) * sin(bk * 9) if bk else 0, 0); r = ease(seg(t, .95, 1.25)); A.stand(t + 1, sway=1.4, crouch=.03 * r); A.rot("Spine", -7 * r, 0, 0); S = A.pos["Spine2"]
        for q, s in (("Left", 1), ("Right", -1)): A.arm_to(q, A.pos["Head"] + V((s * .125, -.175, .05)), w=r, palm=(-s, .2, 0)); A.fingers(q, lerp(.25, .15, r), .6 * r)
        if r < 1: A.arm_to("Right", S + V((-.10, -.20, -.13)), w=(1 - r), palm=(0, .6, 0)); A.arm_to("Left", S + V((.10, -.22, -.11)), w=(1 - r), palm=(0, .6, 0))
        up = -8 * r - 16 * ease(seg(t, 1.9, 2.3)) - 6 * ease(seg(t, 1.3, 1.6)); A.face_to(-14, up, 5 * sin(t * 2)); A.plant(); A.look(gaze=(-.4, .25 * r + .35 * ease(seg(t, 1.3, 1.6))), lid=.3 * (1 - ease(seg(t, .75, .9))), wide=r, brow=lerp(-.2, 1, r), angry=-.4 * r, smile=-.1, open=.8 * r, width=.7, blink=bl(t, (.45, 1.7))); A.apply(.72, -.45, 0, -34, K)
        u = ease(seg(t, .7, 2.2)); cam((.15 + .15 * u, -4.0 - 1.35 * u, 1.35 + .05 * u), (.12, -.7, 1.18 + .42 * u), 34 - 4 * u, roll=1.2 * sin(t * 1.4) + imp * .8 * sin(t * 60))
    return f
if __name__ == "__main__":
    n = sys.argv[2]; a, b = [(x[1], x[2]) for x in SHOTS if x[0] == n][0]; F = globals()["shot_" + n]()
    if sys.argv[1] == "still":
        for t in sys.argv[4:]: F(float(t)); shoot("%s/s_%s_%s.png" % (sys.argv[3], n, t))
    else:
        i, k, d = int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; f0, f1 = round(a * FPS), round(b * FPS)
        for fr in range(f0 + i, f1, k):
            p = "%s/f%04d.png" % (d, fr)
            if not os.path.exists(p): F((fr - f0) / FPS); shoot(p)
        print("done", n, i)
