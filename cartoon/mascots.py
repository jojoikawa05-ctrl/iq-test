"""Three charismatic mascot concepts for IQuarium, drawn in code (Skia):
A) Finn 2.0 - cocky genius fish with a tilted graduation cap, big eyes, thick brows, toothy grin
B) Puff - pufferfish who inflates with spikes when shocked
C) Octo - professor octopus with a monocle and 8 expressive arms
Each draw(c, mood) with mood in neutral|smug|wink|shock|laugh."""
import math
import skia
from fin import P, path, C

LINE = C(32, 24, 44)
LID = [C(255, 160, 60)]

def fill(c, pth, color, w=7, shader=None):
    p = P(color=color if color is not None else C(255, 255, 255))
    if shader is not None:
        p.setShader(shader)
    c.drawPath(pth, p); c.drawPath(pth, P(w))

def grad(y0, y1, a, b):
    return skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [a, b])

def eye(c, x, y, r, mood, side, iris=C(40, 150, 190), look=(0.15, 0.05)):
    if mood == "laugh" or (mood == "wink" and side == 1):
        c.drawPath(path([(x - r * 0.8, y + 6), (x, y - r * 0.55), (x + r * 0.8, y + 6)], close=False), P(9))
        return
    ry = r * (1.15 if mood == "shock" else 1.0)
    e = skia.Rect(x - r, y - ry, x + r, y + ry)
    c.drawOval(e, P(color=C(255, 255, 255)))
    c.save(); c.clipRRect(skia.RRect.MakeOval(e), True)
    ir = r * (0.38 if mood == "shock" else 0.66)
    ix, iy = x + look[0] * r, y + look[1] * r
    c.drawCircle(ix, iy, ir, P(color=iris)); c.drawCircle(ix, iy, ir * 0.55, P(color=C(14, 12, 24)))
    c.drawCircle(ix - ir * 0.35, iy - ir * 0.4, ir * 0.32, P(color=C(255, 255, 255)))
    c.drawCircle(ix + ir * 0.3, iy + ir * 0.35, ir * 0.12, P(color=C(255, 255, 255)))
    if mood == "smug":       # heavy half-lid = confident look
        c.drawRect(skia.Rect(x - r - 2, y - ry - 2, x + r + 2, y - ry * 0.05), P(color=C(0, 0, 0, 0)))
    c.restore()
    if mood == "smug":
        lid = skia.Path(); lid.addArc(e, 180, 180); lid.close()
        c.save(); c.clipRect(skia.Rect(x - r - 3, y - ry - 3, x + r + 3, y - ry * 0.1)); c.drawOval(e, P(color=LID[0])); c.restore()
        c.drawLine(x - r, y - ry * 0.1, x + r, y - ry * 0.1, P(8))
    c.drawOval(e, P(5))

def brows(c, xs, y, mood, w=12):
    for i, x in enumerate(xs):
        side = -1 if i == 0 else 1
        if mood == "shock":
            pts = [(x - 26, y - 14), (x, y - 26), (x + 26, y - 14)]
        elif mood == "smug":
            up = 16 if side == 1 else 0
            pts = [(x - 26, y - up), (x, y - 10 - up), (x + 26, y - 4 - up)]
        elif mood == "wink":
            pts = [(x - 26, y - (14 if side < 0 else -4)), (x, y - (24 if side < 0 else 0)), (x + 26, y - (14 if side < 0 else -4))]
        else:
            pts = [(x - 26, y), (x, y - 10), (x + 26, y - 2)]
        c.drawPath(path(pts, close=False), P(w))

def mouth(c, x, y, mood, s=1.0):
    def opened(w, h, teeth=True):
        pth = path([(x - w, y), (x - w * 0.6, y + h), (x + w * 0.6, y + h), (x + w, y), (x, y - 4)], t=0.65)
        c.drawPath(pth, P(color=C(110, 26, 48))); c.save(); c.clipPath(pth, True)
        if teeth:
            c.drawRect(skia.Rect(x - w, y - 8, x + w, y + 9), P(color=C(255, 255, 255)))
        c.drawOval(skia.Rect(x - w * 0.6, y + h * 0.5, x + w * 0.6, y + h * 1.3), P(color=C(250, 120, 130))); c.restore()
        c.drawPath(pth, P(6))
    if mood == "laugh":
        opened(40 * s, 46 * s)
    elif mood == "shock":
        opened(16 * s, 36 * s, teeth=False)
    elif mood in ("smug", "wink"):          # lopsided toothy grin
        pth = path([(x - 34 * s, y + 4), (x - 10 * s, y + 18 * s), (x + 30 * s, y + 8 * s), (x + 40 * s, y - 14 * s), (x, y + 2)], t=0.6)
        c.drawPath(pth, P(color=C(255, 255, 255))); c.drawPath(pth, P(6))
        c.drawLine(x - 8 * s, y + 4, x - 6 * s, y + 15 * s, P(3)); c.drawLine(x + 14 * s, y + 2, x + 15 * s, y + 12 * s, P(3))
    else:
        c.drawPath(path([(x - 28 * s, y), (x, y + 18 * s), (x + 28 * s, y - 4)], close=False), P(7))

# ------------------------------------------------------------------ A) Finn 2.0
def finn2(c, mood):
    O, OD, Y = C(255, 140, 50), C(232, 90, 40), C(255, 236, 190)
    c.save()
    tail = path([(-150, 0), (-250, -110), (-290, -100), (-250, 0), (-290, 100), (-250, 110)], t=0.6)
    fill(c, tail, O)
    body = path([(200, 30), (170, -120), (40, -190), (-110, -150), (-175, -20), (-130, 120), (20, 180), (160, 130)], t=0.78)
    fill(c, body, None, 8, grad(-190, 180, C(255, 176, 70), C(255, 110, 45)))
    c.save(); c.clipPath(body, True)
    c.drawOval(skia.Rect(-120, 60, 210, 260), P(color=Y))
    c.drawPath(path([(-60, -200), (-20, -200), (-5, 0), (-25, 200), (-65, 200), (-45, 0)]), P(color=C(255, 252, 245)))
    c.drawOval(skia.Rect(40, -165, 150, -120), P(color=C(255, 255, 255), alpha=0.35))
    c.restore(); c.drawPath(body, P(8))
    LID[0] = C(255, 160, 60)
    eye(c, 50, -40, 52, mood, -1); eye(c, 145, -34, 46, mood, 1)
    for x, y, r in ((50, -40, 52), (145, -34, 46)):
        c.drawCircle(x, y, r + 12, P(7, C(40, 34, 60)))
    c.drawLine(98, -46, 104, -46, P(7, C(40, 34, 60)))
    if mood != "shock":   # lens glint
        c.drawLine(15, -78, 30, -92, P(6, C(255, 255, 255)))
    brows(c, (50, 145), -108, mood)
    mouth(c, 120, 70, mood)
    c.drawOval(skia.Rect(10, 40, 62, 62), P(color=C(255, 100, 110), alpha=0.5))
    fin = path([(40, 90), (0, 150), (-60, 175), (-50, 130)], t=0.6); fill(c, fin, OD, 6)
    # tilted graduation cap
    c.save(); c.translate(40, -185); c.rotate(-14)
    fill(c, path([(-70, 0), (70, 0), (60, 40), (-60, 40)], t=0.1), C(40, 34, 60), 6)
    fill(c, path([(-130, -10), (0, -55), (130, -10), (0, 35)], t=0.05), C(52, 44, 76), 6)
    c.drawLine(0, -10, 105, 20, P(5, C(255, 214, 10))); c.drawCircle(108, 55, 10, P(color=C(255, 214, 10)))
    c.drawLine(105, 20, 108, 50, P(5, C(255, 214, 10)))
    c.restore()
    c.restore()

# ------------------------------------------------------------------ B) Puff the pufferfish
def puff(c, mood):
    big = mood == "shock"
    R = 175 if big else 140
    body = C(255, 214, 90)
    if big:
        for k in range(18):
            a = k / 18 * math.tau
            sp = path([(math.cos(a - 0.08) * R, math.sin(a - 0.08) * R), (math.cos(a) * (R + 50), math.sin(a) * (R + 50)),
                       (math.cos(a + 0.08) * R, math.sin(a + 0.08) * R)], t=0.1)
            fill(c, sp, C(255, 190, 70), 5)
    tail = path([(-R + 10, 0), (-R - 80, -70), (-R - 60, 0), (-R - 80, 70)], t=0.5); fill(c, tail, C(255, 170, 60))
    b = skia.Path(); b.addOval(skia.Rect(-R, -R * 0.95, R, R * 0.95))
    fill(c, b, None, 8, grad(-R, R, C(255, 226, 110), C(255, 180, 60)))
    c.save(); c.clipPath(b, True); c.drawOval(skia.Rect(-R, R * 0.2, R, R * 1.6), P(color=C(255, 248, 220)))
    for x, y in ((-70, -90), (-20, -110), (30, -95), (-90, -40), (90, -70)):
        c.drawCircle(x, y, 9, P(color=C(200, 140, 40)))
    c.restore(); c.drawPath(b, P(8))
    LID[0] = C(255, 220, 100)
    eye(c, 10, -20, 46, mood, -1, iris=C(90, 70, 40)); eye(c, 95, -18, 40, mood, 1, iris=C(90, 70, 40))
    brows(c, (10, 95), -82, mood, 11)
    mouth(c, 70, 60, mood, 0.85)
    c.drawOval(skia.Rect(-40, 25, 0, 45), P(color=C(255, 110, 110), alpha=0.5))
    # backwards cap
    c.save(); c.translate(-10, -R * 0.85); c.rotate(-8)
    fill(c, path([(-95, 30), (-80, -40), (0, -70), (80, -40), (95, 30)], t=0.6), C(220, 50, 70), 6)
    fill(c, path([(-95, 25), (-170, 30), (-160, 50), (-90, 45)], t=0.4), C(190, 30, 50), 5)
    c.drawCircle(0, -68, 10, P(color=C(255, 255, 255))); c.restore()

# ------------------------------------------------------------------ C) Professor Octo
def octo(c, mood):
    P1, P2 = C(160, 90, 220), C(120, 60, 180)
    poses = {"neutral": [10, 25, 40, -10, -25, -40, 60, -60], "smug": [10, 25, 40, -10, -25, -120, 60, -60],
             "wink": [10, 25, 40, -10, -150, -40, 60, -60], "shock": [60, 80, 100, -60, -80, -100, 120, -120],
             "laugh": [30, 50, 70, -30, -50, -70, 90, -90]}[mood]
    for k, a in enumerate(poses):           # 8 curly arms
        bx = -100 + k * 28
        ang = math.radians(a)
        pts = [(bx, 60)]
        for j in range(1, 6):
            L = j * 48
            curl = math.sin(j * 0.9 + k) * 22
            pts.append((bx + math.sin(ang) * L + curl, 60 + math.cos(ang) * L * (1 if abs(a) < 110 else -0.6)))
        pth = path(pts, close=False)
        c.drawPath(pth, P(34, LINE)); c.drawPath(pth, P(24, P1 if k % 2 else P2))
    head = path([(0, -230), (120, -180), (150, -40), (110, 70), (-110, 70), (-150, -40), (-120, -180)], t=0.75)
    fill(c, head, None, 8, grad(-230, 70, C(186, 120, 240), C(130, 70, 200)))
    for x, y, r in ((-70, -150, 14), (80, -170, 10), (-110, -60, 9), (100, -90, 12)):
        c.drawCircle(x, y, r, P(color=C(210, 160, 250)))
    LID[0] = C(170, 110, 230)
    eye(c, -45, -40, 44, mood, -1, iris=C(60, 170, 110)); eye(c, 50, -40, 44, mood, 1, iris=C(60, 170, 110))
    if mood != "laugh":                     # monocle on the right eye
        c.drawCircle(50, -40, 56, P(7, C(255, 200, 60)))
        c.drawPath(path([(100, -10), (130, 60), (120, 130)], close=False), P(4, C(255, 200, 60)))
    brows(c, (-45, 50), -100, mood, 11)
    mouth(c, 5, 30, mood, 0.8)
    # bow tie
    c.save(); c.translate(0, 80)
    fill(c, path([(0, 0), (-50, -26), (-50, 26)], t=0.2), C(230, 60, 80), 5); fill(c, path([(0, 0), (50, -26), (50, 26)], t=0.2), C(230, 60, 80), 5)
    c.drawCircle(0, 0, 12, P(color=C(200, 40, 60))); c.drawCircle(0, 0, 12, P(5)); c.restore()
