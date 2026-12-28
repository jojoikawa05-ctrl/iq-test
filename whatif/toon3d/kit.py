"""3D cartoon kit on Blender (bpy): jointed puppets with rubber limbs, ink outline and a 2D face drawn every frame.
Units: a normal hero is about 2.0 high, faces -Y, Z is up."""
import bpy, bmesh, math, random, sys, os
import numpy as np, skia
from math import sin, cos, pi, radians as rad
from mathutils import Vector as V, Euler, Matrix
INK = (.012, .008, .016)
def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(((v + .055) / 1.055) ** 2.4 if v > .04 else v / 12.92 for v in c)
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def back(x): x = max(0., min(1., x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k
def seg(t, a, b): return max(0., min(1., (t - a) / (b - a)))
HAZE = dict(col=(.9, .45, .3), a=1e6, b=2e6)
def reset(res=(1280, 720), spp=2, sky=("#8FD3FF", "#FFF3D6"), sun=(3.5, (50, 0, 35), "#FFF0D0"), amb=.8, exposure=0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = res; r.film_transparent = False
    c = s.cycles; c.device = "CPU"; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transparent_max_bounces = 6; c.caustics_reflective = c.caustics_refractive = False
    try: c.denoising_quality = "HIGH"; c.denoising_prefilter = "ACCURATE"
    except Exception: pass
    r.use_persistent_data = True; s.view_settings.view_transform = "Standard"; s.view_settings.exposure = exposure; r.image_settings.file_format = "PNG"; r.image_settings.compression = 5
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; n.clear(); o = n.new("ShaderNodeOutputWorld"); tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); rp = n.new("ShaderNodeValToRGB"); b1 = n.new("ShaderNodeBackground"); b2 = n.new("ShaderNodeBackground"); lp = n.new("ShaderNodeLightPath"); mx = n.new("ShaderNodeMixShader")
    e = rp.color_ramp.elements; e[0].position = .0; e[0].color = (*lin(sky[-1]), 1); e[1].position = .5; e[1].color = (*lin(sky[0]), 1)
    if len(sky) == 3: m = e.new(.17); m.color = (*lin(sky[1]), 1)
    l.new(tc.outputs["Generated"], sp.inputs[0]); l.new(sp.outputs[2], rp.inputs[0]); l.new(rp.outputs[0], b1.inputs[0]); l.new(rp.outputs[0], b2.inputs[0]); b1.inputs[1].default_value = amb; b2.inputs[1].default_value = 1; l.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); l.new(b1.outputs[0], mx.inputs[1]); l.new(b2.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    if sun: light("SUN", (0, 0, 9), sun[0], sun[2], rot=sun[1], size=rad(3))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); link(cam); s.camera = cam; cam.data.clip_end = 400; _m.clear(); return s
def link(o): bpy.context.scene.collection.objects.link(o); return o
def light(kind, loc, power, col="#FFFFFF", rot=(0, 0, 0), size=.5, spot=50):
    d = bpy.data.lights.new("l", kind); d.energy = power; d.color = lin(col)
    if kind == "SUN": d.angle = size
    elif kind == "AREA": d.size = size
    else: d.shadow_soft_size = size
    if kind == "SPOT": d.spot_size = rad(spot); d.spot_blend = .4
    o = link(bpy.data.objects.new("l", d)); o.location = loc; o.rotation_euler = [rad(v) for v in rot]; return o
_m = {}
def dark(h, k): h = h.lstrip("#"); return "#%02x%02x%02x" % tuple(int(min(255, int(h[i:i + 2], 16) * k)) for i in (0, 2, 4))
def mat(col, rough=.55, emit=0, spec=.25, rim=.0, haze=True, name=None):
    key = (col, rough, emit, spec, rim, haze)
    if key in _m: return _m[key]
    m = bpy.data.materials.new(name or col); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; out = n["Material Output"]; c = (*lin(col), 1); b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = spec; b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = emit
    if haze and HAZE["a"] < 1e5: _haze(n, l, b.outputs[0], out)
    _m[key] = m; return m
def _haze(n, l, sock, out):
    cd = n.new("ShaderNodeCameraData"); mr = n.new("ShaderNodeMapRange"); mr.inputs[1].default_value = HAZE["a"]; mr.inputs[2].default_value = HAZE["b"]; mr.inputs[4].default_value = .85; e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (*HAZE["col"], 1); mx = n.new("ShaderNodeMixShader"); l.new(cd.outputs["View Distance"], mr.inputs[0]); l.new(mr.outputs[0], mx.inputs[0]); l.new(sock, mx.inputs[1]); l.new(e.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0])
def inkmat():
    if "ink" in _m: return _m["ink"]
    m = bpy.data.materials.new("ink"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); g = n.new("ShaderNodeNewGeometry"); lp = n.new("ShaderNodeLightPath"); t = n.new("ShaderNodeBsdfTransparent"); e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (*INK, 1); a = n.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; mx = n.new("ShaderNodeMixShader"); o = n.new("ShaderNodeOutputMaterial")
    l.new(lp.outputs["Is Camera Ray"], a.inputs[0]); l.new(g.outputs["Backfacing"], a.inputs[1]); l.new(a.outputs[0], mx.inputs[0]); l.new(t.outputs[0], mx.inputs[1]); l.new(e.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0]); _m["ink"] = m; return m
def outline(o, w=.012):
    """Inverted hull: a second skin whose back faces are drawn as ink."""
    d = o.data; k = len(d.materials); d.materials.append(inkmat()); s = o.modifiers.new("ink", "SOLIDIFY"); s.thickness = w; s.offset = 1; s.use_flip_normals = True; s.use_rim = False; s.material_offset = max(1, k); return o
def obj(name, me, m, par=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), ol=0, smooth=True):
    if me.materials and me.materials[0] is not m and me.users: me = me.copy(); me.materials.clear()
    if not me.materials: me.materials.append(m)
    o = link(bpy.data.objects.new(name, me)); o.parent = par; o.location = loc; o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3; o.rotation_euler = [rad(v) for v in rot]
    if smooth and hasattr(me, "polygons"): me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if ol: outline(o, ol)
    return o
def mesh(fn, name="m"):
    me = bpy.data.meshes.new(name); b = bmesh.new(); fn(b); b.to_mesh(me); b.free(); return me
def ball(r=1, seg=28): return mesh(lambda b: bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=seg // 2, radius=r))
def box(x, y, z, bev=0, n=2):
    def f(b):
        bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=(x, y, z), verts=b.verts)
        if bev: bmesh.ops.bevel(b, geom=list(b.edges), offset=bev, segments=n, affect="EDGES", profile=.5)
    return mesh(f)
def cone(r1, r2, h, seg=20): return mesh(lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h))
def lathe(prof, seg=28):
    def f(b):
        R = [[b.verts.new((r * cos(2 * pi * i / seg), r * sin(2 * pi * i / seg), z)) for i in range(seg)] for r, z in prof]
        for A, B in zip(R, R[1:]): [b.faces.new((A[i], A[(i + 1) % seg], B[(i + 1) % seg], B[i])) for i in range(seg)]
        b.faces.new(R[0][::-1]); b.faces.new(R[-1])
    return mesh(f)
def empty(par=None, loc=(0, 0, 0)): o = link(bpy.data.objects.new("e", None)); o.parent = par; o.location = loc; return o
class Hose:
    """Rubber limb: a tube through three points."""
    def __init__(s, par, r, m, ol, taper=1.):
        c = bpy.data.curves.new("hose", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 4; c.resolution_u = 10; c.use_fill_caps = True; sp = c.splines.new("NURBS"); sp.points.add(4); sp.use_endpoint_u = True; sp.order_u = 3; c.materials.append(m); s.taper = taper; s.sp = sp; s.c = c; s.o = link(bpy.data.objects.new("hose", c)); s.o.parent = par
        if ol: outline(s.o, ol)
    def set(s, a, m, b):
        P = [a, a.lerp(m, .62), m, m.lerp(b, .38), b]
        for i, p in enumerate(P): s.sp.points[i].co = (*p, 1); s.sp.points[i].radius = lerp(1, s.taper, i / 4)
        s.c.update_tag()
def bend(a, b, L, d):
    """Elbow or knee position for a limb of length L bending toward d."""
    v = b - a; q = v.length; k = max(0., (L / 2) ** 2 - (q / 2) ** 2) ** .5; d = V(d); d = d - v * (d.dot(v) / max(q * q, 1e-6)); d = d.normalized() if d.length > 1e-4 else V((0, 1, 0)); return (a + b) / 2 + d * k

# ------------------------------------------------------------------ 2D face, painted each frame on the 3D head
FS = 512
class Face:
    def __init__(s, skin, brow="#4A2A1E", lash=False, name="face"):
        s.im = bpy.data.images.new(name, FS, FS, alpha=True); s.old = []; s.node = None; s.skin, s.brow, s.lash = skin, brow, lash; s.key = None
    def draw(s, ex="neutral", gaze=(0, 0), talk=0, blink=0):
        key = (ex, round(gaze[0], 2), round(gaze[1], 2), round(talk, 2), round(blink, 2))
        if key == s.key: return
        s.key = key; C = lambda h, a=255: skia.Color(int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), a); arr = np.zeros((FS, FS, 4), np.uint8); sf = skia.Surface(arr); c = sf.getCanvas(); c.clear(C(s.skin)); ink = "#1B1320"
        fl = lambda h, a=255: skia.Paint(Color=C(h, a), AntiAlias=True); st = lambda w, h=ink: skia.Paint(Color=C(h), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        big = dict(shock=1.16, fear=1.12, smug=.95, angry=.95, joy=1.02).get(ex, 1.0); lidk = dict(smug=.42, angry=.2, bored=.5).get(ex, 0); lidk = max(lidk, blink)
        for q in (-1, 1):
            x, y, rx, ry = 256 + q * 72, 232, 62 * big, 76 * big; o = skia.Path(); o.addOval(skia.Rect.MakeXYWH(x - rx, y - ry, 2 * rx, 2 * ry))
            if ex == "joy" and talk < .9 and not blink: p = skia.Path(); p.moveTo(x - 50, y + 20); p.quadTo(x, y - 75, x + 50, y + 20); c.drawPath(p, st(15)); continue
            if blink > .9: p = skia.Path(); p.moveTo(x - 52, y + 8); p.quadTo(x, y + 58, x + 52, y + 8); c.drawPath(p, st(12)); continue
            c.drawPath(o, fl("#FFFFFF")); c.save(); c.clipPath(o, True); pr = dict(shock=17, fear=18).get(ex, 29); px, py = x - q * 8 + gaze[0] * 34, y + 4 + gaze[1] * 40; c.drawOval(skia.Rect.MakeXYWH(px - pr, py - pr * 1.12, 2 * pr, 2.24 * pr), fl(ink)); c.drawCircle(px + pr * .32, py - pr * .42, pr * .33, fl("#FFFFFF"))
            if lidk > .01:
                ly = y - ry + 2 * ry * lidk; ti = 20 * q if ex == "angry" else 0; p = skia.Path(); p.moveTo(x - rx - 9, y - ry - 9); p.lineTo(x + rx + 9, y - ry - 9); p.lineTo(x + rx + 9, ly - ti); p.lineTo(x - rx - 9, ly + ti); p.close(); c.drawPath(p, fl(s.skin)); c.drawLine(x - rx - 9, ly + ti, x + rx + 9, ly - ti, st(10))
            c.restore(); c.drawPath(o, st(9))
            if s.lash: c.drawLine(x + q * rx * .8, y - ry * .7, x + q * rx * 1.25, y - ry * 1.0, st(9))
            h, a = dict(shock=(-128, -4), fear=(-116, -20), angry=(-74, 26), sad=(-100, -24), worry=(-104, -20), smug=(-92 - 16 * q, 6 * q), joy=(-104, -2)).get(ex, (-100, 0)); c.drawLine(x + q * 40, y + h - a, x - q * 34, y + h + a, st(19, s.brow))
        mx, my = 256, 372; p = skia.Path(); c.translate(mx, my); c.scale(1.22, 1.22); c.translate(-mx, -my)
        if talk > .05 or ex in ("shock", "fear"):
            w, hh = 34 + 26 * talk, 9 + 44 * talk
            if ex in ("shock", "fear") and talk < .3: w, hh = 30, 38
            if ex in ("joy", "smug"): p.moveTo(mx - w * 1.25, my - 16); p.quadTo(mx, my - 6, mx + w * 1.25, my - 16); p.quadTo(mx + w, my + hh, mx, my + hh); p.quadTo(mx - w, my + hh, mx - w * 1.25, my - 16)
            else: p.addOval(skia.Rect.MakeXYWH(mx - w, my - hh * .8, 2 * w, 2 * hh * .9))
            c.drawPath(p, fl("#5A1420")); c.save(); c.clipPath(p, True); c.drawOval(skia.Rect.MakeXYWH(mx - w * .8, my + hh * .25, w * 1.6, hh * 1.4), fl("#F0716E")); c.drawRect(skia.Rect.MakeXYWH(mx - 90, my - hh - 10, 180, 10 + hh * .42), fl("#FFFFFF")); c.restore(); c.drawPath(p, st(8))
        elif ex == "joy": p.moveTo(mx - 58, my - 18); p.quadTo(mx, my + 62, mx + 58, my - 18); p.close(); c.drawPath(p, fl("#FFFFFF")); c.drawPath(p, st(8))
        else:
            k = dict(sad=-20, worry=-13, angry=-14, smug=22, neutral=10).get(ex, 6); p.moveTo(mx - 38, my); p.quadTo(mx, my + k * 1.4, mx + (50 if ex == "smug" else 38), my - (20 if ex == "smug" else 0)); c.drawPath(p, st(10))
        if ex in ("joy", "smug", "sad"):
            for q in (-1, 1): c.drawOval(skia.Rect.MakeXYWH(256 + q * 118 - 21, 326, 42, 25), fl("#FF6F61", 105))
        sf.flushAndSubmit(); a = arr[::-1].astype(np.float32) / 255; A = a[..., 3:4]; bgra = a.copy(); rgb = np.where(A > 0, a[..., :3] / np.maximum(A, 1e-4), 0)
        if skia.kN32_ColorType == skia.kBGRA_8888_ColorType: rgb = rgb[..., ::-1]
        im = bpy.data.images.new("face", FS, FS, alpha=True); s.old.append(s.im); s.im = im
        s.im.pixels.foreach_set(np.concatenate([rgb, A], -1).ravel().astype(np.float32)); s.im.update()
        if s.node: s.node.image = s.im  # a new image each time: Cycles caches the old one
        while len(s.old) > 2: bpy.data.images.remove(s.old.pop(0))
    def material(s):
        m = bpy.data.materials.new("head"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = .6; b.inputs["Specular IOR Level"].default_value = .2
        tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); cb = n.new("ShaderNodeCombineXYZ"); tx = n.new("ShaderNodeTexImage"); tx.image = s.im; s.node = tx; tx.extension = "CLIP"; mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; lt = n.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = -.1
        l.new(tc.outputs["Object"], sp.inputs[0])
        for i, ax in ((0, 0), (1, 2)):
            q = n.new("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value = .56; q.inputs[2].default_value = .5; l.new(sp.outputs[ax], q.inputs[0]); l.new(q.outputs[0], cb.inputs[i])
        l.new(cb.outputs[0], tx.inputs[0]); l.new(sp.outputs[1], lt.inputs[0]); l.new(lt.outputs[0], mu.inputs[0]); l.new(tx.outputs[1], mu.inputs[1]); l.new(mu.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*lin(s.skin), 1); l.new(tx.outputs[0], mx.inputs[7]); l.new(mx.outputs[2], b.inputs["Base Color"]); return m

# ------------------------------------------------------------------ puppet
LOOK = dict(
 hero=dict(skin="#F4B78A", hair="#4B2A1C", top="#FAC832", bot="#3566C8", shoe="#E63E36", style="messy"),
 jersey=dict(skin="#F4B78A", hair="#4B2A1C", top="#FAC832", bot="#FAC832", shoe="#E63E36", style="messy", bare=1),
 priya=dict(skin="#A9683F", hair="#1E1318", top="#E8559B", bot="#2F7F78", shoe="#FFFFFF", style="buns", lash=True),
 dax=dict(skin="#EBAA80", hair="#F0D27A", top="#6C4BD1", bot="#2B2B45", shoe="#FFFFFF", style="flat"),
 kid1=dict(skin="#C98A5B", hair="#231820", top="#3FB59F", bot="#40515E", shoe="#F2C14E", style="short"),
 kid2=dict(skin="#F5C6A0", hair="#D9572E", top="#5B8DEF", bot="#54407A", shoe="#FFFFFF", style="buns", lash=True))
class Puppet:
    def __init__(s, look="hero", ol=.013, tall=1.):
        L = LOOK[look]; s.L = L; s.root = empty(); s.body = empty(s.root); s.head = empty(s.root); skin, top, bot, hair = mat(L["skin"], .6), mat(L["top"], .7), mat(L["bot"], .75), mat(L["hair"], .5); bare = L.get("bare"); s.tall = tall
        s.torso = obj("torso", lathe([(.02, .0), (.2, .0), (.235, .03), (.25, .1), (.235, .25), (.2, .38), (.13, .47), (.02, .49)]), top, s.body, ol=ol)
        if not bare:
            s.hood = obj("hood", mesh(lambda b: bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=12, radius=1)), top, s.body, (0, .1, .47), (.2, .15, .085), (-18, 0, 0), ol / .15 * 1.0 * .15 * 6)
            obj("pocket", ball(1, 20), mat(dark(L["top"], .86), .7), s.body, (0, -.185, .15), (.13, .075, .075), ol=ol * 5)
            for q in (-1, 1): obj("str", cone(.009, .009, .16, 8), mat("#FFFFFF"), s.body, (q * .06, -.225, .34), rot=(-14, 0, 0))
        else:
            cu = bpy.data.curves.new("n", "FONT"); cu.body = "7"; cu.size = .26; cu.extrude = .012; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.materials.append(mat("#FFFFFF")); f = link(bpy.data.objects.new("n", cu)); f.parent = s.body; f.location = (0, -.245, .22); f.rotation_euler = (rad(86), 0, 0)
        s.face = Face(L["skin"], L["hair"] if L["hair"] != "#F0D27A" else "#A8862E", L.get("lash", False)); s.skull = obj("skull", ball(1, 48), s.face.material(), s.head, (0, 0, .36), (.43, .4, .4), ol=ol / .41)
        for q in (-1, 1): obj("ear", ball(1, 16), skin, s.head, (q * .43, .02, .32), (.06, .085, .1), ol=ol * 9)
        obj("nose", ball(1, 16), skin, s.head, (0, -.405, .30), (.035, .035, .03)); s.hair(L["style"], hair, ol)
        ra, rl = (.05, .062) if bare else (.068, .068); s.arm = [Hose(s.root, ra, skin if bare else top, ol) for _ in "LR"]; s.leg = [Hose(s.root, rl if bare else .052, skin, ol) for _ in "LR"]; s.hand = []; s.foot = []
        s.short = [Hose(s.root, .1 if bare else .07, bot, ol) for _ in "LR"]
        for q in (-1, 1):
            h = empty(s.root); s.hand.append(h); obj("palm", ball(1, 20), skin, h, (0, 0, -.05), (.075, .05, .08), ol=ol * 13); obj("thumb", ball(1, 14), skin, h, (-q * .07, -.02, -.045), (.028, .028, .05), (0, q * 40, 0), ol=ol * 24)
            for i in (-1, 0, 1): obj("fing", ball(1, 14), skin, h, (i * .043, 0, -.125), (.026, .028, .05), (0, i * -10, 0), ol=ol * 24)
            f = empty(s.root); s.foot.append(f); sh = mat(L["shoe"], .4); obj("sole", box(.17, .33, .05, .024), mat("#FFFFFF" if L["shoe"] != "#FFFFFF" else "#D8D8E4"), f, (0, -.06, .025), ol=ol); obj("shoe", ball(1, 22), sh, f, (0, -.05, .075), (.085, .15, .075), ol=ol * 9); obj("ank", ball(1, 16), sh, f, (0, .02, .11), (.075, .08, .07), ol=ol * 11)
    def hair(s, st, m, ol):
        H = lambda loc, sc, rot=(0, 0, 0), g=20: obj("hair", ball(1, g), m, s.head, loc, sc, rot, ol=ol / (sum(sc) / 3)); T = V((0, .0, .36))
        def spike(az, el, L, w, tw=0):
            d = V((cos(rad(el)) * sin(rad(az)), -cos(rad(el)) * cos(rad(az)), sin(rad(el)))); me = lathe([(.02, -.6), (.8, -.35), (1, .0), (.75, .4), (.35, .8), (.02, 1.0)], 14); o = obj("spk", me, m, s.head, T + V((d.x * .4, d.y * .37, d.z * .38)), (w, w * .75, L), ol=ol / w * .8); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (d + V((tw, 0, .15))).to_track_quat("Z", "Y")
        if st == "messy":
            H((0, .06, .43), (.45, .39, .39), (-14, 0, 0), 28); r = random.Random(3)
            for az, el, L, w, tw in ((0, 70, .3, .13, .5), (35, 62, .27, .13, .7), (-35, 62, .28, .13, -.4), (70, 45, .25, .13, .5), (-70, 45, .27, .13, -.5), (110, 40, .28, .14, .2), (-110, 40, .28, .14, -.2), (150, 45, .28, .15, 0), (-150, 45, .28, .15, 0), (180, 15, .25, .16, 0), (130, 5, .24, .14, 0), (-130, 5, .24, .14, 0), (92, 10, .2, .1, 0), (-92, 10, .2, .1, 0), (180, 75, .3, .15, .3)): spike(az, el, L, w, tw)
            for x, z, L, a in ((-.25, .70, .17, 30), (-.09, .735, .16, 14), (.1, .73, .17, -16), (.26, .69, .16, -34)): obj("bang", lathe([(.02, -.5), (.9, -.2), (1, .1), (.6, .6), (.02, 1.0)], 14), m, s.head, (x, -.33, z), (.095, .06, L), (164, a, 0), ol=ol / .075)
        else:
            H((0, .06, .44), (.455, .4, .385), (-16, 0, 0), 28)
            if st == "buns": [H((q * .33, .08, .78), (.15, .14, .14)) for q in (-1, 1)]; [H((q * .2, -.25, .64), (.2, .1, .1), (0, q * 24, 0)) for q in (-1, 1)]
            if st == "flat": obj("ft", box(.76, .62, .3, .09, 3), m, s.head, (0, .05, .76), ol=ol)
            if st == "short": [H((x, -.27, .66), (.12, .1, .08)) for x in (-.24, -.08, .08, .24)]
    def pose(s, x=0, y=0, z=0, yaw=0, lean=0, roll=0, sq=1., hip=.5, head=(0, 0, 0), hl=(-.34, -.05, .1), hr=(.34, -.05, .1), fl=(-.12, 0, 0), fr=(.12, 0, 0), flp=0, frp=0, hrot=((0, 0, 0), (0, 0, 0)), elbow=(1, 0), ex="neutral", gaze=(0, 0), talk=0, blink=0, scale=1., torso=1., legs=1.):
        """hands: position relative to the hips; feet: relative to the root; head = yaw, pitch, roll in degrees; torso/legs stretch the build."""
        s.root.location = (x, y, z); s.root.rotation_euler = (0, 0, rad(yaw)); s.root.scale = (scale,) * 3; hz = hip * legs; R = Euler((rad(lean), rad(roll), 0)).to_matrix(); hp = V((0, 0, hz)); w = 1 / max(sq, .3) ** .5
        s.body.location = hp; s.body.rotation_euler = (rad(lean), rad(roll), 0); s.body.scale = (w, w, sq * torso); top = .47 * sq * torso; nk = hp + R @ V((0, 0, top)); s.head.location = nk; s.head.rotation_euler = (rad(lean * .4 + head[1]), rad(roll * .4 + head[2]), rad(head[0])); hs = 1 + (sq - 1) * .5; s.head.scale = (2 - hs, 2 - hs, hs)
        for i, (q, h) in enumerate(((-1, hl), (1, hr))):
            a = hp + R @ V((q * .17 * w, 0, top * .8)); b = hp + R @ V((h[0], h[1], h[2] * sq)); Ln = .62 * (1 + (torso - 1) * .8); d = b - a
            if d.length > Ln: b = a + d * (Ln / d.length)
            m = bend(a, b, Ln, (q * elbow[0], .5, -.35 + elbow[1])); s.arm[i].set(a, m, b); s.hand[i].location = b; dr = (b - m).normalized() if (b - m).length > 1e-4 else V((0, 0, -1)); e = dr.to_track_quat("-Z", "Y").to_euler() if abs(dr.y) < .9 else dr.to_track_quat("-Z", "X").to_euler(); e.rotate(Euler([rad(v) for v in hrot[i]])); s.hand[i].rotation_euler = e
        for i, (q, f, fp) in enumerate(((-1, fl, flp), (1, fr, frp))):
            a = hp + R @ V((q * .11, 0, .03)); b = V(f) + V((0, .03, .12)); Lg = max((a - b).length * 1.002, .44 * legs); m = bend(a, b, Lg, (q * .15, -1, 0)); s.leg[i].set(a, m, b); s.foot[i].location = f; s.foot[i].rotation_euler = (rad(fp), 0, 0)
            if s.L.get("bare"): s.short[i].set(a, a.lerp(m, .5), a.lerp(m, .98))
            else: s.short[i].set(a, m, m.lerp(b, max(.12, min(1., 1.9 / legs - .92))))
        s.face.draw(ex, gaze, talk, blink)
    def walk(s, ph, stride=.2, lift=.12, **k):
        """Walk or run cycle; ph in radians."""
        def ft(p): y = -stride * cos(p); z = max(0, sin(p)) * lift; return y, z, (-22 if z > 0 else 0) * sin(p)
        a, b = ft(ph), ft(ph + pi); arm = stride * 1.15; d = dict(fl=(-.11, a[0], a[1]), fr=(.11, b[0], b[1]), flp=a[2], frp=b[2], hl=(-.29, arm * cos(ph) - .06, .12 + .1 * abs(cos(ph))), hr=(.29, -arm * cos(ph) - .06, .12 + .1 * abs(cos(ph))), hip=.48 + .04 * abs(sin(ph)), roll=3 * sin(ph), sq=1 - .03 * cos(2 * ph)); d.update(k); s.pose(**d)
def blinkat(t, times): return max([1. if 0 <= t - b < .11 else (.5 if -.04 <= t - b < .15 else 0) for b in times] or [0])
def cam(loc, look, lens=35, roll=0, dof=None):
    c = bpy.context.scene.camera; c.location = loc; q = (V(look) - V(loc)).to_track_quat("-Z", "Y"); c.rotation_euler = (q.to_matrix() @ Matrix.Rotation(rad(roll), 3, "Z")).to_euler(); c.data.lens = lens
    if dof: c.data.dof.use_dof = True; c.data.dof.focus_distance = (V(look) - V(loc)).length if dof[0] is None else dof[0]; c.data.dof.aperture_fstop = dof[1]
def shoot(path): bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
