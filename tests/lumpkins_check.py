"""Checks the Lumpkins packs hang together. Minecraft doesn't complain loudly when something is off (a missing
texture just shows as a purple-and-black box, a misspelled bone just doesn't move), so this catches it first.

- the client entity's geometry, textures, animations and render controller all exist
- every bone named in an animation or in part_visibility is in the model
- every UV stays inside the texture; every texture file is there and the right size
- each job (variant 0-14) shows exactly the hat it should, and only one
- the behavior pack depends on the resource pack (same uuid and version)

Usage: python3 tests/lumpkins_check.py addons/Lumpkins_BP addons/Lumpkins_RP
"""
import json, os, re, sys
from PIL import Image

bp, rp = sys.argv[1], sys.argv[2]
problems = []
load = lambda *p: json.load(open(os.path.join(*p)))

ent = load(rp, "entity", "villager_v2.entity.json")["minecraft:client_entity"]["description"]
if ent["identifier"] != "minecraft:villager_v2":
    problems.append("client entity isn't minecraft:villager_v2")

geo = load(rp, "models", "entity", "lumpkin.geo.json")["minecraft:geometry"][0]
tw, th = geo["description"]["texture_width"], geo["description"]["texture_height"]
if ent["geometry"]["default"] != geo["description"]["identifier"]:
    problems.append("geometry name doesn't match the model")
bones = {b["name"] for b in geo["bones"]}
for b in geo["bones"]:
    if b.get("parent") and b["parent"] not in bones:
        problems.append(f"bone {b['name']}: parent {b['parent']} missing")
    for c in b.get("cubes", []):
        for face, m in c["uv"].items():
            (u, v), (w, h) = m["uv"], m["uv_size"]
            if u < 0 or v < 0 or u + w > tw or v + h > th:
                problems.append(f"bone {b['name']}: {face} UV {m} is outside the {tw}x{th} texture")

for key, path in ent["textures"].items():
    f = os.path.join(rp, path + ".png")
    if not os.path.exists(f):
        problems.append(f"texture {path} missing")
    elif Image.open(f).size != (tw, th):
        problems.append(f"texture {path} is {Image.open(f).size}, model expects {(tw, th)}")

anims = load(rp, "animations", "lumpkin.animation.json")["animations"]
for short, full in ent["animations"].items():
    if full not in anims:
        problems.append(f"animation {full} missing")
for name, a in anims.items():
    for b in a.get("bones", {}):
        if b not in bones:
            problems.append(f"{name} moves bone {b}, which isn't in the model")
animate = [x if isinstance(x, str) else next(iter(x)) for x in ent["scripts"]["animate"]]
for a in animate:
    if a not in ent["animations"]:
        problems.append(f"scripts.animate uses {a}, which isn't listed")

rcs = load(rp, "render_controllers", "lumpkin.render_controllers.json")["render_controllers"]
for name in ent["render_controllers"]:
    if name not in rcs:
        problems.append(f"render controller {name} missing")
rc = rcs["controller.render.lumpkin"]
for t in rc["arrays"]["textures"]["Array.skins"]:
    if t.split(".", 1)[1] not in ent["textures"]:
        problems.append(f"Array.skins uses {t}, not in the client entity textures")
vis = {}
for entry in rc["part_visibility"]:
    for b, cond in entry.items():
        if b != "*" and b not in bones:
            problems.append(f"part_visibility names bone {b}, which isn't in the model")
        vis[b] = cond

# Known Molang queries only (a typo here silently evaluates to 0).
OK_QUERIES = {"variant", "skin_id", "is_celebrating", "modified_distance_moved", "modified_move_speed", "life_time",
              "target_x_rotation", "target_y_rotation"}
text = json.dumps([anims, rc, ent["scripts"]])
for q in set(re.findall(r"query\.(\w+)", text)):
    if q not in OK_QUERIES:
        problems.append(f"unexpected query.{q}")

expected = {0: None, 1: "hat_farmer", 2: "hat_fisherman", 3: "hat_shepherd", 4: "hat_fletcher", 5: "hat_librarian",
            6: "hat_cartographer", 7: "hat_cleric", 8: "hat_armorer", 9: "hat_weaponsmith", 10: "hat_toolsmith",
            11: "hat_butcher", 12: "hat_leatherworker", 13: "hat_mason", 14: "hat_nitwit"}
for variant, hat in expected.items():
    shown = [b for b, c in vis.items() if b.startswith("hat_") and eval(c.replace("query.variant", str(variant)).replace("||", " or "))]
    if shown != ([hat] if hat else []):
        problems.append(f"variant {variant}: shows {shown}, expected {hat}")

bpm, rpm = load(bp, "manifest.json"), load(rp, "manifest.json")
dep = bpm.get("dependencies", [{}])[0]
if dep.get("uuid") != rpm["header"]["uuid"] or dep.get("version") != rpm["header"]["version"]:
    problems.append("behavior pack doesn't depend on this resource pack version")
if bpm["header"]["version"] != rpm["header"]["version"]:
    problems.append("BP and RP versions differ")

json.load(open(os.path.join(rp, "sounds.json")))

for p in problems:
    print("PROBLEM:", p)
print(f"{len(bones)} bones, {len(ent['textures'])} textures, {len(anims)} animations: " + ("OK" if not problems else f"{len(problems)} problems"))
sys.exit(1 if problems else 0)
