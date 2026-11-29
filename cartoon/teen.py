"""Variant B hero, drawn fully in code (Skia). Local units: feet at y=0, head top ~ -1150.
Arms use 2-bone IK toward spring-driven hand targets; expressions are drawn parametrically."""
import math
import numpy as np
import skia
from rig import paint, col
from rig2 import two_bone_ik

INK = col(30, 20, 24)
SKIN = col(250, 214, 178)
SKIN_SH = col(226, 178, 146)
HAIR = col(28, 22, 26)
HAIR_HI = col(70, 52, 58)
STREAK = col(178, 34, 46)
JACKET = col(112, 34, 38)
JACKET_SH = col(84, 24, 30)
SHIRT = col(34, 30, 34)
PANTS = col(32, 28, 32)
PANTS_HI = col(52, 46, 52)
SILVER = col(205, 210, 220)
WHITE = col(255, 255, 255)

def P(pts, close=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p

def smooth_path(pts, close=True, tension=0.5):
    """Catmull-Rom through points -> cubic path."""
    p = skia.Path()
    n = len(pts)
    p.moveTo(*pts[0])
    rng = range(n) if close else range(n - 1)
    for i in rng:
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        if not close:
            p0 = pts[max(i - 1, 0)]; p3 = pts[min(i + 2, n - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        p.cubicTo(*c1, *c2, *p2)
    if close:
        p.close()
    return p

def fill_ink(c, path, fill, w=7):
    c.drawPath(path, paint(INK, w))
    c.drawPath(path, paint(fill))

def ink(c, path, w=5, color=INK):
    c.drawPath(path, paint(color, w))

# ------------------------------------------------------------------ hair shapes (fixed seed)
def _hair_back():
    rng = np.random.default_rng(11)
    pts = []
    for i in range(22):
        a = math.radians(150 + i * (240 / 21))
        r = 152 + (14 if i % 2 == 0 else 2) + rng.uniform(-5, 6)
        if i in (0, 21):
            r = 128
        pts.append((math.cos(a) * r * 1.08, math.sin(a) * r * 0.98 - 10))
    pts += [(120, 60), (90, 20), (-90, 20), (-125, 60)]
    return smooth_path(pts, tension=0.9)

def _bangs():
    # a fringe of pointy locks over the forehead (left->right)
    locks = []
    xs = [-118, -80, -42, -4, 34, 72, 108]
    for i, x in enumerate(xs):
        tip_y = -74 + (i % 3) * 9
        tip_x = x + (14 if i < 3 else -12)
        locks.append([(x - 40, -128), (x + 38, -132), (tip_x + 14, tip_y - 16), (tip_x, tip_y), (tip_x - 14, tip_y - 14)])
    return locks

HAIR_BACK = _hair_back()
BANGS = _bangs()

class Teen:
    def __init__(self):
        self.st = {}

    # -------------------------------------------------------------- head
    def head(self, c, st):
        e = st
        # back hair mass
        c.save(); c.translate(0, -40)
        fill_ink(c, HAIR_BACK, HAIR, 8)
        c.restore()
        # ears
        for sx in (-1, 1):
            ear = skia.Rect(sx * 118 - 20, -40, sx * 118 + 20, 20)
            c.drawOval(ear.makeOutset(3, 3), paint(INK)); c.drawOval(ear, paint(SKIN))
            c.drawArc(skia.Rect(sx * 118 - 10, -28, sx * 118 + 10, 8), 90 + sx * 90 - 60, 120, False, paint(SKIN_SH, 4))
        # face: rounded top, soft pointed chin
        jaw = e.get("jaw", 0.0) * 18
        face = smooth_path([(-112, -60), (-110, 10), (-96, 70), (-60, 118 + jaw * 0.6), (-18, 142 + jaw),
                            (18, 142 + jaw), (60, 118 + jaw * 0.6), (96, 70), (110, 10), (112, -60), (60, -118), (-60, -118)])
        fill_ink(c, face, SKIN, 8)
        # neck shadow under chin is on body; cheek blush
        for sx in (-1, 1):
            c.drawOval(skia.Rect(sx * 66 - 22, 48, sx * 66 + 22, 64), paint(col(255, 150, 140), alpha=0.35 + 0.3 * e.get("blush", 0)))
        self.eyes(c, e)
        # nose tick
        ink(c, P([(4, 30), (-6, 46), (6, 50)], False), 4)
        self.mouth(c, e)
        cap = smooth_path([(-126, -30), (-120, -110), (-60, -150), (0, -158), (60, -150), (120, -110), (126, -30), (60, -92), (0, -104), (-60, -92)], tension=0.8)
        c.drawPath(cap, paint(HAIR))
        # bangs + red streak
        for i, lock in enumerate(BANGS):
            pth = smooth_path(lock, tension=0.8)
            fill_ink(c, pth, STREAK if i == 1 else HAIR, 6)
        # hair shine
        c.drawArc(skia.Rect(-60, -150, 70, -60), 200, 60, False, paint(HAIR_HI, 7))
        # a few loose strands on top (spring tuft)
        c.save(); c.translate(10, -150); c.rotate(e.get("tuft", 0))
        ink(c, smooth_path([(0, 0), (-10, -40), (30, -60), (36, -34)], close=False), 9, HAIR)
        c.restore()

    def eyes(self, c, e):
        kind = e.get("eye", "open")
        look_x, look_y = e.get("look_x", 0), e.get("look_y", 0)
        blink = e.get("blink", 0)
        for sx in (-1, 1):
            cx, cy = sx * 50, -4
            if kind == "happy":
                ink(c, smooth_path([(cx - 24, cy + 8), (cx, cy - 14), (cx + 24, cy + 8)], close=False), 8)
                continue
            op = (1 - blink)
            if kind == "narrow":
                op *= 0.55
            if op < 0.15:
                ink(c, smooth_path([(cx - 24, cy + 4), (cx, cy + 10), (cx + 24, cy + 4)], close=False), 7)
                continue
            rx, ry = 22, 30 * op
            if kind == "wide":
                rx, ry = 25, 34 * op
            eye = skia.Rect(cx - rx, cy - ry, cx + rx, cy + ry)
            c.drawOval(eye, paint(WHITE))
            c.save(); c.clipRRect(skia.RRect.MakeOval(eye), True)
            ir = 17 if kind != "wide" else 11
            ix, iy = cx + look_x * 7, cy + 4 + look_y * 8
            c.drawCircle(ix, iy, ir + 2, paint(col(60, 38, 40)))
            c.drawCircle(ix, iy, ir - 4, paint(INK))
            c.drawCircle(ix - 6, iy - 8, 5.5, paint(WHITE))
            c.drawCircle(ix + 5, iy + 6, 2.5, paint(WHITE))
            c.restore()
            # thick upper lash line
            lash = smooth_path([(cx - rx - 4, cy - ry * 0.2), (cx - rx * 0.4, cy - ry - 2), (cx + rx * 0.5, cy - ry - 2),
                                (cx + rx + 6, cy - ry * 0.4)], close=False)
            ink(c, lash, 8)
            c.drawLine(cx - rx * 0.5, cy + ry, cx + rx * 0.5, cy + ry, paint(INK, 2.5))
        # brows
        b = e.get("brow", "neutral")
        for sx in (-1, 1):
            cx, cy = sx * 50, -54
            if b == "up":
                pts = [(cx - 24, cy - 6), (cx, cy - 18), (cx + 24, cy - 8)]
            elif b == "angry":
                pts = [(cx - 24 * sx, cy - 12), (cx + 24 * sx * 0.2, cy - 4), (cx + 24 * sx, cy + 8)]
                pts = [(cx - 26 * -sx * -1, cy - 12), (cx, cy - 2), (cx - 26 * sx * -1, cy + 10)] if False else pts
                pts = [(cx + 26 * sx, cy - 12), (cx, cy - 4), (cx - 24 * sx, cy + 10)]
            elif b == "raise1":
                pts = [(cx - 24, cy - (14 if sx > 0 else 0)), (cx, cy - (24 if sx > 0 else 6)), (cx + 24, cy - (14 if sx > 0 else 0))]
            else:
                pts = [(cx - 24, cy), (cx, cy - 8), (cx + 24, cy - 2)]
            ink(c, smooth_path(pts, close=False), 9)

    def mouth(self, c, e):
        kind = e.get("mouth", "smile")
        m = e.get("talk", 0.0)
        cx, cy = 0, 86
        if kind == "talk" and m > 0.08:
            h = 8 + 34 * m
            w = 26 - 4 * m
            shape = smooth_path([(-w, 0), (-w * 0.6, h * 0.7), (0, h), (w * 0.6, h * 0.7), (w, 0), (0, -4)])
            c.save(); c.translate(cx, cy)
            fill_ink(c, shape, col(120, 36, 44), 5)
            c.save(); c.clipPath(shape, True)
            c.drawRect(skia.Rect(-w, -6, w, 6), paint(WHITE))            # top teeth
            c.drawOval(skia.Rect(-w * 0.6, h * 0.45, w * 0.6, h * 1.2), paint(col(230, 110, 120)))  # tongue
            c.restore(); c.restore()
        elif kind in ("laugh", "grin"):
            h = 46 if kind == "laugh" else 30
            shape = smooth_path([(-40, -4), (-28, h * 0.7), (0, h), (28, h * 0.7), (40, -4), (0, 0)])
            c.save(); c.translate(cx, cy - 4)
            fill_ink(c, shape, col(120, 36, 44), 5)
            c.save(); c.clipPath(shape, True)
            c.drawRect(skia.Rect(-40, -8, 40, 8), paint(WHITE))
            c.drawOval(skia.Rect(-22, h * 0.5, 22, h * 1.3), paint(col(230, 110, 120)))
            c.restore(); c.restore()
        elif kind == "o":
            c.drawOval(skia.Rect(-13, cy - 6, 13, cy + 22), paint(INK))
            c.drawOval(skia.Rect(-9, cy - 2, 9, cy + 18), paint(col(120, 36, 44)))
        elif kind == "flat":
            ink(c, smooth_path([(-18, cy + 4), (0, cy + 2), (18, cy + 4)], close=False), 6)
        elif kind == "smirk":
            ink(c, smooth_path([(-20, cy + 4), (4, cy + 8), (24, cy - 4)], close=False), 6)
        else:
            ink(c, smooth_path([(-24, cy), (0, cy + 12), (24, cy)], close=False), 6)

    # -------------------------------------------------------------- hands
    def hand(self, c, x, y, ang, kind, side):
        c.save(); c.translate(x, y); c.rotate(ang)
        palm = skia.Rect(-26, -6, 26, 44)
        if kind == "point":
            fing = skia.Rect(-7, 30, 9, 92)
            c.drawRoundRect(fing.makeOutset(4, 4), 9, 9, paint(INK)); c.drawRoundRect(fing, 8, 8, paint(SKIN))
        if kind == "one":
            fing = skia.Rect(-9, -60, 7, 4)
            c.drawRoundRect(fing.makeOutset(4, 4), 9, 9, paint(INK)); c.drawRoundRect(fing, 8, 8, paint(SKIN))
        c.drawRoundRect(palm.makeOutset(4, 4), 20, 20, paint(INK)); c.drawRoundRect(palm, 18, 18, paint(SKIN))
        if kind in ("open",):
            for i in range(4):
                fx = -20 + i * 13
                f = skia.Rect(fx - 6, 34, fx + 6, 66 - abs(i - 1.5) * 4)
                c.drawRoundRect(f.makeOutset(3.5, 3.5), 7, 7, paint(INK)); c.drawRoundRect(f, 6, 6, paint(SKIN))
        else:
            for i in range(3):
                ink(c, P([(-18 + i * 14, 28), (-18 + i * 14, 40)], False), 3)
        thumb = skia.Rect(side * 18 - 9, 0, side * 18 + 9, 30)
        c.save(); c.rotate(-side * 25)
        c.drawRoundRect(thumb.makeOutset(3.5, 3.5), 9, 9, paint(INK)); c.drawRoundRect(thumb, 8, 8, paint(SKIN))
        c.restore()
        c.restore()

    # -------------------------------------------------------------- body
    def draw(self, c, st):
        # shoes + wide trousers
        for sx in (-1, 1):
            shoe = smooth_path([(sx * 70 - 70, -6), (sx * 70 - 64, -52), (sx * 70 + 46, -56), (sx * 70 + 72, -26), (sx * 70 + 70, 0)])
            fill_ink(c, shoe, col(26, 22, 24), 7)
            c.drawLine(sx * 70 - 66, -8, sx * 70 + 70, -8, paint(col(70, 64, 66), 8))
            leg = P([(sx * 8, -560), (sx * 122, -560), (sx * 140, -44), (sx * 4, -44)])
            fill_ink(c, leg, PANTS, 7)
            c.drawLine(sx * 66, -520, sx * 74, -60, paint(PANTS_HI, 4))
        # torso (black shirt)
        sw = st.get("breath", 0) * 2
        torso = P([(-100 - sw, -850), (100 + sw, -850), (92, -560), (-92, -560)])
        fill_ink(c, torso, SHIRT, 7)
        for y in range(-800, -580, 55):
            c.drawCircle(0, y, 5, paint(col(80, 74, 80)))
        # belt
        c.drawRect(skia.Rect(-96, -585, 96, -548), paint(INK))
        c.drawRect(skia.Rect(-30, -590, 30, -543), paint(SILVER)); c.drawRect(skia.Rect(-30, -590, 30, -543), paint(INK, 5))
        c.drawRect(skia.Rect(-16, -578, 16, -555), paint(INK, 4))
        # jacket panels (open)
        for sx in (-1, 1):
            panel = P([(sx * 34, -856), (sx * 132 + sx * sw, -846), (sx * 142, -560), (sx * 128, -520), (sx * 40, -522), (sx * 22, -700)])
            fill_ink(c, panel, JACKET, 7)
            c.drawLine(sx * 132, -800, sx * 136, -560, paint(JACKET_SH, 10))
            pocket = skia.Rect(min(sx * 62, sx * 118), -760, max(sx * 62, sx * 118), -690)
            c.drawRect(pocket, paint(INK, 4))
            c.drawRect(skia.Rect(pocket.left(), -770, pocket.right(), -748), paint(JACKET_SH))
            c.drawRect(skia.Rect(pocket.left(), -770, pocket.right(), -748), paint(INK, 4))
            collar = P([(sx * 20, -870), (sx * 70, -880), (sx * 74, -830), (sx * 40, -790)])
            fill_ink(c, collar, JACKET, 6)
            sc = P([(sx * 6, -880), (sx * 30, -874), (sx * 26, -838)])
            fill_ink(c, sc, SHIRT, 5)
        # arms (IK to hand targets)
        for side, hk in ((-1, "L"), (1, "R")):
            shx, shy = side * 116, -830 + st.get("breath", 0) * 1.5
            tx, ty = st[f"hand{hk}"]
            kx, ky, wx, wy = two_bone_ik(shx, shy, tx, ty, 215, 200, side)
            c.drawLine(shx, shy, kx, ky, paint(INK, 62)); c.drawLine(shx, shy, kx, ky, paint(JACKET, 50))
            c.drawLine(kx, ky, wx, wy, paint(INK, 56)); c.drawLine(kx, ky, wx, wy, paint(JACKET, 44))
            # rolled cuff
            ang = math.degrees(math.atan2(wy - ky, wx - kx)) - 90
            c.save(); c.translate(wx, wy); c.rotate(ang)
            cuff = skia.Rect(-30, -26, 30, 0)
            c.drawRoundRect(cuff.makeOutset(3, 3), 8, 8, paint(INK)); c.drawRoundRect(cuff, 7, 7, paint(JACKET_SH))
            if side < 0:                                  # watch
                c.drawRect(skia.Rect(-26, 4, 26, 20), paint(SILVER)); c.drawRect(skia.Rect(-26, 4, 26, 20), paint(INK, 4))
            c.restore()
            self.hand(c, wx, wy + 0, ang, st.get(f"gest{hk}", "fist"), side)
        # neck + head
        neck = P([(-30, -930), (30, -930), (34, -852), (-34, -852)])
        fill_ink(c, neck, SKIN, 6)
        c.drawPath(P([(-30, -925), (30, -925), (30, -890), (0, -878), (-30, -890)]), paint(SKIN_SH))
        c.save(); c.translate(0, -905); c.rotate(st.get("head_rot", 0)); c.translate(0, -150)
        self.head(c, st)
        c.restore()
