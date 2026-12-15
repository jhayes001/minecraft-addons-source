// Blaze World: the add-on that brings Blaze and Ruby's World to life.
//
//  - Blaze and Ruby live in their houses in Blaze Town. Tap one for a menu: follow me, stay here, show me a
//    secret (a sparkle trail to the nearest puzzle or place you haven't been yet), or a lucky block (one a day).
//    Now and then, out in the lands, one of them pops up to play with you and follows you for a while.
//  - Lucky Blocks: break one for a surprise (treasure, a toy, a pet, fireworks, a party, a silly effect...).
//    The Lucky Block field in town fills up again every morning.
//  - Puzzles open fire gates: the Escape Room (3 rooms), the pyramid (4 gold buttons), the jungle temple
//    (3 levers) and the mansion vault (a colour code hidden in the pink bedroom). Lamps show how far you've got.
//  - The troll trap in the playground: free diamonds... step on the gold plate and the floor drops away!
//  - In Lava Land you get fire resistance, so the lava can't hurt you.
// Testing (cheats on): /scriptevent blaze:visit   brings Blaze or Ruby to you right away.
//                      /scriptevent blaze:solve   solves every puzzle.   /scriptevent blaze:reset   un-solves them.
import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { WORLD } from "./world_data.js";

const dim = () => world.getDimension("overworld");
const NPCS = {
  "blaze:blaze": { name: "Blaze", home: "blaze_house.blaze_home", poof: "minecraft:basic_flame_particle",
    lines: ["Hey! It's me, Blaze!", "Let's go on an adventure!", "Did you find my secret lab?", "Lava is hot! But I'm hotter!",
      "Race you to the castle!", "Lucky blocks are the best!"] },
  "blaze:ruby": { name: "Ruby", home: "ruby_house.ruby_home", poof: "minecraft:heart_particle",
    lines: ["Hi! I'm Ruby!", "Let's find treasure!", "I love sparkles!", "Have you tried the escape room?",
      "Let's play with toys!", "You are so good at puzzles!"] },
};
const NPC_TYPES = Object.keys(NPCS);

// ---------------------------------------------------------------- little helpers
const d2 = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const d3 = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const v3 = (p) => ({ x: p[0], y: p[1], z: p[2] });
const same = (loc, p) => Math.floor(loc.x) === p[0] && Math.floor(loc.y) === p[1] && Math.floor(loc.z) === p[2];
const pick = (a) => a[Math.floor(Math.random() * a.length)];
function players() { try { return world.getPlayers(); } catch { return []; } }
function getProp(k, dflt) { try { const v = world.getDynamicProperty(k); return v === undefined ? dflt : v; } catch { return dflt; } }
function setProp(k, v) { try { world.setDynamicProperty(k, v); } catch {} }
function sound(id, loc, pitch = 1) { try { dim().playSound(id, loc, { pitch, volume: 1 }); } catch {} }
function puff(id, loc, n = 8, r = 0.6) {
  for (let i = 0; i < n; i++) {
    try {
      dim().spawnParticle(id, { x: loc.x + (Math.random() - 0.5) * 2 * r, y: loc.y + Math.random() * 1.6, z: loc.z + (Math.random() - 0.5) * 2 * r });
    } catch {}
  }
}
function block(p) { try { return dim().getBlock(v3(p)); } catch { return undefined; } }
function setBlock(p, id) { try { const b = block(p); if (b) b.setType(id); return !!b; } catch { return false; } }
function bar(player, text) { try { player.onScreenDisplay.setActionBar(text); } catch {} }
function day() { try { return world.getDay(); } catch { return Math.floor(system.currentTick / 24000); } }
function place(name) { const p = WORLD.places[name]; return p ? v3(p) : undefined; }
function nearAnyPlayer(loc, r) { return players().some((pl) => d3(pl.location, loc) <= r); }

// ---------------------------------------------------------------- Lava Land: fire resistance
const LAVA = WORLD.lands.lava.center;
system.runInterval(() => {
  for (const pl of players()) {
    if (Math.hypot(pl.location.x - LAVA[0], pl.location.z - LAVA[1]) <= WORLD.lavaRadius) {
      try { pl.addEffect("fire_resistance", 300, { amplifier: 0, showParticles: false }); } catch {}
    }
  }
}, 40);

// ---------------------------------------------------------------- puzzles
const PUZZLES = WORLD.puzzles;
function pstate(p) {
  try { return JSON.parse(getProp(`bw:pz:${p.id}`, "{}")); } catch { return {}; }
}
function psave(p, s) { setProp(`bw:pz:${p.id}`, JSON.stringify(s)); }
function gateCells(p) {
  const [x0, y0, z0, x1, y1, z1] = p.gate;
  const out = [];
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) out.push([x, y, z]);
  return out;
}
function gateCentre(p) {
  const [x0, y0, z0, x1, y1, z1] = p.gate;
  return { x: (x0 + x1) / 2 + 0.5, y: (y0 + y1) / 2 + 0.5, z: (z0 + z1) / 2 + 0.5 };
}
function lamp(p, i, on) {
  const l = p.lamps?.[i];
  if (l) setBlock(l, on ? "minecraft:glowstone" : p.lampOff ?? "minecraft:air");
}
function solve(p) {
  const s = pstate(p);
  if (s.solved) return;
  s.solved = true;
  psave(p, s);
  for (const c of gateCells(p)) setBlock(c, "minecraft:air");
  const c = gateCentre(p);
  sound("random.levelup", c);
  puff("minecraft:totem_particle", c, 30, 1.5);
  for (let i = 0; i < (p.lamps?.length ?? 0); i++) lamp(p, i, true);
}
function unsolve(p) {
  psave(p, {});
  for (const c of gateCells(p)) setBlock(c, "blaze:fire_gate");
  for (let i = 0; i < (p.lamps?.length ?? 0); i++) lamp(p, i, false);
}
const isSolved = (p) => !!pstate(p).solved;

// keep opened gates open (and closed ones closed) when someone comes near
system.runInterval(() => {
  for (const p of PUZZLES) {
    const c = gateCentre(p);
    if (!nearAnyPlayer(c, 40)) continue;
    if (isSolved(p)) for (const cell of gateCells(p)) { const b = block(cell); if (b?.typeId === "blaze:fire_gate") setBlock(cell, "minecraft:air"); }
  }
}, 60);

world.afterEvents.buttonPush.subscribe((ev) => {
  const loc = ev.block?.location;
  if (!loc) return;
  for (const p of PUZZLES) {
    const i = (p.buttons ?? []).findIndex((b) => same(loc, b.pos));
    if (i < 0 || isSolved(p)) continue;
    if (p.kind === "button") solve(p);
    else if (p.kind === "sequence") pressSequence(p, i, loc);
    else if (p.kind === "all_buttons") pressFind(p, i, loc);
  }
});

function pressSequence(p, i, loc) {
  const s = pstate(p);
  const step = s.step ?? 0;
  if (p.buttons[i].color === p.code[step]) {
    s.step = step + 1;
    psave(p, s);
    lamp(p, step, true);
    sound("note.pling", loc, 0.8 + step * 0.25);
    if (s.step >= p.code.length) solve(p);
  } else {
    s.step = 0;
    psave(p, s);
    for (let k = 0; k < p.code.length; k++) lamp(p, k, false);
    sound("note.bass", loc, 0.5);
  }
}

function pressFind(p, i, loc) {
  const s = pstate(p);
  s.found = s.found ?? [];
  if (s.found.includes(i)) return;
  s.found.push(i);
  psave(p, s);
  lamp(p, s.found.length - 1, true);
  sound("random.orb", loc, 0.7 + s.found.length * 0.2);
  puff("minecraft:villager_happy", { x: loc.x + 0.5, y: loc.y, z: loc.z + 0.5 }, 10, 0.5);
  if (s.found.length >= p.buttons.length) solve(p);
}

world.afterEvents.leverAction.subscribe((ev) => {
  const loc = ev.block?.location;
  if (!loc) return;
  for (const p of PUZZLES) {
    if (p.kind !== "levers" || isSolved(p)) continue;
    const i = p.levers.findIndex((l) => same(loc, l.pos));
    if (i < 0) continue;
    let all = true;
    p.levers.forEach((l, k) => {
      let on;
      if (k === i) on = !!ev.isPowered;
      else { try { on = !!block(l.pos)?.permutation.getState("open_bit"); } catch { on = false; } }
      if (p.lamps?.length) lamp(p, k, on);
      if (on !== l.want) all = false;
    });
    sound("random.click", loc, ev.isPowered ? 1.2 : 0.8);
    if (all) solve(p);
  }
});

// ---------------------------------------------------------------- the troll trap
const trapBusy = new Set();
world.afterEvents.pressurePlatePush.subscribe((ev) => {
  const loc = ev.block?.location;
  if (!loc) return;
  for (const t of WORLD.traps) {
    if (!same(loc, t.plate) || trapBusy.has(t.id)) continue;
    trapBusy.add(t.id);
    const [x0, y0, z0, x1, , z1] = t.floor;
    const cells = [];
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) cells.push([x, y0, z]);
    sound("mob.witch.celebrate", { x: loc.x, y: loc.y, z: loc.z });
    system.runTimeout(() => {
      setBlock(t.plate, "minecraft:air");
      for (const c of cells) setBlock(c, "minecraft:air");
    }, 6);
    system.runTimeout(() => {
      for (const c of cells) setBlock(c, "minecraft:smooth_stone");
      setBlock(t.plate, "minecraft:light_weighted_pressure_plate");
      trapBusy.delete(t.id);
    }, 120);
  }
});

// ---------------------------------------------------------------- lucky blocks
const TOYS = ["toy:squishy_cat", "toy:squishy_strawberry", "toy:squishy_donut", "toy:pop_it", "toy:fidget_spinner", "toy:slime_putty",
  "toy:hula_hoop", "toy:jump_rope", "toy:bubble_wand", "toy:yoyo", "toy:bouncy_ball", "toy:rc_remote", "toy:skateboard",
  "toy:balloon", "toy:kite", "toy:foam_blaster", "toy:confetti_popper", "toy:cube_puzzle", "toy:plush_teddy", "toy:plush_bunny",
  "toy:plush_puppy", "toy:plush_unicorn", "toy:plush_dino", "toy:trampoline"];
const WOOLS = ["red", "orange", "yellow", "lime", "light_blue", "purple", "magenta", "pink"];

function drop(loc, id, n = 1) {
  try { dim().spawnItem(new ItemStack(id, n), { x: loc.x + 0.5, y: loc.y + 0.6, z: loc.z + 0.5 }); return true; } catch { return false; }
}
function spawn(type, loc) { try { return dim().spawnEntity(type, loc); } catch { return undefined; } }
function airAt(x, y, z) { try { return dim().getBlock({ x, y, z })?.typeId === "minecraft:air"; } catch { return false; } }

const LUCK = [
  [10, "treasure", (pl, l) => { drop(l, "minecraft:diamond", 3 + Math.floor(Math.random() * 4)); drop(l, "minecraft:emerald", 4); drop(l, "minecraft:gold_ingot", 6); }],
  [10, "toy", (pl, l) => { if (!drop(l, pick(TOYS))) drop(l, "minecraft:cake"); }],
  [6, "pet", (pl, l) => {
    const e = spawn(pick(["minecraft:wolf", "minecraft:cat", "minecraft:parrot"]), { x: l.x + 0.5, y: l.y, z: l.z + 0.5 });
    try { e?.getComponent("minecraft:tameable")?.tame(pl); } catch {}
    puff("minecraft:heart_particle", l, 8);
  }],
  [7, "farm", (pl, l) => {
    for (let i = 0; i < 6; i++) spawn(pick(["minecraft:chicken", "minecraft:pig", "minecraft:sheep", "minecraft:rabbit", "minecraft:cow"]) + "<minecraft:entity_born>",
      { x: l.x + 0.5 + (Math.random() - 0.5) * 3, y: l.y + 0.2, z: l.z + 0.5 + (Math.random() - 0.5) * 3 });
  }],
  [8, "fireworks", (pl, l) => {
    for (let i = 0; i < 5; i++) system.runTimeout(() => spawn("minecraft:fireworks_rocket", { x: l.x + 0.5 + (Math.random() - 0.5) * 4, y: l.y + 1, z: l.z + 0.5 + (Math.random() - 0.5) * 4 }), i * 6);
  }],
  [6, "rainbow tower", (pl, l) => {
    for (let k = 0; k < 8; k++) if (airAt(l.x, l.y + k, l.z)) { try { dim().getBlock({ x: l.x, y: l.y + k, z: l.z }).setType(`minecraft:${WOOLS[k % WOOLS.length]}_wool`); } catch {} }
  }],
  [6, "cake party", (pl, l) => {
    for (const [a, c] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (airAt(l.x + a, l.y, l.z + c) && !airAt(l.x + a, l.y - 1, l.z + c)) {
      try { dim().getBlock({ x: l.x + a, y: l.y, z: l.z + c }).setType("minecraft:cake"); } catch {}
    }
    drop(l, "minecraft:cookie", 8);
  }],
  [5, "float", (pl, l) => { try { pl.addEffect("levitation", 50, { amplifier: 1 }); pl.addEffect("slow_falling", 260, { amplifier: 0 }); } catch {} }],
  [6, "super speed", (pl, l) => { try { pl.addEffect("speed", 600, { amplifier: 2 }); pl.addEffect("jump_boost", 600, { amplifier: 1 }); } catch {} }],
  [5, "chicken rain", (pl, l) => { for (let i = 0; i < 8; i++) spawn("minecraft:chicken", { x: l.x + (Math.random() - 0.5) * 6, y: l.y + 10 + i, z: l.z + (Math.random() - 0.5) * 6 }); }],
  [6, "armour", (pl, l) => {
    const m = pick(["diamond", "golden", "iron"]);
    for (const part of ["helmet", "chestplate", "leggings", "boots"]) drop(l, `minecraft:${m}_${part}`);
  }],
  [5, "tools", (pl, l) => { for (const t of ["sword", "pickaxe", "axe", "shovel"]) drop(l, `minecraft:diamond_${t}`); }],
  [4, "golden apples", (pl, l) => { drop(l, "minecraft:golden_apple", 3); drop(l, "minecraft:enchanted_golden_apple", 1); }],
  [3, "more lucky blocks", (pl, l) => { drop(l, "blaze:lucky_block", 3); }],
  [3, "friend", (pl, l) => { visit(pl, pick(NPC_TYPES), true); }],
  [5, "sweets", (pl, l) => { drop(l, "minecraft:cookie", 16); drop(l, "minecraft:pumpkin_pie", 4); drop(l, "minecraft:sweet_berries", 16); }],
];
const LUCK_TOTAL = LUCK.reduce((s, [w]) => s + w, 0);

world.afterEvents.playerBreakBlock.subscribe((ev) => {
  if (ev.brokenBlockPermutation?.type?.id !== "blaze:lucky_block") return;
  const loc = ev.block.location;
  const pl = ev.player;
  system.run(() => openLucky(pl, loc));
});

function openLucky(pl, loc, forced) {
  let r = Math.random() * LUCK_TOTAL;
  let chosen = LUCK[0];
  for (const e of LUCK) { r -= e[0]; if (r <= 0) { chosen = e; break; } }
  if (forced) chosen = LUCK.find((e) => e[1] === forced) ?? chosen;
  puff("minecraft:totem_particle", { x: loc.x + 0.5, y: loc.y, z: loc.z + 0.5 }, 16, 0.8);
  sound("random.orb", loc, 1.4);
  try { chosen[2](pl, loc); } catch {}
  return chosen[1];
}

// refill the Lucky Block field every morning
system.runInterval(() => {
  const spots = WORLD.luckySpots;
  if (!spots.length) return;
  const centre = v3(spots[Math.floor(spots.length / 2)]);
  if (!nearAnyPlayer(centre, 40)) return;
  const today = day();
  if (getProp("bw:luckyDay", 0) >= today) return;
  for (const s of spots) { const b = block(s); if (b?.typeId === "minecraft:air") setBlock(s, "blaze:lucky_block"); }
  setProp("bw:luckyDay", today);
}, 200);

// ---------------------------------------------------------------- Blaze and Ruby
function npcsNear(loc, r) {
  try { return dim().getEntities({ location: loc, maxDistance: r }).filter((e) => NPC_TYPES.includes(e.typeId)); } catch { return []; }
}
function makeNpc(type, loc) {
  const e = spawn(type, loc);
  if (!e) return undefined;
  try { e.nameTag = NPCS[type].name; } catch {}
  puff(NPCS[type].poof, loc, 16, 0.8);
  sound("random.pop", loc, 0.9);
  return e;
}

// at home: when someone comes near their house and they aren't around, they're there
system.runInterval(() => {
  for (const type of NPC_TYPES) {
    const home = place(NPCS[type].home);
    if (!home || !nearAnyPlayer(home, 48)) continue;
    const there = npcsNear(home, 70).some((e) => e.typeId === type);
    if (!there) makeNpc(type, home);
  }
}, 100);

// out in the lands: now and then one of them pops up to play
function inTown(loc) { return Math.hypot(loc.x - WORLD.town.center[0], loc.z - WORLD.town.center[1]) < WORLD.town.radius; }
function groundNear(pl, dist) {
  for (let tries = 0; tries < 8; tries++) {
    const a = Math.random() * Math.PI * 2;
    const x = Math.floor(pl.location.x + Math.cos(a) * dist), z = Math.floor(pl.location.z + Math.sin(a) * dist);
    for (let y = Math.floor(pl.location.y) + 4; y > pl.location.y - 6; y--) {
      if (!airAt(x, y, z) && airAt(x, y + 1, z) && airAt(x, y + 2, z)) return { x: x + 0.5, y: y + 1, z: z + 0.5 };
    }
  }
  return undefined;
}
function visit(pl, type, now) {
  if (npcsNear(pl.location, 40).length && !now) return undefined;
  const spot = groundNear(pl, now ? 3 : 6);
  if (!spot) return undefined;
  const e = makeNpc(type, spot);
  if (!e) return undefined;
  follow(e, pl);
  wave(e);
  system.runTimeout(() => { try { if (e.isValid()) e.triggerEvent("blaze:stay"); } catch {} }, 20 * 60 * 3);
  return e;
}
system.runInterval(() => {
  for (const pl of players()) {
    if (inTown(pl.location) || Math.random() > 0.22) continue;
    visit(pl, pick(NPC_TYPES));
  }
}, 1200);

function follow(e, pl) {
  try { e.getComponent("minecraft:tameable")?.tame(pl); } catch {}
  try { e.triggerEvent("blaze:follow"); } catch {}
}
function wave(e) {
  try { e.triggerEvent("blaze:wave"); } catch {}
  system.runTimeout(() => { try { if (e.isValid()) e.triggerEvent("blaze:unwave"); } catch {} }, 40);
}

// remember the places each player has been, for "show me a secret"
system.runInterval(() => {
  for (const pl of players()) {
    let seen;
    try { seen = JSON.parse(pl.getDynamicProperty("bw:seen") ?? "[]"); } catch { seen = []; }
    let changed = false;
    for (const [k, p] of Object.entries(WORLD.places)) {
      if (!seen.includes(k) && d3(pl.location, v3(p)) < 8) { seen.push(k); changed = true; }
    }
    if (changed) { try { pl.setDynamicProperty("bw:seen", JSON.stringify(seen)); } catch {} }
  }
}, 40);

function secretFor(pl) {
  const cands = [];
  for (const p of PUZZLES) if (!isSolved(p)) cands.push(gateCentre(p));
  let seen;
  try { seen = JSON.parse(pl.getDynamicProperty("bw:seen") ?? "[]"); } catch { seen = []; }
  for (const [k, p] of Object.entries(WORLD.places)) if (!seen.includes(k)) cands.push(v3(p));
  cands.sort((a, b) => d3(pl.location, a) - d3(pl.location, b));
  return cands[0];
}

const trails = new Map();
function sparkleTrail(pl, target) {
  const id = pl.id;
  if (trails.has(id)) system.clearRun(trails.get(id));
  let n = 0;
  const run = system.runInterval(() => {
    n++;
    if (n > 60 || !target) { system.clearRun(run); trails.delete(id); return; }
    const from = pl.location;
    const dx = target.x - from.x, dz = target.z - from.z, L = Math.hypot(dx, dz);
    if (L < 4) { system.clearRun(run); trails.delete(id); puff("minecraft:totem_particle", target, 20, 1); return; }
    for (let s = 1.5; s < Math.min(L, 12); s += 1.2) {
      try { dim().spawnParticle("minecraft:villager_happy", { x: from.x + (dx / L) * s, y: from.y + 0.3, z: from.z + (dz / L) * s }); } catch {}
    }
  }, 5);
  trails.set(id, run);
}

world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const t = ev.target;
  if (!t || !NPC_TYPES.includes(t.typeId)) return;
  if (ev.itemStack?.typeId === "minecraft:name_tag") return;
  ev.cancel = true;
  const pl = ev.player;
  system.run(() => talk(pl, t));
});

function talk(pl, npc) {
  const info = NPCS[npc.typeId];
  wave(npc);
  sound("random.pop", npc.location, 1.3);
  const form = new ActionFormData()
    .title(info.name)
    .body(pick(info.lines))
    .button("Follow me!", "textures/items/lead")
    .button("Stay here", "textures/items/bed_red")
    .button("Show me a secret!", "textures/items/compass_item")
    .button("Lucky block, please!", "textures/blocks/blaze_lucky_block");
  form.show(pl).then((r) => {
    if (r.canceled || r.selection === undefined) return;
    if (r.selection === 0) follow(npc, pl);
    else if (r.selection === 1) { try { npc.triggerEvent("blaze:stay"); } catch {} }
    else if (r.selection === 2) {
      const target = secretFor(pl);
      if (target) { bar(pl, "§eFollow the sparkles!"); sparkleTrail(pl, target); follow(npc, pl); }
    } else if (r.selection === 3) giveLucky(pl, npc);
  }).catch(() => {});
}

function giveLucky(pl, npc) {
  const today = day();
  let last;
  try { last = pl.getDynamicProperty("bw:luckyGift"); } catch {}
  if (last === today) { bar(pl, `§e${NPCS[npc.typeId].name}: Come back tomorrow!`); return false; }
  try {
    const inv = pl.getComponent("minecraft:inventory").container;
    const left = inv.addItem(new ItemStack("blaze:lucky_block", 1));
    if (left) dim().spawnItem(left, pl.location);
    pl.setDynamicProperty("bw:luckyGift", today);
  } catch { return false; }
  puff("minecraft:totem_particle", pl.location, 12, 0.6);
  sound("random.levelup", pl.location, 1.5);
  return true;
}

// ---------------------------------------------------------------- ores
// The world was built with plain stone underground. As you explore, each chunk near you gets ore veins put into its
// stone (only stone, so tunnels and builds are left alone), once, and always the same for the same chunk.
// Like normal Minecraft: coal, iron and copper everywhere; gold, lapis and redstone lower down; diamonds and
// emeralds deepest.
const ORES = [   // [ore, highest y, weight, vein size min, max]
  ["coal", 30, 6, 4, 9], ["iron", 30, 5, 3, 7], ["copper", 30, 3, 4, 8], ["gold", 0, 2, 3, 6],
  ["lapis", 5, 1.5, 3, 6], ["redstone", -10, 2, 3, 7], ["diamond", -35, 1.3, 1, 4], ["emerald", 10, 0.3, 1, 2]];
const ORE_TOP = WORLD.ground - 5, ORE_BOTTOM = -62, VEINS_PER_CHUNK = 14;
function rng(seed) {
  let s = seed >>> 0;
  return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
function oreChunk(cx, cz) {
  const key = `bw:ore:${cx},${cz}`;
  if (getProp(key, false)) return true;
  const test = block([cx * 16 + 8, ORE_BOTTOM + 2, cz * 16 + 8]);
  if (!test) return false;                       // not loaded yet
  const r = rng((cx * 73856093) ^ (cz * 19349663) ^ 0x5eed);
  let placed = 0;
  for (let v = 0; v < VEINS_PER_CHUNK; v++) {
    let x = cx * 16 + Math.floor(r() * 16), z = cz * 16 + Math.floor(r() * 16);
    let y = ORE_BOTTOM + Math.floor(r() * (ORE_TOP - ORE_BOTTOM));
    const ok = ORES.filter((o) => y <= o[1]);
    let roll = r() * ok.reduce((s, o) => s + o[2], 0), ore = ok[0];
    for (const o of ok) { roll -= o[2]; if (roll <= 0) { ore = o; break; } }
    const n = ore[3] + Math.floor(r() * (ore[4] - ore[3] + 1));
    for (let k = 0; k < n; k++) {
      const b = block([x, y, z]);
      if (b?.typeId === "minecraft:stone") { setBlock([x, y, z], `minecraft:${ore[0]}_ore`); placed++; }
      x += Math.floor(r() * 3) - 1; y += Math.floor(r() * 3) - 1; z += Math.floor(r() * 3) - 1;
      y = Math.max(ORE_BOTTOM, Math.min(ORE_TOP, y));
    }
  }
  setProp(key, true);
  return placed >= 0;
}
const oreQueue = [];
system.runInterval(() => {
  if (!oreQueue.length) {
    const want = new Set();
    for (const pl of players()) {
      const pcx = Math.floor(pl.location.x / 16), pcz = Math.floor(pl.location.z / 16);
      for (let a = -3; a <= 3; a++) for (let c = -3; c <= 3; c++) {
        const k = `${pcx + a},${pcz + c}`;
        if (!getProp(`bw:ore:${k}`, false)) want.add(k);
      }
    }
    for (const k of want) oreQueue.push(k.split(",").map(Number));
    const me = players()[0]?.location ?? { x: 0, z: 0 };
    const dist = (p) => Math.hypot(p[0] * 16 + 8 - me.x, p[1] * 16 + 8 - me.z);
    oreQueue.sort((p, q) => dist(p) - dist(q));          // nearest first
  }
  const next = oreQueue.shift();
  if (next) oreChunk(next[0], next[1]);
}, 3);

// ---------------------------------------------------------------- testing commands
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  const pl = ev.sourceEntity;
  if (ev.id === "blaze:visit" && pl) visit(pl, pick(NPC_TYPES), true);
  else if (ev.id === "blaze:solve") PUZZLES.forEach(solve);
  else if (ev.id === "blaze:reset") PUZZLES.forEach(unsolve);
  else if (ev.id === "blaze:lucky" && pl) openLucky(pl, { x: Math.floor(pl.location.x), y: Math.floor(pl.location.y), z: Math.floor(pl.location.z) + 2 }, ev.message || undefined);
});

// for the tests
export const _test = { solve, unsolve, isSolved, openLucky, visit, secretFor, giveLucky, LUCK, oreChunk };
