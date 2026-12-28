from engine import *
S = {}
def scene(f): S[f.__name__] = f; return f
ROLE = dict(you="Y", jersey="Y", mom="M", coach="K", dax="D", priya="P", host="H", shoe="S", grandma="G", dentist="O")
class T:
    """Per-frame context: t local time, d duration, h hero height, s(i) segment start, ck click times (local)."""
    def __init__(s, b, g, h, amp):
        s.b, s.g, s.t, s.d, s.h = b, g, g - b["start"], b["end"] - b["start"], h; s.ck = [k[0] - b["start"] for k in b["clicks"]]
        s.sp = next((x[0] for x in b.get("say", []) if x[1] <= g <= x[2]), None); s.amp = amp
    def s(s, i): return s.b["segs"][i][1] - s.b["start"]
    def e(s, i): return s.b["segs"][i][2] - s.b["start"]
    def say(s, i): return s.b["say"][min(i, len(s.b["say"]) - 1)][1] - s.b["start"]
    def key(s, k):  # int = segment number, float = seconds
        return s.s(k) if isinstance(k, int) else k
    def at(s, d):
        if not isinstance(d, dict): return d, None, 1
        ks = sorted((s.key(k) if k else 0, v) for k, v in d.items()); i = max([j for j, (a, _) in enumerate(ks) if a <= s.t] or [0])
        return ks[i][1], (ks[i - 1][1] if i else None), (min(1, (s.t - ks[i][0]) / .28) if i else 1)
    def talk(s, r): return s.amp if s.sp == r else 0
    def since(s, i=0): return s.t - s.ck[i] if i < len(s.ck) else -1
def cam(c, T, *shots):
    """shots: (when, (zoom,x,y) from, (zoom,x,y) to)"""
    ks = [(T.key(a) if a else 0, f, to) for a, f, to in shots]; i = max(j for j, k in enumerate(ks) if k[0] <= T.t or j == 0); a, f, to = ks[i]; e = ks[i + 1][0] if i + 1 < len(ks) else T.d
    k = (T.t - a) / max(.1, e - a); k = k * (2 - k) if k < 1 else 1; z, x, y = (lerp(m, n, k) for m, n in zip(f, to))
    x += sin(T.g * .7) * 5 / z; y += cos(T.g * .9) * 4 / z; z = max(z, 1.02); hw, hh = 960 / z, 540 / z; x = min(max(x, hw), W - hw); y = min(max(y, hh), H - hh)
    c.translate(960, 540); c.scale(z, z); c.translate(-x, -y)
FULL = (1.03, 960, 540)
def A(c, T, who, x, pose="idle", ex="neutral", y=G, h=None, flip=1, look=(0, 0), prop=None, walk=None, k=7.6, seed=None, role=None, **kw):
    p, pf, kp = T.at(pose); e, _, _ = T.at(ex); r = role or (ROLE.get(who) if isinstance(who, str) else None)
    hh = h or (T.h if who in ("you", "jersey") else dict(mom=65, coach=72, dax=78, priya=63, host=70, shoe=71, grandma=60, dentist=69, neighbor=66, kid=48, teacher=68).get(who, 66) if isinstance(who, str) else 66)
    person(c, who, x, y, hh, k, p, e, T.talk(r) if r else 0, T.g, flip, look, seed if seed is not None else (sum(map(ord, who)) % 7 if isinstance(who, str) else 1), prop, walk, pose_from=pf, kpose=kp, **kw)
def pop(c, T, s, x, y, sz, t0=0, col="#FFFFFF", rot=0, t1=99):
    q = T.t - (T.key(t0) if t0 else 0)
    if q < 0 or T.t > t1: return
    m = c.getTotalMatrix(); z = m.getScaleX(); p = m.mapXY(x, y); sz = min(sz * z, max(sz, 110)); w = font(sz).measureText(s) / 2 + sz * .1   # captions live in screen space, never cropped by the camera
    if w > 900: sz *= 900 / w; w = 900
    px = min(max(p.x(), w + 40), W - w - 40); py = min(max(p.y(), sz * .62 + 24), H - sz * .62 - 24)
    if py < 190 and px - w < 300: px = 300 + w
    c.save(); c.resetMatrix(); text(c, s, px, py, sz, col, rot=rot, scale=max(.01, back(q / .28))); c.restore()
def fmt(h): h = int(round(h)); return f"{h // 12}'{h % 12}\""
def vig(c, col="#0F1338", a=110):
    c.drawRect(skia.Rect.MakeXYWH(-W, -H, 3 * W, 3 * H), skia.Paint(Shader=skia.GradientShader.MakeRadial((960, 540), 1150, [C(col, 0), C(col, 0), C(col, a)], [0, .45, 1])))
def giant(c, T, x=960, y=1240, size=1050, pose="idle", ex="worry", look=(0, 0), who="jersey", **k): person(c, who, x, y, 80, size / 80, *(lambda p: (p[0],))(T.at(pose)), T.at(ex)[0], T.talk("Y"), T.g, 1, look, 9, None, k.get("walk"), shadow=False, pose_from=T.at(pose)[1], kpose=T.at(pose)[2])
def street_bits(c, T, y=1070, n=9, flash=True):
    for i in range(n): car(c, (i * 230 + (T.g * 26 if i % 2 else 0)) % 2100 - 80, y - i % 2 * 26, .62, CROWD_TOP[i % 8], T.g, flash)

# ================= cold open
@scene
def giant_city(c, T):
    cam(c, T, (0, (1.75, 960, 940), (1.03, 960, 540))); s_city(c, T.g, "sunset", 1080, False); giant(c, T, 960, 1150, 1000, "idle", "worry"); s_near(c, "#5E3A78"); heli(c, 520, 330, .7, T.g); heli(c, 1420, 240, .6, T.g, -1); street_bits(c, T)
    pop(c, T, "256 FEET", 1500, 640, 120, 1.5, YEL, -4)
def s_near(c, n, gap=(700, 1220), hh=1):
    r = random.Random(8)
    for i in range(-1, 12):
        x = i * 185 + r.uniform(-15, 15); h = r.uniform(130, 330) * hh
        if gap[0] - 120 < x < gap[1]: h = min(h, 95)
        tower(c, x, 150, h, n if i % 2 else shade(n, 1.15), i, 1040, .7)
    c.drawRect(skia.Rect.MakeXYWH(-W, 1035, 3 * W, 200), fillp("#4B4F5E")); line(c, [(-W, 1035), (2 * W, 1035)], 5)
@scene
def giant_face(c, T):
    if T.t < T.say(1): cam(c, T, (0, (1.05, 960, 540), (1.25, 960, 500))); s_city(c, T.g, "sunset", 1300, False); giant(c, T, 960, 2620, 2500, "idle", "worry", (sin(T.g * 1.6), -.4)); [heli(c, 960 + cos(T.g * .8 + a) * 760, 330 + sin(T.g * .8 + a) * 180, .9, T.g, -1 if sin(T.g * .8 + a) > 0 else 1) for a in (0, 2.1, 4.2)]
    else:
        cam(c, T, (0, (1.1, 1000, 560), (1.02, 900, 540))); s_city(c, T.g, "sunset", 760); floor(c, "#5B6072", 760); [rect(c, i * 300 - T.g * 0, 915, 160, 14, YEL, 0) for i in range(8)]
        rect(c, 620, 250, 860, 560, None, 0); limbc = "#F2B184"; rect(c, 700, -300, 330, 900, limbc, 12); rect(c, 700, 480, 330, 120, "#FFFFFF", 12, 20); p = skia.Path(); p.moveTo(620, 900); p.lineTo(650, 560); p.quadTo(860, 500, 1060, 580); p.cubicTo(1200, 660, 1540, 640, 1560, 900); p.close(); shape(c, p, "#E8453C", 13); rect(c, 590, 880, 1000, 70, "#FFFFFF", 12, 30); [line(c, [(980 + i * 90, 590 + i * 22), (930 + i * 90, 690 + i * 14)], 16, "#FFFFFF") for i in range(4)]
        for i in range(4): car(c, 100 + i * 150, 900 + i % 2 * 60, 1.0, CROWD_TOP[i], T.g, True)
        [car(c, 1700 + i * 170, 940, 1.0, CROWD_TOP[i + 4], T.g, True) for i in range(2)]; [A(c, T, extra(i), 250 + i * 160, "fear", "shock", 1040, 60, k=2.6, seed=i) for i in range(4)]
@scene
def giant_eye(c, T): cam(c, T, (0, (1.05, 960, 540), (1.5, 960, 560))); flat(c, "#A85A86"); giant(c, T, 960, 4300, 4300, "idle", "sad", (0, .5)); pop(c, T, "4 WORDS", 960, 150, 150, 1.6, YEL, -3)
@scene
def rewind(c, T):
    cam(c, T, (0, FULL, FULL)); k = min(1, T.t / 2.2)
    if T.t < 2.2:
        s_city(c, T.g, "sunset", 1080, False); giant(c, T, 960, 1150, lerp(1000, 40, k * k), "up", "shock"); s_near(c, "#5E3A78"); [c.drawRect(skia.Rect.MakeXYWH(-100, (i * 160 - T.t * 2400) % 1200 - 60, 2200, 16), fillp("#FFFFFF", 90)) for i in range(7)]; poly(c, [(760, 440), (560, 560), (760, 680)], "#FFFFFF"); poly(c, [(980, 440), (780, 560), (980, 680)], "#FFFFFF"); pop(c, T, "11 DAYS AGO", 960, 820, 110, .5, YEL)
    else: s_kitchen(c, T.g); q = (T.t - 2.2) / (T.d - 2.2); A(c, T, "you", lerp(120, 760, q), "wave", "happy", h=64, walk=T.t * 9)
@scene
def title(c, T):
    cam(c, T, (0, FULL, (1.1, 960, 540))); rays(c, "#F2B632", YEL, T.g); hh = 64 + 7 * int(max(0, T.t - .9) / .3); hh = min(hh, 106); A(c, T, "you", 960, "shrug", "worry", 1090, hh, k=6.2)
    pop(c, T, "WHAT IF YOU GREW", 960, 120, 104, .0); pop(c, T, "1 INCH", 420, 520, 180, .7, "#E8453C", -6); pop(c, T, "EVERY TIME", 1500, 440, 100, 1.3, rot=5); pop(c, T, "YOU LIED?", 1500, 580, 140, 1.7, "#E8453C", 5)
# ================= day 1
@scene
def you_intro(c, T):
    if T.t < T.say(2): cam(c, T, (0, (1.3, 760, 640), (1.1, 860, 560)), (T.say(1), (1.9, 760, 640), (1.7, 760, 660))); s_bed(c, T.g); A(c, T, "you", 760, {0: "idle", 1.1: "wave"}, "happy", look=(.2, 0)); pop(c, T, "THAT'S YOU", 1100, 520, 80, .5, YEL, -5, T.say(1)); pop(c, T, fmt(64), 1010, 640, 90, T.say(1) + .1, YEL)
    else: cam(c, T, (0, (1.3, 700, 560), (1.6, 620, 500))); s_bed(c, T.g); A(c, T, dict(LOOK["you"], hr=11.5), 700, "up", "happy", h=44, prop=ph_ball, role="Y"); pop(c, T, "AGE 6", 1010, 420, 90, T.say(2) + .2, YEL, 5)
@scene
def dream(c, T):
    a, b, d = T.say(1), T.say(2), T.say(3)
    by = lambda x: 940 - abs(sin(T.g * 7)) * 230
    if T.t < b: cam(c, T, (0, (1.0, 960, 540), (1.15, 960, 600))); c.save(); c.translate(-(T.t * 260) % 800, 0); s_street(c, T.g); c.restore(); A(c, T, "you", 860, "reach", "happy", walk=T.t * 11); ball(c, 1050, by(0), 46, T.g * 300); pop(c, T, "BUS →", 1500, 300, 100, a, YEL)
    elif T.t < d: 
        cam(c, T, (0, (1.35, 900, 640), (1.5, 900, 640))); s_room(c, T.g, "#A9E0EA", "#7CC4CC"); [line(c, [(x, 0), (x, 860)], 3, "#FFFFFF") for x in range(0, 1920, 110)]; [line(c, [(0, y), (1920, y)], 3, "#FFFFFF") for y in range(30, 860, 110)]
        A(c, T, "you", 860, "reach", "happy"); line(c, [(860, 0), (860, 330)], 16, "#B9BECC"); circ(c, 860, 340, 70, "#B9BECC", 6, 26); [line(c, [(805 + i * 22, 380 + (T.g * 900 + i * 90) % 480), (805 + i * 22, 410 + (T.g * 900 + i * 90) % 480)], 6, "#5EC2F0") for i in range(6)]; ball(c, 1050, by(0), 46, T.g * 300); rect(c, 560, 760, 700, 220, "#FFFFFF", 7, 50); [circ(c, 600 + i * 70, 760 + sin(T.g * 2 + i) * 6, 34, "#FFFFFF", 5) for i in range(10)]
    else:
        cam(c, T, (0, (1.2, 760, 600), (1.3, 900, 620)), (d + 1.6, (1.7, 1300, 560), (1.9, 1300, 540))); s_street(c, T.g, "night"); A(c, T, "you", 700, "reach", "happy"); ball(c, 890, by(0), 46, 0); [ball(c, 330 + i * 90, 950, 40, 40 * i) for i in range(3)]; house(c, 1300, 960, 2.0, "#F2C14E", "#8A4A3C", True); A(c, T, "neighbor", 1300, "cross", "tired", 1010); 
@scene
def growing_others(c, T):
    cam(c, T, (0, FULL, (1.15, 960, 560))); s_room(c, T.g, "#F2B6A0", "#C98F63"); q = ease(T.t / 3)
    for i, x in enumerate((250, 560, 1360, 1670)): A(c, T, extra(i + 3), x, "idle", "happy", h=lerp(56, 76 + i * 2, q), seed=i)
    A(c, T, "you", 960, {0: "stiff", 2.6: "sad"}, {0: "happy", 2.6: "worry"}, look=(sin(T.g * 2), -.8)); pop(c, T, "...HOPING", 960, 380, 70, 3.2, YEL)
@scene
def tryout(c, T):
    s1 = T.s(1); cam(c, T, (0, (1.1, 960, 560), (1.35, 1000, 600)), (1, (1.9, 1120, 500), (2.1, 1120, 480)), (s1 + 2.6, (1.5, 960, 600), (1.7, 840, 640))); s_gym(c, T.g); hoop(c, 1720, 300); A(c, T, "you", 780, {0: "stiff", 1: "sad"}, {0: "happy", s1 + 2.4: "sad"}, look=(.8, -.7)); A(c, T, "coach", 1130, {0: "hips", 1: "show", s1 + 2.4: "pointup"}, "worry", flip=-1, look=(.7, .8))
@scene
def dax_laugh(c, T):
    a, s1 = T.say(1), T.s(1); cam(c, T, (0, (1.05, 960, 540), (1.15, 1100, 540)), (a, (1.2, 1300, 520), (2.2, 1320, 430)), (1, (1.7, 1310, 440), (1.9, 1310, 430)), (s1 + 1.5, (1.3, 960, 600), (1.4, 900, 620))); s_gym(c, T.g); A(c, T, extra(2), 1600, "facepalm", "happy", seed=2, h=70); A(c, T, extra(6), 1040, "hips", "happy", seed=4, h=72); A(c, T, "dax", 1320, {0: "cross", 1: "point"}, {0: "smug", 1: "happy"}, look=(-.8, .5), flip=-1); A(c, T, "you", 640, "sad", "sad", look=(.8, -.3)); pop(c, T, fmt(78), 1560, 330, 90, a, YEL)
@scene
def walk_home(c, T):
    a = T.say(1)
    if T.t < a + 1.5: cam(c, T, (0, (1.6, 820, 620), (2.4, 820, 580))); s_gym(c, T.g); [A(c, T, extra(i + 9), 360 + i * 210 + (i > 1) * 260, "up" if i % 2 else "hips", "happy", h=74, seed=i) for i in range(5)]; A(c, T, "you", 820, "idle", {0: "happy", a: "sad"})
    else: cam(c, T, (0, (1.1, 960, 560), (1.02, 960, 540))); s_street(c, T.g, "dusk"); A(c, T, "you", 420 + (T.t - a) * 150, "sad", "sad", walk=T.t * 5.5); ball(c, 250 + (T.t - a) * 150, 930, 42, T.g * 160)
@scene
def kitchen_lie(c, T):
    s2 = T.s(2); cam(c, T, (0, (1.25, 1000, 600), (1.4, 1000, 580)), (1, (1.15, 900, 580), (1.3, 1000, 560)), (T.say(3), (2.3, 1180, 560), (2.5, 1180, 550)), (2, (2.1, 640, 600), (2.6, 640, 560))); s_kitchen(c, T.g); emoji(c, "🍝", 1450, 540, 130); [cloud(c, 1450 + sin(T.g * 2 + i) * 12, 430 - (T.g * 40 + i * 40) % 90, .22, "#FFFFFF", 150) for i in range(2)]
    A(c, T, "mom", 1180, {0: "wave", 1: "facepalm", 3.6: "show", T.say(3): "hold"}, "happy", flip=-1, look=(.6, 0)); A(c, T, "you", 640, {0: "sad", 2: "shrug"}, {0: "sad", T.say(3): "worry", 2: "happy", T.ck[0]: "shock"}, look=(.6, 0)); burst(c, 640, 760, 170, T.since(), YEL)
@scene
def spine(c, T):
    cam(c, T, (0, (1.1, 960, 540), (1.5, 960, 560))); rays(c, "#3E2F6E", "#4B3A86", T.g); j = max(0, 1 - abs(T.t - 1.5) * 4)
    for i in range(7): y = 180 + i * 125 - (j * 26 if i < 3 else 0); rect(c, 960 - 95 + sin(i) * 10, y, 190, 74, "#F7EBD0", 9, 30); [poly(c, [(960 + q * 95 + sin(i) * 10, y + 20), (960 + q * 185, y + 38), (960 + q * 95 + sin(i) * 10, y + 56)], "#E9D9B0", 8) for q in (-1, 1)]
    burst(c, 960, 540, 240, T.t - 1.45, YEL); pop(c, T, "CLICK", 1430, 480, 160, 1.45, YEL, -8)
@scene
def jeans(c, T):
    a = T.say(1); cam(c, T, (0, (1.2, 1100, 640), (1.3, 1100, 660)), (a, (1.2, 760, 600), (1.9, 760, 820))); night = T.t < a; s_bed(c, T.g, night)
    if night: A(c, T, "mom", -900, h=60); c.save(); c.translate(1560, 700); circ(c, -190, -40, 80, "#F2B184", 6); hr = [( -270, -40), (-280, -110), (-200, -140), (-110, -110), (-110, -40), (-190, -85)]; poly(c, hr, "#4A2A1E"); line(c, [(-225, -30), (-200, -26)], 6); line(c, [(-180, -26), (-155, -30)], 6); rect(c, -110, -80 + sin(T.g * 2) * 5, 400, 120, "#3FA7A0", 7, 40); c.restore(); [text(c, "Z", 1420 + i * 60, 520 - i * 60 - sin(T.g * 2) * 10, 50 + i * 16, "#FFFFFF") for i in range(3)]
    else: A(c, T, dict(LOOK["you"], ), 760, {0: "idle", a + 1.4: "shrug"}, {0: "tired", a + 1: "shock"}, look=(0, .9), role="Y"); [rect(c, 760 + q * 30 - 24, 893, 48, 26, "#F2B184", 5) for q in (-1, 1)]; pop(c, T, "?!", 960, 420, 130, a + 1.5, YEL, 8)
@scene
def doorframe(c, T):
    b = T.say(2); cam(c, T, (0, (1.3, 640, 560), (1.6, 520, 640)), (T.say(1), (2.2, 480, 640), (2.5, 480, 560)), (b, (2.9, 480, 520), (3.1, 480, 490))); s_kitchen(c, T.g); A(c, T, "you", 385, "stiff", {0: "neutral", b: "shock"}, look=(.4, -.9)); yy = 960 - 64 * 7.6
    for i in range(10): line(c, [(464, yy + 38 + i * 36), (488, yy + 38 + i * 36)], 3)
    line(c, [(462, yy), (490, yy)], 5, "#E8453C"); text(c, "16", 512, yy, 22, "#E8453C", 4, 0)
    if T.t > b: line(c, [(440, yy - 9), (500, yy - 9)], 4, "#3FA7A0"); pop(c, T, "+1 INCH", 590, yy - 20, 34, b + .4, YEL)
@scene
def kitchen_morning(c, T):
    n, a = T.s(2), T.say(3)
    if a < T.t < a + 3.2: cam(c, T, (0, (1.4, 900, 600), (1.6, 900, 600))); s_bed(c, T.g, True); A(c, T, "you", 900, "phone", "shock", prop=ph_phone); c.drawRect(skia.Rect.MakeXYWH(-W, -H, 3 * W, 3 * H), fillp("#8FD3FF", 30)); pop(c, T, "3:07 AM", 1300, 420, 110, a + .2, YEL)
    else: cam(c, T, (0, (1.2, 960, 580), (1.3, 960, 580)), (1, (2.0, 700, 580), (2.2, 700, 560)), (a + 3.2, (1.6, 700, 620), (2.0, 700, 560))); s_kitchen(c, T.g); A(c, T, "mom", 1220, "hold", "happy", flip=-1, look=(.6, 0)); A(c, T, "you", 700, {0: "idle", 1: "hips"}, {0: "tired", 1: "happy", 2: "smug", a + 3.2: "shock"}, look=(.4, 0)); burst(c, 700, 740, 170, T.since(), YEL)
@scene
def one_lie(c, T): cam(c, T, (0, FULL, (1.15, 960, 540))); rays(c, "#E8453C", "#D63A32", T.g); pop(c, T, "1 LIE", 560, 540, 220, .1); pop(c, T, "= 1 INCH", 1340, 540, 190, .85, YEL)
# ================= rules
@scene
def priya_intro(c, T): a = T.say(1); cam(c, T, (0, (1.05, 960, 540), (1.15, 1000, 560)), (a, (1.8, 1130, 600), (2.1, 1130, 600))); s_bed(c, T.g); A(c, T, "you", 700, "shrug", "worry", look=(.7, 0)); A(c, T, "priya", 1130, {0: "wave", T.say(2): "show"}, "happy", flip=-1, look=(.6, 0), prop=ph_tape if T.t > a else None); pop(c, T, "PRIYA", 1420, 420, 100, a, "#E86AA6", 5)
@scene
def test1(c, T):
    cam(c, T, (0, (1.6, 1130, 600), (1.7, 1130, 600)), (1, (1.5, 760, 600), (1.7, 760, 560)), (2, (1.9, 1130, 600), (2, 1130, 590)), (3, (1.6, 760, 580), (1.8, 760, 550)), (4, (2.1, 1130, 600), (2.3, 1130, 590)), (5, (1.7, 760, 580), (1.2, 900, 540))); s_bed(c, T.g)
    A(c, T, "you", 760, {0: "idle", 1: "hips", 3: "hold", 5: "up"}, {0: "worry", 1: "smug", 3: "happy", 5: "happy", T.ck[2]: "shock"}, look=(.5, 0)); A(c, T, "priya", 1130, "show", {0: "neutral", 2: "happy", 4: "happy", T.ck[2]: "shock"}, flip=-1, look=(.6, -.3), prop=ph_tape); [burst(c, 760, 740, 170, T.since(i), YEL) for i in range(3)]
    if T.t > T.s(5): emoji(c, "🐴", 480, 470 + sin(T.g * 5) * 10, 170); emoji(c, "🦷", 580, 590, 70)
@scene
def priya_shock(c, T): s1 = T.s(1); cam(c, T, (0, (2.2, 1130, 610), (2.4, 1130, 600)), (1.6, (1.4, 960, 580), (1.5, 960, 580)), (1, (2.0, 1130, 600), (2.5, 1130, 580))); s_bed(c, T.g); A(c, T, "you", 760, "shrug", "shock", look=(.6, 0)); A(c, T, "priya", 1130, {0: "show", s1 + 2.2: "up"}, {0: "shock", s1 + 2.2: "happy"}, flip=-1, look=(sin(T.g * 3) * .8, .3 if int(T.t) % 2 else -.4) if T.t < s1 else (.3, 0), prop=ph_tape if T.t < s1 else None)
def board(c, T, n, head, x0=330):
    s_room(c, T.g, "#F6D9A8", "#C98F63", "lab"); text(c, f"RULE {n}", 800, 200, 90, "#E8453C", 0); pop(c, T, head, 800, 330, 66, .8, INK) if 0 else text(c, head, 800, 320, 62, INK, 0)
@scene
def rule1(c, T):
    a, b = T.say(3), T.say(4); cam(c, T, (0, FULL, (1.1, 900, 520)), (a, (1.25, 760, 560), (1.4, 760, 560)), (b, (1.6, 1450, 600), (1.8, 1450, 580))); board(c, T, 1, "IT MUST BE A REAL LIE")
    if T.t > a: emoji(c, "🦘", 640, 510, 190); pop(c, T, "SYDNEY!", 980, 480, 80, a + .8, "#3B5BA9"); pop(c, T, "+0", 980, 610, 110, b - .5, "#8C8794")
    A(c, T, "you", 280, {0: "idle", a: "pointup", b: "shrug"}, {0: "neutral", a: "smug", b: "worry"}); A(c, T, "priya", 1480, {0: "point", a: "cross", b: "facepalm"}, {0: "happy", b: "tired"}, flip=-1)
@scene
def rule2(c, T): a = T.say(2); cam(c, T, (0, FULL, (1.1, 900, 520)), (a, (1.5, 420, 600), (1.7, 420, 600))); board(c, T, 2, "SOMEBODY HAS TO HEAR IT"); emoji(c, "👂", 800, 530, 200); A(c, T, "you", 300, {0: "idle", a: "hips"}, {0: "neutral", a: "smug"}, look=(.9 if T.t > a else 0, 0)); A(c, T, "priya", 1480, "point", "happy", flip=-1); pop(c, T, "hey, handsome", 590, 640, 40, a + .6, "#E86AA6", -4) if T.t < T.d - 1.7 else pop(c, T, "...", 640, 470, 70, T.d - 1.7, "#8C8794")
@scene
def rule3(c, T): s2 = T.s(2); cam(c, T, (0, FULL, (1.1, 900, 520)), (1, (2.0, 215, 600), (2.2, 215, 620)), (2, (1.03, 960, 540), (1.12, 900, 540))); board(c, T, 3, "YOU CAN TAKE IT BACK"); text(c, "TRUTH = -1 INCH", 800, 560 + sin(T.g * 3) * 6, 84, "#3FA7A0", 0); A(c, T, "you", 215, {0: "idle", 1: "hold", 2: "up"}, {0: "neutral", 1: "sad", 2: "happy"}, look=(.7, 0)); A(c, T, "priya", 1480, {0: "pointup", 1: "hips", 2: "up"}, "happy", flip=-1, look=(.5, 0)); burst(c, 215, 740, 170, T.since(), "#8FD3FF")
@scene
def idea(c, T):
    s1 = T.s(1); a = T.say(2); cam(c, T, (0, (1.2, 940, 560), (1.3, 940, 570)), (a, (1.9, 760, 560), (2.2, 760, 540)), (a + 1.6, (1.9, 1130, 600), (2.2, 1130, 590)), (1, (2.3, 1130, 590), (2.5, 1130, 585))); s_bed(c, T.g); sm = "smug" if T.t > a + .8 else "neutral"; A(c, T, "you", 760, {0: "idle", a: "think"}, sm, look=(.8, 0)); A(c, T, "priya", 1130, {0: "show", 2.6: "think"}, "smug" if T.t > a + 1.8 else "neutral", flip=-1, look=(.8, -.2), prop=ph_tape if T.t < 2.6 else None); pop(c, T, "💡" if 0 else "!", 945, 380, 160, a + 1, YEL)
@scene
def target(c, T):
    cam(c, T, (0, FULL, (1.12, 960, 520))); rays(c, "#3B5BA9", "#4668BD", T.g); A(c, T, "you", 620, "hips", "smug", 1060, look=(.7, -.6), k=7.4); poly_sil(c, T, 1080); [line(c, [(1250, 1060 - (68 + i) * 7.4), (1310, 1060 - (68 + i) * 7.4)], 5, "#FFFFFF") for i in range(13)]; line(c, [(1250, 1060 - 80 * 7.4), (1250, 1060 - 68 * 7.4)], 7, "#FFFFFF"); pop(c, T, "6'8\"", 1080, 380, 120, .2, YEL); n = int(max(0, min(12, (T.t - T.say(2)) * 9))); 
    if n: text(c, f"{n} LIES", 1590, 540, 120, "#FFFFFF")
def poly_sil(c, T, x): c.saveLayerAlpha(None, 130) if hasattr(c, "saveLayerAlpha") else c.save(); person(c, dict(LOOK["jersey"], skin="#1B2A55", top="#1B2A55", bot="#1B2A55", shoe="#1B2A55", hair="#1B2A55"), x, 1060, 80, 7.4, "hips", "closed", 0, T.g); c.restore()
# ================= fun
@scene
def dentist(c, T): cam(c, T, (0, (1.15, 960, 560), (1.25, 960, 560)), (1, (1.7, 1150, 560), (1.8, 1150, 560)), (2, (1.8, 720, 600), (2.1, 720, 580))); s_room(c, T.g, "#CFEFF0", "#9CCBD0", "dentist"); rect(c, 560, 780, 330, 60, "#3FA7A0", 7, 20); rect(c, 540, 560, 60, 270, "#3FA7A0", 7, 20); rect(c, 700, 840, 50, 120, "#8C8794", 6); A(c, T, "dentist", 1150, {0: "idle", 1: "pointup"}, "neutral", flip=-1, look=(.8, 0)); A(c, T, "you", 700, "sit", {0: "worry", 2: "happy", T.ck[0]: "shock"}, 975, look=(.6, 0)); burst(c, 720, 740, 170, T.since(), YEL)
@scene
def baby(c, T): a, s1 = T.say(1), T.s(1); cam(c, T, (0, (1.1, 1000, 560), (1.2, 1050, 560)), (a, (3.0, 1060, 660), (3.4, 1060, 650)), (1, (1.9, 700, 580), (2.1, 700, 570))); s_street(c, T.g); A(c, T, "neighbor", 1130, "hold", "happy", flip=-1, look=(.6, .3)); c.save(); c.translate(1125, 725 + sin(T.g * 3) * 4); ph_baby(c, 9); c.restore(); A(c, T, "you", 700, {0: "idle", 1: "hold"}, {0: "neutral", a: "shock", 1: "happy"}, look=(.8, .2)); burst(c, 700, 740, 170, T.since(), YEL)
@scene
def grandma(c, T):
    a = T.say(1); cam(c, T, (0, (1.1, 960, 560), (1.2, 960, 560)), (a, (1.8, 960, 640), (2.0, 960, 640)), (1, (1.9, 1230, 600), (2.0, 1230, 600)), (2, (1.9, 680, 580), (2.1, 680, 570))); s_room(c, T.g, "#E7C6E0", "#B98A5A", "living"); A(c, T, "grandma", 1230, "hold", "happy", flip=-1, look=(.6, 0)); A(c, T, "you", 680, {0: "idle", 2: "up"}, {0: "neutral", a: "shock", 2: "happy"}, look=(.7, .1))
    c.save(); c.translate(960, 660 + sin(T.g * 2) * 4); [limb(c, x, -70, q, q, 62, 62, 40, "#7DBB5A", "#E8453C", 6) for x, q in ((-60, -50), (60, 50), (0, 180))]; rect(c, -70, -95, 140, 190, "#7DBB5A", 7, 14); [line(c, [(-66, y), (66, y)], 12, "#E8453C") for y in (-50, 0, 50)]; c.restore(); burst(c, 680, 740, 170, T.since(), YEL)
def card(c, T, i, col, em, line_, pose, ex):
    rays(c, col, shade(col, .9), T.g); A(c, T, "you", 620, pose, ex, 1080, k=8.6); emoji(c, em, 1290, 430 + sin(T.g * 5) * 12, 300); text(c, line_, 1290, 740, 74, rot=-3); burst(c, 620, 760, 200, T.since(i), YEL)
def cards(c, T, L):
    i = max([j for j in range(len(L)) if j == 0 or T.t > T.ck[j - 1] + .42]); cam(c, T, (0, FULL, (1.06, 960, 540))); card(c, T, i, *L[i])
@scene
def montage(c, T): cards(c, T, [("#6C4BD1", "🎙️", "BEST PODCAST EVER", "up", "happy"), ("#3FA7A0", "🚗", "5 MINUTES AWAY", "phone", "smug"), ("#E86A5C", "👋", "OF COURSE! ...DAVE?", "wave", "worry"), ("#F2894B", "🍕", "WASN'T ME", "shrug", "neutral"), ("#3B5BA9", "😤", "I'M NOT EVEN MAD", "cross", "angry")])
@scene
def shop(c, T): cards(c, T, [("#4B4F5E", "🔋", "PHONE DIED", "phone", "worry"), ("#5EC2F0", "🐠", "MY DOG IS SICK", "hold", "sad"), ("#8A4A3C", "🎬", "SEEN IT. CLASSIC.", "hips", "smug")])
@scene
def last_inch(c, T): s1 = T.s(1); cam(c, T, (0, (1.05, 960, 540), (1.15, 1000, 540)), (1, (1.9, 700, 540), (2.3, 700, 500))); s_room(c, T.g, "#F2E2B8", "#C98F63", "class"); A(c, T, "teacher", 1330, "point", "neutral", flip=-1, look=(.6, 0)); A(c, T, "you", 700, {0: "think", 1: "hips"}, {0: "worry", 1: "happy"}, look=(.4, 0)); burst(c, 700, 700, 170, T.since(), YEL)
@scene
def tall_reveal(c, T): cam(c, T, (0, (1.5, 960, 760), (1.05, 960, 540))); rays(c, "#F2B632", YEL, T.g); A(c, T, "you", 960, "hips", "smug", 1090, k=11.5); pop(c, T, "6'8\"", 1480, 420, 210, .2, "#E8453C", 6)
@scene
def problems(c, T):
    a, b, d = T.say(1), T.say(2), T.say(3)
    if T.t < b:
        cam(c, T, (0, (1.05, 960, 540), (1.2, 960, 560)), (a, (1.1, 960, 560), (1.25, 960, 600))); s_room(c, T.g, "#A9E0EA", "#7CC4CC"); [line(c, [(x, 0), (x, 860)], 3, "#FFFFFF") for x in range(0, 1920, 110)]; [line(c, [(0, y), (1920, y)], 3, "#FFFFFF") for y in range(30, 860, 110)]
        A(c, T, "you", 900, "shrug", "tired", look=(.6, .5)); line(c, [(1920, 610), (1160, 610)], 16, "#B9BECC"); circ(c, 1150, 620, 30, "#B9BECC", 6, 50); [line(c, [(1120 - (T.g * 700 + i * 37) % 190, 600 + i * 12), (1090 - (T.g * 700 + i * 37) % 190, 602 + i * 13)], 6, "#5EC2F0") for i in range(6)]; rect(c, 560, 800, 760, 190, "#FFFFFF", 7, 50)
    elif T.t < d: cam(c, T, (0, (1.2, 1300, 640), (1.4, 1450, 700))); s_bed(c, T.g, True); [rect(c, 1130 - i * 8, 690 + i * 46, 160, 34, "#F2B184", 6, 16) for i in range(2)]; [circ(c, 1120, 700 + i * 46 + sin(T.g * 6) * 4, 30, "#F2B184", 6, 40) for i in range(2)]; rect(c, 1280, 660, 500, 140, "#3FA7A0", 7, 40); circ(c, 1790, 660, 66, "#F2B184", 6); poly(c, [(1740, 620), (1780, 570), (1850, 590), (1860, 670), (1820, 640)], "#4A2A1E")
    else:
        q = (T.t - d) % 1.05; n = min(3, int((T.t - d) / 1.05)); cam(c, T, (0, (1.35, 560, 470), (1.5, 560, 440))); s_kitchen(c, T.g); hit = q > .35; x = 700 - min(1, q / .35) * 190 + (q > .35) * min(1, (q - .35) / .4) * 60; A(c, T, "you", x, "fear" if hit else "idle", "closed" if hit else "tired", 1040, 92, walk=None if hit else T.t * 10); 
        if hit: burst(c, 500, 300, 110, q - .35, YEL); text(c, "BONK", 860, 250, 90, YEL, rot=-8 + n * 6)
@scene
def spurt(c, T):
    a, s1 = T.say(2), T.s(1); cam(c, T, (0, (1.05, 960, 540), (1.15, 960, 540)), (a, (1.7, 960, 500), (2.0, 960, 480)), (1, (1.6, 1320, 600), (1.8, 1320, 600))); s_room(c, T.g, "#B7DBA0", "#8FB5A0"); [rect(c, i * 130 - 20, 330, 118, 500, ["#5EC2F0", "#4FAEDB"][i % 2], 5, 4) for i in range(16)]
    [A(c, T, extra(i + 11), x, "pointup" if i % 2 else "fear", "shock", h=62, seed=i, look=(0, -.8)) for i, x in enumerate((240, 470, 680))]; A(c, T, "you", 960, {0: "idle", 1.9: "wave", a: "facepalm", s1 + 1.2: "shrug"}, {0: "worry", 1.9: "smug", a: "shock", s1 + 1.2: "neutral"}); A(c, T, "priya", 1320, {0: "cross", 1: "shrug"}, {0: "tired", 1: "smug"}, flip=-1, look=(.5, -.4)); pop(c, T, "HOW?!", 480, 250, 130, 1.6, YEL, -6, a)
# ================= fame
@scene
def tryout2(c, T): s1, s2 = T.s(1), T.s(2); cam(c, T, (0, (1.05, 960, 540), (1.15, 960, 520)), (3.4, (1.9, 1130, 520), (2.1, 1130, 500)), (2, (1.6, 780, 480), (1.8, 780, 440))); s_gym(c, T.g); hoop(c, 1720, 300); A(c, T, "you", 780, {0: "hips", 2: "shrug"}, {0: "smug", 2: "smug"}, look=(.7, .3)); A(c, T, "coach", 1130, {0: "stiff", 1: "hold"}, {0: "shock", 1: "happy"}, flip=-1, look=(.6, -.9))
@scene
def dunk(c, T):
    a, b = T.say(1), T.say(3); 
    if T.t < a: cam(c, T, (0, (1.3, 860, 640), (1.7, 900, 560))); s_gym(c, T.g); hoop(c, 1720, 300); A(c, T, "jersey", 860, "show", "smug", prop=ph_ball)
    elif T.t < b: q = (T.t - a) / (b - a); cam(c, T, (0, (1.05, 760, 560), (1.15, 1100, 480))); s_gym(c, T.g); hoop(c, 1720, 330); y = 960 - max(0, sin(max(0, q - .55) / .45 * pi / 2)) * 300; A(c, T, "jersey", lerp(300, 1400, q), "dunk" if q > .5 else "reach", "angry", y, walk=T.t * 13 if q < .55 else None, prop=ph_ball)
    else: q = min(1, (T.t - b) / 2.6); cam(c, T, (0, (1.2, 1400, 420), (1.6, 1420, 330))); rays(c, "#E8453C", "#F2894B", T.g); hoop(c, 1760, 420, 1.3, net=sin(T.g * 14) * 12); person(c, "jersey", 1420, 880 + 14 * sin(T.g * 2), 80, 8.6, "dunk", "happy", 0, T.g, 1, (.5, .9), 3, ph_ball if q < .8 else None, shadow=False); confetti(c, T.t - b); pop(c, T, "DUNK!", 1000, 300, 170, b + .9, YEL, -8)
@scene
def bench(c, T): cam(c, T, (0, (1.3, 960, 640), (1.8, 960, 660))); s_gym(c, T.g); rect(c, 560, 740, 800, 40, "#8A5A3C", 7, 8); [rect(c, x, 780, 30, 180, "#5B6072", 6) for x in (620, 1270)]; A(c, T, "dax", 960, "sit" if int(T.t / 1.1) % 2 else "sitsad", "angry", 985, look=(sin(T.g) * .8, .2)); A(c, T, extra(4), 1230, "sit", "neutral", 975, 60, seed=3)
@scene
def game(c, T):
    a, b = T.say(1), T.say(2)
    if T.t < b: cam(c, T, (0, (1.05, 960, 560), (1.2, 960, 520))); s_gym(c, T.g, True); hoop(c, 1720, 330); A(c, T, "jersey", 900, "up", "happy", 960 - abs(sin(T.g * 5)) * 60); confetti(c, T.g); n = int(min(31, T.t * 14)) if T.t < a else int(min(40, 31 + (T.t - a) * 9)); rect(c, 340, 200, 420, 230, INK, 8, 16); text(c, "YOU", 550, 250, 50, "#FFFFFF", 0); text(c, str(n), 550, 350, 130, YEL, 0)
    else:
        cam(c, T, (0, (1.05, 960, 540), (1.2, 960, 540))); rays(c, "#5EC2F0", "#7CCBF2", T.g); c.save(); c.translate(960, 560); c.rotate(-3); rect(c, -260, -470, 520, 940, "#2B2B3A", 10, 50); c.clipRect(skia.Rect.MakeXYWH(-230, -430, 460, 860)); c.translate(-960, -560); flat(c, "#D8433B"); A(c, T, "jersey", 960, "up", "happy", 960, k=6.4); c.restore(); n = min(4000000, int(4000000 * ease((T.t - b) / 2.6))); pop(c, T, f"{n:,} VIEWS", 960, 880, 105, b, YEL)
        for i in range(12): emoji(c, "❤️🔥👏"[(i % 3) * 1 if i % 3 != 0 else 0] if i % 3 else "🔥", 260 + (i * 541) % 1420, 1100 - (T.g * 260 + i * 170) % 1200, 70)
@scene
def fans(c, T): a, b = T.say(1), T.say(2); cam(c, T, (0, (1.05, 960, 540), (1.15, 960, 540)), (a, (1.4, 900, 620), (1.5, 900, 620)), (b, (2.0, 1420, 600), (2.2, 1420, 600))); s_street(c, T.g); [A(c, T, extra(i + 20), 130 + i * 190, "up", "happy", 940 - i % 2 * 30, 58, seed=i) for i in range(10) if i not in (4, 5)]; A(c, T, "you", 930, "wave", {0: "happy", b: "worry"}, look=(sin(T.g * 2), .6)); A(c, T, "kid", 720, "up", "happy", 1000); A(c, T, "kid", 1130, "up", "happy", 1000, seed=4); A(c, T, extra(33), 1420, "reach", "smug", 985, 70, flip=-1); emoji(c, "🧦", 1300, 700, 110) if T.t > b else None
@scene
def shoe_deal(c, T): s1 = T.s(1); cam(c, T, (0, (1.1, 960, 560), (1.25, 1000, 580)), (1, (2.0, 1150, 580), (2.2, 1150, 570)), (s1 + 2, (1.3, 960, 600), (1.5, 960, 600))); s_kitchen(c, T.g); A(c, T, "shoe", 1150, {0: "hips", 1: "show"}, "smug", flip=-1, look=(.5, 0), prop=ph_paper if T.t > s1 else None); A(c, T, "you", 700, "idle", {0: "neutral", s1 + .6: "shock"}, look=(.6, .2)); pop(c, T, "$400,000", 960, 260, 150, s1 + .1, "#7DE07A", -4)
@scene
def rent_math(c, T):
    a, b = T.say(1), T.say(2); cam(c, T, (0, FULL, (1.1, 960, 540))); rays(c, "#2F6F5B", "#357C66", T.g); pop(c, T, "$400,000", 960, 190, 130, .1, "#7DE07A"); pop(c, T, "÷ $1,500 / month", 960, 370, 90, a); pop(c, T, "= 22 YEARS", 960, 580, 170, b, YEL, -3)
    if T.t > b: [house(c, 200 + i * 145, 1010 - 60 * back(min(1, max(0, (T.t - b - i * .09) / .3))) + 60, .5, CROWD_TOP[i % 8], "#8A4A3C") for i in range(11)]
@scene
def mom_tired(c, T):
    a, b = T.say(1), T.say(2); j = sin(T.g * 34) * 3 if T.t > b else 0
    if a < T.t < b: 
        m = T.t < a + 1.9; cam(c, T, (0, (1.2, 960, 580), (1.3, 960, 580))); s_room(c, T.g, "#F2C9A0" if m else "#8FA6C8", "#B98A5A" if m else "#6F86A8"); [emoji(c, "🥐" if m else "🧺", 300 + i * 320, 400 + (i % 2) * 40, 150) for i in range(5)]; A(c, T, "mom", 960, "hold" if m else "sad", "tired"); pop(c, T, "5 AM" if m else "11 PM", 960, 180, 120, .0, YEL)
    else: cam(c, T, (0, (1.5, 1130, 600), (1.7, 1130, 600)), (b, (2.6, 1130, 720), (2.8, 1130, 720)), (1, (1.5, 760, 560), (1.7, 760, 540)), (2, (2.2, 1130, 580), (2.4, 1130, 570))); s_kitchen(c, T.g); A(c, T, "mom", 1130 + j, "hold", {0: "shock", 2: "happy"}, flip=-1, look=(.5, .2)); c.save(); c.translate(1130 + j, 745); ph_paper(c, 7.6); c.restore(); A(c, T, "you", 760, "idle", "worry", look=(.7, .1))
@scene
def mom_clue(c, T): cam(c, T, (0, (1.8, 1130, 640), (1.5, 1130, 640)), (3.0, (1.8, 1130, 800), (2.4, 1130, 860))); s_kitchen(c, T.g); A(c, T, "mom", 1130, "hold", "happy", h=65 + (1.6 if T.t > .5 else 0), flip=-1, look=(.4, 0)); A(c, T, "you", 760, "think", "worry", look=(.8, .2))
# ================= cost
@scene
def count_lies(c, T):
    L = [("I'M GOOD!", "wave"), ("NO WORRIES!", "shrug"), ("ON MY WAY!", "phone"), ("HAHA! SO FUNNY!", "up")]; st = [T.say(3 + i) if len(T.b["say"]) > 6 else T.say(1) + 4.0 + i * 1.15 for i in range(4)]; i = max([j for j in range(4) if T.t > st[j]] or [-1]); cam(c, T, (0, (1.05, 960, 540), (1.15, 960, 540)), (st[0], (1.3, 860, 540), (1.4, 860, 540))); s_room(c, T.g, "#B7DBA0", "#8FB5A0"); [rect(c, x * 130 - 20, 330, 118, 500, ["#5EC2F0", "#4FAEDB"][x % 2], 5, 4) for x in range(16)]
    A(c, T, extra(14), 500, "wave", "happy", 960, 66, seed=2, look=(.5, -.3)); A(c, T, "you", 860, L[i][1] if i >= 0 else "facepalm", "happy" if i >= 0 else "tired", walk=None, look=(-.5, .3)); A(c, T, "priya", 1220, "show", "neutral", flip=-1, prop=ph_clicker, look=(.6, -.2)); 
    if i >= 0: text(c, L[i][0], 860, 230, 90, YEL, rot=-3, scale=back((T.t - st[i]) / .25)); text(c, str(min(9, int(1 + i * 2.6))), 1450, 520, 170, "#E8453C")
@scene
def count_result(c, T): cam(c, T, (0, (2.2, 1220, 600), (2.0, 1220, 600)), (1, (1.2, 960, 560), (1.3, 960, 560))); s_room(c, T.g, "#B7DBA0", "#8FB5A0"); [rect(c, x * 130 - 20, 330, 118, 500, ["#5EC2F0", "#4FAEDB"][x % 2], 5, 4) for x in range(16)]; circ(c, 960, 235, 80, "#FFFFFF"); line(c, [(960, 235), (960, 180)], 8); line(c, [(960, 235), (918, 215)], 8); A(c, T, "you", 860, "facepalm", "tired"); A(c, T, "priya", 1220, "show", "smug", flip=-1, prop=ph_clicker); text(c, "9", 1450, 520, 200, "#E8453C")
@scene
def confess_doors(c, T): s1 = T.s(1); q = min(1, T.t / 4); cam(c, T, (0, (1.02, 700, 540), (1.15, 900, 560)), (1, (1.7, 800, 540), (1.9, 800, 520))) ; s_street(c, T.g, "dusk"); house(c, 1330, 960, 2.3, "#E86A5C", "#4B4570", True); A(c, T, "neighbor", 1330, "hold", {0: "happy", T.d - 1.3: "angry"}, 1000, flip=-1); c.save(); c.translate(1325, 765); ph_baby(c, 8); c.restore(); A(c, T, "you", lerp(150, 830, q), {0: "idle", 1: "hold"}, {0: "tired", 1: "worry"}, walk=T.t * 7 if q < 1 else None, look=(.7, .3))
@scene
def door_slam(c, T): a = T.say(1); cam(c, T, (0, (1.2, 960, 580), (1.3, 960, 580)), (a, (1.9, 1230, 600), (2.2, 1230, 600))); s_room(c, T.g, "#E7C6E0", "#B98A5A", "living"); A(c, T, "grandma", 1230, {0: "idle", a: "hips"}, {0: "neutral", a: "smug"}, flip=-1, look=(.6, -.2)); A(c, T, dict(LOOK["you"], top="#7DBB5A", hood=None), 720, {0: "hold", a: "shrug"}, {0: "sad", a: "shock"}, h=T.h, role="Y", look=(.6, .2)); limb(c, 720, 640, 185 + sin(T.g * 2) * 8, 200, 60, 60, 34, "#7DBB5A", "#E8453C", 6)
@scene
def mirror(c, T):
    a = T.say(3); cam(c, T, (0, (1.02, 960, 540), (1.15, 960, 540)), (a, (1.3, 960, 520), (1.9, 960, 440)))
    if T.t < a: rays(c, "#4B4570", "#544E7E", T.g); hh = 80 + round(sin(T.t * 2.3) * 3); A(c, T, "you", 960, "shrug", "tired", 1070, hh, k=8); text(c, "+1" if cos(T.t * 2.3) > 0 else "-1", 1420, 440, 190, YEL if cos(T.t * 2.3) > 0 else "#8FD3FF")
    else: flat(c, "#2B3566"); rect(c, 560, 60, 800, 960, "#8A5A3C", 10, 60); rect(c, 600, 100, 720, 880, "#8FB5D8", 8, 40); c.save(); c.clipRect(skia.Rect.MakeXYWH(604, 104, 712, 872)); person(c, "you", 960, 1240, 80, 11.5, "sad", "sad", 0, T.g, -1, (0, .2), 3); c.restore(); poly(c, [(650, 200), (760, 130), (790, 130), (650, 260)], None, 0) if 0 else line(c, [(650, 260), (780, 140)], 12, "#FFFFFF", 90)
# ================= dax
@scene
def ankle(c, T):
    a, s3 = T.say(1), T.s(3); cam(c, T, (0, (1.1, 900, 560), (1.3, 860, 640)), (a, (2.0, 860, 860), (2.2, 860, 880)), (1, (1.7, 1250, 540), (1.8, 1250, 530)), (2, (1.7, 860, 540), (1.9, 860, 520)), (s3 + 1.2, (2.4, 900, 660), (2.6, 940, 700)), (T.say(-1), (1.8, 400, 520), (2.7, 400, 440))); s_gym(c, T.g); A(c, T, "dax", 400, "cross", {0: "neutral", T.say(-1): "smug"}, look=(.9, .1)); A(c, T, "coach", 1250, "hips", "worry", flip=-1, look=(.6, 0)); A(c, T, "jersey", 860, {0: "up", a: "sad", 2: "hips"}, {0: "happy", a: "closed", 2: "happy"}, 960 - (max(0, sin(min(pi, T.t * 1.9))) * 150 if T.t < a else 0)); burst(c, 850, 930, 130, T.t - a - .3, "#E8453C"); burst(c, 860, 700, 170, T.since(), YEL)
@scene
def dax_think(c, T):
    a, b = T.say(1), T.say(2); cam(c, T, (0, (1.7, 960, 440), (2.1, 960, 420)), (a, (1.05, 960, 540), (1.15, 960, 560)), (b, (1.5, 960, 480), (1.8, 960, 430)))
    if a < T.t < b: s_room(c, T.g, "#F2B6A0", "#C98F63"); [A(c, T, extra(i + 40), 260 + i * 200 + (i > 2) * 240, "idle", "shock", h=50, look=(0, -.8), seed=i) for i in range(6)]; A(c, T, dict(LOOK["dax"], hr=10.5, num="9"), 960, "hips", "smug", h=72); pop(c, T, "AGE 9", 960, 220, 110, a + .2, YEL)
    else: rays(c, "#3E2F6E", "#47367C", T.g); A(c, T, "dax", 960, "think", "smug" if T.t > b else "neutral", 1040, k=8); [line(c, [(1240, y), (1270 if i % 4 else 1300, y)], 6, YEL) for i, y in enumerate(range(200, 1060, 30))] if T.t > b else None
@scene
def dax_test(c, T): cam(c, T, (0, (1.15, 960, 640), (1.4, 960, 660)), (1, (2.1, 1100, 640), (2.3, 1100, 620)), (2, (2.0, 800, 640), (2.3, 800, 620)), (3, (2.2, 1080, 640), (2.7, 1100, 600))); s_gym(c, T.g); rect(c, 480, 740, 940, 40, "#8A5A3C", 7, 8); [rect(c, x, 780, 30, 180, "#5B6072", 6) for x in (540, 1330)]; q = min(1, T.t / 1.4); A(c, T, "jersey", 790, "sit", {0: "neutral", 1: "worry", 2: "happy", 3: "shock"}, 985, look=(.7, 0)); A(c, T, "dax", lerp(1500, 1090, ease(q)), "sit", {0: "neutral", 3: "smug"}, 985, flip=-1, look=(.8, .2)); burst(c, 800, 760, 170, T.since(), YEL)
@scene
def dax_video(c, T):
    a = T.say(2); cam(c, T, (0, (1.6, 1100, 520), (1.8, 1100, 480)), (T.say(1), (1.2, 960, 560), (1.35, 960, 540)), (a, (2.0, 1130, 460), (2.6, 1130, 430))); flat(c, "#4B4570"); floor(c, "#3A3560", 860); [rect(c, x * 130 - 20, 300, 118, 530, ["#6C4BD1", "#5F41BC"][x % 2], 5, 4) for x in range(16)]; A(c, T, "jersey", 740, {0: "fear", a: "sad"}, {0: "shock", a: "worry"}, look=(.7, 0)); A(c, T, "dax", 1130, {0: "phone", a: "cross"}, "smug", flip=-1, look=(.7, 0), prop=ph_phone if T.t < a else None)
    rect(c, 800, 170, 330, 150, "#2B2B3A", 8, 16); circ(c, 835, 200, 12, "#E8453C" if int(T.t * 2) % 2 else "#5A1420", 0); text(c, "CLICK +1", 965, 255, 54, YEL); vig(c)
@scene
def adjust(c, T): a, b = T.say(1), T.say(2); cam(c, T, (0, (1.05, 960, 540), (1.15, 960, 540)), (a, (1.5, 700, 540), (1.6, 700, 540)), (b, (1.7, 1300, 540), (1.9, 1300, 500))); s_gym(c, T.g); A(c, T, "coach", 460, "hips", {0: "neutral", a: "worry"}, look=(.6, -.2)); A(c, T, "jersey", 900, {0: "idle", a: "show", b: "point"}, {0: "tired", a: "worry", b: "neutral"}, flip=-1 if T.t < b else 1, look=(.6, 0)); A(c, T, "dax", 1330, "cross", {0: "smug", b + 1.4: "angry"}, flip=-1, look=(.5, 0)); [burst(c, 900, 700, 170, T.since(i), "#8FD3FF") for i in range(2)]
@scene
def priya_fight(c, T): cam(c, T, (0, (1.6, 1160, 600), (1.8, 1160, 590)), (1, (1.5, 760, 540), (1.7, 760, 520)), (2, (2.0, 1160, 600), (2.4, 1160, 590))); s_bed(c, T.g, True); A(c, T, "you", 760, {0: "cross", 1: "shrug", 2: "sad"}, {0: "angry", 1: "angry", 2: "worry"}, look=(.7, .2)); A(c, T, "priya", 1160, {0: "show", 2: "hold"}, {0: "worry", 2: "sad"}, flip=-1, look=(.6, -.3))
@scene
def priya_lie(c, T): s1 = T.s(1); cam(c, T, (0, (1.3, 960, 580), (1.7, 800, 540)), (1, (2.4, 760, 460), (2.6, 760, 450))); s_bed(c, T.g, True); A(c, T, "you", 760, {0: "cross", 1: "stiff"}, "angry", look=(.6, .1)); A(c, T, "priya", 1160, "hold", {0: "sad", 1: "shock"}, flip=-1, look=(.6, -.3)); vig(c)
@scene
def priya_click(c, T): cam(c, T, (0, (1.25, 960, 560), (1.4, 960, 560))); s_bed(c, T.g, True); A(c, T, "you", 760, "stiff", "shock", look=(.6, .1)); A(c, T, "priya", 1160, "stiff", "sad", flip=-1, look=(.6, -.5)); burst(c, 760, 700, 180, T.since(), YEL); vig(c, a=170)
@scene
def priya_leaves(c, T): s1 = T.s(1); cam(c, T, (0, (2.2, 1160, 600), (2.3, 1160, 600)), (1, (1.1, 960, 560), (1.2, 900, 560))); s_bed(c, T.g, True); rect(c, 80, 760, 420, 30, "#8A5A3C", 6); [rect(c, x, 790, 26, 170, "#8A5A3C", 6) for x in (100, 450)]; A(c, T, "you", 760, "sad", "sad", look=(.6, .3)); A(c, T, "priya", 1160 + max(0, T.t - s1) * 330, "sad", "sad", flip=-1 if T.t < s1 else 1, walk=T.t * 8 if T.t > s1 else None); c.save(); c.translate(280, 735); c.scale(6, 6); rect(c, -8, -5, 9, 9, "#E8453C", 1, 2); rect(c, 0, 1, 12, 3, YEL, .8); c.restore(); vig(c, a=150)
# ================= final
@scene
def arena_wide(c, T): cam(c, T, (0, (1.7, 960, 760), (1.02, 960, 540))); s_gym(c, T.g, True); hoop(c, 1800, 330); hoop(c, 120, 330, 1, -1); A(c, T, "jersey", 960, {0: "idle", 3.0: "fear"}, "worry", look=(sin(T.g * 2), -.5)); [c.drawPath(_beam(x, T.g), fillp("#FFFFFF", 26)) for x in (300, 960, 1620)]; pop(c, T, "3,000 PEOPLE", 960, 1010, 120, 1.7, YEL)
def _beam(x, t):
    p = skia.Path(); p.moveTo(x, -40); p.lineTo(960 - 240 + sin(t + x) * 200, 1080); p.lineTo(960 + 240 + sin(t + x) * 200, 1080); p.close(); return p
@scene
def arena_row(c, T): 
    a, b, d = T.say(1) if len(T.b["say"]) > 1 else 3, T.say(2), T.say(3); s2 = lambda x, z=2.1, y=580: ((z, x, y), (z + .2, x, y - 10)); cam(c, T, (0, *s2(560)), (a, *s2(860)), (b, (2.0, 1320, 480), (2.3, 1320, 460)), (d, (1.8, 1130, 700), (1.4, 1000, 640))); s_gym(c, T.g, True); [rect(c, x - 90, 720, 180, 30, "#5B6072", 6, 6) or rect(c, x - 80, 540, 160, 180, "#6B7088", 6, 14) for x in (560, 860, 1130)]
    A(c, T, "mom", 560, "sit", "happy", 985, look=(.4, 0)); A(c, T, "shoe", 860, "sit", "smug", 985, prop=lambda c, u: rect(c, -u, -9 * u, 2 * u, 11 * u, "#3B5BA9", u * .5)); A(c, T, "dax", 1360, "phone", "smug", 985, prop=ph_phone, flip=-1); pop(c, T, "PRIYA?", 1130, 640, 60, d + .2, "#E86AA6")
@scene
def interview(c, T): s1 = T.s(1); cam(c, T, (0, (1.05, 960, 540), (1.2, 960, 540)), (1, (1.8, 1160, 560), (2.0, 1160, 540)), (T.say(2), (1.6, 760, 520), (1.8, 760, 470)), (T.say(-1), (2.2, 1160, 560), (2.4, 1160, 550))); s_gym(c, T.g, True); A(c, T, "host", 1160, {0: "idle", 1: "show"}, "happy", flip=-1, look=(.6, -.5), prop=ph_mic); A(c, T, "jersey", 760, {0: "wave", T.say(2): "stiff"}, {0: "happy", T.say(2): "worry", T.say(-1): "fear"}, look=(.7, .3)); pop(c, T, "LIVE", 300, 160, 80, .2, "#FF6F61")
@scene
def interview_think(c, T):
    L = [T.say(i) for i in range(1, 6)] if len(T.b["say"]) > 5 else [2.0, 3.2, 4.4, 5.6, 7.0]; a, b, d, e = L[1] if 0 else 2.1, 3.4, 4.6, 6.3
    if a < T.t < b: flat(c, "#2B3566"); cam(c, T, (0, (1.0, 960, 540), (1.3, 960, 540))); c.save(); c.translate(960, 560); c.rotate(30); rect(c, -40, -380, 80, 640, "#3B5BA9", 12, 20); poly(c, [(-40, 260), (40, 260), (0, 380)], YEL, 12); c.restore()
    elif b <= T.t < d: flat(c, "#4B2F66"); cam(c, T, (0, (1.0, 960, 540), (1.3, 960, 540))); rect(c, 660, 60, 600, 1000, "#2B2B3A", 12, 60); rect(c, 700, 130, 520, 860, "#8FD3FF", 0, 20); rect(c, 760, 700, 400, 150, "#E8453C", 10, 40); text(c, "POST", 960, 775, 90, ow=0); circ(c, 1130, 900 + sin(T.g * 9) * 8, 100, "#E9A77C", 12, 130)
    elif d <= T.t < e: cam(c, T, (0, (2.6, 960, 900), (2.9, 960, 900))); s_gym(c, T.g); A(c, T, dict(LOOK["mom"], shoe="#CFC8BA"), 960, "stiff", "neutral"); [line(c, [(x, 940), (x + 16, 948)], 4) for x in (905, 985)]
    else: cam(c, T, (0, (2.6, 760, 420), (3.0, 760, 410)) if T.t < a else (0, (2.4, 760, 420), (3.2, 760, 440))); s_gym(c, T.g, True); A(c, T, "jersey", 760, "stiff", "fear", look=(sin(T.g * 6) * .8, .2)); vig(c, a=160)
@scene
def the_lie(c, T): cam(c, T, (0, (2.8, 760, 440), (3.4, 760, 460))); flat(c, "#1B1533"); A(c, T, "jersey", 760, "stiff", "worry", look=(.2, 0)); c.save(); c.translate(860, 560); c.rotate(-35); ph_mic(c, 9); c.restore(); vig(c, "#000000", 150)
@scene
def rule2_back(c, T): a = T.say(2); cam(c, T, (0, FULL, (1.15, 860, 520)), (a, (1.05, 960, 440), (1.5, 960, 420))); (board(c, T, 2, "SOMEBODY HAS TO HEAR IT"), emoji(c, "👂", 800, 530, 200), A(c, T, "priya", 1480, "cross", "worry", flip=-1)) if T.t < a else (s_gym(c, T.g * .1, True), vig(c, a=170), pop(c, T, "EVERYBODY", 960, 480, 200, T.d - 1.2, YEL))
@scene
def three_thousand(c, T):
    cam(c, T, (0, (1.6, 960, 420), (1.02, 960, 540))); s_gym(c, T.g * .3, True); n = int(3000 * ease((T.t - 1.4) / 1.8)); [text(c, "+1", (i * 73) % 1920, 560 - (i * 105) % 520 - max(0, T.t - 1.2) * 40, 40, YEL) for i in range(int(min(70, max(0, T.t - 1.2) * 40)))]
    if n: text(c, f"+{n:,}", 960, 860, 230, YEL)
@scene
def grow1(c, T): j = sin(T.g * 60) * 5 * (T.ck[0] < T.t < T.ck[0] + 1.6); cam(c, T, (0, (1.6, 860, 520), (1.2, 960, 540)), (T.ck[0] + 1.6, (1.02, 960, 540), (1.1, 1100, 500))); s_gym(c, T.g, True); hoop(c, 1450, 318, .74); A(c, T, "host", 640, "show", "shock", 990, k=5.6, prop=ph_mic, look=(.6, -.8)); A(c, T, "jersey", 960 + j, {0: "stiff", T.ck[0]: "fear"}, "shock", 990, max(T.h, 64), k=5.6, look=(.5, 0)); [emoji(c, "👟", 960 + q * min(500, (T.t - T.ck[0]) * 900), 900 - (T.t - T.ck[0]) * 200 + (T.t - T.ck[0]) ** 2 * 500, 90, T.g * 500) for q in (-1, 1)] if T.ck[0] < T.t < T.ck[0] + 1.6 else None
@scene
def grow2(c, T):
    q = max(0, min(1, (T.h - 121) / 280)); k = lerp(5.6, 2.9, q); cam(c, T, (0, FULL, (1.06, 960, 540)), (T.say(1), (1.9, 560, 900), (2.2, 560, 900))); s_gym(c, T.g, True); y = 985; hoop(c, 1320, y - 120 * k, k / 7.6); person(c, "jersey", 960, y, 80, T.h * k / 80, "fear" if q < 1 else "idle", "shock", 0, T.g, 1, (0, .9), 9); A(c, T, "host", 560, "show", "neutral", y, 70, k=2.9, prop=ph_mic, look=(.4, -.9))
@scene
def roof(c, T):
    a = T.say(2); cam(c, T, (0, (1.1, 960, 440), (1.25, 960, 380)), (a, (1.02, 960, 540), (1.1, 960, 520))); s_gym(c, T.g, True); j = sin(T.g * 40) * 3; sag = 0 if T.t > a else -40
    if T.t < a: person(c, "jersey", 960 + j, 1500, 80, 17.2, "brace", "shock", 0, T.g, 1, (0, -.6), 9)
    else: kneel(c, T, j)
    p = skia.Path(); p.moveTo(-50, -20); p.lineTo(1970, -20); p.lineTo(1970, 90); p.quadTo(960, 90 - (120 if T.t < a else 60), -50, 90); p.close(); shape(c, p, "#5B6072", 9); [line(c, [(i * 120, 0), (i * 120 + 60, 60), (i * 120 + 120, 0)], 8, "#8C93A8") for i in range(17)]; [circ(c, (i * 317) % 1920, (T.g * 500 + i * 240) % 1100, 5 + i % 4 * 3, "#B9BECC", 3) for i in range(16)]
def kneel(c, T, j=0):
    k = 9.6; sk = "#F2B184"
    limb(c, 1330, 420, 20, -10, 270, 270, 110, YEL, sk, 9); limb(c, 1260, 430, 60, 85, 260, 330, 120, YEL, sk, 9)
    c.save(); c.translate(960 + j, 330); c.rotate(-4); rect(c, -330, -190, 760, 330, YEL, 10, 130); text(c, "7", 120, -30, 200, ow=20); c.restore(); [limb(c, 700 + x, 420, a, a * .2, 260, 270, 86, sk, sk, 9) or circ(c, 700 + x + sin(rad(a)) * 260 + sin(rad(a * .2)) * 270, 945, 74, sk, 9, 50) for x, a in ((-40, -14), (80, 6))]
    c.save(); c.translate(560 + j, 430); person_head(c, "jersey", 150, "angry" if T.sp != "K" else "worry", T); c.restore()
def person_head(c, look, r, ex, T, la=(-.4, .7), talk=0):
    L = LOOK[look]; ow = r * .06; hair_back(c, L, r, ow, T.g); [circ(c, s * r * .99, r * .1, r * .2, L["skin"], ow) for s in (-1, 1)]; hp = skia.Path(); hp.moveTo(0, -r * 1.02); hp.cubicTo(r * 1.25, -r * 1.05, r * 1.15, r * .55, r * .5, r * .92); hp.quadTo(0, r * 1.12, -r * .5, r * .92); hp.cubicTo(-r * 1.15, r * .55, -r * 1.25, -r * 1.05, 0, -r * 1.02); shape(c, hp, L["skin"], ow); face(c, L, r, ow, ex, la[0], la[1], talk, T.g, 9); hair_front(c, L, r, ow, la[0])
@scene
def hold(c, T):
    s2 = T.s(2); cam(c, T, (0, (1.5, 620, 470), (1.7, 600, 450)), (1, (2.2, 1130, 830), (2.4, 1130, 830)), (2, (1.1, 960, 560), (1.2, 960, 600)), (T.say(-1), (2.4, 960, 900), (2.7, 1050, 900))); s_gym(c, T.g); kneel(c, T, sin(T.g * 40) * 3); [A(c, T, extra(i + 50), (i * 210 + T.g * 300) % 2300 - 150, "fear", "shock", 1010 + i % 3 * 14, 62, k=2.8, walk=T.g * 14 + i, seed=i) for i in range(11)] if T.t < T.d - 2.6 else None
    A(c, T, "coach", 1130, "point", "angry", 1000, k=3.2); 
    if T.t > T.d - 3: A(c, T, "kid", 850 + (T.t - T.d + 3) * 110, "hold", "happy", 1010, 46, k=3.4, walk=T.g * 9); emoji(c, "🍿", 850 + (T.t - T.d + 3) * 110, 925, 50)
def arena_out(c, x, y, s, broken=0):
    c.save(); c.translate(x, y); c.scale(s, s); rect(c, -330, -150, 660, 150, "#D8433B", 7); [rect(c, -300 + i * 100, -110, 60, 110, "#FFE9A0", 5) for i in range(7)]
    if broken: poly(c, [(-330, -150), (-300, -210), (-220, -160), (-150, -190), (-60, -150), (80, -150), (150, -200), (240, -160), (320, -220), (330, -150)], "#8C93A8", 7)
    else: p = skia.Path(); p.moveTo(-345, -150); p.quadTo(0, -330, 345, -150); p.close(); shape(c, p, "#8C93A8", 7)
    rect(c, -120, -140, 240, 50, "#2B2B3A", 5, 6); text(c, "ARENA", 0, -115, 38, YEL, 0); c.restore()
@scene
def breakout(c, T):
    q = max(0, min(1, (T.t - T.ck[0]) / 3.2)); j = sin(T.g * 50) * 8 * (0 < q < 1); cam(c, T, (0, (1.6, 960, 860), (1.02, 960, 540))); c.translate(j, -j); s_city(c, T.g, "sunset", 1080, False)
    if q: giant(c, T, 960, 1090 + 60 * q, lerp(120, 1000, ease(q)), "up", "shock"); [rect(c, 960 + cos(i * 1.7) * q * 1100, 860 - sin(i * .9 + .4) * q * 900 + q * q * 700, 60, 40, "#8C93A8", 5) for i in range(14)]
    s_near(c, "#5E3A78"); arena_out(c, 960, 1045, .95, q > 0); burst(c, 960, 800, 400, T.since() * .5, "#FFFFFF")
@scene
def giant_wide(c, T):
    a = T.say(1); cam(c, T, (0, (1.02, 960, 540), (1.12, 960, 520)), (a, (1.02, 960, 560), (1.2, 960, 600))); s_city(c, T.g, "sunset", 1080, False); giant(c, T, 960 if T.t < a else 1150, 1150, 1000, "idle", "worry", (sin(T.g), .6)); s_near(c, "#5E3A78", (700, 1400)); 
    if T.t > a: tower(c, 600, 190, 985, "#4668BD", 5, 1040, .6); pop(c, T, "25 FLOORS", 695, 150, 90, a + .3, YEL)
    else: pop(c, T, "256 FT", 1500, 420, 150, .3, YEL)
    street_bits(c, T)
@scene
def tv_delay(c, T):
    a, b = T.say(1), T.say(2) if len(T.b["say"]) > 2 else 6; cam(c, T, (0, (1.05, 960, 540), (1.25, 960, 540)), (b, FULL, (1.1, 960, 540)))
    if T.t < b: s_room(c, T.g, "#3A3560", "#2B2850"); [rect(c, 260 + i * 480, 120, 420, 290, "#2B2B3A", 10, 12) or rect(c, 285 + i * 480, 145, 370, 240, ["#D8433B", "#5EC2F0", "#7DBB5A"][i] if T.t < b - 2 else "#111118", 0) for i in range(3)]; pop(c, T, f"DELAY {max(0, 10 - int(T.t * 1.6))}s", 1480, 640, 90, .4, YEL); A(c, T, extra(61), 960, {0: "fear", b - 2: "up"}, "shock", seed=4, prop=lambda c, u: (line(c, [(0, 0), (30, 160), (400, 220)], 9, "#2B2B3A"), rect(c, -3 * u, -5 * u, 6 * u, 7 * u, "#FFFFFF", 5, 5)) if T.t > b - 2 else None)
    else: grad(c, "#0F1338", "#27306A"); [circ(c, (i * 379) % 1920, (i * 131) % 1000, 3, "#FFFFFF", 0) for i in range(80)]; circ(c, 960, 1500, 900, "#4FA3D8", 10); [circ(c, 960 + x, 1500 + y, r, "#7DBB5A", 7, r * .6) for x, y, r in ((-420, -640, 200), (250, -720, 240), (30, -480, 160))]; person(c, "jersey", 960, 660, 80, 6.6, "shrug", "worry", 0, T.g, 1, (0, .5), 9, shadow=False); circ(c, 1560, 220, 70, "#E9E6D8", 6); pop(c, T, "MILES", 420, 330, 150, b + 1.2, YEL, -6)
@scene
def weight(c, T):
    a, b = T.say(1), T.say(2); 
    if T.t < b: cam(c, T, (0, FULL, (1.08, 960, 540))); rays(c, "#3B5BA9", "#4668BD", T.g); pop(c, T, "10,000,000 LB", 960, 170, 150, .5, YEL); [emoji(c, "✈️", 260 + (i % 5) * 350, (470 if i < 5 else 780) + sin(T.g * 2 + i) * 10, 210 * back(min(1, max(.01, (T.t - a - i * .13) / .3)))) for i in range(10) if T.t > a + i * .13]
    else: q = (T.t - b) % 1.5; j = 14 * max(0, 1 - abs(q - .7) * 6); cam(c, T, (0, (1.05, 960, 540), (1.1, 960, 560))); c.translate(0, j); s_city(c, T.g, "sunset", 700, True, .6); floor(c, "#5B6072", 700); [car(c, 180 + i * 260, 900 + i % 2 * 110 - j * 3, 1.05, CROWD_TOP[i], T.g, True) for i in range(7)]; yy = lerp(250, 870, min(1, q / .7)) if q < .7 else 870; rect(c, 830, yy - 1100, 210, 1000, "#F2B184", 12); rect(c, 760, yy - 130, 470, 150, "#E8453C", 12, 60); rect(c, 750, yy - 10, 490, 40, "#FFFFFF", 10, 20); burst(c, 1000, 900, 330, (q - .7) * .8); text(c, "BEEP", 380 + sin(T.g * 9) * 20, 700, 70, YEL); text(c, "WEEE-OOO", 1480, 640, 70, "#FF6F61")
@scene
def whisper(c, T): a, b = T.say(1), T.say(2); cam(c, T, (0, (1.05, 960, 540), (1.15, 960, 500)), (b, (1.2, 960, 460), (1.6, 960, 420))); c.translate(sin(T.g * 50) * 9 * (a < T.t < a + 2), 0); s_city(c, T.g, "night", 1300, True); giant(c, T, 960, 2350, 2200, {0: "hold", b: "facepalm"}, {0: "sad", a: "shock", a + 2: "fear", b: "sad"}, (0, .7)); [c.drawArc(skia.Rect.MakeXYWH(960 - r, 560 - r, 2 * r, 2 * r), 20, 140, False, strokep(14, "#FFFFFF", max(0, 200 - r / 6))) for r in [(T.g * 900 + i * 260) % 1200 for i in range(4)]] if a < T.t < a + 2 else None; [poly(c, [(x, y), (x + 26, y + 8), (x + 10, y + 34)], "#BDE8FA", 3) for i in range(26) for x, y in [((i * 211) % 1920, 700 + ((T.t - a) * 500 + i * 57) % 380)]] if a < T.t < a + 2.6 else None
@scene
def helis(c, T):
    a = T.say(-1) if len(T.b["say"]) > 2 else 4; b = T.say(2) if len(T.b["say"]) > 3 else 1.4
    if b < T.t < a: cam(c, T, (0, FULL, (1.15, 960, 520))); s_room(c, T.g, "#27306A", "#1B2150"); rect(c, 330, 90, 1260, 780, "#2B2B3A", 14, 30); c.save(); c.clipRect(skia.Rect.MakeXYWH(370, 130, 1180, 700)); s_city(c, T.g, "night", 830, True); giant(c, T, 960, 900, 720, "shrug", "fear"); c.restore(); rect(c, 370, 700, 1180, 130, "#E8453C", 0); text(c, "THE CREATURE", 960, 765, 100, ow=0)
    else: cam(c, T, (0, (1.02, 960, 540), (1.12, 960, 540))); s_city(c, T.g, "night", 1300, False); giant(c, T, 960, 1900, 1800, "brace" if T.t < b else "sad", "fear" if T.t < b else "sad", (sin(T.g * 3), .3)); s_near(c, "#1B2150"); [heli(c, 300 + i * 660, 260 + i % 2 * 160, .85, T.g, 1 if i < 1 else -1) for i in range(3)]; [c.drawPath(_beam2(300 + i * 660, 300 + i % 2 * 160), fillp("#FFF3C4", 46)) for i in range(3)]; [c.drawRect(skia.Rect.MakeXYWH(-W, -H, 3 * W, 3 * H), fillp(["#E8453C", "#3B5BA9"][int(T.g * 4) % 2], 24))]
def _beam2(x, y):
    p = skia.Path(); p.moveTo(x, y); p.lineTo(960 - 170, 760); p.lineTo(960 + 170, 640); p.close(); return p
def garage(c, y0=560):
    rect(c, 1100, y0, 900, 700, "#8C8794", 8); [rect(c, 1130, y0 + 60 + i * 130, 900, 60, "#3A3560", 5) for i in range(5)]; poly(c, [(1100, y0), (1050, y0 + 26), (1090, y0 + 60), (1040, y0 + 100), (1100, y0 + 120)], "#8C8794", 7)
@scene
def dax_bridge(c, T): a, b = T.say(2), T.say(-1); cam(c, T, (0, (1.02, 960, 540), (1.15, 1000, 540)), (T.say(1), (1.5, 1080, 600), (1.7, 1060, 620)), (b, (2.2, 1040, 760), (2.6, 1040, 760))); s_city(c, T.g, "night", 1080, True); garage(c); [rect(c, 900 + i * 40, 700 + (T.g * 400 + i * 200) % 500, 40, 26, "#8C8794", 4) for i in range(4)]; person(c, "dax", 1040 + sin(T.g * 3) * 5, 940, 78, 3.6, "dunk", "fear", 0, T.g, 1, (0, -.8), 4, shadow=False); pop(c, T, "aaaa!", 800, 700, 60, .7, YEL, -8, T.say(1) + 1)
def bighand(c, x, y, s, skin="#F2B184"):
    c.save(); c.translate(x, y); c.scale(s, s); rect(c, -700, 40, 560, 230, skin, 14, 60); [rect(c, 60, -60 + i * 78, 330 - abs(i - 1) * 40, 84, skin, 13, 42) for i in range(4)]; rect(c, -230, -80, 420, 360, skin, 14, 90); c.drawRect(skia.Rect.MakeXYWH(-215, 80, 60, 150), fillp(skin)); c.save(); c.rotate(-50); rect(c, -40, -240, 90, 230, skin, 13, 45); c.restore(); c.drawOval(skia.Rect.MakeXYWH(-90, -50, 220, 90), fillp(shade(skin, .88))); c.restore()
@scene
def dax_choice(c, T): a = T.say(2); cam(c, T, (0, (1.02, 960, 540), (1.15, 1000, 560)), (a, (1.3, 700, 420), (1.6, 660, 400))); s_city(c, T.g, "night", 1080, False); giant(c, T, 560, 2350, 2150, "idle", "neutral" if T.t < a else "smug" if 0 else "worry", (.9, .6) if T.t < T.d - 2 else (-.9, -.4)); garage(c, 620); person(c, "dax", 1040, 960, 78, 3.0, "dunk", "fear", 0, T.g, 1, (-.8, -.8), 4, shadow=False)
@scene
def dax_save(c, T):
    a = T.say(1) if len(T.b["say"]) > 1 else 3; b = T.say(2)
    if T.t < a: cam(c, T, (0, (1.1, 1000, 560), (1.3, 1000, 600))); s_city(c, T.g, "night", 1080, True); garage(c, 420); q = ease(T.t / 1.3); person(c, "dax", 1000, 940 - 40 * q, 78, 3.6, "dunk" if q < 1 else "fear", "shock", 0, T.g, 1, (0, 0), 4, shadow=False); bighand(c, lerp(300, 960, q), 940, .8)
    else: cam(c, T, (0, (1.3, 960, 680), (1.4, 960, 680)), (T.say(-2) if len(T.b["say"]) > 3 else b, (2.0, 960, 740), (2.4, 960, 740))); s_field(c, T.g); (bighand(c, 700 - (T.t - a) * 260, 900, .8) if T.t < b + 1.5 else None); A(c, T, "dax", 960, {0: "sad", b + 1.2: "phone"}, {0: "shock", b + 1.2: "sad"}, 960, k=5, prop=ph_phone if T.t > b + 1.2 else None, look=(0, -.9) if T.t < b + 1.2 else (.2, .4)); pop(c, T, "DELETED", 1250, 560, 60, T.d - 1.3, "#7DE07A", -4)
# ================= low
def lying(c, T, ex, la=(0, -.2), talk=0):
    c.save(); c.translate(560, 760); person_body_lying(c, T); c.translate(-150, -20); c.rotate(-78 + sin(T.g) * 1.2); person_head(c, "jersey", 170, ex, T, la, talk); c.restore()
def person_body_lying(c, T):
    b = sin(T.g * 1.6) * 8; sk = "#F2B184"; limb(c, 760, 60, 78, 100, 300, 280, 120, YEL, sk, 10); rect(c, 1310, -70, 110, 200, "#E8453C", 10, 40); limb(c, 760, 90, 95, 84, 320, 300, 120, YEL, sk, 10); rect(c, 1350, 40, 110, 190, "#E8453C", 10, 40); rect(c, 20, -110 - b, 790, 300 + b, YEL, 11, 110); c.save(); c.translate(430, 20); c.rotate(-90); text(c, "7", 0, 0, 190, ow=20); c.restore(); limb(c, 170, 120, 80, 96, 230, 240, 90, sk, sk, 10)
@scene
def field_night(c, T): a = T.say(1); cam(c, T, (0, (1.5, 960, 700), (1.02, 960, 540)), (a + 2, (1.02, 960, 540), (1.1, 960, 560))); s_field(c, T.g); lying(c, T, "sad"); rainfx(c, T.g); (line(c, [(330, 1010), (1900, 1010)], 8, YEL), pop(c, T, "86 YARDS", 1100, 1000, 90, a + 2.2, YEL)) if T.t > a + 2.0 else None
@scene
def field_sad(c, T): cam(c, T, (0, (1.7, 480, 720), (2.2, 440, 740))); s_field(c, T.g); lying(c, T, "closed" if T.t > 3 else "sad", (0, .3)); rainfx(c, T.g); vig(c, a=150)
@scene
def mom_umbrella(c, T): b = T.say(-1); q = min(1, T.t / (b + .3)); cam(c, T, (0, (1.4, 1200, 800), (1.1, 900, 640)), (b, (1.5, 500, 760), (1.7, 440, 780))); s_field(c, T.g); lying(c, T, {0: "sad"}[0], (-.2, .4)); A(c, T, "mom", lerp(1500, 210, q), "show", "neutral", 1020, k=2.6, flip=-1 if q < 1 else 1, walk=T.t * 8 if q < 1 else None, prop=ph_umbrella); rainfx(c, T.g)
def mom_ear(c, T, z=1, ex="happy", pose="show"): s_field(c, T.g); lying(c, T, "sad" if T.sp != "Y" else "worry", (-.6, .5), T.talk("Y")); A(c, T, "mom", 210, pose, ex, 1030, k=3.4, look=(.8, -.2), prop=ph_umbrella); rainfx(c, T.g, 90, 90)
@scene
def mom_talk(c, T): cam(c, T, (0, (2.2, 300, 860), (2.5, 260, 870)), (3.4, (1.6, 420, 780), (1.8, 420, 780))); mom_ear(c, T)
@scene
def confess_mom(c, T): cam(c, T, (0, (1.6, 460, 760), (1.8, 440, 760)), (1, (1.9, 440, 740), (2.3, 440, 740)), (2, (1.4, 460, 760), (1.5, 460, 760)), (3, (2.6, 240, 870), (2.9, 230, 870))); mom_ear(c, T, ex="sad" if T.t < T.s(3) else "happy"); burst(c, 440, 740, 260, T.since(), "#8FD3FF")
@scene
def mom_word(c, T): cam(c, T, (0, (2.8, 230, 870), (1.3, 420, 740))); mom_ear(c, T); vig(c, a=90)
# ================= choice
def dawn_field(c, T): s_field(c, T.g, tm="dawn")
@scene
def offer(c, T): cam(c, T, (0, (1.02, 960, 540), (1.15, 1100, 600)), (1, (1.9, 1360, 760), (2.0, 1360, 750)), (T.say(2), (1.1, 960, 560), (1.02, 960, 540))); dawn_field(c, T); giant(c, T, 620, 1650, 1500, "sad", {0: "neutral", 1: "shock"}, (.8, .6)); A(c, T, "shoe", 1360, "reach", "happy", 990, k=4.6, flip=-1, look=(.6, -.8), prop=ph_mega); pop(c, T, "$10,000,000", 1240, 240, 150, T.s(1) + .1, "#7DE07A", -4)
@scene
def offer_think(c, T): a, b = T.say(1), T.say(-1); cam(c, T, (0, (1.05, 960, 520), (1.5, 960, 430))); s_city(c, T.g, "dawn", 1300, False); giant(c, T, 960, 2350, 2200, "think", "worry", (.3, -.6)); pop(c, T, "NO MORE NIGHTS", 330, 320, 56, a, YEL, -5); pop(c, T, "NO MORE RENT", 1600, 320, 56, T.say(2), YEL, 5); pop(c, T, "NO MORE TRUTH", 960, 960, 110, b + 1.4, "#FF6F61")
@scene
def offer_no(c, T): b = T.say(2); cam(c, T, (0, (1.1, 900, 540), (1.25, 860, 480)), (b, (1.02, 960, 540), (1.02, 960, 540))); dawn_field(c, T); q = max(0, T.t - b); blow = b < T.t < b + 2.2; giant(c, T, 620, 1650, 1500, "sad", "shock" if blow else "smug" if T.t > b else "neutral", (.8, .5)); [line(c, [(820 + (T.g * 1500 + i * 210) % 1000, 560 + i * 34), (930 + (T.g * 1500 + i * 210) % 1000, 556 + i * 36)], 10, "#FFFFFF", 190) for i in range(7)] if blow else None; c.save(); c.translate(1360 + q * 230, 900 - sin(min(pi, q * .9)) * 520); c.rotate(q * 260); A(c, T, "shoe", 0, "fear" if q else "idle", "happy", 90, k=4.4); c.restore(); pop(c, T, "HE'S FINE", 1550, 860, 60, T.d - 1.1, YEL)
@scene
def problem_3000(c, T): a = T.say(-1); cam(c, T, (0, (1.05, 960, 540), (1.15, 960, 540)), (a, (1.4, 960, 460), (1.5, 960, 420))); s_city(c, T.g, "dawn", 1300, False); giant(c, T, 960, 2350, 2200, {0: "facepalm", a: "fear"}, {0: "tired", a: "worry"}, (0, .6)); pop(c, T, "3,000 CONFESSIONS", 960, 930, 110, 1.4, YEL, -2)
def van(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s); rect(c, -190, -190, 330, 170, "#3FA7A0", 7, 18); poly(c, [(140, -150), (200, -90), (215, -20), (140, -20)], "#BDE8FA", 7); [circ(c, q, -14, 34, "#2B2B3A", 6) for q in (-110, 130)]; text(c, "SOUND", -40, -105, 54, YEL, 0); c.restore()
@scene
def priya_back(c, T): cam(c, T, (0, (1.9, 1300, 700), (2.1, 1300, 690)), (1, (1.02, 960, 540), (1.2, 1060, 600))); dawn_field(c, T); giant(c, T, 560, 1650, 1500, "idle", "shock" if T.t > T.s(1) else "neutral", (.8, .6)); van(c, 1330, 1010, 1.15); p = skia.Path(); p.moveTo(1240, 800); [p.quadTo(1180 - i * 60, 1060 if i % 2 else 940, 1120 - i * 70, 1010) for i in range(5)]; c.drawPath(p, strokep(9, "#2B2B3A")); A(c, T, "priya", 1300, {0: "show", 1: "hips"}, {0: "happy", 1: "tired"}, 800, k=4.4, flip=-1, look=(.6, -.7), prop=ph_mic)
@scene
def priya_truth(c, T): cam(c, T, (0, (1.4, 620, 460), (1.6, 620, 420)), (1, (2.4, 1300, 670), (2.5, 1300, 670)), (2, (1.5, 620, 440), (1.7, 620, 400)), (3, (2.3, 1300, 670), (2.7, 1300, 660))); dawn_field(c, T); giant(c, T, 620, 1650, 1500, "sad", {0: "sad", 3: "happy"}, (.8, .5)); van(c, 1330, 1010, 1.15); A(c, T, "priya", 1300, {0: "cross", 3: "hips"}, {0: "sad", 3: "happy"}, 800, k=4.4, flip=-1, look=(.6, -.7)); burst(c, 620, 700, 320, T.since(), "#8FD3FF")
def crowd_cars(c, T, q=1.0):
    [(A(c, T, extra(i + 70), 700 + i * 105 + (1 - q) * 900, "hold" if i % 3 else "fear", "worry" if T.b["name"] != "speech2" else "sad", 965 - i % 2 * 24, 62, k=2.7, seed=i, look=(-.8, -.8), walk=T.g * 9 + i if q < 1 else None)) for i in range(12)]; [car(c, 760 + i * 210 + (1 - q) * 900, 1010, 1.0, CROWD_TOP[i], T.g) for i in range(6)]
@scene
def crowd_returns(c, T):
    a, b = T.say(1), T.say(3)
    if a < T.t < b: cam(c, T, (0, FULL, (1.06, 960, 540))); rays(c, "#3FA7A0", "#46B3AB", T.g); [(lambda i, x: (A(c, T, ["teacher", extra(81), "grandma"][i], x, "phone", "happy", prop=ph_phone, h=66, k=8), text(c, "RING!", x + 60, 240, 70, YEL, rot=sin(T.g * 20) * 5)) if T.t > a + i * 1.1 else None)(i, 380 + i * 560) for i in range(3)]
    else: cam(c, T, (0, (2.2, 1300, 670), (2.3, 1300, 670)) if T.t < a else (0, (1.02, 1000, 540), (1.35, 1250, 700))); dawn_field(c, T); giant(c, T, 420, 1650, 1500, "sad", "worry", (.9, .7)) if T.t > a else (van(c, 1330, 1010, 1.15), A(c, T, "priya", 1300, "phone", "happy", 800, k=4.4, prop=ph_phone)); crowd_cars(c, T, ease((T.t - b) / 3)) if T.t > a else None
@scene
def speech1(c, T): cam(c, T, (0, (1.02, 960, 540), (1.15, 860, 520)), (1, (1.5, 420, 440), (1.8, 420, 420)), (T.say(-1), (1.05, 960, 540), (1.2, 1100, 600))); dawn_field(c, T); giant(c, T, 420, 1650, 1500, "hold", {0: "closed", 1: "sad"}, (.8, .6)); c.save(); c.translate(530, 800); ph_mic(c, 4); c.restore(); crowd_cars(c, T)
@scene
def speech2(c, T): cam(c, T, (0, (1.2, 520, 480), (1.4, 480, 440)), (T.say(1), (2.0, 1250, 880), (1.8, 1150, 880)), (T.say(-1), (1.7, 420, 420), (2.3, 420, 400))); dawn_field(c, T); giant(c, T, 420, 1650, 1500, "sad", "sad", (.5, .7)); crowd_cars(c, T); vig(c, a=60)
@scene
def shrink(c, T):
    a = T.ck[0]; q = max(0, min(1, (T.t - a) / 4.5)); cam(c, T, (0, (1.1, 700, 500), (1.4, 480, 440)) if T.t < a else (0, FULL, FULL)); dawn_field(c, T); sz = lerp(1500, 330, ease(q)); giant(c, T, lerp(420, 560, q), lerp(1650, 1010, ease(q)), sz, "sad" if not q else "up", "closed" if not q else "shock", (0, 0)); crowd_cars(c, T); [text(c, "-1", 560 + cos(i * 2.4) * (120 + i % 7 * 60), 900 - ((T.t - a) * 420 + i * 47) % 900, 50, "#8FD3FF") for i in range(24)] if 0 < q < 1 else None; (rainfx(c, T.g, 60, 60) if 0 else None)
@scene
def shrink_done(c, T): cam(c, T, (0, (1.2, 900, 600), (1.5, 900, 560)), (T.say(1), (1.9, 900, 500), (2.1, 900, 460))); dawn_field(c, T); poly(c, [(250, 1060), (380, 860), (640, 800), (900, 860), (1180, 790), (1450, 880), (1600, 1060)], YEL, 9, smooth=True); text(c, "7", 1230, 950, 150); A(c, T, "jersey", 900, {0: "stiff", 1.4: "shrug"}, {0: "shock", 1.4: "happy"}, 1000, 91, k=7); pop(c, T, "7'7\"", 1250, 420, 130, T.say(1), YEL)
@scene
def twelve(c, T): b = T.say(-1); cam(c, T, (0, (1.5, 1000, 560), (1.7, 1000, 540)), (b, (1.1, 960, 560), (1.02, 960, 540))); s_street(c, T.g, "day"); (house(c, 1300, 960, 2.2, CROWD_TOP[int(T.t * 2) % 8], "#4B4570") if T.t > b else None); A(c, T, "you", 860, {0: "shrug", b: "wave"}, {0: "worry", b: "sad"}, h=T.h, look=(.6, .3)); A(c, T, "priya", 1160 if T.t < b else 520, "show", "neutral", flip=-1 if T.t < b else 1, prop=ph_paper); (A(c, T, extra(90 + int(T.t * 2)), 1300, "hips", ["happy", "shock", "smug"][int(T.t * 2) % 3], 990, 66, flip=-1), text(c, f"DOOR {min(12, 1 + int((T.t - b) / (T.d - b) * 13))}", 860, 180, 100, YEL)) if T.t > b else None
@scene
def rest_lies(c, T):
    n = T.b["say"]; a, b, d = T.say(1), T.say(2) if len(n) > 4 else 2.6, T.say(3) if len(n) > 4 else 4.2; L = [("dentist", "#9CCBD0", "🦷", "I NEVER FLOSS"), (extra(5), "#6C4BD1", "🎙️", "I FELL ASLEEP"), ("teacher", "#2F6F5B", "📐", "I GOT NOTHING")]; i = 0 if T.t < b else 1 if T.t < d else 2
    if T.t > T.ck[0] - .1: cam(c, T, (0, FULL, (1.15, 960, 560))); rays(c, "#F2B632", YEL, T.g); A(c, T, "you", 960, "up", "happy", 1080, k=9); [text(c, "-1", 400 + (i * 331) % 1200, 1000 - ((T.t - T.ck[0]) * 600 + i * 80) % 1000, 80, "#3B5BA9") for i in range(10)]; pop(c, T, "1 INCH LEFT", 960, 130, 110, T.ck[0] + 1.2, "#E8453C")
    else: w, col, em, tx = L[i]; cam(c, T, (0, FULL, (1.08, 960, 540))); rays(c, col, shade(col, .92), T.g); emoji(c, em, 960, 330, 230); A(c, T, "you", 600, "hold", "sad", 1060, look=(.7, 0)); A(c, T, w, 1320, "facepalm" if i == 2 else "hips", "tired", 1060, 67, flip=-1, seed=2); pop(c, T, tx, 960, 130, 90, .0, rot=-2)
@scene
def gregory(c, T): cam(c, T, (0, (1.9, 760, 610), (2.1, 760, 620)), (1, (2.2, 1130, 600), (2.3, 1130, 600)), (2, (1.2, 960, 580), (1.35, 900, 600))); s_bed(c, T.g); A(c, T, "you", 760, {0: "hold", 2: "hips"}, {0: "sad", 2: "happy"}, look=(.6, 0)); A(c, T, "priya", 1130, {0: "hips", 2: "show"}, {0: "neutral", 1: "sad", 2: "happy"}, flip=-1, look=(.6, 0), prop=ph_tape if T.t > T.s(2) else None); burst(c, 760, 740, 170, T.since(), "#8FD3FF"); pop(c, T, "5'4\"", 760, 330, 130, T.s(2) + .4, YEL)
# ================= resolution
@scene
def empty_wall(c, T): a, b = T.say(2) if len(T.b["say"]) > 3 else 3.4, T.say(-1); cam(c, T, (0, (1.1, 960, 560), (1.2, 960, 580)), (b, (1.05, 700, 540), (1.2, 860, 560))); (s_street(c, T.g, "day"), A(c, T, extra(33), 1300, "point", "sad", flip=-1, h=70), emoji(c, "🧦", 1010, 640, 120), A(c, T, "you", 760, "hold", "worry", look=(.6, 0))) if T.t < b else (s_gym(c, T.g), A(c, T, "you", 400 + (T.t - b) * 170, "sad", "sad", walk=T.t * 7), rect(c, 370 + (T.t - b) * 170, 720, 90, 70, YEL, 6, 10))
@scene
def coach_end(c, T): cam(c, T, (0, (1.7, 1130, 520), (1.9, 1130, 510)), (1, (1.8, 760, 620), (2.0, 760, 610)), (2, (1.5, 960, 580), (2.0, 1100, 520)), (T.d - 1.4, (1.3, 900, 580), (1.4, 900, 580))); s_gym(c, T.g); hoop(c, 1720, 300); A(c, T, "coach", 1130, {0: "hips", 2: "show", T.d - 1.6: "point"}, "happy", flip=-1, look=(.6, .5)); A(c, T, "you", 760, {0: "sad", T.d - 1.4: "up"}, {0: "sad", T.d - 1.4: "happy"}, look=(.7, -.5))
@scene
def last_game(c, T): a, b = T.say(1), T.say(3) if len(T.b["say"]) > 5 else 4; e = T.say(-1); cam(c, T, (0, (1.05, 960, 560), (1.15, 960, 580)), (b, (1.4, 1000, 600), (1.6, 900, 620)), (e, (1.3, 800, 620), (1.8, 780, 640))); s_gym(c, T.g, True); hoop(c, 1760, 330); q = max(0, T.t - b) % 1.6 / .9; A(c, T, dict(LOOK["dax"], top=YEL, bot=YEL), 1260, {0: "idle", b: "point", e: "up"}, {0: "neutral", b: "smug", e: "happy"}, flip=-1, role="D", h=78); A(c, T, "jersey", 780, {0: "up", b: "reach", e: "up"}, "happy", 960 - (abs(sin(T.g * 6)) * 50 if T.t > e else 0)); (ball(c, lerp(1130, 920, q), 700 - sin(q * pi) * 90, 42, T.g * 400) if b < T.t < e and q < 1 else None); rect(c, 340, 190, 420, 220, INK, 8, 16); text(c, "YOU", 550, 240, 50, ow=0); text(c, str(min(4, int(1 + T.t * 2))), 550, 335, 120, YEL, 0); confetti(c, T.g) if T.t > e else None
@scene
def question(c, T): cam(c, T, (0, FULL, (1.08, 960, 540))); rays(c, "#6C4BD1", "#7857DC", T.g); hh = 64 + int(T.t * 4) % 36; A(c, T, "you", 480, {0: "point", T.d - 1.2: "shrug"}, {0: "happy", T.d - 1.2: "smug"}, 1070, k=7.6); text(c, "HOW TALL", 1280, 330, 150); text(c, "ARE YOU?", 1280, 500, 150); text(c, fmt(hh + 0), 1280, 730, 200, YEL)
# ================= twist
@scene
def kitchen_night(c, T): s1 = T.s(1); a = T.say(1); cam(c, T, (0, (1.05, 960, 540), (1.15, 900, 560)), (a, (1.02, 960, 540), (1.3, 960, 560)), (1, (1.8, 640, 620), (1.9, 640, 620)), (2, (1.8, 1200, 600), (2.2, 1200, 570))); s_kitchen(c, T.g, True); back_ = T.t < T.s(2); A(c, T, "mom", 1200, "hold", "closed" if back_ else "happy", flip=1 if back_ else -1, look=(.9, 0) if back_ else (.5, 0)); A(c, T, "you", 640, "show", "worry", look=(.7, 0), prop=ph_paper); pop(c, T, "FINAL NOTICE", 640, 330, 70, a - 1.2, "#FF6F61", -5) if T.t < s1 else None
@scene
def twist_click(c, T): j = 1 if T.t > .25 else 0; cam(c, T, (0, (1.5, 960, 560), (1.6, 960, 560)), (1.6, (2.8, 640, 600), (3.0, 640, 590))); s_kitchen(c, T.g, True); A(c, T, "mom", 1200, "stiff", "worry", h=65 + j * 1.6, flip=-1, look=(.4, 0)); A(c, T, "you", 640, "stiff", "shock", look=(.8, -.1)); burst(c, 1200, 740, 180, T.t - .25, YEL); vig(c, a=150)
@scene
def ceiling(c, T): a = T.say(1); cam(c, T, (0, (1.4, 660, 500), (2.6, 690, 200)), (a + 1, (3.4, 680, 160), (4.2, 680, 130))); s_kitchen(c, T.g, True); A(c, T, "you", 640, "stiff", "shock", look=(.1, -1)); (c.drawOval(skia.Rect.MakeXYWH(622, 0, 110, 50), strokep(4, YEL)) if T.t > T.d - 2 else None)
@scene
def frame_top(c, T):
    cam(c, T, (0, (2.2, 480, 620), (2.4, 480, 420)), (T.say(1), (2.6, 480, 400), (3.4, 470, 220))); s_kitchen(c, T.g, True); [line(c, [(464, 440 - i * 30), (488, 440 - i * 30)], 4, "#A78BC0") for i in range(10)]; [text(c, "MARIA", 506, 440 - i * 60, 22, "#D9C6EA", 4, 0) for i in range(5)]
@scene
def mom_confess(c, T): cam(c, T, (0, (1.6, 1160, 600), (2.0, 1160, 580)), (T.say(2), (1.3, 960, 580), (1.5, 1000, 580)), (1, (2.1, 700, 620), (2.2, 700, 620)), (2, (2.1, 1160, 580), (3.2, 1160, 540))); s_kitchen(c, T.g, True); A(c, T, "mom", 1160, {0: "hold", 2: "sad"}, {0: "sad", 2: "worry"}, h=66.6, flip=-1, look=(.6, .1)); A(c, T, "you", 700, "sad", {0: "worry", 2: "shock"}, look=(.7, 0)); vig(c, a=130)
def mount(c, T, op=0):
    s_city(c, T.g, "night", 900, False); pts = [(-200, 1100), (120, 820), (380, 700), (560, 640), (640, 420), (760, 300), (960, 260), (1160, 300), (1280, 430), (1360, 640), (1560, 700), (1800, 820), (2100, 1100)]; poly(c, pts, "#3A477C", 10); [line(c, [(x, y), (x + dx, y + 50), (x + dx * .4, y + 100)], 7, "#2B3566") for x, y, dx in ((700, 700, 40), (1240, 690, -40), (420, 860, 30), (1500, 850, -30), (960, 760, 26))]; poly(c, [(880, 268), (960, 260), (1040, 268), (1080, 330), (1010, 310), (960, 345), (900, 305), (840, 335)], "#E9EEF8", 6)
    for q in (-1, 1):
        x = 960 + q * 130; h = 62 * back(op) if op > 0 else 0
        if h > 2: circ(c, x, 520, 92, "#FFE9A0", 9, h); circ(c, x, 520 + 6, 36, INK, 0, min(36, h * .8)); circ(c, x + 12, 505, 10, "#FFFFFF", 0, min(10, h * .2))
        else: line(c, [(x - 90, 520), (x, 540), (x + 90, 520)], 8, "#2B3566")
    [house(c, 60 + i * 200, 1080, .42, CROWD_TOP[i % 8], "#2B2850", True) for i in range(10)]
@scene
def mountain(c, T):
    a = T.say(1)
    if T.t < a: cam(c, T, (0, (1.4, 1000, 500), (3.4, 1350, 350))); s_kitchen(c, T.g, True); A(c, T, "you", 1000, "stiff", "worry", look=(.6, -.4))
    else: cam(c, T, (0, (1.02, 960, 540), (1.3, 960, 540))); mount(c, T)
@scene
def eyes(c, T): cam(c, T, (0, (1.3, 960, 540), (1.7, 960, 520))); c.translate(sin(T.g * 45) * 5 * (T.t > 1.4), 0); mount(c, T, max(0, min(1, (T.t - 1.4) / .5))); vig(c, "#000000", 170)
