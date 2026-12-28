"""Our heroes (18): own hair, colours, outfits, prints."""
import os, tempfile; from PIL import Image, ImageDraw, ImageFilter; from idol import CAST
T = tempfile.mkdtemp()
def shape(name, polys, size=512):
    im = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for c, pts in polys: d.polygon([(x * size * 2, y * size * 2) for x, y in pts], fill=c)
    p = os.path.join(T, name + ".png"); im.resize((size, size), Image.LANCZOS).save(p); return p
bolt = [(.60, .02), (.18, .56), (.46, .56), (.34, .98), (.82, .40), (.53, .40)]
BOLT = shape("bolt", [("#FFFFFF", [(x * 1.0 + .03, y) for x, y in bolt]), ("#FFC928", bolt)])
STAR = shape("star", [("#FFE9F6", [(.5, .02), (.60, .40), (.98, .5), (.60, .60), (.5, .98), (.40, .60), (.02, .5), (.40, .40)])])
GIRL = dict(r=.80, rs=dict(Arm=.86, Hand=.86, Leg=.86, Foot=.92, Toe=.92)); HS = "HairSample_Male"
WAVE = shape("wave", [("#12C6B8", [(x / 40, .5 + .30 * __import__("math").sin(x / 40 * 12.6) - .10) for x in range(41)] + [(x / 40, .5 + .30 * __import__("math").sin(x / 40 * 12.6) + .10) for x in range(40, -1, -1)])])
ROSE = "#FFB3B8"; WARM = (1., .90, .84); HANDS = ("Hand", "Neck", "Head", "Spine2", "Shoulder", "ForeArm")
CAST.update(
    kai=dict(base=HS, body=HANDS, wear=[(HS, ("top", "bottom", "shoes"), {})], tip=(.13, .0), legs=1.03, gear=[("chain", "#FFD36B", (.085, .115, .10))], paint=dict(face=dict(tex="Sakurada_Fumiriya/M00_000_Face_00.png"), hair=dict(dye=("#1E1A3D", "#6A3DF0"), fold=1.1, shine="#7C6BD8"), top=dict(dye="#1B1B2B", zones=[("x", ">", .215, "#FFB81C"), ("x", "in", (.36, .385), "#1B1B2B")], prints=[(BOLT, -.085, .085, 1.17, 1.37)]), bottom=dict(dye="#30344F"), shoes=dict(dye="#F2F0FF"))),
    mina=dict(base="Sendagaya_Shino", body=HANDS, wear=[(HS, ("top", "bottom", "shoes"), GIRL)], tip=(.02, -.30), frame=1.0, legs=1.15, head=.93, gear=[("hoops", "#FFD36B", .017)], paint=dict(face=dict(lips=ROSE, tint=WARM), body=dict(tint=WARM), 髪3=dict(dye="#FFD34D"), hair=dict(dye=("#36155E", "#FF3FA0"), fold=1.0, shine="#A26BE8"), top=dict(dye="#FF4F9A", zones=[("x", ">", .30, "#FFFFFF")], prints=[(STAR, -.075, .075, 1.12, 1.27)]), bottom=dict(dye="#1D1A33"), shoes=dict(dye="#F4F1FF"))),
    ruby=dict(base="Victoria_Rubin", body=("Hand", "Neck", "Head"), wear=[("Darkness_Shibu", ("top", "shoes"), {}), (HS, ("bottom",), dict(r=.78, rs=dict(Leg=.80)))], tip=(.10, -.16), legs=1.04, head=.93, gear=[("hoops", "#FFD36B", .015), ("chain", "#FFD36B", (.075, .10, .05))], paint=dict(face=dict(lips="#FFA3A3", tint=WARM), body=dict(tint=WARM), 髪4=dict(dye="#1B1B2B"), hair=dict(dye=("#FF2D55", "#FF9A3D"), fold=1.1), top=dict(dye="#A01B42", fold=.75), bottom=dict(dye="#15131F"), shoes=dict(dye="#2B2233"))),
    leo=dict(base="Sakurada_Fumiriya", body=HANDS, wear=[(HS, ("top",), dict(r=1.04)), ("Sakurada_Fumiriya", ("bottom", "shoes"), {})], tip=(.16, .0), gear=[("chain", "#E8ECFF", (.095, .155, .12))], paint=dict(face=dict(tint=(.50, .27, .17), shade="#B98A8E"), body=dict(tint=(.50, .27, .17), shade="#B98A8E"), hair=dict(dye=("#E9ECFF", "#6FD8FF"), fold=1.1), top=dict(dye="#F3EEFF", zones=[("x", ">", .215, "#12C6B8")], prints=[(WAVE, -.13, .13, 1.22, 1.38)]), bottom=dict(dye="#22243A"), shoes=dict(dye="#22D3C5"))))
