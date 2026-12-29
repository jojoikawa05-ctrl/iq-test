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
import math
def heart(k=1.): return [(.5 + k * .030 * 16 * math.sin(t) ** 3, .47 - k * .030 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in [i / 40 * 2 * math.pi for i in range(40)]]
HEART = shape("heart", [("#FFFFFF", heart(1.)), ("#FF5A5F", heart(.84))]); SOLE = lambda c: dict(dye=c, zones=[("z", "<", .022, "#FFFFFF")])
# Four friends anyone can find themselves in: different skin, hair and eyes, covered loose clothes, one plain sign each (bolt, star, heart, wave).
# No flags, gestures, letters, faith or school symbols, so nothing has to be explained or cut in any country.
CAST.update(
    kai=dict(base=HS, body=HANDS, wear=[(HS, ("top", "bottom", "shoes"), {})], tip=(.055, -.055), legs=.97, hairfit=dict(move=(0, .004, .010)), gear=[("chain", "#FFD36B", (.085, .115, .10))], paint=dict(face=dict(tex="Sakurada_Fumiriya/M00_000_Face_00.png"), hair=dict(dye=("#15172E", "#3D5BFF"), fold=1.1, shine="#6C78E0"), top=dict(dye="#1B1B2B", zones=[("x", ">", .215, "#FFB81C"), ("x", "in", (.36, .385), "#1B1B2B")], prints=[(BOLT, -.085, .085, 1.105, 1.305)]), iris=dict(tint=(1., .72, .45)), bottom=dict(dye="#4A5270"), shoes=SOLE("#FFB81C"))),
    mina=dict(base="Sendagaya_Shino", body=HANDS, wear=[(HS, ("top", "bottom", "shoes"), GIRL)], tip=(.02, -.30), frame=.985, legs=1.06, head=.93, gear=[("hoops", "#FFD36B", .017)], paint=dict(face=dict(lips=ROSE, tint=WARM), body=dict(tint=WARM), 髪3=dict(dye="#FFD34D"), hair=dict(dye=("#4A2318", "#E8894A"), fold=1.0, shine="#C9824F"), top=dict(dye="#FF4F9A", zones=[("x", ">", .30, "#FFFFFF")], prints=[(STAR, -.075, .075, 1.06, 1.21)]), bottom=dict(dye="#5B6FA8"), shoes=SOLE("#FF4F9A"))),
    ruby=dict(base="Victoria_Rubin", body=HANDS, wear=[(HS, ("top", "bottom", "shoes"), {**GIRL, "r": .77})], tip=(.10, -.16), legs=.98, head=.93, gear=[("hoops", "#FFD36B", .015)], paint=dict(face=dict(lips="#FFA3A3", tint=WARM), body=dict(tint=WARM), 髪4=dict(dye="#1B1B2B"), hair=dict(dye=("#A8381C", "#E8853A"), fold=1.1), iris=dict(tint=(.62, 1., .62)), top=dict(dye="#2FA36B", zones=[("x", ">", .27, "#FFF1D6")], prints=[(HEART, -.07, .07, 1.06, 1.20)]), bottom=dict(dye="#3A3346"), shoes=SOLE("#2FA36B"))),
    leo=dict(base="Sakurada_Fumiriya", body=HANDS, wear=[(HS, ("top",), dict(r=1.04)), ("Sakurada_Fumiriya", ("bottom", "shoes"), {})], tip=(.05, -.02), legs=.95, gear=[("chain", "#E8ECFF", (.095, .155, .12))], paint=dict(face=dict(tint=(.62, .37, .24), shade="#C99A90"), body=dict(tint=(.62, .37, .24), shade="#C99A90"), hair=dict(dye=("#231A1C", "#12C6B8"), fold=1.1, shine="#7A5A52"), top=dict(dye="#F3EEFF", zones=[("x", ">", .215, "#12C6B8")], prints=[(WAVE, -.13, .13, 1.17, 1.33)]), iris=dict(tint=(1., .66, .36)), bottom=dict(dye="#7A6A58"), shoes=SOLE("#12C6B8"))))
