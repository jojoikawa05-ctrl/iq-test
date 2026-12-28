"""Anatomical cartoon characters: MPFB/MakeHuman base mesh (CC0) + stylised proportions + skinned clothes, hair, eyes, real armature.
Data folder: env MPFB_DATA (default ~/makehumancommunity/mpfb2/src/mpfb/data)."""
import bpy, bmesh, json, gzip, os, sys, math, random
import numpy as np
from math import sin, cos, pi, radians as rad
from mathutils import Vector as V, Matrix, Quaternion as Q, Euler
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "toon3d"))
import kit; from kit import lin, dark, ease, lerp, seg, back, link, empty, mesh, obj, ball, box, cone, lathe, mat
D = os.environ.get("MPFB_DATA", "/home/user/makehumancommunity/mpfb2/src/mpfb/data"); PX = "mixamorig:"
_c = {}
def base():
    if "b" in _c: return _c["b"]
    v, F, g, G = [], [], None, {}
    for l in open(D + "/3dobjs/base.obj"):
        if l.startswith("v "): v.append([float(x) for x in l.split()[1:4]])
        elif l.startswith("g "): g = l.split()[1]
        elif l.startswith("f "): F.append((g, [int(x.split("/")[0]) - 1 for x in l.split()[1:]]))
    for n, f in F: G.setdefault(n, []).append(f)
    _c["b"] = (np.array(v), G); return _c["b"]
def target(n):
    if n not in _c:
        i, d = [], []
        for l in gzip.open(D + "/targets/" + n + ".target.gz", "rt"):
            q = l.split()
            if len(q) == 4 and q[0] != "#": i.append(int(q[0])); d.append([float(x) for x in q[1:]])
        _c[n] = (np.array(i, int), np.array(d, float).reshape(-1, 3))
    return _c[n]
def zup(a): return np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1) * .1
UN = "expression/units/caucasian/"
EXPR = ["eye-left-closure", "eye-right-closure", "eye-left-opened-up", "eye-right-opened-up", "eyebrows-left-down", "eyebrows-right-down", "eyebrows-left-up", "eyebrows-right-up", "eyebrows-left-inner-up", "eyebrows-right-inner-up", "mouth-open", "mouth-corner-puller", "mouth-depression", "mouth-pursing", "mouth-part-later", "mouth-elevation"]
CAST = dict(
 hero=dict(sex="male", age=(("child", .75), ("young", .25)), race="caucasian", skin="#FFBE94", hair="#5A2A20", iris="#9A4E1C", top="#FFC81A", bot="#3B62E6", shoe="#FF3B4E", style="messy", weight="averageweight"),
 jersey=dict(sex="male", age=(("child", .75), ("young", .25)), race="caucasian", skin="#FFBE94", hair="#5A2A20", iris="#9A4E1C", top="#FFC81A", bot="#FFC81A", shoe="#FF3B4E", style="messy", weight="averageweight", jersey=1),
 priya=dict(sex="female", age=(("child", .75), ("young", .25)), race="african", skin="#B4693F", hair="#33204A", iris="#6A3416", top="#FF4A98", bot="#16B5A8", shoe="#EFEFF4", style="buns", weight="averageweight", lash=1))
for n_, a_, k_ in (("dax", "hero", dict(skin="#E9A47A", hair="#D9A840", top="#7A4BFF", bot="#23243A", shoe="#F1F1F4", style="short", iris="#3E6E8E")), ("kid1", "hero", dict(skin="#B57444", hair="#1C1412", top="#1FD39A", bot="#6A4FC0", shoe="#EBB53A", style="short", race="african")), ("kid2", "priya", dict(skin="#F6C3A0", hair="#FF6A2B", top="#35A0FF", bot="#7A48D0", iris="#3F7A4F", race="caucasian")), ("kid3", "hero", dict(skin="#8A5433", hair="#15100E", top="#D9472F", bot="#2B3A55", style="short", race="african")), ("kid4", "priya", dict(skin="#EFB48E", hair="#2A1A14", top="#7A4FC0", bot="#2B3340", race="asian"))): CAST[n_] = {**CAST[a_], **k_}
TOON = os.environ.get("LOOK", "toon") == "toon"
def skinmat(col, name="skin"):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Roughness"].default_value = .48; b.inputs["Specular IOR Level"].default_value = .35; b.inputs["Subsurface Weight"].default_value = .22; b.inputs["Subsurface Radius"].default_value = (1., .35, .2); b.inputs["Subsurface Scale"].default_value = .03
    if name == "skin": t = m.node_tree; a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "blush"; x = t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; c = lin(col); x.inputs[6].default_value = (*c, 1); x.inputs[7].default_value = (min(1, c[0] * 1.02), c[1] * .42, c[2] * .42, 1); t.links.new(a.outputs["Fac"], x.inputs[0]); t.links.new(x.outputs[2], b.inputs["Base Color"])
    if TOON: b.inputs["Subsurface Weight"].default_value = 0
    return m
def cloth(col, bump=.25, scale=260, rough=.85):
    if TOON: bump = 0
    m = bpy.data.materials.new("cloth"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Roughness"].default_value = rough; b.inputs["Sheen Weight"].default_value = .25; b.inputs["Specular IOR Level"].default_value = .2
    t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = 1; bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .002; tc = n.new("ShaderNodeTexCoord"); l.new(tc.outputs["Object"], t.inputs["Vector"]); l.new(t.outputs[0], bp.inputs["Height"])
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.4, 1.4, 1.9); f = n.new("ShaderNodeTexNoise"); f.inputs["Scale"].default_value = 5.5; f.inputs["Detail"].default_value = 1.5; f.inputs["Distortion"].default_value = .8; b2 = n.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = .32 if not TOON else .12; b2.inputs["Distance"].default_value = .022; l.new(tc.outputs["Object"], mp.inputs[0]); l.new(mp.outputs[0], f.inputs["Vector"]); l.new(f.outputs[0], b2.inputs["Height"]); l.new(b2.outputs[0], bp.inputs["Normal"]); l.new(bp.outputs[0], b.inputs["Normal"]); return m
def eyemat(iris):
    m = bpy.data.materials.new("eye"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = .06; b.inputs["Coat Weight"].default_value = .6; tc = n.new("ShaderNodeTexCoord"); s = n.new("ShaderNodeSeparateXYZ"); cb = n.new("ShaderNodeCombineXYZ"); ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    l.new(tc.outputs["Object"], s.inputs[0]); l.new(s.outputs[0], cb.inputs[0]); l.new(s.outputs[2], cb.inputs[1]); l.new(cb.outputs[0], ln.inputs[0]); l.new(ln.outputs["Value"], r.inputs[0]); W = (.93, .92, .90, 1); e[0].position = 0; e[0].color = (.004, .003, .003, 1); e[1].position = 1; e[1].color = W
    for p, c in ((.31, (.004, .003, .003, 1)), (.345, (*[v * 1.7 for v in lin(iris)], 1)), (.52, (*lin(iris), 1)), (.60, (*[v * .25 for v in lin(iris)], 1)), (.64, W)): q = e.new(p); q.color = c
    l.new(r.outputs[0], b.inputs["Base Color"]); return m
def smoothstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

class Human:
    def __init__(s, who="hero", head=1.0, eye=1.0, height=1.12):
        s.L = L = CAST[who]; v0, G = base(); v = v0.copy(); sx = L["sex"]
        def add(n, w): i, d = target(n); v[i] += d * w
        for a, w in L["age"]: add("macrodetails/%s-%s-%s" % (L["race"], sx, a), w); add("macrodetails/universal-%s-%s-averagemuscle-%s" % (sx, a, L["weight"]), w)
        if L.get("teen"): height = L.get("tall", 1.22)
        for n, w in (("hands/l-hand-scale-incr", .25), ("hands/r-hand-scale-incr", .25)) if L.get("teen") else (("nose/nose-scale-vert-decr", .35), ("nose/nose-point-up", .5), ("nose/nose-width3-decr", .4), ("nose/nose-scale-depth-decr", .3), ("mouth/mouth-scale-horiz-incr", .35), ("head/head-round", .5), ("neck/neck-scale-horiz-decr", .5), ("neck/neck-scale-depth-decr", .5), ("cheek/l-cheek-volume-incr", .5), ("cheek/r-cheek-volume-incr", .5), ("chin/chin-width-decr", .3), ("hands/l-hand-scale-incr", .5), ("hands/r-hand-scale-incr", .5), ("hands/l-hand-fingers-diameter-incr", .7), ("hands/r-hand-fingers-diameter-incr", .7)): add(n, w)
        v = zup(v); W = json.load(open(D + "/rigs/standard/weights.mixamo.json")); W = W.get("weights", W); W = {k: x for k, x in W.items() if k.startswith(PX)}; N = len(v); s.names = list(W); w = np.zeros((N, len(W)))
        for j, k in enumerate(s.names): a = np.array(W[k], float).reshape(-1, 2); w[a[:, 0].astype(int), j] = a[:, 1]
        s.w = w; hj = s.names.index(PX + "Head"); hw = w[:, hj].copy(); eyeL, eyeR = np.arange(14598, 14670), np.arange(14670, 14742); hw[13380:13606] = 1; hw[14598:15128] = 1
        nb = [[] for _ in range(N)]
        for f in G["body"]: [(nb[f[i]].append(f[i - 1]), nb[f[i - 1]].append(f[i])) for i in range(len(f))]
        s.nb = nb
        p = (v[823] + v[7530]) / 2; p = p + np.array([0, 0, -.02]); fac = 1 + (head - 1) * hw; J = fac.copy(); v = p + (v - p) * fac[:, None]
        for E, q in ((eyeL, 1), (eyeR, -1)):  # bigger eyes, moved apart a little
            c = v[E].mean(0); r = np.linalg.norm(v[E] - c, axis=1).max(); d = np.linalg.norm((v - c) * [1, .8, 1], axis=1); m = 1 - smoothstep((d - r * 1.05) / (r * 1.5)); m *= hw; m[E] = 1; k = 1 + (eye - 1) * m; v = c + (v - c) * k[:, None] + m[:, None] * np.array([np.sign(c[0]) * r * .22, r * .12, 0]); J *= k
        z = v[:13380, 2]; S = height / (z.max() - z.min()); s.S = S; v = (v - [0, 0, z.min()]) * S; s.J = J * S; s.v = v; s.hw = hw
        s.root = empty(); s.rig(G); s.shapes(); s.build(G, eyeL, eyeR); s.expr()
    # ---- armature
    def rig(s, G):
        R = json.load(open(D + "/rigs/standard/rig.mixamo.json"))["bones"]; cub = {k: np.unique(np.concatenate(f)) for k, f in G.items() if k.startswith("joint")}
        def at(e):
            st = e.get("strategy"); 
            if st == "CUBE": return s.v[cub[e["cube_name"]]].mean(0)
            i = e.get("vertex_indices") or [e.get("vertex_index")]; return s.v[i].mean(0)
        A = bpy.data.armatures.new("rig"); s.arm = link(bpy.data.objects.new("rig", A)); s.arm.parent = s.root; bpy.context.view_layer.objects.active = s.arm; bpy.ops.object.mode_set(mode="EDIT")
        for n, b in R.items(): e = A.edit_bones.new(n); e.head = at(b["head"]); e.tail = at(b["tail"]); e.roll = b.get("roll", 0)
        for n, b in R.items():
            if b.get("parent"): A.edit_bones[n].parent = A.edit_bones[b["parent"]]
        for e in A.edit_bones: e.inherit_scale = "NONE"; e.use_connect = False
        bpy.ops.object.mode_set(mode="OBJECT"); s.rest = {b.name[len(PX):]: b.matrix_local.copy() for b in A.bones}; s.par = {b.name[len(PX):]: b.parent.name[len(PX):] if b.parent else None for b in A.bones}; s.len = {b.name[len(PX):]: b.length for b in A.bones}; s.order = [b.name[len(PX):] for b in A.bones]; s.arm.hide_render = True
        for b in s.arm.pose.bones: b.rotation_mode = "QUATERNION"
    def shapes(s):
        s.sh = {}
        for n in EXPR:
            i, d = target(UN + n); a = np.zeros_like(s.v); a[i] = zup(d) * s.J[i][:, None]; s.sh[n] = a
    def add(s, name, idx, faces, co, m, weights=None, shapes=False, solid=0, sub=0, mats=None, fm=None):
        """Mesh from vertex ids of the base body, skinned to the armature."""
        idx = np.asarray(idx); mp = {int(a): i for i, a in enumerate(idx)}; me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in co], [], [[mp[i] for i in f] for f in faces]); o = link(bpy.data.objects.new(name, me)); o.parent = s.root
        for q in (mats or [m]): me.materials.append(q)
        if fm is not None: me.polygons.foreach_set("material_index", fm)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); w = s.w[idx] if weights is None else weights
        for j, n in enumerate(s.names):
            g = None
            for i in np.nonzero(w[:, j] > .001)[0]:
                if g is None: g = o.vertex_groups.new(name=n)
                g.add([int(i)], float(w[i, j]), "REPLACE")
        if shapes:
            o.shape_key_add(name="Basis")
            for n, d in s.sh.items():
                x = d[idx]
                if np.abs(x).max() > 1e-5: k = o.shape_key_add(name=n); k.data.foreach_set("co", (co + x).astype(np.float32).ravel()); k.slider_min = -1; k.slider_max = 2
        a = o.modifiers.new("arm", "ARMATURE"); a.object = s.arm; a.use_deform_preserve_volume = True
        if solid: t = o.modifiers.new("sol", "SOLIDIFY"); t.thickness = solid; t.offset = 1
        if sub: t = o.modifiers.new("sub", "SUBSURF"); t.levels = t.render_levels = sub
        return o
    def loose(s, i, co, w, tuck=0.):
        """Toy clothes: the trunk of a garment becomes one smooth rounded barrel, no body shape shows through."""
        m = w > .5; z = co[:, 2]; Z = np.linspace(z[m].min(), z[m].max(), 14); h = (Z[1] - Z[0]) * 1.2; q = [co[m & (np.abs(z - a) < h)] for a in Z]; X = np.array([np.abs(k[:, 0]).max() for k in q]); F = np.array([k[:, 1].min() for k in q]); B = np.array([k[:, 1].max() for k in q]); sm = lambda a: np.polyval(np.polyfit(Z, a, 2), Z)
        X, F, B = [(sm(a) + a.max() * e) / (1 + e) for a, e in ((X, .3),)] + [None, None]; f = np.array([k[:, 1].min() for k in q]); b = np.array([k[:, 1].max() for k in q]); F = sm(f) * .5 + f.min() * .5; B = sm(b) * .4 + b.max() * .6
        x_, f_, b_ = np.interp(z, Z, X), np.interp(z, Z, F), np.interp(z, Z, B); c = (f_ + b_) / 2; y_ = (b_ - f_) / 2; dx, dy = co[:, 0], co[:, 1] - c; R = np.hypot(dx, dy) + 1e-9; p = 2.35; k = (np.abs(dx / R / x_) ** p + np.abs(dy / R / y_) ** p) ** (-1 / p); out = co.copy(); g = (k / R); out[:, 0] = co[:, 0] + (dx * g - co[:, 0]) * w; out[:, 1] = co[:, 1] + (c + dy * g - co[:, 1]) * w; return out
    def garment(s, faces, off, it, puff=None):
        idx = np.unique(np.concatenate(faces)); st = set(idx.tolist()); co = s.v.copy(); nrm = np.zeros_like(co)
        for f in faces: a = s.v[f]; n = np.cross(a[1] - a[0], a[2] - a[0]); nrm[f] += n / (np.linalg.norm(n) + 1e-12)
        nn = {i: [j for j in s.nb[i] if j in st] for i in st}
        for _ in range(it):
            c2 = co.copy()
            for i, q in nn.items():
                if q: c2[i] = co[i] * .4 + co[q].mean(0) * .6
            co = c2
        for _ in range(4):
            n2 = nrm.copy()
            for i, q in nn.items():
                if q: n2[i] = nrm[i] + nrm[q].sum(0)
            nrm = n2 / (np.linalg.norm(n2, axis=1, keepdims=True) + 1e-12)
        d = nrm * off
        if puff is not None: d = d * puff(s.v)[:, None]
        return idx, (co + d)[idx], nrm
    def build(s, G, eyeL, eyeR):
        L, v = s.L, s.v; B = G["body"]; dom = s.w.argmax(1); nm = [n[len(PX):] for n in s.names]; reg = np.array([nm[d] for d in dom]); isin = lambda f, S: all(reg[i] in S for i in f)
        wrist = {q: np.array(s.rest[q + "Hand"].translation) for q in ("Left", "Right")}; ank = s.rest["LeftFoot"].translation.z; hip = s.rest["LeftUpLeg"].translation.z; neck = s.rest["Neck"].translation.z; knee = s.rest["LeftLeg"].translation.z; elb = {q: np.array(s.rest[q + "ForeArm"].translation) for q in ("Left", "Right")}; sho = {q: np.array(s.rest[q + "Arm"].translation) for q in ("Left", "Right")}
        TOR = {"Hips", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "Neck"}; ARM = {"LeftArm", "RightArm", "LeftForeArm", "RightForeArm"}; LEG = {"LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "Hips"}; FT = {"LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"}
        ce = {id(f): v[f].mean(0) for f in B}; J = L.get("jersey"); ax = lambda c: abs(c[0]); wx, ex, shx = abs(wrist["Left"][0]), abs(elb["Left"][0]), abs(sho["Left"][0]); nk = lambda c: c[2] < neck + .012 + .10 * max(0, c[1] + .0)
        def along(c, a, b): a, b = np.array(a), np.array(b); d = b - a; return float(np.dot(c - a, d) / np.dot(d, d))
        fa = lambda c: along(c, elb["Left" if c[0] > 0 else "Right"], wrist["Left" if c[0] > 0 else "Right"]) if ax(c) > ex * .9 else 0.
        ua = lambda c: along(c, sho["Left" if c[0] > 0 else "Right"], elb["Left" if c[0] > 0 else "Right"]) if ax(c) > shx * .9 else 0.
        n0, n1 = s.rest["Neck"].translation, s.rest["Head"].translation; nk = lambda c: along(c, n0, n1) < .12 or ax(c) > .06; s.neck = np.array(n1)
        top = [f for f in B if isin(f, TOR | ARM | LEG) and nk(ce[id(f)]) and ce[id(f)][2] > hip + (-.035 if not J else .0) and ((fa(ce[id(f)]) < .93) if not J else (ua(ce[id(f)]) < .10))]
        bot = [f for f in B if isin(f, LEG | {"Spine"} | FT) and ce[id(f)][2] < hip + .075 and ce[id(f)][2] > (ank + .02 if not J else knee + .03) and ax(ce[id(f)]) < .3]
        shoe = [f for f in B if isin(f, FT | {"LeftLeg", "RightLeg"}) and ce[id(f)][2] < ank + .035]
        covered = set(map(id, [f for f in top if (fa(ce[id(f)]) < .80 if not J else ua(ce[id(f)]) < -.05) and along(ce[id(f)], n0, n1) < (-.25 if not L.get('teen') else -.7)])) | set(map(id, [f for f in bot if ce[id(f)][2] > (ank + .05 if not J else knee + .06)])) | set(map(id, shoe)) | set(map(id, [f for f in B if ce[id(f)][2] > s.neck[2] - .012 and ax(ce[id(f)]) < .15]))
        skin = skinmat(L["skin"]); s.skin = skin; lip = skinmat("#%02x%02x%02x" % tuple(int(int(L["skin"][i:i + 2], 16) * k) for i, k in ((1, .93), (3, .72), (5, .74))), "lip"); keep = [f for f in B if id(f) not in covered]; ix = np.unique(np.concatenate(keep)); s.body = s.add("body", ix, keep, v[ix], skin, shapes=True, sub=1)
        # clothes
        T = cloth(L["top"]); T2 = cloth(L.get('sleeve') or L.get('stripe') or dark(L["top"], .84), .5, 90); P = cloth(L["bot"], .3, 200); sm = lambda x: float(ease(x))
        def ring(faces, test): return [1 if test(ce[id(f)]) else 0 for f in faces]
        hem = min(ce[id(f)][2] for f in top)
        def puff(a):
            o = np.ones(len(a)); 
            for i in np.unique(np.concatenate(top)): t = fa(a[i]); z = a[i, 2] - hem; o[i] = 1 + (.9 * math.exp(-((t - .66) / .14) ** 2) - .62 * float(smoothstep((t - .76) / .1))) * (t > 0) + (.8 * math.exp(-((z - .075) / .05) ** 2) - .35 * float(smoothstep((.03 - z) / .03))) * (ax(a[i]) < shx)
            return o
        i, co, nr = s.garment(top, (.019 if not L.get('teen') else .013) if not J else .013, 10 if not J else 7, puff if not J else None); s.hem2 = float(co[:, 2].min()); zt = s.rest["LeftArm"].translation[2]; arm_ = np.array([ua(q) if ax(q) > shx * .75 and not (L.get('teen') and q[2] < zt - .13 and ax(q) < shx * 1.4 and ax(q) < ex) else 0. for q in co]); co = s.loose(i, co, smoothstep((zt - .015 - co[:, 2]) / .07) * smoothstep((shx * 1.12 + (np.maximum(0, zt - .10 - co[:, 2]) * .5 if L.get('teen') else 0) - np.abs(co[:, 0])) / (shx * .22)) * smoothstep((.10 - arm_) / .10)); s.top = s.add("top", i, top, co, T, solid=.006, sub=1, mats=[T, T2 if not J else cloth("#FFFFFF")], fm=ring(top, (lambda c: fa(c) > .80 or (L.get('sleeve') and ua(c) > .10) or (L.get('stripe') and abs(c[2] - (zt - .075)) < .026 and ua(c) < .1) or (not L.get('sleeve') and not L.get('stripe') and c[2] < hem + .030 and ax(c) < shx)) if not J else (lambda c: False)))
        if L.get('teen') and not J:  # clean colour borders: a signed field on the cloth instead of whole faces
            me = s.top.data; at = me.attributes.new("two", "FLOAT", "POINT"); vz = s.v[i]; fld = []
            for c in vz:
                torso = ua(c) < .12; q = [(fa(c) - .80)]
                if L.get('sleeve'): q.append((ua(c) - .10) * .5)
                if L.get('stripe') and torso: q.append(.024 - abs(c[2] - (zt - .080)))
                fld.append(max(q))
            at.data.foreach_set("value", np.array(fld, np.float32)); me.polygons.foreach_set("material_index", [0] * len(me.polygons)); m = T; nt = m.node_tree; an = nt.nodes.new("ShaderNodeAttribute"); an.attribute_name = "two"; gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*lin(L["top"]), 1); mx.inputs[7].default_value = (*lin(L.get('sleeve') or L.get('stripe') or dark(L["top"], .84)), 1); nt.links.new(an.outputs["Fac"], gt.inputs[0]); nt.links.new(gt.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])
        pf = lambda a: (1 + L.get('baggy', 0) * smoothstep((hip - .06 - a[:, 2]) / .12)) + (.8 + L.get('baggy', 0)) * np.exp(-((a[:, 2] - (ank + .05)) / .05) ** 2) if not J else 1 + 1.6 * np.clip((hip - a[:, 2]) / (hip - knee), 0, 1)
        i, co, _ = s.garment(bot, .011, 7, pf); crz = s.v[:13380][np.abs(s.v[:13380, 0]) < .006]; crz = crz[(crz[:, 2] < hip) & (crz[:, 2] > knee)][:, 2].min(); co = s.loose(i, co, smoothstep((co[:, 2] - crz - .004) / .045)); s.bot = s.add("bot", i, bot, co, P, solid=.005, sub=1)
        for q in ('Left', 'Right'): s.shoe(q, shoe, ce)
        bv = BVHTree.FromPolygons([tuple(x) for x in v[:13380]], B); s.bvh = bv; tb = BVHTree.FromPolygons([tuple(x) for x in s.top.data.vertices.foreach_get and [tuple(q.co) for q in s.top.data.vertices]], [tuple(p.vertices) for p in s.top.data.polygons])
        def front(x, z, off=.0, tree=tb): h = tree.ray_cast(V((x, -1, z)), V((0, 1, 0))); return h[0] + V((0, -off, 0)) if h[0] else V((x, -.1, z))
        zc = neck - .03
        if not J:
            def hood(b):
                n, k = 26, 10
                R = []
                for a in range(n):
                    t = -2.45 + 4.9 * a / (n - 1); bk = (1 + cos(t)) / 2; r = lerp(.018, .040, bk); cx, cy, cz = .072 * sin(t) * 1.12, .030 + .062 * cos(t), zc + .012 + .012 * bk - .030 * (1 - bk); R.append([b.verts.new((cx + r * cos(u) * sin(t) * 1.0, cy + r * cos(u) * cos(t), cz + r * sin(u) * lerp(1.0, 1.25, bk))) for u in [2 * pi * j / k for j in range(k)]])
                for A, C in zip(R, R[1:]): [b.faces.new((A[j], A[(j + 1) % k], C[(j + 1) % k], C[j])) for j in range(k)]
                b.faces.new(R[0]); b.faces.new(R[-1][::-1])
            h = obj("hood", mesh(hood), T); m = h.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 1; s.attach(h, "Spine2")
            for q in ((-1, 1) if not L.get('logo') else ()): s.attach(tube([front(q * .024, zc - .03 - .018 * j, .004) for j in range(5)], .0032, mat("#FFFFFF", .6), (1, 1, 1, 1, 1.7)), "Spine2")
            z0 = s.hem2 + .048; pk = []
            def pocket(b):
                gx, gz = 12, 7; R = []
                for j in range(gz):
                    k = j / (gz - 1); hw = lerp(.075, .045, k ** 1.5); R.append([b.verts.new(front(lerp(-hw, hw, a / (gx - 1)), z0 + .062 * k, .0055)) for a in range(gx)])
                for A, C in zip(R, R[1:]): [b.faces.new((A[j], A[j + 1], C[j + 1], C[j])) for j in range(gx - 1)]
            o = obj("pocket", mesh(pocket), T); m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = .005; m.offset = 0; m = o.modifiers.new("b", "SUBSURF"); m.levels = m.render_levels = 1; s.attach(o, "Spine")
        else:
            cu = bpy.data.curves.new("n", "FONT"); cu.body = "7"; cu.size = .13; cu.extrude = .002; cu.align_x = cu.align_y = "CENTER"; cu.materials.append(mat("#FFFFFF")); o = link(bpy.data.objects.new("n", cu)); p = front(0, neck - .15, .008); o.location = p; o.rotation_euler = (rad(88), 0, 0); s.attach(o, "Spine2")
        n0, n1 = V(s.rest["Neck"].translation), V(s.rest["Head"].translation); s.attach(tube([n0.lerp(n1, k) for k in (-1.0, -.45, 0, .5, 1.0, 1.6)], .040 if not L.get('teen') else (.037 if L['sex'] == 'male' else .031), skin, [2.0, 1.55, 1.1, .96, .96, 1] if not L.get('teen') else [1.5, 1.3, 1.1, 1, 1, 1.05]), "Neck")
        s.face(G, eyeL, eyeR, bv)
    def attach(s, o, bone):
        """Rigid child of a bone, given in rest-pose coordinates."""
        M = o.matrix_basis.copy(); o.parent = s.arm; o.parent_type = "BONE"; o.parent_bone = PX + bone; o.matrix_parent_inverse = (s.rest[bone] @ Matrix.Translation((0, s.len[bone], 0))).inverted(); o.matrix_basis = M; return o
    def shoe(s, q, faces, ce):
        a = s.v[np.unique(np.concatenate([f for f in faces if (ce[id(f)][0] > 0) == (q == "Left")]))]; low = a[a[:, 2] < .04]; y0, y1 = low[:, 1].max() + .012, low[:, 1].min() - .022; L = y0 - y1; heel = low[low[:, 1] > y0 - L * .3][:, 0].mean(); toe = low[low[:, 1] < y1 + L * .4][:, 0].mean(); ak = s.rest[q + "Foot"].translation; W = L * .215
        prof = lambda u: (np.interp(u, [0, .06, .2, .4, .65, .85, .95, 1], [.45, .72, .84, .84, 1.0, .93, .66, .28]) * W, np.interp(u, [0, .08, .3, .42, .55, .7, .88, 1], [.36, .43, .44, .37, .28, .225, .17, .075]) * L); cx = lambda u: lerp(heel, toe, ease(u)) ; n, k = 22, 20
        def up(b):
            R = []
            for i in range(n):
                u = i / (n - 1); w, h = prof(u); R.append([b.verts.new((cx(u) + w * .97 * np.sign(cos(t)) * abs(cos(t)) ** .72 * (1 - .32 * max(0, sin(t)) ** 2 * (u < .5) ), y0 - L * u, .016 + (h - .016) * abs(sin(t)) ** .8)) for t in [pi * j / (k - 1) for j in range(k)]])
            for A, C in zip(R, R[1:]): [b.faces.new((A[j], C[j], C[j + 1], A[j + 1])) for j in range(k - 1)]
            b.faces.new(R[0]); b.faces.new(R[-1][::-1])
        def sole(z0, z1, e):
            def f(b):
                P = [(cx(i / (n - 1)) + sg * (prof(i / (n - 1))[0] + e), y0 - L * i / (n - 1) + (e if i == 0 else -e if i == n - 1 else 0)) for sg, I in ((1, range(n)), (-1, range(n - 1, -1, -1))) for i in I]; Rr = [[b.verts.new((x, y, z)) for x, y in P] for z in (z0, z1)]; m = len(P); [b.faces.new((Rr[0][j], Rr[0][(j + 1) % m], Rr[1][(j + 1) % m], Rr[1][j])) for j in range(m)]; b.faces.new(Rr[0][::-1]); b.faces.new(Rr[1]); bmesh.ops.recalc_face_normals(b, faces=b.faces)
            return mesh(f)
        sm = mat(s.L["shoe"], .42, spec=.4); wh = mat("#F6F3EC", .5); o = obj("shoe", mesh(up), sm); d = o.modifiers.new("s", "SUBSURF"); d.levels = d.render_levels = 1; s.attach(o, q + "Foot")
        o = obj("sole", sole(.0, .024, .0035), wh, smooth=False); d = o.modifiers.new("b", "BEVEL"); d.width = .005; d.segments = 3; s.attach(o, q + "Foot")
        for j in range(4): u = .36 + j * .085; w, h = prof(u); s.attach(tube([(cx(u) + w * .62 * x, y0 - L * (u + .02 * (1 - abs(x))), .016 + (h - .012) * (1 - .30 * abs(x) ** 2.4) + .001) for x in (-.8, -.4, 0, .4, .8)], .0042, wh, [.8, 1, 1, 1, .8]), q + "Foot")
        s.attach(obj("collar", lathe([(.9, 0), (1.0, .25), (1.0, .6), (.86, .8), (.8, .5)], 24), wh if False else mat(dark(s.L["shoe"], .8), .6), None, (ak.x, ak.y + .004, L * .40), (W * .74, W * .92, .02)), q + "Foot")
    # ---- sculpted cartoon head
    def face(s, G, eyeL, eyeR, bv):
        L = s.L; s.eyes = []; s.brows = []; HR = .165; s.HR = HR; C = V((0, s.neck[1] - .012, s.neck[2] + HR * 1.02)); s.hc = C; fem = L["sex"] == "female"
        def sculpt(d):  # radius for a unit direction: cranium, cheeks, chin
            x, y, z = d; g = lambda a, b, c, w: math.exp(-((x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2) / w)
            k = 1.0 - .10 * max(0, -z) ** 1.5 * (1 + .8 * abs(x)) + .035 * (g(.62, -.62, -.42, .16) + g(-.62, -.62, -.42, .16)) + .045 * g(0, -.62, -.80, .10) - .03 * (g(.36, -.9, .05, .06) + g(-.36, -.9, .05, .06)); return Vector3(x * 1.0, y * .94, z * 1.06) * k * HR
        me = bpy.data.meshes.new("h"); b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=6, radius=1)
        for q in b.verts: q.co = C + sculpt(q.co.normalized())
        no = bmesh.ops.create_icosphere(b, subdivisions=3, radius=1)["verts"]
        for q in no: q.co = C + V((q.co.x * .030, -HR * .955 + q.co.y * .030, -HR * .20 + q.co.z * .025))
        for sg in (-1, 1):
            for (px, py, pz, a, bb, cc) in ((1.0, .10, -.10, .018, .030, .044), (1.02, .06, -.02, .015, .036, .030)):
                for q in bmesh.ops.create_icosphere(b, subdivisions=3, radius=1)["verts"]: q.co = C + V((sg * (HR * px + q.co.x * a + max(0, q.co.y) * .012), HR * py + q.co.y * bb, HR * pz + q.co.z * cc))
        b.to_mesh(me); b.free(); o = obj("head", me, s.skin); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .0042; m = o.modifiers.new("s", "SMOOTH"); m.factor = .6; m.iterations = 9; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); nm = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = nm; nm.polygons.foreach_set("use_smooth", [True] * len(nm.polygons)); nm.materials.clear(); nm.materials.append(s.skin); s.head = o
        s.hb = BVHTree.FromPolygons([q.co[:] for q in nm.vertices], [tuple(p.vertices) for p in nm.polygons]); co = np.array([q.co[:] for q in nm.vertices]); at = nm.color_attributes.new("blush", "FLOAT_COLOR", "POINT"); q_ = (co - np.array(C)) / HR; bl_ = np.zeros(len(co))
        for x0, y0, z0, r0, k0 in ((.60, -.68, -.30, .24, .55), (-.60, -.68, -.30, .24, .55), (0, -1.1, -.20, .20, .40), (1.05, .1, -.1, .22, .4), (-1.05, .1, -.1, .22, .4)): bl_ = np.maximum(bl_, k0 * np.exp(-((q_ - (x0, y0, z0)) ** 2).sum(1) / r0 ** 2))
        at.data.foreach_set("color", np.repeat(bl_[:, None], 4, 1).astype(np.float32).ravel()); s.jaw = lambda p: -.030 * float(smoothstep((C.z - HR * .30 - p[2]) / (HR * .5))) * float(smoothstep((C.y + .02 - p[1]) / (HR * .7)))
        o.shape_key_add(name="Basis"); k = o.shape_key_add(name="jaw"); d = co.copy(); d[:, 2] += [s.jaw(p) for p in co]; k.data.foreach_set("co", d.astype(np.float32).ravel()); k.value = 0; s.attach(o, "Head")
        # eyes: ball, two eyelids that turn like shutters, lash line
        er = HR * .345; s.eyer = er; em = eyemat(L["iris"]); s.lids = []; s.ec = []
        for sg in (1, -1):
            c = C + V((sg * HR * .375, -HR * .665, HR * .09)); s.ec.append(c); e = obj("eye", ball(1, 40), em, None, c, (er, er, er)); s.attach(e, "Head"); s.eyes.append(e); lid = []
            for up in (1, -1):
                h = empty(None, c); s.attach(h, "Head"); f = lambda b, up=up: _cap(b); lo = obj("lid", mesh(_cap), s.skin, h, scale=(er * 1.03, er * 1.03, er * 1.03 * up)); t = lo.modifiers.new("s", "SOLIDIFY"); t.thickness = .045; t.offset = 0; lid.append(h)
                if up == 1: ls = tube([V((sin(a) * er * 1.085, -cos(a) * er * 1.085, 0)) for a in np.linspace(-1.45, 1.45, 15)], er * .055 * (1.35 if fem else 1), mat("#1A0F0C", .5), [.2, .6, .9] + [1.0] * 9 + [.9, .6, .2]); ls.parent = h
                if up == 1 and fem:
                    for a in (1.05, 1.28): w = tube([V((sg * sin(a) * er * j, -cos(a) * er * j, (j - 1.07) * er * 1.0)) for j in (1.07, 1.2, 1.32)], er * .06, mat("#1A0F0C", .5), [1, .7, .1]); w.parent = h
            s.lids.append(lid)
        s.hm = hm = hairmat(L["hair"]); s.brow = [Tube(9, .0085 if not fem else .0062, hm, [.6, 1.05, 1.2, 1.25, 1.2, 1.05, .85, .6, .25], .55) for _ in "LR"]; s.lip = Tube(24, .0036, skinmat("#%02x%02x%02x" % tuple(int(int(L["skin"][i:i + 2], 16) * q) for i, q in ((1, .74), (3, .52), (5, .52))), "lip"), None, .8, loop=True); [s.attach(x.o, "Head") for x in s.brow + [s.lip]]
        s.mouth = [Patch(m) for m in (mat("#3A0C12", .6), mat("#FBF8F0", .3, spec=.5), mat("#D9626A", .5))]; [s.attach(x.o, "Head") for x in s.mouth]
        s.hairdo(hm); s.look()
    def front(s, x, z, off=0.): h = s.hb.ray_cast(V((x, s.hc.y - 1, z)), V((0, 1, 0))); p = h[0] or V((x, s.hc.y, z)); return p + (h[1] or V((0, -1, 0))) * off
    def look(s, gaze=(0, 0), lid=0., low=0., wide=0., brow=0., angry=0., open=0., smile=0., width=1., jaw=None, blink=0., side=0.):
        """gaze -1..1; lid/low = how far lids close 0..1; wide opens them; brow up/down; angry>0 frown, <0 worry; open mouth; smile -1..1; side = smirk."""
        C, HR, er = s.hc, s.HR, s.eyer
        for e, l in zip(s.eyes, s.lids):
            e.rotation_euler = (rad(gaze[1] * 24), 0, rad(gaze[0] * 30)); q = max(lid, blink); l[0].rotation_euler = (rad(lerp(-48 - 16 * wide + gaze[1] * -9, 14, q)), rad(0), 0); l[1].rotation_euler = (rad(lerp(60 + 8 * wide, 2, max(low, blink * .55))), 0, 0)
        for t, c, sg in zip(s.brow, s.ec, (1, -1)):
            P = []
            for k in range(9): a = k / 8; x = c.x + sg * er * lerp(-.85, 1.05, a); z = c.z + er * (1.34 + .20 * sin(pi * min(1, a * 1.1)) - .12 * a + brow * .40 + (angry * (a - .55) * .75)); P.append(s.front(x, z, .004))
            t.set(P)
        j = open * .9 if jaw is None else jaw; s.head.data.shape_keys.key_blocks["jaw"].value = j; mz = C.z - HR * .47; w = HR * (.25 + .05 * abs(smile)) * width; h1 = HR * .055 * open; h2 = HR * .30 * open; sm = smile * HR * .10; U, D = [], []
        dr = lambda p, k: p
        def fj(x, z, off):  # a point of the face after the jaw has dropped
            z0 = z
            for _ in range(4): z0 = z - s.jaw(s.front(x, z0)) * j
            p = s.front(x, z0, off); p.z = z; return p
        for k in range(13):
            a = k / 12 * 2 - 1; cz = mz + sm * (abs(a) ** 1.8 - .5) + side * a * HR * .05; rr = (1 - abs(a) ** 2.3) ** .62 if abs(a) < 1 else 0; x = a * w + side * HR * .04; U.append((x, cz + h1 * rr)); D.append((x, cz - h2 * rr - .0004))
        up = [fj(x, z, .0016) for x, z in U]; dn = [fj(x, z, .0016) for x, z in D]; s.lip.set([p + V((0, -.0012, 0)) for p in up] + [p + V((0, -.0012, 0)) for p in dn[1:-1][::-1]])
        on = open > .04; s.mouth[0].set(up, dn, on); th = lambda k: min(.45, .012 / max(1e-4, (up[k] - dn[k]).length)) if on else 0
        s.mouth[1].set([up[k] + V((0, -.0008, 0)) for k in range(1, 12)], [up[k].lerp(dn[k], th(k)) + V((0, -.0008, 0)) for k in range(1, 12)], open > .12); s.mouth[2].set([up[k].lerp(dn[k], .62 + .25 * abs(k - 6) / 4) + V((0, -.0006, 0)) for k in range(2, 11)], [dn[k] + V((0, -.0006, 0)) for k in range(2, 11)], open > .25)
    def hairdo(s, hm):
        L, C, HR = s.L, s.hc, s.HR; r = random.Random(7)
        def surf(az, el, off=0.):
            d = V((cos(rad(el)) * sin(rad(az)), -cos(rad(el)) * cos(rad(az)), sin(rad(el)))); h = s.hb.ray_cast(C + d * 1.0, -d); return (h[0] if h[0] else C + d * HR) + d * off, d
        line = lambda az: np.interp(abs((az + 180) % 360 - 180), [0, 35, 58, 74, 88, 106, 125, 180], [60, 56, 42, 14, 16, -4, -30, -38])
        def cap(b):
            na, ne = 72, 18; R = []
            for i in range(ne): R.append([b.verts.new(surf(a * 360 / na - 180, lerp(89, line(a * 360 / na - 180), i / (ne - 1)), .010 * (1 - (i / (ne - 1)) ** 4) + .001)[0]) for a in range(na)])
            for A, D in zip(R, R[1:]): [b.faces.new((A[j], D[j], D[(j + 1) % na], A[(j + 1) % na])) for j in range(na)]
            b.faces.new(R[0]); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        s.attach(obj("cap", mesh(cap), hm), "Head")
        def lock(az, e0, e1, rad0, lift, tw=0, curl=0., n=7, base=.010):
            P = []
            for k in range(n): a = k / (n - 1); p, d = surf(az + tw * a, lerp(e0, e1, a), base + lift * a ** 1.7 + .012 * sin(pi * a)); P.append(p + V((0, 0, curl * a * a)))
            s.attach(tube(P, rad0, hm, [.5, .95, 1.1, 1.05, .85, .5, .05], flat=.5, centre=C), "Head")
        if L["style"] == "short":
            for az in range(-180, 180, 18): lock(az, 82, line(az) - (4 if abs(az) > 60 else 6), .038, .006, r.uniform(-16, 16))
            for az in range(-160, 180, 40): lock(az, 86, 50, .042, .016, r.uniform(-30, 30))
        elif L["style"] == "messy":
            for az in range(-180, 180, 22): 
                if abs(az) > 62: lock(az + r.uniform(-5, 5), 58, line(az) - 9, .037, .016, r.uniform(-12, 12))
            for az in range(-170, 180, 26): lock(az + r.uniform(-7, 7), 80, 30 + r.uniform(-6, 6), .040, .040, r.uniform(-20, 20), .006)
            for az, e1, tw, rd, lf in ((-54, 37, -12, .034, .022), (-32, 38, 16, .038, .034), (-8, 36, 22, .042, .042), (17, 38, 22, .040, .040), (42, 38, 16, .036, .028)): lock(az, 76, e1, rd, lf, tw)
            for az, tw, c, l in ((0, 50, .045, .060), (-70, 30, .05, .055), (80, -40, .05, .058), (180, 20, .035, .05), (-140, 25, .045, .05), (130, -25, .04, .05)): lock(az, 88, 56, .040, l, tw, c)
        else:
            for az in range(-180, 180, 18): lock(az, 84, line(az) - 3, .036, .002, 0 if abs(az) > 60 else (26 if az >= 0 else -26), 0)
            for q in (-1, 1): lock(q * 8, 72, 33, .042, .016, q * 44); lock(q * 30, 66, 30, .036, .012, q * 34)
            for q in (-1, 1):
                p, d = surf(q * 118, 50, .050); s.attach(obj("bun", ball(1, 32), hm, None, p, (.066,) * 3), "Head"); pr = d.to_track_quat("Z", "Y")
                for k in range(8): a = k * pi / 4; s.attach(tube([p + pr @ V((cos(a + t * .9) * .068 * sin(t * 1.5 + .2), sin(a + t * .9) * .068 * sin(t * 1.5 + .2), .070 * cos(t * 1.5 + .2))) for t in (0, .35, .7, 1.05, 1.4, 1.75)], .019, hm, [.4, .9, 1, 1, .9, .4], flat=.7, centre=p), "Head")
                s.attach(obj("tie", lathe([(.9, -.2), (1.05, 0), (.9, .2)], 24), mat("#FFC81A", .6), None, surf(q * 118, 50, .004)[0], (.036, .036, .03), [math.degrees(x) for x in pr.to_euler()]), "Head")
    def expr(s, **k): pass
Vector3 = lambda x, y, z: V((x, y, z))
def _cap(b):
    """Quarter shell in front of an eyeball, hinged on the x axis."""
    n, k = 25, 11; R = []
    for i in range(k): t = pi * .5 * i / (k - 1) * 1.35; R.append([b.verts.new((cos(a), -sin(a) * cos(t), sin(a) * sin(t))) for a in np.linspace(.0, pi, n)])
    for A, D in zip(R, R[1:]): [b.faces.new((A[j], A[j + 1], D[j + 1], D[j])) for j in range(n - 1)]
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); bmesh.ops.recalc_face_normals(b, faces=b.faces)
class Tube:
    """Tube whose path can be changed every frame."""
    def __init__(s, n, r, m, rr=None, flat=1., loop=False):
        s.n, s.r, s.rr, s.flat, s.loop, s.k = n, r, rr, flat, loop, 8; F = [(i * 8 + j, i * 8 + (j + 1) % 8, ((i + 1) % n) * 8 + (j + 1) % 8, ((i + 1) % n) * 8 + j) for i in range(n if loop else n - 1) for j in range(8)]
        if not loop: F += [tuple(range(8))[::-1], tuple(range((n - 1) * 8, n * 8))]
        me = bpy.data.meshes.new("tb"); me.from_pydata([(0, 0, 0)] * (n * 8), [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(m); s.o = link(bpy.data.objects.new("tb", me)); d = s.o.modifiers.new("s", "SUBSURF"); d.levels = d.render_levels = 1
    def set(s, P):
        n = s.n; vs = []
        for i, p in enumerate(P):
            t = (P[(i + 1) % n] - P[i - 1]) if s.loop else P[min(n - 1, i + 1)] - P[max(0, i - 1)]; t = t.normalized() if t.length > 1e-7 else V((1, 0, 0)); o = V((0, -1, 0)); o = (o - t * o.dot(t)).normalized(); x = t.cross(o); R = s.r * (s.rr[i] if s.rr else 1); vs += [c for j in range(8) for c in (p + x * R * cos(2 * pi * j / 8) + o * R * s.flat * sin(2 * pi * j / 8))]
        s.o.data.vertices.foreach_set("co", vs); s.o.data.update()
class Patch:
    """Ribbon between two lines (mouth inside, teeth, tongue)."""
    def __init__(s, m): s.m = m; s.o = link(bpy.data.objects.new("pt", bpy.data.meshes.new("pt"))); s.n = 0
    def set(s, A, B, on=True):
        s.o.hide_render = not on
        if not on: return
        n = len(A)
        if n != s.n: s.n = n; me = s.o.data; me.from_pydata([tuple(p) for p in A + B], [], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]); me.materials.append(s.m)
        s.o.data.vertices.foreach_set("co", [c for p in A + B for c in p]); s.o.data.update()
def body_near(body, i): return [i]
def hairmat(col):
    m = bpy.data.materials.new("hair"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Roughness"].default_value = .42; b.inputs["Specular IOR Level"].default_value = .5; return m
def tube(pts, r, m, rr=None, flat=1., centre=None, as_mesh=False):
    """Tapered lock: rings swept along the points, flattened toward the scalp."""
    n, k = len(pts), 10; P = [V(p) for p in pts]; me = bpy.data.meshes.new("tube"); vs, fs = [], []; up0 = None
    for i, p in enumerate(P):
        t = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized(); o = (p - centre).normalized() if centre is not None else V((0, -1, 0)); o = (o - t * o.dot(t)); o = o.normalized() if o.length > 1e-4 else V((0, 0, 1)); x = t.cross(o); R = r * (rr[i] if rr else 1)
        vs += [tuple(p + x * R * cos(2 * pi * j / k) + o * R * flat * sin(2 * pi * j / k)) for j in range(k)]
    for i in range(n - 1): fs += [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for j in range(k)]
    fs += [tuple(range(k))[::-1], tuple(range((n - 1) * k, n * k))]; me.from_pydata(vs, [], fs); me.polygons.foreach_set("use_smooth", [True] * len(fs)); me.materials.append(m); o = link(bpy.data.objects.new("tube", me)); s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 2 if not as_mesh else 1; return o
