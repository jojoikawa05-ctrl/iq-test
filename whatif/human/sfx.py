"""Juicy toy sounds laid over the existing mix: sfx.py <mix.m4a> <out.wav> <seconds> [stomp seconds...]"""
import sys, subprocess, numpy as np
SR = 48000; rng = np.random.RandomState(3); T = lambda s: np.arange(int(s * SR)) / SR; ph = lambda fr: 2 * np.pi * np.cumsum(fr) / SR
def pop(p=1.): t = T(.12); return np.sin(ph(p * (380 + 900 * np.exp(-t * 60)))) * np.exp(-t * 34)
def boing(p=1.): t = T(.55); return np.sin(ph(p * (190 + 260 * t / .55 + 60 * np.sin(2 * np.pi * 17 * t) * np.exp(-t * 4)))) * np.exp(-t * 6) * np.minimum(1, t * 200)
def sparkle(n=9, up=1.):
    b = np.zeros(int(.95 * SR)); S = [0, 2, 4, 7, 9, 12, 14, 16, 19]
    for i in range(n): t = T(.38); x = np.sin(2 * np.pi * 1046.5 * up * 2 ** (S[i % 9] / 12) * t) * np.exp(-t * 13); o = int(i * .045 * SR); b[o:o + len(x)] += x[:len(b) - o]
    return b * .5
def thud(): t = T(.4); return np.sin(ph(48 + 70 * np.exp(-t * 28))) * np.exp(-t * 9)
def swish(): t = T(.28); n = np.convolve(rng.normal(size=len(t)), np.hanning(18), "same"); return n / abs(n).max() * np.sin(np.pi * t / .28) ** 2
def bonk(): t = T(.35); return (np.sin(2 * np.pi * 330 * t) + .6 * np.sin(2 * np.pi * 812 * t)) * np.exp(-t * 18) * .7
E = [(3 + 1.33, swish(), .30), (3 + 1.45, pop(1.2), .40), (3 + 1.47, sparkle(5), .20), (3 + 2.1, swish(), .30), (3 + 2.22, pop(1.4), .40), (3 + 2.24, sparkle(5, 1.12), .20),
     (8.6 + 2.50, boing(1), .32), (8.6 + 2.52, pop(1), .4), (8.6 + 2.55, sparkle(), .24), (8.6 + 2.86, boing(1.3), .32), (8.6 + 2.87, pop(1.3), .4), (8.6 + 2.9, sparkle(9, 1.19), .24),
     (16.4 + .75, boing(.9), .32), (16.4 + .77, pop(.9), .42), (16.4 + .8, sparkle(7), .24), (16.4 + 1.40, boing(1.1), .32), (16.4 + 1.42, pop(1.1), .42), (16.4 + 1.45, sparkle(8, 1.12), .24), (16.4 + 1.95, boing(1.35), .30), (16.4 + 1.97, pop(1.35), .4), (16.4 + 2.07, bonk(), .42), (16.4 + 2.12, sparkle(9, 1.26), .22)]
if __name__ == "__main__":
    for h in map(float, sys.argv[4:]): E += [(h, thud(), .55), (h + .02, pop(.7), .15)]
    d = float(sys.argv[3]); x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-t", str(d), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
    for t0, s, g in E: i = int(t0 * SR); m = min(len(s), len(x) - i); x[i:i + m] += (s[:m] * g * .7)[:, None]
    k = .80; x = np.where(abs(x) > k, np.sign(x) * (k + (1 - k) * np.tanh((abs(x) - k) / (1 - k)) * .7), x)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", sys.argv[2]], input=x.astype(np.float32).tobytes(), check=True)
