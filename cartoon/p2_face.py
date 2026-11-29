import skia
from PIL import Image
import puppet2 as R
info = skia.ImageInfo.Make(2400, 700, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
s = skia.Surface.MakeRaster(info); c = s.getCanvas(); c.clear(skia.Color(110, 120, 200))
for i, p in enumerate([dict(), dict(mouth_i=0), dict(mouth_i=3), dict(mouth_i=4), dict(blink=1)]):
    c.save(); c.translate(240 + i * 480, 680); R.HEAD["blank" if (p.get("mouth_i") is not None or p.get("blink")) else "smile"].draw(c); R.draw_face_extras(c, p); c.restore()
Image.fromarray(s.makeImageSnapshot().toarray()).convert("RGB").resize((1200, 350)).save("/tmp/claude-0/-home-user-iq-test/0bf497e3-b5e8-5247-aab7-594da55dd2e8/scratchpad/face.png")
