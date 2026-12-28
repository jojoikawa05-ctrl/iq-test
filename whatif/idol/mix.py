"""Voices + cartoon sounds + a light plucky tune for lie.py. python mix.py out.wav"""
import sys, wave, numpy as np, lie
SR = 48000; T = lie.TOTAL; n = int(SR * T); M = np.zeros(n + SR * 2); V_ = np.zeros_like(M); X = np.zeros_like(M); r = np.random.RandomState(1); tt = lambda d: np.arange(int(d * SR)) / SR
def put(b, t, x, g=1.): i = int(t * SR); b[i:i + len(x)] += (x * g)[:max(0, len(b) - i)]
for name, d, L in lie.SH:
    for ln, t in L: x = lie.voice(ln); x = np.interp(np.arange(int(len(x) * 2)) / 2, np.arange(len(x)), x); put(V_, lie.START[name] + t, x, 1.)
def pluck(f, d=.35): t = tt(d); return (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 30)) * np.exp(-t * 13)
hz = lambda m: 440 * 2 ** ((m - 69) / 12); P = lie.START["pop"] + .42; B = 60 / 112 / 2; tune = [60, 67, 64, 67, 57, 64, 60, 64, 65, 69, 72, 69, 55, 62, 59, 62]; k = 0
while k * B < T - .3:
    t = k * B
    if not (P - .15 < t < P + 1.1): put(M, t, pluck(hz(tune[k % 16])), .5); k % 4 == 0 and put(M, t, pluck(hz(tune[k % 16] - 12), .5), .7); k % 4 == 2 and put(M, t, np.diff(r.normal(0, 1, int(.05 * SR)), prepend=0) * np.exp(-tt(.05) * 90), .12)
    k += 1
def slide(a, b, d, vib=0): t = tt(d); f = a * (b / a) ** (t / d) * (1 + vib * np.sin(2 * np.pi * 17 * t)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, (d - t) * 25) * np.minimum(1, t * 80)
def pop_(): t = tt(.12); return np.sin(2 * np.pi * np.cumsum(260 + 900 * np.exp(-t * 60)) / SR) * np.exp(-t * 32)
def thud(): t = tt(.35); return np.sin(2 * np.pi * np.cumsum(70 + 130 * np.exp(-t * 40)) / SR) * np.exp(-t * 14) + r.normal(0, .3, len(t)) * np.exp(-t * 120)
put(X, P - .22, slide(220, 160, .2), .16); put(X, P, slide(240, 980, .34, .03), .32); put(X, P + .02, pop_(), .6); put(X, P, np.convolve(r.normal(0, 1, int(.4 * SR)), np.ones(16) / 16, "same") * np.exp(-tt(.4) * 8), .5); put(X, P + .9, slide(520, 300, .3), .10)
g = lie.START["low"] + .45 + lie.D_["lie2"] + .28; put(X, g, slide(300, 1100, .16, .03), .30); put(X, g, pop_(), .5); put(X, g + .14, thud(), 1.0); [put(X, g + .22 + i * .11, pluck(hz(m), .3), .35) for i, m in enumerate((88, 91, 95, 91, 96))]
put(X, lie.START["kai"] + .35 + lie.D_["lie1"] * .52, slide(900, 1500, .10), .12)
e = np.convolve(np.abs(V_), np.ones(2400) / 2400, "same"); M *= 1 - .55 * np.clip(e / .04, 0, 1); V_ = V_ / np.abs(V_).max() * .8; y = (V_ + X * .55 + M * .13)[:n]; y[-6000:] *= np.linspace(1, 0, 6000); y = np.tanh(y * 1.1); y *= .9 / np.abs(y).max(); w = wave.open(sys.argv[1], "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype("<i2").tobytes()); w.close(); print("mix", T)
