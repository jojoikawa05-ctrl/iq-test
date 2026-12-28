"""Opening of episode 1 in the 3D style. Usage: opening.py still <shot> <sec> out.png | opening.py part <shot> <i> <n> <dir>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit; from kit import *
FPS = 24
SHOTS = [("stomp", 0, 3.0), ("heli", 3.0, 5.9), ("shoe", 5.9, 8.6), ("arena", 8.6, 12.0), ("door", 12.0, 16.4), ("grow", 16.4, 19.6)]
COLS = ["#E8453C", "#3FA7F0", "#F7F4EC", "#5FC27A", "#F2994B", "#9A6BE0", "#37B8AE"]
# ---------------------------------------------------------------- city
def car(col, s=1., taxi=False):
    r = empty(); obj("b", box(.09, .19, .042, .014), mat(col, .3, spec=.6), r, (0, 0, .036), ol=.0032); obj("c", box(.074, .1, .036, .014), mat("#BFE6F5", .15, spec=.8), r, (0, .008, .07), ol=.0032); obj("r", box(.066, .08, .01, .004), mat(col, .3), r, (0, .008, .09))
    w = cone(.02, .02, .1, 14)
    for y in (-.058, .058): obj("w", w, mat("#1C1A22", .8), r, (0, y, .02), rot=(0, 90, 0), ol=.002)
    for q in (-1, 1): obj("h", ball(.011, 10), mat("#FFF2B0", emit=2.5), r, (q * .03, -.095, .038)); obj("t", ball(.009, 10), mat("#FF3B30", emit=1.5), r, (q * .032, .095, .04))
    r.scale = (s,) * 3; return r
def heli(col="#3E7C8F"):
    r = empty(); obj("b", ball(1, 20), mat(col, .35, spec=.5), r, (0, 0, 0), (.075, .11, .07), ol=.05); obj("g", ball(1, 16), mat("#BFEFFF", .1, spec=.9), r, (0, -.055, .012), (.055, .06, .048), ol=.04); obj("t", cone(.018, .008, .19, 10), mat(col, .35), r, (0, .17, .02), rot=(-90, 0, 0), ol=.004); obj("f", box(.012, .05, .07, .005), mat("#F2994B"), r, (0, .26, .05), ol=.004)
    for q in (-1, 1): obj("s", cone(.006, .006, .17, 8), mat("#22202A"), r, (q * .05, -.01, -.085), rot=(90, 0, 0))
    ro = empty(r, (0, 0, .09)); obj("m", cone(.008, .008, .05, 8), mat("#22202A"), ro, (0, 0, -.015)); [obj("bl", box(.4, .022, .005), mat("#33313D"), ro, rot=(0, 0, a)) for a in (0, 90)]; tr = empty(r, (.012, .26, .06)); obj("tb", box(.004, .1, .012), mat("#33313D"), tr); return r, ro, tr
def building(x, y, w, d, h, col, r):
    def f(b):
        bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=(w, d, h), verts=b.verts); bmesh.ops.translate(b, vec=(0, 0, h / 2), verts=b.verts)
    me = mesh(f); o = obj("bld", me, mat(col, .8), None, (x, y, 0), ol=.006, smooth=False); rf = obj("rf", box(w * 1.05, d * 1.05, .03), mat(dark(col, .75), .8), o, (0, 0, h + .012), ol=.005)
    lit = []; no = []; nx, nz = max(2, int(w / .085)), max(2, int(h / .11)); ny = max(2, int(d / .085))
    for k in range(nz):
        z = .07 + k * (h - .1) / nz + .02
        for i in range(nx): (lit if r.random() < .45 else no).append(((-w / 2 + (i + .5) * w / nx, -d / 2 - .001, z), 0, w / nx * .3))
        for i in range(ny): [(lit if r.random() < .45 else no).append(((q * (w / 2 + .001), -d / 2 + (i + .5) * d / ny, z), 1, d / ny * .3)) for q in (-1, 1)]
    for L, m in ((lit, mat("#FFE08A", emit=1.6)), (no, mat("#40507E", .2, spec=.7))):
        def g(b):
            for (px, py, pz), ax, hw in L:
                hh = .032; P = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]; b.faces.new([b.verts.new((px + u, py, pz + v) if ax == 0 else (px, py + u, pz + v)) for u, v in P])
        obj("win", mesh(g), m, o, smooth=False)
    if r.random() < .6: obj("ac", box(.09, .08, .06, .01), mat("#C9C4D2"), o, (r.uniform(-.2, .2) * w, 0, h + .05), ol=.004)
    if r.random() < .3: obj("an", cone(.004, .003, .3, 6), mat("#3A3442"), o, (w * .3, 0, h + .16))
def tree(x, y, s=1.):
    obj("tr", cone(.012 * s, .009 * s, .1 * s, 8), mat("#7A4A2C"), None, (x, y, .05 * s)); obj("lf", ball(1, 12), mat("#58B368", .8), None, (x, y, .14 * s), (.065 * s, .065 * s, .075 * s), ol=.05)
def city():
    kit.HAZE.update(col=lin("#F6A66E"), a=5.5, b=17); s = reset(spp=6, sky=("#4B5FC4", "#F48C6A", "#FFD08A"), sun=(4.2, (62, 0, -38), "#FFC58A"), amb=.95); light("AREA", (-3, -5, 4), 160, "#8FA8FF", rot=(45, 0, -30), size=4)
    obj("gr", box(60, 60, .1), mat("#B9A7B8", .9), None, (0, 0, -.052), smooth=False); r = random.Random(5); pal = ["#E07A5F", "#81B29A", "#F2CC8F", "#6C8EBF", "#C08497", "#7D83B8", "#E9A178", "#5FA8A0"]
    for x in (-3.3, 0, 3.3): obj("rd", box(1.0, 60, .01), mat("#5B5668", .9), None, (x, 0, .0), smooth=False); [obj("ln", box(.025, .16, .004), mat("#FFF6DC"), None, (x, y * .34 - 8, .007), smooth=False) for y in range(48)]
    for y in (-3.4, 1.6, 6.4): obj("rd", box(60, .8, .01), mat("#5B5668", .9), None, (0, y, .0015), smooth=False)
    for gx in range(-5, 6):
        for gy in range(-1, 9):
            x, y = gx * 1.1 + (.55 if gx >= 0 else -.55) * (1 if gx else 0), gy * 1.25 - .9
            if gx == 0 or min(abs(x - q) for q in (-3.3, 0, 3.3)) < .85 or min(abs(y - q) for q in (-3.4, 1.6, 6.4)) < .75: continue
            far = max(0, y) * .12; building(x, y, r.uniform(.55, .8), r.uniform(.55, .8), r.uniform(.45, 1.15) + far + abs(x) * .06, r.choice(pal), r)
    for q in (-1, 1): [tree(q * .62, y * .55 - 3.2, r.uniform(.8, 1.2)) for y in range(6, 18) if abs(y * .55 - 3.2 - 1.6) > .5]
    return s
def drop(t, t0, g=9., v=1.4):
    """Car thrown up by a stomp: height and spin."""
    d = t - t0; 
    if d < 0: return 0, 0
    z = v * d - g * d * d / 2; T = 2 * v / g
    if d < T: return z, d / T
    d -= T; z2 = v * .4 * d - g * d * d / 2; return max(0, z2), 1
def shot_stomp():
    city(); P = Puppet("jersey"); r = random.Random(2); cars = []
    for i in range(14): c = car(COLS[i % 7], 1.05); cars.append((c, r.choice((-.27, .27)), -2.6 + i * .33, r.uniform(-.5, .5)))
    hs = [heli(), heli("#8F4B3E")]
    def f(t):
        k = seg(t, .2, .55); st = k * k; up = .62 * (1 - st) + .06 * sin(t * 12) * (1 - k); hit = t - .55; q = max(0, hit); im = math.exp(-q * 6) if hit > 0 else 0
        P.pose(z=0, hip=.52 - .1 * im + .02 * sin(t * 3), sq=1 - .14 * im, lean=4 + 6 * im, fl=(-.24, .25, 0), fr=(.2, lerp(-.25, -.55, st), up), frp=-24 * (1 - k), hl=(-.55, -.1, .35 + .1 * sin(t * 4)), hr=(.55, -.15, .3 + .12 * sin(t * 4 + 1)), head=(6 * sin(t * 1.7), 16 - 6 * ease(t - 1.4), 3 * sin(t * 2)), ex="worry" if t > 1.3 else "shock", gaze=(.3 * sin(t * 2.4), .55), blink=blinkat(t, (1.9,)))
        for i, (c, x, y, dy) in enumerate(cars):
            z, sp = drop(t, .55 + abs(y + .55) * .09, v=1.7 / (1 + abs(y + .55) * .7)); yy = y - .5 * min(t, .55) * (1 if x < 0 else -1); xx = x + (x - .2) * .25 * sp
            c.location = (xx, yy, z); c.rotation_euler = (z * 2 * dy, z * 3 * dy, (0 if x < 0 else pi) + dy * sp * 1.3)
        for i, (h, ro, tr) in enumerate(hs): a = t * 1.3 + i * 3; h.location = (1.05 * cos(a), .1 + .8 * sin(a), 1.75 + .12 * sin(t * 2 + i)); h.rotation_euler = (.2, 0, a + pi); ro.rotation_euler[2] = t * 31 + i; tr.rotation_euler[0] = t * 40
        g = ease(seg(t, .75, 2.1)); s = im * .05; cam((.5 - .1 * g + s * sin(t * 70), -2.3 - .75 * g, .12 + .12 * g + s * sin(t * 83)), (lerp(.18, .02, g), lerp(-.5, -.1, g), lerp(.2, 1.25, g)), lerp(25, 23, g), roll=lerp(-5, 3, g))
    return f
def shot_heli():
    city(); P = Puppet("jersey"); hs = [heli(), heli("#8F4B3E"), heli("#5A6E3A")]
    def f(t):
        A = lambda i: t * 2.1 + i * 2.1; a0 = A(0); sw = sin(pi * seg(t, 1.25, 1.75)); sw2 = sin(pi * seg(t, 2.05, 2.5)); gx = cos(a0) * .8
        P.pose(z=0, lean=3 + 3 * sin(t * 2), hip=.5, fl=(-.2, .1, 0), fr=(.2, -.1, 0), head=(16 * cos(a0), -4 + 5 * sin(a0), 6 * sin(t * 3)), gaze=(gx, -.35 + .3 * sin(a0)), ex="angry" if t > 1.15 else "worry", talk=0, blink=blinkat(t, (.7, 2.0)), hr=(.42 + .2 * sw, -.25 - .1 * sw, .3 + .75 * sw), hl=(-.42 - .2 * sw2, -.25 - .1 * sw2, .3 + .75 * sw2), sq=1 + .03 * sin(t * 4))
        for i, (h, ro, tr) in enumerate(hs):
            a = A(i); wob = .25 * (sw if i == 0 else sw2 if i == 1 else 0); h.location = ((.78 + wob) * cos(a), -.05 + .78 * sin(a), 1.42 + .2 * sin(t * 2.3 + i * 2) + wob); h.rotation_euler = (.25, wob * 4 * sin(t * 25), a + pi); ro.rotation_euler[2] = t * 31 + i; tr.rotation_euler[0] = t * 40
        g = t / 2.9; cam((-.75 + 1.0 * g, -3.1 + .35 * g, 1.2), (.02, 0, 1.3), 37, roll=2 * sin(t * 1.3))
    return f
def shot_shoe():
    city(); P = Puppet("jersey"); r = random.Random(4); cars = [(car(COLS[(i * 3) % 7], 1.05), (-.33, -.12, .1, .3)[i % 4], -1.0 - (i // 4) * .27 - r.uniform(0, .05), r.random() * 6) for i in range(16)]
    def f(t):
        k = ease(seg(t, .5, 1.3)); wg = sin(t * 9) * (1 if t < .55 else 0); lift = sin(pi * seg(t, 1.75, 2.35)); g = t / 2.7
        P.pose(hip=.5 - .2 * k, lean=30 * k, fl=(-.34, .35, 0), fr=(.02, -.5, .16 * lift), frp=-6 * max(0, wg) - 14 * lift, hl=(-.42, -.2, .05 + .1 * k), hr=(.42, -.25, .1 + .1 * k), head=(4 * sin(t * 3), 6 * k, 9 * sin(t * 2.2) * k), gaze=(.1 * sin(t * 5), .8), ex="worry" if t < 1.7 else "fear", blink=blinkat(t, (1.45,)))
        for i, (c, x, y, ph) in enumerate(cars): j = max(0, sin(t * 11 + ph)) * .03 * (1 if (t * 1.6 + ph) % 2 < 1.2 else 0); c.location = (x, y - .25 * (1 - ease(seg(t, 0, .4 + i * .02))), j); c.rotation_euler = (j * 3, 0, pi)
        cam((-.95 + .3 * g, -2.75 + .2 * g, .62), (.0, -.45, .58), 28, roll=-3)
    return f
# ---------------------------------------------------------------- arena
def shot_arena():
    kit.HAZE.update(a=1e6, b=2e6); reset(spp=6, sky=("#0B0F26", "#1C2350"), sun=None, amb=2.0); light("SPOT", (-3.5, -4, 6), 2600, "#FFE9BF", rot=(38, 0, -40), size=.4, spot=45); light("SPOT", (3.5, 3.5, 5.5), 1300, "#6FA8FF", rot=(-40, 0, 130 + 0), size=.4, spot=60); light("AREA", (0, -5, 3.5), 300, "#FFE2C4", rot=(58, 0, 0), size=3)
    obj("fl", box(12, 9, .1), mat("#D98E4A", .25, spec=.6), None, (0, 0, -.05), smooth=False); W = mat("#FFF3DC", .4); [obj("pl", box(12, .012, .002), mat("#B8733A", .4), None, (0, y * .5 - 4, .001), smooth=False) for y in range(17)]
    obj("cc", lathe([(1.3, 0), (1.3, .004), (1.24, .004), (1.24, 0)], 48), W, None); obj("ml", box(.05, 9, .004), W, None, smooth=False); obj("in", cone(1.0, 1.0, .004, 40), mat("#C0392B", .4), None)
    r = random.Random(8); crowd = []; body = lathe([(.02, 0), (.15, .0), (.17, .2), (.1, .36), (.02, .38)], 12); hd = ball(.15, 14)
    for k in range(6):
        obj("st", box(17, .7, .34), mat("#2B2F5E" if k % 2 else "#343A72", .8), None, (0, 4.6 + k * .7, .17 + k * .34 - .1), smooth=False)
        for i in range(24):
            x = (i - 11.5) * .62 + r.uniform(-.1, .1); e = empty(None, (x, 4.5 + k * .7, .24 + k * .34)); c = r.choice(COLS); obj("b", body.copy(), mat(c, .8), e, ol=.012); obj("h", hd.copy(), mat(r.choice(["#F4B78A", "#A9683F", "#EBAA80", "#7A4A2C"]), .7), e, (0, 0, .48), ol=.012); obj("hh", hd.copy(), mat(r.choice(["#231820", "#6B3A24", "#D9A441"]), .6), e, (0, .03, .53), (1.04, 1, .92))
            if r.random() < .3: obj("arm", cone(.035, .035, .3, 8), mat(c, .8), e, (.17, 0, .45), rot=(0, 20, 0))
            crowd.append((e, r.random() * 6, r.uniform(3, 6)))
    for q in (-1, 1): [obj("lp", ball(.13, 14), mat("#FFF7DC", emit=9), None, (q * (1.6 + i * .5), 5.5, 4.3 + i * .12)) for i in range(5)]
    pole = obj("po", box(.14, .14, 2.4, .02), mat("#E8453C"), None, (0, 3.6, 1.2), ol=.014); obj("bb", box(1.3, .06, .8, .02), mat("#FFFFFF", .2), None, (0, 3.3, 2.6), ol=.014); obj("sq", box(.45, .01, .34), mat("#E8453C"), None, (0, 3.26, 2.5)); obj("ri", lathe([(.24, 0), (.26, .02), (.24, .04), (.22, .02), (.24, 0)], 24), mat("#FF7A2F"), None, (0, 3.0, 2.28), ol=.01)
    P = Puppet("jersey"); mic = empty(P.hand[1], (0, -.06, -.07)); mic.rotation_euler = (0, 0, 0); mk = [obj("mb", cone(.026, .034, .2, 14), mat("#2A2833", .4), mic, (0, 0, 0), ol=.008), obj("mh", ball(.055, 16), mat("#9BA1B0", .35, spec=.8), mic, (0, 0, .12), ol=.008)]; words = (.55, .95, 1.4, 1.85)
    def f(t):
        tk = max([sin(pi * seg(t, w, w + .32)) for w in words]); gr = back(seg(t, 2.45, 2.85)) * .55 + back(seg(t, 2.9, 3.25)) * .65 if t > 2.45 else 0; hop = abs(sin(t * 7)) * .02 * (tk > .05); sh = t > 2.4; L = 1 + gr
        P.pose(z=hop, legs=1 + gr * 1.3, torso=1 + gr * .5, sq=1 + .05 * tk - (.12 * sin(pi * seg(t, 2.3, 2.5))), lean=-4 * tk, hl=(-.42 - .2 * tk, -.15, .1 + .5 * tk) if not sh else (-.5, -.15, .55), hr=(.14, -.44, .44 + gr * .24) if not sh else (.5, -.2, .5), elbow=(1, -.2), head=(9 * sin(t * 2.2), -7 * tk + (14 if sh else 0), 7 * sin(t * 3.1)), ex="shock" if sh else "joy" if tk < .05 and t < .5 else "smug", talk=tk, gaze=(0, .7) if sh else (.5 * sin(t * 2.2), 0), blink=blinkat(t, (.35, 2.32)))
        Rm = P.hand[1].rotation_euler.to_matrix().inverted(); mic.rotation_euler = (Rm @ Euler((rad(-22), 0, 0)).to_matrix()).to_euler()
        for e, ph, v in crowd: e.location[2] = e.location[2] if False else round(e.location[2], 6); e["z0"] = e.get("z0", e.location[2]); e.location[2] = e["z0"] + max(0, sin(t * v * (0.6 if sh else 1.2) + ph)) * (.05 if sh else .13)
        g = ease(t / 2.3); u = ease(seg(t, 2.4, 3.2)); cam((-1.25 + 1.0 * g, -3.6 + .7 * g - 1.5 * u, .8 - .15 * u), (0, 0, lerp(1.05, 1.02, g) + .62 * u), 34 - 4 * u, roll=2.5 - 4 * g)
    return f
# ---------------------------------------------------------------- school
def hall():
    kit.HAZE.update(a=1e6, b=2e6); reset(spp=6, sky=("#BFE4FF", "#FFF6E0"), sun=None, amb=.65)
    obj("fl", box(4.4, 16, .1), mat("#E9DCC3", .18, spec=.6), None, (0, 3, -.05), smooth=False); [obj("t", box(.55, .55, .002), mat("#CFE0D2", .2, spec=.6), None, (-1.93 + i * .55, j * .55 - 4.5, .001), smooth=False) for i in range(8) for j in range(28) if (i + j) % 2]
    WL = mat("#F3E3BD", .9); obj("wl", box(.1, 16, 3.2), WL, None, (-2.2, 3, 1.6), smooth=False); obj("wr", box(.1, 16, 3.2), WL, None, (2.2, 3, 1.6), smooth=False); obj("ce", box(4.4, 16, .1), mat("#FBF6EA", .9), None, (0, 3, 3.2), smooth=False)
    for q, n0 in ((-1, 0), (1, 1)):
        for i in range(22):
            y = -4.2 + i * .5
            if q == 1 and 1.4 < y < 3.2: continue
            o = obj("lk", box(.4, .47, 1.75, .02), mat(["#3E8FD0", "#357FBD"][i % 2], .4, spec=.5), None, (q * 1.95, y, .9), ol=.01); [obj("sl", box(.012, .26, .02), mat("#24598A"), o, (-q * .2, 0, .55 + k * .06), smooth=False) for k in range(4)]; obj("hd", box(.03, .03, .14, .008), mat("#E9EDF2", .3, spec=.8), o, (-q * .21, .14, .05))
    for i in range(4): obj("la", box(.9, .5, .05, .01), mat("#FFF9E8", emit=5), None, (0, -2.5 + i * 2.6, 3.13)); light("AREA", (0, -2.5 + i * 2.6, 3.05), 55, "#FFF1D6", size=.9)
    for i, c in enumerate(("#E8453C", "#FAC832", "#5FC27A")): obj("ps", box(.02, .5, .36), mat(c, .8), None, (-2.13, -2 + i * 1.6, 2.3), ol=.01, smooth=False)
    light("AREA", (-1.6, -5.0, 2.8), 130, "#FFE2B0", rot=(55, 0, -25), size=1.6)
def shot_door():
    hall(); fr = mat("#8A5A34", .5); wall = mat("#F3E3BD", .9); Y = 2.6
    for q in (-1, 1): obj("w", box(1.55, .12, 3.2), wall, None, (q * 1.42, Y, 1.6), smooth=False); obj("fr", box(.1, .2, 2.15, .02), fr, None, (q * .67, Y, 1.07), ol=.012)
    obj("wt", box(1.29, .12, 1.0), wall, None, (0, Y, 2.72), smooth=False); obj("ft", box(1.44, .2, .1, .02), fr, None, (0, Y, 2.17), ol=.012); D = empty(None, (-.62, Y, 0)); obj("dr", box(1.22, .07, 2.1, .02), mat("#E07A3F", .5), D, (.61, 0, 1.06), ol=.012); obj("wn", box(.5, .08, .6, .02), mat("#BFE6F5", .15, spec=.8), D, (.61, 0, 1.55), ol=.01); obj("kn", ball(.05, 14), mat("#FFD45E", .25, spec=.9), D, (1.1, -.08, 1.0), ol=.008); light("AREA", (0, 4.6, 2.4), 120, "#FFE7B8", rot=(-60, 0, 0), size=1.2)
    P = Puppet("hero"); A = Puppet("priya"); B = Puppet("kid1"); C = Puppet("kid2")
    def f(t):
        op = back(seg(t, .25, .7)); D.rotation_euler[2] = -op * rad(108); w = seg(t, .45, 3.5); y = lerp(4.0, -.9, w); ph = w * 21; stop = t > 3.5
        if not stop: P.walk(ph, .24, .15, y=y, x=.0, ex="joy" if t < 2.4 else "smug", talk=0, head=(12 * sin(t * 2), -3, 5 * sin(ph)), gaze=(.5 * sin(t * 2), 0), blink=blinkat(t, (1.6,)))
        else: q = t - 3.5; wv = sin(q * 16) * .1; P.pose(y=-.9, ex="joy", hr=(.42 + wv, -.15, .85), hl=(-.32, -.1, .12), sq=1 + .09 * math.exp(-q * 5) * cos(q * 18), head=(0, -4, 8 * sin(q * 5)), hrot=((0, 0, 0), (0, 0, 0)))
        near = lambda yy: ease(seg(y, yy + 1.6, yy)); 
        for p, x, yy, yaw, ex, s in ((A, -1.18, .9, 55, "joy", 0), (B, 1.3, .9, -60, "neutral", 2), (C, 1.3, 1.95, -50, "smug", 4)): n = near(yy); wv = sin(t * 14 + s) * .09 * n; p.pose(x=x, y=yy, yaw=yaw + (-35 if yaw > 0 else 35) * ease(seg(y, yy, yy - 1.6)), ex=ex if n < .4 else "joy", hr=(.36 + wv, -.12, lerp(.1, .82, n)), sq=1 + .025 * sin(t * 3 + s), head=(10 * sin(t * 1.3 + s), 0, 5 * sin(t * 1.9 + s)), blink=blinkat(t, (.8 + s * .3, 2.9 + s * .1)))
        g = ease(t / 4.4); cam((.35 - .35 * g, lerp(-2.2, -4.3, g), lerp(1.25, 1.35, g)), (0, lerp(2.0, -.9, g), lerp(1.2, 1.12, g)), 30, roll=1.5 * sin(t))
    return f
def shot_grow():
    hall(); P = Puppet("hero"); A = Puppet("priya"); lamp = obj("hl", cone(.32, .16, .22, 24), mat("#E8453C", .4), None, (-.32, -.9, 2.86), ol=.012); obj("bu", ball(.09, 14), mat("#FFF3C0", emit=8), lamp, (0, 0, -.1)); G = ((.75, .16), (1.45, .2), (2.05, .27))
    def f(t):
        tk = max(0, sin(t * 15)) * (t < .6) * .9 + .1 * (t < .6); g = 0; imp = 0
        for t0, a in G:
            if t > t0: q = t - t0; g += a * (1 + .8 * math.exp(-q * 8) * sin(q * 26)) * min(1, q / .07); imp = max(imp, math.exp(-q * 7))
        an = max([sin(pi * seg(t, t0 - .14, t0)) for t0, _ in G]); bonk = max(0, t - 2.12); big = t > .8
        P.pose(x=-.32, y=-.9, yaw=26 if t < .7 else 12, legs=1 + 1.15 * g, torso=1 + .85 * g, sq=1 - .16 * an, roll=5 * sin(t * 3) * (0 if big else 1), ex="smug" if t < .7 else "shock" if t < 2.1 else "fear", talk=tk, gaze=(.6, 0) if t < .7 else (.1, .85) if t < 1.9 else (.2, -.7), head=(22, 0, 6) if t < .7 else (4 * sin(t * 9), 20 if t < 1.9 else -8, 5 * sin(t * 6)), hl=(-.45, -.15, .2 + .2 * imp), hr=(.2, -.42, .35) if t < .7 else (.45, -.15, .2 + .2 * imp), blink=blinkat(t, (.3,)))
        lamp.rotation_euler = (0, .5 * math.exp(-bonk * 1.5) * sin(bonk * 11) if bonk else 0, 0)
        A.pose(x=.85, y=-.55, yaw=-38, ex="neutral" if t < .8 else "shock", gaze=(-.4, 0) if t < .8 else (-.3, -.75), head=(0, -10 * ease(seg(t, .8, 1.3)) - 9 * ease(seg(t, 1.9, 2.3)), 4 * sin(t * 2)), hl=(-.3, -.1, .1) if t < .9 else (-.26, -.32, .62), hr=(.3, -.1, .1) if t < .9 else (.26, -.32, .62), lean=-9 * ease(seg(t, .9, 1.3)), blink=blinkat(t, (.5, 1.75)))
        u = ease(seg(t, .7, 2.3)); cam((.15 + .15 * u, -4.35 - .55 * u, 1.25 - .15 * u), (.2, -.8, 1.15 + .32 * u), 33 - 3 * u, roll=1.5 * sin(t * 1.4) + imp * 1.2 * sin(t * 60))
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
