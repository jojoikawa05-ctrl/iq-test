"""Original electro-pop loop, 120 bpm, cuts fall on the beat. python beat.py out.wav sec"""
import sys, wave, numpy as np
SR = 44100; T = float(sys.argv[2]); n = int(SR * T); L = np.zeros((n, 2)); r = np.random.RandomState(2); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(t, x, g=1., pan=0.):
    i = int(t * SR); x = x[:max(0, n - i)]
    if len(x): L[i:i + len(x), 0] += x * g * (1 - max(0, pan)); L[i:i + len(x), 1] += x * g * (1 + min(0, pan))
def tt(d): return np.arange(int(d * SR)) / SR
def saw(f, d, det=.006, cut=.12):
    t = tt(d); x = sum(2 * ((f * (1 + k * det) * t + r.rand()) % 1) - 1 for k in (-1, 0, 1)) / 3; k = max(1, int(SR / (f * 7) * cut * 4)); return np.convolve(x, np.ones(k) / k, "same")
def kick(): t = tt(.32); return np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 32)))) * np.exp(-t * 11) + r.normal(0, .25, len(t)) * np.exp(-t * 300)
def clap(): t = tt(.22); x = r.normal(0, 1, len(t)); x = x - np.convolve(x, np.ones(9) / 9, "same"); return x * (np.exp(-t * 22) * .6 + .5 * np.exp(-((t - .012) / .004) ** 2))
def hat(): t = tt(.05); x = r.normal(0, 1, len(t)); return np.diff(x, prepend=0) * np.exp(-t * 90)
CH = [(57, 60, 64, 67), (53, 57, 60, 64), (60, 64, 67, 71), (55, 59, 62, 69)]; B = .5; bars = int(T / 2) + 1; duck = np.ones(n)
for b in range(bars):
    c = CH[b % 4]; t0 = b * 2.
    for k in range(4):
        i = int((t0 + k * B) * SR); w = np.linspace(.25, 1, int(.26 * SR)); w = w[:max(0, n - i)]; duck[i:i + len(w)] = w
    for m in c: d = 2.; x = saw(hz(m), d) * np.minimum(1, tt(d) * 40) * np.minimum(1, (d - tt(d)) * 30); put(t0, x, .11, (m % 5 - 2) * .2)
    for k in range(8): x = saw(hz(c[0] - 24), .23, .002, .4) * np.exp(-tt(.23) * 5); put(t0 + k * .25, x, .34)
    for k, m in enumerate((12, 19, 24, 19, 16, 24, 19, 28)): f = hz(c[0] + (0, 7, 12, 7, 3 if c[0] in (57,) else 4, 12, 7, 15 if c[0] == 57 else 16)[k] + 12); x = np.sin(2 * np.pi * f * tt(.3)) * np.exp(-tt(.3) * 12); put(t0 + k * .25, x, .16, .5 * (-1) ** k); put(t0 + k * .25 + .375, x, .06, -.5 * (-1) ** k)
L *= duck[:, None]
for b in range(int(T / B) + 1):
    put(b * B, kick(), .85); put(b * B + .25, hat(), .10, .3); put(b * B + .125, hat(), .04, -.3)
    if b % 2: put(b * B, clap(), .30)
for c in (3., 5., 7.5, 9.5): t = tt(.5); put(c - .42, np.convolve(r.normal(0, 1, len(t)), np.ones(12) / 12, "same") * (t / .42) ** 3 * (t < .42), .55); t = tt(.9); put(c, np.diff(r.normal(0, 1, len(t)), prepend=0) * np.exp(-t * 5), .13)
L = np.tanh(L * 1.1); f = int(.35 * SR); L[-f:] *= np.linspace(1, 0, f)[:, None]; L = L / np.abs(L).max() * .85; w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((L * 32767).astype("<i2").tobytes()); w.close()
