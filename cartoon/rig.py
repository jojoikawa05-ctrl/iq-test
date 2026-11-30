"""Tiny 2D cartoon engine on Skia: rigged characters, scenes, camera, captions.

Angles are degrees; 0 = limb pointing straight down. For a screen-left limb a positive
angle swings it outward (to the left); for a screen-right limb a negative angle does.
"""
import math
import numpy as np
import skia

W, H = 1920, 1080
_FD = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "assets", "fonts") + __import__("os").sep
FONT_BLACK = _FD + "Montserrat-Black.otf"
FONT_BOLD = _FD + "Montserrat-ExtraBold.otf"
OUTLINE = skia.Color(43, 38, 58)
_tf = {}

def typeface(path):
    if path not in _tf:
        _tf[path] = skia.Typeface.MakeFromFile(path)
    return _tf[path]

def col(r, g, b, a=255):
    return skia.Color(r, g, b, a)

def paint(color, stroke=0, cap=skia.Paint.kRound_Cap, alpha=None):
    p = skia.Paint(AntiAlias=True, Color=color)
    if alpha is not None:
        p.setAlphaf(alpha)
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p

def outlined_circle(c, x, y, r, fill, ow=6):
    c.drawCircle(x, y, r + ow / 2, paint(OUTLINE))
    c.drawCircle(x, y, r - ow / 2, paint(fill))

def outlined_rrect(c, l, t, r, b, rad, fill, ow=6):
    c.drawRoundRect(skia.Rect(l - ow / 2, t - ow / 2, r + ow / 2, b + ow / 2), rad, rad, paint(OUTLINE))
    c.drawRoundRect(skia.Rect(l + ow / 2, t + ow / 2, r - ow / 2, b - ow / 2), rad, rad, paint(fill))

def limb(c, x, y, ang, length, width, fill, ow=7):
    """Capsule from (x, y) rotated by ang. Returns end point."""
    rad = math.radians(ang)
    ex, ey = x - math.sin(rad) * length, y + math.cos(rad) * length
    c.drawLine(x, y, ex, ey, paint(OUTLINE, width + ow))
    c.drawLine(x, y, ex, ey, paint(fill, width))
    return ex, ey

def text(c, s, x, y, size, fill, stroke=10, path=FONT_BLACK, align="center", alpha=1.0):
    font = skia.Font(typeface(path), size)
    w = font.measureText(s)
    x0 = x - w / 2 if align == "center" else x
    blob = skia.TextBlob.MakeFromString(s, font)
    if stroke:
        sp = paint(OUTLINE, stroke); sp.setAlphaf(alpha)
        c.drawTextBlob(blob, x0, y, sp)
    fp = paint(fill); fp.setAlphaf(alpha)
    c.drawTextBlob(blob, x0, y, fp)
    return w

def image_from_pil(im):
    arr = np.ascontiguousarray(np.array(im.convert("RGBA")))
    return skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)

def draw_image_center(c, img, x, y, scale=1.0, alpha=1.0, rot=0.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(scale, scale)
    p = skia.Paint(AntiAlias=True); p.setAlphaf(alpha)
    c.drawImage(img, -img.width() / 2, -img.height() / 2, skia.SamplingOptions(skia.FilterMode.kLinear), p)
    c.restore()

# ------------------------------------------------------------------ easing / tracks
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))

def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def back_out(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

class Track:
    """Keyframed value: list of (time, value); smoothstep between keys."""
    def __init__(self, v0):
        self.keys = [(0.0, v0)]
    def to(self, t, v, dur=0.35):
        prev = self.at(t)
        self.keys = [k for k in self.keys if k[0] <= t]
        self.keys += [(t, prev), (t + dur, v)]
        return self
    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
            if t0 <= t <= t1:
                return v0 + (v1 - v0) * smooth((t - t0) / max(1e-6, t1 - t0))
        return ks[-1][1]

# ------------------------------------------------------------------ character
SKIN = col(255, 214, 180)
HAIR = col(92, 58, 38)

class Kid:
    """Front-facing rigged kid with glasses."""
    PARAMS = dict(x=0.0, y=900.0, torso=0.0, head=0.0, lsh=10.0, lel=8.0, rsh=-10.0, rel=-8.0,
                  lhip=0.0, lkn=0.0, rhip=0.0, rkn=0.0, brow=0.0, eyes=1.0, look_x=0.0, look_y=0.0,
                  smile=0.6, surprise=0.0, jump=0.0, walk=0.0, blush=0.4)

    def __init__(self, shirt=col(43, 179, 192), pants=col(48, 63, 120), scale=1.0):
        self.tr = {k: Track(v) for k, v in self.PARAMS.items()}
        self.shirt, self.pants, self.s = shirt, pants, scale
        self.mouth = lambda t: 0.0          # lip-sync function -> 0..1
        self.blinks = []

    def set(self, t, dur=0.35, **kw):
        for k, v in kw.items():
            self.tr[k].to(t, v, dur)

    def pose(self, t):
        P = {k: tr.at(t) for k, tr in self.tr.items()}
        # walk cycle (procedural)
        if P["walk"] > 0.01:
            ph = P["x"] / 55.0
            a = 26 * P["walk"]
            P["lhip"] += a * math.sin(ph); P["rhip"] += a * math.sin(ph)
            P["lkn"] += -30 * P["walk"] * max(0, math.sin(ph + 1.2))
            P["rkn"] += -30 * P["walk"] * max(0, -math.sin(ph + 1.2))
            P["lsh"] += 18 * P["walk"] * math.sin(ph); P["rsh"] += 18 * P["walk"] * math.sin(ph)
            P["y"] -= 9 * P["walk"] * abs(math.sin(ph))
        P["y"] -= P["jump"]
        # breathing
        P["breath"] = math.sin(t * 2.4) * 2.5
        # blinking
        for b in self.blinks:
            if b <= t < b + 0.16:
                P["eyes"] *= abs((t - b) / 0.08 - 1)
        P["mouth"] = self.mouth(t)
        return P

    def draw(self, c, t):
        P = self.pose(t)
        s = self.s
        c.save(); c.translate(P["x"], P["y"]); c.scale(s, s)
        # shadow
        sh = paint(col(0, 0, 0, 50))
        c.drawOval(skia.Rect(-95 + P["jump"] * 0.2, 150 - 14 + P["jump"] / s, 95, 150 + 14 + P["jump"] / s), sh)
        # legs (hip at y=0)
        for side, hip, kn in ((-1, P["lhip"], P["lkn"]), (1, P["rhip"], P["rkn"])):
            hx = side * 30
            kx, ky = limb(c, hx, 0, hip, 78, 34, self.pants)
            fx, fy = limb(c, kx, ky, hip + kn * side * -1, 70, 30, SKIN)
            outlined_rrect(c, fx - 28 + side * 8, fy - 6, fx + 28 + side * 8, fy + 22, 12, col(235, 85, 70))
        c.save(); c.rotate(P["torso"])
        by = -158 + P["breath"]
        # shorts + torso
        outlined_rrect(c, -62, -40, 62, 22, 20, self.pants)
        outlined_rrect(c, -66, by, 66, -18, 40, self.shirt)
        c.drawLine(-25, by + 10, 0, by + 36, paint(col(255, 255, 255), 8))
        c.drawLine(25, by + 10, 0, by + 36, paint(col(255, 255, 255), 8))
        # arms
        for side, sh_a, el in ((-1, P["lsh"], P["lel"]), (1, P["rsh"], P["rel"])):
            sx, sy = side * 58, by + 22
            ex, ey = limb(c, sx, sy, sh_a, 66, 28, self.shirt)
            hx, hy = limb(c, ex, ey, sh_a + el, 60, 24, SKIN)
            outlined_circle(c, hx, hy, 17, SKIN)
        # head
        c.save(); c.translate(0, by + 4); c.rotate(P["head"])
        self._head(c, P)
        c.restore(); c.restore(); c.restore()
        return P

    def head_pos(self, t):
        P = self.pose(t)
        return P["x"], P["y"] + (-158 - 120) * self.s

    def _head(self, c, P):
        R = 100
        cy = -R * 0.92
        outlined_circle(c, -R + 4, cy + 8, 20, SKIN)
        outlined_circle(c, R - 4, cy + 8, 20, SKIN)
        outlined_circle(c, 0, cy, R, SKIN)
        # hair
        hp = skia.Path()
        hp.moveTo(-R + 6, cy - 10)
        hp.cubicTo(-R + 10, cy - R - 30, R - 10, cy - R - 40, R - 6, cy - 14)
        hp.cubicTo(R - 30, cy - 50, 30, cy - 70, 10, cy - 52)
        hp.cubicTo(-10, cy - 75, -40, cy - 45, -R + 6, cy - 10)
        c.drawPath(hp, paint(OUTLINE, 12)); c.drawPath(hp, paint(HAIR))
        c.save(); c.translate(-5, cy - R + 4); c.rotate(P.get("tuft", 0.0))
        tuft = skia.Path(); tuft.moveTo(0, 0); tuft.cubicTo(-15, -44, 35, -54, 25, -24)
        c.drawPath(tuft, paint(OUTLINE, 18)); c.drawPath(tuft, paint(HAIR, 10))
        c.restore()
        # cheeks
        if P["blush"] > 0:
            c.drawCircle(-60, cy + 30, 16, paint(col(255, 120, 130), alpha=0.45 * P["blush"]))
            c.drawCircle(60, cy + 30, 16, paint(col(255, 120, 130), alpha=0.45 * P["blush"]))
        # eyes
        ey = cy - 8
        open_ = clamp(P["eyes"], 0, 1.4)
        for sx in (-38, 38):
            if open_ > 0.15:
                rx, ry = 17 + 4 * P["surprise"], (21 + 6 * P["surprise"]) * open_
                c.drawOval(skia.Rect(sx - rx, ey - ry, sx + rx, ey + ry), paint(col(255, 255, 255)))
                pr = 9 - 2 * P["surprise"]
                c.drawCircle(sx + P["look_x"] * 7, ey + P["look_y"] * 8, pr * min(1, open_ * 1.3), paint(OUTLINE))
                c.drawCircle(sx + P["look_x"] * 7 + 3, ey + P["look_y"] * 8 - 3, 3, paint(col(255, 255, 255)))
            else:
                c.drawLine(sx - 15, ey, sx + 15, ey, paint(OUTLINE, 6))
            # glasses
            c.drawCircle(sx, ey, 31, paint(OUTLINE, 7))
        c.drawLine(-7, ey - 2, 7, ey - 2, paint(OUTLINE, 7))
        # brows: b > 0 raised, b < 0 worried (inner ends up)
        b = P["brow"]
        for side, sx in ((-1, -38), (1, 38)):
            y0 = ey - 46 - 10 * max(0, b) - 12 * P["surprise"]
            outer, inner = sx + side * 16, sx - side * 16
            c.drawLine(outer, y0, inner, y0 + 10 * min(0, b), paint(OUTLINE, 8))
        # mouth
        my = cy + 45
        m = P["mouth"]
        if P["surprise"] > 0.5 and m < 0.3:
            c.drawOval(skia.Rect(-13, my - 16, 13, my + 16), paint(col(120, 30, 40)))
            c.drawOval(skia.Rect(-13, my - 16, 13, my + 16), paint(OUTLINE, 5))
        elif m > 0.08:
            h = 8 + 30 * m
            w = 34 - 6 * m
            mp = skia.Path()
            mp.moveTo(-w, my - 4); mp.cubicTo(-w, my + h, w, my + h, w, my - 4); mp.close()
            c.drawPath(mp, paint(col(150, 40, 55)))
            c.drawCircle(0, my + h * 0.55, w * 0.45, paint(col(240, 110, 120)))
            c.drawPath(mp, paint(OUTLINE, 5))
        else:
            sm = P["smile"]
            mp = skia.Path(); mp.moveTo(-26, my); mp.cubicTo(-12, my + 22 * sm, 12, my + 22 * sm, 26, my)
            c.drawPath(mp, paint(OUTLINE, 7))

# ------------------------------------------------------------------ fish mascot
class Fish:
    def __init__(self, x, y, scale=1.0):
        self.x, self.y, self.s = x, y, scale
        self.mouth = lambda t: 0.0
        self.tr = {k: Track(v) for k, v in dict(jump=0.0, spin=0.0, happy=0.0).items()}

    def set(self, t, dur=0.35, **kw):
        for k, v in kw.items():
            self.tr[k].to(t, v, dur)

    def draw(self, c, t):
        P = {k: tr.at(t) for k, tr in self.tr.items()}
        bob = math.sin(t * 2.2) * 8 - P["jump"]
        c.save(); c.translate(self.x + math.sin(t * 0.9) * 14, self.y + bob); c.scale(self.s, self.s)
        c.rotate(math.sin(t * 2.2) * 4 + P["spin"])
        wag = math.sin(t * 9) * 12
        tail = skia.Path(); tail.moveTo(55, 0); tail.lineTo(105, -40 + wag); tail.lineTo(105, 40 + wag); tail.close()
        c.drawPath(tail, paint(OUTLINE, 10)); c.drawPath(tail, paint(col(255, 140, 40)))
        fin = skia.Path(); fin.moveTo(-10, -48); fin.cubicTo(10, -90, 50, -80, 45, -40); fin.close()
        c.drawPath(fin, paint(OUTLINE, 10)); c.drawPath(fin, paint(col(255, 170, 60)))
        body = skia.Rect(-75, -52, 70, 52)
        c.drawOval(body.makeOutset(5, 5), paint(OUTLINE)); c.drawOval(body, paint(col(255, 150, 45)))
        c.save(); c.clipRRect(skia.RRect.MakeOval(body), True)
        for sx in (-18, 25):
            c.drawRect(skia.Rect(sx - 10, -60, sx + 10, 60), paint(col(255, 255, 255)))
            c.drawLine(sx - 10, -60, sx - 10, 60, paint(OUTLINE, 4)); c.drawLine(sx + 10, -60, sx + 10, 60, paint(OUTLINE, 4))
        c.restore()
        c.drawCircle(-45, -14, 17, paint(col(255, 255, 255))); c.drawCircle(-45, -14, 17, paint(OUTLINE, 5))
        c.drawCircle(-49, -14, 8, paint(OUTLINE)); c.drawCircle(-46, -18, 3, paint(col(255, 255, 255)))
        m = self.mouth(t)
        if m > 0.08:
            c.drawOval(skia.Rect(-76, 8, -56, 14 + 26 * m), paint(col(150, 40, 55)))
            c.drawOval(skia.Rect(-76, 8, -56, 14 + 26 * m), paint(OUTLINE, 4))
        else:
            mp = skia.Path(); mp.moveTo(-74, 14); mp.cubicTo(-68, 24, -58, 24, -54, 16)
            c.drawPath(mp, paint(OUTLINE, 5))
        c.restore()

# ------------------------------------------------------------------ lip sync
def envelope(audio, sr, fps=30, gain=7.0):
    hop = sr // fps
    n = len(audio) // hop
    rms = np.sqrt(np.mean(audio[: n * hop].reshape(n, hop) ** 2, axis=1))
    env = np.clip(rms * gain, 0, 1)
    sm = np.convolve(env, np.ones(2) / 2, mode="same")
    return lambda t: float(sm[int(t * fps)]) if 0 <= int(t * fps) < n else 0.0
