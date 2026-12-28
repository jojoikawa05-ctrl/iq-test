"""Shots in the K-pop animation look.
python scenes.py still <shot> <folder> <sec...> | python scenes.py part <i> <n> <folder> [first last]   (24 fps, 1600x900)"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import idol, cast, stage; from idol import *; from stage import cam
FPS = 24; ez = lambda x: (lambda c: c * c * (3 - 2 * c))(min(1, max(0, x))); seg = lambda t, a, b: min(1, max(0, (t - a) / (b - a))); lerp = lambda a, b, k: a + (b - a) * k
over = lambda x: 0 if x <= 0 else 1 - math.exp(-6 * x) * cos(9 * x)
def bl(t, *w): return max([0] + [max(0, 1 - abs(t - a) / .085) for a in w])
class Sparks:
    """Glowing confetti stars thrown at t0."""
    def __init__(s, n, t0, at, col, seed=1, spread=2.6, up=3.4):
        r = np.random.RandomState(seed); s.t0 = t0; s.p = np.array(at) + r.normal(0, .12, (n, 3)); a = r.uniform(0, 2 * pi, n); k = r.uniform(.3, 1, n); s.v = np.stack([np.cos(a) * k * spread, np.sin(a) * k * spread * .6, r.uniform(.4, 1, n) * up], -1); s.sz = r.uniform(.008, .024, n); s.sp = r.uniform(-9, 9, (n, 2)); me = bpy.data.meshes.new("sp"); q = np.arange(n * 8).reshape(n, 8); me.from_pydata(np.zeros((n * 8, 3)).tolist(), [], q.tolist()); me.materials.append(stage.glow(col, 6)); s.me = me; bpy.context.scene.collection.objects.link(bpy.data.objects.new("sp", me)); a = np.arange(8) * pi / 4; rr = np.where(np.arange(8) % 2, .30, 1.); s.sh = np.stack([np.cos(a) * rr, np.sin(a) * rr], -1)
    def __call__(s, t):
        u = t - s.t0; n = len(s.p); k = 0 if u <= 0 else max(0, min(1, u * 12) * (1 - (u / 2.2) ** 2)); d = (1 - math.exp(-2.2 * max(u, 0))) / 2.2; c = s.p + s.v * d; c[:, 2] = np.maximum(c[:, 2] - .55 * max(u, 0) ** 2, .02); a = s.sp * max(u, 0); x = s.sh[None] * (s.sz * k)[:, None, None]; f = np.cos(a[:, :1]); X = x[..., 0] * np.cos(a[:, 1:]) - x[..., 1] * np.sin(a[:, 1:]); Z = x[..., 0] * np.sin(a[:, 1:]) + x[..., 1] * np.cos(a[:, 1:]); v = c[:, None] + np.stack([X * f, X * np.sqrt(1 - f * f), Z], -1); s.me.vertices.foreach_set("co", v.astype(np.float32).ravel()); s.me.update()
def walk():
    stage.concert(); rig = stage.rig((0, 0, 1.2), 1.45); A = [(Idol(n), x, y, ph) for n, x, y, ph in (("kai", -.02, 0, 0), ("mina", -.78, .38, .5), ("ruby", .74, .42, .26), ("leo", .36, 1.15, .72))]; v = A[0][0].stride("Walk") / A[0][0].clips["Walk"][1]
    base = [o.location.copy() for o in rig]
    def f(t, dt):
        y0 = 2.6 + v * t
        for i, (a, x, y, ph) in enumerate(A):
            k = v / (a.stride("Walk") / a.clips["Walk"][1]); a.reset(); a.clip("Walk", t * k + ph * a.clips["Walk"][1], speed=1); [a.fingers(q, .30, .1, thumb=.2) for q in ("Left", "Right")]; w = 2 * pi * (t * k / a.clips["Walk"][1] + ph); a.rot("Spine", 0, 2.2 * sin(w), 0); turn = ez(seg(t, 1.4, 1.8)) * (1 - ez(seg(t, 2.4, 2.8))); a.face_to([0, 26, -24, 6][i] * turn + 3 * sin(t * 2 + i), [-3, 0, 0, 0][i], 3 * sin(w)); a.look(gaze=([0, .35, -.35, 0][i] * turn, 0), smile=[.35, .7, .5, .3][i], angry=[.18, 0, .1, .12][i], open=.25 * turn * (i == 1), blink=bl(t, .5 + i * .23, 1.95 + i * .17)); a.apply(x, y0 - 2 * v * t + y, 0, 0, 1, dt=dt)
        g = t / 3; y1 = 2.6 - v * t; [setattr(o, "location", b + V((0, y1, 0))) for o, b in zip(rig, base)]; cam((lerp(.9, -.35, ez(g)), y1 - lerp(3.9, 2.5, ez(g)), lerp(.55, 1.15, ez(g))), (0, y1 + .2, lerp(1.0, 1.32, ez(g))), lerp(40, 48, g), roll=lerp(-5, 1, ez(g)))
    return f
def kai():
    stage.concert(); a = Idol("kai"); h = a.rest["Head"].translation.z; stage.rig((0, 0, h), 1.05); S = Sparks(40, .62, (0, .9, 1.2), "#FFC93D", 3)
    def f(t, dt):
        a.stand(t, spread=.12, turn=12); k = over((t - .35) * 1.15); q = -78 * (1 - k); a.rot("Spine1", 0, 0, q * .22); a.face_to(q * .78 + 4, -4 + 5 * math.exp(-((t - .5) / .12) ** 2), -7 * k); u = ez(seg(t, 1.05, 1.35)); a.look(gaze=(.10 * (1 - k), 0), smile=.25 + .45 * u, side=1, angry=.30, blink=bl(t, .42, 1.55)); a.apply(0, 0, 0, 0, 1, dt=dt); S(t); g = t / 2; cam((lerp(.30, .12, ez(g)), lerp(-1.75, -1.28, over(t * 1.2)), h - .03), (0, 0, h + .035), 55, roll=lerp(4, -2, ez(g)), focus=1.3, f=3.2)
    return f
def mina():
    stage.concert(); a = Idol("mina"); h = a.rest["Head"].translation.z; stage.rig((0, 0, 1.25), 1.35); S = Sparks(60, 1.0, (0, .7, .9), "#FF7AC2", 5)
    def f(t, dt):
        e = over((t - .15) * .95) if t > .15 else 0; e = ez(seg(t, .10, 1.0)); yaw = -360 * e; a.stand(t, spread=.10 - .04 * sin(pi * e), turn=12); o = sin(pi * e); p = over((t - 1.0) * 1.1); r = a.pos["Spine2"]
        for q, k in (("Left", 1), ("Right", -1)): x = V((k * .40, -.04, r.z - .16)); a.arm_to(q, x, w=o * .85, pole=(k * .4, .8, -.6))
        hd = a.pos["Head"]; a.arm_to("Right", (-.17, -.17, hd.z + .045), w=p, pole=(-1, .1, -.7), palm=(0, -1, 0)); a.fingers("Right", .75 * p, 0)
        for i in (1, 2, 3):
            for fg in ("Index", "Middle"): a.g["RightHand" + fg + str(i)] = a.g["RightHand"].copy()
        a.fk(); z = a.pos["LeftUpLeg"].z; a.arm_to("Left", (.215, -.02, z + .10), w=p, pole=(1, .35, .1), palm=(-.6, 0, -.8)); a.rot("Hips", 0, 0, 0); a.face_to(6 * p, 0, 9 * p); a.look(smile=.8, laugh=.35 * p, Fcl_EYE_Close_R=ez(seg(t, 1.25, 1.36)) * (1 - ez(seg(t, 1.85, 1.97))), blink=bl(t, .3, 2.3)); a.apply(0, 0, .03 * o, yaw, 1, dt=dt); S(t); g = t / 2.5; c = ez(seg(t, .6, 1.3)); cam((lerp(-.5, .22, ez(g)), lerp(-3.4, -2.05, c), lerp(1.1, 1.36, c)), (0, 0, lerp(1.17, h - .06, c)), 50, roll=lerp(-4, 3, ez(g)), focus=lerp(3.4, 1.95, c), f=2.8)
    return f
def duo():
    stage.concert(); a, b = Idol("ruby"), Idol("leo"); stage.rig((0, 0, 1.45), 1.35)
    def f(t, dt):
        a.stand(t, spread=.10, turn=12); w = sin(pi * seg(t, .30, 1.15)); tw = 40 * sin(2 * pi * seg(t, .30, 1.1)) * (1 - seg(t, .3, 1.1)); hd = a.pos["Head"]; a.arm_to("Left", (.22 + .10 * w, .03 * w, hd.z - .06 + .02 * w), w=w, pole=(1, .2, -.5), palm=(-.3, .8, 0)); a.fingers("Left", .3, .3); z = a.pos["RightUpLeg"].z; a.arm_to("Right", (-.21, -.02, z + .11), pole=(-1, .35, .1), palm=(.6, 0, -.8)); a.fingers("Right", .45, .1); a.face_to(10 + tw, -5 * w, 7); a.look(smile=.65, angry=.15, blink=bl(t, .55, 1.7), gaze=(-.1, 0), lid=.08); a.apply(-.36, 0, 0, 12, 1, dt=dt)
        b.stand(t, spread=.12, turn=12); z = b.pos["Spine2"].z; b.arm_to("Left", (-.055, -.262, z - .10), pole=(1, .0, -.6), palm=(0, 1, 0)); b.arm_to("Right", (.055, -.29, z - .05), pole=(-1, .0, -.6), palm=(0, 1, 0)); b.fingers("Left", .35, 0, 0); b.fingers("Right", .5, 0, 0); n = 7 * sin(pi * seg(t, .9, 1.25)); b.face_to(-14 * ez(seg(t, .5, .9)), 3 - n, 4); b.look(smile=.4, angry=.1, brow=.4 * ez(seg(t, .85, 1.0)), blink=bl(t, .25, 1.5), gaze=(-.25 * ez(seg(t, .5, .8)) * (1 - ez(seg(t, 1.1, 1.3))), 0)); b.apply(.36, .22, 0, -10, 1, dt=dt); g = t / 2; cam((lerp(-.55, .35, ez(g)), -2.55, 1.42), (0, 0, 1.44), 50, roll=lerp(3, -2, ez(g)), focus=2.5, f=3.5)
    return f
def final():
    stage.concert(); A = [(Idol(n), x, y, yw) for n, x, y, yw in (("mina", -.80, .05, 14), ("kai", -.22, -.15, 4), ("ruby", .42, .02, -8), ("leo", .98, .28, -16))]; stage.rig((0, 0, 1.2), 1.45); S = [Sparks(110, .5, (x, 1.3, .3), c, i, 2.6, 5.2) for i, (x, c) in enumerate(((-1.5, "#FF5FB0"), (0, "#FFD24A"), (1.5, "#3FE0FF")))]
    def f(t, dt):
        for i, (a, x, y, yw) in enumerate(A):
            p = over((t - .30 - .07 * i) * 1.1); a.stand(t + i, spread=.12, turn=14); z = a.pos["LeftUpLeg"].z; hd = a.pos["Head"]; dip = math.exp(-((t - .32 - .07 * i) / .10) ** 2); a.rot("Spine", 10 * dip, 0, 0)
            if i == 0: a.arm_to("Left", (.215, -.02, z + .10), w=p, pole=(1, .35, .1), palm=(-.6, 0, -.8)); a.arm_to("Right", (-.30, -.08, hd.z + .28), w=p, pole=(-1, 0, 0), palm=(0, -1, 0)); a.fingers("Right", .05, .6)
            if i == 1: [a.arm_to(q, (k * .085, -.085, z + .10), pole=(k, .30, -.15), palm=(0, 1, 0)) for q, k in (("Left", 1), ("Right", -1))]; a.rot("Head", 0, 0, 0)
            if i == 2: a.arm_to("Right", (-.21, -.02, z + .11), w=p, pole=(-1, .35, .1), palm=(.6, 0, -.8)); a.arm_to("Left", (.24, -.10, hd.z - .02), w=p, pole=(1, 0, -.6), palm=(-.4, .6, 0)); a.fingers("Left", .3, .3)
            if i == 3: zz = a.pos["Spine2"].z; a.arm_to("Left", (-.055, -.262, zz - .10), w=p, pole=(1, 0, -.6), palm=(0, 1, 0)); a.arm_to("Right", (.055, -.29, zz - .05), w=p, pole=(-1, 0, -.6), palm=(0, 1, 0)); a.fingers("Left", .35, 0, 0); a.fingers("Right", .5, 0, 0)
            a.face_to([8, 0, -6, -4][i], -3, [7, -5, -7, 4][i] * p + 2 * sin(t * 2.4 + i)); a.look(smile=[.8, .5, .7, .5][i], laugh=[.5, 0, .3, 0][i] * p, angry=[0, .3, .1, .15][i], joy=[.0, 0, 0, 0][i], blink=bl(t, .32 + .07 * i, 1.7 + i * .21)); a.apply(x, y, 0, yw * p, 1, dt=dt)
        [q(t) for q in S]; g = t / 3; cam((lerp(-1.0, .55, ez(g)), lerp(-5.2, -4.4, over(t * .9)), lerp(.75, 1.1, ez(g))), (.08, 0, 1.08), 47, roll=lerp(-4, 0, ez(g)))
    return f
SHOTS = [("walk", 3.0, walk), ("kai", 2.0, kai), ("mina", 2.5, mina), ("duo", 2.0, duo), ("final", 3.0, final)]
def setup(name, res=(1600, 900), spp=7): idol._img.clear(); stage.reset(res, spp); r = bpy.context.scene.render; r.threads_mode = "FIXED"; r.threads = 1; f = dict((n, g) for n, _, g in SHOTS)[name](); return f
def settle(f, t0=0.): [f(t0, None if i == 0 else 1) for i in range(14)]
if __name__ == "__main__":
    a = sys.argv
    if a[1] == "still":
        f = setup(a[2], (960, 540), 7); settle(f); c = 0; os.makedirs(a[3], exist_ok=True)
        for t in map(float, a[4:]):
            while c < round(t * FPS): c += 1; f(c / FPS, 1)
            stage.shoot(os.path.join(a[3], "s_%s_%.2f.png" % (a[2], t)))
    else:
        i, n, out = int(a[2]), int(a[3]), a[4]; lo, hi = (int(a[5]), int(a[6])) if len(a) > 5 else (0, 10 ** 6); os.makedirs(out, exist_ok=True); k = 0
        for name, d, _ in SHOTS:
            m = round(d * FPS); todo = [j for j in range(m) if lo <= k + j < hi and (k + j) % n == i and not os.path.exists(os.path.join(out, "f%04d.png" % (k + j)))]
            if todo:
                f = setup(name); settle(f)
                for j in range(todo[-1] + 1):
                    f(j / FPS, 1 if j else None if False else 1)
                    if j in todo: t = time.time(); stage.shoot(os.path.join(out, "f%04d.png" % (k + j))); print("frame", k + j, round(time.time() - t, 1), flush=True)
            k += m
