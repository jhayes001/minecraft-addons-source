"""Builds the Blaze World add-on's files (everything except scripts/main.js and scripts/world_data.js):

  Blaze and Ruby: two original characters (models, skins, walk and look animations, entity files).
    Blaze: spiky flame-coloured hair, a black hoodie with orange flames, jeans and orange trainers.
    Ruby: long ruby-red hair with a gem clip, a pink sparkly top with a red gem, a white skirt, purple boots.
  Lucky Block: a yellow block with a question mark; breaking it gives a surprise (the script).
  Fire Gate: a glowing, see-through, unbreakable block that the puzzles open (the script).

Usage: python3 tools/make_blaze_addon.py addons/BlazeWorld
"""
import json, os, sys, uuid
from PIL import Image, ImageDraw

NS = uuid.UUID("6b7f4d0e-3a59-4a4a-9b7e-2f1f6c0a9d11")
def uid(name): return str(uuid.uuid5(NS, name))
VERSION = [1, 0, 0]

def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)

# ---------------------------------------------------------------- skins
def box_faces(u, v, w, h, d):
    """Classic box UV layout -> {face: (x, y, width, height)} on the texture."""
    return {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d), "right": (u, v + d, d, h), "front": (u + d, v + d, w, h),
            "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}

def paint(img, u, v, w, h, d, color, faces=None):
    dr = ImageDraw.Draw(img)
    for name, (x, y, fw, fh) in box_faces(u, v, w, h, d).items():
        c = (faces or {}).get(name, color)
        dr.rectangle([x, y, x + fw - 1, y + fh - 1], fill=c)
    return box_faces(u, v, w, h, d)

def px(img, x, y, c):
    img.putpixel((x, y), c)

SKIN = (238, 196, 160, 255)
SKIN_D = (214, 168, 132, 255)
WHITE = (250, 250, 250, 255)
BLACK = (28, 26, 30, 255)
MOUTH = (150, 60, 60, 255)

def face(img, fx, fy, eye):
    """Eyes, cheeks and a smile on an 8x8 head front starting at (fx, fy)."""
    for x in (1, 5):
        px(img, fx + x, fy + 4, WHITE); px(img, fx + x + 1, fy + 4, eye)
        px(img, fx + x, fy + 5, WHITE); px(img, fx + x + 1, fy + 5, eye)
    for x in (3, 4):
        px(img, fx + x, fy + 6, MOUTH)
    px(img, fx + 2, fy + 6, SKIN_D); px(img, fx + 5, fy + 6, SKIN_D)

def blaze_skin():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    RED, ORANGE, YELLOW = (220, 50, 30, 255), (250, 130, 20, 255), (255, 215, 60, 255)
    HOOD = (32, 30, 36, 255)
    JEANS, JEANS_D = (50, 80, 150, 255), (38, 62, 120, 255)
    # head: skin with flame hair all round the top
    f = paint(img, 0, 0, 8, 8, 8, SKIN)
    for name in ("up",):
        x, y, w, h = f[name]
        for a in range(w):
            for b in range(h):
                px(img, x + a, y + b, [RED, ORANGE, YELLOW][(a + b) % 3])
    for name in ("right", "left", "back"):
        x, y, w, h = f[name]
        for a in range(w):
            for b in range(h):
                if b < (5 if name == "back" else 3):
                    px(img, x + a, y + b, ORANGE if (a + b) % 2 else RED)
    x, y, w, h = f["front"]
    fringe = [2, 1, 2, 1, 2, 1, 2, 1]
    for a in range(8):
        for b in range(fringe[a]):
            px(img, x + a, y + b, YELLOW if b == fringe[a] - 1 else ORANGE)
    face(img, x, y, (40, 140, 240, 255))
    # flame spikes on top (three little cubes, UV at 0,32)
    for i in range(3):
        f2 = paint(img, i * 8, 32, 2, 3, 2, ORANGE)
        for name, (sx, sy, sw, sh) in f2.items():
            if name in ("front", "back", "left", "right"):
                for a in range(sw):
                    px(img, sx + a, sy, YELLOW)
                    px(img, sx + a, sy + sh - 1, RED)
    # body: black hoodie with orange flames at the bottom and a little flame on the chest
    f = paint(img, 16, 16, 8, 12, 4, HOOD)
    for name in ("front", "back", "left", "right"):
        x, y, w, h = f[name]
        for a in range(w):
            top = 8 + (a % 3 == 1) - (a % 4 == 0)
            for b in range(top, h):
                px(img, x + a, y + b, RED if b == h - 1 else ORANGE if b > top else YELLOW)
    x, y, w, h = f["front"]
    for (a, b, c) in ((3, 3, YELLOW), (4, 3, ORANGE), (4, 2, YELLOW), (3, 4, ORANGE), (4, 4, RED), (3, 5, RED), (4, 5, RED)):
        px(img, x + a, y + b, c)
    px(img, x + 2, y + 1, WHITE); px(img, x + 5, y + 1, WHITE)          # hoodie strings
    px(img, x + 2, y + 2, WHITE); px(img, x + 5, y + 2, WHITE)
    # arms: black sleeves with an orange stripe, hands
    for (u, v) in ((40, 16), (32, 48)):
        f = paint(img, u, v, 4, 12, 4, HOOD)
        for name in ("front", "back", "left", "right"):
            x, y, w, h = f[name]
            for a in range(w):
                px(img, x + a, y + 4, ORANGE); px(img, x + a, y + 5, YELLOW)
                for b in range(9, 12):
                    px(img, x + a, y + b, SKIN)
        x, y, w, h = f["down"]
        for a in range(w):
            for b in range(h):
                px(img, x + a, y + b, SKIN)
    # legs: jeans and orange trainers
    for (u, v) in ((0, 16), (16, 48)):
        f = paint(img, u, v, 4, 12, 4, JEANS)
        for name in ("front", "back", "left", "right"):
            x, y, w, h = f[name]
            for a in range(w):
                px(img, x + a, y + 2 + a % 2, JEANS_D)
                for b in (10, 11):
                    px(img, x + a, y + b, ORANGE if b == 10 else WHITE)
        x, y, w, h = f["down"]
        ImageDraw.Draw(img).rectangle([x, y, x + w - 1, y + h - 1], fill=WHITE)
    return img

def ruby_skin():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    HAIR, HAIR_L = (150, 20, 45, 255), (190, 40, 70, 255)
    PINK, PINK_L, PURPLE = (245, 120, 180, 255), (255, 175, 215, 255), (150, 70, 200, 255)
    GEM = (230, 20, 50, 255)
    SKIRT = (250, 245, 250, 255)
    f = paint(img, 0, 0, 8, 8, 8, SKIN)
    for name in ("up", "right", "left", "back"):
        x, y, w, h = f[name]
        for a in range(w):
            for b in range(h):
                if name in ("up", "back") or b < 6 or a in (0, w - 1):
                    px(img, x + a, y + b, HAIR_L if (a * 3 + b) % 5 == 0 else HAIR)
    x, y, w, h = f["front"]
    for a in range(8):
        for b in range(2 if 1 < a < 6 else 3):
            px(img, x + a, y + b, HAIR)
    px(img, x, y + 3, HAIR); px(img, x + 7, y + 3, HAIR); px(img, x, y + 4, HAIR); px(img, x + 7, y + 4, HAIR)
    face(img, x, y, (40, 170, 90, 255))
    px(img, x + 1, y + 6, (245, 150, 160, 255)); px(img, x + 6, y + 6, (245, 150, 160, 255))
    # hat layer: a little ruby gem hair clip on the right
    hf = box_faces(32, 0, 8, 8, 8)
    hx, hy, _, _ = hf["front"]
    px(img, hx + 6, hy + 1, GEM); px(img, hx + 7, hy + 1, (255, 90, 110, 255)); px(img, hx + 6, hy + 2, (180, 10, 40, 255))
    # long hair down the back (a thin cube behind the head, UV at 0,32)
    f = paint(img, 0, 32, 8, 12, 1, HAIR)
    for name, (sx, sy, sw, sh) in f.items():
        for a in range(sw):
            for b in range(sh):
                if (a + b * 2) % 6 == 0:
                    px(img, sx + a, sy + b, HAIR_L)
    # body: pink top with sparkles and a red gem
    f = paint(img, 16, 16, 8, 12, 4, PINK)
    for name in ("front", "back", "left", "right"):
        x, y, w, h = f[name]
        for a in range(w):
            for b in range(h):
                if (a * 7 + b * 3) % 11 == 0:
                    px(img, x + a, y + b, PINK_L)
            px(img, x + a, y + 9, PURPLE); px(img, x + a, y + 10, SKIRT); px(img, x + a, y + 11, SKIRT)
    x, y, w, h = f["front"]
    for (a, b) in ((3, 3), (4, 3), (3, 4), (4, 4)):
        px(img, x + a, y + b, GEM)
    px(img, x + 3, y + 3, (255, 120, 140, 255))
    # skirt: a wider cube round the hips (UV at 24,32)
    f = paint(img, 24, 32, 9, 4, 5, SKIRT)
    for name in ("front", "back", "left", "right"):
        x, y, w, h = f[name]
        for a in range(w):
            px(img, x + a, y + h - 1, PINK)
            if a % 3 == 0:
                px(img, x + a, y + 1, PINK_L)
    # arms: pink sleeves, hands
    for (u, v) in ((40, 16), (32, 48)):
        f = paint(img, u, v, 4, 12, 4, SKIN)
        for name in ("front", "back", "left", "right", "up"):
            x, y, w, h = f[name]
            for a in range(w):
                for b in range(min(h, 4)):
                    px(img, x + a, y + b, PINK)
            if name != "up":
                for a in range(w):
                    px(img, x + a, y + 8, PURPLE)          # bracelets
    # legs: skin, purple boots
    for (u, v) in ((0, 16), (16, 48)):
        f = paint(img, u, v, 4, 12, 4, SKIN)
        for name in ("front", "back", "left", "right"):
            x, y, w, h = f[name]
            for a in range(w):
                for b in range(8, 12):
                    px(img, x + a, y + b, PURPLE if b > 8 else (190, 120, 240, 255))
        x, y, w, h = f["down"]
        ImageDraw.Draw(img).rectangle([x, y, x + w - 1, y + h - 1], fill=PURPLE)
    return img

# ---------------------------------------------------------------- models
def humanoid(ident, extras):
    bones = [
        {"name": "root", "pivot": [0, 0, 0]},
        {"name": "body", "parent": "root", "pivot": [0, 24, 0], "cubes": [{"origin": [-4, 12, -2], "size": [8, 12, 4], "uv": [16, 16]}]},
        {"name": "head", "parent": "body", "pivot": [0, 24, 0], "cubes": [
            {"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [0, 0]},
            {"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [32, 0], "inflate": 0.5}]},
        {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0], "cubes": [{"origin": [-8, 12, -2], "size": [4, 12, 4], "uv": [40, 16]}]},
        {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0], "cubes": [{"origin": [4, 12, -2], "size": [4, 12, 4], "uv": [32, 48]}]},
        {"name": "rightLeg", "parent": "root", "pivot": [-1.9, 12, 0], "cubes": [{"origin": [-3.9, 0, -2], "size": [4, 12, 4], "uv": [0, 16]}]},
        {"name": "leftLeg", "parent": "root", "pivot": [1.9, 12, 0], "cubes": [{"origin": [-0.1, 0, -2], "size": [4, 12, 4], "uv": [16, 48]}]},
    ]
    for bone, cube in extras:
        for b in bones:
            if b["name"] == bone:
                b["cubes"].append(cube)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{ident}", "texture_width": 64, "texture_height": 64,
                        "visible_bounds_width": 2, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": bones}]}

BLAZE_GEO = humanoid("blaze_npc", [
    ("head", {"origin": [-3, 32, -1], "size": [2, 3, 2], "uv": [0, 32]}),
    ("head", {"origin": [-1, 32, 0], "size": [2, 3, 2], "uv": [8, 32], "rotation": [0, 0, 0]}),
    ("head", {"origin": [1.5, 32, -1.5], "size": [2, 3, 2], "uv": [16, 32]}),
])
RUBY_GEO = humanoid("ruby_npc", [
    ("head", {"origin": [-4, 17, 3.6], "size": [8, 12, 1], "uv": [0, 32]}),
    ("body", {"origin": [-4.5, 9, -2.5], "size": [9, 4, 5], "uv": [24, 32]}),
])

ANIMS = {"format_version": "1.8.0", "animations": {
    "animation.blaze_npc.walk": {"loop": True, "bones": {
        "rightArm": {"rotation": ["math.cos(query.modified_distance_moved * 38.17) * 40 * query.modified_move_speed", 0, 0]},
        "leftArm": {"rotation": ["-math.cos(query.modified_distance_moved * 38.17) * 40 * query.modified_move_speed", 0, 0]},
        "rightLeg": {"rotation": ["-math.cos(query.modified_distance_moved * 38.17) * 50 * query.modified_move_speed", 0, 0]},
        "leftLeg": {"rotation": ["math.cos(query.modified_distance_moved * 38.17) * 50 * query.modified_move_speed", 0, 0]}}},
    "animation.blaze_npc.idle": {"loop": True, "bones": {
        "rightArm": {"rotation": [0, 0, "math.cos(query.life_time * 60) * 3 + 3"]},
        "leftArm": {"rotation": [0, 0, "-math.cos(query.life_time * 60) * 3 - 3"]}}},
    "animation.blaze_npc.look": {"loop": True, "bones": {
        "head": {"rotation": ["query.target_x_rotation", "query.target_y_rotation", 0]}}},
    "animation.blaze_npc.wave": {"loop": True, "bones": {
        "rightArm": {"rotation": [0, 0, "160 + math.sin(query.life_time * 900) * 20"]}}},
}}

def rp_entity(key):
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"blaze:{key}", "materials": {"default": "entity_alphatest"},
        "textures": {"default": f"textures/entity/{key}_npc"}, "geometry": {"default": f"geometry.{key}_npc"},
        "animations": {"walk": "animation.blaze_npc.walk", "idle": "animation.blaze_npc.idle",
                       "look": "animation.blaze_npc.look", "wave": "animation.blaze_npc.wave"},
        "scripts": {"animate": ["walk", "idle", "look", {"wave": "query.mark_variant == 1"}]},
        "render_controllers": ["controller.render.default"],
        "spawn_egg": {"base_color": "#e0461e" if key == "blaze" else "#f078b4", "overlay_color": "#ffd23c" if key == "blaze" else "#96289a"}}}}

def bp_entity(key):
    return {"format_version": "1.20.0", "minecraft:entity": {
        "description": {"identifier": f"blaze:{key}", "is_spawnable": True, "is_summonable": True},
        "component_groups": {
            "blaze:follow": {"minecraft:behavior.follow_owner": {"priority": 3, "speed_multiplier": 1.3, "start_distance": 6,
                                                                  "stop_distance": 3, "can_teleport": True}},
            "blaze:stay": {},
            "blaze:waving": {"minecraft:mark_variant": {"value": 1}},
            "blaze:still": {"minecraft:mark_variant": {"value": 0}},
        },
        "components": {
            "minecraft:type_family": {"family": ["npc_friend", key, "mob"]},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": {"cause": "all", "deals_damage": False}},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False},
            "minecraft:collision_box": {"width": 0.6, "height": 1.8},
            "minecraft:movement": {"value": 0.28},
            "minecraft:movement.basic": {},
            "minecraft:jump.static": {},
            "minecraft:physics": {},
            "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
            "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True, "avoid_damage_blocks": True,
                                          "can_open_doors": True, "can_pass_doors": True},
            "minecraft:is_tamed": {},
            "minecraft:tameable": {"probability": 0, "tame_items": "minecraft:structure_void"},
            "minecraft:mark_variant": {"value": 0},
            "minecraft:despawn": {"despawn_from_distance": {"min_distance": 72, "max_distance": 110}},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.look_at_player": {"priority": 6, "look_distance": 8, "probability": 0.6},
            "minecraft:behavior.random_stroll": {"priority": 8, "speed_multiplier": 0.6, "xz_dist": 6, "y_dist": 3, "interval": 160},
            "minecraft:behavior.random_look_around": {"priority": 9},
        },
        "events": {
            "blaze:follow": {"add": {"component_groups": ["blaze:follow"]}, "remove": {"component_groups": ["blaze:stay"]}},
            "blaze:stay": {"add": {"component_groups": ["blaze:stay"]}, "remove": {"component_groups": ["blaze:follow"]}},
            "blaze:wave": {"add": {"component_groups": ["blaze:waving"]}, "remove": {"component_groups": ["blaze:still"]}},
            "blaze:unwave": {"add": {"component_groups": ["blaze:still"]}, "remove": {"component_groups": ["blaze:waving"]}},
        }}}

# ---------------------------------------------------------------- blocks
def lucky_texture():
    img = Image.new("RGBA", (16, 16), (255, 205, 40, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 15, 15], outline=(200, 130, 10, 255))
    d.rectangle([1, 1, 14, 14], outline=(255, 235, 120, 255))
    q = ["  XXXX  ", " XX  XX ", "     XX ", "    XX  ", "   XX   ", "   XX   ", "        ", "   XX   "]
    for r, row in enumerate(q):
        for c, ch in enumerate(row):
            if ch == "X":
                img.putpixel((4 + c, 4 + r), (255, 255, 255, 255))
                if 4 + c + 1 < 16 and 4 + r + 1 < 16 and q[r][c + 1:c + 2] != "X":
                    img.putpixel((5 + c, 5 + r), (190, 120, 10, 255))
    return img

def gate_texture():
    img = Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            t = (x * 3 + y * 5 + (x * y) % 7) % 16
            col = (255, 90 + t * 6, 20, 150 + (t % 4) * 20)
            img.putpixel((x, y), col)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 15, 15], outline=(255, 230, 120, 230))
    return img

def icon(base_img, size=64):
    return base_img.resize((size, size), Image.NEAREST)

def write(base):
    bp, rp = base + "_BP", base + "_RP"
    # manifests
    save_json(os.path.join(bp, "manifest.json"), {
        "format_version": 2,
        "header": {"name": "Blaze World", "description": "Blaze and Ruby, lucky blocks, puzzles and fire gates for Blaze and Ruby's World.",
                   "uuid": uid("bp"), "version": VERSION, "min_engine_version": [1, 21, 50]},
        "modules": [{"type": "data", "uuid": uid("bp-data"), "version": VERSION},
                    {"type": "script", "language": "javascript", "uuid": uid("bp-script"), "version": VERSION, "entry": "scripts/main.js"}],
        "dependencies": [{"uuid": uid("rp"), "version": VERSION},
                         {"module_name": "@minecraft/server", "version": "1.19.0"},
                         {"module_name": "@minecraft/server-ui", "version": "1.3.0"}]})
    save_json(os.path.join(rp, "manifest.json"), {
        "format_version": 2,
        "header": {"name": "Blaze World Resources", "description": "Models and textures for Blaze World.",
                   "uuid": uid("rp"), "version": VERSION, "min_engine_version": [1, 21, 50]},
        "modules": [{"type": "resources", "uuid": uid("rp-res"), "version": VERSION}]})
    # NPCs
    for key, geo, skin in (("blaze", BLAZE_GEO, blaze_skin()), ("ruby", RUBY_GEO, ruby_skin())):
        save_json(os.path.join(bp, "entities", f"{key}.json"), bp_entity(key))
        save_json(os.path.join(rp, "entity", f"{key}.entity.json"), rp_entity(key))
        save_json(os.path.join(rp, "models", "entity", f"{key}_npc.geo.json"), geo)
        os.makedirs(os.path.join(rp, "textures", "entity"), exist_ok=True)
        skin.save(os.path.join(rp, "textures", "entity", f"{key}_npc.png"))
    save_json(os.path.join(rp, "animations", "blaze_npc.animation.json"), ANIMS)
    # blocks
    save_json(os.path.join(bp, "blocks", "lucky_block.json"), {"format_version": "1.21.40", "minecraft:block": {
        "description": {"identifier": "blaze:lucky_block", "menu_category": {"category": "construction"}},
        "components": {
            "minecraft:display_name": "Lucky Block",
            "minecraft:material_instances": {"*": {"texture": "blaze_lucky_block", "render_method": "opaque"}},
            "minecraft:light_emission": 6,
            "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
            "minecraft:destructible_by_explosion": {"explosion_resistance": 3},
            "minecraft:loot": "loot_tables/blocks/empty.json",
            "minecraft:map_color": "#ffcd28"}}})
    save_json(os.path.join(bp, "blocks", "fire_gate.json"), {"format_version": "1.21.40", "minecraft:block": {
        "description": {"identifier": "blaze:fire_gate", "menu_category": {"category": "none"}},
        "components": {
            "minecraft:display_name": "Fire Gate",
            "minecraft:material_instances": {"*": {"texture": "blaze_fire_gate", "render_method": "blend"}},
            "minecraft:light_emission": 12,
            "minecraft:light_dampening": 0,
            "minecraft:destructible_by_mining": False,
            "minecraft:destructible_by_explosion": False,
            "minecraft:loot": "loot_tables/blocks/empty.json",
            "minecraft:map_color": "#ff7a1e"}}})
    save_json(os.path.join(bp, "loot_tables", "blocks", "empty.json"), {"pools": []})
    save_json(os.path.join(bp, "recipes", "lucky_block.json"), {"format_version": "1.20.10", "minecraft:recipe_shaped": {
        "description": {"identifier": "blaze:lucky_block"}, "tags": ["crafting_table"],
        "pattern": [" G ", "GYG", " G "], "key": {"G": "minecraft:gold_ingot", "Y": "minecraft:yellow_dye"},
        "unlock": [{"item": "minecraft:gold_ingot"}],
        "result": {"item": "blaze:lucky_block", "count": 2}}})
    os.makedirs(os.path.join(rp, "textures", "blocks"), exist_ok=True)
    lucky_texture().save(os.path.join(rp, "textures", "blocks", "blaze_lucky_block.png"))
    gate_texture().save(os.path.join(rp, "textures", "blocks", "blaze_fire_gate.png"))
    save_json(os.path.join(rp, "textures", "terrain_texture.json"), {
        "resource_pack_name": "blaze_world", "texture_name": "atlas.terrain", "padding": 8, "num_mip_levels": 4,
        "texture_data": {"blaze_lucky_block": {"textures": "textures/blocks/blaze_lucky_block"},
                         "blaze_fire_gate": {"textures": "textures/blocks/blaze_fire_gate"}}})
    save_json(os.path.join(rp, "blocks.json"), {"format_version": [1, 1, 0],
                                                "blaze:lucky_block": {"sound": "wood"}, "blaze:fire_gate": {"sound": "glass"}})
    os.makedirs(os.path.join(rp, "texts"), exist_ok=True)
    with open(os.path.join(rp, "texts", "en_US.lang"), "w") as f:
        f.write("entity.blaze:blaze.name=Blaze\nentity.blaze:ruby.name=Ruby\n"
                "item.spawn_egg.entity.blaze:blaze.name=Blaze\nitem.spawn_egg.entity.blaze:ruby.name=Ruby\n"
                "tile.blaze:lucky_block.name=Lucky Block\ntile.blaze:fire_gate.name=Fire Gate\n")
    save_json(os.path.join(rp, "texts", "languages.json"), ["en_US"])
    # pack icons: Blaze's and Ruby's faces side by side on the lucky block
    ic = Image.new("RGBA", (64, 64), (255, 205, 40, 255))
    ic.paste(icon(lucky_texture(), 64))
    bs, rs = blaze_skin().crop((8, 8, 16, 16)).resize((24, 24), Image.NEAREST), ruby_skin().crop((8, 8, 16, 16)).resize((24, 24), Image.NEAREST)
    ic.paste(bs, (6, 34), bs); ic.paste(rs, (34, 34), rs)
    for p in (bp, rp):
        ic.save(os.path.join(p, "pack_icon.png"))

def preview(path):
    """Front views of both skins, big, for checking by eye."""
    out = Image.new("RGBA", (200, 260), (175, 215, 250, 255))
    for i, skin in enumerate((blaze_skin(), ruby_skin())):
        s = 6
        ox = 10 + i * 100
        parts = [((8, 8, 16, 16), (2, 0)), ((20, 20, 28, 32), (2, 8)), ((44, 20, 48, 32), (0, 8)), ((36, 52, 40, 64), (6, 8)),
                 ((4, 20, 8, 32), (2, 20)), ((20, 52, 24, 64), (4, 20))]
        for (box, (gx, gy)) in parts:
            piece = skin.crop(box)
            piece = piece.resize((piece.width * s, piece.height * s), Image.NEAREST)
            out.paste(piece, (ox + gx * s, 30 + gy * s), piece)
    out.save(path)

if __name__ == "__main__":
    write(sys.argv[1])
    if len(sys.argv) > 2:
        preview(sys.argv[2])
