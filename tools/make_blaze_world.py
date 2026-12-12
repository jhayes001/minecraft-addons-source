"""Builds "Blaze & Ruby's World", a ready-to-play Bedrock world (.mcworld) in the style of a Minecraft YouTuber's
adventure map: a big town in the middle with eight themed lands around it, joined by roads.

  Blaze Town (middle)   the plaza and flame fountain, Blaze's fire house, Ruby's sparkle house, the Noob, Pro,
                        Hacker and God houses, the Lucky Block field, the Toy Store, a troll trap and a playground
  Lava Land (north)     the Lava Castle with its lava moat and lavafalls, a volcano with a secret base inside,
                        and a lava parkour course (the Blaze World add-on gives fire resistance here)
  Millionaire Mansion   (north-east) a huge white mansion with a pool, garage, cinema, gold vault and a
                        secret bunker under the pool house
  Ice Land (east)       the igloo with a secret basement, an ice parkour tower, a snow fort and ice spikes
  Ocean (south-east)    a big lake with a glass underwater base reached through a tunnel, and a treasure island
  Puzzle Park (south)   the Escape Room (three puzzle rooms), a rainbow parkour course and a hedge maze
  Desert (south-west)   the pyramid (find four gold buttons to open the tomb) and an oasis
  Jungle (west)         a treehouse village joined by rope bridges, and a temple (find three levers)
  Sky Land (north-west) a sky tower with a spiral stair up to floating islands with a sky house

Lucky blocks, the puzzle gates and the toys come from the Blaze World and Toy Box add-ons, which are put inside
the world. The puzzle positions are written into BlazeWorld_BP/scripts/world_data.js.

Play notes (level.dat): Survival, Peaceful, no fall damage, keep inventory, no fire spread, coordinates shown.

Reuses the world writer and block helpers from make_princess_world.py (World, View, blk, render).
Usage: python3 tools/make_blaze_world.py [--seed N] [--out dist]
"""
import argparse, json, math, os, random, shutil, struct, sys, tempfile, time, zipfile
import numpy as np
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_princess_world as pw
import make_floating_world as fw
from make_floating_world import B, S, I, STR, C, nbt, encode_storage, fbm2

WORLD_NAME = "Blaze and Ruby's World"
# Built area (the generator's frame; grass at y GROUND = -61, which is y 35 in the game)
pw.X0, pw.X1, pw.Z0, pw.Z1 = -384, 384, -384, 384
pw.SX, pw.SZ = pw.X1 - pw.X0, pw.Z1 - pw.Z0
X0, X1, Z0, Z1, SX, SZ = pw.X0, pw.X1, pw.Z0, pw.Z1, pw.SX, pw.SZ
G = pw.GROUND
Y_OFF, MIN_Y, H = pw.Y_OFF, pw.MIN_Y, pw.H
blk, World, View, AIR = pw.blk, pw.World, pw.View, pw.AIR

# Land centres
HUB = (0, 0)
ROAD_ANGLE = {"lava": -90, "mansion": -45, "ice": 0, "ocean": 45, "puzzle": 90, "desert": 135, "jungle": 180, "sky": -135}
ZONES = {   # name: (centre, rotation so the land's front faces the town, biome id)
    "lava": ((0, -262), 0, 37),
    "mansion": ((205, -205), 0, 1),
    "ice": ((268, 0), 1, 12),
    "ocean": ((200, 205), 2, 0),
    "puzzle": ((0, 262), 2, 1),
    "desert": ((-205, 200), 2, 2),
    "jungle": ((-268, 0), 3, 21),
    "sky": ((-205, -205), 0, 4),
}
ZONE_NAMES = list(ZONES)
HUB_R = 118          # Blaze Town's radius

# ---------------------------------------------------------------- blocks
P = pw
GRASS, DIRT, STONE, SAND = P.GRASS, P.DIRT, P.STONE, blk("sand")
SANDSTONE = blk("sandstone")
CUT_SANDSTONE = blk("cut_sandstone")
CHISELED_SANDSTONE = blk("chiseled_sandstone")
SMOOTH_SANDSTONE = blk("smooth_sandstone")
SANDSTONE_STAIRS = [blk("sandstone_stairs", upside_down_bit=False, weirdo_direction=d) for d in range(4)]
LAVA = blk("lava", liquid_depth=0)
WATER = P.WATER
MAGMA, NETHERRACK = blk("magma"), blk("netherrack")
BASALT = blk("basalt", pillar_axis="y")
POLISHED_BASALT = blk("polished_basalt", pillar_axis="y")
BLACKSTONE, PB_BRICKS, POLISHED_BLACKSTONE = P.BLACKSTONE, P.PB_BRICKS, P.POLISHED_BLACKSTONE
GILDED = blk("gilded_blackstone")
NETHER_BRICK, RED_NETHER = blk("nether_brick"), blk("red_nether_brick")
OBSIDIAN, CRYING = P.OBSIDIAN, P.CRYING
SHROOMLIGHT, GLOWSTONE, SEA_LANTERN = P.SHROOMLIGHT, P.GLOWSTONE, P.SEA_LANTERN
OCHRE, VERDANT, PEARL = P.OCHRE_FROG, P.VERDANT_FROG, P.PEARL_FROG
LANTERN, HANG_LANTERN = P.LANTERN, P.HANGING_LANTERN
SOUL_LANTERN = P.SOUL_LANTERN
GLASS = blk("glass")
PANE = blk("glass_pane")
def cc(c): return blk(c + "_concrete")
def wool(c): return blk(c + "_wool")
def carpet(c): return blk(c + "_carpet")
def sglass(c): return blk(c + "_stained_glass")
def terra(c): return blk(c + "_terracotta")
COLORS = ["white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan",
          "purple", "blue", "brown", "green", "red", "black"]
BED_COLOR = {c: i for i, c in enumerate(COLORS)}
RAINBOW6 = ["red", "orange", "yellow", "lime", "light_blue", "purple"]
QUARTZ, SMOOTH_QUARTZ, QPILLAR, CHISELED_Q = P.QUARTZ, P.SMOOTH_QUARTZ, P.QUARTZ_PILLAR, P.CHISELED_QUARTZ
GOLD, DIAMOND, EMERALD = P.GOLD, blk("diamond_block"), P.EMERALD_BLOCK
IRON_BLOCK, IRON_BARS = P.IRON_BLOCK, P.IRON_BARS
AMETHYST = P.AMETHYST
STONE_BRICKS, MOSSY_BRICKS, CRACKED_BRICKS = P.STONE_BRICKS, P.MOSSY_BRICKS, P.CRACKED_BRICKS
COBBLE, MOSSY_COBBLE, ANDESITE = P.COBBLESTONE, P.MOSSY_COBBLE, P.ANDESITE
POL_ANDESITE = blk("polished_andesite")
SMOOTH_STONE = blk("smooth_stone")
OAK_LOG, OAK_LEAVES, OAK_PLANKS, OAK_FENCE = P.OAK_LOG, P.OAK_LEAVES, P.OAK_PLANKS, P.OAK_FENCE
SPRUCE_LOG, SPRUCE_PLANKS, SPRUCE_LEAVES, SPRUCE_FENCE = P.SPRUCE_LOG, P.SPRUCE_PLANKS, P.SPRUCE_LEAVES, P.SPRUCE_FENCE
DARK_OAK_PLANKS, DARK_OAK_LOG = P.DARK_OAK_PLANKS, P.DARK_OAK_LOG
CHERRY_PLANKS, CHERRY_LOG, CHERRY_LEAVES = P.CHERRY_PLANKS, P.CHERRY_LOG, P.CHERRY_LEAVES
BIRCH_PLANKS, BIRCH_FENCE = P.BIRCH_PLANKS, P.BIRCH_FENCE
BIRCH_LOG = blk("birch_log", pillar_axis="y")
BIRCH_LEAVES = blk("birch_leaves", persistent_bit=True, update_bit=False)
JUNGLE_LOG = blk("jungle_log", pillar_axis="y")
JUNGLE_LOG_X, JUNGLE_LOG_Z = blk("jungle_log", pillar_axis="x"), blk("jungle_log", pillar_axis="z")
JUNGLE_LEAVES = blk("jungle_leaves", persistent_bit=True, update_bit=False)
JUNGLE_PLANKS, JUNGLE_FENCE = blk("jungle_planks"), blk("jungle_fence")
BAMBOO = blk("bamboo", age_bit=False, bamboo_leaf_size="large_leaves", bamboo_stalk_thickness="thick")
BAMBOO_STEM = blk("bamboo", age_bit=False, bamboo_leaf_size="no_leaves", bamboo_stalk_thickness="thick")
VINES = {d: blk("vine", vine_direction_bits=b) for d, b in (("s", 1), ("w", 2), ("n", 4), ("e", 8))}
PODZOL, COARSE, MOSS = P.PODZOL, P.COARSE_DIRT, P.MOSS
MELON = blk("melon_block")
SNOW, SNOW_LAYER, PACKED_ICE = P.SNOW, P.SNOW_LAYER, P.PACKED_ICE
BLUE_ICE, ICE = blk("blue_ice"), blk("ice")
PRISMARINE = blk("prismarine")
PRISMARINE_BRICKS = blk("prismarine_bricks")
DARK_PRISMARINE = blk("dark_prismarine")
KELP = blk("kelp", kelp_age=10)
SEAGRASS = blk("seagrass", sea_grass_type="default")
SEA_PICKLE = blk("sea_pickle", cluster_count=3, dead_bit=False)
SLIME, HONEY = blk("slime"), blk("honey_block")
HAY = P.HAY
BOOKSHELF, CRAFTING, FURNACE = P.BOOKSHELF, P.CRAFTING, blk("furnace", **{"minecraft:cardinal_direction": "south"})
BARREL = blk("barrel", facing_direction=1, open_bit=False)
CAULDRON = P.CAULDRON
JUKEBOX, NOTE = blk("jukebox"), blk("noteblock")
BEACON = blk("beacon")
TNT = blk("tnt", explode_bit=False)
REDSTONE_BLOCK = blk("redstone_block")
TARGET = P.TARGET
CAKE = P.CAKE
END_ROD = P.END_ROD_UP
CACTUS, DEADBUSH = P.CACTUS, P.DEADBUSH
SHORT_GRASS = P.SHORT_GRASS
FLOWERS = P.FLOWERS
POPPY, DANDELION = P.POPPY, P.DANDELION
WEB = P.WEB
CHAIN = P.CHAIN
FLOWER_POT = blk("flower_pot", update_bit=False)
LADDERS = P.LADDERS        # facing_direction 2..5; the ladder faces that way (stuck to the block behind it)
# weirdo_direction: the way you walk to go up the stairs. 0 east(+x) 1 west(-x) 2 south(+z) 3 north(-z)
def stairs(name):
    return [blk(name, upside_down_bit=False, weirdo_direction=d) for d in range(4)]
def stairs_ud(name):
    return [blk(name, upside_down_bit=True, weirdo_direction=d) for d in range(4)]
OAK_STAIRS, SPRUCE_STAIRS, QSTAIRS = stairs("oak_stairs"), stairs("spruce_stairs"), P.QSTAIRS
STONE_STAIRS = stairs("stone_brick_stairs")
BLACK_STAIRS = stairs("polished_blackstone_brick_stairs")
JUNGLE_STAIRS = stairs("jungle_stairs")
DARK_OAK_STAIRS = stairs("dark_oak_stairs")
NETHER_STAIRS = stairs("nether_brick_stairs")
TRAPDOOR = {(d, open_): blk("trapdoor", direction=d, open_bit=open_, upside_down_bit=False) for d in range(4) for open_ in (False, True)}
def button(face, name="stone_button"):          # face: facing_direction 1 up, 2 north, 3 south, 4 west, 5 east
    return blk(name, button_pressed_bit=False, facing_direction=face)
def lever(direction):          # east/west/south/north (on a wall, pointing that way), up_north_south (on the floor)
    return blk("lever", lever_direction=direction, open_bit=False)
PLATE = blk("light_weighted_pressure_plate", redstone_signal=0)
LUCKY = blk("blaze:lucky_block")
FIRE_GATE = blk("blaze:fire_gate")
TRAMPOLINE = blk("toy:trampoline")
FIRE_SCULPT = [cc("red"), cc("orange"), cc("yellow")]

PASSABLE_EXTRA = set()

# ---------------------------------------------------------------- items for chests
item = pw.item
def named(n): return pw.named(n)
def chest_items(spec):
    """[(name, count), ...] -> chest slots."""
    return [item(i, n, c) for i, (n, c) in enumerate(spec)]
TOYS = ["toy:squishy_cat", "toy:squishy_strawberry", "toy:squishy_donut", "toy:pop_it", "toy:fidget_spinner",
        "toy:slime_putty", "toy:hula_hoop", "toy:jump_rope", "toy:bubble_wand", "toy:yoyo", "toy:bouncy_ball",
        "toy:rc_remote", "toy:skateboard", "toy:balloon", "toy:kite", "toy:foam_blaster", "toy:confetti_popper",
        "toy:cube_puzzle", "toy:plush_teddy", "toy:plush_bunny", "toy:plush_puppy", "toy:plush_unicorn",
        "toy:plush_dino", "toy:trampoline", "toy:toy_box"]

# ---------------------------------------------------------------- small helpers
def fill(v, x0, x1, y0, y1, z0, z1, m):
    v.fill(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), m)

def shell(v, x0, x1, y0, y1, z0, z1, wall, floor=None, ceil=None):
    """A hollow box: walls from y0 to y1, floor at y0, ceiling at y1."""
    fill(v, x0, x1, y0, y1, z0, z1, wall)
    fill(v, x0 + 1, x1 - 1, y0 + 1, y1 - 1, z0 + 1, z1 - 1, AIR)
    if floor is not None:
        fill(v, x0 + 1, x1 - 1, y0, y0, z0 + 1, z1 - 1, floor)
    if ceil is not None:
        fill(v, x0, x1, y1, y1, z0, z1, ceil)

def windows(v, x0, x1, z0, z1, y0, y1, glass, step=3, skip=()):
    """Glass in the walls of a box every `step` blocks (not at corners), rows y0..y1."""
    for x in range(x0 + 2, x1 - 1, step):
        for z in (z0, z1):
            if (x, z) not in skip:
                fill(v, x, x, y0, y1, z, z, glass)
    for z in range(z0 + 2, z1 - 1, step):
        for x in (x0, x1):
            if (x, z) not in skip:
                fill(v, x, x, y0, y1, z, z, glass)

def stepped_roof(v, x0, x1, z0, z1, y, mat, trim=None, solid=False):
    """A stepped pyramid roof starting at y, one block bigger than the walls all round."""
    k = 0
    x0, x1, z0, z1 = x0 - 1, x1 + 1, z0 - 1, z1 + 1
    while x0 + k <= x1 - k and z0 + k <= z1 - k:
        if solid:
            fill(v, x0 + k, x1 - k, y + k, y + k, z0 + k, z1 - k, mat)
        else:
            fill(v, x0 + k, x1 - k, y + k, y + k, z0 + k, z1 - k, mat)
            if x1 - k - (x0 + k) >= 2 and z1 - k - (z0 + k) >= 2:
                fill(v, x0 + k + 1, x1 - k - 1, y + k, y + k, z0 + k + 1, z1 - k - 1, AIR)
        if trim is not None and k == 0:
            for x in range(x0, x1 + 1):
                v.set(x, y, z0, trim); v.set(x, y, z1, trim)
            for z in range(z0, z1 + 1):
                v.set(x0, y, z, trim); v.set(x1, y, z, trim)
        k += 1
    return y + k

def gable_roof(v, x0, x1, z0, z1, y, stair, fill_mat, ridge=None):
    """A gable roof with its ridge running along x. stair: [4 stair blocks]; fill_mat closes the ends."""
    k = 0
    zs, zn = z1 + 1, z0 - 1
    while zn + k <= zs - k:
        a, b = zn + k, zs - k
        for x in range(x0 - 1, x1 + 2):
            if a == b:
                v.set(x, y + k, a, ridge or fill_mat)
            else:
                v.set(x, y + k, a, stair[2])        # north slope: walk south to go up
                v.set(x, y + k, b, stair[3])        # south slope: walk north to go up
        if b - a >= 2:
            for x in (x0, x1):
                fill(v, x, x, y + k, y + k, a + 1, b - 1, fill_mat)
        k += 1
    return y + k

def lamp(v, x, y, z, h=3, post=None, light=None):
    for k in range(h):
        v.set(x, y + k, z, post if post is not None else OAK_FENCE)
    v.set(x, y + h, z, light if light is not None else LANTERN)

def chest(v, name, x, y, z, spec, facing="south"):
    v.chest(name, x, y, z, chest_items(spec), facing)

def table(v, x, y, z, top=None):
    v.set(x, y, z, OAK_FENCE)
    v.set(x, y + 1, z, top if top is not None else carpet("white"))

def sofa(v, x0, x1, y, z, color, facing_dir):
    """A row of stair 'seats' (facing_dir: weirdo direction of the backrest side) with wool arms."""
    st = stairs("oak_stairs")[facing_dir]
    for x in range(x0, x1 + 1):
        v.set(x, y, z, st)
    v.set(x0 - 1, y, z, wool(color)); v.set(x1 + 1, y, z, wool(color))

def tv(v, x0, x1, y0, z, screen="light_blue"):
    """A wall TV: black frame with a glowing screen (on the z plane)."""
    fill(v, x0, x1, y0, y0 + 2, z, z, cc("black"))
    fill(v, x0 + 1, x1 - 1, y0 + 1, y0 + 1, z, z, sglass(screen))

def gaming_desk(v, x, y, z, along_x=True, screen="cyan"):
    """A gaming setup: black desk, two screens, rainbow keyboard lights, a chair (desk faces -z)."""
    for a in range(3):
        px, pz = (x + a, z) if along_x else (x, z + a)
        v.set(px, y, pz, cc("black"))
        v.set(px, y + 1, pz, sglass(screen) if a != 1 else sglass("magenta"))
        v.set(px, y + 2, pz, cc("black"))
    v.set(x + 1 if along_x else x + 1, y, z + 1 if along_x else z + 1, BLACK_STAIRS[3] if along_x else BLACK_STAIRS[0])

def rug(v, x0, x1, y, z0, z1, colors):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            v.set(x, y, z, carpet(colors[(x + z) % len(colors)]))

def ladder(v, x, y0, y1, z, face):
    for y in range(y0, y1 + 1):
        v.set(x, y, z, LADDERS[face])

def sphere(v, cx, cy, cz, r, mat, hollow=False, only_air=False):
    ri = int(math.ceil(r))
    for a in range(-ri, ri + 1):
        for b in range(-ri, ri + 1):
            for c in range(-ri, ri + 1):
                d = a * a + b * b + c * c
                if d <= r * r and (not hollow or d >= (r - 1.2) ** 2):
                    v.set(cx + a, cy + b, cz + c, mat, only_air)

def disk(v, cx, y, cz, r, mat):
    ri = int(math.ceil(r))
    for a in range(-ri, ri + 1):
        for c in range(-ri, ri + 1):
            if a * a + c * c <= r * r + 0.3:
                v.set(cx + a, y, cz + c, mat)

def flame_statue(v, x, z, y, h=9):
    """A big fire sculpture made of red, orange and yellow concrete with a glowing core."""
    for k in range(h):
        rr = 2.6 * (1 - k / h) ** 0.7 + 0.4
        wob = math.sin(k * 1.3) * 0.7
        for a in range(-3, 4):
            for c in range(-3, 4):
                if (a - wob) ** 2 + c * c <= rr * rr:
                    v.set(x + a, y + k, z + c, FIRE_SCULPT[min(2, k * 3 // h)])
    for k in range(1, h // 2):
        v.set(x, y + k, z, SHROOMLIGHT)

def pixel_art(v, x0, y0, z, rows, palette, axis="x", flip=False):
    """Draw a picture on a wall. rows: list of strings top to bottom; palette: char -> block (space = skip)."""
    hgt = len(rows)
    for r_, row in enumerate(rows):
        for c_, ch in enumerate(row):
            if ch == " " or ch not in palette:
                continue
            col = -c_ if flip else c_
            if axis == "x":
                v.set(x0 + col, y0 + hgt - 1 - r_, z, palette[ch])
            else:
                v.set(z, y0 + hgt - 1 - r_, x0 + col, palette[ch])

def clear_box(v, x0, x1, z0, z1, y0=None, y1=None, ground=None):
    """Level a site: air above, ground block at G, solid below."""
    y0 = G + 1 if y0 is None else y0
    y1 = G + 60 if y1 is None else y1
    fill(v, x0, x1, y0, y1, z0, z1, AIR)
    if ground is not None:
        fill(v, x0, x1, G, G, z0, z1, ground)
        fill(v, x0, x1, G - 4, G - 1, z0, z1, DIRT if ground in (GRASS,) else STONE)
    v.protect(min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1))

# ---------------------------------------------------------------- the land
def zone_center(name):
    return ZONES[name][0]

def zone_view(w, name, prefix=None):
    (cx, cz), rot, _ = ZONES[name]
    return View(w, cx, cz, (prefix if prefix is not None else name + "."), rot)

def gate_point(name, dist):
    """World point `dist` blocks in front of a land's centre (towards the town)."""
    (cx, cz), rot, _ = ZONES[name]
    x, z = 0, dist
    for _ in range(rot):
        x, z = -z, x
    return cx + x, cz + z

LAKE_R = 92

def plan_land(w):
    """Which land each column belongs to, the ground height, the lake and where the roads go."""
    xs, zs = np.arange(X0, X1), np.arange(Z0, Z1)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    seed = w.seed
    jitter = fbm2(X, Z, 60, seed + 7) * 34
    d_hub = np.hypot(X, Z)
    zone = np.full(X.shape, -1, np.int8)
    best = np.full(X.shape, 1e9)
    for i, name in enumerate(ZONE_NAMES):
        cx, cz = zone_center(name)
        d = np.hypot(X - cx, Z - cz) + fbm2(X, Z, 45, seed + 31 * i) * 30
        m = d < best
        best[m], zone[m] = d[m], i
    zone[d_hub + jitter * 0.4 < HUB_R] = -1
    w.zone = zone
    # roads: from the plaza to each land's front gate
    roads = {}
    for name in ZONE_NAMES:
        gx, gz = gate_point(name, ZONE_GATE[name])
        ang = math.radians(ROAD_ANGLE[name])
        pts = [(math.cos(ang) * 22, math.sin(ang) * 22)]
        if name in ("mansion", "ocean", "desert", "sky"):      # straight out of town, then on to the gate
            pts.append((math.cos(ang) * 112, math.sin(ang) * 112))
        roads[name] = pts + [(gx, gz)]
    w.roads = roads
    road_mask = np.zeros((SX, SZ), bool)
    for name, pts in roads.items():
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            n = int(math.hypot(bx - ax, bz - az)) + 1
            for t in np.linspace(0, 1, n * 2):
                px, pz = int(round(ax + (bx - ax) * t)) - X0, int(round(az + (bz - az) * t)) - Z0
                road_mask[max(0, px - 3):px + 4, max(0, pz - 3):pz + 4] = True
    w.road_mask = road_mask
    road_d = ndimage.distance_transform_edt(~road_mask)
    # flat places: the town, every land's building area, along the roads
    flat = np.clip((HUB_R + 25 - d_hub) / 25, 0, 1)
    for name in ZONE_NAMES:
        cx, cz = zone_center(name)
        r = ZONE_FLAT[name]
        flat = np.maximum(flat, np.clip((r + 25 - np.hypot(X - cx, Z - cz)) / 25, 0, 1))
    flat = np.maximum(flat, np.clip((16 - road_d) / 10, 0, 1))
    n = fbm2(X, Z, 38, seed + 3)
    amp = np.full(X.shape, 7.0)
    amp[zone == ZONE_NAMES.index("desert")] = 9.0
    amp[zone == ZONE_NAMES.index("ice")] = 8.0
    hills = np.maximum(n, -0.3) * amp * (1 - flat) ** 1.5
    height = (G + np.round(hills)).astype(np.int32)
    # the lake
    ox, oz = zone_center("ocean")
    dl = np.hypot(X - ox, Z - oz) / (LAKE_R * (1 + 0.12 * fbm2(X, Z, 30, seed + 11)))
    lake = (dl < 1) & ~(road_d < 5)
    depth = np.where(lake, np.round(2 + 14 * (1 - dl ** 1.7)), 0).astype(np.int32)
    w.lake, w.lake_depth = lake, depth
    height = np.where(lake, G - depth, height)
    w.height = height
    w.flat = flat

ZONE_GATE = {"lava": 92, "mansion": 66, "ice": 72, "ocean": 112, "puzzle": 80, "desert": 70, "jungle": 76, "sky": 66}
ZONE_FLAT = {"lava": 96, "mansion": 70, "ice": 76, "ocean": 40, "puzzle": 84, "desert": 66, "jungle": 80, "sky": 70}

def build_ground(w):
    """Fill every column: bedrock, stone, then each land's own ground on top."""
    rng = np.random.default_rng(w.seed)
    ys = np.arange(MIN_Y, pw.MAX_Y)
    Zi = w.zone
    lava_i, ice_i, desert_i, jungle_i = (ZONE_NAMES.index(n) for n in ("lava", "ice", "desert", "jungle"))
    for i0 in range(0, SX, 64):
        sl = slice(i0, i0 + 64)
        top = w.height[sl]                         # (nx, SZ)
        zn = Zi[sl]
        lake = w.lake[sl]
        Y = ys[None, :, None]
        T = top[:, None, :]
        blocks = np.where(Y <= T, STONE, AIR).astype(np.uint16)
        under = (Y > T - 4) & (Y < T)
        topb = Y == T
        # defaults: grass on dirt
        ground_top = np.full(top.shape, GRASS, np.uint16)
        ground_under = np.full(top.shape, DIRT, np.uint16)
        r = rng.random(top.shape)
        m = zn == lava_i
        ground_top[m] = np.select([r < 0.45, r < 0.65, r < 0.85], [BLACKSTONE, BASALT, NETHERRACK], MAGMA)[m]
        ground_under[m] = BLACKSTONE
        m = zn == ice_i
        ground_top[m] = SNOW
        m = zn == desert_i
        ground_top[m], ground_under[m] = SAND, SANDSTONE
        m = zn == jungle_i
        ground_top[m] = np.where(r < 0.25, PODZOL, GRASS)[m]
        # beach round the lake
        ox, oz = zone_center("ocean")
        xs, zs = np.arange(X0 + i0, X0 + i0 + top.shape[0]), np.arange(Z0, Z1)
        XX, ZZ = np.meshgrid(xs, zs, indexing="ij")
        beach = np.hypot(XX - ox, ZZ - oz) < LAKE_R * 1.18
        ground_top[beach] = SAND
        ground_under[beach] = SAND
        ground_top[lake] = np.where(r < 0.2, P.GRAVEL, SAND)[lake]
        blocks = np.where(topb, ground_top[:, None, :], blocks)
        blocks = np.where(under, ground_under[:, None, :], blocks)
        blocks[:, 0, :] = P.BEDROCK
        # lake water up to G
        water = lake[:, None, :] & (Y > T) & (Y <= G)
        blocks[water] = WATER
        w.b[sl] = blocks
    # little lava pools in Lava Land (away from roads and buildings)
    rngp = random.Random(w.seed + 5)
    cx, cz = zone_center("lava")
    for _ in range(26):
        px, pz = cx + rngp.randint(-120, 120), cz + rngp.randint(-110, 120)
        if not (X0 + 6 < px < X1 - 6 and Z0 + 6 < pz < Z1 - 6):
            continue
        if w.zone[px - X0, pz - Z0] != lava_i or w.flat[px - X0, pz - Z0] > 0.2:
            continue
        r = rngp.uniform(2, 4.5)
        for a in range(-5, 6):
            for c in range(-5, 6):
                if a * a + c * c <= r * r:
                    t = int(w.height[px + a - X0, pz + c - Z0])
                    w.set(px + a, t, pz + c, LAVA)
                    w.set(px + a, t - 1, pz + c, LAVA if a * a + c * c < (r - 1.5) ** 2 else MAGMA)
                    w.set(px + a, t - 2, pz + c, BLACKSTONE)
        w.protect(px - 6, px + 6, pz - 6, pz + 6)

ROAD_STYLE = {   # land -> (middle, edge)
    -1: (POL_ANDESITE, STONE_BRICKS),
    0: (POLISHED_BLACKSTONE, PB_BRICKS),
    1: (SMOOTH_QUARTZ, GOLD),
    2: (SPRUCE_PLANKS, PACKED_ICE),
    3: (SMOOTH_SANDSTONE, CUT_SANDSTONE),
    4: (None, None),     # rainbow
    5: (SMOOTH_SANDSTONE, CUT_SANDSTONE),
    6: (COARSE, MOSS),
    7: (BIRCH_PLANKS, SMOOTH_STONE),
}

def draw_roads(w):
    """5-wide roads following the ground, styled by the land they pass through, with lamps along them."""
    w.road_length = {}
    for name, pts in w.roads.items():
      w.road_length[name] = 0
      done = set()
      for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        px_, pz_ = -uz, ux
        for s in np.arange(0, L, 0.4):
            for o in np.arange(-2.4, 2.41, 0.4):
                x, z = int(round(ax + ux * s + px_ * o)), int(round(az + uz * s + pz_ * o))
                if (x, z) in done or not (X0 <= x < X1 and Z0 <= z < Z1):
                    continue
                done.add((x, z))
                if w.lake[x - X0, z - Z0]:
                    t = G
                else:
                    t = int(w.height[x - X0, z - Z0])
                zn = int(w.zone[x - X0, z - Z0])
                mid, edge = ROAD_STYLE[zn]
                if zn == 4:   # Puzzle Park: rainbow stripes
                    mid = edge = cc(RAINBOW6[int(s / 2) % 6])
                m = edge if abs(o) > 1.9 else mid
                fill(w, x, x, t - 2, t - 1, z, z, STONE)
                w.set(x, t, z, m)
                fill(w, x, x, t + 1, t + 5, z, z, AIR)
        for s in np.arange(10, L - 6, 14):
            side = 1 if int(s / 14) % 2 else -1
            x, z = int(round(ax + ux * s + px_ * 3.6 * side)), int(round(az + uz * s + pz_ * 3.6 * side))
            if not (X0 <= x < X1 and Z0 <= z < Z1) or w.lake[x - X0, z - Z0]:
                continue
            t = int(w.height[x - X0, z - Z0])
            zn = int(w.zone[x - X0, z - Z0])
            post, light = {0: (blk("nether_brick_fence"), SHROOMLIGHT), 2: (SPRUCE_FENCE, SOUL_LANTERN),
                           3: (blk("acacia_fence"), LANTERN), 6: (JUNGLE_FENCE, OCHRE),
                           1: (QPILLAR, SEA_LANTERN),
                           4: (cc(RAINBOW6[int(s / 14) % 6]), PEARL)}.get(zn, (OAK_FENCE, LANTERN))
            lamp(w, x, t + 1, z, 3, post, light)
        w.road_length[name] += L

def road_bridges(w):
    """Where a road crosses the lake, give it a bridge deck one block above the water with railings."""
    for name, pts in w.roads.items():
      for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        px_, pz_ = -uz, ux
        for s in np.arange(0, L, 0.4):
            for o in (-3.2, 3.2):
                x, z = int(round(ax + ux * s + px_ * o)), int(round(az + uz * s + pz_ * o))
                if X0 <= x < X1 and Z0 <= z < Z1 and w.lake[x - X0, z - Z0]:
                    w.set(x, G + 1, z, OAK_FENCE)

# ---------------------------------------------------------------- shared building bits
def stair_run(v, x, z, y, n, d, st, width=1, clear=4):
    """n steps climbing in direction d (0 +x, 1 -x, 2 +z, 3 -z) from (x, y, z); width along the other axis."""
    dx, dz = [(1, 0), (-1, 0), (0, 1), (0, -1)][d]
    wx, wz = (0, 1) if dx else (1, 0)
    for i in range(n):
        for k in range(width):
            px, pz = x + dx * i + wx * k, z + dz * i + wz * k
            v.set(px, y + i, pz, st[d])
            for c in range(1, clear + 1):
                v.set(px, y + i + c, pz, AIR)
    return x + dx * n, z + dz * n

def puzzle_reg(w, pid, **kw):
    """Remember a puzzle for the Blaze World add-on (world coordinates, game y)."""
    w.puzzles.append(dict(id=pid, **kw))

def wpos(v, x, y, z):
    wx, wz = v.to_world(x, z)
    return [wx, y + v.oy + Y_OFF, wz]

def gate_box(v, x0, x1, y0, y1, z0, z1):
    """A fire gate (the add-on's glowing unbreakable block) that a puzzle opens. Returns its world box."""
    fill(v, x0, x1, y0, y1, z0, z1, FIRE_GATE)
    a, b = wpos(v, x0, y0, z0), wpos(v, x1, y1, z1)
    return [min(a[0], b[0]), a[1], min(a[2], b[2]), max(a[0], b[0]), b[1], max(a[2], b[2])]

def spot(v, name, x, y, z):
    """A named place (Blaze and Ruby visit these; the tests walk to some of them)."""
    v.places[name] = (x, y, z)

def walk_path(w, pts, mat, width=3, edge=None):
    """A footpath through world points, laid on the ground."""
    h = width // 2
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        n = int(max(abs(bx - ax), abs(bz - az)) * 2) + 1
        for t in np.linspace(0, 1, n):
            x, z = int(round(ax + (bx - ax) * t)), int(round(az + (bz - az) * t))
            for a in range(-h, h + 1):
                for c in range(-h, h + 1):
                    px, pz = x + a, z + c
                    if not (X0 <= px < X1 and Z0 <= pz < Z1):
                        continue
                    t_ = w.surface(px, pz)
                    gy = G if t_ is None else min(int(w.height[px - X0, pz - Z0]), G + 6)
                    if w.get(px, gy, pz) in (WATER, LAVA):
                        continue
                    w.set(px, gy, pz, edge if (edge is not None and (abs(a) == h or abs(c) == h)) else mat)
                    fill(w, px, px, gy + 1, gy + 4, pz, pz, AIR)
            w.protect(x - h, x + h, z - h, z + h)

# ---------------------------------------------------------------- Blaze Town
def plaza(w):
    v = View(w, 0, 0, "town.")
    for a in range(-24, 25):
        for c in range(-24, 25):
            d = math.hypot(a, c)
            if d <= 23.5:
                v.set(a, G, c, SMOOTH_STONE if int(d) % 6 in (0, 1) else POL_ANDESITE)
                fill(v, a, a, G + 1, G + 8, c, c, AIR)
    # the flame fountain: a ring of water round a big fire sculpture
    for a in range(-9, 10):
        for c in range(-9, 10):
            d = math.hypot(a, c)
            if 6.5 < d <= 9.3:
                v.set(a, G, c, WATER); v.set(a, G - 1, c, SEA_LANTERN if (a + c) % 4 == 0 else SMOOTH_STONE)
            elif 9.3 < d <= 10.3:
                v.set(a, G + 1, c, QUARTZ)
            elif d <= 6.5:
                v.set(a, G, c, PB_BRICKS)
    fill(v, -2, 2, G + 1, G + 1, -2, 2, PB_BRICKS)
    flame_statue(v, 0, 0, G + 2, 13)
    for ang in range(0, 360, 45):
        a = math.radians(ang + 22.5)
        lamp(v, int(round(math.cos(a) * 20)), G + 1, int(round(math.sin(a) * 20)), 4, blk("nether_brick_fence"), SHROOMLIGHT)
    v.protect(-24, 24, -24, 24)
    spot(v, "plaza", 0, G + 1, 14)
    # spawn: south edge of the plaza, a starter chest
    w.spawn = (0, G + 1, 19)
    chest(v, "spawn", 2, G + 1, 21, [("toy:toy_box", 1), ("minecraft:bread", 16), ("minecraft:cake", 1),
                                    ("minecraft:iron_pickaxe", 1), ("minecraft:iron_axe", 1), ("minecraft:iron_shovel", 1),
                                    ("minecraft:torch", 32), ("minecraft:oak_log", 32), ("minecraft:firework_rocket", 16)])
    # a welcome arch over the start of each road, in that land's colours
    arch_cols = {"lava": ("red", "orange"), "mansion": ("white", "yellow"), "ice": ("light_blue", "white"),
                 "ocean": ("blue", "cyan"), "puzzle": ("lime", "magenta"), "desert": ("yellow", "orange"),
                 "jungle": ("green", "lime"), "sky": ("white", "light_blue")}
    for name, (c1, c2) in arch_cols.items():
        ang = math.radians(ROAD_ANGLE[name])
        cx, cz = math.cos(ang) * 30, math.sin(ang) * 30
        px, pz = -math.sin(ang), math.cos(ang)
        for o in range(-4, 5):
            x, z = int(round(cx + px * o)), int(round(cz + pz * o))
            if abs(o) == 4:
                fill(w, x, x, G + 1, G + 6, z, z, cc(c1))
                w.set(x, G + 7, z, SHROOMLIGHT if name == "lava" else SEA_LANTERN)
            w.set(x, G + 7, z, cc(c2) if abs(o) < 4 else w.get(x, G + 7, z))
            w.set(x, G + 8, z, cc(c1) if abs(o) % 2 == 0 else cc(c2))

def slot(angle, r):
    a = math.radians(angle)
    return int(round(math.cos(a) * r)), int(round(math.sin(a) * r))

def blaze_house(w):
    """Blaze's house: modern black and fire colours, two floors, roof deck, secret lab underneath."""
    cx, cz = slot(-67.5, 66)
    v = View(w, cx, cz, "blaze_house.", 0)
    clear_box(v, -16, 16, -13, 16, ground=GRASS)
    # garden path and flame lamps
    for z in range(9, 17):
        for x in (-1, 0, 1):
            v.set(x, G, z, POLISHED_BLACKSTONE)
    for z in (11, 15):
        for x in (-3, 3):
            lamp(v, x, G + 1, z, 2, blk("nether_brick_fence"), SHROOMLIGHT)
    X0_, X1_, Z0_, Z1_ = -11, 11, -8, 8
    shell(v, X0_, X1_, G, G + 6, Z0_, Z1_, cc("black"), POLISHED_BLACKSTONE, cc("black"))
    shell(v, X0_, X1_, G + 6, G + 12, Z0_, Z1_, cc("black"), DARK_OAK_PLANKS, POLISHED_BLACKSTONE)
    for y in (G + 5, G + 11):
        for x in range(X0_, X1_ + 1):
            v.set(x, y, Z0_, cc("orange")); v.set(x, y, Z1_, cc("orange"))
        for z in range(Z0_, Z1_ + 1):
            v.set(X0_, y, z, cc("orange")); v.set(X1_, y, z, cc("orange"))
    for x in range(X0_, X1_ + 1, 1):
        v.set(x, G + 1, Z1_, cc("red") if x % 2 else cc("black"))
    windows(v, X0_, X1_, Z0_, Z1_, G + 2, G + 4, sglass("orange"), 3)
    windows(v, X0_, X1_, Z0_, Z1_, G + 8, G + 10, sglass("red"), 3)
    fill(v, -1, 1, G + 1, G + 3, Z1_, Z1_, AIR)            # front door
    v.set(0, G + 4, Z1_ + 1, SHROOMLIGHT)
    # roof deck with rails and a flame on top
    for x in range(X0_, X1_ + 1):
        for z in (Z0_, Z1_):
            v.set(x, G + 13, z, blk("nether_brick_fence"))
    for z in range(Z0_, Z1_ + 1):
        for x in (X0_, X1_):
            v.set(x, G + 13, z, blk("nether_brick_fence"))
    flame_statue(v, 6, -3, G + 13, 7)
    for x in (-8, -4):
        v.set(x, G + 13, 3, BLACK_STAIRS[3]); v.set(x + 1, G + 13, 3, BLACK_STAIRS[3])
    v.set(-6, G + 13, 1, blk("campfire", extinguished=False, **{"minecraft:cardinal_direction": "south"}))
    # ground floor: living room (west) and kitchen (east)
    rug(v, -9, -3, G + 1, -2, 4, ["red", "orange", "black"])
    sofa(v, -8, -5, G + 1, 5, "red", 3)
    tv(v, -9, -4, G + 1, Z0_ + 1)
    v.set(-6, G + 1, 0, OAK_FENCE); v.set(-6, G + 2, 0, carpet("orange"))
    fill(v, 8, 9, G + 1, G + 2, Z0_ + 1, Z0_ + 1, IRON_BLOCK)                 # fridge
    v.set(7, G + 1, Z0_ + 1, blk("smoker", **{"minecraft:cardinal_direction": "south"}))
    v.set(6, G + 1, Z0_ + 1, CAULDRON)
    v.set(5, G + 1, Z0_ + 1, BARREL)
    v.set(4, G + 1, Z0_ + 1, CRAFTING)
    for x in (5, 6, 7):
        table(v, x, G + 1, -2, carpet("white"))
    v.set(6, G + 2, -2, CAKE)
    for x in (5, 7):
        v.set(x, G + 1, 0, BLACK_STAIRS[3])
    for x in (3, 9):
        v.set(x, G + 5, 0, HANG_LANTERN); v.set(x - 6, G + 5, 0, HANG_LANTERN)
    # stairs up along the east wall
    stair_run(v, 10, 6, G + 1, 5, 3, BLACK_STAIRS, 1, 5)
    fill(v, 10, 10, G + 6, G + 6, 1, 6, AIR)
    # upstairs: gaming room (west), bedroom (east), trophy wall
    fill(v, 0, 0, G + 7, G + 10, Z0_ + 1, Z1_ - 1, cc("black"))
    fill(v, 0, 0, G + 7, G + 9, -1, 1, AIR)
    gaming_desk(v, -9, G + 7, Z0_ + 1, True, "cyan")
    gaming_desk(v, -5, G + 7, Z0_ + 1, True, "lime")
    rug(v, -9, -2, G + 7, -3, 3, ["orange", "red"])
    for i, b in enumerate((GOLD, DIAMOND, EMERALD, GOLD, DIAMOND)):
        v.set(-9 + i * 2, G + 9, Z1_ - 1, b)
    v.bed(6, G + 7, 4, 0, BED_COLOR["red"])
    v.bed(8, G + 7, 4, 0, BED_COLOR["orange"])
    chest(v, "blaze_room", 10, G + 7, -2, [("minecraft:diamond", 5), ("minecraft:golden_apple", 2),
                                                ("toy:fidget_spinner", 1), ("toy:skateboard", 1), ("minecraft:firework_rocket", 16)], "west")
    tv(v, 4, 8, G + 7, Z0_ + 1, "orange")
    for x in (-6, 6):
        v.set(x, G + 11, 0, HANG_LANTERN)
    # a ladder up to the roof deck
    ladder(v, 2, G + 7, G + 12, Z0_ + 1, 3)
    v.set(2, G + 12, Z0_ + 1, LADDERS[3])
    # SECRET: lift the rug corner (a trapdoor) under the sofa table -> ladder down to the lab
    v.set(-3, G, 4, TRAPDOOR[(2, False)])
    v.set(-3, G + 1, 4, AIR)
    shell(v, -10, 2, G - 8, G - 1, -6, 6, PB_BRICKS, POLISHED_BLACKSTONE, None)
    fill(v, -3, -3, G - 7, G - 1, 5, 5, PB_BRICKS)
    ladder(v, -3, G - 7, G - 1, 4, 2)
    for z in range(-5, 6, 2):
        v.set(-10, G - 4, z, sglass("orange"))
    fill(v, -12, -11, G - 6, G - 2, -5, 5, LAVA)                       # lava behind the glass wall
    fill(v, -13, -13, G - 7, G - 1, -6, 6, BLACKSTONE)
    fill(v, -12, -11, G - 7, G - 7, -6, 6, BLACKSTONE)
    fill(v, -12, -11, G - 1, G - 1, -6, 6, BLACKSTONE)
    for x in range(-8, 1, 2):
        v.set(x, G - 7, -5, LUCKY)
    gaming_desk(v, -8, G - 7, 5, True, "red")
    v.set(1, G - 7, 0, TNT); v.set(1, G - 7, 1, TNT); v.set(1, G - 6, 0, TNT)
    chest(v, "blaze_lab", 0, G - 7, 4, [("minecraft:diamond", 16), ("minecraft:emerald", 16), ("minecraft:gold_ingot", 16),
                                        ("minecraft:netherite_ingot", 1), ("blaze:lucky_block", 4), ("toy:foam_blaster", 1)], "west")
    for x in (-6, -2):
        v.set(x, G - 2, 0, GLOWSTONE)
    spot(v, "blaze_home", 0, G + 1, 12)
    spot(v, "blaze_lab", -5, G - 7, 0)

def ruby_house(w):
    """Ruby's house: pink and white with purple windows, an amethyst trim, a dress-up room and a roof garden."""
    cx, cz = slot(-112.5, 66)
    v = View(w, cx, cz, "ruby_house.", 0)
    clear_box(v, -16, 16, -13, 16, ground=GRASS)
    for z in range(9, 17):
        for x in (-1, 0, 1):
            v.set(x, G, z, CHERRY_PLANKS)
    for x in range(-14, 15):
        for z in (10, 14):
            if abs(x) > 2:
                v.set(x, G + 1, z, FLOWERS[(x + z) % len(FLOWERS)])
    X0_, X1_, Z0_, Z1_ = -10, 10, -8, 8
    shell(v, X0_, X1_, G, G + 6, Z0_, Z1_, cc("pink"), CHERRY_PLANKS, QUARTZ)
    shell(v, X0_ + 1, X1_ - 1, G + 6, G + 11, Z0_ + 1, Z1_ - 1, cc("white"), CHERRY_PLANKS, None)
    for x in range(X0_, X1_ + 1):
        for z in (Z0_, Z1_):
            v.set(x, G + 6, z, AMETHYST)
    for z in range(Z0_, Z1_ + 1):
        for x in (X0_, X1_):
            v.set(x, G + 6, z, AMETHYST)
    windows(v, X0_, X1_, Z0_, Z1_, G + 2, G + 4, sglass("purple"), 3)
    windows(v, X0_ + 1, X1_ - 1, Z0_ + 1, Z1_ - 1, G + 8, G + 9, sglass("magenta"), 3)
    fill(v, -1, 1, G + 1, G + 3, Z1_, Z1_, AIR)
    stepped_roof(v, X0_ + 1, X1_ - 1, Z0_ + 1, Z1_ - 1, G + 12, cc("purple"), cc("magenta"))
    for x, z in ((X0_, Z0_), (X1_, Z0_), (X0_, Z1_), (X1_, Z1_)):        # little round corner towers
        fill(v, x, x, G + 1, G + 9, z, z, QUARTZ)
        v.set(x, G + 10, z, AMETHYST); v.set(x, G + 11, z, END_ROD)
    # ground floor: art room + kitchen, a pet corner
    rug(v, -8, -2, G + 1, -3, 4, ["pink", "white", "magenta"])
    for i, c in enumerate(COLORS):
        v.set(-9 + (i % 8), G + 1 + i // 8, Z0_ + 1, wool(c))      # the wool wall: all 16 colours
    v.set(-5, G + 1, 0, P.CHERRY_FENCE); v.set(-5, G + 2, 0, carpet("pink"))
    fill(v, 7, 8, G + 1, G + 2, Z0_ + 1, Z0_ + 1, QUARTZ)
    v.set(6, G + 1, Z0_ + 1, blk("smoker", **{"minecraft:cardinal_direction": "south"}))
    v.set(5, G + 1, Z0_ + 1, CAULDRON)
    for x in (5, 6, 7):
        table(v, x, G + 1, -2, carpet("pink"))
    v.set(6, G + 2, -2, CAKE)
    v.bed(8, G + 1, 5, 2, BED_COLOR["magenta"])       # pet bed for Graham-style puppies
    chest(v, "ruby_pets", 7, G + 1, 6, [("minecraft:bone", 16), ("minecraft:lead", 2), ("minecraft:name_tag", 3),
                                        ("minecraft:cod", 8), ("toy:plush_puppy", 1), ("toy:plush_bunny", 1)], "west")
    for x in (-5, 5):
        v.set(x, G + 5, 0, HANG_LANTERN)
    stair_run(v, -9, 6, G + 1, 5, 3, stairs("cherry_stairs"), 1, 5)
    fill(v, -9, -9, G + 6, G + 6, 1, 6, AIR)
    # upstairs: bedroom and dress-up room
    v.bed(4, G + 7, -6, 0, BED_COLOR["pink"])
    v.bed(6, G + 7, -6, 0, BED_COLOR["purple"])
    rug(v, 2, 8, G + 7, -2, 5, ["pink", "magenta"])
    fill(v, 0, 0, G + 7, G + 10, Z0_ + 2, Z1_ - 2, cc("white"))
    fill(v, 0, 0, G + 7, G + 9, -1, 1, AIR)
    outfits = [pw.outfit(0xFF78C8, "Ruby's Party"), pw.outfit(0xAA5AE6, "Ruby's Sparkle"), pw.outfit(0xFF9628, "Blaze's Fire")]
    for i, o in enumerate(outfits):
        v.chest(f"dress_up_{i}", -7 + i * 2, G + 7, Z0_ + 2, o, "south")
    for y in range(G + 7, G + 10):
        v.set(-8, y, -2, sglass("pink"))   # a mirror
    chest(v, "ruby_room", 8, G + 7, 2, [("minecraft:amethyst_shard", 16), ("minecraft:diamond", 3), ("toy:squishy_strawberry", 1),
                                         ("toy:pop_it", 1), ("toy:hula_hoop", 1), ("toy:plush_unicorn", 1)], "west")
    for x in (-5, 5):
        v.set(x, G + 10, 0, HANG_LANTERN)
    # roof garden on the ground floor's roof edge (a balcony all round)
    for x in range(X0_, X1_ + 1):
        for z in range(Z0_, Z1_ + 1):
            if x in (X0_, X1_) or z in (Z0_, Z1_):
                v.set(x, G + 7, z, P.CHERRY_FENCE if (x + z) % 3 else PEARL)
    ladder(v, -6, G + 7, G + 10, Z0_ + 2, 3)
    spot(v, "ruby_home", 0, G + 1, 12)
    # cherry trees in the garden
    for tx, tz in ((-13, -10), (13, -10), (-13, 4), (13, 4)):
        wx, wz = v.to_world(tx, tz)
        P.cherry_tree(w, wx, G + 1, wz, 0.9)

def noob_pro_hacker_god(w):
    """Four houses in a row, from a dirt hut to a floating gold temple."""
    TORCH = blk("torch", torch_facing_direction="top")
    # Noob: a little dirt hut with a hole in the roof
    nx, nz = slot(22.5, 34)
    v = View(w, nx, nz, "noob.", 1)
    clear_box(v, -6, 6, -6, 8, ground=GRASS)
    shell(v, -3, 3, G, G + 4, -3, 3, DIRT, DIRT, DIRT)
    fill(v, 0, 0, G + 1, G + 2, 3, 3, AIR)
    v.set(1, G + 4, -1, AIR)
    v.set(2, G + 2, 3, AIR)
    v.set(-2, G + 1, -2, CRAFTING)
    v.set(2, G + 1, -2, TORCH)
    v.set(-2, G + 1, 2, blk("hay_block", deprecated=0, pillar_axis="y"))        # a hay "bed"
    chest(v, "noob", 2, G + 1, 1, [("minecraft:dirt", 12), ("minecraft:wooden_shovel", 1), ("minecraft:apple", 1)], "west")
    spot(v, "noob", 0, G + 1, 5)
    # Pro: a cobblestone and oak house with a proper roof
    px_, pz_ = slot(22.5, 50)
    v = View(w, px_, pz_, "pro.", 1)
    clear_box(v, -8, 8, -8, 10, ground=GRASS)
    shell(v, -5, 5, G, G + 5, -5, 5, OAK_PLANKS, OAK_PLANKS, OAK_PLANKS)
    for x, z in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
        fill(v, x, x, G, G + 5, z, z, OAK_LOG)
    fill(v, -5, 5, G, G, -5, 5, COBBLE)
    fill(v, -4, 4, G, G, -4, 4, OAK_PLANKS)
    windows(v, -5, 5, -5, 5, G + 2, G + 3, GLASS, 3)
    fill(v, 0, 0, G + 1, G + 2, 5, 5, AIR)
    gable_roof(v, -5, 5, -5, 5, G + 6, stairs("spruce_stairs"), SPRUCE_PLANKS)
    v.bed(-3, G + 1, -4, 0, BED_COLOR["blue"])
    v.set(3, G + 1, -4, FURNACE); v.set(2, G + 1, -4, CRAFTING); v.set(4, G + 1, -4, blk("anvil", damage="undamaged", **{"minecraft:cardinal_direction": "south"}))
    chest(v, "pro", 4, G + 1, 0, [("minecraft:iron_sword", 1), ("minecraft:iron_ingot", 12), ("minecraft:cooked_beef", 8),
                                  ("minecraft:bow", 1), ("minecraft:arrow", 32)], "west")
    v.set(-3, G + 4, 0, HANG_LANTERN); v.set(3, G + 4, 0, HANG_LANTERN)
    for x in range(-7, 8, 2):
        v.set(x, G + 1, 8, FLOWERS[x % len(FLOWERS)])
    spot(v, "pro", 0, G + 1, 7)
    # Hacker: black and glowing green, two floors, a secret ladder and a diamond room
    hx, hz = slot(22.5, 69)
    v = View(w, hx, hz, "hacker.", 1)
    clear_box(v, -9, 9, -9, 11, ground=GRASS)
    shell(v, -6, 6, G, G + 11, -6, 6, cc("black"), cc("black"), cc("black"))
    fill(v, -5, 5, G + 6, G + 6, -5, 5, cc("black"))
    for x in range(-6, 7):
        for y in range(G + 1, G + 11):
            if (x * 7 + y * 3) % 5 == 0:
                v.set(x, y, -6, sglass("lime")); v.set(x, y, 6, sglass("lime"))
                v.set(-6, y, x, sglass("lime")); v.set(6, y, x, sglass("lime"))
    for y in (G + 5, G + 11):
        for a in range(-6, 7):
            v.set(a, y, -6, VERDANT); v.set(a, y, 6, VERDANT); v.set(-6, y, a, VERDANT); v.set(6, y, a, VERDANT)
    fill(v, -1, 1, G + 1, G + 3, 6, 6, AIR)
    for i in range(3):
        gaming_desk(v, -5 + i * 3, G + 1, -5, True, ["lime", "green", "cyan"][i])
    rug(v, -4, 4, G + 1, -2, 3, ["black", "lime"])
    ladder(v, 5, G + 1, G + 6, 5, 2)
    fill(v, 5, 5, G + 6, G + 6, 5, 5, AIR)
    fill(v, 5, 5, G + 1, G + 6, 6, 6, cc("black"))
    # upstairs diamond room with a beacon
    fill(v, -5, 5, G + 6, G + 6, -5, 5, DIAMOND)
    fill(v, -5, 5, G + 6, G + 6, -5, -4, EMERALD)
    v.set(0, G + 7, 0, BEACON)
    fill(v, -1, 1, G + 6, G + 6, -1, 1, IRON_BLOCK)
    fill(v, 5, 5, G + 6, G + 6, 5, 5, AIR)
    fill(v, 0, 0, G + 11, G + 11, 0, 0, GLASS)
    chest(v, "hacker", -4, G + 7, -4, [("minecraft:diamond", 32), ("minecraft:emerald", 32), ("minecraft:ender_pearl", 8),
                                       ("minecraft:elytra", 1), ("minecraft:firework_rocket", 32), ("minecraft:totem_of_undying", 1)])
    spot(v, "hacker", 0, G + 1, 8)
    # God: a gold and quartz temple floating on pillars, beacons in each corner
    gx_, gz_ = slot(22.5, 96)
    v = View(w, gx_, gz_, "god.", 1)
    clear_box(v, -12, 12, -12, 14, ground=GRASS)
    base = G + 10
    for x, z in ((-7, -7), (7, -7), (-7, 7), (7, 7)):
        fill(v, x, x, G + 1, base, z, z, QPILLAR)
    fill(v, -9, 9, base, base, -9, 9, QUARTZ)
    fill(v, -8, 8, base, base, -8, 8, GOLD)
    shell(v, -7, 7, base, base + 8, -7, 7, QUARTZ, None, GOLD)
    fill(v, -6, 6, base, base, -6, 6, GOLD)
    for x in range(-7, 8, 2):
        fill(v, x, x, base + 2, base + 6, -7, -7, GLASS); fill(v, x, x, base + 2, base + 6, 7, 7, GLASS)
        fill(v, -7, -7, base + 2, base + 6, x, x, GLASS); fill(v, 7, 7, base + 2, base + 6, x, x, GLASS)
    fill(v, -1, 1, base + 1, base + 4, 7, 7, AIR)
    stepped_roof(v, -7, 7, -7, 7, base + 9, GOLD, QUARTZ)
    for x, z in ((-8, -8), (8, -8), (-8, 8), (8, 8)):
        v.set(x, base + 1, z, BEACON)
        v.set(x, base, z, DIAMOND)
    # a grand staircase up the front
    for i in range(10):
        fill(v, -1, 1, G + 1 + i, G + 1 + i, 18 - i, 18 - i, QSTAIRS[3])
        fill(v, -1, 1, G + 2 + i, G + 5 + i, 18 - i, 18 - i, AIR)
        if i:
            fill(v, -1, 1, G + 1, G + i, 18 - i, 18 - i, QUARTZ)
    v.set(0, base + 1, -5, GOLD); v.set(0, base + 2, -5, QSTAIRS[2])            # the golden throne
    v.set(-1, base + 1, -5, GOLD); v.set(1, base + 1, -5, GOLD)
    v.set(-4, base + 1, -4, blk("enchanting_table")); v.set(4, base + 1, -4, blk("ender_chest", **{"minecraft:cardinal_direction": "south"}))
    chest(v, "god", 4, base + 1, 4, [("minecraft:netherite_sword", 1), ("minecraft:enchanted_golden_apple", 2),
                                     ("minecraft:diamond_block", 4), ("minecraft:nether_star", 1), ("minecraft:elytra", 1),
                                     ("blaze:lucky_block", 8)], "west")
    for a in range(-6, 7, 4):
        v.set(a, base + 7, a, GLOWSTONE)
    # clouds around the floating temple
    rng = random.Random(w.seed + 77)
    for _ in range(8):
        cx2, cz2 = rng.randint(-11, 11), rng.randint(-11, 11)
        if abs(cx2) < 9 and abs(cz2) < 9:
            continue
        sphere(v, cx2, base - 1, cz2, rng.uniform(1.5, 2.5), wool("white"), only_air=True)
    spot(v, "god", 0, G + 1, 20)

def lucky_field(w):
    cx, cz = slot(112.5, 64)
    v = View(w, cx, cz, "lucky.", 3)
    clear_box(v, -14, 14, -14, 14, ground=GRASS)
    fill(v, -12, 12, G, G, -12, 12, cc("yellow"))
    for a in range(-12, 13):
        for c in (-12, 12):
            v.set(a, G + 1, c, OAK_FENCE); v.set(c, G + 1, a, OAK_FENCE)
    fill(v, -1, 1, G + 1, G + 1, 12, 12, AIR)
    for a in range(-9, 10, 3):
        for c in range(-9, 10, 3):
            v.set(a, G, c, GOLD)
            v.set(a, G + 1, c, LUCKY)
            w.lucky_spots.append(wpos(v, a, G + 1, c))
    for a, c in ((-12, -12), (12, -12), (-12, 12), (12, 12)):
        lamp(v, a, G + 2, c, 1, OAK_FENCE, GLOWSTONE)
    spot(v, "lucky", 0, G + 1, 14)

def toy_store(w):
    cx, cz = slot(-22.5, 66)
    v = View(w, cx, cz, "toy_store.", 1)
    clear_box(v, -14, 14, -12, 15, ground=GRASS)
    X0_, X1_, Z0_, Z1_ = -10, 10, -8, 8
    shell(v, X0_, X1_, G, G + 7, Z0_, Z1_, cc("white"), cc("light_blue"), cc("white"))
    for x in range(X0_, X1_ + 1):
        v.set(x, G + 7, Z1_, cc(RAINBOW6[(x - X0_) // 2 % 6]))
        v.set(x, G + 8, Z1_, cc(RAINBOW6[(x - X0_ + 1) // 2 % 6]) if x % 2 else AIR)
    fill(v, X0_ + 1, X1_ - 1, G + 2, G + 5, Z1_, Z1_, GLASS)         # big shop window
    fill(v, -1, 1, G + 1, G + 4, Z1_, Z1_, AIR)
    fill(v, X0_ + 1, X1_ - 1, G, G, Z0_ + 1, Z1_ - 1, cc("light_blue"))
    for x in range(X0_ + 1, X1_):
        for z in range(Z0_ + 1, Z1_):
            if (x + z) % 2 == 0:
                v.set(x, G, z, cc("white"))
    # toy shelves: chests full of toys along the walls
    toys = [t for t in TOYS if t != "toy:toy_box"]
    i = 0
    for x in range(X0_ + 2, X1_ - 1, 2):
        part = toys[i % len(toys)], toys[(i + 1) % len(toys)], toys[(i + 2) % len(toys)]
        chest(v, f"toys_{x}", x, G + 1, Z0_ + 1, [(t, 1) for t in part])
        i += 3
    for z in range(Z0_ + 2, Z1_ - 2, 2):
        for xx, face in ((X0_ + 1, "east"), (X1_ - 1, "west")):
            part = toys[i % len(toys)], toys[(i + 1) % len(toys)], toys[(i + 2) % len(toys)]
            chest(v, f"toys_{xx}_{z}", xx, G + 1, z, [(t, 1) for t in part], face)
            i += 3
    for x in range(X0_ + 2, X1_ - 1, 2):
        v.set(x, G + 2, Z0_ + 1, wool(RAINBOW6[x % 6]))
    # counter and a giant teddy made of blocks
    fill(v, -3, 3, G + 1, G + 1, 2, 2, cc("pink"))
    v.set(0, G + 2, 2, blk("bell", attachment="standing", direction=0, toggle_bit=False))
    sphere(v, -6, G + 3, -3, 1.8, wool("brown")); sphere(v, -6, G + 6, -3, 1.4, wool("brown"))
    v.set(-7, G + 8, -3, wool("brown")); v.set(-5, G + 8, -3, wool("brown"))
    for x in (-6, 0, 6):
        v.set(x, G + 6, 0, HANG_LANTERN)
    # trampolines out front
    for x in (-8, -5, 5, 8):
        v.set(x, G, 12, TRAMPOLINE)
    spot(v, "toy_store", 0, G + 1, 11)

def playground(w):
    """Slide, trampolines, swings, a sandpit, and the troll trap: free diamonds!"""
    cx, cz = slot(67.5, 66)
    v = View(w, cx, cz, "playground.", 2)
    clear_box(v, -15, 15, -14, 14, ground=GRASS)
    fill(v, -13, 13, G, G, -12, 12, P.GRASS)
    # slide: ladder up a tower, quartz stairs down
    fill(v, -12, -10, G + 1, G + 6, -10, -8, cc("red"))
    fill(v, -11, -11, G + 1, G + 6, -10, -10, AIR)
    ladder(v, -11, G + 1, G + 6, -10, 3)
    fill(v, -11, -11, G + 1, G + 6, -11, -11, cc("red"))
    fill(v, -12, -10, G + 7, G + 7, -10, -8, cc("yellow"))
    fill(v, -11, -11, G + 7, G + 7, -10, -10, AIR)
    for i in range(6):
        v.set(-11, G + 6 - i, -7 + i, QSTAIRS[3])
    # trampolines
    for x in range(-4, 5, 2):
        v.set(x, G, -9, TRAMPOLINE)
    # swings: a frame with chains
    fill(v, 6, 12, G + 5, G + 5, -9, -9, OAK_LOG)
    fill(v, 6, 6, G + 1, G + 4, -9, -9, OAK_FENCE); fill(v, 12, 12, G + 1, G + 4, -9, -9, OAK_FENCE)
    for x in (8, 10):
        fill(v, x, x, G + 2, G + 4, -9, -9, CHAIN)
        v.set(x, G + 1, -9, OAK_STAIRS[2])
    # sandpit
    fill(v, -12, -6, G, G, 2, 8, SAND)
    for x in (-13, -5):
        fill(v, x, x, G + 1, G + 1, 1, 9, OAK_PLANKS)
    fill(v, -13, -5, G + 1, G + 1, 1, 1, OAK_PLANKS); fill(v, -13, -5, G + 1, G + 1, 9, 9, OAK_PLANKS)
    # TROLL TRAP: free diamonds on a pedestal; step on the gold plate and the floor drops into a ball pit
    fill(v, 2, 10, G - 6, G - 1, 2, 10, AIR)
    shell(v, 1, 11, G - 7, G, 1, 11, STONE_BRICKS, SLIME, None)
    for y in range(G - 6, G):                       # rainbow walls round a bouncy slime floor
        for a in range(2, 11):
            for b_, c_ in ((a, 1), (a, 11), (1, a), (11, a)):
                v.set(b_, y, c_, wool(RAINBOW6[(a + y) % 6]))
    ladder(v, 2, G - 6, G, 2, 3)
    v.set(2, G, 2, TRAPDOOR[(3, False)])
    fill(v, 2, 10, G, G, 2, 10, SMOOTH_STONE)
    v.set(2, G, 2, TRAPDOOR[(3, False)])
    fill(v, 5, 7, G + 1, G + 1, 5, 5, QUARTZ)
    for x in (5, 6, 7):
        v.set(x, G + 2, 5, DIAMOND)
    v.set(6, G + 1, 7, PLATE)
    floor = [wpos(v, 3, G, 3), wpos(v, 9, G, 9)]
    w.traps.append({"id": "free_diamonds", "plate": wpos(v, 6, G + 1, 7),
                    "floor": [min(floor[0][0], floor[1][0]), floor[0][1], min(floor[0][2], floor[1][2]),
                              max(floor[0][0], floor[1][0]), floor[0][1], max(floor[0][2], floor[1][2])]})
    spot(v, "playground", 0, G + 1, 12)

def secret_bunker(w):
    """A tree you can walk into: a hollow trunk with a ladder down to an underground bunker."""
    cx, cz = slot(157.5, 64)
    v = View(w, cx, cz, "bunker.", 3)
    clear_box(v, -12, 12, -12, 12, ground=GRASS)
    # the tree: 3x3 trunk with a gap at the back, big leafy top
    fill(v, -1, 1, G + 1, G + 9, -1, 1, OAK_LOG)
    fill(v, 0, 0, G - 1, G + 8, 0, 0, AIR)
    fill(v, 0, 0, G + 1, G + 2, -1, -1, AIR)
    sphere(v, 0, G + 11, 0, 5, OAK_LEAVES, only_air=True)
    sphere(v, 3, G + 9, 2, 3, OAK_LEAVES, only_air=True)
    sphere(v, -3, G + 9, -2, 3, OAK_LEAVES, only_air=True)
    ladder(v, 0, G - 10, G, 0, 3)
    fill(v, 0, 0, G - 10, G, 1, 1, STONE_BRICKS)
    shell(v, -8, 8, G - 15, G - 9, -9, 3, IRON_BLOCK, SMOOTH_STONE, IRON_BLOCK)
    fill(v, 0, 0, G - 10, G - 9, 0, 0, AIR)
    fill(v, -7, 7, G - 15, G - 15, -8, 2, POL_ANDESITE)
    for x in (-6, -3):
        v.bed(x, G - 14, -8, 0, BED_COLOR["gray"])
    for i, (x, z) in enumerate(((5, -8), (6, -8), (7, -8))):
        chest(v, f"bunker_food_{i}", x, G - 14, z, [("minecraft:bread", 16), ("minecraft:cooked_beef", 16),
                                                    ("minecraft:golden_carrot", 8), ("minecraft:water_bucket", 1)])
    tv(v, -5, 0, G - 14, -8, "lime")
    for x in range(-7, 8, 3):
        v.set(x, G - 10, -3, SEA_LANTERN)
    v.set(6, G - 14, 1, CRAFTING); v.set(7, G - 14, 1, FURNACE)
    gaming_desk(v, -7, G - 14, 1, True, "red")
    spot(v, "bunker", 0, G - 14, -3)

def arcade(w):
    """A disco and arcade: glowing dance floor, DJ booth, a target range."""
    cx, cz = slot(-157.5, 64)
    v = View(w, cx, cz, "arcade.", 3)
    clear_box(v, -14, 14, -12, 14, ground=GRASS)
    X0_, X1_, Z0_, Z1_ = -11, 11, -9, 9
    shell(v, X0_, X1_, G - 1, G + 7, Z0_, Z1_, cc("purple"), None, cc("black"))
    for x in range(X0_ + 1, X1_):
        for z in range(Z0_ + 1, Z1_):
            v.set(x, G - 1, z, SEA_LANTERN)
            v.set(x, G, z, sglass(RAINBOW6[((x // 2) + (z // 2)) % 6]))
    windows(v, X0_, X1_, Z0_, Z1_, G + 2, G + 4, sglass("magenta"), 3)
    fill(v, -1, 1, G + 1, G + 3, Z1_, Z1_, AIR)
    fill(v, -3, 3, G + 1, G + 1, Z0_ + 1, Z0_ + 2, cc("black"))
    v.set(0, G + 2, Z0_ + 1, JUKEBOX)
    for x in (-2, -1, 1, 2):
        v.set(x, G + 2, Z0_ + 1, NOTE)
    for x in range(X0_ + 1, X1_, 3):
        v.set(x, G + 6, 0, blk("end_rod", facing_direction=0))
    for z in range(-6, 7, 3):
        v.set(X1_ - 1, G + 2, z, TARGET)
    chest(v, "arcade", X0_ + 1, G + 1, 6, [("toy:foam_blaster", 2), ("toy:confetti_popper", 2), ("minecraft:music_disc_cat", 1),
                                          ("minecraft:music_disc_pigstep", 1), ("minecraft:music_disc_otherside", 1)], "east")
    spot(v, "arcade", 0, G + 1, 12)

def town_trees(w):
    rng = random.Random(w.seed + 91)
    n = 0
    for _ in range(500):
        x, z = rng.randint(-HUB_R, HUB_R), rng.randint(-HUB_R, HUB_R)
        d = math.hypot(x, z)
        if d < 30 or d > HUB_R - 8:
            continue
        i, k = x - X0, z - Z0
        if w.no_plant[i - 4:i + 5, k - 4:k + 5].any() or w.road_mask[i - 5:i + 6, k - 5:k + 6].any():
            continue
        if w.get(x, G, z) != GRASS or not P.clear_around(w, x, z, 4):
            continue
        (P.oak_tree if rng.random() < 0.6 else P.cherry_tree)(w, x, G + 1, z)
        n += 1
        if n > 45:
            break

# ---------------------------------------------------------------- Lava Land
def lava_castle(w):
    v = View(w, 0, -262, "lava.", 0)
    lv = View(w, 0, -262 + 6, "lava.", 0)        # castle centre a little forward
    clear_box(lv, -30, 30, -28, 34, ground=POLISHED_BLACKSTONE)
    # moat: square ring of lava, 3 wide and 3 deep
    for x in range(-23, 24):
        for z in range(-23, 24):
            if max(abs(x), abs(z)) >= 20:
                fill(lv, x, x, G - 3, G - 3, z, z, BLACKSTONE)
                fill(lv, x, x, G - 2, G, z, z, LAVA)
    for x in range(-24, 25):
        for z in (-24, 24):
            fill(lv, x, x, G - 3, G, z, z, BLACKSTONE); fill(lv, z, z, G - 3, G, x, x, BLACKSTONE)
    # bridge over the moat to the gate
    fill(lv, -2, 2, G, G, 18, 26, PB_BRICKS)
    for z in range(19, 26):
        lv.set(-3, G + 1, z, blk("nether_brick_fence")); lv.set(3, G + 1, z, blk("nether_brick_fence"))
    # outer walls
    WALL_TOP = G + 10
    for x in range(-18, 19):
        for z in range(-18, 19):
            if max(abs(x), abs(z)) in (17, 18):
                fill(lv, x, x, G + 1, WALL_TOP, z, z, PB_BRICKS if (x + z) % 7 else BLACKSTONE)
            elif max(abs(x), abs(z)) == 16:
                lv.set(x, WALL_TOP, z, PB_BRICKS)                 # walkway along the top
    for x in range(-18, 19):
        for z in (-18, 18):
            if x % 2 == 0:
                lv.set(x, WALL_TOP + 1, z, RED_NETHER); lv.set(z, WALL_TOP + 1, x, RED_NETHER)
    fill(lv, -2, 2, G + 1, G + 6, 17, 18, AIR)                       # the gate
    fill(lv, -3, 3, G + 7, G + 7, 18, 18, RED_NETHER)
    lv.set(0, G + 8, 18, SHROOMLIGHT)
    # corner towers with lava falls pouring into the moat
    for sx_, sz_ in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        tx, tz = sx_ * 18, sz_ * 18
        shell(lv, tx - 3, tx + 3, G, G + 18, tz - 3, tz + 3, PB_BRICKS, POLISHED_BLACKSTONE, None)
        for y in (G + 6, G + 12):
            for a in range(-2, 3):
                lv.set(tx + a, y, tz - 3, sglass("orange")) if a == 0 else None
                lv.set(tx - 3, y, tz + a, sglass("orange")) if a == 0 else None
                lv.set(tx + 3, y, tz + a, sglass("orange")) if a == 0 else None
                lv.set(tx + a, y, tz + 3, sglass("orange")) if a == 0 else None
        fill(lv, tx - 4, tx + 4, G + 19, G + 19, tz - 4, tz + 4, RED_NETHER)
        fill(lv, tx - 3, tx + 3, G + 19, G + 19, tz - 3, tz + 3, MAGMA)
        for k in range(4):
            fill(lv, tx - 3 + k, tx + 3 - k, G + 20 + k, G + 20 + k, tz - 3 + k, tz + 3 - k, NETHER_BRICK if k < 3 else SHROOMLIGHT)
        # floors inside with ladders
        for fy in (G + 6, G + 12):
            fill(lv, tx - 2, tx + 2, fy, fy, tz - 2, tz + 2, POLISHED_BLACKSTONE)
        ladder(lv, tx, G + 1, G + 18, tz - 2 * sz_ if False else tz - 2, 3)
        fill(lv, tx, tx, G + 6, G + 6, tz - 2, tz - 2, AIR); fill(lv, tx, tx, G + 12, G + 12, tz - 2, tz - 2, AIR)
        fill(lv, tx, tx, G + 18, G + 19, tz - 2, tz - 2, AIR)
        # door into the courtyard
        dx, dz = (-sx_ * 3, 0)
        fill(lv, tx + dx, tx + dx, G + 1, G + 3, tz, tz, AIR)
        # lava falls on the outside faces
        for (fx, fz) in ((tx + sx_ * 4, tz), (tx, tz + sz_ * 4)):
            fill(lv, fx, fx, G - 1, G + 17, fz, fz, LAVA)
    # courtyard: flame statues, a lava fountain in a glass basin
    flame_statue(lv, -9, 8, G + 1, 8)
    flame_statue(lv, 9, 8, G + 1, 8)
    fill(lv, -3, 3, G + 1, G + 1, 4, 10, GLASS)
    fill(lv, -2, 2, G + 1, G + 1, 5, 9, LAVA)
    fill(lv, -2, 2, G, G, 5, 9, MAGMA)
    # the keep
    K = (-9, 9, -15, 1)
    shell(lv, K[0], K[1], G, G + 13, K[2], K[3], PB_BRICKS, POLISHED_BLACKSTONE, None)
    fill(lv, K[0], K[1], G + 7, G + 7, K[2], K[3], POLISHED_BLACKSTONE)
    windows(lv, K[0], K[1], K[2], K[3], G + 3, G + 5, sglass("red"), 3)
    windows(lv, K[0], K[1], K[2], K[3], G + 9, G + 11, sglass("orange"), 3)
    fill(lv, -1, 1, G + 1, G + 4, K[3], K[3], AIR)
    stepped_roof(lv, K[0], K[1], K[2], K[3], G + 14, NETHER_BRICK, RED_NETHER)
    lv.set(0, G + 14 + 9, -7, SHROOMLIGHT)
    # throne room: red carpet to a fire throne; lava falls behind glass at the back
    for z in range(-13, 1):
        lv.set(0, G + 1, z, carpet("red")); lv.set(-1, G + 1, z, carpet("red")); lv.set(1, G + 1, z, carpet("red"))
    fill(lv, -1, 1, G + 1, G + 1, -13, -13, blk("netherite_block"))
    lv.set(0, G + 2, -13, GOLD); lv.set(0, G + 3, -13, BLACK_STAIRS[2])
    lv.set(-1, G + 2, -13, GOLD); lv.set(1, G + 2, -13, GOLD)
    fill(lv, -7, 7, G + 1, G + 6, K[2], K[2], sglass("orange"))
    fill(lv, -7, 7, G + 1, G + 6, K[2] - 1, K[2] - 1, LAVA)
    fill(lv, -8, 8, G + 1, G + 6, K[2] - 2, K[2] - 2, PB_BRICKS)
    fill(lv, -8, 8, G, G, K[2] - 1, K[2] - 1, BLACKSTONE)
    fill(lv, -8, 8, G + 7, G + 7, K[2] - 1, K[2] - 1, PB_BRICKS)
    for x in (-8, 8):
        fill(lv, x, x, G + 1, G + 6, K[2] - 1, K[2] - 1, PB_BRICKS)
    for x in (-6, 6):
        flame_statue(lv, x, -5, G + 1, 4)
    for x in (-5, 0, 5):
        lv.set(x, G + 6, -6, HANG_LANTERN)
    stair_run(lv, 7, -1, G + 1, 6, 3, BLACK_STAIRS, 1, 4)
    fill(lv, 7, 7, G + 7, G + 7, -7, -2, AIR)
    # upstairs treasure room
    rug(lv, -7, 5, G + 8, -13, -1, ["red", "orange", "black"])
    chest(lv, "lava_treasure", 0, G + 8, -13, [("minecraft:netherite_ingot", 2), ("minecraft:blaze_rod", 8),
                                               ("minecraft:fire_charge", 8), ("minecraft:magma_cream", 8),
                                               ("minecraft:diamond", 12), ("blaze:lucky_block", 4)])
    for x in (-4, 4):
        lv.set(x, G + 8, -13, GOLD); lv.set(x, G + 9, -13, LUCKY)
    lv.set(0, G + 12, -7, SHROOMLIGHT)
    spot(lv, "castle_gate", 0, G + 1, 28)
    spot(lv, "throne", 0, G + 1, -10)
    # path from the gate on the main road to the bridge
    for z in range(26, 87):
        for x in range(-2, 3):
            lv.set(x, G, z, PB_BRICKS if abs(x) == 2 else POLISHED_BLACKSTONE)
            fill(lv, x, x, G + 1, G + 4, z, z, AIR)

def volcano(w):
    v = View(w, -64, -312, "volcano.", 0)
    R, TOP = 40, 44
    xs = np.arange(-R - 2, R + 3)
    rng = random.Random(w.seed + 13)
    for a in xs:
        for c in xs:
            d = math.hypot(a, c) / R
            d *= 1 + 0.08 * math.sin(math.atan2(c, a) * 5 + 1.3)
            if d >= 1:
                continue
            h = int(TOP * (1 - d) ** 1.25)
            crater = d < 0.17
            top = G + h - (6 if crater else 0)
            for y in range(G, top + 1):
                r_ = rng.random()
                v.set(int(a), y, int(c), BASALT if r_ < 0.25 else BLACKSTONE if r_ < 0.7 else STONE)
            if crater:
                fill(v, int(a), int(a), top + 1, top + 4, int(c), int(c), LAVA)
            elif d < 0.3:
                v.set(int(a), top, int(c), MAGMA)
    v.protect(-R, R, -R, R)
    # lava streams down the sides
    for ang in (40, 150, 260):
        t = math.radians(ang)
        for s in range(6, R - 4):
            x, z = int(round(math.cos(t) * s + math.sin(s * 0.4))), int(round(math.sin(t) * s))
            top = v.surface(x, z)
            if top is not None and top > G:
                v.set(x, top, z, LAVA)
    # the secret base inside, through a tunnel on the front
    sphere(v, 0, G + 9, 0, 14, AIR)
    disk(v, 0, G, 0, 13.5, POLISHED_BLACKSTONE)
    fill(v, -13, 13, G - 1, G - 1, -13, 13, BLACKSTONE)
    for x in range(-12, 13):
        for z in range(-12, 13):
            if x * x + z * z <= 12.5 ** 2 and v.get(x, G + 1, z) == AIR:
                v.set(x, G, z, POLISHED_BLACKSTONE)
    fill(v, -2, 2, G + 1, G + 4, 10, R, AIR)
    fill(v, -2, 2, G, G, 10, R, PB_BRICKS)
    for z in range(12, R, 4):
        v.set(-2, G + 4, z, SHROOMLIGHT); v.set(2, G + 4, z, SHROOMLIGHT)
    # lava pool in the middle behind glass
    for a in range(-4, 5):
        for c in range(-4, 5):
            d = math.hypot(a, c)
            if d <= 3.2:
                v.set(a, G, c, LAVA); v.set(a, G - 1, c, MAGMA)
            elif d <= 4.3:
                fill(v, a, a, G + 1, G + 2, c, c, GLASS)
    for a, c in ((-9, -4), (-9, 0), (-9, 4)):
        v.set(a, G + 1, c, blk("brewing_stand", brewing_stand_slot_a_bit=False, brewing_stand_slot_b_bit=False, brewing_stand_slot_c_bit=False))
    gaming_desk(v, 6, G + 1, -10, True, "red")
    for x in (-6, -4, 4, 6):
        v.set(x, G + 1, 8, LUCKY)
    chest(v, "volcano", 9, G + 1, 0, [("minecraft:diamond", 16), ("minecraft:netherite_ingot", 2), ("minecraft:golden_apple", 4),
                                      ("minecraft:potion", 1), ("toy:confetti_popper", 1), ("blaze:lucky_block", 4)], "west")
    for ang in range(0, 360, 45):
        t = math.radians(ang)
        v.set(int(round(math.cos(t) * 11)), G + 9, int(round(math.sin(t) * 11)), SHROOMLIGHT)
    spot(v, "volcano_door", 0, G + 1, R + 2)
    spot(v, "volcano_base", 0, G + 1, 6)
    wx, wz = v.to_world(0, R + 1)
    walk_path(w, [(wx, wz), (wx, -212), (-3, -212)], POLISHED_BLACKSTONE)

def lava_parkour(w):
    v = View(w, 62, -300, "lava_parkour.", 0)
    clear_box(v, -18, 18, -24, 22, ground=BLACKSTONE)
    fill(v, -16, 16, G - 2, G, -20, 14, LAVA)
    fill(v, -17, 17, G - 3, G - 3, -21, 15, BLACKSTONE)
    for x in range(-17, 18):
        for z in (-21, 15):
            fill(v, x, x, G - 2, G, z, z, PB_BRICKS)
    for z in range(-21, 16):
        for x in (-17, 17):
            fill(v, x, x, G - 2, G, z, z, PB_BRICKS)
    # start platform at the front
    fill(v, -3, 3, G, G, 15, 20, PB_BRICKS)
    # a winding course of single blocks (1-block gaps) with a few steps up
    rng = random.Random(w.seed + 17)
    x, z, y = 0, 13, G + 1
    path = []
    dirs = [(0, -2), (2, 0), (0, -2), (-2, 0)]
    for i in range(22):
        dx, dz = rng.choice([(0, -2), (0, -2), (2, -1), (-2, -1), (2, 0), (-2, 0)])
        nx_, nz_ = x + dx, z + dz
        if not (-14 <= nx_ <= 14 and -18 <= nz_ <= 12):
            dx, dz = (0, -2) if nz_ > -18 else (2 if x < 0 else -2, 0)
            nx_, nz_ = x + dx, z + dz
        x, z = nx_, nz_
        if i % 6 == 5:
            y = min(y + 1, G + 3)
        mat = MAGMA if i % 4 == 3 else (GILDED if i % 7 == 0 else BLACKSTONE)
        fill(v, x, x, G - 2, y - 1, z, z, BASALT)
        v.set(x, y - 1 if False else y - 1, z, mat)
        path.append((x, y, z))
    # finish: a gold platform with a prize
    fx, fz = x, z - 3
    fill(v, fx - 2, fx + 2, G - 2, y - 1, fz - 2, fz + 2, GOLD)
    chest(v, "lava_parkour", fx, y, fz, [("minecraft:diamond", 8), ("minecraft:golden_apple", 2), ("toy:bouncy_ball", 1),
                                        ("blaze:lucky_block", 2)])
    v.set(fx + 1, y, fz, LUCKY)
    spot(v, "lava_parkour", 0, G + 1, 18)
    sx_, sz_ = v.to_world(0, 21)
    walk_path(w, [(sx_, sz_), (sx_, -212), (3, -212)], POLISHED_BLACKSTONE)

# ---------------------------------------------------------------- Millionaire Mansion
def car(v, x, z, color, along_x=True):
    """A little block car: body, glass, black wheels, headlights."""
    L, W = (5, 3)
    for i in range(L):
        for j in range(W):
            px, pz = (x + i, z + j) if along_x else (x + j, z + i)
            v.set(px, G + 1, pz, cc(color))
            if 1 <= i <= 3:
                v.set(px, G + 2, pz, sglass("light_blue") if i != 2 else cc(color))
    for i in (0, L - 1):
        for j in (-1, W):
            px, pz = (x + i, z + j) if along_x else (x + j, z + i)
            v.set(px, G + 1, pz, cc("black"))
    hx, hz = (x + L - 1, z) if along_x else (x, z + L - 1)
    v.set(hx, G + 1, hz, SEA_LANTERN)
    v.set(hx + (0 if along_x else W - 1), G + 1, hz + (W - 1 if along_x else 0), SEA_LANTERN)

def mansion(w):
    v = View(w, 205, -205, "mansion.", 0)
    clear_box(v, -52, 52, -58, 64, ground=GRASS)
    # driveway loop with a fountain
    for a in range(-14, 15):
        for c in range(18, 46):
            d = math.hypot(a, c - 32)
            if 8 <= d <= 12.5:
                v.set(a, G, c, SMOOTH_STONE)
    for z in range(44, 64):
        for x in range(-2, 3):
            v.set(x, G, z, SMOOTH_STONE if abs(x) < 2 else GOLD)
    for a in range(-6, 7):
        for c in range(-6, 7):
            d = math.hypot(a, c)
            if d <= 5:
                v.set(a, G, 32 + c, WATER); v.set(a, G - 1, 32 + c, QUARTZ)
            elif d <= 6.2:
                v.set(a, G + 1, 32 + c, QUARTZ)
    fill(v, 0, 0, G + 1, G + 5, 32, 32, QPILLAR)
    v.set(0, G + 6, 32, GOLD)
    for x, z in ((-1, 32), (1, 32), (0, 31), (0, 33)):
        v.set(x, G + 5, z, sglass("light_blue"))
    for x in range(-12, 13, 4):
        for z in (17,):
            if abs(x) > 2:
                lamp(v, x, G + 1, z, 3, QPILLAR, SEA_LANTERN)
    # the mansion: 3 floors of white quartz and glass, gold trim
    MX0, MX1, MZ0, MZ1 = -26, 26, -14, 12
    FL = [G, G + 6, G + 12, G + 18]
    shell(v, MX0, MX1, G, FL[3], MZ0, MZ1, QUARTZ, SMOOTH_QUARTZ, QUARTZ)
    for f in FL[1:3]:
        fill(v, MX0 + 1, MX1 - 1, f, f, MZ0 + 1, MZ1 - 1, SMOOTH_QUARTZ)
    for f in FL[1:]:
        for x in range(MX0, MX1 + 1):
            v.set(x, f, MZ0, GOLD); v.set(x, f, MZ1, GOLD)
        for z in range(MZ0, MZ1 + 1):
            v.set(MX0, f, z, GOLD); v.set(MX1, f, z, GOLD)
    for f in FL[:3]:
        windows(v, MX0, MX1, MZ0, MZ1, f + 2, f + 4, GLASS, 2)
    for x in range(MX0, MX1 + 1, 4):
        fill(v, x, x, G + 1, FL[3] - 1, MZ1, MZ1, QPILLAR)
    # grand entrance: 5 wide, columns and a balcony
    fill(v, -2, 2, G + 1, G + 4, MZ1, MZ1, AIR)
    for x in (-4, 4):
        fill(v, x, x, G + 1, G + 11, MZ1 + 3, MZ1 + 3, QPILLAR)
    fill(v, -5, 5, G + 12, G + 12, MZ1 + 1, MZ1 + 4, QUARTZ)
    for x in range(-5, 6):
        v.set(x, G + 13, MZ1 + 4, P.IRON_BARS)
    fill(v, -1, 1, FL[2] + 1, FL[2] + 3, MZ1, MZ1, AIR)
    for z in range(MZ1 + 1, MZ1 + 5):
        for x in range(-3, 4):
            v.set(x, G, z, carpet("red") if False else SMOOTH_QUARTZ)
            v.set(x, G + 1, z, carpet("red")) if abs(x) <= 1 else None
    # inside, ground floor: hall with a double staircase, living room, kitchen, dining
    for z in range(MZ0 + 1, MZ1):
        for x in (-1, 0, 1):
            v.set(x, G + 1, z, carpet("red"))
    for f in FL[:3]:
        for x in (-12, 12):
            fill(v, x, x, f + 1, f + 5, MZ0 + 1, MZ1 - 1, QUARTZ)
            fill(v, x, x, f + 1, f + 3, -1, 1, AIR)
        for x in (-6, 6, -19, 19):
            v.set(x, f + 5, -1, HANG_LANTERN)
    stair_run(v, -10, 4, G + 1, 5, 3, QSTAIRS, 2, 5)
    stair_run(v, 9, 4, G + 1, 5, 3, QSTAIRS, 2, 5)
    fill(v, -10, -9, FL[1], FL[1], -1, 4, AIR)
    fill(v, 9, 10, FL[1], FL[1], -1, 4, AIR)
    stair_run(v, -10, -6, FL[1] + 1, 5, 2, QSTAIRS, 2, 5)
    fill(v, -10, -9, FL[2], FL[2], -6, -1, AIR)
    # chandelier in the hall
    for k in range(3):
        v.set(0, FL[1] - 1 - k, 0, CHAIN if k < 2 else GOLD)
    for a, c in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        v.set(a, FL[1] - 3, c, END_ROD)
    # west: living room with a big TV and sofas
    tv(v, -24, -16, G + 1, MZ0 + 1, "light_blue")
    sofa(v, -23, -17, G + 1, -2, "white", 3)
    rug(v, -24, -15, G + 1, -9, -4, ["white", "light_gray"])
    v.set(-20, G + 1, -6, OAK_FENCE); v.set(-20, G + 2, -6, carpet("white"))
    # east: kitchen and dining
    for x in range(15, 25):
        v.set(x, G + 1, MZ0 + 1, QUARTZ if x % 3 else IRON_BLOCK)
    fill(v, 24, 25, G + 1, G + 3, MZ0 + 1, MZ0 + 1, IRON_BLOCK)
    for x in range(16, 23):
        table(v, x, G + 1, 0, carpet("white"))
        v.set(x, G + 1, -1, QSTAIRS[2]); v.set(x, G + 1, 1, QSTAIRS[3])
    v.set(19, G + 2, 0, CAKE)
    # second floor: four bedrooms
    for i, (x0, col) in enumerate(((-24, "pink"), (-18, "light_blue"), (14, "lime"), (20, "purple"))):
        v.bed(x0 + 2, FL[1] + 1, MZ0 + 1, 0, BED_COLOR[col])
        rug(v, x0, x0 + 4, FL[1] + 1, MZ0 + 4, MZ0 + 8, [col, "white"])
        chest(v, f"bedroom_{i}", x0 + 3, FL[1] + 1, MZ0 + 1, [("minecraft:emerald", 8), (TOYS[(i * 5) % 20], 1), (TOYS[(i * 5 + 2) % 20], 1)])
    for x in (-18, 18):
        fill(v, x, x, FL[1] + 1, FL[1] + 5, MZ0 + 1, MZ0 + 9, QUARTZ)
        fill(v, x, x, FL[1] + 1, FL[1] + 3, MZ0 + 6, MZ0 + 7, AIR)
    # the vault code painting is in the master bedroom (pink): three colours, left to right
    code = ["red", "lime", "blue"]
    for i, c in enumerate(code):
        fill(v, -25, -25, FL[1] + 3, FL[1] + 4, MZ0 + 3 + i * 2, MZ0 + 4 + i * 2, wool(c))
    fill(v, -25, -25, FL[1] + 2, FL[1] + 2, MZ0 + 2, MZ0 + 9, GOLD); fill(v, -25, -25, FL[1] + 5, FL[1] + 5, MZ0 + 2, MZ0 + 9, GOLD)
    # third floor: cinema (west) and the gold vault (east, behind a fire gate with a colour code)
    tv(v, -24, -14, FL[2] + 1, MZ0 + 1, "white")
    fill(v, -23, -15, FL[2] + 2, FL[2] + 3, MZ0 + 1, MZ0 + 1, cc("white"))
    for row, z in enumerate(range(-6, 8, 3)):
        for x in range(-23, -14):
            v.set(x, FL[2] + 1, z, stairs("dark_oak_stairs")[3])
    fill(v, -24, -13, FL[2] + 4, FL[2] + 4, -7, 9, AIR)
    for x in range(-23, -13, 3):
        v.set(x, FL[2] + 5, 0, blk("end_rod", facing_direction=0))
    VX0 = 15
    fill(v, VX0, MX1 - 1, FL[2] + 1, FL[2] + 5, MZ0 + 1, -2, GOLD)
    fill(v, VX0 + 1, MX1 - 2, FL[2] + 1, FL[2] + 4, MZ0 + 2, -3, AIR)
    fill(v, VX0 + 1, MX1 - 2, FL[2], FL[2], MZ0 + 2, -3, GOLD)
    gate = gate_box(v, 19, 21, FL[2] + 1, FL[2] + 3, -2, -2)
    for x in range(VX0 + 2, MX1 - 2, 2):
        v.set(x, FL[2] + 1, MZ0 + 2, GOLD); v.set(x, FL[2] + 2, MZ0 + 2, GOLD)
    chest(v, "vault", 20, FL[2] + 1, MZ0 + 3, [("minecraft:gold_block", 16), ("minecraft:diamond_block", 8), ("minecraft:emerald_block", 8),
                                              ("minecraft:netherite_ingot", 4), ("minecraft:totem_of_undying", 1), ("blaze:lucky_block", 6)])
    # the code buttons beside the vault door
    btn_cols = ["red", "yellow", "lime", "blue", "purple"]
    buttons = []
    for i, c in enumerate(btn_cols):
        x = 15 + i
        v.set(x, FL[2] + 2, 2, wool(c))
        v.set(x, FL[2] + 2, 1, button(2))          # on the north face of the wool
        buttons.append({"color": c, "pos": wpos(v, x, FL[2] + 2, 1)})
    lamps = [wpos(v, 19 + i, FL[2] + 4, -2) for i in range(3)]
    for i in range(3):
        v.set(19 + i, FL[2] + 4, -2, QUARTZ)
    fill(v, 14, 24, FL[2] + 1, FL[2] + 4, 3, 3, QUARTZ)
    fill(v, 14, 24, FL[2] + 1, FL[2] + 1, 2, 2, AIR)
    for x in range(15, 20):
        v.set(x, FL[2] + 2, 2, wool(btn_cols[x - 15]))
    puzzle_reg(w, "mansion_vault", kind="sequence", gate=gate, code=code, buttons=buttons, lamps=lamps, lampOff="minecraft:quartz_block",
               area=[wpos(v, 14, FL[2], -6), wpos(v, 26, FL[2] + 6, 6)])
    # rooftop helipad
    disk(v, 0, FL[3], -2, 9, cc("gray"))
    for a in range(-3, 4):
        v.set(a, FL[3], -2 + 3, cc("yellow")); v.set(a, FL[3], -2 - 3, cc("yellow"))
    fill(v, -3, -3, FL[3], FL[3], -5, 1, cc("yellow")); fill(v, 3, 3, FL[3], FL[3], -5, 1, cc("yellow"))
    fill(v, -3, 3, FL[3], FL[3], -2, -2, cc("yellow"))
    for x in range(MX0, MX1 + 1):
        v.set(x, FL[3] + 1, MZ0, P.IRON_BARS); v.set(x, FL[3] + 1, MZ1, P.IRON_BARS)
    ladder(v, 24, FL[2] + 1, FL[3] - 1, MZ1 - 1, 2)
    fill(v, 24, 24, FL[3], FL[3], MZ1 - 1, MZ1 - 1, AIR)
    # a helicopter made of blocks
    hx, hz = 14, -6
    fill(v, hx - 2, hx + 2, FL[3] + 1, FL[3] + 3, hz - 1, hz + 1, cc("red"))
    fill(v, hx - 1, hx + 1, FL[3] + 2, FL[3] + 2, hz - 2, hz + 2, sglass("light_blue"))
    fill(v, hx + 3, hx + 7, FL[3] + 2, FL[3] + 2, hz, hz, cc("red"))
    v.set(hx + 7, FL[3] + 3, hz, cc("red"))
    fill(v, hx, hx, FL[3] + 4, FL[3] + 4, hz, hz, IRON_BLOCK)
    fill(v, hx - 5, hx + 5, FL[3] + 5, FL[3] + 5, hz, hz, cc("black"))
    fill(v, hx, hx, FL[3] + 5, FL[3] + 5, hz - 5, hz + 5, cc("black"))
    fill(v, hx - 2, hx + 2, FL[3], FL[3], hz - 2, hz - 2, IRON_BLOCK)
    # garage wing with cars
    shell(v, 27, 44, G, G + 6, -10, 10, QUARTZ, SMOOTH_STONE, QUARTZ)
    fill(v, 28, 43, G + 1, G + 4, 10, 10, AIR)
    fill(v, 27, 27, G + 1, G + 3, -1, 1, AIR)
    for i, col in enumerate(("red", "yellow", "lime")):
        car(v, 29 + i * 5, -2, col, False)
    # back garden: pool with diving board, pool house with the secret bunker
    PZ0, PZ1, PX0, PX1 = -44, -22, -18, 18
    fill(v, PX0 - 2, PX1 + 2, G, G, PZ0 - 2, PZ1 + 2, SMOOTH_QUARTZ)
    fill(v, PX0, PX1, G - 4, G, PZ0, PZ1, WATER)
    fill(v, PX0 - 1, PX1 + 1, G - 5, G - 5, PZ0 - 1, PZ1 + 1, cc("light_blue"))
    for x in (PX0 - 1, PX1 + 1):
        fill(v, x, x, G - 4, G - 1, PZ0 - 1, PZ1 + 1, cc("light_blue"))
    for z in (PZ0 - 1, PZ1 + 1):
        fill(v, PX0 - 1, PX1 + 1, G - 4, G - 1, z, z, cc("light_blue"))
    for x in range(PX0, PX1 + 1, 4):
        v.set(x, G - 4, (PZ0 + PZ1) // 2, SEA_LANTERN)
    fill(v, 0, 0, G + 1, G + 2, PZ1 + 2, PZ1 + 2, QUARTZ)
    fill(v, 0, 0, G + 3, G + 3, PZ1 - 3, PZ1 + 2, QUARTZ)                       # diving board
    for x in (-10, 10):
        for z in (PZ1 + 3, PZ0 - 3):
            v.set(x, G + 1, z, blk("white_wool")); v.set(x, G + 2, z, OAK_FENCE); v.set(x, G + 3, z, wool("yellow"))
    shell(v, 22, 32, G, G + 5, -40, -30, QUARTZ, SMOOTH_STONE, QUARTZ)
    fill(v, 22, 22, G + 1, G + 3, -36, -34, AIR)
    windows(v, 22, 32, -40, -30, G + 2, G + 3, GLASS, 3)
    v.set(30, G, -32, TRAPDOOR[(0, False)])
    ladder(v, 30, G - 9, G - 1, -32, 2)
    fill(v, 30, 30, G - 9, G, -33, -33, STONE)
    shell(v, 23, 37, G - 14, G - 8, -31, -20, IRON_BLOCK, SMOOTH_STONE, IRON_BLOCK)
    fill(v, 30, 30, G - 9, G - 8, -31, -31, AIR)
    fill(v, 29, 31, G - 10, G - 8, -32, -31, AIR)
    ladder(v, 30, G - 13, G - 9, -31, 3) if False else None
    fill(v, 30, 30, G - 13, G - 8, -30, -30, AIR)
    ladder(v, 30, G - 13, G - 8, -30, 3)
    fill(v, 30, 30, G - 13, G - 8, -31, -31, IRON_BLOCK)
    fill(v, 24, 36, G - 13, G - 13, -21, -21, GOLD)
    for x in range(24, 37, 2):
        v.set(x, G - 12, -21, GOLD)
    for i, x in enumerate((25, 27, 33, 35)):
        chest(v, f"bunker_{i}", x, G - 13, -29, [("minecraft:gold_ingot", 32), ("minecraft:emerald", 16), ("minecraft:diamond", 4)])
    tv(v, 26, 34, G - 13, -21, "lime")
    for x in (26, 34):
        v.set(x, G - 9, -25, SEA_LANTERN)
    # hedges round the garden
    for x in range(-50, 51):
        for z in (-56, 62):
            if abs(x) > 3:
                fill(v, x, x, G + 1, G + 2, z, z, OAK_LEAVES)
    for z in range(-56, 63):
        for x in (-50, 50):
            fill(v, x, x, G + 1, G + 2, z, z, OAK_LEAVES)
    spot(v, "mansion_door", 0, G + 1, MZ1 + 6)
    spot(v, "pool", 0, G + 1, PZ1 + 4)

# ---------------------------------------------------------------- Ice Land
def ice_land(w):
    v = zone_view(w, "ice")
    # igloo with a secret basement
    clear_box(v, -14, 14, -2, 26, ground=SNOW)
    for a in range(-8, 9):
        for b in range(0, 9):
            for c in range(-8, 9):
                d = math.sqrt(a * a + (b * 1.15) ** 2 + c * c)
                if 6.8 <= d <= 8:
                    v.set(a, G + 1 + b, c + 12, SNOW)
                elif d < 6.8:
                    v.set(a, G + 1 + b, c + 12, AIR)
    for z in range(19, 24):
        fill(v, -2, 2, G + 1, G + 4, z, z, SNOW)
        fill(v, -1, 1, G + 1, G + 3, z, z, AIR)
    fill(v, -6, 6, G, G, 6, 18, blk("white_carpet") if False else SNOW)
    rug(v, -4, 4, G + 1, 9, 15, ["light_blue", "white"])
    v.bed(-5, G + 1, 10, 0, BED_COLOR["light_blue"])
    v.set(5, G + 1, 10, FURNACE); v.set(5, G + 1, 12, CRAFTING)
    v.set(0, G + 6, 12, SEA_LANTERN)
    v.set(4, G, 15, TRAPDOOR[(2, False)])
    v.set(4, G + 1, 15, AIR)
    fill(v, 4, 4, G - 12, G - 1, 15, 15, AIR)
    ladder(v, 4, G - 12, G - 1, 15, 2)
    fill(v, 4, 4, G - 12, G, 14, 14, STONE_BRICKS)
    shell(v, -4, 12, G - 17, G - 11, 16, 28, STONE_BRICKS, PACKED_ICE, STONE_BRICKS)
    fill(v, 4, 4, G - 12, G - 11, 16, 16, AIR)
    for x in range(-3, 12, 3):
        v.set(x, G - 12, 27, BLUE_ICE); v.set(x, G - 11, 20, SEA_LANTERN)
    for x in (-3, -1):
        v.set(x, G - 16, 17, blk("brewing_stand", brewing_stand_slot_a_bit=False, brewing_stand_slot_b_bit=False, brewing_stand_slot_c_bit=False))
    chest(v, "igloo_secret", 10, G - 16, 22, [("minecraft:diamond", 12), ("minecraft:blue_ice", 16), ("minecraft:snowball", 16),
                                              ("toy:plush_bunny", 1), ("blaze:lucky_block", 3)], "west")
    gaming_desk(v, 0, G - 16, 27, True, "light_blue")
    spot(v, "igloo", 0, G + 1, 24)
    # ice parkour tower: a spiral of ice blocks round a pillar, prize at the top
    tv_ = View(w, *v.to_world(-40, -30), "ice_tower.", 0)
    clear_box(tv_, -10, 10, -10, 10, ground=SNOW)
    fill(tv_, -1, 1, G + 1, G + 34, -1, 1, PACKED_ICE)
    y = G + 1
    k = 0
    while y < G + 33:
        a = k * 0.62
        x, z = int(round(math.cos(a) * 4)), int(round(math.sin(a) * 4))
        tv_.set(x, y, z, BLUE_ICE if k % 3 == 0 else PACKED_ICE)
        tv_.set(x, y - 1, z, SNOW) if y > G + 1 else None
        k += 1
        y += 1 if k % 2 else 0
    fill(tv_, -4, 4, G + 35, G + 35, -4, 4, PACKED_ICE)
    for a in range(-4, 5):
        for c in (-4, 4):
            tv_.set(a, G + 36, c, SPRUCE_FENCE); tv_.set(c, G + 36, a, SPRUCE_FENCE)
    chest(tv_, "ice_tower", 0, G + 36, 0, [("minecraft:diamond", 10), ("minecraft:elytra", 1), ("toy:kite", 1), ("blaze:lucky_block", 3)])
    tv_.set(2, G + 36, 2, LUCKY)
    tv_.set(0, G + 37, 3, SEA_LANTERN)
    spot(tv_, "ice_tower", 0, G + 1, 8)
    # snow fort with snowmen
    fv = View(w, *v.to_world(40, -24), "snow_fort.", 0)
    clear_box(fv, -12, 12, -12, 12, ground=SNOW)
    for a in range(-9, 10):
        for c in (-9, 9):
            fill(fv, a, a, G + 1, G + 3, c, c, SNOW); fill(fv, c, c, G + 1, G + 3, a, a, SNOW)
            if a % 2 == 0:
                fv.set(a, G + 4, c, SNOW); fv.set(c, G + 4, a, SNOW)
    fill(fv, -1, 1, G + 1, G + 3, 9, 9, AIR)
    for x, z in ((-5, -5), (5, -5), (0, 4)):
        P.snowman(fv, x, G + 1, z)
    chest(fv, "snow_fort", 0, G + 1, -7, [("minecraft:snowball", 16), ("minecraft:snowball", 16), ("minecraft:carved_pumpkin", 2),
                                          ("toy:balloon", 1)])
    # frozen lake
    lv_ = View(w, *v.to_world(0, -48), "ice_lake.", 0)
    for a in range(-18, 19):
        for c in range(-14, 15):
            if (a / 18) ** 2 + (c / 14) ** 2 <= 1:
                lv_.set(a, G, c, ICE if (a + c) % 5 else PACKED_ICE)
                fill(lv_, a, a, G + 1, G + 3, c, c, AIR)
                lv_.set(a, G - 1, c, WATER)
    lv_.protect(-18, 18, -14, 14)
    walk_path(w, [v.to_world(0, 26), v.to_world(0, 70)], SPRUCE_PLANKS, 3)
    walk_path(w, [v.to_world(0, 40), v.to_world(-40, 40), v.to_world(-40, -20)], PACKED_ICE, 3)
    walk_path(w, [v.to_world(0, 40), v.to_world(40, 40), v.to_world(40, -14)], PACKED_ICE, 3)

# ---------------------------------------------------------------- Ocean
def ocean(w):
    v = zone_view(w, "ocean")       # front faces north; lake centre is the view origin
    gz = ZONE_GATE["ocean"]
    # beach house / dock on the north shore
    dz = gz - 10
    clear_box(v, -9, 9, dz - 8, dz + 8, ground=SAND)
    shell(v, -6, 6, G, G + 5, dz - 5, dz + 5, BIRCH_PLANKS, BIRCH_PLANKS, None)
    gable_roof(v, -6, 6, dz - 5, dz + 5, G + 6, stairs("dark_prismarine_stairs"), DARK_PRISMARINE)
    windows(v, -6, 6, dz - 5, dz + 5, G + 2, G + 3, GLASS, 3)
    fill(v, -1, 1, G + 1, G + 3, dz + 5, dz + 5, AIR)
    chest(v, "dock", 5, G + 1, dz + 4, [("minecraft:oak_boat", 2), ("minecraft:fishing_rod", 2), ("minecraft:cod", 8),
                                        ("minecraft:turtle_helmet", 1), ("minecraft:potion", 1)], "west")
    # stairs down to the tunnel
    TY = G - 10
    for i in range(13):
        fill(v, -1, 1, G - i, G - i, dz + 2 - i, dz + 2 - i, PRISMARINE_BRICKS)
        fill(v, -1, 1, G - i + 1, G - i + 4, dz + 2 - i, dz + 2 - i, AIR)
        fill(v, -1, 1, G - i + 1, G - i + 1, dz + 2 - i, dz + 2 - i, stairs("prismarine_brick_stairs")[2])
        for x in (-2, 2):
            fill(v, x, x, G - i, G - i + 5, dz + 2 - i, dz + 2 - i, PRISMARINE_BRICKS)
        if G - i + 5 <= G:
            fill(v, -2, 2, G - i + 5, G - i + 5, dz + 2 - i, dz + 2 - i, PRISMARINE_BRICKS)
    # glass tunnel out under the lake to the base
    base_z = 18
    for z in range(base_z + 10, dz - 10):
        fill(v, -2, 2, TY - 1, TY + 3, z, z, GLASS)
        fill(v, -1, 1, TY, TY + 2, z, z, AIR)
        fill(v, -1, 1, TY - 1, TY - 1, z, z, SEA_LANTERN if z % 4 == 0 else PRISMARINE_BRICKS)
    # the underwater base: a glass dome with a floor and rooms
    R = 12
    by = TY - 1
    for a in range(-R, R + 1):
        for b in range(-2, R + 1):
            for c in range(-R, R + 1):
                d = math.sqrt(a * a + b * b + c * c)
                if d <= R:
                    v.set(a, by + b, base_z + c, GLASS if d > R - 1 or b == -2 else AIR)
                    if b == -1 and d <= R - 1:
                        v.set(a, by + b, base_z + c, PRISMARINE_BRICKS if (a + c) % 6 else SEA_LANTERN)
    fill(v, -1, 1, TY, TY + 2, base_z + R - 1, base_z + R + 1, AIR)
    fill(v, -1, 1, TY - 1, TY - 1, base_z + R - 1, base_z + R + 1, PRISMARINE_BRICKS)
    v.set(0, by + R - 1, base_z, SEA_LANTERN)
    v.bed(-6, TY, base_z - 6, 0, BED_COLOR["cyan"])
    v.bed(-4, TY, base_z - 6, 0, BED_COLOR["blue"])
    v.set(6, TY, base_z - 6, blk("conduit"))
    chest(v, "underwater", 6, TY, base_z, [("minecraft:trident", 1), ("minecraft:heart_of_the_sea", 1), ("minecraft:nautilus_shell", 4),
                                          ("minecraft:prismarine_shard", 16), ("toy:squishy_donut", 1), ("blaze:lucky_block", 3)], "west")
    rug(v, -4, 4, TY, base_z - 3, base_z + 3, ["cyan", "light_blue", "blue"])
    gaming_desk(v, -8, TY, base_z + 2, False, "cyan")
    spot(v, "dock", 0, G + 1, dz + 8)
    spot(v, "underwater_base", 0, TY, base_z)
    # treasure island with palm trees and a chest buried under the red X
    iv = View(w, *v.to_world(-34, -30), "island.", 0)
    for a in range(-11, 12):
        for c in range(-11, 12):
            d = math.hypot(a, c)
            if d <= 10:
                top = G + (1 if d < 6 else 0)
                fill(iv, a, a, G - 14, top, c, c, SAND)
                fill(iv, a, a, top + 1, top + 6, c, c, AIR)
    iv.protect(-11, 11, -11, 11)
    for a, c in ((-1, -1), (0, 0), (1, 1), (1, -1), (-1, 1)):
        iv.set(a, G + 1, c, wool("red"))
    chest(iv, "buried_treasure", 0, G - 1, 0, [("minecraft:diamond", 16), ("minecraft:gold_ingot", 32), ("minecraft:emerald", 16),
                                              ("minecraft:heart_of_the_sea", 1), ("blaze:lucky_block", 4)])
    for px_, pz_ in ((-5, 3), (4, -5), (5, 4)):
        palm_tree(iv, px_, G + 2, pz_)
    # sea floor: kelp, seagrass, pickles
    rng = random.Random(w.seed + 23)
    cx, cz = zone_center("ocean")
    for _ in range(1400):
        x, z = cx + rng.randint(-LAKE_R, LAKE_R), cz + rng.randint(-LAKE_R, LAKE_R)
        i, k = x - X0, z - Z0
        if not (0 <= i < SX and 0 <= k < SZ) or not w.lake[i, k] or w.no_plant[i, k]:
            continue
        t = int(w.height[i, k])
        if w.get(x, t + 1, z) != WATER:
            continue
        r_ = rng.random()
        if r_ < 0.35 and G - t > 5:
            for y in range(t + 1, min(G - 1, t + rng.randint(3, 9))):
                w.set(x, y, z, KELP)
        elif r_ < 0.85:
            w.set(x, t + 1, z, SEAGRASS)
        else:
            w.set(x, t + 1, z, SEA_PICKLE)

def palm_tree(v, x, y, z, h=None):
    rng = v.rng
    h = h or rng.randint(6, 9)
    lean = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
    px, pz = x, z
    for k in range(h):
        if k in (h // 2, h - 2):
            px, pz = px + lean[0], pz + lean[1]
        v.set(px, y + k, pz, JUNGLE_LOG)
    ty = y + h
    v.set(px, ty, pz, JUNGLE_LEAVES)
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        for s_ in range(1, 4):
            v.set(px + dx * s_, ty - (1 if s_ == 3 else 0), pz + dz * s_, JUNGLE_LEAVES)

# ---------------------------------------------------------------- Puzzle Park
def escape_room(w):
    """Three puzzle rooms in a row, each closed by a fire gate, then the prize room.
    Room 1: find the hidden button (the rug is an arrow pointing at it).
    Room 2: press the coloured buttons in the order of the picture on the wall.
    Room 3: flip the levers to match the lamps on the wall."""
    pv = zone_view(w, "puzzle")
    v = View(w, *pv.to_world(0, 30), "escape.", ZONES["puzzle"][1])
    clear_box(v, -12, 12, -14, 36, ground=GRASS)
    # building: entrance hall z 24..32, rooms at z 14..22, 4..12, -6..2, prize -14..-8
    X0_, X1_ = -8, 8
    shell(v, X0_, X1_, G, G + 7, -14, 32, cc("purple"), SMOOTH_STONE, cc("black"))
    for x in range(X0_, X1_ + 1):
        v.set(x, G + 7, 32, cc(RAINBOW6[(x + 8) % 6]))
    fill(v, -1, 1, G + 1, G + 3, 32, 32, AIR)
    for z in (23, 13, 3, -7):
        fill(v, X0_ + 1, X1_ - 1, G + 1, G + 6, z, z, cc("purple"))
    for x in range(X0_ + 1, X1_):
        for z in range(-13, 32):
            if v.get(x, G, z) == SMOOTH_STONE:
                v.set(x, G, z, cc("white") if (x + z) % 2 else cc("light_gray"))
    for z in (28, 18, 8, -2, -11):
        v.set(0, G + 6, z, SEA_LANTERN)
    # entrance hall: a big question mark made of blocks
    pixel_art(v, -2, G + 2, 31, ["XXX", "  X", " XX", "   ", " X "], {"X": cc("yellow")})
    fill(v, -1, 1, G + 1, G + 3, 23, 23, AIR)
    # ROOM 1 (z 14..22): the hidden button
    for x in (X0_ + 1, X1_ - 1):
        fill(v, x, x, G + 1, G + 3, 15, 21, BOOKSHELF)
    v.set(-5, G + 1, 15, BARREL)
    v.set(-5, G + 2, 15, FLOWER_POT)
    v.set(-4, G + 1, 15, button(5))        # on the east side of the barrel, low in the back corner
    arrow = ["   X   ", "  XXX  ", " XXXXX ", "   X   ", "   X   ", "   X   "]
    for r_, row in enumerate(arrow):
        for c_, ch in enumerate(row):
            if ch == "X":
                v.set(-3 + c_ - 2, G + 1, 16 + r_, carpet("red"))
    for x in range(-3, 4):
        if v.get(x, G + 1, 19) == AIR:
            v.set(x, G + 1, 19, carpet("white"))
    v.set(3, G + 1, 20, OAK_FENCE); v.set(3, G + 2, 20, carpet("green"))
    g1 = gate_box(v, -1, 1, G + 1, G + 3, 13, 13)
    puzzle_reg(w, "escape_1", kind="button", gate=g1, buttons=[{"pos": wpos(v, -4, G + 1, 15)}], lamps=[],
               area=[wpos(v, X0_, G, 13), wpos(v, X1_, G + 7, 23)])
    # ROOM 2 (z 4..12): colour order
    code = ["red", "yellow", "blue"]
    for i, c in enumerate(code):
        fill(v, -5 + i * 4, -3 + i * 4, G + 3, G + 5, 4, 4, wool(c))
    for i in range(3):
        v.set(-4 + i * 4, G + 2, 4, cc("black"))
    cols = ["blue", "red", "lime", "yellow", "purple"]
    buttons = []
    for i, c in enumerate(cols):
        z = 5 + i + (i > 1)
        v.set(X0_ + 1, G + 2, z, wool(c))
        v.set(X0_ + 2, G + 2, z, button(5))
        buttons.append({"color": c, "pos": wpos(v, X0_ + 2, G + 2, z)})
    lamps = [wpos(v, -4 + i * 4, G + 2, 4) for i in range(3)]
    g2 = gate_box(v, -1, 1, G + 1, G + 3, 3, 3)
    puzzle_reg(w, "escape_2", kind="sequence", gate=g2, code=code, buttons=buttons, lamps=lamps, lampOff="minecraft:black_concrete",
               area=[wpos(v, X0_, G, 3), wpos(v, X1_, G + 7, 13)])
    # ROOM 3 (z -6..2): match the lamps with the levers
    pattern = [True, False, True, True]
    for i, on in enumerate(pattern):
        x = -6 + i * 4
        fill(v, x, x + 1, G + 4, G + 5, -6, -6, GLOWSTONE if on else cc("black"))
        v.set(x, G + 1, -2, cc("gray")) if False else None
    levers = []
    for i in range(4):
        x = -5 + i * 4 - 1
        v.set(x, G + 1, 1, cc("light_gray"))
        v.set(x, G + 1, 0, lever("north"))
        levers.append({"pos": wpos(v, x, G + 1, 0), "want": pattern[i]})
    g3 = gate_box(v, -1, 1, G + 1, G + 3, -7, -7)
    puzzle_reg(w, "escape_3", kind="levers", gate=g3, levers=levers, lamps=[],
               area=[wpos(v, X0_, G, -7), wpos(v, X1_, G + 7, 3)])
    # PRIZE ROOM
    fill(v, X0_ + 1, X1_ - 1, G, G, -13, -8, GOLD)
    chest(v, "escape_prize", 0, G + 1, -12, [("minecraft:diamond", 16), ("minecraft:golden_apple", 4), ("toy:cube_puzzle", 1),
                                            ("toy:confetti_popper", 1), ("minecraft:firework_rocket", 16), ("blaze:lucky_block", 5)])
    for x in (-5, -3, 3, 5):
        v.set(x, G + 1, -12, LUCKY)
    v.set(0, G + 1, -9, GOLD); v.set(0, G + 2, -9, GOLD)        # a trophy
    v.set(-1, G + 3, -9, GOLD); v.set(1, G + 3, -9, GOLD)
    spot(v, "escape_room", 0, G + 1, 34)

def rainbow_parkour(w):
    pv = zone_view(w, "puzzle")
    v = View(w, *pv.to_world(44, 10), "rainbow_parkour.", ZONES["puzzle"][1])
    clear_box(v, -16, 16, -24, 24, ground=GRASS)
    rng = random.Random(w.seed + 29)
    x, z, y = 0, 18, G + 1
    fill(v, -2, 2, G, G, 18, 22, cc("white"))
    n = 0
    for i in range(34):
        dx, dz = rng.choice([(0, -2), (2, -1), (-2, -1), (0, -3), (2, 0), (-2, 0)])
        nx_, nz_ = x + dx, z + dz
        if not (-13 <= nx_ <= 13 and -20 <= nz_ <= 16):
            dx, dz = (-2 if x > 0 else 2, 0) if nz_ < -20 else (0, -2)
            nx_, nz_ = x + dx, z + dz
        if nz_ < -20:
            break
        x, z = nx_, nz_
        if i % 5 == 4:
            y += 1
        fill(v, x, x, G + 1, y - 1, z, z, cc("white"))
        v.set(x, y, z, wool(RAINBOW6[i % 6]))
        n += 1
    fill(v, x - 2, x + 2, G + 1, y, z - 4, z - 2, cc("white"))
    fill(v, x - 2, x + 2, y, y, z - 4, z - 2, GOLD)
    chest(v, "rainbow_parkour", x, y + 1, z - 3, [("minecraft:diamond", 6), ("toy:pop_it", 1), ("toy:squishy_cat", 1),
                                                  ("blaze:lucky_block", 2)])
    spot(v, "rainbow_parkour", 0, G + 1, 22)

def hedge_maze(w):
    pv = zone_view(w, "puzzle")
    v = View(w, *pv.to_world(-44, 10), "maze.", ZONES["puzzle"][1])
    N = 11                                    # cells; walls every 2 blocks -> 23x23
    clear_box(v, -15, 15, -15, 15, ground=GRASS)
    rng = random.Random(w.seed + 31)
    seen = {(0, 0)}
    stack = [(0, 0)]
    open_ = set()
    while stack:
        cx_, cz_ = stack[-1]
        nb = [(cx_ + a, cz_ + c) for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= cx_ + a < N and 0 <= cz_ + c < N
              and (cx_ + a, cz_ + c) not in seen]
        if not nb:
            stack.pop()
            continue
        n_ = rng.choice(nb)
        open_.add(frozenset(((cx_, cz_), n_)))
        seen.add(n_)
        stack.append(n_)
    def bx(c): return -11 + c * 2
    for a in range(-11, 12):
        for c in range(-11, 12):
            fill(v, a, a, G + 1, G + 3, c, c, OAK_LEAVES)
    for i in range(N):
        for k in range(N):
            fill(v, bx(i), bx(i), G + 1, G + 3, bx(k), bx(k), AIR)
            if frozenset(((i, k), (i + 1, k))) in open_:
                fill(v, bx(i) + 1, bx(i) + 1, G + 1, G + 3, bx(k), bx(k), AIR)
            if frozenset(((i, k), (i, k + 1))) in open_:
                fill(v, bx(i), bx(i), G + 1, G + 3, bx(k) + 1, bx(k) + 1, AIR)
    fill(v, bx(5), bx(5), G + 1, G + 3, 11, 11, AIR)          # entrance (front)
    fill(v, bx(5), bx(5), G + 1, G + 3, -11, -11, AIR)        # exit (back)
    c = bx(5)
    fill(v, c - 1, c + 1, G + 1, G + 3, c - 1, c + 1, AIR) if False else None
    chest(v, "maze", bx(5), G + 1, bx(5), [("minecraft:diamond", 4), ("toy:squishy_strawberry", 1), ("blaze:lucky_block", 1)])
    for i in range(0, N, 3):
        for k in range(0, N, 3):
            if (i, k) != (5, 5):
                v.set(bx(i), G + 4, bx(k) + 1, LANTERN) if v.get(bx(i), G + 3, bx(k) + 1) == OAK_LEAVES else None
    spot(v, "maze", 0, G + 1, 14)

def puzzle_paths(w):
    pv = zone_view(w, "puzzle")
    walk_path(w, [pv.to_world(0, 78), pv.to_world(0, 66)], cc("white"), 3)
    walk_path(w, [pv.to_world(-44, 60), pv.to_world(44, 60)], cc("white"), 3)
    for xx in (-44, 44):
        walk_path(w, [pv.to_world(xx, 60), pv.to_world(xx, 34 if xx > 0 else 26)], cc("white"), 3)

# ---------------------------------------------------------------- Desert
def pyramid(w):
    """Find the four gold buttons in the pyramid to open the tomb under the middle."""
    v = zone_view(w, "desert")
    clear_box(v, -26, 26, -26, 40, ground=SAND)
    for k in range(22):
        h = 21 - k
        fill(v, -h, h, G + 1 + k, G + 1 + k, -h, h, SANDSTONE if k % 4 else CUT_SANDSTONE)
    v.set(0, G + 23, 0, GOLD)
    # entrance corridor from the front, then the great hall
    fill(v, -1, 1, G + 1, G + 4, 8, 22, AIR)
    fill(v, -2, 2, G + 5, G + 6, 20, 22, CHISELED_SANDSTONE)
    fill(v, -1, 1, G, G, 8, 22, SMOOTH_SANDSTONE)
    for z in range(10, 22, 4):
        v.set(-1, G + 3, z, LANTERN); v.set(1, G + 3, z, LANTERN)
    fill(v, -7, 7, G + 1, G + 7, -7, 7, AIR)
    fill(v, -7, 7, G, G, -7, 7, SMOOTH_SANDSTONE)
    for a in range(-7, 8):
        for c in range(-7, 8):
            if (a + c) % 4 == 0 and abs(a) < 7 and abs(c) < 7:
                v.set(a, G, c, terra("orange"))
    for x, z in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
        fill(v, x, x, G + 1, G + 7, z, z, CHISELED_SANDSTONE)
        v.set(x, G + 4, z + (1 if z < 0 else -1), LANTERN)
    # corridors to three side chambers (west, east, back) and a ladder up to a top chamber
    buttons = []
    def chamber(cx_, cz_, bx_, bz_, face, name):
        fill(v, cx_ - 2, cx_ + 2, G + 1, G + 4, cz_ - 2, cz_ + 2, AIR)
        fill(v, cx_ - 2, cx_ + 2, G, G, cz_ - 2, cz_ + 2, SMOOTH_SANDSTONE)
        v.set(bx_, G + 2, bz_, GOLD)
        bpos = {"west": (bx_ - 1, bz_), "east": (bx_ + 1, bz_), "north": (bx_, bz_ - 1), "south": (bx_, bz_ + 1)}[face]
        v.set(bpos[0], G + 2, bpos[1], button({"west": 4, "east": 5, "north": 2, "south": 3}[face]))
        buttons.append({"pos": wpos(v, bpos[0], G + 2, bpos[1])})
        v.set(cx_, G + 4, cz_, LANTERN)
        for _ in range(3):
            v.set(cx_ + v.rng.randint(-2, 2), G + 1, cz_ + v.rng.randint(-2, 2), blk("decorated_pot", direction=0))
    fill(v, -15, -8, G + 1, G + 3, 0, 0, AIR); fill(v, 8, 15, G + 1, G + 3, 0, 0, AIR); fill(v, 0, 0, G + 1, G + 3, -15, -8, AIR)
    fill(v, -1, 1, G + 1, G + 3, -15, -8, AIR)
    chamber(-16, 0, -18, 1, "east", "west")
    chamber(16, 0, 18, -1, "west", "east")
    chamber(0, -16, 1, -18, "south", "back")
    # the top chamber: ladder from the hall up through the ceiling
    fill(v, 4, 4, G + 1, G + 11, 0, 0, AIR)
    ladder(v, 4, G + 1, G + 11, 0, 5) if False else None
    fill(v, 5, 5, G + 1, G + 11, 0, 0, SANDSTONE)
    ladder(v, 4, G + 1, G + 11, 0, 4)
    fill(v, 1, 5, G + 12, G + 14, -2, 2, AIR)
    fill(v, 1, 5, G + 11, G + 11, -2, 2, SMOOTH_SANDSTONE)
    fill(v, 4, 4, G + 11, G + 11, 0, 0, AIR)
    v.set(2, G + 13, -3, GOLD); v.set(2, G + 13, -2, button(3)); buttons.append({"pos": wpos(v, 2, G + 13, -2)})
    v.set(3, G + 14, 0, LANTERN)
    # the tomb: stairs down from the back of the hall, a landing, then a fire gate into the tomb
    for i in range(6):
        fill(v, -1, 1, G - i, G - i, -6 + i, -6 + i, SANDSTONE_STAIRS[3])
        fill(v, -1, 1, G - i + 1, G - i + 4, -6 + i, -6 + i, AIR)
    fill(v, -1, 1, G - 6, G - 6, 0, 0, SMOOTH_SANDSTONE)
    fill(v, -1, 1, G - 5, G - 2, 0, 0, AIR)
    for x in (-2, 2):
        fill(v, x, x, G - 6, G - 1, -6, 0, SANDSTONE)
    shell(v, -6, 6, G - 7, G - 1, 1, 12, CUT_SANDSTONE, SMOOTH_SANDSTONE, SANDSTONE)
    gate = gate_box(v, -1, 1, G - 5, G - 3, 1, 1)
    for x in range(-5, 6):
        v.set(x, G - 6, 11, GOLD)
    fill(v, -2, 2, G - 6, G - 6, 6, 8, CHISELED_SANDSTONE)          # the sarcophagus
    chest(v, "tomb", 0, G - 5, 7, [("minecraft:golden_apple", 4), ("minecraft:gold_block", 8), ("minecraft:diamond", 12),
                                   ("minecraft:golden_horse_armor", 1), ("toy:plush_dino", 1), ("blaze:lucky_block", 5)], "north")
    for x in (-4, 4):
        v.set(x, G - 6, 4, LUCKY)
        v.set(x, G - 2, 7, LANTERN)
    # four progress lamps on the back wall of the hall (they light up as you find buttons)
    lamps = [wpos(v, -3 + i * 2, G + 6, -8) for i in range(4)]
    for i in range(4):
        v.set(-3 + i * 2, G + 6, -8, CHISELED_SANDSTONE)
    puzzle_reg(w, "pyramid", kind="all_buttons", gate=gate, buttons=buttons, lamps=lamps, lampOff="minecraft:chiseled_sandstone",
               area=[wpos(v, -22, G - 10, -22), wpos(v, 22, G + 22, 22)])
    spot(v, "pyramid_door", 0, G + 1, 26)
    walk_path(w, [v.to_world(0, 68), v.to_world(0, 23)], SMOOTH_SANDSTONE, 3)
    # oasis
    ov = View(w, *v.to_world(42, 26), "oasis.", 0)
    for a in range(-10, 11):
        for c in range(-8, 9):
            d = (a / 10) ** 2 + (c / 8) ** 2
            if d <= 1:
                fill(ov, a, a, G + 1, G + 8, c, c, AIR)
                ov.set(a, G, c, WATER if d < 0.65 else GRASS)
                ov.set(a, G - 1, c, SAND)
                if d < 0.65:
                    ov.set(a, G - 2, c, SAND)
    ov.protect(-10, 10, -8, 8)
    for px_, pz_ in ((-8, 3), (7, -4), (2, 7), (-4, -7)):
        palm_tree(ov, px_, G + 1, pz_)
    spot(ov, "oasis", 0, G + 1, 10)

# ---------------------------------------------------------------- Jungle
def jungle_tree(v, x, y, z, h=None, big=True):
    rng = v.rng
    h = h or rng.randint(16, 24)
    s = 2 if big else 1
    for k in range(h):
        fill(v, x, x + s - 1, y + k, y + k, z, z + s - 1, JUNGLE_LOG)
    cy = y + h
    for k in range(-2, 3):
        rr = (5.5 if big else 3.2) - abs(k) * 1.2
        ri = int(math.ceil(rr))
        for a in range(-ri, ri + s):
            for c in range(-ri, ri + s):
                if (a - (s - 1) / 2) ** 2 + (c - (s - 1) / 2) ** 2 <= rr * rr + rng.uniform(-1, 0.5):
                    v.set(x + a, cy + k, z + c, JUNGLE_LEAVES, only_air=True)
    for _ in range(6):
        a, c = rng.choice([(-1, 0), (s, 0), (0, -1), (0, s)])
        for k in range(rng.randint(3, 9)):
            yy = cy - 2 - k
            face = "e" if a < 0 else "w" if a >= s else "s" if c < 0 else "n"
            if v.get(x + a, yy, z + c) == AIR:
                v.set(x + a, yy, z + c, VINES[face])
    return cy

def treehouses(w):
    v = zone_view(w, "jungle")
    clear_box(v, -34, 34, -32, 34, ground=GRASS)
    TH = G + 14
    trees = {"a": (-18, 2), "b": (18, 2), "c": (0, -20)}
    for key, (tx, tz) in trees.items():
        jungle_tree(v, tx, G + 1, tz, 26)
        # platform round the trunk with a hut on it
        fill(v, tx - 5, tx + 6, TH, TH, tz - 5, tz + 6, JUNGLE_PLANKS)
        for a in range(tx - 5, tx + 7):
            for c in (tz - 5, tz + 6):
                v.set(a, TH + 1, c, JUNGLE_FENCE)
        for c in range(tz - 5, tz + 7):
            for a in (tx - 5, tx + 6):
                v.set(a, TH + 1, c, JUNGLE_FENCE)
        shell(v, tx - 3, tx + 4, TH, TH + 5, tz - 3, tz + 4, JUNGLE_PLANKS, None, None)
        fill(v, tx - 2, tx + 3, TH + 1, TH + 4, tz - 2, tz + 3, AIR)
        fill(v, tx, tx + 1, TH + 1, TH + 4, tz, tz + 1, JUNGLE_LOG)
        for a in range(-4, 6):
            for c in range(-4, 6):
                v.set(tx + a, TH + 6, tz + c, BAMBOO_STEM if False else blk("bamboo_block", pillar_axis="x"))
        windows(v, tx - 3, tx + 4, tz - 3, tz + 4, TH + 2, TH + 3, AIR, 3)
        for fx, fz in ((tx + 4, tz), (tx - 3, tz + 1), (tx, tz + 4), (tx + 1, tz - 3)):
            fill(v, fx, fx, TH + 1, TH + 2, fz, fz, AIR)
        v.set(tx - 2, TH + 4, tz - 2, LANTERN); v.set(tx + 3, TH + 4, tz + 3, LANTERN)
    # beds, chests and fun in the huts
    ax, az = trees["a"]; v.bed(ax - 2, TH + 1, az - 2, 0, BED_COLOR["green"])
    chest(v, "treehouse_a", ax + 3, TH + 1, az + 3, [("minecraft:melon_slice", 16), ("minecraft:cookie", 16), ("toy:yoyo", 1),
                                                    ("toy:jump_rope", 1)], "west")
    bx_, bz_ = trees["b"]; v.bed(bx_ - 2, TH + 1, bz_ - 2, 0, BED_COLOR["lime"])
    chest(v, "treehouse_b", bx_ + 3, TH + 1, bz_ + 3, [("minecraft:cocoa_beans", 8), ("minecraft:bamboo", 16), ("toy:slime_putty", 1),
                                                      ("toy:plush_teddy", 1)], "west")
    cx_, cz_ = trees["c"]
    chest(v, "treehouse_c", cx_ + 3, TH + 1, cz_ + 3, [("minecraft:diamond", 6), ("minecraft:spyglass", 1), ("blaze:lucky_block", 3)], "west")
    v.set(cx_ - 2, TH + 1, cz_ - 2, LUCKY)
    # rope bridges between the platforms
    def bridge(p, q):
        (x1, z1), (x2, z2) = p, q
        n = int(max(abs(x2 - x1), abs(z2 - z1)) * 2)
        for t in np.linspace(0, 1, n):
            x, z = x1 + (x2 - x1) * t, z1 + (z2 - z1) * t
            sag = int(round(math.sin(t * math.pi) * 1.5))
            ux, uz = (z2 - z1), -(x2 - x1)
            L_ = math.hypot(ux, uz)
            ux, uz = ux / L_, uz / L_
            for o in (-1, 0, 1):
                v.set(int(round(x + ux * o)), TH - sag, int(round(z + uz * o)), JUNGLE_PLANKS)
            for o in (-2, 2):
                v.set(int(round(x + ux * o)), TH - sag + 1, int(round(z + uz * o)), JUNGLE_FENCE)
    A, Bp, Cp = (ax + 0.5, az + 0.5), (bx_ + 0.5, bz_ + 0.5), (cx_ + 0.5, cz_ + 0.5)
    bridge((A[0] + 6, A[1]), (Bp[0] - 6, Bp[1]))
    bridge((A[0] + 4, A[1] - 6), (Cp[0] - 6, Cp[1] + 4))
    bridge((Bp[0] - 4, Bp[1] - 6), (Cp[0] + 6, Cp[1] + 4))
    # clear the fences where the bridges land
    for (px_, pz_) in ((ax + 6, az), (bx_ - 5, bz_), (ax + 4, az - 5), (bx_ - 4, bz_ - 5), (cx_ - 5, cz_ + 4), (cx_ + 6, cz_ + 4)):
        for o in (-1, 0, 1):
            v.set(px_, TH + 1, pz_ + o, AIR); v.set(px_ + o, TH + 1, pz_, AIR)
    # a ladder up the first tree (on its front side) and a spiral stair round tree b
    ladder(v, ax, G + 1, TH, az + 2, 3)
    fill(v, ax, ax, TH, TH + 1, az + 2, az + 2, AIR)
    v.set(ax, TH, az + 2, LADDERS[3])
    y = G + 1
    k = 0
    while y < TH:
        ang = k * 0.5
        x = int(round(bx_ + 0.5 + math.cos(ang) * 3.6))
        z = int(round(bz_ + 0.5 + math.sin(ang) * 3.6))
        v.set(x, y, z, JUNGLE_PLANKS)
        fill(v, x, x, y + 1, y + 3, z, z, AIR)
        k += 1
        if k % 2 == 0:
            y += 1
    spot(v, "treehouses", 0, G + 1, 14)
    walk_path(w, [v.to_world(0, 74), v.to_world(0, 14)], COARSE, 3)

def jungle_temple(w):
    """Flip the three hidden levers to open the treasure room."""
    jv = zone_view(w, "jungle")
    v = View(w, *jv.to_world(0, -58), "temple.", ZONES["jungle"][1])
    clear_box(v, -18, 18, -18, 22, ground=GRASS)
    for k in range(5):
        h = 14 - k * 2
        mat = [MOSSY_COBBLE, COBBLE, MOSSY_BRICKS, STONE_BRICKS]
        for a in range(-h, h + 1):
            for c in range(-h, h + 1):
                for y in range(G + 1 + k * 3, G + 4 + k * 3):
                    v.set(a, y, c, mat[(a * 3 + c + y) % 4])
    fill(v, -2, 2, G + 16, G + 18, -2, 2, MOSSY_BRICKS)
    v.set(0, G + 19, 0, VERDANT)
    # front stairs up the steps (decoration) and a door into the inside
    fill(v, -10, 10, G + 1, G + 6, -10, 10, AIR)
    fill(v, -10, 10, G, G, -10, 10, MOSSY_BRICKS)
    fill(v, -1, 1, G + 1, G + 4, 10, 14, AIR)
    for x, z in ((-7, -7), (7, -7), (-7, 7), (7, 7)):
        fill(v, x, x, G + 1, G + 6, z, z, CHISELED_SANDSTONE if False else blk("chiseled_stone_bricks"))
    for x in range(-9, 10, 3):
        v.set(x, G + 6, 0, VERDANT)
    levers = []
    # lever 1: behind the vines on the west wall
    v.set(-10, G + 2, -4, MOSSY_BRICKS)
    v.set(-9, G + 2, -4, lever("east"))
    levers.append({"pos": wpos(v, -9, G + 2, -4), "want": True})
    for y in range(G + 1, G + 6):
        for z in range(-6, -1):
            if v.get(-9, y, z) == AIR:
                v.set(-9, y, z, VINES["e"])
    # lever 2: in a little side room through a crack in the east wall
    fill(v, 11, 13, G + 1, G + 3, 3, 6, AIR)
    fill(v, 10, 10, G + 1, G + 2, 4, 4, AIR)
    v.set(13, G + 2, 5, lever("west")) if False else None
    v.set(14, G + 2, 5, MOSSY_BRICKS)
    v.set(13, G + 2, 5, lever("west"))
    levers.append({"pos": wpos(v, 13, G + 2, 5), "want": True})
    v.set(12, G + 3, 3, LANTERN)
    # lever 3: up on top of a pillar (climb the vines)
    fill(v, 6, 8, G + 7, G + 9, -8, -6, AIR)
    v.set(7, G + 6, -7, blk("chiseled_stone_bricks"))
    v.set(7, G + 7, -7, lever("up_north_south"))
    levers.append({"pos": wpos(v, 7, G + 7, -7), "want": True})
    for y in range(G + 1, G + 7):
        v.set(7, y, -6, VINES["n"])
    # treasure room at the back, closed by a fire gate; lamps over the gate show progress
    fill(v, -4, 4, G + 1, G + 5, -13, -11, AIR)
    fill(v, -4, 4, G, G, -13, -11, GOLD)
    fill(v, -10, 10, G + 1, G + 6, -10, -10, MOSSY_BRICKS)
    gate = gate_box(v, -1, 1, G + 1, G + 3, -10, -10)
    lamps = [wpos(v, -2 + i * 2, G + 5, -10) for i in range(3)]
    for i in range(3):
        v.set(-2 + i * 2, G + 5, -10, MOSSY_BRICKS)
    chest(v, "temple", 0, G + 1, -13, [("minecraft:emerald", 24), ("minecraft:diamond", 10), ("minecraft:golden_apple", 3),
                                       ("toy:plush_dino", 1), ("blaze:lucky_block", 5)])
    for x in (-3, 3):
        v.set(x, G + 1, -13, LUCKY); v.set(x, G + 4, -12, VERDANT)
    puzzle_reg(w, "temple", kind="levers", gate=gate, levers=levers, lamps=lamps, lampOff="minecraft:mossy_stone_bricks",
               area=[wpos(v, -14, G - 1, -14), wpos(v, 14, G + 12, 14)])
    spot(v, "temple_door", 0, G + 1, 18)
    walk_path(w, [jv.to_world(0, -32), v.to_world(0, 15)], COARSE, 3)

# ---------------------------------------------------------------- Sky Land
def sky_land(w):
    v = zone_view(w, "sky")
    clear_box(v, -12, 12, -12, 16, ground=GRASS)
    TOP = G + 46
    # the sky tower: stone and quartz with a spiral stair inside
    shell(v, -5, 5, G, TOP, -5, 5, STONE_BRICKS, POL_ANDESITE, None)
    for y in range(G + 6, TOP, 6):
        for a in range(-5, 6):
            v.set(a, y, -5, QUARTZ); v.set(a, y, 5, QUARTZ); v.set(-5, y, a, QUARTZ); v.set(5, y, a, QUARTZ)
    for y in range(G + 3, TOP - 2, 4):
        for x, z in ((0, -5), (0, 5), (-5, 0), (5, 0)):
            fill(v, x, x, y, y + 1, z, z, GLASS)
    fill(v, -1, 1, G + 1, G + 3, 5, 5, AIR)
    fill(v, -1, 1, G + 1, TOP, -1, 1, QPILLAR)
    ring = [(x, -3) for x in range(-3, 3)] + [(3, z) for z in range(-3, 3)] + [(x, 3) for x in range(3, -3, -1)] + \
           [(-3, z) for z in range(3, -3, -1)]
    y, i = G + 1, 0
    while y < TOP:
        x, z = ring[i % len(ring)]
        nx_, nz_ = ring[(i + 1) % len(ring)]
        d = 0 if nx_ > x else 1 if nx_ < x else 2 if nz_ > z else 3
        for wx in range(-1, 2):
            px, pz = (x, z + (wx if abs(z) != 3 else 0)) if False else (x, z)
        v.set(x, y, z, STONE_STAIRS[d])
        if y > G + 1:
            v.set(x, y - 1, z, STONE_BRICKS)
        # widen to 2 (inner ring)
        ix, iz = (x - (1 if x > 0 else -1 if x < 0 else 0)) if abs(x) == 3 else x, (z - (1 if z > 0 else -1 if z < 0 else 0)) if abs(z) == 3 else z
        if (ix, iz) != (x, z) and max(abs(ix), abs(iz)) == 2:
            v.set(ix, y, iz, STONE_STAIRS[d])
        fill(v, x, x, y + 1, y + 3, z, z, AIR)
        y += 1
        i += 1
    for a in range(-4, 5):
        for c in range(-4, 5):
            if max(abs(a), abs(c)) == 4 and v.get(a, G + 2, c) == AIR:
                pass
    fill(v, -6, 6, TOP, TOP, -6, 6, QUARTZ)
    fill(v, -2, 2, TOP, TOP, -2, 2, AIR)
    fill(v, -1, 1, TOP, TOP, -1, 1, QPILLAR)
    for a in range(-6, 7):
        for c in (-6, 6):
            v.set(a, TOP + 1, c, P.IRON_BARS if False else blk("white_stained_glass")); v.set(c, TOP + 1, a, blk("white_stained_glass"))
    for y in range(TOP - 3, TOP):
        for x, z in ring:
            if v.get(x, y, z) == AIR:
                pass
    fill(v, -3, 3, TOP, TOP, -3, 3, QUARTZ)
    fill(v, -2, 2, TOP - 4, TOP - 1, -2, 2, AIR) if False else None
    # landing: make sure the stair top opens onto the roof
    x, z = ring[(i - 1) % len(ring)]
    fill(v, x, x, TOP, TOP + 2, z, z, AIR)
    v.set(0, TOP + 1, 0, SEA_LANTERN)
    # floating islands (raised with the View's oy), joined by parkour and rainbow bridges
    sv = View(w, v.ox, v.oz, "sky.", 0, oy=TOP - G)
    islands = [(0, -26, 9), (-26, -40, 7), (22, -46, 8), (0, -70, 12)]
    for n_, (cx_, cz_, r) in enumerate(islands):
        P.sky_island(sv, cx_, cz_, r, 7, w.seed + 101 + n_)
    # rainbow bridge from the tower roof to the first island
    for z in range(-6, -17, -1):
        for x in range(-1, 2):
            sv.set(x, G, z, wool(RAINBOW6[(x + 1) * 2 % 6]) if False else cc(RAINBOW6[(z) % 6]))
    # parkour jumps between the islands (single blocks with 1-block gaps)
    def jumps(p, q):
        (x1, z1), (x2, z2) = p, q
        L_ = math.hypot(x2 - x1, z2 - z1)
        n = int(L_ / 2)
        for k in range(1, n):
            t = k / n
            sv.set(int(round(x1 + (x2 - x1) * t)), G, int(round(z1 + (z2 - z1) * t)), wool(RAINBOW6[k % 6]))
    jumps((-6, -30), (-20, -38))
    jumps((6, -31), (16, -42))
    jumps((-22, -46), (-7, -63))
    for z in range(-34, -59, -1):
        for x in range(21, 24):
            sv.set(x, G, z if z > -58 else z, cc(RAINBOW6[z % 6])) if z < -53 or False else None
    jumps((20, -53), (8, -62))
    # the sky house on the big island
    hx, hz = 0, -72
    shell(sv, hx - 6, hx + 6, G, G + 6, hz - 5, hz + 5, wool("white"), SMOOTH_QUARTZ, None)
    stepped_roof(sv, hx - 6, hx + 6, hz - 5, hz + 5, G + 7, wool("light_blue"), wool("white"))
    windows(sv, hx - 6, hx + 6, hz - 5, hz + 5, G + 2, G + 4, sglass("light_blue"), 3)
    fill(sv, hx - 1, hx + 1, G + 1, G + 3, hz + 5, hz + 5, AIR)
    sv.bed(hx - 4, G + 1, hz - 4, 0, BED_COLOR["light_blue"])
    chest(sv, "sky_house", hx + 4, G + 1, hz - 4, [("minecraft:elytra", 1), ("minecraft:firework_rocket", 32), ("minecraft:feather", 16),
                                                  ("toy:balloon", 1), ("toy:kite", 1), ("blaze:lucky_block", 4)])
    sv.set(hx, G + 5, hz, SEA_LANTERN)
    rug(sv, hx - 3, hx + 3, G + 1, hz - 2, hz + 2, ["white", "light_blue"])
    for a, c in ((hx + 4, hz + 3), (hx - 4, hz + 3)):
        sv.set(a, G + 1, c, LUCKY)
    spot(sv, "sky_house", hx, G + 1, hz + 7)
    spot(v, "sky_tower", 0, G + 1, 9)
    # a hot air balloon floating beside the tower
    bv = View(w, v.ox + 22, v.oz + 4, "balloon.", 0, oy=30)
    for k in range(-6, 7):
        rr = math.sqrt(max(0, 49 - k * k)) * (0.95 if k < 0 else 1)
        ri = int(math.ceil(rr))
        for a in range(-ri, ri + 1):
            for c in range(-ri, ri + 1):
                d = math.hypot(a, c)
                if rr - 1.2 < d <= rr:
                    ang = math.atan2(c, a)
                    bv.set(a, G + k + 8, c, wool(RAINBOW6[int((ang + math.pi) / (2 * math.pi) * 12) % 6]))
    for a, c in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        fill(bv, a, a, G - 2, G + 1, c, c, CHAIN)
    fill(bv, -2, 2, G - 3, G - 3, -2, 2, OAK_PLANKS)
    for a in range(-2, 3):
        for c in (-2, 2):
            bv.set(a, G - 2, c, OAK_FENCE); bv.set(c, G - 2, a, OAK_FENCE)
    walk_path(w, [v.to_world(0, 64), v.to_world(0, 8)], BIRCH_PLANKS, 3)

# ---------------------------------------------------------------- nature
def plant_lands(w):
    """Trees, plants and rocks in each land, away from roads and buildings."""
    rng = random.Random(w.seed + 51)
    counts = {}
    lava_i, ice_i, desert_i, jungle_i, sky_i, mansion_i, puzzle_i, ocean_i = (ZONE_NAMES.index(n) for n in (
        "lava", "ice", "desert", "jungle", "sky", "mansion", "puzzle", "ocean"))
    road_d = ndimage.distance_transform_edt(~w.road_mask)
    for _ in range(26000):
        x, z = rng.randint(X0 + 6, X1 - 7), rng.randint(Z0 + 6, Z1 - 7)
        i, k = x - X0, z - Z0
        if w.no_plant[i, k] or road_d[i, k] < 5 or w.lake[i, k]:
            continue
        zn = int(w.zone[i, k])
        t = int(w.height[i, k])
        top = w.get(x, t, z)
        if w.get(x, t + 1, z) != AIR:
            continue
        r_ = rng.random()
        if zn == -1:
            if top == GRASS and r_ < 0.5:
                w.set(x, t + 1, z, rng.choice(FLOWERS + [SHORT_GRASS] * 4))
        elif zn == lava_i:
            if r_ < 0.04 and P.clear_around(w, x, z, 3):
                P.dead_tree(w, x, t + 1, z)
            elif r_ < 0.08:
                h = rng.randint(3, 9)
                fill(w, x, x, t + 1, t + h, z, z, BASALT)
            elif r_ < 0.12:
                w.set(x, t + 1, z, blk("fire", age=0)) if False else w.set(x, t, z, MAGMA)
        elif zn == ice_i:
            if r_ < 0.05 and P.clear_around(w, x, z, 3):
                P.spruce_tree(w, x, t + 1, z)
            elif r_ < 0.065 and P.clear_around(w, x, z, 4):
                P.ice_spike(w, x, t + 1, z)
        elif zn == desert_i:
            if r_ < 0.05:
                for k_ in range(rng.randint(1, 3)):
                    if w.get(x + 1, t + 1 + k_, z) == AIR and w.get(x - 1, t + 1 + k_, z) == AIR:
                        w.set(x, t + 1 + k_, z, CACTUS)
            elif r_ < 0.12:
                w.set(x, t + 1, z, DEADBUSH)
            elif r_ < 0.125 and P.clear_around(w, x, z, 3):
                palm_tree(w, x, t + 1, z)
        elif zn == jungle_i:
            if r_ < 0.06 and P.clear_around(w, x, z, 4):
                jungle_tree(w, x, t + 1, z, None, rng.random() < 0.5)
            elif r_ < 0.12:
                for k_ in range(rng.randint(4, 10)):
                    w.set(x, t + 1 + k_, z, BAMBOO if k_ > 2 else BAMBOO_STEM)
            elif r_ < 0.14:
                w.set(x, t + 1, z, MELON)
            elif r_ < 0.5:
                w.set(x, t + 1, z, rng.choice([SHORT_GRASS, P.FERN, SHORT_GRASS]))
        elif zn in (sky_i, mansion_i, puzzle_i, ocean_i):
            if top != GRASS:
                continue
            if r_ < 0.025 and P.clear_around(w, x, z, 3):
                if zn == sky_i:
                    birch_tree(w, x, t + 1, z)
                else:
                    P.oak_tree(w, x, t + 1, z)
            elif r_ < 0.45:
                w.set(x, t + 1, z, rng.choice(FLOWERS + [SHORT_GRASS] * 5))

def birch_tree(w, x, y, z):
    rng = w.rng
    h = rng.randint(5, 7)
    for k in range(h):
        w.set(x, y + k, z, BIRCH_LOG)
    for k in range(h - 3, h + 1):
        rr = 2.3 if k < h - 1 else 1.3
        ri = int(math.ceil(rr))
        for a in range(-ri, ri + 1):
            for c in range(-ri, ri + 1):
                if a * a + c * c <= rr * rr + rng.uniform(-0.6, 0.4):
                    w.set(x + a, y + k, z + c, BIRCH_LEAVES, only_air=True)

def snow_cover(w):
    ice_i = ZONE_NAMES.index("ice")
    zn = w.zone == ice_i
    for i, k in np.argwhere(zn):
        x, z = int(i) + X0, int(k) + Z0
        col = w.b[i, :, k]
        nz = np.nonzero(col)[0]
        if not len(nz):
            continue
        t = int(nz[-1]) + MIN_Y
        top = col[nz[-1]]
        if top in (SNOW, GRASS, SPRUCE_LEAVES, P.SPRUCE_LEAVES, STONE_BRICKS) and t + 1 < pw.MAX_Y and not w.no_snow[i, k]:
            w.set(x, t + 1, z, SNOW_LAYER)

# ---------------------------------------------------------------- the add-on data, level.dat, writing
def world_data_js(w):
    to_game = lambda p: [int(p[0]), int(p[1]) + Y_OFF, int(p[2])]
    places = {k: to_game(p) for k, p in w.places.items()}
    lands = {}
    for name in ZONE_NAMES:
        (cx, cz), rot, _ = ZONES[name]
        lands[name] = {"center": [cx, cz], "gate": list(gate_point(name, ZONE_GATE[name]))}
    data = {"spawn": to_game(w.spawn), "town": {"center": [0, 0], "radius": HUB_R}, "lands": lands,
            "lavaRadius": 135, "places": places, "puzzles": w.puzzles, "traps": w.traps, "luckySpots": w.lucky_spots,
            "ground": G + Y_OFF}
    return ("// Written by tools/make_blaze_world.py. Do not edit by hand.\n"
            "export const WORLD = " + json.dumps(data, indent=1) + ";\n")

PACKS = [("BlazeWorld_BP", "behavior"), ("BlazeWorld_RP", "resource"), ("ToyBox_BP", "behavior"), ("ToyBox_RP", "resource")]

def level_dat(w):
    raw = pw.level_dat(w)   # Survival, Peaceful, keep inventory; patch the name, fire spread and fall damage
    def patch_byte(raw, key, val):
        k = b"\x01" + struct.pack("<H", len(key)) + key.encode()
        p = raw.index(k) + len(k)
        return raw[:p] + bytes([val]) + raw[p + 1:]
    raw = patch_byte(raw, "dofiretick", 0)
    raw = patch_byte(raw, "falldamage", 0)
    raw = patch_byte(raw, "mobgriefing", 0)
    raw = patch_byte(raw, "tntexplodes", 0)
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
        yield base + bytes([0x2F, y_index & 0xFF]), bytes([9, 1, y_index & 0xFF]) + encode_storage(xzy, palette_nbt)
    nz = col != AIR
    top = np.where(nz.any(axis=1), H - np.argmax(nz[:, ::-1, :], axis=1), 0)
    hm = top.T.reshape(-1).astype("<i2")
    zn = int(w.zone[i0 + 8, k0 + 8])
    biome = 1 if zn < 0 else ZONES[ZONE_NAMES[zn]][2]
    if w.lake[i0 + 8, k0 + 8]:
        biome = 0
    biomes = b"".join(bytes([1]) + struct.pack("<i", biome) for _ in range(25))
    yield base + bytes([0x2B]), hm.tobytes() + biomes
    yield base + bytes([0x36]), struct.pack("<i", 2)
    bes = [nb for (x, y, z, nb) in w.block_entities if x >> 4 == cx and z >> 4 == cz]
    if bes:
        yield base + bytes([0x31]), b"".join(bes)

def write_world(w, out_dir, preview):
    import plyvel
    addons = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "addons")
    with open(os.path.join(addons, "BlazeWorld_BP", "scripts", "world_data.js"), "w") as f:
        f.write(world_data_js(w))
    tmp = tempfile.mkdtemp()
    db = plyvel.DB(os.path.join(tmp, "db"), create_if_missing=True, compression=None)
    palette_nbt = {i: nbt({"name": STR(n), "states": C({k: fw._auto(v) for k, v in s.items()}),
                           "version": I(pw.BLOCK_VERSION)}) for i, (n, s) in enumerate(pw.PALETTE)}
    n_chunks = 0
    with db.write_batch() as wb:
        for cx in range(X0 // 16, X1 // 16):
            for cz in range(Z0 // 16, Z1 // 16):
                for key, val in chunk_records(w, cx, cz, palette_nbt):
                    wb.put(key, val)
                n_chunks += 1
    db.compact_range()
    db.close()
    saved = pw.WORLD_NAME
    pw.WORLD_NAME = WORLD_NAME
    try:
        with open(os.path.join(tmp, "level.dat"), "wb") as f:
            f.write(level_dat(w))
    finally:
        pw.WORLD_NAME = saved
    with open(os.path.join(tmp, "levelname.txt"), "w") as f:
        f.write(WORLD_NAME)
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
    out = os.path.join(out_dir, "BlazeAndRubysWorld.mcworld")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(tmp):
            for fn in files:
                p = os.path.join(root, fn)
                z.write(p, os.path.relpath(p, tmp))
    shutil.rmtree(tmp)
    return out, n_chunks

# ---------------------------------------------------------------- previews
_base_colors = pw._colors
EXTRA_COLORS = [("lava", (235, 110, 20)), ("magma", (150, 60, 20)), ("netherrack", (110, 40, 40)), ("basalt", (75, 75, 80)),
                ("gilded", (90, 70, 40)), ("nether_brick", (60, 30, 35)), ("chiseled_sandstone", (200, 170, 100)),
                ("cut_sandstone", (215, 185, 115)), ("smooth_sandstone", (225, 200, 140)), ("sandstone", (205, 180, 110)),
                ("sand", (226, 214, 160)),
                ("jungle_log", (90, 70, 40)), ("jungle_leaves", (50, 130, 30)), ("jungle_planks", (160, 115, 80)),
                ("jungle_fence", (160, 115, 80)), ("bamboo", (120, 170, 50)), ("vine", (40, 110, 25)), ("melon", (110, 150, 40)),
                ("prismarine", (90, 160, 150)), ("kelp", (60, 120, 40)), ("seagrass", (60, 130, 50)), ("sea_pickle", (110, 140, 40)),
                ("blaze:lucky", (255, 210, 40)), ("blaze:fire_gate", (255, 120, 30)), ("toy:trampoline", (60, 120, 230)),
                ("slime", (110, 200, 90)), ("white_concrete", (235, 238, 240)), ("gray_concrete", (55, 58, 62)),
                ("light_gray_concrete", (125, 125, 115)), ("purple_concrete", (100, 32, 156)), ("lime_concrete", (95, 170, 25)),
                ("light_blue_concrete", (36, 137, 199)), ("blue_concrete", (45, 47, 143)), ("cyan_concrete", (21, 119, 136)),
                ("magenta_concrete", (169, 48, 159)), ("brown_concrete", (96, 60, 32)), ("green_concrete", (73, 91, 36)),
                ("glass", (200, 230, 240)), ("smooth_stone", (160, 160, 160)), ("polished_andesite", (132, 135, 133)),
                ("diamond_block", (100, 230, 225)), ("beacon", (120, 230, 230)), ("birch", (215, 205, 160)),
                ("conduit", (160, 140, 110)), ("bell", (250, 210, 60)), ("trapdoor", (130, 100, 60)), ("button", (150, 150, 150)),
                ("lever", (110, 110, 110)), ("pressure_plate", (230, 200, 70)), ("torch", (255, 220, 120)),
                ("brewing", (110, 100, 90)), ("decorated_pot", (150, 90, 60)), ("enchanting", (120, 30, 30)),
                ("ender_chest", (30, 50, 50)), ("noteblock", (110, 70, 50)), ("jukebox", (110, 70, 50)), ("smoker", (90, 90, 90)),
                ("flower_pot", (120, 60, 40)), ("acacia", (170, 90, 50)), ("chiseled_stone", (120, 120, 120)), ("snow_layer", (245, 248, 252)),
                ("tnt", (200, 50, 40)), ("redstone_block", (170, 25, 10)), ("netherite", (65, 60, 65)), ("anvil", (70, 70, 70))]

def _colors():
    c = _base_colors()
    for i, (n, st) in enumerate(pw.PALETTE):
        for key, rgb in EXTRA_COLORS:
            if key in n:
                c[i] = rgb
                break
    for i, (n, st) in enumerate(pw.PALETTE):
        if i and not c.get(i):
            for col_ in COLORS:
                if n.startswith("minecraft:" + col_ + "_"):
                    rgb = {"white": (235, 235, 235), "orange": (240, 120, 20), "magenta": (190, 70, 180), "light_blue": (60, 170, 220),
                           "yellow": (248, 200, 40), "lime": (110, 185, 30), "pink": (240, 140, 170), "gray": (60, 65, 70),
                           "light_gray": (140, 140, 135), "cyan": (20, 140, 150), "purple": (120, 40, 170), "blue": (50, 55, 160),
                           "brown": (110, 70, 40), "green": (80, 105, 35), "red": (170, 40, 35), "black": (25, 25, 30)}[col_]
                    c[i] = rgb
                    break
    return c
pw._colors = _colors
pw.GLOW = set(pw.GLOW) | {SHROOMLIGHT, LAVA, MAGMA, SEA_LANTERN, GLOWSTONE, OCHRE, VERDANT, PEARL, LANTERN, HANG_LANTERN, BEACON,
                          LUCKY, FIRE_GATE, END_ROD}

# ---------------------------------------------------------------- main
def generate(seed):
    w = World(seed)
    w.puzzles, w.traps, w.lucky_spots = [], [], []
    t0 = time.time()
    plan_land(w)
    build_ground(w)
    draw_roads(w)
    road_bridges(w)
    plaza(w)
    blaze_house(w)
    ruby_house(w)
    noob_pro_hacker_god(w)
    lucky_field(w)
    toy_store(w)
    playground(w)
    secret_bunker(w)
    arcade(w)
    lava_castle(w)
    volcano(w)
    lava_parkour(w)
    mansion(w)
    ice_land(w)
    ocean(w)
    escape_room(w)
    rainbow_parkour(w)
    hedge_maze(w)
    puzzle_paths(w)
    pyramid(w)
    treehouses(w)
    jungle_temple(w)
    sky_land(w)
    town_trees(w)
    plant_lands(w)
    snow_cover(w)
    w.build_seconds = time.time() - t0
    return w

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261212)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dist"))
    ap.add_argument("--no-world", action="store_true", help="previews only")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    w = generate(a.seed)
    print(f"built in {w.build_seconds:.0f}s; {len(w.chests)} chests, {len(w.puzzles)} puzzles, {len(w.places)} places")
    pw.render(w, os.path.join(a.out, "blaze_preview.png"), sc=1)
    town = os.path.join(a.out, "blaze_preview_town.png")
    pw.render(w, town, region=(-120, 120, -120, 120), sc=3)
    for name in ZONE_NAMES:
        (cx, cz), _, _ = ZONES[name]
        r = 105
        pw.render(w, os.path.join(a.out, f"blaze_preview_{name}.png"),
                  region=(max(X0, cx - r), min(X1, cx + r), max(Z0, cz - r), min(Z1, cz + r)), sc=3)
    if not a.no_world:
        out, n = write_world(w, a.out, town)
        print(f"Wrote {out} ({os.path.getsize(out) // 1024} KB), {n} chunks")

if __name__ == "__main__":
    main()
