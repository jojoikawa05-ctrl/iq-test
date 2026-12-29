"""Burn captions: one short phrase at a time, the spoken word lit. python short1_text.py frames_in frames_out [first last]; SHORT=short2 for the second short"""
import sys, os, numpy as np; a = sys.argv[1:]; from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = os.path.dirname(os.path.abspath(__file__)); NAME = os.environ.get("SHORT", "short1") + ".py"; src = open(os.path.join(H, NAME)).read().split("\nimport idol, cast")[0]; sys.argv = ["x", "none"]; ns = dict(__name__="plan", __file__=os.path.join(H, NAME)); exec(src, ns)
F = lambda s: ImageFont.truetype(os.path.join(H, "../../assets/fonts/Montserrat-Black.otf"), s); COL = dict(n="#FFFFFF", kai="#FFD23F", mina="#FF8CCB", leo="#5CF0E2", ruby="#8CF0AE", mom="#C9B8FF"); Y = dict(sorry=1300, alone=1330, why=1370, truth=1370, gym=1400, mom=1545, sing=1530)
def chunks(ln):
    w = ns["LINES"][ln][1].split(); x = np.abs(ns["voice"](ln)); d = ns["D_"][ln]; e = np.convolve(x, np.ones(1200) / 1200, "same"); c = np.cumsum(np.where(e > .012, 1., .15)); c /= c[-1]; L = np.array([len(q) + 1.5 + 2 * (q[-1] in ".?!,") for q in w], float); b = np.concatenate([[0], np.cumsum(L) / L.sum()]); T = np.interp(b, c, np.arange(len(x)) / ns["SR"]); out = []; cur = []
    for i, q in enumerate(w):
        cur.append((q, T[i], T[i + 1]))
        if q[-1] in ".?!" or sum(len(z[0]) + 1 for z in cur) > 13 or len(cur) == 3: out.append(cur); cur = []
    if cur: out.append(cur)
    return out
EV = []
for sh, dur, l in ns["SH"]:
    end = ns["START"][sh] + dur  # a caption never runs into the next shot
    for ln, t in l:
        c = chunks(ln)
        for i, q in enumerate(c): t0 = ns["START"][sh] + t; EV.append((t0 + q[0][1], min(end, t0 + (c[i + 1][0][1] if i + 1 < len(c) else q[-1][2] + .22)), q, t0, COL[ns["LINES"][ln][0]], ns.get("CAP", Y).get(sh, 1400)))
EV.sort(key=lambda e: e[0]); EV = [(e[0], min([e[1]] + [q[0] for q in EV[i + 1:i + 2]])) + e[2:] for i, e in enumerate(EV)] # one phrase on screen at a time
def draw(im, t):
    for t0, t1, q, base, col, y in EV:
        if not t0 <= t < t1: continue
        k = min(1, (t - t0) / .09); s = int(88 * (.82 + .18 * k + .05 * np.sin(np.pi * k))); words = [z[0].upper() for z in q]; f = F(s)
        while f.getlength(" ".join(words)) > 860: s -= 3; f = F(s)
        W = f.getlength(" ".join(words)); x = 540 - W / 2; lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); px = x
        for w in words: d.text((px, y + 7), w, font=f, fill="#1A1433", stroke_width=13, stroke_fill="#1A1433", anchor="lm"); px += f.getlength(w + " ")
        px = x
        for w, z in zip(words, q): on = z[1] <= t - base; d.text((px, y), w, font=f, fill=col if on or len(q) == 1 else "#FFFFFF", stroke_width=0, anchor="lm"); px += f.getlength(w + " ")
        im.paste(lay, (0, 0), lay)
    return im
if __name__ == "__main__":
    os.makedirs(a[1], exist_ok=True); i0, i1 = (int(a[2]), int(a[3])) if len(a) > 2 else (0, round(ns["TOTAL"] * 24))
    for i in range(i0, i1): im = Image.open(os.path.join(a[0], "f%04d.png" % i)).convert("RGB").resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.4, 55, 2)); draw(im, i / 24).save(os.path.join(a[1], "f%04d.png" % i), compress_level=1)
