"""Builds "Metropolis", a ready-to-play Bedrock world (.mcworld): a big city to explore.

City plan (the way most American cities grew):

  Downtown      a 7 x 7 grid of city blocks (like Manhattan or Chicago). The tallest skyscrapers stand in the middle
                round Town Hall, and the buildings get lower toward the edge. Main Street (north-south) and Central
                Avenue (east-west) are wide boulevards with planted medians; the other streets have two lanes,
                sidewalks, crosswalks, street lights and traffic lights.
  Greenbelt     a ring of trees round downtown, then the Beltway, a wide ring road.
  Suburbs       north, west and south of the Beltway: curving streets and cul-de-sacs lined with houses, plus parks.
  Airport       east of the Beltway, at the end of Central Avenue: runway, taxiway, terminal, control tower, hangar.
  Subway        the Red Line under Main Street and the Blue Line under Central Avenue (out to the airport), with
                stations, platforms and stairs up to the street. Ride a minecart from one end of a line to the other.

Every skyscraper can be explored floor by floor: a stairwell and a scaffolding "elevator" (jump to go up, sneak to go
down) in the middle, and offices, apartments, hotel rooms, restaurants and observation decks on the floors.

Play notes (level.dat): Survival, Peaceful, no fall damage, keep inventory, coordinates shown.
Reuses the world writer and block helpers from make_princess_world.py / make_blaze_world.py.
Usage: python3 tools/make_metropolis_world.py [--seed N] [--out dist] [--no-world]
"""
import argparse, json, math, os, random, shutil, struct, sys, tempfile, time, zipfile
import numpy as np
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_princess_world as pw
import make_floating_world as fw
import make_blaze_world as bw          # (sets pw's bounds for its own world on import; we set ours below)
from make_floating_world import B, S, I, STR, C, nbt

WORLD_NAME = "Metropolis"
# The built area: x, z in [-512, 512). Generator frame: grass at y G = -61 (y 35 in the game).
pw.X0, pw.X1, pw.Z0, pw.Z1 = -512, 512, -512, 512
pw.SX, pw.SZ = pw.X1 - pw.X0, pw.Z1 - pw.Z0
pw.MAX_Y = 128                         # game y 224: room for the tallest towers
pw.H = pw.MAX_Y - pw.MIN_Y
for _m in (bw,):
    _m.X0, _m.X1, _m.Z0, _m.Z1, _m.SX, _m.SZ, _m.H = pw.X0, pw.X1, pw.Z0, pw.Z1, pw.SX, pw.SZ, pw.H
X0, X1, Z0, Z1, SX, SZ = pw.X0, pw.X1, pw.Z0, pw.Z1, pw.SX, pw.SZ
MIN_Y, MAX_Y, H, Y_OFF = pw.MIN_Y, pw.MAX_Y, pw.H, pw.Y_OFF
G = pw.GROUND
blk, World, View, AIR = pw.blk, pw.World, pw.View, pw.AIR
fill, shell = bw.fill, bw.shell

# ---------------------------------------------------------------- blocks
cc, wool, carpet, sglass, terra = bw.cc, bw.wool, bw.carpet, bw.sglass, bw.terra
def pane(c=None): return blk(c + "_stained_glass_pane") if c else blk("glass_pane")
def slab(name, top=False): return blk(name, **{"minecraft:vertical_half": "top" if top else "bottom"})
def stairs(name): return [blk(name, upside_down_bit=False, weirdo_direction=d) for d in range(4)]
def stairs_ud(name): return [blk(name, upside_down_bit=True, weirdo_direction=d) for d in range(4)]
STONE, DIRT, GRASS, SAND, GRAVEL = pw.STONE, pw.DIRT, pw.GRASS, bw.SAND, pw.GRAVEL
WATER, BEDROCK = pw.WATER, pw.BEDROCK
ASPHALT = cc("gray")
SIDEWALK = blk("smooth_stone")
CURB = blk("polished_andesite")
WHITE_C, YELLOW_C, BLACK_C, RED_C = cc("white"), cc("yellow"), cc("black"), cc("red")
GLASS = blk("glass")
SEA_LANTERN, GLOWSTONE, SHROOMLIGHT = pw.SEA_LANTERN, pw.GLOWSTONE, pw.SHROOMLIGHT
OCHRE, VERDANT, PEARL = pw.OCHRE_FROG, pw.VERDANT_FROG, pw.PEARL_FROG
LANTERN, HANG_LANTERN = pw.LANTERN, pw.HANGING_LANTERN
IRON_BARS, IRON_BLOCK, GOLD, DIAMOND, EMERALD = pw.IRON_BARS, pw.IRON_BLOCK, pw.GOLD, bw.DIAMOND, bw.EMERALD
QUARTZ, SMOOTH_QUARTZ, QPILLAR, CHISELED_Q = bw.QUARTZ, bw.SMOOTH_QUARTZ, bw.QPILLAR, bw.CHISELED_Q
QSTAIRS = pw.QSTAIRS
STONE_BRICKS, SB_STAIRS = pw.STONE_BRICKS, pw.SB_STAIRS
BRICKS = blk("brick_block")
BRICK_STAIRS = stairs("brick_stairs")
POL_ANDESITE, SMOOTH_STONE = bw.POL_ANDESITE, bw.SMOOTH_STONE
SANDSTONE, CUT_SANDSTONE, SMOOTH_SANDSTONE = bw.SANDSTONE, bw.CUT_SANDSTONE, bw.SMOOTH_SANDSTONE
DEEPSLATE_TILES, POL_DEEPSLATE = pw.DEEPSLATE_TILES, pw.POLISHED_DEEPSLATE
POL_BLACKSTONE = pw.POLISHED_BLACKSTONE
OAK_LOG, OAK_LEAVES, OAK_PLANKS, OAK_FENCE = pw.OAK_LOG, pw.OAK_LEAVES, blk("oak_planks"), pw.OAK_FENCE
SPRUCE_LOG, SPRUCE_LEAVES, SPRUCE_PLANKS, SPRUCE_FENCE = pw.SPRUCE_LOG, pw.SPRUCE_LEAVES, pw.SPRUCE_PLANKS, pw.SPRUCE_FENCE
BIRCH_LOG, BIRCH_LEAVES, BIRCH_PLANKS, BIRCH_FENCE = bw.BIRCH_LOG, bw.BIRCH_LEAVES, pw.BIRCH_PLANKS, pw.BIRCH_FENCE
DARK_OAK_LOG, DARK_OAK_LEAVES, DARK_OAK_PLANKS, DARK_OAK_FENCE = pw.DARK_OAK_LOG, pw.DARK_OAK_LEAVES, pw.DARK_OAK_PLANKS, pw.DARK_OAK_FENCE
CHERRY_LOG, CHERRY_LEAVES = pw.CHERRY_LOG, pw.CHERRY_LEAVES
OAK_STAIRS, SPRUCE_STAIRS, DARK_OAK_STAIRS = stairs("oak_stairs"), stairs("spruce_stairs"), stairs("dark_oak_stairs")
BIRCH_STAIRS = stairs("birch_stairs")
DEEPSLATE_STAIRS = stairs("deepslate_tile_stairs")
SHORT_GRASS, FLOWERS, POPPY, DANDELION = pw.SHORT_GRASS, pw.FLOWERS, pw.POPPY, pw.DANDELION
LILY_PAD = pw.LILY_PAD
BOOKSHELF, CRAFTING = pw.BOOKSHELF, pw.CRAFTING
BARREL, CAULDRON, BREWING = pw.BARREL, pw.CAULDRON, pw.BREWING
SMOKER = blk("smoker", **{"minecraft:cardinal_direction": "south"})
FURNACE = blk("furnace", **{"minecraft:cardinal_direction": "south"})
JUKEBOX = blk("jukebox")
FLOWER_POT = bw.FLOWER_POT
CAKE = pw.CAKE
HAY, MELON = pw.HAY, bw.MELON
PUMPKIN = pw.PUMPKIN["south"]
BONE = pw.BONE
AMETHYST = pw.AMETHYST
PACKED_ICE = pw.PACKED_ICE
SCAFFOLD = blk("scaffolding", stability=0, stability_check=False)
LADDERS = pw.LADDERS                 # facing_direction 2..5
CHAIN = pw.CHAIN
END_ROD = pw.END_ROD_UP
LIGHTNING_ROD = blk("lightning_rod", facing_direction=1)
HONEYCOMB = blk("honeycomb_block")
TARGET = pw.TARGET
REDSTONE_BLOCK = bw.REDSTONE_BLOCK
RAIL = {d: blk("rail", rail_direction=d) for d in (0, 1)}               # 0 north-south, 1 east-west
POWERED = {d: blk("golden_rail", rail_direction=d, rail_data_bit=True) for d in (0, 1)}
UNPOWERED = {d: blk("golden_rail", rail_direction=d, rail_data_bit=False) for d in (0, 1)}
BUTTON_UP = blk("stone_button", button_pressed_bit=False, facing_direction=1)
BELL = blk("bell", attachment="standing", direction=0, toggle_bit=False)
LECTERN = blk("lectern", powered_bit=False, **{"minecraft:cardinal_direction": "south"})
ANVIL = pw.ANVIL
DOOR_NAMES = ("wooden_door", "spruce_door", "birch_door", "dark_oak_door", "iron_door")
# Doors: cardinal_direction comes from the old door "direction" number (a quarter turn off everything else).
# "east" is a door shut across a north-south doorway (one you walk through going north or south);
# "south" is shut across an east-west doorway.
def door(name, across="z"):
    d = "east" if across == "z" else "south"
    return tuple(blk(name, door_hinge_bit=False, open_bit=False, upper_block_bit=top,
                     **{"minecraft:cardinal_direction": d}) for top in (False, True))
DOORS = {(n, a): door(n, a) for n in DOOR_NAMES for a in ("z", "x")}
DOOR_IDS = {i for pair in DOORS.values() for i in pair}

# ---------------------------------------------------------------- the plan
PITCH = 64
CELLS = range(-3, 4)
GRID_LINES = [-224, -160, -96, -32, 32, 96, 160, 224]       # downtown streets (x = c and z = c)
CITY_EDGE = 231
MAIN_X = -32                     # Main Street (north-south)
CENTRAL_Z = 32                   # Central Avenue (east-west)
BELT = 272                       # the Beltway's centre line (|x| or |z|)
AIRPORT = (284, 511, -300, 300)  # x0, x1, z0, z1
ZONE_DOWNTOWN, ZONE_GREEN, ZONE_SUBURB, ZONE_AIRPORT, ZONE_PARK = 0, 1, 2, 3, 4

class Road:
    """A street: a centre polyline, half width (asphalt to the outside of the sidewalk), its asphalt half width,
    an optional planted median, and whether it gets lane lines (straight roads only)."""
    def __init__(self, pts, hw, road_hw, median=0, kind="local", axis=None, name=""):
        self.pts, self.hw, self.road_hw, self.median, self.kind, self.axis, self.name = pts, hw, road_hw, median, kind, axis, name

def street_hw(c):
    """Half width of a downtown street line."""
    return 10 if c in (MAIN_X, CENTRAL_Z) else 7

def wavy(a, b, amp, waves, phase, step=2.0):
    """Points from a to b with a gentle sideways wiggle (amp blocks, `waves` half-waves)."""
    (ax, az), (bx, bz) = a, b
    L = math.hypot(bx - ax, bz - az)
    ux, uz = (bx - ax) / L, (bz - az) / L
    nx, nz = -uz, ux
    pts = []
    n = max(2, int(L / step))
    for i in range(n + 1):
        t = i / n
        o = amp * math.sin(math.pi * waves * t + phase) * math.sin(math.pi * t)
        pts.append((ax + (bx - ax) * t + nx * o, az + (bz - az) * t + nz * o))
    return pts

def ring_path(r, r_corner, east_open=True, amp=0.0, seed=0, step=2.0):
    """A rounded-square ring at distance r round the city. With east_open it starts at the east edge north of
    the airport, goes west, south, then east again (a 'C' that leaves the airport alone)."""
    rng = random.Random(seed)
    E = X1 - 6
    pts = [(E, -r)]
    def line(a, b):
        return wavy(a, b, amp, rng.choice((3, 4, 5)), rng.uniform(0, 6.28), step)[1:]
    def arc(cx, cz, a0, a1):
        out = []
        n = max(4, int(abs(a1 - a0) * r_corner / step))
        for i in range(1, n + 1):
            a = a0 + (a1 - a0) * i / n
            out.append((cx + math.cos(a) * r_corner, cz + math.sin(a) * r_corner))
        return out
    c = r - r_corner
    pts += line((E, -r), (-c, -r))
    pts += arc(-c, -c, -math.pi / 2, -math.pi)
    pts += line((-r, -c), (-r, c))
    pts += arc(-c, c, math.pi, math.pi / 2)
    pts += line((-c, r), (E, r))
    return pts

def resample(pts, step=1.0):
    out = [pts[0]]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(L / step))
        for i in range(1, n + 1):
            out.append((ax + (bx - ax) * i / n, az + (bz - az) * i / n))
    return out

def plan_city(w):
    """Every road, the zones, the parks and the airport."""
    rng = random.Random(w.seed + 1)
    roads = []
    # downtown grid (each line runs the length of downtown)
    for c in GRID_LINES:
        hw = street_hw(c)
        rh = hw - 3
        med = 1 if hw == 10 else 0
        name_x = "Main Street" if c == MAIN_X else ""
        name_z = "Central Avenue" if c == CENTRAL_Z else ""
        roads.append(Road([(c, -CITY_EDGE), (c, CITY_EDGE)], hw, rh, med, "city", "z", name_x))
        roads.append(Road([(-CITY_EDGE, c), (CITY_EDGE, c)], hw, rh, med, "city", "x", name_z))
    # the Beltway (a square ring with a median), and the arterials out to the edges
    B_ = BELT
    for a, b, axis in (((-B_ - 10, -B_), (B_ + 10, -B_), "x"), ((-B_ - 10, B_), (B_ + 10, B_), "x"),
                       ((-B_, -B_ - 10), (-B_, B_ + 10), "z"), ((B_, -B_ - 10), (B_, B_ + 10), "z")):
        roads.append(Road([a, b], 10, 7, 1, "belt", axis, "Beltway"))
    for a, b, axis, nm in ((( MAIN_X, -CITY_EDGE), (MAIN_X, Z0 + 2), "z", "Main Street"),
                           ((MAIN_X, CITY_EDGE), (MAIN_X, Z1 - 3), "z", "Main Street"),
                           ((-CITY_EDGE, CENTRAL_Z), (X0 + 2, CENTRAL_Z), "x", "Central Avenue"),
                           ((CITY_EDGE, CENTRAL_Z), (AIRPORT[0] + 22, CENTRAL_Z), "x", "Airport Road")):
        roads.append(Road([a, b], 7, 4, 0, "arterial", axis, nm))
    # suburbs: two winding rings (a 'C' round the city, open on the airport side)
    ring_a = ring_path(352, 46, amp=7, seed=w.seed + 11)
    ring_b = ring_path(448, 52, amp=6, seed=w.seed + 12)
    roads.append(Road(ring_a, 5, 3, 0, "local", None, "Maple Drive"))
    roads.append(Road(ring_b, 5, 3, 0, "local", None, "Oak Lane"))
    w.rings = (resample(ring_a, 1.0), resample(ring_b, 1.0))
    w.culdesacs = []
    # radial streets: some join the two rings, some are cul-de-sacs
    def ring_point(ring, s):
        p = ring[int(s) % len(ring)]
        q = ring[min(len(ring) - 1, int(s) + 2)]
        tx, tz = q[0] - p[0], q[1] - p[1]
        L = math.hypot(tx, tz) or 1
        return p, (tx / L, tz / L)
    ra, rb = w.rings
    keep_out = [(MAIN_X, None), (None, CENTRAL_Z)]
    def near_arterial(x, z):
        return abs(x - MAIN_X) < 40 or (abs(z - CENTRAL_Z) < 40 and x < 0)
    def on_corner(x, z):
        return abs(abs(x) - abs(z)) < 70 and abs(x) > 250 and abs(z) > 250
    s = 30.0
    k = 0
    while s < len(ra) - 30:
        p, t = ring_point(ra, s)
        if near_arterial(*p) or on_corner(*p) or p[0] > X1 - 30:
            s += 8
            continue
        # outward normal: away from the city centre
        nx, nz = -t[1], t[0]
        if nx * p[0] + nz * p[1] < 0:
            nx, nz = -nx, -nz
        kind = k % 3
        if kind == 0:     # through street to ring B
            q = (p[0] + nx * 96, p[1] + nz * 96)
            pts = wavy(p, q, 6, 2, rng.uniform(0, 6), 2.0)
            roads.append(Road(pts, 5, 3, 0, "local"))
        elif kind == 1:   # cul-de-sac in toward the Beltway
            q = (p[0] - nx * 54, p[1] - nz * 54)
            pts = wavy(p, q, 4, 1, rng.uniform(0, 6), 2.0)
            roads.append(Road(pts, 5, 3, 0, "local"))
            w.culdesacs.append((q, (-nx, -nz)))
        else:             # cul-de-sac out from ring B toward the edge
            p2 = (p[0] + nx * 96, p[1] + nz * 96)
            q = (p[0] + nx * 146, p[1] + nz * 146)
            if X0 + 12 < q[0] < X1 - 12 and Z0 + 12 < q[1] < Z1 - 12:
                pts = wavy(p2, q, 3, 1, rng.uniform(0, 6), 2.0)
                roads.append(Road(pts, 5, 3, 0, "local"))
                w.culdesacs.append((q, (nx, nz)))
        k += 1
        s += rng.uniform(48, 64)
    w.roads = roads
    rasterize_roads(w)
    plan_zones(w)

def rasterize_roads(w):
    """Per-cell road surface: 0 none, 1 asphalt, 2 sidewalk, 3 median, 4 yellow line, 5 white line."""
    surf = np.zeros((SX, SZ), np.uint8)
    dist_any = np.full((SX, SZ), 1e9, np.float32)       # distance to the nearest road's centre / its asphalt
    asphalt_of = []          # per road: bool mask of its asphalt (in a bbox)
    w.road_index = np.full((SX, SZ), -1, np.int16)
    infos = []
    for ri, r in enumerate(w.roads):
        pts = resample(r.pts, 0.5)
        xs = np.array([p[0] for p in pts]); zs = np.array([p[1] for p in pts])
        pad = r.hw + 3
        bx0, bx1 = max(X0, int(xs.min()) - pad), min(X1, int(xs.max()) + pad + 1)
        bz0, bz1 = max(Z0, int(zs.min()) - pad), min(Z1, int(zs.max()) + pad + 1)
        m = np.zeros((bx1 - bx0, bz1 - bz0), bool)
        ix = np.clip(np.round(xs).astype(int) - bx0, 0, bx1 - bx0 - 1)
        iz = np.clip(np.round(zs).astype(int) - bz0, 0, bz1 - bz0 - 1)
        m[ix, iz] = True
        d = ndimage.distance_transform_edt(~m)
        if r.axis is not None:          # straight roads: exact distance
            X = np.arange(bx0, bx1)[:, None] + 0.0 * np.arange(bz0, bz1)[None, :]
            Z = np.arange(bz0, bz1)[None, :] + 0.0 * np.arange(bx0, bx1)[:, None]
            if r.axis == "z":
                c = r.pts[0][0]
                lo, hi = min(r.pts[0][1], r.pts[1][1]), max(r.pts[0][1], r.pts[1][1])
                d = np.where((Z >= lo - 0.5) & (Z <= hi + 0.5), np.abs(X - c), 1e9)
            else:
                c = r.pts[0][1]
                lo, hi = min(r.pts[0][0], r.pts[1][0]), max(r.pts[0][0], r.pts[1][0])
                d = np.where((X >= lo - 0.5) & (X <= hi + 0.5), np.abs(Z - c), 1e9)
        infos.append((r, (bx0, bx1, bz0, bz1), d))
    # asphalt everywhere first, so medians and lines can avoid other roads' crossings
    asphalt = np.zeros((SX, SZ), bool)
    footprint = np.zeros((SX, SZ), bool)
    for ri, (r, (bx0, bx1, bz0, bz1), d) in enumerate(infos):
        sl = (slice(bx0 - X0, bx1 - X0), slice(bz0 - Z0, bz1 - Z0))
        asphalt[sl] |= d <= r.road_hw + 0.5
        footprint[sl] |= d <= r.hw + 0.5
        sub = w.road_index[sl]
        sub[(d <= r.hw + 0.5) & (sub < 0)] = ri
    surf[footprint] = 2
    surf[asphalt] = 1
    w.asphalt = asphalt
    # medians, centre lines and lane lines: only away from other roads' asphalt
    for ri, (r, (bx0, bx1, bz0, bz1), d) in enumerate(infos):
        sl = (slice(bx0 - X0, bx1 - X0), slice(bz0 - Z0, bz1 - Z0))
        other = np.zeros((bx1 - bx0, bz1 - bz0), bool)
        for rj, (r2, (cx0, cx1, cz0, cz1), d2) in enumerate(infos):
            if rj == ri or cx1 <= bx0 or cx0 >= bx1 or cz1 <= bz0 or cz0 >= bz1:
                continue
            ox0, ox1, oz0, oz1 = max(bx0, cx0), min(bx1, cx1), max(bz0, cz0), min(bz1, cz1)
            a = d2[ox0 - cx0:ox1 - cx0, oz0 - cz0:oz1 - cz0] <= r2.hw + 0.5
            other[ox0 - bx0:ox1 - bx0, oz0 - bz0:oz1 - bz0] |= a
        sub = surf[sl]
        if r.axis is not None:
            along = (np.arange(bz0, bz1)[None, :] + 0 * np.arange(bx0, bx1)[:, None]) if r.axis == "z" else \
                    (np.arange(bx0, bx1)[:, None] + 0 * np.arange(bz0, bz1)[None, :])
            dash = (along // 3) % 2 == 0
        if r.median:
            sub[(d <= r.median + 0.5) & ~other] = 3
            if r.axis is not None:
                lane = (np.abs(d - (r.road_hw + r.median + 1) / 2 - 0.5) < 0.5) & dash & ~other
                sub[lane & (sub == 1)] = 5
        elif r.kind in ("city", "arterial") and r.axis is not None:
            sub[(d < 0.5) & ~other & (sub == 1)] = 4
        # crosswalks: stripes on this road's asphalt just before the other roads
        if r.kind == "city":
            near = np.zeros_like(other)
            for rj, (r2, (cx0, cx1, cz0, cz1), d2) in enumerate(infos):
                if rj == ri or r2.kind not in ("city", "belt") or cx1 <= bx0 or cx0 >= bx1 or cz1 <= bz0 or cz0 >= bz1:
                    continue
                ox0, ox1, oz0, oz1 = max(bx0, cx0), min(bx1, cx1), max(bz0, cz0), min(bz1, cz1)
                dd = d2[ox0 - cx0:ox1 - cx0, oz0 - cz0:oz1 - cz0]
                near[ox0 - bx0:ox1 - bx0, oz0 - bz0:oz1 - bz0] |= (dd > r2.hw + 0.5) & (dd <= r2.hw + 4.5)
            across = (np.arange(bx0, bx1)[:, None] + 0 * np.arange(bz0, bz1)[None, :]) if r.axis == "z" else \
                     (np.arange(bz0, bz1)[None, :] + 0 * np.arange(bx0, bx1)[:, None])
            cw = near & (d <= r.road_hw + 0.5) & (across % 2 == 0)
            sub[cw] = 5
        surf[sl] = sub
    w.surf = surf
    w.road_foot = footprint

def plan_zones(w):
    xs, zs = np.arange(X0, X1), np.arange(Z0, Z1)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    zone = np.full((SX, SZ), ZONE_SUBURB, np.int8)
    m = np.maximum(np.abs(X), np.abs(Z))
    zone[m <= BELT + 10] = ZONE_GREEN
    zone[(np.abs(X) <= CITY_EDGE) & (np.abs(Z) <= CITY_EDGE)] = ZONE_DOWNTOWN
    ax0, ax1, az0, az1 = AIRPORT
    zone[(X >= ax0) & (Z >= az0) & (Z <= az1)] = ZONE_AIRPORT
    w.zone = zone
    w.X, w.Z = X, Z
    # parks in the suburbs: (centre, half sizes, name)
    w.parks = [((-180, -400), (70, 34), "Maple Park"), ((150, 400), (80, 38), "Lakeside Park"),
               ((-400, -120), (34, 62), "Sunset Park")]
    for (cx, cz), (hx, hz), _ in w.parks:
        pm = (np.abs(X - cx) <= hx) & (np.abs(Z - cz) <= hz)
        zone[pm & (zone == ZONE_SUBURB)] = ZONE_PARK
    w.occupied = np.zeros((SX, SZ), bool)       # lots taken by buildings (suburbs)
    w.reserved = np.zeros((SX, SZ), bool)       # subway entrances and other things houses must leave alone

def cell_rect(i, j):
    """Inside of downtown block (i, j): x0, x1, z0, z1 inclusive (between the sidewalks)."""
    def lo(c): return c + street_hw(c) + 1
    def hi(c): return c - street_hw(c) - 1
    xa, xb = i * PITCH - 32, i * PITCH + 32
    za, zb = j * PITCH - 32, j * PITCH + 32
    return lo(xa), hi(xb), lo(za), hi(zb)

# ---------------------------------------------------------------- ground
def build_ground(w):
    """Flat land: bedrock, stone, dirt, grass; then the roads painted on."""
    gi = G - MIN_Y
    w.b[:, 0, :] = BEDROCK
    w.b[:, 1:gi - 3, :] = STONE
    w.b[:, gi - 3:gi, :] = DIRT
    w.b[:, gi, :] = GRASS
    s = w.surf
    top = w.b[:, gi, :]
    top[s == 1] = ASPHALT
    top[s == 2] = SIDEWALK
    top[s == 3] = GRASS
    top[s == 4] = YELLOW_C
    top[s == 5] = WHITE_C
    under = w.b[:, gi - 1, :]
    under[s > 0] = STONE
    # downtown blocks are paved (buildings and parks repave their own lots)
    dt = (w.zone == ZONE_DOWNTOWN) & (s == 0)
    top[dt] = POL_ANDESITE
    w.b[:, gi, :] = top
    w.b[:, gi - 1, :] = under

# preview colours for blocks the other worlds don't use
_base_colors_bw = pw._colors
MORE_COLORS = [("purpur", (170, 125, 170)), ("oxidized_copper", (80, 160, 130)), ("copper_block", (190, 105, 75)),
               ("scaffolding", (200, 170, 90)), ("polished_diorite", (200, 200, 200)), ("dried_kelp", (50, 60, 40)),
               ("azalea", (95, 125, 45)), ("rail", (130, 110, 90)), ("golden_rail", (200, 170, 60)),
               ("brick_block", (150, 80, 65)), ("brick_stairs", (150, 80, 65)), ("white_terracotta", (210, 180, 160)),
               ("light_gray_terracotta", (135, 107, 98)), ("_sign", (180, 150, 100)), ("door", (140, 110, 70)),
               ("iron_trapdoor", (190, 190, 190)), ("stonecutter", (130, 130, 130)), ("lectern", (170, 130, 80)),
               ("smoker", (90, 90, 90)), ("white_shulker", (220, 220, 220)), ("concrete_powder", (60, 70, 160)),
               ("stripped", (180, 150, 100)), ("honey", (230, 160, 40)), ("lightning_rod", (200, 120, 90)),
               ("enchanting", (120, 30, 30)), ("candle", (240, 240, 230)), ("slab", (160, 160, 160)),
               ("deepslate_tile", (55, 55, 60)), ("polished_blackstone", (55, 50, 55)), ("chiseled_stone", (120, 120, 120)),
               ("sea_lantern", (210, 235, 230)), ("polished_tuff", (100, 105, 100)), ("tuff", (100, 105, 100))]
def _colors_m():
    c = _base_colors_bw()
    for i, (n, st) in enumerate(pw.PALETTE):
        if i and not c.get(i):
            for key, rgb in MORE_COLORS:
                if key in n:
                    c[i] = rgb
                    break
    for i, (n, st) in enumerate(pw.PALETTE):
        if n.endswith("_slab") and "birch" in n:
            c[i] = (215, 200, 150)
    return c
pw._colors = _colors_m

# ---------------------------------------------------------------- local frames
DV = {0: (1, 0), 1: (-1, 0), 2: (0, 1), 3: (0, -1)}         # weirdo-style direction index -> (dx, dz)
OPP = {0: 1, 1: 0, 2: 3, 3: 2}
BED_DIR = {2: 0, 1: 1, 3: 2, 0: 3}                          # (head points this way) weirdo index -> bed direction
FACE = {0: "east", 1: "west", 2: "south", 3: "north"}       # weirdo index -> cardinal name (chests)
LADDER_FACE = {0: 5, 1: 4, 2: 3, 3: 2}                      # weirdo index the ladder faces -> facing_direction
FRONT_ROT = {"S": 0, "W": 1, "N": 2, "E": 3}

def lot_view(w, rect, front, prefix=""):
    """A View whose local box [0, W) x [0, D) covers the world rect (x0, x1, z0, z1 inclusive), with the
    local +z side (the front) facing `front` ('S', 'W', 'N' or 'E'). Returns (view, W, D)."""
    x0, x1, z0, z1 = rect
    ex, ez = x1 - x0 + 1, z1 - z0 + 1
    rot = FRONT_ROT[front]
    if rot == 0:
        return View(w, x0, z0, prefix, 0), ex, ez
    if rot == 1:
        return View(w, x1, z0, prefix, 1), ez, ex
    if rot == 2:
        return View(w, x1, z1, prefix, 2), ex, ez
    return View(w, x0, z1, prefix, 3), ez, ex

def put_door(v, x, y, z, name, across):
    lo, hi = DOORS[(name, across)]
    v.set(x, y, z, lo)
    v.set(x, y + 1, z, hi)

class Sign:
    pass

def sign_nbt(x, y, z, text):
    def side(t):
        return C({"Text": STR(t), "TextOwner": STR(""), "SignTextColor": I(-16777216), "IgnoreLighting": B(0),
                  "HideGlowOutline": B(0), "PersistFormatting": B(1)})
    return nbt({"id": STR("Sign"), "isMovable": B(1), "IsWaxed": B(0), "x": I(x), "y": I(y), "z": I(z),
                "FrontText": side(text), "BackText": side("")})

def wall_sign(v, x, y, z, facing, text, wood="spruce"):
    """A sign on a wall, facing weirdo direction `facing` (it reads from that side)."""
    fd = LADDER_FACE[facing]
    name = "wall_sign" if wood == "oak" else wood + "_wall_sign"
    v.set(x, y, z, blk(name, facing_direction=fd))
    wx, wz = v.to_world(x, z)
    v.w.block_entities.append((wx, y, wz, sign_nbt(wx, y + Y_OFF, wz, text)))

def standing_sign(v, x, y, z, facing, text, wood="spruce"):
    """A sign on a post. facing: weirdo direction it reads from."""
    rot_dir = {2: 0, 1: 4, 3: 8, 0: 12}[facing]                # ground_sign_direction: 0 faces south, 4 west...
    for _ in range(v.rot):
        rot_dir = (rot_dir + 4) % 16
    name = "standing_sign" if wood == "oak" else wood + "_standing_sign"
    wx, wz = v.to_world(x, z)
    v.w.set(wx, y + v.oy, wz, blk(name, ground_sign_direction=rot_dir))
    v.w.block_entities.append((wx, y + v.oy, wz, sign_nbt(wx, y + v.oy + Y_OFF, wz, text)))

# ---------------------------------------------------------------- people (spots for the Metropolis People add-on)
# Spots are chosen with their own random numbers (seeded from the place), so adding people never changes the city.
import zlib

def _prng(*key):
    return random.Random(zlib.crc32(repr(key).encode()))

def standable(w, x, y, z):
    """Feet at y: two blocks of room and something solid underneath."""
    if not (X0 <= x < X1 and Z0 <= z < Z1 and MIN_Y < y < MAX_Y - 2):
        return False
    a, b, c = w.get(x, y, z), w.get(x, y + 1, z), w.get(x, y - 1, z)
    ok = _pass_ids()
    return a in ok and b in ok and c not in ok and c != WATER and pw.PALETTE[int(c)][0] not in (
        "minecraft:rail", "minecraft:golden_rail", "minecraft:scaffolding")

_PASS = {"n": -1, "ids": set()}
PASS_WORDS = ("carpet", "tulip", "poppy", "dandelion", "allium", "bluet", "daisy", "cornflower", "lily_of", "short_grass",
              "fern", "tall_grass", "petals", "button", "pressure_plate", "torch", "wall_sign", "standing_sign")
def _pass_ids():
    if _PASS["n"] != len(pw.PALETTE):
        ids = {AIR}
        for i, (n, st) in enumerate(pw.PALETTE):
            if any(wd in n for wd in PASS_WORDS) and "block" not in n and "trapdoor" not in n:
                ids.add(i)
        _PASS["n"], _PASS["ids"] = len(pw.PALETTE), ids
    return _PASS["ids"]

def add_person(w, x, y, z, role, mode="stay", leash=None, gift=None, say=None):
    w.__dict__.setdefault("people", []).append(
        {"p": [int(x), int(y), int(z)], "role": role, "mode": mode,
         "leash": leash if leash is not None else (5 if mode == "stay" else 16),
         **({"gift": gift} if gift else {}), **({"say": say} if say else {})})

def people_in(v, cells, y, roles, key, mode="stay", leash=None, gift=None, say=None, avoid=()):
    """Put people (one per role in `roles`) on free standing cells of a room (local coords, feet at y)."""
    cand = sorted(c for c in cells if c not in avoid)
    r = _prng("people", v.to_world(0, 0), v.rot, y, key)
    r.shuffle(cand)
    used = set()
    k = 0
    for (x, z) in cand:
        if k >= len(roles):
            break
        wx, wz = v.to_world(x, z)
        if (x, z) in used or not standable(v.w, wx, y + v.oy, wz):
            continue
        add_person(v.w, wx, y + v.oy, wz, roles[k], mode, leash, gift if k == 0 else None, say if k == 0 else None)
        used |= {(x + a, z + b) for a in (-1, 0, 1) for b in (-1, 0, 1)}
        k += 1

def people_rect(v, x0, x1, z0, z1, y, roles, key, **kw):
    people_in(v, {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}, y, roles, key, **kw)

def pick_roles(key, pool, n):
    r = _prng("roles", key)
    return [r.choice(pool) for _ in range(n)]

CROWD = ["casual", "casual", "casual", "office", "tourist", "grandparent", "kid", "kid"]

# ---------------------------------------------------------------- furniture
def chair(v, x, y, z, facing, mat=None):
    """A chair you sit in facing `facing` (its back is on the other side)."""
    v.set(x, y, z, (mat or OAK_STAIRS)[OPP[facing]])

def table(v, x, y, z, top=None):
    v.set(x, y, z, OAK_FENCE)
    v.set(x, y + 1, z, top if top is not None else carpet("white"))

def desk(v, x, y, z, along, mat=None):
    """A 2-long desk (top slabs) with a dark screen on one end. along: weirdo direction it runs."""
    dx, dz = DV[along]
    m = mat or slab("smooth_quartz_slab" if False else "birch_slab", top=True)
    v.set(x, y, z, m)
    v.set(x + dx, y, z + dz, m)
    v.set(x, y + 1, z, sglass("black"))

def plant(v, x, y, z, rng=None):
    r = (rng or random).random()
    v.set(x, y, z, blk("azalea") if r < 0.4 else blk("flowering_azalea") if r < 0.7 else FLOWER_POT)

def tv(v, x, y, z, along):
    """A 2-wide TV on a low cabinet; along: weirdo direction of its width."""
    dx, dz = DV[along]
    for k in range(2):
        v.set(x + dx * k, y, z + dz * k, slab("dark_oak_slab"))
        v.set(x + dx * k, y + 1, z + dz * k, BLACK_C)
    v.set(x, y + 2, z, AIR)

def bed(v, x, y, z, head_dir, color):
    """Foot at (x, z); the head points head_dir (weirdo index)."""
    v.bed(x, y, z, BED_DIR[head_dir], bw.BED_COLOR[color])

def rug(v, x0, x1, y, z0, z1, color, free=None):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (free is None or free(x, z)) and v.get(x, y, z) == AIR:
                v.set(x, y, z, carpet(color))

def counter_unit(v, x, y, z, kind, rng):
    if kind == "smoker":
        v.set(x, y, z, SMOKER)
    elif kind == "sink":
        v.set(x, y, z, CAULDRON)
    elif kind == "fridge":
        v.set(x, y, z, IRON_BLOCK); v.set(x, y + 1, z, IRON_BLOCK)
    elif kind == "barrel":
        v.set(x, y, z, BARREL)
    else:
        v.set(x, y, z, slab("polished_andesite_slab", top=True) if False else blk("polished_diorite"))
        if rng.random() < 0.3:
            v.set(x, y + 1, z, CAKE if rng.random() < 0.3 else FLOWER_POT)

class Room:
    """A room on one floor in a view's local frame: cells is a set of (x, z) where furniture may go; walk y = y.
    Finds cells along the walls (with the direction pointing into the room) and places furniture."""
    def __init__(self, v, cells, y, rng):
        self.v, self.cells, self.y, self.rng = v, set(cells), y, rng
        self.used = set()
        self.keep = set()            # cells that must stay clear (doorways, paths)
    def free(self, c):
        return c in self.cells and c not in self.used and c not in self.keep
    def wall_spots(self):
        out = []
        for (x, z) in self.cells:
            for d, (dx, dz) in DV.items():
                if (x + dx, z + dz) not in self.cells:      # wall on that side: the room is the other way
                    out.append(((x, z), OPP[d]))
        self.rng.shuffle(out)
        return out
    def run(self, n, need_front=1):
        """n cells in a row along a wall, all free, with `need_front` free cells in front. -> (cells, inward)"""
        for (x, z), inn in self.wall_spots():
            ax = 0 if inn in (0, 1) else 2                   # run along the wall: perpendicular to inward
            for sgn in (1, -1):
                d = ax if sgn > 0 else OPP[ax]
                dx, dz = DV[d]
                cs = [(x + dx * k, z + dz * k) for k in range(n)]
                ix, iz = DV[inn]
                wallside = all((cx - ix, cz - iz) not in self.cells for cx, cz in cs)
                fronts = [(cx + ix * f, cz + iz * f) for cx, cz in cs for f in range(1, need_front + 1)]
                if wallside and all(self.free(c) for c in cs) and all(self.free(c) for c in fronts):
                    return cs, inn
        return None, None
    def take(self, cs):
        self.used.update(cs)
    def bed(self, color):
        cs, inn = self.run(1, need_front=2)
        if not cs:
            return False
        (x, z), (ix, iz) = cs[0], DV[inn]
        foot = (x + ix, z + iz)
        bed(self.v, foot[0], self.y, foot[1], OPP[inn], color)
        self.take([cs[0], foot, (foot[0] + ix, foot[1] + iz)])
        # a lamp beside the head
        for side in ((iz, ix), (-iz, -ix)):
            c = (x + side[0], z + side[1])
            if self.free(c):
                self.v.set(c[0], self.y, c[1], BARREL if False else slab("spruce_slab", top=True))
                self.v.set(c[0], self.y + 1, c[1], LANTERN)
                self.take([c])
                break
        return True
    def sofa(self, color, tv_too=True):
        cs, inn = self.run(3, need_front=3)
        if not cs:
            return False
        for (x, z) in cs:
            chair(self.v, x, self.y, z, inn, OAK_STAIRS)
        ix, iz = DV[inn]
        # cushions: carpet in front of the sofa
        self.take(cs + [(x + ix, z + iz) for x, z in cs])
        if tv_too:
            # look for a free cell 3-4 in front for a coffee table, and the TV beyond
            mx, mz = cs[1]
            t = (mx + ix * 2, mz + iz * 2)
            if self.free(t):
                table(self.v, t[0], self.y, t[1], carpet(color))
                self.take([t])
            for dist in (4, 5, 6):
                tvc = (mx + ix * dist, mz + iz * dist)
                along = 0 if inn in (2, 3) else 2
                dx, dz = DV[along]
                tv2 = (tvc[0] + dx, tvc[1] + dz)
                if self.free(tvc) and self.free(tv2) and (tvc[0] + ix, tvc[1] + iz) not in self.cells:
                    tv(self.v, tvc[0], self.y, tvc[1], along)
                    self.take([tvc, tv2])
                    break
        return True
    def kitchen(self):
        cs, inn = self.run(4, need_front=1)
        if not cs:
            cs, inn = self.run(3, need_front=1)
            if not cs:
                return False
        kinds = ["fridge", "counter", "sink", "smoker"][:len(cs)]
        for (x, z), k in zip(cs, kinds):
            counter_unit(self.v, x, self.y, z, k, self.rng)
        self.take(cs)
        return True
    def dining(self, n_seats=4):
        for (x, z) in sorted(self.cells, key=lambda c: self.rng.random()):
            around = [(x + dx, z + dz) for dx, dz in DV.values()]
            if self.free((x, z)) and all(self.free(c) for c in around) and \
               all(self.free((x + a, z + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                table(self.v, x, self.y, z, carpet("white"))
                for d, (dx, dz) in list(DV.items())[:n_seats]:
                    chair(self.v, x + dx, self.y, z + dz, OPP[d])
                self.take([(x + a, z + b) for a in (-1, 0, 1) for b in (-1, 0, 1)])
                return True
        return False
    def along_wall(self, block, n=1, top=None):
        cs, inn = self.run(n, need_front=1)
        if not cs:
            return False
        for (x, z) in cs:
            self.v.set(x, self.y, z, block)
            if top is not None:
                self.v.set(x, self.y + 1, z, top)
        self.take(cs)
        return True
    def chest(self, name, spec):
        cs, inn = self.run(1, need_front=1)
        if not cs:
            return False
        x, z = cs[0]
        bw.chest(self.v, name, x, self.y, z, spec, FACE[inn])
        self.take(cs)
        return True
    def plants(self, n):
        for _ in range(n):
            cs, inn = self.run(1, need_front=1)
            if cs:
                plant(self.v, cs[0][0], self.y, cs[0][1], self.rng)
                self.take(cs)
    def rug(self, color):
        xs = [x for x, z in self.cells]; zs = [z for x, z in self.cells]
        if not xs:
            return
        cx, cz = (min(xs) + max(xs)) // 2, (min(zs) + max(zs)) // 2
        for a in range(-2, 2):
            for b in range(-1, 2):
                c = (cx + a, cz + b)
                if self.free(c) and self.v.get(c[0], self.y, c[1]) == AIR:
                    self.v.set(c[0], self.y, c[1], carpet(color))

# ---------------------------------------------------------------- stairs and elevator core
FH = 5                     # floor to floor
def core_box(qx, qz):
    """The core's outside box (walls included) for inner corner (qx, qz): x0, x1, z0, z1."""
    return qx - 1, qx + 9, qz - 1, qz + 4

def build_core(v, qx, qz, slabs, wall, rail=None, top_house=True, floor_mat=None):
    """A stair and elevator core. Inner box x qx..qx+8, z qz..qz+3. slabs: floor y of every level (the last one
    is the roof). A 2-wide stair climbs +x along z qz..qz+1 on every floor (landing, 5 steps, landing); you walk
    back along the corridor z qz+2..qz+3. A scaffolding column at (qx+8, qz) is the elevator: jump to go up,
    sneak to go down, step off at any floor. Doorways on all four sides of the core."""
    rail = rail if rail is not None else IRON_BARS
    st = QSTAIRS
    ys = list(slabs)
    top = ys[-1]
    roof_top = top + FH if top_house else top
    # walls up to the roof (or the roof house), inside cleared
    fill(v, qx - 1, qx + 9, ys[0] + 1, roof_top, qz - 1, qz + 4, wall)
    for k, y in enumerate(ys):
        fill(v, qx, qx + 8, y + 1, min(y + FH - 1, roof_top - 1), qz, qz + 3, AIR)
        fill(v, qx, qx + 8, y, y, qz, qz + 3, floor_mat if floor_mat is not None else SMOOTH_STONE)
        last = k == len(ys) - 1
        hgt = 3
        if not last or top_house:
            # doorways: west and east into the corridor, south in the middle, north by the elevator
            fill(v, qx - 1, qx - 1, y + 1, y + hgt, qz + 2, qz + 3, AIR)
            fill(v, qx + 9, qx + 9, y + 1, y + hgt, qz + 2, qz + 3, AIR)
            fill(v, qx + 3, qx + 4, y + 1, y + hgt, qz + 4, qz + 4, AIR)
            fill(v, qx + 7, qx + 7, y + 1, y + hgt, qz - 1, qz - 1, AIR)
            v.set(qx + 4, y + FH - 1, qz + 2, SEA_LANTERN if not last else SEA_LANTERN)
    for k in range(len(ys) - 1):
        y0, y1 = ys[k], ys[k + 1]
        h = y1 - y0
        for i in range(h):
            for z in (qz, qz + 1):
                v.set(qx + 1 + i, y0 + 1 + i, z, st[0])
        for x in range(qx + 2, qx + h):           # the hole above the stair, in the next floor
            for z in (qz, qz + 1):
                v.set(x, y1, z, AIR)
        for x in range(qx + 2, qx + h):           # a railing on the next floor, so nobody steps into the hole
            v.set(x, y1 + 1, qz + 2, rail)
    # the elevator
    for y in range(ys[0] + 1, top + 2):
        v.set(qx + 8, y, qz, SCAFFOLD)
    if top_house:
        fill(v, qx - 1, qx + 9, roof_top, roof_top, qz - 1, qz + 4, wall)

def side_stairs(v, x, z, ys, rail):
    """Straight 2-wide stairs climbing +z from (x, z) on every floor (for small buildings), with the hole above
    and a railing beside it."""
    for k in range(len(ys) - 1):
        y0, y1 = ys[k], ys[k + 1]
        h = y1 - y0
        for i in range(h):
            for xx in (x, x + 1):
                v.set(xx, y0 + 1 + i, z + i, QSTAIRS[2])
                v.set(xx, y0 + 2 + i, z + i, AIR); v.set(xx, y0 + 3 + i, z + i, AIR)
        for zz in range(z + 1, z + h - 1):
            for xx in (x, x + 1):
                v.set(xx, y1, zz, AIR)
            v.set(x + 2, y1 + 1, zz, rail)

# ---------------------------------------------------------------- towers
STYLES = {
    #        frame,               glass,                 band,                floor
    "glass": (cc("light_gray"), sglass("light_blue"), cc("white"), SMOOTH_STONE),
    "dark": (cc("black"), sglass("gray"), cc("gray"), POL_ANDESITE),
    "deco": (SMOOTH_SANDSTONE, sglass("yellow"), CUT_SANDSTONE, SMOOTH_STONE),
    "teal": (SMOOTH_QUARTZ, sglass("cyan"), cc("cyan"), SMOOTH_STONE),
    "blue": (cc("white"), sglass("blue"), cc("light_blue"), SMOOTH_STONE),
    "brick": (BRICKS, pane(), STONE_BRICKS, OAK_PLANKS),
    "stone": (STONE_BRICKS, pane(), POL_ANDESITE, SPRUCE_PLANKS),
    "sand": (SMOOTH_SANDSTONE, pane(), CUT_SANDSTONE, BIRCH_PLANKS),
    "terra": (terra("light_gray") if False else blk("white_terracotta"), pane(), blk("light_gray_terracotta"), OAK_PLANKS),
    "red": (blk("red_nether_brick"), pane(), BRICKS, DARK_OAK_PLANKS),
    "gold": (QUARTZ, sglass("yellow"), GOLD, SMOOTH_STONE),
}

def rect_mask(W, D, inset=0):
    m = np.zeros((W, D), bool)
    m[inset:W - inset, inset:D - inset] = True
    return m

def round_mask(W, D, inset=0):
    cx, cz = (W - 1) / 2, (D - 1) / 2
    r = min(W, D) / 2 - inset - 0.3
    X, Z = np.meshgrid(np.arange(W), np.arange(D), indexing="ij")
    return (X - cx) ** 2 + (Z - cz) ** 2 <= r * r

def chamfer_mask(W, D, inset=0, cut=4):
    m = rect_mask(W, D, inset)
    X, Z = np.meshgrid(np.arange(W), np.arange(D), indexing="ij")
    a, b, c, d = inset, W - 1 - inset, inset, D - 1 - inset
    for (px, pz, sx, sz) in ((a, c, 1, 1), (b, c, -1, 1), (a, d, 1, -1), (b, d, -1, -1)):
        m &= ~(((X - px) * sx + (Z - pz) * sz) < cut)
    return m

def edges(m):
    e = m & ~ndimage.binary_erosion(m, structure=np.ones((3, 3)), border_value=0)
    return e

def tower(v, W, D, floors, style, programs, rng, shape="rect", setbacks=(), crown="flat", name=None,
          lobby=None, front_open=True, pillar_step=4, all_glass_top=False, slab_mat=None, core=True,
          core_wall=None):
    """A building of `floors` floors filling local [0, W) x [0, D), front on +z. programs: one per floor (a function
    (v, room_cells, y, rng, info) or a name). setbacks: [(from_floor, inset)]. Returns info about it."""
    frame, glass, band, flmat = STYLES[style]
    flmat = slab_mat or flmat
    maskf = {"rect": rect_mask, "round": round_mask, "chamfer": chamfer_mask}[shape]
    def inset_at(k):
        ins = 0
        for f, i in setbacks:
            if k >= f:
                ins = i
        return ins
    masks = [maskf(W, D, inset_at(k)) for k in range(floors + 1)]
    ys = [G + FH * k for k in range(floors + 1)]
    # the core in the middle of the smallest floor
    cx, cz = W // 2, D // 2
    qx, qz = cx - 4, cz - 2
    cb = core_box(qx, qz)
    info = {"ys": ys, "core": (qx, qz), "W": W, "D": D, "masks": masks, "name": name or ""}
    X, Z = np.meshgrid(np.arange(W), np.arange(D), indexing="ij")
    core_m = (X >= cb[0]) & (X <= cb[1]) & (Z >= cb[2]) & (Z <= cb[3])
    if core is True and W < 17:
        core = "side"
    for k in range(floors):
        m = masks[k]
        y = ys[k]
        e = edges(m)
        inner = m & ~e
        # floor slab (covers the floor below's whole footprint, so setbacks get a terrace)
        below = masks[k - 1] if k > 0 else m
        slab_area = m | below
        for x, z in zip(*np.nonzero(slab_area)):
            v.set(int(x), y, int(z), band if (e[x, z] or (below[x, z] and not m[x, z])) else flmat)
        # terrace railing where the building steps in
        if k > 0:
            terr = below & ~m
            if terr.any():
                te = edges(below) & terr
                for x, z in zip(*np.nonzero(te)):
                    v.set(int(x), y + 1, int(z), pane())
        # walls
        top_glass = all_glass_top and k == floors - 1
        for x, z in zip(*np.nonzero(e)):
            x, z = int(x), int(z)
            nb = sum(1 for dx, dz in DV.values() if 0 <= x + dx < W and 0 <= z + dz < D and e[x + dx, z + dz])
            straight = (e[x - 1, z] if x > 0 else False) and (e[x + 1, z] if x < W - 1 else False) or \
                       (e[x, z - 1] if z > 0 else False) and (e[x, z + 1] if z < D - 1 else False)
            pillar = (not straight) or ((x + z) % pillar_step == 0 and shape == "rect")
            if top_glass:
                pillar = not straight
            for dy in range(1, FH):
                v.set(x, y + dy, z, frame if pillar else glass)
        # ceiling lights in the next slab are added after the next slab is laid (see below)
        info.setdefault("inner", []).append(inner)
    # roof slab
    yr = ys[floors]
    mr = masks[floors - 1]
    er = edges(mr)
    for x, z in zip(*np.nonzero(mr)):
        v.set(int(x), yr, int(z), band if er[x, z] else flmat)
    # parapet
    for x, z in zip(*np.nonzero(er)):
        v.set(int(x), yr + 1, int(z), band)
    # lights in each ceiling
    for k in range(floors):
        inner = info["inner"][k]
        for x, z in zip(*np.nonzero(inner & ~core_m)):
            if x % 5 == 2 and z % 5 == 2:
                v.set(int(x), ys[k + 1] if k + 1 < floors else yr, int(z), SEA_LANTERN)
    # the ground floor entrance: a 3-wide opening in the middle of the front, with glass doors look
    fz = max(z for z in range(D) if masks[0][cx, z])
    info["door"] = (cx, ys[0] + 1, fz + 1)
    if front_open:
        for x in range(cx - 1, cx + 2):
            fill(v, x, x, ys[0] + 1, ys[0] + 3, fz, fz, AIR)
        v.set(cx - 2, ys[0] + 1, fz, frame); v.set(cx + 2, ys[0] + 1, fz, frame)
        fill(v, cx - 2, cx + 2, ys[0] + 4, ys[0] + 4, fz, fz, band)
        # awning
        fill(v, cx - 3, cx + 3, ys[0] + 4, ys[0] + 4, fz + 1, fz + 2, band)
        v.set(cx - 3, ys[0] + 3, fz + 2, LANTERN if False else HANG_LANTERN)
        v.set(cx + 3, ys[0] + 3, fz + 2, HANG_LANTERN)
        if name:
            wall_sign(v, cx, ys[0] + 5, fz + 1, 2, name)
    # the core (stairs + elevator)
    if core == "side":
        core_m[:] = False
        side_stairs(v, 1, 2, ys[:-1] if floors > 1 else ys, glass if False else IRON_BARS)
        core_m[1:4, 1:9] = True
        info["core"] = None
    elif core:
        build_core(v, qx, qz, ys, core_wall or (frame if style not in ("glass", "blue", "teal") else cc("light_gray")),
                   floor_mat=flmat)
    else:
        core_m[:] = False
    # floors' insides
    for k in range(floors):
        y = ys[k]
        inner = info["inner"][k]
        free = inner & ~core_m
        # keep a corridor ring round the core and paths to the doorways
        ring = ndimage.binary_dilation(core_m, iterations=2) & ~core_m
        keep = ring.copy()
        cells = {(int(x), int(z)) for x, z in zip(*np.nonzero(free))}
        keep_cells = {(int(x), int(z)) for x, z in zip(*np.nonzero(keep & free))}
        if k == 0:
            # a path from the door to the core
            for z in range(cb[3] + 1, fz + 1):
                for x in range(cx - 1, cx + 2):
                    keep_cells.add((x, z))
        prog = programs[k] if k < len(programs) else programs[-1]
        if isinstance(prog, str):
            prog = PROGRAMS[prog]
        prog(v, cells, keep_cells, y + 1, rng, info)
    # crown
    CROWNS[crown](v, info, rng, style)
    # remember it (world coordinates) so the tests can walk from the door to the top
    dx_, dy_, dz_ = info["door"]
    rec = {"name": name or "", "door": (*v.to_world(dx_, dz_ + 1),), "door_y": dy_, "floors": floors,
           "box": [v.to_world(0, 0), v.to_world(W - 1, D - 1)], "top_y": ys[-1]}
    if info["core"] is not None and core:
        qx, qz = info["core"]
        rec["roof"] = v.to_world(qx + 3, qz + 6)
        rec["floor_spots"] = [(v.to_world(qx + 4, qz + 2), ys[k] + 1) for k in range(floors)]
    v.w.__dict__.setdefault("towers", []).append(rec)
    return info

# ---------------------------------------------------------------- floor programs
def prog_empty(v, cells, keep, y, rng, info):
    pass

def prog_lobby(v, cells, keep, y, rng, info):
    """Reception desk facing the door, plants, benches, a rug down the middle."""
    W, D = info["W"], info["D"]
    cx = W // 2
    qx, qz = info["core"]
    fz = info["door"][2] - 1
    dz = (qz + 4 + fz) // 2
    for x in range(cx - 3, cx + 4):
        if (x, dz) in cells and abs(x - cx) > 1:
            v.set(x, y, dz, blk("polished_diorite") if False else QUARTZ if False else SMOOTH_QUARTZ)
    for z in range(qz + 6, fz):
        for x in (cx - 1, cx, cx + 1):
            if (x, z) in cells and v.get(x, y, z) == AIR:
                v.set(x, y, z, carpet("red"))
    r = Room(v, cells, y, rng)
    r.keep |= keep
    r.used |= {(x, z) for x in range(cx - 3, cx + 4) for z in range(dz - 1, dz + 2)}
    r.plants(8)
    for _ in range(3):
        cs, inn = r.run(3, need_front=2)
        if cs:
            for (x, z) in cs:
                chair(v, x, y, z, inn, stairs("dark_oak_stairs"))
            r.take(cs)
    nm = info.get("name", "")
    roles = ["bellhop", "office"] if "Hotel" in nm else ["guard", "casual"] if "Apartments" in nm else ["office", "casual"]
    people_in(v, cells, y, roles, ("lobby", nm), avoid=keep, say=["Welcome to " + nm + "!"] if nm else None)

def prog_office(v, cells, keep, y, rng, info):
    """Rows of desks with screens and chairs, plants, a water cooler and a meeting table."""
    r = Room(v, cells, y, rng)
    r.keep |= keep
    xs = [x for x, z in cells]; zs = [z for x, z in cells]
    if not xs:
        return
    for x0 in range(min(xs), max(xs) - 1, 4):
        for z0 in range(min(zs), max(zs) - 2, 4):
            blk3 = [(x0 + a, z0 + b) for a in range(3) for b in range(3)]
            if all(r.free(c) for c in blk3):
                desk(v, x0, y, z0, 0)
                chair(v, x0, y, z0 + 1, 3)
                chair(v, x0 + 1, y, z0 + 1, 3)
                if rng.random() < 0.5:
                    v.set(x0 + 1, y + 1, z0, FLOWER_POT if rng.random() < 0.5 else LANTERN)
                r.take(blk3)
    r.plants(4)
    r.along_wall(IRON_BLOCK, 1, sglass("light_blue"))        # water cooler
    r.along_wall(BOOKSHELF, 3)
    r.along_wall(WHITE_C, 1, WHITE_C)                         # whiteboard
    r.dining()
    k = (info.get("name", ""), y)
    people_in(v, cells, y, pick_roles(k, ["office"] * 3 + ["casual"], 2 if _prng(k).random() < 0.5 else 1), k, avoid=keep)

def prog_apartments(v, cells, keep, y, rng, info):
    """Four apartments round the core: walls from the corridor out to the windows, a front door into each."""
    W, D = info["W"], info["D"]
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    wall = blk("white_concrete") if False else cc("white")
    # corridor ring: 2 round the core; apartment walls on the ring's outside edge and on the two centre lines
    rx0, rx1, rz0, rz1 = cb[0] - 3, cb[1] + 3, cb[2] - 3, cb[3] + 3
    cx, cz = (cb[0] + cb[1]) // 2, (cb[2] + cb[3]) // 2
    wallset = set()
    for (x, z) in cells:
        on_ring = (x in (rx0, rx1) and rz0 <= z <= rz1) or (z in (rz0, rz1) and rx0 <= x <= rx1)
        outside = not (rx0 < x < rx1 and rz0 < z < rz1)
        on_cross = outside and (x == cx or z == cz) and not (rx0 <= x <= rx1 and rz0 <= z <= rz1)
        if on_ring or on_cross:
            wallset.add((x, z))
    for (x, z) in wallset:
        fill(v, x, x, y, y + FH - 2, z, z, wall)
    # front doors: in the middle of each ring side (one per apartment quadrant)
    doors = [((cb[0] + cx) // 2, rz0, "z"), ((cx + cb[1]) // 2 + 1, rz1, "z"),
             (rx0, (cb[2] + cz) // 2 + 1 if False else cz + 2, "x"), (rx1, cz - 2, "x")]
    # one door per quadrant: NW (north side, west half), NE (east side), SE (south side east half), SW (west side)
    doors = [((cb[0] + cx) // 2 - 1, rz0, "z"), (rx1, (rz0 + cz) // 2, "x"),
             ((cx + cb[1]) // 2 + 1, rz1, "z"), (rx0, (cz + rz1) // 2, "x")]
    names = list(DOOR_NAMES[:4])
    for (x, z, across) in doors:
        if (x, z) in wallset:
            put_door(v, x, y, z, rng.choice(names), across)
    quads = {}
    for (x, z) in cells:
        if (x, z) in wallset or (rx0 <= x <= rx1 and rz0 <= z <= rz1):
            continue
        quads.setdefault((x < cx, z < cz), set()).add((x, z))
    colors = ["pink", "light_blue", "lime", "yellow", "purple", "orange", "cyan", "red", "magenta", "blue"]
    for q, cs in quads.items():
        r = Room(v, cs, y, rng)
        # keep the space inside each front door clear
        for (x, z, across) in doors:
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    r.keep.add((x + dx, z + dz))
                    r.keep.add((x + 2 * dx, z + 2 * dz))
        col = rng.choice(colors)
        r.bed(col)
        if rng.random() < 0.6:
            r.bed(rng.choice(colors))
        r.kitchen()
        r.sofa(col)
        r.dining()
        r.chest("apartment", [("cookie", 8), ("apple", 4)]) if rng.random() < 0.25 else None
        r.along_wall(BOOKSHELF, 2)
        cs, inn = r.run(1, need_front=2)
        if cs:                                    # a desk with a chair
            x, z = cs[0]
            v.set(x, y, z, slab("birch_slab", top=True)); v.set(x, y + 1, z, LANTERN if rng.random() < 0.5 else FLOWER_POT)
            ix, iz = DV[inn]
            chair(v, x + ix, y, z + iz, OPP[inn])
            r.take([cs[0], (x + ix, z + iz)])
        r.plants(4)
        r.rug(col)
    k = ("apts", info.get("name", ""), y)
    people_in(v, cells, y, pick_roles(k, ["casual", "casual", "grandparent", "kid", "kid", "office"], 2), k, leash=8)

def prog_hotel(v, cells, keep, y, rng, info):
    """Hotel rooms all round: corridor round the core, rooms between the corridor and the windows."""
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    rx0, rx1, rz0, rz1 = cb[0] - 3, cb[1] + 3, cb[2] - 3, cb[3] + 3
    wall = cc("white")
    rooms = {}
    for (x, z) in cells:
        if rx0 <= x <= rx1 and rz0 <= z <= rz1:
            continue
        if x < rx0:
            key = ("w", z // 7)
        elif x > rx1:
            key = ("e", z // 7)
        elif z < rz0:
            key = ("n", x // 7)
        else:
            key = ("s", x // 7)
        rooms.setdefault(key, set()).add((x, z))
    wallset = set()
    for (x, z) in cells:
        on_ring = (x in (rx0, rx1) and rz0 <= z <= rz1) or (z in (rz0, rz1) and rx0 <= x <= rx1)
        if on_ring:
            wallset.add((x, z))
    for key, cs in rooms.items():
        for (x, z) in cs:
            for dx, dz in DV.values():
                n = (x + dx, z + dz)
                if n in cells and n not in cs and not (rx0 <= n[0] <= rx1 and rz0 <= n[1] <= rz1):
                    wallset.add((x, z))
    for (x, z) in wallset:
        fill(v, x, x, y, y + FH - 2, z, z, wall)
    for key, cs in rooms.items():
        inner = cs - wallset
        if len(inner) < 6:
            continue
        # door from the corridor
        side = key[0]
        cand = [(x, z) for (x, z) in inner if
                (side == "w" and x == rx0 - 1) or (side == "e" and x == rx1 + 1) or
                (side == "n" and z == rz0 - 1) or (side == "s" and z == rz1 + 1)]
        if not cand:
            continue
        cand.sort()
        dxz = cand[len(cand) // 2]
        if side in ("w", "e"):
            dc = (rx0 if side == "w" else rx1, dxz[1]); across = "x"
        else:
            dc = (dxz[0], rz0 if side == "n" else rz1); across = "z"
        put_door(v, dc[0], y, dc[1], "dark_oak_door", across)
        r = Room(v, inner, y, rng)
        r.keep.add(dxz)
        r.bed(rng.choice(["white", "light_blue", "lime", "pink", "yellow"]))
        r.along_wall(slab("dark_oak_slab", top=True), 1, LANTERN)
        cs2, inn = r.run(2, need_front=2)
        if cs2:
            tv(v, cs2[0][0], y, cs2[0][1], 0 if inn in (2, 3) else 2)
            r.take(cs2)
        r.plants(1)
    k = ("hotel", y)
    if _prng(k).random() < 0.6:
        people_in(v, cells, y, ["tourist"], k, avoid=keep, mode="walk", leash=12)

def prog_restaurant(v, cells, keep, y, rng, info):
    r = Room(v, cells, y, rng)
    r.keep |= keep
    for _ in range(12):
        if not r.dining():
            break
    for (x, z) in list(r.used):
        if v.get(x, y + 1, z) == carpet("white") and rng.random() < 0.5:
            v.set(x, y + 1, z, blk("white_candle", candles=1, lit=True))
    r.kitchen()
    r.kitchen()
    r.plants(6)
    k = ("restaurant", info.get("name", ""), y)
    people_in(v, cells, y, ["chef"], k + ("chef",), avoid=keep, gift="chef")
    people_in(v, cells, y, pick_roles(k, ["casual", "tourist", "office", "grandparent", "kid"], 3), k, avoid=keep)

def prog_deck(v, cells, keep, y, rng, info):
    """Observation deck: benches facing out, telescopes, plants."""
    r = Room(v, cells, y, rng)
    r.keep |= keep
    for _ in range(10):
        cs, inn = r.run(1, need_front=1)
        if not cs:
            break
        x, z = cs[0]
        ix, iz = DV[inn]
        # telescope at the window
        v.set(x, y, z, OAK_FENCE if False else IRON_BARS)
        v.set(x, y + 1, z, LIGHTNING_ROD)
        r.take(cs)
    for _ in range(6):
        cs, inn = r.run(2, need_front=2)
        if not cs:
            break
        ix, iz = DV[inn]
        for (x, z) in cs:
            chair(v, x + ix, y, z + iz, OPP[inn], stairs("dark_oak_stairs"))
        r.take(cs + [(x + ix, z + iz) for x, z in cs])
    r.plants(8)
    k = ("deck", info.get("name", ""), y)
    people_in(v, cells, y, pick_roles(k, ["tourist", "tourist", "kid", "casual"], 2), k, avoid=keep, mode="walk", leash=12,
              say=["Wow! You can see the whole city!"])

def prog_gym(v, cells, keep, y, rng, info):
    r = Room(v, cells, y, rng)
    r.keep |= keep
    for _ in range(8):
        cs, inn = r.run(2, need_front=1)
        if not cs:
            break
        v.set(cs[0][0], y, cs[0][1], blk("stonecutter_block", **{"minecraft:cardinal_direction": "south"}))
        v.set(cs[1][0], y, cs[1][1], ANVIL)
        r.take(cs)
    xs = [x for x, z in cells]; zs = [z for x, z in cells]
    for x in range(min(xs), max(xs) + 1):
        for z in range(min(zs), max(zs) + 1):
            if r.free((x, z)) and v.get(x, y, z) == AIR and (x // 3 + z // 3) % 2 == 0:
                v.set(x, y, z, carpet("blue"))
    r.along_wall(IRON_BLOCK, 1, sglass("light_blue"))
    people_in(v, cells, y, ["sports", "sports"], ("gym", info.get("name", ""), y), avoid=keep)

def prog_ward(v, cells, keep, y, rng, info):
    """A hospital ward: beds along the walls with curtains between, medicine shelves."""
    r = Room(v, cells, y, rng)
    r.keep |= keep
    for _ in range(14):
        if not r.bed("white"):
            break
    r.along_wall(BREWING, 1)
    r.along_wall(CAULDRON, 1)
    r.along_wall(blk("white_shulker_box"), 2)
    r.plants(3)
    r.along_wall(IRON_BLOCK, 1, sglass("light_blue"))
    k = ("ward", info.get("name", ""), y)
    people_in(v, cells, y, ["nurse", "doctor" if _prng(k).random() < 0.5 else "grandparent"], k, avoid=keep, gift="doctor")

PROGRAMS = {"empty": prog_empty, "lobby": prog_lobby, "office": prog_office, "apartments": prog_apartments,
            "hotel": prog_hotel, "restaurant": prog_restaurant, "deck": prog_deck, "gym": prog_gym, "ward": prog_ward}

# ---------------------------------------------------------------- crowns (roof tops)
def roof_cells(info):
    m = info["masks"][len(info["ys"]) - 2]
    e = edges(m)
    return m, e

def crown_flat(v, info, rng, style):
    yr = info["ys"][-1]
    m, e = roof_cells(info)
    inner = m & ~e
    pts = list(zip(*np.nonzero(inner)))
    rng.shuffle(pts)
    if info["core"] is None:
        return
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    n = 0
    for x, z in pts:                                # air-conditioning boxes
        x, z = int(x), int(z)
        if n >= 4:
            break
        if all(inner[min(x + a, inner.shape[0] - 1), min(z + b, inner.shape[1] - 1)] for a in range(3) for b in range(3)) \
                and not (cb[0] - 2 <= x <= cb[1] + 2 and cb[2] - 2 <= z <= cb[3] + 2):
            fill(v, x, x + 1, yr + 1, yr + 2, z, z + 1, IRON_BLOCK if n % 2 else SMOOTH_STONE)
            v.set(x, yr + 3, z, blk("iron_trapdoor", direction=0, open_bit=False, upside_down_bit=False))
            n += 1

def crown_watertower(v, info, rng, style):
    crown_flat(v, info, rng, style)
    yr = info["ys"][-1]
    m, e = roof_cells(info)
    W, D = m.shape
    # a wooden water tank on legs, in a corner
    x0, z0 = 3, 3
    for a in (0, 4):
        for b in (0, 4):
            fill(v, x0 + a, x0 + a, yr + 1, yr + 4, z0 + b, z0 + b, SPRUCE_FENCE)
    for k in range(5):
        for a in range(-1, 6):
            for b in range(-1, 6):
                d = math.hypot(a - 2, b - 2)
                if d <= 3.1:
                    v.set(x0 + a, yr + 5 + k, z0 + b, SPRUCE_PLANKS if d > 2.1 or k == 0 else WATER if k < 4 else SPRUCE_PLANKS)
    for a in range(0, 5):
        for b in range(0, 5):
            if math.hypot(a - 2, b - 2) <= 2.2:
                v.set(x0 + a, yr + 10, z0 + b, SPRUCE_STAIRS[0] if False else slab("spruce_slab"))

def crown_helipad(v, info, rng, style):
    yr = info["ys"][-1]
    W, D = info["W"], info["D"]
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    # the pad on the half of the roof away from the core house
    m, e = roof_cells(info)
    cx = W // 2
    cz = (cb[3] + max(z for z in range(D) if m[cx, z])) // 2 + 1
    r = 5
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            if m[cx + a, cz + b] and not e[cx + a, cz + b] and math.hypot(a, b) <= r + 0.4:
                v.set(cx + a, yr, cz + b, cc("gray") if math.hypot(a, b) < r - 0.6 else YELLOW_C)
    for b in range(-2, 3):
        v.set(cx - 2, yr, cz + b, WHITE_C); v.set(cx + 2, yr, cz + b, WHITE_C)
    v.set(cx - 1, yr, cz, WHITE_C); v.set(cx, yr, cz, WHITE_C); v.set(cx + 1, yr, cz, WHITE_C)
    for a, b in ((-r, 0), (r, 0), (0, -r), (0, r)):
        v.set(cx + a, yr + 1, cz + b, blk("light_weighted_pressure_plate", redstone_signal=0) if False else END_ROD)

def crown_spire(v, info, rng, style):
    """Stepped top with a tall needle and a red light (the tallest tower)."""
    frame, glass, band, flmat = STYLES[style]
    yr = info["ys"][-1]
    W, D = info["W"], info["D"]
    cx, cz = W // 2, D // 2
    y = yr + FH + 1
    for k, h in enumerate((7, 5, 3)):
        for a in range(-h, h + 1):
            for b in range(-h, h + 1):
                v.set(cx + a, y, cz + b, band if max(abs(a), abs(b)) == h else frame)
        fill(v, cx - h + 1, cx + h - 1, y + 1, y + 3, cz - h + 1, cz + h - 1, glass)
        fill(v, cx - h + 2, cx + h - 2, y + 1, y + 3, cz - h + 2, cz + h - 2, frame)
        y += 4
    for k in range(18):
        v.set(cx, y + k, cz, IRON_BARS if k % 4 else band)
    v.set(cx, y + 18, cz, LIGHTNING_ROD)
    v.set(cx, y + 17, cz, SHROOMLIGHT)
    for b in (-1, 1):
        v.set(cx + b, y + 12, cz, END_ROD); v.set(cx, y + 12, cz + b, END_ROD)

def crown_pool(v, info, rng, style):
    """A rooftop pool with loungers and umbrellas."""
    yr = info["ys"][-1]
    m, e = roof_cells(info)
    W, D = m.shape
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    zs = [z for z in range(D) if m[W // 2, z]]
    pz0, pz1 = cb[3] + 3, max(zs) - 3
    px0, px1 = 3, W - 4
    if pz1 - pz0 < 5:
        return crown_flat(v, info, rng, style)
    inner = m & ~ndimage.binary_dilation(e, iterations=2)
    for x in range(px0, px1 + 1):
        for z in range(pz0, pz1 + 1):
            if not inner[x, z]:
                continue
            core_ok = all(inner[min(max(x + a, 0), W - 1), min(max(z + b, 0), D - 1)] for a in (-2, 2) for b in (-2, 2))
            if core_ok and px0 + 2 <= x <= px1 - 2 and pz0 + 1 <= z <= pz1 - 2:
                v.set(x, yr + 1, z, WATER); v.set(x, yr, z, cc("light_blue"))
            else:
                v.set(x, yr + 1, z, cc("white"))
    for x in range(px0 + 1, px1, 4):
        v.set(x, yr + 2, pz1, BIRCH_STAIRS[2] if False else stairs("birch_stairs")[3])
    for x in range(px0 + 2, px1 - 1, 6):
        v.set(x, yr + 2, pz1 - 1, OAK_FENCE)
        v.set(x, yr + 3, pz1 - 1, OAK_FENCE)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                v.set(x + a, yr + 4, pz1 - 1 + b, carpet(rng.choice(["red", "orange", "yellow", "lime", "light_blue"])) if False else wool(rng.choice(["red", "yellow", "light_blue"])))
    # ladders out of the water
    v.set(px0 + 2, yr + 1, pz0 + 1, LADDERS[3])

def crown_garden(v, info, rng, style):
    yr = info["ys"][-1]
    m, e = roof_cells(info)
    W, D = m.shape
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    for x in range(1, W - 1):
        for z in range(1, D - 1):
            if m[x, z] and not e[x, z] and not (cb[0] - 1 <= x <= cb[1] + 1 and cb[2] - 1 <= z <= cb[3] + 1):
                if (x + z) % 7 == 0 and min(x, z, W - 1 - x, D - 1 - z) >= 3:
                    v.set(x, yr + 1, z, blk("azalea_leaves_flowered", persistent_bit=True, update_bit=False) if False else pw.AZALEA_LEAVES)
                elif (x * 3 + z) % 5 == 0:
                    v.set(x, yr + 1, z, rng.choice(FLOWERS))
                v.set(x, yr, z, GRASS)

def crown_antenna(v, info, rng, style):
    crown_flat(v, info, rng, style)
    yr = info["ys"][-1]
    qx, qz = info["core"]
    y = yr + FH + 1
    for k in range(12):
        v.set(qx + 2, y + k, qz + 1, IRON_BARS)
    v.set(qx + 2, y + 12, qz + 1, SHROOMLIGHT)

CROWNS = {"flat": crown_flat, "watertower": crown_watertower, "helipad": crown_helipad, "spire": crown_spire,
          "pool": crown_pool, "garden": crown_garden, "antenna": crown_antenna}

# ---------------------------------------------------------------- shops
ITEMS_BY_SHOP = {
    "Pizza": [("bread", 16), ("cooked_beef", 8), ("baked_potato", 8)],
    "Ice Cream": [("snowball", 16), ("cookie", 16), ("sweet_berries", 16)],
    "Bakery": [("bread", 16), ("cake", 1), ("cookie", 32), ("pumpkin_pie", 8)],
    "Toys": [("firework_rocket", 32), ("spyglass", 1), ("bow", 1), ("arrow", 32), ("slime_ball", 8), ("saddle", 1)],
    "Pet Shop": [("cat_spawn_egg", 2), ("wolf_spawn_egg", 2), ("parrot_spawn_egg", 2), ("rabbit_spawn_egg", 2),
                 ("axolotl_bucket", 1), ("tropical_fish_bucket", 2), ("bone", 16), ("lead", 4), ("name_tag", 4)],
    "Flowers": [("poppy", 16), ("dandelion", 16), ("cornflower", 16), ("allium", 16), ("pink_tulip", 16)],
    "Books": [("book", 16), ("writable_book", 4), ("map", 4)],
    "Cafe": [("cookie", 16), ("cake", 1), ("honey_bottle", 8), ("milk_bucket", 1)],
    "Clothes": [("leather_helmet", 1), ("leather_chestplate", 1), ("leather_leggings", 1), ("leather_boots", 1),
                ("pink_dye", 8), ("light_blue_dye", 8), ("lime_dye", 8)],
    "Candy": [("cookie", 32), ("sweet_berries", 32), ("glow_berries", 16), ("honey_bottle", 8), ("cake", 1)],
    "Arcade": [("music_disc_cat", 1), ("music_disc_blocks", 1), ("music_disc_chirp", 1), ("firework_rocket", 16)],
    "Sports": [("bow", 1), ("arrow", 32), ("fishing_rod", 2), ("snowball", 16), ("saddle", 1)],
}
SHOP_TYPES = list(ITEMS_BY_SHOP)
SHOP_THEME = {"Pizza": "red", "Ice Cream": "pink", "Bakery": "yellow", "Toys": "lime", "Pet Shop": "green",
              "Flowers": "magenta", "Books": "brown", "Cafe": "brown", "Clothes": "purple", "Candy": "pink",
              "Arcade": "blue", "Sports": "orange"}

def shop_inside(v, kind, cells, keep, y, rng, name_prefix="shop"):
    """Furnish a shop room."""
    r = Room(v, cells, y, rng)
    r.keep |= keep
    col = SHOP_THEME[kind]
    # counter with the shop's goodies chest behind it
    r.chest(name_prefix + ":" + kind, ITEMS_BY_SHOP[kind])
    cs, inn = r.run(3, need_front=2)
    if cs:
        for (x, z) in cs:
            v.set(x, y, z, cc(col) if kind != "Books" else SPRUCE_PLANKS)
        v.set(cs[1][0], y + 1, cs[1][1], blk("bell", attachment="standing", direction=0, toggle_bit=False)
              if kind in ("Toys", "Pet Shop") else LANTERN)
        r.take(cs)
    if kind in ("Pizza", "Cafe", "Ice Cream", "Bakery", "Candy"):
        r.kitchen()
        for _ in range(4):
            r.dining()
        if kind == "Bakery":
            r.along_wall(SMOKER, 2); r.along_wall(slab("birch_slab", top=True), 3, CAKE)
        if kind in ("Ice Cream", "Candy"):
            for c in ("pink", "white", "brown", "lime", "light_blue", "yellow"):
                r.along_wall(cc(c), 1, sglass(c))
        if kind == "Pizza":
            r.along_wall(blk("furnace", **{"minecraft:cardinal_direction": "south"}), 2)
        if kind == "Cafe":
            r.along_wall(BREWING, 2)
    elif kind == "Toys":
        for c in ("red", "yellow", "lime", "light_blue", "pink", "purple", "orange"):
            r.along_wall(wool(c), 1, wool(rng.choice(["red", "yellow", "lime", "light_blue", "pink"])))
        r.along_wall(JUKEBOX, 1); r.along_wall(blk("noteblock"), 2)
        r.along_wall(blk("slime"), 1)
    elif kind == "Pet Shop":
        for _ in range(3):                      # fish tanks
            cs, inn = r.run(2, need_front=1)
            if cs:
                for (x, z) in cs:
                    v.set(x, y, z, GLASS); v.set(x, y + 1, z, WATER)
                    v.set(x, y + 2, z, GLASS)
                r.take(cs)
        r.along_wall(HAY, 2); r.along_wall(blk("bone_block", deprecated=0, pillar_axis="y"), 1)
        r.along_wall(blk("cauldron", cauldron_liquid="water", fill_level=6), 1)
    elif kind == "Flowers":
        for _ in range(10):
            cs, inn = r.run(1, need_front=1)
            if cs:
                v.set(cs[0][0], y, cs[0][1], GRASS if False else blk("moss_block"))
                v.set(cs[0][0], y + 1, cs[0][1], rng.choice(FLOWERS))
                r.take(cs)
    elif kind == "Books":
        for _ in range(6):
            r.along_wall(BOOKSHELF, 3, BOOKSHELF)
        r.along_wall(LECTERN, 1)
        r.dining()
    elif kind == "Clothes":
        for c in ("red", "blue", "pink", "lime", "purple", "yellow", "black", "white"):
            r.along_wall(wool(c), 1)
        r.along_wall(GLASS, 2, GLASS)
    elif kind == "Arcade":
        for _ in range(8):
            cs, inn = r.run(1, need_front=2)
            if cs:
                x, z = cs[0]
                v.set(x, y, z, BLACK_C)
                v.set(x, y + 1, z, sglass(rng.choice(["lime", "magenta", "cyan", "yellow", "red"])))
                ix, iz = DV[inn]
                chair(v, x + ix, y, z + iz, OPP[inn], stairs("dark_oak_stairs"))
                r.take([cs[0], (x + ix, z + iz)])
        r.along_wall(JUKEBOX, 1)
    elif kind == "Sports":
        r.along_wall(TARGET, 3); r.along_wall(HAY, 2)
    r.plants(2)
    r.rug(col)
    role = {"Pizza": "chef", "Bakery": "chef", "Ice Cream": "shop_red", "Candy": "shop_red", "Cafe": "shop_red",
            "Arcade": "casual"}.get(kind, "shop_green")
    people_in(v, cells, y, [role], ("shop", kind, name_prefix, y, min(cells, default=(0, 0))), avoid=keep, gift="shop:" + kind)
    k = ("shoppers", kind, name_prefix, y, min(cells, default=(0, 0)))
    if _prng(k).random() < 0.5:
        people_in(v, cells, y, pick_roles(k, CROWD, 1), k, avoid=keep, mode="walk", leash=6)

def shopfront(v, x0, x1, y, z, name, col, rng, awning=True):
    """Glass shop windows along local z = z between x0..x1, an open door in the middle, a sign, an awning (front +z)."""
    mid = (x0 + x1) // 2
    for x in range(x0, x1 + 1):
        for dy in (1, 2, 3):
            v.set(x, y + dy, z, GLASS if abs(x - mid) > 0 else AIR)
    if awning:
        for x in range(x0, x1 + 1):
            v.set(x, y + 4, z + 1, wool(col) if (x - x0) % 2 == 0 else wool("white"))
    wall_sign(v, mid, y + 4, z + (2 if awning else 1), 2, name)

def shop_prog(kind):
    def p(v, cells, keep, y, rng, info):
        shop_inside(v, kind, cells, keep, y, rng)
    return p

def shop_row(w, rect, front, rng, kinds, floors=2, style=None):
    """A row of small shops side by side (each its own little building, apartments upstairs)."""
    v, W, D = lot_view(w, rect, front, "shops.")
    n = len(kinds)
    each = W // n
    styles = ["brick", "red", "sand", "terra", "stone"]
    for i, kind in enumerate(kinds):
        x0 = i * each
        sw = each if i < n - 1 else W - x0
        st = style or styles[i % len(styles)]
        d = min(D, 22)
        sv = View(w, *v.to_world(x0, D - d), "shop.", v.rot)
        info = tower(sv, sw, d, floors, st, [shop_prog(kind)] + ["apartments" if sw >= 17 else "office"] * (floors - 1),
                     rng, crown="flat", front_open=True, core=floors > 1, name=kind)
        col = SHOP_THEME[kind]
        fz = d - 1
        for x in range(1, sw - 1):
            if abs(x - sw // 2) > 1:
                sv.set(x, G + 4, fz + 1, wool(col) if x % 2 else wool("white"))
    # a parking lot behind the shops
    cols = ["red", "blue", "white", "black", "yellow", "lime", "light_blue", "orange"]
    pz1 = D - min(D, 22) - 3
    if pz1 > 8:
        fill(v, 0, W - 1, G, G, 0, pz1, ASPHALT)
        for x in range(1, W - 4, 5):
            for z0 in (1, pz1 - 6):
                if z0 + 5 > pz1:
                    continue
                v.set(x - 1 if x else 0, G, z0, WHITE_C)
                if rng.random() < 0.6:
                    car(v, x, G + 1, z0, rng.choice(cols), 2)

# ---------------------------------------------------------------- outdoor bits
def street_tree(v, x, y, z, kind="oak"):
    log, leaves = {"oak": (OAK_LOG, OAK_LEAVES), "birch": (BIRCH_LOG, BIRCH_LEAVES),
                   "cherry": (CHERRY_LOG, CHERRY_LEAVES)}[kind]
    for k in range(4):
        v.set(x, y + k, z, log)
    for a in range(-2, 3):
        for b in range(-2, 3):
            for c in range(2, 6):
                d = a * a + b * b + (c - 4) ** 2 * 1.4
                if d <= 6.5 and v.get(x + a, y + c, z + b) == AIR:
                    v.set(x + a, y + c, z + b, leaves)

def bench(v, x, y, z, facing, n=2):
    dx, dz = DV[0 if facing in (2, 3) else 2]
    for k in range(n):
        chair(v, x + dx * k, y, z + dz * k, facing, stairs("spruce_stairs"))

def car(v, x, y, z, color, along, rng=None):
    """A little block car, 5 long and 3 wide, starting at (x, z) and running along weirdo direction `along`."""
    dx, dz = DV[along]
    sx, sz = (0, 1) if along in (0, 1) else (1, 0)
    for i in range(5):
        for j in range(3):
            px, pz = x + dx * i + sx * j, z + dz * i + sz * j
            v.set(px, y, pz, cc(color))
            if 1 <= i <= 3:
                v.set(px, y + 1, pz, sglass("light_blue") if i != 2 else cc(color))
    for i in (0, 4):
        for j in (-1, 3):
            v.set(x + dx * i + sx * j, y, z + dz * i + sz * j, BLACK_C)
    v.set(x + dx * 4, y, z + dz * 4, SEA_LANTERN)
    v.set(x + dx * 4 + sx * 2, y, z + dz * 4 + sz * 2, SEA_LANTERN)

def truck(v, x, y, z, color, along, kind="fire"):
    """A bigger vehicle 8 long, 3 wide (fire truck, ambulance, mail truck, police van)."""
    dx, dz = DV[along]
    sx, sz = (0, 1) if along in (0, 1) else (1, 0)
    body = {"fire": cc("red"), "ambulance": cc("white"), "mail": cc("white"), "police": cc("blue"), "bus": cc("yellow")}[kind]
    stripe = {"fire": cc("white"), "ambulance": cc("red"), "mail": cc("blue"), "police": cc("white"), "bus": BLACK_C}[kind]
    for i in range(8):
        for j in range(3):
            px, pz = x + dx * i + sx * j, z + dz * i + sz * j
            v.set(px, y, pz, stripe if (i in (2, 5) and kind != "fire") else body)
            v.set(px, y + 1, pz, (sglass("light_blue") if (i == 7 or (kind == "bus" and j in (0, 2) and i % 2)) else body))
            v.set(px, y + 2, pz, body if i >= 2 or kind == "bus" else AIR)
    for i in (1, 6):
        for j in (-1, 3):
            v.set(x + dx * i + sx * j, y, z + dz * i + sz * j, BLACK_C)
    if kind == "fire":
        for i in range(0, 7):
            v.set(x + dx * i + sx * 1, y + 3, z + dz * i + sz * 1, blk("ladder", facing_direction=1) if False else IRON_BARS)
    if kind in ("ambulance", "police", "fire"):
        v.set(x + dx * 6, y + 3, z + dz * 6, cc("red") if kind != "police" else cc("blue"))
        v.set(x + dx * 6 + sx * 2, y + 3, z + dz * 6 + sz * 2, cc("red"))
    v.set(x + dx * 7, y, z + dz * 7, SEA_LANTERN)
    v.set(x + dx * 7 + sx * 2, y, z + dz * 7 + sz * 2, SEA_LANTERN)

def pave(v, x0, x1, z0, z1, mat=None, rng=None):
    fill(v, x0, x1, G, G, z0, z1, mat if mat is not None else SMOOTH_STONE)
    fill(v, x0, x1, G + 1, G + 30, z0, z1, AIR)

def planter_trees(v, W, D, rng, margin=2, step=11, kind="oak"):
    """Trees in planters round the edge of a lot (local frame, lot [0, W) x [0, D))."""
    for x in range(margin, W - margin, step):
        for z in (margin, D - 1 - margin):
            if v.get(x, G + 1, z) == AIR and v.get(x, G, z) not in (WATER,):
                v.set(x, G, z, GRASS)
                street_tree(v, x, G + 1, z, kind)
    for z in range(margin + step, D - margin - step + 1, step):
        for x in (margin, W - 1 - margin):
            if v.get(x, G + 1, z) == AIR:
                v.set(x, G, z, GRASS)
                street_tree(v, x, G + 1, z, kind)

# ---------------------------------------------------------------- civic programs
STYLES["civic"] = (QUARTZ, pane(), SMOOTH_QUARTZ, SMOOTH_STONE)
STYLES["white"] = (cc("white"), sglass("light_blue"), cc("light_gray"), SMOOTH_STONE)
STYLES["school"] = (BRICKS, pane(), cc("white"), BIRCH_PLANKS)

def room_of(v, cells, keep, y, rng):
    r = Room(v, cells, y, rng)
    r.keep |= keep
    return r

def prog_townhall(v, cells, keep, y, rng, info):
    """Council chamber: rows of seats facing the mayor's lectern and bell, flags, a red carpet."""
    W, D = info["W"], info["D"]
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    r = room_of(v, cells, keep, y, rng)
    # seats in rows in front of the core (toward the door)
    for z in range(cb[3] + 3, D - 4, 2):
        for x in range(3, W - 3):
            if abs(x - W // 2) > 1 and r.free((x, z)):
                chair(v, x, y, z, 3, stairs("dark_oak_stairs"))
                r.take([(x, z)])
    # the stage behind (north of) the core
    for x in range(3, W - 3):
        for z in range(2, cb[2] - 1):
            if (x, z) in cells:
                v.set(x, y - 1, z, DARK_OAK_PLANKS)
    v.set(W // 2, y, cb[2] - 3, LECTERN)
    v.set(W // 2 + 2, y, cb[2] - 3, BELL)
    for x in (W // 2 - 4, W // 2 + 4):
        fill(v, x, x, y, y + 2, 2, 2, OAK_FENCE)
        v.set(x, y + 3, 2, wool("blue")); v.set(x, y + 3, 3, wool("red")) if False else None
    for z in range(cb[3] + 1, D - 1):
        for x in (W // 2 - 1, W // 2, W // 2 + 1):
            if v.get(x, y, z) == AIR and (x, z) in cells:
                v.set(x, y, z, carpet("red"))
    r.plants(6)
    people_in(v, {(W // 2 + a, cb[2] - 4 + b) for a in (-2, -1, 1, 2) for b in (0, -1)}, y, ["mayor"], "mayor", gift="mayor",
              say=["Welcome to Metropolis!", "I'm the mayor. I take care of the city."])
    people_in(v, cells, y, ["office", "casual", "grandparent"], ("townhall", y), avoid=keep)

def prog_mayor(v, cells, keep, y, rng, info):
    r = room_of(v, cells, keep, y, rng)
    for _ in range(6):
        r.along_wall(BOOKSHELF, 3, BOOKSHELF)
    cs, inn = r.run(3, need_front=2)
    if cs:
        for (x, z) in cs:
            v.set(x, y, z, slab("dark_oak_slab", top=True))
        v.set(cs[1][0], y + 1, cs[1][1], LANTERN)
        ix, iz = DV[inn]
        chair(v, cs[1][0] + ix, y, cs[1][1] + iz, OPP[inn], stairs("dark_oak_stairs"))
        r.take(cs + [(cs[1][0] + ix, cs[1][1] + iz)])
    r.chest("mayor", [("gold_ingot", 8), ("emerald", 8), ("golden_helmet", 1), ("name_tag", 4)])
    r.dining(); r.dining()
    r.plants(6)
    r.rug("red")
    prog_office(v, r.cells - r.used, keep, y, rng, info)
    people_in(v, cells, y, ["office"], ("mayor office", y), avoid=keep)

def prog_bank(v, cells, keep, y, rng, info):
    """The bank hall: a teller counter with bars, waiting benches, and the vault full of gold behind an iron door."""
    W, D = info["W"], info["D"]
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    r = room_of(v, cells, keep, y, rng)
    # vault: in the back-left corner
    vx0, vx1, vz0, vz1 = 2, min(cb[0] - 3, 12), 2, min(cb[2] - 2, 10)
    if vx1 - vx0 >= 5 and vz1 - vz0 >= 4:
        for x in range(vx0, vx1 + 1):
            for z in range(vz0, vz1 + 1):
                if x in (vx0, vx1) or z in (vz0, vz1):
                    fill(v, x, x, y, y + 3, z, z, IRON_BLOCK)
                r.take([(x, z)])
        for x in range(vx0 + 1, vx1):
            for z in range(vz0 + 1, vz1):
                v.set(x, y - 1, z, GOLD)
                if (x + z) % 3 == 0:
                    v.set(x, y, z, GOLD)
                    if (x * z) % 4 == 0:
                        v.set(x, y + 1, z, EMERALD if (x + z) % 2 else DIAMOND)
        dzv = (vz0 + vz1) // 2
        put_door(v, vx1, y, dzv, "iron_door", "x")
        v.set(vx1 + 1, y + 1, dzv + 1, blk("stone_button", button_pressed_bit=False, facing_direction=5))
        v.set(vx1 + 1, y, dzv + 1, IRON_BLOCK)
        bw.chest(v, "bank vault", vx0 + 1, y, vz0 + 1, [("gold_ingot", 64), ("emerald", 32), ("diamond", 16), ("gold_nugget", 64)], "south")
        bw.chest(v, "bank vault 2", vx0 + 2, y, vz0 + 1, [("gold_block", 8), ("emerald", 32), ("golden_apple", 4)], "south")
        r.take([(vx1 + 1, dzv + 1)])
        r.keep |= {(vx1 + 1, dzv), (vx1 + 2, dzv)}
    # teller counter across the hall in front of the core
    tz = cb[3] + 3
    for x in range(3, W - 3):
        if r.free((x, tz)) and abs(x - W // 2) > 1:
            v.set(x, y, tz, DARK_OAK_PLANKS)
            v.set(x, y + 1, tz, IRON_BARS if x % 3 else GOLD)
            r.take([(x, tz)])
    for x in range(3, W - 3, 3):
        if r.free((x, tz - 1)):
            chair(v, x, y, tz - 1, 2, stairs("dark_oak_stairs")); r.take([(x, tz - 1)])
    for _ in range(4):
        cs, inn = r.run(3, need_front=2)
        if cs:
            for (x, z) in cs:
                chair(v, x, y, z, inn, stairs("dark_oak_stairs"))
            r.take(cs)
    r.plants(6)
    people_in(v, {(x, tz - 1) for x in range(3, W - 3)}, y, ["banker", "banker"], "tellers", gift="banker")
    people_in(v, {(vx1 + a, (vz0 + vz1) // 2 + b) for a in (2, 3) for b in (-2, 2)}, y, ["guard"], "vault guard",
              say=["I guard the gold!", "The vault is full of gold!"])
    people_in(v, cells, y, ["casual", "grandparent"], ("bank", y), avoid=keep)

def prog_police(v, cells, keep, y, rng, info):
    W, D = info["W"], info["D"]
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    r = room_of(v, cells, keep, y, rng)
    tz = cb[3] + 3
    for x in range(4, W - 4):
        if r.free((x, tz)) and abs(x - W // 2) > 1:
            v.set(x, y, tz, cc("blue")); r.take([(x, tz)])
    # jail cells along the back wall
    for i, x0 in enumerate(range(2, W - 6, 6)):
        if x0 + 4 >= cb[0] - 1 and x0 <= cb[1] + 1:
            continue
        cellset = [(x, z) for x in range(x0, x0 + 5) for z in range(1, 7)]
        if not all(c in cells for c in cellset):
            continue
        for (x, z) in cellset:
            if x in (x0, x0 + 4) or z == 6:
                fill(v, x, x, y, y + 3, z, z, IRON_BARS)
        put_door(v, x0 + 2, y, 6, "iron_door", "z")
        v.bed(x0 + 1, y, 1, 3, 7) if False else bed(v, x0 + 1, y, 2, 3, "gray")
        v.set(x0 + 3, y, 1, CAULDRON)
        r.take(cellset)
        r.keep |= {(x0 + 2, 7), (x0 + 2, 8)}
    r.chest("police", [("iron_ingot", 8), ("lead", 4), ("spyglass", 1), ("compass", 1), ("map", 2)])
    for _ in range(3):
        r.dining()
    r.along_wall(IRON_BLOCK, 1, sglass("light_blue"))
    r.plants(4)
    prog_office(v, r.cells - r.used, keep, y, rng, info)
    people_in(v, {(x, tz - 1) for x in range(4, W - 4)}, y, ["police"], "front desk", gift="police")
    people_in(v, cells, y, ["police", "police"], ("police", y), avoid=keep, gift="police")

def prog_er(v, cells, keep, y, rng, info):
    W, D = info["W"], info["D"]
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    r = room_of(v, cells, keep, y, rng)
    tz = cb[3] + 3
    for x in range(4, W - 4):
        if r.free((x, tz)) and abs(x - W // 2) > 1:
            v.set(x, y, tz, cc("white")); r.take([(x, tz)])
    for _ in range(5):
        cs, inn = r.run(3, need_front=2)
        if cs:
            for (x, z) in cs:
                chair(v, x, y, z, inn, stairs("birch_stairs"))
            r.take(cs)
    r.chest("hospital", [("golden_apple", 4), ("honey_bottle", 8), ("milk_bucket", 2), ("glistering_melon_slice", 8)])
    prog_ward(v, r.cells - r.used, keep, y, rng, info)
    people_in(v, {(x, tz - 1) for x in range(4, W - 4)}, y, ["nurse"], "er desk", gift="doctor")
    people_in(v, cells, y, ["doctor", "grandparent", "kid"], ("er", y), avoid=keep, gift="doctor")

def prog_post(v, cells, keep, y, rng, info):
    W, D = info["W"], info["D"]
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    r = room_of(v, cells, keep, y, rng)
    tz = cb[3] + 3
    for x in range(3, W - 3):
        if r.free((x, tz)) and abs(x - W // 2) > 1:
            v.set(x, y, tz, cc("blue")); r.take([(x, tz)])
    # PO boxes: a wall of barrels
    for _ in range(3):
        cs, inn = r.run(4, need_front=2)
        if cs:
            for (x, z) in cs:
                fill(v, x, x, y, y + 2, z, z, blk("barrel", facing_direction=[4, 5, 2, 3][OPP[inn]] if False else 1, open_bit=False))
            r.take(cs)
    # sorting room: chests of letters and parcels
    for k in range(6):
        cs, inn = r.run(1, need_front=1)
        if cs:
            bw.chest(v, "post office", cs[0][0], y, cs[0][1],
                     [("paper", 32), ("book", 4), ("map", 2), ("writable_book", 2)] if k % 2 else
                     [("chest", 1), ("bundle", 2) if False else ("barrel", 2), ("cake", 1)], FACE[inn])
            r.take(cs)
    r.plants(4)
    for _ in range(3):
        r.dining()
    people_in(v, {(x, tz - 1) for x in range(3, W - 3)}, y, ["mail", "mail"], "post counter", gift="mail")
    people_in(v, cells, y, ["casual"], ("post", y), avoid=keep)

def prog_library(v, cells, keep, y, rng, info):
    W, D = info["W"], info["D"]
    r = room_of(v, cells, keep, y, rng)
    xs = [x for x, z in cells]; zs = [z for x, z in cells]
    for z in range(min(zs) + 1, max(zs), 4):          # shelf rows
        for x in range(min(xs) + 2, max(xs) - 1):
            if r.free((x, z)) and r.free((x, z + 1)) and (x - min(xs)) % 9 not in (0, 1):
                fill(v, x, x, y, y + 2, z, z, BOOKSHELF)
                r.take([(x, z)])
    for _ in range(4):
        r.dining()
    for _ in range(3):
        r.along_wall(LECTERN, 1)
    r.along_wall(blk("enchanting_table"), 1)
    r.chest("library", [("book", 16), ("writable_book", 4), ("map", 2), ("compass", 1)])
    r.plants(4)
    k = ("library", y)
    people_in(v, cells, y, ["librarian"] + pick_roles(k, ["kid", "casual", "grandparent"], 2), k, avoid=keep, gift="librarian")

def prog_classroom(v, cells, keep, y, rng, info):
    """Desks in rows facing a blackboard, a teacher's desk."""
    r = room_of(v, cells, keep, y, rng)
    xs = [x for x, z in cells]; zs = [z for x, z in cells]
    # blackboard on the north wall, desks facing it
    for x in range(min(xs) + 2, max(xs) - 1):
        if (x, min(zs)) in cells:
            v.set(x, y + 1, min(zs) - 1, cc("green") if False else blk("black_concrete"))
            v.set(x, y + 2, min(zs) - 1, BLACK_C)
    for z in range(min(zs) + 3, max(zs) - 1, 2):
        for x in range(min(xs) + 2, max(xs) - 1, 2):
            if r.free((x, z)) and r.free((x, z + 1)):
                v.set(x, y, z, slab("birch_slab", top=True))
                chair(v, x, y, z + 1, 3, BIRCH_STAIRS)
                r.take([(x, z), (x, z + 1)])
    r.chest("school", [("book", 8), ("writable_book", 4), ("paper", 32), ("map", 2), ("cookie", 8)])
    r.along_wall(BOOKSHELF, 3)
    r.plants(3)
    k = ("class", y)
    people_in(v, {(x, min(zs) + 1) for x in range(min(xs) + 2, max(xs) - 1)}, y, ["teacher"], k + ("t",), gift="teacher",
              say=["Time to learn!", "Good job today!"])
    people_in(v, cells, y, ["kid", "kid", "kid"], k)

def prog_school_ground(v, cells, keep, y, rng, info):
    """The gym: a basketball court with hoops."""
    r = room_of(v, cells, keep, y, rng)
    xs = [x for x, z in cells]; zs = [z for x, z in cells]
    for (x, z) in cells:
        if (x, z) not in keep:
            v.set(x, y - 1, z, OAK_PLANKS if (x + z) % 9 else blk("stripped_oak_log", pillar_axis="x") if False else OAK_PLANKS)
    for x in (min(xs) + 1, max(xs) - 1):
        z = (min(zs) + max(zs)) // 2
        if (x, z) in cells:
            fill(v, x, x, y, y + 3, z, z, IRON_BARS)
            v.set(x, y + 3, z, cc("orange"))
    prog_lobby(v, {c for c in cells if c[1] > (min(zs) + max(zs)) // 2 + 3}, keep, y, rng, info)
    people_in(v, cells, y, ["kid", "kid", "kid", "sports"], ("school gym", y), avoid=keep, mode="walk", leash=10)

def prog_grocery(v, cells, keep, y, rng, info):
    """Aisles of food barrels and chests, produce bins, freezers, checkouts by the door."""
    W, D = info["W"], info["D"]
    r = room_of(v, cells, keep, y, rng)
    foods = [[("bread", 32), ("cookie", 32)], [("apple", 32), ("carrot", 32)], [("cooked_chicken", 16), ("cooked_beef", 16)],
             [("melon_slice", 32), ("sweet_berries", 32)], [("baked_potato", 32), ("pumpkin_pie", 8)],
             [("cooked_salmon", 16), ("cooked_cod", 16)], [("milk_bucket", 2), ("honey_bottle", 8), ("cake", 2)],
             [("golden_carrot", 8), ("beetroot_soup", 1), ("mushroom_stew", 1)]]
    xs = [x for x, z in cells]; zs = [z for x, z in cells]
    zf = max(zs)
    k = 0
    for x in range(min(xs) + 3, max(xs) - 2, 4):          # aisles run front to back
        for z in range(min(zs) + 2, zf - 7):
            if r.free((x, z)):
                v.set(x, y, z, BARREL)
                v.set(x, y + 1, z, [MELON, PUMPKIN, HAY, blk("dried_kelp_block"), BARREL, blk("honey_block") if False else BARREL][(x + z) % 6])
                if z % 5 == 0:
                    bw.chest(v, "grocery", x, y + 2, z, foods[k % len(foods)], "east")
                    k += 1
                r.take([(x, z)])
    # freezers along the back wall
    for x in range(min(xs) + 1, max(xs)):
        z = min(zs)
        if (x, z) in cells and r.free((x, z)):
            v.set(x, y, z, PACKED_ICE); v.set(x, y + 1, z, sglass("light_blue")); r.take([(x, z)])
    # checkouts by the door
    for x in range(min(xs) + 2, max(xs) - 1, 5):
        z = zf - 4
        if abs(x - W // 2) > 2 and r.free((x, z)) and r.free((x + 1, z)):
            v.set(x, y, z, cc("lime")); v.set(x + 1, y, z, BLACK_C)
            v.set(x + 1, y + 1, z, blk("light_weighted_pressure_plate", redstone_signal=0))
            r.take([(x, z), (x + 1, z)])
    r.plants(4)
    people_in(v, {(x, zf - 3) for x in range(min(xs) + 2, max(xs) - 1)}, y, ["shop_green", "shop_green"], "checkout", gift="grocery")
    people_in(v, cells, y, ["casual", "grandparent", "kid"], ("grocery", y), avoid=keep, mode="walk", leash=14)

def prog_mall(v, cells, keep, y, rng, info, food_court=False):
    """Shops all round the outside of the floor, each open to the middle; benches and a fountain in the middle."""
    qx, qz = info["core"]
    cb = core_box(qx, qz)
    rx0, rx1, rz0, rz1 = cb[0] - 5, cb[1] + 5, cb[2] - 5, cb[3] + 5
    units = {}
    for (x, z) in cells:
        if rx0 <= x <= rx1 and rz0 <= z <= rz1:
            continue
        if x < rx0:
            key = ("w", z // 9)
        elif x > rx1:
            key = ("e", z // 9)
        elif z < rz0:
            key = ("n", x // 9)
        else:
            key = ("s", x // 9)
        units.setdefault(key, set()).add((x, z))
    wall = cc("white")
    kinds = SHOP_TYPES[:]
    rng.shuffle(kinds)
    for n, (key, cs) in enumerate(sorted(units.items())):
        if len(cs) < 10:
            continue
        side = key[0]
        edge = set()
        for (x, z) in cs:
            for dx, dz in DV.values():
                nb = (x + dx, z + dz)
                if nb in cells and nb not in cs and not (rx0 <= nb[0] <= rx1 and rz0 <= nb[1] <= rz1):
                    edge.add((x, z))
        for (x, z) in edge:
            fill(v, x, x, y, y + 3, z, z, wall)
        kind = kinds[n % len(kinds)] if not food_court else rng.choice(["Pizza", "Ice Cream", "Bakery", "Cafe", "Candy"])
        inner = cs - edge
        shop_inside(v, kind, inner, set(), y, rng, "mall")
    # the middle: benches, plants, a fountain
    for (x, z) in cells:
        if rx0 <= x <= rx1 and rz0 <= z <= rz1 and not (cb[0] - 2 <= x <= cb[1] + 2 and cb[2] - 2 <= z <= cb[3] + 2):
            if (x + z) % 6 == 0:
                plant(v, x, y, z, rng)
    if food_court:
        r = room_of(v, {(x, z) for (x, z) in cells if rx0 <= x <= rx1 and rz0 <= z <= rz1}, keep, y, rng)
        for _ in range(8):
            r.dining()
    people_in(v, {(x, z) for (x, z) in cells if rx0 <= x <= rx1 and rz0 <= z <= rz1}, y,
              pick_roles(("mall", y), CROWD, 4), ("mall", y), avoid=keep, mode="walk", leash=12)

def prog_food_court(v, cells, keep, y, rng, info):
    prog_mall(v, cells, keep, y, rng, info, food_court=True)

def prog_bunks(v, cells, keep, y, rng, info):
    r = room_of(v, cells, keep, y, rng)
    for _ in range(8):
        if not r.bed("red"):
            break
    r.kitchen(); r.kitchen()
    r.dining(); r.dining()
    r.sofa("red")
    r.chest("fire station", [("water_bucket", 4), ("bucket", 4), ("fire_charge", 0) if False else ("iron_helmet", 2), ("cooked_beef", 8)])
    r.plants(3)
    people_in(v, cells, y, ["firefighter", "firefighter"], ("bunks", y), avoid=keep, gift="firefighter")

for _k, _f in (("townhall", prog_townhall), ("mayor", prog_mayor), ("bank", prog_bank), ("police", prog_police),
               ("er", prog_er), ("post", prog_post), ("library", prog_library), ("classroom", prog_classroom),
               ("school_ground", prog_school_ground), ("grocery", prog_grocery), ("mall", prog_mall),
               ("food_court", prog_food_court), ("bunks", prog_bunks)):
    PROGRAMS[_k] = _f

# ---------------------------------------------------------------- downtown buildings
def site(w, rect, front, margin=5, prefix=""):
    """Level and pave a lot; returns the view of the whole lot and the building box inside its margin."""
    x0, x1, z0, z1 = rect
    fill(w, x0, x1, G + 1, MAX_Y - 1, z0, z1, AIR)
    fill(w, x0, x1, G, G, z0, z1, POL_ANDESITE)
    v, W, D = lot_view(w, rect, front, prefix)
    return v, W, D

def sub_view(v, x0, z0):
    """A view of the same lot shifted to local (x0, z0)."""
    wx, wz = v.to_world(x0, z0)
    return View(v.w, wx, wz, v.prefix, v.rot)

def lot_trees(v, W, D, rng, kind="oak"):
    for x in range(2, W - 2, 10):
        for z in (1, D - 2):
            if v.get(x, G + 1, z) == AIR and v.get(x, G + 2, z) == AIR:
                v.set(x, G, z, GRASS)
                street_tree(v, x, G + 1, z, kind)

def plaza_benches(v, W, D, rng):
    for x in range(4, W - 4, 9):
        if v.get(x, G + 1, D - 2) == AIR and v.get(x + 1, G + 1, D - 2) == AIR:
            bench(v, x, G + 1, D - 2, 3)

def b_tower(w, rect, front, rng, floors, style, programs, crown, name=None, shape="rect", setbacks=(), margin=5,
            **kw):
    v, W, D = site(w, rect, front)
    bv = sub_view(v, margin, margin)
    info = tower(bv, W - 2 * margin, D - 2 * margin, floors, style, programs, rng, shape=shape, setbacks=setbacks,
                 crown=crown, name=name, **kw)
    lot_trees(v, W, D, rng)
    plaza_benches(v, W, D, rng)
    return v, W, D, info

def b_skyscraper(w, rect, front, rng, kind):
    """The big towers in the middle of downtown."""
    k = kind
    if k == "metropolis":
        progs = ["lobby"] + ["office"] * 18 + ["restaurant", "deck"] + ["office"] * 5 + ["deck"]
        return b_tower(w, rect, front, rng, 27, "glass", progs, "spire", "Metropolis Tower",
                       setbacks=[(12, 3), (21, 6)], all_glass_top=True)
    if k == "bank":
        progs = ["bank"] + ["office"] * 16 + ["restaurant"]
        return b_tower(w, rect, front, rng, 18, "gold", progs, "spire", "Gold Bank", setbacks=[(10, 3), (15, 6)])
    if k == "hotel":
        progs = ["lobby", "restaurant", "gym"] + ["hotel"] * 17
        return b_tower(w, rect, front, rng, 20, "blue", progs, "pool", "Grand Hotel", setbacks=[(14, 2)])
    if k == "round":
        progs = ["lobby"] + ["office"] * 20 + ["deck"]
        return b_tower(w, rect, front, rng, 22, "teal", progs, "helipad", "Sky Tower", shape="round")
    if k == "apartments_tall":
        progs = ["lobby", "gym"] + ["apartments"] * 14 + ["restaurant"]
        return b_tower(w, rect, front, rng, 17, "dark", progs, "garden", "Park View Apartments")
    if k == "glass2":
        progs = ["lobby"] + ["office"] * 13 + ["deck"]
        return b_tower(w, rect, front, rng, 15, "teal", progs, "antenna", "Ocean Tower", shape="chamfer")
    if k == "deco":
        progs = ["lobby"] + ["office"] * 21 + ["restaurant", "deck"]
        return b_tower(w, rect, front, rng, 24, "deco", progs, "spire", "Sunrise Building",
                       setbacks=[(8, 2), (14, 4), (19, 7)])
    if k == "dark":
        progs = ["lobby"] + ["office"] * 20
        return b_tower(w, rect, front, rng, 21, "dark", progs, "helipad", "Midnight Tower", setbacks=[(16, 3)])
    raise KeyError(k)

def b_midrise(w, rect, front, rng, kind=None, floors=None):
    st = rng.choice(["brick", "stone", "sand", "terra", "red", "brick"])
    floors = floors or rng.randint(5, 10)
    shop = rng.choice(SHOP_TYPES)
    upper = rng.choice(["apartments", "apartments", "office"])
    crown = rng.choice(["watertower", "flat", "garden", "watertower"])
    progs = [shop_prog(shop)] + [upper] * (floors - 1)
    v, W, D, info = b_tower(w, rect, front, rng, floors, st, progs, crown, shop, margin=rng.choice((4, 5, 6)))
    return v, W, D, info

def b_office_mid(w, rect, front, rng, floors, style, name):
    progs = ["lobby"] + ["office"] * (floors - 1)
    return b_tower(w, rect, front, rng, floors, style, progs, rng.choice(["flat", "helipad", "antenna", "garden"]), name)

def b_apartment_mid(w, rect, front, rng, floors, style, name):
    progs = ["lobby"] + ["apartments"] * (floors - 1)
    return b_tower(w, rect, front, rng, floors, style, progs, rng.choice(["garden", "pool", "watertower"]), name)

def b_townhall(w, rect, front, rng):
    v, W, D = site(w, rect, front, prefix="town hall.")
    # plaza in front: fountain and flags
    bz1 = D - 18
    bv = sub_view(v, 6, 4)
    bW, bD = W - 12, bz1 - 4
    info = tower(bv, bW, bD, 3, "civic", ["townhall", "mayor", "office"], rng, crown="flat", name="Town Hall",
                 front_open=True)
    # portico: columns and steps across the front
    fz = bD
    for x in range(1, bW - 1, 3):
        fill(bv, x, x, G + 1, G + 9, fz + 2, fz + 2, QPILLAR)
    fill(bv, 0, bW - 1, G + 10, G + 10, fz, fz + 3, SMOOTH_QUARTZ)
    for k in range(5):                    # pediment (a triangle over the columns)
        fill(bv, k * 2, bW - 1 - k * 2, G + 11 + k, G + 11 + k, fz + 3, fz + 3, QUARTZ)
    fill(bv, 0, bW - 1, G + 1, G + 1, fz + 1, fz + 3, AIR)
    fill(bv, 0, bW - 1, G, G, fz + 1, fz + 4, SMOOTH_QUARTZ)
    wall_sign(bv, bW // 2, G + 11, fz + 4, 2, "Town Hall")
    # the dome over the roof (round the stair house)
    yr = info["ys"][-1]
    cx, cz = bW // 2, bD // 2
    R = 10
    for a in range(-R, R + 1):
        for b in range(-R, R + 1):
            for c in range(0, R + 1):
                d = math.sqrt(a * a + b * b + c * c)
                if R - 1.1 <= d <= R:
                    bv.set(cx + a, yr + 1 + c, cz + b, blk("oxidized_copper") if c > 1 else QUARTZ)
    fill(bv, cx - 2, cx + 2, yr + 1, yr + 4, cz + R - 1, cz + R, AIR)      # a doorway out onto the roof
    for k in range(5):
        bv.set(cx, yr + R + 1 + k, cz, QPILLAR if k < 4 else GOLD)
    bv.set(cx, yr + R + 6, cz, LIGHTNING_ROD)
    # plaza: fountain, flagpoles, benches, trees
    pz = D - 9
    px = W // 2
    for a in range(-6, 7):
        for b in range(-6, 7):
            d = math.hypot(a, b)
            if d <= 6.4:
                v.set(px + a, G, pz + b, SMOOTH_QUARTZ if d > 5 else blk("light_blue_concrete"))
                if 4.4 < d <= 5.4:
                    v.set(px + a, G + 1, pz + b, QUARTZ)
                elif d <= 4.4:
                    v.set(px + a, G, pz + b, WATER)
                    v.set(px + a, G - 1, pz + b, cc("light_blue"))
    fill(v, px, px, G + 1, G + 4, pz, pz, QUARTZ)
    v.set(px, G + 5, pz, WATER)
    for x in (px - 12, px + 12):
        fill(v, x, x, G + 1, G + 9, pz - 3, pz - 3, IRON_BARS)
        fill(v, x + 1, x + 3, G + 7, G + 9, pz - 3, pz - 3, wool("blue"))
        v.set(x + 1, G + 9, pz - 3, wool("white")); v.set(x + 3, G + 7, pz - 3, wool("red"))
    for x in range(3, W - 3, 8):
        bench(v, x, G + 1, D - 2, 3)
    lot_trees(v, W, D, rng, "cherry")
    w.spawn = v.to_world(px, pz + 8)
    w.spawn = (w.spawn[0], G + 1, w.spawn[1])
    sx, sz = v.to_world(px + 3, pz + 8)
    w.chest("spawn", sx, G + 1, sz, [pw.item(0, "minecart", 4), pw.item(0, "elytra", 1), pw.item(0, "firework_rocket", 64),
                                      pw.item(0, "map", 1), pw.item(0, "spyglass", 1), pw.item(0, "bread", 16),
                                      pw.item(0, "cookie", 16), pw.item(0, "torch", 32)] , facing="south")
    w.places["town hall"] = (w.spawn[0], G + 1, w.spawn[2] - 0)

def b_police(w, rect, front, rng):
    v, W, D, info = b_tower(w, rect, front, rng, 3, "blue", ["police", "office", "office"], "flat", "Police")
    # cars out front and flashing lights on the roof
    for i, x in enumerate((2, W - 7)):
        car(v, x, G + 1, D - 4, "blue" if i else "white", 0)
        v.set(x + 2, G + 2, D - 3, cc("red") if i else cc("blue"))
    yr = info["ys"][-1]
    return v, W, D, info

def b_hospital(w, rect, front, rng):
    v, W, D, info = b_tower(w, rect, front, rng, 9, "white", ["er"] + ["ward"] * 7 + ["office"], "helipad",
                            "Hospital", setbacks=[(6, 2)])
    truck(v, 2, G + 1, D - 4, "white", 0, "ambulance")
    # a red cross high on the front
    bv = sub_view(v, 5, 5)
    bW, bD = W - 10, D - 10
    y = info["ys"][5] + 2
    for a in range(-3, 4):
        for b in range(-1, 2):
            bv.set(bW // 2 + a, y + b, bD - 1, RED_C)
            bv.set(bW // 2 + b, y + a, bD - 1, RED_C)
    return v, W, D, info

def b_post(w, rect, front, rng):
    v, W, D, info = b_tower(w, rect, front, rng, 2, "brick", ["post", "office"], "flat", "Post Office")
    for x in (3, W - 4):
        v.set(x, G + 1, D - 3, cc("blue")); v.set(x, G + 2, D - 3, blk("iron_trapdoor", direction=0, open_bit=False, upside_down_bit=False) if False else cc("blue"))
        v.set(x, G + 3, D - 3, slab("smooth_stone_slab") if False else blk("blue_concrete_powder"))
    truck(v, W - 12, G + 1, D - 4, "white", 0, "mail")
    return v, W, D, info

def b_library(w, rect, front, rng):
    v, W, D, info = b_tower(w, rect, front, rng, 3, "civic", ["library"] * 3, "garden", "Library")
    # two lion-ish stone statues by the steps
    for x in (W // 2 - 5, W // 2 + 5):
        fill(v, x, x, G + 1, G + 1, D - 4, D - 4, STONE_BRICKS)
        v.set(x, G + 2, D - 4, blk("chiseled_stone_bricks"))
    return v, W, D, info

def b_school(w, rect, front, rng):
    v, W, D = site(w, rect, front, prefix="school.")
    bv = sub_view(v, 4, 4)
    info = tower(bv, W - 8, D - 22, 3, "school", ["school_ground", "classroom", "classroom"], rng, crown="flat",
                 name="School")
    # playground in front: swings, slide, sandbox, hopscotch
    pz0 = D - 16
    fill(v, 2, W - 3, G, G, pz0, D - 2, GRASS)
    for x in range(4, 12):
        for z in range(pz0 + 2, pz0 + 8):
            v.set(x, G, z, SAND)
    playground(v, 14, pz0 + 2, rng)
    for i, c in enumerate(["red", "orange", "yellow", "lime", "light_blue", "purple"]):
        v.set(W - 6, G, pz0 + 2 + i, cc(c))
    truck(v, W - 12, G + 1, D - 3, "yellow", 0, "bus")
    return v, W, D, info

def playground(v, x, z, rng):
    """Swings, a slide and a climbing frame (local frame; ground at G)."""
    # swings
    fill(v, x, x, G + 1, G + 4, z, z, OAK_FENCE); fill(v, x + 4, x + 4, G + 1, G + 4, z, z, OAK_FENCE)
    fill(v, x, x + 4, G + 5, G + 5, z, z, OAK_LOG if False else blk("oak_log", pillar_axis="x"))
    for sx in (x + 1, x + 3):
        v.set(sx, G + 4, z, CHAIN); v.set(sx, G + 3, z, CHAIN)
        v.set(sx, G + 2, z, slab("oak_slab"))
    # slide: a ladder up a little tower, then a ramp of stairs down the other side
    t = x + 8
    fill(v, t, t + 1, G + 1, G + 3, z, z + 1, cc("red"))
    fill(v, t, t + 1, G + 3, G + 3, z, z + 1, cc("yellow"))
    for k in range(1, 4):
        v.set(t - 1, G + k, z, LADDERS[4])
    for k in range(3):
        for b_ in (z, z + 1):
            v.set(t + 2 + k, G + 3 - k, b_, QSTAIRS[1])
    # climbing frame
    c = x + 15
    for a in range(0, 4):
        for b in range(0, 4):
            if a in (0, 3) or b in (0, 3):
                for y in range(G + 1, G + 4):
                    if (a + b + y) % 2 == 0:
                        v.set(c + a, y, z + b, cc(rng.choice(["lime", "light_blue", "yellow", "pink"])))
    v.set(c + 1, G + 4, z + 1, cc("light_blue")); v.set(c + 2, G + 4, z + 2, cc("pink"))

def b_fire_station(w, rect, front, rng):
    v, W, D = site(w, rect, front, prefix="fire.")
    m = 5
    bv = sub_view(v, m, m)
    bW, bD = W - 2 * m, D - 2 * m
    info = tower(bv, bW, bD, 2, "red", ["empty", "bunks"], rng, crown="flat", name="Fire Station", front_open=False)
    # garage bays: big openings in the front with a truck in each
    bays = [3, bW - 8]
    for bx in bays:
        fill(bv, bx, bx + 4, G + 1, G + 4, bD - 1, bD - 1, AIR)
        fill(bv, bx, bx + 4, G, G, bD - 12, bD + 3, SMOOTH_STONE)
        truck(bv, bx + 1, G + 1, bD - 10, "red", 2, "fire")
        for k in range(0, 5):
            bv.set(bx + k, G + 5, bD, cc("white") if k % 2 else RED_C)
    # a front door between the bays, and a pole down from upstairs
    fill(bv, bW // 2 - 1, bW // 2 + 1, G + 1, G + 3, bD - 1, bD - 1, AIR)
    px, pz = bays[0] + 6, bD - 6
    bv.set(px, info["ys"][1], pz, AIR)
    for y in range(G + 1, info["ys"][1] + 2):
        bv.set(px, y, pz, SCAFFOLD)
    fill(v, 0, W - 1, G, G, D - m, D - 1, ASPHALT)
    for x in (2, W - 3):
        v.set(x, G + 1, D - 2, RED_C); v.set(x, G + 2, D - 2, blk("red_concrete_powder"))       # hydrants
    bv.set(bW // 2, info["ys"][2] + 1, bD // 2 - 6, BELL)
    lot_trees(v, W, D, rng)

def b_museum(w, rect, front, rng):
    v, W, D = site(w, rect, front, prefix="museum.")
    m = 4
    x0, x1, z0, z1 = m, W - 1 - m, m, D - 1 - m - 4
    hgt = 16
    shell(v, x0, x1, G, G + hgt, z0, z1, SMOOTH_SANDSTONE, SMOOTH_QUARTZ, SMOOTH_SANDSTONE)
    # tall windows and a glass skylight
    for x in range(x0 + 3, x1 - 1, 4):
        fill(v, x, x, G + 3, G + 12, z0, z0, GLASS); fill(v, x, x, G + 3, G + 12, z1, z1, GLASS)
    for z in range(z0 + 3, z1 - 1, 4):
        fill(v, x0, x0, G + 3, G + 12, z, z, GLASS); fill(v, x1, x1, G + 3, G + 12, z, z, GLASS)
    fill(v, x0 + 4, x1 - 4, G + hgt, G + hgt, z0 + 4, z1 - 4, GLASS)
    for x in range(x0 + 4, x1 - 3, 6):
        for z in range(z0 + 4, z1 - 3, 6):
            v.set(x, G + hgt - 1, z, HANG_LANTERN) if False else v.set(x, G + hgt, z, SEA_LANTERN)
    # front: portico with columns and steps, open doorway
    cx = (x0 + x1) // 2
    fill(v, cx - 2, cx + 2, G + 1, G + 5, z1, z1, AIR)
    for x in range(x0, x1 + 1, 3):
        fill(v, x, x, G + 1, G + 10, z1 + 3, z1 + 3, QPILLAR)
    fill(v, x0, x1, G + 11, G + 11, z1, z1 + 4, SMOOTH_QUARTZ)
    fill(v, x0, x1, G, G, z1 + 1, z1 + 5, SMOOTH_QUARTZ)
    wall_sign(v, cx, G + 7, z1 + 1, 2, "Museum")
    # T. rex skeleton in the middle (bone blocks), facing the door
    tx, tz = cx, (z0 + z1) // 2
    spine = [(0, 7), (1, 7), (2, 7), (3, 8), (4, 8), (5, 9), (6, 9), (7, 10)]        # (z offset, height)
    tail = [(-1, 7), (-2, 7), (-3, 6), (-4, 6), (-5, 5), (-6, 5), (-7, 4), (-8, 4), (-9, 3)]
    for dz, hy in spine + tail:
        v.set(tx, G + hy, tz + dz, BONE)
    for dz in (0, 2, 4):                                   # ribs
        for side in (-1, 1):
            v.set(tx + side, G + 6, tz + dz, BONE); v.set(tx + side, G + 5, tz + dz, BONE)
    for side in (-1, 1):                                    # legs
        for k in range(1, 7):
            v.set(tx + side * 2, G + k, tz - 1 + (1 if k > 4 else 0), BONE)
        v.set(tx + side * 2, G + 1, tz + 1, BONE)
    for a in range(0, 4):                                   # the skull
        for b in (-1, 0, 1):
            v.set(tx + b, G + 10, tz + 8 + a, BONE)
            v.set(tx + b, G + 11, tz + 8 + a, BONE if a < 3 else AIR)
        v.set(tx, G + 9, tz + 8 + a, BONE)
    v.set(tx - 1, G + 11, tz + 9, blk("black_concrete")); v.set(tx + 1, G + 11, tz + 9, BLACK_C)
    for side in (-1, 1):
        v.set(tx + side, G + 8, tz + 7, BONE)                # little arms
    fill(v, tx - 3, tx + 3, G, G, tz - 11, tz + 12, DARK_OAK_PLANKS)
    # gems on pedestals in glass cases
    gems = [DIAMOND, EMERALD, AMETHYST, GOLD, blk("lapis_block"), blk("redstone_block"), blk("copper_block"),
            blk("raw_gold_block")]
    k = 0
    for x in (x0 + 4, x1 - 4):
        for z in range(z0 + 4, z1 - 3, 5):
            v.set(x, G + 1, z, QUARTZ)
            v.set(x, G + 2, z, gems[k % len(gems)])
            v.set(x, G + 3, z, GLASS)
            k += 1
    # paintings: blocky pictures on the back wall
    pics = [["ooooo", "oyyyo", "oyyyo", "ggggg"], ["bbbbb", "bwbbb", "bbbwb", "ggggg"], ["ppppp", "prrrp", "prrrp", "ppppp"]]
    pal = {"o": cc("light_blue"), "y": YELLOW_C, "g": cc("green"), "b": cc("blue"), "w": WHITE_C, "p": cc("pink"), "r": RED_C}
    for i, pic in enumerate(pics):
        bx = x0 + 4 + i * 9
        if bx + 5 < x1:
            bw.pixel_art(v, bx, G + 5, z0 + 1, pic, pal)
    # a fossil chest
    bw.chest(v, "museum", x0 + 2, G + 1, z0 + 2, [("bone", 32), ("bone_meal", 16), ("amethyst_shard", 16), ("emerald", 4)])
    lot_trees(v, W, D, rng)

def b_grocery(w, rect, front, rng):
    v, W, D = site(w, rect, front, prefix="grocery.")
    bv = sub_view(v, 3, 3)
    bW, bD = W - 6, D - 20
    info = tower(bv, bW, bD, 1, "terra", ["grocery"], rng, crown="flat", name="Grocery Store", core=False)
    # big shop windows and a green stripe
    for x in range(1, bW - 1):
        if abs(x - bW // 2) > 1:
            fill(bv, x, x, G + 1, G + 3, bD - 1, bD - 1, GLASS)
        bv.set(x, G + 4, bD - 1, cc("lime"))
    # parking lot with cars and shopping carts
    pz0 = D - 15
    fill(v, 1, W - 2, G, G, pz0, D - 2, ASPHALT)
    cols = ["red", "blue", "white", "black", "yellow", "lime", "light_blue", "orange"]
    for i, x in enumerate(range(2, W - 4, 5)):
        for z in (pz0 + 1, pz0 + 8):
            v.set(x - 1, G, z, WHITE_C); v.set(x - 1, G, z + 1, WHITE_C); v.set(x - 1, G, z + 2, WHITE_C)
            if rng.random() < 0.6 and abs(x - W // 2) > 3:
                car(v, x, G + 1, z, rng.choice(cols), 2)
    for k in range(3):
        v.set(W // 2 - 4 + k, G + 1, pz0 - 1, IRON_BARS)

def b_mall(w, rect, front, rng):
    return b_tower(w, rect, front, rng, 3, "sand", ["mall", "mall", "food_court"], "garden", "Shopping Mall")

def b_theater(w, rect, front, rng):
    v, W, D = site(w, rect, front, prefix="theater.")
    m = 4
    x0, x1, z0, z1 = m, W - 1 - m, m, D - 1 - m
    hgt = 14
    shell(v, x0, x1, G, G + hgt, z0, z1, cc("purple") if False else blk("purpur_block", pillar_axis="y"), cc("red"), blk("purpur_block", pillar_axis="y"))
    # lobby at the front (z1 side), screen at the back
    lz = z1 - 10
    fill(v, x0 + 1, x1 - 1, G + 1, G + 10, lz, lz, blk("purpur_block", pillar_axis="y"))
    for x in (x0 + 4, x1 - 4):
        fill(v, x - 1, x + 1, G + 1, G + 3, lz, lz, AIR)
    fill(v, x0 + 3, x1 - 3, G + 4, G + 11, z0 + 1, z0 + 1, WHITE_C)          # the screen
    fill(v, x0 + 2, x1 - 2, G + 3, G + 12, z0 + 1, z0 + 1, BLACK_C) if False else None
    for x in (x0 + 2, x1 - 2):
        fill(v, x, x, G + 3, G + 12, z0 + 1, z0 + 1, RED_C)
    # rows of seats climbing toward the back of the room
    row = 0
    for z in range(z0 + 7, lz - 1, 2):
        y = G + 1 + row
        fill(v, x0 + 1, x1 - 1, G + 1, y - 1, z, z + 1, DARK_OAK_PLANKS)
        for x in range(x0 + 2, x1 - 1):
            if abs(x - (x0 + x1) // 2) > 1:
                chair(v, x, y, z, 3, stairs("crimson_stairs") if False else stairs("dark_oak_stairs"))
            else:
                v.set(x, y - 1, z, DARK_OAK_PLANKS)
                v.set(x, y, z + 1, AIR)
                v.set(x, y - 1, z + 1, DARK_OAK_PLANKS)
        # an aisle stair up the middle
        cxm = (x0 + x1) // 2
        for x in (cxm - 1, cxm, cxm + 1):
            v.set(x, y - 1, z, stairs("dark_oak_stairs")[3] if row else DARK_OAK_PLANKS)
        row += 1
    for x in range(x0 + 2, x1 - 1, 5):
        v.set(x, G + hgt - 1, (z0 + lz) // 2, HANG_LANTERN) if False else v.set(x, G + hgt, (z0 + lz) // 2, SEA_LANTERN)
    # lobby: snack counter with popcorn
    for x in range(x0 + 3, x1 - 2):
        v.set(x, G + 1, lz + 3, cc("red") if x % 2 else WHITE_C)
        if x % 3 == 0:
            v.set(x, G + 2, lz + 3, blk("yellow_wool"))
    bw.chest(v, "theater snacks", x0 + 2, G + 1, lz + 3, [("cookie", 32), ("sweet_berries", 32), ("honey_bottle", 8), ("cake", 1)], "south")
    for x in range(x0 + 2, x1 - 1, 4):
        v.set(x, G + 4, lz + 1, SEA_LANTERN)
    # front: doors and a marquee with lights
    cx = (x0 + x1) // 2
    fill(v, cx - 2, cx + 2, G + 1, G + 3, z1, z1, AIR)
    fill(v, x0 + 2, x1 - 2, G + 5, G + 7, z1 + 1, z1 + 2, BLACK_C)
    for x in range(x0 + 2, x1 - 1):
        v.set(x, G + 5, z1 + 2, GLOWSTONE if x % 2 else BLACK_C)
        v.set(x, G + 7, z1 + 2, GLOWSTONE if x % 2 == 0 else BLACK_C)
    wall_sign(v, cx, G + 6, z1 + 3, 2, "Movies")
    lot_trees(v, W, D, rng)

def b_parking(w, rect, front, rng):
    """A 4-level parking garage with a ramp, and cars."""
    v, W, D = site(w, rect, front, prefix="garage.")
    m = 3
    x0, x1, z0, z1 = m, W - 1 - m, m, D - 1 - m
    lv = 4
    cols = ["red", "blue", "white", "black", "yellow", "lime", "light_blue", "orange", "gray", "green"]
    levels = 4
    for k in range(levels + 1):
        y = G + lv * k
        if k:
            fill(v, x0, x1, y, y, z0, z1, SMOOTH_STONE)
        fill(v, x0, x1, y + 1, y + 1, z0, z0, cc("yellow")); fill(v, x0, x1, y + 1, y + 1, z1, z1, cc("yellow"))
        fill(v, x0, x0, y + 1, y + 1, z0, z1, cc("yellow")); fill(v, x1, x1, y + 1, y + 1, z0, z1, cc("yellow"))
        for x in range(x0, x1 + 1, 8):
            for z in range(z0, z1 + 1, 8):
                fill(v, x, x, y + 1, y + lv - 1, z, z, SMOOTH_STONE if k < levels else AIR)
        if k < levels:
            for x in range(x0 + 3, x1 - 4, 4):
                for z in (z0 + 2, z1 - 6):
                    if rng.random() < 0.55:
                        car(v, x, y + 1, z, rng.choice(cols), 2)
    # entrances in the front
    fill(v, (x0 + x1) // 2 - 3, (x0 + x1) // 2 + 3, G + 1, G + 1, z1, z1, AIR)
    # ramps up each level along the middle (2 wide, 4 rise over 8)
    rx = (x0 + x1) // 2 - 1
    for k in range(levels):
        y = G + lv * k
        zstart = z0 + 10 if k % 2 == 0 else z1 - 10
        dirn = -1 if k % 2 == 0 else 1
        for i in range(lv):
            zz = zstart + dirn * i * 2
            for x in (rx, rx + 1):
                for t in range(2):
                    v.set(x, y + 1 + i, zz + dirn * t, SMOOTH_STONE if t == 0 else slab("smooth_stone_slab"))
        # hole above the ramp
        for i in range(lv * 2 + 1):
            for x in (rx, rx + 1):
                v.set(x, y + lv, zstart + dirn * i, AIR)
    # stairs too (in a corner)
    for k in range(levels):
        y = G + lv * k
        for i in range(lv):
            v.set(x0 + 1 + i, y + 1 + i, z0 + 1, QSTAIRS[0])
            v.set(x0 + 1 + i, y + lv, z0 + 1, AIR) if i > 0 else None
    wall_sign(v, (x0 + x1) // 2, G + 3, z1 + 1, 2, "Parking")
    lot_trees(v, W, D, rng)

def b_gas_station(w, rect, front, rng):
    v, W, D = site(w, rect, front, prefix="gas.")
    fill(v, 1, W - 2, G, G, 1, D - 2, ASPHALT)
    # canopy over pumps
    cx0, cx1, cz0, cz1 = 6, W - 7, D - 22, D - 8
    fill(v, cx0, cx1, G + 6, G + 6, cz0, cz1, WHITE_C)
    for x in range(cx0, cx1 + 1):
        v.set(x, G + 6, cz0, RED_C); v.set(x, G + 6, cz1, RED_C)
    for x in range(cx0 + 2, cx1 - 1, 6):
        for z in (cz0 + 4, cz1 - 4):
            fill(v, x, x, G + 1, G + 5, z, z, SMOOTH_QUARTZ)
            v.set(x, G + 1, z + 1, RED_C); v.set(x, G + 2, z + 1, RED_C); v.set(x, G + 3, z + 1, BLACK_C)
            v.set(x, G + 1, z - 1, RED_C); v.set(x, G + 2, z - 1, RED_C)
    for x in range(cx0 + 3, cx1 - 2, 5):
        v.set(x, G + 5, (cz0 + cz1) // 2, SEA_LANTERN)
        v.set(x, G + 6, (cz0 + cz1) // 2, SEA_LANTERN)
    car(v, cx0 + 4, G + 1, cz0 + 6, "red", 0)
    car(v, cx1 - 12, G + 1, cz1 - 7, "light_blue", 1)
    # a little shop at the back
    sv = sub_view(v, 4, 2)
    tower(sv, W - 8, D - 28, 1, "white", [shop_prog("Candy")], rng, crown="flat", name="Gas and Snacks", core=False)
    # price sign
    fill(v, W - 3, W - 3, G + 1, G + 6, D - 3, D - 3, IRON_BARS)
    fill(v, W - 4, W - 2, G + 7, G + 9, D - 3, D - 3, WHITE_C)
    v.set(W - 3, G + 8, D - 3, RED_C)

def b_arena(w, rect, front, rng):
    """A small sports arena: an oval of seats round a court, a scoreboard, open to the sky."""
    v, W, D = site(w, rect, front, prefix="arena.")
    cx, cz = (W - 1) / 2, (D - 1) / 2
    ra, rb = W / 2 - 2, D / 2 - 2
    for x in range(W):
        for z in range(D):
            e = ((x - cx) / ra) ** 2 + ((z - cz) / rb) ** 2
            if e > 1:
                continue
            # rows from the court (e ~ 0.35) out to the wall
            if e < 0.33:
                v.set(x, G, z, OAK_PLANKS if (abs(x - cx) > 1 or True) else WHITE_C)
                continue
            rowh = int((math.sqrt(e) - math.sqrt(0.33)) / (1 - math.sqrt(0.33)) * 9)
            fill(v, x, x, G + 1, G + rowh, z, z, cc("light_gray"))
            ang = math.atan2((z - cz) / rb, (x - cx) / ra)
            seat_col = ["red", "white"][int(math.degrees(ang) // 30) % 2]
            if v.get(x, G + rowh + 1, z) == AIR:
                v.set(x, G + rowh + 1, z, carpet(seat_col))
            if e > 0.96:
                fill(v, x, x, G + 1, G + 12, z, z, cc("light_gray"))
    # court lines and hoops
    for z in range(D):
        if ((cz - z) / rb) ** 2 < 0.33:
            v.set(int(cx), G, z, WHITE_C)
    for x in (int(cx - ra * 0.5), int(cx + ra * 0.5)):
        pass
    hx = int(cx)
    for z in (int(cz - rb * 0.5), int(cz + rb * 0.5)):
        fill(v, hx, hx, G + 1, G + 4, z, z, IRON_BARS)
        v.set(hx, G + 4, z, cc("orange"))
    # entrances: tunnels through the stands at the front and back
    for z0_, z1_ in ((int(cz + rb * 0.55), D - 1), (0, int(cz - rb * 0.55))):
        fill(v, hx - 1, hx + 1, G + 1, G + 3, z0_, z1_, AIR)
    # scoreboard
    fill(v, hx - 4, hx + 4, G + 13, G + 17, 2, 2, BLACK_C)
    for x in range(hx - 3, hx + 4):
        v.set(x, G + 15, 2, [RED_C, YELLOW_C, cc("lime")][x % 3])
    wall_sign(v, hx, G + 4, D - 1, 2, "Arena")

def b_park(w, rect, front, rng, big=True):
    """A city park: lawns, paths, trees, a pond with a bridge, a playground, a bandstand."""
    v, W, D = site(w, rect, front, prefix="park.")
    fill(v, 0, W - 1, G, G, 0, D - 1, GRASS)
    cx, cz = W // 2, D // 2
    # paths: a cross and a loop
    for x in range(W):
        for z in range(D):
            d = math.hypot(x - cx, z - cz)
            if abs(x - cx) <= 1 or abs(z - cz) <= 1 or abs(d - min(W, D) * 0.36) < 1.2:
                v.set(x, G, z, blk("gravel") if False else bw.COARSE)
    # pond in one quarter
    px, pz = cx + W // 4, cz - D // 4
    for a in range(-8, 9):
        for b in range(-6, 7):
            if (a / 7.5) ** 2 + (b / 5.5) ** 2 <= 1:
                v.set(px + a, G, pz + b, WATER)
                v.set(px + a, G - 1, pz + b, WATER if (a / 6) ** 2 + (b / 4) ** 2 <= 1 else DIRT)
                if rng.random() < 0.08:
                    v.set(px + a, G + 1, pz + b, LILY_PAD)
    # bandstand (gazebo) in the middle
    for a in range(-3, 4):
        for b in range(-3, 4):
            if abs(a) + abs(b) <= 4:
                v.set(cx + a, G, cz + b, SMOOTH_QUARTZ)
    for a, b in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2)):
        fill(v, cx + a, cx + a, G + 1, G + 4, cz + b, cz + b, QPILLAR if abs(a) + abs(b) == 3 else OAK_FENCE)
    for k in range(4):
        for a in range(-3 + k, 4 - k):
            for b in range(-3 + k, 4 - k):
                if abs(a) + abs(b) <= 4 - k:
                    v.set(cx + a, G + 5 + k, cz + b, wool("white") if (a + b) % 2 else wool("red"))
    # playground in another quarter
    playground(v, 3, D - 10, rng)
    # trees and benches
    for _ in range(30):
        x, z = rng.randint(2, W - 3), rng.randint(2, D - 3)
        if v.get(x, G, z) == GRASS and v.get(x, G + 1, z) == AIR and abs(x - cx) > 3 and abs(z - cz) > 3 \
                and math.hypot(x - px, z - pz) > 10 and not (z > D - 13 and x < 24):
            ok = all(v.get(x + a, G + 2, z + b) == AIR for a in (-2, 0, 2) for b in (-2, 0, 2))
            if ok:
                street_tree(v, x, G + 1, z, rng.choice(["oak", "oak", "birch", "cherry"]))
    for k in range(-2, 3):
        if k:
            bench(v, cx + 3, G + 1, cz + k * 7, 1) if False else bench(v, cx + 2, G + 1, cz + k * 7, 1, 1)
    for x in range(W):
        for z in range(D):
            if v.get(x, G, z) == GRASS and v.get(x, G + 1, z) == AIR and rng.random() < 0.08:
                v.set(x, G + 1, z, rng.choice(FLOWERS + [SHORT_GRASS] * 4))

# ---------------------------------------------------------------- downtown layout
# (i, j): block i east of the middle, j south of the middle. Tallest in the middle, lower toward the edge.
DOWNTOWN = {
    (0, 0): ("townhall",),
    (-1, -1): ("sky", "metropolis"), (0, -1): ("sky", "bank"), (1, -1): ("sky", "dark"),
    (-1, 0): ("sky", "round"), (1, 0): ("sky", "hotel"),
    (-1, 1): ("sky", "apartments_tall"), (0, 1): ("sky", "glass2"), (1, 1): ("sky", "deco"),
    (-2, -2): ("library",), (-1, -2): ("office", 12, "blue", "Blue Sky Offices"), (0, -2): ("post",),
    (1, -2): ("apts", 12, "stone", "Maple Apartments"), (2, -2): ("police",),
    (-2, -1): ("museum",), (2, -1): ("office", 14, "glass", "Silver Tower"),
    (-2, 0): ("grocery",), (2, 0): ("mall",),
    (-2, 1): ("theater",), (2, 1): ("apts", 13, "dark", "City Lights Apartments"),
    (-2, 2): ("fire",), (-1, 2): ("shops", ["Pizza", "Ice Cream", "Toys", "Pet Shop"]), (0, 2): ("park",),
    (1, 2): ("hospital",), (2, 2): ("office", 10, "teal", "Harbor Offices"),
    (-3, -3): ("school",), (3, -3): ("gas",), (3, -1): ("parking",), (3, 3): ("arena",),
    (-1, -3): ("shops", ["Bakery", "Books", "Flowers", "Cafe"]), (3, 2): ("shops", ["Clothes", "Candy", "Arcade", "Sports"]),
    (2, -3): ("park",), (-3, 1): ("parking",),
}

def cell_front(i, j):
    """Face the middle of town (or Central Avenue / Main Street for the middle row and column)."""
    if (i, j) == (0, 0):
        return "S"
    if abs(i) >= abs(j):
        return "W" if i > 0 else "E"
    return "N" if j > 0 else "S"

def build_downtown(w):
    rng = random.Random(w.seed + 77)
    w.buildings = {}
    for i in CELLS:
        for j in CELLS:
            rect = cell_rect(i, j)
            spec = DOWNTOWN.get((i, j), ("midrise",))
            kind = spec[0]
            front = cell_front(i, j)
            r = random.Random(w.seed * 1000 + (i + 5) * 31 + (j + 5))
            if kind == "townhall":
                b_townhall(w, rect, front, r)
            elif kind == "sky":
                b_skyscraper(w, rect, front, r, spec[1])
            elif kind == "office":
                b_office_mid(w, rect, front, r, spec[1], spec[2], spec[3])
            elif kind == "apts":
                b_apartment_mid(w, rect, front, r, spec[1], spec[2], spec[3])
            elif kind == "shops":
                v, W, D = site(w, rect, front)
                shop_row(w, (rect[0] + 3, rect[1] - 3, rect[2] + 3, rect[3] - 3) if front in ("S", "N") else
                         (rect[0] + 3, rect[1] - 3, rect[2] + 3, rect[3] - 3), front, r, spec[1])
                lot_trees(v, W, D, r)
            elif kind == "midrise":
                ring = max(abs(i), abs(j))
                b_midrise(w, rect, front, r, floors=r.randint(6, 11) if ring == 2 else r.randint(4, 8))
            else:
                {"library": b_library, "post": b_post, "police": b_police, "museum": b_museum, "grocery": b_grocery,
                 "mall": b_mall, "theater": b_theater, "fire": b_fire_station, "park": b_park, "hospital": b_hospital,
                 "school": b_school, "gas": b_gas_station, "parking": b_parking, "arena": b_arena}[kind](w, rect, front, r)
            w.buildings[(i, j)] = spec

# ---------------------------------------------------------------- street furniture
def street_lights(w):
    """Lamp posts along every sidewalk, traffic lights at downtown corners, trees along the suburban streets."""
    rng = random.Random(w.seed + 5)
    post = IRON_BARS
    surf = w.surf
    # downtown and the boulevards: a lamp every 12 on the outer edge of each sidewalk
    for r in w.roads:
        if r.axis is None:
            continue
        (ax, az), (bx, bz) = r.pts
        if r.axis == "z":
            lo, hi = int(min(az, bz)), int(max(az, bz))
            for z in range(lo + 6, hi - 5, 12):
                for x in (int(ax) - r.hw, int(ax) + r.hw):
                    lamp_at(w, x, z, post)
        else:
            lo, hi = int(min(ax, bx)), int(max(ax, bx))
            for x in range(lo + 6, hi - 5, 12):
                for z in (int(az) - r.hw, int(az) + r.hw):
                    lamp_at(w, x, z, post)
    # traffic lights at downtown corners
    for cx in GRID_LINES:
        for cz in GRID_LINES:
            hx, hz = street_hw(cx), street_hw(cz)
            for sx, sz in ((-1, -1), (1, 1)):
                x, z = cx + sx * (hx), cz + sz * (hz)
                if surf[x - X0, z - Z0] == 2 and w.get(x, G + 1, z) == AIR:
                    fill(w, x, x, G + 1, G + 4, z, z, blk("polished_blackstone_wall") if False else IRON_BARS)
                    w.set(x, G + 5, z, BLACK_C)
                    w.set(x, G + 6, z, RED_C if (cx + cz) % 128 else BLACK_C)
                    w.set(x, G + 7, z, VERDANT if (cx + cz) % 128 == 0 else OCHRE)
    # suburban streets: lamps every 24 and trees every 16, just outside the sidewalk
    for r in w.roads:
        if r.kind != "local":
            continue
        pts = resample(r.pts, 1.0)
        for k in range(8, len(pts) - 8, 8):
            (px, pz), (qx, qz) = pts[k], pts[min(len(pts) - 1, k + 2)]
            tx, tz = qx - px, qz - pz
            L = math.hypot(tx, tz) or 1
            nx, nz = -tz / L, tx / L
            for side in (-1, 1):
                x, z = int(round(px + nx * (r.hw + 1) * side)), int(round(pz + nz * (r.hw + 1) * side))
                if not (X0 < x < X1 - 1 and Z0 < z < Z1 - 1):
                    continue
                if surf[x - X0, z - Z0] != 0 or w.reserved[x - X0, z - Z0]:
                    continue
                if k % 24 == 8 and side == 1:
                    lamp_at(w, x, z, OAK_FENCE, LANTERN, check=False)
                    w.occupied[x - X0, z - Z0] = True
                elif k % 16 == 0 and side == -1:
                    if w.get(x, G + 1, z) == AIR:
                        street_tree(w, x, G + 1, z, rng.choice(["oak", "birch", "oak", "cherry"]))
                        w.occupied[max(0, x - X0 - 2):x - X0 + 3, max(0, z - Z0 - 2):z - Z0 + 3] = True

def lamp_at(w, x, z, post, light=None, check=True):
    if not (X0 <= x < X1 and Z0 <= z < Z1):
        return
    if check and w.get(x, G + 1, z) != AIR:
        return
    if w.surf[x - X0, z - Z0] == 1:
        return
    fill(w, x, x, G + 1, G + 4, z, z, post)
    w.set(x, G + 5, z, light if light is not None else SEA_LANTERN)
    if light is None:
        w.set(x, G + 6, z, slab("smooth_stone_slab"))

def greenbelt(w):
    """Trees and grass round downtown, inside the Beltway."""
    rng = random.Random(w.seed + 9)
    zone, surf = w.zone, w.surf
    for _ in range(2600):
        x, z = rng.randint(-BELT + 12, BELT - 12), rng.randint(-BELT + 12, BELT - 12)
        if zone[x - X0, z - Z0] != ZONE_GREEN or surf[x - X0, z - Z0] != 0 or w.reserved[x - X0, z - Z0]:
            continue
        if any(surf[x - X0 + a, z - Z0 + b] for a in (-3, 0, 3) for b in (-3, 0, 3)):
            continue
        if w.get(x, G + 1, z) == AIR and w.get(x + 2, G + 3, z) == AIR and w.get(x - 2, G + 3, z) == AIR \
                and w.get(x, G + 3, z + 2) == AIR and w.get(x, G + 3, z - 2) == AIR:
            street_tree(w, x, G + 1, z, rng.choice(["oak", "oak", "birch", "cherry", "oak"]))
    for x in range(-BELT, BELT):
        for z in range(-BELT, BELT):
            if zone[x - X0, z - Z0] == ZONE_GREEN and surf[x - X0, z - Z0] == 0 and w.get(x, G + 1, z) == AIR:
                r = rng.random()
                if r < 0.12:
                    w.set(x, G + 1, z, SHORT_GRASS)
                elif r < 0.15:
                    w.set(x, G + 1, z, rng.choice(FLOWERS))

# ---------------------------------------------------------------- subway
LINES = [
    # name, colour, axis, centre line, floor y, half length of a station hall, stations (s, name)
    ("Red Line", "red", "z", MAIN_X, G - 14, 18,
     [(-470, "North End"), (-340, "Maple Park"), (-170, "Uptown"), (32, "Central"), (160, "Park Street"),
      (340, "Sunny Acres"), (470, "Lakeside")]),
    ("Blue Line", "blue", "x", CENTRAL_Z, G - 24, 24,
     [(-470, "West End"), (-340, "Sunset Park"), (-180, "Theater District"), (-72, "Central"), (96, "Market Street"),
      (300, "Airport")]),
]
MEZZ_Y = G - 7               # the ticket hall floor under the street (stairs up to the street from here)

def line_view(w, axis, c):
    """Local frame for a line: x = across (o), z = along (s)."""
    return View(w, c, 0, "subway.", 0) if axis == "z" else View(w, 0, c, "subway.", 3)

def street_hw_at(axis, s):
    return 10 if abs(s) <= CITY_EDGE else 7

def carve_stairs(v, o0, s0, d, y_from, y_to, mat, light=True):
    """2-wide stairs at o0, o0+1 climbing from floor y_from to floor y_to, the first step at s0, going +s (d=1) or
    -s (d=-1). Returns the s of the landing."""
    n = y_to - y_from
    st = QSTAIRS[2] if d > 0 else QSTAIRS[3]
    for i in range(1, n + 1):
        s = s0 + d * (i - 1)
        y = y_from + i
        for o in (o0, o0 + 1):
            v.set(o, y - 1, s, mat)
            v.set(o, y, s, st)
            for c in range(1, 4):
                if v.get(o, y + c, s) not in (AIR,) and y + c <= G:
                    v.set(o, y + c, s, AIR)
        if light and i % 5 == 3:
            v.set(o0 - 1, y + 2, s, SEA_LANTERN)
    s = s0 + d * n
    for o in (o0, o0 + 1):
        for c in range(1, 4):
            if y_to + c <= G:
                v.set(o, y_to + c, s, AIR)
    return s

def build_subway(w):
    w.stations = []
    for (lname, col, axis, c, fy, L, stations) in LINES:
        v = line_view(w, axis, c)
        s_first, s_last = stations[0][0] - L + 2, stations[-1][0] + L - 2
        wall = STONE_BRICKS
        # the tunnel
        for s in range(s_first - 1, s_last + 2):
            fill(v, -5, 5, fy - 1, fy + 6, s, s, wall)
            fill(v, -4, 4, fy + 1, fy + 5, s, s, AIR)
            fill(v, -4, 4, fy, fy, s, s, blk("polished_andesite"))
            if s % 10 == 0:
                v.set(0, fy + 6, s, SEA_LANTERN)
            if s % 20 == 5:
                v.set(-5, fy + 3, s, cc(col)); v.set(5, fy + 3, s, cc(col))
        # stations
        for k, (s0, sname) in enumerate(stations):
            terminal = k in (0, len(stations) - 1)
            a, b = s0 - L, s0 + L
            if k == 0:
                a = s_first - 1
            if k == len(stations) - 1:
                b = s_last + 1
            fill(v, -9, 9, fy - 1, fy + 7, a, b, WHITE_C)
            fill(v, -8, 8, fy + 1, fy + 6, a + 1, b - 1, AIR)
            fill(v, -8, 8, fy + 7, fy + 7, a, b, SMOOTH_QUARTZ)
            fill(v, -1, 1, fy, fy, a + 1, b - 1, blk("polished_andesite"))
            for side in (-1, 1):
                fill(v, 3 * side, 7 * side, fy + 1, fy + 1, a + 1, b - 1, SMOOTH_QUARTZ)
                fill(v, 3 * side, 3 * side, fy + 1, fy + 1, a + 1, b - 1, YELLOW_C)
                fill(v, 9 * side, 9 * side, fy + 3, fy + 3, a, b, cc(col))
                fill(v, 9 * side, 9 * side, fy + 4, fy + 4, a, b, cc(col))
            for s in range(a + 2, b - 1, 5):
                for o in (-5, 0, 5):
                    v.set(o, fy + 7, s, SEA_LANTERN)
            # benches against the walls, name signs, a chest of minecarts on each platform
            for side in (-1, 1):
                for s in range(a + 4, b - 3, 9):
                    if abs(s - s0) > 3:
                        for t in (0, 1):
                            chair(v, 8 * side, fy + 2, s + t, 1 if side > 0 else 0, stairs("spruce_stairs"))
                for s in (s0 - L + 3, s0 + L - 3):
                    if a < s < b:
                        wall_sign(v, 8 * side, fy + 4, s, 1 if side > 0 else 0, sname + "\n" + lname)
                cx_ = 7 * side
                bw.chest(v, "minecarts", cx_, fy + 2, s0 + 2, [("minecart", 4)], "west" if side > 0 else "east")
            # the ticket hall under the street
            hw = street_hw_at(axis, s0)
            ho = hw + 5
            m0, m1 = s0 - 7, s0 + 7
            # stairs up to the street, one on each side, placed where there's room on the surface
            entrances = []
            for side in (-1, 1):
                o0 = hw + 2 if side > 0 else -(hw + 3)
                best = None
                for off in sorted(range(-26, 27), key=abs):
                    for d in (1, -1):
                        sB = s0 + off
                        cells = [(o, s) for o in range(o0 - 1, o0 + 3) for s in range(sB - d, sB + d * 9, d)]
                        ok = True
                        for (o, s) in cells:
                            wx, wz = v.to_world(o, s)
                            if not (X0 + 2 <= wx < X1 - 2 and Z0 + 2 <= wz < Z1 - 2) or w.surf[wx - X0, wz - Z0] != 0:
                                ok = False; break
                            if any(w.get(wx, y, wz) != AIR for y in range(G + 1, G + 4)):
                                ok = False; break
                            if w.get(wx, G, wz) not in (POL_ANDESITE, GRASS, SMOOTH_STONE, ASPHALT, SIDEWALK):
                                ok = False; break
                        if ok:
                            best = (sB, d)
                            break
                    if best:
                        break
                if best is None:
                    continue
                sB, d = best
                entrances.append((o0, sB, d))
                m0, m1 = min(m0, sB - d * 2 if d > 0 else sB + 1, sB - 1), max(m1, sB + 1, sB - d * 2)
            fill(v, -ho, ho, MEZZ_Y - 1, G - 1, m0 - 1, m1 + 1, SMOOTH_STONE)
            fill(v, -ho + 1, ho - 1, MEZZ_Y, MEZZ_Y, m0, m1, SMOOTH_QUARTZ)
            fill(v, -ho + 1, ho - 1, MEZZ_Y + 1, G - 2, m0, m1, AIR)
            for s in range(m0 + 1, m1, 4):
                for o in range(-ho + 2, ho - 1, 5):
                    v.set(o, G - 1, s, SEA_LANTERN)
            for o in (-ho + 1, ho - 1):
                fill(v, o, o, MEZZ_Y + 2, MEZZ_Y + 2, m0, m1, cc(col))
            # stairs from each platform up to the ticket hall
            if axis == "z":
                sA = s0 - (MEZZ_Y - (fy + 1))
            else:
                sA = s0 - (MEZZ_Y - (fy + 1))
            for side in (-1, 1):
                o0 = 5 if side > 0 else -6
                carve_stairs(v, o0, sA, 1, fy + 1, MEZZ_Y, SMOOTH_QUARTZ)
            for (o0, sB, d) in entrances:
                land = carve_stairs(v, o0, sB, d, MEZZ_Y, G, SMOOTH_QUARTZ, light=False)
                # railings round the hole and a sign post
                for i in range(-1, 7):
                    s = sB + d * i
                    for o in (o0 - 1, o0 + 2):
                        v.set(o, G + 1, s, IRON_BARS)
                    if i == -1:
                        v.set(o0, G + 1, s, IRON_BARS); v.set(o0 + 1, G + 1, s, IRON_BARS)
                for o in range(o0 - 1, o0 + 3):
                    for s in range(min(sB - d, land), max(sB - d, land) + 1):
                        wx, wz = v.to_world(o, s)
                        w.reserved[wx - X0, wz - Z0] = True
                po = o0 + 2 if (o0 > 0) else o0 - 1
                ps = land
                fill(v, po, po, G + 1, G + 3, ps, ps, IRON_BARS)
                v.set(po, G + 4, ps, cc(col))
                v.set(po, G + 5, ps, SEA_LANTERN)
                standing_sign(v, po, G + 1, ps + d, 2 if d > 0 else 3, sname + " Station\n" + lname)
                wx, wz = v.to_world(o0, land)
                w.places[f"{lname} {sname} entrance {o0}"] = (wx, G + 1, wz)
            wx, wz = v.to_world(5, s0)
            w.places[f"{lname} {sname} platform"] = (wx, fy + 2, wz)
            w.stations.append((lname, sname, s0, len(entrances)))
        # Central: join the two lines' ticket halls
        # tracks (laid last, through the stations)
        rail_dir = 0
        for o in (-2, 2):
            n = s_last - s_first + 1
            for i, s in enumerate(range(s_first, s_last + 1)):
                end = i in (0, n - 1)
                near_end = i in (1, n - 2)
                v.set(o, fy, s, wall if end else blk("polished_andesite"))
                if end:
                    v.set(o, fy + 1, s, UNPOWERED[rail_dir])
                elif not near_end and i % 8 == 4:
                    v.set(o, fy, s, REDSTONE_BLOCK)
                    v.set(o, fy + 1, s, POWERED[rail_dir])
                else:
                    v.set(o, fy + 1, s, RAIL[rail_dir])
            # bumpers and buttons at both ends
            for s, ds in ((s_first, -1), (s_last, 1)):
                v.set(o, fy + 1, s + ds, wall)
                v.set(o, fy + 2, s + ds, wall)
                bo = 3 if o > 0 else -3
                v.set(bo, fy + 1, s, BUTTON_UP)
                v.set(bo, fy, s, wall)
    # the passage joining the two Central ticket halls (Red at (-32, 32), Blue at (-72, 32))
    fill(w, -64, -47, MEZZ_Y - 1, G - 1, CENTRAL_Z - 3, CENTRAL_Z + 3, SMOOTH_STONE)
    fill(w, -64, -47, MEZZ_Y, MEZZ_Y, CENTRAL_Z - 2, CENTRAL_Z + 2, SMOOTH_QUARTZ)
    fill(w, -64, -47, MEZZ_Y + 1, G - 2, CENTRAL_Z - 2, CENTRAL_Z + 2, AIR)
    for x in range(-62, -47, 4):
        w.set(x, G - 1, CENTRAL_Z, SEA_LANTERN)
    for x in range(-64, -46):
        w.set(x, MEZZ_Y + 2, CENTRAL_Z - 2, cc("red")); w.set(x, MEZZ_Y + 2, CENTRAL_Z + 2, cc("blue"))

# ---------------------------------------------------------------- suburban houses
HOUSE_STYLES = [
    # walls, trim, roof stairs, roof gable fill, floor
    (cc("white"), OAK_PLANKS, DARK_OAK_STAIRS, DARK_OAK_PLANKS, OAK_PLANKS),
    (cc("light_blue"), cc("white"), stairs("deepslate_tile_stairs"), DEEPSLATE_TILES, BIRCH_PLANKS),
    (cc("yellow"), cc("white"), BRICK_STAIRS, BRICKS, OAK_PLANKS),
    (cc("pink"), cc("white"), SPRUCE_STAIRS, SPRUCE_PLANKS, BIRCH_PLANKS),
    (BRICKS, cc("white"), DARK_OAK_STAIRS, DARK_OAK_PLANKS, SPRUCE_PLANKS),
    (BIRCH_PLANKS, SPRUCE_LOG, SPRUCE_STAIRS, SPRUCE_PLANKS, OAK_PLANKS),
    (cc("lime"), cc("white"), stairs("deepslate_tile_stairs"), DEEPSLATE_TILES, OAK_PLANKS),
    (blk("white_terracotta"), DARK_OAK_PLANKS, stairs("mud_brick_stairs"), blk("mud_bricks"), SPRUCE_PLANKS),
    (cc("light_gray"), cc("white"), stairs("cobbled_deepslate_stairs"), blk("cobbled_deepslate"), BIRCH_PLANKS),
    (blk("sandstone"), cc("white"), stairs("red_sandstone_stairs") if False else BRICK_STAIRS, BRICKS, OAK_PLANKS),
]
CAR_COLORS = ["red", "blue", "white", "black", "yellow", "lime", "light_blue", "orange", "gray", "purple", "pink"]

def house(w, v, W, D, rng, yard, front_gap):
    """A house filling local x in [0, W), with the house box at z in [yard_back, yard_back + hd) and the front yard
    in front of it (to z = D - 1, then the sidewalk). Returns True."""
    walls, trim, rstair, rfill, flr = rng.choice(HOUSE_STYLES)
    floors = rng.choice((1, 2, 2))
    garage = rng.random() < 0.6 and W >= 18
    gw = 6 if garage else 0
    hw_ = W - 2 - gw                     # house width
    hd = rng.randint(10, 12)
    back = D - yard - hd                 # back yard depth
    x0, x1 = 1, 1 + hw_ - 1
    z0, z1 = back, back + hd - 1
    gx0, gx1 = x1 + 1, x1 + gw
    ys = [G + FH * k for k in range(floors + 1)]
    top = ys[-1]
    # the box
    for k in range(floors):
        y = ys[k]
        fill(v, x0, x1, y, y, z0, z1, flr if k else flr)
        fill(v, x0, x1, y + 1, y + 4, z0, z1, walls)
        fill(v, x0 + 1, x1 - 1, y + 1, y + 4, z0 + 1, z1 - 1, AIR)
        for x in (x0, x1):
            fill(v, x, x, y + 1, y + 4, z0, z0, trim); fill(v, x, x, y + 1, y + 4, z1, z1, trim)
        # windows
        for x in range(x0 + 2, x1 - 1, 3):
            for z in (z0, z1):
                fill(v, x, x, y + 2, y + 3, z, z, pane())
        for z in range(z0 + 2, z1 - 1, 3):
            for x in (x0, x1):
                if not (garage and x == x1 and k == 0):
                    fill(v, x, x, y + 2, y + 3, z, z, pane())
    fill(v, x0, x1, top, top, z0, z1, flr)
    # roof: ridge along x
    ry = bw.gable_roof(v, x0, x1, z0, z1, top, rstair, rfill)
    # attic: leave it closed. front door
    dx = (x0 + x1) // 2
    fill(v, dx, dx, G + 1, G + 3, z1, z1, AIR)
    put_door(v, dx, G + 1, z1, rng.choice(["wooden_door", "spruce_door", "birch_door", "dark_oak_door"]), "z")
    v.set(dx, G + 3, z1, trim)
    v.set(dx, G + 4, z1 + 1, slab("oak_slab", top=True)) if False else None
    v.set(dx - 1, G + 3, z1 + 1, LANTERN if False else blk("lantern", hanging=False)) if False else None
    # porch light
    v.set(dx + 1, G + 3, z1 + 1, HANG_LANTERN) if False else None
    # garage with a car and the driveway
    if garage:
        fill(v, gx0, gx1, G, G, z0 + 2, z1, SMOOTH_STONE)
        fill(v, gx0, gx1, G + 1, G + 4, z0 + 2, z1, walls)
        fill(v, gx0, gx1 - 1, G + 1, G + 4, z0 + 3, z1 - 1, AIR)
        fill(v, gx0, gx1 - 1, G + 1, G + 3, z1, z1, AIR)                # the open garage door
        fill(v, gx0 - 1, gx1, G + 5, G + 5, z0 + 2, z1, rfill)
        fill(v, gx0, gx1, G + 4, G + 4, z1, z1, trim)
        car(v, gx0 + 1, G + 1, z1 - 5, rng.choice(CAR_COLORS), 2)
        # a door from the garage into the house
        fill(v, x1, x1, G + 1, G + 2, z1 - 2, z1 - 2, AIR)
        fill(v, gx0, gx1 - 1, G, G, z1 + 1, D - 1, cc("gray") if False else SMOOTH_STONE)
        for z in range(z1 + 1, D + front_gap):
            for x in range(gx0, gx1):
                if v.get(x, G, z) == GRASS:
                    v.set(x, G, z, SMOOTH_STONE)
    else:
        # driveway with the car parked on it
        if W - 1 - x1 >= 5:
            pass
    # front path to the sidewalk, flowers, a mailbox
    for z in range(z1 + 1, D + front_gap):
        if v.get(dx, G, z) == GRASS:
            v.set(dx, G, z, blk("bricks") if False else bw.COARSE if False else SMOOTH_STONE)
    for x in range(x0, x1 + 1):
        if x != dx and rng.random() < 0.6 and v.get(x, G + 1, z1 + 1) == AIR:
            v.set(x, G + 1, z1 + 1, rng.choice(FLOWERS + [blk("azalea"), blk("flowering_azalea")]))
    mx = dx + 2
    v.set(mx, G + 1, D - 1, OAK_FENCE); v.set(mx, G + 2, D - 1, BARREL)
    # inside
    room_cells = lambda y, zs, ze: {(x, z) for x in range(x0 + 1, x1) for z in range(zs, ze + 1)}
    stair_cells = set()
    if floors == 2:
        sx = x0 + 1
        side_stairs(v, sx, z0 + 1, ys[:2] + [ys[1]] if False else ys[:2], OAK_FENCE)
        stair_cells = {(x, z) for x in range(sx, sx + 3) for z in range(z0 + 1, z0 + 8)}
    mid = (z0 + z1) // 2
    down = room_cells(ys[0] + 1, z0 + 1, z1 - 1) - stair_cells
    r = Room(v, down, ys[0] + 1, rng)
    r.keep |= {(dx, z1 - 1), (dx, z1 - 2), (dx - 1, z1 - 1), (dx + 1, z1 - 1)}
    if garage:
        r.keep |= {(x1 - 1, z1 - 2), (x1 - 2, z1 - 2)}
    col = rng.choice(["red", "blue", "lime", "pink", "light_blue", "yellow", "purple", "orange", "cyan"])
    r.sofa(col)
    r.kitchen()
    r.dining()
    if floors == 1:
        r.bed(col); r.bed(rng.choice(["pink", "light_blue", "lime", "yellow"]))
        r.chest("house", rng.choice([[("cookie", 8), ("apple", 4)], [("bread", 8)], [("cake", 1)], [("book", 4)]]))
    r.plants(3)
    r.rug(col)
    for x in range(x0 + 2, x1 - 1, 4):
        for z in range(z0 + 2, z1 - 1, 4):
            v.set(x, ys[1] - 0, z, flr) if False else None
    if floors == 2:
        up = room_cells(ys[1] + 1, z0 + 1, z1 - 1) - stair_cells
        r2 = Room(v, up, ys[1] + 1, rng)
        r2.keep |= {(x0 + 1, z0 + 7), (x0 + 2, z0 + 7), (x0 + 1, z0 + 8), (x0 + 2, z0 + 8)}
        r2.bed(col); r2.bed(rng.choice(["pink", "light_blue", "lime", "yellow"]))
        r2.bed(rng.choice(["white", "red", "magenta"])) if rng.random() < 0.5 else None
        r2.chest("house", rng.choice([[("cookie", 8), ("apple", 4)], [("book", 4), ("map", 1)], [("cake", 1)],
                                      [("snowball", 16), ("bow", 1), ("arrow", 16)]]))
        r2.along_wall(BOOKSHELF, 2)
        r2.plants(2)
        r2.rug(rng.choice(["pink", "light_blue", "lime"]))
    # lights
    for k in range(floors):
        for x in range(x0 + 2, x1 - 1, 4):
            for z in range(z0 + 2, z1 - 1, 4):
                if v.get(x, ys[k + 1], z) == flr:
                    v.set(x, ys[k + 1], z, GLOWSTONE if False else SEA_LANTERN) if (x, z) not in stair_cells else None
    # back yard: fence, a tree and one fun thing
    if back >= 5:
        for x in range(0, W):
            v.set(x, G + 1, 0, OAK_FENCE)
        for z in range(0, back):
            v.set(0, G + 1, z, OAK_FENCE); v.set(W - 1, G + 1, z, OAK_FENCE)
        fun = rng.choice(["pool", "trampoline", "swing", "garden", "tree", "doghouse"])
        bx, bz = W // 2, back // 2
        if fun == "pool" and back >= 7:
            fill(v, bx - 3, bx + 2, G, G, bz - 1, bz + 1, WATER)
            fill(v, bx - 3, bx + 2, G - 1, G - 1, bz - 1, bz + 1, cc("light_blue"))
            for x in range(bx - 4, bx + 4):
                for z in (bz - 2, bz + 2):
                    v.set(x, G, z, SMOOTH_STONE)
        elif fun == "trampoline":
            fill(v, bx - 1, bx + 1, G + 1, G + 1, bz - 1, bz + 1, blk("slime"))
            for x in (bx - 2, bx + 2):
                for z in (bz - 2, bz + 2):
                    v.set(x, G + 1, z, blk("blue_carpet") if False else carpet("black"))
        elif fun == "swing":
            fill(v, bx - 2, bx - 2, G + 1, G + 3, bz, bz, OAK_FENCE); fill(v, bx + 2, bx + 2, G + 1, G + 3, bz, bz, OAK_FENCE)
            fill(v, bx - 2, bx + 2, G + 4, G + 4, bz, bz, blk("oak_log", pillar_axis="x"))
            v.set(bx, G + 3, bz, CHAIN); v.set(bx, G + 2, bz, slab("oak_slab"))
        elif fun == "garden":
            for x in range(bx - 3, bx + 4):
                for z in range(max(1, bz - 1), bz + 2):
                    v.set(x, G, z, blk("farmland", moisturized_amount=7))
                    v.set(x, G + 1, z, rng.choice([blk("carrots", growth=7), blk("potatoes", growth=7), blk("wheat", growth=7)]))
            v.set(bx - 4, G, bz, WATER)
        elif fun == "doghouse":
            fill(v, bx - 1, bx + 1, G + 1, G + 2, bz - 1, bz + 1, OAK_PLANKS)
            v.set(bx, G + 1, bz + 1, AIR); v.set(bx, G + 2, bz + 1, AIR)
            fill(v, bx - 1, bx + 1, G + 3, G + 3, bz - 1, bz + 1, slab("dark_oak_slab"))
        if fun in ("tree",) or rng.random() < 0.5:
            tx = 2 if rng.random() < 0.5 else W - 3
            if v.get(tx, G + 1, 2) == AIR:
                street_tree(v, tx, G + 1, 2, rng.choice(["oak", "birch", "cherry"]))
    return True

def place_houses(w):
    """Lots along both sides of every suburban street, each house facing the street."""
    rng = random.Random(w.seed + 21)
    w.houses = []
    surf = w.surf
    road_near = ndimage.binary_dilation(w.road_foot, iterations=1)
    for r in w.roads:
        if r.kind not in ("local", "arterial"):
            continue
        pts = resample(r.pts, 1.0)
        n = len(pts)
        for side in (-1, 1):
            k = 6
            while k < n - 6:
                (px, pz), (qx, qz) = pts[k - 3], pts[min(n - 1, k + 3)]
                tx, tz = qx - px, qz - pz
                L = math.hypot(tx, tz) or 1
                nx, nz = -tz / L * side, tx / L * side          # from the road toward the lot
                # quantize: the house faces back toward the road
                if abs(nx) > abs(nz):
                    front = "W" if nx > 0 else "E"
                else:
                    front = "N" if nz > 0 else "S"
                W = rng.choice((16, 18, 20, 20))
                yard = 6
                D = yard + 12 + rng.randint(7, 10)
                cx, cz = pts[k]
                ox, oz = cx + nx * (r.hw + 1.5 + D / 2), cz + nz * (r.hw + 1.5 + D / 2)
                if front in ("N", "S"):
                    rect = (int(round(ox - W / 2)), int(round(ox - W / 2)) + W - 1,
                            int(round(oz - D / 2)), int(round(oz - D / 2)) + D - 1)
                else:
                    rect = (int(round(ox - D / 2)), int(round(ox - D / 2)) + D - 1,
                            int(round(oz - W / 2)), int(round(oz - W / 2)) + W - 1)
                x0, x1, z0, z1 = rect
                ok = X0 + 3 <= x0 and x1 < X1 - 3 and Z0 + 3 <= z0 and z1 < Z1 - 3
                if ok:
                    sl = (slice(x0 - X0, x1 - X0 + 1), slice(z0 - Z0, z1 - Z0 + 1))
                    ok = (not road_near[sl].any() and not w.occupied[sl].any() and not w.reserved[sl].any()
                          and (w.zone[sl] == ZONE_SUBURB).all())
                if not ok:
                    k += 3
                    continue
                # how far the lot's front edge is from the road (the path and driveway run that far)
                v, LW, LD = lot_view(w, rect, front, "house.")
                gap = 0
                for g in range(0, 9):
                    wx, wz = v.to_world(LW // 2, LD - 1 + g + 1)
                    if not (X0 <= wx < X1 and Z0 <= wz < Z1) or surf[wx - X0, wz - Z0] != 0:
                        break
                    gap += 1
                fill(w, x0, x1, G + 1, G + 12, z0, z1, AIR)
                fill(w, x0, x1, G, G, z0, z1, GRASS)
                house(w, v, LW, LD, random.Random(rng.random()), yard, gap)
                w.occupied[x0 - X0 - 1:x1 - X0 + 2, z0 - Z0 - 1:z1 - Z0 + 2] = True
                w.houses.append((rect, front))
                k += max(W, D) // (1 if front else 1) if False else W + 3
    # cul-de-sac bulbs: a round turning circle at each dead end
    for (q, d) in w.culdesacs:
        cx, cz = int(round(q[0])), int(round(q[1]))
        for a in range(-9, 10):
            for b in range(-9, 10):
                dd = math.hypot(a, b)
                x, z = cx + a, cz + b
                if not (X0 <= x < X1 and Z0 <= z < Z1) or w.occupied[x - X0, z - Z0]:
                    continue
                if dd <= 6.5:
                    w.set(x, G, z, ASPHALT); surf[x - X0, z - Z0] = 1
                elif dd <= 8.5 and surf[x - X0, z - Z0] == 0:
                    w.set(x, G, z, SIDEWALK); surf[x - X0, z - Z0] = 2
        w.set(cx, G, cz, GRASS)
        street_tree(w, cx, G + 1, cz, "oak") if False else w.set(cx, G + 1, cz, blk("flowering_azalea"))

# ---------------------------------------------------------------- suburban parks
def park_view(w, i):
    (cx, cz), (hx, hz), name = w.parks[i]
    return View(w, cx - hx, cz - hz, "park.", 0), 2 * hx + 1, 2 * hz + 1, name

def park_ground(w, v, W, D, rng):
    for x in range(W):
        for z in range(D):
            wx, wz = v.to_world(x, z)
            if w.surf[wx - X0, wz - Z0] == 0 and not w.reserved[wx - X0, wz - Z0]:
                w.set(wx, G, wz, GRASS)

def park_free(w, v, x, z):
    wx, wz = v.to_world(x, z)
    return X0 <= wx < X1 and Z0 <= wz < Z1 and w.surf[wx - X0, wz - Z0] == 0 and not w.reserved[wx - X0, wz - Z0] \
        and w.get(wx, G + 1, wz) == AIR

def park_trees(w, v, W, D, rng, n, avoid):
    for _ in range(n):
        x, z = rng.randint(2, W - 3), rng.randint(2, D - 3)
        if any(a0 <= x <= a1 and b0 <= z <= b1 for a0, a1, b0, b1 in avoid):
            continue
        if all(park_free(w, v, x + a, z + b) for a in (-2, 0, 2) for b in (-2, 0, 2)):
            street_tree(v, x, G + 1, z, rng.choice(["oak", "oak", "birch", "cherry"]))

def soccer_field(v, x0, z0, L, Wd):
    for x in range(x0, x0 + L):
        for z in range(z0, z0 + Wd):
            edge = x in (x0, x0 + L - 1) or z in (z0, z0 + Wd - 1) or x == x0 + L // 2
            v.set(x, G, z, WHITE_C if edge else (GRASS if (x // 3) % 2 else blk("moss_block")))
    for x in (x0 - 1, x0 + L):
        zc = z0 + Wd // 2
        for z in range(zc - 2, zc + 3):
            v.set(x, G + 3, z, WHITE_C)
        fill(v, x, x, G + 1, G + 2, zc - 2, zc - 2, WHITE_C); fill(v, x, x, G + 1, G + 2, zc + 2, zc + 2, WHITE_C)

def picnic_table(v, x, z):
    fill(v, x, x + 2, G + 1, G + 1, z, z, slab("oak_slab", top=True))
    for xx in range(x, x + 3):
        v.set(xx, G + 1, z - 1, slab("oak_slab")); v.set(xx, G + 1, z + 1, slab("oak_slab"))

def build_parks(w):
    rng = random.Random(w.seed + 31)
    # Maple Park: soccer field, playground, pond, picnic tables
    v, W, D, name = park_view(w, 0)
    park_ground(w, v, W, D, rng)
    soccer_field(v, 10, D // 2 - 14, 50, 28)
    playground(v, 70, 8, rng)
    for a in range(-10, 11):
        for b in range(-7, 8):
            if (a / 10) ** 2 + (b / 7) ** 2 <= 1 and park_free(w, v, 105 + a, D // 2 + b):
                v.set(105 + a, G, D // 2 + b, WATER); v.set(105 + a, G - 1, D // 2 + b, WATER)
    for k in range(5):
        picnic_table(v, 72 + k * 8, D - 12)
    park_trees(w, v, W, D, rng, 60, [(8, 62, D // 2 - 16, D // 2 + 16), (68, 95, 6, 14), (93, 117, D // 2 - 9, D // 2 + 9)])
    standing_sign(v, W // 2, G + 1, D - 2, 2, name)
    w.places[name] = (v.to_world(W // 2, D - 3)[0], G + 1, v.to_world(W // 2, D - 3)[1])
    # Lakeside Park: a lake with a beach and a pier, a boathouse
    v, W, D, name = park_view(w, 1)
    park_ground(w, v, W, D, rng)
    lx, lz = W // 2, D // 2
    for x in range(W):
        for z in range(D):
            d = ((x - lx) / (W * 0.38)) ** 2 + ((z - lz) / (D * 0.36)) ** 2
            if not park_free(w, v, x, z) and d > 0.3:
                continue
            if d <= 1:
                depth = 1 + int(4 * (1 - d))
                v.set(x, G, z, WATER)
                for k in range(1, depth + 1):
                    v.set(x, G - k, z, WATER)
                v.set(x, G - depth - 1, z, SAND)
            elif d <= 1.35 and z > lz:
                v.set(x, G, z, SAND)
    for z in range(lz, D - 6):
        for x in (lx - 1, lx, lx + 1):
            v.set(x, G + 1, z, SPRUCE_PLANKS if False else slab("spruce_slab", top=False))
        if z % 4 == 0:
            v.set(lx - 2, G + 1, z, SPRUCE_FENCE); v.set(lx + 2, G + 1, z, SPRUCE_FENCE)
            v.set(lx - 2, G + 2, z, LANTERN)
    # lifeguard chair
    fill(v, lx + 12, lx + 12, G + 1, G + 3, D - 10, D - 10, OAK_FENCE)
    v.set(lx + 12, G + 4, D - 10, RED_C)
    park_trees(w, v, W, D, rng, 50, [(int(lx - W * 0.45), int(lx + W * 0.45), int(lz - D * 0.45), D - 1)])
    for k in range(4):
        picnic_table(v, 6 + k * 6, 6)
    standing_sign(v, W // 2, G + 1, D - 2, 2, name)
    w.places[name] = (v.to_world(lx, D - 3)[0], G + 1, v.to_world(lx, D - 3)[1])
    # Sunset Park: baseball diamond with bleachers, a skate park, a playground
    v, W, D, name = park_view(w, 2)
    park_ground(w, v, W, D, rng)
    hx, hz = W // 2, D - 30                  # home plate
    for x in range(W):
        for z in range(D):
            dx, dz = x - hx, hz - z
            if dz >= -2 and abs(dx) <= dz + 2 and math.hypot(dx, dz) <= 52 and park_free(w, v, x, z):
                inf = abs(dx) + abs(dz - 14) <= 15
                v.set(x, G, z, bw.COARSE if inf else GRASS)
    for (bx, bz) in ((hx, hz), (hx + 14, hz - 14), (hx, hz - 28), (hx - 14, hz - 14)):
        v.set(bx, G, bz, WHITE_C)
    fill(v, hx - 6, hx + 6, G + 1, G + 4, hz + 4, hz + 4, IRON_BARS)
    for k in range(3):
        for x in range(hx - 10, hx + 11):
            if abs(x - hx) > 6:
                v.set(x, G + 1 + k, hz + 5 + k, stairs("spruce_stairs")[3])
                for kk in range(k):
                    v.set(x, G + 1 + kk, hz + 5 + k, SPRUCE_PLANKS)
    # skate park: ramps
    sz = D - 14
    for k in range(4):
        fill(v, 4, 14, G + 1 + k, G + 1 + k, sz + k, sz + k, SMOOTH_STONE if False else stairs("smooth_quartz_stairs")[3])
        fill(v, 4, 14, G + 1, G + k, sz + k, sz + k, SMOOTH_STONE)
    fill(v, 4, 14, G + 1, G + 4, sz + 4, sz + 5, SMOOTH_STONE)
    playground(v, W - 26, D - 10, rng)
    park_trees(w, v, W, D, rng, 40, [(hx - 54, hx + 54, hz - 54, hz + 10), (2, 16, sz - 1, D - 1), (W - 28, W - 1, D - 12, D - 1)])
    standing_sign(v, W // 2, G + 1, D - 2, 2, name)
    w.places[name] = (v.to_world(W // 2, D - 3)[0], G + 1, v.to_world(W // 2, D - 3)[1])

# ---------------------------------------------------------------- airport
RUNWAY_X = 486
TAXI_X = 448
TERM = (318, 372, -44, 108)          # terminal x0, x1, z0, z1
GATES_Z = [-18, 32, 82]

def plane(v, x, y, z, color, rng, name="plane", L=44):
    """A jet with its nose at local (x, z), body along +x, belly at y (cabin floor y + 1). You can walk inside:
    the door is on the left (-z) side near the nose; seats in pairs either side of an aisle."""
    body, stripe = WHITE_C, cc(color)
    R = 3.5
    def shape(i):
        if i < 6:
            r = 1.4 + (R - 1.4) * math.sqrt(i / 6)
            cy = 3.0
        elif i > L - 13:
            t = (i - (L - 13)) / 12
            r = R - 2.2 * t
            cy = 3.0 + 2.0 * t
        else:
            r, cy = R, 3.0
        return r, cy
    for i in range(L):
        r, cy = shape(i)
        cabin = 5 <= i <= L - 14
        for b in range(-4, 5):
            for c in range(0, 8):
                d2 = b * b + (c - cy) ** 2
                if d2 > r * r:
                    continue
                inner = d2 <= (r - 1) ** 2 and c >= 1
                if cabin and inner:
                    v.set(x + i, y + c, z + b, AIR if c >= 2 else cc(color) if b == 0 else carpet("gray") if False else BIRCH_PLANKS)
                    continue
                m = body
                if abs(c - cy) <= 0.6 and abs(b) >= 3 and 5 <= i <= L - 14 and i % 2 == 0:
                    m = sglass("light_blue")
                elif abs(c - (cy - 1.5)) <= 0.5 and abs(b) >= 2:
                    m = stripe
                elif i <= 2 and c >= cy:
                    m = sglass("black")
                v.set(x + i, y + c, z + b, m)
    # seats: pairs either side of the aisle, all facing the nose
    for i in range(9, L - 15, 2):
        for b in (-2, -1, 1, 2):
            v.set(x + i, y + 2, z + b, stairs("dark_oak_stairs")[0])
    v.set(x + 5, y + 2, z - 1, stairs("dark_oak_stairs")[0]); v.set(x + 5, y + 2, z + 1, stairs("dark_oak_stairs")[0])
    v.set(x + 4, y + 3, z, sglass("black")) if False else None
    # door (left side, by the front)
    fill(v, x + 7, x + 8, y + 2, y + 3, z - 3, z - 3, AIR)
    # wings (swept back), engines, tail fin and tailplanes
    for b in range(4, 21):
        sweep = (b - 4) // 2
        chord = max(3, 9 - (b - 4) // 3)
        for k in range(chord):
            for sgn in (-1, 1):
                v.set(x + 16 + sweep + k, y + 1, z + sgn * b, cc("light_gray"))
    for sgn in (-1, 1):
        fill(v, x + 15, x + 20, y - 1, y, z + sgn * 9, z + sgn * 10, cc("gray") if False else IRON_BLOCK)
        fill(v, x + 15, x + 15, y - 1, y, z + sgn * 9, z + sgn * 10, BLACK_C)
    for k in range(10):
        for i in range(L - 9 + k // 2, L):
            v.set(x + i, y + 6 + k, z, stripe if k > 1 else body)
    for b in range(1, 9):
        for i in range(L - 6 + b // 3, L):
            v.set(x + i, y + 5, z + b, body); v.set(x + i, y + 5, z - b, body)
    # landing gear down to the ground
    for (i, b) in ((5, 0), (21, -3), (21, 3)):
        for c in range(1, 8):
            if y - c > G:
                v.set(x + i, y - c, z + b, IRON_BARS)
        v.set(x + i, G + 1, z + b, BLACK_C)

def build_airport(w):
    rng = random.Random(w.seed + 41)
    ax0, ax1, az0, az1 = AIRPORT
    # ground: grass inside a fence
    for x in range(ax0, ax1):
        for z in range(az0, az1 + 1):
            if w.surf[x - X0, z - Z0] == 0:
                w.set(x, G, z, GRASS)
    for x in range(ax0, ax1):
        for z in (az0, az1):
            w.set(x, G + 1, z, IRON_BARS); w.set(x, G + 2, z, IRON_BARS)
    for z in range(az0, az1 + 1):
        if abs(z - CENTRAL_Z) > 12 and w.surf[ax0 - X0, z - Z0] == 0:
            w.set(ax0, G + 1, z, IRON_BARS); w.set(ax0, G + 2, z, IRON_BARS)
    # runway
    for z in range(az0 + 10, az1 - 9):
        for x in range(RUNWAY_X - 11, RUNWAY_X + 12):
            m = BLACK_C
            if abs(x - RUNWAY_X) == 11:
                m = WHITE_C
            elif x == RUNWAY_X and (z // 6) % 2 == 0:
                m = WHITE_C
            elif (z < az0 + 22 or z > az1 - 22) and (x - RUNWAY_X) % 3 == 0 and x != RUNWAY_X:
                m = WHITE_C
            w.set(x, G, z, m)
        if z % 8 == 0:
            w.set(RUNWAY_X - 12, G + 1, z, SEA_LANTERN if False else blk("end_rod", facing_direction=1))
            w.set(RUNWAY_X + 12, G + 1, z, blk("end_rod", facing_direction=1))
    # taxiway and links to the runway
    for z in range(az0 + 14, az1 - 13):
        for x in range(TAXI_X - 5, TAXI_X + 6):
            w.set(x, G, z, ASPHALT if x != TAXI_X else YELLOW_C)
    for zc in (az0 + 18, 32, az1 - 18):
        for z in range(zc - 5, zc + 6):
            for x in range(TAXI_X - 5, RUNWAY_X - 11):
                w.set(x, G, z, ASPHALT if z != zc else YELLOW_C)
    # apron in front of the terminal
    for x in range(TERM[1] + 1, TAXI_X - 5):
        for z in range(TERM[2] - 10, TERM[3] + 11):
            w.set(x, G, z, cc("light_gray"))
    # terminal: 2 floors of glass and white, gates on the east side
    tx0, tx1, tz0, tz1 = TERM
    v = View(w, tx0, tz0, "airport.", 0)
    W, D = tx1 - tx0 + 1, tz1 - tz0 + 1
    # local frame for tower(): we want the front (+z local) to face west, so use a turned view
    tv_, TW, TD = lot_view(w, (tx0, tx1, tz0, tz1), "W", "terminal.")
    info = tower(tv_, TW, TD, 2, "blue", [prog_terminal_ground, prog_terminal_gates], rng, crown="flat",
                 name="Metropolis Airport", pillar_step=6)
    # big curved roof feel: a light blue band on top
    yr = info["ys"][-1]
    # jet bridges from the upper floor to each plane, and the planes
    for i, gz in enumerate(GATES_Z):
        y = info["ys"][1]
        nose = tx1 + 9
        bx0, bx1 = tx1, nose + 9
        fill(w, bx0, bx1, y, y + 4, gz - 7, gz - 4, GLASS)
        fill(w, bx0, bx1, y, y, gz - 7, gz - 4, SMOOTH_STONE)
        fill(w, bx0, bx1, y + 1, y + 3, gz - 6, gz - 5, AIR)
        fill(w, bx0 + 1, bx1, y + 4, y + 4, gz - 7, gz - 4, cc("light_gray"))
        fill(w, bx1 + 1, bx1 + 1, y, y + 4, gz - 7, gz - 4, GLASS)
        for x in range(bx0 + 3, bx1, 4):
            fill(w, x, x, G + 1, y - 1, gz - 6, gz - 6, IRON_BARS)
        pv = View(w, 0, 0, "airport.", 0)
        plane(pv, nose, y - 1, gz, ["red", "blue", "lime"][i], rng)
        # the plane's door opens onto the bridge's side
        fill(w, nose + 7, nose + 8, y + 1, y + 2, gz - 4, gz - 3, AIR)
        fill(w, nose + 7, nose + 8, y, y, gz - 4, gz - 3, SMOOTH_STONE)
        w.places[f"gate {i + 1} plane"] = (nose + 12, y + 1, gz)
        wall_sign(w if False else View(w, 0, 0, "", 0), tx1 - 1, y + 4, gz - 3, 1, f"Gate {i + 1}")
    # control tower
    cx, cz = 345, -110
    for y in range(G + 1, G + 40):
        for a in range(-3, 4):
            for b in range(-3, 4):
                if max(abs(a), abs(b)) == 3:
                    w.set(cx + a, y, cz + b, SMOOTH_STONE if (y // 6) % 2 else cc("light_gray"))
        w.set(cx, y, cz, SCAFFOLD)
    fill(w, cx - 1, cx + 1, G + 1, G + 3, cz + 3, cz + 3, AIR)
    for a in range(-6, 7):
        for b in range(-6, 7):
            if max(abs(a), abs(b)) <= 6:
                w.set(cx + a, G + 40, cz + b, SMOOTH_STONE)
                w.set(cx + a, G + 46, cz + b, cc("light_gray"))
                if max(abs(a), abs(b)) == 6:
                    fill(w, cx + a, cx + a, G + 41, G + 45, cz + b, cz + b, sglass("light_blue"))
    w.set(cx, G + 40, cz, SCAFFOLD)
    for a in range(-5, 6, 2):
        w.set(cx + a, G + 41, cz - 5, BLACK_C); w.set(cx + a, G + 42, cz - 5, sglass("lime"))
    w.set(cx, G + 47, cz, IRON_BARS); w.set(cx, G + 48, cz, RED_C)
    w.places["control tower"] = (cx, G + 41, cz + 2)
    # hangar with a plane in it
    hx0, hx1, hz0, hz1 = 372, 412, -250, -186
    for x in range(hx0, hx1 + 1):
        for z in range(hz0, hz1 + 1):
            w.set(x, G, z, SMOOTH_STONE)
    hts = [int(4 + 16 * math.sin(math.pi * (x - hx0) / (hx1 - hx0))) for x in range(hx0, hx1 + 1)]
    for z in range(hz0, hz1 + 1):
        for k, x in enumerate(range(hx0, hx1 + 1)):
            hgt = hts[k]
            lo = min(hgt, hts[k - 1] if k else hgt, hts[k + 1] if k + 1 < len(hts) else hgt)
            if z in (hz0, hz1):
                fill(w, x, x, G + 1, G + hgt, z, z, IRON_BLOCK if x % 4 else cc("light_gray"))
            fill(w, x, x, G + lo + 1, G + hgt + 1, z, z, cc("light_gray") if z % 3 else IRON_BLOCK)
    for z in range(hz0, hz1 + 1):                 # open both ends (east and west), walls on the sides
        pass
    plane(View(w, 0, 0, "airport.", 0), hx0 - 2, G + 4, (hz0 + hz1) // 2, "orange", rng, L=40)
    # a fuel truck and a baggage cart
    truck(View(w, 0, 0, "", 0), TERM[1] + 12, G + 1, 50, "white", 2, "mail")
    # parking lots by Airport Road
    for (pz0, pz1) in ((-30, 22), (42, 100)):
        for x in range(ax0 + 6, tx0 - 4):
            for z in range(pz0, pz1):
                w.set(x, G, z, ASPHALT)
        for x in range(ax0 + 7, tx0 - 8, 4):
            for z0_ in range(pz0 + 1, pz1 - 6, 8):
                if rng.random() < 0.55:
                    car(View(w, 0, 0, "", 0), x, G + 1, z0_, rng.choice(CAR_COLORS), 2)
    w.places["airport"] = (tx0 - 2, G + 1, CENTRAL_Z)

def prog_terminal_ground(v, cells, keep, y, rng, info):
    """Check-in counters, seats, a cafe and a shop."""
    r = room_of(v, cells, keep, y, rng)
    xs = [x for x, z in cells]; zs = [z for x, z in cells]
    zc = max(zs) - 8
    for x in range(min(xs) + 3, max(xs) - 2):
        if abs(x - info["W"] // 2) > 3 and r.free((x, zc)):
            v.set(x, y, zc, cc("light_blue") if x % 4 else BLACK_C)
            if x % 4 == 0:
                v.set(x, y + 1, zc, sglass("black"))
            r.take([(x, zc)])
    # baggage belts
    for z in range(min(zs) + 3, min(zs) + 6):
        for x in range(min(xs) + 4, min(xs) + 20):
            if r.free((x, z)) and z == min(zs) + 4:
                v.set(x, y, z, BLACK_C); r.take([(x, z)])
    shop_inside(v, "Cafe", {c for c in cells if c[0] > max(xs) - 14 and c[1] < min(zs) + 14}, keep, y, rng, "airport")
    for _ in range(6):
        cs, inn = r.run(4, need_front=2)
        if cs:
            for (x, z) in cs:
                chair(v, x, y, z, inn, stairs("dark_oak_stairs"))
            r.take(cs)
    r.plants(8)
    people_in(v, {(x, zc - 1) for x in range(min(xs) + 3, max(xs) - 2)}, y, ["flight_attendant", "flight_attendant"],
              "check-in", gift="flight", say=["Where are you flying today?"])
    people_in(v, cells, y, ["tourist", "tourist", "casual", "kid", "office"], ("terminal", y), avoid=keep, mode="walk", leash=16)

def prog_terminal_gates(v, cells, keep, y, rng, info):
    """Rows of seats at the gates and a toy shop."""
    r = room_of(v, cells, keep, y, rng)
    xs = [x for x, z in cells]; zs = [z for x, z in cells]
    for z in range(min(zs) + 4, min(zs) + 14, 3):
        for x in range(min(xs) + 2, max(xs) - 1):
            if r.free((x, z)) and (x - min(xs)) % 12 not in (0, 1, 2):
                chair(v, x, y, z, 3, stairs("dark_oak_stairs") if False else BIRCH_STAIRS); r.take([(x, z)])
    shop_inside(v, "Toys", {c for c in cells if c[0] < min(xs) + 12 and c[1] > max(zs) - 12}, keep, y, rng, "airport")
    r.plants(8)
    people_in(v, cells, y, ["tourist", "kid", "casual", "pilot"], ("gates", y), avoid=keep, mode="walk", leash=14, gift="pilot")


# ---------------------------------------------------------------- people outdoors, in stations, planes and homes
def covered(w, x, y, z, h=24):
    return any(w.get(x, yy, z) != AIR for yy in range(y + 2, min(MAX_Y - 1, y + h)))

def area_people(w, x0, x1, z0, z1, y, roles, key, outdoors=None, **kw):
    """People on standable cells in a world rectangle (feet at y; outdoors True/False/None = either)."""
    r = _prng("area", key)
    cand = [(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)]
    r.shuffle(cand)
    used, k = set(), 0
    for (x, z) in cand:
        if k >= len(roles):
            break
        if (x, z) in used or not standable(w, x, y, z):
            continue
        if outdoors is not None and covered(w, x, y, z) == outdoors:
            continue
        if X0 <= x < X1 and Z0 <= z < Z1 and w.surf[x - X0, z - Z0] == 1:
            continue                                   # not in the road
        add_person(w, x, y, z, roles[k], **kw if k == 0 else {kk: vv for kk, vv in kw.items() if kk in ("mode", "leash")})
        used |= {(x + a, z + b) for a in range(-2, 3) for b in range(-2, 3)}
        k += 1

def outdoor_people(w):
    y = G + 1
    # downtown blocks: what's outside (and in a few one-room buildings) depends on the block
    for (i, j), spec in w.buildings.items():
        x0, x1, z0, z1 = cell_rect(i, j)
        kind = spec[0]
        key = ("block", i, j)
        out = dict(outdoors=True, mode="walk", leash=18)
        if kind == "townhall":
            area_people(w, x0, x1, z0, z1, y, pick_roles(key, CROWD, 6), key, outdoors=True, mode="walk", leash=14)
        elif kind == "fire":
            area_people(w, x0, x1, z0, z1, y, ["firefighter", "firefighter"], key, gift="firefighter",
                        say=["Want to see my fire truck?", "Fire trucks are red so everyone sees them!"])
        elif kind == "police":
            area_people(w, x0, x1, z0, z1, y, ["police"], key, gift="police", say=["I keep the city safe!"], **out)
        elif kind == "hospital":
            area_people(w, x0, x1, z0, z1, y, ["nurse"], key, outdoors=True, say=["The ambulance is ready to help!"])
        elif kind == "post":
            area_people(w, x0 - 10, x1 + 10, z0 - 10, z1 + 10, y, ["mail"], key, gift="mail", outdoors=True, mode="walk", leash=40)
        elif kind == "museum":
            area_people(w, x0, x1, z0, z1, y, ["guide", "tourist", "kid", "grandparent"], key, outdoors=False, gift="guide",
                        say=["That T. rex is my favourite!", "Look at the shiny gems!"])
        elif kind == "theater":
            area_people(w, x0, x1, z0, z1, y, ["shop_red"], key + ("t",), outdoors=False, gift="theater",
                        say=["Popcorn! Get your popcorn!"])
            area_people(w, x0, x1, z0, z1, y, ["casual", "kid", "kid"], key, outdoors=False)
        elif kind == "school":
            area_people(w, x0, x1, z0, z1, y, ["teacher", "kid", "kid", "kid", "kid"], key, outdoors=True, mode="walk", leash=12)
        elif kind == "arena":
            area_people(w, x0, x1, z0, z1, y, ["sports", "sports", "sports", "sports", "casual", "kid"], key, mode="walk", leash=10)
        elif kind == "park":
            area_people(w, x0, x1, z0, z1, y, pick_roles(key, CROWD + ["kid", "kid"], 6), key, mode="walk", leash=14)
        elif kind == "gas":
            area_people(w, x0, x1, z0, z1, y, ["mechanic"], key, say=["Fill her up!"])
        elif kind == "parking":
            area_people(w, x0, x1, z0, z1, y, ["casual"], key, outdoors=True, mode="walk", leash=12)
        else:
            area_people(w, x0, x1, z0, z1, y, pick_roles(key, CROWD, 2), key, **out)
    # police on the corners of the big crossing, people on the boulevards
    for k, (x, z) in enumerate(((MAIN_X - 12, CENTRAL_Z - 12), (MAIN_X + 12, CENTRAL_Z + 12))):
        area_people(w, x - 3, x + 3, z - 3, z + 3, y, ["police"], ("corner", k), gift="police", mode="walk", leash=20,
                    say=["Look both ways before you cross!"])
    r = _prng("sidewalks")
    for k in range(30):
        c = r.choice(GRID_LINES)
        t = r.randint(-CITY_EDGE + 8, CITY_EDGE - 8)
        hw = street_hw(c)
        x, z = (c + r.choice((-hw + 1, hw - 1)), t) if k % 2 else (t, c + r.choice((-hw + 1, hw - 1)))
        area_people(w, x - 1, x + 1, z - 1, z + 1, y, pick_roles(("walker", k), CROWD, 1), ("walker", k), mode="walk", leash=20)
    # the subway: a conductor and people waiting at every station
    for (lname, col, axis, c, fy, L, stations) in LINES:
        for (s0, sname) in stations:
            px_, py_, pz_ = w.places[f"{lname} {sname} platform"]
            terminal = sname in (stations[0][1], stations[-1][1])
            ax_, az_ = (2, 12) if axis == "z" else (12, 2)
            area_people(w, px_ - ax_, px_ + ax_, pz_ - az_, pz_ + az_, py_, ["conductor"], ("cond", lname, sname), gift="conductor",
                        say=["All aboard!", "Put a cart on the track and press the button!" if terminal else
                             "Sneak to get off the train!"])
            ox, oz = (px_ - 10, pz_) if axis == "z" else (px_, pz_ + 10)
            area_people(w, ox - ax_, ox + ax_, oz - az_, oz + az_, py_, pick_roles(("wait", lname, sname), CROWD, 2),
                        ("wait", lname, sname))
    # the airport: crew in each plane, people at the front, mechanics in the hangar, a controller in the tower
    for i in range(len(GATES_Z)):
        gx, gy, gz = w.places[f"gate {i + 1} plane"]
        area_people(w, gx - 8, gx - 6, gz - 1, gz + 1, gy, ["pilot"], ("pilot", i), gift="pilot",
                    say=["Welcome aboard!", "Ready for take-off!"])
        area_people(w, gx - 1, gx + 3, gz, gz, gy, ["flight_attendant"], ("fa", i), gift="flight")
    tx, ty, tz = w.places["control tower"]
    area_people(w, tx - 3, tx + 3, tz - 3, tz + 3, ty, ["office"], "controller", say=["I help the planes land safely!"])
    area_people(w, 378, 406, -244, -192, G + 1, ["mechanic", "mechanic"], "hangar", say=["I fix the planes!"])
    area_people(w, AIRPORT[0] + 4, TERM[0] - 2, CENTRAL_Z - 12, CENTRAL_Z + 12, G + 1, ["tourist", "tourist", "casual"],
                "airport front", outdoors=True, mode="walk", leash=12)
    # parks in the suburbs
    for idx, (roles, mode) in enumerate(((["sports"] * 6 + ["kid", "kid", "casual", "grandparent"], "walk"),
                                         (["lifeguard", "kid", "kid", "kid", "casual", "grandparent", "casual"], "walk"),
                                         (["sports"] * 4 + ["kid", "kid", "kid", "casual"], "walk"))):
        (cx, cz), (hx, hz), name = w.parks[idx]
        area_people(w, cx - hx, cx + hx, cz - hz, cz + hz, G + 1, roles, ("park", idx), outdoors=True, mode=mode, leash=14)
    # suburbs: people at home, in the front yard, kids in the back yard; and a few out walking
    for n, (rect, front) in enumerate(w.houses):
        v, W, D = lot_view(w, rect, front)
        r = _prng("home", rect)
        if r.random() < 0.4:
            people_rect(v, 1, W - 2, D - 4, D - 1, G + 1, [r.choice(["casual", "casual", "grandparent", "office"])], ("front", rect),
                        mode="walk", leash=6)
        if r.random() < 0.4:
            people_rect(v, 1, W - 2, 1, max(1, D - 18), G + 1, ["kid"], ("back", rect), mode="walk", leash=6)
        if r.random() < 0.35:
            cells = {(x, z) for x in range(W) for z in range(D)
                     if covered(w, *v.to_world(x, z)[:1], G + 1, v.to_world(x, z)[1]) if False} if False else None
            inside = [(x, z) for x in range(2, W - 2) for z in range(2, D - 2)
                      if covered(w, v.to_world(x, z)[0], G + 1, v.to_world(x, z)[1], 8)]
            people_in(v, set(inside), G + 1, [r.choice(["casual", "grandparent", "kid"])], ("in", rect), leash=8)
    r = _prng("suburb walkers")
    for k in range(18):
        ring = w.rings[k % 2]
        x, z = ring[r.randrange(len(ring))]
        x, z = int(round(x)), int(round(z))
        role = "mail" if k < 3 else r.choice(CROWD)
        area_people(w, x - 6, x + 6, z - 6, z + 6, G + 1, [role], ("sw", k), outdoors=True, mode="walk", leash=30,
                    gift="mail" if role == "mail" else None)

def settle_people(w):
    """Every person must be able to stand where they start; nudge anyone who can't, drop duplicates."""
    out, seen = [], set()
    for pdat in getattr(w, "people", []):
        x, y, z = pdat["p"]
        spot = None
        for d in range(0, 3):
            for dy in (0, 1, -1):
                for dx in range(-d, d + 1):
                    for dz in range(-d, d + 1):
                        if max(abs(dx), abs(dz)) != d or spot:
                            continue
                        if standable(w, x + dx, y + dy, z + dz) and (x + dx, y + dy, z + dz) not in seen:
                            spot = (x + dx, y + dy, z + dz)
        if spot:
            pdat["p"] = list(spot)
            seen.add(spot)
            out.append(pdat)
    for i, pdat in enumerate(out):
        pdat["id"] = f"p{i}"
    w.people = out

def people_data_js(w):
    rows = []
    for pdat in w.people:
        x, y, z = pdat["p"]
        rows.append({**pdat, "p": [x, y + Y_OFF, z]})
    return ("// Written by tools/make_metropolis_world.py. Do not edit by hand.\n"
            "// Where the people of Metropolis live (game coordinates): role, stay or walk, how far they wander.\n"
            "export const PEOPLE = " + json.dumps(rows, separators=(",", ":")) + ";\n")

# ---------------------------------------------------------------- the whole world
def generate(seed):
    w = World(seed)
    t0 = time.time()
    w.times = {}
    def lap(name):
        w.times[name] = round(time.time() - t0, 1)
    plan_city(w); lap("plan")
    build_ground(w); lap("ground")
    build_downtown(w); lap("downtown")
    build_airport(w); lap("airport")
    build_subway(w); lap("subway")
    build_parks(w); lap("parks")
    place_houses(w); lap("houses")
    street_lights(w); lap("lights")
    greenbelt(w); lap("greenbelt")
    outdoor_people(w); settle_people(w); lap("people")
    w.build_seconds = time.time() - t0
    return w

# ---------------------------------------------------------------- writing the world
BLOCK_ENTITY_KIND = {"Chest": "chest", "Bed": "bed", "Sign": "sign"}

def clean_block_entities(w):
    """Drop block entities whose block was later built over (and duplicates)."""
    keep, seen = [], set()
    for (x, y, z, data) in reversed(w.block_entities):
        if (x, y, z) in seen:
            continue
        name = pw.PALETTE[int(w.get(x, y, z))][0]
        idtag = lambda t: b"\x08\x02\x00id" + struct.pack("<H", len(t)) + t
        ok = (idtag(b"Chest") in data and name == "minecraft:chest") or (idtag(b"Bed") in data and name == "minecraft:bed") \
            or (idtag(b"Sign") in data and name.endswith("_sign"))
        if ok:
            keep.append((x, y, z, data))
            seen.add((x, y, z))
    w.block_entities = keep[::-1]
    w.chests = {k: p for k, p in w.chests.items() if pw.PALETTE[int(w.get(*p))][0] == "minecraft:chest"}

def level_dat(w):
    saved = pw.WORLD_NAME
    pw.WORLD_NAME = WORLD_NAME
    try:
        raw = bw.level_dat(w)        # Survival, Peaceful, keep inventory, no fall damage, no fire spread, coordinates
    finally:
        pw.WORLD_NAME = saved
    return raw

def chunk_records(w, cx, cz, palette_nbt):
    i0, k0 = cx * 16 - X0, cz * 16 - Z0
    col = w.b[i0:i0 + 16, :, k0:k0 + 16]
    base = struct.pack("<ii", cx, cz)
    yield base + bytes([0x2C]), bytes([pw.CHUNK_VERSION])
    for sy in range(H // 16):
        sub = col[:, sy * 16:(sy + 1) * 16, :]
        if not sub.any():
            continue
        xzy = sub.transpose(0, 2, 1).reshape(-1)
        y_index = sy + (MIN_Y + Y_OFF) // 16
        yield base + bytes([0x2F, y_index & 0xFF]), bytes([9, 1, y_index & 0xFF]) + fw.encode_storage(xzy, palette_nbt)
    nz = col != AIR
    top = np.where(nz.any(axis=1), H - np.argmax(nz[:, ::-1, :], axis=1), 0)
    hm = top.T.reshape(-1).astype("<i2")
    zn = int(w.zone[i0 + 8, k0 + 8])
    biome = 4 if zn == ZONE_PARK else 1
    biomes = b"".join(bytes([1]) + struct.pack("<i", biome) for _ in range(H // 16 + 1))
    yield base + bytes([0x2B]), hm.tobytes() + biomes
    yield base + bytes([0x36]), struct.pack("<i", 2)
    bes = [nb for (x, y, z, nb) in w.block_entities if x >> 4 == cx and z >> 4 == cz]
    if bes:
        yield base + bytes([0x31]), b"".join(bes)

PACKS = [("MetroPeople_BP", "behavior"), ("MetroPeople_RP", "resource")]
PEOPLE_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "addons", "MetroPeople_BP", "scripts", "people_data.js")

def write_world(w, out_dir, preview):
    import plyvel
    clean_block_entities(w)
    tmp = tempfile.mkdtemp()
    db = plyvel.DB(os.path.join(tmp, "db"), create_if_missing=True, compression=None)
    used = set(int(i) for i in np.unique(w.b))
    palette_nbt = {i: nbt({"name": STR(n), "states": C({k: fw._auto(v) for k, v in s.items()}),
                           "version": I(pw.BLOCK_VERSION)}) for i, (n, s) in enumerate(pw.PALETTE) if i in used}
    n_chunks = 0
    with db.write_batch() as wb:
        for cx in range(X0 // 16, X1 // 16):
            for cz in range(Z0 // 16, Z1 // 16):
                for key, val in chunk_records(w, cx, cz, palette_nbt):
                    wb.put(key, val)
                n_chunks += 1
    db.compact_range()
    db.close()
    with open(os.path.join(tmp, "level.dat"), "wb") as f:
        f.write(level_dat(w))
    with open(os.path.join(tmp, "levelname.txt"), "w") as f:
        f.write(WORLD_NAME)
    addons = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "addons")
    for kind in ("behavior", "resource"):
        entries = []
        for pack, k in PACKS:
            if k != kind:
                continue
            src = os.path.join(addons, pack)
            shutil.copytree(src, os.path.join(tmp, kind + "_packs", pack))
            m = json.load(open(os.path.join(src, "manifest.json")))["header"]
            entries.append({"pack_id": m["uuid"], "version": m["version"]})
        with open(os.path.join(tmp, "world_%s_packs.json" % kind), "w") as f:
            json.dump(entries, f, indent=2)
    from PIL import Image
    im = Image.open(preview).convert("RGB")
    im.thumbnail((800, 450))
    im.save(os.path.join(tmp, "world_icon.jpeg"), quality=88)
    out = os.path.join(out_dir, "Metropolis.mcworld")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(tmp):
            for fn in files:
                p = os.path.join(root, fn)
                z.write(p, os.path.relpath(p, tmp))
    shutil.rmtree(tmp)
    return out, n_chunks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261213)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dist"))
    ap.add_argument("--no-world", action="store_true", help="previews only")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    w = generate(a.seed)
    print(f"built in {w.build_seconds:.0f}s {w.times}; {len(w.houses)} houses, {len(w.towers)} buildings, "
          f"{len(w.stations)} subway stations")
    pw.render(w, os.path.join(a.out, "metropolis_preview.png"), sc=1)
    down = os.path.join(a.out, "metropolis_preview_downtown.png")
    pw.render(w, down, region=(-240, 240, -240, 240), sc=2)
    pw.render(w, os.path.join(a.out, "metropolis_preview_airport.png"), region=(284, 512, -120, 160), sc=3)
    pw.render(w, os.path.join(a.out, "metropolis_preview_suburb.png"), region=(-330, -130, 300, 470), sc=3)
    print(f"{len(w.people)} people")
    with open(PEOPLE_DATA, "w") as f:
        f.write(people_data_js(w))
    if not a.no_world:
        out, n = write_world(w, a.out, down)
        print(f"Wrote {out} ({os.path.getsize(out) // 1024} KB), {n} chunks")

if __name__ == "__main__":
    main()
