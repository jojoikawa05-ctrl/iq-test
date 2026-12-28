"""Hand-inked 2D cartoon engine on skia: jointed characters, sets, camera. World = 1920x1080, ground line y=960."""
import os, math, random
import skia
from math import sin, cos, pi, radians as rad
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, G = 1920, 1080, 960
INK = "#1B1320"; YEL = "#FAC83E"
def C(h, a=255):
    h = h.lstrip("#"); return skia.Color(int(h[:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(a))
def shade(h, k):
    h = h.lstrip("#"); r = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    r = [int(min(255, max(0, v * k if k <= 1 else v + (255 - v) * (k - 1)))) for v in r]; return "#%02x%02x%02x" % tuple(r)
def fillp(col, a=255): return skia.Paint(Color=C(col, a), AntiAlias=True)
def strokep(w=6, col=INK, a=255): return skia.Paint(Color=C(col, a), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
_tf = {}
def font(sz, name="Montserrat-Black.otf"):
    if name not in _tf: _tf[name] = skia.Typeface.MakeFromFile(os.path.join(HERE, "..", "assets", "fonts", name))
    return skia.Font(_tf[name], sz)
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def back(x):
    x = max(0., min(1., x)); return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k
def shape(c, p, col, w=6, ink=INK):
    if col: c.drawPath(p, fillp(col))
    if w: c.drawPath(p, strokep(w, ink))
def poly(c, pts, col, w=6, close=True, smooth=False):
    p = skia.Path()
    if smooth:
        n = len(pts); m = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        p.moveTo(*m(pts[-1], pts[0]))
        for i in range(n): p.quadTo(*pts[i], *m(pts[i], pts[(i + 1) % n]))
        p.close()
    else:
        p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]
        if close: p.close()
    shape(c, p, col, w)
def rect(c, x, y, w, h, col, sw=6, r=0):
    R = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
    if col: c.drawRRect(R, fillp(col))
    if sw: c.drawRRect(R, strokep(sw))
def circ(c, x, y, r, col, w=6, ry=None):
    R = skia.Rect.MakeXYWH(x - r, y - (ry or r), 2 * r, 2 * (ry or r))
    if col: c.drawOval(R, fillp(col))
    if w: c.drawOval(R, strokep(w))
def line(c, pts, w=6, col=INK, a=255):
    p = skia.Path(); p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]; c.drawPath(p, strokep(w, col, a))
def text(c, s, x, y, sz, col="#FFFFFF", ow=None, align=.5, rot=0, scale=1, ink=INK, a=255):
    f = font(sz); w = f.measureText(s); c.save(); c.translate(x, y); c.rotate(rot); c.scale(scale, scale); ow = sz * .16 if ow is None else ow
    if ow: c.drawString(s, -w * align, sz * .36, f, strokep(ow, ink, a))
    c.drawString(s, -w * align, sz * .36, f, fillp(col, a)); c.restore(); return w
def emoji(c, s, x, y, sz, rot=0):
    if "e" not in _tf: _tf["e"] = skia.Typeface.MakeFromFile(os.path.join(HERE, "..", "assets", "fonts", "NotoColorEmoji.ttf"))
    f = skia.Font(_tf["e"], 109); w = f.measureText(s); c.save(); c.translate(x, y); c.rotate(rot); c.scale(sz / 109, sz / 109); c.drawString(s, -w / 2, 40, f, skia.Paint(AntiAlias=True)); c.restore()

# ------------------------------------------------------------------ characters
P = dict(  # Lup, Lfore, Rup, Rfore, Lth, Lsh, Rth, Rsh, lean, tilt, drop
 idle=(-14, -8, 14, 8, -5, -3, 5, 3, 0, 0, 0), shrug=(-32, -135, 32, 135, -6, -4, 6, 4, 0, 8, 0), up=(-150, -172, 150, 172, -9, -6, 9, 6, 0, -4, 0),
 point=(-14, -8, 82, 90, -8, -4, 8, 4, 3, 0, 0), pointup=(-14, -8, 120, 172, -5, -3, 5, 3, 0, -4, 0), think=(-20, 70, 30, 165, -5, -3, 5, 3, 0, 6, 0), hips=(-52, 42, 52, -42, -10, -6, 10, 6, 0, 0, 0),
 phone=(-14, -8, 30, 130, -5, -3, 5, 3, 0, 6, 0), sad=(-4, 3, 4, -3, -2, 0, 2, 0, 3, 12, 0), facepalm=(-14, -8, 42, 178, -4, -2, 4, 2, 0, 12, 0),
 cross=(-24, 78, 24, -78, -8, -5, 8, 5, 0, 0, 0), hold=(-24, 62, 24, -62, -5, -3, 5, 3, 0, 4, 0), wave=(-14, -8, 125, 165, -5, -3, 5, 3, 0, -5, 0),
 dunk=(-40, -20, 165, 176, 25, -35, 40, -25, 8, -6, 0), sit=(-10, 30, 14, 40, 80, 2, 88, 6, 0, 0, 0), sitsad=(20, 60, 30, 75, 80, 2, 88, 6, 8, 16, 0),
 stiff=(-6, -4, 6, 4, -3, -2, 3, 2, 0, 0, 0), fear=(-60, -160, 60, 160, -12, -4, 12, 4, -6, 0, 0), reach=(-14, -8, 95, 110, -6, -4, 6, 4, 6, 0, 0), brace=(-150, -178, 150, 178, -28, 8, 28, -8, 0, 14, .28), show=(-14, -8, 60, 118, -5, -3, 5, 3, 0, 0, 0))
LOOK = dict(
 you=dict(skin="#F2B184", hair="#4A2A1E", top=YEL, bot="#3B5BA9", shoe="#E8453C", hr=10.5, style="messy", tw=13, hood=1),
 jersey=dict(skin="#F2B184", hair="#4A2A1E", top=YEL, bot=YEL, shoe="#E8453C", hr=10.5, style="messy", tw=13, bare=1, short=1, num="7"),
 mom=dict(skin="#F2B184", hair="#6B3A24", top="#3FA7A0", bot="#5A4A78", shoe="#F4F1EA", hr=10.2, style="bun", tw=13, apron=1, lash=1),
 coach=dict(skin="#D98E63", hair="#3A3036", top="#D8433B", bot="#4B4F5E", shoe="#FFFFFF", hr=11, style="cap", tw=20, stache=1, whistle=1),
 dax=dict(skin="#E9A77C", hair="#F1E3B0", top="#6C4BD1", bot="#6C4BD1", shoe="#1F1B2B", hr=9.6, style="flat", tw=15, bare=1, short=1, num="1", brow=1),
 priya=dict(skin="#A9683F", hair="#241722", top="#E86AA6", bot="#2F6F6B", shoe="#FFFFFF", hr=10.6, style="braid", tw=12, glasses=1, lash=1),
 host=dict(skin="#F5C6A0", hair="#C9682B", top="#2C6ED5", bot="#26365E", shoe="#1F1B2B", hr=10.8, style="pomp", tw=15, tie="#FAC83E"),
 shoe=dict(skin="#F0C09A", hair="#1F1B2B", top="#F7F7FA", bot="#F7F7FA", shoe="#FFFFFF", hr=9.8, style="slick", tw=14, shades=1, tie="#E8453C"),
 grandma=dict(skin="#F2C3A0", hair="#E9E6F2", top="#B26BD0", bot="#7A4A99", shoe="#6B3A24", hr=10.5, style="bun", tw=15, glasses=1, lash=1),
 dentist=dict(skin="#C98A5B", hair="#2B2230", top="#DDF3F5", bot="#7CC4CC", shoe="#FFFFFF", hr=10.3, style="short", tw=14, mask=1),
 neighbor=dict(skin="#F5C6A0", hair="#D9572E", top="#7DBB5A", bot="#40515E", shoe="#5A3A2A", hr=10.4, style="long", tw=14, lash=1),
 kid=dict(skin="#B97748", hair="#241722", top="#5EC2F0", bot="#40515E", shoe="#E8453C", hr=10.5, style="short", tw=11),
 teacher=dict(skin="#E9B48C", hair="#8C8794", top="#9A7B4F", bot="#4B4F5E", shoe="#3A2A20", hr=10.4, style="bald", tw=15, glasses=1, stache=1, tie="#3B5BA9"),
)
CROWD_SK = ["#F2B184", "#A9683F", "#E9A77C", "#C98A5B", "#F5C6A0", "#7A4A2C"]; CROWD_TOP = ["#E8453C", "#3FA7A0", "#6C4BD1", "#F2894B", "#5EC2F0", "#E86AA6", "#7DBB5A", YEL]
def extra(i):
    r = random.Random(i * 77 + 5); return dict(skin=r.choice(CROWD_SK), hair=r.choice(["#241722", "#6B3A24", "#D9A441", "#8C8794", "#D9572E"]), top=r.choice(CROWD_TOP), bot=r.choice(["#40515E", "#3B5BA9", "#5A4A78"]), shoe="#EDEAF2", hr=10.4, style=r.choice(["short", "messy", "bun", "long", "flat", "bald"]), tw=r.choice([12, 14, 16]))

def limb(c, x, y, a1, a2, l1, l2, w, col, col2, ow):
    ex, ey = x + sin(rad(a1)) * l1, y + cos(rad(a1)) * l1; hx, hy = ex + sin(rad(a2)) * l2, ey + cos(rad(a2)) * l2
    p = skia.Path(); p.moveTo(x, y); p.lineTo(ex, ey); p.lineTo(hx, hy); c.drawPath(p, strokep(w + ow * 2))
    if col2 != col:
        q = skia.Path(); q.moveTo(x, y); q.lineTo(ex, ey); q.lineTo(hx, hy); c.drawPath(q, strokep(w, col2))
        line(c, [(x, y), (lerp(x, ex, .62), lerp(y, ey, .62))], w, col)
    else: c.drawPath(p, strokep(w, col))
    return hx, hy
def hair_back(c, L, r, ow, t):
    h = L["hair"]; s = L["style"]
    if s == "long": poly(c, [(-1.15 * r, -.5 * r), (-1.3 * r, .9 * r), (-.7 * r, 1.35 * r), (.7 * r, 1.35 * r), (1.3 * r, .9 * r), (1.15 * r, -.5 * r), (0, -1.3 * r)], h, ow, smooth=True)
    if s == "bun": circ(c, 0, -1.25 * r, .46 * r, h, ow)
    if s == "braid":
        sw = sin(t * 2.2) * .08
        for i in range(5): circ(c, (.95 + sw * i) * r, (.35 + i * .36) * r, (.3 - i * .025) * r, h, ow)
        circ(c, (.95 + sw * 5) * r, 2.1 * r, .1 * r, YEL, ow * .7)
def hair_front(c, L, r, ow, tx):
    h = L["hair"]; s = L["style"]; d = tx * .12
    if s == "messy": pts = [(-1.06, .05), (-1.2, -.5), (-1.02, -.55), (-1.0, -1.12), (-.6, -1.02), (-.35, -1.42), (-.02, -1.1), (.35, -1.45), (.55, -1.06), (.98, -1.18), (.98, -.62), (1.2, -.45), (1.05, .05), (.86, -.38), (.55, -.3 + d), (.32, -.62), (.0, -.3), (-.3, -.64), (-.58, -.28), (-.86, -.45)]
    elif s == "flat": pts = [(-1.02, 0), (-1.08, -.7), (-1.0, -1.4), (1.0, -1.5), (1.08, -.7), (1.02, 0), (.88, -.5), (-.88, -.5)]
    elif s in ("bun", "braid", "long"): pts = [(-1.05, .15), (-1.12, -.6), (-.6, -1.12), (0, -1.2), (.6, -1.12), (1.12, -.6), (1.05, .15), (.88, -.25), (.35, -.72), (-.2, -.45), (-.86, -.2)]
    elif s == "pomp": pts = [(-1.03, .05), (-1.08, -.6), (-.9, -1.3), (-.1, -1.72), (.9, -1.6), (1.25, -1.05), (1.03, .05), (.86, -.5), (.2, -.62), (-.86, -.5)]
    elif s == "slick": pts = [(-1.03, .1), (-1.1, -.6), (-.6, -1.15), (.3, -1.22), (1.05, -.75), (1.03, .1), (.88, -.55), (-.3, -.75), (-.88, -.35)]
    elif s == "short": pts = [(-1.02, .05), (-1.08, -.6), (-.7, -1.12), (0, -1.22), (.7, -1.12), (1.08, -.6), (1.02, .05), (.88, -.52), (0, -.62), (-.88, -.52)]
    elif s == "cap":
        poly(c, [(-1.05 * r, -.42 * r), (-1.0 * r, -1.0 * r), (-.4 * r, -1.35 * r), (.4 * r, -1.35 * r), (1.0 * r, -1.0 * r), (1.05 * r, -.42 * r)], L["top"], ow)
        rect(c, -1.0 * r + tx * .3 * r, -.55 * r, 2.05 * r, .24 * r, shade(L["top"], .75), ow, .1 * r); c.save(); c.translate(tx * .2 * r, -.9 * r); c.scale(1 if c.getTotalMatrix().getScaleX() >= 0 else -1, 1); text(c, "B", 0, 0, .5 * r, ow=0); c.restore(); return
    else: 
        for q in (-1, 1): circ(c, q * 1.0 * r, -.1 * r, .22 * r, h, ow)
        return
    poly(c, [(x * r, y * r) for x, y in pts], h, ow)
def face(c, L, r, ow, ex, tx, ty, talk, t, seed):
    X = lambda v: (v + tx * .22) * r; Y = lambda v: (v + ty * .16) * r
    bl = (t * .9 + seed * 1.7) % 3.4 < .12
    es = dict(shock=1.28, fear=1.25, sad=.95, smug=.9, angry=.92).get(ex, 1.05); pr = dict(shock=.45, fear=.5).get(ex, .95)
    for q in (-1, 1):
        x, y = X(q * .4), Y(-.02); rw, rh = .27 * r * es, .33 * r * es
        if L.get("shades"): continue
        if bl or ex == "closed" or (ex == "happy" and int(t + seed) % 5 == 4):
            p = skia.Path(); up = ex == "happy"; p.moveTo(x - rw, y + (0.08 * r if up else 0)); p.quadTo(x, y + (-.3 * r if up else .22 * r), x + rw, y + (.08 * r if up else 0)); c.drawPath(p, strokep(ow)); continue
        circ(c, x, y, rw, "#FFFFFF", ow * .8, rh); px, py = x + tx * .1 * r, y + ty * .12 * r + (.05 * r if ex == "sad" else 0)
        circ(c, px, py, .15 * r * pr, INK, 0); circ(c, px + .05 * r, py - .06 * r, .05 * r, "#FFFFFF", 0)
        if ex in ("smug", "angry", "tired", "worry"):
            c.save(); o = skia.Path(); o.addOval(skia.Rect.MakeXYWH(x - rw, y - rh, 2 * rw, 2 * rh)); c.clipPath(o, True); k = dict(smug=.05, angry=-.3 * q * 0, tired=.0, worry=-.45)[ex]
            c.drawRect(skia.Rect.MakeXYWH(x - rw, y - rh, 2 * rw, rh * (1 + k) * .85), fillp(shade(L["skin"], .92))); c.restore(); line(c, [(x - rw * .97, y - rh * (.15 - k)), (x + rw * .97, y - rh * (.15 - k))], ow * .8)
        if L.get("lash"): line(c, [(x + q * rw * .8, y - rh * .7), (x + q * rw * 1.35, y - rh * 1.05)], ow * .8)
    for q in (-1, 1):
        if L.get("shades"): break
        a = dict(angry=.16, smug=.1 * q, sad=-.16, worry=-.14, fear=-.14, shock=-.03).get(ex, -.02); hgt = dict(shock=-.62, fear=-.56, angry=-.36, happy=-.52).get(ex, -.46)
        line(c, [(X(q * .62), Y(hgt - a * 1)), (X(q * .2), Y(hgt + a))], ow * (1.9 if L.get("brow") else 1.45), L["hair"] if L["style"] != "flat" else "#9A7B3A")
    if L.get("shades"):
        for q in (-1, 1): rect(c, X(q * .42) - .36 * r, Y(-.25), .72 * r, .42 * r, INK, ow, .12 * r); line(c, [(X(q * .42) - .2 * r, Y(-.1)), (X(q * .42) - .05 * r, Y(-.18))], ow * .8, "#8FD3FF")
        line(c, [(X(-.1), Y(-.12)), (X(.1), Y(-.12))], ow)
    if L.get("glasses"):
        for q in (-1, 1): circ(c, X(q * .4), Y(-.02), .39 * r, None, ow * .95, .4 * r)
        line(c, [(X(-.04), Y(-.02)), (X(.04), Y(-.02))], ow)
    p = skia.Path(); p.moveTo(X(-.02 + tx * .1), Y(.2)); p.quadTo(X(.16 + tx * .16), Y(.34), X(-.05 + tx * .1), Y(.36)); c.drawPath(p, strokep(ow * .8))
    if ex in ("happy", "sad"):
        for q in (-1, 1): circ(c, X(q * .68), Y(.32), .15 * r, "#FF6F61", 0, .1 * r) if ex == "happy" else None
    if ex == "sad" and int(seed) == 9:
        k = (t * .7) % 1; circ(c, X(-.45), Y(.35 + k * .6), .08 * r, "#8FD3FF", ow * .5, .12 * r)
    if L.get("mask"): poly(c, [(X(-.75), Y(.2)), (X(.75), Y(.2)), (X(.62), Y(.8)), (X(-.62), Y(.8))], "#A8E0E6", ow); return
    mx, my = X(tx * .05), Y(.6); p = skia.Path(); o = talk
    if o > .06 or ex in ("shock", "fear"):
        wd, hh = (.2 + .16 * o) * r, (.06 + .26 * o) * r
        if ex in ("shock", "fear") and o < .06: wd, hh = .17 * r, .22 * r
        R = skia.Rect.MakeXYWH(mx - wd, my - hh * .8, 2 * wd, 2 * hh); p.addOval(R); c.drawPath(p, fillp("#5A1420")); c.save(); c.clipPath(p, True); circ(c, mx, my + hh * 1.25, wd * .8, "#F0716E", 0, hh * .8)
        c.drawRect(skia.Rect.MakeXYWH(mx - wd, my - hh * .8, 2 * wd, hh * .4), fillp("#FFFFFF")); c.restore(); c.drawPath(p, strokep(ow * .9))
    elif ex == "happy":
        p.moveTo(mx - .36 * r, my - .1 * r); p.quadTo(mx, my + .5 * r, mx + .36 * r, my - .1 * r); p.close(); c.drawPath(p, fillp("#FFFFFF")); c.drawPath(p, strokep(ow * .9))
    else:
        k = dict(sad=-.16, worry=-.1, angry=-.12, smug=.14, tired=-.04, neutral=.05).get(ex, .04); x2 = .34 if ex == "smug" else .24
        p.moveTo(mx - .24 * r, my + (.06 * r if ex == "smug" else 0)); p.quadTo(mx, my + k * r * 1.5, mx + x2 * r, my - (.1 * r if ex == "smug" else 0)); c.drawPath(p, strokep(ow))
    if L.get("stache"): poly(c, [(X(-.42), Y(.5)), (X(0), Y(.3)), (X(.42), Y(.5)), (X(.5), Y(.62)), (X(0), Y(.5)), (X(-.5), Y(.62))], L["hair"], ow * .6)

def person(c, look, x, y, inches=66, k=7.6, pose="idle", ex="neutral", talk=0, t=0, flip=1, look_at=(0, 0), seed=1, prop=None, walk=None, shadow=True, pose_from=None, kpose=1, alpha=None):
    """x,y = feet; returns head centre (x,y,r)."""
    L = LOOK[look] if isinstance(look, str) else look
    a, b = P[pose_from or pose], P[pose]; q = back(kpose) if kpose < 1 else 1; v = [lerp(m, n, q) for m, n in zip(a, b)]
    Ht = inches * k; r = L["hr"] * k * (1 if inches < 100 else inches / 80); body = Ht - 1.9 * r; tr = body * .43; lg = body * .57; tw = L["tw"] * k * (1 if inches < 100 else inches / 80); ow = max(1.6, k * .62 * (r / (10.5 * k)) ** .6)
    br = sin(t * 2.1 + seed) * .012; bob = 0
    v[0] += sin(t * 1.7 + seed) * 2.5; v[2] -= sin(t * 1.7 + seed) * 2.5; v[9] += sin(t * 1.1 + seed * 2) * 2
    if pose == "wave": v[3] += sin(t * 11) * 22
    if pose == "up": v[1] += sin(t * 10 + seed) * 8; v[3] -= sin(t * 10 + seed) * 8; bob = abs(sin(t * 6 + seed)) * r * .25
    if walk is not None:
        s = sin(walk); v[4], v[6] = 30 * s, -30 * s; v[5] = 30 * s - max(0, 38 * cos(walk)); v[7] = -30 * s - max(0, -38 * cos(walk))
        if pose == "idle": v[0], v[1], v[2], v[3] = -32 * s, -32 * s + 20, 32 * s, 32 * s + 20
        bob = abs(cos(walk)) * r * .13
    c.save(); c.translate(x, y); c.scale(flip, 1)
    if shadow: circ(c, 0, 0, tw * 1.05, None, 0); c.drawOval(skia.Rect.MakeXYWH(-tw * 1.15, -r * .16, tw * 2.3, r * .32), fillp("#000000", 60))
    drop = v[10] * lg; hipy = -lg + drop - bob
    if v[10] < .9: hipy = -(max(cos(rad(v[4])) + cos(rad(v[5])), cos(rad(v[6])) + cos(rad(v[7]))) * lg / 2) - bob
    lw, sh = 5.4 * k * (tw / (13 * k)) ** .5, L["shoe"]; pants = L["skin"] if L.get("short") else L["bot"]
    for s, (th, shn) in ((-1, v[4:6]), (1, v[6:8])):
        fx, fy = limb(c, s * tw * .24, hipy, th, shn, lg / 2, lg / 2 - lw * .55, lw, L["bot"], pants, ow)
        c.save(); c.translate(fx, fy); R = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-lw * .7 if s > 0 or walk is not None else -lw * 1.3, -lw * .35, lw * 2.0, lw * .95), lw * .45, lw * .45); c.drawRRect(R, fillp(sh)); c.drawRRect(R, strokep(ow)); c.restore()
    c.translate(0, hipy); c.rotate(v[8]); ty = -tr * (1 + br)
    p = skia.Path(); p.moveTo(-tw * .42, 4); p.lineTo(-tw * .5, ty * .8); p.quadTo(-tw * .46, ty, -tw * .2, ty); p.lineTo(tw * .2, ty); p.quadTo(tw * .46, ty, tw * .5, ty * .8); p.lineTo(tw * .42, 4); p.close()
    c.save(); c.translate(0, 0)
    if L.get("bare") is None: pass
    c.drawPath(p, fillp(L["top"])); c.save(); c.clipPath(p, True); c.drawRect(skia.Rect.MakeXYWH(-tw * .5, ty, tw * .22, tr * 1.1), fillp(shade(L["top"], .82)))
    if L.get("apron"): rect(c, -tw * .3, ty * .7, tw * .6, tr, "#F4F1EA", ow * .8, 6)
    if L.get("hood"): rect(c, -tw * .27, ty * .36, tw * .54, tr * .26, shade(L["top"], .85), ow * .7, k * 2)
    if L.get("tie"): poly(c, [(0, ty * .95), (tw * .1, ty * .6), (0, ty * .3), (-tw * .1, ty * .6)], L["tie"], ow * .7)
    c.restore(); c.drawPath(p, strokep(ow))
    if L.get("num"): c.save(); c.translate(0, ty * .5); c.scale(flip, 1); text(c, L["num"], 0, 0, min(tr * .5, tw * .8), "#FFFFFF", ow * 1.6); c.restore()
    if L.get("hood"): line(c, [(-tw * .1, ty * .98), (-tw * .12, ty * .72)], ow * .8, "#FFFFFF"); line(c, [(tw * .1, ty * .98), (tw * .12, ty * .75)], ow * .8, "#FFFFFF")
    if L.get("whistle"): line(c, [(-tw * .2, ty), (0, ty * .6), (tw * .2, ty)], ow * .7, "#FFFFFF"); circ(c, 0, ty * .57, k * 1.6, "#C9CDD8", ow * .7)
    c.restore()
    c.save(); c.translate(0, ty - r * .78); c.rotate(v[9]); circ(c, 0, r * .85, r * .3, shade(L["skin"], .85), ow, r * .3)
    tx, tyy = look_at; tx = max(-1, min(1, tx)) ; hair_back(c, L, r, ow, t)
    for s in (-1, 1): circ(c, s * r * .99, r * .1, r * .2, L["skin"], ow)
    hp = skia.Path(); hp.moveTo(0, -r * 1.02); hp.cubicTo(r * 1.25, -r * 1.05, r * 1.15, r * .55, r * .5, r * .92); hp.quadTo(0, r * 1.12, -r * .5, r * .92); hp.cubicTo(-r * 1.15, r * .55, -r * 1.25, -r * 1.05, 0, -r * 1.02); shape(c, hp, L["skin"], ow)
    face(c, L, r, ow, ex, tx, tyy, talk, t, seed); hair_front(c, L, r, ow, tx); m = c.getTotalMatrix(); c.restore()
    aw = 4.3 * k * (tw / (13 * k)) ** .5; al = min(body * .235, tr * .62) if inches < 100 else body * .22; al = max(al, tr * .5); hands = []
    for s, (u, f) in ((-1, v[0:2]), (1, v[2:4])):
        hx, hy = limb(c, s * tw * .43, ty * .84, u, f, al, al, aw, L["top"], L["skin"] if L.get("bare") else L["top"], ow); circ(c, hx, hy, aw * .68, L["skin"], ow)
        c.save(); c.translate(hx, hy); c.rotate(-f); line(c, [(s * -aw * .3, aw * .1), (s * -aw * .75, aw * .45)], aw * .42 + ow, INK); line(c, [(s * -aw * .3, aw * .1), (s * -aw * .75, aw * .45)], aw * .42 - ow * .3, L["skin"]); c.restore(); hands.append((hx, hy))
    if prop:
        c.save(); c.translate(*hands[1]); c.scale(flip, 1); prop(c, k * (tw / (13 * k))); c.restore()
    c.restore()
    return m
# --- hand props (origin = right hand, unit u = px per inch)
def ph_phone(c, u): rect(c, -3 * u, -9 * u, 6 * u, 10 * u, "#2B2B3A", u * .6, u); rect(c, -2.2 * u, -8 * u, 4.4 * u, 7.4 * u, "#8FD3FF", 0, u * .4)
def ph_mic(c, u): rect(c, -1.1 * u, -8 * u, 2.2 * u, 10 * u, "#3A3A4A", u * .5, u); circ(c, 0, -9 * u, 2.6 * u, "#B9BECC", u * .6)
def ph_tape(c, u): rect(c, -3 * u, -3 * u, 6 * u, 6 * u, "#E8453C", u * .6, u * 1.5); rect(c, -.8 * u, 2 * u, 1.6 * u, 16 * u, YEL, u * .4); [line(c, [(-.8 * u, (4 + i * 2) * u), (0, (4 + i * 2) * u)], u * .3) for i in range(7)]
def ph_clicker(c, u): circ(c, 0, 0, 3 * u, "#C9CDD8", u * .6); rect(c, -.8 * u, -5 * u, 1.6 * u, 2 * u, "#E8453C", u * .4)
def ph_paper(c, u): c.save(); c.rotate(-8); rect(c, -6 * u, -14 * u, 12 * u, 16 * u, "#FFFFFF", u * .5); [line(c, [(-4 * u, (-11 + i * 2.6) * u), ((4 - i % 2 * 2) * u, (-11 + i * 2.6) * u)], u * .5, "#8C8794") for i in range(5)]; c.restore()
def ph_ball(c, u): ball(c, 0, -5 * u, 6 * u, 0)
def ph_baby(c, u):
    circ(c, -3 * u, 0, 8 * u, "#BEE3F5", u * .6, 6 * u); circ(c, -3 * u, -6 * u, 5.4 * u, "#C99A5B", u * .6, 6.4 * u)
    for q in (-1, 1): circ(c, (-3 + q * 1.9) * u, -6.5 * u, .8 * u, INK, 0); line(c, [((-3 + q * 3) * u, -8.8 * u), ((-3 + q * 1) * u, -8 * u)], u * .5)
    line(c, [(-4.5 * u, -3 * u), (-3 * u, -3.8 * u), (-1.5 * u, -3 * u)], u * .5); [circ(c, (-3 + a) * u, b * u, .5 * u, "#8A6234", 0) for a, b in ((3, -9), (-3.5, -4), (1, -11))]
def ph_umbrella(c, u):
    line(c, [(0, 4 * u), (0, -30 * u)], u * 1.1); p = skia.Path(); p.moveTo(-24 * u, -26 * u); p.cubicTo(-22 * u, -48 * u, 22 * u, -48 * u, 24 * u, -26 * u); [p.quadTo((24 - 8 * i - 4) * u, -31 * u, (24 - 8 * i - 8) * u, -26 * u) for i in range(6)]; shape(c, p, YEL, u * .7)
def ph_mega(c, u): poly(c, [(0, -3 * u), (16 * u, -9 * u), (16 * u, 7 * u), (0, 2 * u)], "#E8453C", u * .6); rect(c, 15 * u, -10 * u, 3 * u, 18 * u, "#FFFFFF", u * .6, u)
def ball(c, x, y, r, rot):
    c.save(); c.translate(x, y); c.rotate(rot); circ(c, 0, 0, r, "#F2894B", r * .12); line(c, [(-r, 0), (r, 0)], r * .09); line(c, [(0, -r), (0, r)], r * .09)
    for q in (-1, 1): p = skia.Path(); p.moveTo(q * r * .72, -r * .7); p.quadTo(q * r * .2, 0, q * r * .72, r * .7); c.drawPath(p, strokep(r * .09))
    c.restore()

# ------------------------------------------------------------------ sets
def grad(c, a, b, y0=0, y1=H): c.drawRect(skia.Rect.MakeXYWH(-W, -H, 3 * W, 3 * H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [C(a), C(b)])))
def flat(c, col): c.drawRect(skia.Rect.MakeXYWH(-W, -H, 3 * W, 3 * H), fillp(col))
def floor(c, col, y=900, sw=6): c.drawRect(skia.Rect.MakeXYWH(-W, y, 3 * W, H), fillp(col)); line(c, [(-W, y), (2 * W, y)], sw)
def rays(c, a, b, t, cx=960, cy=560):
    flat(c, a); c.save(); c.translate(cx, cy); c.rotate(t * 6)
    p = skia.Path()
    for i in range(14): p.moveTo(0, 0); p.lineTo(cos(i * pi / 7) * 2400, sin(i * pi / 7) * 2400); p.lineTo(cos((i + .5) * pi / 7) * 2400, sin((i + .5) * pi / 7) * 2400); p.close()
    c.drawPath(p, fillp(b)); c.restore()
def window(c, x, y, w, h, sky="#8FD3F4", mount=False, eyes=0):
    rect(c, x, y, w, h, sky, 0); c.save(); c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    if mount:
        poly(c, [(x - 20, y + h), (x + w * .12, y + h * .55), (x + w * .3, y + h * .42), (x + w * .42, y + h * .2), (x + w * .6, y + h * .2), (x + w * .72, y + h * .45), (x + w * .9, y + h * .52), (x + w + 20, y + h)], "#7F95B8", 5)
    else: circ(c, x + w * .7, y + h * .3, w * .1, "#FFF3C4", 0)
    circ(c, x + w * .15, y + h * 1.05, w * .3, "#6FAF5A", 5); circ(c, x + w * .7, y + h * 1.15, w * .4, "#7DBB5A", 5); c.restore()
    rect(c, x, y, w, h, None, 9); line(c, [(x + w / 2, y), (x + w / 2, y + h)], 7); line(c, [(x, y + h / 2), (x + w, y + h / 2)], 7); rect(c, x - 16, y + h, w + 32, 18, "#F4F1EA", 6, 4)
def s_kitchen(c, t, night=False, **k):
    wall = "#4B4570" if night else "#F6D9A8"; flat(c, wall)
    for i in range(-3, 14): c.drawRect(skia.Rect.MakeXYWH(i * 170, 0, 70, 860), fillp(shade(wall, .95)))
    c.drawRect(skia.Rect.MakeXYWH(-W, -H, 3 * W, H + 60), fillp(shade(wall, .8))); line(c, [(-W, 60), (2 * W, 60)], 6); poly(c, [(610, 20), (650, 4), (712, 6), (742, 28), (706, 48), (640, 46)], shade(wall, 1.25), 5); line(c, [(630, 14), (720, 40)], 3)
    floor(c, "#5C4A78" if night else "#D98B5F", 860)
    for i in range(-4, 12): line(c, [(i * 240, 860), (i * 240 - 200 + i * 40, 1080)], 3, shade("#D98B5F", .75))
    window(c, 1160, 200, 380, 300, "#28305E" if night else "#8FD3F4", True)
    rect(c, 1010, 610, 860, 260, "#4FA39B"); rect(c, 990, 580, 900, 40, "#F4F1EA", 6, 6)
    for i in range(3): rect(c, 1040 + i * 280, 650, 240, 190, "#5DB5AC", 5, 8); circ(c, 1250 + i * 280, 745, 9, YEL, 4)
    rect(c, 1290, 520, 12, 60, "#B9BECC", 4); line(c, [(1296, 520), (1296, 490), (1350, 490), (1350, 520)], 12, "#B9BECC")
    rect(c, 1640, 480, 90, 100, "#E8453C", 6, 12); circ(c, 1800, 560, 34, "#7DBB5A", 5, 26); rect(c, 1560, 90, 330, 200, "#4FA39B", 6, 6); line(c, [(1725, 90), (1725, 290)], 5)
    # door + frame
    rect(c, 130, 170, 330, 692, "#3A2F55" if night else "#8E6B9E", 6); rect(c, 100, 140, 30, 722, "#F4F1EA", 6); rect(c, 460, 140, 34, 722, "#F4F1EA", 6); rect(c, 100, 120, 394, 34, "#F4F1EA", 6)
    for i in range(9): line(c, [(464, 800 - i * 42), (484, 800 - i * 42)], 4)
    if night: c.drawRect(skia.Rect.MakeXYWH(-W, -H, 3 * W, 3 * H), fillp("#141240", 60)); circ(c, 900, 130, 60, "#FFE9A0", 5, 36); line(c, [(900, 60), (900, 96)], 5); c.drawPath(_cone(900, 160), fillp("#FFE9A0", 50))
def _cone(x, y):
    p = skia.Path(); p.moveTo(x - 50, y); p.lineTo(x + 50, y); p.lineTo(x + 430, 1080); p.lineTo(x - 430, 1080); p.close(); return p
def s_bed(c, t, night=False, **k):
    wall = "#3E4A86" if night else "#A9D3E8"; flat(c, wall); floor(c, "#7A5A8C" if night else "#C98F63", 870)
    window(c, 760, 170, 340, 300, "#1D2350" if night else "#BDE8FA"); 
    for x, col, tx in ((250, "#E8453C", "DUNK"), (470, YEL, "#7")): c.save(); c.translate(x, 260); c.rotate(-4 if x < 300 else 3); rect(c, -80, -110, 160, 220, col, 6); text(c, tx, 0, 60, 44); ball(c, 0, -30, 44, 20); c.restore()
    rect(c, 1230, 640, 640, 170, "#E8453C", 7, 26); rect(c, 1220, 520, 40, 350, "#8A5A3C", 6, 8); rect(c, 1840, 600, 40, 270, "#8A5A3C", 6, 8); rect(c, 1260, 600, 190, 90, "#FFFFFF", 6, 30); rect(c, 1240, 790, 610, 50, "#8A5A3C", 6)
    rect(c, 1500, 230, 300, 24, "#8A5A3C", 5); circ(c, 1570, 196, 34, "#F2894B", 5); rect(c, 1640, 160, 40, 70, YEL, 5); rect(c, 1690, 176, 30, 54, "#3FA7A0", 5); rect(c, 1726, 150, 34, 80, "#6C4BD1", 5)
    c.drawOval(skia.Rect.MakeXYWH(420, 930, 760, 110), fillp("#6C4BD1" if night else "#F2894B")); c.drawOval(skia.Rect.MakeXYWH(420, 930, 760, 110), strokep(5))
def s_gym(c, t, crowd=False, dark=False, **k):
    flat(c, "#33305E" if crowd else "#F0D3A2")
    if crowd:
        for r in range(5):
            y = 170 + r * 105; c.drawRect(skia.Rect.MakeXYWH(-W, y + 20, 3 * W, 110), fillp(["#4A4480", "#3F3A72"][r % 2]))
            for i in range(-3, 30):
                q = i * 73 + (r % 2) * 36; s = r * 41 + i; j = abs(sin(t * 5 + s * 1.3)) * 9; col = CROWD_TOP[(s * 7) % 8]
                rect(c, q - 26, y + 8 - j, 52, 60, col, 4, 16); circ(c, q, y - 14 - j, 23, CROWD_SK[(s * 5) % 6], 4); c.drawArc(skia.Rect.MakeXYWH(q - 23, y - 38 - j, 46, 44), 180, 180, True, fillp(["#241722", "#6B3A24", "#D9A441", "#8C8794"][s % 4])); circ(c, q - 7, y - 12 - j, 3, INK, 0); circ(c, q + 7, y - 12 - j, 3, INK, 0)
    else:
        for i in range(-3, 12): line(c, [(i * 210, 0), (i * 210, 720)], 3, "#D9B985")
        for i in range(3): rect(c, 120 + i * 270, 90, 200, 120, "#BDE8FA", 6)
        c.save(); c.translate(1010, 130); rect(c, 0, 0, 330, 120, "#D8433B", 6, 8); text(c, "GO BEARS", 165, 60, 48); c.restore()
    c.drawRect(skia.Rect.MakeXYWH(-W, 700, 3 * W, 60), fillp("#D8433B")); line(c, [(-W, 700), (2 * W, 700)], 5); floor(c, "#E3A45F", 760)
    for i in range(-5, 14): line(c, [(i * 200, 760), (i * 200 + (i - 5) * 60, 1080)], 3, "#C98A48")
    line(c, [(-W, 985), (2 * W, 985)], 8, "#FFFFFF")
def hoop(c, x, y, s=1, flip=1, net=0):
    c.save(); c.translate(x, y); c.scale(s * flip, s); rect(c, 60, -10, 26, 1000 / s, "#5B6072", 6); rect(c, -10, -190, 70, 230, "#F7F7FA", 7, 4); rect(c, 0, -90, 40, 90, None, 7); line(c, [(-10, 0), (-140, 0)], 13, "#E8453C"); line(c, [(-10, -8), (-140, -8)], 3)
    for i in range(5): line(c, [(-20 - i * 28, 4), (-45 - i * 14 + net, 100)], 4, "#FFFFFF"); line(c, [(-132 + i * 28, 4), (-101 + i * 14 + net, 100)], 4, "#FFFFFF")
    c.restore()
def cloud(c, x, y, s, col="#FFFFFF", a=255):
    for dx, dy, r in ((-60, 0, 40), (-15, -25, 55), (40, -5, 45), (80, 8, 30)): circ(c, x + dx * s, y + dy * s, r * s, col, 0)
def house(c, x, y, s, col, roof, lit=False):
    c.save(); c.translate(x, y); c.scale(s, s); rect(c, -130, -200, 260, 200, col); poly(c, [(-155, -195), (0, -320), (155, -195)], roof); rect(c, -30, -110, 60, 110, "#8A5A3C", 6, 4); circ(c, 16, -52, 5, YEL, 2)
    for q in (-90, 90): rect(c, q - 28, -140, 56, 56, "#FFE9A0" if lit else "#BDE8FA", 5); line(c, [(q, -140), (q, -84)], 4)
    c.restore()
def s_street(c, t, tm="day", **k):
    a, b = dict(day=("#7CCBF2", "#D6F1FB"), dusk=("#F2894B", "#FAD48A"), night=("#1D2350", "#3E4A86"))[tm]; grad(c, a, b, 0, 800)
    if tm != "night": [cloud(c, (i * 640 + t * 14) % 2600 - 300, 150 + i % 2 * 90, 1.2) for i in range(4)]
    else: [circ(c, (i * 379) % 1920, (i * 131) % 420, 3, "#FFFFFF", 0) for i in range(40)]
    for i in range(-2, 7): circ(c, i * 380, 800, 230, shade("#6FAF5A", .6 if tm == "night" else 1), 0, 160)
    for i, x in enumerate((-190, 210, 610, 1010, 1410, 1810, 2210)): house(c, x, 830, 1.05, ["#F2C14E", "#E86A5C", "#8FC7E8", "#B7DBA0", "#E7A6C8", "#F2C14E", "#8FC7E8"][i], ["#8A4A3C", "#4B4570", "#D8433B"][i % 3], tm != "day")
    floor(c, "#B9BECC", 830); c.drawRect(skia.Rect.MakeXYWH(-W, 1000, 3 * W, 200), fillp("#5B6072")); line(c, [(-W, 1000), (2 * W, 1000)], 6)
    if tm == "night": c.drawRect(skia.Rect.MakeXYWH(-W, -H, 3 * W, 3 * H), fillp("#141240", 80))
def s_room(c, t, col="#BFE3D0", fl="#8FB5A0", item=None, **k):
    flat(c, col); floor(c, fl, 860); c.drawRect(skia.Rect.MakeXYWH(-W, 820, 3 * W, 40), fillp(shade(col, .85))); line(c, [(-W, 820), (2 * W, 820)], 4)
    if item == "dentist": emoji(c, "🦷", 420, 300, 190); rect(c, 1420, 180, 260, 180, "#FFFFFF"); text(c, "E F P", 1550, 240, 50, INK, 0); text(c, "FLOSS!", 1550, 310, 36, "#E8453C", 0); line(c, [(960, 0), (960, 120)], 10, "#8C8794"); circ(c, 960, 140, 80, "#FFF3C4", 6, 40)
    if item == "living": rect(c, 1240, 560, 520, 300, "#B26BD0", 7, 40); rect(c, 1200, 640, 90, 220, "#9A55B8", 7, 30); rect(c, 1710, 640, 90, 220, "#9A55B8", 7, 30); [rect(c, 180 + i * 230, 180 + i % 2 * 40, 160, 190, "#F4F1EA", 8) or emoji(c, "🐈🐕🐦"[i], 260 + i * 230, 275 + i % 2 * 40, 90) for i in range(3)]
    if item == "class": rect(c, 420, 130, 1080, 440, "#2F6F5B", 14); text(c, "x² + 3y = ???", 960, 280, 90, "#E9F5EE", 0); text(c, "√(lies)", 960, 430, 70, "#E9F5EE", 0)
    if item == "lab":
        rect(c, 300, 110, 1000, 640, "#FFFFFF", 12, 14)
def tower(c, x, w, h, col, i, y=1080, lit=.5, winc="#FFE9A0"):
    rect(c, x, y - h, w, h + 40, col, 5); n = max(2, int(w // 34)); r = random.Random(i)
    for a in range(n):
        for b in range(int(h // 46)):
            c.drawRect(skia.Rect.MakeXYWH(x + 12 + a * (w - 16) / n, y - h + 16 + b * 46, (w - 16) / n - 10, 24), fillp(winc if r.random() < lit else shade(col, .72)))
def s_city(c, t, tm="day", base=1080, near=True, hh=1., **k):
    a, b, f, n = dict(day=("#6FC3F0", "#E3F5FB", "#A8C4DE", "#7C8FC0"), sunset=("#7A3E8E", "#FAA45A", "#A85A86", "#5E3A78"), night=("#0F1338", "#33407E", "#27306A", "#1B2150"), dawn=("#8FB5E8", "#FBD5B0", "#B5A8D0", "#8C7FB5"))[tm]; grad(c, a, b, 0, 1000)
    if tm in ("day", "dawn", "sunset"): circ(c, 1500, 250 if tm == "day" else 620, 90, "#FFF3C4", 0); [cloud(c, (i * 560 + t * 12) % 2700 - 300, 130 + (i * 97) % 240, 1.3, "#FFFFFF" if tm != "sunset" else "#F2C0A0") for i in range(5)]
    else: [circ(c, (i * 379) % 1920, (i * 131) % 500, 3, "#FFFFFF", 0) for i in range(60)]
    r = random.Random(3)
    for i in range(-4, 22): h = r.uniform(140, 330) * hh; c.drawRect(skia.Rect.MakeXYWH(i * 120, base - h, 112, h + 200), fillp(f))
    if near:
        for i in range(-3, 14): tower(c, i * 185 + r.uniform(-15, 15), r.uniform(120, 160), r.uniform(80, 210) * hh, n if i % 2 else shade(n, 1.15), i, base, .7 if tm in ("night", "sunset") else .25)
def s_field(c, t, rain=True, tm="night", **k):
    s_city(c, t, tm, 560, False, .7) ; c.drawRect(skia.Rect.MakeXYWH(-W, 560, 3 * W, H), fillp("#2F6B4A" if tm == "night" else "#6FAF5A")); line(c, [(-W, 560), (2 * W, 560)], 6)
    for i in range(12):
        x = i * 260 - 480; line(c, [(960 + (x - 960) * .62, 560), (960 + (x - 960) * 1.5, 1080)], 6, "#DDE8E0", 170)
    for q in (-1, 1): x = 960 + q * 900; line(c, [(x, 560), (x, 260)], 16, "#5B6072"); rect(c, x - 70, 190, 140, 70, "#FFF3C4", 6, 6)
def rainfx(c, t, n=130, a=120):
    p = skia.Path()
    for i in range(n): x = (i * 197 + t * 260) % 2300 - 200; y = (i * 331 + t * 1700) % 1300 - 100; p.moveTo(x, y); p.lineTo(x + 7, y + 46)
    c.drawPath(p, strokep(3, "#BFD8FF", a))
def heli(c, x, y, s, t, flip=1, col="#4B5D3E"):
    c.save(); c.translate(x, y + sin(t * 3 + x) * 8); c.scale(s * flip, s); c.rotate(6); line(c, [(40, 0), (190, -20)], 22); line(c, [(40, 0), (190, -20)], 12, col); circ(c, 190, -24, 24, None, 5); circ(c, 0, 0, 74, col, 6, 48); p = skia.Path(); p.addArc(skia.Rect.MakeXYWH(-70, -40, 90, 76), 120, 170); p.close(); shape(c, p, "#BDE8FA", 5); line(c, [(0, -48), (0, -72)], 8); w = 150 * abs(cos(t * 40)) + 20; line(c, [(-w, -74), (w, -74)], 8, "#2B2B3A"); line(c, [(-50, 64), (50, 64)], 7); line(c, [(-26, 46), (-30, 64)], 6); line(c, [(26, 46), (30, 64)], 6); c.restore()
def car(c, x, y, s, col, t=0, flash=False):
    c.save(); c.translate(x, y); c.scale(s, s); poly(c, [(-70, -50), (-40, -92), (45, -92), (78, -50)], "#BDE8FA"); rect(c, -115, -55, 230, 50, col, 6, 16)
    for q in (-65, 65): circ(c, q, -6, 23, "#2B2B3A", 5); circ(c, q, -6, 9, "#B9BECC", 0)
    if flash and int(t * 5 + x) % 2: circ(c, -108, -34, 24, YEL, 0); circ(c, 108, -34, 24, "#FF6F61", 0)
    c.restore()
def confetti(c, t, n=90):
    for i in range(n):
        x = (i * 211 + sin(t * 2 + i) * 40) % 1960; y = (i * 137 + t * (180 + i % 5 * 40)) % 1160 - 40; c.save(); c.translate(x, y); c.rotate(t * 200 + i * 40); c.drawRect(skia.Rect.MakeXYWH(-9, -5, 18, 10), fillp(CROWD_TOP[i % 8])); c.restore()
def burst(c, x, y, r, t, col="#FFFFFF"):
    if t < 0 or t > .45: return
    k = t / .45
    for i in range(12): a = i * pi / 6 + .2; line(c, [(x + cos(a) * r * (.5 + k * .6), y + sin(a) * r * (.5 + k * .6)), (x + cos(a) * r * (.7 + k), y + sin(a) * r * (.7 + k))], 10 * (1 - k) + 1, col)
