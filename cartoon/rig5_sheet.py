import skia
from PIL import Image
import rig5 as R
POSES = [dict(), dict(eyes="surprised", mouth="O", sL=25, eL=135, hL="open", sR=25, eR=135, hR="open"),
         dict(eyes="angry", mouth="mid", sR=70, eR=20, wR=0, hR="one"), dict(eyes="happy", mouth="laugh", sR=150, eR=20, hR="wave"),
         dict(eyes="neutral", mouth="smile", sR=40, eR=110, hR="thumb"), dict(blink=True, mouth="E")]
cw = 520; H = 1300
info = skia.ImageInfo.Make(cw * len(POSES), H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
s = skia.Surface.MakeRaster(info); c = s.getCanvas(); c.clear(skia.Color(110, 120, 200))
for i, p in enumerate(POSES):
    c.save(); c.translate(i * cw + (cw / 2 - R.CX), 60); R.draw(c, p); c.restore()
Image.fromarray(s.makeImageSnapshot().toarray()).convert("RGB").resize((cw * len(POSES) // 2, H // 2)).save(
    "/tmp/claude-0/-home-user-iq-test/0bf497e3-b5e8-5247-aab7-594da55dd2e8/scratchpad/r5.png")
