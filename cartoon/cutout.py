"""Cut parts out of the hero sheet: flood-fill background from the crop border -> alpha."""
import numpy as np
from PIL import Image, ImageFilter
from collections import deque

SHEET = Image.open("ref/hero_sheet.png").convert("RGB")

def cut(box, tol=18, top_limit=0, crop=True):
    im = np.array(SHEET.crop(box)).astype(int)
    h, w, _ = im.shape
    bgmask = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        q.append((0, x)); q.append((h - 1, x))
    for y in range(h):
        q.append((y, 0)); q.append((y, w - 1))
    ref = np.array([248, 233, 225])
    def isbg(y, x):
        p = im[y, x]
        # pale background or its slightly darker panel / drop shadow tones
        return p.min() > 205 and abs(p - ref).max() < 45
    while q:
        y, x = q.popleft()
        if bgmask[y, x] or not isbg(y, x):
            continue
        bgmask[y, x] = True
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not bgmask[ny, nx]:
                q.append((ny, nx))
    # also key out enclosed pockets of background colour (e.g. between hair strands)
    from scipy import ndimage
    d = np.abs(im - ref).max(axis=2)
    pocket = (d < 22) & (im.min(axis=2) > 205) & ~bgmask
    lab, n = ndimage.label(pocket)
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        cy = (sl[0].start + sl[0].stop) / 2
        if cy < top_limit:
            bgmask |= lab == i
    alpha = Image.fromarray(((~bgmask) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
    out = Image.fromarray(im.astype(np.uint8)).convert("RGBA")
    out.putalpha(alpha)
    return out.crop(out.getbbox()) if crop else out

if __name__ == "__main__":
    import os
    os.makedirs("parts", exist_ok=True)
    cut((0, 0, 330, 925), top_limit=70, crop=False).save("parts/body_full.png")
    for i in range(8):
        r, cidx = divmod(i, 4)
        x0, y0 = 940 + cidx * 183, r * 210
        cut((x0 + 2, y0 + 2, x0 + 181, y0 + 208), top_limit=55, crop=False).save(f"parts/head_{i}.png")
    for i, x in enumerate(range(340, 1240, 128)):
        pass
    print("ok")
