"""Vertical short 2, 'You could never say no' (1080x1920). Every "yes" drops one more thing on Kai's head.
python short2.py voice | still <shot> <folder> <sec...> | part <i> <n> <folder>"""
import sys, os, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import numpy as np; OUT = os.path.join(HERE, "out"); FPS = 24; SR = 24000; os.makedirs(OUT, exist_ok=True)
NAR, KAI, MINA, LEO, RUBY = ("am_michael", 1.10), ("am_puck", 1.08), ("af_bella", 1.08), ("am_fenrir", 1.12), ("af_heart", 1.08)
LINES = dict(
    hook=("n", "What if you could never say no?", NAR),
    hold=("leo", "Bro, can you hold this?", LEO), y1=("kai", "Yes!", KAI), slip=("n", "It just slips out. Every single time.", NAR),
    hw=("ruby", "Can you do my homework?", RUBY), y2=("kai", "Mmm... yes!", ("am_puck", .95)),
    soon=("n", "Soon, everybody's asking.", NAR), a1=("leo", "Can you fix my bike?", ("am_fenrir", 1.25)), y3=("kai", "Yes!", ("am_puck", 1.15)), a2=("ruby", "Can you feed my cat?", ("af_heart", 1.25)), y4=("kai", "Yes!", ("am_puck", 1.2)),
    carry=("n", "You carry everything, for everyone. And nobody asks how you feel.", ("am_michael", 1.02)),
    ok=("mina", "Kai... are you okay?", ("af_bella", .98)), y5=("kai", "Yes!", ("am_puck", .92)), even=("n", "You can't even say no to that.", ("am_michael", 1.0)),
    wait=("mina", "Wait. Do you want to stop?", ("af_bella", 1.02)), y6=("kai", "Yes!!", ("am_puck", 1.0)),
    over=("mina", "So... it's finally over?", ("af_bella", 1.04)), y7=("kai", "Yes!", ("am_puck", 1.08)))
def voice(n):
    p = os.path.join(OUT, "s2_" + n + ".npy")
    if not os.path.exists(p):
        import voice as vo; vo.VOICES["_s2" + n] = LINES[n][2]; x = vo.tts(LINES[n][1], "_s2" + n, OUT); a = np.nonzero(np.abs(x) > .012)[0]; np.save(p, x[max(0, a[0] - 480):a[-1] + 1900])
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
SH = plan(("hook", .10, ("hook", .35)), ("give", .12, ("hold", .14), ("y1", .75)), ("slip", .10, ("slip", .15)), ("home", .10, ("hw", .16), ("y2", 1.05)), ("many", .08, ("soon", .05), ("a1", .08), ("y3", .22), ("a2", .08), ("y4", .95)),
          ("carry", .35, ("carry", .30)), ("ok", .15, ("ok", .30)), ("lie", .22, ("y5", .55), ("even", .35)), ("wait", .20, ("wait", .22)), ("stop", .55, ("y6", 1.55)), ("end", .20, ("over", .22), ("y7", 1.75)))
START = {}; _t = 0
for n, d, l in SH: START[n] = _t; _t += d
TOTAL = _t; LEN = {n: d for n, d, _ in SH}; AT = {ln: t for _, _, l in SH for ln, t in l}; END = {ln: AT[ln] + D_[ln] for ln in AT}
LAND = dict(hook=[.95], give=[END["y1"] + .30], home=[END["y2"] + .12 + .2 * i for i in range(3)], many=[END["y3"] + .02, END["y4"] + .10, END["y4"] + .30, END["y4"] + .48], stop=[], end=[END["y7"] + .85]) # when things hit the tower
CAP = dict(slip=1500, carry=1480, lie=1500, wait=1500, ok=1450)
if __name__ == "__main__" and sys.argv[1] == "voice":
    for n, d, l in SH: print("%6.2f %5.2f %-6s %s" % (START[n], d, n, [(a, b, round(D_[a], 2)) for a, b in l]))
    print("TOTAL", round(TOTAL, 2), "frames", round(TOTAL * FPS)); sys.exit()

import idol, cast, stage, lie, act; _av = sys.argv; sys.argv = ["x", "none"]; import short1 as s1; sys.argv = _av
s1.SH, s1.LINES, s1.voice, s1.LEN, s1.AT, s1.D_, s1.START, s1.TOTAL = SH, LINES, voice, LEN, AT, D_, START, TOTAL
from short1 import *; from short1 import b as bx, HEAD, who as actor; from mathutils import Matrix
CC = {}
def mat(c, s="#8F7FC0"): return flat(c, s)
def parts(kind):
    """-> height, [(shape, offset, size, colour, shade)]; origin is the middle of the underside"""
    P = dict(box=(.25, [("b", (0, 0, .125), (.36, .30, .25), "#E9A862", "#A96FA0"), ("b", (0, 0, .125), (.075, .306, .256), "#FFD9A0", "#C48BB0")]),
             big=(.32, [("b", (0, 0, .16), (.44, .34, .32), "#F2B66E", "#AE74A4"), ("b", (0, 0, .16), (.09, .346, .326), "#FF6F8E", "#B0509A")]),
             books=(.20, [("b", (.01, 0, .035), (.33, .24, .07), "#3F8CFF", "#4A55C8"), ("b", (-.015, 0, .10), (.30, .22, .055), "#FFFFFF", "#C9C0EA"), ("b", (-.01, 0, .10), (.31, .20, .06), "#FF5D7A", "#A84598"), ("b", (.02, 0, .165), (.29, .22, .065), "#37D0A0", "#3F86B8")]),
             pizza=(.06, [("b", (0, 0, .03), (.40, .38, .06), "#FFF3DC", "#C9A9D0"), ("b", (0, -.191, .03), (.40, .004, .018), "#FF5A4F", "#A84598")]),
             ball=(.25, [("s", (0, 0, .125), (.125,) * 3, "#FF8A2B", "#B9508C"), ("b", (0, 0, .125), (.252, .012, .252), "#7A3B52", "none")][:1] + [("t", (0, 0, .125), (.126,) * 3, "#7A3B52", "none")]),
             case=(.30, [("b", (0, 0, .15), (.42, .20, .28), "#24C2C9", "#4A6FC0"), ("b", (-.12, 0, .15), (.03, .206, .286), "#0F7F9C", "#3F4FA0"), ("b", (.12, 0, .15), (.03, .206, .286), "#0F7F9C", "#3F4FA0"), ("b", (0, 0, .30), (.13, .04, .03), "#0F7F9C", "#3F4FA0")]),
             wheel=(.09, [("c", (0, 0, .045), (.21, .21, .07), "#39405F", "#2A2550"), ("c", (0, 0, .05), (.165, .165, .07), "#DCE6FF", "#9FA4DC"), ("c", (0, 0, .055), (.04, .04, .075), "#FF5D7A", "#A84598")]),
             pot=(.38, [("c", (0, 0, .08), (.11, .11, .16), "#FF8E5E", "#B45A94"), ("c", (0, 0, .16), (.125, .125, .035), "#FFA97C", "#B45A94")] + [("s", (x, y, z), (q,) * 3, "#4FCB82", "#4F8FB8") for x, y, z, q in ((0, 0, .27, .11), (.09, 0, .22, .07), (-.09, 0, .23, .075))]),
             cat=(.36, [("s", (0, .02, .11), (.125, .12, .125), "#FFB055", "#C06C9C"), ("s", (0, -.05, .26), (.105, .092, .088), "#FFB055", "#C06C9C"), ("k", (.062, -.045, .345), (.034, .024, .045), "#FFB055", "#C06C9C"), ("k", (-.062, -.045, .345), (.034, .024, .045), "#FFB055", "#C06C9C"),
                        ("s", (.04, -.132, .272), (.016, .010, .021), "#2B2140", "none"), ("s", (-.04, -.132, .272), (.016, .010, .021), "#2B2140", "none"), ("s", (.045, -.141, .280), (.006, .004, .007), "#FFFFFF", "none"), ("s", (-.035, -.141, .280), (.006, .004, .007), "#FFFFFF", "none"), ("s", (0, -.138, .245), (.034, .018, .020), "#FFF3E0", "#D9B8D8"), ("s", (0, -.155, .252), (.009, .006, .006), "#FF6F8E", "none"),
                        ("s", (.05, -.09, .03), (.036, .05, .03), "#FFF3E0", "#D9B8D8"), ("s", (-.05, -.09, .03), (.036, .05, .03), "#FFF3E0", "#D9B8D8"), ("s", (0, -.085, .12), (.07, .04, .08), "#FFF3E0", "#D9B8D8"), ("s", (.15, .06, .05), (.09, .035, .03), "#FF9A3A", "#C06C9C")]))
    return P[kind]
INK = [None]
class Thing:
    def __init__(s, kind):
        s.h, ps = parts(kind); s.o = []; s.kind = kind; ink = lie.Drop and flat("#2A1F4D", "none"); ink.use_backface_culling = True
        for sh, off, sz, c, sd in ps:
            if sh == "b": bpy.ops.mesh.primitive_cube_add(size=1)
            elif sh == "s": bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=1); bpy.ops.object.shade_smooth()
            elif sh == "c": bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1, depth=1)
            elif sh == "k": bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=1, radius2=.1, depth=1.6)
            else: bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.045, major_segments=48)
            o = bpy.context.object; o.data.materials.append(mat(c, sd)); L = Matrix.Translation(off) @ (Matrix.Rotation(rad(90), 4, "X") if sh == "t" else Matrix()) @ Matrix.Diagonal((*sz, 1)); s.o.append((o, L)); o.visible_shadow = kind != "cat"
            if sd != "none" and max(sz) > .03: # inked outline: the same shape a little bigger, seen only from inside
                h = o.copy(); h.data = o.data.copy(); h.data.flip_normals(); h.data.materials.clear(); h.data.materials.append(hull()); bpy.context.scene.collection.objects.link(h); h.visible_shadow = False; g = .0065 if sh == "b" else .005; s.o.append((h, Matrix.Translation(off) @ Matrix.Diagonal((*[v + (2 * g if sh == "b" else g) for v in sz], 1))))
    def put(s, p, rx=0, ry=0, rz=0, sq=1., k=1.):
        M_ = Matrix.Translation(p) @ Euler((rx, ry, rz)).to_matrix().to_4x4() @ Matrix.Diagonal((k * (1 + (1 - sq) * .5), k * (1 + (1 - sq) * .5), k * sq, 1))
        for o, L in s.o: o.matrix_world = M_ @ L
def hull():
    """Dark material that lets the camera through when it hits the back of the flipped shell."""
    m = bpy.data.materials.new("hull"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); g = t.nodes.new("ShaderNodeNewGeometry"); e = t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (.022, .012, .07, 1); q = t.nodes.new("ShaderNodeBsdfTransparent"); x = t.nodes.new("ShaderNodeMixShader"); o = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(g.outputs["Backfacing"], x.inputs[0]); t.links.new(e.outputs[0], x.inputs[1]); t.links.new(q.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0]); m.cycles.emission_sampling = "NONE"; return m
class Tower:
    """Pile on the head: bends with a lag, squashes when something lands. new=[(kind, time, start point or None)]"""
    def __init__(s, k, kinds, new=(), sway=1., seed=3):
        s.k = k; s.it = [(Thing(q), -9., None) for q in kinds] + [(Thing(q), t, p) for q, t, p in new]; r = np.random.RandomState(seed); s.rz = r.uniform(-.35, .35, len(s.it)); s.dx = r.uniform(-.022, .022, len(s.it)); s.th = s.om = 0.; s.px = None; s.vx = 0.; s.sway = sway; s.free = None; s.r = r; s.top = V((0, 0, 2))
    def step(s, t):
        a = s.k.a; sc = 1.; W = Euler((0, 0, rad(s.k.yaw))).to_matrix(); R = W @ a.g["Head"].to_matrix(); base = V(s.k.at) + W @ a.pos["Head"] + R @ V((0, .012, .205)); up = R @ V((0, 0, 1)); hit = [t - u for _, u, _ in s.it if 0 <= t - u < .8 and u > -8]; n = max(1, sum(u <= t for _, u, _ in s.it)); s.px = base.x if s.px is None else s.px; v = (base.x - s.px) * FPS; ac = (v - s.vx) * FPS; s.px, s.vx = base.x, v
        w = 2 * pi * .85; tg = up.x * .5 / max(1, n ** .5) + s.sway * (.030 * sin(t * 2.3) + .018 * sin(t * 3.9 + 1))
        for _ in range(4): s.om += (w * w * (tg - s.th) - .30 * w * s.om - .010 * max(-20, min(20, ac))) / FPS / 4; s.th += s.om / FPS / 4
        for h in hit:
            if h < 1 / FPS: s.om += .35 * (1 if n % 2 else -1) / n ** .5
        if s.free: return s.fly(t)
        sq = 1 - .22 * sum(math.exp(-h * 9) * cos(h * 30) for h in hit); p = base.copy(); s.pose = []
        for i, (o, u, src) in enumerate(s.it):
            ang = max(-.6, min(.6, s.th * (.35 + .85 * i))) if n > 1 else s.th * .6; q = p + V((s.dx[i], 0, 0)); T_ = .34 if src else .20; f = (t - (u - T_)) / T_
            if f < 0 and src: o.put(V(src), rz=s.rz[i])
            elif f < 0: o.put(V((0, 0, -50)))
            elif f < 1:
                if src: o.put(V(src).lerp(q, f) + V((0, 0, 4 * .45 * f * (1 - f))), ry=ang + 2 * pi * f, rz=s.rz[i])
                else: o.put(q + V((0, 0, 2.2 * (1 - f) ** 1.0)), ry=ang, rz=s.rz[i])
            else: o.put(q, ry=ang, rz=s.rz[i], sq=sq); s.pose.append([V(q), ang, s.rz[i]]); p = p + V((sin(ang), 0, cos(ang))) * o.h * sq
        s.top = p
    def drop(s, t):
        """Let go: every thing flies on its own and bounces on the ground."""
        s.free = [dict(p=V(p), v=V((s.r.uniform(.35, 1.0) * (1 if (i % 2) else -1), s.r.uniform(-1.0, .9), s.r.uniform(.8, 2.6))), r=[0., an, rz], w=[s.r.uniform(-5, 5), s.r.uniform(-7, 7), s.r.uniform(-3, 3)]) for i, (p, an, rz) in enumerate(s.pose)]
    def fly(s, t):
        for (o, _, _), f in zip(s.it, s.free):
            f["v"].z -= 9.8 / FPS; f["p"] += f["v"] / FPS; f["r"] = [x + w / FPS for x, w in zip(f["r"], f["w"])]
            if f["p"].z < .12 and f["v"].z < 0: f["p"].z = .12; f["v"] = V((f["v"].x * .6, f["v"].y * .6, -f["v"].z * .38 if f["v"].z < -1 else 0)); f["w"] = [w * .45 for w in f["w"]]; f["r"][0] *= .5; f["r"][1] = f["r"][1] * .5 + round(f["r"][1] / pi) * pi * .5
            c = V((0, 0, o.h / 2)); q = Euler(f["r"]).to_matrix() @ c; o.put(f["p"] + c * .6 - q, *f["r"])
HOLD = lambda x=.20, z=.285: dict(handL=("Head", (x, -.05, z), (1, -.1, -.35), (-1, .1, .1), .12, .3, (-.1, -.1, 1)), handR=("Head", (-x, -.05, z), (-1, -.1, -.35), (1, .1, .1), .12, .3, (.1, -.1, 1)))
CARRY = dict(handL=("Head", (.17, -.30, -.30), (1, .4, -.6), (-1, 0, .25), .15, .2, (0, -1, .2)), handR=("Head", (-.17, -.30, -.30), (-1, .4, -.6), (1, 0, .25), .15, .2, (0, -1, .2)))
def pile(n, seed=1): L = ["box", "books", "case", "pizza", "big", "wheel", "ball", "books", "box", "pizza", "case", "big", "books", "pizza", "box"]; return (L * 3)[:n]
def soft():
    """Focus follows the actor while the camera moves; the background blurs only up close."""
    d = (bpy.context.scene.camera.location - V((0, -10, 1.4))).length; return (d, 9 * min(1, max(0, (6.5 - d) / 4)))
def blur(foc): return (foc if foc[1] > .5 else None) if isinstance(foc, tuple) else s1.blur(foc)
DUSK = dict(sky=("#5A55C8", "#FFB58A"), sun=(62, 0, -48))
def dusk():
    """The same schoolyard at sunset, moved so that the sky opens on one side."""
    town(**DUSK); [setattr(o, "location", V(o.location) + V((10.6, 3.5, 0))) for o in bpy.context.scene.objects if o.type == "MESH"]
# ---- scenes --------------------------------------------------------------------------------------------------------
def hook():
    town(); t1 = LAND["hook"][0]; k = actor("kai", "hook", [dict(wide=.9, brow=.8, E=.6, sad=.6, pitch=-6, gy=.6, hx=-.10, lean=3, crouch=.05, **HOLD()), (.45, dict(hx=.12, roll=6)), (t1, dict(hx=.02, roll=-5, crouch=.12, wince=1, E=.9)), (t1 + .22, dict(crouch=.05, wince=0, O=.3, E=.4)), (1.5, dict(hx=-.08, gy=-.1, pitch=2, smile=.9, roll=4))], (0, -10, 0), -6); r = actor("ruby", "hook", [dict(pitch=-28, wide=1, brow=.9, O=.5, lean=-8, noblink=1, **OPEN(.24, -.12))], (-1.02, -9.7, 0), 38, 7); T = Tower(k, pile(9), [("cat", t1, None)], 1.5); n = LEN["hook"]
    def f(t, dt): r.step(t, dt); k.step(t, dt); T.step(t); u = ez(t / n); j = shake(t, t1, .03, 8); cam((lerp(.8, .3, u), lerp(-15.6, -14.5, u), lerp(1.0, 1.25, u) + j * sin(t * 80)), (lerp(-.20, -.10, u), -10, lerp(2.10, 1.98, u)), 38, roll=lerp(-5, 3, u)); return 99
    return f
def give():
    hall(); h0, y0 = AT["hold"], AT["y1"]; t1 = LAND["give"][0]; l = actor("leo", "give", [dict(smile=.8, brow=.5, pitch=-6, **CARRY), (h0 + .5, dict(lean=8, roll=6)), (t1 - .34, dict(lean=-4, crouch=-.0, laugh=.5, handL=OPENH(.27, -.16), handR=OPENH(-.27, -.16))), (t1 + .15, dict(roll=-6, smile=.9))], (-.50, 0, 0), 48, 9); k = actor("kai", "give", [dict(smile=.3, brow=.3, **POCKS), (h0 + .5, dict(gy=-.35, wide=.3, smile=-.3, lid=.1, lean=-6)), (y0 - .05, dict(wide=1, brow=1, smile=.8, lean=4, noblink=1, lid=0, handR=OPENH(-.24, -.12))), (y0 + D_["y1"], dict(smile=-.3, O=.3, sad=.7)), (t1 - .34, dict(gy=.6, pitch=-8, **HOLD(.22, .30))), (t1, dict(crouch=.10, wince=1, E=.7)), (t1 + .24, dict(crouch=.02, wince=0, E=0, gy=.6, sad=.6, smile=-.3))], (.47, .02, 0), -44); n = LEN["give"]; T = None
    T = Tower(k, [], [("box", t1, (0, 0, 0))])
    def f(t, dt):
        l.step(t, dt); k.step(t, dt); W = Euler((0, 0, rad(48))).to_matrix(); a = l.a
        if t < t1 - .36: m = (a.pos["LeftHand"] + a.pos["RightHand"]) / 2; T.it[0] = (T.it[0][0], t1, tuple(V(l.at) + W @ (m + V((0, -.02, -.09)))))
        T.rz[0] = rad(44) if t < t1 - .34 else lerp(rad(44), rad(-30), seg(t, t1 - .34, t1)); T.step(t); u = ez(t / n); j = shake(t, t1, .02, 9); cam((lerp(.12, -.06, u), lerp(-3.75, -3.4, u), 1.30 + j * sin(t * 90)), (.0, 0, lerp(1.24, 1.32, u)), 46, roll=lerp(-2, 1.5, u)); return 3.3
    return f
def slip():
    hall(); s0 = AT["slip"]; L = D_["slip"]; n = LEN["slip"]; k = actor("kai", "slip", [dict(sad=.6, smile=-.5, gy=.55, wide=.5, brow=.6, **HOLD(.22, .30)), (s0 + L * .30, dict(gy=0, gx=.5, yaw=8, roll=6)), (s0 + L * .55, dict(gx=0, yaw=0, wince=.0, lid=.2, E=.7, sad=1, roll=-6, shrug=.6))], (0, 0, 0), -8); T = Tower(k, ["box"]); hz = k.a.rest["Head"].translation.z; D = Drop()
    def f(t, dt): k.step(t, dt); T.step(t); u = ez(t / n); hp = Euler((0, 0, rad(-8))).to_matrix() @ (k.a.pos["Head"] + k.a.g["Head"] @ V((-.080, -.075, .085))); cam((-.16, lerp(-2.05, -1.75, u), hz + .05), (0, 0, hz + .09), 46, roll=lerp(3, -2, u)); D(hp, ez(seg(t, .5, .7))); return 1.8
    return f
def home():
    town(); s0, y0 = AT["hw"], AT["y2"]; t1 = LAND["home"][0]; r = actor("ruby", "home", [dict(smile=.7, joy=.2, pitch=-12, handL=FACE(.10, -.17, -.17, .5), handR=FACE(-.10, -.17, -.17, .5)), (s0 + .5, dict(lean=8, roll=8, wide=.4, brow=.6)), (y0 + D_["y2"], dict(laugh=.8, joy=1, lean=-3, roll=-6))], (-.42, -17, 0), 46, 7); k = actor("kai", "home", [dict(wide=.4, smile=-.2, gx=-.2, **HOLD(.21, .29)), (s0 + .55, dict(wide=.9, lean=-7, sad=.7, brow=.4)), (y0 - .04, dict(wince=1, wide=0, lean=5, roll=-7, shrug=.8, angry=.3, crouch=.03)), (y0 + D_["y2"] * .52, dict(wince=0, wide=1, brow=1, smile=.8, roll=5, noblink=1, angry=0, shrug=.2, crouch=0))] + [q for i, u in enumerate(LAND["home"]) for q in ((u, dict(crouch=.09 + .02 * i, wince=1, smile=0, E=.8, lean=2)), (u + .11, dict(crouch=.04 + .02 * i, wince=.3)))] + [(LAND["home"][-1] + .3, dict(wince=0, gy=.5, sad=.9, E=.4, crouch=.03))], (.40, -16.98, 0), -40); T = Tower(k, ["box"], [(q, u, None) for q, u in zip(("books", "books", "pizza"), LAND["home"])]); n = LEN["home"]
    def f(t, dt): r.step(t, dt); k.step(t, dt); T.step(t); u = ez(t / n); g = ez(seg(t, t1 - .2, t1 + .4)); j = sum(shake(t, q, .02, 10) for q in LAND["home"]); cam((lerp(.15, -.1, u), lerp(-20.4, -21.0, g), 1.32 + j * sin(t * 90)), (0, -17, lerp(1.26, 1.42, g)), 46, roll=lerp(2, -2, u)); return 3.7
    return f
def many():
    gym_floor(); a1, y3, a2, y4 = (AT[q] for q in ("a1", "y3", "a2", "y4")); Lm = LAND["many"]; k = actor("kai", "many", [dict(wide=.6, sad=.6, smile=-.3, gx=-.4, **HOLD()), (a1 + .2, dict(gx=-.8, yaw=-20, brow=.6)), (y3 - .04, dict(wide=1, brow=1, smile=.7, noblink=1)), (Lm[0], dict(crouch=.10, wince=1, E=.7, smile=0, yaw=-6)), (Lm[0] + .2, dict(crouch=.04, wince=0, wide=.9, gx=.8, yaw=18, hx=.06)), (y4 - .04, dict(brow=1, smile=.7, E=0))] + [q for i, u in enumerate(Lm[1:]) for q in ((u, dict(crouch=.11, wince=1, E=.8, smile=0, hx=-.07 * (-1) ** i, gx=0, yaw=0)), (u + .10, dict(crouch=.06, wince=.4)))] + [(Lm[-1] + .22, dict(wince=0, wide=1, O=.6, gy=.7, pitch=-8))], (0, .1, 0), -2); l = actor("leo", "many", [dict(smile=.7, pitch=-8, gx=.2, lean=6, handL=POCK["L"], handR=OPENH(-.30, -.27)), (a1 + .5, dict(roll=7, brow=.6)), (y3 + .2, dict(laugh=.6, joy=.6, lean=-3)), (Lm[-1], dict(wide=1, joy=0, laugh=0, O=.6, pitch=-26, brow=1))], (-.92, -.1, 0), 50, 9); r = actor("ruby", "many", [dict(smile=.5, pitch=-10, handL=FACE(.10, -.17, -.17, .5), handR=FACE(-.10, -.17, -.17, .5)), (a2, dict(lean=8, roll=-7, brow=.6, wide=.3)), (y4 + .1, dict(joy=.9, laugh=.6, lean=-3)), (Lm[-1], dict(joy=0, laugh=0, wide=1, O=.6, brow=1, pitch=-30))], (.92, -.1, 0), -50, 7); T = Tower(k, pile(4), [("wheel", Lm[0], None), ("cat", Lm[1], None)], 1.); n = LEN["many"]
    T.it = T.it[:5] + [(Thing("case"), Lm[1], None), (Thing("big"), Lm[2], None), T.it[5][:1] + (Lm[3], None)]; q = np.random.RandomState(4); T.rz = q.uniform(-.35, .35, 9); T.rz[7] = 0; T.dx = q.uniform(-.02, .02, 9)
    def f(t, dt): l.step(t, dt); r.step(t, dt); k.step(t, dt); T.step(t); u = ez(t / n); g = ez(seg(t, Lm[1] - .25, Lm[-1] + .1)); j = sum(shake(t, q, .025, 10) for q in Lm); cam((lerp(-.35, .2, u), lerp(-4.9, -5.9, g), lerp(1.25, 1.35, g) + j * sin(t * 90)), (0, 0, lerp(1.50, 1.98, g)), 43, roll=lerp(-3, 3, u)); return 99
    return f
def gym_floor(): ring = s1.gym(); ring.location = (.28, .9, 3.05); ring.scale = (.27, .27, .5)
def trail(y=-10): [bx((x, y0, .02), (.9, .07, .01), flat("#F9E6C6", "none"), False) for x, y0 in ((-2, y - 1), (1.6, y - 1.6), (3, y + .4))]
def carry():
    dusk(); s0 = AT["carry"]; L = D_["carry"]; k = actor("kai", "carry", [dict(sad=.8, smile=-.4, gy=-.2, pitch=5, lean=3, crouch=.05, hx=-.05, **HOLD()), (s0 + L * .28, dict(hx=.05, roll=4)), (s0 + L * .52, dict(gx=-.6, yaw=-14, hx=-.03, roll=-3)), (s0 + L * .66, dict(gx=.6, yaw=12)), (s0 + L * .84, dict(gx=0, yaw=0, gy=-.6, pitch=14, sad=1, smile=-.6, lid=.15, roll=4))], (0, -10, 0), -4); T = Tower(k, pile(19) + ["cat"], [], .7); n = LEN["carry"]; hz = k.a.rest["Head"].translation.z
    def f(t, dt): k.step(t, dt); T.step(t); u = ez(seg(t, .3, n)); cam((lerp(1.0, -.12, u), lerp(-19.6, -12.05, u), lerp(1.5, hz + .02, u)), (0, -10, lerp(3.1, hz + .03, u)), lerp(38, 46, u), roll=lerp(-4, 0, u)); return soft()
    return f
def ok():
    dusk(); s0 = AT["ok"]; L = D_["ok"]; n = LEN["ok"]; m = actor("mina", "ok", [dict(sad=.6, wide=.3, pitch=-10, gy=.4, smile=0, handL=POCK["L"], handR=FACE(-.07, -.10, -.14, .4)), (s0 + L * .4, dict(gy=0, sad=1, lean=7, roll=7, brow=.4, handR=OPENH(-.18, -.22))), (s0 + L, dict(roll=4, wide=.4))], (0, -10, 0), 14, 3); hz = m.a.rest["Head"].translation.z
    def f(t, dt): m.step(t, dt); u = ez(t / n); cam((.30, lerp(-12.0, -11.75, u), hz + .06), (0, -10, hz - .07), 46, roll=lerp(3, -1, u)); return 1.9
    return f
def lie_():
    dusk(); y0, e0 = AT["y5"], AT["even"]; n = LEN["lie"]; k = actor("kai", "lie", [dict(sad=1, smile=-.5, gx=-.3, wide=.3, pitch=6, **HOLD()), (y0 - .06, dict(smile=1, brow=.8, joy=.55, pitch=0, gx=-.1, roll=6, shrug=.3)), (y0 + D_["y5"] + .30, dict(joy=0, smile=.7, sad=1, wide=.2, roll=3)), (e0 + .5, dict(smile=-.2, gy=-.3, roll=0, E=.2)), (e0 + 1.1, dict(gy=-.6, smile=-.7, pitch=13, lid=.15, E=0))], (0, -10, 0), -6); T = Tower(k, pile(7), [], .6); hz = k.a.rest["Head"].translation.z; D = Drop()
    def f(t, dt): k.step(t, dt); T.step(t); a = k.a; u = ez(t / n); W = Euler((0, 0, rad(-6))).to_matrix(); g = seg(t, e0 + .55, e0 + 1.5); hp = V(k.at) + W @ (a.pos["Head"] + a.g["Head"] @ V((.045, -.110 + .012 * g, .040 - .034 * g))); cam((-.14, lerp(-12.05, -11.55, u), hz + .04), (0, -10, hz + .05), 46, roll=lerp(-2, 1, u)); D(hp, ez(seg(t, e0 + .55, e0 + .75)), .013); return 1.8
    return f
def wait():
    dusk(); s0 = AT["wait"]; L = D_["wait"]; n = LEN["wait"]; m = actor("mina", "wait", [dict(sad=.5, pitch=8, gy=-.4, handL=POCK["L"], handR=FACE(-.05, -.09, -.13, .5)), (s0 - .06, dict(wide=1, brow=1, sad=0, pitch=-6, gy=0, noblink=1, handR=OPENH(-.24, -.10))), (s0 + L * .36, dict(lean=9, roll=6, wide=.5, sad=.3, handR=OPENH(-.20, -.20))), (s0 + L * .8, dict(smile=.4, brow=.7))], (0, -10, 0), 12, 3); hz = m.a.rest["Head"].translation.z
    def f(t, dt): m.step(t, dt); u = ez(t / n); cam((.26, lerp(-12.05, -11.60, u), hz + .04), (0, -10, hz - .06), 46, roll=lerp(-3, 2, u)); return 1.9
    return f
def stop():
    dusk(); y0 = AT["y6"]; t1 = y0 + .16; n = LEN["stop"]; k = actor("kai", "stop", [dict(sad=.6, wide=.6, brow=.5, gx=-.3, **HOLD()), (.22, dict(wide=1, brow=1, gx=0, O=.2, noblink=1, crouch=.07)), (y0 - .04, dict(crouch=-.0, pitch=-14, joy=.7, wide=.3, laugh=.5, smile=1, O=0, sad=0, handL=("Head", (.42, -.02, .42), (1, .3, -.3), (0, -1, 0), .05, .5, (.4, 0, 1)), handR=("Head", (-.42, -.02, .42), (-1, .3, -.3), (0, -1, 0), .05, .5, (-.4, 0, 1)))), (t1 + 1.0, dict(pitch=-4, joy=1))], (0, -10, 0), -4); T = Tower(k, pile(13), [], .8); hz = k.a.rest["Head"].translation.z; S_ = Puff(t1, (0, -10, 2.0), 26, 8, 1.4, 1); st = dict(d=0)
    def f(t, dt):
        k.step(t, dt); S_(t)
        if t >= t1 and not T.free and dt: T.step(t); T.drop(t)
        T.step(t); g = ez(seg(t, t1 - .10, t1 + .30)); u = t / n; j = sum(shake(t, t1 + q, .03, 7) for q in (0, .5, .8)); cam((lerp(-.14, .3, g) + j * sin(t * 77), lerp(-11.9, -15.8, g), lerp(hz + .03, .9, g) + j * cos(t * 90)), (0, -10, lerp(hz + .06, 1.62, g)), lerp(46, 40, g), roll=lerp(-3, 3, u)); return soft()
    return f
def end():
    dusk(); o0, y0 = AT["over"], AT["y7"]; t1 = LAND["end"][0]; e = y0 + D_["y7"]; k = actor("kai", "end", [dict(smile=.8, brow=.3, **POCKS), (y0 - .05, dict(joy=.8, laugh=.4, roll=6, pitch=-4, handR=OPENH(-.26, -.05))), (e + .22, dict(joy=0, laugh=0, smile=.0, wide=1, brow=1, roll=0, noblink=1, handR=POCK["R"])), (e + .50, dict(gx=.75, gy=.1, yaw=26)), (t1, dict(crouch=.10, wince=1, E=.8, yaw=8, gx=0)), (t1 + .22, dict(crouch=.02, wince=0, wide=.2, lid=.35, E=0, smile=-.5, sad=.4, gx=.6, yaw=24))], (.38, -9.98, 0), -42); m = actor("mina", "end", [dict(smile=.7, brow=.4, pitch=-2, **BACKS), (o0 + .5, dict(roll=7, lean=6)), (e, dict(joy=.6, smile=.9)), (e + .34, dict(joy=0, smile=0, wide=1, brow=1, roll=0, lean=0, O=.25, noblink=1)), (e + .58, dict(gx=-.75, yaw=-26)), (t1 + .06, dict(gx=.2, yaw=4, lean=-8, O=.6, pitch=-8, **OPEN(.27, -.20)))], (-.38, -10, 0), 44, 3); T = Tower(k, [], [("box", t1, None)]); n = LEN["end"]; ex = [("big", (-1.0, -9.0, 0), 0, .4), ("case", (1.05, -9.1, 0), 0, -.3), ("books", (-.60, -9.2, 0), 0, .9), ("ball", (.93, -10.4, 0), 0, 0), ("cat", (-.92, -10.5, 0), 0, .5), ("pizza", (.35, -8.9, 0), 0, .7)]; th = [(Thing(q), p, a, z) for q, p, a, z in ex]; [o.put(p, 0, a, z) for o, p, a, z in th]
    def f(t, dt): m.step(t, dt); k.step(t, dt); T.step(t); u = ez(t / n); g = ez(seg(t, e + .3, t1)); j = shake(t, t1, .02, 9); cam((lerp(.1, 0, u), lerp(-14.6, -13.9, u), 1.15 + j * sin(t * 90)), (0, -10, lerp(1.08, 1.18, g)), 46, roll=lerp(2, 0, u)); return 4.3
    return f
FN = dict(hook=hook, give=give, slip=slip, home=home, many=many, carry=carry, ok=ok, lie=lie_, wait=wait, stop=stop, end=end); s1.FN = FN; shot = s1.shot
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
