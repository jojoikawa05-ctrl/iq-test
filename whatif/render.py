"""Render frames. python render.py [--sheet name,name] | [--part i n] | [--at sec out.png]"""
import sys, json, subprocess, bisect, os
import numpy as np
from ep01_script import BEATS
import ep01_scenes as E
from engine import *
OUT = os.path.join(HERE, "out"); FPS = 24
TL = json.load(open(os.path.join(OUT, "timeline.json"))); BT = TL["beats"]; ST = [b["start"] for b in BT]; HT = TL["heights"]; HX = [a for a, _ in HT]; HY = [b for _, b in HT]
V = np.load(os.path.join(OUT, "voice.npy"), mmap_mode="r"); CL = [k for b in BT for k in b["clicks"]]
def amp(g): a = np.asarray(V[int(g * 24000):int(g * 24000) + 1000]); return min(1, float(np.sqrt((a ** 2).mean())) * 7) if len(a) else 0
def hud(c, T, g):
    n = T.b["name"]
    if n in ("giant_city", "giant_face", "giant_eye", "rewind", "title", "question", "kitchen_night", "twist_click", "ceiling", "frame_top", "mom_confess", "mountain", "eyes") : return
    k = max([0] + [1 - (g - t) / .5 for t, m, d in CL if 0 <= g - t < .5]); last = next((m for t, m, d in CL if 0 <= g - t < max(d, .9)), None)
    c.save(); c.translate(150, 96); c.scale(1 + .22 * k, 1 + .22 * k); rect(c, -118, -58, 236, 116, YEL if not k else "#FFFFFF", 7, 20); [line(c, [(-100 + i * 20, -58), (-100 + i * 20, -44 if i % 5 else -34)], 4) for i in range(11)]; s = E.fmt(T.h); text(c, s, 0, 14, 66 if len(s) < 6 else 54, INK, 0); c.restore()
    if last: text(c, f"{last:+,}", 330, 96, 80, YEL if last > 0 else "#8FD3FF", align=.0)
def frame(c, g):
    i = max(0, bisect.bisect_right(ST, g) - 1); b = BT[i]; T = E.T(b, g, float(np.interp(g, HX, HY)), amp(g)); c.clear(C("#000000")); c.save(); E.S[b["name"]](c, T); c.restore(); hud(c, T, g)
    q = g - b["start"]
    if q < .09 and i: c.drawRect(skia.Rect.MakeWH(W, H), fillp("#FFFFFF", int(70 * (1 - q / .09))))
def surf(): s = skia.Surface(W, H); return s, s.getCanvas()
if __name__ == "__main__":
    a = sys.argv
    if a[1] == "--at": s, c = surf(); frame(c, float(a[2])); s.makeImageSnapshot().save(a[3])
    elif a[1] == "--sheet":   # check stills: 2 per beat for beats i..j
        i0, i1 = int(a[2]), int(a[3]); s, c = surf(); sh = skia.Surface(480 * 4, 270 * -(-(i1 - i0) * 2 // 4)); sc = sh.getCanvas(); n = 0
        for b in BT[i0:i1]:
            for u in (.3, .82):
                try: frame(c, b["start"] + (b["end"] - b["start"]) * u)
                except Exception as e: print("ERR", b["name"], repr(e)); s, c = surf()
                sc.drawImageRect(s.makeImageSnapshot(), skia.Rect.MakeXYWH(n % 4 * 480, n // 4 * 270, 480, 270), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)); n += 1
        sh.makeImageSnapshot().save(a[4])
    else:
        i, n = int(a[2]), int(a[3]); N = int(TL["duration"] * FPS); f0, f1 = N * i // n, N * (i + 1) // n; s, c = surf()
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-threads", "1", os.path.join(OUT, f"part{i:02d}.mp4")], stdin=subprocess.PIPE)
        for f in range(f0, f1): frame(c, f / FPS); p.stdin.write(s.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
        p.stdin.close(); p.wait(); print("part", i, "done")
