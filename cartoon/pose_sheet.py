import sys, skia, numpy as np
from PIL import Image
import puppet_rig as R
POSES = dict(
    rest=dict(sL=4, eL=0, sR=4, eR=0, gL="idle", gR="idle"),
    wait=dict(sL=18, eL=150, sR=18, eR=150, gL="idle", gR="idle"),
    point=dict(sL=4, eL=0, sR=40, eR=18, gL="idle", gR="point"),
    hips=dict(sL=24, eL=-88, sR=24, eR=-88, gL="idle", gR="idle"),
    okay=dict(sL=4, eL=0, sR=26, eR=128, gL="idle", gR="idle"),
    think=dict(sL=4, eL=0, sR=-14, eR=-158, gL="idle", gR="idle"),
    go=dict(sL=4, eL=0, sR=118, eR=46, gL="idle", gR="fist"),
)
names = sys.argv[1:] or list(POSES)
cw = R.BW + 300
info = skia.ImageInfo.Make(cw * len(names), R.BH + 200, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
s = skia.Surface.MakeRaster(info); c = s.getCanvas(); c.clear(skia.Color(110, 120, 200))
for i, n in enumerate(names):
    p = POSES[n]
    c.save(); c.translate(i * cw + 150, 150)
    R.draw_body(c, p, p["gL"], p["gR"], None, 0)
    c.restore()
Image.fromarray(s.makeImageSnapshot().toarray()).convert("RGB").resize((cw * len(names) // 3, (R.BH + 200) // 3)).save(
    "/tmp/claude-0/-home-user-iq-test/0bf497e3-b5e8-5247-aab7-594da55dd2e8/scratchpad/poses_sheet.png")
