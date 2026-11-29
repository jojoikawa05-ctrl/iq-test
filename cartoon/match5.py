"""Place every part exactly onto the assembled reference figure via masked template matching."""
import json
import numpy as np
from PIL import Image
from scipy.signal import fftconvolve

def arr(im):
    a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255.0
    return a[..., :3], (a[..., 3] > 0.5).astype(np.float32)

def match(part, ref, scales, region=None, ds=2):
    """returns (score, scale, x, y) of part's top-left in ref pixel coords."""
    R, Ra = arr(ref.resize((ref.width // ds, ref.height // ds), Image.BILINEAR))
    best = None
    for s in scales:
        p = part.resize((max(2, int(part.width * s / ds)), max(2, int(part.height * s / ds))), Image.BILINEAR)
        T, Tw = arr(p)
        if T.shape[0] >= R.shape[0] or T.shape[1] >= R.shape[1]:
            continue
        Tw2 = Tw[::-1, ::-1]
        num = np.zeros((R.shape[0] - T.shape[0] + 1, R.shape[1] - T.shape[1] + 1))
        for ch in range(3):
            Rc = R[..., ch]; Tc = (T[..., ch] * Tw)[::-1, ::-1]
            a = fftconvolve(Rc ** 2, Tw2, mode="valid")
            b = fftconvolve(Rc, Tc, mode="valid")
            num += a - 2 * b + (T[..., ch] ** 2 * Tw).sum()
        # penalty where reference is transparent but part is opaque
        miss = fftconvolve(1 - Ra, Tw2, mode="valid")
        score = (num + 3.0 * miss) / Tw.sum()
        if region is not None:
            x0, y0, x1, y1 = [v // ds for v in region]
            mask = np.full(score.shape, np.inf)
            mask[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 0
            score = score + mask
        iy, ix = np.unravel_index(np.argmin(score), score.shape)
        cand = (float(score[iy, ix]), s, ix * ds, iy * ds)
        if best is None or cand[0] < best[0]:
            best = cand
    return best

if __name__ == "__main__":
    ref = Image.open("parts5/rig_0.png")
    # anatomical search regions (top-left of part, ref px): x0, y0, x1, y1
    REG = {"1": (0, 0, 200, 120), "2": (60, 0, 260, 160), "3": (0, 0, 260, 160), "4": (0, 0, 200, 220), "5": (120, 0, 330, 220),
           "6": (20, 0, 260, 160), "8": (100, 140, 260, 260), "70": (60, 160, 260, 330), "71": (0, 160, 260, 330),
           "9": (0, 220, 120, 400), "10": (200, 220, 340, 400), "11": (0, 330, 120, 520), "12": (200, 330, 340, 520),
           "13": (0, 440, 120, 650), "14": (200, 440, 340, 650), "16": (60, 500, 260, 640),
           "15": (0, 520, 170, 780), "17": (130, 520, 300, 780), "18": (0, 680, 170, 1000), "19": (130, 680, 300, 1000)}
    res = {}
    for k, reg in REG.items():
        part = Image.open(f"parts5/rig_{k}.png")
        coarse = match(part, ref, [0.78], ds=2, region=reg)
        fine = match(part, ref, [0.77, 0.78, 0.79], ds=1,
                     region=(coarse[2] - 8, coarse[3] - 8, coarse[2] + 8, coarse[3] + 8))
        res[k] = [float(fine[0]), float(fine[1]), int(fine[2]), int(fine[3])]
        print(k, [round(v, 3) for v in res[k]])
    json.dump(res, open("parts5/placement.json", "w"), indent=1)
