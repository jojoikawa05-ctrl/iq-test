"""Concert light, camera, render and film finish."""
import bpy, numpy as np, math, cv2, os; from mathutils import Vector as V; from idol import Nodes, lin
def reset(res=(1920, 1080), spp=24, world=("#3A1E7A", "#0B0A2A"), amb=.55):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = 24; s.render.engine = "CYCLES"; c = s.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; s.render.resolution_x, s.render.resolution_y = res; s.view_settings.view_transform = "Standard"; s.render.use_persistent_data = True; w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*lin(world[0]), 1); w.node_tree.nodes["Background"].inputs[1].default_value = amb; return s
def area(loc, look, size, power, col): l = bpy.data.lights.new("a", "AREA"); l.shape = "DISK"; l.size = size; l.energy = power; l.color = lin(col); o = bpy.data.objects.new("a", l); o.location = loc; o.rotation_euler = (V(look) - V(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); return o
def rig(at=(0, 0, 1.3), k=1.):
    """Warm soft key, violet fill, hot pink and cyan rims from behind."""
    x, y, z = at; return [area((x - 1.9, y - 3.0, z + 1.7), at, 1.5, 200 * k, "#FFD9BC"), area((x + 2.8, y - 2.0, z + .2), at, 2.5, 34 * k, "#9A7BFF"), area((x - 2.6, y + 2.2, z + 1.2), at, 1.0, 230 * k, "#24D6FF"), area((x + 2.6, y + 2.2, z + 1.3), at, 1.0, 260 * k, "#FF3FA8")]
def glow(col, k, name="glow"): m = bpy.data.materials.new(name); N = Nodes(m); e = N("ShaderNodeEmission", (*lin(col), 1), k); N.t.links.new(e, N.t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); m.cycles.emission_sampling = "NONE"; return m
def plain(col, rough=.5, metal=0.): m = bpy.data.materials.new("p"); N = Nodes(m); p = N("ShaderNodeBsdfPrincipled", (*lin(col), 1)); N.last.inputs["Roughness"].default_value = rough; N.last.inputs["Metallic"].default_value = metal; N.t.links.new(p, N.t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return m
def box(c, sz, m, rot=(0, 0, 0)): bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object; o.scale = sz; o.data.materials.append(m); return o
def ring(c, r, t, m, rot=(math.pi / 2, 0, 0)): bpy.ops.mesh.primitive_torus_add(location=c, major_radius=r, minor_radius=t, rotation=rot, major_segments=96); o = bpy.context.object; o.data.materials.append(m); return o
def concert():
    box((0, 0, -.05), (30, 30, .1), plain("#15102E", .16)); box((0, 6, 3), (30, .1, 12), plain("#1A1040", .7)); ring((0, 4.2, 1.7), 2.1, .035, glow("#FF3FA8", 7)); ring((0, 4.6, 1.7), 2.75, .025, glow("#24D6FF", 6))
    for i in range(-5, 6):
        if i: box((i * 1.15 + (1.4 if i > 0 else -1.4), 5, 1.6), (.05, .05, 3.6 - .22 * abs(i)), glow("#8A4BFF" if i % 2 else "#24D6FF", 5))
def cam(loc, look, lens=50, roll=0, focus=None, f=2.8):
    s = bpy.context.scene; o = s.camera or bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    if not s.camera: s.collection.objects.link(o); s.camera = o
    o.location = loc; q = (V(look) - V(loc)).to_track_quat("-Z", "Y"); o.rotation_euler = (q.to_matrix() @ __import__("mathutils").Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler(); o.data.lens = lens; o.data.dof.use_dof = focus is not None
    if focus: o.data.dof.focus_distance = focus; o.data.dof.aperture_fstop = f
    return o
def shoot(path):
    r = bpy.context.scene.render; t = "/dev/shm/idol_%d.exr" % os.getpid(); r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_depth = "32"; r.filepath = t; bpy.ops.render.render(write_still=True); import OpenEXR; ch = OpenEXR.File(t, separate_channels=True).channels(); a = np.stack([ch[c].pixels for c in "RGB"], -1).astype(np.float32); os.remove(t); cv2.imwrite(path, finish(a)[:, :, ::-1])
def finish(a):
    h, w = a.shape[:2]; K = h / 1080; hot = np.clip(a - .9, 0, 6); q = cv2.resize(hot, (w // 4, h // 4), interpolation=cv2.INTER_AREA); b = sum(k * cv2.GaussianBlur(q, (0, 0), sg * K) for k, sg in ((.5, 3), (.35, 10), (.3, 32))); a = a + cv2.resize(b, (w, h)) * .55; a = np.where(a > .7, .7 + .3 * (1 - np.exp(-(a - .7) / .45)), a); x = np.where(a <= .0031308, a * 12.92, 1.055 * np.power(np.maximum(a, 1e-6), 1 / 2.4) - .055); g = x @ np.array([.3, .59, .11], np.float32); x = g[..., None] + (x - g[..., None]) * 1.10; ys, xs = np.mgrid[0:h, 0:w].astype(np.float32); r = np.hypot((xs / w - .5) * 1.1, ys / h - .5); x *= (1 - .45 * np.clip(r - .35, 0, 1))[..., None]; return (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)
