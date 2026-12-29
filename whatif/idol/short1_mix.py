"""Voices, cartoon sounds, music for short1. python short1_mix.py out.wav"""
import sys; out = sys.argv[1]; sys.argv = ["x", "none"]; import wave, numpy as np, re, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "short1.py")).read().split("\nimport idol, cast")[0]; ns = dict(__name__="plan", __file__=os.path.abspath(__file__)); exec(src, ns); voice, SH, START, AT, D_, TOTAL, LINES = (ns[k] for k in ("voice", "SH", "START", "AT", "D_", "TOTAL", "LINES"))
SR = 48000; T = TOTAL; n = int(SR * T); r = np.random.RandomState(1); M, V_, X = (np.zeros(n + SR * 3) for _ in range(3)); tt = lambda d: np.arange(int(d * SR)) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(b, t, x, g=1.): i = max(0, int(t * SR)); b[i:i + len(x)] += (x * g)[:max(0, len(b) - i)]
at = {ln: START[s] + t for s, _, l in SH for ln, t in l}
for ln, t in at.items():
    x = voice(ln); x = np.interp(np.arange(len(x) * 2) / 2, np.arange(len(x)), x); x = x / np.sqrt((x[np.abs(x) > .02] ** 2).mean()) * .12
    if LINES[ln][0] == "mom": f = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / SR); f[(q < 380) | (q > 3200)] = 0; x = np.tanh(np.fft.irfft(f, len(x)) * 9) * .16
    if ln in ("alone", "sorry"): e = np.zeros(len(x) + SR); [e.__setitem__(slice(k, k + len(x)), e[k:k + len(x)] + x * g) for k, g in ((0, 1), (int(.16 * SR), .16), (int(.33 * SR), .08))]; x = e
    put(V_, t, x)
def pluck(f, d=.35): t = tt(d); return (np.sin(2 * np.pi * f * t) + .35 * np.sin(8 * np.pi * f * t) * np.exp(-t * 30)) * np.exp(-t * 13)
def slide(a, b, d, vib=0): t = tt(d); f = a * (b / a) ** (t / d) * (1 + vib * np.sin(2 * np.pi * 17 * t)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, (d - t) * 25) * np.minimum(1, t * 80)
def pop(): t = tt(.12); return np.sin(2 * np.pi * np.cumsum(260 + 900 * np.exp(-t * 60)) / SR) * np.exp(-t * 32)
def noise(d, k): x = np.convolve(r.normal(0, 1, int(d * SR)), np.hanning(k) / np.hanning(k).sum(), "same"); return x / np.abs(x).max()
def thud(lo=70, d=.35): t = tt(d); return np.sin(2 * np.pi * np.cumsum(lo + 130 * np.exp(-t * 40)) / SR) * np.exp(-t * 5 / d) + noise(d, 5) * np.exp(-t * 60) * .3
def boom(): t = tt(1.4); return np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-t * 14)) / SR) * np.exp(-t * 3) + noise(1.4, 160) * np.exp(-t * 4) * .7
def whoosh(d, k=40): return noise(d, k) * np.sin(np.pi * tt(d) / d) ** 2
def stars(t, up=0): [put(X, t + i * .09, pluck(hz(m + up), .3), .30) for i, m in enumerate((88, 91, 95, 91, 96))]
def grow(t, k=1., big=0): put(X, t - .22, slide(220, 160, .2), .14); put(X, t, slide(240 / k, 980 / k, .34 + .3 * big, .03), .30); put(X, t + .02, pop(), .55); put(X, t, whoosh(.5 + .5 * big, 30), .4); big and put(X, t + .05, boom(), .8)
G = dict(pop=START["pop"] + .30, shoes=at["shoes"] + D_["shoes"] + .20, gym=at["veg"] + D_["veg"] + .15, mom=at["clean"] + D_["clean"] + .12, yard=at["angel"] + D_["angel"] + .10, fine=at["fine"] + D_["fine"] + .05, okay=at["okay"] + D_["okay"] + .32)
grow(G["pop"]); grow(G["shoes"], .8); put(X, G["shoes"] + .14, thud(), 1.); stars(G["shoes"] + .24); grow(G["gym"], .9); [put(X, G["gym"] + .12 + i * .13, pluck(hz(76 - i), .4) + .5 * np.sin(2 * np.pi * 640 * tt(.4)) * np.exp(-tt(.4) * 18), .35 - .08 * i) for i in range(4)]; grow(G["mom"], 1.1); grow(G["yard"], 1.6, 1); grow(G["fine"], 2.0, 1); put(X, G["fine"] + .3, whoosh(1.1, 60), .7); grow(G["okay"], .75); stars(G["okay"] + .5, -5)
put(X, .55, boom(), .9); put(X, at["lie1"] + D_["lie1"] * .45, slide(900, 1500, .10), .12); put(X, at["fine"] + .3, slide(900, 1500, .10), .12); [put(X, START["mom"] - .02 + i * .07, np.sin(2 * np.pi * (1320 if i % 2 else 1050) * tt(.07)), .10) for i in range(4)]; f0 = START["fall"]; put(X, f0 - .3, pop(), .4); put(X, f0, slide(1500, 180, ns["LEN"]["fall"], .02), .16); put(X, f0, whoosh(1.3, 26), .6); put(X, START["okay"], thud(80), .9); put(X, START["okay"] + .02, whoosh(.3, 20), .4)
# music: bouncy plucks; soft pad up in the clouds; back to plucks
B = 60 / 120 / 2; tune = [60, 67, 64, 67, 57, 64, 60, 64, 65, 69, 72, 69, 55, 62, 59, 62]; S0, S1 = START["alone"], START["okay"]
for k in range(int(T / B)):
    t = k * B
    if S0 - .1 < t < S1 or any(-.12 < t - g < .5 for g in G.values()): continue
    put(M, t, pluck(hz(tune[k % 16])), .5); k % 4 == 0 and put(M, t, pluck(hz(tune[k % 16] - 12), .5), .8); k % 4 == 2 and put(M, t, np.diff(r.normal(0, 1, int(.05 * SR)), prepend=0) * np.exp(-tt(.05) * 90), .14)
    if k % 8 == 0: t_ = tt(.25); put(M, t, np.sin(2 * np.pi * np.cumsum(48 + 90 * np.exp(-t_ * 34)) / SR) * np.exp(-t_ * 12), .8)
L = S1 - S0 - ns["LEN"]["fall"]; W = np.zeros(int((L + .4) * SR)); t = np.arange(len(W)) / SR
for j, c in enumerate(((57, 64, 69, 72), (53, 60, 69, 72), (60, 67, 72, 76), (55, 62, 71, 74))):
    a, d = j * L / 4, L / 4 + .5; e = np.clip((t - a) / .5, 0, 1) * np.clip((a + d - t) / .5, 0, 1); [np.add(W, np.sin(2 * np.pi * hz(m) * t * q) * e * .10, out=W) for m in c for q in (1, 1.003)]
put(M, S0, W, 1.); [put(M, S0 + .5 + i * .62, pluck(hz(m), .9), .35) for i, m in enumerate((84, 81, 79, 76, 81, 79, 76, 72, 74, 76, 79, 83)) if .5 + i * .62 < L]
e = np.convolve(np.abs(V_), np.ones(3600) / 3600, "same"); M *= 1 - .5 * np.clip(e / .04, 0, 1); X *= 1 - .35 * np.clip(e / .04, 0, 1); y = (V_ * 2.6 + X * .5 + M * .20)[:n]; y[-1200:] *= np.linspace(1, 0, 1200); y = np.tanh(y * 1.1); y *= .9 / np.abs(y).max()
w = wave.open(out, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype("<i2").tobytes()); w.close(); print("mix", round(T, 2), "voice/music dB", round(20 * np.log10(np.sqrt((V_[:n][e[:n] > .02] ** 2).mean()) * 2.6 / (np.sqrt((M[:n][e[:n] > .02] ** 2).mean()) * .20)), 1))
