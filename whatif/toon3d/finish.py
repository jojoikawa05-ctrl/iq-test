"""Frames -> 1080p clip with titles and sound: finish.py <framesdir> <audio> <out.mp4> <seconds>"""
import sys, subprocess, os, numpy as np, cv2, glob
from PIL import Image, ImageDraw, ImageFont
d, au, out, dur = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]; F = os.path.dirname(os.path.abspath(__file__)) + "/../../assets/fonts/Montserrat-Black.otf"
POP = [(.9, 2.9, "256 FEET", 1500, 150, 120, "#FAC83E"), (17.15, 19.6, "+1 INCH", 560, 960, 125, "#FAC83E"), (18.0, 19.6, "EVERY LIE", 1330, 960, 125, "#FFFFFF")]
fs = sorted(glob.glob(d + "/f*.png")); p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "24", "-i", "-", "-i", au, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "faster", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-af", "afade=t=out:st=%s:d=0.4" % (float(dur) - .4), "-t", dur, "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for f in fs:
    t = int(os.path.basename(f)[1:5]) / 24; im = cv2.resize(cv2.imread(f), (1920, 1080), interpolation=cv2.INTER_LANCZOS4); im = np.clip(im * 1.35 - cv2.GaussianBlur(im, (0, 0), 1.6).astype(np.float32) * .35, 0, 255).astype(np.uint8); L = [q for q in POP if q[0] <= t < q[1]]
    if L:
        P = Image.fromarray(im[:, :, ::-1]); D = ImageDraw.Draw(P)
        for a, b, s, x, y, sz, c in L: q = min(1, (t - a) / .25); k = 1 + 2.7 * (q - 1) ** 3 + 1.7 * (q - 1) ** 2; D.text((x, y), s, font=ImageFont.truetype(F, max(8, int(sz * k))), fill=c, anchor="mm", stroke_width=max(1, int(13 * k)), stroke_fill="#1B1320")
        im = np.array(P)[:, :, ::-1]
    p.stdin.write(im.tobytes())
p.stdin.close(); p.wait(); print(len(fs), "frames")
