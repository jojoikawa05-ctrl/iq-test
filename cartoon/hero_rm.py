"""Adult-animation style hero (flat colours, thin even line, bendy 'deformer' limbs,
parametric head turn, viseme mouths, jittery pupils). Local units: feet at y=0, ~1000 tall."""
import math
import numpy as np
import skia
from rig import paint, col
from teen import smooth_path, P

LINE = col(26, 24, 28)
LW = 5.0
SKIN = col(250, 214, 182)
SKIN_D = col(226, 184, 152)
HAIR = col(34, 28, 34)
STREAK = col(196, 40, 52)
JACKET = col(122, 40, 46)
JACKET_D = col(98, 30, 38)
SHIRT = col(40, 38, 44)
PANTS = col(36, 34, 40)
SHOE = col(30, 28, 32)
WHITE = col(255, 255, 255)
MOUTH = col(96, 30, 40)
TONGUE = col(226, 104, 112)

def fl(c, path, color, lw=LW):
    c.drawPath(path, paint(color))
    c.drawPath(path, paint(LINE, lw))

def ln(c, path, lw=LW, color=LINE):
    c.drawPath(path, paint(color, lw))

def bez(p0, p1, p2, n=14):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]

def tube(c, pts, w0, w1, color, cap_end=True):
    """Bendy limb: constant-ish width tube along a polyline (deformer look)."""
    left, right = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        a = pts[min(i + 1, n - 1)]; b = pts[max(i - 1, 0)]
        dx, dy = a[0] - b[0], a[1] - b[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        left.append((x + nx * w, y + ny * w)); right.append((x - nx * w, y - ny * w))
    p = skia.Path()
    p.moveTo(*left[0])
    for q in left[1:]:
        p.lineTo(*q)
    if cap_end:
        ex, ey = pts[-1]
        p.arcTo(skia.Rect(ex - w1 / 2, ey - w1 / 2, ex + w1 / 2, ey + w1 / 2), math.degrees(math.atan2(left[-1][1] - ey, left[-1][0] - ex)), 180, False)
    for q in reversed(right):
        p.lineTo(*q)
    p.close()
    fl(c, p, color)
    return p

def bend_ctrl(a, b, bend, side):
    """Control point for a limb from a to b bowing sideways by `bend` (length units)."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    return (mx - dy / L * bend * side, my + dx / L * bend * side)

def limb_bend(a, b, length):
    """How much a fixed-length limb must bow to connect a and b (keeps 'rubbery' length)."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    return math.sqrt(max(0.0, (length / 2) ** 2 - (d / 2) ** 2)) * 1.25

class HeroRM:
    # ------------------------------------------------------------------ head
    def head(self, c, st):
        turn = st.get("turn", 0.0)           # -1 left 3/4 ... 0 front ... 1 right 3/4
        R = 118
        # back hair blob (lumpy)
        rng = np.random.default_rng(5)
        pts = []
        for i in range(26):
            a = math.radians(160 + i * 220 / 25)
            r = R * 1.18 + (16 if i % 2 else 0) + rng.uniform(-4, 4)
            pts.append((math.cos(a) * r - turn * 14, math.sin(a) * r * 0.95 - 22))
        pts += [(R * 0.95 - turn * 14, 40), (-R * 0.95 - turn * 14, 40)]
        fl(c, smooth_path(pts, tension=0.85), HAIR)
        # ear on the side we turn away from
        for sx in (-1, 1):
            vis = 1 - max(0, sx * turn)          # ear hides behind head when turning toward it
            if vis < 0.35:
                continue
            ex = sx * (R - 6) - turn * 30
            fl(c, smooth_path([(ex, -16), (ex + sx * 24, -26), (ex + sx * 30, 8), (ex + sx * 10, 30), (ex, 22)], tension=0.7), SKIN)
        # face: big rounded head, chin pushed toward turn side
        jaw = st.get("jaw", 0.0) * 16
        cx = turn * 10
        face = smooth_path([(-R + cx * 0.3, -50), (-R + 4 + cx * 0.5, 40), (-70 + cx, 108 + jaw * 0.5), (cx + turn * 18, 136 + jaw),
                            (70 + cx, 108 + jaw * 0.5), (R - 4 + cx * 0.5, 40), (R + cx * 0.3, -50), (60, -112), (-60, -112)], tension=0.75)
        fl(c, face, SKIN)
        # eyes: white discs, small jittery pupils (classic adult-animation look)
        jx, jy = st.get("jit", (0, 0))
        fx = turn * 46
        for i, sx in enumerate((-1, 1)):
            near = 1 - 0.35 * max(0, -sx * turn)      # far eye squashes when turned
            ex, ey = sx * 44 * (1 - 0.25 * abs(turn)) + fx, -8
            rx, ry = 30 * near, 32
            lid = st.get("lid", 0.0)
            if st.get("eye") == "happy":
                ln(c, smooth_path([(ex - rx * 0.8, ey + 6), (ex, ey - 14), (ex + rx * 0.8, ey + 6)], close=False), 6)
                continue
            if st.get("blink", 0) > 0.5:
                ln(c, smooth_path([(ex - rx, ey + 4), (ex, ey + 10), (ex + rx, ey + 4)], close=False), 6)
                continue
            eye = skia.Rect(ex - rx, ey - ry, ex + rx, ey + ry)
            c.drawOval(eye, paint(WHITE)); c.drawOval(eye, paint(LINE, LW))
            pr = 7 if st.get("eye") != "shock" else 4
            px = ex + st.get("look_x", 0) * 12 * near + jx + turn * 6
            py = ey + st.get("look_y", 0) * 12 + jy
            c.drawCircle(px, py, pr, paint(LINE))
            if lid > 0.02:                          # half-lid (smug / angry / tired)
                c.save(); c.clipRect(eye)
                c.drawRect(skia.Rect(ex - rx - 2, ey - ry - 2, ex + rx + 2, ey - ry + 2 * ry * lid), paint(SKIN))
                c.restore()
                c.drawLine(ex - rx, ey - ry + 2 * ry * lid, ex + rx, ey - ry + 2 * ry * lid, paint(LINE, LW))
        # brows
        b = st.get("brow", 0.0)                     # >0 raised, <0 angry
        for sx in (-1, 1):
            ex = sx * 44 * (1 - 0.25 * abs(turn)) + fx
            y0 = -52 - 10 * max(0, b)
            inner = 10 * min(0, b)
            ln(c, P([(ex - sx * 26, y0 - inner * 0.2), (ex + sx * 22 * -1 + sx * 44, y0)], False) if False else
               P([(ex + sx * 24, y0), (ex - sx * 20, y0 - inner)], False), 7)
        # nose: little hook toward turn side
        nx = fx * 1.1
        ln(c, smooth_path([(nx + 2, 22), (nx + 10 + turn * 10, 44), (nx - 4, 50)], close=False), 5)
        self.mouth(c, st, fx * 0.9)
        # front hair: jagged fringe + red streak lock + a few strands
        fringe = [(-R * 1.05 - turn * 20, -10), (-R * 0.95, -70), (-80, -112), (-20, -126), (40, -122), (100, -100), (R * 1.05 - turn * 10, -40),
                  (R * 0.9, -46), (88, -62), (70, -44), (46, -74), (18, -50), (-6, -82), (-34, -56), (-58, -86), (-80, -48), (-98, -60)]
        fl(c, smooth_path([(x - turn * 12, y) for x, y in fringe], tension=0.5), HAIR)
        streak = smooth_path([(-70 - turn * 12, -108), (-30 - turn * 12, -118), (-46 - turn * 12, -78), (-74 - turn * 12, -52), (-80 - turn * 12, -80)], tension=0.7)
        fl(c, streak, STREAK, 4)
        sw = st.get("hair_sway", 0.0)
        ln(c, smooth_path([(10, -150), (22 + sw, -186), (52 + sw * 1.4, -184)], close=False), 7, HAIR)

    def mouth(self, c, st, ox):
        m = st.get("mouth", "smile")
        o = st.get("open", 0.0)
        y = 82
        def shape(w, h, teeth=True, tongue=True):
            pth = smooth_path([(ox - w, y), (ox - w * 0.6, y + h), (ox + w * 0.6, y + h), (ox + w, y), (ox, y - 4)], tension=0.65)
            c.drawPath(pth, paint(MOUTH))
            c.save(); c.clipPath(pth, True)
            if teeth:
                c.drawRect(skia.Rect(ox - w, y - 6, ox + w, y + 7), paint(WHITE))
                c.drawLine(ox - w, y + 7, ox + w, y + 7, paint(LINE, 3))
            if tongue:
                c.drawOval(skia.Rect(ox - w * 0.55, y + h * 0.55, ox + w * 0.55, y + h * 1.3), paint(TONGUE))
            c.restore()
            c.drawPath(pth, paint(LINE, LW))
        if m == "talk" and o > 0.06:
            v = st.get("vis", "A")
            if v == "O":
                shape(13 + 6 * o, 10 + 26 * o, teeth=False)
            elif v == "E":
                shape(34, 8 + 16 * o, tongue=False)
            else:
                shape(24, 8 + 32 * o)
        elif m == "laugh":
            shape(42, 46)
        elif m == "shock":
            shape(16, 34, teeth=False)
        elif m == "grin":
            shape(40, 22, tongue=False)
        elif m == "flat":
            ln(c, P([(ox - 20, y + 6), (ox + 20, y + 4)], False), 6)
        elif m == "frown":
            ln(c, smooth_path([(ox - 22, y + 12), (ox, y + 2), (ox + 22, y + 12)], close=False), 6)
        elif m == "smirk":
            ln(c, smooth_path([(ox - 22, y + 6), (ox + 4, y + 10), (ox + 26, y - 6)], close=False), 6)
        else:
            ln(c, smooth_path([(ox - 26, y), (ox, y + 14), (ox + 26, y)], close=False), 6)

    # ------------------------------------------------------------------ hands
    def hand(self, c, x, y, ang, kind, side):
        c.save(); c.translate(x, y); c.rotate(ang); c.scale(side, 1)
        def finger(x0, y0, L, a, w=13):
            c.save(); c.translate(x0, y0); c.rotate(a)
            p = smooth_path([(-w / 2, 0), (w / 2, 0), (w / 2, L), (0, L + w / 2), (-w / 2, L)], tension=0.6)
            fl(c, p, SKIN, 4); c.restore()
        palm = smooth_path([(-22, -2), (22, -2), (26, 30), (16, 46), (-16, 46), (-24, 28)], tension=0.6)
        if kind == "open":
            for fx, L, a in ((-14, 34, 10), (-2, 40, 2), (10, 38, -6)):
                finger(fx, 40, L, a)
        elif kind == "point":
            finger(10, 40, 48, -4)
        elif kind == "thumb":
            pass
        fl(c, palm, SKIN, 4)
        if kind in ("fist", "point", "thumb"):
            for i in range(3):
                ln(c, P([(-14 + i * 11, 32), (-14 + i * 11, 44)], False), 3)
        tang = {"thumb": 160}.get(kind, 40 if kind != "open" else 70)
        c.save(); c.translate(-18, 14); c.rotate(tang)
        fl(c, smooth_path([(-7, 0), (7, 0), (6, 28), (0, 34), (-6, 28)], tension=0.6), SKIN, 4)
        c.restore(); c.restore()

    # ------------------------------------------------------------------ full body
    def draw(self, c, st):
        turn = st.get("turn", 0.0)
        hips = (st.get("hip_x", 0.0), -470 + st.get("hip_y", 0.0))
        # legs: bendy tubes from hips to feet (feet given in local units)
        for side, key in ((-1, "footL"), (1, "footR")):
            hx, hy = hips[0] + side * 48, hips[1]
            fx, fy = st[key]
            bend = limb_bend((hx, hy), (fx, fy - 40), 450)
            ctrl = bend_ctrl((hx, hy), (fx, fy - 40), bend, -st.get("dir", 1))
            tube(c, bez((hx, hy), ctrl, (fx, fy - 40)), 92, 104, PANTS, cap_end=False)
            shoe = smooth_path([(fx - 50, fy), (fx - 46, fy - 46), (fx + 34, fy - 52), (fx + 62, fy - 20), (fx + 60, fy)], tension=0.6)
            fl(c, shoe, SHOE)
            c.drawLine(fx - 48, fy - 8, fx + 58, fy - 8, paint(col(80, 76, 82), 6))
        # torso (slight squash/stretch + lean)
        sq = st.get("squash", 1.0)
        c.save(); c.translate(hips[0], hips[1]); c.rotate(st.get("lean", 0.0)); c.scale(1 / math.sqrt(sq), sq)
        top = -330 + st.get("breath", 0) * 3
        torso = smooth_path([(-92, 6), (-98, -120), (-104, top + 40), (-70, top), (70, top), (104, top + 40), (98, -120), (92, 6)], tension=0.45)
        fl(c, torso, SHIRT)
        c.drawRect(skia.Rect(-94, -26, 94, 6), paint(LINE))
        c.drawRect(skia.Rect(-20, -32, 20, 10), paint(col(210, 214, 222))); c.drawRect(skia.Rect(-20, -32, 20, 10), paint(LINE, 4))
        for sx in (-1, 1):                                   # open jacket panels
            panel = smooth_path([(sx * 34, top + 4), (sx * 106, top + 30), (sx * 112, -120), (sx * 106, 20), (sx * 40, 16), (sx * 30, -150)], tension=0.4)
            fl(c, panel, JACKET)
            pk = skia.Rect(*sorted((sx * 52, sx * 92)), top + 110, top + 112)
            ln(c, P([(sx * 52, top + 96), (sx * 94, top + 96)], False), 4)
            collar = P([(sx * 14, top - 8), (sx * 66, top - 2), (sx * 62, top + 52), (sx * 34, top + 70)])
            fl(c, collar, JACKET, 4)
        shoulder_y = top + 40
        c.restore()
        # neck + head
        neck_x = hips[0] + math.sin(math.radians(st.get("lean", 0))) * 330
        neck_y = hips[1] + (top) * sq
        fl(c, P([(neck_x - 22, neck_y + 10), (neck_x + 22, neck_y + 10), (neck_x + 20, neck_y - 40), (neck_x - 20, neck_y - 40)]), SKIN, 4)
        # arms: bendy tubes shoulder -> hand target, with sleeve and rolled cuff
        for side, hk in ((-1, "L"), (1, "R")):
            shx = neck_x + side * 96
            shy = hips[1] + shoulder_y * sq
            tx, ty = st[f"hand{hk}"]
            d = math.hypot(tx - shx, ty - shy)
            if d > 320:                                   # never stretch past the arm length
                tx, ty = shx + (tx - shx) * 320 / d, shy + (ty - shy) * 320 / d
            bend = limb_bend((shx, shy), (tx, ty), 330)
            ctrl = bend_ctrl((shx, shy), (tx, ty), bend, side * st.get(f"elbow{hk}", 1))
            pts = bez((shx, shy), ctrl, (tx, ty))
            tube(c, pts, 58, 50, JACKET)
            ax, ay = pts[-1]; bx, by = pts[-3]
            ang = math.degrees(math.atan2(ay - by, ax - bx)) - 90
            c.save(); c.translate(ax, ay); c.rotate(ang)
            fl(c, skia.Path().addRoundRect(skia.Rect(-29, -26, 29, 2), 8, 8), JACKET_D, 4)
            if side < 0:
                c.drawRoundRect(skia.Rect(-22, 2, 22, 16), 3, 3, paint(col(210, 214, 222))); c.drawRoundRect(skia.Rect(-22, 2, 22, 16), 3, 3, paint(LINE, 3))
            c.restore()
            self.hand(c, ax, ay + 2, ang, st.get(f"gest{hk}", "open"), side)
        c.save(); c.translate(neck_x, neck_y - 34); c.rotate(st.get("head_rot", 0)); c.translate(0, -120)
        self.head(c, st)
        c.restore()
