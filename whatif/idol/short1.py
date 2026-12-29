"""Vertical short 1, 'Every lie makes you taller' (1080x1920). Kai is YOU; every lie is bigger than the last.
python short1.py voice | still <shot> <folder> <sec...> | part <i> <n> <folder>"""
import sys, os, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import numpy as np; OUT = os.path.join(HERE, "out"); FPS = 24; SR = 24000; os.makedirs(OUT, exist_ok=True)
NAR, KAI, MINA, LEO, RUBY = ("am_michael", 1.10), ("am_puck", 1.08), ("af_bella", 1.10), ("am_fenrir", 1.12), ("af_heart", 1.06)
LINES = dict(
    hook=("n", "What if you grew every time you lied?", NAR),
    ask=("mina", "Did you study for the test?", MINA), lie1=("kai", "Of course I did!", KAI), one=("n", "One lie. One size up.", NAR),
    why=("mina", "Why are you taller?!", MINA), shoes=("kai", "Uhh... new shoes?", ("am_puck", .98)),
    fun=("n", "Okay. This is kind of amazing.", NAR), eat=("leo", "Bro! What do you eat?!", LEO), veg=("kai", "Just vegetables!", KAI),
    mom=("mom", "Honey, did you clean your room?", ("af_nicole", 1.18)), clean=("kai", "Spotless!", KAI),
    sing=("ruby", "Be honest. Can I sing?", RUBY), angel=("kai", "Like an angel!", KAI), bigger=("n", "But every lie is bigger than the last.", NAR),
    truth=("mina", "Kai! Just tell the truth!", MINA), fine=("kai", "I'm totally fine!", KAI),
    alone=("n", "Up here, there's nobody left to lie to. There's nobody left at all.", ("am_michael", .98)), sorry=("kai", "I didn't study. I was scared you'd laugh at me.", ("am_puck", .92)),
    okay=("mina", "It's okay. I would never lie to you.", ("af_bella", 1.0)), end=("kai", "Uhh... Mina?", ("am_puck", 1.0)))
def voice(n):
    p = os.path.join(OUT, "s1_" + n + ".npy")
    if not os.path.exists(p):
        import voice as vo; vo.VOICES["_s1" + n] = LINES[n][2]; x = vo.tts(LINES[n][1], "_s1" + n, OUT); a = np.nonzero(np.abs(x) > .012)[0]; np.save(p, x[max(0, a[0] - 480):a[-1] + 1900])
    return np.load(p)
D_ = {n: len(voice(n)) / SR for n in LINES}
def plan(*rows):
    """row: shot, pause before, [line, pause after]..."""
    out = []
    for n, t, *ls in rows:
        L = []
        for ln, gap in ls: L.append((ln, round(t, 3))); t += D_[ln] + gap
        out.append((n, round(t * FPS) / FPS, L))
    return out
SH = plan(("hook", .10, ("hook", .30)), ("ask", .15, ("ask", .30)), ("lie1", .12, ("lie1", .30)), ("pop", .60, ("one", .30)), ("why", .10, ("why", .15)), ("shoes", .15, ("shoes", 1.35)),
          ("gym", .10, ("fun", .10), ("eat", .12), ("veg", 1.25)), ("mom", .30, ("mom", .28), ("clean", .85)), ("sing", .10, ("sing", .12)), ("yard", .10, ("angel", .55), ("bigger", .35)), ("truth", .10, ("truth", .12)), ("fine", .15, ("fine", 1.2)),
          ("alone", .50, ("alone", .45)), ("sorry", .20, ("sorry", .6)), ("fall", 1.25), ("okay", .75, ("okay", 1.15), ("end", .35)))
START = {}; _t = 0
for n, d, l in SH: START[n] = _t; _t += d
TOTAL = _t; LEN = {n: d for n, d, _ in SH}; AT = {ln: t for _, _, l in SH for ln, t in l}
if __name__ == "__main__" and sys.argv[1] == "voice":
    for n, d, l in SH: print("%6.2f %5.2f %-6s %s" % (START[n], d, n, [(a, b, round(D_[a], 2)) for a, b in l]))
    print("TOTAL", round(TOTAL, 2), "frames", round(TOTAL * FPS)); sys.exit()

import idol, cast, stage, lie, act; from idol import *; from stage import cam, flat, box, veil; from act import Live, Talk; from lie import ez, seg, lerp, hall, plane, ball, Drop, Puff, BACK, POCK, NECK, FACE, OPENH, SHRUG
def talker(shot, who): return Talk([(t, voice(n)) for n, t in next(l for m, _, l in SH if m == shot) if LINES[n][0] == who])
class Star(Live):
    """Live actor with a painted shadow under the feet."""
    ground = True
    def step(s, t, dt=1):
        sc = super().step(t, dt)
        if s.ground:
            if not hasattr(s, "sh"): m = veil("#6A5596", .42); s.sh = [plane([(q * cos(a), .62 * q * sin(a), 0) for a in np.linspace(0, 2 * pi, 40, endpoint=False)], m) for q in (.30, .37)]; [setattr(o, "visible_shadow", False) for o in s.sh]
            for i, o in enumerate(s.sh): o.location = (s.at[0] + .07 * sc, s.at[1] + .05 * sc, .024 + .003 * i); o.scale = (sc, sc, 1); o.rotation_euler = (0, 0, rad(20))
        return sc
def who(name, shot, keys, at=(0, 0, 0), yaw=0, seed=5, ground=None): k = Star(Idol(name), [(-9, keys[0])] + keys[1:], at, yaw, seed, talker(shot, name)); k.ground = shot not in ("fine", "alone", "sorry", "fall"); return k
HEAD = lambda c=.3: dict(handL=("Head", (.115, -.045, .185), (1, 0, .3), (0, .2, -1), c), handR=("Head", (-.115, -.045, .185), (-1, 0, .3), (0, .2, -1), c))
OPEN = lambda x=.25, z=-.17: dict(handL=OPENH(x, z), handR=OPENH(-x, z)); SHR = dict(handL=SHRUG(.34), handR=SHRUG(-.34)); POCKS = dict(handL=POCK["L"], handR=POCK["R"])
def spring(f, z): act.F["scale"] = (f, z)
def shake(t, t0, a, k=7): return a * math.exp(-max(0, t - t0) * k) * (t > t0)
def b(c, sz, m, sh=True): o = box(c, sz, m); o.visible_shadow = sh; return o
# ---- places --------------------------------------------------------------------------------------------------------
def cloud(c, size, seed, m, n=7):
    r = np.random.RandomState(seed); out = []
    for i in range(n): a = r.uniform(-1, 1); o = ball((0, 0, 0), size * (.62 - .30 * abs(a)) * r.uniform(.85, 1.1), m); out.append((o, V((a * size * 1.15, r.uniform(-.3, .3) * size, r.uniform(0, .18) * size))))
    def put(p, k=1.):
        for o, d in out: o.location = V(p) + d * k; o.scale = (k,) * 3
    put(c); return put
def town(sky=("#3FA0FF", "#DDF3FF"), sun=(48, 0, -40)):
    """Schoolyard and small town: school behind, houses, trees, a road."""
    stage.cel(sky=sky, sun=sun); r = np.random.RandomState(3); b((0, 20, -.1), (260, 200, .2), flat("#8FD98A", "#7FA0C8"), False); b((0, -6, .005), (26, 16, .02), flat("#F2DDBB", "#B9A3D6"), False); b((0, -20, .01), (260, 6, .02), flat("#7C86A8", "#8C86C8"), False)
    for i in range(-9, 10): b((i * 4, -20, .03), (1.8, .16, .02), flat("#FFF6D8", "none"), False)
    W = flat("#FFE3BE", "#C3A0CE"); R = flat("#FF8E72", "#B889C0"); G = flat("#5FC6E8", "#7F93D8"); b((0, 8, 3.6), (24, 8, 7.2), W); b((0, 8, 7.4), (25, 9, .5), R); b((0, 3.2, 4.6), (6, 2, 9.2), W); b((0, 3.2, 9.4), (6.8, 2.8, .5), R); b((0, 2.15, 1.3), (2.4, .12, 2.6), flat("#E8925A", "#A87AB8")); b((0, 2.1, 7.6), (1.5, .1, 1.5), flat("#FFFFFF", "none"), False); b((0, 2.0, 7.8), (.08, .06, .6), flat("#4A4668", "none"), False); b((.2, 2.0, 7.6), (.5, .06, .08), flat("#4A4668", "none"), False)
    for x in (-10, -7.5, -5, 5, 7.5, 10): [b((x, 3.95, z), (1.5, .12, 1.7), G, False) for z in (1.9, 5.1)]
    C = ["#FFD37A", "#FF9E9E", "#9ED8F0", "#FFF0D0", "#C6B4F0"]
    for i in range(22):
        sd = -1 if i % 2 else 1; x = sd * (19 + 7.5 * (i // 2 % 4) + r.uniform(-1, 1)); y = -11 + 13 * (i // 8) + r.uniform(-1, 1); h = r.uniform(4, 7); b((x, y, h / 2), (5.4, 5.4, h), flat(C[i % 5], "#B79ACB")); b((x, y, h + .3), (6, 6, .6), flat("#E8785F" if i % 3 else "#6D8FD0", "#A584C0")); [b((x + dx, y - 2.75, h * .6), (1, .1, 1.2), G, False) for dx in (-1.3, 1.3)]
    for i in range(18): sd = -1 if i % 2 else 1; x, y = sd * (14.2 + 5.5 * (i // 2)), -15 + r.uniform(-.5, .5); b((x, y, .9), (.35, .35, 1.8), flat("#B9805A", "#94709C")); [ball((x + dx, y, 2.4 + dz), q, flat("#54C985", "#6FA0C8")) for dx, dz, q in ((0, .5, 1.15), (.7, 0, .85), (-.7, 0, .85))]
    m = flat("#FFFFFF", "#C9CDF2"); return [cloud(((i - 3.5) * 17 + r.uniform(-4, 4), 60 + r.uniform(-8, 8), 24 + r.uniform(-6, 22)), 6.5, i, m) for i in range(8)]
def sky(top="#2E86FF", low="#BFE6FF", n=16, seed=4, stars=0, near=1.):
    stage.cel(sky=(top, low), sun=(48, 0, -40)); r = np.random.RandomState(seed); m = flat("#FFFFFF", "#BFC8F5"); st = flat("#FFF6D0", "none", 1.1)
    for i in range(stars): a, e = r.uniform(-.75, .75), r.uniform(.12, .95); d = 90; o = ball((d * sin(a), d * cos(a), 14 + d * e), r.uniform(.10, .30), st)
    return [cloud((0, 0, 0), 2.6, 20 + i, m) for i in range(n)], r
def gym():
    stage.cel(sky=("#59B4FF", "#E4F6FF"), sun=(50, 0, -40)); b((0, 0, -.05), (14, 14, .1), flat("#F0B878", "#B98AC0", grad=("Y", -3, 3, "#F7CB92")), False); b((0, 3.2, 4), (14, .1, 8), flat("#FFE9CC", "#D9B8D8"), False); b((0, 3.1, .8), (14, .1, 1.6), flat("#3E7BE0", "#5B5FC0"), False); b((0, 3.05, 1.65), (14, .1, .08), flat("#FFFFFF"), False)
    for x in (-3.6, -1.2, 1.2, 3.6): b((x, 3.1, 5.1), (1.5, .06, 1.5), flat("#CDEFFF", "none"), False)
    [b((x, -1, .003), (.06, 9, .004), flat("#FFFFFF", "#D0BFE8"), False) for x in (-1.6, 1.6)]; b((.28, 1.35, 3.62), (1.85, .06, 1.15), flat("#FFFFFF", "#C9C0EA")); b((.28, .95, 3.05), (.10, .75, .07), flat("#FF6A2B", "#C0508A"), False); b((.28, 1.30, 3.45), (.62, .03, .46), flat("#FF5A4F", "none"), False); b((.28, 1.28, 3.45), (.52, .03, .36), flat("#FFFFFF", "none"), False); b((.28, 2.3, 3.6), (.14, 1.8, .14), flat("#8A90B8", "#7C78B8"))
    bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0), major_radius=1, minor_radius=.06, major_segments=64); o = bpy.context.object; o.data.materials.append(flat("#FF6A2B", "#C0508A")); return o
def phone():
    o = box((0, 0, 0), (.075, .012, .15), flat("#2B2D45", "#7C78B8")); q = box((0, 0, 0), (.066, .014, .135), flat("#8FE0FF", "none")); return o, q
# ---- scenes --------------------------------------------------------------------------------------------------------
def hook():
    town(); spring(1.6, .5); K = who("kai", "hook", [dict(scale=7.5, pitch=26, gy=-.7, wide=.9, brow=.9, O=.4, noblink=1, **OPEN(.30)), (.45, dict(scale=9.8, O=.8, lean=4)), (1.15, dict(smile=.9, sad=.8, E=.6, O=0, roll=8, wide=.4, shrug=.8, handL=OPENH(.33, .02)))], (1.3, -5.5, 0), -6); M = who("mina", "hook", [dict(pitch=-26, wide=1, **OPEN(.24, -.05)), (.5, dict(lean=-8, crouch=.05))], (-.62, -20.6, 0), 172, 3); L = LEN["hook"]
    def f(t, dt): M.step(t, dt); K.step(t, dt); u = ez(t / L); j = shake(t, .55, .10); cam((lerp(.35, .10, u) + j * sin(t * 80), lerp(-25.2, -24.7, u), .8 + j * cos(t * 70)), (lerp(.5, .6, u), -5.5, lerp(5.6, 6.9, u)), 32, roll=lerp(-4, 2, u)); return 99
    return f
def ask():
    hall(); s0 = AT["ask"]; L = D_["ask"]; n = LEN["ask"]; m = who("mina", "ask", [dict(smile=.4, yaw=-6, gy=.12, pitch=-9, lean=8, **BACKS), (s0, dict(lean=14, brow=.5, roll=8, noblink=1)), (s0 + L * .5, dict(angry=.35, lid=.2, roll=-6))], (-.33, 0, 0), 46, 3); k = who("kai", "ask", [dict(smile=.4, pitch=4, **POCKS), (.4, dict(brow=.6, wide=.4, lean=-5)), (s0 + L * .6, dict(gx=-.75, gy=.35, yaw=-18, wide=.6, smile=-.2, sad=.5, handR=NECK, shrug=.5))], (.33, .02, 0), -44)
    def f(t, dt): m.step(t, dt); k.step(t, dt); u = ez(t / n); cam((lerp(-.12, .05, u), lerp(-3.1, -2.7, u), 1.38), (0, 0, lerp(1.18, 1.24, u)), 46, roll=lerp(2, -1, u)); return 2.8
    return f
BACKS = dict(handL=BACK["L"], handR=BACK["R"])
def lie1():
    hall(); s0 = AT["lie1"]; L = D_["lie1"]; n = LEN["lie1"]; D = Drop(); k = who("kai", "lie1", [dict(wide=.7, brow=.8, gx=.1, pitch=-3, **POCKS), (s0 - .06, dict(smile=.9, wide=.2, roll=6, lean=5, **OPEN())), (s0 + L * .55, dict(gx=-.8, gy=.15, yaw=-9, roll=-5, sad=.55)), (s0 + L, dict(gx=.6, yaw=6, laugh=.4, shrug=.8))], (0, 0, 0), -12); a = k.a; hz = a.rest["Head"].translation.z
    def f(t, dt): k.step(t, dt); u = ez(t / n); cam((-.22, lerp(-1.75, -1.5, u), hz + .02), (0, 0, hz - .07), 46, roll=lerp(-3, 2, u)); p = seg(t, s0 + L * .4, s0 + L * .4 + .18); s = seg(t, s0 + L * .6, n); hp = Euler((0, 0, rad(-12))).to_matrix() @ (a.pos["Head"] + a.g["Head"] @ V((-.080, -.075, .100 - .05 * s * s))); D(hp, ez(p)); return 1.5
    return f
def pop():
    hall(); spring(3.4, .34); t0 = .30; m = who("mina", "pop", [dict(angry=.3, lid=.2, pitch=-8, lean=9, **BACKS), (t0 + .02, dict(wide=1., brow=1., angry=0, lid=0, lean=-11, pitch=-24, O=.7, shrug=1, crouch=.03, noblink=1, **OPEN(.24, -.16))), (t0 + .8, dict(O=.35, shrug=.5))], (-.42, 0, 0), 48, 3); k = who("kai", "pop", [dict(smile=.9, laugh=.4, sad=.4, wide=.5, crouch=.05, **OPEN(.24)), (t0 - .2, dict(wide=.8, laugh=0, O=.4, crouch=.11, shrug=1, pitch=8)), (t0, dict(scale=1.24, crouch=0, wide=1, brow=1, O=.8, pitch=10, gy=-.5, shrug=.2, noblink=1, **OPEN(.36, -.30))), (t0 + .65, dict(pitch=24, gy=-.8, yaw=14, O=.3, E=.4)), (t0 + 1.2, dict(sad=.8, E=.8, smile=.6, O=0, wide=.5, pitch=12, gy=-.2, handL=POCK["L"], handR=NECK))], (.38, .02, 0), -46); P = Puff(t0, (.38, 0, .02)); T = Puff(t0 + .02, (.38, .1, 1.0), 9, 4, 1.1, 1); n = LEN["pop"]
    def f(t, dt): m.step(t, dt); k.step(t, dt); P(t); T(t); u = ez(t / n); j = shake(t, t0, .02, 9); cam((-.05, lerp(-4.35, -4.0, u), .8 + j * sin(t * 90)), (.02 + j * cos(t * 70), 0, 1.08), 47, roll=lerp(-2, 1.5, u)); return 4.
    return f
def why():
    hall(); s0 = AT["why"]; L = D_["why"]; n = LEN["why"]; m = who("mina", "why", [dict(wide=1, brow=1, O=.4, pitch=-16, gy=.35, noblink=1, shrug=.5, handL=FACE(.13, -.09), handR=FACE(-.13, -.09)), (s0 + L * .4, dict(angry=.3, pitch=-20, lean=8, roll=-6, shrug=.2, handR=("Head", (-.17, -.34, .10), (-1, .1, -.6), (0, 0, -1), .1, .1), handL=FACE(.14, -.12, c=.5)))], (0, 0, 0), 10, 3); hz = m.a.rest["Head"].translation.z
    def f(t, dt): m.step(t, dt); u = ez(t / n); cam((.28, lerp(-1.95, -1.75, u), hz + .42), (0, 0, hz - .05), 46, roll=lerp(3, -3, u)); return 1.8
    return f
def shoes():
    hall(); spring(3.4, .34); s0 = AT["shoes"]; L = D_["shoes"]; t1 = s0 + L + .20; k = who("kai", "shoes", [dict(scale=1.24, E=.6, sad=.8, wide=.4, pitch=16, gy=-.3, handR=NECK, handL=POCK["L"], shrug=.4), (s0 + L * .45, dict(roll=7, smile=.9, sad=.6, shrug=1., brow=.6, **SHR)), (t1 - .16, dict(wide=.9, brow=1, sad=0, crouch=.05, smile=0, O=.3, noblink=1)), (t1, dict(scale=1.415, crouch=0, O=.8, shrug=.2, pitch=6)), (t1 + .14, dict(wince=1., wide=0, O=0, E=.9, sad=1, angry=.3, pitch=22, roll=10, shrug=1, crouch=.035, **HEAD())), (t1 + .75, dict(wince=0, E=.5, smile=.7, sad=.9, pitch=16, gy=-.3))], (0, 0, 0), -10); P = Puff(t1, (0, 0, .9), 20, 6, 1.1); st = Puff(t1 + .12, (0, -.05, 2.40), 9, 8, .7, 1); n = LEN["shoes"]
    def f(t, dt): k.step(t, dt); P(t); st(t); j = shake(t, t1 + .1, .03, 8); g = ez(seg(t, t1 - .24, t1 + .06)); cam((-.30, lerp(-2.6, -3.1, g), lerp(1.15, 1.25, g)), (j * sin(t * 80), 0, lerp(1.68, 1.86, g) + j * cos(t * 95)), 44, roll=lerp(4, -3, ez(t / n))); return 2.9
    return f
def gym_():
    ring = gym(); spring(3.0, .42); e0, v0 = AT["eat"], AT["veg"]; t1 = v0 + D_["veg"] + .15; l = who("leo", "gym", [dict(pitch=-22, wide=.8, brow=.9, smile=.6, O=.2, **POCKS), (e0 - .1, dict(lean=-6, laugh=.4, **OPEN(.24, -.30))), (e0 + .8, dict(smile=.7, laugh=.2)), (t1, dict(wide=1, brow=1, O=.8, lean=-14, pitch=-34, noblink=1, crouch=.04, **HEAD(.2)))], (-.72, -.55, 0), 40, 9)
    k = who("kai", "gym", [dict(scale=1.42, smile=.8, brow=.4, pitch=2, gx=-.2, **POCKS), (.35, dict(laugh=.6, joy=.7, roll=-6, handR=OPENH(-.30, .12))), (e0, dict(laugh=.1, joy=0, pitch=20, gy=-.4, yaw=-22, gx=-.4, brow=.7, handR=POCK["R"])), (v0, dict(yaw=-8, smile=.9, roll=8, gx=.5, shrug=.7, **SHR)), (t1 - .16, dict(crouch=.10, wide=.9, O=.4, noblink=1)), (t1, dict(scale=2.2, crouch=0, wide=1, brow=1, O=.8, shrug=.1, pitch=4, yaw=0, gx=0, roll=0)), (t1 + .55, dict(gy=-.7, gx=-.4, pitch=14, roll=-6, sad=.6)), (t1 + .85, dict(O=0, E=.6, smile=.9, wide=.4, gx=0, gy=-.2))], (.28, .42, 0), -10); P = Puff(t1, (.28, .4, .02), 24, 6, 1.4); n = LEN["gym"]; a = k.a; s = dict(z=3.05, v=0.)
    def f(t, dt):
        l.step(t, dt); sc = k.step(t, dt); P(t); nk = a.pos["Neck"].z * sc; top = (a.pos["Head"].z + .30) * sc; pas = seg(top, 3.0, 3.5); w = shake(t, t1 + .1, 1., 4); ring.location = (.28, .42, lerp(3.05, max(3.05, nk - .15), pas) + .10 * w * sin(t * 26)); ring.scale = (lerp(.27, .46, pas),) * 2 + (.5,); ring.rotation_euler = (rad(9 * w * sin(t * 22)), rad(6 * w * cos(t * 19)), 0); g = ez(seg(t, t1 - .1, t1 + .3)); u = t / n; j = shake(t, t1, .03, 8); cam((lerp(-.5, -.2, u) + j * sin(t * 80), lerp(-5.0, -5.6, g), lerp(1.2, 1.6, g)), (lerp(-.10, .04, g), 0, lerp(1.62, 2.15, g)), 45, roll=lerp(2, -2, u)); return 99
    return f
def mom():
    town(); spring(3.0, .45); s0, c0 = AT["mom"], AT["clean"]; t1 = c0 + D_["clean"] + .12; EAR = ("Head", (-.125, -.055, .015), (-1, -.1, -.6), (.9, -.1, 0), .45, .1, (.1, .05, 1)); k = who("kai", "mom", [dict(scale=2.2, smile=.5, pitch=2, yaw=4, handR=EAR, handL=POCK["L"]), (s0 + .75, dict(wide=.9, brow=.8, gx=-.5, smile=-.2, E=.3, noblink=1)), (c0 - .06, dict(smile=1, sad=.4, wide=.2, gx=.6, gy=.2, roll=7, noblink=0, handL=OPENH(.26))), (t1 - .14, dict(crouch=.09, wide=1, O=.4, noblink=1)), (t1, dict(scale=3.6, crouch=0, O=.9))], (0, -10, 0), -8); hz = k.a.rest["Head"].translation.z * 2.2; o, q = phone(); a = k.a; P = Puff(t1, (0, -10.2, 2.4), 18, 5, 1.8); n = LEN["mom"]
    def f(t, dt):
        sc = k.step(t, dt); P(t); W = Euler((0, 0, rad(-8))).to_matrix(); p = V((0, -10, 0)) + W @ (a.pos["RightHand"] + a.g["RightHand"] @ V((-.085, -.02, -.035))) * sc; R = (W @ a.g["RightHand"].to_matrix()).to_euler(); T = Euler((0, rad(90), 0)).to_matrix()
        for x, d in ((o, 0), (q, .0)): x.location = p; x.rotation_euler = (W @ a.g["RightHand"].to_matrix() @ T @ Euler((0, 0, rad(90))).to_matrix()).to_euler(); x.scale = tuple(v * sc for v in ((.075, .012, .15) if x is o else (.066, .014, .135)))
        u = ez(t / n); g = ez(seg(t, t1 - .06, t1 + .30)); top = lerp(hz, hz / 2.2 * 3.6, g); cam((-.5, lerp(-14.2, -13.7, u) - 1.9 * g, top - .5 - 1.6 * g), (0, -10, top - .12 - .2 * g), 46, roll=lerp(-3, 2, u)); return 4.4 + 2 * g
    return f
def sing():
    town(); s0 = AT["sing"]; L = D_["sing"]; n = LEN["sing"]; m = who("ruby", "sing", [dict(smile=.5, pitch=-14, gy=.3, handL=FACE(.10, -.17, -.17, .5), handR=FACE(-.10, -.17, -.17, .5)), (s0, dict(sad=.5, brow=.6, roll=6)), (s0 + L * .5, dict(wide=.6, smile=.7, lean=6, roll=-7, sad=.3))], (0, -12, 0), 8, 7); hz = m.a.rest["Head"].translation.z
    def f(t, dt): m.step(t, dt); u = ez(t / n); cam((.25, lerp(-13.95, -13.75, u), hz + .40), (0, -12, hz - .06), 46, roll=lerp(-3, 2, u)); return 1.9
    return f
def yard():
    town(); spring(1.7, .5); s0 = AT["angel"]; t1 = s0 + D_["angel"] + .10; m = who("ruby", "yard", [dict(smile=.7, pitch=-22, handL=FACE(.10, -.17, -.17, .5), handR=FACE(-.10, -.17, -.17, .5)), (t1, dict(wide=1, brow=1, O=.8, pitch=-34, lean=-14, noblink=1, crouch=.05, **OPEN(.26, -.02)))], (-1.12, -14.5, 0), 150, 7); k = who("kai", "yard", [dict(scale=3.3, smile=.9, pitch=24, gy=-.5, yaw=-10, roll=6, handL=OPENH(.27), handR=POCK["R"]), (t1 - .2, dict(crouch=.10, wide=1, smile=0, O=.5, noblink=1, pitch=8)), (t1, dict(scale=9.5, crouch=0, O=.9, brow=1, gy=-.2, **OPEN(.36, -.25))), (t1 + 1.0, dict(pitch=24, gy=-.7, O=.5)), (t1 + 1.45, dict(sad=.9, E=.7, O=.1, shrug=.7, **HEAD(.2)))], (1.0, -8.0, 0), -8); P = Puff(t1, (1., -8.6, .1), 34, 6, 5.); Q_ = Puff(t1 + .1, (1., -8.2, 5), 10, 9, 5., 1); n = LEN["yard"]
    def f(t, dt): m.step(t, dt); k.step(t, dt); P(t); Q_(t); g = ez(seg(t, t1 - .1, t1 + .75)); j = shake(t, t1, .16, 3.5); cam((lerp(-.4, .2, g) + j * sin(t * 77), lerp(-20.2, -26.5, g), lerp(1.3, 1.5, g) + j * cos(t * 91)), (lerp(.2, .6, g), -8, lerp(3.0, 8.6, g)), lerp(40, 33, g), roll=lerp(3, -3, t / n)); return 60
    return f
def truth():
    town(); s0 = AT["truth"]; L = D_["truth"]; n = LEN["truth"]; CALL = lambda e: ("Head", (e * .115, -.13, -.075), (e, 0, -.5), (-e * .8, .3, 0), .25, .1, (0, -.35, 1)); m = who("mina", "truth", [dict(pitch=-30, gy=.4, wide=.6, sad=.6, lean=-4, handL=CALL(1), handR=CALL(-1)), (s0 + L * .32, dict(lean=6, roll=5, angry=.2)), (s0 + L * .75, dict(sad=1, roll=-5, brow=.5))], (0, -12, 0), 6, 3); hz = m.a.rest["Head"].translation.z
    def f(t, dt): m.step(t, dt); u = ez(t / n); cam((.30, lerp(-13.75, -13.55, u), hz + lerp(.62, .78, u)), (0, -12.02, hz - .20), 40, roll=lerp(5, -3, u)); return 2.2
    return f
def drift(cl, r, z0, z1):
    base = [(sg * r.uniform(3.6, 12), r.uniform(-1, 20), r.uniform(z0, z1), r.uniform(.7, 1.6)) for i, sg in zip(range(len(cl)), [1, -1] * 40)]
    def f(dz):
        for c, (x, y, z, k) in zip(cl, base): c((x, y, z + dz), k)
    return f
def fine():
    cl, r = sky(); mv = drift(cl, r, 4, 60); spring(1.8, .5); s0 = AT["fine"]; t1 = s0 + D_["fine"] + .05; D = Drop(); k = who("kai", "fine", [dict(scale=12, pitch=20, gy=-.5, sad=.7, E=.4, wide=.5, **HEAD(.2)), (s0 - .04, dict(smile=1, sad=.6, roll=7, laugh=.3, joy=.3, shrug=1, pitch=6, gy=0, handL=OPENH(.26), handR=OPENH(-.26))), (t1 - .1, dict(crouch=.06, joy=0, laugh=0, O=.5, wide=1, noblink=1, smile=0)), (t1, dict(crouch=0, O=.9, brow=1, pitch=-10, gy=.5, **OPEN(.40, -.30)))], (0, 0, 0), -8); a = k.a; n = LEN["fine"]; hz = a.rest["Head"].translation.z * 12
    def f(t, dt):
        k.step(t, dt); g = max(0, t - t1); mv(-2 * t - 34 * g * g if g < .5 else -2 * t - 8.5 - 34 * (g - .5)); u = ez(t / n); j = shake(t, t1, .25, 2.2); cam((-3 + j * sin(t * 80), lerp(-25, -22.5, u), hz - 5), (j, 0, hz - 1.2), 45, roll=lerp(-3, 4, u)); hp = Euler((0, 0, rad(-8))).to_matrix() @ (a.pos["Head"] + a.g["Head"] @ V((-.080, -.075, .085))) * 12; D(hp, ez(seg(t, s0 + .3, s0 + .5)), .25); return 99
    return f
def high():
    cl, r = sky("#101B52", "#6C86E0", 18, 6, 70); o = ball((13, 80, 62), 7.5, flat("#FFF1C4", "none", 1.05)); hz = 20.
    pos = [((i - 8.5) * 2.2 + r.uniform(-.5, .5), (-3.2 if i % 3 == 0 else 3.5 + 3 * (i % 3)), 11.6 + r.uniform(-.6, .5) + (1.0 if i % 3 else -1.0), 1.25) for i in range(18)]
    def f(t): [c((x + .25 * t * (1 if i % 2 else -1), y, z + .15 * sin(t + i)), k) for i, (c, (x, y, z, k)) in enumerate(zip(cl, pos))]
    return f
def alone():
    mv = high(); s0 = AT["alone"]; L = D_["alone"]; k = who("kai", "alone", [dict(scale=12, wide=.6, brow=.5, gx=-.7, yaw=-26, pitch=-6), (s0 + .5, dict(gx=.8, yaw=26, gy=.1)), (s0 + L * .48, dict(gx=0, yaw=4, pitch=-14, gy=.4, wide=.3, sad=.5)), (s0 + L * .72, dict(pitch=20, gy=-.6, sad=1, brow=0, smile=-.6, wide=0, lid=.15, lean=5, roll=5))], (0, 0, 0), -6); n = LEN["alone"]
    def f(t, dt): k.step(t, dt); mv(t); u = ez(t / n); cam((lerp(-4, -1.5, u), lerp(-46, -27, u), lerp(21, 19, u)), (0, 0, lerp(21.5, 18.6, u)), 45, roll=lerp(2, 0, u)); return 99
    return f
def sorry():
    mv = high(); s0 = AT["sorry"]; L = D_["sorry"]; k = who("kai", "sorry", [dict(scale=12, pitch=16, gy=-.55, sad=1, smile=-.5, lid=.12, lean=4), (s0 + L * .36, dict(gy=.05, pitch=2, gx=.05, brow=.5, lid=0, wide=.25)), (s0 + L * .7, dict(roll=6, gx=-.3, gy=-.3, smile=-.3)), (s0 + L + .1, dict(gy=.1, gx=0, roll=0, smile=.35, sad=.6, brow=.6)), (s0 + L + .38, dict(wide=1, O=.6, brow=1, noblink=1, scale=11))], (0, 0, 0), -6); n = LEN["sorry"]
    def f(t, dt): k.step(t, dt); mv(t + LEN["alone"]); u = ez(t / n); cam((lerp(2.2, 1.4, u), lerp(-19.5, -16, u), 19.0), (0, 0, lerp(18.4, 18.5, u)), 46, roll=lerp(-2, 0, u)); return 99
    return f
def fall():
    cl, r = sky(); mv = drift(cl, r, -60, 30); act.F["scale"] = (8, 1.); FLY = dict(handL=("LeftArm", (.42, -.05, .34), (1, .3, -.4), (0, -1, 0), .1, .5), handR=("RightArm", (-.42, -.05, .34), (-1, .3, -.4), (0, -1, 0), .1, .5)); n = LEN["fall"]; k = who("kai", "fall", [dict(scale=12, wide=1, O=.9, brow=1, noblink=1, pitch=-6, crouch=.10, spread=.24, **FLY), (.35, dict(pitch=8, roll=8))], (0, 0, 0), -6)
    def f(t, dt): sc = lerp(12, 1.6, ez(seg(t, 0, n)) ** .7); k.keys[0][1]["scale"] = sc; sc = k.step(t, dt); mv(75 * t); j = .10; cam((j * sin(t * 60), -26, sc * 1.0 + 3 + j * cos(t * 70)), (0, 0, sc * 1.0), 40, roll=lerp(-8, 14, t / n)); return 99
    return f
def okay():
    hall(); spring(3.4, .34); o0, e0 = AT["okay"], AT["end"]; t1 = o0 + D_["okay"] + .32; k = who("kai", "okay", [dict(crouch=.16, wince=1, E=.7, shrug=1, lean=8, scale=1.12, **OPEN(.3, -.3)), (.12, dict(crouch=0, wince=0, wide=.5, brow=.6, scale=1., shrug=.2, handL=POCK["L"], handR=NECK, E=0, sad=.6, smile=.2)), (o0 + .6, dict(smile=.9, sad=.3, wide=0, handR=POCK["R"], shrug=0, lean=0)), (t1 + .05, dict(wide=1, brow=1, O=.7, smile=0, pitch=-10, gy=.45, lean=-9, noblink=1, shrug=.8, **OPEN(.24, -.14))), (e0, dict(pitch=-14, roll=6, O=.1, sad=.4))], (.34, .02, 0), -46); m = who("mina", "okay", [dict(wide=.5, brow=.5, pitch=2, **BACKS), (o0, dict(smile=.7, wide=0, joy=.0, lean=6, roll=6)), (o0 + D_["okay"] * .45, dict(roll=-5, joy=.8, brow=.3)), (t1 - .16, dict(joy=0, wide=.8, crouch=.10, O=.4, noblink=1, smile=0)), (t1, dict(scale=1.34, crouch=0, wide=1, brow=1, O=.7, pitch=10, handL=OPENH(.13, -.34, -.17), handR=OPENH(-.27, -.20))), (t1 + .55, dict(pitch=6, yaw=-14, gx=-.75, gy=.2, O=0, E=.7, smile=.8, sad=.8, wide=.5, shrug=.8, handR=NECK, handL=POCK["L"]))], (-.36, 0, 0), 46, 3); P = Puff(t1, (-.36, 0, .02)); T = Puff(t1 + .02, (-.36, .1, 1.0), 9, 4, 1.1, 1); Z = Puff(.0, (.34, 0, .02), 20, 11, .9, 99); n = LEN["okay"]
    def f(t, dt): m.step(t, dt); k.step(t, dt); P(t); T(t); Z(t); u = ez(t / n); g = ez(seg(t, t1 - .1, t1 + .3)); j = shake(t, t1, .02, 9); cam((lerp(.12, -.05, u), lerp(-3.15, -4.0, g), 1.25 + j * sin(t * 90)), (j * cos(t * 70), 0, lerp(1.13, 1.12, g)), 46, roll=lerp(-1.5, 1.5, u)); return 3.6
    return f
FN = dict(hook=hook, ask=ask, lie1=lie1, pop=pop, why=why, shoes=shoes, gym=gym_, mom=mom, sing=sing, yard=yard, truth=truth, fine=fine, alone=alone, sorry=sorry, fall=fall, okay=okay)
def shot(name, res=(864, 1536), spp=8, th=1):
    act.F["scale"] = (3.4, .34); idol._img.clear(); f = FN[name](); r = bpy.context.scene.render; r.resolution_x, r.resolution_y = res; bpy.context.scene.cycles.samples = spp; r.threads_mode = "FIXED"; r.threads = th; [f(-(20 - i) / FPS, None if i == 0 else 1) for i in range(20)]; return f
def blur(foc): return (foc, 9) if foc < 50 else None
if __name__ == "__main__":
    a = sys.argv
    if a[1] == "still":
        f = shot(a[2], (432, 768), 8); c = -1; os.makedirs(a[3], exist_ok=True)
        for t in map(float, a[4:]):
            while c < round(t * FPS): c += 1; foc = f(c / FPS, 1)
            stage.shoot_cel(os.path.join(a[3], "%s_%.2f.png" % (a[2], t)), blur(foc))
    else:
        i, n, out = int(a[2]), int(a[3]), a[4]; os.makedirs(out, exist_ok=True); only = a[5:]
        for name, d, _ in SH:
            if only and name not in only: continue
            k0 = round(START[name] * FPS); m = round(d * FPS); todo = [j for j in range(m) if (k0 + j) % n == i and not os.path.exists(os.path.join(out, "f%04d.png" % (k0 + j)))]
            if not todo: continue
            f = shot(name)
            for j in range(todo[-1] + 1):
                foc = f(j / FPS, 1)
                if j in todo: t = time.time(); stage.shoot_cel(os.path.join(out, "f%04d.png" % (k0 + j)), blur(foc)); print("frame", k0 + j, round(time.time() - t, 1), flush=True)
