"""Checks Metropolis (tools/make_metropolis_world.py):

  - every block and block state in the world is a real one (Mojang's block list from bedrock-samples)
  - every chest, bed and sign has its block entity, and no block entity is left without its block
  - the spawn has room to stand and the spawn chest is there
  - you can walk from the front door of every building up the stairs to its top floor and onto the roof
  - you can walk from the street down to both platforms of every subway station, and between the Red and Blue
    Line platforms at Central
  - every subway track is complete from end to end, with a bumper, a brake rail and a button at each end
  - you can walk from the terminal's upper floor along each jet bridge into the plane
  - houses: you can walk from the sidewalk in through the front door (and upstairs, where there is one)
Usage: python3 tests/metropolis_world_test.py [path/to/mojang-blocks.json]
"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import make_metropolis_world as mw

pw = mw.pw
G = mw.G

def walk_reach(b, start, passable_ids, water_id, climb_ids=()):
    """Cells (feet positions) a player can reach on foot from `start`: walk, step up one block, fall any distance,
    swim, climb ladders and scaffolding. Returns a bool array [x, y, z]. (Same rules as the Blaze world test.)"""
    P = np.isin(b, list(passable_ids) + list(climb_ids))
    body = np.zeros_like(P)
    body[:, :-1, :] = P[:, :-1, :] & P[:, 1:, :]
    head2 = np.zeros_like(P)
    head2[:, :-2, :] = body[:, :-2, :] & P[:, 2:, :]
    wet = np.isin(b, [water_id] + list(climb_ids))
    below_solid = np.zeros_like(P)
    below_solid[:, 1:, :] = ~P[:, :-1, :] | wet[:, :-1, :]
    supported = body & (below_solid | wet)
    R = np.zeros_like(P)
    R[start] = True
    def shifts(m):
        out = np.zeros_like(m)
        out[1:, :, :] |= m[:-1, :, :]; out[:-1, :, :] |= m[1:, :, :]
        out[:, :, 1:] |= m[:, :, :-1]; out[:, :, :-1] |= m[:, :, 1:]
        return out
    for _ in range(5000):
        before = int(R.sum())
        st = R & supported
        new = shifts(st) & body
        up = np.zeros_like(R)
        up[:, 1:, :] = shifts(st & head2)[:, :-1, :]
        new |= up & body
        swim = np.zeros_like(R)
        swim[:, 1:, :] = (R & wet)[:, :-1, :]
        new |= swim & body
        down = np.zeros_like(R)
        down[:, :-1, :] = (R & (wet | ~supported))[:, 1:, :]
        new |= down & body
        into = np.zeros_like(R)
        into[:, :-1, :] = R[:, 1:, :]
        new |= into & body & wet
        R |= new
        for _ in range(200):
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

PASS_WORDS = ("carpet", "tulip", "poppy", "dandelion", "allium", "bluet", "daisy", "cornflower", "lily_of", "short_grass",
              "fern", "tall_grass", "deadbush", "snow_layer", "petals", "button", "lever", "pressure_plate", "torch", "rail",
              "rose_bush", "peony", "lilac", "waterlily", "_door", "wall_sign", "standing_sign", "carrots", "potatoes", "wheat")
def passable_ids():
    s = {pw.AIR}
    for i, (n, st) in enumerate(pw.PALETTE):
        if any(wd in n for wd in PASS_WORDS) and "block" not in n and "trapdoor" not in n:
            s.add(i)
    return s
CLIMB = {i for i, (n, st) in enumerate(pw.PALETTE) if n in ("minecraft:ladder", "minecraft:scaffolding", "minecraft:vine")}

def box_reach(w, lo, hi, start, targets):
    """Walk inside the world box lo..hi (inclusive world x, y, z) from start; returns which targets are reached."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    x0, z0, x1, z1 = max(x0, mw.X0), max(z0, mw.Z0), min(x1, mw.X1 - 1), min(z1, mw.Z1 - 1)
    b = w.b[x0 - mw.X0:x1 - mw.X0 + 1, y0 - mw.MIN_Y:y1 - mw.MIN_Y + 1, z0 - mw.Z0:z1 - mw.Z0 + 1]
    rel = lambda p: (p[0] - x0, p[1] - y0, p[2] - z0)
    R = walk_reach(b, rel(start), PASS, mw.WATER, CLIMB)
    out = []
    for t in targets:
        r = rel(t)
        hit = False
        for dx in (-1, 0, 1):              # land on the spot or right next to it
            for dz in (-1, 0, 1):
                for dy in (0, 1, -1):
                    q = (r[0] + dx, r[1] + dy, r[2] + dz)
                    if all(0 <= q[k] < R.shape[k] for k in range(3)) and R[q]:
                        hit = True
        out.append(hit)
    return out

def main():
    mojang = sys.argv[1] if len(sys.argv) > 1 else "/tmp/bedrock-samples/metadata/vanilladata_modules/mojang-blocks.json"
    print("Generating the world...")
    w = mw.generate(20261213)
    mw.clean_block_entities(w)
    global PASS
    PASS = passable_ids()

    print("Blocks")
    if os.path.exists(mojang):
        d = json.load(open(mojang))
        blocks = {b["name"]: {p["name"] for p in b.get("properties", [])} for b in d["data_items"]}
        props = {p["name"]: p for p in d["block_properties"]}
        bad = []
        for i in np.unique(w.b):
            n, st = pw.PALETTE[int(i)]
            if n not in blocks:
                bad.append(f"{n}: not a block")
                continue
            if set(st) != blocks[n]:
                bad.append(f"{n}: states {sorted(st)} should be {sorted(blocks[n])}")
                continue
            for k, val in st.items():
                p = props[k]
                allowed = [x["value"] for x in p["values"]]
                typ = {"bool": bool, "int": int, "string": str}[p["type"]]
                if type(val) is not typ or val not in allowed:
                    bad.append(f"{n}: {k}={val!r}")
        check(not bad, f"{len(np.unique(w.b))} kinds of block are all real, with real states" + (f": {bad[:12]}" if bad else ""))
    else:
        print("  (skipped: no mojang-blocks.json; fetch it from Mojang/bedrock-samples)")

    print("Block entities")
    kinds = {"chest": 0, "bed": 0, "sign": 0}
    pos = {(x, y, z) for (x, y, z, _) in w.block_entities}
    missing = []
    for i in np.unique(w.b):
        n = name(i)
        k = "chest" if n == "minecraft:chest" else "bed" if n == "minecraft:bed" else "sign" if n.endswith("_sign") else None
        if not k:
            continue
        for (a, y, c) in np.argwhere(w.b == i):
            p = (int(a) + mw.X0, int(y) + mw.MIN_Y, int(c) + mw.Z0)
            kinds[k] += 1
            if p not in pos:
                missing.append((n, p))
    check(not missing, f"{kinds['chest']} chests, {kinds['bed']} bed halves, {kinds['sign']} signs all have their data"
          + (f" (missing {len(missing)}: {missing[:5]})" if missing else ""))

    print("Spawn")
    sx, sy, sz = w.spawn
    check(w.get(sx, sy, sz) == pw.AIR and w.get(sx, sy + 1, sz) == pw.AIR and w.get(sx, sy - 1, sz) != pw.AIR,
          f"room to stand at the spawn {w.spawn}")
    check("spawn" in w.chests, "the spawn chest is there")

    print("Buildings: front door to the roof")
    for t in w.towers:
        if "roof" not in t:
            continue
        (ax, az), (bx, bz) = t["box"]
        lo = (min(ax, bx) - 3, G - 1, min(az, bz) - 3)
        hi = (max(ax, bx) + 3, min(mw.MAX_Y - 1, t["top_y"] + 9), max(az, bz) + 3)
        dx, dz = t["door"]
        start = (dx, t["door_y"], dz)
        if w.get(*start) != pw.AIR:
            check(False, f"{t['name'] or 'building'} at {t['door']}: nothing blocks the front door")
            continue
        targets = [(p[0], y, p[1]) for (p, y) in t["floor_spots"]] + [(t["roof"][0], t["top_y"] + 1, t["roof"][1])]
        got = box_reach(w, lo, hi, start, targets)
        floors_ok = sum(got[:-1])
        check(all(got[:-1]), f"{t['name'] or 'building'} ({t['floors']} floors): front door to every floor "
              f"({floors_ok}/{t['floors']})")
        if w.get(*targets[-1]) == pw.AIR:
            check(got[-1], f"{t['name'] or 'building'}: up the stairs onto the roof")

    print("Subway")
    for (lname, col, axis, c, fy, L, stations) in mw.LINES:
        for (s0, sname) in stations:
            ents = [p for k, p in w.places.items() if k.startswith(f"{lname} {sname} entrance")]
            plat = w.places[f"{lname} {sname} platform"]
            other = (plat[0] - 10, plat[1], plat[2]) if axis == "z" else (plat[0], plat[1], plat[2] + 10)
            if axis == "z":
                lo, hi = (c - 30, fy - 2, s0 - 60), (c + 30, G + 4, s0 + 60)
            else:
                lo, hi = (s0 - 60, fy - 2, c - 30), (s0 + 60, G + 4, c + 30)
            check(len(ents) >= 1, f"{lname} {sname}: {len(ents)} street entrances")
            for e in ents:
                got = box_reach(w, lo, hi, e, [plat, other])
                check(all(got), f"{lname} {sname}: street {e[0]},{e[2]} down to both platforms")
    pr = w.places["Red Line Central platform"]
    pb = w.places["Blue Line Central platform"]
    got = box_reach(w, (-110, G - 30, -10), (10, G + 4, 80), pr, [pb])
    check(all(got), "Central: walk from the Red Line platform to the Blue Line platform")
    for (lname, col, axis, c, fy, L, stations) in mw.LINES:
        s_first, s_last = stations[0][0] - L + 2, stations[-1][0] + L - 2
        rails = 0
        bad = []
        for o in (-2, 2):
            for s in range(s_first, s_last + 1):
                x, z = (c + o, s) if axis == "z" else (s, c - o)
                n = name(w.get(x, fy + 1, z))
                if "rail" not in n:
                    bad.append((x, z, n))
                rails += 1
            for s, ds in ((s_first, -1), (s_last, 1)):
                x, z = (c + o, s) if axis == "z" else (s, c - o)
                bx_, bz_ = (c + o, s + ds) if axis == "z" else (s + ds, c - o)
                ok = name(w.get(x, fy + 1, z)) == "minecraft:golden_rail" and w.get(bx_, fy + 1, bz_) != pw.AIR
                bo = 3 if o > 0 else -3
                ux, uz = (c + bo, s) if axis == "z" else (s, c - bo)
                ok = ok and name(w.get(ux, fy + 1, uz)) == "minecraft:stone_button"
                if not ok:
                    bad.append(("end", x, z))
        check(not bad, f"{lname}: {rails} rails end to end, bumpers, brake rails and buttons at both ends"
              + (f" {bad[:4]}" if bad else ""))

    print("Airport")
    tx0, tx1, tz0, tz1 = mw.TERM
    for i, gz in enumerate(mw.GATES_Z):
        y = G + mw.FH + 1
        start = (tx1 - 3, y, gz - 5)
        got = box_reach(w, (tx1 - 8, G, gz - 12), (tx1 + 60, G + 20, gz + 12), start, [w.places[f"gate {i + 1} plane"]])
        check(w.get(*start) == pw.AIR and all(got), f"gate {i + 1}: along the jet bridge into the plane")

    print("Houses")
    n_ok = n_up = n_up_ok = 0
    for (rect, front) in w.houses:
        x0, x1, z0, z1 = rect
        v, W, D = mw.lot_view(w, rect, front)
        # the sidewalk spot in front of the path, and inside, and upstairs
        lo = (x0 - 8, G - 1, z0 - 8)
        hi = (x1 + 8, G + 16, z1 + 8)
        door_x = None
        for x in range(W):
            for z in range(D):
                if "_door" in name(v.get(x, G + 1, z)):
                    door_x, door_z = x, z
        if door_x is None:
            continue
        sx, sz = v.to_world(door_x, D - 1)
        inside = v.to_world(door_x, door_z - 2)
        targets = [(inside[0], G + 1, inside[1])]
        up = [(x, z) for x in range(W) for z in range(D) if name(v.get(x, G + mw.FH, z)) in ("minecraft:air",)
              and v.get(x, G + mw.FH - 1, z) != pw.AIR and False]
        two = any(name(v.get(x, G + mw.FH + 1, z)) == "minecraft:bed" for x in range(W) for z in range(D))
        if two:
            bx_ = [(x, z) for x in range(W) for z in range(D) if name(v.get(x, G + mw.FH + 1, z)) == "minecraft:bed"][0]
            wx, wz = v.to_world(*bx_)
            targets.append((wx, G + mw.FH + 2, wz))
        got = box_reach(w, lo, hi, (sx, G + 1, sz), targets)
        n_ok += got[0]
        if two:
            n_up += 1
            n_up_ok += got[1]
    check(n_ok == len(w.houses), f"{n_ok}/{len(w.houses)} houses: in through the front door")
    check(n_up_ok == n_up, f"{n_up_ok}/{n_up} two-floor houses: up the stairs to the bedrooms")

    print("People")
    import collections
    bad = [p for p in w.people if not mw.standable(w, *p["p"])]
    check(len(w.people) > 1000 and not bad, f"{len(w.people)} people, each with room to stand at their spot" + (f" (not: {bad[:3]})" if bad else ""))
    ids = [p["id"] for p in w.people]
    check(len(set(ids)) == len(ids) and len({tuple(p["p"]) for p in w.people}) == len(ids), "no two people share an id or a spot")
    roles = collections.Counter(p["role"] for p in w.people)
    for st in w.stations:
        pass
    n_cond = sum(1 for p in w.people if p["role"] == "conductor")
    check(n_cond == len(w.stations), f"a conductor at every subway station ({n_cond}/{len(w.stations)})")
    n_pilot = sum(1 for p in w.people if p["role"] == "pilot" and "Welcome aboard!" in p.get("say", []))
    check(n_pilot == len(mw.GATES_Z), f"a pilot in every plane at the gates ({n_pilot}/{len(mw.GATES_Z)})")
    for (k, role) in (("mayor", "mayor"), ("tellers", "banker"), ("checkout", "shop_green")):
        check(roles[role] >= 1, f"there's a {role}")
    print("  roles: " + ", ".join(f"{r} {n}" for r, n in roles.most_common()))

    print()
    print("FAILED: %d" % len(fails) if fails else "All checks passed.")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
