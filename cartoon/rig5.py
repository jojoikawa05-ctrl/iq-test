"""Hero rig v5 from the dedicated ChatGPT rig sheet (parts5/).
Coordinates are in reference-figure pixels (figure ~1200 tall, feet at y=1200, centre x=185)."""
import math, os
import numpy as np
import skia
from PIL import Image
from rig import image_from_pil

HERE = os.path.dirname(os.path.abspath(__file__))
samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
def L(n):
    return Image.open(os.path.join(HERE, "parts5", n + ".png")).convert("RGBA")

class Part:
    """image + pivot (in image px) + scale + base rotation."""
    def __init__(self, im, pivot, s, rot0=0.0, flip=False):
        self.img = image_from_pil(im); self.pv = pivot; self.s = s; self.rot0 = rot0; self.flip = flip
        self.w, self.h = im.size
    def draw(self, c, alpha=1.0):
        c.save(); c.rotate(self.rot0); c.scale(-self.s if self.flip else self.s, self.s); c.translate(-self.pv[0], -self.pv[1])
        p = skia.Paint(AntiAlias=True); p.setAlphaf(alpha)
        c.drawImage(self.img, 0, 0, samp, p); c.restore()

def tc(im, dy=0):          # top centre
    a = np.array(im)[..., 3] > 128; ys = np.where(a.any(1))[0]; y = ys[0] + dy; xs = np.where(a[y])[0]
    return ((xs.min() + xs.max()) / 2, y)
def bc(im, dy=0):          # bottom centre
    a = np.array(im)[..., 3] > 128; ys = np.where(a.any(1))[0]; y = ys[-1] - dy; xs = np.where(a[y])[0]
    return ((xs.min() + xs.max()) / 2, y)

CX = 185.0
# ---------------------------------------------------------------- body parts
jacket = L("rig_71"); shirt = L("rig_70"); neck = L("rig_8"); belt = L("rig_16")
JS = 1.17
JACKET = Part(jacket, tc(jacket), JS); JACKET_TOP = 262
SHIRT = Part(shirt, tc(shirt), JS); SHIRT_TOP = 282
NECK = Part(neck, tc(neck), 0.62); NECK_TOP = 200
BELT = Part(belt, (belt.width / 2, belt.height / 2), 1.0); BELT_Y = 578

thigh = {"L": L("rig_15"), "R": L("rig_17")}; shin = {"L": L("rig_18"), "R": L("rig_19")}
TS, SS = 1.0, 0.92
THIGH = {k: Part(v, tc(v, 20), TS) for k, v in thigh.items()}
SHIN = {k: Part(v, tc(v, 40), SS) for k, v in shin.items()}
THIGH_LEN = {k: (np.array(v)[..., 3] > 128).any(1).nonzero()[0][-1] * TS - 20 * TS - 70 for k, v in thigh.items()}
HIP = {"L": (CX - 72, 590), "R": (CX + 72, 590)}

up = {"L": L("rig_9"), "R": L("rig_10")}; fore = {"L": L("rig_11"), "R": L("rig_12")}; hand0 = {"L": L("rig_13"), "R": L("rig_14")}
AS = 0.68
UPPER = {k: Part(v, tc(v, 34), AS) for k, v in up.items()}
UPPER_LEN = {k: ((np.array(v)[..., 3] > 128).any(1).nonzero()[0][-1] - 34 - 42) * AS for k, v in up.items()}
FORE = {k: Part(v, tc(v, 32), AS) for k, v in fore.items()}
FORE_LEN = {k: ((np.array(v)[..., 3] > 128).any(1).nonzero()[0][-1] - 32 - 6) * AS for k, v in fore.items()}
SHOULDER = {"L": (CX - 100, 312), "R": (CX + 100, 312)}

# hands: relaxed from the rig sheet (wrist at top) + gestures from the hand sheet (wrist at bottom)
HANDS = {("relax", k): Part(v, tc(v, 8), AS) for k, v in hand0.items()}
HS = 0.62
GEST = {"open": (0, 1), "wave": (2, 3), "fist": (4, 5), "one": (8, 9), "peace": (10, 11), "thumb": (16, 17)}
for g, (a, b) in GEST.items():
    for side, i in (("L", a), ("R", b)):
        im = L(f"hands_{i}")
        HANDS[(g, side)] = Part(im, bc(im, 6), HS, rot0=180)

# ---------------------------------------------------------------- head + face
head_blank = L("head_blank")
HEAD_S, HEAD_XY = 0.495, (52, 5)
NECK_PIVOT = (CX, 215)
EYE_C = {"L": (199.7, 271.3), "R": (344.7, 270.3)}           # in head image px
EYES = {
    "neutral": (0, 1), "surprised": (10, 12), "angry": (14, 16), "happy": (11, 13), "squint": (15, 17),
    "tired": (8, 9), "look2": (2, 3), "fear": (19, 21),
}
EYE_IMG = {k: (image_from_pil(L(f"eye_{a}")), image_from_pil(L(f"eye_{b}"))) for k, (a, b) in EYES.items()}
LID = (image_from_pil(L("eye_25")), image_from_pil(L("eye_26")))
EYE_S = 0.70
MOUTH_C = (274, 374)
MOUTHS = {"closed": 0, "O": 2, "mid": 3, "A": 4, "teeth": 5, "smile": 7, "E": 10, "smile_open": 9, "laugh": 11, "grin": 12, "frown": 13}
MOUTH_IMG = {k: image_from_pil(L(f"mouth_{i}")) for k, i in MOUTHS.items()}
MOUTH_S = 0.42
HEAD_IMG = image_from_pil(head_blank)

def _img_centered(c, img, x, y, s, ay=0.5):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawImage(img, -img.width() / 2, -img.height() * ay, samp, skia.Paint(AntiAlias=True)); c.restore()

def draw_head(c, eyes="neutral", mouth="closed", blink=False, look=(0, 0)):
    c.save(); c.translate(HEAD_XY[0], HEAD_XY[1]); c.scale(HEAD_S, HEAD_S)
    c.drawImage(HEAD_IMG, 0, 0, samp, skia.Paint(AntiAlias=True))
    for i, side in enumerate("LR"):
        ex, ey = EYE_C[side]
        if blink:
            # keep the brows of the neutral eye, close the lid
            img = EYE_IMG["neutral"][i]
            c.save(); c.clipRect(skia.Rect(ex - 70, ey - 80, ex + 70, ey - 22))
            _img_centered(c, img, ex, ey, EYE_S); c.restore()
            _img_centered(c, LID[i], ex, ey + 16, EYE_S)
        else:
            _img_centered(c, EYE_IMG[eyes][i], ex + look[0], ey + look[1], EYE_S)
    _img_centered(c, MOUTH_IMG[mouth], MOUTH_C[0], MOUTH_C[1], MOUTH_S, ay=0.35)
    c.restore()

# ---------------------------------------------------------------- body
def _arm(c, side, sh, el, wr, hand, part):
    """part='upper' (drawn behind the jacket) or 'lower' (forearm + hand, in front)."""
    sg = 1 if side == "L" else -1
    c.save(); c.translate(*SHOULDER[side]); c.rotate(sg * sh)
    if part == "upper":
        UPPER[side].draw(c)
    else:
        c.save(); c.translate(0, UPPER_LEN[side]); c.rotate(sg * el)
        FORE[side].draw(c)
        c.save(); c.translate(0, FORE_LEN[side]); c.rotate(sg * wr)
        HANDS[(hand, side)].draw(c)
        c.restore(); c.restore()
        c.save(); c.clipRect(skia.Rect(-80, UPPER_LEN[side] - 60, 80, UPPER_LEN[side] + 40)); UPPER[side].draw(c); c.restore()
    c.restore()

def _leg(c, side, hip, knee):
    sg = 1 if side == "L" else -1
    c.save(); c.translate(*HIP[side]); c.rotate(sg * hip)
    c.save(); c.clipRect(skia.Rect(-200, -100, 200, THIGH_LEN[side] + 28)); THIGH[side].draw(c); c.restore()
    c.save(); c.translate(0, THIGH_LEN[side]); c.rotate(sg * knee)
    c.clipRect(skia.Rect(-200, 4, 200, 900)); SHIN[side].draw(c); c.restore()
    c.restore()

def draw(c, p):
    """p keys: sL eL wL hL sR eR wR hR (deg; 0 = hanging, + = outward), hipL kneeL hipR kneeR,
    tilt, lean, breath, eyes, mouth, blink, look."""
    c.save(); c.translate(CX, 1200); c.rotate(p.get("lean", 0)); c.translate(-CX, -1200)
    _leg(c, "L", p.get("hipL", 2), p.get("kneeL", 0)); _leg(c, "R", p.get("hipR", 2), p.get("kneeR", 0))
    br = p.get("breath", 0.0)
    c.save(); c.translate(CX, 590); c.scale(1, 1 + 0.004 * br); c.translate(-CX, -590)
    c.save(); c.translate(CX, NECK_TOP); NECK.draw(c); c.restore()
    c.save(); c.translate(CX, SHIRT_TOP); SHIRT.draw(c); c.restore()
    c.save(); c.translate(CX, BELT_Y); BELT.draw(c); c.restore()
    for sd in "LR":
        _arm(c, sd, p.get("s" + sd, 6), p.get("e" + sd, 0), p.get("w" + sd, 0), p.get("h" + sd, "relax"), "upper")
    c.save(); c.translate(CX, JACKET_TOP); JACKET.draw(c); c.restore()
    c.save(); c.translate(*NECK_PIVOT); c.rotate(p.get("tilt", 0)); c.translate(-NECK_PIVOT[0], -NECK_PIVOT[1] + 1.5 * br)
    draw_head(c, p.get("eyes", "neutral"), p.get("mouth", "closed"), p.get("blink", False), p.get("look", (0, 0)))
    c.restore()
    for sd in "LR":
        _arm(c, sd, p.get("s" + sd, 6), p.get("e" + sd, 0), p.get("w" + sd, 0), p.get("h" + sd, "relax"), "lower")
    c.restore(); c.restore()

# ---------------------------------------------------------------- side walk cycle (8 drawn frames)
WALK = [image_from_pil(L(f"walk_{i}")) for i in range(8)]
WALK_FEET = []
for i in range(8):
    a = np.array(L(f"walk_{i}"))[..., 3] > 128
    WALK_FEET.append(a.any(1).nonzero()[0][-1])
def draw_walk(c, frame, height=1200):
    img = WALK[frame % 8]
    s = height / (WALK_FEET[0] - (np.array(L("walk_0"))[..., 3] > 128).any(1).nonzero()[0][0])
    c.save(); c.scale(s, s)
    c.drawImage(img, -img.width() / 2, -WALK_FEET[frame % 8], samp, skia.Paint(AntiAlias=True)); c.restore()
