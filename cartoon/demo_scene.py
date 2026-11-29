#!/usr/bin/env python3
"""Demo cartoon scene: Max meets the IQuarium fish teacher (~20 s, 1920x1080)."""
import math, os, subprocess, sys
import numpy as np
import skia
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "shorts"))
from rig import (W, H, Kid, Fish, Track, paint, col, outlined_rrect, outlined_circle, text, image_from_pil,
                 draw_image_center, envelope, back_out, smooth, clamp, OUTLINE, FONT_BLACK)
import make_multi
from make_shorts import synth_audio, write_wav, emoji_img, SR

FPS = 30
OUT = sys.argv[1] if len(sys.argv) > 1 else "demo.mp4"

def say(text, voice, speed=1.0):
    make_multi.VOICE = voice
    a = make_multi.tts(text)
    return a

# ------------------------------------------------------------------ script & timing
lines = []          # (speaker, start, audio, text)
t = 4.3
def add(speaker, txt, voice, gap=0.25):
    global t
    a = say(txt, voice)
    lines.append((speaker, t, a, txt))
    s = t
    t = t + len(a) / SR + gap
    return s, t - gap

MAXV, FISHV = "am_puck", "af_heart"
l1 = add("max", "Hi! I'm Max.", MAXV, 0.3)
l2 = add("max", "Today, my IQ is going to be tested. I'm a little nervous...", MAXV, 0.2)
l3 = add("fish", "Blub! Hello, Max! I'm your teacher today!", FISHV, 0.3)
l4 = add("fish", "Question one. What has keys, but can't open locks?", FISHV, 0.2)
think = (t, t + 2.2); t += 2.2
l5 = add("max", "A piano!", MAXV, 0.3)
l6 = add("fish", "Correct! You're smarter than ninety percent of people!", FISHV, 0.3)
END = t + 1.8

dur = END
max_audio = np.zeros(int(dur * SR) + SR); fish_audio = np.zeros_like(max_audio)
for spk, st, a, _ in lines:
    s0 = int(st * SR)
    (max_audio if spk == "max" else fish_audio)[s0:s0 + len(a)] += a

# ------------------------------------------------------------------ characters & animation
kid = Kid(scale=1.22)
kid.mouth = envelope(max_audio, SR)
fish = Fish(1520, 570, 0.95)
fish.mouth = envelope(fish_audio, SR)
kid.blinks = [2.2, 5.6, 8.9, 12.4, 15.1, 18.7, 21.0, 23.5]
K = kid.tr

# walk in
K["x"].keys = [(0, -250.0)]; K["x"].to(1.0, 760, 3.0)
K["y"].keys = [(0, 830.0)]
K["walk"].keys = [(0, 1.0)]; K["walk"].to(3.6, 0.0, 0.5)
# wave during "Hi! I'm Max"
kid.set(l1[0] - 0.3, 0.35, rsh=-150, rel=-20, smile=1.0, brow=0.5)
wave_start, wave_end = l1[0], l1[1] + 0.4
kid.set(wave_end, 0.4, rsh=-10, rel=-8)
# talking gesture, nervous
kid.set(l2[0], 0.4, lsh=40, lel=60, smile=0.2, brow=-0.6, look_x=-0.3, head=-4)
kid.set(l2[1] - 0.4, 0.4, lsh=10, lel=8, head=0, look_x=0)
# fish interrupts: surprise + jump
kid.set(l3[0], 0.15, surprise=1.0, eyes=1.3, brow=1.0, jump=60, lsh=60, rsh=-60, lel=30, rel=-30, look_x=1.0, head=6)
kid.set(l3[0] + 0.25, 0.3, jump=0)
kid.set(l3[1], 0.4, surprise=0.0, eyes=1.0, brow=0.3, lsh=10, rsh=-10, lel=8, rel=-8, smile=0.7)
# listening to question: look at fish
kid.set(l4[0], 0.4, look_x=1.0, head=5)
# think: hand to chin, look up
kid.set(think[0], 0.4, rsh=-35, rel=-125, look_x=0.4, look_y=-1.0, brow=-0.4, smile=0.0, head=-6)
# idea!
kid.set(think[1] - 0.15, 0.25, rsh=-150, rel=-30, look_y=0, look_x=0, brow=1.0, smile=1.0, head=0)
# celebrate
kid.set(l6[0], 0.3, lsh=150, lel=20, rsh=-150, rel=-20, smile=1.0, brow=0.8, blush=1.0)
fish.set(l3[0], 0.2, jump=40); fish.set(l3[0] + 0.25, 0.3, jump=0)
fish.set(l6[0], 0.6, spin=360)

def celebrate_jump(t):
    if t >= l6[0]:
        return abs(math.sin((t - l6[0]) * 6)) * 45 * max(0, 1 - (t - l6[0]) / 4)
    if l5[0] - 0.1 <= t <= l5[0] + 0.6:
        return math.sin((t - l5[0] + 0.1) / 0.7 * math.pi) * 50
    return 0.0

# camera: (time, zoom, focus x, focus y)
cam = {"z": Track(1.0), "x": Track(W / 2), "y": Track(H / 2)}
cam["z"].to(l2[0], 1.25, 4.0); cam["x"].to(l2[0], 820, 4.0); cam["y"].to(l2[0], 560, 4.0)
cam["z"].to(l3[0], 1.08, 0.5); cam["x"].to(l3[0], 1100, 0.5); cam["y"].to(l3[0], 560, 0.5)
cam["z"].to(think[0], 1.45, 0.8); cam["x"].to(think[0], 780, 0.8); cam["y"].to(think[0], 470, 0.8)
cam["z"].to(l6[0], 1.0, 0.8); cam["x"].to(l6[0], W / 2, 0.8); cam["y"].to(l6[0], H / 2, 0.8)

# ------------------------------------------------------------------ background (static picture)
def draw_room(c):
    c.drawRect(skia.Rect(-600, -300, W + 600, 760), paint(col(250, 228, 196)))
    for x in range(-600, W + 600, 120):
        c.drawRect(skia.Rect(x, -300, x + 60, 760), paint(col(245, 219, 184)))
    c.drawRect(skia.Rect(-600, 760, W + 600, H + 400), paint(col(196, 134, 82)))
    for y in range(790, H + 400, 70):
        c.drawLine(-600, y, W + 600, y, paint(col(170, 110, 64), 4))
    c.drawRect(skia.Rect(-600, 745, W + 600, 770), paint(col(255, 255, 255)))
    c.drawLine(-600, 770, W + 600, 770, paint(OUTLINE, 4))
    # rug
    c.drawOval(skia.Rect(420, 960, 1180, 1080), paint(col(220, 90, 110)))
    c.drawOval(skia.Rect(470, 975, 1130, 1070), paint(col(240, 140, 150)))
    # bookshelf
    outlined_rrect(c, 90, 230, 400, 760, 10, col(150, 95, 60))
    for i, y in enumerate((300, 430, 560, 690)):
        c.drawRect(skia.Rect(105, y, 385, y + 14), paint(col(120, 72, 44)))
        x = 115
        for j in range(7):
            w = 24 + (j * 7 + i * 3) % 16
            h = 70 + (j * 13 + i * 5) % 30
            colr = [col(230, 90, 80), col(80, 160, 220), col(250, 200, 70), col(110, 190, 120), col(170, 110, 200)][(i + j) % 5]
            outlined_rrect(c, x, y - h, x + w, y - 2, 4, colr, 4)
            x += w + 8
    # poster
    outlined_rrect(c, 520, 170, 800, 400, 8, col(255, 255, 255))
    text(c, "E = mc²", 660, 305, 54, col(60, 70, 140), stroke=0)
    # desk + aquarium
    outlined_rrect(c, 1250, 720, 1800, 760, 8, col(160, 100, 62))
    outlined_rrect(c, 1290, 755, 1330, 1000, 6, col(140, 86, 52))
    outlined_rrect(c, 1720, 755, 1760, 1000, 6, col(140, 86, 52))

def draw_window(c, t):
    l, tp, r, b = 900, 140, 1240, 470
    outlined_rrect(c, l, tp, r, b, 10, col(150, 210, 250))
    c.save(); c.clipRect(skia.Rect(l + 5, tp + 5, r - 5, b - 5))
    c.drawCircle(1180, 210, 40, paint(col(255, 225, 90)))
    for i, (cx, cy, s) in enumerate(((900, 230, 1.0), (1100, 330, 0.8), (1300, 260, 1.2))):
        x = l - 150 + ((cx + t * (14 + i * 6)) % (r - l + 300))
        for dx, dy, rr in ((0, 0, 32), (35, -12, 38), (72, 0, 30)):
            c.drawCircle(x + dx * s, cy + dy * s, rr * s, paint(col(255, 255, 255)))
    c.restore()
    c.drawLine((l + r) / 2, tp, (l + r) / 2, b, paint(OUTLINE, 10))
    c.drawLine(l, (tp + b) / 2, r, (tp + b) / 2, paint(OUTLINE, 10))
    for side in (-1, 1):
        cx = l - 20 if side < 0 else r + 20
        cur = skia.Path(); cur.moveTo(cx - 45 * side * -1 if False else cx, tp - 30)
        sway = math.sin(t * 1.3 + side) * 6
        cur.moveTo(cx - 50, tp - 30); cur.lineTo(cx + 50, tp - 30)
        cur.cubicTo(cx + 40 + sway, tp + 150, cx + 55 + sway, b + 30, cx + 40, b + 60)
        cur.lineTo(cx - 40, b + 60); cur.cubicTo(cx - 55, b, cx - 40, tp + 100, cx - 50, tp - 30)
        c.drawPath(cur, paint(OUTLINE, 8)); c.drawPath(cur, paint(col(110, 180, 170)))

def draw_clock(c, t):
    outlined_circle(c, 1500, 210, 70, col(255, 255, 255))
    for k in range(12):
        a = k * math.pi / 6
        c.drawLine(1500 + 55 * math.sin(a), 210 - 55 * math.cos(a), 1500 + 62 * math.sin(a), 210 - 62 * math.cos(a), paint(OUTLINE, 5))
    sa = (t % 60) * 6
    c.drawLine(1500, 210, 1500 + 50 * math.sin(math.radians(sa)), 210 - 50 * math.cos(math.radians(sa)), paint(col(230, 70, 60), 4))
    c.drawLine(1500, 210, 1500 + 35 * math.sin(math.radians(120)), 210 - 35 * math.cos(math.radians(120)), paint(OUTLINE, 8))
    c.drawCircle(1500, 210, 7, paint(OUTLINE))

def draw_tank(c, t):
    l, tp, r, b = 1330, 430, 1720, 722
    c.drawRoundRect(skia.Rect(l, tp, r, b), 18, 18, paint(col(130, 205, 240, 150)))
    c.drawRect(skia.Rect(l + 6, tp + 40, r - 6, b - 6), paint(col(60, 160, 220, 130)))
    c.drawRect(skia.Rect(l + 6, b - 40, r - 6, b - 6), paint(col(230, 200, 140)))
    for i, px in enumerate((1370, 1400, 1660, 1690)):
        sw = math.sin(t * 1.6 + i) * 12
        p = skia.Path(); p.moveTo(px, b - 30); p.cubicTo(px + sw, b - 90, px - sw, b - 140, px + sw, b - 180)
        c.drawPath(p, paint(col(60, 170, 90), 12))
    for i in range(6):
        y = b - 40 - ((t * 60 + i * 47) % 230)
        x = 1600 + math.sin(t * 2 + i) * 8 + (i % 2) * 30
        c.drawCircle(x, y, 6 + i % 3, paint(col(255, 255, 255), 3))

def draw_tank_front(c):
    l, tp, r, b = 1330, 430, 1720, 722
    c.drawRoundRect(skia.Rect(l, tp, r, b), 18, 18, paint(OUTLINE, 8))
    c.drawLine(l + 30, tp + 60, l + 30, tp + 140, paint(col(255, 255, 255, 160), 10))

bg_rec = skia.PictureRecorder()
draw_room(bg_rec.beginRecording(skia.Rect(-600, -300, W + 600, H + 400)))
bg_pic = bg_rec.finishRecordingAsPicture()

ICON_Q = image_from_pil(emoji_img("❓", 150))
ICON_IDEA = image_from_pil(emoji_img("💡", 170))
ICON_EXCL = image_from_pil(emoji_img("❗", 150))
ICON_SWEAT = image_from_pil(emoji_img("💦", 90))
rng = np.random.default_rng(4)
CONF = [(rng.uniform(0, W), rng.uniform(-400, 0), rng.uniform(150, 320), rng.uniform(0, 360),
         [col(255, 90, 90), col(255, 210, 60), col(90, 200, 255), col(120, 220, 120), col(220, 120, 255)][i % 5])
        for i in range(90)]

def caption(c, t):
    for spk, st, a, txt in lines:
        en = st + len(a) / SR
        if st <= t < en + 0.2:
            words = txt.split()
            per = (en - st) / len(words)
            k = int((t - st) / per)
            chunk = (k // 5) * 5
            shown = words[chunk:chunk + 5]
            colr = col(255, 214, 10) if spk == "max" else col(90, 220, 255)
            name = "MAX" if spk == "max" else "MR. BUBBLES"
            text(c, " ".join(shown).upper(), W / 2, 1035, 54, col(255, 255, 255), stroke=12)
            text(c, name, W / 2, 965, 34, colr, stroke=8)
            return

# ------------------------------------------------------------------ audio mix
events = [("pop", l3[0]), ("whoosh", l3[0] - 0.1), ("pop", think[0] + 0.2), ("ding", think[1] - 0.15),
          ("ding", l6[0]), ("pop", l6[0] + 0.1)]
for k in range(int(think[1] - think[0])):
    events.append(("tick", think[0] + 0.3 + k))
voice = max_audio + fish_audio
wav = OUT + ".wav"
write_wav(wav, synth_audio(dur, events, 21, voice=voice, music_vol=0.5))

# ------------------------------------------------------------------ render
info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
surface = skia.Surface.MakeRaster(info)
proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                         "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
                        stdin=subprocess.PIPE)
for fi in range(int(dur * FPS)):
    t = fi / FPS
    K["jump"].keys = K["jump"].keys  # keyframed jumps + procedural celebration
    c = surface.getCanvas()
    c.clear(skia.ColorWHITE)
    c.save()
    z, fx, fy = cam["z"].at(t), cam["x"].at(t), cam["y"].at(t)
    if l3[0] <= t < l3[0] + 0.35:           # camera shake on surprise
        fx += math.sin(t * 90) * 10; fy += math.cos(t * 70) * 8
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-fx, -fy)
    c.drawPicture(bg_pic)
    draw_window(c, t); draw_clock(c, t); draw_tank(c, t)
    fish.draw(c, t)
    draw_tank_front(c)
    # kid (with procedural celebration jump)
    extra = celebrate_jump(t)
    c.save(); c.translate(0, -extra)
    P = kid.draw(c, t)
    c.restore()
    hx, hy = P["x"], P["y"] - extra - 400
    if l3[0] <= t < l3[0] + 1.2:
        draw_image_center(c, ICON_EXCL, hx + 120, hy - 40, back_out((t - l3[0]) / 0.25), 1 - smooth((t - l3[0] - 0.9) / 0.3), -10)
    if l2[0] + 1.5 <= t < l2[1]:
        draw_image_center(c, ICON_SWEAT, hx - 120, hy + 10 + (t - l2[0]) * 6, back_out((t - l2[0] - 1.5) / 0.3), 1, 0)
    if think[0] + 0.2 <= t < think[1] - 0.2:
        k = t - think[0]
        draw_image_center(c, ICON_Q, hx + 130, hy - 60 + math.sin(k * 4) * 8, back_out((k - 0.2) / 0.3), 1, math.sin(k * 3) * 10)
    if think[1] - 0.2 <= t < l5[1] + 0.6:
        k = t - (think[1] - 0.2)
        draw_image_center(c, ICON_IDEA, hx, hy - 110, back_out(k / 0.3) * (1 + 0.05 * math.sin(k * 10)), 1 - smooth((t - l5[1] - 0.3) / 0.3))
    c.restore()
    # confetti (screen space)
    if t >= l6[0]:
        k = t - l6[0]
        for (x, y0, sp, rot, cc) in CONF:
            y = y0 + sp * k
            c.save(); c.translate(x + math.sin(k * 3 + rot) * 30, y); c.rotate(rot + k * 200)
            c.drawRect(skia.Rect(-9, -5, 9, 5), paint(cc)); c.restore()
    caption(c, t)
    # vignette + logo
    text(c, "IQuarium", 150, 70, 40, col(90, 220, 255), stroke=8)
    proc.stdin.write(surface.makeImageSnapshot().toarray().tobytes())
proc.stdin.close(); proc.wait()
os.remove(wav)
print("done", round(dur, 1))
