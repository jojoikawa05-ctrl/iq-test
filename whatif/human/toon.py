"""Cartoon paint: Cycles only gives colour, normals, depth, ids and one hard key light; the picture is painted here:
flat colour, two hard tones, hair shine, eye sparkle, ink lines, hazy layers and drawn clouds. Works from any angle.
Import before `opening`: it replaces kit.reset / kit.light / kit.shoot."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "toon3d"))
import bpy, numpy as np, cv2, math, kit, OpenEXR
from mathutils import Euler, Vector
ST = {}; RES = (1920, 1080); SPP = 5
# Candy palette: set colours of the old daylight look -> ours
CANDY = {"#B9A7B8": "#CFA6F2", "#5B5668": "#8267D6", "#FFF6DC": "#FFFFFF", "#E07A5F": "#FF6B93", "#81B29A": "#36DDBE", "#F2CC8F": "#FFD94A", "#6C8EBF": "#48A6FF", "#C08497": "#FF9CCB", "#7D83B8": "#9A7CFF", "#E9A178": "#FFA24A", "#5FA8A0": "#2FCBE8", "#FFE08A": "#FFF6B8", "#40507E": "#6C78EA", "#58B368": "#45E07F", "#7A4A2C": "#B0628A",
         "#E9DCC3": "#FFF3DC", "#CFE0D2": "#FFB9DA", "#F3E3BD": "#E2D2FF", "#FBF6EA": "#FFF6FF", "#3E8FD0": "#27C9DF", "#357FBD": "#1DB4D6", "#24598A": "#0F86B0", "#8A5A34": "#8A55E6", "#E07A3F": "#FF8736", "#D98E4A": "#FFB04A", "#B8733A": "#F0903A", "#C0392B": "#FF4F6E", "#2B2F5E": "#4A2DB0", "#343A72": "#5E3BD0", "#3E7C8F": "#22C3EE", "#8F4B3E": "#FF5A7A", "#5A6E3A": "#5FE06A", "#22202A": "#4A2F86", "#33313D": "#5A3C9C", "#2A2833": "#4A2F86", "#C9C4D2": "#F3E6FF", "#3A3442": "#6B4BB0",
         "#E8453C": "#FF4B5C", "#3FA7F0": "#2FB4FF", "#5FC27A": "#46E08A", "#F2994B": "#FFA02E", "#9A6BE0": "#A56BFF", "#37B8AE": "#1FD8CC", "#1C1A22": "#3B2766"}
CANDY.update({kit.dark(k, .75): kit.dark(v, .84) for k, v in list(CANDY.items())})
# per place: sky (top, middle, horizon), key light, shadow tint, haze
CFG = {"#4B5FC4": dict(sky=("#3FA9FF", "#FFA3D6", "#FFE9A8"), rot=(54, 0, -42), sh=(.76, .52, .90), li=(1.05, 1.0, .95), cloud="#FFFFFF", haze="#FFC6E4"),
       "#0B0F26": dict(sky=("#2B1377", "#4A22A8", "#7A35D0"), rot=(46, 0, -38), sh=(.62, .46, .95), li=(1.05, 1.0, .95), spot=True),
       "#BFE4FF": dict(sky=("#5CC4FF", "#BDEBFF", "#FFF7DC"), rot=(42, 0, -34), sh=(.80, .64, .95), li=(1.03, 1.01, .98), cloud="#FFFFFF")}
DEF = dict(rot=(48, 0, -36), sh=(.78, .62, .95), li=(1.03, 1.0, .97), cloud="#FFFFFF")
_mat = kit.mat
def mat(col, *a, **k):
    m = _mat(CANDY.get(col.upper(), CANDY.get(col, col)), *a, **k); m.cycles.emission_sampling = "NONE"; return m
kit.mat = mat
_reset, _light = kit.reset, kit.light
def reset(res=None, spp=None, sky=("#8FD3FF", "#FFF3D6"), sun=None, amb=.8, exposure=0):
    H = dict(kit.HAZE); kit.HAZE.update(a=1e6, b=2e6); s = _reset(RES, spp or SPP, sky=sky, sun=None, amb=0); C = dict(CFG.get(sky[0], DEF)); C.setdefault('sky', sky); c = s.cycles; c.light_sampling_threshold = 0; s.world.cycles.sampling_method = 'NONE'
    if 'haze' in C: H['col'] = kit.lin(C['haze'])
    c.use_denoising = False; c.max_bounces = c.diffuse_bounces = c.glossy_bounces = 0; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.3; v = s.view_layers[0]
    v.use_pass_diffuse_color = v.use_pass_diffuse_direct = v.use_pass_normal = v.use_pass_z = v.use_pass_object_index = v.use_pass_material_index = v.use_pass_emit = v.use_pass_position = v.use_pass_environment = True
    i = s.render.image_settings
    if hasattr(i, "media_type"): i.media_type = "MULTI_LAYER_IMAGE"
    i.file_format = "OPEN_EXR_MULTILAYER"; i.color_depth = "32"; i.exr_codec = "NONE"
    _light("SUN", (0, 0, 9), math.pi, "#FFFFFF", rot=C["rot"], size=0.002); L = Euler([math.radians(q) for q in C["rot"]]).to_matrix() @ Vector((0, 0, 1)); ST.clear(); ST.update(C=C, L=np.array(L, np.float32), H=H, ready=False); return s
def light(*a, **k): o = bpy.data.objects.new("nolight", None); bpy.context.scene.collection.objects.link(o); return o
def prepare():
    """Ids for ink: every part of a character, car or prop gets its own; skin pieces of one head share one."""
    n = 0
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        r = o
        while r.parent: r = r.parent
        kind = any(x.type == "ARMATURE" for x in ([r] + list(r.children_recursive))); base = o.name.split(".")[0]
        if kind: n += 1; o.pass_index = 100 + n % 1800
        if base == "pocket": o.hide_render = True
        if kind and (base in ("lid", "head", "skin") or (o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith("skin"))): o.pass_index = 2000 + sum(map(ord, r.name)) % 97
        big = max(o.dimensions) > 4.5
        if big and "#BFE4FF" == ST.get("sky", "#BFE4FF"): o.visible_shadow = False
        for m in o.data.materials:
            if m: nm = m.name.split(".")[0]; m.pass_index = {"skin": 1, "hair": 2, "eye": 3, "cloth": 4, "lip": 5}.get(nm, 0)
    ST["ready"] = True
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def srgb(x): return np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-6), 1 / 2.4) - .055)
def hx(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def turn_key(deg):
    """Swing the key light round with the camera."""
    r = [math.radians(q) for q in ST["C"]["rot"]]; r[2] += math.radians(deg); ST["L"] = np.array(Euler(r).to_matrix() @ Vector((0, 0, 1)), np.float32); next(o for o in bpy.data.objects if o.type == "LIGHT").rotation_euler = r
def shoot(path):
    if not ST["ready"]: prepare()
    tmp = "/dev/shm/toon_%d.exr" % os.getpid(); r = bpy.context.scene.render; r.filepath = tmp; r.use_file_extension = False; bpy.ops.render.render(write_still=True)
    ch = {k: v.pixels for p in OpenEXR.File(tmp, separate_channels=True).parts for k, v in p.channels.items()}; P = {k.split(".", 1)[-1] if k.count(".") > 1 else k: v for k, v in ch.items()}
    if "TOONDEBUG" in os.environ: print("CH", sorted(ch))
    cv2.imwrite(path, paint(P)[:, :, ::-1]); os.remove(tmp)
def paint(P):
    g3 = lambda n, a="RGB": np.stack([P[n + "." + c] for c in a], -1).astype(np.float32)
    find = lambda *o: next(x for x in o if any(k.startswith(x + ".") for k in P))
    alb = g3(find("Diffuse Color", "DiffCol")); irr = P[find("Diffuse Direct", "DiffDir") + ".G"]; N = g3("Normal", "XYZ"); pos = g3("Position", "XYZ"); em = g3(find("Emission", "Emit")); env = g3(find("Environment", "Env")); z = P[next(k for k in P if k.startswith("Depth"))].astype(np.float32); ob = P[next(k for k in P if k.startswith(("Object Index", "IndexOB")))]; ma = P[next(k for k in P if k.startswith(("Material Index", "IndexMA")))]
    C, L, H = ST["C"], ST["L"], ST["H"]; h, w = z.shape; K = h / 1080; cam = bpy.context.scene.camera.matrix_world; cp = np.array(cam.translation, np.float32); fg = np.clip(np.linalg.norm(N, axis=-1) * 1.0, 0, 1); bg = z > 1e4; zz = np.where(bg, 400., z)
    n = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-4); view = cp - pos; view /= np.maximum(np.linalg.norm(view, axis=-1, keepdims=True), 1e-4); isk = lambda *k: np.isin(np.rint(ma), k).astype(np.float32)
    base = srgb(alb); f = np.float32; nl = n @ L; cast = sst(.25, .75, cv2.GaussianBlur(cv2.medianBlur(np.clip(irr / np.maximum(nl, .04), 0, 1).astype(f), 5), (0, 0), .7)) * (nl > .03); form = sst(-.10, .62, nl); lit = form * .55 + sst(.16, .30, nl) * .45; lit = lit * (.12 + .88 * cast)
    if C.get("spot"): d = np.hypot(pos[..., 0], pos[..., 1]); lit = lit * (.25 + .75 * sst(3.2, 2.5, d))
    # toy paint: saturated coloured shadow -> pure colour -> a little glow
    sh = np.array(C["sh"], f); li = np.array(C["li"], f); skin = isk(1, 5)[..., None]; warm = sh * (1 - skin) + np.array([.97, .71, .74], f) * skin; y_ = np.clip(np.minimum(base[..., 0], base[..., 1]) - base[..., 2] - .15, 0, .6)[..., None] / .6 * (1 - skin); warm = warm * (1 - y_) + np.array([1.0, .70, .55], f) * y_; dk = np.clip(base ** 1.10 * warm, 0, 1); dk = dk * (.90 + .16 * sst(-.6, .9, n[..., 2]) + .10 * sst(-.2, 1, (n * view).sum(-1)) - .06)[..., None]; lt = np.clip(base * li, 0, 1); out = dk + (lt - dk) * lit[..., None]
    char = (ob >= 100).astype(f); body = char * (1 - isk(3)); out += (1 - out) * (sst(.55, 1.0, nl) * cast * .16 * (.4 + .6 * char))[..., None]
    # soft contact shade behind things that stand in front
    sm = cv2.resize(np.minimum(zz, 60).astype(f), (w // 4, h // 4), interpolation=cv2.INTER_AREA); ao = 0
    for sg in (5, 16): ao = np.maximum(ao, np.clip((sm - cv2.GaussianBlur(sm, (0, 0), sg * K)) / sm * 2.4, 0, 1) * (sm < 50))
    ao = cv2.resize(cv2.GaussianBlur(ao, (0, 0), 2), (w, h)); out *= 1 - (1 - np.array([.70, .52, .86], f)) * (np.clip(ao, 0, .75) * (1 - .6 * char))[..., None]
    # plastic gloss: crisp hot spot with a soft skirt, and a coloured rim
    v2 = L + view; v2 /= np.maximum(np.linalg.norm(v2, axis=-1, keepdims=True), 1e-4); hs = (n * v2).sum(-1); hair = isk(2); plain = isk(0); cloth = isk(4)
    gl = hair * (.42 * sst(.945, .962, hs) + .16 * sst(.80, .97, hs)) + skin[..., 0] * (.30 * sst(.985, .990, hs) + .13 * sst(.90, .99, hs)) + cloth * .08 * sst(.86, .98, hs) + plain * (.55 * sst(.982, .988, hs) + .14 * sst(.86, .98, hs)) * (.35 + .65 * char); out += (1 - out) * (gl * cast)[..., None]
    fr = 1 - (n * view).sum(-1); side = sst(-.2, .5, n @ np.array(cam.to_3x3() @ Vector((-.85, .5, 0)), f)); rim = sst(.52, .85, fr) * side * body * .42; out += (np.array([1., .80, 1.], f) - out) * rim[..., None]
    # eyes: clean white, soft lid shadow, two sparkles that stay toward the light
    eye = isk(3); 
    if eye.any():
        up = np.array(cam.to_3x3() @ Vector((0, 1, 0)), np.float32); e = base * (1 - .22 * sst(.35, .60, n @ up))[..., None]; q = np.array(cam.to_3x3() @ Vector((-.30, .34, .89)), np.float32); q2 = np.array(cam.to_3x3() @ Vector((.24, -.26, .93)), np.float32); a = np.maximum(sst(.978, .982, n @ q), .75 * sst(.9935, .9955, n @ q2)); e = e + (1 - e) * a[..., None]; out = out * (1 - eye[..., None]) + e * eye[..., None]
    # glowing things
    g = sst(.02, .10, em.max(-1))[..., None]; out = out * (1 - g) + srgb(np.clip(em / np.maximum(1, em.max(-1, keepdims=True)), 0, 1)) * g
    # coloured line: a darker, richer shade of whatever it surrounds
    k3 = np.ones((3, 3), np.uint8); o32 = np.rint(ob).astype(f); idv = np.where(o32 >= 100, o32, 0.); jump = np.zeros((h, w), f); nd = np.zeros((h, w), f); s1 = cv2.GaussianBlur(n, (0, 0), .8); pz = np.where(bg[..., None], cp + 400, pos)
    for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
        q = np.roll(pz, st, ax); e = np.abs(((q - pz) * n).sum(-1)); front = np.roll(zz, st, ax) >= zz; jump = np.maximum(jump, np.where(front, e / np.minimum(zz, 60), 0)); nd = np.maximum(nd, 1 - (s1 * np.roll(s1, st, ax)).sum(-1))
    jump[0] = jump[-1] = 0; jump[:, 0] = jump[:, -1] = 0; sil = (jump > np.where(o32 >= 2000, .030, .012)) & ~bg; ide = (cv2.dilate(idv, k3) != idv) & (idv > 0); near = cv2.erode(zz.astype(f), k3); wd = np.clip(3.3 / np.maximum(near, .5), 0, 1.6)
    def pen(mask, px):
        mask = mask.astype(np.uint8); res = np.zeros((h, w), f)
        for lo, hi, mul in ((0, .22, .30), (.22, .5, .55), (.5, .95, .9), (.95, 9, 1.15)):
            m = mask * ((wd >= lo) & (wd < hi))
            if not m.any(): continue
            r = max(.5, px * mul * K); d = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5); res = np.maximum(res, np.clip(r + .5 - d, 0, 1) * (1 if mul > .4 else .4))
        return res
    nc, lb, sts, _ = cv2.connectedComponentsWithStats(sil.astype(np.uint8), connectivity=8); sil = sil & (sts[:, 4] >= 14)[lb]
    ink = np.maximum(pen(sil, 1.5) * .88, pen(ide, .9) * .62)[..., None]; col = cv2.erode(np.clip(out, 0, 1).astype(f), np.ones((3, 3), np.uint8)); ic = col ** 1.5 * np.array([.46, .26, .50], f) + np.array([.09, .02, .13], f)
    # sky in painted steps, with clouds
    ys, xs = np.mgrid[0:h, 0:w].astype(f); cd = bpy.context.scene.camera.data; tn = math.tan(cd.angle / 2); d = np.stack([(xs / w * 2 - 1) * tn, -(ys / h * 2 - 1) * tn * h / w, -np.ones_like(xs)], -1) @ np.array(cam.to_3x3(), f).T; d /= np.linalg.norm(d, axis=-1, keepdims=True); T, M, B = (hx(q) for q in C["sky"]); u = d[..., 2:]; sky = B + (M - B) * sst(-.02, .20, u) + (T - M) * sst(.14, .55, u)
    if bg.any() and "cloud" in C: sky = clouds(sky, np.degrees(np.arctan2(d[..., 0], d[..., 1])), np.degrees(np.arcsin(d[..., 2])), hx(C["cloud"]))
    hz = sst(H["a"], H["b"], zz) * .80 if H["a"] < 1e5 else np.zeros_like(zz); hz = np.where(bg, 0, np.floor(hz * 6 + .5) / 6 * .6 + hz * .4)[..., None]; hc = srgb(np.array(H["col"][:3], f)) if H["a"] < 1e5 else 0
    res = out * (1 - ink) + ic * ink; res = res * (1 - hz) + hc * hz if H["a"] < 1e5 else res
    cover = np.where(bg, 0., 1.)[..., None]; cover = np.maximum(cover, ink); res = res * cover + sky * (1 - cover)
    if C.get("spot"): res *= (1 - .22 * sst(3.3, 6.5, pos[..., 1]) * (~bg))[..., None]
    lum = res.max(-1, keepdims=True); hot = np.clip(res - .80, 0, 1) * 2.2 * np.where(bg, .25, 1.)[..., None] + g * res * .9; q = cv2.resize(hot.astype(f), (w // 4, h // 4), interpolation=cv2.INTER_AREA); bl = cv2.GaussianBlur(q, (0, 0), 5 * K) * .5 + cv2.GaussianBlur(q, (0, 0), 18 * K) * .5; bl = cv2.resize(bl, (w, h)); res = 1 - (1 - np.clip(res, 0, 1)) * (1 - np.clip(bl * .38, 0, 1))
    gy = res @ np.array([.3, .59, .11], f); res = gy[..., None] + (res - gy[..., None]) * 1.14
    return (np.clip(res, 0, 1) * 255 + .5).astype(np.uint8)
def clouds(sky, az, el, c):
    r = np.random.RandomState(5)
    for i in range(16):
        a0 = r.uniform(-75, 75); e0 = r.uniform(5, 38); s = r.uniform(3.0, 6.5); m = np.full(az.shape, -9., np.float32); da = az - a0
        if np.abs(da).min() > s * 3 or np.abs(el - e0).min() > s * 2: continue
        for k in range(6): x = (k - 2.5) * s * .55; rr = s * (.62 - .11 * abs(k - 2.4)) * r.uniform(.85, 1.1); m = np.maximum(m, rr - np.hypot(da - x, (el - e0 - rr * .35) * 1.25))
        m = np.minimum(m, el - e0 + s * .12); al = sst(0, .12, m)[..., None]; lo = sst(.30 * s, .27 * s, el - e0)[..., None]; cc = c * (1 - lo * np.array([.02, .16, .04], np.float32)); sky = sky * (1 - al * .92) + cc * al * .92
    return sky
kit.reset, kit.light, kit.shoot = reset, light, shoot
