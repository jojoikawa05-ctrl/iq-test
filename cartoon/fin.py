"""'Finn' - the IQuarium mascot: a chubby clever fish with round glasses, drawn fully in code (Skia).
Local coords: body centre at (0, 0), ~420 px long facing right (+x)."""
import math
import skia

def C(r, g, b, a=255):
    return skia.Color(r, g, b, a)

LINE = C(38, 30, 52)
BODY_A, BODY_B = C(255, 168, 64), C(255, 112, 54)      # top -> bottom gradient
BELLY = C(255, 226, 170)
FIN, FIN_D = C(255, 120, 70), C(232, 86, 52)
STRIPE = C(255, 250, 240)
IRIS, IRIS_D = C(40, 150, 190), C(18, 70, 110)
GLASS = C(46, 40, 66)
CHEEK = C(255, 110, 120, 90)
MOUTH_IN, TONGUE = C(120, 30, 50), C(250, 120, 130)

def P(w=0, color=LINE, alpha=1.0):
    p = skia.Paint(AntiAlias=True, Color=color)
    if w:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w)
        p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if alpha < 1:
        p.setAlphaf(alpha)
    return p

def path(pts, close=True, t=0.5):
    n = len(pts); p = skia.Path(); p.moveTo(*pts[0])
    rng = range(n) if close else range(n - 1)
    for i in rng:
        a, b, c, d = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        if not close:
            a = pts[max(i - 1, 0)]; d = pts[min(i + 2, n - 1)]
        p.cubicTo(b[0] + (c[0] - a[0]) * t / 3, b[1] + (c[1] - a[1]) * t / 3,
                  c[0] - (d[0] - b[0]) * t / 3, c[1] - (d[1] - b[1]) * t / 3, *c)
    if close:
        p.close()
    return p

def ink_fill(c, pth, fill_paint, w=7):
    c.drawPath(pth, fill_paint); c.drawPath(pth, P(w))

def body_path(sq=1.0):
    rx, ry = 190 / math.sqrt(sq), 150 * sq
    return path([(rx, 10), (rx * 0.8, -ry * 0.75), (rx * 0.15, -ry * 1.02), (-rx * 0.6, -ry * 0.82), (-rx, -ry * 0.1),
                 (-rx * 0.85, ry * 0.55), (-rx * 0.2, ry * 0.98), (rx * 0.55, ry * 0.82)], t=0.75)

class Finn:
    def draw(self, c, st, t):
        """st: wag, finR (deg, 0 rest, -120 raised), finL, sq, eyes(neutral|happy|wide|squint|sad), brow(-1..1),
        look(x,y), blink(0..1), mouth(smile|closed|A|E|O|laugh|frown|smirk), open(0..1), blush."""
        sq = st.get("sq", 1.0)
        wag = st.get("wag", 0.0)
        # ---- tail (behind)
        c.save(); c.translate(-175, 5); c.rotate(wag)
        tail = path([(10, 0), (-70, -95), (-120, -105), (-95, -20), (-100, 20), (-125, 100), (-75, 95)], t=0.6)
        ink_fill(c, tail, P(color=FIN))
        for k in (-40, 0, 40):
            c.drawPath(path([(-15, k * 0.2), (-85, k * 1.6)], close=False), P(4, FIN_D))
        c.restore()
        # ---- back pectoral fin (far side)
        self._fin(c, st.get("finL", 0) * 0.6 + 15, (-10, 70), far=True, t=t)
        # ---- dorsal fin
        c.save(); c.translate(-30, -140 * sq); c.rotate(wag * 0.25)
        dorsal = path([(-90, 20), (-60, -60), (10, -95), (70, -70), (90, 10)], t=0.6)
        ink_fill(c, dorsal, P(color=FIN))
        for k in (-40, 0, 40):
            c.drawPath(path([(k, 10), (k + 8, -55)], close=False), P(4, FIN_D))
        c.restore()
        # ---- body with gradient + belly + stripe
        bp = body_path(sq)
        sh = skia.GradientShader.MakeLinear([skia.Point(0, -160), skia.Point(0, 160)], [BODY_A, BODY_B])
        fp = skia.Paint(AntiAlias=True); fp.setShader(sh)
        c.drawPath(bp, fp)
        c.save(); c.clipPath(bp, True)
        c.drawOval(skia.Rect(-150, 40, 170, 230), P(color=BELLY))
        c.drawPath(path([(-70, -170), (-30, -170), (-10, 0), (-30, 170), (-70, 170), (-55, 0)], t=0.5), P(color=STRIPE))
        c.drawPath(path([(-70, -170), (-55, 0), (-70, 170)], close=False), P(5, LINE, 0.25))
        c.drawPath(path([(-30, -170), (-10, 0), (-30, 170)], close=False), P(5, LINE, 0.25))
        c.drawOval(skia.Rect(20, -125, 120, -80), P(color=C(255, 255, 255), alpha=0.35))   # shine
        c.restore()
        c.drawPath(bp, P(7))
        # ---- face
        self._face(c, st, t)
        # ---- near pectoral fin (gestures)
        self._fin(c, st.get("finR", 0), (30, 60), far=False, t=t)

    def _fin(self, c, ang, at, far, t):
        c.save(); c.translate(*at); c.rotate(ang + 6 * math.sin(t * 5 + (1 if far else 0)))
        fin = path([(0, -10), (-20, 40), (-75, 80), (-95, 55), (-60, 10)], t=0.6)
        ink_fill(c, fin, P(color=FIN_D if far else FIN), 6)
        if not far:
            for k in (20, 40):
                c.drawPath(path([(-15, k * 0.3), (-70, k + 25)], close=False), P(3.5, FIN_D))
        c.restore()

    def _face(self, c, st, t):
        eyes = st.get("eyes", "neutral"); blink = st.get("blink", 0.0)
        lx, ly = st.get("look", (0, 0)); brow = st.get("brow", 0.0)
        for i, (ex, ey, r) in enumerate(((48, -42, 44), (126, -38, 36))):
            if eyes == "happy":
                c.drawPath(path([(ex - r * 0.8, ey + 8), (ex, ey - r * 0.6), (ex + r * 0.8, ey + 8)], close=False), P(8))
            else:
                ry = r * (1.12 if eyes == "wide" else 1.0) * (0.55 if eyes == "squint" else 1.0)
                eye = skia.Rect(ex - r, ey - ry, ex + r, ey + ry)
                c.drawOval(eye, P(color=C(255, 255, 255)))
                c.save(); c.clipRRect(skia.RRect.MakeOval(eye), True)
                ir = r * (0.42 if eyes == "wide" else 0.62)
                ix, iy = ex + 8 + lx * r * 0.3, ey + 4 + ly * r * 0.3
                c.drawCircle(ix, iy, ir, P(color=IRIS)); c.drawCircle(ix, iy + ir * 0.25, ir * 0.7, P(color=IRIS_D))
                c.drawCircle(ix, iy, ir * 0.5, P(color=C(16, 14, 26)))
                c.drawCircle(ix - ir * 0.35, iy - ir * 0.4, ir * 0.3, P(color=C(255, 255, 255)))
                c.drawCircle(ix + ir * 0.35, iy + ir * 0.35, ir * 0.13, P(color=C(255, 255, 255)))
                lid = blink
                if eyes == "sad":
                    lid = max(lid, 0.25)
                if lid > 0.02:
                    c.drawRect(skia.Rect(ex - r - 2, ey - ry - 2, ex + r + 2, ey - ry + 2 * ry * lid), P(color=BODY_A))
                    c.drawLine(ex - r, ey - ry + 2 * ry * lid, ex + r, ey - ry + 2 * ry * lid, P(6))
                c.restore()
                c.drawOval(eye, P(5))
            # brows
            by = ey - r - 22 - 10 * max(0, brow)
            tilt = -14 * min(0, brow) if i == 0 else 14 * min(0, brow)
            c.drawPath(path([(ex - r * 0.7, by + tilt * -0.5 if i == 0 else by - tilt * 0.5), (ex, by - 6),
                             (ex + r * 0.7, by - tilt * 0.5 if i == 0 else by + tilt * 0.5)], close=False), P(9))
        # glasses
        for ex, ey, r in ((48, -42, 44), (126, -38, 36)):
            c.drawCircle(ex, ey, r + 12, P(7, GLASS))
            c.drawArc(skia.Rect(ex - r - 4, ey - r - 4, ex + r + 4, ey + r + 4), 200, 50, False, P(5, C(255, 255, 255, 140)))
        c.drawPath(path([(94, -50), (100, -58), (106, -50)], close=False), P(7, GLASS))
        c.drawLine(-6, -46, -40, -60, P(7, GLASS))
        # cheek
        c.drawOval(skia.Rect(18, 22, 70, 46), P(color=CHEEK, alpha=0.6 + 0.4 * st.get("blush", 0)))
        # mouth
        m = st.get("mouth", "smile"); o = st.get("open", 0.0)
        mx, my = 108, 56
        def opened(w, h, teeth=True):
            pth = path([(mx - w, my), (mx - w * 0.6, my + h), (mx + w * 0.6, my + h), (mx + w, my), (mx, my - 4)], t=0.65)
            c.drawPath(pth, P(color=MOUTH_IN)); c.save(); c.clipPath(pth, True)
            if teeth:
                c.drawRect(skia.Rect(mx - w, my - 6, mx + w, my + 6), P(color=C(255, 255, 255)))
            c.drawOval(skia.Rect(mx - w * 0.6, my + h * 0.5, mx + w * 0.6, my + h * 1.3), P(color=TONGUE)); c.restore()
            c.drawPath(pth, P(6))
        if m in ("A", "E", "O") and o > 0.05:
            if m == "O":
                opened(12 + 6 * o, 10 + 24 * o, teeth=False)
            elif m == "E":
                opened(28, 8 + 14 * o)
            else:
                opened(22, 8 + 30 * o)
        elif m == "laugh":
            opened(32, 40)
        elif m == "frown":
            c.drawPath(path([(mx - 22, my + 12), (mx, my + 2), (mx + 22, my + 12)], close=False), P(7))
        elif m == "smirk":
            c.drawPath(path([(mx - 22, my + 4), (mx + 4, my + 10), (mx + 26, my - 6)], close=False), P(7))
        elif m == "closed":
            c.drawPath(path([(mx - 20, my + 4), (mx, my + 8), (mx + 20, my + 4)], close=False), P(7))
        else:
            c.drawPath(path([(mx - 26, my), (mx, my + 18), (mx + 26, my)], close=False), P(7))
