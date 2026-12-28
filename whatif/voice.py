"""Script -> voice clips + timeline (seconds for every phrase, height change and pause)."""
import os, re, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TTS = os.path.join(HERE, "..", "shorts", "tts"); SR = 24000
VOICES = dict(N=("am_michael", 1.03), Y=("am_puck", 1.0), M=("af_heart", .95), K=("am_onyx", 1.0), D=("am_fenrir", 1.0), P=("af_bella", 1.08),
              H=("bm_george", 1.05), S=("am_adam", 1.05), G=("af_nicole", .95), O=("af_bella", 1.0))
_k = None
def tts(text, sp, cache):
    global _k
    v, s = VOICES[sp]; p = os.path.join(cache, hashlib.md5(f"{v}{s}{text}".encode()).hexdigest() + ".npy")
    if os.path.exists(p): return np.load(p)
    if _k is None:
        from kokoro_onnx import Kokoro
        _k = Kokoro(os.path.join(TTS, "model.onnx"), os.path.join(TTS, "voices.npz"))
    a, sr = _k.create(text, voice=v, speed=s, lang="en-us"); assert sr == SR
    nz = np.where(np.abs(a) > .006)[0]; a = a[max(0, nz[0] - 480):nz[-1] + 1200].astype(np.float32)
    a = a * (.11 / (np.sqrt((a[np.abs(a) > .02] ** 2).mean()) + 1e-6)); np.save(p, a); return a

def sentences(text, a):
    """Sentence start/end inside a clip: estimate by length, snap to the quietest moment nearby."""
    q = [x for x in re.split(r"(?<=[.!?])\s+", text) if x]; L = [len(x) + 6 for x in q]; D = len(a) / SR; c = 0; cut = [0.]
    e = np.convolve(np.abs(a), np.ones(1200) / 1200, "same")
    for n in L[:-1]:
        c += n; m = c / sum(L) * D; lo, hi = int(max(cut[-1] + .15, m - .7) * SR), int(min(D - .1, m + .7) * SR); idx = np.arange(lo, max(lo + 1, hi), 60); w = e[idx] + np.abs(idx / SR - m) * .012
        cut.append(float(idx[np.argmin(w)] / SR))
    return list(zip(cut, cut[1:] + [D]))
def build(beats, start, out):
    cache = os.path.join(out, "cache"); os.makedirs(cache, exist_ok=True)
    t = 0.; clips = []; tl = []; h = start; heights = [[0, h]]; srt = []
    for name, txt in beats:
        b = dict(name=name, start=t, segs=[], clicks=[]); t += .12
        for part in txt.split(" | "):
            sp, body = part[0], part[2:].strip(); s0 = t
            for piece in re.split(r"(\[[^\]]+\])", body):
                piece = piece.strip()
                if not piece: continue
                m = re.fullmatch(r"\[([+-]?)([\d.]+)\]", piece)
                if m and m[1]:
                    n = int(m[1] + m[2]); big = abs(n) > 3; t += .08; dur = {40: 1.6, 280: 1.8, 2680: 3.2, -2988: 4.5}.get(n, 1.2 if big else .5)
                    b["clicks"].append([t, n, dur]); heights += [[t, h], [t + (dur if big else .12), h + n]]; h += n; t += dur
                elif m: t += float(m[2])
                else:
                    a = tts(piece, sp, cache); clips.append((t, a, sp)); srt.append((t, t + len(a) / SR, piece))
                    [b.setdefault("say", []).append([sp, t + x, t + y]) for x, y in sentences(piece, a)]; t += len(a) / SR + .1
            b["segs"].append([sp, s0, t]); t += .1
        t += .16; b["end"] = t; tl.append(b)
    v = np.zeros(int((t + 1) * SR), np.float32)
    for s, a, _ in clips: i = int(s * SR); v[i:i + len(a)] += a
    np.save(os.path.join(out, "voice.npy"), v)
    json.dump(dict(beats=tl, heights=heights, duration=t), open(os.path.join(out, "timeline.json"), "w"))
    f = lambda x: f"{int(x//3600):02d}:{int(x%3600//60):02d}:{int(x%60):02d},{int(x%1*1000):03d}"
    with open(os.path.join(out, "subs.srt"), "w", encoding="utf-8") as fo:
        i = 1
        for s, e, p in srt:
            w = p.split(); g = [w[k:k + 9] for k in range(0, len(w), 9)]; c = 0; L = sum(len(x) for x in w)
            for q in g:
                n = sum(len(x) for x in q); fo.write(f"{i}\n{f(s+(e-s)*c/L)} --> {f(s+(e-s)*(c+n)/L)}\n{' '.join(q)}\n\n"); c += n; i += 1
    print("duration", round(t / 60, 2), "min", len(tl), "beats")
if __name__ == "__main__":
    from ep01_script import BEATS, START
    build(BEATS, START, os.path.join(HERE, "out"))
