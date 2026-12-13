"""Builds the Metropolis People add-on (addons/MetroPeople_BP, addons/MetroPeople_RP): the people of Metropolis.

One entity, metro:person, with about 50 outfits (police, firefighters, doctors, nurses, pilots, flight attendants,
chefs, shopkeepers, mail carriers, teachers, the mayor, bankers, a guard, librarians, office workers, subway
conductors, kids, shoppers, tourists, lifeguards, sports players, mechanics, a bellhop, grandparents...).
Outfits are painted here (128 x 64 textures: the usual player-skin layout on the left, extra parts on the right:
long hair, skirt, chef's hat, cap peak, helmet brim, mail bag). The script (scripts/main.js, written by hand) puts
people at their spots round the city; their spots (scripts/people_data.js) are written by make_metropolis_world.py.
This file writes scripts/roles.js (which outfits each role has).
Usage: python3 tools/make_metro_people.py [addons/MetroPeople] [preview.png]
"""
import json, os, sys, uuid
from PIL import Image, ImageDraw

NS = uuid.UUID("1f0c3a52-7d2e-4f7b-a9a1-6c2d6e0b7a43")
def uid(name): return str(uuid.uuid5(NS, name))
VERSION = [1, 0, 0]
TEX_W, TEX_H = 128, 64

def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)

# ---------------------------------------------------------------- painting helpers
def box_faces(u, v, w, h, d):
    return {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d), "right": (u, v + d, d, h), "front": (u + d, v + d, w, h),
            "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}

def fill_face(img, f, c):
    x, y, w, h = f
    ImageDraw.Draw(img).rectangle([x, y, x + w - 1, y + h - 1], fill=c)

def paint(img, u, v, w, h, d, c):
    fs = box_faces(u, v, w, h, d)
    for f in fs.values():
        fill_face(img, f, c)
    return fs

def px(img, x, y, c):
    if 0 <= x < TEX_W and 0 <= y < TEX_H:
        img.putpixel((x, y), c)

def rows(img, f, r0, r1, c, cols=None):
    """Colour rows r0..r1 (inclusive) of a face, optionally only some columns."""
    x, y, w, h = f
    for b in range(max(0, r0), min(h - 1, r1) + 1):
        for a in range(w):
            if cols is None or a in cols:
                px(img, x + a, y + b, c)

def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)

A = 255
TONES = [(241, 200, 165, A), (224, 172, 125, A), (176, 120, 80, A), (120, 80, 55, A)]
HAIR = {"black": (40, 30, 28, A), "brown": (105, 65, 35, A), "blond": (225, 190, 95, A), "red": (175, 75, 35, A),
        "gray": (185, 185, 190, A), "dark": (60, 40, 30, A)}
EYES = {"blue": (50, 120, 220, A), "brown": (90, 55, 30, A), "green": (40, 150, 80, A)}
WHITE, BLACK, GOLD, GRAY = (245, 245, 245, A), (30, 30, 34, A), (225, 185, 50, A), (130, 130, 135, A)
MOUTH = (160, 70, 70, A)
def C(r, g, b): return (r, g, b, A)

# standard skin boxes (u, v, w, h, d)
HEAD, HAT = (0, 0, 8, 8, 8), (32, 0, 8, 8, 8)
BODY = (16, 16, 8, 12, 4)
R_ARM, L_ARM = (40, 16, 4, 12, 4), (32, 48, 4, 12, 4)
R_LEG, L_LEG = (0, 16, 4, 12, 4), (16, 48, 4, 12, 4)
# extra parts (right half of the texture)
HAIR_LONG = (64, 0, 8, 10, 1)
SKIRT = (64, 16, 9, 5, 5)
CHEF_HAT = (64, 32, 7, 6, 7)
CAP_PEAK = (96, 32, 8, 1, 3)
BRIM = (64, 48, 11, 1, 11)
BAG = (110, 48, 6, 7, 2)

def person_skin(s):
    """Paint an outfit from a spec dict."""
    img = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    tone = TONES[s.get("tone", 0)]
    hair = HAIR[s.get("hair", "brown")]
    style = s.get("style", "short")
    top = s.get("top", C(60, 120, 200))
    top2 = s.get("top2", WHITE)
    pants = s.get("pants", C(50, 70, 130))
    shoes = s.get("shoes", BLACK)
    sleeves = s.get("sleeves", "long")
    kind = s.get("kind", "shirt")
    # head
    hf = paint(img, *HEAD, tone)
    rows(img, hf["up"], 0, 7, hair if style != "bald" else tone)
    if style != "bald":
        back = 8 if style in ("long", "pigtails", "bun", "curly") else 5
        rows(img, hf["back"], 0, back - 1, hair)
        side = 7 if style in ("long", "pigtails", "curly") else 2
        rows(img, hf["right"], 0, side, hair, cols=range(0, 8) if side <= 2 else range(3, 8))
        rows(img, hf["left"], 0, side, hair, cols=range(0, 8) if side <= 2 else range(0, 5))
        rows(img, hf["right"], 0, 1, hair); rows(img, hf["left"], 0, 1, hair)
        fx, fy, _, _ = hf["front"]
        fringe = [2, 1, 1, 2, 1, 2, 1, 2] if style in ("short", "bun") else [2, 2, 1, 1, 1, 1, 2, 2]
        if style == "curly":
            fringe = [3, 2, 2, 1, 2, 2, 2, 3]
        for a in range(8):
            for b in range(fringe[a]):
                px(img, fx + a, fy + b, hair)
        if style in ("long", "pigtails", "curly"):
            for b in range(2, 7):
                px(img, fx, fy + b, hair); px(img, fx + 7, fy + b, hair)
    fx, fy, _, _ = hf["front"]
    eye = EYES[s.get("eyes", "brown")]
    for x in (1, 5):
        px(img, fx + x, fy + 4, WHITE); px(img, fx + x + 1, fy + 4, eye)
    px(img, fx + 3, fy + 6, MOUTH); px(img, fx + 4, fy + 6, MOUTH)
    px(img, fx + 2, fy + 6, shade(tone, 0.85)); px(img, fx + 5, fy + 6, shade(tone, 0.85))
    if s.get("glasses"):
        for x in (1, 2, 5, 6):
            px(img, fx + x, fy + 3, BLACK)
        for x in (0, 3, 4, 7):
            px(img, fx + x, fy + 4, BLACK)
    if s.get("beard"):
        rows(img, hf["front"], 6, 7, hair, cols=[1, 2, 5, 6])
        rows(img, hf["front"], 7, 7, hair)
    # hat layer (inflated head)
    hat = s.get("hat")
    tf = box_faces(*HAT)
    if style == "bun":
        bx, by, _, _ = tf["back"]
        for a in (3, 4):
            for b in (1, 2):
                px(img, bx + a, by + b, hair)
        ux, uy, _, _ = tf["up"]
        for a in (3, 4):
            for b in (5, 6):
                px(img, ux + a, uy + b, hair)
    if style == "pigtails":
        for name in ("right", "left"):
            x, y, w, h = tf[name]
            for b in range(4, 8):
                px(img, x + (1 if name == "right" else w - 2), y + b, hair)
    hat_c = s.get("hat_color", top)
    if hat in ("cap", "helmet", "hardhat", "beret", "chef", "nurse"):
        depth = {"cap": 2, "helmet": 3, "hardhat": 3, "beret": 1, "chef": 1, "nurse": 1}[hat]
        hc = {"chef": WHITE, "nurse": WHITE, "hardhat": C(240, 200, 40)}.get(hat, hat_c)
        fill_face(img, tf["up"], hc)
        for name in ("front", "back", "left", "right"):
            rows(img, tf[name], 0, depth - 1, hc)
        if hat == "cap" and s.get("hat_band"):
            rows(img, tf["front"], depth - 1, depth - 1, s["hat_band"])
            rows(img, tf["left"], depth - 1, depth - 1, s["hat_band"]); rows(img, tf["right"], depth - 1, depth - 1, s["hat_band"])
            rows(img, tf["back"], depth - 1, depth - 1, s["hat_band"])
        if hat == "cap" and s.get("hat_badge"):
            x, y, _, _ = tf["front"]
            px(img, x + 3, y, s["hat_badge"]); px(img, x + 4, y, s["hat_badge"])
        if hat == "helmet":
            x, y, _, _ = tf["front"]
            for (a, b) in ((3, 0), (4, 0), (3, 1), (4, 1)):
                px(img, x + a, y + b, GOLD)
        if hat == "nurse":
            x, y, _, _ = tf["front"]
            px(img, x + 3, y, C(220, 30, 40)); px(img, x + 4, y, C(220, 30, 40))
    # body
    bf = paint(img, *BODY, top)
    fx, fy, fw, fh = bf["front"]
    if kind == "coat":                  # open coat: inner shirt down the middle
        rows(img, bf["front"], 0, 11, top2, cols=[3, 4])
        rows(img, bf["front"], 0, 1, top2, cols=[2, 5])
    elif kind == "suit":                # jacket, shirt, tie
        rows(img, bf["front"], 0, 5, WHITE, cols=[3, 4])
        rows(img, bf["front"], 0, 1, WHITE, cols=[2, 5])
        rows(img, bf["front"], 1, 6, s.get("tie", C(200, 30, 40)), cols=[3, 4] if s.get("wide_tie") else [4])
    elif kind == "shirt_tie":
        rows(img, bf["front"], 0, 7, s.get("tie", C(40, 70, 160)), cols=[4])
    elif kind == "apron":
        ap = s.get("apron", C(60, 140, 60))
        rows(img, bf["front"], 3, 11, ap, cols=range(1, 7))
        for b in range(0, 3):
            px(img, fx + 1, fy + b, ap); px(img, fx + 6, fy + b, ap)
        if s.get("apron_stripes"):
            for a in range(1, 7, 2):
                rows(img, bf["front"], 3, 11, s["apron_stripes"], cols=[a])
    elif kind == "vest":                # reflective stripes
        for name in ("front", "back", "left", "right"):
            rows(img, bf[name], 6, 6, s.get("stripe", C(230, 230, 80)))
            rows(img, bf[name], 9, 9, s.get("stripe", C(230, 230, 80)))
    elif kind == "stripes":
        for name in ("front", "back", "left", "right"):
            for b in range(0, 12, 3):
                rows(img, bf[name], b, b, top2)
    elif kind == "jersey":
        num = s.get("number", 7)
        for b in range(3, 8):
            px(img, fx + 4, fy + b, top2)
        if num >= 10:
            for b in range(3, 8):
                px(img, fx + 2, fy + b, top2)
        rows(img, bf["back"], 2, 8, top2, cols=[3, 4])
    elif kind == "dress":
        rows(img, bf["front"], 8, 8, top2)
        for name in ("back", "left", "right"):
            rows(img, bf[name], 8, 8, top2)
    elif kind == "hoodie":
        px(img, fx + 2, fy + 1, WHITE); px(img, fx + 5, fy + 1, WHITE); px(img, fx + 2, fy + 2, WHITE); px(img, fx + 5, fy + 2, WHITE)
        rows(img, bf["front"], 7, 9, shade(top, 0.85), cols=range(2, 6))
    elif kind == "hawaii":
        for name in ("front", "back", "left", "right"):
            x, y, w, h = bf[name]
            for a in range(w):
                for b in range(h):
                    if (a * 5 + b * 3) % 7 == 0:
                        px(img, x + a, y + b, top2)
    elif kind == "cardigan":
        rows(img, bf["front"], 0, 11, top2, cols=[3, 4])
        for b in range(2, 11, 3):
            px(img, fx + 2, fy + b, WHITE)
    elif kind == "scrubs":
        rows(img, bf["front"], 0, 1, shade(top, 0.8), cols=[3, 4])
    if s.get("badge"):
        px(img, fx + 5, fy + 2, GOLD); px(img, fx + 6, fy + 2, GOLD); px(img, fx + 5, fy + 3, GOLD)
    if s.get("cross"):
        rows(img, bf["front"], 3, 3, C(220, 30, 40), cols=[5, 6, 7]); px(img, fx + 6, fy + 2, C(220, 30, 40)); px(img, fx + 6, fy + 4, C(220, 30, 40))
    if s.get("stethoscope"):
        for (a, b) in ((2, 0), (2, 1), (2, 2), (5, 0), (5, 1), (5, 2), (3, 3), (4, 3), (4, 4)):
            px(img, fx + a, fy + b, GRAY)
    if s.get("buttons"):
        for b in range(1, 11, 3):
            px(img, fx + 2, fy + b, s["buttons"]); px(img, fx + 5, fy + b, s["buttons"])
    if s.get("sash"):
        for k in range(8):
            px(img, fx + k, fy + k + 1, s["sash"]); px(img, fx + k, fy + k + 2, s["sash"])
    if s.get("scarf"):
        rows(img, bf["front"], 0, 1, s["scarf"], cols=range(1, 7)); px(img, fx + 5, fy + 2, s["scarf"]); px(img, fx + 5, fy + 3, s["scarf"])
    if s.get("whistle"):
        for b in range(0, 4):
            px(img, fx + 3 + (b > 1), fy + b, BLACK)
        px(img, fx + 4, fy + 4, C(240, 200, 40))
    if s.get("camera"):
        for a in (3, 4, 5):
            for b in (4, 5):
                px(img, fx + a, fy + b, BLACK)
        px(img, fx + 4, fy + 4, C(120, 160, 220))
        for k in range(4):
            px(img, fx + 1 + k // 2, fy + k, BLACK)
    if s.get("belt"):
        for name in ("front", "back", "left", "right"):
            rows(img, bf[name], 11, 11, s["belt"])
    # arms
    for arm in (R_ARM, L_ARM):
        af = paint(img, *arm, tone)
        n = {"long": 10, "short": 4, "none": 0}[sleeves]
        for name in ("front", "back", "left", "right"):
            rows(img, af[name], 0, n - 1, s.get("sleeve_color", top))
            if s.get("cuffs") and n >= 10:
                rows(img, af[name], 8, 8, s["cuffs"])
            if kind == "vest" and n:
                rows(img, af[name], 6, 6, s.get("stripe", C(230, 230, 80)))
        if n:
            fill_face(img, af["up"], s.get("sleeve_color", top))
        if s.get("gloves"):
            for name in ("front", "back", "left", "right"):
                rows(img, af[name], 10, 11, s["gloves"])
            fill_face(img, af["down"], s["gloves"])
    # legs
    for leg in (R_LEG, L_LEG):
        lf = paint(img, *leg, tone)
        top_rows = 0 if s.get("skirt") and s.get("bare_legs", True) else (5 if s.get("shorts") else 10)
        for name in ("front", "back", "left", "right"):
            if top_rows:
                rows(img, lf[name], 0, top_rows - 1, pants)
            if s.get("checks"):
                x, y, w, h = lf[name]
                for a in range(w):
                    for b in range(top_rows):
                        if (a + b) % 2:
                            px(img, x + a, y + b, WHITE)
            if s.get("socks"):
                rows(img, lf[name], 8, 9, s["socks"])
            if s.get("leg_stripe"):
                rows(img, lf[name], 7, 7, s["leg_stripe"])
            rows(img, lf[name], 10, 11, shoes)
        fill_face(img, lf["up"], pants if top_rows else tone)
        fill_face(img, lf["down"], shoes)
    # extra parts
    if style in ("long", "pigtails", "curly"):
        lf = paint(img, *HAIR_LONG, hair)
        x, y, w, h = lf["back"]
        for a in range(w):
            for b in range(h):
                if (a * 3 + b) % 7 == 0:
                    px(img, x + a, y + b, shade(hair, 1.15))
    if s.get("skirt"):
        paint(img, *SKIRT, s.get("skirt_color", pants))
        sf = box_faces(*SKIRT)
        for name in ("front", "back", "left", "right"):
            rows(img, sf[name], 4, 4, shade(s.get("skirt_color", pants), 0.8))
    if hat == "chef":
        cf = paint(img, *CHEF_HAT, WHITE)
        for name in ("front", "back", "left", "right"):
            rows(img, cf[name], 0, 0, C(230, 230, 230))
    if hat == "cap":
        paint(img, *CAP_PEAK, s.get("peak", shade(hat_c, 0.7)))
    if hat in ("helmet", "hardhat"):
        paint(img, *BRIM, hat_c if hat == "helmet" else C(240, 200, 40))
    if s.get("bag"):
        paint(img, *BAG, s["bag"])
    return img

# ---------------------------------------------------------------- the outfits
NAVY, POLICE = C(28, 38, 88), C(35, 50, 110)
RED, DARKRED = C(200, 35, 40), C(140, 20, 30)
TAN, YELLOW_STRIPE = C(185, 145, 70), C(240, 225, 70)
LIGHTBLUE, SKY = C(140, 200, 235), C(120, 170, 220)
GREEN, DKGREEN = C(70, 150, 70), C(40, 100, 50)
PURPLE, PINK = C(140, 80, 190), C(240, 130, 180)
GRAYSUIT, CHARCOAL = C(110, 110, 120), C(50, 50, 58)
KHAKI, DENIM = C(190, 170, 120), C(55, 80, 140)
ORANGE = C(240, 130, 30)

def out(role, **spec):
    return (role, spec)

OUTFITS = [
    out("police", tone=1, hair="black", top=POLICE, pants=NAVY, badge=True, hat="cap", hat_color=NAVY, hat_badge=GOLD, belt=BLACK),
    out("police", tone=3, hair="black", style="bun", top=POLICE, pants=NAVY, badge=True, hat="cap", hat_color=NAVY, hat_badge=GOLD, belt=BLACK, eyes="brown"),
    out("firefighter", tone=0, hair="brown", top=TAN, pants=TAN, kind="vest", stripe=YELLOW_STRIPE, hat="helmet", hat_color=RED, leg_stripe=YELLOW_STRIPE, gloves=BLACK),
    out("firefighter", tone=2, hair="black", top=TAN, pants=TAN, kind="vest", stripe=YELLOW_STRIPE, hat="helmet", hat_color=RED, leg_stripe=YELLOW_STRIPE, gloves=BLACK),
    out("doctor", tone=2, hair="black", top=WHITE, top2=SKY, kind="coat", pants=GRAYSUIT, stethoscope=True, glasses=True),
    out("doctor", tone=0, hair="blond", style="long", top=WHITE, top2=PINK, kind="coat", pants=GRAYSUIT, stethoscope=True, eyes="blue"),
    out("nurse", tone=1, hair="brown", style="bun", top=LIGHTBLUE, pants=LIGHTBLUE, kind="scrubs", sleeves="short", shoes=WHITE, hat="nurse", cross=True),
    out("nurse", tone=3, hair="black", top=C(120, 200, 170), pants=C(120, 200, 170), kind="scrubs", sleeves="short", shoes=WHITE, cross=True),
    out("pilot", tone=0, hair="gray", top=NAVY, kind="suit", tie=BLACK, pants=NAVY, cuffs=GOLD, hat="cap", hat_color=NAVY, hat_band=GOLD, hat_badge=GOLD, eyes="blue"),
    out("pilot", tone=2, hair="black", style="bun", top=NAVY, kind="suit", tie=BLACK, pants=NAVY, cuffs=GOLD, hat="cap", hat_color=NAVY, hat_band=GOLD, hat_badge=GOLD),
    out("flight_attendant", tone=1, hair="red", style="bun", top=RED, kind="suit", tie=WHITE, scarf=C(250, 220, 60), skirt=True, skirt_color=RED, shoes=DARKRED, eyes="green"),
    out("flight_attendant", tone=3, hair="black", top=RED, kind="suit", tie=C(250, 220, 60), pants=NAVY),
    out("chef", tone=0, hair="brown", top=WHITE, kind="coat", top2=WHITE, buttons=BLACK, pants=BLACK, checks=True, hat="chef"),
    out("chef", tone=2, hair="black", top=WHITE, kind="coat", top2=WHITE, buttons=BLACK, pants=BLACK, checks=True, hat="chef", beard=True),
    out("shop_green", tone=1, hair="brown", style="long", top=C(240, 240, 200), kind="apron", apron=GREEN, pants=DENIM, eyes="green"),
    out("shop_green", tone=0, hair="red", top=C(90, 140, 210), kind="apron", apron=DKGREEN, pants=KHAKI, sleeves="short"),
    out("shop_red", tone=0, hair="blond", style="pigtails", top=WHITE, kind="apron", apron=PINK, apron_stripes=WHITE, skirt=True, skirt_color=PINK, eyes="blue"),
    out("shop_red", tone=3, hair="black", top=WHITE, kind="apron", apron=RED, apron_stripes=WHITE, pants=BLACK, sleeves="short", hat="cap", hat_color=RED),
    out("mail", tone=2, hair="black", top=C(150, 190, 230), pants=NAVY, shorts=True, sleeves="short", bag=C(120, 80, 40), hat="cap", hat_color=NAVY, socks=WHITE),
    out("mail", tone=0, hair="blond", style="bun", top=C(150, 190, 230), pants=NAVY, sleeves="short", bag=C(120, 80, 40), hat="cap", hat_color=NAVY),
    out("teacher", tone=1, hair="brown", style="long", top=PURPLE, kind="cardigan", top2=WHITE, skirt=True, skirt_color=C(60, 60, 110), glasses=True),
    out("teacher", tone=3, hair="dark", top=C(240, 240, 230), kind="shirt_tie", tie=C(200, 60, 40), pants=KHAKI, sleeves="long"),
    out("mayor", tone=2, hair="gray", style="bun", top=CHARCOAL, kind="suit", tie=RED, skirt=True, skirt_color=CHARCOAL, sash=GOLD),
    out("mayor", tone=0, hair="gray", top=CHARCOAL, kind="suit", tie=RED, pants=CHARCOAL, sash=GOLD, beard=True, eyes="blue"),
    out("banker", tone=0, hair="brown", top=GRAYSUIT, kind="suit", tie=C(40, 70, 160), pants=GRAYSUIT),
    out("banker", tone=3, hair="black", style="bun", top=GRAYSUIT, kind="suit", tie=GOLD, skirt=True, skirt_color=GRAYSUIT),
    out("guard", tone=2, hair="black", top=BLACK, pants=BLACK, badge=True, hat="cap", hat_color=BLACK, hat_badge=GOLD, belt=GRAY),
    out("librarian", tone=0, hair="gray", style="bun", top=DKGREEN, kind="cardigan", top2=WHITE, skirt=True, skirt_color=C(110, 80, 50), glasses=True),
    out("librarian", tone=2, hair="dark", top=C(150, 110, 70), kind="cardigan", top2=C(240, 230, 210), pants=C(80, 60, 50), glasses=True, beard=True),
    out("office", tone=1, hair="brown", top=C(240, 240, 245), kind="shirt_tie", tie=C(40, 70, 160), pants=GRAYSUIT),
    out("office", tone=3, hair="black", style="long", top=PINK, kind="suit", tie=WHITE, skirt=True, skirt_color=C(70, 70, 80)),
    out("office", tone=0, hair="blond", top=C(150, 190, 235), kind="shirt_tie", tie=RED, pants=CHARCOAL, eyes="blue"),
    out("office", tone=2, hair="black", style="curly", top=CHARCOAL, kind="suit", tie=PURPLE, pants=CHARCOAL),
    out("conductor", tone=1, hair="black", top=NAVY, kind="vest", stripe=RED, pants=NAVY, hat="cap", hat_color=NAVY, hat_band=RED),
    out("conductor", tone=3, hair="black", style="bun", top=NAVY, kind="vest", stripe=C(60, 110, 220), pants=NAVY, hat="cap", hat_color=NAVY, hat_band=C(60, 110, 220)),
    out("kid", tone=0, hair="brown", top=ORANGE, pants=DENIM, shorts=True, sleeves="short", shoes=C(60, 120, 230), kid=True),
    out("kid", tone=2, hair="black", top=C(80, 200, 120), kind="stripes", top2=WHITE, pants=KHAKI, shorts=True, sleeves="short", shoes=RED, kid=True),
    out("kid", tone=1, hair="blond", style="pigtails", top=C(250, 220, 60), kind="dress", top2=WHITE, skirt=True, skirt_color=C(250, 220, 60), sleeves="short", shoes=PINK, kid=True, eyes="blue"),
    out("kid", tone=3, hair="black", style="long", top=PURPLE, kind="dress", top2=PINK, skirt=True, skirt_color=PURPLE, sleeves="short", shoes=WHITE, kid=True),
    out("kid", tone=0, hair="red", style="curly", top=C(80, 180, 230), kind="hoodie", pants=C(240, 130, 180), shoes=WHITE, kid=True, eyes="green"),
    out("casual", tone=0, hair="brown", top=C(60, 160, 90), kind="hoodie", pants=DENIM, shoes=WHITE),
    out("casual", tone=2, hair="dark", style="long", top=PINK, pants=DENIM, sleeves="short", shoes=WHITE),
    out("casual", tone=1, hair="black", top=C(230, 230, 230), kind="stripes", top2=NAVY, pants=KHAKI, sleeves="short"),
    out("casual", tone=3, hair="black", style="curly", top=C(250, 210, 60), pants=DENIM, sleeves="short", shoes=C(240, 120, 40)),
    out("casual", tone=0, hair="blond", style="long", top=C(120, 200, 230), kind="dress", top2=WHITE, skirt=True, skirt_color=C(120, 200, 230), sleeves="short", eyes="blue"),
    out("lifeguard", tone=1, hair="blond", top=RED, sleeves="none", pants=RED, shorts=True, whistle=True, shoes=tuple(TONES[1])),
    out("sports", tone=0, hair="brown", top=C(40, 90, 220), kind="jersey", top2=WHITE, number=7, pants=WHITE, shorts=True, sleeves="short", socks=C(40, 90, 220)),
    out("sports", tone=3, hair="black", top=C(40, 90, 220), kind="jersey", top2=WHITE, number=10, pants=WHITE, shorts=True, sleeves="short", socks=C(40, 90, 220)),
    out("sports", tone=2, hair="black", style="bun", top=RED, kind="jersey", top2=WHITE, number=3, pants=WHITE, shorts=True, sleeves="short", socks=RED),
    out("sports", tone=1, hair="red", top=RED, kind="jersey", top2=WHITE, number=12, pants=WHITE, shorts=True, sleeves="short", socks=RED),
    out("bellhop", tone=2, hair="black", top=RED, kind="coat", top2=RED, buttons=GOLD, pants=BLACK, hat="cap", hat_color=RED, hat_band=GOLD, peak=RED),
    out("mechanic", tone=0, hair="brown", top=ORANGE, kind="vest", stripe=C(230, 230, 230), pants=C(70, 80, 100), hat="hardhat", gloves=C(120, 90, 60)),
    out("mechanic", tone=3, hair="black", top=ORANGE, kind="vest", stripe=C(230, 230, 230), pants=C(70, 80, 100), hat="hardhat"),
    out("grandparent", tone=0, hair="gray", style="bun", top=C(210, 180, 150), kind="cardigan", top2=C(240, 230, 220), skirt=True, skirt_color=C(120, 100, 140), glasses=True),
    out("grandparent", tone=2, hair="gray", style="bald", top=C(120, 140, 110), kind="cardigan", top2=WHITE, pants=C(110, 100, 90), glasses=True),
    out("tourist", tone=0, hair="red", top=C(40, 190, 200), kind="hawaii", top2=C(250, 240, 80), pants=KHAKI, shorts=True, sleeves="short", camera=True, hat="cap", hat_color=C(240, 240, 240)),
    out("tourist", tone=2, hair="black", style="long", top=C(250, 150, 60), kind="hawaii", top2=WHITE, pants=DENIM, sleeves="short", camera=True),
    out("guide", tone=1, hair="brown", top=C(140, 40, 60), kind="coat", top2=WHITE, pants=CHARCOAL, badge=True, glasses=True),
]

def roles_index():
    roles = {}
    for i, (role, spec) in enumerate(OUTFITS):
        roles.setdefault(role, []).append(i)
    return roles

KIDS = [i for i, (r, s) in enumerate(OUTFITS) if s.get("kid")]
# outfits that look like a girl or a woman (so names match)
FEMININE = [i for i, (r, s) in enumerate(OUTFITS)
            if not s.get("beard") and (s.get("skirt") or s.get("style") in ("long", "bun", "pigtails", "curly"))]

# ---------------------------------------------------------------- model
def geometry():
    bones = [
        {"name": "root", "pivot": [0, 0, 0]},
        {"name": "body", "parent": "root", "pivot": [0, 24, 0], "cubes": [{"origin": [-4, 12, -2], "size": [8, 12, 4], "uv": [16, 16]}]},
        {"name": "head", "parent": "body", "pivot": [0, 24, 0], "cubes": [
            {"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [0, 0]},
            {"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [32, 0], "inflate": 0.5}]},
        {"name": "hair_long", "parent": "head", "pivot": [0, 24, 0], "cubes": [{"origin": [-4, 18, 4], "size": [8, 10, 1], "uv": [64, 0]}]},
        {"name": "chef_hat", "parent": "head", "pivot": [0, 24, 0], "cubes": [{"origin": [-3.5, 32.5, -3.5], "size": [7, 6, 7], "uv": [64, 32]}]},
        {"name": "cap_peak", "parent": "head", "pivot": [0, 24, 0], "cubes": [{"origin": [-4, 30, -7.5], "size": [8, 1, 3], "uv": [96, 32]}]},
        {"name": "brim", "parent": "head", "pivot": [0, 24, 0], "cubes": [{"origin": [-5.5, 29.5, -5.5], "size": [11, 1, 11], "uv": [64, 48]}]},
        {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0], "cubes": [{"origin": [-8, 12, -2], "size": [4, 12, 4], "uv": [40, 16]}]},
        {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0], "cubes": [{"origin": [4, 12, -2], "size": [4, 12, 4], "uv": [32, 48]}]},
        {"name": "skirt", "parent": "body", "pivot": [0, 12, 0], "cubes": [{"origin": [-4.5, 8, -2.5], "size": [9, 5, 5], "uv": [64, 16]}]},
        {"name": "bag", "parent": "body", "pivot": [0, 12, 0], "cubes": [{"origin": [-3, 12, 2], "size": [6, 7, 2], "uv": [110, 48]}]},
        {"name": "rightLeg", "parent": "root", "pivot": [-1.9, 12, 0], "cubes": [{"origin": [-3.9, 0, -2], "size": [4, 12, 4], "uv": [0, 16]}]},
        {"name": "leftLeg", "parent": "root", "pivot": [1.9, 12, 0], "cubes": [{"origin": [-0.1, 0, -2], "size": [4, 12, 4], "uv": [16, 48]}]},
    ]
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.metro_person", "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 2, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": bones}]}

def part_rule(pred):
    ids = [i for i, (r, s) in enumerate(OUTFITS) if pred(s)]
    if not ids:
        return "false"
    return " || ".join(f"query.variant == {i}" for i in ids)

def render_controller():
    return {"format_version": "1.10.0", "render_controllers": {"controller.render.metro_person": {
        "arrays": {"textures": {"Array.skins": [f"Texture.s{i}" for i in range(len(OUTFITS))]}},
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": ["Array.skins[query.variant]"],
        "part_visibility": [
            {"*": True},
            {"hair_long": part_rule(lambda s: s.get("style") in ("long", "pigtails", "curly"))},
            {"chef_hat": part_rule(lambda s: s.get("hat") == "chef")},
            {"cap_peak": part_rule(lambda s: s.get("hat") == "cap")},
            {"brim": part_rule(lambda s: s.get("hat") in ("helmet", "hardhat"))},
            {"skirt": part_rule(lambda s: bool(s.get("skirt")))},
            {"bag": part_rule(lambda s: bool(s.get("bag")))},
        ]}}}

ANIMS = {"format_version": "1.8.0", "animations": {
    "animation.metro_person.walk": {"loop": True, "bones": {
        "rightArm": {"rotation": ["math.cos(query.modified_distance_moved * 38.17) * 40 * query.modified_move_speed", 0, 0]},
        "leftArm": {"rotation": ["-math.cos(query.modified_distance_moved * 38.17) * 40 * query.modified_move_speed", 0, 0]},
        "rightLeg": {"rotation": ["-math.cos(query.modified_distance_moved * 38.17) * 50 * query.modified_move_speed", 0, 0]},
        "leftLeg": {"rotation": ["math.cos(query.modified_distance_moved * 38.17) * 50 * query.modified_move_speed", 0, 0]}}},
    "animation.metro_person.idle": {"loop": True, "bones": {
        "rightArm": {"rotation": [0, 0, "math.cos(query.life_time * 60) * 3 + 3"]},
        "leftArm": {"rotation": [0, 0, "-math.cos(query.life_time * 60) * 3 - 3"]}}},
    "animation.metro_person.look": {"loop": True, "bones": {
        "head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]}}},
    "animation.metro_person.wave": {"loop": True, "bones": {
        "rightArm": {"rotation": [0, 0, "160 + math.sin(query.life_time * 900) * 20"]}}},
}}

def rp_entity():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "metro:person", "materials": {"default": "entity_alphatest"},
        "textures": {f"s{i}": f"textures/entity/metro_people/s{i}" for i in range(len(OUTFITS))},
        "geometry": {"default": "geometry.metro_person"},
        "animations": {"walk": "animation.metro_person.walk", "idle": "animation.metro_person.idle",
                       "look": "animation.metro_person.look", "wave": "animation.metro_person.wave"},
        "scripts": {"animate": ["walk", "idle", "look", {"wave": "query.mark_variant == 1"}]},
        "render_controllers": ["controller.render.metro_person"],
        "spawn_egg": {"base_color": "#2c4fa0", "overlay_color": "#f0c040"}}}}

def bp_entity():
    groups = {}
    events = {}
    for i, (role, s) in enumerate(OUTFITS):
        g = {"minecraft:variant": {"value": i}}
        if s.get("kid"):
            g["minecraft:scale"] = {"value": 0.72}
            g["minecraft:collision_box"] = {"width": 0.5, "height": 1.3}
        groups[f"metro:v{i}"] = g
        events[f"metro:v{i}"] = {"add": {"component_groups": [f"metro:v{i}"]}}
    groups["metro:stay"] = {"minecraft:behavior.random_stroll": {"priority": 8, "speed_multiplier": 0.5, "xz_dist": 2,
                                                                  "y_dist": 1, "interval": 240}}
    groups["metro:walk"] = {"minecraft:behavior.random_stroll": {"priority": 8, "speed_multiplier": 0.6, "xz_dist": 10,
                                                                  "y_dist": 2, "interval": 60}}
    groups["metro:waving"] = {"minecraft:mark_variant": {"value": 1}}
    groups["metro:still"] = {"minecraft:mark_variant": {"value": 0}}
    events["metro:stay"] = {"add": {"component_groups": ["metro:stay"]}, "remove": {"component_groups": ["metro:walk"]}}
    events["metro:walk"] = {"add": {"component_groups": ["metro:walk"]}, "remove": {"component_groups": ["metro:stay"]}}
    events["metro:wave"] = {"add": {"component_groups": ["metro:waving"]}, "remove": {"component_groups": ["metro:still"]}}
    events["metro:unwave"] = {"add": {"component_groups": ["metro:still"]}, "remove": {"component_groups": ["metro:waving"]}}
    return {"format_version": "1.20.0", "minecraft:entity": {
        "description": {"identifier": "metro:person", "is_spawnable": True, "is_summonable": True},
        "component_groups": groups,
        "components": {
            "minecraft:type_family": {"family": ["metro_person", "npc_friend", "mob"]},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": {"cause": "all", "deals_damage": False}},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            "minecraft:nameable": {"always_show": False, "allow_name_tag_renaming": False},
            "minecraft:collision_box": {"width": 0.6, "height": 1.8},
            "minecraft:variant": {"value": 0},
            "minecraft:mark_variant": {"value": 0},
            "minecraft:movement": {"value": 0.25},
            "minecraft:movement.basic": {},
            "minecraft:jump.static": {},
            "minecraft:physics": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
            "minecraft:navigation.walk": {"can_path_over_water": False, "avoid_water": True, "avoid_damage_blocks": True,
                                          "can_open_doors": True, "can_pass_doors": True},
            "minecraft:despawn": {"despawn_from_distance": {"min_distance": 72, "max_distance": 110}},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.look_at_player": {"priority": 6, "look_distance": 8, "probability": 0.7},
            "minecraft:behavior.random_look_around": {"priority": 9},
        },
        "events": events}}

# ---------------------------------------------------------------- writing
def write(base):
    bp, rp = base + "_BP", base + "_RP"
    save_json(os.path.join(bp, "manifest.json"), {
        "format_version": 2,
        "header": {"name": "Metropolis People", "description": "The people of Metropolis: tap someone to say hi.",
                   "uuid": uid("bp"), "version": VERSION, "min_engine_version": [1, 21, 50]},
        "modules": [{"type": "data", "uuid": uid("bp-data"), "version": VERSION},
                    {"type": "script", "language": "javascript", "uuid": uid("bp-script"), "version": VERSION, "entry": "scripts/main.js"}],
        "dependencies": [{"uuid": uid("rp"), "version": VERSION},
                         {"module_name": "@minecraft/server", "version": "1.19.0"}]})
    save_json(os.path.join(rp, "manifest.json"), {
        "format_version": 2,
        "header": {"name": "Metropolis People Resources", "description": "Models and outfits for the people of Metropolis.",
                   "uuid": uid("rp"), "version": VERSION, "min_engine_version": [1, 21, 50]},
        "modules": [{"type": "resources", "uuid": uid("rp-res"), "version": VERSION}]})
    save_json(os.path.join(bp, "entities", "person.json"), bp_entity())
    save_json(os.path.join(rp, "entity", "person.entity.json"), rp_entity())
    save_json(os.path.join(rp, "models", "entity", "metro_person.geo.json"), geometry())
    save_json(os.path.join(rp, "render_controllers", "metro_person.render_controllers.json"), render_controller())
    save_json(os.path.join(rp, "animations", "metro_person.animation.json"), ANIMS)
    tdir = os.path.join(rp, "textures", "entity", "metro_people")
    os.makedirs(tdir, exist_ok=True)
    for f in os.listdir(tdir):
        os.remove(os.path.join(tdir, f))
    for i, (role, spec) in enumerate(OUTFITS):
        person_skin(spec).save(os.path.join(tdir, f"s{i}.png"))
    os.makedirs(os.path.join(rp, "texts"), exist_ok=True)
    with open(os.path.join(rp, "texts", "en_US.lang"), "w") as f:
        f.write("entity.metro:person.name=Person\nitem.spawn_egg.entity.metro:person.name=Metropolis Person\n")
    save_json(os.path.join(rp, "texts", "languages.json"), ["en_US"])
    os.makedirs(os.path.join(bp, "scripts"), exist_ok=True)
    with open(os.path.join(bp, "scripts", "roles.js"), "w") as f:
        f.write("// Written by tools/make_metro_people.py. Do not edit by hand.\n"
                "export const VARIANTS = " + json.dumps(roles_index()) + ";\n"
                "export const KIDS = " + json.dumps(KIDS) + ";\n"
                "export const FEMININE = " + json.dumps(FEMININE) + ";\n")
    data = os.path.join(bp, "scripts", "people_data.js")
    if not os.path.exists(data):
        with open(data, "w") as f:
            f.write("export const PEOPLE = [];\n")
    # pack icon: four faces
    ic = Image.new("RGBA", (64, 64), (60, 120, 200, 255))
    for k, i in enumerate((0, 6, 12, 37)):
        face = person_skin(OUTFITS[i][1]).crop((8, 8, 16, 16)).resize((28, 28), Image.NEAREST)
        ic.paste(face, (3 + (k % 2) * 31, 3 + (k // 2) * 31), face)
    for p in (bp, rp):
        ic.save(os.path.join(p, "pack_icon.png"))

def preview(path):
    """Front views of every outfit, for checking by eye."""
    n = len(OUTFITS)
    cols = 12
    s = 4
    cw, ch = 16 * s + 12, 40 * s + 30
    out = Image.new("RGBA", (cols * cw + 10, ((n + cols - 1) // cols) * ch + 10), (175, 215, 250, 255))
    dr = ImageDraw.Draw(out)
    for i, (role, spec) in enumerate(OUTFITS):
        skin = person_skin(spec)
        ox, oy = 10 + (i % cols) * cw, 10 + (i // cols) * ch
        k = 0.72 if spec.get("kid") else 1
        ss = s * k
        def put(box, gx, gy):
            piece = skin.crop(box)
            piece = piece.resize((max(1, int(piece.width * ss)), max(1, int(piece.height * ss))), Image.NEAREST)
            out.paste(piece, (ox + int(gx * ss), oy + 18 + int((40 - 40 * k) * s) + int(gy * ss)), piece)
        top = 8 if spec.get("hat") == "chef" else 0
        if spec.get("hat") == "chef":
            put((71, 39, 78, 45), 4.5, 0)
        put((8, 8, 16, 16), 4, top)
        put((40, 8, 48, 16), 4, top)
        put((20, 20, 28, 32), 4, top + 8)
        put((44, 20, 48, 32), 0, top + 8)
        put((36, 52, 40, 64), 12, top + 8)
        put((4, 20, 8, 32), 4, top + 20)
        put((20, 52, 24, 64), 8, top + 20)
        if spec.get("skirt"):
            put((69, 21, 78, 26), 3.5, top + 19)
        dr.text((ox, oy), f"{i} {role}"[:14], fill=(0, 0, 0, 255))
    out.save(path)

if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "addons", "MetroPeople")
    write(base)
    if len(sys.argv) > 2:
        preview(sys.argv[2])
