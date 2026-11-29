"""Variant B v2: the hero redrawn in code with cel shading, tapered limbs, real hands,
wavy side-swept hair (spring locks), visemes and secondary motion.
Local units: feet at y=0, top of hair ~ -1180."""
import math
import numpy as np
import skia
from rig import paint, col
from rig2 import two_bone_ik
from teen import smooth_path, P, INK

SKIN = col(252, 218, 186); SKIN_SH = col(233, 178, 150); SKIN_HI = col(255, 236, 214)
HAIR = col(30, 22, 28); HAIR_SH = col(16, 12, 16); HAIR_HI = col(86, 62, 72)
STREAK = col(186, 36, 48); STREAK_SH = col(130, 22, 34)
JACKET = col(118, 38, 42); JACKET_SH = col(86, 26, 32); JACKET_HI = col(146, 56, 58)
SHIRT = col(36, 32, 38); SHIRT_HI = col(58, 52, 60)
PANTS = col(30, 27, 32); PANTS_SH = col(18, 16, 20); PANTS_HI = col(56, 50, 58)
SILVER = col(214, 220, 228); WHITE = col(255, 255, 255)
IRIS = col(66, 40, 40); IRIS_HI = col(120, 76, 70)
MOUTH_IN = col(112, 34, 44); TONGUE = col(232, 116, 124)

def fill(c, path, color, line=6):
    if line:
        c.drawPath(path, paint(INK, line))
    c.drawPath(path, paint(color))

def stroke(c, path, w=5, color=INK):
    c.drawPath(path, paint(color, w))

def lerp(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)

def taper(p0, p1, w0, w1, bulge=0.0):
    """Quad-ish limb from p0 to p1 with widths w0/w1 and a slight muscle bulge."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    m = lerp(p0, p1, 0.45)
    wm = (w0 + w1) / 2 * (1 + bulge)
    pts = [(p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2), (m[0] + nx * wm / 2, m[1] + ny * wm / 2),
           (p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2), (p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2),
           (m[0] - nx * wm / 2, m[1] - ny * wm / 2), (p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2)]
    return smooth_path(pts, tension=0.6)

def lock_path(root, tip, width, curl):
    """A teardrop hair lock from root to tip, bent sideways by `curl`."""
    dx, dy = tip[0] - root[0], tip[1] - root[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    m1 = lerp(root, tip, 0.35); m2 = lerp(root, tip, 0.7)
    c1 = (m1[0] + nx * (width / 2 + curl * 0.6), m1[1] + ny * (width / 2 + curl * 0.6))
    c2 = (m2[0] + nx * (width * 0.25 + curl), m2[1] + ny * (width * 0.25 + curl))
    c3 = (m2[0] - nx * (width * 0.2 - curl), m2[1] - ny * (width * 0.2 - curl))
    c4 = (m1[0] - nx * (width / 2 - curl * 0.4), m1[1] - ny * (width / 2 - curl * 0.4))
    tip2 = (tip[0] + nx * curl * 0.8, tip[1] + ny * curl * 0.8)
    tA = (tip2[0] + nx * width * 0.12, tip2[1] + ny * width * 0.12)
    tB = (tip2[0] - nx * width * 0.08, tip2[1] - ny * width * 0.08)
    return smooth_path([(root[0] + nx * width / 2, root[1] + ny * width / 2), c1, c2, tA, tB, c3, c4,
                        (root[0] - nx * width / 2, root[1] - ny * width / 2)], tension=0.7)

# hair layout in head space (head centre 0,0; face spans x -110..110, y -120..140)
BACK_LOCKS = [((-60, -120), (-150, 40), 90, -30), ((0, -140), (-130, -40), 100, -25), ((60, -130), (150, 30), 90, 30),
              ((20, -150), (140, -60), 100, 28), ((-90, -60), (-140, 90), 70, -20), ((90, -60), (140, 90), 70, 20),
              ((-30, -150), (-110, -170), 90, -30), ((40, -155), (120, -150), 90, 30), ((-70, -130), (-140, -120), 70, -25)]
FRINGE = [((-90, -120), (-100, -20), 56, -18), ((-40, -150), (-92, -46), 56, -34), ((-5, -140), (-30, -52), 62, -24),
          ((40, -138), (14, -56), 60, -22), ((80, -125), (64, -36), 56, -16), ((110, -100), (112, -10), 46, 10)]
STREAK_I = 1

class Teen2:
    def __init__(self):
        pass

    # ------------------------------------------------------------ head
    def head(self, c, st):
        sway = st.get("hair", 0.0)
        # back hair locks (behind face)
        for i, (r, tp, w, cu) in enumerate(BACK_LOCKS):
            tip = (tp[0] + sway * (0.6 + 0.1 * (i % 3)), tp[1])
            fill(c, lock_path(r, tip, w, cu), HAIR, 7)
        crown = smooth_path([(-132, 0), (-130, -110), (-80, -172), (-20, -192), (40, -190), (96, -166), (132, -110), (134, 0)], tension=0.8)
        fill(c, crown, HAIR, 7)
        # ears
        for sx in (-1, 1):
            ear = skia.Rect(sx * 112 - 22, -28, sx * 112 + 22, 34)
            c.drawOval(ear.makeOutset(3, 3), paint(INK)); c.drawOval(ear, paint(SKIN))
            c.drawArc(skia.Rect(sx * 112 - 10, -14, sx * 112 + 10, 20), 90 - sx * 90 - 50, 100, False, paint(SKIN_SH, 4))
        jaw = st.get("jaw", 0.0) * 14
        face = smooth_path([(-110, -70), (-108, 10), (-94, 72), (-58, 116 + jaw * 0.5), (-16, 140 + jaw),
                            (16, 140 + jaw), (58, 116 + jaw * 0.5), (94, 72), (108, 10), (110, -70), (60, -120), (-60, -120)], tension=0.7)
        fill(c, face, SKIN, 7)
        # cel shade: right side of face + shadow under fringe
        c.save(); c.clipPath(face, True)
        c.drawPath(smooth_path([(60, -130), (130, -130), (130, 160), (20, 160), (70, 90), (92, 20)], tension=0.5), paint(SKIN_SH))
        c.drawPath(smooth_path([(-130, -130), (130, -130), (130, -40), (60, -30), (0, -46), (-70, -28), (-130, -40)], tension=0.6), paint(SKIN_SH))
        c.drawOval(skia.Rect(-80, 40, -40, 58), paint(col(255, 150, 150), alpha=0.35 + 0.3 * st.get("blush", 0)))
        c.drawOval(skia.Rect(40, 40, 80, 58), paint(col(255, 150, 150), alpha=0.35 + 0.3 * st.get("blush", 0)))
        c.restore()
        self.eyes(c, st)
        stroke(c, P([(6, 32), (-2, 48), (8, 50)], False), 4)
        self.mouth(c, st)
        # fringe locks over the forehead (spring sway)
        for i, (r, tp, w, cu) in enumerate(FRINGE):
            tip = (tp[0] + sway * (1.0 + 0.15 * i), tp[1])
            color = STREAK if i == STREAK_I else HAIR
            pth = lock_path(r, tip, w, cu)
            fill(c, pth, color, 6)
            if i == STREAK_I:
                c.save(); c.clipPath(pth, True)
                c.drawPath(lock_path((r[0] + 12, r[1] + 6), (tip[0] + 14, tip[1] - 6), w * 0.35, cu), paint(STREAK_SH))
                c.restore()
        # hair shine + flyaway strands
        stroke(c, smooth_path([(-70, -150), (-20, -168), (40, -160)], close=False), 8, HAIR_HI)
        c.save(); c.translate(14, -186); c.rotate(st.get("tuft", 0))
        stroke(c, smooth_path([(0, 0), (8, -22), (26, -28)], close=False), 8, HAIR)
        c.restore()

    def eyes(self, c, st):
        kind = st.get("eye", "open")
        lx, ly = st.get("look_x", 0), st.get("look_y", 0)
        blink = st.get("blink", 0)
        for sx in (-1, 1):
            cx, cy = sx * 46, 4
            if kind == "happy":
                stroke(c, smooth_path([(cx - 26, cy + 8), (cx, cy - 16), (cx + 26, cy + 8)], close=False), 9)
                continue
            op = 1 - blink
            if kind == "narrow":
                op *= 0.6
            if op < 0.18:
                stroke(c, smooth_path([(cx - 26, cy + 2), (cx, cy + 10), (cx + 26, cy + 2)], close=False), 8)
                continue
            rx, ry = 24, 32 * op
            if kind == "wide":
                rx, ry = 27, 36 * op
            eye = smooth_path([(cx - rx, cy), (cx - rx * 0.6, cy - ry), (cx + rx * 0.7, cy - ry), (cx + rx, cy - ry * 0.1),
                               (cx + rx * 0.6, cy + ry * 0.9), (cx - rx * 0.5, cy + ry * 0.9)], tension=0.7)
            c.drawPath(eye, paint(WHITE))
            c.save(); c.clipPath(eye, True)
            ir = 19 if kind != "wide" else 12
            ix, iy = cx + lx * 8, cy + 3 + ly * 9
            c.drawOval(skia.Rect(ix - ir, iy - ir * 1.2, ix + ir, iy + ir * 1.2), paint(IRIS))
            c.drawOval(skia.Rect(ix - ir * 0.8, iy, ix + ir * 0.8, iy + ir * 1.1), paint(IRIS_HI))
            c.drawOval(skia.Rect(ix - ir * 0.55, iy - ir * 0.7, ix + ir * 0.55, iy + ir * 0.6), paint(INK))
            c.drawCircle(ix - ir * 0.35, iy - ir * 0.5, ir * 0.32, paint(WHITE))
            c.drawCircle(ix + ir * 0.35, iy + ir * 0.45, ir * 0.14, paint(WHITE))
            c.drawRect(skia.Rect(cx - 40, cy - ry - 10, cx + 40, cy - ry * 0.55), paint(col(220, 200, 210), alpha=0.5))
            c.restore()
            lash = smooth_path([(cx - rx - 5, cy + 2), (cx - rx * 0.5, cy - ry - 3), (cx + rx * 0.6, cy - ry - 3),
                                (cx + rx + 4, cy - ry * 0.3), (cx + rx + 10, cy - ry * 0.55)], close=False)
            stroke(c, lash, 9)
            stroke(c, smooth_path([(cx - rx * 0.4, cy + ry * 0.92), (cx + rx * 0.4, cy + ry * 0.92)], close=False), 3)
        b = st.get("brow", "neutral")
        for sx in (-1, 1):
            cx, cy = sx * 46, -48
            if b == "up":
                pts = [(cx - 24, cy - 8), (cx, cy - 20), (cx + 24, cy - 10)]
            elif b == "angry":
                pts = [(cx + 26 * sx, cy - 14), (cx, cy - 6), (cx - 24 * sx, cy + 8)]
            elif b == "raise1":
                d = 14 if sx > 0 else 0
                pts = [(cx - 24, cy - d), (cx, cy - 10 - d), (cx + 24, cy - 2 - d)]
            elif b == "worried":
                pts = [(cx - 26 * sx, cy - 14), (cx, cy - 8), (cx + 24 * sx, cy + 2)]
            else:
                pts = [(cx - 24, cy), (cx, cy - 9), (cx + 24, cy - 3)]
            stroke(c, smooth_path(pts, close=False), 10)

    def mouth(self, c, st):
        kind = st.get("mouth", "smile")
        m = st.get("talk", 0.0)
        vis = st.get("viseme", "A")
        cy = 92
        def open_mouth(w, h, teeth=True, tongue=True):
            shape = smooth_path([(-w, 0), (-w * 0.7, h * 0.75), (0, h), (w * 0.7, h * 0.75), (w, 0), (0, -3)], tension=0.7)
            c.save(); c.translate(0, cy)
            fill(c, shape, MOUTH_IN, 5)
            c.save(); c.clipPath(shape, True)
            if teeth:
                c.drawRect(skia.Rect(-w, -6, w, min(9, h * 0.35)), paint(WHITE))
            if tongue:
                c.drawOval(skia.Rect(-w * 0.6, h * 0.5, w * 0.6, h * 1.25), paint(TONGUE))
            c.restore(); c.restore()
        if kind == "talk" and m > 0.06:
            if vis == "O":
                open_mouth(12 + 8 * m, 10 + 26 * m, teeth=False)
            elif vis == "E":
                open_mouth(30, 8 + 14 * m, tongue=False)
            else:
                open_mouth(22 + 4 * m, 8 + 32 * m)
        elif kind == "laugh":
            open_mouth(40, 48)
        elif kind == "grin":
            open_mouth(36, 20, tongue=False)
        elif kind == "o":
            open_mouth(12, 26, teeth=False)
        elif kind == "flat":
            stroke(c, smooth_path([(-18, cy + 6), (0, cy + 3), (18, cy + 6)], close=False), 6)
        elif kind == "smirk":
            stroke(c, smooth_path([(-20, cy + 6), (6, cy + 10), (26, cy - 4)], close=False), 6)
        else:
            stroke(c, smooth_path([(-24, cy), (0, cy + 13), (24, cy)], close=False), 6)

    # ------------------------------------------------------------ hands
    def hand(self, c, x, y, ang, kind, side):
        """Hand at wrist (x, y); local +y points out of the forearm."""
        c.save(); c.translate(x, y); c.rotate(ang); c.scale(side, 1)
        palm = smooth_path([(-22, 0), (24, 0), (28, 30), (20, 52), (-18, 54), (-26, 28)], tension=0.6)
        def finger(x0, y0, length, a, w=13, bent=False):
            c.save(); c.translate(x0, y0); c.rotate(a)
            if bent:
                pth = smooth_path([(-w / 2, 0), (w / 2, 0), (w / 2 + 2, length * 0.5), (-4, length * 0.55 + 6), (-w / 2, length * 0.4)], tension=0.6)
            else:
                pth = smooth_path([(-w / 2, 0), (w / 2, 0), (w / 2 - 1, length), (0, length + w / 2), (-w / 2 + 1, length)], tension=0.6)
            fill(c, pth, SKIN, 5)
            if not bent:
                stroke(c, P([(-w / 2 + 2, length * 0.55), (w / 2 - 2, length * 0.55)], False), 2.5, SKIN_SH)
            c.restore()
        if kind == "open":
            for i, (fx, L, a) in enumerate(((-16, 40, 8), (-4, 46, 2), (9, 44, -4), (21, 36, -10))):
                finger(fx, 46, L, a)
        elif kind == "point":
            finger(14, 44, 50, -6)
            for fx in (-16, -4, 6):
                finger(fx, 44, 26, 0, bent=True)
        elif kind == "one":
            finger(8, 6, 52, 180)          # index up (towards the wrist side flipped below)
        else:  # fist
            for fx in (-16, -4, 8, 20):
                finger(fx, 44, 24, 0, w=14, bent=True)
        fill(c, palm, SKIN, 5)
        c.save(); c.clipPath(palm, True)
        c.drawRect(skia.Rect(8, -10, 40, 70), paint(SKIN_SH))
        c.restore()
        # thumb
        c.save(); c.translate(-20, 18); c.rotate(40 if kind != "open" else 60)
        fill(c, smooth_path([(-7, 0), (7, 0), (6, 30), (0, 36), (-6, 30)], tension=0.6), SKIN, 5)
        c.restore()
        c.restore()

    # ------------------------------------------------------------ body
    def draw(self, c, st):
        hip_tilt = st.get("hip_tilt", 0.0)
        # legs: wide trousers + chunky boots
        for sx in (-1, 1):
            shoe = smooth_path([(sx * 72 - 72, -2), (sx * 72 - 66, -50), (sx * 72 + 40, -58), (sx * 72 + 76, -30), (sx * 72 + 74, -2)], tension=0.6)
            fill(c, shoe, col(26, 22, 26), 7)
            c.drawPath(smooth_path([(sx * 72 - 60, -46), (sx * 72 + 36, -52), (sx * 72 + 30, -40), (sx * 72 - 56, -36)]), paint(col(64, 58, 64)))
            c.drawLine(sx * 72 - 70, -10, sx * 72 + 72, -10, paint(col(80, 74, 80), 7))
            top = -560 + hip_tilt * sx * 10
            leg = smooth_path([(sx * 6, top), (sx * 124, top), (sx * 140, -150), (sx * 146, -42), (sx * 4, -42), (sx * 2, -300)], tension=0.25)
            fill(c, leg, PANTS, 7)
            c.save(); c.clipPath(leg, True)
            c.drawRect(skia.Rect(min(sx * 4, sx * 50), top, max(sx * 4, sx * 50), 0), paint(PANTS_SH))
            c.restore()
            stroke(c, smooth_path([(sx * 70, top + 40), (sx * 78, -300), (sx * 82, -70)], close=False), 4, PANTS_HI)
            for k in range(3):
                stroke(c, smooth_path([(sx * 40, -100 - k * 22), (sx * 70, -90 - k * 22), (sx * 110, -104 - k * 22)], close=False), 3, PANTS_HI)
        # torso
        br = st.get("breath", 0) * 2.5
        tw = st.get("twist", 0.0) * 10
        c.save(); c.rotate(st.get("torso", 0));
        torso = smooth_path([(-96 - br + tw, -852), (96 + br + tw, -852), (90, -700), (86, -560), (-86, -560), (-90, -700)], tension=0.3)
        fill(c, torso, SHIRT, 7)
        for y in range(-800, -590, 52):
            c.drawCircle(tw * 0.5, y, 5, paint(col(84, 78, 86)))
        stroke(c, P([(tw * 0.5 - 4, -846), (tw * 0.5 - 2, -570)], False), 3, SHIRT_HI)
        c.drawRect(skia.Rect(-92, -588, 92, -550), paint(INK))
        buckle = skia.Rect(-28, -594, 28, -545)
        c.drawRoundRect(buckle, 5, 5, paint(SILVER)); c.drawRoundRect(buckle, 5, 5, paint(INK, 5))
        c.drawRect(skia.Rect(-14, -580, 14, -560), paint(INK, 4))
        # open jacket panels with hem sway
        hem = st.get("hem", 0.0)
        for sx in (-1, 1):
            panel = smooth_path([(sx * 30 + tw, -858), (sx * 134 + sx * br + tw, -846), (sx * 146, -700), (sx * 150 + hem, -540),
                                 (sx * 120 + hem, -515), (sx * 40 + hem * 0.6, -520), (sx * 26, -700)], tension=0.35)
            fill(c, panel, JACKET, 7)
            c.save(); c.clipPath(panel, True)
            c.drawRect(skia.Rect(min(sx * 100, sx * 160), -900, max(sx * 100, sx * 160), -500), paint(JACKET_SH))
            stroke(c, smooth_path([(sx * 40, -840), (sx * 50, -700), (sx * 44, -540)], close=False), 5, JACKET_HI)
            c.restore()
            px0, px1 = sorted((sx * 60, sx * 116))
            pocket = skia.Rect(px0, -762, px1, -694)
            c.drawRoundRect(pocket, 6, 6, paint(INK, 4))
            flap = skia.Rect(px0 - 2, -772, px1 + 2, -748)
            c.drawRoundRect(flap, 5, 5, paint(JACKET_SH)); c.drawRoundRect(flap, 5, 5, paint(INK, 4))
            c.drawCircle((px0 + px1) / 2, -756, 4, paint(INK))
            collar = smooth_path([(sx * 16 + tw, -874), (sx * 72 + tw, -884), (sx * 80, -828), (sx * 38, -786)], tension=0.4)
            fill(c, collar, JACKET, 6)
            fill(c, P([(sx * 4 + tw, -884), (sx * 30 + tw, -878), (sx * 24, -840)]), SHIRT, 5)
        c.restore()
        # arms (IK) with tapered sleeves
        for side, hk in ((-1, "L"), (1, "R")):
            shx, shy = side * 112 + tw, -826 + br * 0.6
            tx, ty = st[f"hand{hk}"]
            kx, ky, wx, wy = two_bone_ik(shx, shy, tx, ty, 178, 162, side)
            fill(c, taper((shx, shy), (kx, ky), 62, 50, 0.08), JACKET, 7)
            c.save(); c.clipPath(taper((shx, shy), (kx, ky), 62, 50, 0.08), True)
            c.drawPath(taper((shx + side * 18, shy), (kx + side * 14, ky), 30, 22), paint(JACKET_SH)); c.restore()
            fill(c, taper((kx, ky), (wx, wy), 52, 42, 0.05), JACKET, 7)
            c.drawCircle(kx, ky, 23, paint(JACKET))
            stroke(c, smooth_path([(kx - 14, ky - 8), (kx, ky + 4), (kx + 14, ky - 6)], close=False), 3, JACKET_SH)
            ang = math.degrees(math.atan2(wy - ky, wx - kx)) - 90
            c.save(); c.translate(wx, wy); c.rotate(ang)
            cuff = skia.Rect(-30, -30, 30, 2)
            c.drawRoundRect(cuff.makeOutset(3, 3), 10, 10, paint(INK)); c.drawRoundRect(cuff, 9, 9, paint(JACKET_HI))
            stroke(c, P([(-26, -14), (26, -14)], False), 3, JACKET_SH)
            if side < 0:
                c.drawRoundRect(skia.Rect(-24, 2, 24, 18), 4, 4, paint(SILVER)); c.drawRoundRect(skia.Rect(-24, 2, 24, 18), 4, 4, paint(INK, 4))
            c.restore()
            g = st.get(f"gest{hk}", "relaxed")
            if g == "one":
                self.hand(c, wx, wy, ang, "point", side)
            else:
                self.hand(c, wx, wy + 0, ang, {"relaxed": "open"}.get(g, g), side)
        # neck + head
        neck = smooth_path([(-30, -936), (30, -936), (34, -856), (-34, -856)], tension=0.2)
        fill(c, neck, SKIN, 6)
        c.drawPath(smooth_path([(-30, -930), (30, -930), (30, -892), (0, -878), (-30, -892)]), paint(SKIN_SH))
        c.save(); c.translate(tw * 0.6, -930); c.rotate(st.get("head_rot", 0)); c.translate(0, -138)
        self.head(c, st)
        c.restore()
