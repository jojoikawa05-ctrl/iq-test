"""Channel art: one flat colour, Kai, one phrase. python brand.py avatar|banner folder"""
import sys, os; what, out = sys.argv[1], sys.argv[2]; sys.argv = ["x", "none"]; import idol, cast, stage, act, lie; from idol import *; import numpy as np; from PIL import Image, ImageDraw, ImageFont
os.makedirs(out, exist_ok=True); YEL = "#FFC928"; W, H = (1024, 1024) if what == "avatar" else (1000, 1240); stage.cel((W, H), 16); stage.box((0, 3, 3), (60, .1, 40), stage.flat(YEL, "none")); a = Idol("kai"); h = a.rest["Head"].translation.z
k = dict(noblink=1, smile=.9, brow=.55, wide=.25, roll=7, yaw=5, pitch=-2, gx=.05); k.update({} if what == "avatar" else dict(handL=lie.SHRUG(.32), handR=lie.SHRUG(-.32), shrug=.6, laugh=.0)); L = act.Live(a, [(-9, k)], (0, 0, 0), 0, 5)
stage.cam((.10, -1.62, h + .09), (0, 0, h + .075), 118) if what == "avatar" else stage.cam((0, -3.4, h - .30), (0, 0, h - .42), 72)
for i in range(30): L.step(i / 24, None if i == 0 else 1)
p = os.path.join(out, what + "_raw.png"); stage.shoot_cel(p); im = Image.open(p).convert("RGB")
if what == "avatar": im.resize((800, 800), Image.LANCZOS).save(os.path.join(out, "avatar.png"))
else:
    B = Image.new("RGB", (2560, 1440), im.getpixel((6, 6))); q = im.resize((920, 1141), Image.LANCZOS); q = q.crop((0, 0, 920, 1141)); g = np.asarray(q).astype(int); top = np.nonzero((abs(g - g[2, 2]).sum(-1) > 60).any(1))[0][0]; q = q.crop((0, top - 6, 920, 1141)); B.paste(q, (1130, 512)); print("bottom", 512 + q.height); f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/fonts/Montserrat-Black.otf"), 112); d = ImageDraw.Draw(B)
    d.text((560, 725), "what if\nyou...?", font=f, fill="#1B1B2B", anchor="lm", spacing=6); B.save(os.path.join(out, "banner.png")); d.rectangle((507, 508, 2053, 931), outline="red", width=4); B.resize((1280, 720)).save(os.path.join(out, "banner_safe.png"))
