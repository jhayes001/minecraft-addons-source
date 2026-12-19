"""Builds the Lumpkins resource pack: every villager becomes a Lumpkin, a lumpy, fuzzy, goofy-looking
plush monster. They're still villagers underneath (trading, beds, jobs, breeding, raids all work the
same), only their look and voice change.

A Lumpkin is a round fuzzy lump on two stubby feet with dangly arms, one big googly eye and one little
one looking the other way, a lopsided grin with two big buck teeth, a squishy pink nose, floppy ears
of two different sizes and a tuft of hair on top.

- Fur color comes from the villager's skin (6 colors: grape, teal, tangerine, lime, bubblegum, sky).
- Each job has its own hat so you can still tell who sells what (see HATS). Jobless villagers have none.

Writes into the resource pack: the model, textures, client entity (replaces minecraft:villager_v2's
look), render controller and animations. Also a preview picture if you give a path.

Model units are pixels (16 = one block), feet at y = 0, facing north (-Z).

Usage: python3 make_lumpkins.py <resource_pack_dir> [preview.png]
"""
import json, math, os, random, sys
from PIL import Image, ImageDraw

TEX_W, TEX_H = 128, 64

# Fur colors, picked by the villager's skin id (0-5). (name, fur, dark, light, pattern)
FURS = [
    ("grape", (138, 92, 214), (98, 60, 170), (200, 170, 245), "spots"),
    ("teal", (46, 184, 172), (26, 132, 124), (160, 236, 226), "stripes"),
    ("tangerine", (247, 146, 50), (204, 100, 26), (255, 214, 150), "spots"),
    ("lime", (140, 206, 64), (96, 158, 36), (214, 244, 160), "patches"),
    ("bubblegum", (244, 120, 178), (204, 76, 136), (255, 200, 226), "stripes"),
    ("sky", (84, 152, 236), (50, 104, 196), (186, 220, 255), "patches"),
]

# Villager professions (query.variant on minecraft:villager_v2) and the hat each one wears.
HATS = [
    (0, "jobless", None),
    (1, "farmer", "hat_farmer"),            # straw hat with a red band
    (2, "fisherman", "hat_fisherman"),      # blue bucket hat
    (3, "shepherd", "hat_shepherd"),        # striped woolly hat with a pom-pom
    (4, "fletcher", "hat_fletcher"),        # headband with a big feather
    (5, "librarian", "hat_librarian"),      # round-ish glasses
    (6, "cartographer", "hat_cartographer"),  # explorer helmet
    (7, "cleric", "hat_cleric"),            # tall purple wizard hat with stars
    (8, "armorer", "hat_armorer"),          # iron helmet with a crest
    (9, "weaponsmith", "hat_weaponsmith"),  # red bandana and an eye patch
    (10, "toolsmith", "hat_toolsmith"),     # goggles pushed up on the forehead
    (11, "butcher", "hat_butcher"),         # puffy chef hat
    (12, "leatherworker", "hat_leatherworker"),  # cowboy hat
    (13, "mason", "hat_mason"),             # flat cap
    (14, "nitwit", "hat_nitwit"),           # propeller beanie (the propeller spins)
]

# ---------------- Swatches ----------------
# Fur swatches change color with the skin; accessory swatches are the same on every texture.
FUR_SW = ["fur", "fur_dark", "fur_light", "foot"]
ACC = {
    "eye_white": (250, 250, 246), "pupil": (20, 18, 24), "nose": (255, 140, 170), "ear_in": (255, 176, 196),
    "straw": (238, 206, 112), "red": (214, 52, 52), "blue": (60, 98, 200), "wool_a": (240, 240, 240),
    "wool_b": (64, 170, 92), "green": (64, 140, 60), "feather": (250, 250, 250), "feather_tip": (230, 60, 60),
    "black": (24, 22, 26), "tan": (214, 186, 132), "purple": (122, 58, 186), "gold": (248, 204, 60),
    "iron": (190, 196, 206), "iron_dark": (128, 134, 146), "brass": (196, 146, 60), "lens": (110, 210, 240),
    "chef": (252, 252, 252), "brown": (122, 78, 44), "brown_dark": (86, 54, 30), "grey": (110, 112, 120),
    "prop_r": (232, 60, 60), "prop_y": (250, 210, 50), "prop_b": (60, 120, 230), "prop_g": (70, 180, 80),
}
ACC_SW = list(ACC)
# Big drawn regions (u, v, w, h). 2 texels per model pixel.
BODY_FRONT = (0, 0, 28, 36)
EYE_BIG = (28, 0, 10, 10)
EYE_SMALL = (38, 0, 6, 6)
REGIONS = {"body_front": BODY_FRONT, "eye_big": EYE_BIG, "eye_small": EYE_SMALL}
FUR_ORIGIN = (48, 0)       # 4 fur swatches, 16x16 each, in a row at (48..112, 0)
ACC_ORIGIN = (0, 40)       # accessory swatches, 8x8 each, 16 per row


def sw_uv(name, w=None, h=None):
    if name in REGIONS:
        u, v, rw, rh = REGIONS[name]
        return [u, v], [rw, rh]
    if name in FUR_SW:
        i = FUR_SW.index(name)
        return [FUR_ORIGIN[0] + i * 16, FUR_ORIGIN[1]], [16, 16]
    i = ACC_SW.index(name)
    return [ACC_ORIGIN[0] + (i % 16) * 8, ACC_ORIGIN[1] + (i // 16) * 8], [8, 8]


# ---------------- Model ----------------
BONE_ORDER = ["body", "leg_l", "leg_r", "arm_l", "arm_r", "ear_l", "ear_r", "eye_big", "eye_small", "tuft"] + \
    [h for _, _, h in HATS if h] + ["propeller"]
PARENT = {b: "body" for b in BONE_ORDER if b not in ("body", "leg_l", "leg_r")}
PARENT["propeller"] = "hat_nitwit"
PIVOTS = {
    "body": [0, 5, 0], "leg_l": [-3, 5, 0], "leg_r": [3, 5, 0],
    "arm_l": [-7, 15, 0], "arm_r": [7, 15, 0], "ear_l": [-7, 20, 0], "ear_r": [7, 20, 0],
    "eye_big": [-3.5, 18.5, -6], "eye_small": [3, 18.5, -6], "tuft": [0, 25, 0], "propeller": [0, 30, 0],
}
for _, _, h in HATS:
    if h:
        PIVOTS[h] = [0, 25, 0]
ROT = {}   # bone -> rotation [x, y, z] in degrees (rest pose)
bones = {b: [] for b in BONE_ORDER}


def box(bone, x, y, z, w, h, d, sw, faces=None, rot=None, pivot=None):
    bones[bone].append({"o": (x, y, z), "s": (w, h, d), "c": sw, "faces": faces or {}, "rot": rot, "pivot": pivot})


# Feet and legs: short and stubby, with big flat feet sticking out the front.
for bone, x in (("leg_l", -5.5), ("leg_r", 1.5)):
    box(bone, x + 0.5, 2, -2, 3, 4, 3.5, "fur_dark")
    box(bone, x, 0, -4, 4, 2, 6, "foot")
# The lump: one big fuzzy body that is also the head, rounded off with extra lumps.
box("body", -7, 5, -6, 14, 18, 12, "fur", faces={"north": "body_front", "down": "fur_dark"})
box("body", -6, 23, -5, 12, 2, 10, "fur")                    # rounded top
box("body", -8, 7, -5, 1, 13, 10, "fur")                     # side lumps
box("body", 7, 6, -5, 1, 14, 10, "fur")
box("body", -6, 6, 6, 12, 15, 1, "fur_dark")                 # round back
box("body", -6, 4, -5, 12, 1, 10, "fur_dark")                # bottom
box("body", -1.25, 14.5, -7.5, 2.5, 2.5, 1.5, "nose")        # squishy nose
# Floppy ears, one bigger than the other.
box("ear_l", -9.5, 17, -1, 2.5, 4, 2, "fur_dark", faces={"north": "ear_in"}, rot=[0, 0, 25], pivot=[-7, 20, 0])
box("ear_r", 7, 15.5, -1.5, 3.5, 6, 3, "fur_dark", faces={"north": "ear_in"}, rot=[0, 0, -30], pivot=[7, 20, 0])
# Dangly little arms.
box("arm_l", -10, 8, -1.5, 3, 7, 3, "fur")
box("arm_l", -10.5, 7, -2, 4, 2, 4, "fur_dark")
box("arm_r", 7, 8, -1.5, 3, 7, 3, "fur")
box("arm_r", 6.5, 7, -2, 4, 2, 4, "fur_dark")
# Mismatched googly eyes poking out of the front.
box("eye_big", -6, 16, -7.5, 5, 5, 1.5, "eye_white", faces={"north": "eye_big"})
box("eye_small", 1.5, 17, -7, 3, 3, 1, "eye_white", faces={"north": "eye_small"})
# Uneven eyebrows (cubes, so they always sit over the right eye): one raised and tilted, one flat.
box("body", -6, 21.6, -6.8, 5, 0.8, 0.8, "fur_dark", rot=[0, 0, -12], pivot=[-3.5, 22, -6.4])
box("body", 1.5, 20.6, -6.8, 3, 0.8, 0.8, "fur_dark")
# Tuft of hair on top.
box("tuft", -1, 25, -1, 1, 4, 1, "fur_dark", rot=[0, 0, 20], pivot=[0, 25, 0])
box("tuft", 0, 25, 0, 1, 5, 1, "fur_dark")
box("tuft", 1, 25, -1, 1, 3, 1, "fur_dark", rot=[0, 0, -25], pivot=[1, 25, 0])

# Hats. Each sits on top of the lump (y = 25) and only shows for its job.
box("hat_farmer", -9, 25, -9, 18, 1, 18, "straw")
box("hat_farmer", -5, 26, -5, 10, 4, 10, "straw")
box("hat_farmer", -5.25, 26, -5.25, 10.5, 1.2, 10.5, "red")

box("hat_fisherman", -6.5, 25, -6.5, 13, 4, 13, "blue")
box("hat_fisherman", -8, 24.5, -8, 16, 1, 16, "blue")

box("hat_shepherd", -6.75, 23.5, -5.75, 13.5, 4.5, 11.5, "wool_a")
box("hat_shepherd", -6.9, 23.5, -5.9, 13.8, 1.5, 11.8, "wool_b")
box("hat_shepherd", -1.5, 28, -1.5, 3, 3, 3, "wool_b")

box("hat_fletcher", -7.4, 22, -6.4, 14.8, 1.5, 12.8, "green")
box("hat_fletcher", 4, 23, 5, 1, 9, 1, "feather", faces={"up": "feather_tip"}, rot=[-15, 0, -20], pivot=[4.5, 23, 5.5])
box("hat_fletcher", 3.8, 30, 4.8, 1.4, 2, 1.4, "feather_tip", rot=[-15, 0, -20], pivot=[4.5, 23, 5.5])

# Librarian glasses: thin frames around each eye and a bridge between them.
for (x0, y0, w, h) in ((-6.75, 15.25, 6.5, 6.5), (0.75, 16.25, 4.5, 4.5)):
    box("hat_librarian", x0, y0, -8.25, w, 0.5, 0.5, "brown_dark")
    box("hat_librarian", x0, y0 + h - 0.5, -8.25, w, 0.5, 0.5, "brown_dark")
    box("hat_librarian", x0, y0, -8.25, 0.5, h, 0.5, "brown_dark")
    box("hat_librarian", x0 + w - 0.5, y0, -8.25, 0.5, h, 0.5, "brown_dark")
box("hat_librarian", -0.25, 18.5, -8.25, 1, 0.5, 0.5, "brown_dark")

box("hat_cartographer", -6, 25, -6, 12, 4, 12, "tan")
box("hat_cartographer", -8, 25, -8, 16, 1, 16, "tan")
box("hat_cartographer", -6.1, 25.5, -6.1, 12.2, 1, 12.2, "brown")
box("hat_cartographer", -1, 29, -1, 2, 1, 2, "brown")

box("hat_cleric", -6.5, 25, -6.5, 13, 3, 13, "purple")
box("hat_cleric", -6.6, 25, -6.6, 13.2, 1, 13.2, "gold")
box("hat_cleric", -4.5, 28, -4.5, 9, 3, 9, "purple")
box("hat_cleric", -3, 31, -3, 6, 3, 6, "purple")
box("hat_cleric", -1.5, 34, -1.5, 3, 3, 3, "purple", rot=[0, 0, -15], pivot=[0, 34, 0])
box("hat_cleric", -0.75, 36.5, -0.75, 1.5, 1.5, 1.5, "gold", rot=[0, 0, -15], pivot=[0, 34, 0])

box("hat_armorer", -7.6, 22, -6.6, 15.2, 4, 13.2, "iron")
box("hat_armorer", -6.5, 25.5, -5.5, 13, 1.5, 11, "iron")
box("hat_armorer", -0.75, 25.5, -7, 1.5, 3.5, 13, "iron_dark")

box("hat_weaponsmith", -7.4, 22, -6.4, 14.8, 2, 12.8, "red")
box("hat_weaponsmith", -1, 21, 6.4, 2, 2, 1, "red")
box("hat_weaponsmith", -1.5, 18, 7, 1, 3.5, 0.5, "red", rot=[0, 0, 15], pivot=[-1, 21, 7])
box("hat_weaponsmith", 0.5, 18.5, 7, 1, 3, 0.5, "red", rot=[0, 0, -20], pivot=[1, 21, 7])
box("hat_weaponsmith", 1.25, 16.75, -7.6, 3.5, 3.5, 0.6, "black")       # eye patch over the little eye
box("hat_weaponsmith", 4.6, 18.5, -7.3, 2.8, 0.5, 0.5, "black")

box("hat_toolsmith", -7.4, 22, -6.4, 14.8, 1.5, 12.8, "black")
box("hat_toolsmith", -5.5, 21.5, -7.8, 4, 3, 1.5, "brass", faces={"north": "lens"})
box("hat_toolsmith", 1.5, 21.5, -7.8, 4, 3, 1.5, "brass", faces={"north": "lens"})

box("hat_butcher", -6.5, 25, -6.5, 13, 3, 13, "chef")
box("hat_butcher", -5, 27, -5, 10, 4, 10, "chef")
box("hat_butcher", -6.5, 31, -6.5, 13, 3, 13, "chef")

box("hat_leatherworker", -10, 25, -8, 20, 1, 16, "brown")
box("hat_leatherworker", -10, 26, -8, 2, 1, 16, "brown")       # turned-up sides of the brim
box("hat_leatherworker", 8, 26, -8, 2, 1, 16, "brown")
box("hat_leatherworker", -5, 26, -4.5, 10, 4, 9, "brown")
box("hat_leatherworker", -5.1, 26, -4.6, 10.2, 1, 9.2, "brown_dark")

box("hat_mason", -6.6, 23.5, -5.6, 13.2, 3, 12.2, "grey")
box("hat_mason", -5.5, 23.5, -8.5, 11, 1, 3, "grey")

box("hat_nitwit", -6.4, 23.5, -5.4, 6.4, 4, 5.4, "prop_r")
box("hat_nitwit", 0, 23.5, -5.4, 6.4, 4, 5.4, "prop_y")
box("hat_nitwit", -6.4, 23.5, 0, 6.4, 4, 5.4, "prop_b")
box("hat_nitwit", 0, 23.5, 0, 6.4, 4, 5.4, "prop_g")
box("hat_nitwit", -0.5, 27.5, -0.5, 1, 2.5, 1, "black")
box("propeller", -5.5, 30, -0.75, 11, 0.5, 1.5, "prop_r")
box("propeller", -0.75, 30, -5.5, 1.5, 0.5, 11, "prop_b")

TUFT_SHOWS = (0, 4, 5, 9, 10)   # jobless, fletcher, librarian, weaponsmith, toolsmith

FACES = ("north", "south", "east", "west", "up", "down")


def geo():
    out = [{"name": "root", "pivot": [0, 0, 0]}]
    for name in BONE_ORDER:
        cubes = []
        for c in bones[name]:
            uv = {}
            for f in FACES:
                pos, size = sw_uv(c["faces"].get(f, c["c"]))
                uv[f] = {"uv": pos, "uv_size": size}
            cube = {"origin": list(c["o"]), "size": list(c["s"]), "uv": uv}
            if c["rot"]:
                cube["rotation"] = c["rot"]
                cube["pivot"] = c["pivot"]
            cubes.append(cube)
        out.append({"name": name, "parent": PARENT.get(name, "root"), "pivot": PIVOTS[name], "cubes": cubes})
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.lumpkin", "texture_width": TEX_W, "texture_height": TEX_H,
                "visible_bounds_width": 2, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.25, 0],
            },
            "bones": out,
        }],
    }


# ---------------- Textures ----------------
def fuzz(img, base, rnd, amount=0.16):
    for x in range(img.width):
        for y in range(img.height):
            r = rnd.random()
            k = 1.12 if r < amount else 0.9 if r < amount * 2 else 1.0
            img.putpixel((x, y), tuple(min(255, int(v * k)) for v in base) + (255,))


def fur_swatch(base, dark, pattern, rnd):
    img = Image.new("RGBA", (16, 16))
    fuzz(img, base, rnd)
    d = ImageDraw.Draw(img)
    if pattern == "spots":
        for (x, y, r) in ((3, 4, 2), (11, 3, 1), (9, 10, 2), (2, 12, 1), (14, 13, 1)):
            d.ellipse([x - r, y - r, x + r, y + r], fill=dark + (255,))
    elif pattern == "stripes":
        for y in (2, 7, 12):
            d.rectangle([0, y, 15, y + 1], fill=dark + (255,))
    else:  # patches
        d.rectangle([1, 2, 5, 6], fill=dark + (255,))
        d.rectangle([9, 9, 14, 13], fill=dark + (255,))
    return img


def body_front(fur, dark, light, rnd):
    u, v, w, h = BODY_FRONT
    img = Image.new("RGBA", (w, h))
    fuzz(img, fur, rnd)
    d = ImageDraw.Draw(img)
    # Model y runs 5..23 bottom to top; texel row r = (23 - y) * 2.
    row = lambda y: int(round((23 - y) * 2))
    col = lambda x: int(round((7 - x) * 2))   # north face: texture left is model +x
    # Light belly patch.
    d.ellipse([4, row(12), 23, row(4.5)], fill=light + (255,))
    # Lopsided grin, wider on one side.
    top, bot = row(13.5), row(9.5)
    d.polygon([(col(5.5), top), (col(-6), top + 2), (col(-4), bot), (col(4), bot - 1)], fill=(70, 20, 36, 255))
    d.ellipse([col(-1), bot - 4, col(-4.5), bot], fill=(240, 110, 130, 255))  # tongue
    # Two big buck teeth hanging from the top lip, with a gap.
    for tx in (1.5, -0.75):
        d.rectangle([col(tx), top + 1, col(tx) + 3, top + 5], fill=(252, 250, 236, 255))
        d.line([col(tx), top + 5, col(tx) + 3, top + 5], fill=(200, 196, 180, 255))
    # Freckles under the eyes.
    for (x, y) in ((-5.5, 14.5), (-4.5, 15), (4, 15), (5, 14.5)):
        d.point((col(x), row(y)), fill=dark + (255,))
    return img


def eye(w, pupil_at, pupil_r):
    img = Image.new("RGBA", (w, w), ACC["eye_white"] + (255,))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, w - 1], outline=(214, 214, 206, 255))
    px, py = pupil_at
    d.ellipse([px - pupil_r, py - pupil_r, px + pupil_r - 1, py + pupil_r - 1], fill=ACC["pupil"] + (255,))
    d.point((px - pupil_r + 1, py - pupil_r + 1), fill=(255, 255, 255, 255))
    return img


def texture(skin):
    _, fur, dark, light, pattern = FURS[skin]
    rnd = random.Random(skin * 97 + 5)
    tex = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    tex.paste(body_front(fur, dark, light, rnd), BODY_FRONT[:2])
    tex.paste(eye(10, (3, 6), 3), EYE_BIG[:2])          # big eye looks down and to one side
    tex.paste(eye(6, (4, 2), 2), EYE_SMALL[:2])         # little eye looks up and the other way
    swatches = {
        "fur": fur_swatch(fur, dark, pattern, rnd),
        "fur_dark": None, "fur_light": None, "foot": None,
    }
    for name, base in (("fur_dark", dark), ("fur_light", light), ("foot", tuple(int(c * 0.7) for c in dark))):
        img = Image.new("RGBA", (16, 16))
        fuzz(img, base, rnd)
        swatches[name] = img
    for name, img in swatches.items():
        (pu, pv), _ = sw_uv(name)
        tex.paste(img, (pu, pv))
    for name, color in ACC.items():
        (pu, pv), _ = sw_uv(name)
        img = Image.new("RGBA", (8, 8))
        fuzz(img, color, random.Random(hash(name) & 0xffff), amount=0.08)
        if name == "wool_a":
            ImageDraw.Draw(img).rectangle([0, 3, 7, 4], fill=ACC["wool_b"] + (255,))
        if name == "lens":
            ImageDraw.Draw(img).rectangle([0, 0, 7, 7], outline=ACC["brass"] + (255,))
            img.putpixel((2, 2), (240, 250, 255, 255))
        if name == "ear_in":
            img = Image.new("RGBA", (8, 8), dark + (255,))
            ImageDraw.Draw(img).rectangle([2, 1, 5, 6], fill=color + (255,))
        tex.paste(img, (pu, pv))
    return tex


# ---------------- Client entity, render controller, animations ----------------
def client_entity():
    textures = {name: f"textures/entity/lumpkin/lumpkin_{name}" for name, *_ in FURS}
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "minecraft:villager_v2",
                "materials": {"default": "entity_alphatest"},
                "textures": textures,
                "geometry": {"default": "geometry.lumpkin"},
                "animations": {
                    "walk": "animation.lumpkin.walk",
                    "idle": "animation.lumpkin.idle",
                    "look_at_target": "animation.lumpkin.look_at_target",
                    "blink": "animation.lumpkin.blink",
                    "propeller": "animation.lumpkin.propeller",
                    "celebrate": "animation.lumpkin.celebrate",
                },
                "scripts": {
                    "animate": ["walk", "idle", "look_at_target", "blink", "propeller",
                                {"celebrate": "query.is_celebrating"}],
                },
                "render_controllers": ["controller.render.lumpkin"],
                "spawn_egg": {"base_color": "#8a5cd6", "overlay_color": "#fff6dc"},
            }
        },
    }


def render_controller():
    vis = [{"*": True}]
    for v, _, hat in HATS:
        if hat:
            vis.append({hat: f"query.variant == {v}"})
    vis.append({"propeller": "query.variant == 14"})
    # The tuft of hair pokes out only where there's no hat on top.
    vis.append({"tuft": " || ".join(f"query.variant == {v}" for v in TUFT_SHOWS)})
    return {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.lumpkin": {
                "arrays": {"textures": {"Array.skins": [f"Texture.{name}" for name, *_ in FURS]}},
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": [f"Array.skins[math.mod(math.abs(query.skin_id), {len(FURS)})]"],
                "part_visibility": vis,
            }
        },
    }


def animations():
    swing = "math.cos(query.modified_distance_moved * 38.17) * 45 * query.modified_move_speed"
    waddle = "math.sin(query.modified_distance_moved * 19.1) * 7 * query.modified_move_speed"
    return {
        "format_version": "1.8.0",
        "animations": {
            "animation.lumpkin.walk": {"loop": True, "bones": {
                "leg_l": {"rotation": [swing, 0, 0]},
                "leg_r": {"rotation": [f"-{swing}", 0, 0]},
                "arm_l": {"rotation": [f"-{swing} * 0.8", 0, f"-math.abs({waddle})"]},
                "arm_r": {"rotation": [f"{swing} * 0.8", 0, f"math.abs({waddle})"]},
                "body": {"rotation": [0, 0, waddle],
                         "position": [0, f"math.abs(math.sin(query.modified_distance_moved * 19.1)) * 0.8 * query.modified_move_speed", 0]},
                "ear_l": {"rotation": [0, 0, f"{waddle} * 2"]},
                "ear_r": {"rotation": [0, 0, f"{waddle} * 2"]},
            }},
            "animation.lumpkin.idle": {"loop": True, "bones": {
                # A slow squishy breath, and the arms and ears sway a little.
                "body": {"scale": ["1 + math.sin(query.life_time * 120) * 0.02", "1 - math.sin(query.life_time * 120) * 0.025",
                                   "1 + math.sin(query.life_time * 120) * 0.02"]},
                "arm_l": {"rotation": [0, 0, "math.sin(query.life_time * 90) * 4"]},
                "arm_r": {"rotation": [0, 0, "-math.sin(query.life_time * 90) * 4"]},
                "ear_l": {"rotation": [0, 0, "math.sin(query.life_time * 70 + 30) * 6"]},
                "ear_r": {"rotation": [0, 0, "math.sin(query.life_time * 60) * 6"]},
                "tuft": {"rotation": [0, 0, "math.sin(query.life_time * 150) * 5"]},
            }},
            "animation.lumpkin.look_at_target": {"loop": True, "bones": {
                # The whole lump is the head: it leans and turns a little toward what it's looking at.
                "body": {"rotation": ["math.clamp(query.target_x_rotation, -30, 30) * 0.4",
                                      "math.clamp(query.target_y_rotation, -60, 60) * 0.5", 0]},
            }},
            "animation.lumpkin.blink": {"loop": True, "bones": {
                # Each Lumpkin blinks on its own rhythm; the two eyes blink a moment apart (goofy).
                "eye_big": {"scale": [1, "math.mod(query.life_time + query.skin_id * 0.9, 4.2) < 0.15 ? 0.15 : 1", 1]},
                "eye_small": {"scale": [1, "math.mod(query.life_time + query.skin_id * 0.9 - 0.1, 4.2) < 0.15 ? 0.15 : 1", 1]},
            }},
            "animation.lumpkin.propeller": {"loop": True, "bones": {
                "propeller": {"rotation": [0, "query.life_time * 540", 0]},
            }},
            "animation.lumpkin.celebrate": {"loop": True, "bones": {
                # After a raid is beaten: arms up, wiggle and hop.
                "arm_l": {"rotation": ["-160 + math.sin(query.life_time * 720) * 15", 0, 0]},
                "arm_r": {"rotation": ["-160 - math.sin(query.life_time * 720) * 15", 0, 0]},
                "body": {"position": [0, "math.abs(math.sin(query.life_time * 360)) * 3", 0]},
            }},
        },
    }


def sounds():
    # Same villager sounds, pitched up so Lumpkins sound squeaky and silly.
    ev = {
        "ambient": "mob.villager.idle", "hurt": "mob.villager.hit", "death": "mob.villager.death",
        "haggle": "mob.villager.haggle", "haggle.yes": "mob.villager.yes", "haggle.no": "mob.villager.no",
        "haggle.idle": "mob.villager.idle", "celebrate": "mob.villager.yes",
    }
    return {"individual_event_sounds": {"events": {}},
            "entity_sounds": {"entities": {"villager_v2": {
                "volume": 1.0, "pitch": [1.45, 1.75],
                "events": {k: {"sound": s, "pitch": [1.45, 1.75]} for k, s in ev.items()}}}}}


def write_pack(rp):
    def save_json(rel, obj):
        p = os.path.join(rp, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            json.dump(obj, f, indent=2)
            f.write("\n")

    save_json("models/entity/lumpkin.geo.json", geo())
    for i, (name, *_) in enumerate(FURS):
        p = os.path.join(rp, f"textures/entity/lumpkin/lumpkin_{name}.png")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        texture(i).save(p)
    save_json("entity/villager_v2.entity.json", client_entity())
    save_json("render_controllers/lumpkin.render_controllers.json", render_controller())
    save_json("animations/lumpkin.animation.json", animations())
    save_json("sounds.json", sounds())
    print(f"lumpkin: {sum(len(v) for v in bones.values())} cubes in {len(BONE_ORDER)} bones, {len(FURS)} fur colors")


# ---------------- Preview (a small z-buffered renderer, every texel drawn) ----------------
def face_quads(c, tex):
    """Yields (corners[4] in model space, color) for every texel of every face of cube c."""
    x, y, z = c["o"]
    w, h, d = c["s"]
    # Each face: origin corner, u-axis vector, v-axis vector (v runs downward in the texture).
    spec = {
        "north": ((x + w, y + h, z), (-w, 0, 0), (0, -h, 0)),
        "south": ((x, y + h, z + d), (w, 0, 0), (0, -h, 0)),
        "east": ((x + w, y + h, z + d), (0, 0, -d), (0, -h, 0)),
        "west": ((x, y + h, z), (0, 0, d), (0, -h, 0)),
        "up": ((x + w, y + h, z + d), (-w, 0, 0), (0, 0, -d)),
        "down": ((x + w, y, z), (-w, 0, 0), (0, 0, d)),
    }
    for f, (o, ua, va) in spec.items():
        (pu, pv), (sw_w, sw_h) = sw_uv(c["faces"].get(f, c["c"]))
        # Only as many texels as the face is big (at most the swatch), like the game's stretch.
        nu = max(1, min(sw_w, int(math.ceil(math.dist((0, 0, 0), ua) * (2 if sw_w > 16 else 1)))))
        nv = max(1, min(sw_h, int(math.ceil(math.dist((0, 0, 0), va) * (2 if sw_h > 16 else 1)))))
        for i in range(nu):
            for j in range(nv):
                col = tex.getpixel((pu + int(i * sw_w / nu), pv + int(j * sw_h / nv)))
                if col[3] == 0:
                    continue
                a0, a1, b0, b1 = i / nu, (i + 1) / nu, j / nv, (j + 1) / nv
                pts = [tuple(o[k] + ua[k] * a + va[k] * b for k in range(3)) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
                yield pts, f, col


def rot_pt(p, rot, pivot):
    x, y, z = (p[i] - pivot[i] for i in range(3))
    rx, ry, rz = (math.radians(a) for a in rot)
    # Bedrock applies Z, then Y, then X.
    x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
    x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
    y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
    return (x + pivot[0], y + pivot[1], z + pivot[2])


SHADE = {"up": 1.0, "north": 0.92, "south": 0.7, "west": 0.78, "east": 0.84, "down": 0.55}


def model_quads(skin, hat):
    tex = texture(skin)
    out = []
    for bone in BONE_ORDER:
        if bone.startswith("hat_") and bone != hat or bone == "propeller" and hat != "hat_nitwit":
            continue
        if bone == "tuft" and not any(h == hat and v in TUFT_SHOWS for v, _, h in HATS):
            continue
        for c in bones[bone]:
            for pts, f, col in face_quads(c, tex):
                if c["rot"]:
                    pts = [rot_pt(p, c["rot"], c["pivot"]) for p in pts]
                out.append((pts, tuple(int(v * SHADE[f]) for v in col[:3])))
    return out


def render(quads_list, size, yaw=-30, pitch=12, scale=6.0):
    import numpy as np
    W, H = size
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = (226, 238, 222)
    zb = np.full((H, W), -1e9)
    cy_, sy_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def proj(p, ox):
        x, y, z = p                           # model faces -Z, toward the camera
        x, z = x * cy_ - z * sy_, x * sy_ + z * cy_
        y, z = y * cp - z * sp, y * sp + z * cp
        return (W * ox + x * scale, H - 30 - y * scale, z)

    for quads, ox in quads_list:
        for pts, col in quads:
            P = [proj(p, ox) for p in pts]
            for tri in ((P[0], P[1], P[2]), (P[0], P[2], P[3])):
                xs, ys = [t[0] for t in tri], [t[1] for t in tri]
                x0, x1 = max(0, int(min(xs))), min(W - 1, int(max(xs)) + 1)
                y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1)
                if x0 > x1 or y0 > y1:
                    continue
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
                den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
                if abs(den) < 1e-9:
                    continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
                l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
                l3 = 1 - l1 - l2
                inside = (l1 >= -0.01) & (l2 >= -0.01) & (l3 >= -0.01)
                zz = l1 * az + l2 * bz + l3 * cz
                sub = zb[y0:y1 + 1, x0:x1 + 1]
                m = inside & (zz < 1e8) & (-zz > sub)
                sub[m] = -zz[m]
                img[y0:y1 + 1, x0:x1 + 1][m] = col
    return Image.fromarray(img)


def render_preview(path):
    # Top row: all 6 fur colors (jobless). Next rows: every job's hat.
    rows = []
    rows.append(([(model_quads(i, None), (i + 0.5) / 6) for i in range(6)], [n for n, *_ in FURS]))
    hats = [(v, n, h) for v, n, h in HATS if h]
    for r in range(0, len(hats), 7):
        chunk = hats[r:r + 7]
        rows.append(([(model_quads((k + r) % 6, h), (k + 0.5) / 7) for k, (_, _, h) in enumerate(chunk)], [n for _, n, _ in chunk]))
    W = 1400
    pics = []
    for quads, labels in rows:
        im = render(quads, (W, 300), scale=6.2)
        d = ImageDraw.Draw(im)
        n = len(labels)
        for k, lab in enumerate(labels):
            d.text((W * (k + 0.5) / n - len(lab) * 3, 280), lab, fill=(60, 50, 40))
        pics.append(im)
    sheet = Image.new("RGB", (W, 300 * len(pics)))
    for i, im in enumerate(pics):
        sheet.paste(im, (0, 300 * i))
    sheet.save(path)


def pack_icon():
    im = render([(model_quads(0, "hat_nitwit"), 0.5)], (256, 256), yaw=-25, pitch=8, scale=5.6)
    return im


if __name__ == "__main__":
    rp = sys.argv[1]
    write_pack(rp)
    icon = pack_icon()
    icon.save(os.path.join(rp, "pack_icon.png"))
    bp = rp[:-3] + "_BP" if rp.rstrip("/").endswith("_RP") else None
    if bp and os.path.isdir(bp):
        icon.save(os.path.join(bp, "pack_icon.png"))
    if len(sys.argv) > 2:
        render_preview(sys.argv[2])
