"""Contact sheets + objective measurements for a video. Usage: review.py video outdir [--ref other_video] [--step sec]"""
import argparse, json, os, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def sh(*a): return subprocess.run(a, capture_output=True)

def probe(v):
    j = json.loads(sh("ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", v).stdout)
    vs = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = map(int, vs["avg_frame_rate"].split("/"))
    return dict(duration=float(j["format"]["duration"]), width=vs["width"], height=vs["height"], fps=round(n / max(d, 1), 2),
                size_mb=round(int(j["format"]["size"]) / 1e6, 1), audio=any(s["codec_type"] == "audio" for s in j["streams"]))

def frames(v, fps, w, start=0, dur=None):
    p = probe(v); h = int(round(p["height"] * w / p["width"] / 2) * 2)
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start)] + (["-t", str(dur)] if dur else []) + ["-i", v, "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    pr = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    while True:
        b = pr.stdout.read(w * h * 3)
        if len(b) < w * h * 3: break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)

def sheet(imgs, times, cols, path):
    h, w = imgs[0].shape[:2]; rows = -(-len(imgs) // cols)
    im = Image.new("RGB", (cols * w, rows * h)); d = ImageDraw.Draw(im); f = ImageFont.load_default(18)
    for i, (a, t) in enumerate(zip(imgs, times)):
        x, y = i % cols * w, i // cols * h
        im.paste(Image.fromarray(a), (x, y)); d.rectangle((x, y, x + 62, y + 22), fill=(0, 0, 0)); d.text((x + 4, y + 1), f"{int(t//60)}:{t%60:04.1f}", fill=(255, 255, 0), font=f)
    im.save(path)

def review(v, out, step):
    os.makedirs(out, exist_ok=True); r = probe(v); land = r["width"] > r["height"]
    w, cols, per = (384, 5, 40) if land else (216, 9, 36)
    step = step or max(1.0, r["duration"] / 200)
    fs = list(frames(v, 1 / step, w)); ts = [i * step + step / 2 for i in range(len(fs))]
    for k in range(0, len(fs), per): sheet(fs[k:k + per], ts[k:k + per], cols, os.path.join(out, f"sheet_{k // per + 1:02d}.png"))
    hk = list(frames(v, 2, w, 0, 10)); sheet(hk, [i / 2 for i in range(len(hk))], cols, os.path.join(out, "hook.png"))
    prev = None; cuts = []; still = []; run = 0; n = 0
    for n, a in enumerate(frames(v, 8, 96)):
        a = a.astype(np.int16)
        if prev is not None:
            m = np.abs(a - prev).mean()
            if m > 22 and (not cuts or n / 8 - cuts[-1] > .4): cuts.append(round(n / 8, 2))
            if m < .12: run += 1
            else:
                if run >= 32: still.append([round((n - run) / 8, 1), round(n / 8, 1)])
                run = 0
        prev = a
    r["cuts"] = len(cuts); r["avg_shot_s"] = round(r["duration"] / (len(cuts) + 1), 2)
    e = [0] + cuts + [r["duration"]]; r["longest_shots"] = sorted(([round(b - a, 1), round(a, 1)] for a, b in zip(e, e[1:])), reverse=True)[:8]
    r["frozen_over_4s"] = still
    if r["audio"]:
        t = sh("ffmpeg", "-hide_banner", "-i", v, "-af", "ebur128=peak=true,silencedetect=n=-45dB:d=1.5", "-vn", "-f", "null", "-").stderr.decode(errors="ignore")
        r["lufs"] = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", t)[-1]); r["true_peak"] = float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", t)[-1])
        r["silences"] = [[float(x), float(y)] for x, y in zip(re.findall(r"silence_start: ([\d.]+)", t), re.findall(r"silence_duration: ([\d.]+)", t))]
    json.dump(r, open(os.path.join(out, "report.json"), "w"), indent=1); print(v); print(json.dumps(r)); return r

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("video"); p.add_argument("out"); p.add_argument("--ref"); p.add_argument("--step", type=float); a = p.parse_args()
    review(a.video, a.out, a.step)
    if a.ref: review(a.ref, os.path.join(a.out, "reference"), a.step)
