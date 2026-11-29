#!/usr/bin/env python3
"""Cut the user's full-body ChatGPT drawing into a jointed cut-out puppet.
Outputs parts3/*.png and parts3/rig.json (pivots in body pixel coords)."""
import json, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "parts3")
os.makedirs(OUT, exist_ok=True)
body = np.array(Image.open(os.path.join(HERE, "parts2/body_idle.png")).convert("RGBA"))
Hh, Ww = body.shape[:2]
A = body[..., 3] > 128
bright = (body[..., :3].max(axis=2) > 62) & A
lab, n = ndimage.label(bright)

def comps_at(points):
    return {int(lab[y, x]) for x, y in points if lab[y, x] > 0}

# seed points inside each region (body px): sleeve, cuff, forearm, watch, hand
UPPER_L = comps_at([(60, 450)])
LOWER_L = comps_at([(57, 628), (57, 689), (37, 745), (64, 813)])
UPPER_R = comps_at([(400, 480)])
LOWER_R = comps_at([(404, 634), (395, 600), (405, 762)])

def mask_of(ids, grow=4, close=6):
    m = np.isin(lab, list(ids))
    m = ndimage.binary_closing(m, iterations=close)
    m = ndimage.binary_fill_holes(m)
    return ndimage.binary_dilation(m, iterations=grow) & A

uL, lL, uR, lR = mask_of(UPPER_L), mask_of(LOWER_L), mask_of(UPPER_R), mask_of(LOWER_R)

PIV = {"shoulderL": (76, 366), "elbowL": (60, 590), "shoulderR": (386, 372), "elbowR": (402, 596)}

def disk(c, r):
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    return (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= r * r

def save(mask, name):
    im = body.copy()
    im[..., 3] = np.where(mask, im[..., 3], 0)
    Image.fromarray(im).save(os.path.join(OUT, name))

# lower arms get a cap of sleeve above the elbow so the joint never opens
lL_cap = lL | (disk(PIV["elbowL"], 44) & uL)
lR_cap = lR | (disk(PIV["elbowR"], 44) & uR)
# shoulder caps: a round piece of the jacket shoulder rides with the upper arm
uL_cap = uL | (disk((PIV["shoulderL"][0] + 14, PIV["shoulderL"][1] + 10), 46) & A)
uR_cap = uR | (disk((PIV["shoulderR"][0] - 14, PIV["shoulderR"][1] + 10), 46) & A)
save(uL_cap, "upperL.png"); save(lL_cap, "lowerL.png")
save(uR_cap, "upperR.png"); save(lR_cap, "lowerR.png")

# torso: remove arms, then patch the holes they leave in the trousers / jacket edge
torso_m = A & ~(uL | lL | uR | lR)
arms = uL | lL | uR | lR
near = ndimage.binary_dilation(arms, iterations=12)
dark = body[..., :3].max(axis=2) < 75
removed = near & dark & torso_m
torso_m &= ~removed                                  # drop arm outline remnants (hooks, curls)
tl, tn = ndimage.label(torso_m)                    # keep only the main body (drop leftover outline bits)
sizes = ndimage.sum(torso_m, tl, range(1, tn + 1))
torso_m = tl == (1 + int(np.argmax(sizes)))
t = body.copy()
t[..., 3] = np.where(torso_m, t[..., 3], 0)
PANTS = np.array([34, 29, 32, 255], np.uint8)
for y in range(Hh):
    xs = np.where(torso_m[y])[0]
    if len(xs) < 2:
        continue
    row = torso_m[y, xs[0]:xs[-1] + 1]
    gaps = np.where(~row)[0] + xs[0]
    if len(gaps) and y > 640 and len(gaps) < 70:   # small holes inside the trousers silhouette
        t[y, gaps] = PANTS
        torso_m[y, gaps] = True
# rebuild the trouser silhouette where hands used to overlap it (notches)
rows = range(560, 1000)
xl = {y: (np.where(torso_m[y])[0].min() if torso_m[y].any() else None) for y in rows}
xr = {y: (np.where(torso_m[y])[0].max() if torso_m[y].any() else None) for y in rows}
for y in rows:
    if xl[y] is None or y < 640:
        continue
    win = [xl[k] for k in range(max(560, y - 70), min(999, y + 70)) if xl.get(k) is not None]
    winr = [xr[k] for k in range(max(560, y - 70), min(999, y + 70)) if xr.get(k) is not None]
    # trousers widen downward: target edge = straight line through the window's outermost points
    tl_ = int(np.percentile(win, 8)); tr_ = int(np.percentile(winr, 92))
    if tl_ < xl[y]:
        t[y, tl_:xl[y]] = PANTS; torso_m[y, tl_:xl[y]] = True
    if tr_ > xr[y]:
        t[y, xr[y] + 1:tr_ + 1] = PANTS; torso_m[y, xr[y] + 1:tr_ + 1] = True
t[..., 3] = np.where(torso_m, 255, 0).astype(np.uint8) * (body[..., 3] > 0 | torso_m)
t[..., 3] = np.where(torso_m, 255, 0).astype(np.uint8)
# re-ink the edge where the arms were cut away
edge = torso_m & ~ndimage.binary_erosion(torso_m, iterations=3) & ndimage.binary_dilation(arms | removed, iterations=4)
t[edge] = np.array([28, 18, 22, 255], np.uint8)
# head cut: drop everything above the neck line (expression heads replace it)
NECK_Y = 272
t[:NECK_Y - 8, :, 3] = 0
for k, a in enumerate(np.linspace(0, 1, 8)):
    t[NECK_Y - 8 + k, :, 3] = (t[NECK_Y - 8 + k, :, 3] * a).astype(np.uint8)
Image.fromarray(t).save(os.path.join(OUT, "torso.png"))

# idle head (for scale reference)
hd = body.copy(); hd[NECK_Y + 30:, :, 3] = 0
Image.fromarray(hd).crop((0, 0, Ww, NECK_Y + 30)).save(os.path.join(OUT, "head_idle.png"))

json.dump({"pivots": PIV, "neck_y": NECK_Y, "size": [Ww, Hh]}, open(os.path.join(OUT, "rig.json"), "w"), indent=1)
print("parts written", UPPER_L, LOWER_L, UPPER_R, LOWER_R)
