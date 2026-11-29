"""Cut-out puppet built from the user's drawing: assets + drawing helpers."""
import json, math, os
import numpy as np
import skia
from PIL import Image
from rig import image_from_pil, paint, col

HERE = os.path.dirname(os.path.abspath(__file__))
rig = json.load(open(os.path.join(HERE, "parts3/rig.json")))
PV = {k: tuple(v) for k, v in rig["pivots"].items()}
BW, BH = rig["size"]
samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
def L(path):
    return Image.open(os.path.join(HERE, path)).convert("RGBA")
def sk(im):
    return image_from_pil(im)

# ---------------------------------------------------------------- heads (placed in body pixel space)
HS, HX, HY = 0.80, 74, -6                       # expression head scale/offset on the body
OFF = [(2, 0), (6, -2), (4, -2), (4, 0), (6, 0), (6, 0)]
def cut_neck(im):
    a = np.array(im); a[372:, :, 3] = 0
    for k, v in enumerate(np.linspace(1, 0, 12)):
        a[360 + k, :, 3] = (a[360 + k, :, 3] * v).astype(np.uint8)
    return Image.fromarray(a)
HEADS = {}
for i in range(6):
    HEADS[f"e{i}"] = (sk(cut_neck(L(f"parts2/expressions_{i}.png"))), HX + HS * (OFF[i][0] - OFF[0][0]), HY + HS * (OFF[i][1] - OFF[0][1]))
    HEADS[f"m{i}"] = (sk(cut_neck(L(f"parts2/mouths_{i}.png"))), HX - HS * OFF[0][0], HY)
EYES = [(186, 214, 30, 25), (280, 212, 27, 25)]      # in mouth-sheet coords
SKIN = (252, 205, 160)

TORSO = sk(L("parts3/torso.png"))
UP = {s: sk(L(f"parts3/upper{s}.png")) for s in "LR"}
LOW = {s: sk(L(f"parts3/lower{s}.png")) for s in "LR"}
# gesture forearm pieces from the hand sheet: (image, pivot at cuff, axis angle (deg, screen), scale)
def hand_piece(i, pivot, axis_to):
    im = L(f"parts2/hands_{i}.png")
    ang = math.degrees(math.atan2(axis_to[1] - pivot[1], axis_to[0] - pivot[0]))
    return sk(im), pivot, ang
POINT = hand_piece(2, (95, 318), (205, 140))
FIST = hand_piece(1, (100, 340), (128, 160))
GEST_SCALE = 0.62

def draw_piece(c, img, x=0, y=0):
    c.drawImage(img, x, y, samp, skia.Paint(AntiAlias=True))

def draw_arm(c, side, sh, el, gest):
    sgn = 1 if side == "L" else -1               # skia rotate(+) = clockwise; left arm outward = clockwise
    spx, spy = PV["shoulder" + side]; epx, epy = PV["elbow" + side]
    c.save(); c.translate(spx, spy); c.rotate(sgn * sh); c.translate(-spx, -spy)
    # shoulder joint filler (same jacket colour, hides the gap when the arm lifts)
    c.save(); c.translate(epx, epy); c.rotate(sgn * el)
    if gest == "idle":
        c.translate(-epx, -epy); draw_piece(c, LOW[side])
    else:
        img, pv, axis = POINT if gest == "point" else FIST
        # rotate the piece so its forearm axis points straight down (the hanging direction), mirror for left
        if sgn < 0:
            c.rotate(90 - axis)
        else:
            c.rotate(axis - 90); c.scale(-1, 1)
        c.scale(GEST_SCALE, GEST_SCALE); c.translate(-pv[0], -pv[1])
        draw_piece(c, img)
    c.restore()
    draw_piece(c, UP[side])
    c.restore()


def draw_body(c, ang, gL, gR, head_img, tilt, breath=0.0, lean=0.0, blink=0.0, head_key="m0"):
    hipx, hipy = BW / 2, 760
    c.save(); c.translate(hipx, hipy); c.rotate(lean); c.scale(1.0, 1 + 0.004 * breath); c.translate(-hipx, -hipy)
    draw_piece(c, TORSO)
    img, hx, hy = HEADS[head_key]
    npx, npy = BW / 2 + 4, rig["neck_y"]
    c.save(); c.translate(npx, npy - 2 * breath); c.rotate(tilt); c.translate(-npx, -npy)
    c.save(); c.translate(hx, hy); c.scale(HS, HS); draw_piece(c, img)
    if blink > 0.05 and (head_key.startswith("m") or head_key in ("e0", "e1", "e4")):
        ox = OFF[int(head_key[1])][0] - OFF[0][0] if head_key.startswith("e") else -OFF[0][0]
        for ex, ey, rx, ry in EYES:
            ex += ox
            lid = skia.Rect(ex - rx - 4, ey - ry - 6, ex + rx + 4, ey - ry - 6 + (2 * ry + 10) * blink)
            c.drawRect(lid, paint(col(*SKIN)))
            c.drawLine(ex - rx, lid.bottom(), ex + rx, lid.bottom() - 2, paint(col(30, 20, 24), 6))
    c.restore(); c.restore()
    draw_arm(c, "L", ang["sL"], ang["eL"], gL)
    draw_arm(c, "R", ang["sR"], ang["eR"], gR)
    c.restore()
