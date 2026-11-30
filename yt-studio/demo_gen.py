"""Tiny test generator: 5 s colour video, reports progress like the real ones."""
import subprocess, sys, time
import numpy as np
out = sys.argv[1]
W, H, FPS, N = 540, 960, 30, 150
print("STAGE render", flush=True)
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                      "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for i in range(N):
    f = np.zeros((H, W, 3), np.uint8); f[..., 0] = 40 + i; f[..., 2] = 200 - i
    p.stdin.write(f.tobytes()); time.sleep(0.02)
    if i % 10 == 0:
        print(f"PROGRESS {i} {N}", flush=True)
p.stdin.close(); p.wait()
print("done", flush=True)
