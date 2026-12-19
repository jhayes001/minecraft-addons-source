"""Checks the Heaven world: every block is a real Bedrock block with real states, every chest/bed/beacon has its block
entity, the spawn is clear, the light beams line up, every parkour jump can be made, and you can walk from the spawn
to everything (castle throne room, Great Tower ladder, Crystal Palace, Garden Island, houses, Training Grounds,
Watchtower bell, both parkour starts). Also writes the script data file.

Usage: python3 tests/heaven_world_test.py [path/to/mojang-blocks.json]
(mojang-blocks.json comes from Mojang/bedrock-samples, metadata/vanilladata_modules)
"""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import make_heaven_world as hw
import metropolis_world_test as mt      # walk_reach and the passable-block rules

pw = hw.pw
# (importing the Metropolis test re-sizes the shared world module for Metropolis; size it back for Heaven)
pw.X0, pw.X1, pw.Z0, pw.Z1, pw.SX, pw.SZ, pw.MAX_Y, pw.H = hw.X0, hw.X1, hw.Z0, hw.Z1, hw.SX, hw.SZ, hw.MAX_Y, hw.H
fails = []


def check(ok, msg):
    print(("  ok  " if ok else "  FAIL") + "  " + msg)
    if not ok:
        fails.append(msg)


def name(i):
    return pw.PALETTE[int(i)][0]


def reach(w, lo, hi, start, targets):
    mt.mw.X0, mt.mw.X1, mt.mw.Z0, mt.mw.Z1, mt.mw.MIN_Y, mt.mw.WATER = hw.X0, hw.X1, hw.Z0, hw.Z1, hw.MIN_Y, hw.WATER
    mt.PASS = mt.passable_ids()
    mt.CLIMB = {i for i, (n, st) in enumerate(pw.PALETTE) if n in ("minecraft:ladder", "minecraft:scaffolding", "minecraft:vine")}
    return mt.box_reach(w, lo, hi, start, targets)


def main():
    mojang = sys.argv[1] if len(sys.argv) > 1 else "/tmp/mojang-blocks.json"
    print("Generating the world...")
    w = hw.generate(20261217)
    hw.clean_block_entities(w)
    mt.PASS = mt.passable_ids()

    print("Blocks")
    if os.path.exists(mojang):
        d = json.load(open(mojang))
        blocks = {b["name"]: {p["name"] for p in b.get("properties", [])} for b in d["data_items"]}
        props = {p["name"]: p for p in d["block_properties"]}
        bad = []
        for i in np.unique(w.b):
            n, st = pw.PALETTE[int(i)]
            if n not in blocks:
                bad.append(f"{n}: not a block"); continue
            if set(st) != blocks[n]:
                bad.append(f"{n}: states {sorted(st)} should be {sorted(blocks[n])}"); continue
            for k, val in st.items():
                p = props[k]
                allowed = [x["value"] for x in p["values"]]
                typ = {"bool": bool, "int": int, "string": str}[p["type"]]
                if type(val) is not typ or val not in allowed:
                    bad.append(f"{n}: {k}={val!r}")
        check(not bad, f"{len(np.unique(w.b))} kinds of block are all real, with real states" + (f": {bad[:12]}" if bad else ""))
    else:
        print("  (skipped: no mojang-blocks.json)")

    print("Block entities")
    pos = {(x, y, z) for (x, y, z, _) in w.block_entities}
    missing = []
    for kind in ("minecraft:chest", "minecraft:bed", "minecraft:beacon"):
        ids = [i for i, (n, _) in enumerate(pw.PALETTE) if n == kind]
        for (a, y, c) in np.argwhere(np.isin(w.b, ids)):
            p = (int(a) + hw.X0, int(y) + hw.MIN_Y, int(c) + hw.Z0)
            if p not in pos:
                missing.append((kind, p))
    check(not missing, f"{len(pos)} chests, beds and beacons all have their block entity" + (f": {missing[:5]}" if missing else ""))
    check(len(w.chests) >= 16, f"{len(w.chests)} treasure chests: {sorted(w.chests)}")

    print("Spawn")
    sx, sy, sz = hw.SPAWN
    check(w.get(sx, sy, sz) == hw.AIR and w.get(sx, sy + 1, sz) == hw.AIR and w.get(sx, sy - 1, sz) != hw.AIR,
          f"spawn {sx, sy + hw.Y_OFF, sz} (game y) is clear with ground under it, in Heaven")

    print("Light beams")
    bx, by, bz = hw.BEAM_UP_PAD
    check(name(w.get(bx, by - 1, bz)) == "minecraft:beacon", "the Earth pad is the beacon")
    col = [name(w.get(bx, y, bz)) for y in range(by, hw.SURF + 1)]
    blocked = [n for n in col if n not in ("minecraft:air", "minecraft:yellow_stained_glass")]
    check(not blocked, "the beacon's beam goes straight up through Heaven (only air and yellow glass)" + (f": {blocked[:4]}" if blocked else ""))
    above = [name(w.get(bx, y, bz)) for y in range(hw.HY, hw.MAX_Y)]
    check(all(n == "minecraft:air" for n in above), "nothing over the Heaven pad blocks the beam")
    pyramid = [name(w.get(bx + a, hw.G - 1, bz + c)) for a in (-1, 0, 1) for c in (-1, 0, 1)]
    check(all(n == "minecraft:gold_block" for n in pyramid), "a gold base under the beacon")
    for b in w.beams:
        for key in ("pad", "to"):
            x, y, z = b[key]
            ok = w.get(x, y, z) in mt.PASS and w.get(x, y + 1, z) == hw.AIR and w.get(x, y - 1, z) not in mt.PASS
            check(ok, f"beam {key} at {x, y + hw.Y_OFF, z} is a clear spot to stand")

    print("Parkour")
    check(not hw.check_courses(w), "every jump in Cloud Hop (2 blocks of air at most) and Halo Climb (3) can be made")
    plate = [i for i, (n, _) in enumerate(pw.PALETTE) if n == "minecraft:light_weighted_pressure_plate"]
    for c in w.courses:
        spots = [c.start] + c.checkpoints + [c.finish]
        on = all(int(w.get(*p)) in plate and w.get(p[0], p[1] - 1, p[2]) not in mt.PASS for p in spots)
        check(on, f"{c.name}: gold plates on start, {len(c.checkpoints)} checkpoints and finish")
    hop = w.courses[1]
    # head room: nothing solid over a pad (3 blocks) or over the gap you jump across (4 blocks, for the jump's arc)
    solid = lambda x, y, z: w.get(x, y, z) not in mt.PASS
    blocked = []
    for c in w.courses:
        if c.name == "Training Grounds":
            continue
        for a, b in zip(c.pads, c.pads[1:]):
            top = max(a[2], b[2])
            xs = range(min(a[0], b[0]), max(a[0] + a[3], b[0] + b[3]))
            zs = range(min(a[1], b[1]), max(a[1] + a[3], b[1] + b[3]))
            for (px, pz, py, sz) in (a, b):
                for x in range(px, px + sz):
                    for z in range(pz, pz + sz):
                        for y in range(py + 1, py + 4):
                            if solid(x, y, z):
                                blocked.append((c.name, (x, y + hw.Y_OFF, z)))
            # the strip straight between the pads' centres
            ax, az = a[0] + a[3] / 2, a[1] + a[3] / 2
            bx, bz = b[0] + b[3] / 2, b[1] + b[3] / 2
            for t in [k / 12 for k in range(13)]:
                x, z = int(math.floor(ax + (bx - ax) * t)), int(math.floor(az + (bz - az) * t))
                for y in range(top + 1, top + 5):
                    if solid(x, y, z) and not any(px <= x < px + sz and pz <= z < pz + sz and y <= py for (px, pz, py, sz) in (a, b)):
                        blocked.append((c.name, (x, y + hw.Y_OFF, z)))
    check(not blocked, "nothing in the way of any parkour jump (head room over pads and gaps)" + (f": {sorted(set(blocked))[:6]}" if blocked else ""))

    print("Flight School")
    for f in w.flights:
        d0 = f["deck"]
        pts = [(d0[0], d0[1] + 1.5, d0[2])] + list(f["rings"])
        bad, ratios = [], []
        for a, b in zip(pts, pts[1:]):
            L = math.hypot(b[0] - a[0], b[2] - a[2])
            drop = a[1] - b[1]
            ratios.append(L / max(drop, 0.1))
            for k in range(1, 40):
                t = k / 40
                x, y, z = (a[i] + (b[i] - a[i]) * t for i in range(3))
                for dx, dy, dz in ((0, 0, 0), (0, 1, 0)):
                    if solid(int(math.floor(x + 0.5)) + dx, int(math.floor(y)) + dy, int(math.floor(z + 0.5)) + dz):
                        bad.append((int(x), int(y) + hw.Y_OFF, int(z)))
        check(not bad, f"{f['name']}: {len(f['rings'])} rings, the flight line from the deck through every ring is clear" + (f": {bad[:4]}" if bad else ""))
        check(min(ratios[1:]) >= 5 and ratios[0] >= 3, f"{f['name']}: a short drop off the deck to the first ring "
              f"({ratios[0]:.1f} forward per block down), then a gentle glide, 5+ (lowest {min(ratios[1:]):.1f})")
        lx, ly, lz = f["landing"]
        check(w.get(lx, ly - 1, lz) not in mt.PASS and w.get(lx, ly, lz) in mt.PASS, f"{f['name']}: a landing spot at the end")

    print("Walking round Heaven from the spawn")
    targets = {
        "castle throne": (0, hw.HY + 3, -90), "Great Tower treasure": (0, hw.HY + 20, -83),
        "Crystal Throne": (hw.PALACE[0], hw.HY + 1, hw.PALACE[1] - 8), "Garden Island": (hw.GARDEN[0] - 22, hw.HY, hw.GARDEN[1]), "Tree of Light": (hw.GARDEN[0] + 4, hw.HY, hw.GARDEN[1] - 8),
        "a house upstairs": (40, hw.HY + 5, 45), "Training start": w.courses[0].start, "Training finish": w.courses[0].finish,
        "Watchtower bell": (w.bell[0], w.bell[1] - 1, w.bell[2] - 1), "Cloud Hop start": hop.start,
        "Halo Climb start": w.courses[2].start, "music pavilion": (50, hw.HY + 1, 84),
        "Hall of Angels": (0, hw.HY, -200), "Sunrise Throne": (0, hw.HY + 2, -289 + 1), "Sunrise dome treasure": (2, hw.HY + 25, -275),
        "Flight School beam pads": (hw.TOWER[0] - 2, hw.HY, hw.TOWER[1] + 8), "Flight School top (ladder)": (hw.TOWER[0] - 8, hw.HY + 44, hw.TOWER[1]),
        "practice landing": (-58, hw.HY, hw.TOWER[1]), "stables": (70, hw.HY, -226), "observatory": (116, hw.HY, -266),
        "village house upstairs": (142, hw.HY + 5, 121), "Golden Arena floor": (190, hw.HY, 192), "village fountain": (140, hw.HY, 146),
    }
    lo, hi = (-150, hw.SURF - 6, -330), (260, hw.HY + 48, 240)
    start = (hw.SPAWN[0], hw.SPAWN[1], hw.SPAWN[2])
    res = reach(w, lo, hi, start, list(targets.values()))
    for (k, p), ok in zip(targets.items(), res):
        check(ok, f"walk to the {k} {p[0], p[1] + hw.Y_OFF, p[2]}")

    print("Add-on data")
    with open(os.path.join(hw.ADDONS, "AngelGuard_BP", "scripts", "heaven_data.js"), "w") as f:
        f.write(hw.heaven_data_js(w))
    check(len(w.spots) > 100, f"{len(w.spots)} open spots on Heaven's ground where the Gloom can climb through")

    print(f"\n{len(fails)} FAILED" if fails else "\nAll good.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
