"""Natural-motion character rig: springs (follow-through / overlap), 2-bone IK legs with
planted feet, anticipation + squash/stretch jumps, idle weight shift, speech head nods.

Usage: kid = Kid2(...); set targets with kid.set(t, dur, **params) and kid.jump(t, h);
then call kid.step(t) once per frame in order, and kid.draw(canvas).
"""
import math
import skia
from rig import (Track, paint, col, outlined_circle, outlined_rrect, OUTLINE, SKIN, HAIR, smooth, clamp, Kid)

DT = 1 / 30

class Spring:
    def __init__(self, x, k=120.0, zeta=0.55):
        self.x, self.v, self.k = x, 0.0, k
        self.c = 2 * math.sqrt(k) * zeta

    def update(self, target, dt=DT, sub=4):
        h = dt / sub
        for _ in range(sub):
            a = self.k * (target - self.x) - self.c * self.v
            self.v += a * h
            self.x += self.v * h
        return self.x


def two_bone_ik(hx, hy, fx, fy, l1, l2, bend):
    dx, dy = fx - hx, fy - hy
    d = max(1e-3, min(math.hypot(dx, dy), l1 + l2 - 0.5))
    a = math.atan2(dy, dx)
    cos_h = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    ang = a - bend * math.acos(cos_h)
    kx, ky = hx + l1 * math.cos(ang), hy + l1 * math.sin(ang)
    # recompute foot on reachable circle
    fx2, fy2 = hx + d * math.cos(a), hy + d * math.sin(a)
    return kx, ky, fx2, fy2


def seg(c, x0, y0, x1, y1, width, fill, ow=7):
    c.drawLine(x0, y0, x1, y1, paint(OUTLINE, width + ow))
    c.drawLine(x0, y0, x1, y1, paint(fill, width))


class Kid2:
    TARGETS = dict(x=0.0, torso=0.0, head=0.0, lsh=8.0, lel=10.0, rsh=-8.0, rel=-10.0,
                   brow=0.0, eyes=1.0, look_x=0.0, look_y=0.0, smile=0.6, surprise=0.0, blush=0.4, face=0.0)
    STIFF = dict(lsh=(110, 0.5), rsh=(110, 0.5), lel=(70, 0.42), rel=(70, 0.42), head=(80, 0.55),
                 torso=(90, 0.6), look_x=(260, 0.8), look_y=(260, 0.8))

    def __init__(self, ground=1000.0, scale=1.2, shirt=col(43, 179, 192), pants=col(48, 63, 120), seed=1):
        self.tr = {k: Track(v) for k, v in self.TARGETS.items()}
        self.sp = {k: Spring(self.TARGETS[k], *self.STIFF[k]) for k in self.STIFF}
        self.ground, self.s, self.shirt, self.pants = ground, scale, shirt, pants
        self.jumps = []                       # (t0, height)
        self.mouth = lambda t: 0.0
        self.blinks = []
        self.tuft = Spring(0.0, 60, 0.25)
        self.root_y = Spring(0.0, 160, 0.5)
        self.squash = Spring(1.0, 140, 0.35)
        self.walk_amt = Spring(0.0, 30, 1.0)
        self.prev_x = None
        self.prev_vy = 0.0
        self.dir = 1
        self.S = 170.0                        # stride (world px per full cycle)
        self.state = {}
        self.sacc = Spring(0.0, 400, 0.9)
        self.sacc_t = 0.0
        self.seed = seed

    def set(self, t, dur=0.35, **kw):
        for k, v in kw.items():
            self.tr[k].to(t, v, dur)

    def jump(self, t, h=60):
        self.jumps.append((t, h))

    # -------------------------------------------------------------- jump curve
    def _jump(self, t):
        """returns (y offset (negative=up), squash target)"""
        for t0, h in self.jumps:
            u = t - t0
            if 0 <= u < 0.18:                                  # anticipation crouch
                k = smooth(u / 0.18)
                return 26 * k, 1 - 0.12 * k
            if 0.18 <= u < 0.18 + 0.5:                         # airborne
                k = (u - 0.18) / 0.5
                return 26 * (1 - k) * 0 - h * math.sin(math.pi * k), 1.10 if k < 0.5 else 1.03
            if 0.68 <= u < 0.86:                               # landing squash
                k = (u - 0.68) / 0.18
                return 18 * math.sin(math.pi * k), 1 - 0.14 * math.sin(math.pi * k)
        return 0.0, 1.0

    # -------------------------------------------------------------- simulation
    def step(self, t):
        T = {k: tr.at(t) for k, tr in self.tr.items()}
        x = T["x"]
        vx = 0.0 if self.prev_x is None else (x - self.prev_x) / DT
        self.prev_x = x
        if abs(vx) > 5:
            self.dir = 1 if vx > 0 else -1
        walk = self.walk_amt.update(min(1.0, abs(vx) / 230.0))
        walk = clamp(walk)
        ph = 2 * math.pi * x / self.S

        # idle weight shift + breathing
        idle = 1 - walk
        sway = math.sin(t * 0.9 + self.seed) * idle
        breath = math.sin(t * 2.3)
        jy, sq = self._jump(t)
        ry = self.root_y.update(jy)
        vy = (ry - self.state.get("ry", 0.0)) / DT
        acc_y = (vy - self.prev_vy) / DT
        self.prev_vy = vy
        squash = self.squash.update(sq)

        # speech nod
        m = self.mouth(t)
        nod = 5 * (m - self.mouth(t - 0.12))

        # arm targets (+ walk swing, + secondary from vertical motion)
        swing = 15 * walk * math.sin(ph)
        fly = clamp(-vy * 0.04, -25, 25)
        tgt = dict(lsh=T["lsh"] + swing + fly, rsh=T["rsh"] + swing - fly,
                   lel=T["lel"] + 6 * walk * math.sin(ph - 0.6), rel=T["rel"] + 6 * walk * math.sin(ph - 0.6),
                   head=T["head"] + 2.2 * math.sin(t * 0.7 + 1.3) * idle + nod * 8 - 3 * walk * math.sin(2 * ph),
                   torso=T["torso"] + 2.2 * sway + 3 * walk * math.sin(ph) * -1,
                   look_x=T["look_x"], look_y=T["look_y"])
        out = {k: self.sp[k].update(tgt[k]) for k in self.sp}
        # elbows drag behind shoulders (overlap)
        out["lel"] -= 0.12 * self.sp["lsh"].v * DT * 10
        out["rel"] -= 0.12 * self.sp["rsh"].v * DT * 10
        # hair tuft reacts to head + vertical acceleration
        tuft = self.tuft.update(-self.sp["head"].v * 0.25 + clamp(acc_y * 0.004, -30, 30))

        # eye saccades
        if t - self.sacc_t > 1.3 + 0.7 * math.sin(t * 3.1 + self.seed):
            self.sacc_t = t
            self.sacc_target = 0.25 * math.sin(t * 7.3 + self.seed)
        sacc = self.sacc.update(getattr(self, "sacc_target", 0.0))

        # blink
        eyes = T["eyes"]
        for b in self.blinks:
            if b <= t < b + 0.16:
                eyes *= abs((t - b) / 0.08 - 1)

        hip_y = self.ground - 160 * self.s + ry - 6 * walk * abs(math.cos(ph)) + breath * 0.6
        hip_x = x + 5 * sway
        # feet
        feet = []
        for side, off in ((-1, 0.0), (1, 0.5)):
            idle_fx = x + side * 34 * self.s
            u = (x / self.S + off) % 1.0
            n = math.floor(x / self.S + off)
            if u < 0.5:
                wfx = (n + 0.25 - off) * self.S
                lift = 0.0
            else:
                s_ = smooth((u - 0.5) / 0.5)
                a0 = (n + 0.25 - off) * self.S
                wfx = a0 + s_ * self.S
                lift = math.sin(math.pi * s_) * 34 * self.s
            fx = idle_fx * (1 - walk) + (wfx + side * 36 * self.s) * walk
            fy = self.ground - lift * walk + min(0.0, ry) * 0.85  # feet leave ground when airborne
            feet.append((fx, fy))
        self.state = dict(x=x, ry=ry, hip_x=hip_x, hip_y=hip_y, feet=feet, squash=squash, breath=breath,
                          tuft=tuft, sacc=sacc, eyes=eyes, mouth=m, walk=walk, T=T, **out)
        return self.state

    # -------------------------------------------------------------- drawing
    def head_pos(self):
        st = self.state
        return st["hip_x"], st["hip_y"] - 300 * self.s

    def draw(self, c):
        st, s = self.state, self.s
        T = st["T"]
        hx, hy = st["hip_x"], st["hip_y"]
        # shadow (stays on ground, shrinks when airborne)
        k = 1 + st["ry"] / 300
        c.drawOval(skia.Rect(hx - 100 * s * k, self.ground - 14, hx + 100 * s * k, self.ground + 14), paint(col(0, 0, 0, 45)))
        # legs (IK, world space)
        l1, l2 = 80 * s, 76 * s
        for side, (fx, fy) in zip((-1, 1), st["feet"]):
            ox = hx + side * 30 * s
            kx, ky, fx2, fy2 = two_bone_ik(ox, hy, fx, fy - 12 * s, l1, l2, -self.dir if st["walk"] > 0.2 else side * 0.3)
            seg(c, ox, hy, kx, ky, 34 * s, self.pants)
            seg(c, kx, ky, fx2, fy2, 30 * s, SKIN)
            sx = fx2 + (self.dir * 10 if st["walk"] > 0.2 else side * 8) * s
            outlined_rrect(c, sx - 28 * s, fy2 - 6 * s, sx + 28 * s, fy2 + 20 * s, 12 * s, col(235, 85, 70))
        # upper body in local space (squash/stretch around hips)
        c.save(); c.translate(hx, hy); c.scale(s, s)
        sq = st["squash"]
        c.scale(1 / math.sqrt(sq), sq)
        c.rotate(st["torso"])
        by = -158 + st["breath"] * 2
        outlined_rrect(c, -62, -40, 62, 22, 20, self.pants)
        outlined_rrect(c, -66, by, 66, -18, 40, self.shirt)
        c.drawLine(-25, by + 10, 0, by + 36, paint(col(255, 255, 255), 8))
        c.drawLine(25, by + 10, 0, by + 36, paint(col(255, 255, 255), 8))
        for side, sh_a, el in ((-1, st["lsh"], st["lel"]), (1, st["rsh"], st["rel"])):
            sx, sy = side * 58, by + 22 + st["breath"] * -1
            r1 = math.radians(sh_a)
            ex, ey = sx - math.sin(r1) * 66, sy + math.cos(r1) * 66
            r2 = math.radians(sh_a + el)
            wx, wy = ex - math.sin(r2) * 60, ey + math.cos(r2) * 60
            seg(c, sx, sy, ex, ey, 28, self.shirt)
            seg(c, ex, ey, wx, wy, 24, SKIN)
            outlined_circle(c, wx, wy, 17, SKIN)
        c.save(); c.translate(0, by + 4); c.rotate(st["head"])
        P = dict(T); P.update(eyes=st["eyes"], mouth=st["mouth"], tuft=st["tuft"], look_x=st["look_x"] + st["sacc"], look_y=st["look_y"])
        Kid._head(self, c, P)
        c.restore(); c.restore()


