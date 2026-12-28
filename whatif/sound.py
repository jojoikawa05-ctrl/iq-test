"""Original synth score + sound effects + voice -> out/mix.wav (48 kHz stereo)."""
import json, os, wave
import numpy as np
from engine import HERE
OUT = os.path.join(HERE, "out"); SR = 48000; R = np.random.default_rng(4)
TL = json.load(open(os.path.join(OUT, "timeline.json"))); B = {b["name"]: b for b in TL["beats"]}; N = int((TL["duration"] + 1) * SR)
v = np.load(os.path.join(OUT, "voice.npy")); v = np.interp(np.arange(N) / 2, np.arange(len(v)), v, right=0).astype(np.float32)
f = lambda n: 440 * 2 ** ((n - 69) / 12)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def lp(x, k): return np.convolve(x, np.hanning(k) / np.hanning(k).sum(), "same") if k > 2 else x
def pluck(n, d=.5, s=1.2): m = int(s * SR); t = np.arange(m) / SR; q = f(n); return (np.sin(2 * np.pi * q * t) + .45 * np.sin(4 * np.pi * q * t) * np.exp(-t * 6) + .2 * np.sin(6 * np.pi * q * t) * np.exp(-t * 12)) * env(m, .004, d)
def pad(ns, s): m = int(s * SR); t = np.arange(m) / SR; w = sum(np.sin(2 * np.pi * f(n) * d * t + p) for n in ns for d, p in ((1, 0), (1.004, 1), (.997, 2))); return w / len(ns) / 3 * np.minimum(1, np.minimum(t / .7, (s - t) / .7))
def kick(): t = np.arange(int(.3 * SR)) / SR; return np.sin(2 * np.pi * (45 * t + 9 * (1 - np.exp(-t * 28)))) * np.exp(-t * 11)
def hat(g=.3): m = int(.06 * SR); x = R.normal(size=m); return (x - lp(x, 9)) * np.exp(-np.arange(m) / SR * 70) * g
def snare(): m = int(.18 * SR); return R.normal(size=m) * np.exp(-np.arange(m) / SR * 24) * .4
def put(buf, x, t, g=1.): 
    i = int(t * SR)
    if i < len(buf): x = x[:len(buf) - i]; buf[i:i + len(x)] += x * g
def loop(kind):
    bpm, bars, ch = dict(fun=(108, 8, [(48, 52, 55), (45, 48, 52), (41, 45, 48), (43, 47, 50)]), fame=(120, 8, [(45, 48, 52), (41, 45, 48), (48, 52, 55), (43, 47, 50)]), sad=(66, 4, [(45, 48, 52), (41, 45, 48), (48, 52, 55), (43, 47, 50)]), tense=(90, 4, [(40, 43, 47), (40, 43, 47), (41, 45, 48), (40, 43, 47)]), epic=(96, 4, [(40, 43, 47), (36, 40, 43), (43, 47, 50), (38, 42, 45)]), warm=(84, 8, [(48, 52, 55), (43, 47, 50), (45, 48, 52), (41, 45, 48)]))[kind]
    bt = 60 / bpm; n = int(bars * 4 * bt * SR); x = np.zeros(n + 3 * SR)
    for b in range(bars):
        c = ch[b % 4]; t0 = b * 4 * bt; put(x, pad([k + 12 for k in c], 4 * bt + .7), t0, dict(sad=.5, warm=.4, epic=.5, tense=.35).get(kind, .22))
        if kind in ("fun", "fame", "warm"):
            pat = [0, 2, 1, 2, 0, 1, 2, 1] if b % 2 else [0, 1, 2, 1, 2, 1, 0, 2]
            for i, k in enumerate(pat):
                if kind == "warm" and i % 2: continue
                put(x, pluck(c[k] + 24, .28), t0 + i * bt / 2, .2)
            for i in (0, 1.5, 2, 3.5) if kind != "warm" else (0, 2): put(x, pluck(c[0] - 12, .35), t0 + i * bt, .5)
            for i in range(4): (put(x, kick(), t0 + i * bt, .5 if kind == "fame" or i % 2 == 0 else 0), put(x, hat(), t0 + (i + .5) * bt, .4), put(x, snare(), t0 + i * bt, .3 if i % 2 else 0)) if kind != "warm" else put(x, hat(), t0 + i * bt, .15)
        if kind == "sad": [put(x, pluck(q + 24, 1.4, 3), t0 + i * bt, .3) for i, q in enumerate((c[0], c[2], c[1] + 12, c[2]))]
        if kind == "tense": [put(x, pluck(28, .2), t0 + i * bt / 2, .45) for i in range(8)]; [put(x, hat(), t0 + i * bt / 2, .25) for i in range(8)]
        if kind == "epic": [put(x, kick(), t0 + i * bt, .8) for i in (0, .75, 1.5, 2.5, 3)]; [put(x, snare(), t0 + i * bt, .5) for i in (1, 3)]; [put(x, pluck(c[0] - 12 + 12 * (i % 2), .18), t0 + i * bt / 2, .5) for i in range(8)]
    x[:3 * SR] += x[n:n + 3 * SR]; x = lp(x[:n], 5); return x / np.sqrt((x ** 2).mean()) * .05
MOOD = [("giant_city", "epic"), ("rewind", "fun"), ("walk_home", "sad"), ("jeans", "fun"), ("tryout2", "fame"), ("mom_tired", "warm"), ("count_lies", "fun"), ("mirror", "sad"), ("ankle", "tense"), ("priya_leaves", "sad"), ("arena_wide", "tense"), ("the_lie", None), ("rule2_back", "tense"), ("grow1", "epic"), ("whisper", "sad"), ("helis", "tense"), ("dax_save", "sad"), ("mom_umbrella", "warm"), ("offer", "tense"), ("priya_back", "warm"), ("speech1", "sad"), ("shrink", "warm"), ("twelve", "fun"), ("empty_wall", "warm"), ("last_game", "fame"), ("question", "fun"), ("kitchen_night", "sad"), ("twist_click", None), ("ceiling", "tense"), ("mountain", "tense"), ("eyes", None)]
m = np.zeros(N); L = {}
for i, (nm, k) in enumerate(MOOD):
    a = int(B[nm]["start"] * SR); e = int(B[MOOD[i + 1][0]]["start"] * SR) if i + 1 < len(MOOD) else N
    if k:
        L.setdefault(k, loop(k)); s = np.resize(L[k], e - a + SR // 2); fa = SR // 4; s[:fa] *= np.linspace(0, 1, fa); s[-SR // 2:] *= np.linspace(1, 0, SR // 2); m[a:a + len(s)] += s[:N - a]
fx = np.zeros(N)
def click(p=0): m_ = int(.5 * SR); t = np.arange(m_) / SR; x = np.sin(2 * np.pi * f(79 + p) * t) * np.exp(-t * 9) * .5; x[:1200] += R.normal(size=1200) * np.exp(-np.arange(1200) / 200) * .7; return x
def noise(s, k, a=.1): q = lp(R.normal(size=int(s * SR)), k); q /= np.abs(q).max(); t = np.linspace(0, 1, len(q)); return q * np.minimum(1, t / a) * (1 - t)
def boom(): t = np.arange(int(1.8 * SR)) / SR; return np.sin(2 * np.pi * (38 * t + 6 * (1 - np.exp(-t * 14)))) * np.exp(-t * 2.4) + noise(1.8, 90, .01) * .5
def whoosh(): return noise(.45, 24, .5)
def cheer(s): q = lp(R.normal(size=int(s * SR)), 26) ; q /= np.abs(q).max(); t = np.linspace(0, 1, len(q)); return q * np.minimum(1, np.minimum(t * 6, (1 - t) * 4)) * (1 + .3 * np.sin(np.arange(len(q)) / SR * 40))
n = 0
for b in TL["beats"]:
    put(fx, whoosh(), max(0, b["start"] - .12), .05)
    for t, k, d in b["clicks"]:
        if abs(k) <= 3: n = n + 1 if k > 0 else 0; put(fx, click([0, 2, 4, 7, 9, 12][n % 6] if k > 0 else -5), t, .22)
        else:
            [put(fx, click(int(24 * u) if k > 0 else int(12 - 24 * u)), t + d * u, .13) for u in np.linspace(0, .97, int(min(46, d * 11)))]
            if k > 0: put(fx, noise(d, 300, .3), t, .5); put(fx, boom(), t, .4)
S = lambda nm, i=0: B[nm]["say"][min(i, len(B[nm]["say"]) - 1)][1]; D = lambda nm: B[nm]["end"] - B[nm]["start"]; A = lambda nm: B[nm]["start"]
put(fx, boom(), A("giant_city") + .1, .45); put(fx, click(0), A("spine") + 1.45, .35); put(fx, boom(), A("tall_reveal") + .2, .3); put(fx, boom(), A("title") + 1.7, .25); put(fx, boom(), S("weight", 2) + .7, .4); put(fx, boom(), S("weight", 2) + 2.2, .35); put(fx, boom(), A("eyes") + 1.4, .6); put(fx, boom(), S("whisper", 1), .5); put(fx, click(0), A("twist_click") + .25, .35)
[put(fx, boom(), S("problems", 3) + i * 1.05 + .35, .25) for i in range(3)]
for nm, g in (("dunk", .05), ("game", .05), ("fans", .08), ("arena_wide", .08), ("interview", .04), ("last_game", .025)): put(fx, cheer(D(nm)), A(nm), g * 1.6)
put(fx, cheer(2.6), S("dunk", 3) + .6, .2); put(fx, cheer(4), A("shrink_done"), .14)
rs, re_ = A("field_night"), B["mom_word"]["end"]; q = R.normal(size=int((re_ - rs) * SR)); q = q - lp(q, 5); put(fx, q / np.abs(q).max() * np.minimum(1, np.minimum(np.arange(len(q)), np.arange(len(q))[::-1]) / SR), rs, .07)
e = lp(np.abs(v[::480]), 40); duck = 1 - .5 * np.clip(np.interp(np.arange(N), np.arange(len(e)) * 480, e) / .05, 0, 1)
l = v * .95 + m * duck * 1.0 + fx * (.6 + .4 * duck); d = int(.011 * SR); st = np.stack([l, v * .95 + np.roll(m, d) * duck + np.roll(fx, d // 2) * (.6 + .4 * duck)], 1); st = np.tanh(st * 1.6) / 1.6
w = wave.open(os.path.join(OUT, "mix_raw.wav"), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32000).astype("<i2").tobytes()); w.close()
os.system(f'ffmpeg -y -v error -i {OUT}/mix_raw.wav -af "highpass=f=35,loudnorm=I=-14:TP=-2.5:LRA=11" -ar 48000 -c:a aac -b:a 192k {OUT}/mix.m4a'); print("sound ok")
