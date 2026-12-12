// Toy Box: real-world toys to play with in Minecraft. Tap ("use") a toy to play with it.
//
//  Squishies: squish!            Pop-It: pop the bubbles one row at a time.   Fidget Spinner: spin it.
//  Slime Putty: stretch it.      Puzzle Cube: twist it until it's solved.     Bubble Wand: blow bubbles.
//  Confetti Popper: pop!         Hula Hoop and Jump Rope: play for a while (tap again to stop).
//  Yo-Yo: up and down.           Kite and Balloon: hold them and they fly above you (the balloon makes you float down slowly).
//  Bouncy Ball: throw it and it bounces. Tap it to pick it up.
//  Foam Blaster: shoots foam darts (they don't hurt anyone).
//  RC Car: tap to put the car down; hold the remote and look where you want it to drive. Crouch and tap to put it away.
//  Skateboard: put it down and tap it to ride. Crouch and tap to pick it up.
//  Plushies: put them down. Tap one for a hug, crouch and tap to pick it up.
//  Trampoline: jump on it!       Toy Box: tap it to pick any toy.
import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";

const TOY_LIST = [
  ["toy:squishy_cat", "Squishy Cat"], ["toy:squishy_strawberry", "Squishy Strawberry"], ["toy:squishy_donut", "Squishy Donut"],
  ["toy:squishy_frog", "Squishy Frog"], ["toy:pop_it", "Pop-It"], ["toy:fidget_spinner", "Fidget Spinner"],
  ["toy:slime_putty", "Slime Putty"], ["toy:cube_puzzle", "Puzzle Cube"], ["toy:bubble_wand", "Bubble Wand"],
  ["toy:confetti_popper", "Confetti Popper"], ["toy:hula_hoop", "Hula Hoop"], ["toy:jump_rope", "Jump Rope"], ["toy:yoyo", "Yo-Yo"],
  ["toy:kite", "Kite"], ["toy:balloon", "Balloon"], ["toy:bouncy_ball", "Bouncy Ball"], ["toy:foam_blaster", "Foam Blaster"],
  ["toy:rc_remote", "RC Car"], ["toy:skateboard", "Skateboard"], ["toy:trampoline", "Trampoline"],
  ["toy:plush_teddy", "Teddy Bear"], ["toy:plush_bunny", "Bunny Plush"], ["toy:plush_puppy", "Puppy Plush"],
  ["toy:plush_unicorn", "Unicorn Plush"], ["toy:plush_dino", "Dino Plush"],
];
const SQUISH = {
  "toy:squishy_cat": "toy:squishy_cat_squished", "toy:squishy_strawberry": "toy:squishy_strawberry_squished",
  "toy:squishy_donut": "toy:squishy_donut_squished", "toy:squishy_frog": "toy:squishy_frog_squished",
  "toy:slime_putty": "toy:slime_putty_stretched",
};
const UNSQUISH = Object.fromEntries(Object.entries(SQUISH).map(([a, b]) => [b, a]));
const POP = ["toy:pop_it", "toy:pop_it_1", "toy:pop_it_2", "toy:pop_it_3", "toy:pop_it_4"];
const CUBE = ["toy:cube_puzzle", "toy:cube_puzzle_1", "toy:cube_puzzle_2", "toy:cube_puzzle_solved"];
const PLUSH = ["toy:plush_teddy", "toy:plush_bunny", "toy:plush_puppy", "toy:plush_unicorn", "toy:plush_dino"];

// ---------------------------------------------------------------- helpers
const players = () => { try { return world.getPlayers(); } catch { return []; } };
const d3 = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
function sound(pl, id, pitch = 1, loc) { try { pl.dimension.playSound(id, loc ?? pl.location, { pitch, volume: 1 }); } catch {} }
function particle(pl, id, loc) { try { pl.dimension.spawnParticle(id, loc); } catch {} }
function eye(pl) { try { return pl.getHeadLocation(); } catch { return { x: pl.location.x, y: pl.location.y + 1.6, z: pl.location.z }; } }
function view(pl) { try { return pl.getViewDirection(); } catch { return { x: 0, y: 0, z: 1 }; } }
function yaw(pl) { try { return pl.getRotation().y; } catch { return 0; } }
function ahead(pl, dist, dy = 0) {
  const e = eye(pl), v = view(pl);
  return { x: e.x + v.x * dist, y: e.y + v.y * dist + dy, z: e.z + v.z * dist };
}
function isCreative(pl) { try { return String(pl.getGameMode()).toLowerCase() === "creative"; } catch { return false; } }
function inv(pl) { try { return pl.getComponent("minecraft:inventory").container; } catch { return undefined; } }
function held(pl) { try { return inv(pl)?.getItem(pl.selectedSlotIndex)?.typeId; } catch { return undefined; } }
function setHeld(pl, from, to) {
  const c = inv(pl);
  if (!c) return false;
  try {
    const it = c.getItem(pl.selectedSlotIndex);
    if (it?.typeId !== from) return false;
    c.setItem(pl.selectedSlotIndex, new ItemStack(to, 1));
    return true;
  } catch { return false; }
}
function swapAnywhere(pl, from, to) {
  const c = inv(pl);
  if (!c) return false;
  for (let i = 0; i < c.size; i++) {
    try { if (c.getItem(i)?.typeId === from) { c.setItem(i, new ItemStack(to, 1)); return true; } } catch {}
  }
  return false;
}
function takeOne(pl, typeId) {
  if (isCreative(pl)) return;
  const c = inv(pl);
  if (!c) return;
  try {
    const it = c.getItem(pl.selectedSlotIndex);
    if (it?.typeId !== typeId) return;
    if (it.amount > 1) { it.amount -= 1; c.setItem(pl.selectedSlotIndex, it); } else c.setItem(pl.selectedSlotIndex, undefined);
  } catch {}
}
function give(pl, typeId, n = 1) {
  try {
    const left = inv(pl)?.addItem(new ItemStack(typeId, n));
    if (left) pl.dimension.spawnItem(left, pl.location);
    return true;
  } catch { return false; }
}
function groundSpot(pl, maxDistance = 6) {
  let hit;
  try { hit = pl.getBlockFromViewDirection({ maxDistance }); } catch {}
  if (!hit?.block) return undefined;
  const b = hit.block.location;
  return { x: b.x + 0.5, y: b.y + 1, z: b.z + 0.5 };
}
const later = [];          // [{at, fn}]
function after(ticks, fn) { later.push({ at: system.currentTick + ticks, fn }); }

// ---------------------------------------------------------------- toys that follow you (hoop, rope, yo-yo, kite, balloon)
const fx = new Map();      // `${playerId}:${kind}` -> {entity, until, kind, player}
function startFx(pl, kind, ticks) {
  const key = `${pl.id}:${kind}`;
  if (fx.has(key)) { stopFx(key); return false; }
  let e;
  try { e = pl.dimension.spawnEntity(`toy:${kind}`, fxSpot(pl, kind)); } catch { return false; }
  fx.set(key, { entity: e, until: ticks ? system.currentTick + ticks : Infinity, kind, player: pl });
  return true;
}
function stopFx(key) {
  const f = fx.get(key);
  fx.delete(key);
  try { f?.entity?.remove(); } catch {}
}
function fxSpot(pl, kind) {
  const p = pl.location, v = view(pl);
  const L = Math.hypot(v.x, v.z) || 1, fx_ = v.x / L, fz = v.z / L;
  if (kind === "hoop") return { x: p.x, y: p.y + 0.95, z: p.z };
  if (kind === "rope") return { x: p.x, y: p.y, z: p.z };
  if (kind === "yoyo") return { x: p.x + fx_ * 0.6 - fz * 0.35, y: p.y + 0.35, z: p.z + fz * 0.6 + fx_ * 0.35 };
  if (kind === "kite") return { x: p.x - fx_ * 5, y: p.y + 7, z: p.z - fz * 5 };
  if (kind === "balloon") return { x: p.x + fx_ * 0.4 - fz * 0.4, y: p.y + 1.9, z: p.z + fz * 0.4 + fx_ * 0.4 };
  return p;
}
const HOLD = { kite: "toy:kite", balloon: "toy:balloon" };
let jumpTick = 0;
system.runInterval(() => {
  const now = system.currentTick;
  for (let i = later.length - 1; i >= 0; i--) if (later[i].at <= now) { const t = later.splice(i, 1)[0]; try { t.fn(); } catch {} }
  for (const [key, f] of [...fx]) {
    const pl = f.player;
    let ok = true;
    try { ok = pl.isValid() && f.entity.isValid(); } catch { ok = false; }
    if (!ok || now > f.until || (HOLD[f.kind] && held(pl) !== HOLD[f.kind])) { stopFx(key); continue; }
    try { f.entity.teleport(fxSpot(pl, f.kind), { rotation: { x: 0, y: yaw(pl) } }); } catch {}
    if (f.kind === "rope" && now % 14 === 0) {
      try { if (pl.isOnGround) { pl.applyKnockback(0, 0, 0, 0.42); sound(pl, "step.cloth", 1.4); } } catch {}
    }
    if (f.kind === "balloon" && now % 10 === 0) {
      try { pl.addEffect("slow_falling", 20, { amplifier: 0, showParticles: false }); } catch {}
    }
    if (f.kind === "hoop" && now % 20 === 0) sound(pl, "random.click", 0.7);
  }
  // squishies spring back
  for (const pl of players()) {
    const id = held(pl);
    if (id && UNSQUISH[id] && !squishAt.has(pl.id)) setHeld(pl, id, UNSQUISH[id]);
  }
}, 1);

// tidy up toys left over from before (if the world was closed mid-hoop)
system.runInterval(() => {
  const live = new Set([...fx.values()].map((f) => { try { return f.entity.id; } catch { return ""; } }));
  for (const pl of players()) {
    let near = [];
    try { near = pl.dimension.getEntities({ location: pl.location, maxDistance: 64, families: ["toy_fx"] }); } catch {}
    for (const e of near) if (!live.has(e.id)) { try { e.remove(); } catch {} }
  }
}, 100);

// ---------------------------------------------------------------- tapping a toy
const lastUse = new Map();
const squishAt = new Map();
const spinning = new Map();

world.afterEvents.itemUse.subscribe(({ source: pl, itemStack }) => {
  const id = itemStack?.typeId ?? "";
  if (!id.startsWith("toy:") || pl?.typeId !== "minecraft:player") return;
  const now = system.currentTick;
  if ((lastUse.get(pl.id) ?? -99) > now - 4) return;
  lastUse.set(pl.id, now);
  useToy(pl, id);
});

function useToy(pl, id) {
  if (SQUISH[id]) return squish(pl, id);
  if (POP.includes(id)) return pop(pl, id);
  if (CUBE.includes(id)) return twist(pl, id);
  if (PLUSH.includes(id)) return putDown(pl, id, id.replace("toy:", "toy:"));
  switch (id) {
    case "toy:fidget_spinner": case "toy:fidget_spinner_spin": return spin(pl);
    case "toy:bubble_wand": return bubbles(pl);
    case "toy:confetti_popper": return confetti(pl);
    case "toy:hula_hoop": return startFx(pl, "hoop", 200) && sound(pl, "random.pop", 0.8);
    case "toy:jump_rope": return startFx(pl, "rope", 200);
    case "toy:yoyo": return startFx(pl, "yoyo", 100);
    case "toy:kite": return startFx(pl, "kite", 0) && sound(pl, "mob.phantom.flap", 1.4);
    case "toy:balloon": return startFx(pl, "balloon", 0) && sound(pl, "random.pop", 1.6);
    case "toy:bouncy_ball": return throwBall(pl);
    case "toy:foam_blaster": return blast(pl);
    case "toy:rc_remote": return remote(pl);
    case "toy:skateboard": return putDown(pl, id, "toy:skateboard");
    case "toy:toy_box": return toyBox(pl);
  }
}

function squish(pl, id) {
  if (!setHeld(pl, id, SQUISH[id])) return;
  squishAt.set(pl.id, system.currentTick);
  sound(pl, id === "toy:slime_putty" ? "mob.slime.big" : "mob.slime.small", 1.3 + Math.random() * 0.3);
  if (id !== "toy:slime_putty") particle(pl, "minecraft:heart_particle", ahead(pl, 0.8, -0.3));
  after(12, () => { squishAt.delete(pl.id); if (!setHeld(pl, SQUISH[id], id)) swapAnywhere(pl, SQUISH[id], id); });
}

function pop(pl, id) {
  const i = POP.indexOf(id);
  if (i === POP.length - 1) {
    setHeld(pl, id, POP[0]);
    sound(pl, "random.levelup", 2);
    particle(pl, "toy:confetti", ahead(pl, 1));
  } else {
    setHeld(pl, id, POP[i + 1]);
    sound(pl, "random.pop", 1 + Math.random() * 0.8);
  }
}

function twist(pl, id) {
  const i = CUBE.indexOf(id);
  const next = CUBE[(i + 1) % CUBE.length];
  setHeld(pl, id, next);
  sound(pl, "random.click", 1.2 + i * 0.1);
  if (next === "toy:cube_puzzle_solved") {
    sound(pl, "random.levelup", 1.6);
    particle(pl, "toy:confetti", ahead(pl, 1));
  }
}

function spin(pl) {
  if (spinning.has(pl.id)) { spinning.set(pl.id, system.currentTick + 60); return; }
  spinning.set(pl.id, system.currentTick + 60);
  const run = system.runInterval(() => {
    const until = spinning.get(pl.id);
    const h = held(pl);
    if (!until || system.currentTick > until || !(h === "toy:fidget_spinner" || h === "toy:fidget_spinner_spin")) {
      system.clearRun(run);
      spinning.delete(pl.id);
      if (!setHeld(pl, "toy:fidget_spinner_spin", "toy:fidget_spinner")) swapAnywhere(pl, "toy:fidget_spinner_spin", "toy:fidget_spinner");
      return;
    }
    if (h === "toy:fidget_spinner") setHeld(pl, h, "toy:fidget_spinner_spin");
    else setHeld(pl, h, "toy:fidget_spinner");
    if (system.currentTick % 8 === 0) sound(pl, "random.click", 1.8);
  }, 2);
}

function bubbles(pl) {
  sound(pl, "bubble.pop", 1.2);
  for (let k = 0; k < 4; k++) after(k * 5, () => particle(pl, "toy:bubbles", ahead(pl, 1.4, -0.2)));
}

function confetti(pl) {
  particle(pl, "toy:confetti", ahead(pl, 1.5, 0.2));
  sound(pl, "firework.blast", 1.3);
  sound(pl, "random.pop", 0.8);
}

// ---------------------------------------------------------------- bouncy ball
const balls = new Map();   // entity id -> {e, prevVy, bounces, until}
function throwBall(pl) {
  let e;
  try { e = pl.dimension.spawnEntity("toy:ball", ahead(pl, 1)); } catch { return; }
  const v = view(pl);
  try { e.applyImpulse({ x: v.x * 1.1, y: v.y * 1.1 + 0.3, z: v.z * 1.1 }); } catch {}
  balls.set(e.id, { e, prevVy: 0, bounces: 0, until: system.currentTick + 200 });
  takeOne(pl, "toy:bouncy_ball");
  sound(pl, "random.bow", 1.5);
}
system.runInterval(() => {
  for (const [id, b] of [...balls]) {
    let vel;
    try { if (!b.e.isValid() || system.currentTick > b.until) { balls.delete(id); continue; } vel = b.e.getVelocity(); } catch { balls.delete(id); continue; }
    if (b.prevVy < -0.25 && vel.y > -0.06 && b.bounces < 8) {
      try { b.e.applyImpulse({ x: 0, y: -b.prevVy * 0.78, z: 0 }); } catch {}
      b.bounces++;
      try { b.e.dimension.playSound("random.pop", b.e.location, { pitch: 0.6 + b.bounces * 0.1, volume: 0.6 }); } catch {}
      b.prevVy = 0;
    } else b.prevVy = vel.y;
  }
}, 1);

// ---------------------------------------------------------------- foam blaster
function blast(pl) {
  let e;
  try { e = pl.dimension.spawnEntity("toy:dart", ahead(pl, 1.2, -0.1)); } catch { return; }
  const v = view(pl);
  const vel = { x: v.x * 2.2, y: v.y * 2.2 + 0.05, z: v.z * 2.2 };
  let shot = false;
  try { const p = e.getComponent("minecraft:projectile"); if (p) { p.owner = pl; p.shoot(vel); shot = true; } } catch {}
  if (!shot) { try { e.applyImpulse(vel); } catch {} }
  sound(pl, "random.bow", 1.8);
  after(120, () => { try { if (e.isValid()) e.remove(); } catch {} });
}

// ---------------------------------------------------------------- RC car
const cars = new Map();    // player id -> car entity
function remote(pl) {
  const car = cars.get(pl.id);
  let ok = false;
  try { ok = !!car && car.isValid() && d3(car.location, pl.location) < 64; } catch {}
  if (ok && pl.isSneaking) {
    try { particle(pl, "minecraft:knockback_roar_particle", car.location); car.remove(); } catch {}
    cars.delete(pl.id);
    sound(pl, "random.pop", 1.2);
    return;
  }
  if (ok) return;
  const spot = groundSpot(pl, 6) ?? { x: pl.location.x, y: pl.location.y, z: pl.location.z };
  try {
    const e = pl.dimension.spawnEntity("toy:rc_car", spot);
    cars.set(pl.id, e);
    sound(pl, "random.orb", 1.2);
  } catch {}
}
function solidAt(dim, x, y, z) {
  try {
    const b = dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
    if (!b) return true;
    const t = b.typeId;
    return !(t === "minecraft:air" || t.includes("grass") && !t.includes("block") || t.includes("flower") || t.includes("carpet")
      || t.includes("snow_layer") || t.includes("water") || t.includes("fern") || t.includes("poppy") || t.includes("dandelion")
      || t.includes("tulip") || t.includes("petals") || t.includes("torch") || t.includes("rail"));
  } catch { return true; }
}
system.runInterval(() => {
  for (const pl of players()) {
    const car = cars.get(pl.id);
    if (!car) continue;
    try { if (!car.isValid()) { cars.delete(pl.id); continue; } } catch { cars.delete(pl.id); continue; }
    if (held(pl) !== "toy:rc_remote") continue;
    let hit;
    try { hit = pl.getBlockFromViewDirection({ maxDistance: 48 }); } catch {}
    if (!hit?.block) continue;
    const t = hit.block.location, c = car.location, dim = car.dimension;
    const dx = t.x + 0.5 - c.x, dz = t.z + 0.5 - c.z, L = Math.hypot(dx, dz);
    if (L < 1.2) continue;
    const step = Math.min(0.36, L);
    const nx = c.x + (dx / L) * step, nz = c.z + (dz / L) * step;
    let ny = c.y;
    if (solidAt(dim, nx, ny + 0.1, nz)) {
      if (solidAt(dim, nx, ny + 1.1, nz) || solidAt(dim, nx, ny + 2.1, nz)) continue;      // a wall: stop
      ny = Math.floor(ny) + 1;                                                              // drive up a step
    } else if (!solidAt(dim, nx, ny - 0.5, nz)) {
      ny = solidAt(dim, nx, ny - 1.5, nz) ? Math.floor(ny) - 1 : ny - 0.5;                 // drive down a step, or fall
    }
    try { car.teleport({ x: nx, y: ny, z: nz }, { facingLocation: { x: t.x + 0.5, y: ny, z: t.z + 0.5 } }); } catch {}
    if (system.currentTick % 12 === 0) { try { dim.playSound("note.hat", car.location, { pitch: 0.7, volume: 0.4 }); } catch {} }
  }
}, 1);

// ---------------------------------------------------------------- putting things down, picking them up
function putDown(pl, itemId, entityId) {
  const spot = groundSpot(pl, 6);
  if (!spot) return;
  try {
    const e = pl.dimension.spawnEntity(entityId, spot);
    e.teleport(spot, { facingLocation: pl.location });
  } catch { return; }
  takeOne(pl, itemId);
  sound(pl, "random.pop", 1.4, spot);
}

world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const t = ev.target, pl = ev.player;
  if (!t?.typeId?.startsWith("toy:")) return;
  const type = t.typeId;
  if (type === "toy:skateboard") {
    if (!pl.isSneaking) return;              // tap to ride
    ev.cancel = true;
    system.run(() => { try { const r = t.getComponent("minecraft:rideable")?.getRiders() ?? []; if (r.length) return; t.remove(); } catch { return; } give(pl, "toy:skateboard"); sound(pl, "random.pop", 1.2); });
    return;
  }
  if (PLUSH.includes(type)) {
    ev.cancel = true;
    system.run(() => {
      if (pl.isSneaking) { try { t.remove(); } catch { return; } give(pl, type); sound(pl, "random.pop", 1.2); }
      else { for (let i = 0; i < 4; i++) particle(pl, "minecraft:heart_particle", { x: t.location.x + (Math.random() - 0.5), y: t.location.y + 0.8 + Math.random() * 0.4, z: t.location.z + (Math.random() - 0.5) }); sound(pl, "mob.rabbit.idle", 1.6, t.location); }
    });
    return;
  }
  if (type === "toy:ball") {
    ev.cancel = true;
    system.run(() => { try { balls.delete(t.id); t.remove(); } catch { return; } give(pl, "toy:bouncy_ball"); sound(pl, "random.pop", 1.4); });
    return;
  }
  if (type === "toy:rc_car") {
    ev.cancel = true;
    system.run(() => {
      if (!pl.isSneaking) return;
      try { t.remove(); } catch {}
      for (const [k, c] of cars) { try { if (c.id === t.id) cars.delete(k); } catch {} }
      sound(pl, "random.pop", 1.2);
    });
  }
});

// ---------------------------------------------------------------- trampolines
const lastBounce = new Map();
system.runInterval(() => {
  for (const pl of players()) {
    const l = pl.location;
    let below;
    try { below = pl.dimension.getBlock({ x: Math.floor(l.x), y: Math.floor(l.y - 0.2), z: Math.floor(l.z) })?.typeId; } catch {}
    if (below !== "toy:trampoline") continue;
    const now = system.currentTick;
    if ((lastBounce.get(pl.id) ?? -99) > now - 6) continue;
    let vy = 0;
    try { vy = pl.getVelocity().y; } catch {}
    if (vy > 0.2) continue;
    lastBounce.set(pl.id, now);
    try { pl.applyKnockback(0, 0, 0, pl.isSneaking ? 0.5 : 1.15); } catch {}
    sound(pl, "mob.slime.jump", 1.2);
  }
}, 2);

// ---------------------------------------------------------------- the Toy Box
function toyBox(pl) {
  const form = new ActionFormData().title("Toy Box").body("Pick a toy!");
  for (const [id, name] of TOY_LIST) form.button(name, `textures/items/${id.replace("toy:", "toy_")}`);
  form.show(pl).then((r) => {
    if (r.canceled || r.selection === undefined) return;
    const [id] = TOY_LIST[r.selection];
    give(pl, id);
    sound(pl, "random.pop", 1.5);
  }).catch(() => {});
}

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) return;
  system.runTimeout(() => {
    try {
      if (player.getDynamicProperty("toy:gotBox")) return;
      if (give(player, "toy:toy_box")) {
        player.setDynamicProperty("toy:gotBox", true);
        player.sendMessage("§dYou got a Toy Box! Tap it to pick a toy.");
      }
    } catch {}
  }, 40);
});

export const _test = { useToy, fx, balls, cars, TOY_LIST };
