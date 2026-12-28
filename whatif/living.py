"""Bring a painted still to life: depth parallax camera, breathing, head sway, glances, blinks, particles, grading.
All coordinates are given in the 1024x576 space of the source picture."""
import numpy as np, cv2, random
from math import sin, cos, pi
W, H = 1920, 1080
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
class Shot:
    def __init__(s, img, depth, eyes=(), blinks=(1.1, 3.6), sway=None, breathe=None, movers=(), zoom=(1.06, 1.16), focus=(512, 288), pan=(0, 0), para=46, dust=0, dustcol=(1., .9, .65), confetti=0, shake=0, glance=((0, 0, 0),), beams=0, pupils=(), soft=7):
        s.k = W / 1024; im = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4); s.d = cv2.GaussianBlur(cv2.resize(depth.astype(np.float32), (W, H)), (0, 0), soft)
        s.__dict__.update(eyes=eyes, blinks=blinks, sway=sway, breathe=breathe, movers=movers, zoom=zoom, focus=focus, pan=pan, para=para, dust=dust, dustcol=dustcol, confetti=confetti, shake=shake, glance=glance, beams=beams)
        s.pupils = pupils
        if pupils:  # lift pupils off the painting so that glances move them without bending
            m = np.zeros((H, W), np.uint8); [cv2.circle(m, (int(x * s.k), int(y * s.k)), int(r * s.k * 1.3) + 2, 255, -1) for x, y, r in pupils]; s.clean = cv2.inpaint(im, m, 7, cv2.INPAINT_TELEA)
        s.states = [im] + ([s.lid(im, q) for q in (.55, 1.)] if eyes else [])
        s.w = {}; s.g = lambda key, cx, cy, rx, ry, p=2: s.w.setdefault(key, np.exp(-(((XX - cx * s.k) / (rx * s.k)) ** 2 + ((YY - cy * s.k) / (ry * s.k)) ** 2) ** (p / 2)))
    def lid(s, im, q):
        o = im.copy(); S = 4; k = s.k
        for e in s.eyes:
            cx, cy, rx, ry = [v * k for v in e[:4]]; ang = e[4] if len(e) > 4 else 0
            x0, y0, x1, y1 = [int(v) for v in (cx - rx * 1.35, cy - ry * 1.35, cx + rx * 1.35, cy + ry * 1.35)]; c = o[y0:y1, x0:x1].astype(np.float32); h, w = c.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X, Y = (xx + x0 - cx) / rx, (yy + y0 - cy) / ry; r = np.sqrt(X * X + Y * Y); edge = -1 + 2 * q * (1 - .12 * X * X) if q < 1 else 1.02 * np.sqrt(np.clip(1.08 - X * X, 0, 1)) * .8 + .1
            skin = np.median(im[int(cy + ry * 1.25):int(cy + ry * 1.5), int(cx - rx * .4):int(cx + rx * .4)].reshape(-1, 3), 0); aa = lambda v, wd: np.clip(.5 - v * ry / wd, 0, 1)[..., None]
            m = aa(r - 1.04, 1.5) * aa(Y - edge, 1.5) if q < 1 else aa(r - 1.09, 1.5); shade = skin * (1.0 - .10 * np.clip(-Y, 0, 1))[..., None]; c = c * (1 - m) + shade * m
            ln = aa(np.abs(Y - edge) - .045, 1.5) * aa(r - 1.06, 1.5); c = c * (1 - ln) + np.array([45, 24, 22]) * ln; o[y0:y1, x0:x1] = np.clip(c, 0, 255).astype(np.uint8)
        return o
    def frame(s, t, dur):
        k = s.k; q = t / dur; st = 0
        for b in s.blinks:
            if 0 <= t - b < .17: st = 1 if (t - b < .042 or t - b > .125) else 2
        src = s.states[min(st, len(s.states) - 1)]; e = ease(q) * .6 + q * .4; z = s.zoom[0] + (s.zoom[1] - s.zoom[0]) * e; fx, fy = s.focus[0] * k, s.focus[1] * k
        shx = s.shake * (sin(t * 31) + sin(t * 47.3)) * .5 * k; shy = s.shake * (sin(t * 37 + 1) + cos(t * 53)) * .5 * k
        X = fx + (XX - fx) / z + shx; Y = fy + (YY - fy) / z + shy; cx = s.pan[0] * (e - .5) + .22 * sin(t * .9); cy = s.pan[1] * (e - .5) + .12 * sin(t * .7 + 1)
        d = cv2.remap(s.d, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); p = (d - .5) * s.para; X = X - p * cx - (X - fx) * (d - .5) * .10 * e; Y = Y - p * cy - (Y - fy) * (d - .5) * .06 * e
        A, B = X.copy(), Y.copy(); look = lambda key, *a: cv2.remap(s.g(key, *a), A, B, cv2.INTER_LINEAR)
        if s.breathe:
            bx, by, rx, ry, amp = s.breathe; m = look("br", bx, by, rx, ry); v = sin(t * 2.3) * amp * k; Y += m * v; X -= m * (A - bx * k) / (rx * k) * v * .5
        if s.sway:
            hx, hy, rx, ry, px, py, deg = s.sway; m = look("sw", hx, hy, rx, ry, 4); a = np.radians(deg) * (sin(t * 1.5) * .7 + sin(t * 2.7 + 1) * .3) * m; dx, dy = A - px * k, B - py * k; X += dy * a; Y += -dx * a + m * sin(t * 2.3 + .4) * 1.6 * k
        for i, (mx, my, rx, ry, fn) in enumerate(s.movers): m = look("m%d" % i, mx, my, rx, ry, 4); dx, dy = fn(t); X -= m * dx * k; Y -= m * dy * k
        if s.eyes and st == 0:
            g = [0, 0]
            for i, (t0, gx, gy) in enumerate(s.glance):
                if t >= t0: r = ease((t - t0) / .09); g = [g[0] + (gx - g[0]) * r, g[1] + (gy - g[1]) * r]
            if s.pupils:
                src = s.clean.copy()
                for (x, y, r) in s.pupils:
                    q8 = lambda v: int(v * k * 8); P = lambda dx, dy: (q8(x + g[0] + dx), q8(y + g[1] + dy))
                    cv2.circle(src, P(0, 0), q8(r), (20, 16, 24), -1, cv2.LINE_AA, 3)
                    if r > 10: cv2.circle(src, P(-r * .32, -r * .35), q8(r * .24), (255, 255, 255), -1, cv2.LINE_AA, 3)
        o = cv2.remap(src, X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255
        if s.beams: o = o * (1 + s.beams * (.5 + .5 * sin(t * 1.3 + 1)) * np.clip(o.mean(-1, keepdims=True) - .45, 0, 1))
        if s.dust: o = s.particles(o, t, z, cx)
        if s.confetti: o = s.conf(o, t)
        return s.grade(o)
    def particles(s, o, t, z, cx):
        L = np.zeros((H // 2, W // 2), np.float32)
        for i in range(s.dust):
            r = random.Random(i * 91); dp = r.uniform(.4, 1.6); x = (r.random() * W + (14 * sin(t * .5 + i) + t * 16 * r.uniform(-1, 1) + cx * 60) * dp) % W; y = (r.random() * H - t * 20 * dp * r.uniform(.2, 1)) % H; a = .35 + .3 * sin(t * r.uniform(1, 2.5) + i)
            cv2.circle(L, (int(x * 4), int(y * 4)), int(r.uniform(1.1, 3.2) * dp * 8), float(max(0, a)), -1, cv2.LINE_AA, 3)
        L = cv2.resize(cv2.GaussianBlur(L, (0, 0), 1.3), (W, H))[..., None]; return o + (1 - o) * L * np.array(s.dustcol, np.float32) * .8
    def conf(s, o, t):
        L = np.zeros((H, W, 3), np.uint8); M = np.zeros((H, W), np.uint8); cols = [(250, 200, 62), (232, 69, 60), (94, 194, 240), (125, 187, 90), (232, 106, 166)]
        for i in range(s.confetti):
            r = random.Random(i * 17); dp = r.uniform(.5, 1.7); x = (r.random() * W + 40 * sin(t * 1.6 + i)) % W; y = (r.random() * H * 1.2 + t * 150 * dp) % (H * 1.2) - 60; a = t * r.uniform(2, 6) + i; w, h = 9 * dp, 6 * dp * abs(cos(a * 1.3)) + 1
            P = np.array([[cos(a) * u * w - sin(a) * v * h + x, sin(a) * u * w + cos(a) * v * h + y] for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); cv2.fillConvexPoly(L, (P * 8).astype(np.int32), r.choice(cols), cv2.LINE_AA, 3); cv2.fillConvexPoly(M, (P * 8).astype(np.int32), 255, cv2.LINE_AA, 3)
        m = M[..., None].astype(np.float32) / 255; return o * (1 - m) + L.astype(np.float32) / 255 * m
    vig = np.clip(1 - .42 * np.clip(((XX / W * 2 - 1) ** 2 * .55 + (YY / H * 2 - 1) ** 2 * .5) - .22, 0, 1), 0, 1)[..., None]
    def grade(s, o):
        b = cv2.resize(np.clip(o - .74, 0, 1), (W // 6, H // 6)); b = cv2.resize(cv2.GaussianBlur(b, (0, 0), 12), (W, H)); o = 1 - (1 - np.clip(o, 0, 1)) * (1 - np.clip(b * .9, 0, 1)); return (np.clip(o * s.vig, 0, 1) * 255).astype(np.uint8)
