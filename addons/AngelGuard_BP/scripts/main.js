// Angel Guard: the Angel Sword, the Angel Bow, and the Gloom who try to invade Heaven.
//
//  - Every player gets the Angel Sword and Angel Bow the first time they join, and is dressed as an angel: a Halo,
//    an Angel Robe, Golden Sandals and Angel Wings (an elytra that looks like white bird wings; it never wears out).
//  - Angel Wings really fly: jump, then jump again in the air to open them, and they carry you wherever you look.
//    Look up to climb, level to cruise, down to dive. Land by flying down onto the ground.
//  - Angel Sword: a strong sword. Hold "use" for a ring of holy light that hurts and pushes back nearby Gloom.
//  - Angel Bow: tap "use" to shoot a bolt of golden light (no arrows needed). Light only hurts the Gloom.
//  - Invasions: every few minutes, while someone is up in Heaven, a dark portal opens nearby and a wave of
//    Gloom Imps and Gloom Bats climbs through. Every fourth wave the Gloom King comes too. Ring the bell in the
//    Watchtower to call a wave right away. Beat the whole wave and Heaven sparkles.
//  - Heaven world helpers (they use scripts/heaven_data.js, written by tools/make_heaven_world.py):
//      falling off Heaven: soft feathers catch you and put you back (at your last parkour checkpoint, or where
//      you last stood), unless you're gliding with wings;
//      the light beams: stand on a beam pad for a moment to ride the light up to Heaven or down to Earth;
//      parkour courses: gold checkpoint plates remember where you got to; a chest waits at the end;
//      Flight School: glide through the golden rings; land on the landing cloud to hear how many you got.
//
// Dad's switches (needs cheats): /scriptevent heaven:invasions off | on | now
import { world, system, ItemStack, MolangVariableMap } from "@minecraft/server";
import { HEAVEN } from "./heaven_data.js";

const SWORD = "heaven:angel_sword";
const BOW = "heaven:angel_bow";
const BOLT = "heaven:light_bolt";
const IMP = "heaven:gloom_imp", BAT = "heaven:gloom_bat", KING = "heaven:gloom_king";
const GLOOM = new Set([IMP, BAT, KING]);

const FIRST_WAVE = 20 * 75;          // the first wave comes about a minute after arriving
const WAVE_GAP = 20 * 150;           // then one every two and a half minutes after the last one is beaten
const MAX_GLOOM = 14;
const BOW_COOLDOWN = 8;
const SWORD_COOLDOWN = 50;
const BEAM_TICKS = 30;               // stand on a beam pad this long to ride it

const GOLD = { red: 1.0, green: 0.84, blue: 0.3 };
const WHITE = { red: 1.0, green: 1.0, blue: 0.94 };
const DARK = { red: 0.33, green: 0.18, blue: 0.5 };
const SKY = { red: 0.6, green: 0.85, blue: 1.0 };

const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
const scale = (v, s) => ({ x: v.x * s, y: v.y * s, z: v.z * s });
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const at = (p) => ({ x: p[0] + 0.5, y: p[1], z: p[2] + 0.5 });
const norm = (v) => scale(v, 1 / (Math.hypot(v.x, v.y, v.z) || 1));

// ---------------------------------------------------------------- little helpers
function glimmer(dim, loc, color) {
  try {
    const vars = new MolangVariableMap();
    vars.setColorRGB("variable.color", color);
    dim.spawnParticle("heaven:glimmer", loc, vars);
  } catch {}
}

function burst(dim, loc, color, n = 14, r = 0.8) {
  for (let i = 0; i < n; i++) {
    const a = Math.random() * Math.PI * 2, u = Math.random() * 2 - 1, s = Math.sqrt(1 - u * u);
    glimmer(dim, add(loc, { x: Math.cos(a) * s * r, y: u * r + 0.4, z: Math.sin(a) * s * r }), color);
  }
}

function sound(dim, id, loc, pitch = 1, volume = 1) {
  try {
    dim.playSound(id, loc, { pitch, volume });
  } catch {
    try { world.playSound(id, loc, { pitch, volume }); } catch {}
  }
}

function note(player, text) {
  try { player.onScreenDisplay.setActionBar(text); } catch {}
}

function players() {
  try { return world.getPlayers(); } catch { return []; }
}

function inHeaven(p) {
  const l = p.location, b = HEAVEN.box;
  return l.y >= HEAVEN.floorY - 24 && l.x >= b[0] && l.x <= b[2] && l.z >= b[1] && l.z <= b[3];
}

function holding(p) {
  try {
    const inv = p.getComponent("minecraft:inventory").container;
    return inv.getItem(p.selectedSlotIndex)?.typeId;
  } catch { return undefined; }
}

// ---------------------------------------------------------------- the angel kit
function giveKit(player) {
  try {
    if (player.getDynamicProperty("heaven:got_kit")) return;
    const inv = player.getComponent("minecraft:inventory").container;
    for (const [slot, id] of [[0, SWORD], [1, BOW]]) {
      const item = new ItemStack(id, 1);
      if (!inv.getItem(slot)) inv.setItem(slot, item);
      else {
        const left = inv.addItem(item);
        if (left) player.dimension.spawnItem(left, player.location);
      }
    }
    player.setDynamicProperty("heaven:got_kit", true);
    player.sendMessage("§eYou have an Angel Sword and an Angel Bow!§f Hold use with the sword for holy light. Tap use with the bow to shoot light.");
    sound(player.dimension, "random.levelup", player.location, 1.3);
    burst(player.dimension, player.location, GOLD, 18, 1);
  } catch {}
}

const OUTFIT = [["Head", "heaven:halo"], ["Legs", "heaven:angel_robe"], ["Feet", "heaven:angel_sandals"], ["Chest", "minecraft:elytra"]];

function dressUp(player) {
  try {
    if (player.getDynamicProperty("heaven:dressed")) return;
    const eq = player.getComponent("minecraft:equippable");
    const inv = player.getComponent("minecraft:inventory").container;
    for (const [slot, id] of OUTFIT) {
      const item = new ItemStack(id, 1);
      if (id === "minecraft:elytra") item.nameTag = "Angel Wings";
      let worn = false;
      try {
        if (!eq.getEquipment(slot)) { eq.setEquipment(slot, item); worn = true; }
      } catch {}
      if (!worn) {
        const left = inv.addItem(item);
        if (left) player.dimension.spawnItem(left, player.location);
      }
    }
    player.setDynamicProperty("heaven:dressed", true);
    for (let k = 0; k < 3; k++) system.runTimeout(() => burst(player.dimension, add(player.location, { x: 0, y: 1, z: 0 }), k % 2 ? WHITE : GOLD, 16, 1.2), k * 5);
  } catch {}
}

// Angel Wings never wear out
function mendWings(player) {
  try {
    const eq = player.getComponent("minecraft:equippable");
    const w = eq.getEquipment("Chest");
    if (w?.typeId !== "minecraft:elytra") return;
    const dur = w.getComponent("minecraft:durability");
    if (dur && dur.damage > 0) { dur.damage = 0; eq.setEquipment("Chest", w); }
  } catch {}
}

// ---------------------------------------------------------------- real flying
const FLY_SPEED = 0.75;          // blocks per tick when cruising (about 15 a second)
const FLY_CLIMB = 0.55;          // fastest climb, blocks per tick
const flySpeed = new Map();

function wearingWings(p) {
  try { return p.getComponent("minecraft:equippable").getEquipment("Chest")?.typeId === "minecraft:elytra"; } catch { return false; }
}

function flyTick(p) {
  let gliding = false;
  try { gliding = !!p.isGliding; } catch {}
  if (!gliding || !wearingWings(p)) { flySpeed.delete(p.id); return; }
  const d = norm(p.getViewDirection());
  // ease up to full speed over about a second, so taking off feels gentle
  const sp = Math.min(FLY_SPEED, (flySpeed.get(p.id) ?? 0.35) + 0.03);
  flySpeed.set(p.id, sp);
  const flatLen = Math.hypot(d.x, d.z);
  let up = d.y * sp + 0.04;                      // a little lift so level flight stays level
  up = Math.max(-1.2, Math.min(FLY_CLIMB, up));
  const h = sp * Math.max(flatLen, 0.15);
  const dx = flatLen > 0.01 ? d.x / flatLen : 0, dz = flatLen > 0.01 ? d.z / flatLen : 1;
  try {
    p.applyKnockback(dx, dz, h, up);
  } catch {
    try { p.applyKnockback({ x: dx * h, z: dz * h }, up); } catch {}
  }
  if (system.currentTick % 6 === 0) glimmer(p.dimension, add(p.location, { x: -d.x, y: 0.6, z: -d.z }), WHITE);
}

system.runInterval(() => {
  for (const p of players()) flyTick(p);
}, 1);

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (initialSpawn) system.runTimeout(() => { dressUp(player); giveKit(player); }, 40);
});

// ---------------------------------------------------------------- weapons
const nextUse = new Map();
const bolts = new Set();

world.afterEvents.itemUse.subscribe(({ source: player, itemStack }) => {
  const id = itemStack?.typeId;
  if (player?.typeId !== "minecraft:player" || (id !== SWORD && id !== BOW)) return;
  const key = player.id + id, now = system.currentTick;
  if ((nextUse.get(key) ?? 0) > now) return;
  nextUse.set(key, now + (id === BOW ? BOW_COOLDOWN : SWORD_COOLDOWN));
  if (id === BOW) shootLight(player);
  else holyLight(player);
});

function shootLight(player) {
  const dim = player.dimension;
  const dir = norm(player.getViewDirection());
  const start = add(player.getHeadLocation(), scale(dir, 1.2));
  let bolt;
  try { bolt = dim.spawnEntity(BOLT, start); } catch { return; }
  const vel = scale(dir, 3.2);
  try {
    const proj = bolt.getComponent("minecraft:projectile");
    try { proj.owner = player; } catch {}
    proj.shoot(vel);
  } catch {
    try { bolt.applyImpulse(vel); } catch {}
  }
  bolts.add(bolt);
  sound(dim, "random.bow", player.location, 1.6, 0.8);
  glimmer(dim, start, GOLD);
}

function holyLight(player) {
  const dim = player.dimension, c = player.location;
  sound(dim, "beacon.activate", c, 1.4);
  for (let k = 1; k <= 4; k++) {
    system.runTimeout(() => {
      const r = k * 1.6, n = 8 + k * 6;
      for (let i = 0; i < n; i++) {
        const a = (i / n) * Math.PI * 2;
        glimmer(dim, { x: c.x + Math.cos(a) * r, y: c.y + 0.4, z: c.z + Math.sin(a) * r }, k % 2 ? GOLD : WHITE);
      }
    }, k * 2);
  }
  let near = [];
  try { near = dim.getEntities({ location: c, maxDistance: 7, families: ["gloom"] }); } catch {}
  for (const e of near) {
    try { e.applyDamage(6, { cause: "magic", damagingEntity: player }); } catch {}
    push(e, c, 1.4, 0.45);
    burst(dim, e.location, GOLD, 8, 0.6);
  }
}

function push(e, from, h, v) {
  const dx = e.location.x - from.x, dz = e.location.z - from.z, len = Math.hypot(dx, dz) || 1;
  try {
    e.applyKnockback(dx / len, dz / len, h, v);
  } catch {
    try { e.applyKnockback({ x: (dx / len) * h, z: (dz / len) * h }, v); } catch {}
  }
}

world.afterEvents.projectileHitEntity?.subscribe((ev) => {
  if (ev.projectile?.typeId !== BOLT) return;
  let hit;
  try { hit = ev.getEntityHit()?.entity; } catch {}
  const loc = ev.location ?? hit?.location;
  if (loc) burst(ev.dimension, loc, GOLD, 10, 0.5);
  if (!hit || !GLOOM.has(hit.typeId)) return;
  try { hit.applyDamage(7, { cause: "projectile", damagingEntity: ev.source }); } catch {}
  sound(ev.dimension, "random.orb", loc, 1.6, 0.8);
});

world.afterEvents.projectileHitBlock?.subscribe((ev) => {
  if (ev.projectile?.typeId === BOLT && ev.location) burst(ev.dimension, ev.location, GOLD, 6, 0.3);
});

world.afterEvents.entityHitEntity?.subscribe(({ damagingEntity, hitEntity }) => {
  if (damagingEntity?.typeId !== "minecraft:player" || !GLOOM.has(hitEntity?.typeId)) return;
  if (holding(damagingEntity) === SWORD) burst(hitEntity.dimension, hitEntity.location, GOLD, 8, 0.5);
});

// ---------------------------------------------------------------- invasions
let invasionsOn = true;
try { invasionsOn = world.getDynamicProperty("heaven:invasions") !== false; } catch {}
let nextWave = FIRST_WAVE;
let waveNo = 0;
let waveActive = false;
const waveMobs = new Set();
let nobodyFor = 0;

function gloomAlive(dim) {
  try { return dim.getEntities({ families: ["gloom"] }).length; } catch { return 0; }
}

function startWave(anchor) {
  const dim = anchor.dimension, me = anchor.location;
  let spots = HEAVEN.invaderSpots.filter((s) => { const d = flat(at(s), me); return d >= 12 && d <= 26; });
  if (!spots.length) spots = HEAVEN.invaderSpots.filter((s) => flat(at(s), me) <= 40);
  if (!spots.length) return false;
  const spot = at(spots[Math.floor(Math.random() * spots.length)]);
  waveNo++;
  waveActive = true;
  const king = waveNo % 4 === 0;
  const imps = 2 + Math.min(3, waveNo) + (king ? 1 : 0);
  const bats = waveNo >= 2 ? 1 + (waveNo % 2) : 0;
  for (const p of players()) {
    if (!inHeaven(p)) continue;
    note(p, king ? "§5The Gloom King is coming!" : "§5The Gloom are coming!");
    sound(p.dimension, "raid.horn", p.location, 1.2, 0.6);
  }
  // A dark portal swirls open for two seconds...
  for (let t = 0; t < 40; t += 4) {
    system.runTimeout(() => {
      for (let i = 0; i < 10; i++) {
        const a = (i / 10) * Math.PI * 2 + t * 0.3, r = 1.2 + (t / 40);
        glimmer(dim, { x: spot.x + Math.cos(a) * r, y: spot.y + 0.3 + (i % 3) * 0.7, z: spot.z + Math.sin(a) * r }, DARK);
      }
    }, t);
  }
  // ...and the Gloom climb out, one after another.
  const order = [];
  if (king) order.push(KING);
  for (let i = 0; i < imps; i++) order.push(IMP);
  for (let i = 0; i < bats; i++) order.push(BAT);
  order.forEach((type, i) => {
    system.runTimeout(() => {
      if (gloomAlive(dim) >= MAX_GLOOM) return;
      const loc = { x: spot.x + (Math.random() - 0.5), y: spot.y + (type === BAT ? 3 : 0), z: spot.z + (Math.random() - 0.5) };
      try {
        const e = dim.spawnEntity(type, loc);
        waveMobs.add(e);
        burst(dim, loc, DARK, 10, 0.7);
        sound(dim, type === KING ? "mob.ravager.roar" : "mob.vex.ambient", loc, type === KING ? 0.8 : 1.2);
      } catch {}
    }, 40 + i * 12);
  });
  return true;
}

function endWave() {
  waveActive = false;
  nextWave = system.currentTick + WAVE_GAP;
  for (const p of players()) {
    if (!inHeaven(p)) continue;
    note(p, "§eHeaven is safe!");
    sound(p.dimension, "random.levelup", p.location, 1.0);
    for (let k = 0; k < 3; k++) system.runTimeout(() => burst(p.dimension, add(p.location, { x: 0, y: 1.6, z: 0 }), k % 2 ? WHITE : GOLD, 16, 1.4), k * 6);
  }
}

world.afterEvents.entityDie?.subscribe(({ deadEntity }) => {
  let type, loc, dim;
  try { type = deadEntity.typeId; loc = deadEntity.location; dim = deadEntity.dimension; } catch { return; }
  if (!GLOOM.has(type)) return;
  burst(dim, loc, DARK, type === KING ? 30 : 12, type === KING ? 2 : 0.7);
  system.runTimeout(() => burst(dim, loc, GOLD, type === KING ? 24 : 6, type === KING ? 1.8 : 0.5), 4);
  if (type === KING) sound(dim, "random.totem", loc, 1.0);
});

function callWave() {
  if (waveActive) return;
  nextWave = system.currentTick;
}

world.afterEvents.playerInteractWithBlock?.subscribe(({ player, block }) => {
  const b = HEAVEN.bell;
  if (!b || !block || block.typeId !== "minecraft:bell") return;
  const l = block.location;
  if (Math.abs(l.x - b[0]) + Math.abs(l.y - b[1]) + Math.abs(l.z - b[2]) <= 2) callWave();
});

system.afterEvents?.scriptEventReceive?.subscribe(({ id, message }) => {
  if (id !== "heaven:invasions") return;
  const m = (message || "").trim();
  if (m === "off") {
    invasionsOn = false;
    for (const e of waveMobs) { try { e.remove(); } catch {} }
    waveMobs.clear(); waveActive = false;
  } else if (m === "on") invasionsOn = true;
  else if (m === "now") { invasionsOn = true; callWave(); }
  try { world.setDynamicProperty("heaven:invasions", invasionsOn); } catch {}
});

function invasionTick() {
  for (const e of [...waveMobs]) {
    let ok = false;
    try { ok = e.isValid() && e.location.y > HEAVEN.catchY - 10; } catch {}
    if (!ok) {
      try { if (e.isValid()) e.remove(); } catch {}
      waveMobs.delete(e);
    }
  }
  const up = players().filter(inHeaven);
  if (waveActive && waveMobs.size === 0 && system.currentTick > nextWave + 200) endWave();
  if (!up.length) {
    nobodyFor += 20;
    if (nobodyFor > 20 * 60 && waveMobs.size) {        // everyone left Heaven: the Gloom fade away
      for (const e of waveMobs) { try { e.remove(); } catch {} }
      waveMobs.clear(); waveActive = false;
      nextWave = system.currentTick + FIRST_WAVE;
    }
    return;
  }
  nobodyFor = 0;
  if (invasionsOn && !waveActive && system.currentTick >= nextWave) {
    if (!startWave(up[Math.floor(Math.random() * up.length)])) nextWave = system.currentTick + 200;
  }
}

// ---------------------------------------------------------------- falling, beams and parkour
const lastSafe = new Map();     // player id -> {x, y, z} where they last stood in Heaven
const course = new Map();       // player id -> { c: course index, cp: {x, y, z} }
const beamTime = new Map();
const beamCooldown = new Map();

function near(p, pos, r = 1.2) {
  const l = p.location;
  return Math.abs(l.x - (pos[0] + 0.5)) <= r && Math.abs(l.z - (pos[2] + 0.5)) <= r && Math.abs(l.y - pos[1]) <= 1.6;
}

function catchFall(p) {
  const st = course.get(p.id);
  const to = st ? st.cp : lastSafe.get(p.id) ?? at(HEAVEN.spawn);
  try { p.teleport(to, { dimension: p.dimension }); } catch { try { p.teleport(to); } catch { return; } }
  try { p.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false }); } catch {}
  for (let k = 0; k < 3; k++) system.runTimeout(() => burst(p.dimension, add(to, { x: 0, y: 0.8, z: 0 }), WHITE, 10, 0.9), k * 3);
  sound(p.dimension, "random.orb", to, 0.8, 0.7);
}

function rideBeam(p, beam) {
  const to = at(beam.to);
  const dim = p.dimension;
  for (let k = 0; k < 6; k++) {
    system.runTimeout(() => {
      for (let i = 0; i < 6; i++) glimmer(dim, add(p.location, { x: Math.random() - 0.5, y: Math.random() * 2.5, z: Math.random() - 0.5 }), GOLD);
    }, k * 2);
  }
  sound(dim, "beacon.power", p.location, 1.4);
  system.runTimeout(() => {
    try { p.teleport(to, { dimension: dim }); } catch { try { p.teleport(to); } catch {} }
    try { p.addEffect("slow_falling", 60, { amplifier: 0, showParticles: false }); } catch {}
    burst(dim, add(to, { x: 0, y: 1, z: 0 }), GOLD, 20, 1.2);
    sound(dim, "beacon.activate", to, 1.2);
    lastSafe.set(p.id, to);
    beamCooldown.set(p.id, system.currentTick + 60);
  }, 12);
}

function playerTick(p) {
  let l, vel, onGround = false, gliding = false;
  try {
    l = p.location; vel = p.getVelocity(); onGround = !!p.isOnGround; gliding = !!p.isGliding;
  } catch { return; }
  // Where they last stood safely in Heaven
  if (onGround && l.y >= HEAVEN.floorY - 24 && inHeaven(p)) lastSafe.set(p.id, { x: l.x, y: l.y, z: l.z });
  if (onGround && l.y < HEAVEN.catchY) { lastSafe.delete(p.id); course.delete(p.id); }
  // Falling off Heaven
  if (!gliding && vel.y < -0.4 && l.y < HEAVEN.catchY && l.y > HEAVEN.earthY + 12 && lastSafe.has(p.id)) {
    catchFall(p);
    return;
  }
  // Light beams
  if ((beamCooldown.get(p.id) ?? 0) <= system.currentTick) {
    let on = null;
    for (const beam of HEAVEN.beams) if (near(p, beam.pad, 0.9)) on = beam;
    if (on) {
      const t = (beamTime.get(p.id) ?? 0) + 4;
      beamTime.set(p.id, t);
      for (let i = 0; i < 3; i++) glimmer(p.dimension, add(at(on.pad), { x: Math.random() - 0.5, y: Math.random() * (t / 10), z: Math.random() - 0.5 }), GOLD);
      if (t >= BEAM_TICKS) { beamTime.delete(p.id); rideBeam(p, on); }
    } else beamTime.delete(p.id);
  }
  // Flight School rings
  flightTick(p, l, onGround);
  // Parkour courses
  HEAVEN.courses.forEach((c, i) => {
    const st = course.get(p.id);
    if (near(p, c.start)) {
      if (!st || st.c !== i) sound(p.dimension, "note.chime", p.location, 1.0);
      if (!st || st.c !== i || st.n === undefined) course.set(p.id, { c: i, cp: at(c.start), n: -1 });
    }
    const cur = course.get(p.id);
    if (!cur || cur.c !== i) return;
    c.checkpoints.forEach((cp, k) => {
      if (k > cur.n && near(p, cp)) {
        cur.n = k; cur.cp = at(cp);
        sound(p.dimension, "note.chime", p.location, 1.0 + k * 0.12);
        burst(p.dimension, add(at(cp), { x: 0, y: 0.5, z: 0 }), GOLD, 10, 0.6);
      }
    });
    if (near(p, c.finish)) {
      course.delete(p.id);
      note(p, "§6You did it!");
      sound(p.dimension, "random.levelup", p.location, 1.2);
      for (let k = 0; k < 4; k++) system.runTimeout(() => burst(p.dimension, add(p.location, { x: 0, y: 1.5, z: 0 }), k % 2 ? WHITE : GOLD, 18, 1.6), k * 5);
    } else if (onGround && Math.min(...[c.start, ...c.checkpoints, c.finish].map((q) => flat(at(q), l))) > 40) {
      course.delete(p.id);
    }
  });
}

// ---------------------------------------------------------------- Flight School
const flying = new Map();       // player id -> { f: flight index, passed: Set, prev: {x, y, z} }

function segDist(c, a, b) {      // distance from point c to the segment a-b
  const ab = { x: b.x - a.x, y: b.y - a.y, z: b.z - a.z };
  const len2 = ab.x * ab.x + ab.y * ab.y + ab.z * ab.z;
  let t = len2 ? ((c.x - a.x) * ab.x + (c.y - a.y) * ab.y + (c.z - a.z) * ab.z) / len2 : 0;
  t = Math.max(0, Math.min(1, t));
  return dist(c, { x: a.x + ab.x * t, y: a.y + ab.y * t, z: a.z + ab.z * t });
}

function flightTick(p, l, onGround) {
  const flights = HEAVEN.flights ?? [];
  flights.forEach((f, i) => {
    if (near(p, f.deck, 3)) {
      const st = flying.get(p.id);
      if (!st || st.f !== i || st.passed.size) {
        if (!st || st.f !== i) sound(p.dimension, "note.chime", l, 1.2);
        flying.set(p.id, { f: i, passed: new Set(), prev: { ...l } });
      }
    }
  });
  const st = flying.get(p.id);
  if (!st) return;
  const f = flights[st.f];
  const mid = add(l, { x: 0, y: 0.9, z: 0 });
  f.rings.forEach((r, k) => {
    if (st.passed.has(k)) return;
    const c = { x: r[0] + 0.5, y: r[1] + 0.5, z: r[2] + 0.5 };
    if (segDist(c, st.prev, mid) <= f.radius) {
      st.passed.add(k);
      sound(p.dimension, "note.chime", l, 0.8 + st.passed.size * 0.08);
      sound(p.dimension, "random.orb", l, 1.4, 0.6);
      burst(p.dimension, c, k % 2 ? WHITE : GOLD, 18, 2.5);
    }
  });
  st.prev = mid;
  if (onGround && st.passed.size && flat(l, at(f.landing)) <= f.landingRadius && Math.abs(l.y - f.landing[1]) < 4) {
    flying.delete(p.id);
    note(p, `§6${st.passed.size} of ${f.rings.length} rings!`);
    sound(p.dimension, st.passed.size === f.rings.length ? "random.levelup" : "random.orb", l, 1.1);
    const n = st.passed.size === f.rings.length ? 5 : 2;
    for (let k = 0; k < n; k++) system.runTimeout(() => burst(p.dimension, add(p.location, { x: 0, y: 1.5, z: 0 }), k % 2 ? WHITE : GOLD, 18, 1.6), k * 5);
  } else if (onGround && !near(p, f.deck, 3) && st.passed.size === 0 && flat(l, at(f.deck)) > 12) {
    flying.delete(p.id);
  }
}

// ---------------------------------------------------------------- the main loop
system.runInterval(() => {
  for (const p of players()) playerTick(p);
  for (const b of [...bolts]) {
    let ok = false;
    try { ok = b.isValid(); if (ok) glimmer(b.dimension, b.location, Math.random() < 0.5 ? GOLD : WHITE); } catch {}
    if (!ok) bolts.delete(b);
  }
}, 2);

system.runInterval(() => {
  try { invasionTick(); } catch {}
}, 20);

system.runInterval(() => {
  for (const p of players()) mendWings(p);
}, 100);

// For tests
export const _test = { flyTick, dressUp, flying, startWave, endWave, waveMobs, catchFall, lastSafe, course, giveKit, get waveNo() { return waveNo; },
  get waveActive() { return waveActive; }, get nextWave() { return nextWave; }, set nextWave(v) { nextWave = v; } };
