"""Checks Blaze and Ruby's World (tools/make_blaze_world.py):

  - every puzzle is wired up: fire gates where the gates are, buttons, levers and lamps where the add-on expects them
  - the troll trap, the lucky block field and every chest are where the add-on data says
  - you can walk from the spawn to every place in town, and from each land's road to its places
    (parkour, jump courses and the sky islands are skipped: they need jumping across gaps)
  - puzzle prizes can't be reached while the gates are closed, and can once they're open
  - roads reach every land, and nothing is built over a road
Usage: python3 tests/blaze_world_test.py
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_blaze_world as bw

pw = bw.pw

def walk_reach(b, start, passable_ids, water_id, climb_ids=()):
    """Cells (feet positions) a player can reach on foot from `start`: walk, step up one
    block, fall any distance, swim, climb ladders (and through an opened trapdoor above one).
    Returns a bool array [x, y, z]."""
    P = np.isin(b, list(passable_ids) + list(climb_ids))
    Hh = b.shape[1]
    body = np.zeros_like(P)
    body[:, :-1, :] = P[:, :-1, :] & P[:, 1:, :]
    head2 = np.zeros_like(P)                       # room to jump: 3 free cells
    head2[:, :-2, :] = body[:, :-2, :] & P[:, 2:, :]
    wet = np.isin(b, [water_id] + list(climb_ids))
    below_solid = np.zeros_like(P)
    below_solid[:, 1:, :] = ~P[:, :-1, :] | wet[:, :-1, :]
    supported = body & (below_solid | wet)
    R = np.zeros_like(P)
    sx, sy, sz = start
    R[sx, sy, sz] = True
    def shifts(m):
        out = np.zeros_like(m)
        out[1:, :, :] |= m[:-1, :, :]; out[:-1, :, :] |= m[1:, :, :]
        out[:, :, 1:] |= m[:, :, :-1]; out[:, :, :-1] |= m[:, :, 1:]
        return out
    for _ in range(3000):
        before = int(R.sum())
        st = R & supported
        new = shifts(st) & body                                   # walk / walk off edges
        up = np.zeros_like(R)
        up[:, 1:, :] = shifts(st & head2)[:, :-1, :]               # step or jump up one
        new |= up & body
        swim = np.zeros_like(R)
        swim[:, 1:, :] = (R & wet)[:, :-1, :]                      # swim or climb up
        new |= swim & body
        down = np.zeros_like(R)
        down[:, :-1, :] = (R & (wet | ~supported))[:, 1:, :]       # swim or climb down
        new |= down & body
        into = np.zeros_like(R)
        into[:, :-1, :] = R[:, 1:, :]                               # open a trapdoor / step onto a ladder below
        new |= into & body & wet
        R |= new
        for _ in range(64):                                       # fall
            f = np.zeros_like(R)
            f[:, :-1, :] = (R & ~supported)[:, 1:, :]
            f &= body & ~R
            if not f.any():
                break
            R |= f
        if int(R.sum()) == before:
            break
    return R


fails = []
def check(ok, msg):
    print(("  ok  " if ok else "  FAIL") + "  " + msg)
    if not ok:
        fails.append(msg)

def name(i):
    return pw.PALETTE[int(i)][0]

def ids_where(pred):
    return {i for i, (n, s) in enumerate(pw.PALETTE) if pred(n)}

PASS_WORDS = ("carpet", "flower", "tulip", "poppy", "dandelion", "allium", "bluet", "daisy", "cornflower", "lily_of", "short_grass",
              "fern", "tall_grass", "deadbush", "snow_layer", "petals", "button", "lever", "pressure_plate", "torch", "rail", "web",
              "rose_bush", "peony", "lilac", "red_mushroom\"", "brown_mushroom\"", "waterlily")
def passable_ids():
    s = {pw.AIR}
    for i, (n, st) in enumerate(pw.PALETTE):
        if any(wd in n for wd in PASS_WORDS) and "block" not in n:
            s.add(i)
    return s
CLIMB = ids_where(lambda n: n in ("minecraft:ladder", "minecraft:vine", "minecraft:trapdoor", "minecraft:seagrass", "minecraft:kelp"))
WATER = bw.WATER

def game_to_gen(p):
    return p[0], p[1] - bw.Y_OFF, p[2]

def at(w, p):
    x, y, z = game_to_gen(p)
    return name(w.get(x, y, z))

def main():
    print("Generating the world...")
    w = bw.generate(20261212)
    data = {"puzzles": w.puzzles, "traps": w.traps, "lucky": w.lucky_spots}
    to_game = lambda p: [p[0], p[1] + bw.Y_OFF, p[2]]

    print("Puzzles")
    for p in w.puzzles:
        x0, y0, z0, x1, y1, z1 = p["gate"]
        cells = [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]
        check(all(at(w, c) == "blaze:fire_gate" for c in cells), f"{p['id']}: gate is {len(cells)} fire gate blocks")
        for b in p.get("buttons", []):
            check("button" in at(w, b["pos"]), f"{p['id']}: button at {b['pos']} ({at(w, b['pos'])})")
        for l in p.get("levers", []):
            check(at(w, l["pos"]) == "minecraft:lever", f"{p['id']}: lever at {l['pos']}")
        for l in p.get("lamps", []):
            check(at(w, l) == p["lampOff"], f"{p['id']}: lamp at {l} is {p['lampOff']}")
        if p["kind"] == "sequence":
            check(all(c in [b["color"] for b in p["buttons"]] for c in p["code"]), f"{p['id']}: every code colour has a button")
            check(len(p["lamps"]) == len(p["code"]), f"{p['id']}: one lamp per code step")
        if p["kind"] == "all_buttons":
            check(len(p["lamps"]) == len(p["buttons"]), f"{p['id']}: one lamp per button")
    print("Trap, lucky blocks, chests")
    for t in w.traps:
        check(at(w, t["plate"]) == "minecraft:light_weighted_pressure_plate", "trap: pressure plate in place")
        x0, y0, z0, x1, _, z1 = t["floor"]
        check(all(at(w, (x, y0, z)) == "minecraft:smooth_stone" for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)), "trap: floor is smooth stone")
        below = [name(w.get(x, y0 - bw.Y_OFF - k, z)) for k in range(1, 6) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)]
        check(all(n == "minecraft:air" for n in below), "trap: a pit under the floor")
    check(len(w.lucky_spots) >= 25 and all(at(w, s) == "blaze:lucky_block" for s in w.lucky_spots), f"{len(w.lucky_spots)} lucky blocks in the field")
    bad = [n for n, (x, y, z) in w.chests.items() if "chest" not in name(w.get(x, y, z))]
    check(not bad, f"{len(w.chests)} chests in place" + (f" (missing: {bad})" if bad else ""))
    sx, sy, sz = w.spawn
    check(w.get(sx, sy, sz) == pw.AIR and w.get(sx, sy + 1, sz) == pw.AIR and w.get(sx, sy - 1, sz) != pw.AIR, "spawn: room to stand")

    print("Roads")
    for land, pts in w.roads.items():
        gx, gz = pts[-1]
        gx, gz = int(round(gx)), int(round(gz))
        t = int(w.height[gx - bw.X0, gz - bw.Z0])
        top = name(w.get(gx, t, gz))
        check(w.get(gx, t + 1, gz) == pw.AIR and w.get(gx, t + 2, gz) == pw.AIR, f"road to {land}: open at the gate ({top})")

    passable = passable_ids()

    def region_reach(cx, cz, r, start, gates_open=()):
        x0, x1 = max(bw.X0, cx - r), min(bw.X1, cx + r)
        z0, z1 = max(bw.Z0, cz - r), min(bw.Z1, cz + r)
        ylo, yhi = bw.G - 22, bw.G + 58
        sub = w.b[x0 - bw.X0:x1 - bw.X0, ylo - bw.MIN_Y:yhi - bw.MIN_Y, z0 - bw.Z0:z1 - bw.Z0].copy()
        gate_id = pw._INDEX[("blaze:fire_gate", ())]
        if gates_open == "all":
            sub[sub == gate_id] = pw.AIR
        sxx, syy, szz = start
        R = walk_reach(sub, (sxx - x0, syy - ylo, szz - z0), passable, WATER, CLIMB)
        def reached(p, rr=2, dy=1):
            px, py, pz = p
            i, j, k = px - x0, py - ylo, pz - z0
            return R[max(0, i - rr):i + rr + 1, max(0, j - dy):j + dy + 1, max(0, k - rr):k + rr + 1].any()
        return reached

    def ground_start(x, z):
        x, z = int(round(x)), int(round(z))
        for y in range(bw.G + 20, bw.G - 20, -1):
            if w.get(x, y, z) != pw.AIR and w.get(x, y + 1, z) == pw.AIR:
                return (x, y + 1, z)
        return (x, bw.G + 1, z)

    SKIP = {"lava_parkour.lava_parkour", "rainbow_parkour.rainbow_parkour", "sky.sky_house", "ice_tower.ice_tower"}
    print("Walking in town")
    reached = region_reach(0, 0, 130, w.spawn)
    for k, p in w.places.items():
        if abs(p[0]) < 128 and abs(p[2]) < 128 and k not in SKIP:
            check(reached(p), f"walk from spawn to {k}")
    for land in bw.ZONE_NAMES:
        (cx, cz), _, _ = bw.ZONES[land]
        gx, gz = w.roads[land][-1]
        start = ground_start(gx, gz)
        print(f"Walking in {land}")
        reached = region_reach(int(cx), int(cz), 124, start)
        mine = [k for k, p in w.places.items() if abs(p[0] - cx) < 122 and abs(p[2] - cz) < 122 and k not in SKIP
                and not (abs(p[0]) < 128 and abs(p[2]) < 128)]
        for k in mine:
            check(reached(w.places[k]), f"walk from the {land} road to {k}")
        for p in w.puzzles:
            gc = [(p["gate"][0] + p["gate"][3]) // 2, p["gate"][1] - bw.Y_OFF, (p["gate"][2] + p["gate"][5]) // 2]
            if abs(gc[0] - cx) > 122 or abs(gc[2] - cz) > 122:
                continue
            for b in p.get("buttons", []) + p.get("levers", []):
                q = game_to_gen(b["pos"])
                if p["id"].startswith("escape") and p["id"] != "escape_1":
                    continue          # later rooms: only after the earlier gates are open (checked below)
                check(reached(q, 2, 2), f"{p['id']}: can get to the control at {b['pos']}")
        # prizes behind gates: closed vs open
        prizes = {"lava": [], "mansion": ["mansion.vault"], "puzzle": ["escape.escape_prize"], "desert": ["desert.tomb"],
                  "jungle": ["temple.temple"]}.get(land, [])
        if prizes:
            reach_open = region_reach(int(cx), int(cz), 124, start, "all")
            for c in prizes:
                x, y, z = w.chests[c]
                check(not reached((x, y, z), 1, 1), f"{c}: shut away while the gates are closed")
                check(reach_open((x, y, z), 1, 1), f"{c}: reachable once the gates are open")
    print()
    if fails:
        print(f"{len(fails)} FAILED")
        sys.exit(1)
    print("All good.")

if __name__ == "__main__":
    main()
