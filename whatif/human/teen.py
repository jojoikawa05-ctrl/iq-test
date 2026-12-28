"""Teen cast (17-18): real proportions of about six heads, defined faces, street clothes. Same skeleton and motion as Actor."""
from motion import *; import body
A17 = (("young", .82), ("child", .18))
def _c(sex, race, skin, hair, iris, top, bot, shoe, style, **k): return dict(teen=1, sex=sex, age=A17, race=race, skin=skin, hair=hair, iris=iris, top=top, bot=bot, shoe=shoe, style=style, weight="averageweight", baggy=.9, **k)
CAST.update(
    hero=_c("male", "caucasian", "#F3B48C", "#3A2230", "#8A5A2A", "#2A2540", "#3B3F63", "#FF4A5A", "fringe", sleeve="#FFC21A", phones="#FF4A5A", logo="#FFC21A"),
    jersey=_c("male", "caucasian", "#F3B48C", "#3A2230", "#8A5A2A", "#FFC21A", "#FFC21A", "#FF4A5A", "fringe", jersey=1),
    priya=_c("female", "african", "#A8623C", "#2C1B3C", "#7A4420", "#FF3F8E", "#2B2A4A", "#F4F1FF", "pony", tall=1.17, tie="#22E0D0", logo="#22E0D0"),
    dax=_c("male", "caucasian", "#EBAA84", "#F0C24E", "#2F7FB0", "#5A2BE0", "#23233E", "#F4F1FF", "swept", tall=1.27, sleeve="#1D1B33"),
    kid1=_c("male", "african", "#8E5434", "#1F1626", "#4A2A18", "#12B98A", "#33345A", "#FFB02E", "locs", tall=1.24, stripe="#FFFFFF"),
    kid2=_c("female", "caucasian", "#F6C2A0", "#F2552C", "#2FA06A", "#2F7CFF", "#3A2C6A", "#F4F1FF", "bob", tall=1.15),
    kid3=_c("male", "african", "#7E4A2E", "#1A1420", "#4A2A18", "#E63E3E", "#2B2A4A", "#F4F1FF", "locs"), kid4=_c("female", "asian", "#F0B994", "#241A38", "#4A2A18", "#8A4BFF", "#2B2A4A", "#FF4A5A", "bob", tall=1.15))
class Teen(Actor):
    def face(s, G, eyeL, eyeR, bv):
        L = s.L; fem = L["sex"] == "female"; HR = s.HR = .1005 if not fem else .0985; s.eyes = []; C = s.hc = V((0, s.neck[1] - .016, s.neck[2] + HR * 1.02)); jw = .86 if fem else 1.0
        Zs = [-1.20, -1.12, -.98, -.80, -.58, -.30, 0, .30, .58, .82, 1.0, 1.10]; X = [.10, .24, .40 * (jw * .5 + .5), .60 * jw, .75 * (jw * .4 + .6), .82, .85, .87, .82, .66, .42, .05]; F = [.62, .80, .84, .83, .84, .85, .84, .87, .80, .62, .38, .04]; B = [-.40, -.25, -.02, .25, .55, .82, .98, 1.02, .94, .74, .46, .04]
        def surf0(d):
            t = math.asin(max(-1, min(1, d.z))) / (pi / 2); z = lerp(-.05, 1.10, sin(t * pi / 2)) if t > 0 else lerp(-.05, -1.20, sin(-t * pi / 2)); x_, f_, b_ = np.interp(z, Zs, X), np.interp(z, Zs, F), np.interp(z, Zs, B); a = math.atan2(d.x, -d.y); c = (b_ - f_) / 2; h = (b_ + f_) / 2; ca, sa = cos(a), sin(a); k = (abs(ca) ** 2.25 + abs(sa) ** 2.25) ** (-1 / 2.25) if ca > 0 else 1.0; return V((x_ * sa * k, c - h * ca * k, z)) * HR
        me = bpy.data.meshes.new("h"); b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=6, radius=1); g = lambda p, q, w: math.exp(-sum(((p[i] / HR - q[i]) / w[i]) ** 2 for i in range(3)))
        for q in b.verts:
            p = surf0(q.co.normalized()); m = V((abs(p.x), p.y, p.z)); p.y += HR * (.115 * g(m, (.33, -.75, -.03), (.21, .5, .15)) - .045 * g(m, (.30, -.8, .20), (.26, .5, .08)) - .035 * g(m, (.50, -.6, -.28), (.18, .5, .14)) - .05 * g(m, (0, -.8, -1.04), (.18, .5, .13)) + .03 * g(m, (0, -.8, -.87), (.22, .5, .07)) - .045 * g(m, (0, -.8, -.68), (.24, .5, .13))); q.co = C + p
        E = [((0, -.86, -.17), (.060, .090, .20)), ((0, -.945, -.36), (.080, .095, .070)), ((.075, -.86, -.385), (.050, .075, .045)), ((-.075, -.86, -.385), (.050, .075, .045)), ((0, -.82, .0), (.070, .06, .14))]
        for sg in (-1, 1): E += [((sg * .86, .10, -.15), (.055, .15, .25)), ((sg * .90, .16, -.04), (.055, .16, .15))]
        for c, w in E:
            for q in bmesh.ops.create_icosphere(b, subdivisions=3, radius=1)["verts"]: k = q.co.copy(); q.co = C + V([(c[i] + k[i] * w[i]) * HR for i in range(3)])
        b.to_mesh(me); b.free(); o = obj("head", me, s.skin); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .0021; m = o.modifiers.new("s", "SMOOTH"); m.factor = .6; m.iterations = 7; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); nm = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = nm; nm.polygons.foreach_set("use_smooth", [True] * len(nm.polygons)); nm.materials.clear(); nm.materials.append(s.skin); s.head = o
        s.hb = BVHTree.FromPolygons([q.co[:] for q in nm.vertices], [tuple(p.vertices) for p in nm.polygons]); co = np.array([q.co[:] for q in nm.vertices]); at = nm.color_attributes.new("blush", "FLOAT_COLOR", "POINT"); q_ = (co - np.array(C)) / HR; bl = np.zeros(len(co))
        for c, r0, k0 in (((.52, -.66, -.30), .24, .16), ((-.52, -.66, -.30), .24, .16), ((0, -1.0, -.36), .13, .20)): bl = np.maximum(bl, k0 * np.exp(-((q_ - c) ** 2).sum(1) / r0 ** 2))
        at.data.foreach_set("color", np.repeat(bl[:, None], 4, 1).astype(np.float32).ravel()); s.jaw = lambda p: -.20 * HR * float(smoothstep((C.z - HR * .58 - p[2]) / (HR * .30))) * float(smoothstep((C.y + .1 * HR - p[1]) / (HR * .7)))
        o.shape_key_add(name="Basis"); k = o.shape_key_add(name="jaw"); d = co.copy(); d[:, 2] += [s.jaw(p) for p in co]; k.data.foreach_set("co", d.astype(np.float32).ravel()); k.value = 0; s.attach(o, "Head")
        er = s.eyer = HR * (.285 if fem else .265); em = eyemat(L["iris"]); s.lids = []; s.ec = []; ink = mat("#1A0F1C", .5)
        for sg in (1, -1):
            c = C + V((sg * HR * .345, -HR * .575, -HR * .02)); s.ec.append(c); e = obj("eye", ball(1, 40), em, None, c, (er, er, er)); s.attach(e, "Head"); s.eyes.append(e); lid = []
            for up in (1, -1):
                h = empty(None, c); s.attach(h, "Head"); lo = obj("lid", mesh(body._cap), s.skin, h, scale=(er * 1.05, er * 1.05, er * 1.05 * up)); t = lo.modifiers.new("s", "SOLIDIFY"); t.thickness = .05; t.offset = 0; lid.append(h)
                if up == 1:
                    tube([V((sin(a) * er * 1.09, -cos(a) * er * 1.09, 0)) for a in np.linspace(-1.35, 1.35, 15)], er * (.075 if fem else .058), ink, [.2, .6, .9] + [1.0] * 9 + [.9, .6, .2]).parent = h
                    if fem: tube([V((sg * sin(a) * er * j, -cos(a) * er * j, z * er)) for a, j, z in ((.85, 1.09, .0), (1.10, 1.14, .05), (1.28, 1.24, .20))], er * .085, ink, [.8, 1, .1]).parent = h
            s.lids.append(lid)
        s.hm = hm = hairmat(L["hair"]); s.brow = [Tube(9, HR * (.050 if not fem else .034), hm, [.75, 1.1, 1.25, 1.25, 1.15, 1.0, .8, .55, .2], .5) for _ in "LR"]; tint = lambda k: "#%02x%02x%02x" % tuple(int(int(L["skin"][i:i + 2], 16) * q) for i, q in zip((1, 3, 5), k)); s.lip = Tube(24, HR * (.021 if fem else .015), skinmat(tint((.80, .42, .46) if fem else (.74, .50, .50)), "lip"), None, .8, loop=True); [s.attach(x.o, "Head") for x in s.brow + [s.lip]]
        s.mouth = [Patch(m) for m in (mat("#3A0C1C", .6), mat("#FBF8F0", .3, spec=.5), mat("#D9566A", .5))]; [s.attach(x.o, "Head") for x in s.mouth]; s.hairdo(hm); s.extras(); s.look()
    def extras(s):
        L = s.L; HR = s.HR; n = s.rest["Neck"].translation
        if L.get("phones"):
            m = mat(L["phones"], .3, spec=.6); d = mat("#201C34", .5); c = V((0, n.y - .004, n.z + .030)); P = [c + V((.082 * sin(a), .078 * cos(a), .016 * cos(a))) for a in np.linspace(-2.2, 2.2, 17)]; s.attach(tube(P, .0085, m, flat=1.3), "Spine2")
            for p, sg in ((P[0], -1), (P[-1], 1)): q = p + V((sg * .000, -.012, -.012)); s.attach(obj("cup", lathe([(0, -.018), (.024, -.018), (.031, -.010), (.031, .006), (.024, .014), (0, .015)], 28), m, None, q, rot=(68, 0, sg * 22)), "Spine2"); s.attach(obj("pad", lathe([(0, .013), (.026, .013), (.028, .020), (.020, .027), (0, .025)], 28), d, None, q, rot=(68, 0, sg * 22)), "Spine2")
        if L.get("logo"):
            me = s.top.data; tr = BVHTree.FromPolygons([q.co[:] for q in me.vertices], [tuple(p.vertices) for p in me.polygons]); z0 = s.rest["Spine2"].translation.z + (.045 if L["sex"] == "male" else .02); B_ = [(.25, 1), (-.55, -.12), (-.05, -.12), (-.3, -1), (.6, .22), (.1, .22), (.45, 1)]
            def bolt(b):
                F = []
                for sg in (0, 1): F.append([b.verts.new((x * .052, 0, z * .062)) for x, z in B_])
                bmesh.ops.delete(b, geom=F[1], context="VERTS"); b.faces.new(F[0]); bmesh.ops.triangulate(b, faces=b.faces[:]); bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=3, use_grid_fill=True)
                for v in b.verts: h = tr.ray_cast(V((v.co.x, -1, z0 + v.co.z)), V((0, 1, 0))); v.co = (h[0] + V((0, -.0095, 0))) if h[0] else V((v.co.x, -.1, z0 + v.co.z))
            s.attach(obj("logo", mesh(bolt), mat(L["logo"], .5)), "Spine2")
        if L["sex"] == "female": [s.attach(obj("ear", ball(.0065, 14), mat("#FFD23A", .2, spec=.9), None, s.hc + V((sg * HR * .90, HR * .06, -HR * .44))), "Head") for sg in (-1, 1)]
    def look(s, gaze=(0, 0), lid=0., low=0., wide=0., brow=0., angry=0., open=0., smile=0., width=1., jaw=None, blink=0., side=0.):
        C, HR, er = s.hc, s.HR, s.eyer; fem = s.L["sex"] == "female"
        for e, l, sg in zip(s.eyes, s.lids, (1, -1)):
            e.rotation_euler = (rad(gaze[1] * 20), 0, rad(gaze[0] * 27)); q = max(lid, blink); tl = rad(-sg * (7 if fem else 4)); l[0].rotation_euler = Euler((rad(lerp(-33 - 17 * wide + gaze[1] * -9, 12, q)), 0, 0)).to_matrix().to_euler(); l[0].rotation_euler.y = tl; l[1].rotation_euler = (rad(lerp(37 + 12 * wide - 7 * max(0, smile), 4, max(low, blink * .55))), tl, 0)
        for t, c, sg in zip(s.brow, s.ec, (1, -1)):
            P = []
            for k in range(9): a = k / 8; x = c.x + sg * er * lerp(-1.0, 1.35, a); z = c.z + er * (1.12 + .26 * sin(pi * min(1, a * .95)) - .08 * a + brow * .42 + angry * (a - .5) * .85); P.append(s.front(x, z, .0018))
            t.set(P)
        j = open * .9 if jaw is None else jaw; s.head.data.shape_keys.key_blocks["jaw"].value = j; mz = C.z - HR * .665; w = HR * (.235 + .055 * abs(smile)) * width; h1 = HR * .035 * open; h2 = HR * .21 * open; sm = smile * HR * .075; U, D = [], []
        def fj(x, z, off):
            z0 = z
            for _ in range(4): z0 = z - s.jaw(s.front(x, z0)) * j
            p = s.front(x, z0, off); p.z = z; return p
        for k in range(13): a = k / 12 * 2 - 1; cz = mz + sm * (abs(a) ** 1.8 - .5) + side * a * HR * .05; rr = (1 - abs(a) ** 2.3) ** .62 if abs(a) < 1 else 0; x = a * w + side * HR * .04; U.append((x, cz + h1 * rr)); D.append((x, cz - h2 * rr - .0003))
        up = [fj(x, z, .001) for x, z in U]; dn = [fj(x, z, .001) for x, z in D]; f = lambda y: V((0, y, 0)); s.lip.set([p + f(-.0008) for p in up] + [p + f(-.0008) for p in dn[1:-1][::-1]]); on = open > .04; s.mouth[0].set(up, dn, on); th = lambda k: min(.42, .0075 / max(1e-4, (up[k] - dn[k]).length)) if on else 0
        s.mouth[1].set([up[k] + f(-.0005) for k in range(1, 12)], [up[k].lerp(dn[k], th(k)) + f(-.0005) for k in range(1, 12)], open > .12); s.mouth[2].set([up[k].lerp(dn[k], .66 + .25 * abs(k - 6) / 4) + f(-.0004) for k in range(2, 11)], [dn[k] + f(-.0004) for k in range(2, 11)], open > .3)
    def hairdo(s, hm):
        L, C, HR = s.L, s.hc, s.HR; r = random.Random(4); st = L["style"]; fem = L["sex"] == "female"
        def surf(az, el, off=0.): d = V((cos(rad(el)) * sin(rad(az)), -cos(rad(el)) * cos(rad(az)), sin(rad(el)))); h = s.hb.ray_cast(C + d * 1.0, -d); return (h[0] if h[0] else C + d * HR) + d * off * HR, d
        line = lambda az: float(np.interp(abs((az + 180) % 360 - 180), [0, 35, 55, 68, 80, 100, 116, 180], [40, 38, 28, 12, 10, 0, -26, -36]))
        def cap(b, th=.07):
            na, ne = 84, 18; R = []
            for i in range(ne): k = i / (ne - 1); R.append([b.verts.new(surf(a * 360 / na - 180, lerp(89, line(a * 360 / na - 180), k), th * (1 - k ** 4) + .008)[0]) for a in range(na)])
            for A, D in zip(R, R[1:]): [b.faces.new((A[j], D[j], D[(j + 1) % na], A[(j + 1) % na])) for j in range(na)]
            b.faces.new(R[0]); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        s.attach(obj("cap", mesh(cap), hm), "Head")
        def lock(az, e0, e1, w, lift, tw=0, curl=0., n=8, base=.06, tip=.05, flat=.5, belly=.08, m=hm):
            P = []
            for k in range(n): a = k / (n - 1); p, d = surf(az + tw * a, lerp(e0, e1, a), base + lift * a ** 1.6 + belly * sin(pi * a)); P.append(p + V((0, 0, curl * HR * a * a)))
            s.attach(tube(P, w * HR, m, list(np.interp(np.linspace(0, 1, n), [0, .15, .45, .7, .9, 1], [.5, .95, 1.1, .9, .45, tip])), flat=flat, centre=C), "Head")
        def hang(az, e0, zend, w, out=.10, back_=0., m=hm):
            """Strand that leaves the scalp and then falls straight down."""
            P = [surf(az, lerp(e0, 5, k / 3), .07 + out * k / 3)[0] for k in range(4)]; p = P[-1]; zt = C.z + zend * HR; P += [V((p.x * (1 - .06 * k), p.y + back_ * HR * k / 4, lerp(p.z, zt, k / 4))) for k in range(1, 5)]; s.attach(tube(P, w * HR, m, [.5, .9, 1.05, 1.1, 1.1, 1.0, .75, .08], flat=.5, centre=C), "Head")
        if st == "fringe":  # textured two-block: short sides, heavy swept fringe
            for az in range(-180, 180, 15):
                if abs(az) > 62: lock(az, 40, line(az) - 2, .16, .0, r.uniform(-5, 5), base=.03, belly=.02)
            for az in range(-180, 180, 24): lock(az + r.uniform(-6, 6), 74, 30 + r.uniform(-6, 6), .24, .26, r.uniform(-16, 16), .10, belly=.18, tip=.03)
            for az, e1, tw, w, lf, c in ((-70, 26, -10, .18, .24, .04), (-52, 12, 6, .21, .20, -.04), (-34, 15, 20, .24, .30, 0), (-14, 9, 26, .25, .26, -.05), (8, 15, 28, .25, .32, 0), (30, 11, 26, .22, .24, -.03), (52, 20, 16, .20, .26, .03)): lock(az, 76, e1, w, lf, tw, c, belly=.24, tip=.02)
            for az, tw, l, c in ((-30, 46, .26, .26), (50, 40, .28, .20), (110, -36, .26, .16), (170, -30, .24, .10), (-130, 34, .26, .14), (-75, -34, .26, .20), (10, -34, .24, .28)): lock(az, 86, 36, .22, l, tw, c, belly=.24, tip=.02)
        elif st == "swept":
            for az in range(-180, 180, 14):
                if abs(az) > 58: lock(az, 46, line(az) - 2, .15, .0, 14 if az > 0 else -14, base=.03, belly=.02)
            for i, az in enumerate((-60, -42, -24, -6, 12, 30, 48)): lock(az, 36, 86, .25, .42 + .06 * (i % 3), 40, .30, base=.05, belly=.34, tip=.02)
            for az in range(-170, 180, 28): lock(az, 80, 34, .26, .06, 20, belly=.18)
        elif st == "locs":
            for ring_, (e0, e1, k) in enumerate(((84, 30, 9), (66, 8, 15), (46, -14, 18))):
                for i in range(k):
                    az = i * 360 / k + ring_ * 11 + r.uniform(-4, 4); a = abs((az + 180) % 360 - 180); e = max(e1, line(az) - (12 if a > 60 else -2)) if a < 70 else e1; lock(az, e0, e + r.uniform(-5, 5), .105, .16, r.uniform(-8, 8), n=8, belly=.13, tip=.75, flat=1.)
        elif st == "pony":
            for az in range(-180, 180, 15): lock(az, line(az) + 1, 74, .19, .0, 0, base=.03, belly=.07, tip=.5)
            p, d = surf(180, 60, .16); s.attach(obj("tie", lathe([(.8, -.35), (1.1, 0), (.8, .35)], 28), mat(L.get("tie", "#22E0D0"), .3), None, p, (HR * .22,) * 3, [math.degrees(x) for x in d.to_track_quat("Z", "Y").to_euler()]), "Head")
            for i in range(11): a = i * 2 * pi / 11; q = V((cos(a), sin(a) * .5, 0)); s.attach(tube([p + V((q.x * HR * w_, HR * (y + q.y * w_), HR * z)) for w_, y, z in ((.05, .0, .0), (.22, .24, .20), (.34, .46, .05), (.38, .55, -.45), (.34, .52, -1.0), (.24, .42, -1.5), (.10, .36, -1.95 + .2 * sin(i * 2.1)))], HR * .20, hm, [.6, 1, 1.1, 1.1, 1, .7, .06], flat=.7, centre=p + V((0, HR * .4, -HR * .6))), "Head")
            for q in (-1, 1): hang(q * 60, 58, -.95, .085, .02); lock(q * 6, 70, 36, .24, .10, q * 48, belly=.10)
        elif st == "bob":
            for az in range(-180, 180, 14):
                if abs(az) > 56: hang(az, 74, -.98 + .05 * r.uniform(-1, 1), .23, .10)
            for az, tw in ((-50, -4), (-32, 0), (-14, 2), (4, 4), (22, 4), (40, 6)): lock(az, 78, 17 + 3 * (az % 3), .25, .16, tw, belly=.16, tip=.35)
            for az in range(-170, 180, 24): lock(az, 88, 40, .27, .04, 6, belly=.13)
