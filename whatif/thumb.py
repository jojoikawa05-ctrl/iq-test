from engine import *
import ep01_scenes as E, os
s = skia.Surface(1280, 720); c = s.getCanvas(); c.scale(1280 / W, 1280 / W)
grad(c, "#3FA9F5", "#D6F1FB", 0, 900); [cloud(c, x, y, z) for x, y, z in ((250, 200, 1.6), (820, 120, 1.2), (1840, 330, 1.5))]
r = random.Random(3)
for i in range(16): h = r.uniform(180, 380); c.drawRect(skia.Rect.MakeXYWH(i * 125 - 20, 1000 - h, 116, 400), fillp("#9CC3E6"))
person(c, "jersey", 1330, 2200, 80, 25, "fear", "shock", 0, .8, 1, (-.7, .8), 3, shadow=False)
for i, (x, w, h) in enumerate(((-20, 170, 210), (150, 150, 150), (900, 150, 190), (1050, 160, 130), (1560, 160, 150), (1730, 200, 230))): tower(c, x, w, h, "#4B55A0" if i % 2 else "#5E6BC0", i, 980, .5)
c.drawRect(skia.Rect.MakeXYWH(-10, 980, 2000, 200), fillp("#4B4F5E")); line(c, [(-10, 980), (1930, 980)], 10)
heli(c, 1790, 210, 1.05, .3, -1)
person(c, "you", 470, 1040, 64, 6.6, "shrug", "happy", 0, .8, 1, (.6, -.3), 2)
[car(c, x, 1055, 1.1, col) for x, col in ((820, "#E8453C"), (1120, "#FFFFFF"), (1690, "#7DBB5A"))]
text(c, "1 LIE", 430, 210, 250, "#FFFFFF", 44, rot=-4); text(c, "= +1 INCH", 440, 400, 130, YEL, 28, rot=-4)
s.makeImageSnapshot().save("out/thumbnail.png"); os.system("cd out && ffmpeg -y -v error -i thumbnail.png -vf scale=246:-1 t246.png")
