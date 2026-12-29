"""Stylish K-pop-animation-like heroes: CC0 VRoid heads, hair and clothes re-cut into our own characters.
Mix parts of several models on one skeleton, dye them, print on them, move them with the clips of ../human/motion.py.
Models: folder VROID (see get_models.sh)."""
import os, sys, math, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "human"), os.path.join(H, "..", "toon3d")]
import bpy, pmx, motion
from motion import Actor, V, Q, Matrix, Euler, rad, sin, cos, pi
from mathutils import Matrix
D = os.environ.get("VROID", os.path.join(H, "models"))
STD = {"hips": "Hips", "spine": "Spine", "chest": "Spine1", "upperChest": "Spine2", "neck": "Neck", "head": "Head"}
for a, b in (("left", "Left"), ("right", "Right")):
    STD.update({a + "Shoulder": b + "Shoulder", a + "UpperArm": b + "Arm", a + "LowerArm": b + "ForeArm", a + "Hand": b + "Hand", a + "UpperLeg": b + "UpLeg", a + "LowerLeg": b + "Leg", a + "Foot": b + "Foot", a + "Toes": b + "ToeBase"})
    for f, g in (("Index", "Index"), ("Middle", "Middle"), ("Ring", "Ring"), ("Little", "Pinky"), ("Thumb", "Thumb")):
        for i, k in enumerate(("Proximal", "Intermediate", "Distal")): STD[a + f + k] = b + "Hand" + g + str(i + 1)
PAR = {"Hips": None, "Spine": "Hips", "Spine1": "Spine", "Spine2": "Spine1", "Neck": "Spine2", "Head": "Neck"}
for q in ("Left", "Right"):
    PAR.update({q + "Shoulder": "Spine2", q + "Arm": q + "Shoulder", q + "ForeArm": q + "Arm", q + "Hand": q + "ForeArm", q + "UpLeg": "Hips", q + "Leg": q + "UpLeg", q + "Foot": q + "Leg", q + "ToeBase": q + "Foot"})
    for f in ("Index", "Middle", "Ring", "Pinky", "Thumb"): PAR.update({q + "Hand" + f + "1": q + "Hand", q + "Hand" + f + "2": q + "Hand" + f + "1", q + "Hand" + f + "3": q + "Hand" + f + "2"})
ORDER = list(PAR); CH = {"Hips": "Spine", "Spine": "Spine1", "Spine1": "Spine2", "Spine2": "Neck", "Neck": "Head"}
for q in ("Left", "Right"): CH.update({q + "Shoulder": q + "Arm", q + "Arm": q + "ForeArm", q + "ForeArm": q + "Hand", q + "UpLeg": q + "Leg", q + "Leg": q + "Foot", q + "Foot": q + "ToeBase"})
_src = {}
def rotto(a, b): return np.array(V(a).rotation_difference(V(b)).to_matrix())
def source(name):
    """Model brought to a T pose, with weights on named bones."""
    if name in _src: return _src[name]
    d = os.path.join(D, name); m = pmx.load(os.path.join(d, name + ".pmx")); B = m["bone"]; nm = [STD.get(b["en"], b["en"]) for b in B]; par = [b["par"] for b in B]; P = np.array([b["p"] for b in B]); ix = {n: i for i, n in enumerate(nm)}
    for a, b in PAR.items():
        if a in ix: par[ix[a]] = ix.get(b, -1) if b else -1
    G = {}
    def glob(i):
        if i in G: return G[i]
        if par[i] < 0: G[i] = (np.eye(3), P[i]); return G[i]
        R, p = glob(par[i]); h = p + R @ (P[i] - P[par[i]]); n = nm[i]
        if n.endswith(("Arm", "ForeArm")) and n in CH: d_ = R @ (P[ix[CH[n]]] - P[i]); R = rotto(d_ / np.linalg.norm(d_), (1. if n[0] == "L" else -1., 0, 0)) @ R
        G[i] = (R, h); return G[i]
    R = np.array([glob(i)[0] for i in range(len(B))]); T = np.array([glob(i)[1] for i in range(len(B))]); n = len(m["v"]); I = np.zeros((n, 4), int); W = np.zeros((n, 4))
    for k, w in enumerate(m["w"]):
        for j, (b, x) in enumerate(w): I[k, j] = max(b, 0); W[k, j] = x
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6); RW = (R[I] * W[..., None, None]).sum(1); v = (np.einsum("nkij,nkj->nki", R[I], m["v"][:, None] - P[I]) + T[I]); m["v"] = (v * W[..., None]).sum(1); m["n"] = np.einsum("nij,nj->ni", RW, m["n"]); m.update(names=nm, par=par, bp=T, I=I, W=W, dir=d); _src[name] = m; return m
KIND = {"颜": "face", "肌": "body", "口舌": "mouth", "眉": "brow", "睫": "lash", "二重": "lash", "白目": "white", "目": "iris", "目光": "spark", "髪": "hair", "上衣": "top", "下装": "bottom", "鞋": "shoes"}
def kind(t):
    if t["name"] in KIND: return KIND[t["name"]]
    if t["name"].startswith("髪"): return "hair"
    return "skip" if t["name"] == "目光2" else "acc"
def lips():
    from PIL import Image, ImageDraw, ImageFilter; import tempfile; w, h = 512, 256; im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); t = np.linspace(0, 1, 60); up = [(w * (.08 + .84 * x), h * (.50 - (.20 * sin(pi * x) ** .8 - .05 * math.exp(-((x - .5) / .07) ** 2)))) for x in t]; lo = [(w * (.08 + .84 * x), h * (.50 + .27 * sin(pi * x) ** .9)) for x in t[::-1]]; d.polygon(up + lo, fill=255); im = im.filter(ImageFilter.GaussianBlur(7)); p = os.path.join(tempfile.gettempdir(), "lips_%d.png" % os.getpid()); Image.merge("RGBA", (im, im, im, im)).save(p); return p
LIPS = lips()
# ---- paint ---------------------------------------------------------------------------------------------------------
def lin(h):
    if not isinstance(h, str): return tuple(h)
    h = h.lstrip("#"); return tuple((lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
_img = {}
def image(p, grey=False):
    """Texture; grey=True returns only its folds and strands, normalised round 1, ready to be dyed."""
    if (p, grey) in _img: return _img[p, grey]
    if not grey: im = bpy.data.images.load(p)
    else:
        from PIL import Image; a = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255; l = a[..., :3] @ np.array([.3, .59, .11], np.float32); s = l[a[..., 3] > .9]; md = np.median(s); hi = np.percentile(s, 99); l = np.where(l < md, l / max(md, .02), 1 + (l - md) / max(hi - md, .04) * .5); l = np.clip(l, 0, 1.6) / 1.6; h, w = l.shape; im = bpy.data.images.new(os.path.basename(p) + "_g", w, h, alpha=True); im.colorspace_settings.name = "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(np.dstack([l, l, l, a[..., 3]])[::-1].ravel()); im.pack()
    _img[p, grey] = im; return im
class Nodes:
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.t.nodes.clear()
    def __call__(s, typ, *ins, out=0, **k):
        n = s.t.nodes.new(typ)
        for a, b in k.items(): setattr(n, a, b)
        for i, x in enumerate(ins):
            if x is None: continue
            if isinstance(x, bpy.types.NodeSocket): s.t.links.new(x, n.inputs[i])
            else: n.inputs[i].default_value = x
        s.last = n; return n.outputs[out]
    def math(s, op, a, b=0., clamp=False): return s("ShaderNodeMath", a, b, operation=op, use_clamp=clamp)
    def mix(s, f, a, b, blend="MIX"): c = lambda x: x if isinstance(x, bpy.types.NodeSocket) else (*x[:3], 1); return s("ShaderNodeMixRGB", f, c(a), c(b), blend_type=blend)
CEL = os.environ.get("IDOL", "cel") == "cel"
# shadow side of every material: skin turns peach, cloth and hair turn cool
SHADE = dict(face="#F9CDBE", body="#F5C2B2", hair="#A79AD6", top="#AFA2DA", bottom="#A79AD6", shoes="#AFA2DA", acc="#C0A8D8", mouth="#FFFFFF")
def cel(m, N, kind_, C, al, spec, outline):
    """Drawn look: flat colour goes to the emission pass, the shadow tint to diffuse colour; stage.py joins them with the hard sun."""
    soft = kind_ in ("lash", "brow", "spark", "iris", "white"); al = al if kind_ in ("hair", "lash", "brow", "spark", "iris") else N.math("GREATER_THAN", al, .5); clear = N("ShaderNodeBsdfTransparent"); N("ShaderNodeLightPath"); shadow = N.last.outputs[1]
    if outline:
        N("ShaderNodeNewGeometry"); back = N.last.outputs[6]; k = dict(face=(.42, .14, .10), body=(.42, .14, .10)).get(kind_, (.20, .16, .26)); C = N.mix(1., C, k, "MULTIPLY"); al = N.math("MULTIPLY", N.math("MULTIPLY", N.math("GREATER_THAN", al, .5), back), N.math("SUBTRACT", 1., shadow)); o = N("ShaderNodeMixShader", al, clear, N("ShaderNodeEmission", C, 1.))
    else:
        n = N("ShaderNodeNewGeometry", out=1); v = N.last.outputs[4]; up = N("ShaderNodeVectorMath", v, (0, 0, .75), operation="ADD"); h = N("ShaderNodeVectorMath", up, operation="NORMALIZE"); N("ShaderNodeVectorMath", n, h, operation="DOT_PRODUCT"); d = N.last.outputs[1]; step = lambda x, a, b: N("ShaderNodeMapRange", x, a, b, 0., 1., interpolation_type="SMOOTHSTEP"); N("ShaderNodeVectorMath", n, v, operation="DOT_PRODUCT"); fr = N.math("SUBTRACT", 1., N.last.outputs[1])
        if kind_ == "hair": band = N.math("MULTIPLY", step(d, .90, .945), N.math("SUBTRACT", 1., step(d, .965, .99))); C = N.mix(N.math("MULTIPLY", band, .55), C, lin(spec["shine"]) if "shine" in spec else N.mix(.40, C, (1, .93, 1), "SCREEN")); C = N.mix(N.math("MULTIPLY", step(fr, .62, .80), .35), C, (1., .86, .92))
        if kind_ in ("top", "bottom", "shoes"): C = N.mix(N.math("MULTIPLY", step(fr, .70, .84), .22), C, (1., .92, .95))
        e = N("ShaderNodeEmission", C, 1.25 if kind_ == "spark" else 1.); t = (0, 0, 0) if soft else lin(spec.get("shade", SHADE.get(kind_, "#B0A0D8")))
        sh = e if soft else N("ShaderNodeAddShader", e, N("ShaderNodeBsdfDiffuse", (*t, 1))); a2 = N.math("MULTIPLY", al, N.math("SUBTRACT", 1., shadow)) if soft or kind_ in ("face", "mouth") else al; o = N("ShaderNodeMixShader", a2, clear, sh)
    N.t.links.new(o, N.t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); m.cycles.emission_sampling = "NONE"; return m
def paint(kind_, tex, col, spec, outline=False):
    """spec: dye '#hex' or (root, tip); zones [(axis, op, value, '#hex')]; prints [(image, x0, x1, z0, z1)]; glow, gloss, metal."""
    m = bpy.data.materials.new(kind_); N = Nodes(m); rp = N("ShaderNodeAttribute", attribute_name="rp", out=1); xyz = N("ShaderNodeSeparateXYZ", rp); X, Y, Z = N.last.outputs; ax = N.math("ABSOLUTE", X); dye = spec.get("dye"); im = N("ShaderNodeTexImage", image=image(tex, bool(dye))); al = N.last.outputs[1]
    if dye:
        if isinstance(dye, str): c = lin(dye)
        else: r = N("ShaderNodeAttribute", attribute_name="tip", out=2); c = N.mix(r, lin(dye[0]), lin(dye[1]))
        for a, op, val, h in spec.get("zones", ()): c = N.mix(N.math("GREATER_THAN" if op == ">" else "LESS_THAN", {"x": ax, "X": X, "y": Y, "z": Z}[a], val) if not isinstance(val, tuple) else N.math("MULTIPLY", N.math("GREATER_THAN", {"x": ax, "z": Z, "X": X}[a], val[0]), N.math("LESS_THAN", {"x": ax, "z": Z, "X": X}[a], val[1])), c, lin(h))
        k = N.math("MULTIPLY", im, 1.6); k = N.math("POWER", k, spec.get("fold", 1.5)); C = N("ShaderNodeVectorMath", c, None, None, k, operation="SCALE")
    else: C = N.mix(1., im, tuple(col[:3]), "MULTIPLY"); C = N.mix(1., C, lin(spec.get("tint", (1, 1, 1))), "MULTIPLY")
    for p, x0, x1, z0, z1 in spec.get("prints", ()):
        u = N("ShaderNodeCombineXYZ", N.math("DIVIDE", N.math("SUBTRACT", X, x0), x1 - x0), N.math("DIVIDE", N.math("SUBTRACT", Z, z0), z1 - z0), 0.); q = N("ShaderNodeTexImage", u, image=image(p), extension="CLIP"); a = N.last.outputs[1]; C = N.mix(N.math("MULTIPLY", a, N.math("LESS_THAN", Y, spec.get("front", .0))), C, q)
    if CEL: return cel(m, N, kind_, C, al, spec, outline)
    if kind_ in ("white", "iris", "spark", "brow", "lash", "mouth"):
        k = dict(white=.80, iris=1.35, spark=1.5, brow=.5, lash=.35, mouth=.45)[kind_]; e = N("ShaderNodeEmission", C, k); d = N("ShaderNodeBsdfDiffuse", C); sh = N("ShaderNodeAddShader", e, N("ShaderNodeMixShader", .25 if kind_ in ("white", "iris") else .6, N("ShaderNodeBsdfTransparent", (0, 0, 0, 1)), d))
    else:
        if kind_ == "face" and spec.get("lips"):
            u = N("ShaderNodeCombineXYZ", N.math("DIVIDE", N.math("SUBTRACT", X, spec["lx"][0]), spec["lx"][1] - spec["lx"][0]), N.math("DIVIDE", N.math("SUBTRACT", Z, spec["lz"][0]), spec["lz"][1] - spec["lz"][0]), 0.); N("ShaderNodeTexImage", u, image=image(LIPS), extension="CLIP"); C = N.mix(N.math("MULTIPLY", N.last.outputs[1], N.math("LESS_THAN", Y, -.02)), C, N.mix(1., C, lin(spec["lips"]), "MULTIPLY"))
        g = dict(face=.0, body=.0).get(kind_, 0); ro, sp, fill = dict(face=(.40, .30, .27), body=(.40, .30, .27), hair=(.30, .75, .10), top=(.70, .22, .07), bottom=(.62, .25, .07), shoes=(.28, .6, .07), acc=(.35, .5, .10)).get(kind_); ro = spec.get("rough", ro); P = N("ShaderNodeBsdfPrincipled", C); b = N.last; b.inputs["Roughness"].default_value = ro; b.inputs["Specular IOR Level"].default_value = sp; b.inputs["Metallic"].default_value = spec.get("metal", 0)
        if kind_ in ("face", "body"): b.inputs["Subsurface Weight"].default_value = .22; b.inputs["Subsurface Radius"].default_value = (1., .35, .25); b.inputs["Subsurface Scale"].default_value = .012
        if kind_ == "hair": b.inputs["Coat Weight"].default_value = .35; b.inputs["Coat Roughness"].default_value = .16
        if kind_ in ("top", "bottom"): b.inputs["Sheen Weight"].default_value = .25; b.inputs["Sheen Roughness"].default_value = .4
        N.t.links.new(C, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = fill + spec.get("glow", 0); sh = P
    al = N.math("MULTIPLY", al, 1.) if kind_ in ("hair", "lash", "brow", "spark", "iris") else N.math("GREATER_THAN", al, .5)
    o = N("ShaderNodeMixShader", al, N("ShaderNodeBsdfTransparent"), sh); N("ShaderNodeOutputMaterial", o) if False else N.t.links.new(o, N.t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); m.cycles.emission_sampling = "NONE"; return m
# ---- character -----------------------------------------------------------------------------------------------------
CAST = {}
class Idol(Actor):
    def __init__(s, name):
        s.L = L = CAST[name]; s.name = name; A = source(L["base"]); s.rest = {}; s.par = PAR; s.order = ORDER; ix = {n: i for i, n in enumerate(A["names"])}; s.rest = {n: Matrix.Translation(V(A["bp"][ix[n]])) for n in ORDER}; s.proportions(L); s.B = [dict(name=n, par=PAR[n], p=np.array(s.rest[n].translation)) for n in ORDER]; s.bi = {n: i for i, n in enumerate(ORDER)}; s.clips = motion.load_clips(); s.stretch = {}
        s.leg = (s.rest["LeftUpLeg"].translation - s.rest["LeftFoot"].translation).length; s.fix = {}
        for a in ("LeftArm", "LeftForeArm", "LeftUpLeg", "LeftLeg"):
            for a in (a, a.replace("Left", "Right")): s.fix[a] = (s.rest[CH[a]].translation - s.rest[a].translation).normalized().rotation_difference(motion._k["rdir"][a])
        for q in ("Left", "Right"): s.fix[q + "Hand"] = s.fix[q + "ForeArm"]
        hs = dict(rs=dict(Head=L.get("head", 1.))); VV, NN, FF, UU, II, WW, MI, TP, mats = [], [], [], [], [], [], [], [], []; inks = []; s.morph = {}; n0 = 0; s.dyn = []
        wear = [(L["base"], ("face", "mouth", "brow", "lash", "white", "iris", "spark"), hs), (L["base"], ("body",), hs), (L.get("hair", L["base"]), ("hair",), {**hs, **L.get("hairfit", {})})] + list(L["wear"])
        for src, kinds, fit in wear:
            M = source(src); use = [t for t in M["mat"] if kind(t) in kinds and not any(w in t["en"] for w in fit.get("skip", ()))]; bv, bn = s.fit(M, src, fit)
            for t in use:
                k = kind(t)
                if k == "brow" and CEL:
                    q = np.unique(M["f"][t["f"][0]:t["f"][1]])
                    for sg in (1, -1): j = q[bv[q][:, 0] * sg > 0]; c = bv[j].mean(0); bv[j] = c + (bv[j] - c) * np.array([1.04, 1, 1.55])
                k = kind(t); f = M["f"][t["f"][0]:t["f"][1]]
                if k == "body" and "body" in L: f = f[s.bodymask(M, f, L["body"], bv)]
                u, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 3); bm = s.bones(M, src); VV.append(bv[u]); NN.append(bn[u]); FF.append(f[:, ::-1] + n0); UU.append(M["uv"][u]); II.append(bm[M["I"][u]]); WW.append(M["W"][u]); MI.append(np.full(len(f), len(mats))); z = bv[u][:, 2]; hd = A["bp"][ix["Head"]][2]; TP.append(np.clip((hd + L.get("tip", (.10, -.05))[0] - z) / (L.get("tip", (.10, -.05))[0] - L.get("tip", (.10, -.05))[1]), 0, 1)); spec = dict(L.get("paint", {}).get(t["name"], L.get("paint", {}).get(k, {})))
                if k == "face": c = s.mouth(M, bv); hw = L.get("lipw", .0185); spec.update(lx=(c[0] - hw, c[0] + hw), lz=(c[2] - hw * .5, c[2] + hw * .5))
                col = t["col"]; tp = os.path.join(M["dir"], M["tex"][t["tex"]]) if "tex" not in spec else os.path.join(D, spec["tex"]); mats.append(paint(k, tp, [c ** 2.2 for c in col[:3]], spec)); inks.append(paint(k, tp, [c ** 2.2 for c in col[:3]], spec, True) if CEL and k in ("face", "body", "hair", "top", "bottom", "shoes", "acc") else None)
                if src == L["base"] and k in ("face", "mouth", "brow", "lash", "white", "iris", "spark"):
                    lut = np.full(len(M["v"]), -1); lut[u] = np.arange(len(u)) + n0
                    for _, (I, DD, en) in M["morph"].items():
                        j = lut[I]; o = j >= 0
                        if o.any(): s.morph.setdefault(en, []).append((j[o], DD[o]))
                n0 += len(u)
        fz = np.concatenate([v for v, k in zip(VV, [0])]); ear = fz[np.abs(fz[:, 0]).argmax()]; s.gear(L, VV, NN, FF, UU, II, WW, MI, TP, mats, n0, ear)
        if CEL: s.catch(VV, NN, FF, UU, II, WW, MI, TP, mats, wear)
        if CEL: c = np.array([0, fz[:, 1].min() + .115, fz[:, 2].min() + .115]); q = (fz - c) * np.array([1, 1.25, .55]); q /= np.linalg.norm(q, axis=1, keepdims=True); NN[0] = NN[0] * .12 + q * .88; NN[0] /= np.linalg.norm(NN[0], axis=1, keepdims=True)
        s.v0 = np.concatenate(VV); s.n0 = np.concatenate(NN); s.I = np.concatenate(II); s.W = np.concatenate(WW); F = np.concatenate(FF); uv = np.concatenate(UU); s.morph = {k: (np.concatenate([a for a, _ in x]), np.concatenate([b for _, b in x])) for k, x in s.morph.items()}; s.bp = np.array([b["p"] for b in s.B]); s.bpar = [s.bi.get(b["par"], -1) if b["par"] else -1 for b in s.B]
        me = bpy.data.meshes.new(name); me.from_pydata(s.v0.tolist(), [], F.tolist()); q = uv[F.ravel()].copy(); q[:, 1] = 1 - q[:, 1]; me.uv_layers.new().data.foreach_set("uv", q.ravel().astype(np.float32)); [me.materials.append(m) for m in mats]; me.polygons.foreach_set("material_index", np.concatenate(MI)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); a = me.attributes.new("rp", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", s.v0.astype(np.float32).ravel()); a = me.attributes.new("tip", "FLOAT", "POINT"); a.data.foreach_set("value", np.concatenate(TP).astype(np.float32)); s.me = me; s.root = s.ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(s.ob); s.hull(F, np.concatenate(MI), uv, inks); s.tail = {}; s.m = {}; s.eye = (0, 0); s.springs(); s.reset()
    def hull(s, F, mi, uv, inks):
        """Ink line: a slightly fatter copy whose far side shows round every silhouette."""
        s.ink = None; s.px = 2.0
        if not CEL: return
        ok = np.array([i < len(inks) and inks[i] is not None for i in range(mi.max() + 1)]); f = F[ok[mi]]; s.iu, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 3); k = mi[ok[mi]]; use = [i for i in range(len(ok)) if ok[i]]; me = bpy.data.meshes.new("ink"); me.from_pydata(s.v0[s.iu].tolist(), [], f.tolist()); q = uv[s.iu][f.ravel()].copy(); q[:, 1] = 1 - q[:, 1]; me.uv_layers.new().data.foreach_set("uv", q.ravel().astype(np.float32)); [me.materials.append(inks[i]) for i in use]; me.polygons.foreach_set("material_index", np.array([use.index(i) for i in k])); rp = me.attributes.new("rp", "FLOAT_VECTOR", "POINT"); rp.data.foreach_set("vector", s.v0[s.iu].astype(np.float32).ravel()); tp = me.attributes.new("tip", "FLOAT", "POINT"); a = np.zeros(len(s.v0), np.float32); s.me.attributes["tip"].data.foreach_get("value", a); tp.data.foreach_set("value", a[s.iu]); s.ink = me; o = bpy.data.objects.new("ink", me); o.parent = s.ob; bpy.context.scene.collection.objects.link(o)
    def proportions(s, L):
        """Longer legs, bigger or smaller frame."""
        k, a = L.get("legs", 1.), L.get("frame", 1.); P = {n: np.array(s.rest[n].translation) * a for n in ORDER}; hz = P["LeftUpLeg"][2]; fz = P["LeftFoot"][2]; up = (hz - fz) * (k - 1)
        for n in ORDER: z = P[n][2]; P[n][2] = z + up if not n.endswith(("Leg", "Foot", "ToeBase")) or n.endswith("UpLeg") else (fz + (z - fz) * k if n.endswith("Leg") else z)
        s.rest = {n: Matrix.Translation(V(P[n])) for n in ORDER}
    def mouth(s, M, bv):
        """Mouth opening: rim of the inner mouth nearest the front of the face."""
        t = next(t for t in M["mat"] if kind(t) == "mouth"); i = np.unique(M["f"][t["f"][0]:t["f"][1]]); fi = np.unique(M["f"][M["mat"][0]["f"][0]:M["mat"][0]["f"][1]]); v = bv[fi]; o = next(x for x in M["morph"].values() if x[2] == "Fcl_MTH_A"); up = {a: d[2] for a, d in zip(o[0], o[1])}; m = np.array([up.get(a, 0.) for a in fi]); mid = np.abs(v[:, 0]) < .006; top = v[mid & (v[:, 1] < -.02)]; z = v[(m < m.min() * .8) & mid]; return np.array([0, 0, z[:, 2].max() if len(z) else bv[i][:, 2].mean()])
    def bodymask(s, M, f, keep, bv):
        nm = np.array(M["names"]); d = nm[M["I"][np.arange(len(M["I"])), M["W"].argmax(1)]]; ok = np.array([any(k in x for k in keep) for x in d]); nz = s.rest["Neck"].translation.z; v = bv; torso = np.array([("Spine" in x or "Shoulder" in x) for x in d]); ok &= ~torso | ((v[:, 2] > nz - s.L.get("collar", .085)) & (np.abs(v[:, 0]) < .062) | (v[:, 2] > nz - .045) & (np.abs(v[:, 0]) < .13)); return ok[f].all(1)
    def bones(s, M, src):
        """Index of every source bone on our skeleton; extra ones (skirt, sleeves, hair) are added."""
        out = []
        for i, n in enumerate(M["names"]):
            if n in s.bi: out.append(s.bi[n]); continue
            key = src + ":" + n
            if key not in s.bi:
                p = M["par"][i]; pn = M["names"][p] if p >= 0 else "Hips"; pn = pn if pn in PAR else (src + ":" + pn if src + ":" + pn in s.bi else "Hips"); s.bi[key] = len(s.B); s.B.append(dict(name=key, par=pn, p=s._map(M["bp"][i], pn if pn in PAR else s.std(pn))))
            out.append(s.bi[key])
        return np.array(out)
    def catch(s, VV, NN, FF, UU, II, WW, MI, TP, mats, wear):
        """Bright catch lights on both eyes and stronger brows: without them a look is dead."""
        M = source(s.L["base"]); bv, _ = s.fit(M, s.L["base"], wear[0][2]); t = next(t for t in M["mat"] if kind(t) == "iris"); i = np.unique(M["f"][t["f"][0]:t["f"][1]]); n0 = sum(map(len, VV)); m = bpy.data.materials.new("catch"); N = Nodes(m); N("ShaderNodeLightPath"); sh = N.last.outputs[1]; o = N("ShaderNodeMixShader", sh, N("ShaderNodeEmission", (1, 1, 1, 1), 1.15), N("ShaderNodeBsdfTransparent")); N.t.links.new(o, N.t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); m.cycles.emission_sampling = "NONE"; mats.append(m); names = {"L": "leftEye", "R": "rightEye"}
        for sd, k in (("L", 1), ("R", -1)):
            e = bv[i][bv[i][:, 0] * k > 0]; lo, hi = e.min(0), e.max(0); c = (lo + hi) / 2; rx, rz = (hi - lo)[0] / 2, (hi - lo)[2] / 2; b = s.bi[s.L["base"] + ":" + names[sd]]
            for dx, dz, q in ((-.34, .36, .27), (.34, -.40, .13)):
                a = np.linspace(0, 2 * pi, 14, endpoint=False); cx, cz = c[0] + dx * rx, c[2] + dz * rz; near = e[np.argsort((e[:, 0] - cx) ** 2 + (e[:, 2] - cz) ** 2)[:4], 1].min(); v = np.stack([cx + np.cos(a) * rx * q * .8, np.full(14, near - .0012), cz + np.sin(a) * rx * q], -1); v = np.vstack([v, [cx, near - .0012, cz]]); n = len(v); VV.append(v); NN.append(np.tile([0., -1, 0], (n, 1))); FF.append(np.array([(j, (j + 1) % 14, 14) for j in range(14)]) + n0); UU.append(np.zeros((n, 2))); II.append(np.full((n, 4), b)); WW.append(np.tile([1., 0, 0, 0], (n, 1))); MI.append(np.full(14, len(mats) - 1)); TP.append(np.zeros(n)); n0 += n
    def gear(s, L, VV, NN, FF, UU, II, WW, MI, TP, mats, n0, ear):
        """Jewellery: hoops, chains. Each item is a list of links swept as tubes and hung on a bone."""
        for typ, col, a in L.get("gear", ()):
            lines = []
            if typ == "hoops": R_ = a; lines = [("Head", [(k * abs(ear[0]) * 1.0, ear[1] + R_ * sin(t), ear[2] - .035 - R_ + R_ * cos(t)) for t in np.linspace(0, 2 * pi, 25)], .0022) for k in (1, -1)]
            if typ == "chain":
                nk = s.rest["Neck"].translation; rx, ry, dr = a; pts = [(rx * sin(t), nk.y - .015 - ry * cos(t) , nk.z - .015 - dr * (.5 + .5 * cos(t)) ** 1.6) for t in np.linspace(0, 2 * pi, 65)]; lines = [("Spine2", [(np.array(pts[i]) * .5 + np.array(pts[i + 1]) * .5 + (np.array(pts[i + 1]) - np.array(pts[i])) * .72 * cos(q) + np.array([0, sin(q) * .004 * (i % 2), sin(q) * .004 * ((i + 1) % 2)])) for q in np.linspace(0, 2 * pi, 9)], .0018) for i in range(64)]
            m = bpy.data.materials.new("metal"); N = Nodes(m); p = N("ShaderNodeBsdfPrincipled", (*lin(col), 1)); b = N.last; b.inputs["Metallic"].default_value = 1; b.inputs["Roughness"].default_value = .18; b.inputs["Emission Color"].default_value = (*lin(col), 1); b.inputs["Emission Strength"].default_value = .25; N.t.links.new(p, N.t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); mats.append(m)
            for bone, pts, r in lines:
                P = np.array(pts, float); t = np.roll(P, -1, 0) - np.roll(P, 1, 0); t[0] = P[1] - P[-2]; t[-1] = t[0]; t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; u = np.cross(t, (.3, .5, .8)); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9; w = np.cross(t, u); q = np.linspace(0, 2 * pi, 6, endpoint=False); o = (u[:, None] * np.cos(q)[None, :, None] + w[:, None] * np.sin(q)[None, :, None]).reshape(-1, 3); v = np.repeat(P, 6, 0) + o * r; k = len(P); f = [(i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) * 6 + (j + 1) % 6) for i in range(k - 1) for j in range(6)] + [(i * 6 + j, (i + 1) * 6 + (j + 1) % 6, (i + 1) * 6 + j) for i in range(k - 1) for j in range(6)]; n = len(v); VV.append(v); NN.append(o); FF.append(np.array(f) + n0); UU.append(np.zeros((n, 2))); II.append(np.full((n, 4), s.bi[bone])); WW.append(np.tile([1., 0, 0, 0], (n, 1))); MI.append(np.full(len(f), len(mats) - 1)); TP.append(np.zeros(n)); n0 += n
    def std(s, n):
        while n not in PAR: n = s.B[s.bi[n]]["par"]
        return n
    def _map(s, p, n): A, a, b = s.maps[n]; return A @ (p - a) + b
    def fit(s, M, src, fit):
        """Re-cut a garment for this skeleton: every limb is stretched along its bone and slimmed across it."""
        ix = {n: i for i, n in enumerate(M["names"])}; s.maps = {}; r0 = fit.get("r", 1.)
        for n in ORDER:
            a = M["bp"][ix[n]]; b = np.array(s.rest[n].translation); c = CH.get(n); r = r0
            for key, val in fit.get("rs", {}).items():
                if key in n: r = val
            A = np.eye(3) * r
            if c:
                d0 = M["bp"][ix[c]] - a; d1 = np.array(s.rest[c].translation) - b; l0, l1 = np.linalg.norm(d0), np.linalg.norm(d1); u = d0 / l0; A = rotto(u, d1 / l1) @ (np.eye(3) * r + (l1 / l0 - r) * np.outer(u, u))
            s.maps[n] = (A, a, b)
        nb = len(M["names"]); AA = np.zeros((nb, 3, 3)); tt = np.zeros((nb, 3))
        for i in range(nb):
            j = i
            while M["names"][j] not in PAR and M["par"][j] >= 0: j = M["par"][j]
            A, a, b = s.maps[M["names"][j] if M["names"][j] in PAR else "Hips"]; AA[i] = A; tt[i] = b - A @ a
        I, W = M["I"], M["W"]; v = ((np.einsum("nkij,nj->nki", AA[I], M["v"]) + tt[I]) * W[..., None]).sum(1); return v + np.array(fit.get("move", (0, 0, 0))), M["n"].copy()
    # hair and skirts: little springs hung on the skeleton
    def springs(s):
        kids = {}
        for i, p in enumerate(s.bpar): kids.setdefault(p, []).append(i)
        s.dyn = []
        for i in range(len(ORDER), len(s.B)):
            n = s.B[i]["name"]
            if "HairJoint" in n or "J_Sec" in n:
                c = kids.get(i); d = s.bp[c[0]] - s.bp[i] if c else (s.bp[i] - s.bp[s.bpar[i]]); l = np.linalg.norm(d)
                if l > 1e-4: s.dyn.append((i, d / l, max(l, .03), "Skirt" in n))
    def look(s, gaze=(0, 0), smile=0., open=0., blink=0., brow=0., angry=0., sad=0., wide=0., joy=0., O=0., E=0., side=0, lid=0., **k):
        m = {"Fcl_MTH_Fun": max(0, smile), "Fcl_MTH_Sorrow": max(0, -smile), "Fcl_MTH_A": open, "Fcl_MTH_O": O, "Fcl_MTH_E": E, "Fcl_EYE_Close": max(blink, lid), "Fcl_BRW_Surprised": max(0, brow), "Fcl_BRW_Angry": angry, "Fcl_EYE_Angry": angry * .7, "Fcl_BRW_Sorrow": sad, "Fcl_EYE_Sorrow": sad * .7, "Fcl_EYE_Surprised": wide, "Fcl_EYE_Joy": joy, "Fcl_BRW_Joy": joy, "Fcl_MTH_Joy": k.get("laugh", 0)}
        m.update({a: b for a, b in k.items() if a.startswith("Fcl")}); s.m = {a: b for a, b in m.items() if abs(b) > 1e-3}; s.eye = gaze; return s
    def reset(s): super().reset(); s.stretch = {}
    WR = dict(sup=(-8, 168), flex=(-58, 62), dev=(-18, 30)) # what a human forearm and wrist can do, degrees
    slew = 0
    def arm_to(s, q, target, w=1., pole=None, palm=None, up=None):
        """Arm like a real one: the elbow is a hinge, the palm turns by rolling the forearm, the wrist only bends within WR. up = direction of the fingers."""
        sd = 1 if q == "Left" else -1; U, F, Hn = q + "Arm", q + "ForeArm", q + "Hand"; a = s.pos[U]; t = s.pos[Hn].lerp(V(target), w); l1 = (s.rest[F].translation - s.rest[U].translation).length * s.scl(U); l2 = (s.rest[Hn].translation - s.rest[F].translation).length * s.scl(F); h0 = s.g[Hn].copy()
        d = t - a; L = max(min(d.length, (l1 + l2) * .985), abs(l1 - l2) + .02); u = d.normalized(); c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); pl = V(pole) if pole else V((sd * .55, .45, -1)); pl = (pl - u * pl.dot(u)).normalized(); e = a + u * (l1 * c) + pl * (l1 * math.sqrt(max(0, 1 - c * c))); h = a + u * L; N = pl.cross(u).normalized()
        for n, p0, p1 in ((U, a, e), (F, e, h)):
            x = (p1 - p0).normalized() * sd; z = -N * sd; y = z.cross(x); g = Matrix((x, y, z)).transposed().to_quaternion(); cur = s.g[n]
            if w < .999: v = (cur @ V((sd, 0, 0))).rotation_difference(x * sd) @ cur; g = v.slerp(g, w)
            s._down(n, g @ cur.inverted())
        fi = s.g[F].inverted(); ax = (h - e).normalized(); fd = V(up).normalized() if up is not None else ax; pn = V(palm) if palm is not None else s.g[Hn] @ V((0, 0, -1)); pn = pn - fd * pn.dot(fd); pn = pn.normalized() if pn.length > 1e-3 else s.g[F] @ V((0, 0, -1)); p = fi @ (fd.rotation_difference(ax) @ pn); su = -math.degrees(math.atan2(p.y, -p.z)); su = (su + 100) % 360 - 100; cl = lambda v, k: max(s.WR[k][0], min(s.WR[k][1], v)); su = cl(su, "sup")
        if s.slew: p0 = s.rolled.get(q, su); su = p0 + max(-s.slew, min(s.slew, su - p0)); s.rolled[q] = su # a forearm needs time to roll over
        f = Q((1, 0, 0), rad(su)) @ (fi @ fd); fx = cl(math.degrees(math.atan2(-f.z, sd * f.x)), "flex"); dv = cl(math.degrees(math.asin(max(-1, min(1, f.y)))), "dev"); g = s.g[F] @ Q((1, 0, 0), rad(-su)) @ Q((0, 1, 0), sd * rad(fx)) @ Q((0, 0, 1), sd * rad(dv)); s.wrist = getattr(s, "wrist", {}); s.wrist[q] = (su, fx, dv, math.degrees((g @ V((0, 0, -1))).angle(pn)))
        cur = s.g[Hn]; s._down(Hn, cur.slerp(g, w) @ cur.inverted()); return s
    def rolls(s):
        """Share the roll of a limb along its whole length, so skin and sleeves never wring at one joint."""
        if not hasattr(s, "seg"):
            s.seg = []
            for n in ("LeftArm", "LeftForeArm", "RightArm", "RightForeArm"):
                b = s.bi[n]; vi, k = np.nonzero((s.I == b) & (s.W > 0)); d = s.bp[s.bi[CH[n]]] - s.bp[b]; L = np.linalg.norm(d); s.seg.append((n, vi, k, np.clip((s.v0[vi] - s.bp[b]) @ (d / L) / L, 0, 1)))
        out = []
        for n, vi, k, t in s.seg:
            fore = n.endswith("ForeArm"); a = s.g[PAR[n] if not fore else n]; b = s.g[n if not fore else CH[n]]; r = a.inverted() @ b; tw = math.degrees(2 * math.atan2(r.x, r.w)); tw = (tw + 260) % 360 - 260 if fore else (tw + 180) % 360 - 180; an = np.radians(tw * (t if fore else t - 1)); R = np.zeros((len(vi), 3, 3)); R[:, 0, 0] = 1; R[:, 1, 1] = R[:, 2, 2] = np.cos(an); R[:, 2, 1] = np.sin(an); R[:, 1, 2] = -np.sin(an); out.append((s.bi[n], vi, k, R))
        return out
    def fingers(s, q, *a, **k):
        """Start from an open hand, whatever the clip did."""
        for n in ORDER:
            if n.startswith(q + "Hand") and n != q + "Hand": s.g[n] = s.g[q + "Hand"].copy()
        super().fingers(q, *a, **k); sd = 1 if q == "Left" else -1; s._down(q + "HandThumb1", Q(s.g[q + "Hand"] @ V((0, 0, 1)), sd * rad(k.get("tuck", 14)))); return s
    def globals(s, dt):
        nb = len(s.B); R = np.zeros((nb, 3, 3)); T = np.zeros((nb, 3)); sc = np.array(s.root.scale)[0]; Wm = np.array(Euler(s.root.rotation_euler).to_matrix()); W0 = np.array(s.root.location); dy = {i: (d, l, k) for i, d, l, k in s.dyn}; mv = (W0 - s.w0) * .85 if dt is not None and hasattr(s, 'w0') else np.zeros(3); s.w0 = W0
        for i, n in enumerate(ORDER): R[i] = np.array(s.g[n].to_matrix()); T[i] = s.pos[n]
        for i in range(len(ORDER), nb):
            p = s.bpar[i]; T[i] = T[p] + R[p] @ (s.bp[i] - s.bp[p]); Rr = R[p]; n = s.B[i]["name"]
            if n.endswith("Eye") : R[i] = Rr @ np.array(Euler((rad(-14 * s.eye[1]), 0, rad(26 * s.eye[0]))).to_matrix()); continue
            if i not in dy: R[i] = Rr; continue
            d, l, sk = dy[i]; rest = Wm @ Rr @ d; h = W0 + sc * (Wm @ T[i]); L_ = l * sc
            if i in s.tail and dt is not None:
                c, o = s.tail[i]; c = c + mv; o = o + mv; st, dr, gr = (.30, .22, .12) if sk else (.34, .30, .08); x = c + (c - o) * (1 - dr) + rest * L_ * st + np.array([0, 0, -1.]) * L_ * gr * .35; u = x - h; u /= np.linalg.norm(u); a = float(u @ rest); lim = .92 if sk else .93
                if a < lim: w = u - rest * a; w /= max(np.linalg.norm(w), 1e-6); u = rest * lim + w * math.sqrt(1 - lim * lim)
                x = h + u * L_; s.tail[i] = (x, c)
            else: u = rest; s.tail[i] = (h + rest * L_,) * 2
            R[i] = Wm.T @ rotto(rest, u) @ Wm @ Rr
        return R, T
    def apply(s, x=0, y=0, z=0, yaw=0, scale=1., dt=None, draw=True):
        """dt=None restarts hair springs; otherwise one simulation step per call (24 per second)."""
        s.root.location = (x, y, z); s.root.rotation_euler = (0, 0, rad(yaw)); s.root.scale = (scale,) * 3; R, T = s.globals(dt)
        if not draw: return
        v = s.v0.copy()
        for k, w in s.m.items():
            if k in s.morph: I, d = s.morph[k]; np.add.at(v, I, d * w)
        t = T - np.einsum("bij,bj->bi", R, s.bp); RS = R[s.I]; TS = t[s.I]
        for b, vi, k, Rx in s.rolls(): m = R[b] @ Rx; RS[vi, k] = m; TS[vi, k] = T[b] - m @ s.bp[b]
        RW = (RS * s.W[..., None, None]).sum(1); v = np.einsum("nij,nj->ni", RW, v) + (TS * s.W[..., None]).sum(1); n = np.einsum("nij,nj->ni", RW, s.n0); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); v = s.after(v) if hasattr(s, "after") else v
        if s.ink:
            c = bpy.context.scene.camera; w = .003
            if c: dist = max(.3, (c.matrix_basis.translation - s.root.location - V((0, 0, s.pos["Head"].z * scale * .8))).length); w = s.px * dist * 36 / c.data.lens / 1920 / scale
            s.ink.vertices.foreach_set("co", (v + n * w)[s.iu].astype(np.float32).ravel()); s.ink.update()
        s.me.vertices.foreach_set("co", v.astype(np.float32).ravel()); s.me.update(); s.me.normals_split_custom_set_from_vertices(n.tolist())
