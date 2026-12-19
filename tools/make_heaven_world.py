"""Builds "Heaven", a ready-to-play Bedrock world (.mcworld): a white-and-gold heaven on the clouds above the Earth.

  You start in Heaven, just inside the Pearly Gates, in the Welcome Plaza (a fountain, a giant golden halo floating
  overhead, and chests with an angel outfit and snacks). From there:

  Golden Avenue      a street of solid gold, lined with lamp posts and angel statues, runs north to
  the Throne Castle  white quartz walls, round towers with gold roofs, a courtyard with fountains and blossom trees,
                     and the Great Throne Room: golden pillars, chandeliers, a three-step dais and a giant golden
                     throne in front of a golden sun. A ladder climbs to the roof and the Great Tower.
  Crystal Palace     glass-and-gold palace with a dome and the Crystal Throne (north-east).
  Rainbow Way        the gold-lined cross street. East, it crosses the Rainbow Bridge to the Garden Island (grass,
                     blossom trees, a pond and a gazebo). West, it leads to the Angel Training Grounds (hurdles, a
                     balance beam, stepping posts, a ladder wall, bouncy clouds and a cloud maze).
  Golden City        white-and-gold houses on a gold-lined lane, each with a bed and a treat chest.
  Sculptures         angel statues, a giant golden harp, a winged horse, the floating halo, doves on the gates.
  Parkour            Cloud Hop (easy, off the south-west edge, ends at the Training Grounds) and Halo Climb
                     (harder, a spiral round a tall pillar to a golden halo; a light beam brings you back down).
                     Gold pressure plates are checkpoints. A prize chest waits at the end of each.
  The Watchtower     on the west edge, looking out at Gloom Isle, the dark storm cloud the Gloom come from. Ring
                     its bell to call a Gloom invasion. A broken bridge reaches toward the isle.
  The light beam     a beacon on Earth shines up through a golden glass pad in the plaza. Stand on either end to
                     ride the light between Heaven and Earth.

The Angel Guard add-on (Angel Sword, Angel Bow, Gloom invasions, falling-catch, checkpoints, beams) is built in.
Play notes (level.dat): Survival, Easy (so the Gloom can come; no other monsters spawn), keep inventory, no fall
damage, no PvP, always daytime, coordinates shown.
Reuses the world writer and block helpers from make_princess_world.py / make_blaze_world.py.
Usage: python3 tools/make_heaven_world.py [--seed N] [--out dist] [--no-world]
"""
import argparse, json, math, os, random, shutil, struct, sys, tempfile, time, zipfile
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_princess_world as pw
import make_floating_world as fw
import make_blaze_world as bw
from make_floating_world import B, S, I, L, STR, C, nbt

WORLD_NAME = "Heaven"
pw.X0, pw.X1, pw.Z0, pw.Z1 = -352, 352, -352, 352
pw.SX, pw.SZ = pw.X1 - pw.X0, pw.Z1 - pw.Z0
pw.MAX_Y = 128                        # game y 224
pw.H = pw.MAX_Y - pw.MIN_Y
bw.X0, bw.X1, bw.Z0, bw.Z1, bw.SX, bw.SZ, bw.H = pw.X0, pw.X1, pw.Z0, pw.Z1, pw.SX, pw.SZ, pw.H
X0, X1, Z0, Z1, SX, SZ = pw.X0, pw.X1, pw.Z0, pw.Z1, pw.SX, pw.SZ
MIN_Y, MAX_Y, H, Y_OFF = pw.MIN_Y, pw.MAX_Y, pw.H, pw.Y_OFF
G = pw.GROUND                         # Earth's grass (-61, game 35)
HY = 56                               # where you stand in Heaven (game 152)
SURF = HY - 1                         # Heaven's top blocks
blk, AIR = pw.blk, pw.AIR

# ---------------------------------------------------------------- blocks
cc, wool, carpet, sglass = bw.cc, bw.wool, bw.carpet, bw.sglass
def stairs(name): return [blk(name, upside_down_bit=False, weirdo_direction=d) for d in range(4)]   # 0 E 1 W 2 S 3 N (up toward)
STONE, DIRT, GRASS, BEDROCK, WATER = pw.STONE, pw.DIRT, pw.GRASS, pw.BEDROCK, pw.WATER
DEEPSLATE_FLAT = blk("deepslate", pillar_axis="y")
SNOW = pw.SNOW
WHITE_WOOL, WHITE_C = pw.WHITE_WOOL, pw.WHITE_C
LGRAY_WOOL, GRAY_WOOL, BLACK_WOOL = wool("light_gray"), wool("gray"), pw.BLACK_WOOL
QUARTZ, SMOOTH_Q, CHISELED_Q, QPILLAR = pw.QUARTZ, pw.SMOOTH_QUARTZ, pw.CHISELED_QUARTZ, pw.QUARTZ_PILLAR
QPILLAR_X, QPILLAR_Z = blk("quartz_pillar", pillar_axis="x"), blk("quartz_pillar", pillar_axis="z")
QBRICKS = blk("quartz_bricks")
QSTAIRS = pw.QSTAIRS
GOLD, RAW_GOLD, DIAMOND = pw.GOLD, pw.RAW_GOLD, bw.DIAMOND
YELLOW_C, YELLOW_WOOL, YELLOW_CARPET, YELLOW_GLASS = pw.YELLOW_C, pw.YELLOW_WOOL, pw.YELLOW_CARPET, pw.YELLOW_GLASS
WHITE_GLASS, LBLUE_GLASS, GLASS = pw.WHITE_GLASS, pw.LBLUE_GLASS, blk("glass")
YELLOW_PANE = blk("yellow_stained_glass_pane")
WHITE_CARPET, LBLUE_CARPET, LBLUE_C = pw.WHITE_CARPET, pw.LBLUE_CARPET, pw.LBLUE_C
PEARL, SEA_LANTERN, GLOWSTONE, SHROOMLIGHT = pw.PEARL_FROG, pw.SEA_LANTERN, pw.GLOWSTONE, pw.SHROOMLIGHT
LANTERN, HANG_LANTERN, CHAIN, END_ROD = pw.LANTERN, pw.HANGING_LANTERN, pw.CHAIN, pw.END_ROD_UP
END_ROD_DOWN = blk("end_rod", facing_direction=0)
YELLOW_CANDLE = pw.YELLOW_CANDLE
WHITE_CANDLE = blk("white_candle", candles=3, lit=True)
AMETHYST, AMETHYST_CLUSTER = pw.AMETHYST, pw.AMETHYST_CLUSTER
CHERRY_LOG, CHERRY_LEAVES, AZALEA_LEAVES = pw.CHERRY_LOG, pw.CHERRY_LEAVES, pw.AZALEA_LEAVES
OAK_LOG, OAK_LEAVES = pw.OAK_LOG, pw.OAK_LEAVES
BIRCH_LOG = bw.BIRCH_LOG
BIRCH_LEAVES = bw.BIRCH_LEAVES
FLOWERS, LILY_VALLEY, SHORT_GRASS = pw.FLOWERS, pw.LILY_VALLEY, pw.SHORT_GRASS
WHITE_TULIP, OXEYE = blk("white_tulip"), blk("oxeye_daisy")
DANDELION, POPPY, LILY_PAD = pw.DANDELION, pw.POPPY, pw.LILY_PAD
DOUBLE_FLOWERS = pw.DOUBLE_FLOWERS
LADDERS = pw.LADDERS                   # facing_direction 2 north 3 south 4 west 5 east (attached on the opposite side)
SLIME, HONEY = blk("slime"), blk("honey_block")
PLATE = blk("light_weighted_pressure_plate", redstone_signal=0)
BELL = blk("bell", attachment="standing", direction=0, toggle_bit=False)
BEACON = blk("beacon")
NOTEBLOCK, JUKEBOX = blk("noteblock"), blk("jukebox")
BLACKSTONE, PB_BRICKS, POL_BLACKSTONE = pw.BLACKSTONE, pw.PB_BRICKS, pw.POLISHED_BLACKSTONE
DEEPSLATE_TILES, CRYING, OBSIDIAN = pw.DEEPSLATE_TILES, pw.CRYING, pw.OBSIDIAN
PURPLE_GLASS, SOUL_LANTERN = pw.PURPLE_GLASS, pw.SOUL_LANTERN
RAINBOW7 = [cc("red"), cc("orange"), cc("yellow"), cc("lime"), cc("light_blue"), cc("blue"), cc("purple")]
CHESTS = pw.CHESTS
BEDS = pw.BEDS
BED_WHITE, BED_YELLOW = 0, 4
CLOUD_TOP = (SNOW, SNOW, WHITE_WOOL, WHITE_C)
CLOUD = (WHITE_WOOL, WHITE_C, SNOW)

# ---------------------------------------------------------------- the plan (world x east, z south)
MAIN = (0, -5, 108, 118)              # Heaven's main cloud: centre x, z and radii
PLAZA = (0, 84)
SPAWN = (0, HY, 95)
BEAM_UP_PAD = (10, G + 1, 86)         # stand on the beacon on Earth...
BEAM_HEAVEN_PAD = (10, HY, 86)        # ...or on the golden glass in the plaza
CASTLE = (-42, 42, -104, -42)         # outer wall x0, x1, z0, z1
KEEP = (-24, 24, -98, -60)
PALACE = (72, -48)
WATCHTOWER = (-88, -14)
GLOOM_ISLE = (-186, -14)
GARDEN = (178, 20)
RAINBOW_Z = 20                        # Rainbow Way centre line
TRAIN = (-98, -36, 30, 74)            # training grounds x0, x1, z0, z1

ITEM = pw.item
def named(n): return pw.named(n)
def dyed(rgb, name): return pw.dyed(rgb, name)

ANGEL_KIT = [ITEM(0, "heaven:halo", 1), ITEM(0, "heaven:angel_robe", 1), ITEM(0, "heaven:angel_sandals", 1),
             ITEM(0, "elytra", 1, named("Spare Angel Wings")), ITEM(0, "firework_rocket", 32),
             ITEM(0, "heaven:angel_sword", 1), ITEM(0, "heaven:angel_bow", 1)]
SNACKS = [ITEM(0, "cake", 1), ITEM(0, "cookie", 32), ITEM(0, "golden_carrot", 16), ITEM(0, "honey_bottle", 4),
          ITEM(0, "golden_apple", 4), ITEM(0, "sweet_berries", 16)]
CLOUD_HOP_PRIZE = [ITEM(0, "elytra", 1, named("Angel Wings")), ITEM(0, "firework_rocket", 16),
                   ITEM(0, "golden_apple", 4), ITEM(0, "cake", 1), ITEM(0, "diamond", 4)]
HALO_PRIZE = [ITEM(0, "golden_helmet", 1, named("Golden Halo of the Champion")), ITEM(0, "diamond", 16),
              ITEM(0, "enchanted_golden_apple", 1), ITEM(0, "gold_block", 8), ITEM(0, "elytra", 1, named("Angel Wings")),
              ITEM(0, "firework_rocket", 16)]
TRAINING_PRIZE = [ITEM(0, "golden_apple", 4), ITEM(0, "cookie", 16), ITEM(0, "golden_helmet", 1, named("Training Badge")),
                  ITEM(0, "gold_ingot", 8)]
ROYAL_TREASURE = [ITEM(0, "diamond", 24), ITEM(0, "gold_block", 16), ITEM(0, "golden_helmet", 1, named("Royal Crown")),
                  ITEM(0, "enchanted_golden_apple", 2), ITEM(0, "emerald", 16), ITEM(0, "totem_of_undying", 1)]
CRYSTAL_TREASURE = [ITEM(0, "diamond", 12), ITEM(0, "amethyst_shard", 16), ITEM(0, "prismarine_crystals", 8),
                    ITEM(0, "diamond_helmet", 1, named("Crystal Crown")), ITEM(0, "spyglass", 1)]
HOUSE_TREATS = [[ITEM(0, "cake", 1), ITEM(0, "cookie", 8)], [ITEM(0, "golden_apple", 2), ITEM(0, "honey_bottle", 2)],
                [ITEM(0, "pumpkin_pie", 4), ITEM(0, "glow_berries", 8)], [ITEM(0, "music_disc_cat", 1), ITEM(0, "jukebox", 1)],
                [ITEM(0, "white_dye", 8), ITEM(0, "yellow_dye", 8), ITEM(0, "painting", 2)], [ITEM(0, "feather", 16), ITEM(0, "book", 4)],
                [ITEM(0, "golden_carrot", 8), ITEM(0, "melon_slice", 16)], [ITEM(0, "bell", 1), ITEM(0, "lantern", 8)]]
WATCH_ITEMS = [ITEM(0, "spyglass", 1), ITEM(0, "golden_apple", 2), ITEM(0, "cookie", 8)]


class Heaven(pw.World):
    def __init__(self, seed):
        super().__init__(seed)
        self.main = np.zeros((SX, SZ), bool)          # Heaven's main cloud (walkable top at SURF)
        self.keep_clear = np.zeros((SX, SZ), bool)    # no random decorations here
        self.courses = []
        self.beams = []
        self.spots = []
        self.counts = {}
        self.no_clouds = []           # (x, y, z): keep floating clouds away (parkour pads, rings)
        self.no_cloud_columns = []    # (x, z): no floating clouds anywhere above or below
        self.flights = []
        self.training_posts = []

    def clear(self, x0, x1, z0, z1):
        self.keep_clear[max(0, x0 - X0):min(SX, x1 - X0 + 1), max(0, z0 - Z0):min(SZ, z1 - Z0 + 1)] = True

    def beacon(self, x, y, z):
        self.set(x, y, z, BEACON)
        self.block_entities.append((x, y, z, nbt({"id": STR("Beacon"), "isMovable": B(1), "primary": I(0), "secondary": I(0),
                                                 "x": I(x), "y": I(y + Y_OFF), "z": I(z)})))


def fill(w, x0, x1, y0, y1, z0, z1, v):
    w.fill(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), v)


def grid(x0, x1, z0, z1):
    return np.meshgrid(np.arange(x0, x1 + 1), np.arange(z0, z1 + 1), indexing="ij")


def disk(w, cx, cz, r, y, v, r0=-1.0):
    R = int(math.ceil(r)) + 1
    for x in range(int(cx) - R, int(cx) + R + 1):
        for z in range(int(cz) - R, int(cz) + R + 1):
            d = math.hypot(x - cx, z - cz)
            if r0 < d <= r + 0.3:
                w.set(x, y, z, v)


# ---------------------------------------------------------------- Earth
def build_earth(w):
    w.fill(X0, X1 - 1, MIN_Y, MIN_Y, Z0, Z1 - 1, BEDROCK)
    w.fill(X0, X1 - 1, MIN_Y + 1, MIN_Y + 64, Z0, Z1 - 1, DEEPSLATE_FLAT)
    w.fill(X0, X1 - 1, MIN_Y + 65, G - 4, Z0, Z1 - 1, STONE)
    w.fill(X0, X1 - 1, G - 3, G - 1, Z0, Z1 - 1, DIRT)
    w.fill(X0, X1 - 1, G, G, Z0, Z1 - 1, GRASS)
    rng = w.rng
    # a pond, meadows and woods under the clouds
    for (px, pz, r) in ((60, 140, 9), (-120, 60, 7)):
        for x in range(px - r - 1, px + r + 2):
            for z in range(pz - r - 1, pz + r + 2):
                d = math.hypot((x - px) / r, (z - pz) / (r * 0.7))
                if d < 1:
                    w.set(x, G, z, WATER)
                    if d < 0.6:
                        w.set(x, G - 1, z, WATER)
                    if rng.random() < 0.06:
                        w.set(x, G + 1, z, LILY_PAD)
    trees = 0
    for _ in range(2400):
        x, z = rng.randint(X0 + 4, X1 - 5), rng.randint(Z0 + 4, Z1 - 5)
        if math.hypot(x - BEAM_UP_PAD[0], z - BEAM_UP_PAD[2]) < 14 or w.get(x, G, z) != GRASS:
            continue
        if rng.random() < 0.06:
            if all(w.get(x + a, G + 1, z + c) == AIR for a in (-3, 0, 3) for c in (-3, 0, 3)):
                (pw.oak_tree if rng.random() < 0.6 else birch_tree)(w, x, G + 1, z)
                trees += 1
        elif w.get(x, G + 1, z) == AIR:
            w.set(x, G + 1, z, rng.choice([SHORT_GRASS, SHORT_GRASS, SHORT_GRASS, DANDELION, POPPY, OXEYE] + FLOWERS[:4]))
    w.counts["earth trees"] = trees
    # the beacon that shines up to Heaven: a gold pyramid under it, a little flower ring round it
    bx, by, bz = BEAM_UP_PAD
    fill(w, bx - 1, bx + 1, G - 1, G - 1, bz - 1, bz + 1, GOLD)
    w.fill(bx - 6, bx + 6, G + 1, G + 6, bz - 6, bz + 6, AIR)
    fill(w, bx - 3, bx + 3, G, G, bz - 3, bz + 3, SMOOTH_Q)
    w.beacon(bx, G, bz)
    for a in range(0, 360, 30):
        x, z = int(round(bx + math.cos(math.radians(a)) * 5)), int(round(bz + math.sin(math.radians(a)) * 5))
        w.set(x, G + 1, z, rng.choice([WHITE_TULIP, LILY_VALLEY, OXEYE]))


def birch_tree(w, x, y, z):
    rng = w.rng
    h = rng.randint(5, 7)
    for k in range(h):
        w.set(x, y + k, z, BIRCH_LOG)
    for k in range(h - 3, h + 1):
        rr = 2.2 if k < h - 1 else 1.3
        for a in range(-2, 3):
            for c in range(-2, 3):
                if a * a + c * c <= rr * rr + rng.uniform(-0.6, 0.3):
                    w.set(x + a, y + k, z + c, BIRCH_LEAVES, only_air=True)


# ---------------------------------------------------------------- clouds
def cloud_body(w, mask, top, thick, rng_seed, top_mats=CLOUD_TOP, body=CLOUD, rim=True):
    """Fill a cloud: `mask` over the whole grid, top block at `top`, `thick` blocks deep (array)."""
    X, Z = grid(X0, X1 - 1, Z0, Z1 - 1)
    n1 = fw.fbm2(X, Z, 9, rng_seed + 11)
    n2 = fw.fbm2(X, Z, 5, rng_seed + 23)
    idx = np.argwhere(mask)
    for i, k in idx:
        t = int(thick[i, k])
        x, z = int(i + X0), int(k + Z0)
        v = n2[i, k]
        w.b[i, top - t - MIN_Y + 1:top - MIN_Y, k] = body[int((v * 7 + n1[i, k] * 3) * 10) % len(body)]
        w.b[i, top - MIN_Y, k] = top_mats[0] if n1[i, k] < 0.55 else top_mats[2] if v < 0.5 else top_mats[3]
    if rim:
        edge = mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1))
        for i, k in np.argwhere(edge):
            if n1[i, k] > 0.56:
                w.b[i, top + 1 - MIN_Y, k] = WHITE_WOOL
                if n1[i, k] > 0.64:
                    w.b[i, top + 2 - MIN_Y, k] = WHITE_WOOL


def blob_mask(cx, cz, rx, rz, seed, wobble=0.14):
    X, Z = grid(X0, X1 - 1, Z0, Z1 - 1)
    r = np.hypot((X - cx) / rx, (Z - cz) / rz)
    n = fw.fbm2(X, Z, 22, seed) - 0.5
    return r, r < 1 + wobble * 2 * n


def build_heaven_cloud(w):
    cx, cz, rx, rz = MAIN
    r, m = blob_mask(cx, cz, rx, rz, w.seed + 1)
    m |= r < 0.86
    X, Z = grid(X0, X1 - 1, Z0, Z1 - 1)
    under = fw.fbm2(X, Z, 7, w.seed + 5)
    thick = 4 + 12 * np.sqrt(np.clip(1 - r, 0, 1)) * (0.55 + 0.6 * under)
    cloud_body(w, m, SURF, thick, w.seed)
    w.main = m


def floor_under(w, x0, x1, z0, z1, deep=5):
    """Make sure there's cloud under a building's footprint (for things near Heaven's edge)."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if w.get(x, SURF, z) == AIR:
                fill(w, x, x, SURF - deep, SURF - 1, z, z, WHITE_WOOL)
                w.set(x, SURF, z, SNOW)


def puff(w, cx, cy, cz, r, mat=WHITE_WOOL):
    rng = w.rng
    for _ in range(4):
        ox, oy, oz = rng.uniform(-r, r), rng.uniform(-r * 0.3, r * 0.3), rng.uniform(-r * 0.6, r * 0.6)
        rr = rng.uniform(r * 0.5, r * 0.9)
        R = int(rr) + 1
        for x in range(-R, R + 1):
            for y in range(-R, R + 1):
                for z in range(-R, R + 1):
                    if (x * x + (y * 1.7) ** 2 + z * z) <= rr * rr:
                        w.set(int(cx + ox + x), int(cy + oy + y), int(cz + oz + z), mat, only_air=True)


def sky_clouds(w):
    rng = w.rng
    n = 0
    for _ in range(150):
        x, z = rng.randint(X0 + 10, X1 - 10), rng.randint(Z0 + 10, Z1 - 10)
        y = rng.choice([rng.randint(HY + 26, HY + 48), rng.randint(HY - 40, HY - 22)])
        if w.main[x - X0, z - Z0] and y > HY:
            continue
        if math.hypot(x - BEAM_UP_PAD[0], z - BEAM_UP_PAD[2]) < 8:
            continue
        if any(abs(x - a) < 16 and abs(z - c) < 16 and abs(y - b) < 16 for (a, b, c) in w.no_clouds):
            continue
        if any(abs(x - a) < 20 and abs(z - c) < 20 for (a, c) in w.no_cloud_columns):
            continue
        puff(w, x, y, z, rng.uniform(3, 6))
        n += 1
    w.counts["sky clouds"] = n


# ---------------------------------------------------------------- streets
def lamp(w, x, z, y=HY):
    fill(w, x, x, y, y + 2, z, z, QPILLAR)
    w.set(x, y + 3, z, GOLD)
    w.set(x, y + 4, z, PEARL)
    w.set(x, y + 5, z, END_ROD)


def streets(w):
    # Golden Avenue: from the plaza north to the castle gate
    for z in range(-42, 72):
        fill(w, -4, 4, SURF, SURF, z, z, GOLD)
        w.set(-5, SURF, z, SMOOTH_Q); w.set(5, SURF, z, SMOOTH_Q)
        fill(w, -5, 5, HY, HY + 3, z, z, AIR)
        if z % 8 == 0 and not (12 <= z <= 28):
            lamp(w, -7, z); lamp(w, 7, z)
    w.clear(-8, 8, -42, 72)
    # Rainbow Way: smooth quartz lined with gold, from the Training Grounds to the Rainbow Bridge
    for x in range(-100, 108):
        for z in range(RAINBOW_Z - 3, RAINBOW_Z + 4):
            if w.main[x - X0, z - Z0]:
                w.set(x, SURF, z, GOLD if z in (RAINBOW_Z - 3, RAINBOW_Z, RAINBOW_Z + 3) else SMOOTH_Q)
                fill(w, x, x, HY, HY + 3, z, z, AIR)
        if x % 10 == 0 and abs(x) > 10 and w.main[x - X0, RAINBOW_Z - 5 - Z0] and w.main[x - X0, RAINBOW_Z + 5 - Z0]:
            lamp(w, x, RAINBOW_Z - 5); lamp(w, x, RAINBOW_Z + 5)
    w.clear(-100, 108, RAINBOW_Z - 5, RAINBOW_Z + 5)


def lane(w, x0, x1, z, lamps=True):
    for x in range(x0, x1 + 1):
        for dz in range(-2, 3):
            w.set(x, SURF, z + dz, GOLD if abs(dz) == 2 else SMOOTH_Q)
            fill(w, x, x, HY, HY + 3, z + dz, z + dz, AIR)
        if lamps and x % 12 == 0:
            lamp(w, x, z - 3); lamp(w, x, z + 3)
    w.clear(x0, x1, z - 3, z + 3)


# ---------------------------------------------------------------- plaza, gates, halo
def plaza(w):
    px, pz = PLAZA
    for x in range(px - 14, px + 15):
        for z in range(pz - 14, pz + 15):
            d = math.hypot(x - px, z - pz)
            if d <= 13.3:
                w.set(x, SURF, z, GOLD if 12 <= d <= 13.3 or 6.5 <= d <= 7.4 else SMOOTH_Q if (x + z) % 2 else QUARTZ)
                fill(w, x, x, HY, HY + 4, z, z, AIR)
    w.clear(px - 14, px + 14, pz - 14, pz + 14)
    # the fountain: a round basin and a golden spout
    for x in range(px - 4, px + 5):
        for z in range(pz - 4, pz + 5):
            d = math.hypot(x - px, z - pz)
            if d <= 3.2:
                w.set(x, SURF, z, WATER)
                w.set(x, SURF - 1, z, SEA_LANTERN if d < 1.5 else SMOOTH_Q)
            elif d <= 4.3:
                w.set(x, HY, z, CHISELED_Q)
    fill(w, px, px, SURF, HY + 2, pz, pz, QPILLAR)
    w.set(px, HY + 3, pz, GOLD)
    w.set(px, HY + 4, pz, WATER)
    # the golden glass light-beam pad
    bx, _, bz = BEAM_HEAVEN_PAD
    for y in range(MIN_Y, SURF + 1):
        if y > G + 1 and w.get(bx, y, bz) != AIR:
            w.set(bx, y, bz, YELLOW_GLASS)
    for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        w.set(bx + a, SURF, bz + c, GOLD)
    for a, c in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        w.set(bx + a, HY, bz + c, END_ROD)
    # spawn chests
    sx, _, sz = SPAWN
    w.chest("angel kit", sx - 3, HY, sz + 2, ANGEL_KIT, "north")
    w.chest("snacks", sx + 3, HY, sz + 2, SNACKS, "north")
    # the giant halo floating over the plaza
    disk(w, px, pz, 9.4, HY + 24, GOLD, r0=8.4)
    for a in range(0, 360, 45):
        w.set(int(round(px + math.cos(math.radians(a)) * 8.9)), HY + 24, int(round(pz + math.sin(math.radians(a)) * 8.9)), GLOWSTONE)
    # benches of quartz stairs round the edge, facing in
    for a in range(20, 360, 40):
        if 60 <= a <= 120 or 250 <= a <= 290:
            continue
        x, z = int(round(px + math.cos(math.radians(a)) * 10.5)), int(round(pz + math.sin(math.radians(a)) * 10.5))
        dx, dz = px - x, pz - z
        d = 0 if abs(dx) > abs(dz) and dx > 0 else 1 if abs(dx) > abs(dz) else 2 if dz > 0 else 3
        w.set(x, HY, z, QSTAIRS[[1, 0, 3, 2][d]])


def pearly_gates(w):
    z0, z1 = 100, 101
    floor_under(w, -24, 24, 98, 110)
    for x in range(-22, 23):
        for z in range(z0, z1 + 1):
            fill(w, x, x, HY, HY + 11, z, z, SMOOTH_Q)
            w.set(x, HY + 5, z, PEARL)
            w.set(x, HY + 11, z, GOLD)
            if x % 2 == 0:
                w.set(x, HY + 12, z, QUARTZ)
    # the archway
    for x in range(-3, 4):
        top = HY + 6 + int(round(math.sqrt(max(0, 9.5 - x * x)) * 0.8))
        fill(w, x, x, HY, top, z0, z1, AIR)
        w.set(x, top + 1, z0, GOLD); w.set(x, top + 1, z1, GOLD)
    # the open golden gates, swung inward
    for side in (-1, 1):
        for z in range(94, 100):
            fill(w, 4 * side, 4 * side, HY, HY + 6, z, z, YELLOW_PANE)
            w.set(4 * side, HY + 7, z, GOLD)
    # great posts with domes and doves
    for side in (-1, 1):
        cx = 6 * side
        fill(w, cx - 1, cx + 1, HY, HY + 15, 99, 102, QPILLAR)
        fill(w, cx - 1, cx + 1, HY + 16, HY + 16, 99, 102, GOLD)
        for k, r in enumerate((1.6, 1.3, 0.8)):
            disk(w, cx, 100.5, r, HY + 17 + k, GOLD)
        w.set(cx, HY + 20, 100, END_ROD)
        dove(w, cx, HY + 17, 103)
    # a cloud porch outside the gates
    for x in range(-8, 9):
        for z in range(102, 108):
            w.set(x, SURF, z, GOLD if abs(x) <= 2 else SMOOTH_Q)
    w.clear(-24, 24, 92, 110)


def dove(w, x, y, z):
    """A little white dove sitting on a ledge, facing south."""
    w.set(x, y, z, WHITE_WOOL); w.set(x, y + 1, z, WHITE_WOOL); w.set(x, y + 1, z + 1, WHITE_WOOL)
    w.set(x, y + 1, z + 2, GOLD)                                 # beak
    w.set(x - 1, y + 1, z, WHITE_WOOL); w.set(x + 1, y + 1, z, WHITE_WOOL)
    w.set(x - 2, y + 2, z, WHITE_WOOL); w.set(x + 2, y + 2, z, WHITE_WOOL)
    w.set(x, y + 1, z - 1, WHITE_WOOL)


# ---------------------------------------------------------------- sculptures
def angel_statue(w, cx, cz, facing="south", y=HY, big=1):
    """A quartz angel with gold halo and wide wings, holding a golden trumpet. ~13 blocks tall."""
    # local: u to the angel's right, v toward the front
    fx, fz = {"south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}[facing]
    rx, rz = -fz, fx
    def put(u, h, v, m):
        w.set(cx + rx * u + fx * v, y + h, cz + rz * u + fz * v, m)
    for u in range(-2, 3):                                        # pedestal
        for v in range(-2, 3):
            put(u, 0, v, CHISELED_Q); put(u, 1, v, QBRICKS if abs(u) < 2 and abs(v) < 2 else CHISELED_Q)
    for h in range(2, 8):                                         # robe, flaring at the bottom
        rr = 1.6 if h < 4 else 1.1
        for u in range(-2, 3):
            for v in range(-2, 3):
                if u * u + v * v <= rr * rr + 0.3:
                    put(u, h, v, QUARTZ if h != 5 else GOLD if (u, v) == (0, 1) else QUARTZ)
    for h in range(8, 10):
        for u in (-1, 0, 1):
            put(u, h, 0, QUARTZ)
    put(-2, 8, 0, QUARTZ); put(2, 8, 0, QUARTZ)                    # shoulders and arms forward
    put(-2, 8, 1, QUARTZ); put(2, 8, 1, QUARTZ); put(-1, 8, 2, QUARTZ); put(1, 8, 2, QUARTZ)
    put(0, 8, 3, GOLD); put(0, 9, 4, GOLD); put(0, 10, 5, GOLD); put(0, 11, 6, RAW_GOLD)   # trumpet
    for h in range(10, 13):                                       # head
        for u in (-1, 0, 1):
            for v in (-1, 0, 1):
                put(u, h, v, SMOOTH_Q)
    for (u, v) in ((-2, -1), (-2, 0), (-2, 1), (2, -1), (2, 0), (2, 1), (-1, -2), (0, -2), (1, -2), (-1, 2), (0, 2), (1, 2)):
        put(u, 14, v, GOLD)                                       # halo
    for side in (-1, 1):                                          # wings, sweeping up and out behind
        for k in range(1, 8):
            top = 12 + (k < 4) * k // 2 + (k >= 4) * (2 - (k - 4))
            for h in range(4 + k // 2, top + 1):
                put(side * (1 + k), h, -2, WHITE_WOOL if (h + k) % 3 else QUARTZ)
        put(side * 2, 9, -1, WHITE_WOOL); put(side * 2, 10, -1, WHITE_WOOL)


def harp(w, cx, cz, y=HY):
    """A giant golden harp on a quartz plinth (strings of chains), facing east-west."""
    fill(w, cx - 4, cx + 4, y, y, cz - 2, cz + 2, CHISELED_Q)
    for h in range(1, 15):
        w.set(cx - 3, y + h, cz, GOLD)                            # the pillar
    for k in range(0, 8):                                         # the curved neck along the top
        w.set(cx - 3 + k, y + 14 - int(round(k * k / 9)), cz, GOLD)
    for k in range(0, 7):                                         # the soundboard, diagonal
        w.set(cx + 4 - k // 2, y + 1 + k, cz, RAW_GOLD)
    for k in range(4):
        w.set(cx + 4 - k, y + 1, cz, RAW_GOLD)
    for sx in range(-2, 4):                                       # the strings
        top = y + 14 - int(round((sx + 3) ** 2 / 9)) - 1
        bot = y + 1 + max(0, (4 - sx) * 2 - 1) if sx >= 2 else y + 2
        for h in range(bot, top + 1):
            if w.get(cx + sx, h, cz) == AIR:
                w.set(cx + sx, h, cz, CHAIN)
    w.set(cx - 3, y + 15, cz, END_ROD)
    w.clear(cx - 5, cx + 5, cz - 3, cz + 3)


def pegasus(w, cx, cz, y=HY):
    """A winged horse statue, white quartz with golden wings and hooves, facing east."""
    fill(w, cx - 5, cx + 5, y, y + 1, cz - 3, cz + 3, CHISELED_Q)
    for (lx, lz) in ((-3, -1), (-3, 1), (2, -1), (2, 1)):        # legs
        fill(w, cx + lx, cx + lx, y + 2, y + 4, cz + lz, cz + lz, QUARTZ)
        w.set(cx + lx, y + 2, cz + lz, GOLD)
    fill(w, cx - 4, cx + 3, y + 5, y + 7, cz - 1, cz + 1, QUARTZ)  # body
    fill(w, cx + 4, cx + 5, y + 7, y + 9, cz, cz, QUARTZ)         # neck
    fill(w, cx + 5, cx + 7, y + 10, y + 11, cz - 1, cz + 1, SMOOTH_Q)   # head
    w.set(cx + 8, y + 10, cz, SMOOTH_Q)
    w.set(cx + 5, y + 12, cz, GOLD)                               # mane / forelock
    fill(w, cx + 3, cx + 3, y + 8, y + 11, cz, cz, GOLD)
    fill(w, cx - 5, cx - 5, y + 4, y + 7, cz, cz, GOLD)           # tail
    for side in (-1, 1):                                          # wings
        for k in range(1, 6):
            fill(w, cx - 2, cx + 1 - k // 2, y + 7 + k, y + 7 + k, cz + side * (1 + k), cz + side * (1 + k), GOLD if k % 2 else YELLOW_WOOL)
    w.clear(cx - 6, cx + 9, cz - 7, cz + 7)


def pavilion(w, cx, cz, r=7, y=HY):
    """A round music pavilion: quartz columns, a gold dome, note blocks and a jukebox."""
    for x in range(cx - r - 1, cx + r + 2):
        for z in range(cz - r - 1, cz + r + 2):
            d = math.hypot(x - cx, z - cz)
            if d <= r + 0.4:
                w.set(x, y, z, SMOOTH_Q if d < r - 0.6 else CHISELED_Q)
                fill(w, x, x, y + 1, y + 8, z, z, AIR)
    for a in range(0, 360, 45):
        x, z = int(round(cx + math.cos(math.radians(a)) * (r - 1))), int(round(cz + math.sin(math.radians(a)) * (r - 1)))
        fill(w, x, x, y + 1, y + 6, z, z, QPILLAR)
        w.set(x, y + 7, z, GOLD)
    for k in range(0, 6):
        rr = r * math.cos(math.radians(k * 15))
        disk(w, cx, cz, rr, y + 7 + k, GOLD, r0=rr - 1.3 if k < 5 else -1)
    w.set(cx, y + 13, cz, END_ROD)
    w.set(cx, y + 6, cz, HANG_LANTERN); w.set(cx, y + 7, cz, CHAIN) if w.get(cx, y + 7, cz) == AIR else None
    for (a, c) in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2)):
        w.set(cx + a, y + 1, cz + c, NOTEBLOCK)
    w.set(cx, y + 1, cz, JUKEBOX)
    w.clear(cx - r - 2, cx + r + 2, cz - r - 2, cz + r + 2)


def fountain(w, cx, cz, r=3.5, y=SURF):
    for x in range(int(cx - r) - 1, int(cx + r) + 2):
        for z in range(int(cz - r) - 1, int(cz + r) + 2):
            d = math.hypot(x - cx, z - cz)
            if d <= r - 0.6:
                w.set(x, y, z, WATER); w.set(x, y - 1, z, SMOOTH_Q)
            elif d <= r + 0.5:
                w.set(x, y + 1, z, CHISELED_Q)
    fill(w, cx, cx, y, y + 2, cz, cz, QPILLAR)
    w.set(cx, y + 3, cz, GOLD); w.set(cx, y + 4, cz, WATER)


# ---------------------------------------------------------------- the Throne Castle
def throne_castle(w):
    x0, x1, z0, z1 = CASTLE
    floor_under(w, x0 - 8, x1 + 8, z0 - 8, z1 + 2)
    # courtyard floor
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            w.set(x, SURF, z, SMOOTH_Q if (x // 3 + z // 3) % 2 else QUARTZ)
            fill(w, x, x, HY, HY + 30, z, z, AIR)
    for z in range(z1, KEEP[3] - 1, -1):
        fill(w, -2, 2, SURF, SURF, z, z, GOLD)
    w.clear(x0 - 8, x1 + 8, z0 - 8, z1 + 2)
    # outer wall with gold top and crenellations
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x0 + 1, x1 - 1, x1) or z in (z0, z0 + 1, z1 - 1, z1):
                fill(w, x, x, HY, HY + 9, z, z, QBRICKS)
                w.set(x, HY + 4, z, SMOOTH_Q)
                w.set(x, HY + 9, z, GOLD)
                if (x + z) % 2 == 0 and (x in (x0, x1) or z in (z0, z1)):
                    w.set(x, HY + 10, z, QUARTZ)
    for x in range(-3, 4):                                        # the gate
        top = HY + 5 + int(round(math.sqrt(max(0, 10 - x * x)) * 0.7))
        fill(w, x, x, HY, top, z1 - 1, z1, AIR)
        w.set(x, top + 1, z1, GOLD)
    for side in (-1, 1):
        pw.tower(w, 6 * side, z1, 3, HY, HY + 12, 7, [GOLD, YELLOW_C], band=GOLD, glass=YELLOW_GLASS, flag=WHITE_WOOL,
                 body=QUARTZ, tip=GOLD)
    for cx in (x0, x1):
        for cz in (z0, z1):
            pw.tower(w, cx, cz, 5, HY, HY + 16, 11, [GOLD, GOLD, YELLOW_C], band=GOLD, glass=YELLOW_GLASS, flag=WHITE_WOOL,
                     body=QUARTZ, tip=GOLD)
    # courtyard: fountains, blossom trees, flower beds, angel statues by the gate
    for side in (-1, 1):
        fountain(w, 22 * side, -52)
        for (tx, tz) in ((32 * side, -50), (32 * side, -66), (32 * side, -82), (32 * side, -96)):
            w.set(tx, SURF, tz, GRASS)
            pw.cherry_tree(w, tx, HY, tz, 0.9)
        for x in range(10, 19):
            for z in range(-58, -46):
                if (x + z) % 3 and abs(z + 52) < 5:
                    w.set(x * side, SURF, z, GRASS)
                    w.set(x * side, HY, z, w.rng.choice([WHITE_TULIP, LILY_VALLEY, OXEYE, FLOWERS[3]]))
    angel_statue(w, -13, z1 + 7, "south")
    angel_statue(w, 13, z1 + 7, "south")
    keep(w)


def keep(w):
    x0, x1, z0, z1 = KEEP
    top = HY + 18
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            wall = x in (x0, x1) or z in (z0, z1)
            fill(w, x, x, HY, top, z, z, QUARTZ if wall else AIR)
            w.set(x, SURF, z, SMOOTH_Q)
            w.set(x, top, z, QUARTZ)
            if wall:
                w.set(x, top - 1, z, GOLD)
                if (x + z) % 2 == 0:
                    w.set(x, top + 1, z, CHISELED_Q)
    for x in range(x0, x1 + 1, 4):                                # pilasters
        for z in (z0, z1):
            fill(w, x, x, HY, top - 2, z, z, QPILLAR)
    for z in range(z0, z1 + 1, 4):
        for x in (x0, x1):
            fill(w, x, x, HY, top - 2, z, z, QPILLAR)
    # tall windows, yellow and white glass
    for z in range(z1 - 4, z0 + 3, -6):
        for x in (x0, x1):
            for zz in (z, z - 1):
                fill(w, x, x, HY + 3, HY + 12, zz, zz, YELLOW_GLASS if (z // 6) % 2 else WHITE_GLASS)
    for x in (-14, -8, 8, 14):
        fill(w, x, x + 1, HY + 4, HY + 12, z1, z1, YELLOW_GLASS)
    # the great door
    for x in range(-2, 3):
        fill(w, x, x, HY, HY + 6, z1, z1, AIR)
    fill(w, -3, 3, HY + 7, HY + 7, z1, z1, GOLD)
    # the aisle
    for z in range(z0 + 1, z1):
        fill(w, -1, 1, HY, HY, z, z, YELLOW_CARPET)
        w.set(-2, HY, z, WHITE_CARPET); w.set(2, HY, z, WHITE_CARPET)
    # golden-topped pillars and chandeliers
    for z in range(z1 - 4, z0 + 5, -6):
        for x in (-14, 14):
            fill(w, x, x, HY, top - 3, z, z, QPILLAR)
            w.set(x, top - 2, z, GOLD); w.set(x, HY, z, GOLD)
    for z in (-68, -78):
        for x in (-7, 7):
            pw.chandelier(w, x, z, top - 1, top - 5, hub=GOLD, light=HANG_LANTERN, candle=YELLOW_CANDLE)
    # the dais: three steps up to the thrones
    for k in range(3):
        z = -86 - k
        for x in range(-11, 12):
            w.set(x, HY + k, z, QSTAIRS[3])
            fill(w, x, x, HY, HY + k - 1, z, z, SMOOTH_Q)
    for z in range(z0 + 1, -88):
        fill(w, -11, 11, HY, HY + 2, z, z, SMOOTH_Q)
        fill(w, -1, 1, HY + 3, HY + 3, z, z, YELLOW_CARPET)
    yb = HY + 3
    # the great golden throne
    fill(w, -2, 2, yb, yb, -95, -92, GOLD)
    fill(w, -1, 1, yb + 1, yb + 1, -94, -92, YELLOW_CARPET)
    for x in (-2, 2):
        fill(w, x, x, yb + 1, yb + 2, -95, -92, GOLD)
        w.set(x, yb + 3, -92, END_ROD)
    fill(w, -2, 2, yb, yb + 10, -96, -96, GOLD)
    fill(w, -1, 1, yb + 2, yb + 8, -96, -96, WHITE_WOOL)
    fill(w, -1, 1, yb + 11, yb + 11, -96, -96, GOLD)
    w.set(0, yb + 12, -96, GLOWSTONE); w.set(-2, yb + 11, -96, END_ROD); w.set(2, yb + 11, -96, END_ROD)
    w.set(0, yb + 13, -96, GOLD)
    # two smaller thrones
    for x in (-7, 7):
        pw.throne(w, x, -93, yb, 5, YELLOW_CARPET, mat=GOLD, back=QUARTZ, deco=GOLD, side=END_ROD)
    # the golden sun on the back wall
    for y in range(yb, top - 1):
        for x in range(-9, 10):
            d = math.hypot(x, (y - (yb + 8)) * 1.0)
            ang = math.degrees(math.atan2(y - (yb + 8), x)) % 30
            if (d <= 3.4) or (3.4 < d <= 8.5 and ang < 7):
                if w.get(x, y, z0 + 1) == AIR:
                    w.set(x, y, z0 + 1, GLOWSTONE if d <= 2.2 else GOLD)
    # a ladder to the roof (north-east corner) and a lookout on the roof
    for y in range(HY, top + 1):
        w.set(x1 - 1, y, z1 - 2, LADDERS[4])
    w.set(x1 - 1, top, z1 - 2, LADDERS[4])
    fill(w, x1 - 1, x1 - 1, top + 1, top + 1, z1 - 2, z1 - 2, AIR)
    # the Great Tower on the roof, with the royal treasure
    pw.tower(w, 0, -79, 7, top + 1, top + 24, 14, [GOLD, GOLD, YELLOW_C], room=(top + 1, [90]), band=GOLD,
             glass=YELLOW_GLASS, flag=WHITE_WOOL, body=QUARTZ, floor=GOLD, light=LANTERN, tip=GOLD)
    w.chest("royal treasure", 0, top + 2, -84, ROYAL_TREASURE, "south")
    pw.chandelier(w, 0, -79, top + 20, top + 12, hub=GOLD, light=HANG_LANTERN, candle=0)


# ---------------------------------------------------------------- the Crystal Palace
def crystal_palace(w):
    cx, cz = PALACE
    x0, x1, z0, z1 = cx - 14, cx + 14, cz - 14, cz + 14
    floor_under(w, x0 - 4, x1 + 4, z0 - 4, z1 + 8)
    top = HY + 12
    for x in range(x0 - 3, x1 + 4):
        for z in range(z0 - 3, z1 + 8):
            w.set(x, SURF, z, SMOOTH_Q if (x + z) % 2 else QUARTZ)
            fill(w, x, x, HY, HY + 30, z, z, AIR)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            wall = x in (x0, x1) or z in (z0, z1)
            if wall:
                frame = (x - x0) % 4 == 0 and (z - z0) % 4 == 0 or (x in (x0, x1) and z in (z0, z1))
                for y in range(HY, top + 1):
                    m = QPILLAR if (x - x0) % 4 == 0 and z in (z0, z1) or (z - z0) % 4 == 0 and x in (x0, x1) else \
                        (LBLUE_GLASS if (y - HY) % 4 == 1 else WHITE_GLASS)
                    if y in (HY, top):
                        m = GOLD if y == top else CHISELED_Q
                    w.set(x, y, z, m)
            else:
                w.set(x, SURF, z, DIAMOND if (x - cx) % 6 == 0 and (z - cz) % 6 == 0 else SMOOTH_Q)
    for x in range(cx - 2, cx + 3):                               # door
        fill(w, x, x, HY + 1, HY + 5, z1, z1, AIR)
        w.set(x, HY, z1, SMOOTH_Q)
    # the glass dome with golden ribs
    R = 14
    for y in range(0, R + 1):
        rr = math.sqrt(max(0, R * R - y * y))
        for x in range(cx - R, cx + R + 1):
            for z in range(cz - R, cz + R + 1):
                d = math.hypot(x - cx, z - cz)
                if rr - 1.2 < d <= rr + 0.2 and max(abs(x - cx), abs(z - cz)) <= 14:
                    ang = math.degrees(math.atan2(z - cz, x - cx)) % 45
                    w.set(x, top + y, z, GOLD if ang < 5 or ang > 40 else WHITE_GLASS)
    for k in range(3):
        w.set(cx, top + R + 1 + k, cz, GOLD if k < 2 else END_ROD)
    for (tx, tz) in ((x0, z0), (x0, z1), (x1, z0), (x1, z1)):
        pw.tower(w, tx, tz, 3, HY, top + 6, 8, [LBLUE_C, WHITE_C], band=GOLD, glass=LBLUE_GLASS, flag=WHITE_WOOL,
                 body=QUARTZ, tip=GOLD)
    # inside: an aisle, a pool, end-rod chandeliers and the Crystal Throne
    for z in range(cz - 9, z1):
        fill(w, cx - 1, cx + 1, HY, HY, z, z, LBLUE_CARPET)
    for x in range(cx - 3, cx + 4):
        for z in range(cz - 1, cz + 6):
            if math.hypot(x - cx, (z - cz - 2.5) * 1.3) <= 3.2:
                w.set(x, SURF, z, WATER); w.set(x, SURF - 1, z, SEA_LANTERN)
                w.set(x, HY, z, AIR)
    for z in range(cz - 1, cz + 6):                               # a crystal bridge over the pool
        w.set(cx, HY, z, AIR); w.set(cx, SURF, z, DIAMOND)
    yb = HY + 1
    fill(w, cx - 4, cx + 4, HY, HY, cz - 13, cz - 9, DIAMOND)
    fill(w, cx - 1, cx + 1, yb, yb, cz - 11, cz - 10, LBLUE_GLASS)
    fill(w, cx - 2, cx + 2, yb, yb + 7, cz - 12, cz - 12, LBLUE_GLASS)
    fill(w, cx - 1, cx + 1, yb + 1, yb + 5, cz - 12, cz - 12, DIAMOND)
    w.set(cx - 2, yb + 1, cz - 11, DIAMOND); w.set(cx + 2, yb + 1, cz - 11, DIAMOND)
    for x in (cx - 2, cx, cx + 2):
        w.set(x, yb + 8, cz - 12, AMETHYST_CLUSTER)
    w.set(cx, yb + 9, cz - 12, AIR)
    w.chest("crystal treasure", cx + 4, HY + 1, cz - 12, CRYSTAL_TREASURE, "south")
    for (lx, lz) in ((-7, -7), (7, -7), (-7, 7), (7, 7)):
        for y in range(top - 3, top):
            w.set(cx + lx, y, cz + lz, CHAIN)
        w.set(cx + lx, top - 4, cz + lz, SEA_LANTERN)
        for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            w.set(cx + lx + a, top - 4, cz + lz + c, END_ROD_DOWN)
    # a gold path to Golden Avenue
    for x in range(8, cx - 2):
        fill(w, x, x, SURF, SURF, -20, -18, GOLD)
    for z in range(z1 + 1, -17):
        fill(w, cx - 1, cx + 1, SURF, SURF, z, z, GOLD)
    w.clear(x0 - 4, x1 + 4, z0 - 4, z1 + 8)
    w.clear(8, cx, -21, -17)


# ---------------------------------------------------------------- the Golden City
def house(w, cx, cz, front, i):
    """A white-and-gold house, 11 x 9, two floors, door facing `front` (+1 south, -1 north)."""
    x0, x1 = cx - 5, cx + 5
    z0, z1 = cz - 4, cz + 4
    h1, h2 = HY + 4, HY + 8
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            wall = x in (x0, x1) or z in (z0, z1)
            corner = x in (x0, x1) and z in (z0, z1)
            fill(w, x, x, HY, h2, z, z, (GOLD if corner else SMOOTH_Q) if wall else AIR)
            w.set(x, SURF, z, QUARTZ)
            w.set(x, h1, z, SMOOTH_Q if wall else CHISELED_Q if (x + z) % 2 else SMOOTH_Q)
            if wall:
                w.set(x, h1, z, GOLD)
    for x in range(x0 + 2, x1 - 1, 3):                            # windows
        for z in (z0, z1):
            for y in (HY + 1, HY + 2, h1 + 1, h1 + 2):
                w.set(x, y, z, YELLOW_PANE)
    for z in range(z0 + 2, z1 - 1, 3):
        for x in (x0, x1):
            for y in (HY + 1, HY + 2, h1 + 1, h1 + 2):
                w.set(x, y, z, YELLOW_PANE)
    dz = z1 if front > 0 else z0
    fill(w, cx - 1, cx + 1, HY, HY + 2, dz, dz, AIR)             # open doorway with a gold arch
    fill(w, cx - 2, cx + 2, HY + 3, HY + 3, dz, dz, GOLD)
    # roof: stepped gold pyramid
    for k in range(4):
        fill(w, x0 + k, x1 - k, h2 + 1 + k, h2 + 1 + k, z0 + k, z1 - k, GOLD if k % 2 == 0 else YELLOW_C)
        if k < 3:
            fill(w, x0 + k + 1, x1 - k - 1, h2 + 1 + k, h2 + 1 + k, z0 + k + 1, z1 - k - 1, AIR)
    w.set(cx, h2 + 5, cz, END_ROD)
    # inside: ladder up, bed, chest, lights, a bookshelf
    back = z0 + 1 if front > 0 else z1 - 1
    lad_face = 3 if front > 0 else 2                              # ladder on the back wall
    for y in range(HY, h1 + 1):
        w.set(x1 - 1, y, back, LADDERS[lad_face])
    w.set(x1 - 1, h1, back, LADDERS[lad_face])
    w.bed(x0 + 1, h1 + 1, back, 0 if front > 0 else 2, BED_WHITE if i % 2 else BED_YELLOW)
    w.chest(f"house {i}", x0 + 3, h1 + 1, back, HOUSE_TREATS[i % len(HOUSE_TREATS)], "south" if front > 0 else "north")
    w.set(x0 + 1, HY, back, pw.BOOKSHELF); w.set(x0 + 2, HY, back, pw.BOOKSHELF)
    w.set(cx, h1 - 1, cz, HANG_LANTERN); w.set(cx, h2, cz, GLOWSTONE)
    w.set(x0 + 1, HY, cz, pw.CRAFTING)
    w.set(x1 - 1, h1 + 1, cz, LANTERN)
    w.clear(x0 - 1, x1 + 1, z0 - 1, z1 + 1)


def golden_city(w):
    lane(w, 30, 98, 52)
    floor_under(w, 30, 100, 36, 68)
    n = 0
    for cx in (40, 56, 72, 88):
        for cz, front in ((43, 1), (61, -1)):
            house(w, cx, cz, front, n)
            n += 1
    lane(w, 8, 30, 52, lamps=False)
    w.counts["houses"] = n


# ---------------------------------------------------------------- the Watchtower, Gloom Isle, Garden Island
def watchtower(w):
    cx, cz = WATCHTOWER
    floor_under(w, cx - 6, cx + 6, cz - 6, cz + 6)
    top = HY + 20
    for x in range(cx - 3, cx + 4):
        for z in range(cz - 3, cz + 4):
            wall = abs(x - cx) == 3 or abs(z - cz) == 3
            fill(w, x, x, HY, top, z, z, QBRICKS if wall else AIR)
            w.set(x, SURF, z, SMOOTH_Q)
            w.set(x, top, z, SMOOTH_Q)
            if wall:
                w.set(x, top - 1, z, GOLD)
                if (x + z) % 2 == 0:
                    w.set(x, top + 1, z, QUARTZ)
    for y in range(HY + 4, top - 2, 5):
        for (x, z) in ((cx - 3, cz), (cx + 3, cz)):
            w.set(x, y, z, YELLOW_GLASS)
    fill(w, cx - 1, cx + 1, HY, HY + 2, cz + 3, cz + 3, AIR)      # door, south
    for y in range(HY, top + 1):                                  # ladder on the north wall inside
        w.set(cx, y, cz - 2, LADDERS[3])
    w.set(cx, top + 1, cz - 2, AIR)
    w.set(cx, top + 1, cz + 1, GOLD)
    w.set(cx, top + 2, cz + 1, BELL)
    w.bell = (cx, top + 2, cz + 1)
    for (a, c) in ((-2, 2), (2, 2)):
        fill(w, cx + a, cx + a, top + 1, top + 3, cz + c, cz + c, QPILLAR)
        w.set(cx + a, top + 4, cz + c, GOLD)
    fill(w, cx - 2, cx + 2, top + 5, top + 5, cz, cz + 2, GOLD)
    w.chest("watchtower", cx + 2, HY, cz - 2, WATCH_ITEMS, "east")
    # the broken bridge reaching toward Gloom Isle
    for x in range(cx - 4, cx - 44, -1):
        if (x + 1000) % 9 in (0, 1) and x < cx - 12:
            continue
        if x < cx - 36 and w.rng.random() < 0.5:
            continue
        fill(w, x, x, SURF, SURF, cz - 1, cz + 1, SMOOTH_Q if abs(x) % 2 else GOLD)
        fill(w, x, x, HY, HY + 3, cz - 1, cz + 1, AIR)
    for z in range(cz + 3, RAINBOW_Z - 2):                        # a path to Rainbow Way
        fill(w, cx - 1, cx + 1, SURF, SURF, z, z, GOLD)
    w.clear(cx - 6, cx + 6, cz - 6, RAINBOW_Z)


def gloom_isle(w):
    cx, cz = GLOOM_ISLE
    top = SURF - 8
    r, m = blob_mask(cx, cz, 26, 22, w.seed + 77, 0.2)
    X, Z = grid(X0, X1 - 1, Z0, Z1 - 1)
    thick = 3 + 12 * np.sqrt(np.clip(1 - r, 0, 1)) * (0.5 + 0.6 * fw.fbm2(X, Z, 6, w.seed + 78))
    cloud_body(w, m, top, thick, w.seed + 79, top_mats=(BLACKSTONE, BLACKSTONE, DEEPSLATE_TILES, POL_BLACKSTONE),
               body=(GRAY_WOOL, BLACK_WOOL, GRAY_WOOL, LGRAY_WOOL), rim=False)
    rng = w.rng
    # the dark spire
    sx, sz = cx - 9, cz - 6
    for y in range(top + 1, top + 30):
        rr = 4.5 * (1 - (y - top) / 32) + 0.5
        for x in range(sx - 5, sx + 6):
            for z in range(sz - 5, sz + 6):
                d = math.hypot(x - sx, z - sz)
                if d <= rr:
                    w.set(x, y, z, PURPLE_GLASS if (d > rr - 1 and (y % 5 == 0)) else PB_BRICKS if d > rr - 1.2 else AIR)
    w.set(sx, top + 30, sz, CRYING)
    # the gloom portal: a ring of crying obsidian standing up, facing Heaven (east)
    px, pz = cx + 10, cz
    for a in range(0, 360, 12):
        y = top + 6 + int(round(math.sin(math.radians(a)) * 5))
        z = pz + int(round(math.cos(math.radians(a)) * 4))
        w.set(px, y, z, CRYING if a % 24 else OBSIDIAN)
    for y in range(top + 2, top + 11):
        for z in range(pz - 3, pz + 4):
            if ((y - top - 6) / 4.5) ** 2 + ((z - pz) / 3.5) ** 2 < 0.75:
                w.set(px, y, z, PURPLE_GLASS)
    # crystals and soul lanterns
    for _ in range(40):
        x, z = rng.randint(cx - 22, cx + 22), rng.randint(cz - 18, cz + 18)
        if m[x - X0, z - Z0] and w.get(x, top + 1, z) == AIR:
            w.set(x, top + 1, z, rng.choice([AMETHYST_CLUSTER, AMETHYST_CLUSTER, SOUL_LANTERN]))
            if rng.random() < 0.3:
                w.set(x, top, z, AMETHYST)


def garden_island(w):
    cx, cz = GARDEN
    r, m = blob_mask(cx, cz, 34, 30, w.seed + 91, 0.12)
    X, Z = grid(X0, X1 - 1, Z0, Z1 - 1)
    thick = 4 + 10 * np.sqrt(np.clip(1 - r, 0, 1)) * (0.6 + 0.5 * fw.fbm2(X, Z, 6, w.seed + 92))
    cloud_body(w, m, SURF, thick, w.seed + 93, rim=False)
    rng = w.rng
    for i, k in np.argwhere(m & (r < 0.92)):
        x, z = int(i + X0), int(k + Z0)
        w.set(x, SURF, z, GRASS); w.set(x, SURF - 1, z, DIRT)
    # pond
    for x in range(cx - 8, cx + 9):
        for z in range(cz + 4, cz + 17):
            d = math.hypot((x - cx) / 7, (z - cz - 10) / 5.5)
            if d < 1:
                w.set(x, SURF, z, WATER); w.set(x, SURF - 1, z, WATER if d < 0.6 else DIRT)
                if rng.random() < 0.1:
                    w.set(x, HY, z, LILY_PAD)
    # a little gazebo and the Tree of Light
    pavilion(w, cx - 12, cz - 8, 5)
    tx, tz = cx + 10, cz - 8
    for k in range(9):
        w.set(tx, HY + k, tz, BIRCH_LOG)
    for (a, c, h) in ((1, 0, 6), (-1, 0, 7), (0, 1, 5), (0, -1, 8)):
        for s in range(1, 3):
            w.set(tx + a * s, HY + h + s, tz + c * s, BIRCH_LOG)
    for y in range(HY + 6, HY + 14):
        rr = 5.5 - abs(y - (HY + 10)) * 0.9
        for x in range(tx - 6, tx + 7):
            for z in range(tz - 6, tz + 7):
                if math.hypot(x - tx, z - tz) <= rr + rng.uniform(-0.6, 0.3):
                    w.set(x, y, z, AZALEA_LEAVES if rng.random() < 0.6 else CHERRY_LEAVES, only_air=True)
    for _ in range(12):
        x, z = tx + rng.randint(-5, 5), tz + rng.randint(-5, 5)
        for y in range(HY + 6, HY + 3, -1):
            if w.get(x, y, z) == AIR and w.get(x, y + 1, z) in (AZALEA_LEAVES, CHERRY_LEAVES):
                w.set(x, y, z, pw.HANGING_LANTERN if rng.random() < 0.5 else SHROOMLIGHT)
                break
    # blossom trees and flowers everywhere else
    trees = 0
    for _ in range(400):
        x, z = rng.randint(cx - 30, cx + 30), rng.randint(cz - 26, cz + 26)
        if w.get(x, SURF, z) != GRASS or w.get(x, HY, z) != AIR:
            continue
        if math.hypot(x - tx, z - tz) < 9 or math.hypot(x - (cx - 12), z - (cz - 8)) < 8:
            continue
        if rng.random() < 0.05 and trees < 9:
            if pw.cherry_tree(w, x, HY, z, 0.8):
                trees += 1
        else:
            if rng.random() < 0.15:
                lo, hi = rng.choice(DOUBLE_FLOWERS)
                w.set(x, HY, z, lo); w.set(x, HY + 1, z, hi)
            else:
                w.set(x, HY, z, rng.choice([WHITE_TULIP, LILY_VALLEY, OXEYE, SHORT_GRASS] + FLOWERS[:6]))
    pegasus(w, cx - 18, cz + 12)


def rainbow_bridge(w):
    """From the east end of Rainbow Way to the Garden Island: seven colours wide, arching up and down."""
    xa = max(x for x in range(0, 140) if w.main[x - X0, RAINBOW_Z - Z0]) - 1
    xb = min(x for x in range(xa + 20, GARDEN[0]) if w.get(x, SURF, RAINBOW_Z) == GRASS) + 1
    n = xb - xa
    for x in range(xa, xb + 1):
        t = (x - xa) / n
        rise = int(round(math.sin(math.pi * t) * 6))
        for k, z in enumerate(range(RAINBOW_Z - 3, RAINBOW_Z + 4)):
            fill(w, x, x, SURF + rise + 1, SURF + rise + 4, z, z, AIR)
            w.set(x, SURF + rise, z, RAINBOW7[k])
        w.set(x, SURF + rise + 1, RAINBOW_Z - 4, WHITE_WOOL if x % 2 else AIR)
        w.set(x, SURF + rise, RAINBOW_Z - 4, WHITE_WOOL)
        w.set(x, SURF + rise + 1, RAINBOW_Z + 4, WHITE_WOOL if x % 2 else AIR)
        w.set(x, SURF + rise, RAINBOW_Z + 4, WHITE_WOOL)
        if x % 8 == 0:
            for z in (RAINBOW_Z - 4, RAINBOW_Z + 4):
                w.set(x, SURF + rise + 1, z, WHITE_WOOL); w.set(x, SURF + rise + 2, z, END_ROD)
    w.clear(xa, xb, RAINBOW_Z - 5, RAINBOW_Z + 5)


# ---------------------------------------------------------------- parkour
class Course:
    def __init__(self, name):
        self.name, self.pads, self.checkpoints, self.start, self.finish = name, [], [], None, None


def pad(w, x, y, z, size, mat, puffy=True):
    """A floating pad with its top at y (you stand at y + 1); (x, z) is the corner."""
    for a in range(size):
        for c in range(size):
            w.set(x + a, y, z + c, mat)
            w.set(x + a, y - 1, z + c, WHITE_WOOL)
            w.fill(x + a, x + a, y + 1, y + 3, z + c, z + c, AIR)
    w.no_clouds.append((x + size / 2, y, z + size / 2))


def course_path(points, spacing):
    """Even steps along a polyline of (x, z, y) waypoints."""
    out = []
    for (ax, az, ay), (bx, bz, by) in zip(points, points[1:]):
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(round(L / spacing)))
        for i in range(n):
            t = i / n
            out.append((ax + (bx - ax) * t, az + (bz - az) * t, ay + (by - ay) * t))
    out.append(points[-1])
    return out


def gap(a, b):
    """Air between pads a and b (x, z, top_y, size), in blocks."""
    ax, az, ay, asz = a
    bx, bz, by, bsz = b
    gx = max(0, max(ax, bx) - min(ax + asz, bx + bsz))
    gz = max(0, max(az, bz) - min(az + asz, bz + bsz))
    return max(gx, gz) if min(gx, gz) == 0 else math.hypot(gx, gz)


def gap_ok(a, b, longest=2):
    """Can you jump from pad a to pad b (without sprinting)? Flat: `longest` blocks of air. One block up: 1.5 at most.
    Down: one more than flat. Corner-to-corner jumps count their diagonal length."""
    dy = b[2] - a[2]
    g = gap(a, b)
    if dy > 1:
        return False
    if dy == 1:
        return g <= 1.5
    if dy < 0:
        return g <= longest + 1
    return g <= longest


def pull_together(pads, longest):
    for i in range(1, len(pads)):
        for _ in range(10):
            if gap_ok(pads[i - 1], pads[i], longest) or gap(pads[i - 1], pads[i]) < 0.5:
                break
            px, pz, py, s = pads[i]
            qx, qz = pads[i - 1][0] + pads[i - 1][3] / 2 - s / 2, pads[i - 1][1] + pads[i - 1][3] / 2 - s / 2
            pads[i] = (px + (1 if qx > px else -1 if qx < px else 0), pz + (1 if qz > pz else -1 if qz < pz else 0), py, s)


def cloud_hop(w):
    """The easy course: 3x3 cloud pads with short gaps, off the south-west edge, ending at the Training Grounds."""
    c = Course("Cloud Hop")
    way = [(-46, 104, SURF), (-72, 118, SURF + 2), (-104, 122, SURF + 4), (-128, 108, SURF + 6), (-138, 84, SURF + 5),
           (-136, 60, SURF + 3), (-126, 38, SURF + 1), (-120, RAINBOW_Z, SURF)]
    pts = course_path(way, 4.6)
    pads = []
    for i, (x, z, y) in enumerate(pts):
        y = int(round(y))
        if pads and y > pads[-1][2] + 1:
            y = pads[-1][2] + 1
        big = i == 0 or i == len(pts) - 1 or i % 6 == 0
        size = 5 if big else 3 if i % 4 != 2 else 2
        px, pz = int(round(x)) - size // 2, int(round(z)) - size // 2
        pads.append((px, pz, y, size))
    pull_together(pads, 2)                                        # easy: never more than two blocks of air, one going up
    for i, (px, pz, py, s) in enumerate(pads):
        mat = GOLD if s == 2 else SNOW if i % 2 else WHITE_WOOL
        pad(w, px, py, pz, s, mat)
        mid = (px + s // 2, py + 1, pz + s // 2)
        if i == 0:
            c.start = mid
        elif i == len(pads) - 1:
            c.finish = mid
        elif s == 5:
            c.checkpoints.append(mid)
        if s == 5 or i == 0:
            w.set(mid[0], mid[1], mid[2], PLATE)
            w.set(mid[0], py, mid[2], GOLD)
    fx, fy, fz = c.finish
    w.set(fx, fy, fz, PLATE)
    w.chest("cloud hop prize", fx + 2, fy, fz - 2, CLOUD_HOP_PRIZE, "east")
    # a cloud path from the gates' porch to the start
    sx, sy, sz = c.start
    for x in range(sx + 2, -7):
        for z in range(sz - 1, sz + 2):
            if w.get(x, SURF, z) == AIR:
                fill(w, x, x, SURF - 3, SURF - 1, z, z, WHITE_WOOL)
            w.set(x, SURF, z, GOLD if z != sz else SMOOTH_Q)
            fill(w, x, x, HY, HY + 3, z, z, AIR)
    w.clear(sx, -7, sz - 3, sz + 3)
    # the bridge home from the finish to Rainbow Way
    for x in range(fx + 3, -97):
        fill(w, x, x, fy - 1, fy - 1, fz - 1, fz + 1, SMOOTH_Q)
        fill(w, x, x, fy - 1, fy - 1, fz - 2, fz - 2, GOLD); fill(w, x, x, fy - 1, fy - 1, fz + 2, fz + 2, GOLD)
        fill(w, x, x, fy, fy + 3, fz - 2, fz + 2, AIR)
    c.pads = pads
    w.courses.append(c)
    w.counts["cloud hop pads"] = len(pads)


def halo_climb(w):
    """The harder course: gold pads spiralling round a tall pillar, up to a golden halo. A light beam takes you down."""
    c = Course("Halo Climb")
    cx, cz = -104, -88
    base = SURF
    for y in range(SURF - 6, SURF + 34):
        disk(w, cx, cz, 2.4, y, QPILLAR if y % 6 else GOLD)
    fill(w, cx - 4, cx + 4, SURF - 1, SURF, cz - 4, cz + 4, SMOOTH_Q)
    edge_x = cx + 6
    while not w.main[edge_x + 3 - X0, cz - Z0]:                   # bridge from Heaven's edge to the pillar
        edge_x += 1
    for x in range(cx + 5, edge_x + 3):
        fill(w, x, x, SURF, SURF, cz - 1, cz + 1, GOLD if x % 2 else SMOOTH_Q)
        fill(w, x, x, HY, HY + 3, cz - 1, cz + 1, AIR)
    R = 6.5
    pads = [(int(round(cx + R)) - 1, cz - 1, SURF, 2)]            # start pad, on the base platform
    ang, y = 0.0, SURF
    step = 2 * math.asin(3.2 / 2 / R)                             # pad centres 3.2 apart: about one block of air
    while y < SURF + 30:
        ang += step
        y += 1
        x, z = cx + math.cos(ang) * R, cz + math.sin(ang) * R
        pads.append((int(round(x - 1)), int(round(z - 1)), y, 2))
    pull_together(pads, 2)
    for i, (px, pz, py, s) in enumerate(pads):
        if i == 0:
            continue
        pad(w, px, py, pz, s, GOLD if i % 3 else SMOOTH_Q, puffy=False)
        if i % 8 == 0:
            c.checkpoints.append((px, py + 1, pz))
            w.set(px, py + 1, pz, PLATE)
    c.start = (pads[0][0], SURF + 1, pads[0][1])
    w.set(*c.start, PLATE)
    # the halo at the top
    top = pads[-1][2]
    ty = top + 1
    lx, lz = cx, cz
    for x in range(lx - 6, lx + 7):
        for z in range(lz - 6, lz + 7):
            d = math.hypot(x - lx, z - lz)
            if d <= 4.4:                                          # small enough to keep clear of the pads below
                w.set(x, top, z, SMOOTH_Q if d < 3.4 else GOLD)
                fill(w, x, x, ty, ty + 3, z, z, AIR)
    # join the last pad to the halo
    lp = pads[-1]
    for t in range(0, 11):
        x = int(round(lp[0] + (lx - lp[0]) * t / 10)); z = int(round(lp[1] + (lz - lp[1]) * t / 10))
        fill(w, x, x + 1, top, top, z, z + 1, GOLD)
    disk(w, lx, lz, 6.4, ty + 8, GOLD, r0=5.4)
    for a in range(0, 360, 60):
        w.set(int(round(lx + math.cos(math.radians(a)) * 5.9)), ty + 8, int(round(lz + math.sin(math.radians(a)) * 5.9)), GLOWSTONE)
    c.finish = (lx + 2, ty, lz)
    w.set(*c.finish, PLATE)
    w.chest("halo prize", lx - 2, ty, lz, HALO_PRIZE, "east")
    beam_pad = (lx, ty, lz - 3)
    w.set(beam_pad[0], top, beam_pad[2], YELLOW_GLASS)
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        w.set(beam_pad[0] + a * 2, ty, beam_pad[2] + b * 2, END_ROD)
    w.beams.append({"pad": beam_pad, "to": (edge_x + 2, HY, cz)})
    c.pads = pads
    w.courses.append(c)
    w.counts["halo climb pads"] = len(pads)


# ---------------------------------------------------------------- the Angel Training Grounds
def maze_cells(n, rng):
    walls = {(x, z): [True, True] for x in range(n) for z in range(n)}   # east, south wall of each cell
    seen, stack = {(0, 0)}, [(0, 0)]
    while stack:
        x, z = stack[-1]
        nb = [(x + dx, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, z + dz) in walls and (x + dx, z + dz) not in seen]
        if not nb:
            stack.pop()
            continue
        nx, nz = rng.choice(nb)
        if nx != x:
            walls[(min(x, nx), z)][0] = False
        else:
            walls[(x, min(z, nz))][1] = False
        seen.add((nx, nz))
        stack.append((nx, nz))
    return walls


def training_grounds(w):
    x0, x1, z0, z1 = TRAIN
    floor_under(w, x0 - 2, x1, z0, z1)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            w.set(x, SURF, z, SNOW if (x + z) % 7 else WHITE_WOOL)
            fill(w, x, x, HY, HY + 8, z, z, AIR)
    w.clear(x0 - 2, x1 + 2, z0 - 2, z1 + 2)
    c = Course("Training Grounds")
    zt = z0 + 6                                                   # the first leg runs west along zt
    def track(xa, xb, z):
        for x in range(min(xa, xb), max(xa, xb) + 1):
            for dz in (-1, 0, 1):
                w.set(x, SURF, z + dz, SMOOTH_Q)
            w.set(x, SURF, z - 2, GOLD); w.set(x, SURF, z + 2, GOLD)
    track(x1 - 2, x0 + 4, zt)
    # start arch
    sx = x1 - 3
    for dz in (-3, 3):
        fill(w, sx, sx, HY, HY + 4, zt + dz, zt + dz, QPILLAR)
    fill(w, sx, sx, HY + 5, HY + 5, zt - 3, zt + 3, GOLD)
    c.start = (sx, HY, zt)
    w.set(*c.start, PLATE)
    # hurdles
    for hx in (sx - 4, sx - 7, sx - 10, sx - 13):
        fill(w, hx, hx, HY, HY, zt - 1, zt + 1, CHISELED_Q)
    # balance beam over a cloud pit
    px0, px1 = sx - 32, sx - 17
    for x in range(px0, px1 + 1):
        for z in range(zt - 4, zt + 5):
            fill(w, x, x, SURF - 3, SURF, z, z, AIR)
            w.set(x, SURF - 4, z, WHITE_WOOL)
    prev = None
    for x in range(px0, px1 + 1):
        wob = int(round(math.sin((x - px0) / 3.0)))
        w.set(x, SURF, zt + wob, GOLD)
        if prev is not None and prev != wob:
            w.set(x, SURF, zt + prev, GOLD)                       # no corner-only steps
        prev = wob
    for y in range(SURF - 3, SURF + 1):
        w.set(px0, y, zt + 3, LADDERS[5]) if w.get(px0 - 1, y, zt + 3) != AIR else None
        w.set(px1, y, zt - 3, LADDERS[4]) if w.get(px1 + 1, y, zt - 3) != AIR else None
    c.checkpoints.append((px0 - 2, HY, zt))
    w.set(px0 - 2, HY, zt, PLATE)
    # stepping posts over a second pit
    qx0, qx1 = px0 - 16, px0 - 5
    for x in range(qx0, qx1 + 1):
        for z in range(zt - 4, zt + 5):
            fill(w, x, x, SURF - 3, SURF, z, z, AIR)
            w.set(x, SURF - 4, z, WHITE_WOOL)
    x, k, posts = qx1 - 2, 0, []
    while True:
        h = SURF + (k % 2)
        fill(w, x - 1, x, SURF - 3, h, zt - 1, zt, QPILLAR)
        fill(w, x - 1, x, h, h, zt - 1, zt, GOLD)
        posts.append((x - 1, zt - 1, h, 2))
        if x - qx0 - 1 <= (3 if h > SURF else 2):                # close enough to hop onto the far side
            break
        x -= 3 if k % 2 == 0 else 4                               # next one is up (1 gap) or down (2 gap)
        k += 1
    w.training_posts = [(qx1 + 1, zt - 2, SURF, 4)] + posts + [(qx0 - 4, zt - 2, SURF, 4)]
    for y in range(SURF - 3, SURF + 1):
        if w.get(qx0 - 1, y, zt) != AIR:
            w.set(qx0, y, zt, LADDERS[5])
    # turn south: a ladder wall to climb over
    zx = x0 + 4
    track(zx, zx, zt)
    mz0 = zt + 16                                                 # the maze's north wall
    for z in range(zt, mz0 + 1):
        for dx in (-1, 0, 1):
            w.set(zx + dx, SURF, z, SMOOTH_Q)
    wz = zt + 8
    fill(w, zx - 2, zx + 2, HY, HY + 4, wz, wz + 1, QBRICKS)
    fill(w, zx - 2, zx + 2, HY + 5, HY + 5, wz, wz + 1, GOLD)
    for dx in (-1, 0, 1):
        for y in range(HY, HY + 6):
            w.set(zx + dx, y, wz - 1, LADDERS[2])
    c.checkpoints.append((zx, HY + 6, wz))
    w.set(zx, HY + 6, wz, PLATE)
    # bouncy clouds: a slime field beside the path, with a tower to jump off
    bx0, bz0 = zx + 4, zt + 6
    for x in range(bx0, bx0 + 7):
        for z in range(bz0, bz0 + 7):
            w.set(x, SURF, z, SLIME)
    fill(w, bx0 + 7, bx0 + 8, HY, HY + 3, bz0 + 2, bz0 + 4, QBRICKS)
    for y in range(HY, HY + 5):
        w.set(bx0 + 9, y, bz0 + 3, LADDERS[5])
    fill(w, bx0 + 7, bx0 + 8, HY + 4, HY + 4, bz0 + 2, bz0 + 4, GOLD)
    # the cloud maze
    rng = random.Random(w.seed + 5)
    n, cs = 6, 3
    mx0 = zx - 2
    walls = maze_cells(n, rng)
    for x in range(mx0, mx0 + n * cs + 1):
        for z in range(mz0, mz0 + n * cs + 1):
            i, k = (x - mx0) // cs, (z - mz0) // cs
            on_x, on_z = (x - mx0) % cs == 0, (z - mz0) % cs == 0
            wall = False
            if x in (mx0, mx0 + n * cs) or z in (mz0, mz0 + n * cs):
                wall = True
            elif on_x and on_z:
                wall = True
            elif on_x:
                wall = walls.get((i - 1, k), [False, False])[0]
            elif on_z:
                wall = walls.get((i, k - 1), [False, False])[1]
            if wall:
                fill(w, x, x, HY, HY + 2, z, z, WHITE_WOOL)
                if on_x and on_z and (x + z) % 2 == 0:
                    w.set(x, HY + 3, z, END_ROD)
    # entrance (north-west corner, from the path) and exit (south-east corner)
    fill(w, mx0 + 1, mx0 + 2, HY, HY + 2, mz0, mz0, AIR)
    ex = mx0 + n * cs
    fill(w, ex, ex, HY, HY + 2, mz0 + (n - 1) * cs + 1, mz0 + n * cs - 1, AIR)
    w.maze = (mx0, mz0, n, cs)
    # home straight east to the finish
    fz = mz0 + (n - 1) * cs + 1
    track(ex, x1 - 4, fz)
    c.finish = (x1 - 4, HY, fz)
    w.set(*c.finish, PLATE)
    fill(w, x1 - 2, x1 - 2, HY, HY + 1, fz - 2, fz - 2, QPILLAR)
    w.set(x1 - 2, HY + 2, fz - 2, GOLD); w.set(x1 - 2, HY + 3, fz - 2, BELL)
    w.chest("training prize", x1 - 2, HY, fz + 2, TRAINING_PRIZE, "west")
    w.courses.append(c)
    # sculptures on the way home
    harp(w, -62, 80)


# ================================================================ v2: a bigger Heaven
UPPER = (0, -245, 150, 78)            # Upper Heaven: north, past the Throne Castle
VILLAGE = (175, 160, 95, 75)          # the Angel Village and Golden Arena: south-east
SUN = (0, -263)                       # Sunrise Castle
TOWER = (-136, -245)                  # Flight School tower
FLIGHT_HIGH = [(-162, -245, 42), (-184, -249, 39), (-206, -256, 36), (-226, -268, 33), (-243, -284, 30), (-252, -304, 27),
               (-244, -323, 24), (-224, -333, 21), (-200, -336, 18), (-177, -330, 15), (-160, -316, 12)]
FLIGHT_LOW = [(-114, -245, 12), (-100, -245, 10), (-86, -245, 8), (-72, -245, 6)]
LANDING_CLOUD = (-145, -300)
ORANGE_C, ORANGE_GLASS = cc("orange"), sglass("orange")
HAY = blk("hay_block", pillar_axis="y", deprecated=0)

FLIGHT_ITEMS = [ITEM(0, "firework_rocket", 64), ITEM(0, "elytra", 1, named("Spare Angel Wings")), ITEM(0, "golden_carrot", 8)]
SUN_TREASURE = [ITEM(0, "diamond", 16), ITEM(0, "gold_block", 12), ITEM(0, "golden_helmet", 1, named("Sunrise Crown")),
                ITEM(0, "enchanted_golden_apple", 1), ITEM(0, "firework_rocket", 32), ITEM(0, "glowstone", 16)]
SUN_ROOM = [ITEM(0, "golden_apple", 4), ITEM(0, "honey_bottle", 4), ITEM(0, "orange_dye", 8), ITEM(0, "gold_ingot", 8)]
STAR_ITEMS = [ITEM(0, "spyglass", 2), ITEM(0, "compass", 1), ITEM(0, "map", 2), ITEM(0, "glow_berries", 16)]
ARENA_ITEMS = [ITEM(0, "heaven:angel_sword", 1), ITEM(0, "heaven:angel_bow", 1), ITEM(0, "golden_apple", 6),
               ITEM(0, "shield", 1), ITEM(0, "cookie", 16)]
STABLE_ITEMS = [ITEM(0, "saddle", 2), ITEM(0, "golden_carrot", 16), ITEM(0, "apple", 16), ITEM(0, "lead", 2)]


def continent(w, spec, seed):
    cx, cz, rx, rz = spec
    r, m = blob_mask(cx, cz, rx, rz, seed)
    m |= r < 0.86
    X, Z = grid(X0, X1 - 1, Z0, Z1 - 1)
    thick = 4 + 12 * np.sqrt(np.clip(1 - r, 0, 1)) * (0.55 + 0.6 * fw.fbm2(X, Z, 7, seed + 3))
    cloud_body(w, m, SURF, thick, seed + 5)
    w.main |= m
    return m


def cloud_bridge(w, cells, rails=True):
    """A gold-and-quartz bridge with cloud underneath; cells: list of (x, z, centre_offset)."""
    for (x, z, off) in cells:
        w.set(x, SURF, z, GOLD if abs(off) <= 1 else SMOOTH_Q)
        fill(w, x, x, SURF - 2, SURF - 1, z, z, WHITE_WOOL)
        fill(w, x, x, HY, HY + 3, z, z, AIR)


def straight_bridge(w, x0, z0, x1, z1, half=3, lamps=True):
    """Axis-aligned bridge from (x0, z0) to (x1, z1), 2*half+1 wide, with cloud rails and lamps."""
    cells = []
    if z0 == z1:
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for o in range(-half, half + 1):
                cells.append((x, z0 + o, o))
    else:
        for z in range(min(z0, z1), max(z0, z1) + 1):
            for o in range(-half, half + 1):
                cells.append((x0 + o, z, o))
    cloud_bridge(w, cells)
    n = 0
    for (x, z, o) in cells:
        if abs(o) == half:
            outer = (x, z + (1 if o > 0 else -1)) if z0 == z1 else (x + (1 if o > 0 else -1), z)
            if w.get(outer[0], SURF, outer[1]) == AIR:
                w.set(outer[0], SURF, outer[1], WHITE_WOOL)
                w.set(outer[0], HY, outer[1], WHITE_WOOL if (x + z) % 3 else AIR)
                n += 1
                if lamps and (x + z) % 12 == 0:
                    lamp(w, outer[0], outer[1])
    if z0 == z1:
        w.clear(min(x0, x1), max(x0, x1), z0 - half - 2, z0 + half + 2)
    else:
        w.clear(x0 - half - 2, x0 + half + 2, min(z0, z1), max(z0, z1))


def golden_stairway(w):
    """Open a north gate in the Throne Castle and bridge across to Upper Heaven."""
    x0, x1, z0, z1 = CASTLE
    for x in range(-3, 4):
        top = HY + 5 + int(round(math.sqrt(max(0, 10 - x * x)) * 0.7))
        fill(w, x, x, HY, top, z0, z0 + 1, AIR)
        w.set(x, top + 1, z0, GOLD)
    for side in (-1, 1):
        pw.tower(w, 6 * side, z0, 3, HY, HY + 12, 7, [GOLD, YELLOW_C], band=GOLD, glass=YELLOW_GLASS, flag=WHITE_WOOL,
                 body=QUARTZ, tip=GOLD)
    fill(w, -3, 3, HY, HY + 6, z0, z0 + 1, AIR)
    for z in range(z0 + 2, KEEP[2]):                              # path round behind the keep
        fill(w, -2, 2, SURF, SURF, z, z, GOLD)
    zu = z0 - 1
    while not w.main[0 - X0, zu - 4 - Z0] or zu > z0 - 20:
        zu -= 1
    straight_bridge(w, 0, z0 - 1, 0, zu - 2, half=3)
    w.counts["golden stairway"] = z0 - zu


def hall_of_angels(w):
    zs, ze = UPPER[1] + UPPER[3] - 12, SUN[1] + 37               # from Upper Heaven's south edge to the castle gate
    for z in range(ze, zs + 14):
        fill(w, -4, 4, SURF, SURF, z, z, GOLD)
        w.set(-5, SURF, z, SMOOTH_Q); w.set(5, SURF, z, SMOOTH_Q)
        fill(w, -9, 9, HY, HY + 10, z, z, AIR)
    for z in range(ze + 2, zs + 12, 6):
        for x in (-7, 7):
            fill(w, x, x, HY, HY + 7, z, z, QPILLAR)
            w.set(x, HY + 8, z, GOLD)
        fill(w, -7, 7, HY + 9, HY + 9, z, z, QUARTZ)              # arches across
        fill(w, -6, 6, HY + 10, HY + 10, z, z, GOLD)
        w.set(0, HY + 8, z, HANG_LANTERN); w.set(0, HY + 9, z, GLOWSTONE)
    for k, z in enumerate(range(ze + 8, zs + 6, 18)):
        angel_statue(w, -14, z, "east")
        angel_statue(w, 14, z, "west")
    w.clear(-18, 18, ze, zs + 14)


def sun_castle(w):
    cx, cz = SUN
    x0, x1, z0, z1 = cx - 45, cx + 45, cz - 37, cz + 37
    floor_under(w, x0 - 8, x1 + 8, z0 - 8, z1 + 4)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            w.set(x, SURF, z, SMOOTH_Q if (x // 4 + z // 4) % 2 else QUARTZ)
            fill(w, x, x, HY, HY + 40, z, z, AIR)
    w.clear(x0 - 8, x1 + 8, z0 - 8, z1 + 4)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x0 + 1, x1 - 1, x1) or z in (z0, z0 + 1, z1 - 1, z1):
                fill(w, x, x, HY, HY + 11, z, z, QBRICKS)
                w.set(x, HY + 5, z, ORANGE_GLASS if (x + z) % 6 == 0 and (x in (x0, x1) or z in (z0, z1)) else SMOOTH_Q)
                w.set(x, HY + 11, z, GOLD)
                if (x + z) % 2 == 0 and (x in (x0, x1) or z in (z0, z1)):
                    w.set(x, HY + 12, z, QUARTZ)
    for x in range(-4, 5):                                        # the gate
        top = HY + 6 + int(round(math.sqrt(max(0, 17 - x * x)) * 0.7))
        fill(w, x, x, HY, top, z1 - 1, z1, AIR)
        w.set(x, top + 1, z1, GOLD)
    for side in (-1, 1):
        pw.tower(w, 8 * side, z1, 3, HY, HY + 15, 8, [GOLD, ORANGE_C], band=GOLD, glass=ORANGE_GLASS, flag=YELLOW_WOOL,
                 body=QUARTZ, tip=GOLD)
    for tx in (x0, x1):
        for tz in (z0, z1):
            pw.tower(w, tx, tz, 6, HY, HY + 20, 13, [GOLD, ORANGE_C, YELLOW_C], band=GOLD, glass=ORANGE_GLASS,
                     flag=YELLOW_WOOL, body=QUARTZ, tip=GOLD)
    for z in range(z1, cz + 21):                                  # the golden path in
        fill(w, -2, 2, SURF, SURF, z, z, GOLD)
    for side in (-1, 1):                                          # courtyard: fountains, blossom trees, flowers
        fountain(w, 34 * side, cz + 26)
        for tz in (cz - 28, cz - 12, cz + 4, cz + 18):
            w.set(36 * side, SURF, tz, GRASS)
            pw.cherry_tree(w, 36 * side, HY, tz, 0.9)
        for x in range(8, 22):
            for z in range(cz + 24, cz + 33):
                if (x + z) % 3:
                    w.set(x * side, SURF, z, GRASS)
                    w.set(x * side, HY, z, w.rng.choice([blk("orange_tulip"), DANDELION, OXEYE, WHITE_TULIP]))
    sun_palace(w, cx, cz)


def sun_palace(w, cx, cz):
    tiers = [(26, 21, HY, HY + 10), (18, 15, HY + 11, HY + 18), (10, 9, HY + 19, HY + 24)]
    for k, (hx, hz, ya, yb) in enumerate(tiers):
        x0, x1, z0, z1 = cx - hx, cx + hx, cz - hz - 8, cz + hz - 8
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                wall = x in (x0, x1) or z in (z0, z1)
                fill(w, x, x, ya, yb, z, z, QUARTZ if wall else AIR)
                if k == 0:
                    w.set(x, ya - 1, z, SMOOTH_Q)
                w.set(x, yb, z, QUARTZ)
                if wall:
                    w.set(x, yb - 1, z, GOLD)
                    if (x + z) % 2 == 0:
                        w.set(x, yb + 1, z, CHISELED_Q)
        for x in range(x0 + 2, x1 - 1, 4):                        # windows
            for z in (z0, z1):
                fill(w, x, x, ya + 2, yb - 3, z, z, ORANGE_GLASS if (x // 4) % 2 else YELLOW_GLASS)
        for z in range(z0 + 2, z1 - 1, 4):
            for x in (x0, x1):
                fill(w, x, x, ya + 2, yb - 3, z, z, ORANGE_GLASS if (z // 4) % 2 else YELLOW_GLASS)
        fill(w, cx - 1 - (k == 0), cx + 1 + (k == 0), ya, ya + 3 + (k == 0) * 2, z1, z1, AIR)   # door, south
        fill(w, cx - 2 - (k == 0), cx + 2 + (k == 0), ya + 4 + (k == 0) * 2, ya + 4 + (k == 0) * 2, z1, z1, GOLD)
        # a ladder up through the roof (north-east corner inside)
        lx, lz = x1 - 1, z0 + 1
        for y in range(ya, yb + 1):
            w.set(lx, y, lz, LADDERS[4])
        fill(w, lx, lx, yb + 1, yb + 1, lz, lz, AIR)
        tiers[k] = (x0, x1, z0, z1, ya, yb)
    # the dome on top, with the treasure under it
    x0, x1, z0, z1, ya, yb = tiers[2]
    dcx, dcz = cx, (z0 + z1) // 2
    R = 8
    for y in range(0, R + 1):
        rr = math.sqrt(max(0, R * R - y * y))
        for x in range(dcx - R, dcx + R + 1):
            for z in range(dcz - R, dcz + R + 1):
                d = math.hypot(x - dcx, z - dcz)
                if rr - 1.1 < d <= rr + 0.2:
                    ang = math.degrees(math.atan2(z - dcz, x - dcx)) % 45
                    w.set(x, yb + 1 + y, z, GOLD if ang < 6 or ang > 39 or y < 2 else YELLOW_GLASS)
                elif d <= rr - 1.1 and y < R:
                    w.set(x, yb + 1 + y, z, AIR)
    fill(w, dcx, dcx, yb + R + 2, yb + R + 3, dcz, dcz, GOLD); w.set(dcx, yb + R + 4, dcz, END_ROD)
    for k in range(4):                                            # four arched doorways into the dome
        dx, dz = [(R, 0), (-R, 0), (0, R), (0, -R)][k]
        for t in range(-1, 2):
            for y in range(yb + 1, yb + 4):
                w.set(dcx + (dx if dx else t), y, dcz + (dz if dz else t), AIR)
                w.set(dcx + (dx - (1 if dx > 0 else -1) if dx else t), y, dcz + (dz - (1 if dz > 0 else -1) if dz else t), AIR)
    fill(w, x1 - 1, x1 - 1, yb + 1, yb + 1, z0 + 1, z0 + 1, AIR)
    w.chest("sunrise treasure", dcx, yb + 1, dcz, SUN_TREASURE, "south")
    pw.chandelier(w, dcx, dcz, yb + R - 1, yb + 4, hub=GOLD, light=HANG_LANTERN, candle=0)
    # inside the ground tier: the Hall of Sunrise
    x0, x1, z0, z1, ya, yb = tiers[0]
    for z in range(z0 + 1, z1):
        fill(w, -1, 1, ya, ya, z, z, YELLOW_CARPET)
        w.set(-2, ya, z, blk("orange_carpet")); w.set(2, ya, z, blk("orange_carpet"))
    for z in range(z1 - 4, z0 + 6, -6):
        for x in (-16, 16):
            fill(w, x, x, ya, yb - 2, z, z, QPILLAR)
            w.set(x, yb - 1, z, GOLD)
    for x in (-8, 8):
        for z in (z1 - 10, z1 - 22):
            pw.chandelier(w, x, z, yb - 1, yb - 4, hub=GOLD, light=HANG_LANTERN, candle=YELLOW_CANDLE)
    for k in range(2):                                            # the dais
        for x in range(-12, 13):
            w.set(x, ya + k, z0 + 9 - k, QSTAIRS[3])
            fill(w, x, x, ya, ya + k - 1, z0 + 9 - k, z0 + 9 - k, SMOOTH_Q)
    fill(w, -12, 12, ya, ya + 1, z0 + 1, z0 + 7, SMOOTH_Q)
    yt, tz = ya + 2, z0 + 3
    fill(w, -2, 2, yt, yt, tz - 1, tz + 1, GOLD)                  # the Sunrise Throne
    fill(w, -1, 1, yt + 1, yt + 1, tz, tz + 1, blk("orange_carpet"))
    for x in (-2, 2):
        fill(w, x, x, yt + 1, yt + 2, tz - 1, tz + 1, GOLD)
    fill(w, -2, 2, yt, yt + 8, tz - 2, tz - 2, GOLD)
    fill(w, -1, 1, yt + 2, yt + 6, tz - 2, tz - 2, blk("orange_wool"))
    for y in range(yt, yb - 1):                                   # a rising sun behind it
        for x in range(-11, 12):
            d = math.hypot(x, y - yt)
            if d <= 3.5:
                m = GLOWSTONE
            elif d <= 9.5 and (math.degrees(math.atan2(y - yt, x)) % 20) < 7:
                m = ORANGE_GLASS if d > 7 else GOLD
            else:
                continue
            if w.get(x, y, z0 + 1) == AIR:
                w.set(x, y, z0 + 1, m)
    for x in (-7, 7):
        pw.throne(w, x, tz, yt, 5, blk("orange_carpet"), mat=GOLD, back=QUARTZ, deco=GOLD, side=END_ROD)
    x0, x1, z0, z1, ya, yb = tiers[1]
    w.chest("sun room", x0 + 2, ya, z0 + 2, SUN_ROOM, "east")
    w.set(cx, yb - 1, (z0 + z1) // 2, HANG_LANTERN)


def flight_school(w):
    tx, tz = TOWER
    top = HY + 43
    floor_under(w, tx - 8, tx + 8, tz - 8, tz + 10)
    for y in range(HY, top + 1):
        for x in range(tx - 5, tx + 6):
            for z in range(tz - 5, tz + 6):
                d = math.hypot(x - tx, z - tz)
                if d <= 5.4:
                    w.set(x, y, z, (GOLD if y % 8 == 0 else QUARTZ) if d > 4.4 else AIR)
    disk(w, tx, tz, 5.4, top, SMOOTH_Q)
    fill(w, tx - 1, tx + 1, HY, HY + 3, tz + 5, tz + 5, AIR)      # door, south
    for y in range(HY, top + 1):                                  # a ladder all the way up inside, for the brave
        w.set(tx, y, tz - 4, LADDERS[3])
    for y in range(HY + 6, top - 2, 6):
        for a in range(45, 360, 90):
            w.set(int(round(tx + 5 * math.cos(math.radians(a)))), y, int(round(tz + 5 * math.sin(math.radians(a)))), YELLOW_GLASS)
    pw.cone(w, tx, tz, 6, top + 4, 8, [GOLD, YELLOW_C], flag=WHITE_WOOL, tip=GOLD)
    fill(w, tx - 5, tx + 5, top + 1, top + 3, tz - 5, tz + 5, AIR)
    for a in range(0, 360, 60):                                   # posts holding up the roof
        x, z = int(round(tx + 4.6 * math.cos(math.radians(a)))), int(round(tz + 4.6 * math.sin(math.radians(a))))
        fill(w, x, x, top + 1, top + 3, z, z, QPILLAR)
    # the high deck, facing west over the sky
    for x in range(tx - 16, tx - 4):
        for z in range(tz - 3, tz + 4):
            w.set(x, top, z, GOLD if abs(z - tz) == 3 else SMOOTH_Q)
            w.set(x, top - 1, z, WHITE_WOOL)
            fill(w, x, x, top + 1, top + 3, z, z, AIR)
            if abs(z - tz) == 3 and x > tx - 14:
                w.set(x, top + 1, z, QUARTZ if x % 2 else END_ROD)
    high = (tx - 12, top + 1, tz)
    w.chest("flight school high", tx - 6, top + 1, tz - 2, FLIGHT_ITEMS, "south")
    # the low deck, facing east over Upper Heaven's meadow
    lo = HY + 13
    for x in range(tx + 5, tx + 13):
        for z in range(tz - 2, tz + 3):
            w.set(x, lo, z, GOLD if abs(z - tz) == 2 else SMOOTH_Q)
            fill(w, x, x, lo + 1, lo + 3, z, z, AIR)
    fill(w, tx + 4, tx + 5, lo + 1, lo + 3, tz - 1, tz + 1, AIR)
    low = (tx + 9, lo + 1, tz)
    w.chest("flight school low", tx + 6, lo + 1, tz - 1, FLIGHT_ITEMS, "east")
    # beam pads at the foot of the tower
    pads = [((tx - 2, HY, tz + 8), high, GOLD), ((tx + 2, HY, tz + 8), low, YELLOW_GLASS)]
    for (pp, to, mark) in pads:
        w.set(pp[0], SURF, pp[2], mark)
        for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            w.set(pp[0] + a, SURF, pp[2] + c, GOLD)
        w.beams.append({"pad": pp, "to": (to[0] + (3 if to is high else -2), to[1], to[2])})
    fill(w, tx - 4, tx + 4, SURF, SURF, tz + 6, tz + 10, SMOOTH_Q)
    for (pp, to, mark) in pads:
        w.set(pp[0], SURF, pp[2], mark)
    # the rings
    w.flights.append({"name": "Practice", "deck": low, "rings": ring_course(w, low, FLIGHT_LOW),
                      "landing": (-58, HY, tz), "landingRadius": 15})
    target_disk(w, -58, tz, 6)
    w.flights.append({"name": "Sky Rings", "deck": high, "rings": ring_course(w, high, FLIGHT_HIGH),
                      "landing": (LANDING_CLOUD[0], HY, LANDING_CLOUD[1]), "landingRadius": 13})
    w.clear(tx - 6, -44, tz - 9, tz + 9)
    w.no_cloud_columns.append((tx, tz))
    # the landing cloud for the Sky Rings, with a beam back to the tower
    lx, lz = LANDING_CLOUD
    r, m = blob_mask(lx, lz, 14, 12, w.seed + 201, 0.1)
    X, Z = grid(X0, X1 - 1, Z0, Z1 - 1)
    cloud_body(w, m, SURF, 3 + 6 * np.sqrt(np.clip(1 - r, 0, 1)), w.seed + 202, rim=False)
    target_disk(w, lx, lz, 5)
    bp = (lx + 7, HY, lz + 3)
    w.set(bp[0], SURF, bp[2], YELLOW_GLASS)
    for a, c in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        w.set(bp[0] + a, HY, bp[2] + c, END_ROD)
    w.beams.append({"pad": bp, "to": (tx, HY, tz + 9)})
    w.no_cloud_columns.append((lx, lz))


def target_disk(w, cx, cz, r):
    for x in range(cx - r - 1, cx + r + 2):
        for z in range(cz - r - 1, cz + r + 2):
            d = math.hypot(x - cx, z - cz)
            if d <= r + 0.3 and w.get(x, SURF, z) != AIR:
                w.set(x, SURF, z, GOLD if int(d) % 2 == 0 else SMOOTH_Q)


def ring_course(w, deck, rings, R=4):
    """Golden rings standing up across the flight path. Returns ring centres (x, y, z)."""
    out = []
    prev = (deck[0], deck[2])
    for (x, z, dy) in rings:
        y = HY + dy
        dx, dz = x - prev[0], z - prev[1]
        L = math.hypot(dx, dz) or 1
        rx, rz = -dz / L, dx / L                                  # across the path
        for a in range(0, 360, 4):
            c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            bx, by, bz = int(round(x + rx * c * R)), int(round(y + s_ * R)), int(round(z + rz * c * R))
            w.set(bx, by, bz, GLOWSTONE if a % 45 == 0 else GOLD)
        out.append((x, y, z))
        w.no_clouds.append((x, y, z))
        prev = (x, z)
    return out


def cloud_stables(w):
    cx, cz = 80, -235
    for x in range(cx - 18, cx + 19):
        for z in range(cz - 12, cz + 13):
            edge = abs(x - cx) == 18 or abs(z - cz) == 12
            w.set(x, SURF, z, GRASS)
            fill(w, x, x, HY, HY + 8, z, z, AIR)
            if edge and not (abs(x - cx) <= 1 and z == cz + 12):
                w.set(x, HY, z, WHITE_WOOL)
                if (x + z) % 4 == 0:
                    w.set(x, HY + 1, z, LANTERN)
    pegasus(w, cx - 8, cz - 3)
    pegasus(w, cx + 2, cz + 5)
    for k in range(4):
        w.set(cx + 12, HY, cz - 8 + k * 2, HAY); w.set(cx + 12, HY + 1, cz - 8 + k * 2, HAY)
    w.set(cx - 14, HY, cz + 8, WATER)
    sx0, sx1, sz0, sz1 = cx - 12, cx + 12, cz - 26, cz - 16       # the stable: four stalls
    for x in range(sx0, sx1 + 1):
        for z in range(sz0, sz1 + 1):
            wall = x in (sx0, sx1) or z == sz0
            fill(w, x, x, HY, HY + 5, z, z, (QBRICKS if wall else AIR))
            w.set(x, SURF, z, SMOOTH_Q)
            w.set(x, HY + 5, z, GOLD if wall else QUARTZ)
    for k, x in enumerate(range(sx0 + 6, sx1, 6)):
        fill(w, x, x, HY, HY + 4, sz0 + 1, sz1 - 3, QUARTZ)
    for x in range(sx0 + 1, sx1):
        w.set(x, HY, sz1, AIR if (x - sx0) % 6 != 0 else QPILLAR)
    for k in range(4):
        w.set(sx0 + 3 + k * 6, HY, sz0 + 1, HAY)
    w.chest("stables", sx0 + 2, HY, sz1 - 1, STABLE_ITEMS, "south")
    w.clear(cx - 20, cx + 20, cz - 28, cz + 14)


def observatory(w):
    cx, cz = 116, -268
    floor_under(w, cx - 10, cx + 10, cz - 10, cz + 10)
    R = 8
    for x in range(cx - R - 1, cx + R + 2):
        for z in range(cz - R - 1, cz + R + 2):
            d = math.hypot(x - cx, z - cz)
            if d <= R + 0.4:
                w.set(x, SURF, z, SMOOTH_Q)
                fill(w, x, x, HY, HY + 16, z, z, AIR)
                if d > R - 0.6:
                    fill(w, x, x, HY, HY + 5, z, z, QUARTZ)
                    w.set(x, HY + 5, z, GOLD)
    for y in range(0, R + 1):
        rr = math.sqrt(max(0, R * R - y * y))
        for x in range(cx - R, cx + R + 1):
            for z in range(cz - R, cz + R + 1):
                d = math.hypot(x - cx, z - cz)
                if rr - 1.1 < d <= rr + 0.2:
                    w.set(x, HY + 6 + y, z, GOLD if (x - cx) == 0 or (z - cz) == 0 else LBLUE_GLASS)
    fill(w, cx - 1, cx + 1, HY, HY + 3, cz + R, cz + R, AIR)
    for k in range(10):                                           # the telescope, poking out through the dome
        x, y = cx - 3 + k, HY + 2 + k
        w.set(x, y, cz, GOLD if k % 3 else RAW_GOLD)
        w.set(x, y, cz + 1, GOLD)
    w.set(cx + 7, HY + 12, cz, GLASS); w.set(cx + 7, HY + 12, cz + 1, GLASS)
    fill(w, cx - 4, cx - 3, HY, HY + 1, cz, cz + 1, CHISELED_Q)
    w.chest("observatory", cx + 3, HY, cz - 5, STAR_ITEMS, "north")
    w.set(cx, HY + 13, cz, HANG_LANTERN)
    w.clear(cx - 11, cx + 11, cz - 11, cz + 11)


def upper_heaven(w):
    continent(w, UPPER, w.seed + 300)
    golden_stairway(w)
    hall_of_angels(w)
    sun_castle(w)
    flight_school(w)
    cloud_stables(w)
    observatory(w)
    # paths from the Hall of Angels to the stables and the observatory, and to the flight field
    lane(w, 18, 62, UPPER[1] + 30)
    lane(w, 60, 118, UPPER[1] + 30, lamps=False)
    for z in range(UPPER[1] + 32, -259):                          # down to the observatory door
        fill(w, 115, 117, SURF, SURF, z, z, GOLD)
        fill(w, 115, 117, HY, HY + 3, z, z, AIR)
    lane(w, -62, -18, UPPER[1] + 30)
    for (x, z, f) in ((-30, -200, "south"), (30, -200, "south"), (-70, -200, "south"), (70, -200, "south")):
        angel_statue(w, x, z, f)
        w.clear(x - 9, x + 9, z - 4, z + 4)


# ---------------------------------------------------------------- the Angel Village and the Golden Arena
def golden_arena(w, cx, cz):
    R = 30
    floor_under(w, cx - R - 3, cx + R + 3, cz - R - 3, cz + R + 3)
    for x in range(cx - R - 2, cx + R + 3):
        for z in range(cz - R - 2, cz + R + 3):
            d = math.hypot(x - cx, z - cz)
            if d > R + 1.4:
                continue
            fill(w, x, x, HY, HY + 16, z, z, AIR)
            if d <= 17:
                w.set(x, SURF, z, GOLD if d < 2 or (6.5 < d < 7.5) or (16 < d) else SMOOTH_Q)
            elif d <= R - 1:                                      # seating, one step up per two blocks
                h = int((d - 17) // 2)
                fill(w, x, x, SURF, SURF + h, z, z, SMOOTH_Q)
                w.set(x, SURF + h, z, GOLD if h % 2 else SMOOTH_Q)
            else:                                                 # the outer wall
                fill(w, x, x, SURF, HY + 9, z, z, QBRICKS)
                ang = math.degrees(math.atan2(z - cz, x - cx)) % 15
                if 4 < ang < 11:
                    fill(w, x, x, HY + 3, HY + 6, z, z, YELLOW_GLASS)
                w.set(x, HY + 9, z, GOLD)
                if int(ang) % 4 == 0:
                    w.set(x, HY + 10, z, QUARTZ)
    for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):           # four entrances
        for t in range(16, R + 3):
            for o in range(-2, 3):
                x, z = cx + dx * t + dz * o, cz + dz * t + dx * o
                fill(w, x, x, HY, HY + 4, z, z, AIR)
                w.set(x, SURF, z, GOLD if o == 0 else SMOOTH_Q)
        for o in (-3, 3):
            x, z = cx + dx * (R + 1) + dz * o, cz + dz * (R + 1) + dx * o
            fill(w, x, x, HY, HY + 12, z, z, QPILLAR)
            w.set(x, HY + 13, z, GOLD); w.set(x, HY + 14, z, END_ROD)
    for a in range(0, 360, 30):                                   # lamps round the floor
        x, z = int(round(cx + 15.5 * math.cos(math.radians(a)))), int(round(cz + 15.5 * math.sin(math.radians(a))))
        lamp(w, x, z)
    w.chest("arena", cx + 2, HY, cz + 13, ARENA_ITEMS, "north")
    w.clear(cx - R - 3, cx + R + 3, cz - R - 3, cz + R + 3)


def angel_village(w):
    continent(w, VILLAGE, w.seed + 400)
    # the Golden Bridge from the music pavilion
    za = 100
    xa = max(x for x in range(0, 140) if w.main[x - X0, za - Z0] and x < 100) - 1
    xb = xa + 4
    while not (w.main[xb + 6 - X0, za - Z0] and xb > 100):
        xb += 1
    straight_bridge(w, xa, za, xb + 6, za, half=2)
    # the village lane and houses
    lz = 128
    lane(w, xb, 252, lz)
    for z in range(za, lz):
        fill(w, xb + 4, xb + 6, SURF, SURF, z, z, GOLD)
        fill(w, xb + 4, xb + 6, HY, HY + 3, z, z, AIR)
    n = 100
    for cx in range(126, 246, 16):
        for cz, front in ((lz - 9, 1), (lz + 9, -1)):
            if w.main[cx - X0, cz - Z0]:
                floor_under(w, cx - 6, cx + 6, cz - 5, cz + 5)
                house(w, cx, cz, front, n)
                n += 1
    w.counts["village houses"] = n - 100
    # village green with a fountain and a bell tower, then the arena
    fountain(w, 140, 152, 4.5)
    for x, z in ((132, 146), (148, 146), (132, 158), (148, 158)):
        w.set(x, SURF, z, GRASS)
        pw.cherry_tree(w, x, HY, z, 0.8)
    w.clear(126, 156, 140, 166)
    for z in range(lz + 3, 160):                                  # a path between the houses to the arena
        fill(w, 181, 183, SURF, SURF, z, z, GOLD)
        fill(w, 181, 183, HY, HY + 3, z, z, AIR)
    for x in range(181, 193):
        fill(w, x, x, SURF, SURF, 157, 159, GOLD)
        fill(w, x, x, HY, HY + 3, 157, 159, AIR)
    golden_arena(w, 190, 192)
    angel_statue(w, 168, 150, "east")
    angel_statue(w, 212, 150, "west")
    harp(w, 236, 160)


def generate_v2_extras(w):
    upper_heaven(w)
    angel_village(w)


# ---------------------------------------------------------------- decorations and invader spots
def heaven_garden_bits(w):
    rng = w.rng
    n = 0
    for _ in range(9000):
        x, z = rng.randint(X0 + 2, X1 - 3), rng.randint(Z0 + 2, Z1 - 3)
        i, k = x - X0, z - Z0
        if not w.main[i, k] or w.keep_clear[i, k]:
            continue
        if w.get(x, SURF, z) not in (SNOW, WHITE_WOOL, WHITE_C) or w.get(x, HY, z) != AIR or w.get(x, HY + 6, z) != AIR:
            continue
        r = rng.random()
        if r < 0.012:
            w.set(x, SURF, z, GRASS)
            if pw.cherry_tree(w, x, HY, z, 0.8):
                n += 1
        elif r < 0.03:
            puff(w, x, HY + 1, z, 1.6)
        elif r < 0.09:
            w.set(x, SURF, z, GRASS)
            w.set(x, HY, z, rng.choice([WHITE_TULIP, LILY_VALLEY, OXEYE]))
    w.counts["heaven trees"] = n
    for (x, z, f) in ((-16, 70, "east"), (16, 70, "west"), (-16, 36, "east"), (16, 36, "west"), (-16, 2, "east"), (16, 2, "west")):
        angel_statue(w, x, z, f)
        w.clear(x - 7, x + 7, z - 4, z + 4)


def invader_spots(w):
    spots = []
    for x in range(X0 + 5, X1 - 5, 5):
        for z in range(Z0 + 5, Z1 - 5, 5):
            i, k = x - X0, z - Z0
            if not w.main[i, k]:
                continue
            if math.hypot(x - PLAZA[0], z - PLAZA[1]) < 22:
                continue
            if w.get(x, SURF, z) in (AIR, WATER) or any(w.get(x, y, z) != AIR for y in range(HY, HY + 3)):
                continue
            col = w.b[i, HY - MIN_Y:, k]
            if col.any():
                continue
            if any(w.get(x + a, SURF, z + c) == AIR for a, c in ((2, 0), (-2, 0), (0, 2), (0, -2))):
                continue
            spots.append((x, HY, z))
    w.spots = spots


def clear_jumps(w):
    """Nothing may hang over a parkour pad or the gap you jump across (rim puffs, lamp posts, other pads' undersides)."""
    for c in w.courses:
        if c.name == "Training Grounds":
            continue
        pads = c.pads
        own = {(x, py, z) for (px, pz, py, sz) in pads for x in range(px, px + sz) for z in range(pz, pz + sz)}
        under = {(x, py - 1, z) for (px, pz, py, sz) in pads for x in range(px, px + sz) for z in range(pz, pz + sz)}
        def carve(x, y, z):
            if (x, y, z) not in own and (x, y, z) not in under and pw.PALETTE[int(w.get(x, y, z))][0] != "minecraft:light_weighted_pressure_plate":
                w.set(x, y, z, AIR)
        for a, b in zip(pads, pads[1:]):
            top = max(a[2], b[2])
            for (px, pz, py, sz) in (a, b):
                for x in range(px, px + sz):
                    for z in range(pz, pz + sz):
                        for y in range(py + 1, py + 4):
                            carve(x, y, z)
            ax, az = a[0] + a[3] / 2, a[1] + a[3] / 2
            bx, bz = b[0] + b[3] / 2, b[1] + b[3] / 2
            for t in [k / 24 for k in range(25)]:
                x, z = int(math.floor(ax + (bx - ax) * t)), int(math.floor(az + (bz - az) * t))
                for y in range(top + 1, top + 5):
                    if not any(px <= x < px + sz and pz <= z < pz + sz and y <= py for (px, pz, py, sz) in (a, b)):
                        carve(x, y, z)


def check_courses(w):
    bad = []
    for c in w.courses:
        for a, b in zip(c.pads, c.pads[1:]):
            if c.name != "Training Grounds" and not gap_ok(a, b, 2):
                bad.append((c.name, a, b))
    for a, b in zip(w.training_posts, w.training_posts[1:]):
        if not gap_ok(a, b, 2):
            bad.append(("Training posts", a, b))
    return bad


# ---------------------------------------------------------------- data for the add-on
def heaven_data_js(w):
    g = lambda p: [int(p[0]), int(p[1]) + Y_OFF, int(p[2])]
    data = {
        "floorY": HY + Y_OFF, "catchY": HY + Y_OFF - 18, "earthY": G + 1 + Y_OFF,
        "box": [X0, Z0, X1 - 1, Z1 - 1],
        "spawn": g(SPAWN),
        "bell": g(w.bell),
        "beams": [{"pad": g(b["pad"]), "to": g(b["to"])} for b in w.beams],
        "courses": [{"name": c.name, "start": g(c.start), "checkpoints": [g(p) for p in c.checkpoints], "finish": g(c.finish)}
                    for c in w.courses],
        "invaderSpots": [g(p) for p in w.spots],
        "flights": [{"name": f["name"], "deck": g(f["deck"]), "rings": [g(r) for r in f["rings"]], "radius": 3.6,
                     "landing": g(f["landing"]), "landingRadius": f["landingRadius"]} for f in w.flights],
    }
    return ("// Written by tools/make_heaven_world.py: where things are in the Heaven world (game coordinates).\n"
            "export const HEAVEN = " + json.dumps(data, separators=(",", ":")) + ";\n")


# ---------------------------------------------------------------- main
def generate(seed):
    w = Heaven(seed)
    t0 = time.time()
    build_earth(w)
    build_heaven_cloud(w)
    streets(w)
    plaza(w)
    pearly_gates(w)
    throne_castle(w)
    crystal_palace(w)
    golden_city(w)
    watchtower(w)
    training_grounds(w)
    pavilion(w, 50, 88)
    pegasus(w, -40, 86)
    gloom_isle(w)
    garden_island(w)
    rainbow_bridge(w)
    cloud_hop(w)
    halo_climb(w)
    generate_v2_extras(w)
    heaven_garden_bits(w)
    sky_clouds(w)
    clear_jumps(w)
    w.beams.insert(0, {"pad": BEAM_HEAVEN_PAD, "to": (6, G + 1, 86)})
    w.beams.insert(0, {"pad": BEAM_UP_PAD, "to": (6, HY, 86)})
    fill(w, SPAWN[0] - 1, SPAWN[0] + 1, HY, HY + 2, SPAWN[2] - 1, SPAWN[2] + 1, AIR)
    w.spawn = SPAWN
    invader_spots(w)
    w.build_seconds = time.time() - t0
    return w


KEEP_ENTITIES = {b"Chest": "minecraft:chest", b"Bed": "minecraft:bed", b"Beacon": "minecraft:beacon"}

def clean_block_entities(w):
    keep, seen = [], set()
    for (x, y, z, data) in reversed(w.block_entities):
        if (x, y, z) in seen:
            continue
        name = pw.PALETTE[int(w.get(x, y, z))][0]
        for tag, block in KEEP_ENTITIES.items():
            if b"\x08\x02\x00id" + struct.pack("<H", len(tag)) + tag in data and name == block:
                keep.append((x, y, z, data))
                seen.add((x, y, z))
    w.block_entities = keep[::-1]
    w.chests = {k: p for k, p in w.chests.items() if pw.PALETTE[int(w.get(*p))][0] == "minecraft:chest"}


def level_dat(w):
    saved = pw.WORLD_NAME
    pw.WORLD_NAME = WORLD_NAME
    try:
        raw = bw.level_dat(w)
    finally:
        pw.WORLD_NAME = saved
    def patch(raw, tag, key, fmt, val):
        k = bytes([tag]) + struct.pack("<H", len(key)) + key.encode()
        p = raw.index(k) + len(k)
        n = struct.calcsize(fmt)
        return raw[:p] + struct.pack(fmt, val) + raw[p + n:]
    raw = patch(raw, 3, "Difficulty", "<i", 1)                    # Easy: the Gloom need it
    for key in ("domobspawning", "dodaylightcycle", "doinsomnia", "pvp", "doweathercycle"):
        raw = patch(raw, 1, key, "<b", 0)
    raw = patch(raw, 4, "Time", "<q", 6000)                       # always midday in Heaven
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
    biomes = b"".join(bytes([1]) + struct.pack("<i", 1) for _ in range(H // 16 + 1))
    yield base + bytes([0x2B]), hm.tobytes() + biomes
    yield base + bytes([0x36]), struct.pack("<i", 2)
    bes = [nb for (x, y, z, nb) in w.block_entities if x >> 4 == cx and z >> 4 == cz]
    if bes:
        yield base + bytes([0x31]), b"".join(bes)


ADDONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "addons")
PACKS = [("AngelGuard_BP", "behavior"), ("AngelGuard_RP", "resource")]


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
    for kind in ("behavior", "resource"):
        entries = []
        for pack, k in PACKS:
            if k != kind:
                continue
            src = os.path.join(ADDONS, pack)
            shutil.copytree(src, os.path.join(tmp, kind + "_packs", pack))
            m = json.load(open(os.path.join(src, "manifest.json")))["header"]
            entries.append({"pack_id": m["uuid"], "version": m["version"]})
        with open(os.path.join(tmp, "world_%s_packs.json" % kind), "w") as f:
            json.dump(entries, f, indent=2)
    from PIL import Image
    im = Image.open(preview).convert("RGB")
    im.thumbnail((800, 450))
    im.save(os.path.join(tmp, "world_icon.jpeg"), quality=88)
    out = os.path.join(out_dir, "Heaven.mcworld")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(tmp):
            for fn in files:
                p = os.path.join(root, fn)
                z.write(p, os.path.relpath(p, tmp))
    shutil.rmtree(tmp)
    return out, n_chunks


_base_colors = pw._colors
def _colors():
    c = _base_colors()
    extra = [("quartz_bricks", (236, 232, 226)), ("snow", (248, 250, 252)), ("slime", (120, 200, 90)),
             ("light_weighted", (250, 205, 60)), ("beacon", (120, 230, 230)), ("noteblock", (120, 80, 50)),
             ("jukebox", (120, 80, 50)), ("quartz_pillar", (232, 228, 222)), ("quartz", (236, 230, 224)),
             ("_wool", (200, 200, 200)), ("concrete", (200, 200, 200)), ("glass_pane", (250, 220, 90)),
             ("gray_wool", (100, 100, 105)), ("light_gray_wool", (160, 160, 165)), ("ladder", (150, 110, 60)),
             ("bell", (240, 200, 60)), ("birch_log", (220, 215, 200)), ("birch_leaves", (110, 150, 60))]
    for i, (n, st) in enumerate(pw.PALETTE):
        if i and (i not in c or not c[i]):
            for key, rgb in extra:
                if key in n:
                    c[i] = rgb
                    break
    return c
pw._colors = _colors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261217)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dist"))
    ap.add_argument("--no-world", action="store_true", help="previews only")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    w = generate(a.seed)
    bad = check_courses(w)
    print(f"built in {w.build_seconds:.0f}s; {w.counts}; {len(w.spots)} invader spots; {len(w.courses)} courses; "
          f"{len(w.chests)} chests; course problems: {bad}")
    with open(os.path.join(ADDONS, "AngelGuard_BP", "scripts", "heaven_data.js"), "w") as f:
        f.write(heaven_data_js(w))
    pw.render(w, os.path.join(a.out, "heaven_preview.png"), sc=1, min_y=SURF - 20)
    main_prev = os.path.join(a.out, "heaven_preview_center.png")
    pw.render(w, main_prev, region=(-60, 60, -110, 110), sc=3, min_y=SURF - 4)
    pw.render(w, os.path.join(a.out, "heaven_preview_castle.png"), region=(-46, 46, -108, -36), sc=5, min_y=SURF - 1)
    pw.render(w, os.path.join(a.out, "heaven_preview_west.png"), region=(-150, -30, -40, 130), sc=3, min_y=SURF - 20)
    pw.render(w, os.path.join(a.out, "heaven_preview_east.png"), region=(25, 215, -70, 75), sc=3, min_y=SURF - 4)
    pw.render(w, os.path.join(a.out, "heaven_preview_upper.png"), region=(-260, 150, -345, -160), sc=2, min_y=SURF - 4)
    pw.render(w, os.path.join(a.out, "heaven_preview_village.png"), region=(40, 280, 80, 240), sc=2, min_y=SURF - 4)
    if not a.no_world:
        out, n = write_world(w, a.out, main_prev)
        print(f"Wrote {out} ({os.path.getsize(out) // 1024} KB), {n} chunks")


if __name__ == "__main__":
    main()
