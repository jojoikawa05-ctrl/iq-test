"""Green-screen key + split sheets into separate sprites."""
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

def key(path):
    im = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    m = np.maximum(r, b)
    green = (g - m)                      # how much greener than the other channels
    alpha = np.clip(1 - (green - 40) / 80, 0, 1)    # soft edge
    # despill: pull green down to the max of r/b on edge pixels
    g2 = np.where(green > 0, np.minimum(g, m + 6), g)
    out = np.dstack([r, g2, b, alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")

def split(img, min_area=4000, join=8):
    a = np.array(img)[..., 3] > 40
    lab, n = ndimage.label(ndimage.binary_dilation(a, iterations=join))
    parts = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        area = (lab[sl] == i).sum()
        if area < min_area:
            continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        crop = np.array(img)[y0:y1, x0:x1].copy()
        crop[..., 3] = crop[..., 3] * (lab[y0:y1, x0:x1] == i)
        parts.append(((y0, x0), Image.fromarray(crop, "RGBA")))
    # reading order: rows then columns
    parts.sort(key=lambda p: (round(p[0][0] / 200), p[0][1]))
    return parts

if __name__ == "__main__":
    body = key("ref2/body.png"); body.crop(body.getbbox()).save("parts2/body_idle.png"); print("body", body.getbbox())
    for name, join in (("expressions", 10), ("mouths", 10), ("hands", 10), ("poses", 6)):
        ps = split(key(f"ref2/{name}.png"), join=join)
        print(name, len(ps), [(p[0], p[1].size) for p in ps])
        for i, (pos, im) in enumerate(ps):
            im.save(f"parts2/{name}_{i}.png")
