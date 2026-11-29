import sys, skia
from PIL import Image
import puppet2 as R
POSES = [dict(), dict(sL=20, eL=140, hL="open", sR=20, eR=140, hR="open"),
         dict(sR=80, eR=10, hR="point", wR=-80), dict(sL=35, eL=-95, hL="hip", sR=35, eR=-95, hR="hip"),
         dict(sR=160, eR=10, hR="fist"), dict(sR=60, eR=100, hR="thumb")]
cw = 1300; H = int(R.FOOT_Y) + 750
info = skia.ImageInfo.Make(cw * len(POSES), H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
s = skia.Surface.MakeRaster(info); c = s.getCanvas(); c.clear(skia.Color(110, 120, 200))
for i, p in enumerate(POSES):
    c.save(); c.translate(i * cw + (cw - R.TW) / 2, 650); R.draw(c, p); c.restore()
Image.fromarray(s.makeImageSnapshot().toarray()).convert("RGB").resize((cw * len(POSES) // 5, H // 5)).save(
    "/tmp/claude-0/-home-user-iq-test/0bf497e3-b5e8-5247-aab7-594da55dd2e8/scratchpad/p2.png")
print(R.FOOT_Y, R.NECK)
