"""Proper cut-out rig built from separately drawn parts (parts4/).
World units = torso image pixels. Feet at y = FOOT_Y in torso space."""
import math, os
import numpy as np
import skia
from PIL import Image
from rig import image_from_pil, paint, col

HERE = os.path.dirname(os.path.abspath(__file__))
samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
def L(n):
    return Image.open(os.path.join(HERE, "parts4", n + ".png")).convert("RGBA")

def lowest_center(im):
    a = np.array(im)[..., 3] > 128
    ys = np.where(a.any(axis=1))[0]
    y = ys[-1]
    xs = np.where(a[y - 6])[0]
    return (xs.min() + xs.max()) / 2, y

def top_center(im, dy=0):
    a = np.array(im)[..., 3] > 128
    ys = np.where(a.any(axis=1))[0]
    y = ys[0] + dy
    xs = np.where(a[y])[0]
    return (xs.min() + xs.max()) / 2, y

class Part:
    def __init__(self, im, pivot, scale=1.0, rot0=0.0):
        self.img = image_from_pil(im)
        self.pivot, self.s, self.rot0 = pivot, scale, rot0
        self.w, self.h = im.size
    def draw(self, c):
        c.save(); c.rotate(self.rot0); c.scale(self.s, self.s); c.translate(-self.pivot[0], -self.pivot[1])
        c.drawImage(self.img, 0, 0, samp, skia.Paint(AntiAlias=True))
        c.restore()

# ---------------------------------------------------------------- parts
torso_im = L("torso_0")
TORSO = Part(torso_im, (0, 0))
TW, TH = torso_im.size
NECK = top_center(torso_im, 30)                 # where the head sits
SHOULDER = {"L": (128, 250), "R": (TW - 128, 250)}
HIP = (TW / 2, 985)

legs_im = L("legs_0")
LEG_S = 1.12
LEGS = Part(legs_im, top_center(legs_im, 0), LEG_S)

heads = {k: L(f"head_{i}") for i, k in enumerate(("smile", "blank"))}
HEAD_S = 0.9
HEAD = {k: Part(im, lowest_center(im), HEAD_S) for k, im in heads.items()}
lids = [L(f"heads_{i}") for i in range(1, 5)]

ARM_S = 1.0
up_ims = {"L": L("arms_0"), "R": L("arms_1")}
UPPER = {s: Part(im, top_center(im, 45), ARM_S) for s, im in up_ims.items()}
UPPER_LEN = {s: (im.size[1] - 45 - 50) for s, im in up_ims.items()}   # shoulder -> elbow (part px)
fore_full = {"L": L("arms_2"), "R": L("arms_3")}
WRIST_Y = 345
def cut_forearm(im):
    a = np.array(im); a[WRIST_Y + 14:, :, 3] = 0
    return Image.fromarray(a)
FORE = {s: Part(cut_forearm(im), top_center(im, 40), ARM_S) for s, im in fore_full.items()}
FORE_RELAXED = {s: Part(im, top_center(im, 40), ARM_S) for s, im in fore_full.items()}
FORE_LEN = {s: WRIST_Y - top_center(im, 40)[1] for s, im in fore_full.items()}

# hands (left/right pairs), all pointing down with wrist at the top unless noted
HAND_IDX = {"relax": (0, 1), "fist": (2, 3), "point": (4, 5), "open": (6, 7), "thumb": (8, 9), "hip": (10, 11)}
HANDS = {}
for k, (a, b) in HAND_IDX.items():
    for side, i in (("L", a), ("R", b)):
        im = L(f"hands_{i}")
        if k in ("open", "thumb"):                     # wrist at the bottom: flip pivot, rotate 180
            HANDS[(k, side)] = Part(im, lowest_center(im), ARM_S, rot0=180)
        else:
            HANDS[(k, side)] = Part(im, top_center(im, 6), ARM_S)

# ---------------------------------------------------------------- drawing
def draw_arm(c, side, sh, el, wr, hand):
    """sh/el/wr: degrees. 0 = hanging straight down. Positive = swing outward (away from body)."""
    sg = 1 if side == "L" else -1
    sx, sy = SHOULDER[side]
    c.save(); c.translate(sx, sy); c.rotate(sg * sh)
    c.save(); c.translate(0, UPPER_LEN[side] * ARM_S); c.rotate(sg * el)
    if hand == "relax":
        FORE_RELAXED[side].draw(c)
    else:
        FORE[side].draw(c)
        c.save(); c.translate(0, FORE_LEN[side] * ARM_S); c.rotate(sg * wr)
        HANDS[(hand, side)].draw(c)
        c.restore()
    c.restore()
    UPPER[side].draw(c)                         # upper sleeve on top hides the elbow joint
    c.restore()

def draw(c, p):
    """p: dict with sL eL wL hL sR eR wR hR head tilt lean breath lid mouth(img key or None)."""
    c.save(); c.translate(*HIP); c.rotate(p.get("lean", 0)); c.translate(-HIP[0], -HIP[1])
    c.save(); c.translate(HIP[0], HIP[1] - 20); LEGS.draw(c); c.restore()
    TORSO.draw(c)
    # head
    c.save(); c.translate(NECK[0], NECK[1] - 2 * p.get("breath", 0)); c.rotate(p.get("tilt", 0))
    talking = p.get("mouth_i") is not None
    HEAD["blank" if (talking or p.get("blink")) else "smile"].draw(c)
    draw_face_extras(c, p)
    c.restore()
    draw_arm(c, "L", p.get("sL", 4), p.get("eL", 0), p.get("wL", 0), p.get("hL", "relax"))
    draw_arm(c, "R", p.get("sR", 4), p.get("eR", 0), p.get("wR", 0), p.get("hR", "relax"))
    c.restore()

FOOT_Y = HIP[1] - 20 + (legs_im.size[1] - top_center(legs_im, 0)[1]) * LEG_S

# ---------------------------------------------------------------- face extras (head_1 = blank mouth)
HP = HEAD["blank"].pivot
def head_off(x, y):
    return ((x - HP[0]) * HEAD_S, (y - HP[1]) * HEAD_S)
MOUTH_AT = head_off(410, 575)
EYE_AT = [head_off(300, 432), head_off(478, 432)]
_m = [Image.open(os.path.join(HERE, "parts", f"mouth_{i}.png")).convert("RGBA") for i in range(7)]
MOUTHS = [image_from_pil(m) for m in _m]
MOUTH_S = 1.35 * HEAD_S
LIDS = [image_from_pil(lids[2]), image_from_pil(lids[3])]
LID_S = 1.2 * HEAD_S

def draw_face_extras(c, p):
    if p.get("mouth_i") is not None:
        img = MOUTHS[p["mouth_i"]]
        c.save(); c.translate(*MOUTH_AT); c.scale(MOUTH_S, MOUTH_S)
        c.drawImage(img, -img.width() / 2, -img.height() / 3, samp, skia.Paint(AntiAlias=True)); c.restore()
    if p.get("blink"):
        for (ex, ey), img in zip(EYE_AT, LIDS):
            c.save(); c.translate(ex, ey); c.scale(LID_S, LID_S)
            c.drawImage(img, -img.width() / 2, -img.height() / 2, samp, skia.Paint(AntiAlias=True)); c.restore()
