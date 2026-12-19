"""Writes the Angel Guard add-on (addons/AngelGuard_BP + addons/AngelGuard_RP), everything except the script.

  Angel Sword     a glowing white-and-gold sword. Hold "use" for a ring of holy light that pushes the Gloom away.
  Angel Bow       shoots bolts of golden light (no arrows needed). Light only hurts the Gloom, never players.
  The Gloom       the creatures who try to invade Heaven:
                    Gloom Imp   a small purple-black imp with horns, bat wings and glowing yellow eyes
                    Gloom Bat   a flying shadow bat that swoops at you
                    Gloom King  a giant crowned imp (boss bar), comes with every fourth wave
  Light bolt      the Angel Bow's projectile (heaven:light_bolt)

The script (scripts/main.js) is written by hand; scripts/heaven_data.js comes from tools/make_heaven_world.py.
Usage: python3 tools/make_angel_guard.py
"""
import json, os
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "addons")
BP, RP = os.path.join(ROOT, "AngelGuard_BP"), os.path.join(ROOT, "AngelGuard_RP")
VERSION = [1, 2, 0]
BP_UUID, BP_DATA, BP_SCRIPT = "e0981f0c-1af8-4af9-aee7-966345f16e4a", "e585c15a-ee28-4698-a7ea-ce590d9a6ee1", "04f1685a-215c-4e92-b3b0-a556619c7339"
RP_UUID, RP_RES = "495edfad-9515-46f1-9ba2-0a4c7c730bda", "1c04adee-b31a-4051-8658-70e5b1f03eac"


def save_json(base, rel, obj):
    p = os.path.join(base, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(obj, f, indent=1)


def save_png(base, rel, img):
    p = os.path.join(base, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)


# ---------------------------------------------------------------- models (pixels; 16 = one block)
FACES = ("north", "south", "east", "west", "up", "down")


class Model:
    """Boxes coloured from 8x8 swatches in a 64x32 texture, plus named face regions."""
    def __init__(self, ident, colors, regions, w=64, h=32, sw=8):
        self.ident, self.colors, self.regions, self.w, self.h, self.sw = ident, colors, regions, w, h, sw
        self.bones, self.parent, self.pivot = {}, {}, {}

    def bone(self, name, pivot, parent=None):
        self.bones[name], self.pivot[name] = [], pivot
        if parent:
            self.parent[name] = parent

    def box(self, bone, o, s, color, faces=None):
        self.bones[bone].append((o, s, color, faces or {}))

    def uv(self, name):
        if name in self.regions:
            u, v, w, h = self.regions[name]
            return [u, v], [w, h]
        i = list(self.colors).index(name)
        per_row = self.w // self.sw
        return [(i % per_row) * self.sw, (i // per_row) * self.sw], [self.sw, self.sw]

    def geo(self, bounds=2.5):
        bones = [{"name": "root", "pivot": [0, 0, 0]}]
        for name, cubes in self.bones.items():
            cj = []
            for o, s, color, faces in cubes:
                uv = {}
                for f in FACES:
                    pos, size = self.uv(faces.get(f, color))
                    uv[f] = {"uv": pos, "uv_size": size}
                cj.append({"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in s], "uv": uv})
            bones.append({"name": name, "parent": self.parent.get(name, "root"), "pivot": self.pivot[name], "cubes": cj})
        return {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": self.ident, "texture_width": self.w, "texture_height": self.h,
                            "visible_bounds_width": bounds, "visible_bounds_height": bounds, "visible_bounds_offset": [0, bounds / 3, 0]},
            "bones": bones}]}

    def texture(self, painter=None):
        tex = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(tex)
        for name, col in self.colors.items():
            (x, y), _ = self.uv(name)
            d.rectangle([x, y, x + self.sw - 1, y + self.sw - 1], fill=tuple(col) + (255,))
        if painter:
            painter(tex, d)
        return tex


# The Gloom Imp (and, scaled up with a crown, the Gloom King)
IMP_COLORS = {"skin": (66, 44, 92), "dark": (38, 26, 56), "belly": (98, 72, 128), "wing": (30, 20, 46),
              "horn": (206, 196, 226), "gold": (246, 196, 56), "gem": (226, 50, 90), "claw": (180, 170, 200)}
IMP_FACE = (0, 16, 7, 6)
imp = Model("geometry.gloom_imp", IMP_COLORS, {"face": IMP_FACE, "chest": (8, 16, 6, 7)})
imp.bone("body", [0, 6, 0])
imp.bone("head", [0, 13, 0], "body")
imp.bone("crown", [0, 19, 0], "head")
imp.bone("wing_l", [-1.5, 12, 2], "body"); imp.bone("wing_r", [1.5, 12, 2], "body")
imp.bone("arm_l", [-3, 12, 0], "body"); imp.bone("arm_r", [3, 12, 0], "body")
imp.bone("leg_l", [-1.5, 6, 0]); imp.bone("leg_r", [1.5, 6, 0])
imp.bone("tail", [0, 7, 2], "body")
imp.box("body", (-3, 6, -2), (6, 7, 4), "skin", {"north": "chest"})
imp.box("head", (-3.5, 13, -3.5), (7, 6, 7), "skin", {"north": "face"})
imp.box("head", (-3.4, 19, -1.2), (1.4, 1.6, 1.4), "horn"); imp.box("head", (2.0, 19, -1.2), (1.4, 1.6, 1.4), "horn")
imp.box("head", (-3.9, 20.4, -0.9), (0.9, 1.4, 0.9), "horn"); imp.box("head", (3.0, 20.4, -0.9), (0.9, 1.4, 0.9), "horn")
imp.box("head", (-5.0, 15.5, -0.5), (1.5, 2.0, 1.0), "skin"); imp.box("head", (3.5, 15.5, -0.5), (1.5, 2.0, 1.0), "skin")  # pointy ears
imp.box("crown", (-3.0, 19, -3.0), (6, 1.6, 6), "gold")
for cx, cz in ((-3.0, -3.0), (2.2, -3.0), (-3.0, 2.2), (2.2, 2.2), (-0.4, -3.0), (-0.4, 2.2)):
    imp.box("crown", (cx, 20.6, cz), (0.8, 1.6, 0.8), "gold")
imp.box("crown", (-0.6, 19.3, -3.3), (1.2, 1.0, 0.4), "gem")
imp.box("wing_l", (-8.5, 7.5, 2), (7, 6.5, 0.5), "wing"); imp.box("wing_l", (-10, 10.5, 2), (2, 3.5, 0.5), "wing")
imp.box("wing_r", (1.5, 7.5, 2), (7, 6.5, 0.5), "wing"); imp.box("wing_r", (8, 10.5, 2), (2, 3.5, 0.5), "wing")
imp.box("arm_l", (-5, 6.5, -1), (2, 6, 2), "skin"); imp.box("arm_l", (-5.1, 5.6, -1.4), (2.2, 1, 1), "claw")
imp.box("arm_r", (3, 6.5, -1), (2, 6, 2), "skin"); imp.box("arm_r", (2.9, 5.6, -1.4), (2.2, 1, 1), "claw")
imp.box("leg_l", (-2.75, 0, -1), (2.5, 6, 2), "dark"); imp.box("leg_l", (-2.85, 0, -2), (2.7, 1.2, 1.2), "dark")
imp.box("leg_r", (0.25, 0, -1), (2.5, 6, 2), "dark"); imp.box("leg_r", (0.15, 0, -2), (2.7, 1.2, 1.2), "dark")
imp.box("tail", (-0.5, 6.5, 2), (1, 1, 4.5), "dark"); imp.box("tail", (-1, 6, 6.2), (2, 2, 1), "gem")


def imp_paint(tex, d):
    put = lambda x, y, c: tex.putpixel((x, y), tuple(c) + (255,))
    fx, fy, fw, fh = IMP_FACE
    d.rectangle([fx, fy, fx + fw - 1, fy + fh - 1], fill=IMP_COLORS["skin"] + (255,))
    for px, py in ((1, 2), (5, 2)):                       # big glowing yellow eyes
        put(fx + px, fy + py, (255, 236, 90)); put(fx + px, fy + py - 1, (255, 200, 60))
    put(fx + 0, fy + 1, (30, 18, 44)); put(fx + 6, fy + 1, (30, 18, 44))     # cheeky brows
    put(fx + 1, fy + 0, (30, 18, 44)); put(fx + 5, fy + 0, (30, 18, 44))
    for px in range(1, 6):
        put(fx + px, fy + 4, (24, 14, 34))               # grin
    put(fx + 1, fy + 3, (24, 14, 34)); put(fx + 5, fy + 3, (24, 14, 34))
    put(fx + 2, fy + 5, (245, 245, 235)); put(fx + 4, fy + 5, (245, 245, 235))   # two little fangs
    cx, cy, cw, ch = 8, 16, 6, 7
    d.rectangle([cx, cy, cx + cw - 1, cy + ch - 1], fill=IMP_COLORS["skin"] + (255,))
    d.rectangle([cx + 1, cy + 2, cx + 4, cy + 6], fill=IMP_COLORS["belly"] + (255,))
    (wx, wy), _ = imp.uv("wing")
    for k in range(8):
        put(wx + k, wy + (k * 3) % 8, (60, 40, 86))       # wing ribs


# The Gloom Bat
BAT_COLORS = {"fur": (44, 30, 62), "wing": (26, 16, 40), "ear": (90, 64, 120), "eye": (255, 230, 90)}
BAT_FACE = (0, 16, 5, 5)
bat = Model("geometry.gloom_bat", BAT_COLORS, {"face": BAT_FACE})
bat.bone("body", [0, 3, 0])
bat.bone("wing_l", [-2.5, 4.5, 0], "body"); bat.bone("wing_r", [2.5, 4.5, 0], "body")
bat.box("body", (-2.5, 1, -2.5), (5, 5, 5), "fur", {"north": "face"})
bat.box("body", (-2.5, 6, -0.5), (1.2, 2.2, 1), "ear"); bat.box("body", (1.3, 6, -0.5), (1.2, 2.2, 1), "ear")
bat.box("body", (-1.5, 0, -1), (1, 1, 1), "ear"); bat.box("body", (0.5, 0, -1), (1, 1, 1), "ear")    # little feet
bat.box("wing_l", (-11, 3, -0.25), (8.5, 3.5, 0.5), "wing"); bat.box("wing_l", (-9, 2, -0.25), (6, 1, 0.5), "wing")
bat.box("wing_l", (-12, 5, -0.25), (1.5, 2, 0.5), "wing")
bat.box("wing_r", (2.5, 3, -0.25), (8.5, 3.5, 0.5), "wing"); bat.box("wing_r", (3, 2, -0.25), (6, 1, 0.5), "wing")
bat.box("wing_r", (10.5, 5, -0.25), (1.5, 2, 0.5), "wing")


def bat_paint(tex, d):
    put = lambda x, y, c: tex.putpixel((x, y), tuple(c) + (255,))
    fx, fy, fw, fh = BAT_FACE
    d.rectangle([fx, fy, fx + fw - 1, fy + fh - 1], fill=BAT_COLORS["fur"] + (255,))
    put(fx + 1, fy + 1, (255, 236, 90)); put(fx + 3, fy + 1, (255, 236, 90))
    put(fx + 1, fy + 3, (245, 245, 235)); put(fx + 3, fy + 3, (245, 245, 235))
    put(fx + 2, fy + 3, (24, 14, 34))


# The light bolt (symmetric, so it looks right whichever way it flies)
BOLT_COLORS = {"gold": (255, 214, 70), "white": (255, 255, 240), "glow": (255, 244, 170)}
bolt = Model("geometry.light_bolt", BOLT_COLORS, {}, w=16, h=16, sw=4)
bolt.bone("body", [0, 0, 0])
bolt.box("body", (-0.5, -0.5, -7), (1, 1, 14), "gold")
bolt.box("body", (-1, -1, -9), (2, 2, 2.5), "white"); bolt.box("body", (-1, -1, 6.5), (2, 2, 2.5), "white")
bolt.box("body", (-2, -0.25, -3), (4, 0.5, 6), "glow"); bolt.box("body", (-0.25, -2, -3), (0.5, 4, 6), "glow")


# ---------------------------------------------------------------- the angel outfit (worn: bones named like the player's)
OUTFIT = [  # (item, name, armour slot, icon painter key, protection)
    ("halo", "Halo", "slot.armor.head", 2),
    ("angel_robe", "Angel Robe", "slot.armor.legs", 4),    # in the legs slot so the wings can go on the chest
    ("angel_sandals", "Golden Sandals", "slot.armor.feet", 1),
]
WEAR_COLORS = {"white": (250, 250, 246), "cream": (240, 234, 220), "gold": (246, 196, 56), "shine": (255, 236, 140),
               "fold": (226, 226, 230)}
PLAYER_PIVOTS = {"head": [0, 24, 0], "body": [0, 24, 0], "rightArm": [-5, 22, 0], "leftArm": [5, 22, 0],
                 "rightLeg": [-1.9, 12, 0], "leftLeg": [1.9, 12, 0]}


def wear_geo(ident, cubes):
    """cubes: list of (bone, origin, size, color, inflate)."""
    m = Model(ident, WEAR_COLORS, {}, 64, 32, 8)
    bones = []
    for bone in PLAYER_PIVOTS:
        cj = []
        for b, o, sz, col, inf in cubes:
            if b != bone:
                continue
            pos, size = m.uv(col)
            c = {"origin": list(o), "size": list(sz), "uv": {f: {"uv": pos, "uv_size": size} for f in FACES}}
            if inf:
                c["inflate"] = inf
            cj.append(c)
        bones.append({"name": bone, "pivot": PLAYER_PIVOTS[bone], **({"cubes": cj} if cj else {})})
    return m, {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": ident, "texture_width": 64, "texture_height": 32,
                        "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": bones}]}


HALO_CUBES = [("head", (-4.5, 34.5, -4.5), (9, 1, 1), "gold", 0), ("head", (-4.5, 34.5, 3.5), (9, 1, 1), "gold", 0),
              ("head", (-4.5, 34.5, -3.5), (1, 1, 7), "gold", 0), ("head", (3.5, 34.5, -3.5), (1, 1, 7), "gold", 0),
              ("head", (-3.5, 34.7, -4.6), (7, 0.6, 0.2), "shine", 0), ("head", (-3.5, 34.7, 4.4), (7, 0.6, 0.2), "shine", 0)]
ROBE_CUBES = [("body", (-4, 12, -2), (8, 12, 4), "white", 0.55),
              ("body", (-4, 23, -2), (8, 1, 4), "gold", 0.7),                 # collar
              ("body", (-4, 15, -2), (8, 1, 4), "gold", 0.75),                # belt
              ("body", (-1, 16, -2.6), (2, 7, 0.2), "gold", 0),               # gold strip down the front
              ("body", (-4.5, 1, -2.5), (9, 11, 5), "white", 0.6),            # long skirt
              ("body", (-4.5, 1, -2.5), (9, 1, 5), "gold", 0.75),             # hem
              ("body", (-4.5, 6, -2.5), (9, 1, 5), "fold", 0.65),
              ("rightArm", (-8, 13, -2), (4, 11, 4), "white", 0.5), ("rightArm", (-8, 13, -2), (4, 1, 4), "gold", 0.6),
              ("leftArm", (4, 13, -2), (4, 11, 4), "white", 0.5), ("leftArm", (4, 13, -2), (4, 1, 4), "gold", 0.6)]
SANDAL_CUBES = [("rightLeg", (-3.9, 0, -2), (4, 1, 4), "gold", 0.3), ("rightLeg", (-3.9, 2, -2), (4, 1, 4), "gold", 0.25),
                ("rightLeg", (-3.9, 4, -2), (4, 1, 4), "shine", 0.2),
                ("leftLeg", (-0.1, 0, -2), (4, 1, 4), "gold", 0.3), ("leftLeg", (-0.1, 2, -2), (4, 1, 4), "gold", 0.25),
                ("leftLeg", (-0.1, 4, -2), (4, 1, 4), "shine", 0.2)]


def icon_halo():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([1, 4, 14, 11], outline=(246, 196, 56, 255), width=2)
    d.arc([2, 5, 13, 10], 200, 340, fill=(255, 240, 160, 255))
    return im


def icon_robe():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(5, 1), (10, 1), (13, 4), (12, 6), (11, 5), (13, 15), (2, 15), (4, 5), (3, 6), (2, 4)], fill=(250, 250, 246, 255))
    d.line([(5, 1), (10, 1)], fill=(246, 196, 56, 255)); d.line([(4, 6), (11, 6)], fill=(246, 196, 56, 255))
    d.line([(2, 15), (13, 15)], fill=(246, 196, 56, 255)); d.line([(7, 2), (7, 14)], fill=(240, 220, 150, 255))
    return im


def icon_sandals():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x0 in (1, 8):
        d.rectangle([x0, 12, x0 + 6, 13], fill=(246, 196, 56, 255))
        d.line([(x0 + 1, 11), (x0 + 5, 8)], fill=(246, 196, 56, 255)); d.line([(x0 + 1, 8), (x0 + 5, 11)], fill=(255, 236, 140, 255))
    return im


def wings_texture():
    """Replaces the elytra's picture with white bird wings: small round coverts near the top, then rows of longer
    feathers, and long flight feathers along the bottom edge, all white with soft grey-blue shading (64x32 layout:
    the two big faces of each wing are 10x20 at (24, 2) and (36, 2); the thin sides and edges get plain white)."""
    im = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    WHITE_, SOFT, LINE, TIP = (253, 253, 255), (229, 233, 245), (208, 214, 232), (196, 205, 228)
    for x in range(22, 46):
        for y in range(0, 22):
            im.putpixel((x, y), WHITE_ + (255,))
    for fx in (24, 36):
        for x in range(10):
            for y in range(20):
                c = WHITE_
                if y < 6:                                   # small rounded covert feathers, like scales
                    if (y % 3 == 2 and (x + (y // 3)) % 3 != 1) or (y % 3 == 1 and (x + (y // 3)) % 3 == 0):
                        c = SOFT
                elif y < 11:                                # medium feathers, two wide, offset rows
                    off = 1 if (y // 5) % 2 else 0
                    if (x + off) % 2 == 1 and y % 5 != 0:
                        c = SOFT
                    if y == 10:
                        c = LINE if (x + off) % 2 == 0 else SOFT
                else:                                       # long flight feathers with a fine quill line
                    if x % 2 == 1:
                        c = SOFT
                    if x % 2 == 0 and y < 18:
                        c = (246, 247, 252)
                    if y >= 18 and (x + y) % 2 == 0:
                        c = TIP                             # soft feather tips along the trailing edge
                im.putpixel((fx + x, 2 + y), c + (255,))
        # the wing's outline (the elytra cuts its shape out of this picture): rounded shoulders, a gentle taper,
        # and separate long feathers with gaps between them along the bottom
        for x in range(10):
            for y in range(20):
                cut = False
                if y == 0 and x in (0, 1, 8, 9) or y == 1 and x in (0, 9):
                    cut = True
                m = max(0, int((y - 11) * 0.3))
                if x < m or x > 9 - m:
                    cut = True
                if y >= 17:
                    pair = x // 2
                    length = 20 - (pair % 2) * 2 - (1 if pair in (0, 4) else 0)
                    if y >= length or (x % 2 == 1 and y >= 19):
                        cut = True
                if cut:
                    im.putpixel((fx + x, 2 + y), (0, 0, 0, 0))
    return im


def icon_wings():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for side in (-1, 1):
        cx = 8 + side * 1
        pts = [(cx, 4), (cx + side * 4, 1), (cx + side * 7, 2), (cx + side * 7, 7), (cx + side * 6, 12), (cx + side * 3, 14), (cx, 9)]
        d.polygon(pts, fill=(255, 255, 255, 255), outline=(205, 212, 230, 255))
        for k in range(4):                                  # feather lines fanning out
            d.line([(cx + side * 1, 6 + k), (cx + side * (4 + k % 2 * 2), 8 + k * 2)], fill=(222, 226, 238, 255))
    return im


# ---------------------------------------------------------------- pictures
def icon_sword():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    put = lambda x, y, c: im.putpixel((x, y), c + (255,))
    for i in range(9):                                  # blade from top right toward the middle
        x, y = 13 - i, 2 + i
        put(x, y, (255, 255, 255)); put(x + 1, y, (214, 230, 245)); put(x, y - 1, (240, 246, 255))
    put(14, 1, (255, 255, 255))
    for (x, y) in ((3, 8), (4, 9), (5, 10), (6, 11), (7, 12), (2, 7), (8, 13)):   # wing-shaped gold crossguard
        put(x, y, (246, 196, 56))
    for (x, y) in ((1, 7), (2, 6), (8, 14), (9, 13)):
        put(x, y, (255, 240, 200))
    put(5, 11, (70, 170, 255))                          # blue gem
    for i in range(3):                                  # handle
        put(3 - i, 12 + i, (170, 110, 40))
    put(0, 15, (246, 196, 56))
    return im


def icon_bow():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    put = lambda x, y, c: im.putpixel((x, y), c + (255,))
    arc = [(3, 1), (5, 1), (7, 2), (9, 3), (11, 5), (12, 7), (13, 9), (14, 11), (14, 13)]
    arc = [(4, 1), (6, 1), (8, 2), (10, 3), (11, 4), (12, 5), (13, 7), (14, 9), (14, 11)]
    for (x, y) in arc:
        put(x, y, (246, 196, 56)); put(x, y + 1, (200, 150, 40))
    for k in range(12):                                 # string, corner to corner
        put(3 + k, 2 + k if 2 + k < 15 else 14, (255, 255, 240))
    for (x, y) in ((1, 0), (2, 0), (2, 1), (3, 0), (1, 1)):        # little white wings at the tips
        put(x, y, (255, 255, 255))
    for (x, y) in ((15, 13), (15, 14), (14, 14), (15, 12), (13, 14)):
        put(x, y, (255, 255, 255))
    for k in range(6):                                  # a golden light bolt across it
        put(4 + k, 11 - k, (255, 236, 120))
    put(10, 5, (255, 255, 255)); put(11, 4, (255, 255, 255))
    return im


def dot_texture():
    im = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    for x in range(8):
        for y in range(8):
            dx, dy = abs(x - 3.5), abs(y - 3.5)
            a = max(0.0, 1 - (dx * dy) * 0.35 - (dx + dy) * 0.12)       # a soft four-pointed star
            im.putpixel((x, y), (255, 255, 255, int(255 * min(1, a))))
    return im


def pack_icon():
    im = Image.new("RGBA", (64, 64), (150, 205, 250, 255))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 40, 34, 60], fill=(255, 255, 255, 255)); d.ellipse([24, 36, 60, 62], fill=(250, 250, 255, 255))
    for k in range(5):                                  # wings
        d.ellipse([8 + k * 3, 18 + k * 2, 30, 30 + k], fill=(255, 255, 255, 255))
        d.ellipse([34, 18 + k * 2, 56 - k * 3, 30 + k], fill=(255, 255, 255, 255))
    d.ellipse([20, 4, 44, 14], outline=(246, 196, 56, 255), width=3)                     # halo
    d.polygon([(31, 14), (33, 14), (33, 50), (31, 50)], fill=(255, 250, 230, 255))      # sword
    d.rectangle([25, 40, 39, 42], fill=(246, 196, 56, 255))
    return im


# ---------------------------------------------------------------- behaviour pack
def entity(ident, families, comps, groups=None, events=None, spawnable=True, runtime=None):
    d = {"description": {"identifier": ident, "is_spawnable": spawnable, "is_summonable": True}, "components": comps}
    if runtime:
        d["description"]["runtime_identifier"] = runtime
    if groups:
        d["component_groups"] = groups
    if events:
        d["events"] = events
    if families:
        comps["minecraft:type_family"] = {"family": families}
    return {"format_version": "1.20.0", "minecraft:entity": d}


def hunter(radius):
    return {"minecraft:behavior.hurt_by_target": {"priority": 1},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 2, "must_see": False, "within_radius": radius, "reselect_targets": True,
                "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": radius}]}}


def walker(health, speed, damage, loot, collision, extra=None):
    c = {"minecraft:health": {"value": health, "max": health},
         "minecraft:collision_box": {"width": collision[0], "height": collision[1]},
         "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
         "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
         "minecraft:movement": {"value": speed}, "minecraft:movement.basic": {}, "minecraft:jump.static": {},
         "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_damage_blocks": True, "can_open_doors": False},
         "minecraft:attack": {"damage": damage},
         "minecraft:loot": {"table": loot},
         "minecraft:experience_reward": {"on_death": "3"},
         "minecraft:nameable": {},
         "minecraft:behavior.float": {"priority": 0},
         "minecraft:behavior.melee_attack": {"priority": 3, "speed_multiplier": 1.15, "track_target": True},
         "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8},
         "minecraft:behavior.look_at_player": {"priority": 8, "look_distance": 10}}
    c.update(hunter(28))
    c.update(extra or {})
    return c


def loot(rolls):
    return {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": "minecraft:" + n, "weight": wgt,
                                                "functions": [{"function": "set_count", "count": {"min": lo, "max": hi}}]}
                                               for n, lo, hi, wgt in rolls]}]}


def write_bp():
    save_json(BP, "manifest.json", {
        "format_version": 2,
        "header": {"name": "Angel Guard", "description": "Angel Sword, Angel Bow, and the Gloom who try to invade Heaven.",
                   "uuid": BP_UUID, "version": VERSION, "min_engine_version": [1, 21, 50]},
        "modules": [{"type": "data", "uuid": BP_DATA, "version": VERSION},
                    {"type": "script", "language": "javascript", "uuid": BP_SCRIPT, "version": VERSION, "entry": "scripts/main.js"}],
        "dependencies": [{"uuid": RP_UUID, "version": VERSION}, {"module_name": "@minecraft/server", "version": "1.19.0"}]})
    for ident, name in (("angel_sword", "Angel Sword"), ("angel_bow", "Angel Bow")):
        comps = {"minecraft:icon": {"textures": {"default": ident}}, "minecraft:display_name": {"value": name},
                 "minecraft:hand_equipped": True, "minecraft:max_stack_size": 1, "minecraft:glint": True}
        if ident == "angel_sword":
            comps["minecraft:damage"] = 8
        save_json(BP, f"items/{ident}.json", {"format_version": "1.21.50", "minecraft:item": {
            "description": {"identifier": "heaven:" + ident, "menu_category": {"category": "equipment"}}, "components": comps}})
    groups = {"slot.armor.head": "minecraft:itemGroup.name.helmet", "slot.armor.legs": "minecraft:itemGroup.name.leggings",
              "slot.armor.feet": "minecraft:itemGroup.name.boots"}
    for ident, name, slot, prot in OUTFIT:
        save_json(BP, f"items/{ident}.json", {"format_version": "1.21.50", "minecraft:item": {
            "description": {"identifier": "heaven:" + ident, "menu_category": {"category": "equipment", "group": groups[slot]}},
            "components": {"minecraft:icon": {"textures": {"default": ident}}, "minecraft:display_name": {"value": name},
                           "minecraft:wearable": {"slot": slot, "protection": prot}, "minecraft:max_stack_size": 1,
                           "minecraft:glint": ident == "halo"}}})
    for ident, base in (("angel_sword", "minecraft:diamond_sword"), ("angel_bow", "minecraft:bow"), ("halo", "minecraft:golden_helmet"),
                        ("angel_robe", "minecraft:leather_leggings"), ("angel_sandals", "minecraft:golden_boots")):
        save_json(BP, f"recipes/{ident}.json", {"format_version": "1.20.10", "minecraft:recipe_shapeless": {
            "description": {"identifier": f"heaven:{ident}_recipe"}, "tags": ["crafting_table"],
            "ingredients": [{"item": base}, {"item": "minecraft:gold_block"}, {"item": "minecraft:feather"}],
            "unlock": [{"item": base}], "result": {"item": "heaven:" + ident}}})
    save_json(BP, "loot_tables/heaven/gloom_imp.json", loot([("gold_nugget", 1, 3, 4), ("cookie", 1, 2, 1)]))
    save_json(BP, "loot_tables/heaven/gloom_bat.json", loot([("gold_nugget", 1, 2, 1)]))
    save_json(BP, "loot_tables/heaven/gloom_king.json",
              {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": "minecraft:gold_ingot",
                                                    "functions": [{"function": "set_count", "count": {"min": 4, "max": 6}}]}]},
                         {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:golden_apple"}]},
                         {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:diamond",
                                                    "functions": [{"function": "set_count", "count": {"min": 1, "max": 2}}]}]}]})
    fam = ["gloom", "monster", "mob"]
    save_json(BP, "entities/gloom_imp.json", entity("heaven:gloom_imp", fam,
              walker(10, 0.3, 2, "loot_tables/heaven/gloom_imp.json", (0.6, 1.3))))
    king = walker(60, 0.26, 4, "loot_tables/heaven/gloom_king.json", (0.6, 1.3), {
        "minecraft:scale": {"value": 2.3},
        "minecraft:knockback_resistance": {"value": 0.75},
        "minecraft:boss": {"should_darken_sky": False, "hud_range": 32},
        "minecraft:variant": {"value": 1},
        "minecraft:experience_reward": {"on_death": "20"}})
    save_json(BP, "entities/gloom_king.json", entity("heaven:gloom_king", fam + ["gloom_king"], king))
    bat_c = {"minecraft:health": {"value": 6, "max": 6},
             "minecraft:collision_box": {"width": 0.6, "height": 0.6},
             "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
             "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
             "minecraft:can_fly": {}, "minecraft:movement": {"value": 0.28}, "minecraft:flying_speed": {"value": 0.18},
             "minecraft:movement.hover": {}, "minecraft:jump.static": {},
             "minecraft:navigation.hover": {"can_path_over_water": True, "can_sink": False, "can_pass_doors": False,
                                            "can_path_from_air": True, "avoid_water": True, "avoid_damage_blocks": True, "avoid_sun": False},
             "minecraft:attack": {"damage": 2},
             "minecraft:loot": {"table": "loot_tables/heaven/gloom_bat.json"},
             "minecraft:experience_reward": {"on_death": "2"},
             "minecraft:behavior.melee_attack": {"priority": 3, "speed_multiplier": 1.3, "track_target": True},
             "minecraft:behavior.random_hover": {"priority": 8, "xz_dist": 8, "y_dist": 4, "y_offset": -1, "interval": 1,
                                                 "hover_height": [1, 4]},
             "minecraft:behavior.look_at_player": {"priority": 9, "look_distance": 10}}
    bat_c.update(hunter(24))
    save_json(BP, "entities/gloom_bat.json", entity("heaven:gloom_bat", fam, bat_c))
    save_json(BP, "entities/light_bolt.json", entity("heaven:light_bolt", ["light_bolt"], {
        "minecraft:collision_box": {"width": 0.3, "height": 0.3},
        "minecraft:projectile": {"on_hit": {"remove_on_hit": {}}, "power": 3.2, "gravity": 0.01,
                                 "uncertainty_base": 0, "uncertainty_multiplier": 0, "anchor": 1, "offset": [0, -0.1, 0],
                                 "hit_sound": "bow.hit", "should_bounce": False, "inertia": 1, "liquid_inertia": 1},
        "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:conditional_bandwidth_optimization": {"default_values": {"max_optimized_distance": 80, "max_dropped_ticks": 7,
                                                                             "use_motion_prediction_hints": True}},
        "minecraft:timer": {"time": 4, "looping": False, "time_down_event": {"event": "heaven:fade"}}},
        groups={"heaven:gone": {"minecraft:instant_despawn": {}}},
        events={"heaven:fade": {"add": {"component_groups": ["heaven:gone"]}}}, spawnable=False, runtime="minecraft:snowball"))


# ---------------------------------------------------------------- resource pack
def client(ident, geo, tex, anims, animate, controller, material="entity_alphatest", egg=None):
    d = {"identifier": ident, "materials": {"default": material}, "textures": {"default": tex},
         "geometry": {"default": geo}, "render_controllers": [controller]}
    if anims:
        d["animations"] = anims
        d["scripts"] = {"animate": animate}
    if egg:
        d["spawn_egg"] = {"base_color": egg[0], "overlay_color": egg[1]}
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": d}}


def write_rp():
    save_json(RP, "manifest.json", {
        "format_version": 2,
        "header": {"name": "Angel Guard (Resources)", "description": "Pictures and models for Angel Guard",
                   "uuid": RP_UUID, "version": VERSION, "min_engine_version": [1, 21, 50]},
        "modules": [{"type": "resources", "uuid": RP_RES, "version": VERSION}]})
    save_png(RP, "pack_icon.png", pack_icon()); save_png(BP, "pack_icon.png", pack_icon())
    save_png(RP, "textures/items/angel_sword.png", icon_sword())
    save_png(RP, "textures/items/angel_bow.png", icon_bow())
    tex = {"angel_sword": {"textures": "textures/items/angel_sword"}, "angel_bow": {"textures": "textures/items/angel_bow"}}
    for (ident, name, slot, prot), icon, cubes in zip(OUTFIT, (icon_halo, icon_robe, icon_sandals), (HALO_CUBES, ROBE_CUBES, SANDAL_CUBES)):
        save_png(RP, f"textures/items/{ident}.png", icon())
        tex[ident] = {"textures": f"textures/items/{ident}"}
        m, geo = wear_geo(f"geometry.heaven.{ident}", cubes)
        save_json(RP, f"models/entity/{ident}.geo.json", geo)
        save_png(RP, f"textures/models/armor/{ident}.png", m.texture())
        layer = {"slot.armor.head": "helmet", "slot.armor.legs": "leg", "slot.armor.feet": "boot"}[slot]
        save_json(RP, f"attachables/{ident}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": "heaven:" + ident,
            "materials": {"default": "armor", "enchanted": "armor_enchanted"},
            "textures": {"default": f"textures/models/armor/{ident}", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": f"geometry.heaven.{ident}"},
            "scripts": {"parent_setup": f"variable.{layer}_layer_visible = 0.0;"},
            "render_controllers": ["controller.render.armor"]}}})
    save_json(RP, "textures/item_texture.json", {"resource_pack_name": "angel_guard", "texture_name": "atlas.items", "texture_data": tex})
    # Angel Wings: the elytra, repainted as white feathered wings (in this world every elytra looks like this)
    save_png(RP, "textures/models/armor/elytra.png", wings_texture())
    save_png(RP, "textures/items/elytra.png", icon_wings())
    save_png(RP, "textures/items/broken_elytra.png", icon_wings())
    save_png(RP, "textures/particle/glimmer.png", dot_texture())
    save_json(RP, "particles/glimmer.json", {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "heaven:glimmer",
                        "basic_render_parameters": {"material": "particles_blend", "texture": "textures/particle/glimmer"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 1},
            "minecraft:emitter_lifetime_once": {"active_time": 0},
            "minecraft:emitter_shape_point": {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "0.6 + variable.particle_random_1 * 0.6"},
            "minecraft:particle_initial_speed": 0,
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.5, 0], "linear_drag_coefficient": 1},
            "minecraft:particle_appearance_billboard": {
                "size": ["0.2 * (1 - variable.particle_age / variable.particle_lifetime) + 0.05",
                         "0.2 * (1 - variable.particle_age / variable.particle_lifetime) + 0.05"],
                "facing_camera_mode": "rotate_xyz",
                "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
            "minecraft:particle_appearance_tinting": {"color": ["variable.color.r", "variable.color.g", "variable.color.b", 1]}}}})
    save_json(RP, "models/entity/gloom_imp.geo.json", imp.geo(3))
    save_json(RP, "models/entity/gloom_bat.geo.json", bat.geo(2))
    save_json(RP, "models/entity/light_bolt.geo.json", bolt.geo(1))
    save_png(RP, "textures/entity/gloom_imp.png", imp.texture(imp_paint))
    save_png(RP, "textures/entity/gloom_bat.png", bat.texture(bat_paint))
    save_png(RP, "textures/entity/light_bolt.png", bolt.texture())
    walk = "query.anim_time * 480"
    save_json(RP, "animations/gloom.animation.json", {"format_version": "1.8.0", "animations": {
        "animation.gloom_imp.walk": {"loop": True,
            "anim_time_update": "query.anim_time + query.delta_time * math.max(query.modified_move_speed, 0.1) * 2.5",
            "bones": {"leg_l": {"rotation": [f"math.cos({walk}) * 35", 0, 0]},
                      "leg_r": {"rotation": [f"-math.cos({walk}) * 35", 0, 0]},
                      "arm_l": {"rotation": [f"-math.cos({walk}) * 30", 0, -8]},
                      "arm_r": {"rotation": [f"math.cos({walk}) * 30", 0, 8]},
                      "tail": {"rotation": [0, f"math.sin({walk}) * 20", 0]}}},
        "animation.gloom_imp.flap": {"loop": True, "bones": {
            "wing_l": {"rotation": [0, "-20 - math.sin(query.life_time * 720) * 25", 0]},
            "wing_r": {"rotation": [0, "20 + math.sin(query.life_time * 720) * 25", 0]}}},
        "animation.gloom_imp.attack": {"loop": True, "bones": {
            "arm_l": {"rotation": ["-100 * math.sin(variable.attack_time * 180)", 0, 0]},
            "arm_r": {"rotation": ["-100 * math.sin(variable.attack_time * 180)", 0, 0]}}},
        "animation.gloom_imp.look": {"loop": True, "bones": {
            "head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]}}},
        "animation.gloom_bat.fly": {"loop": True, "bones": {
            "wing_l": {"rotation": [0, 0, "math.sin(query.life_time * 900) * 50"]},
            "wing_r": {"rotation": [0, 0, "-math.sin(query.life_time * 900) * 50"]},
            "body": {"position": [0, "math.sin(query.life_time * 300) * 1.2", 0]}}},
        "animation.light_bolt.fly": {"loop": True, "bones": {
            "body": {"rotation": ["query.target_x_rotation", "-query.target_y_rotation", "query.life_time * 720"]}}}}})
    rc = lambda name, extra=None: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                   "textures": ["Texture.default"], **(extra or {})}
    save_json(RP, "render_controllers/gloom.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.gloom_imp": rc("imp", {"part_visibility": [{"*": True}, {"crown": "query.variant == 1"}]}),
        "controller.render.gloom_plain": rc("plain")}})
    imp_anims = {"walk": "animation.gloom_imp.walk", "flap": "animation.gloom_imp.flap",
                 "attack": "animation.gloom_imp.attack", "look": "animation.gloom_imp.look"}
    imp_animate = ["walk", "flap", "look", {"attack": "variable.attack_time > 0"}]
    save_json(RP, "entity/gloom_imp.entity.json", client("heaven:gloom_imp", "geometry.gloom_imp", "textures/entity/gloom_imp",
              imp_anims, imp_animate, "controller.render.gloom_imp", egg=("#422c5c", "#ffe85a")))
    save_json(RP, "entity/gloom_king.entity.json", client("heaven:gloom_king", "geometry.gloom_imp", "textures/entity/gloom_imp",
              imp_anims, imp_animate, "controller.render.gloom_imp", egg=("#26183a", "#f6c438")))
    save_json(RP, "entity/gloom_bat.entity.json", client("heaven:gloom_bat", "geometry.gloom_bat", "textures/entity/gloom_bat",
              {"fly": "animation.gloom_bat.fly"}, ["fly"], "controller.render.gloom_plain", egg=("#2c1e3e", "#5a4078")))
    save_json(RP, "entity/light_bolt.entity.json", client("heaven:light_bolt", "geometry.light_bolt", "textures/entity/light_bolt",
              {"fly": "animation.light_bolt.fly"}, ["fly"], "controller.render.gloom_plain"))
    os.makedirs(os.path.join(RP, "texts"), exist_ok=True)
    with open(os.path.join(RP, "texts", "languages.json"), "w") as f:
        json.dump(["en_US"], f)
    names = {"gloom_imp": "Gloom Imp", "gloom_bat": "Gloom Bat", "gloom_king": "Gloom King", "light_bolt": "Light Bolt"}
    lines = ["pack.name=Angel Guard", "item.heaven:angel_sword=Angel Sword", "item.heaven:angel_bow=Angel Bow"]
    lines += [f"item.heaven:{i}={n}" for i, n, _, _ in OUTFIT]
    for k, v in names.items():
        lines += [f"entity.heaven:{k}.name={v}", f"item.spawn_egg.entity.heaven:{k}.name=Spawn {v}"]
    with open(os.path.join(RP, "texts", "en_US.lang"), "w") as f:
        f.write("\n".join(lines) + "\n")


def preview(path):
    """A quick front-view sheet of the creatures and icons (flat orthographic, north faces)."""
    sheet = Image.new("RGBA", (540, 220), (150, 205, 250, 255))
    x = 10
    for m, tex, scale in ((imp, imp.texture(imp_paint), 6), (bat, bat.texture(bat_paint), 6)):
        cubes = [(o, s, c, f) for b in m.bones.values() for (o, s, c, f) in b]
        if m is imp:
            cubes = [c for b, cl in m.bones.items() if b != "crown" for c in cl]
        cubes.sort(key=lambda c: -(c[0][2] + c[1][2]))          # back to front
        for o, s, color, faces in cubes:
            (u, v), (uw, uh) = m.uv(faces.get("north", color))
            patch = tex.crop((u, v, u + uw, v + uh)).resize((max(1, int(s[0] * scale)), max(1, int(s[1] * scale))), Image.NEAREST)
            px, py = x + int((o[0] + 12) * scale), 190 - int((o[1] + s[1]) * scale)
            sheet.alpha_composite(patch, (px, py))
        x += 150
    sheet.alpha_composite(icon_sword().resize((64, 64), Image.NEAREST), (450, 20))
    sheet.alpha_composite(icon_bow().resize((64, 64), Image.NEAREST), (450, 110))
    # an angel wearing the outfit, front view, with the wings behind
    sc, ox, base = 5, 345, 195
    d = ImageDraw.Draw(sheet)
    for side in (-1, 1):
        d.polygon([(ox, base - 110), (ox + side * 55, base - 150), (ox + side * 60, base - 120), (ox + side * 35, base - 40),
                   (ox + side * 8, base - 70)], fill=(250, 250, 252, 255), outline=(246, 196, 56, 255))
    skin = (230, 190, 160, 255)
    d.rectangle([ox - 4 * sc, base - 32 * sc, ox + 4 * sc, base - 24 * sc], fill=skin)
    cubes = sorted(ROBE_CUBES + SANDAL_CUBES + HALO_CUBES, key=lambda c: -c[4])
    for bone, o, sz, col, inf in cubes:
        c = WEAR_COLORS[col] + (255,)
        x0, x1 = ox + (o[0] - inf) * sc, ox + (o[0] + sz[0] + inf) * sc
        y0, y1 = base - (o[1] + sz[1] + inf) * sc, base - (o[1] - inf) * sc
        d.rectangle([x0, y0, x1, y1], fill=c, outline=(200, 200, 205, 255) if col == "white" else None)
    sheet.save(path)


if __name__ == "__main__":
    write_bp()
    write_rp()
    out = os.path.join(ROOT, "..", "dist")
    os.makedirs(out, exist_ok=True)
    preview(os.path.join(out, "angel_guard_preview.png"))
    print("Wrote AngelGuard_BP and AngelGuard_RP")
