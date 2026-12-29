"""Test scene 'One little lie': a school corridor, Kai lies to Mina and grows. Drawn look, real acting, voices.
python lie.py voice | still <shot> <folder> <sec...> | part <i> <n> <folder>"""
import sys, os, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import idol, cast, stage; from idol import *; from stage import cam, flat, box, veil; from act import Live, Talk
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True); FPS = 24; SR = 24000
ez = lambda x: (lambda c: c * c * (3 - 2 * c))(min(1, max(0, x))); seg = lambda t, a, b: min(1, max(0, (t - a) / (b - a))); lerp = lambda a, b, k: a + (b - a) * k
LINES = dict(ask=("mina", "Wait... did you actually study?", ("af_bella", 1.05)), lie1=("kai", "Me? Of course! I never lie.", ("am_puck", 1.08)), tall=("mina", "Then why are you taller?!", ("af_bella", 1.1)), lie2=("kai", "Uhh... new shoes?", ("am_puck", .95)))
def voice(n):
    p = os.path.join(OUT, "v_" + n + ".npy")
    if not os.path.exists(p):
        import voice as vo; vo.VOICES["_" + n] = LINES[n][2]; np.save(p, vo.tts(LINES[n][1], "_" + n, OUT))
    return np.load(p)
D_ = {n: len(voice(n)) / SR for n in LINES}
# shot: name, length, spoken lines (start inside the shot)
SH = [("two", .45 + D_["ask"] + .55, [("ask", .45)]), ("kai", .35 + D_["lie1"] + .45, [("lie1", .35)]), ("pop", 1.75, []), ("mina", .25 + D_["tall"] + .35, [("tall", .25)]), ("low", .45 + D_["lie2"] + 1.9, [("lie2", .45)])]
SH = [(n, round(d * FPS) / FPS, l) for n, d, l in SH]; START = {}; _t = 0
for n, d, l in SH: START[n] = _t; _t += d
TOTAL = _t
def talker(shot, who): return Talk([(t, voice(n)) for n, t in next(l for m, _, l in SH if m == shot) if LINES[n][0] == who])
# ---- place ---------------------------------------------------------------------------------------------------------
def plane(pts, m): me = bpy.data.meshes.new("q"); me.from_pydata(pts, [], [tuple(range(len(pts)))]); me.materials.append(m); o = bpy.data.objects.new("q", me); bpy.context.scene.collection.objects.link(o); return o
def ball(c, q, m): bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=q, location=c); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(m); o.visible_shadow = False; return o
def hall():
    """Sunny school corridor: windows on the left, lockers on the right."""
    stage.cel(sky=("#59B4FF", "#E4F6FF"), sun=(52, 0, -52)); objs = []; W, L0, L1, H_ = 1.75, -4.5, 13., 2.72
    def b(c, sz, m, sh=False): o = box(c, sz, m); o.visible_shadow = sh; objs.append(o); return o
    b((0, 4, -.05), (2 * W, 18, .1), flat("#F4DDBE", "#B9A3D6", grad=("Y", 1, 12, "#FFF0D6"))); b((0, 4, H_ + .05), (2 * W, 18, .1), flat("#FFF6E8", grad=("Y", 0, 12, "#FFE9D0"))); b((0, L1, 1.4), (2 * W, .1, 2.8), flat("#FFF3DC"))
    for i in range(0, 18): b((0, L0 + i, .002), (2 * W, .012, .004), flat("#E3C49E", "#A992C6"))
    [b((0, L0 + .6 * i, H_ - .003), (2 * W, .014, .006), flat("#E8CDA8", "none")) for i in range(30)]; [b((x, 4, H_ - .003), (.014, 18, .006), flat("#E8CDA8", "none")) for x in (-1.2, -.6, 0, .6, 1.2)]
    wall = flat("#FFE9CC", grad=("Z", 0, 2.4, "#FFF7EA")); b((-W, 4, .42), (.1, 18, .84), flat("#8ED8D0", "#8FA6D6")); b((-W, 4, .86), (.16, 18, .05), flat("#FFFFFF")); b((-W, 4, 2.58), (.1, 18, .30), wall)
    for i in range(10): y = L0 + 1.9 * i; b((-W, y, 1.65), (.12, .34, 1.6), wall); b((-W, y + .95, 1.66), (.05, .035, 1.6), flat("#FFFFFF")); b((-W, y + .95, 1.75), (.05, 1.6, .035), flat("#FFFFFF"))
    b((W + .2, 4, 1.4), (.1, 18, 2.8), flat("#FFDDB8", grad=("Z", 1.6, 2.7, "#FFF1DD"))); C = ["#35C6C0", "#2FB4D6", "#35C6C0", "#FF8E72"]
    for i in range(44):
        y = L0 + .40 * i
        if 14 <= i % 22 <= 17: continue
        b((W, y, .98), (.42, .385, 1.92), flat(C[(i * 7) % 4 if (i * 7) % 11 == 0 else (i // 4) % 2], "#7F8FD0", grad=("Z", .0, 1.9, "#7FE8DC"))); [b((W - .215, y, 1.66 + .05 * j), (.006, .20, .014), flat("#17808F")) for j in range(4)]; b((W - .22, y + .12, 1.05), (.03, .03, .12), flat("#FFF6D8")); b((W - .214, y - .1925, .98), (.004, .012, 1.92), flat("#1C8FA0"))
    for y in (L0 + .4 * 15.5, L0 + .4 * 37.5): b((W + .12, y, 1.05), (.06, 1.3, 2.1), flat("#E8925A", "#A87AB8")); b((W + .08, y, 1.5), (.02, .5, .6), flat("#CDEFFF"))
    b((W + .1, 1.9, 2.3), (.03, 1.2, .5), flat("#FFD166")); b((0, L1 - .08, 1.5), (1.5, .05, 1.7), flat("#D9F3FF", "none")); b((0, L1 - .12, 1.5), (.05, .05, 1.7), flat("#FFFFFF")); [b((0, y, H_ - .02), (.9, .28, .05), flat("#FFFFFF", "none", 1.2)) for y in np.arange(-3, 12, 2.4)]
    for i in range(9): # sunlight on the floor and in the air
        y = L0 + .25 + 1.9 * i; plane([(-W + .25, y, .006), (-W + .25, y + 1.3, .006), (.55, y + 1.9, .006), (.55, y + .6, .006)], flat("#FFF7DE", "#C9B4DE", 1.12)).visible_shadow = False; plane([(-W, y, 2.4), (-W, y + 1.3, 2.4), (.55, y + 1.9, .02), (.55, y + .6, .02)], veil("#FFF3C8", .10))
    for x, y, r, h in ((-1.42, 2.6, .20, .5), (-1.42, 6.4, .2, .5)): b((x, y, .2), (.3, .3, .4), flat("#FF8E72")); [ball((x + r * cos(a) * .75, y + r * sin(a) * .75, .52 + .11 * (i % 3)), .15, flat("#5FD08A", "#7FA8C8")) for i, a in enumerate(np.linspace(0, 6, 7))]
    return objs
class Drop:
    """Comic sweat drop on the temple."""
    def __init__(s): a = np.linspace(0, 2 * pi, 28, endpoint=False); s.sh = np.stack([np.sin(a) * (.5 - .5 * np.cos(a)) ** .5 * .62, -np.cos(a) * -1. * .9], -1); s.sh[:, 0] *= np.where(s.sh[:, 1] < 0, 1, 1); me = bpy.data.meshes.new("d"); me.from_pydata([(x, 0, -z) for x, z in s.sh], [], [tuple(range(28))]); me.materials.append(flat("#8FE0FF", "none", 1.05)); s.o = bpy.data.objects.new("d", me); bpy.context.scene.collection.objects.link(s.o); h = me.copy(); h.materials.clear(); h.materials.append(flat("#2B7FC4", "none")); s.b = bpy.data.objects.new("db", h); bpy.context.scene.collection.objects.link(s.b)
    def __call__(s, p, k, sz=.021):
        c = bpy.context.scene.camera; f = (c.matrix_basis.translation - p).normalized(); q = f.to_track_quat("-Y", "Z")
        for o, m, d in ((s.o, 1., .012), (s.b, 1.18, .008)): o.location = p + f * (d + .035); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q; o.scale = (max(1e-4, sz * k * m),) * 3
class Puff:
    """Pop of cartoon smoke and stars."""
    def __init__(s, t0, at, n=30, seed=2, size=1., every=3):
        r = np.random.RandomState(seed); s.t0 = t0; s.a = r.uniform(0, 2 * pi, n); s.k = r.uniform(.5, 1.1, n) * size; s.z = r.uniform(.0, .5, n); s.s = r.uniform(.035, .10, n) * size; s.at = at; s.o = []
        for i in range(n): 
            if i % every: bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(flat("#F0E9FF", "#B9A6EC"))
            else: a = np.arange(10) * pi / 5; o = plane([(sin(x) * (1 if j % 2 == 0 else .45), 0, cos(x) * (1 if j % 2 == 0 else .45)) for j, x in enumerate(a)], flat("#FFC928", "none")); o.rotation_euler = (0, r.uniform(-.6, .6), 0)
            o.visible_shadow = False; s.o.append(o)
    def __call__(s, t):
        u = t - s.t0
        for i, o in enumerate(s.o): d = s.k[i] * (1 - math.exp(-6 * max(u, 0))); k = 0 if u <= 0 else min(1, u * 14) * max(0, 1 - u / .75) ** .6; o.location = (s.at[0] + cos(s.a[i]) * d, s.at[1] + sin(s.a[i]) * d * .7, s.at[2] + s.z[i] + .25 * max(u, 0)); o.scale = (max(1e-4, s.s[i] * k),) * 3
# hands: (bone, offset, elbow pole, palm, curl, spread)
BACK = {"L": ("Hips", (.05, .17, -.02), (1, .5, 0), None, .4), "R": ("Hips", (-.05, .19, .0), (-1, .5, 0), None, .4)}
POCK = {"L": ("Hips", (.105, -.075, .06), (1, .35, -.1), (0, 1, 0)), "R": ("Hips", (-.105, -.075, .06), (-1, .35, -.1), (0, 1, 0))}
NECK = ("Head", (-.10, .075, -.045), (-1, -.15, .05), (.7, -.4, 0), .35)
FACE = lambda x, z, y=-.13, c=.25: ("Head", (x, y, z), (1 if x > 0 else -1, .0, -.7), (-.4 if x > 0 else .4, .9, 0), c, .2)
OPENH = lambda x, z=-.17, y=-.22: ("Head", (x, y, z), (1 if x > 0 else -1, .2, -.6), (0, -1, .15), .16, .35, (.25 if x > 0 else -.25, -.15, 1))
SHRUG = lambda x, z=-.20: ("Head", (x, -.20, z), (1 if x > 0 else -1, .4, -.6), (0, -.25, 1), .16, .35, (1 if x > 0 else -1, -.45, .1))
X = .40
def duo(shot, mk, kk, extra=True):
    objs = hall(); m = Live(Idol("mina"), mk, (-X, 0, 0), 48, 3, talker(shot, "mina")); k = Live(Idol("kai"), kk, (X, .02, 0), -46, 5, talker(shot, "kai")); ex = []
    if extra: ex = [Live(Idol("ruby"), [(-9, dict(yaw=10, smile=.6, handL=("Head", (.20, -.15, -.12), (1, .1, -.6), (0, -.6, .3), .3)))], (-.55, 4.6, 0), 60, 7), Live(Idol("leo"), [(-9, dict(yaw=-8, smile=.5, laugh=.2, handL=POCK["L"], handR=POCK["R"]))], (.35, 4.7, 0), -55, 9)]
    def f(t, dt): [e.step(t, dt) for e in ex]; return m.step(t, dt), k.step(t, dt)
    return f, m, k
def two():
    e = .45 + D_["ask"]; f, m, k = duo("two", [(-9, dict(smile=.35, yaw=-6, gx=-.05, gy=.12, pitch=-9, handL=BACK["L"], handR=BACK["R"], hx=-.01)), (.15, dict(lean=13, brow=.5, side=3, roll=8, angry=.0, lid=.12)), (.45 + D_["ask"] * .42, dict(yaw=-2, angry=.35, brow=.1, lid=.22, roll=-6, lean=16, smile=.15)), (e, dict(smile=.5, brow=.4, angry=.0, lid=.1, lean=12))],
                           [(-9, dict(smile=.4, gx=.0, gy=-.05, pitch=4, handL=POCK["L"], handR=POCK["R"])), (.55, dict(brow=.5, wide=.35, lean=-5, pitch=2)), (.45 + D_["ask"] * .55, dict(gx=-.75, gy=.35, yaw=-20, pitch=-5, wide=.55, smile=-.25, sad=.5, handR=NECK, shrug=.45, lean=-7)), (e + .05, dict(gx=.45, yaw=5, E=.5, smile=.8, sad=.6))])
    n = next(d for q, d, _ in SH if q == "two")
    def g(t, dt): f(t, dt); u = ez(t / n); cam((lerp(-.22, .10, u), lerp(-3.05, -2.55, u), lerp(1.34, 1.42, u)), (lerp(-.02, .02, u), 0, lerp(1.33, 1.41, u)), 46, roll=lerp(1.5, -1, u)); return 2.6
    return g
def kai():
    hall(); L = D_["lie1"]; s0 = .35; a = Idol("kai"); hz = a.rest["Head"].translation.z; D = Drop(); k = Live(a, [(-9, dict(E=.3, smile=.7, sad=.6, wide=.35, gx=.35, yaw=8, handL=POCK["L"], shrug=.4)), (.30, dict(wide=.7, brow=.8, sad=.2, yaw=-3, gx=.1, lean=-6, E=0, pitch=-5)), (s0 + L * .24, dict(handL=OPENH(.25), handR=OPENH(-.25), smile=.9, wide=.2, joy=.0, brow=.6, yaw=6, roll=6, lean=5, pitch=2, gx=.15)), (s0 + L * .50, dict(gx=-.8, gy=.15, yaw=-9, roll=-5, sad=.55, brow=.2)), (s0 + L * .70, dict(gx=.6, yaw=9, roll=4, pitch=4)), (s0 + L + .02, dict(gx=.1, gy=0, yaw=2, joy=.85, laugh=.5, sad=.5, smile=1, shrug=.9, pitch=-3, handL=OPENH(.22, -.12), handR=OPENH(-.22, -.12)))], (0, 0, 0), -14, 5, talker("kai", "kai")); n = next(d for q, d, _ in SH if q == "kai")
    def f(t, dt): k.step(t, dt); u = ez(t / n); cam((lerp(-.34, -.24, u), lerp(-1.55, -1.30, u), hz + .02), (0, 0, hz - .015), 46, roll=lerp(-3, 2, u)); p = seg(t, s0 + L * .5, s0 + L * .5 + .2); s = seg(t, s0 + L * .6, n); M = Euler((0, 0, rad(-14))).to_matrix(); hp = M @ (a.pos["Head"] + a.g["Head"] @ V((-.080, -.075, .100 - .055 * s * s))); D(hp, ez(p)); return 1.5
    return f
def pop():
    t0 = .42; f, m, k = duo("pop", [(-9, dict(smile=.3, angry=.3, lid=.2, yaw=-4, gy=.1, pitch=-8, lean=9, handL=BACK["L"], handR=BACK["R"])), (t0 + .02, dict(wide=1., brow=1., angry=0, lid=0, lean=-11, pitch=-22, gy=.35, O=.7, smile=0, shrug=1, handL=OPENH(.24, -.16), handR=OPENH(-.24, -.16), crouch=.03, noblink=1)), (t0 + .75, dict(pitch=-26, lean=-7, O=.35, shrug=.5))],
                  [(-9, dict(smile=.9, joy=.8, laugh=.4, sad=.4, handL=OPENH(.24), handR=OPENH(-.24))), (t0 - .26, dict(joy=0, wide=.8, laugh=0, O=.4, crouch=.10, shrug=1, pitch=8, gy=-.4)), (t0, dict(scale=1.22, crouch=0, wide=1, brow=1, O=.8, pitch=10, gy=-.5, lean=-3, shrug=.2, noblink=1, handL=OPENH(.36, -.30), handR=OPENH(-.36, -.30))), (t0 + .62, dict(pitch=22, gy=-.8, yaw=14, O=.3, E=.4)), (t0 + .98, dict(gx=.2, gy=-.3, pitch=14, yaw=4, sad=.8, E=.8, O=0, wide=.5))])
    P = Puff(t0, (X, 0, .02)); T = Puff(t0 + .02, (X, .1, 1.0), 9, 4, 1.15, 1)
    def g(t, dt): f(t, dt); P(t); T(t); u = ez(t / 1.75); j = math.exp(-max(0, t - t0) * 9) * (t > t0) * .02; cam((lerp(-.25, -.05, u), lerp(-5.2, -4.8, u), .85 + j * sin(t * 90)), (.04 + j * cos(t * 70), 0, lerp(1.05, 1.13, u)), 45, roll=lerp(-2, 1.5, u)); return 4.1
    return g
def mina():
    hall(); L = D_["tall"]; s0 = .25; a = Idol("mina"); hz = a.rest["Head"].translation.z; m = Live(a, [(-9, dict(wide=.9, brow=1, O=.4, pitch=-16, gy=.35, yaw=4, handL=FACE(.13, -.09), handR=FACE(-.13, -.09), shrug=.6)), (s0, dict(wide=.6, brow=.7, noblink=1)), (s0 + L * .32, dict(yaw=-4, lean=5, gx=.05)), (s0 + L * .60, dict(wide=1., brow=1., angry=.3, pitch=-20, lean=8, roll=-6, handR=("Head", (-.20, -.34, .06), (-1, .1, -.6), (0, 0, -1), .1, .1), handL=FACE(.14, -.12, c=.5), shrug=.2)), (s0 + L + .05, dict(O=.5, angry=.0, roll=3))], (0, 0, 0), 12, 3, talker("mina", "mina")); n = next(d for q, d, _ in SH if q == "mina")
    def f(t, dt): m.step(t, dt); u = ez(t / n); z = ez(seg(t, s0 + L * .55, s0 + L * .72)); cam((.30, lerp(-1.62, -1.45, u) + .14 * z, hz + lerp(.42, .46, u)), (0, 0, hz + .0), 45, roll=lerp(3, -3, u)); return 1.6
    return f
def low():
    L = D_["lie2"]; s0 = .45; t1 = s0 + L + .28; a = Idol; top = 2.72
    hall(); K = Idol("kai"); D = Drop(); H0 = 1.90; S2 = 1.415; k = Live(K, [(-9, dict(scale=1.22, E=.6, sad=.8, wide=.4, pitch=16, gx=.1, gy=-.3, yaw=4, handR=NECK, handL=POCK["L"], shrug=.4)), (s0 - .1, dict(gx=-.7, gy=.4, yaw=-12, pitch=6, O=.2, E=0)), (s0 + L * .50, dict(gx=.1, gy=-.35, yaw=6, pitch=16, roll=7, smile=.9, sad=.6, handL=SHRUG(.34), handR=SHRUG(-.34), shrug=1., brow=.6)), (t1 - .2, dict(wide=.9, brow=1, sad=0, crouch=.05, smile=0, O=.3, noblink=1)), (t1, dict(scale=S2, crouch=0, O=.8, shrug=.2, pitch=6)), (t1 + .14, dict(wince=1., wide=0, O=0, E=.9, sad=1, angry=.3, pitch=24, roll=10, shrug=1, crouch=.035, handL=("Head", (.115, -.045, .185), (1, 0, .3), (0, .2, -1), .3), handR=("Head", (-.115, -.045, .185), (-1, 0, .3), (0, .2, -1), .3))), (t1 + .75, dict(wince=0, E=.5, smile=.5, sad=.9, pitch=20, gy=-.4)), (t1 + 1.05, dict(gx=.1, gy=-.1, pitch=8, roll=-7, yaw=4, brow=.6, sad=.7, laugh=.5, smile=1, E=.2, shrug=.6, angry=0, handL=OPENH(.27, -.10)))], (0, 0, 0), -10, 5, talker("low", "kai"))
    P = Puff(t1, (0, 0, .9), 20, 6, 1.3); st = Puff(t1 + .12, (0, -.05, 2.42), 9, 8, .8, 1); n = next(d for q, d, _ in SH if q == "low")
    def f(t, dt): sc = k.step(t, dt); P(t); st(t); j = math.exp(-max(0, t - t1 - .1) * 8) * (t > t1 + .1) * .03; g = ez(seg(t, t1 - .28, t1 + .06)); cam((lerp(-.30, -.42, g), lerp(-2.05, -2.75, g), lerp(1.28, 1.42, g)), (j * sin(t * 80), 0, lerp(1.83, 2.02, g) + j * cos(t * 95)), lerp(44, 42, g), roll=lerp(4, -3, ez(t / n))); D(V((0, 0, 0)), 0); return 2.4
    return f
FN = dict(two=two, kai=kai, pop=pop, mina=mina, low=low); BLUR = dict(two=(3.3, 7), kai=(1.9, 13), pop=(5.0, 5), mina=(2.0, 13), low=(3.2, 9))
def shot(name, res=(1600, 900), spp=8, th=1): idol._img.clear(); f = FN[name](); r = bpy.context.scene.render; r.resolution_x, r.resolution_y = res; bpy.context.scene.cycles.samples = spp; r.threads_mode = "FIXED"; r.threads = th; [f(-(20 - i) / FPS, None if i == 0 else 1) for i in range(20)]; return f
if __name__ == "__main__":
    a = sys.argv
    if a[1] == "voice": print(SH, TOTAL)
    elif a[1] == "still":
        f = shot(a[2], (960, 540), 8); c = -1; os.makedirs(a[3], exist_ok=True)
        for t in map(float, a[4:]):
            while c < round(t * FPS): c += 1; f(c / FPS, 1)
            u = time.time(); stage.shoot_cel(os.path.join(a[3], "s_%s_%.2f.png" % (a[2], t)), BLUR[a[2]]); print("shot", round(time.time() - u, 1))
    else:
        i, n, out = int(a[2]), int(a[3]), a[4]; os.makedirs(out, exist_ok=True)
        for name, d, _ in SH:
            k0 = round(START[name] * FPS); m = round(d * FPS); todo = [j for j in range(m) if (k0 + j) % n == i and not os.path.exists(os.path.join(out, "f%04d.png" % (k0 + j)))]
            if not todo: continue
            f = shot(name)
            for j in range(todo[-1] + 1):
                f(j / FPS, 1)
                if j in todo: t = time.time(); stage.shoot_cel(os.path.join(out, "f%04d.png" % (k0 + j)), BLUR[name]); print("frame", k0 + j, round(time.time() - t, 1), flush=True)
