"""Professor Octo - IQuarium mascot. Code-drawn (Skia), fully animatable.
Local coords: head centre (0,-120); tentacles hang from y~40. ~600 px tall."""
import math
import skia
from fin import P, path, C

LINE = C(36, 22, 52)
SKIN_A, SKIN_B = C(190, 126, 245), C(122, 66, 196)
TENT_A, TENT_B = C(168, 104, 232), C(132, 74, 204)
SUCKER = C(250, 196, 230)
SPOT = C(214, 168, 252)
GOLD = C(255, 204, 64)
TIE, TIE_D = C(235, 60, 84), C(196, 36, 60)
LID = C(176, 112, 238)

def grad(y0, y1, a, b):
    return skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [a, b])

def tentacle_pts(base, ang, length, curl, t, phase, wave=1.0, n=18):
    """free tentacle: starts at base heading `ang` (deg, 0 = down), curls toward the tip."""
    pts = [base]; x, y = base; a = math.radians(ang); seg = length / n
    for i in range(1, n + 1):
        k = i / n
        a += math.radians(curl * k * k * 0.9 + wave * 9 * math.sin(t * 2.2 - i * 0.45 + phase) * k)
        x += math.sin(a) * seg; y += math.cos(a) * seg
        pts.append((x, y))
    return pts

def tentacle_to(base, tip, bend, hook, n=18):
    """gesture tentacle: quadratic curve base -> tip bowed by `bend`, last part hooks by `hook` deg."""
    mx, my = (base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2
    dx, dy = tip[0] - base[0], tip[1] - base[1]; L = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / L * bend, my + dx / L * bend
    pts = [((1 - k) ** 2 * base[0] + 2 * (1 - k) * k * cx + k * k * tip[0],
            (1 - k) ** 2 * base[1] + 2 * (1 - k) * k * cy + k * k * tip[1]) for k in [i / n for i in range(n + 1)]]
    if hook:
        x, y = pts[-1]; px, py = pts[-2]; a = math.atan2(x - px, y - py)
        for i in range(4):
            a += math.radians(hook / 4); x += math.sin(a) * 12; y += math.cos(a) * 12; pts.append((x, y))
    return pts

def draw_tentacle(c, pts, w0=40, w1=7, front=True, color=None):
    n = len(pts); L, R = [], []
    for i, (x, y) in enumerate(pts):
        ax, ay = pts[min(i + 1, n - 1)]; bx, by = pts[max(i - 1, 0)]
        dx, dy = ax - bx, ay - by; d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d; w = (w0 + (w1 - w0) * (i / (n - 1)) ** 0.8) / 2
        L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    p = skia.Path(); p.moveTo(*L[0])
    for q in L[1:]:
        p.lineTo(*q)
    ex, ey = pts[-1]; p.lineTo(ex, ey)
    for q in reversed(R):
        p.lineTo(*q)
    p.close()
    fp = P(color=color or (TENT_A if front else TENT_B)); c.drawPath(p, fp)
    c.drawPath(p, P(6, LINE))
    if front:                                   # suckers along one side
        for i in range(2, n - 2, 2):
            x, y = R[i]; w = (w0 + (w1 - w0) * (i / (n - 1)) ** 0.8) / 2
            px, py = pts[i]
            sx, sy = px + (x - px) * 0.55, py + (y - py) * 0.55
            r = max(2.5, w * 0.32)
            c.drawCircle(sx, sy, r, P(color=SUCKER)); c.drawCircle(sx, sy, r, P(2.5, LINE))

class Octo:
    BASES = [(-78, 38), (-56, 46), (-30, 52), (-8, 54), (12, 54), (34, 52), (58, 46), (80, 38)]
    REST_ANG = [-62, -38, -18, -5, 6, 20, 40, 64]

    def draw(self, c, st, t):
        """st: mood (neutral|smug|wink|shock|laugh|think|sad), look (x,y), blink (0..1), mouth (smile|closed|A|E|O|laugh|frown|smirk),
        open, tilt, sq, gest dict {idx: (tipx, tipy, bend, hook)} for gesturing tentacles, splay (0..1)."""
        mood = st.get("mood", "neutral"); sq = st.get("sq", 1.0); splay = st.get("splay", 0.0)
        gest = st.get("gest", {})
        # back tentacles (odd indices darker, behind)
        order = [1, 6, 3, 4, 0, 7, 2, 5]
        drawn_front = []
        for k in order:
            front = k in (0, 2, 5, 7)
            if front:
                drawn_front.append(k); continue
            self._tent(c, k, gest, t, splay, front=False)
        # head
        c.save(); c.translate(0, 40); c.rotate(st.get("tilt", 0)); c.scale(1 / math.sqrt(sq), sq); c.translate(0, -40)
        self._head(c, st, mood, t)
        c.restore()
        for k in drawn_front:
            self._tent(c, k, gest, t, splay, front=True)

    def _tent(self, c, k, gest, t, splay, front):
        base = self.BASES[k]
        if k in gest:
            tx, ty, bend, hook = gest[k]
            pts = tentacle_to(base, (tx, ty), bend, hook)
        else:
            ang = self.REST_ANG[k] * (1 + 0.8 * splay)
            curl = (70 if k < 4 else -70) * (1 - 0.5 * splay)
            pts = tentacle_pts(base, ang, 250 - abs(k - 3.5) * 14, curl, t, k * 0.9)
        draw_tentacle(c, pts, front=front)

    def _head(self, c, st, mood, t):
        head = path([(0, -330), (110, -300), (160, -190), (150, -60), (105, 30), (0, 52), (-105, 30), (-150, -60), (-160, -190), (-110, -300)], t=0.8)
        fp = P(color=SKIN_A); fp.setShader(grad(-330, 50, SKIN_A, SKIN_B)); c.drawPath(head, fp)
        c.save(); c.clipPath(head, True)
        for x, y, r in ((-80, -255, 18), (60, -290, 12), (-125, -150, 11), (115, -200, 15), (-40, -310, 9), (130, -110, 9)):
            c.drawCircle(x, y, r, P(color=SPOT))
        c.drawOval(skia.Rect(-90, -320, 10, -265), P(color=C(255, 255, 255), alpha=0.25))
        c.restore()
        c.drawPath(head, P(7, LINE))
        # cheeks
        for x in (-95, 95):
            c.drawOval(skia.Rect(x - 24, -50, x + 24, -32), P(color=C(255, 120, 170), alpha=0.45 + 0.4 * st.get("blush", 0)))
        lx, ly = st.get("look", (0, 0)); blink = st.get("blink", 0.0)
        for i, (ex, ey, r) in enumerate(((-58, -120, 46), (58, -120, 46))):
            closed = mood in ("laugh",) or (mood == "wink" and i == 1)
            if closed:
                c.drawPath(path([(ex - r * 0.8, ey + 8), (ex, ey - r * 0.6), (ex + r * 0.8, ey + 8)], close=False), P(9, LINE))
                continue
            ry = r * (1.15 if mood == "shock" else 1.0)
            e = skia.Rect(ex - r, ey - ry, ex + r, ey + ry)
            c.drawOval(e, P(color=C(255, 255, 255)))
            c.save(); c.clipRRect(skia.RRect.MakeOval(e), True)
            ir = r * (0.36 if mood == "shock" else 0.62)
            ix, iy = ex + lx * r * 0.35, ey + ly * r * 0.35
            c.drawCircle(ix, iy, ir, P(color=C(70, 180, 120))); c.drawCircle(ix, iy + ir * 0.2, ir * 0.72, P(color=C(36, 120, 80)))
            c.drawCircle(ix, iy, ir * 0.5, P(color=C(14, 12, 24)))
            c.drawCircle(ix - ir * 0.35, iy - ir * 0.4, ir * 0.32, P(color=C(255, 255, 255)))
            c.drawCircle(ix + ir * 0.3, iy + ir * 0.35, ir * 0.12, P(color=C(255, 255, 255)))
            lid = blink
            if mood in ("smug", "think"):
                lid = max(lid, 0.42)
            if mood == "sad":
                lid = max(lid, 0.3)
            if lid > 0.02:
                c.drawRect(skia.Rect(ex - r - 2, ey - ry - 2, ex + r + 2, ey - ry + 2 * ry * lid), P(color=LID))
                c.drawLine(ex - r, ey - ry + 2 * ry * lid, ex + r, ey - ry + 2 * ry * lid, P(7, LINE))
            c.restore()
            c.drawOval(e, P(6, LINE))
        # brows
        for i, ex in enumerate((-58, 58)):
            s = -1 if i == 0 else 1; y = -192
            if mood == "shock":
                pts = [(ex - 28, y - 14), (ex, y - 28), (ex + 28, y - 14)]
            elif mood in ("smug", "think"):
                up = 18 if s > 0 else 0
                pts = [(ex - 28, y - up + (6 if s < 0 else 0)), (ex, y - 10 - up), (ex + 28, y - 2 - up)]
            elif mood == "wink":
                pts = [(ex - 28, y - (16 if s < 0 else -6)), (ex, y - (26 if s < 0 else 0)), (ex + 28, y - (16 if s < 0 else -6))]
            elif mood == "sad":
                pts = [(ex - 28 * s * -1, y + 2), (ex, y - 4), (ex + 28 * s * -1 * -1, y - 16)] if False else \
                      [(ex + 28 * s, y + 4), (ex, y - 4), (ex - 28 * s, y - 16)]
            else:
                pts = [(ex - 28, y), (ex, y - 10), (ex + 28, y - 2)]
            c.drawPath(path(pts, close=False), P(13, LINE))
        # monocle (right eye) with swinging chain
        if mood != "laugh":
            c.drawCircle(58, -120, 60, P(8, GOLD)); c.drawCircle(58, -120, 60, P(2, LINE))
            c.drawArc(skia.Rect(10, -172, 106, -68), 205, 45, False, P(5, C(255, 255, 255, 170)))
            sw = 10 * math.sin(t * 1.8)
            c.drawPath(path([(112, -98), (140 + sw, -20), (128 + sw * 1.4, 40)], close=False), P(4, GOLD))
        # mouth
        self._mouth(c, st, mood)
        # bow tie
        c.save(); c.translate(0, 46)
        for s in (-1, 1):
            w = path([(0, 0), (s * 58, -30), (s * 64, 0), (s * 58, 30)], t=0.3)
            c.drawPath(w, P(color=TIE)); c.drawPath(w, P(6, LINE))
            c.drawPath(path([(s * 14, -6), (s * 40, -18)], close=False), P(4, TIE_D))
        c.drawCircle(0, 0, 14, P(color=TIE_D)); c.drawCircle(0, 0, 14, P(6, LINE))
        c.restore()

    def _mouth(self, c, st, mood):
        m = st.get("mouth", "smile"); o = st.get("open", 0.0); x, y = 0, -32
        def opened(w, h, teeth=True):
            pth = path([(x - w, y), (x - w * 0.6, y + h), (x + w * 0.6, y + h), (x + w, y), (x, y - 4)], t=0.65)
            c.drawPath(pth, P(color=C(96, 22, 58))); c.save(); c.clipPath(pth, True)
            if teeth:
                c.drawRect(skia.Rect(x - w, y - 8, x + w, y + 8), P(color=C(255, 255, 255)))
            c.drawOval(skia.Rect(x - w * 0.6, y + h * 0.5, x + w * 0.6, y + h * 1.3), P(color=C(250, 120, 150))); c.restore()
            c.drawPath(pth, P(6, LINE))
        if m in ("A", "E", "O") and o > 0.05:
            if m == "O":
                opened(12 + 6 * o, 10 + 24 * o, teeth=False)
            elif m == "E":
                opened(30, 8 + 14 * o)
            else:
                opened(24, 8 + 30 * o)
        elif m == "laugh":
            opened(40, 44)
        elif m == "shock":
            opened(16, 34, teeth=False)
        elif m == "frown":
            c.drawPath(path([(x - 24, y + 12), (x, y + 2), (x + 24, y + 12)], close=False), P(7, LINE))
        elif m == "smirk":
            pth = path([(x - 32, y + 2), (x - 8, y + 16), (x + 28, y + 6), (x + 38, y - 12), (x, y + 2)], t=0.6)
            c.drawPath(pth, P(color=C(255, 255, 255))); c.drawPath(pth, P(6, LINE))
        elif m == "closed":
            c.drawPath(path([(x - 20, y + 4), (x, y + 8), (x + 20, y + 4)], close=False), P(7, LINE))
        else:
            c.drawPath(path([(x - 28, y), (x, y + 18), (x + 28, y)], close=False), P(7, LINE))
