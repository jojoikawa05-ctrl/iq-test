"""Skeletal motion: animator-made clips (Quaternius, CC0) retargeted onto our armature, plus arm IK and additive layers."""
from body import *
FINGERS = [q + "Hand" + f + str(i) for q in ("Left", "Right") for f in ("Index", "Middle", "Ring", "Pinky", "Thumb") for i in (1, 2, 3)]
def load_clips(path=None):
    """Action name -> (list of frames, each {bone: armature-space rotation delta from rest}, hip offsets in leg lengths)."""
    if "clips" in globals().get("_k", {}): return _k["clips"]
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "clips", "quaternius_human_cc0.glb"); before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in before]; A = next(o for o in new if o.type == "ARMATURE"); sc = bpy.context.scene; out = {}
    M = A.matrix_world.to_3x3().normalized(); rest = {b.name: (M @ b.matrix_local.to_3x3()).normalized() for b in A.data.bones}; head = {b.name: A.matrix_world @ b.head_local for b in A.data.bones}; tail = {}
    for a, b in (("LeftArm", "LeftForeArm"), ("LeftForeArm", "LeftHand"), ("LeftUpLeg", "LeftLeg"), ("LeftLeg", "LeftFoot"), ("LeftFoot", "LeftToeBase"), ("Spine", "Spine1"), ("Spine1", "Spine2"), ("Neck", "Head")): tail[a] = b; tail[a.replace("Left", "Right")] = b.replace("Left", "Right")
    rdir = {a: (head[b] - head[a]).normalized() for a, b in tail.items() if a in head and b in head}; lr = head["LeftUpLeg"] - head["RightUpLeg"]; f0 = V((0, 0, 1)).cross(lr); f0.z = 0; C = Euler((0, 0, -math.atan2(f0.x, -f0.y))).to_quaternion() if (f0.dot(head["LeftToeBase"] - head["LeftFoot"]) > 0) else Euler((0, 0, pi - math.atan2(f0.x, -f0.y))).to_quaternion(); print("source faces", tuple(round(x, 2) for x in f0.normalized()), "toes", tuple(round(x, 2) for x in (head["LeftToeBase"] - head["LeftFoot"]).normalized())); Ci = C.inverted(); rdir = {a: C @ d for a, d in rdir.items()}; leg = (head["LeftUpLeg"] - head["LeftFoot"]).length; fps = sc.render.fps
    if A.animation_data is None: A.animation_data_create()
    for t in list(A.animation_data.nla_tracks): A.animation_data.nla_tracks.remove(t)
    for ac in list(bpy.data.actions):
        A.animation_data.action = ac
        if hasattr(A.animation_data, "action_slot") and ac.slots: A.animation_data.action_slot = ac.slots[0]
        f0, f1 = ac.frame_range; F = []
        for f in range(int(f0), int(f1) + 1):
            sc.frame_set(f); bpy.context.view_layer.update(); F.append(({p.name: C @ (((M @ p.matrix.to_3x3()).normalized() @ rest[p.name].inverted()).to_quaternion()) @ Ci for p in A.pose.bones}, C @ ((A.matrix_world @ A.pose.bones["Hips"].head) - head["Hips"]) / leg))
        fw = sum((x[0]["Hips"] @ V((0, -1, 0)) for x in F), V((0, 0, 0))); yw = math.atan2(fw.x, -fw.y); R = Euler((0, 0, -yw)).to_quaternion(); print("clip", ac.name, "yaw", round(math.degrees(yw)))
        F = [({n: R @ q for n, q in x[0].items()}, R @ x[1]) for x in F]; out[ac.name] = (F, (f1 - f0) / fps)
    for o in new: bpy.data.objects.remove(o)
    _k["clips"] = out; _k["rdir"] = rdir; return out
_k = {}
class Actor(Human):
    def __init__(s, *a, **k):
        super().__init__(*a, **k); s.clips = load_clips(); R = s.rest; s.leg = (R["LeftUpLeg"].translation - R["LeftFoot"].translation).length; s.fix = {}
        ch = {"LeftArm": "LeftForeArm", "LeftForeArm": "LeftHand", "LeftUpLeg": "LeftLeg", "LeftLeg": "LeftFoot"}; ch.update({a.replace("Left", "Right"): b.replace("Left", "Right") for a, b in list(ch.items())})
        for a, b in ch.items(): s.fix[a] = (R[b].translation - R[a].translation).normalized().rotation_difference(_k["rdir"][a])
        for q in ("Left", "Right"): s.fix[q + "Hand"] = s.fix[q + "ForeArm"]
        s.reset()
    def reset(s): s.g = {n: Q() for n in s.order}; s.hip = V((0, 0, 0)); s.loc = {}; s.free = set()
    # s.g[bone] = armature-space rotation applied to the rest orientation
    def clip(s, name, t, w=1., loop=True, inplace=True, speed=1.):
        F, d = s.clips[name]; n = len(F) - 1; x = t * speed / d * n; x = x % n if loop else min(max(x, 0), n - 1e-4); i = int(x); a, b, k = F[i], F[i + 1], x - i
        for n_ in s.order:
            if n_ in a[0]: q = a[0][n_].slerp(b[0][n_], k) @ s.fix.get(n_, Q()); s.g[n_] = s.g[n_].slerp(q, w)
            elif s.par[n_]: s.g[n_] = s.g[s.par[n_]].copy()
        h = a[1].lerp(b[1], k) * s.leg
        if inplace: h.y = h.x = 0
        s.hip = s.hip.lerp(h, w); s.fk(); return s
    def stand(s, t=0, spread=.085, sway=1., crouch=0., grow=1., arms=1., spine=1., turn=6):
        """Relaxed standing: breathing, weight shifting between the legs, arms hanging with soft elbows, feet planted."""
        s.reset(); s.stretch = {}
        if grow != 1 or arms != 1 or spine != 1:
            for q in ("Left", "Right"): s.stretch.update({q + "UpLeg": grow, q + "Leg": grow, q + "Arm": arms, q + "ForeArm": arms})
            for n in ("Spine", "Spine1", "Spine2"): s.stretch[n] = spine
        w = sin(t * 1.15) * sway; br = sin(t * 2.2); s.hip = V((.012 * w, .004 * br - .05 * crouch * 0, s.leg * (grow - 1) - .010 - .004 * abs(w) - s.leg * grow * crouch)); s.fk(); s.rot("Hips", 0, 2.2 * w, 0); s.rot("Spine", 2 + 1.2 * br * .5, -3.4 * w, 0); s.rot("Spine2", -1.5 * br * .5, -1. * w, 0); s.rot("Neck", 4, 1.2 * w, 0); s.rot("Head", -4, 0, 0)
        for q, k in (("Left", 1), ("Right", -1)):
            a = s.pos[q + "Arm"]; l = (s.rest[q + "Hand"].translation - s.rest[q + "Arm"].translation).length * arms; s.arm_to(q, a + V((k * (.055 + .01 * br), -.045 - .012 * sin(t * 1.3 + k), -l * .955)), pole=(k * .5, 1, 0), palm=(-k, .25, 0)); s.fingers(q, .28, .1)
        s.feet = {q: V((k * spread, s.rest[q + "Foot"].translation.y, s.rest[q + "Foot"].translation.z)) for q, k in (("Left", 1), ("Right", -1))}; s.legs_to(s.feet["Left"], s.feet["Right"]); [s.rot(q + "Foot", 0, 0, k * turn) for q, k in (("Left", 1), ("Right", -1))]; return s
    def plant(s, L=None, R=None): return s.legs_to(L or s.feet["Left"], R or s.feet["Right"])
    def face_to(s, yaw=0, pitch=0, roll=0, k=.35):
        """Look with the whole chain: a third in the neck and chest, the rest in the head."""
        s.rot("Spine2", 0, 0, yaw * k * .5); s.rot("Neck", pitch * k, roll * k, yaw * k * .5); return s.rot("Head", pitch * (1 - k), roll * (1 - k), yaw * (1 - k))
    def stride(s, name="Walk"):
        """Ground covered by one loop of a clip, so that feet do not slide."""
        y = []; d = s.clips[name][1]
        for i in range(24): s.reset(); s.clip(name, d * i / 24); y.append((s.pos["LeftFoot"].y, s.pos["LeftFoot"].z))
        v = [(y[(i + 1) % 24][0] - y[i][0]) for i in range(24) if y[i][1] < min(z for _, z in y) + .02]; return sorted(v)[len(v) // 2] * 24
    def bake(s, name):
        """Freeze the posed character into one mesh (for crowds)."""
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); b = bmesh.new(); mats = []; inv = s.root.matrix_world.inverted()
        for o in s.root.children_recursive:
            if o.type != "MESH" or o.hide_render: continue
            e = o.evaluated_get(dg); me = e.to_mesh(); n0 = len(b.faces); me.transform(inv @ o.matrix_world); mp = []
            for m in (o.data.materials or [None]):
                if m not in mats: mats.append(m)
                mp.append(mats.index(m))
            b.from_mesh(me); b.faces.ensure_lookup_table()
            for f in b.faces[n0:]: f.material_index = mp[min(f.material_index, len(mp) - 1)]
            e.to_mesh_clear()
        me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); [me.materials.append(m) for m in mats]; return me
    def light_weight(s):
        for o in s.root.children_recursive:
            for m in o.modifiers:
                if m.type == "SUBSURF": m.levels = m.render_levels = 0
    def remove(s): [bpy.data.objects.remove(o) for o in list(s.root.children_recursive) + [s.root]]
    def fk(s):
        s.pos = {}
        for n in s.order:
            p = s.par[n]; h = s.rest[n].translation
            s.pos[n] = h + s.hip if p is None else s.pos[p] + s.g[p] @ ((h - s.rest[p].translation) * s.scl(p))
    def scl(s, p): return s.stretch.get(p, 1.)
    stretch = {}
    def add(s, *a, **k):
        if a and isinstance(a[0], str) and a[0] in s.rest if hasattr(s, "rest") else False: return s.rot(*a, **k)
        return super().add(*a, **k)
    def rot(s, bone, x=0, y=0, z=0):
        """Turn a bone and everything below it, degrees, in the character's frame (x nod, y tilt, z turn)."""
        q = Euler((rad(x), rad(y), rad(z))).to_quaternion(); s._down(bone, q); return s
    def _down(s, bone, q):
        for n in s.order:
            m = n
            while m and m != bone: m = s.par[m]
            if m: s.g[n] = q @ s.g[n]
        s.fk()
    def arm_to(s, q, target, w=1., pole=None, palm=None):
        """Two-bone IK. target in the character's frame; elbows bend down/out/back as a human's do."""
        side = 1 if q == "Left" else -1; U, F, Hn = q + "Arm", q + "ForeArm", q + "Hand"; a = s.pos[U]; t = s.pos[Hn].lerp(V(target), w); l1 = (s.rest[F].translation - s.rest[U].translation).length * s.scl(U); l2 = (s.rest[Hn].translation - s.rest[F].translation).length * s.scl(F)
        d = t - a; L = min(d.length, (l1 + l2) * .985); L = max(L, abs(l1 - l2) + .02); u = d.normalized(); c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); pl = V(pole) if pole else V((side * .55, .45, -1)); pl = (pl - u * pl.dot(u)).normalized(); e = a + u * (l1 * c) + pl * (l1 * math.sqrt(max(0, 1 - c * c))); h = a + u * L
        for n, p0, p1 in ((U, a, e), (F, e, h)):
            ch = F if n == U else Hn; cur = (s.g[n] @ (s.rest[ch].translation - s.rest[n].translation)).normalized(); s._down(n, cur.rotation_difference((p1 - p0).normalized()))
        if palm is not None: # aim the palm normal, twist only about the forearm
            ax = (h - e).normalized(); pn = s.g[Hn] @ V((0, 0, -1)); pn = (pn - ax * pn.dot(ax)); wn = V(palm); wn = wn - ax * wn.dot(ax)
            if pn.length > 1e-3 and wn.length > 1e-3: s._down(Hn, pn.normalized().rotation_difference(wn.normalized()))
        return s
    def fingers(s, q, curl=.25, spread=0., thumb=.2, point=False):
        side = 1 if q == "Left" else -1
        for f, k in (("Index", .8 if not point else 0), ("Middle", 1), ("Ring", 1.1), ("Pinky", 1.2)):
            for i in (1, 2, 3):
                n = q + "Hand" + f + str(i); ax = (s.g[q + "Hand"] @ V((0, 1, 0))); s._down(n, Q(ax, side * rad((75 if i > 1 else 60) * curl * k)))
            sp = {"Index": 1, "Middle": .3, "Ring": -.4, "Pinky": -1.1}[f]; s._down(q + "Hand" + f + "1", Q(s.g[q + "Hand"] @ V((0, 0, 1)), -side * rad(14 * spread * sp)))
        for i in (2, 3): s._down(q + "HandThumb" + str(i), Q(s.g[q + "Hand"] @ V((0, 1, 0)), side * rad(35 * thumb)))
        return s
    def legs_to(s, L=None, R=None, w=1.):
        """Pin the ankles: knees always bend forward."""
        for q, t in (("Left", L), ("Right", R)):
            if t is None: continue
            U, F, H = q + "UpLeg", q + "Leg", q + "Foot"; a = s.pos[U]; t = s.pos[H].lerp(V(t), w); l1 = (s.rest[F].translation - s.rest[U].translation).length * s.scl(U); l2 = (s.rest[H].translation - s.rest[F].translation).length * s.scl(F); d = t - a; D = max(.05, min(d.length, (l1 + l2) * .998)); u = d.normalized(); c = max(-1, min(1, (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D))); pl = V((.12 if q == "Left" else -.12, -1, 0)); pl = (pl - u * pl.dot(u)).normalized(); k = a + u * l1 * c + pl * l1 * math.sqrt(1 - c * c); g = s.g[H].copy()
            for n, ch, p0, p1 in ((U, F, a, k), (F, H, k, a + u * D)): cur = (s.g[n] @ (s.rest[ch].translation - s.rest[n].translation)).normalized(); s._down(n, cur.rotation_difference((p1 - p0).normalized()))
            s._down(H, s.g[H].inverted() and (Q() @ s.g[H].inverted()))
        return s
    def apply(s, x=0, y=0, z=0, yaw=0, scale=1., sq=0.):
        s.root.location = (x, y, z); s.root.rotation_euler = (0, 0, rad(yaw)); s.root.scale = (scale * (1 - sq * .5), scale * (1 - sq * .5), scale * (1 + sq)); L = {}
        for n in s.order:
            p = s.par[n]; R0 = s.rest[n].to_quaternion(); W = s.g[n] @ R0; b = s.arm.pose.bones[PX + n]; k = s.scl(n)
            if p is None: b.rotation_quaternion = R0.inverted() @ W; b.location = R0.inverted() @ s.hip
            else: Rp = s.rest[p].to_quaternion(); b.rotation_quaternion = (Rp.inverted() @ R0).inverted() @ (s.g[p] @ Rp).inverted() @ W
            pk = s.scl(p) if p else 1.; b.scale = (1, k / pk if False else k, 1)
        s.arm.update_tag()
