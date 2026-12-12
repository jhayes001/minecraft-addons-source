"""Builds the Toy Box add-on's files (everything except scripts/main.js):

Hand toys (tap to use):  squishies (cat, strawberry, donut, frog), pop-it, fidget spinner, slime putty,
                         puzzle cube, bubble wand, confetti popper
Toys you play with:      hula hoop, jump rope, yo-yo, kite, balloon (floaty), bouncy ball, foam blaster,
                         RC car (with its remote), skateboard (ride it)
Plushies to put down:    teddy bear, bunny, puppy (a black pup like Graham), unicorn, dino
Blocks:                  trampoline
The Toy Box itself:      tap it to pick any toy.

Each model is a few boxes; every box has one colour, and the texture is a grid of colour swatches.

Usage: python3 tools/make_toybox.py addons/ToyBox [icons_preview.png]
"""
import json, math, os, sys, uuid
from PIL import Image, ImageDraw

NS = uuid.UUID("0c3d9a3e-51e2-4f0a-8d0e-6f2b8f4e7a21")
def uid(name): return str(uuid.uuid5(NS, name))
VERSION = [1, 0, 1]

def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)

# ---------------------------------------------------------------- icons (16x16 pixel art)
def C(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)

OUT = C("#2b2233")
def canvas(): return Image.new("RGBA", (16, 16), (0, 0, 0, 0))
def ell(d, box, fill, outline=OUT): d.ellipse(box, fill=fill, outline=outline)
def rect(d, box, fill, outline=None): d.rectangle(box, fill=fill, outline=outline)
def dot(img, x, y, c):
    if 0 <= x < 16 and 0 <= y < 16: img.putpixel((x, y), c)

def eyes(img, y, x1, x2, c=OUT):
    dot(img, x1, y, c); dot(img, x2, y, c)

def squishy_cat(squished=False):
    img = canvas(); d = ImageDraw.Draw(img)
    top = 7 if squished else 4
    ell(d, (1, top, 14, 14), C("#ffb3d1"))
    d.polygon([(3, top + 2), (4, top - 2), (6, top + 1)], fill=C("#ffb3d1"), outline=OUT)
    d.polygon([(9, top + 1), (11, top - 2), (12, top + 2)], fill=C("#ffb3d1"), outline=OUT)
    eyes(img, top + 4, 5, 10); dot(img, 7, top + 5, C("#e0607e")); dot(img, 8, top + 5, C("#e0607e"))
    dot(img, 3, top + 5, C("#ff7aa8")); dot(img, 12, top + 5, C("#ff7aa8"))
    return img

def squishy_strawberry(squished=False):
    img = canvas(); d = ImageDraw.Draw(img)
    top = 7 if squished else 4
    d.polygon([(2, top + 1), (13, top + 1), (12, 10), (8, 15), (3, 10)], fill=C("#ff4d5e"), outline=OUT) if not squished else \
        ell(d, (1, top, 14, 15), C("#ff4d5e"))
    rect(d, (5, top - 2, 10, top), C("#46c35a"))
    for (x, y) in ((5, top + 3), (9, top + 3), (7, top + 5), (4, top + 6), (10, top + 6)):
        dot(img, x, y, C("#ffe680"))
    eyes(img, top + 3, 6, 9)
    return img

def squishy_donut(squished=False):
    img = canvas(); d = ImageDraw.Draw(img)
    box = (1, 6, 14, 14) if squished else (1, 2, 14, 14)
    ell(d, box, C("#d9a066"))
    ell(d, (box[0] + 1, box[1], box[2] - 1, box[3] - 3), C("#ff8fc8"), None)
    cx, cy = 7, (box[1] + box[3]) // 2
    ell(d, (cx - 2, cy - 2, cx + 3, cy + 1 if squished else cy + 2), (0, 0, 0, 0))
    for i, (x, y) in enumerate(((3, box[1] + 2), (11, box[1] + 3), (5, box[3] - 5), (10, box[3] - 5), (8, box[1] + 1))):
        dot(img, x, y, [C("#7ad3ff"), C("#fff27a"), C("#9cff7a"), C("#ffffff"), C("#c58cff")][i])
    return img

def squishy_frog(squished=False):
    img = canvas(); d = ImageDraw.Draw(img)
    top = 8 if squished else 5
    ell(d, (1, top, 14, 14), C("#7ddc5a"))
    ell(d, (2, top - 3, 6, top + 1), C("#7ddc5a")); ell(d, (9, top - 3, 13, top + 1), C("#7ddc5a"))
    dot(img, 4, top - 1, OUT); dot(img, 11, top - 1, OUT)
    d.line([(5, top + 4), (10, top + 4)], fill=C("#2f7a2a"))
    return img

def pop_it(popped=0):
    img = canvas(); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 1, 15, 14), 3, fill=C("#ffffff"), outline=OUT)
    cols = ["#ff5a5a", "#ffa94d", "#ffe14d", "#6fdc6f", "#5ab4ff", "#b37bff"]
    n = 0
    for r in range(3):
        for c in range(3):
            x, y = 2 + c * 4, 3 + r * 4
            col = C(cols[(r * 3 + c) % 6])
            ell(d, (x, y, x + 3, y + 3), col, None)
            if n < popped * 2:
                dot(img, x + 1, y + 1, (0, 0, 0, 90)); dot(img, x + 2, y + 2, (0, 0, 0, 90)); dot(img, x + 2, y + 1, (0, 0, 0, 90))
            else:
                dot(img, x + 1, y + 1, (255, 255, 255, 200))
            n += 1
    return img

def spinner(angle=0):
    img = canvas(); d = ImageDraw.Draw(img)
    cx, cy = 7.5, 7.5
    for k in range(3):
        a = math.radians(angle + k * 120 - 90)
        x, y = cx + math.cos(a) * 4.5, cy + math.sin(a) * 4.5
        ell(d, (x - 3, y - 3, x + 3, y + 3), C("#3ec6ff"))
        ell(d, (x - 1, y - 1, x + 1, y + 1), C("#c8f0ff"), None)
    ell(d, (cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5), C("#ff5ac8"))
    return img

def putty(stretched=False):
    img = canvas(); d = ImageDraw.Draw(img)
    if stretched:
        ell(d, (0, 4, 6, 11), C("#7cf06a")); ell(d, (9, 4, 15, 11), C("#7cf06a"))
        rect(d, (5, 6, 10, 9), C("#7cf06a"))
        d.line([(5, 6), (10, 6)], fill=OUT); d.line([(5, 9), (10, 9)], fill=OUT)
    else:
        ell(d, (2, 4, 13, 13), C("#7cf06a"))
        dot(img, 5, 6, C("#d5ffcc")); dot(img, 6, 6, C("#d5ffcc"))
    rect(d, (4, 13, 11, 15), C("#ffffff"), OUT) if not stretched else None
    return img

def cube(step=0):
    img = canvas(); d = ImageDraw.Draw(img)
    rect(d, (1, 1, 14, 14), OUT)
    cols = ["#ff3b3b", "#ffffff", "#3b7bff", "#ffd23b", "#3bd25a", "#ff8a1e"]
    solved = step == 3
    for r in range(3):
        for c in range(3):
            k = 0 if solved else (r * 7 + c * 3 + step * 5) % 6
            rect(d, (2 + c * 4, 2 + r * 4, 4 + c * 4, 4 + r * 4), C(cols[k]))
    return img

def bubble_wand():
    img = canvas(); d = ImageDraw.Draw(img)
    d.line([(2, 14), (8, 8)], fill=C("#ff5ac8"), width=2)
    ell(d, (7, 2, 14, 9), (0, 0, 0, 0), C("#ff5ac8"))
    ell(d, (1, 1, 4, 4), (200, 240, 255, 120), C("#9be7ff")); ell(d, (11, 11, 14, 14), (200, 240, 255, 120), C("#9be7ff"))
    return img

def confetti_popper():
    img = canvas(); d = ImageDraw.Draw(img)
    d.polygon([(2, 14), (7, 6), (10, 9)], fill=C("#ffd23b"), outline=OUT)
    d.line([(4, 12), (8, 8)], fill=C("#ff5a5a"))
    for (x, y, c) in ((10, 2, "#ff5a5a"), (13, 5, "#5ab4ff"), (8, 1, "#6fdc6f"), (14, 1, "#ff5ac8"), (12, 8, "#ffe14d"), (11, 4, "#b37bff")):
        dot(img, x, y, C(c)); dot(img, x + 1, y, C(c))
    return img

def hula_hoop():
    img = canvas(); d = ImageDraw.Draw(img)
    for i, c in enumerate(["#ff5ac8", "#ffe14d", "#5ab4ff", "#6fdc6f"]):
        d.arc((1, 3, 14, 12), i * 90, i * 90 + 90, fill=C(c), width=2)
    return img

def jump_rope():
    img = canvas(); d = ImageDraw.Draw(img)
    d.arc((2, 0, 13, 15), 200, 340, fill=C("#ff5a5a"), width=1)
    d.arc((2, 0, 13, 15), 0, 180, fill=C("#ff5a5a"), width=1)
    rect(d, (1, 6, 3, 11), C("#5ab4ff"), OUT); rect(d, (12, 6, 14, 11), C("#5ab4ff"), OUT)
    return img

def yoyo():
    img = canvas(); d = ImageDraw.Draw(img)
    d.line([(8, 0), (8, 6)], fill=C("#ffffff"))
    ell(d, (3, 5, 13, 15), C("#ff3b3b")); d.line([(4, 10), (12, 10)], fill=C("#ffd23b"))
    return img

def bouncy_ball():
    img = canvas(); d = ImageDraw.Draw(img)
    ell(d, (2, 2, 13, 13), C("#ff4fa3"))
    d.arc((2, 5, 13, 10), 0, 360, fill=C("#ffe14d"))
    dot(img, 5, 4, C("#ffffff")); dot(img, 6, 4, C("#ffffff"))
    return img

def rc_remote():
    img = canvas(); d = ImageDraw.Draw(img)
    rect(d, (3, 5, 12, 14), C("#3b3b48"), OUT)
    d.line([(10, 5), (13, 0)], fill=C("#aaaaaa"))
    dot(img, 13, 0, C("#ff3b3b"))
    ell(d, (4, 7, 7, 10), C("#ff3b3b"), None); ell(d, (8, 9, 11, 12), C("#3ec6ff"), None)
    return img

def skateboard():
    img = canvas(); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 6, 15, 9), 2, fill=C("#ff8a1e"), outline=OUT)
    d.line([(3, 7), (12, 7)], fill=C("#ffe14d"))
    for x in (3, 11):
        ell(d, (x - 1, 10, x + 1, 12), C("#2b2233"), None)
    return img

def balloon():
    img = canvas(); d = ImageDraw.Draw(img)
    ell(d, (3, 0, 12, 10), C("#ff3b4f"))
    dot(img, 5, 2, C("#ffb3bd")); dot(img, 5, 3, C("#ffb3bd"))
    d.polygon([(7, 10), (8, 10), (7, 11)], fill=C("#ff3b4f"))
    d.line([(7, 11), (8, 13), (7, 15)], fill=C("#ffffff"))
    return img

def kite():
    img = canvas(); d = ImageDraw.Draw(img)
    d.polygon([(8, 0), (14, 6), (8, 12), (2, 6)], fill=C("#3ec6ff"), outline=OUT)
    d.polygon([(8, 0), (14, 6), (8, 6)], fill=C("#ffe14d"))
    d.polygon([(2, 6), (8, 12), (8, 6)], fill=C("#ff5a5a"))
    for (x, y, c) in ((8, 13, "#ff5ac8"), (9, 14, "#6fdc6f"), (8, 15, "#ffe14d")):
        dot(img, x, y, C(c))
    return img

def foam_blaster():
    img = canvas(); d = ImageDraw.Draw(img)
    rect(d, (1, 4, 14, 8), C("#ff8a1e"), OUT)
    rect(d, (3, 8, 6, 13), C("#3e7bff"), OUT)
    rect(d, (12, 5, 15, 7), C("#3e7bff"))
    rect(d, (8, 2, 11, 4), C("#ffe14d"), OUT)
    return img

def toy_box():
    img = canvas(); d = ImageDraw.Draw(img)
    rect(d, (1, 5, 14, 14), C("#ff5ac8"), OUT)
    for i, c in enumerate(["#ff5a5a", "#ffa94d", "#ffe14d", "#6fdc6f", "#5ab4ff", "#b37bff"]):
        d.line([(2 + i * 2, 7), (2 + i * 2, 13)], fill=C(c), width=2)
    rect(d, (0, 2, 15, 5), C("#ffe14d"), OUT)
    dot(img, 7, 4, C("#ffffff")); dot(img, 8, 4, C("#ffffff"))
    return img

def plush_icon(kind):
    img = canvas(); d = ImageDraw.Draw(img)
    body = {"teddy": "#b07a4a", "bunny": "#f4f0f4", "puppy": "#2a2a30", "unicorn": "#ffffff", "dino": "#6fdc6f"}[kind]
    ell(d, (3, 7, 12, 15), C(body))
    ell(d, (3, 1, 12, 10), C(body))
    if kind == "teddy":
        ell(d, (2, 0, 5, 3), C(body)); ell(d, (10, 0, 13, 3), C(body)); ell(d, (6, 5, 9, 8), C("#e6c49a"), None)
    elif kind == "bunny":
        rect(d, (4, 0, 5, 3), C(body), OUT); rect(d, (10, 0, 11, 3), C(body), OUT); dot(img, 7, 6, C("#ff9ab8"))
    elif kind == "puppy":
        d.polygon([(3, 2), (2, 6), (5, 4)], fill=C("#1a1a20")); d.polygon([(12, 2), (13, 6), (10, 4)], fill=C("#1a1a20"))
        ell(d, (6, 6, 9, 9), C("#55555e"), None); rect(d, (5, 10, 10, 10), C("#ff5a5a"))
    elif kind == "unicorn":
        d.polygon([(7, 1), (8, -3), (9, 1)], fill=C("#ffd23b"))
        for i, c in enumerate(["#ff5ac8", "#b37bff", "#5ab4ff"]):
            dot(img, 12, 2 + i * 2, C(c)); dot(img, 12, 3 + i * 2, C(c))
    elif kind == "dino":
        for x in (5, 8, 11):
            dot(img, x, 1, C("#ffa94d"))
    eyes(img, 5, 6, 9, C("#ffffff") if kind == "puppy" else OUT)
    return img

def trampoline_textures():
    top = Image.new("RGBA", (16, 16), C("#20202a"))
    d = ImageDraw.Draw(top)
    d.rectangle((0, 0, 15, 15), outline=C("#3e7bff"))
    d.rectangle((1, 1, 14, 14), outline=C("#ffe14d"))
    for i in range(2, 14, 3):
        top.putpixel((i, 1), C("#ff5a5a")); top.putpixel((1, i), C("#ff5a5a"))
    side = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(side)
    d.rectangle((0, 0, 15, 3), fill=C("#3e7bff"))
    for x in (1, 14):
        d.rectangle((x - 1, 4, x, 15), fill=C("#b0b0c0"))
    for x in range(3, 13, 3):
        d.line([(x, 4), (x + 1, 7)], fill=C("#d0d0d8"))
    return top, side

ICONS = {
    "squishy_cat": (squishy_cat, "Squishy Cat"), "squishy_strawberry": (squishy_strawberry, "Squishy Strawberry"),
    "squishy_donut": (squishy_donut, "Squishy Donut"), "squishy_frog": (squishy_frog, "Squishy Frog"),
    "pop_it": (lambda: pop_it(0), "Pop-It"), "fidget_spinner": (lambda: spinner(0), "Fidget Spinner"),
    "slime_putty": (putty, "Slime Putty"), "cube_puzzle": (lambda: cube(0), "Puzzle Cube"), "bubble_wand": (bubble_wand, "Bubble Wand"),
    "confetti_popper": (confetti_popper, "Confetti Popper"), "hula_hoop": (hula_hoop, "Hula Hoop"), "jump_rope": (jump_rope, "Jump Rope"),
    "yoyo": (yoyo, "Yo-Yo"), "kite": (kite, "Kite"), "balloon": (balloon, "Balloon"), "bouncy_ball": (bouncy_ball, "Bouncy Ball"),
    "foam_blaster": (foam_blaster, "Foam Blaster"), "rc_remote": (rc_remote, "RC Car"), "skateboard": (skateboard, "Skateboard"),
    "plush_teddy": (lambda: plush_icon("teddy"), "Teddy Bear"), "plush_bunny": (lambda: plush_icon("bunny"), "Bunny Plush"),
    "plush_puppy": (lambda: plush_icon("puppy"), "Puppy Plush"), "plush_unicorn": (lambda: plush_icon("unicorn"), "Unicorn Plush"),
    "plush_dino": (lambda: plush_icon("dino"), "Dino Plush"), "toy_box": (toy_box, "Toy Box"),
}
# hidden in-between looks (not in the creative menu): squished squishies, popped pop-its, spinning spinner...
VARIANTS = {
    "squishy_cat_squished": lambda: squishy_cat(True), "squishy_strawberry_squished": lambda: squishy_strawberry(True),
    "squishy_donut_squished": lambda: squishy_donut(True), "squishy_frog_squished": lambda: squishy_frog(True),
    "pop_it_1": lambda: pop_it(1), "pop_it_2": lambda: pop_it(2), "pop_it_3": lambda: pop_it(3), "pop_it_4": lambda: pop_it(4),
    "fidget_spinner_spin": lambda: spinner(60), "slime_putty_stretched": lambda: putty(True),
    "cube_puzzle_1": lambda: cube(1), "cube_puzzle_2": lambda: cube(2), "cube_puzzle_solved": lambda: cube(3),
}

# ---------------------------------------------------------------- models
class Model:
    """Boxes in pixels (16 = a block), each one colour. Bones: [(name, parent, pivot)]."""
    def __init__(self, ident):
        self.ident, self.bones, self.order, self.colors = ident, {}, [], []
    def bone(self, name, parent=None, pivot=(0, 0, 0)):
        self.bones[name] = {"parent": parent, "pivot": list(pivot), "cubes": []}
        self.order.append(name)
    def box(self, bone, o, s, color, rot=None, pivot=None):
        if color not in self.colors:
            self.colors.append(color)
        c = {"o": o, "s": s, "c": color}
        if rot:
            c["rot"], c["pivot"] = rot, pivot
        self.bones[bone]["cubes"].append(c)
    def texture(self):
        n = len(self.colors)
        img = Image.new("RGBA", (4 * max(n, 1), 4), (0, 0, 0, 0))
        for i, col in enumerate(self.colors):
            for x in range(4):
                for y in range(4):
                    img.putpixel((i * 4 + x, y), C(col))
        return img
    def json(self):
        n = len(self.colors)
        out = []
        for name in self.order:
            b = self.bones[name]
            cubes = []
            for c in b["cubes"]:
                i = self.colors.index(c["c"])
                uv = {f: {"uv": [i * 4 + 1, 1], "uv_size": [2, 2]} for f in ("north", "south", "east", "west", "up", "down")}
                cu = {"origin": list(c["o"]), "size": list(c["s"]), "uv": uv}
                if "rot" in c:
                    cu["rotation"], cu["pivot"] = list(c["rot"]), list(c["pivot"])
                cubes.append(cu)
            e = {"name": name, "pivot": b["pivot"], "cubes": cubes}
            if b["parent"]:
                e["parent"] = b["parent"]
            out.append(e)
        return {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.toy_{self.ident}", "texture_width": 4 * max(n, 1), "texture_height": 4,
                            "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1, 0]},
            "bones": out}]}

def hoop_model():
    m = Model("hoop"); m.bone("ring", None, (0, 0, 0))
    cols = ["#ff5ac8", "#ffe14d", "#5ab4ff", "#6fdc6f"]
    R = 10
    for k in range(16):
        a = k * 22.5
        x, z = math.cos(math.radians(a)) * R, math.sin(math.radians(a)) * R
        m.box("ring", (x - 2, -0.5, z - 0.5), (4, 1, 1), cols[k % 4], (0, -a + 90, 0), (x, 0, z))
    return m

def rope_model():
    m = Model("rope"); m.bone("rope", None, (0, 18, 0))
    m.box("rope", (-9, 18, -0.5), (1, 1, 1), "#5ab4ff"); m.box("rope", (8, 18, -0.5), (1, 1, 1), "#5ab4ff")
    m.box("rope", (-9.5, -10, -0.25), (0.5, 28, 0.5), "#ff5a5a")
    m.box("rope", (9, -10, -0.25), (0.5, 28, 0.5), "#ff5a5a")
    m.box("rope", (-9.5, -10.5, -0.25), (19, 0.5, 0.5), "#ff5a5a")
    return m

def yoyo_model():
    m = Model("yoyo"); m.bone("string", None, (0, 16, 0)); m.bone("yoyo", None, (0, 0, 0))
    m.box("string", (-0.25, 0, -0.25), (0.5, 16, 0.5), "#ffffff")
    m.box("yoyo", (-1.5, -2, -2), (1.4, 4, 4), "#ff3b3b"); m.box("yoyo", (0.1, -2, -2), (1.4, 4, 4), "#ff3b3b")
    m.box("yoyo", (-0.1, -0.5, -0.5), (0.2, 1, 1), "#ffd23b")
    return m

def kite_model():
    m = Model("kite"); m.bone("kite", None, (0, 0, 0))
    for (y, w, col) in ((14, 2, "#3ec6ff"), (12, 6, "#3ec6ff"), (10, 10, "#ffe14d"), (8, 14, "#ffe14d"), (6, 10, "#ff5a5a"),
                        (4, 6, "#ff5a5a"), (2, 2, "#3ec6ff")):
        m.box("kite", (-w / 2, y, 0), (w, 2, 0.5), col)
    for k, col in enumerate(("#ff5ac8", "#6fdc6f", "#ffe14d", "#b37bff")):
        m.box("kite", (-1 + (k % 2) * 1.5, 0 - k * 3, 0.1), (1.5, 1.5, 0.3), col)
    m.box("kite", (-0.15, -40, 0.2), (0.3, 40, 0.3), "#ffffff", (-35, 0, 0), (0, 0, 0))
    return m

def balloon_model():
    m = Model("balloon"); m.bone("balloon", None, (0, 0, 0))
    for (y, w) in ((26, 4), (24, 8), (22, 10), (20, 10), (18, 10), (16, 8), (14, 4)):
        m.box("balloon", (-w / 2, y, -w / 2), (w, 2, w), "#ff3b4f")
    m.box("balloon", (-1, 13, -1), (2, 1, 2), "#d02a3c")
    m.box("balloon", (-0.15, -16, -0.15), (0.3, 29, 0.3), "#ffffff")
    m.box("balloon", (-2.5, 23, -5.05), (1.5, 2, 0.2), "#ffb3bd")
    return m

def ball_model():
    m = Model("ball"); m.bone("ball", None, (0, 3, 0))
    m.box("ball", (-3, 0, -3), (6, 6, 6), "#ff4fa3")
    m.box("ball", (-3.1, 2.5, -3.1), (6.2, 1, 6.2), "#ffe14d")
    m.box("ball", (-2, 0.5, -3.3), (1, 1, 0.3), "#ffffff")
    return m

def dart_model():
    m = Model("dart"); m.bone("dart", None, (0, 0, 0))
    m.box("dart", (-1, -1, -3), (2, 2, 5), "#3e7bff")
    m.box("dart", (-1.2, -1.2, -4), (2.4, 2.4, 1.2), "#ff8a1e")
    return m

def rc_car_model():
    m = Model("rc_car"); m.bone("body", None, (0, 0, 0)); m.bone("wheels", None, (0, 2, 0))
    m.box("body", (-4, 2, -6), (8, 3, 12), "#ff3b3b")
    m.box("body", (-3, 5, -2), (6, 3, 5), "#9be7ff")
    m.box("body", (-3.5, 5, 3), (7, 1, 3), "#ff3b3b")
    m.box("body", (-4.5, 6, 5), (9, 1, 2), "#2b2233")
    m.box("body", (-3, 3, -6.3), (2, 1, 0.3), "#fff6a0"); m.box("body", (1, 3, -6.3), (2, 1, 0.3), "#fff6a0")
    m.box("body", (2.5, 5, 4), (0.4, 5, 0.4), "#aaaaaa")
    for x in (-5, 4):
        for z in (-5, 2):
            m.box("wheels", (x, 0, z), (1, 3, 3), "#2b2233")
    return m

def skateboard_model():
    m = Model("skateboard"); m.bone("board", None, (0, 0, 0))
    m.box("board", (-4, 2, -11), (8, 1, 22), "#ff8a1e")
    m.box("board", (-4, 2.5, -13), (8, 1, 2), "#ff8a1e", (20, 0, 0), (0, 3, -11))
    m.box("board", (-4, 2.5, 11), (8, 1, 2), "#ff8a1e", (-20, 0, 0), (0, 3, 11))
    m.box("board", (-1, 3, -8), (2, 0.2, 16), "#ffe14d")
    for z in (-8, 6):
        m.box("board", (-3, 1, z), (6, 1, 2), "#aaaaaa")
        for x in (-4, 2):
            m.box("board", (x, 0, z), (2, 2, 2), "#6fdc6f")
    return m

def plush_model(kind):
    body = {"teddy": "#b07a4a", "bunny": "#f4f0f4", "puppy": "#2a2a30", "unicorn": "#ffffff", "dino": "#6fdc6f"}[kind]
    dark = {"teddy": "#8a5a32", "bunny": "#ffb3c8", "puppy": "#15151a", "unicorn": "#ffd6f0", "dino": "#3fae4a"}[kind]
    m = Model(f"plush_{kind}"); m.bone("plush", None, (0, 0, 0)); m.bone("head", "plush", (0, 7, 0))
    m.box("plush", (-3, 0, -2.5), (6, 6, 5), body)
    m.box("plush", (-2, 1, -2.7), (4, 4, 0.3), dark)
    m.box("plush", (-3.5, 0, -4), (2, 2, 3), body); m.box("plush", (1.5, 0, -4), (2, 2, 3), body)   # legs sticking out
    m.box("plush", (-5, 3, -1), (2, 2, 2), body); m.box("plush", (3, 3, -1), (2, 2, 2), body)        # arms
    m.box("head", (-3.5, 6, -3), (7, 6, 6), body)
    m.box("head", (-2.5, 9, -3.2), (1, 1, 0.3), "#ffffff" if kind == "puppy" else "#2b2233")
    m.box("head", (1.5, 9, -3.2), (1, 1, 0.3), "#ffffff" if kind == "puppy" else "#2b2233")
    m.box("head", (-1, 7, -3.6), (2, 1.5, 1), dark)
    if kind == "teddy":
        m.box("head", (-4, 11, -1), (2, 2, 1.5), body); m.box("head", (2, 11, -1), (2, 2, 1.5), body)
    elif kind == "bunny":
        m.box("head", (-2.5, 12, -0.5), (1.5, 6, 1), body); m.box("head", (1, 12, -0.5), (1.5, 6, 1), body)
        m.box("plush", (-1, 1, 2.5), (2, 2, 1), "#ffffff")
    elif kind == "puppy":
        m.box("head", (-4.5, 8, -1), (1, 3, 2), dark); m.box("head", (3.5, 8, -1), (1, 3, 2), dark)
        m.box("plush", (-3.1, 5, -2.6), (6.2, 1, 5.2), "#ff3b3b")                   # a red collar
        m.box("plush", (-0.5, 3, 2.5), (1, 1, 3), body)
    elif kind == "unicorn":
        m.box("head", (-0.5, 12, -2.5), (1, 4, 1), "#ffd23b")
        for k, col in enumerate(("#ff5ac8", "#b37bff", "#5ab4ff")):
            m.box("head", (-1, 11 - k * 2, 3), (2, 2, 1.2), col)
    elif kind == "dino":
        for k in range(3):
            m.box("head", (-0.5, 12 - k * 0.5, -1 + k * 1.8), (1, 1.5, 1.5), "#ffa94d")
        m.box("plush", (-1, 0.5, 2.5), (2, 2, 4), body)
    return m

MODELS = {"hoop": hoop_model, "rope": rope_model, "yoyo": yoyo_model, "kite": kite_model, "balloon": balloon_model,
          "ball": ball_model, "dart": dart_model, "rc_car": rc_car_model, "skateboard": skateboard_model,
          **{f"plush_{k}": (lambda k=k: plush_model(k)) for k in ("teddy", "bunny", "puppy", "unicorn", "dino")}}

ANIMS = {
    "hoop": {"ring": {"rotation": ["math.sin(query.life_time * 900) * 10", "query.life_time * -900", "math.cos(query.life_time * 900) * 10"]}},
    "rope": {"rope": {"rotation": ["query.life_time * -560", 0, 0]}},
    "yoyo": {"yoyo": {"position": [0, "-math.abs(math.sin(query.life_time * 200)) * 14", 0],
                      "rotation": ["query.life_time * 1400", 0, 0]},
             "string": {"scale": [1, "math.max(0.05, math.abs(math.sin(query.life_time * 200)) * 0.9 + 0.05)", 1]}},
    "kite": {"kite": {"rotation": [0, 0, "math.sin(query.life_time * 80) * 14"], "position": [0, "math.sin(query.life_time * 50) * 4", 0]}},
    "balloon": {"balloon": {"rotation": ["math.sin(query.life_time * 70) * 6", 0, "math.cos(query.life_time * 55) * 6"],
                            "position": [0, "math.sin(query.life_time * 90) * 1", 0]}},
    "ball": {"ball": {"rotation": ["query.life_time * 400", 0, 0]}},
    "rc_car": {"wheels": {"position": [0, "math.sin(query.life_time * 2000) * 0.15", 0]}},
}

FOLLOWERS = ("hoop", "rope", "yoyo", "kite", "balloon")

def bp_entity(key):
    ident = f"toy:{key}"
    comps = {
        "minecraft:type_family": {"family": ["toy", "toy_fx" if key in FOLLOWERS else "toy_thing", "inanimate"]},
        "minecraft:health": {"value": 10, "max": 10},
        "minecraft:damage_sensor": {"triggers": {"cause": "all", "deals_damage": False}},
        "minecraft:fire_immune": {},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
        "minecraft:knockback_resistance": {"value": 1},
    }
    if key in FOLLOWERS:
        comps.update({"minecraft:physics": {"has_gravity": False, "has_collision": False},
                      "minecraft:collision_box": {"width": 0.1, "height": 0.1},
                      "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False}})
    elif key == "dart":
        comps = {"minecraft:type_family": {"family": ["toy", "toy_dart", "inanimate"]},
                 "minecraft:collision_box": {"width": 0.25, "height": 0.25},
                 "minecraft:projectile": {"on_hit": {"impact_damage": {"damage": 0, "knockback": False, "destroy_on_hit": False},
                                                     "stick_in_ground": {"shake_time": 0.2}},
                                          "power": 1.6, "gravity": 0.03, "uncertainty_base": 1, "uncertainty_multiplier": 0,
                                          "anchor": 1, "offset": [0, -0.1, 0], "should_bounce": False, "hit_sound": "random.pop"},
                 "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False}}
    else:
        size = {"ball": (0.4, 0.4), "rc_car": (0.6, 0.5), "skateboard": (0.9, 0.3)}.get(key, (0.5, 0.75))
        comps.update({"minecraft:physics": {}, "minecraft:collision_box": {"width": size[0], "height": size[1]},
                      "minecraft:pushable": {"is_pushable": key != "rc_car", "is_pushable_by_piston": True},
                      "minecraft:persistent": {}, "minecraft:nameable": {"always_show": False, "allow_name_tag_renaming": True}})
        if key == "skateboard":
            comps.update({
                "minecraft:rideable": {"seat_count": 1, "family_types": ["player"], "interact_text": "action.interact.ride.boat",
                                       "pull_in_entities": False, "crouching_skip_interact": True, "seats": {"position": [0, 0.25, 0]}},
                "minecraft:input_ground_controlled": {}, "minecraft:movement": {"value": 0.42}, "minecraft:movement.basic": {},
                "minecraft:jump.static": {}, "minecraft:navigation.walk": {},
                "minecraft:variable_max_auto_step": {"base_value": 1.0625, "controlled_value": 1.0625, "jump_prevented_value": 0.5625}})
        if key == "ball":
            comps["minecraft:friction_modifier"] = {"value": 0.4}
    return {"format_version": "1.20.0", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True}, "components": comps}}

def rp_entity(key):
    desc = {"identifier": f"toy:{key}", "materials": {"default": "entity_alphatest"},
            "textures": {"default": f"textures/entity/toy_{key}"}, "geometry": {"default": f"geometry.toy_{key}"},
            "render_controllers": ["controller.render.default"]}
    if key in ANIMS:
        desc["animations"] = {"play": f"animation.toy.{key}"}
        desc["scripts"] = {"animate": ["play"]}
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": desc}}

# ---------------------------------------------------------------- particles
def particle(ident, texture, size, life, color_mode, speed_up, count):
    curve = {}
    tint = {"color": {"interpolant": "variable.particle_random_1", "gradient": {
        "0.0": "#FFFF5A5A", "0.25": "#FFFFE14D", "0.5": "#FF6FDC6F", "0.75": "#FF5AB4FF", "1.0": "#FFFF5AC8"}}}
    comps = {
        "minecraft:emitter_rate_instant": {"num_particles": count},
        "minecraft:emitter_lifetime_once": {"active_time": 0.1},
        "minecraft:emitter_shape_sphere": {"radius": 0.4, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": life},
        "minecraft:particle_initial_speed": speed_up,
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.6 if "bubble" in ident else -3.0, 0], "linear_drag_coefficient": 1.2},
        "minecraft:particle_appearance_billboard": {"size": [size, size], "facing_camera_mode": "rotate_xyz",
                                                    "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]}},
    }
    if color_mode == "rainbow":
        comps["minecraft:particle_appearance_tinting"] = tint
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": ident, "basic_render_parameters": {"material": "particles_alpha", "texture": texture}},
        "components": comps}}

def bubble_tex():
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((1, 1, 14, 14), fill=(200, 235, 255, 70), outline=(230, 250, 255, 220))
    d.point([(4, 4), (5, 4), (4, 5)], fill=(255, 255, 255, 255))
    return img

def confetti_tex():
    return Image.new("RGBA", (16, 16), (255, 255, 255, 255))

# ---------------------------------------------------------------- items
USE = {"squishy_cat", "squishy_strawberry", "squishy_donut", "squishy_frog", "pop_it", "fidget_spinner", "slime_putty", "cube_puzzle",
       "bubble_wand", "confetti_popper", "hula_hoop", "jump_rope", "yoyo", "kite", "balloon", "bouncy_ball", "foam_blaster",
       "rc_remote", "skateboard", "toy_box", "plush_teddy", "plush_bunny", "plush_puppy", "plush_unicorn", "plush_dino"}

def item_json(key, name, hidden=False):
    comps = {"minecraft:icon": {"textures": {"default": f"toy_{key}"}}, "minecraft:display_name": {"value": name},
             "minecraft:max_stack_size": 1 if not key.startswith("plush") else 4}
    if key in ("bouncy_ball",):
        comps["minecraft:max_stack_size"] = 16
    if key in ("kite", "balloon", "foam_blaster", "rc_remote"):
        comps["minecraft:hand_equipped"] = True
    return {"format_version": "1.21.50", "minecraft:item": {
        "description": {"identifier": f"toy:{key}", "menu_category": {"category": "none" if hidden else "equipment"}},
        "components": comps}}

def write(base):
    bp, rp = base + "_BP", base + "_RP"
    save_json(os.path.join(bp, "manifest.json"), {
        "format_version": 2,
        "header": {"name": "Toy Box", "description": "Squishies, pop-its, fidget spinners, hula hoops, jump ropes, yo-yos, kites, balloons, "
                   "bouncy balls, a foam blaster, an RC car, a skateboard, plushies and trampolines. Tap the Toy Box to pick any toy!",
                   "uuid": uid("bp"), "version": VERSION, "min_engine_version": [1, 21, 50]},
        "modules": [{"type": "data", "uuid": uid("bp-data"), "version": VERSION},
                    {"type": "script", "language": "javascript", "uuid": uid("bp-script"), "version": VERSION, "entry": "scripts/main.js"}],
        "dependencies": [{"uuid": uid("rp"), "version": VERSION},
                         {"module_name": "@minecraft/server", "version": "1.19.0"},
                         {"module_name": "@minecraft/server-ui", "version": "1.3.0"}]})
    save_json(os.path.join(rp, "manifest.json"), {
        "format_version": 2,
        "header": {"name": "Toy Box Resources", "description": "Toy models and pictures.", "uuid": uid("rp"), "version": VERSION,
                   "min_engine_version": [1, 21, 50]},
        "modules": [{"type": "resources", "uuid": uid("rp-res"), "version": VERSION}]})
    # items and icons
    tex = {}
    os.makedirs(os.path.join(rp, "textures", "items"), exist_ok=True)
    lang = []
    for key, (fn, name) in ICONS.items():
        fn().save(os.path.join(rp, "textures", "items", f"toy_{key}.png"))
        tex[f"toy_{key}"] = {"textures": f"textures/items/toy_{key}"}
        save_json(os.path.join(bp, "items", f"{key}.json"), item_json(key, name))
        lang.append(f"item.toy:{key}.name={name}")
    for key, fn in VARIANTS.items():
        fn().save(os.path.join(rp, "textures", "items", f"toy_{key}.png"))
        tex[f"toy_{key}"] = {"textures": f"textures/items/toy_{key}"}
        base_name = ICONS[next(k for k in ICONS if key.startswith(k))][1]
        save_json(os.path.join(bp, "items", f"{key}.json"), item_json(key, base_name, hidden=True))
    save_json(os.path.join(rp, "textures", "item_texture.json"), {"resource_pack_name": "toy_box", "texture_name": "atlas.items",
                                                                  "texture_data": tex})
    # trampoline block
    top, side = trampoline_textures()
    os.makedirs(os.path.join(rp, "textures", "blocks"), exist_ok=True)
    top.save(os.path.join(rp, "textures", "blocks", "toy_trampoline_top.png"))
    side.save(os.path.join(rp, "textures", "blocks", "toy_trampoline_side.png"))
    save_json(os.path.join(rp, "textures", "terrain_texture.json"), {
        "resource_pack_name": "toy_box", "texture_name": "atlas.terrain", "padding": 8, "num_mip_levels": 4,
        "texture_data": {"toy_trampoline_top": {"textures": "textures/blocks/toy_trampoline_top"},
                         "toy_trampoline_side": {"textures": "textures/blocks/toy_trampoline_side"}}})
    save_json(os.path.join(bp, "blocks", "trampoline.json"), {"format_version": "1.21.40", "minecraft:block": {
        "description": {"identifier": "toy:trampoline", "menu_category": {"category": "items"}},
        "components": {
            "minecraft:display_name": "Trampoline",
            "minecraft:material_instances": {"*": {"texture": "toy_trampoline_side", "render_method": "alpha_test"},
                                             "up": {"texture": "toy_trampoline_top", "render_method": "alpha_test"},
                                             "down": {"texture": "toy_trampoline_top", "render_method": "alpha_test"}},
            "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.3},
            "minecraft:light_dampening": 0,
            "minecraft:map_color": "#3e7bff"}}})
    save_json(os.path.join(rp, "blocks.json"), {"format_version": [1, 1, 0], "toy:trampoline": {"sound": "wool"}})
    save_json(os.path.join(bp, "recipes", "trampoline.json"), {"format_version": "1.20.10", "minecraft:recipe_shaped": {
        "description": {"identifier": "toy:trampoline"}, "tags": ["crafting_table"], "pattern": ["SSS", "I I"],
        "key": {"S": "minecraft:slime_ball", "I": "minecraft:iron_ingot"}, "unlock": [{"item": "minecraft:slime_ball"}],
        "result": {"item": "toy:trampoline", "count": 2}}})
    save_json(os.path.join(bp, "recipes", "toy_box.json"), {"format_version": "1.20.10", "minecraft:recipe_shaped": {
        "description": {"identifier": "toy:toy_box"}, "tags": ["crafting_table"], "pattern": ["PPP", "PDP", "PPP"],
        "key": {"P": {"tag": "minecraft:planks"}, "D": "minecraft:pink_dye"}, "unlock": [{"item": "minecraft:pink_dye"}],
        "result": {"item": "toy:toy_box", "count": 1}}})
    lang.append("tile.toy:trampoline.name=Trampoline")
    # entities
    anim_file = {"format_version": "1.8.0", "animations": {}}
    for key, fn in MODELS.items():
        m = fn()
        save_json(os.path.join(rp, "models", "entity", f"toy_{key}.geo.json"), m.json())
        os.makedirs(os.path.join(rp, "textures", "entity"), exist_ok=True)
        m.texture().save(os.path.join(rp, "textures", "entity", f"toy_{key}.png"))
        save_json(os.path.join(bp, "entities", f"{key}.json"), bp_entity(key))
        save_json(os.path.join(rp, "entity", f"toy_{key}.entity.json"), rp_entity(key))
        if key in ANIMS:
            anim_file["animations"][f"animation.toy.{key}"] = {"loop": True, "bones": ANIMS[key]}
        lang.append(f"entity.toy:{key}.name={ICONS.get(key, (None, key.replace('_', ' ').title()))[1]}")
    save_json(os.path.join(rp, "animations", "toys.animation.json"), anim_file)
    # particles
    os.makedirs(os.path.join(rp, "textures", "particle"), exist_ok=True)
    bubble_tex().save(os.path.join(rp, "textures", "particle", "toy_bubble.png"))
    confetti_tex().save(os.path.join(rp, "textures", "particle", "toy_confetti.png"))
    save_json(os.path.join(rp, "particles", "bubbles.json"),
              particle("toy:bubbles", "textures/particle/toy_bubble", 0.25, "math.random(2.0, 3.5)", None, "math.random(0.3, 1.0)", 6))
    save_json(os.path.join(rp, "particles", "confetti.json"),
              particle("toy:confetti", "textures/particle/toy_confetti", 0.08, "math.random(1.0, 2.0)", "rainbow", "math.random(3, 7)", 40))
    os.makedirs(os.path.join(rp, "texts"), exist_ok=True)
    with open(os.path.join(rp, "texts", "en_US.lang"), "w") as f:
        f.write("\n".join(lang) + "\n")
    save_json(os.path.join(rp, "texts", "languages.json"), ["en_US"])
    # pack icon: the toy box
    ic = toy_box().resize((64, 64), Image.NEAREST)
    for p in (bp, rp):
        ic.save(os.path.join(p, "pack_icon.png"))

def preview(path):
    keys = list(ICONS) + list(VARIANTS)
    cols = 8
    out = Image.new("RGBA", (cols * 40, ((len(keys) + cols - 1) // cols) * 40), (175, 215, 250, 255))
    for i, k in enumerate(keys):
        img = (ICONS[k][0] if k in ICONS else VARIANTS[k])().resize((32, 32), Image.NEAREST)
        out.paste(img, ((i % cols) * 40 + 4, (i // cols) * 40 + 4), img)
    out.save(path)

if __name__ == "__main__":
    write(sys.argv[1])
    if len(sys.argv) > 2:
        preview(sys.argv[2])
