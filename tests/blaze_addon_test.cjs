// Runs the Blaze World script against a fake Minecraft and checks: fire resistance in Lava Land only; every puzzle
// (hidden button, colour code with wrong presses, find-all-buttons, levers, lever pattern, the mansion vault) opens
// its gate, lights its lamps and stays solved; the troll trap drops the floor and puts it back; every lucky block
// surprise works; the lucky field refills each morning; Blaze and Ruby appear at home, answer taps (follow, stay,
// a secret trail, one lucky block a day) and visit you out in the lands. No big titles anywhere.
// Usage: node tests/blaze_addon_test.cjs
const fs = require("fs");
const path = require("path");
const { load, check, done } = require("./fake_mc.cjs");
const root = path.join(__dirname, "..", "addons", "BlazeWorld_BP", "scripts");
const dataSrc = fs.readFileSync(path.join(root, "world_data.js"), "utf8");
const { api, exports: T } = load(path.join(root, "main.js"), dataSrc);
const WORLD = JSON.parse(dataSrc.slice(dataSrc.indexOf("{"), dataSrc.lastIndexOf("}") + 1));
api.setGround(WORLD.ground);
const v3 = (p) => ({ x: p[0], y: p[1], z: p[2] });
const P = Object.fromEntries(WORLD.puzzles.map((p) => [p.id, p]));

// put the puzzle blocks into the fake world
for (const p of WORLD.puzzles) {
  const [x0, y0, z0, x1, y1, z1] = p.gate;
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) api.blocks.set(api.K(x, y, z), "blaze:fire_gate");
  for (const l of p.lamps ?? []) api.blocks.set(api.K(...l), p.lampOff);
  for (const l of p.levers ?? []) { api.blocks.set(api.K(...l.pos), "minecraft:lever"); api.states.set(api.K(...l.pos), { open_bit: false }); }
}
const gateShut = (p) => api.typeAt(p.gate[0], p.gate[1], p.gate[2]) === "blaze:fire_gate";
const lampsLit = (p) => (p.lamps ?? []).filter((l) => api.typeAt(...l) === "minecraft:glowstone").length;
const press = (pos) => api.fire("buttonPush", { block: api.block(...pos) });
const flip = (pos, on) => { api.states.set(api.K(...pos), { open_bit: on }); api.fire("leverAction", { block: api.block(...pos), isPowered: on }); };

const town = v3(WORLD.spawn);
const pl = api.makePlayer("Havana", town.x, town.y, town.z);

console.log("Lava Land");
api.run(41);
check(!pl.effects.some((e) => e.id === "fire_resistance"), "no fire resistance in town");
pl.location = { x: WORLD.lands.lava.center[0], y: WORLD.ground + 1, z: WORLD.lands.lava.center[1] + 20 };
api.run(41);
check(pl.effects.some((e) => e.id === "fire_resistance"), "fire resistance in Lava Land");
pl.location = { ...town };

console.log("Escape room");
const e1 = P.escape_1, e2 = P.escape_2, e3 = P.escape_3;
check(gateShut(e1) && gateShut(e2) && gateShut(e3), "all three gates start shut");
press(e1.buttons[0].pos);
check(!gateShut(e1) && T.isSolved(e1), "room 1: the hidden button opens the gate");
check(api.sounds.some((s) => s.id === "random.levelup"), "room 1: a happy sound");
const byColor = (p, c) => p.buttons.find((b) => b.color === c).pos;
press(byColor(e2, e2.code[0]));
check(lampsLit(e2) === 1, "room 2: right first colour lights a lamp");
const wrong = e2.buttons.find((b) => !e2.code.includes(b.color)).color;
press(byColor(e2, wrong));
check(lampsLit(e2) === 0 && gateShut(e2), "room 2: a wrong colour turns the lamps off and the gate stays shut");
check(api.sounds.some((s) => s.id === "note.bass"), "room 2: a 'bonk' for a wrong colour");
for (const c of e2.code) press(byColor(e2, c));
check(!gateShut(e2) && lampsLit(e2) === 3, "room 2: the colours in order open the gate");
for (let i = 0; i < e3.levers.length; i++) if (!e3.levers[i].want) flip(e3.levers[i].pos, true);
check(gateShut(e3), "room 3: wrong levers keep the gate shut");
for (let i = 0; i < e3.levers.length; i++) flip(e3.levers[i].pos, e3.levers[i].want);
check(!gateShut(e3), "room 3: matching the lamps opens the gate");

console.log("Pyramid");
const py = P.pyramid;
press(py.buttons[0].pos); press(py.buttons[0].pos);
check(lampsLit(py) === 1 && gateShut(py), "one button found: one lamp, gate still shut (pressing again doesn't count twice)");
for (const b of py.buttons) press(b.pos);
check(!gateShut(py) && lampsLit(py) === 4, "all four buttons: the tomb opens, four lamps lit");

console.log("Jungle temple");
const tm = P.temple;
flip(tm.levers[0].pos, true); flip(tm.levers[1].pos, true);
check(lampsLit(tm) === 2 && gateShut(tm), "two levers: two lamps, still shut");
flip(tm.levers[1].pos, false);
check(lampsLit(tm) === 1, "a lever flipped back turns its lamp off");
for (const l of tm.levers) flip(l.pos, true);
check(!gateShut(tm), "all three levers open the treasure room");

console.log("Mansion vault");
const mv = P.mansion_vault;
for (const c of mv.code) press(byColor(mv, c));
check(!gateShut(mv), "the colour code from the painting opens the vault");

console.log("Puzzles stay solved");
api.blocks.set(api.K(...e1.gate.slice(0, 3)), "blaze:fire_gate");
pl.location = v3([e1.gate[0], e1.gate[1], e1.gate[2] + 4]);
api.run(61);
check(!gateShut(e1), "a gate that came back closed is opened again when you come near");
T.unsolve(e1);
check(gateShut(e1) && !T.isSolved(e1), "reset closes the gate again (for testing)");
pl.location = { ...town };

console.log("Troll trap");
const trap = WORLD.traps[0];
api.blocks.set(api.K(...trap.plate), "minecraft:light_weighted_pressure_plate");
const [fx0, fy, fz0, fx1, , fz1] = trap.floor;
for (let x = fx0; x <= fx1; x++) for (let z = fz0; z <= fz1; z++) api.blocks.set(api.K(x, fy, z), "minecraft:smooth_stone");
api.fire("plate", { block: api.block(...trap.plate) });
api.run(8);
check(api.typeAt(fx0 + 1, fy, fz0 + 1) === "minecraft:air" && api.typeAt(...trap.plate) === "minecraft:air", "stepping on the plate drops the floor");
api.fire("plate", { block: api.block(...trap.plate) });
api.run(120);
check(api.typeAt(fx0 + 1, fy, fz0 + 1) === "minecraft:smooth_stone" && api.typeAt(...trap.plate) === "minecraft:light_weighted_pressure_plate",
  "the floor and the plate come back");

console.log("Lucky blocks");
for (const [, name] of T.LUCK) {
  const before = { items: api.items.length, ents: api.entities.length, effects: pl.effects.length, blocks: api.blocks.size };
  const loc = { x: Math.floor(pl.location.x) + 3, y: WORLD.ground + 1, z: Math.floor(pl.location.z) };
  let got;
  try { got = T.openLucky(pl, loc, name); } catch (e) { got = "threw " + e; }
  api.run(40);
  const changed = api.items.length > before.items || api.entities.length > before.ents || pl.effects.length > before.effects || api.blocks.size > before.blocks;
  check(got === name && changed, `lucky block: ${name}`);
}
api.fire("break", { brokenBlockPermutation: { type: { id: "blaze:lucky_block" } }, block: api.block(pl.location.x + 2, WORLD.ground + 1, pl.location.z), player: pl });
const n0 = api.particles.length;
api.run(2);
check(api.particles.length > n0, "breaking a lucky block gives a surprise");
const spots = WORLD.luckySpots;
pl.location = v3(spots[Math.floor(spots.length / 2)]);
api.setDay(2);
api.run(201);
check(spots.every((s) => api.typeAt(...s) === "blaze:lucky_block"), "the lucky field fills up in the morning");
for (const s of spots.slice(0, 5)) api.blocks.set(api.K(...s), "minecraft:air");
api.run(201);
check(api.typeAt(...spots[0]) === "minecraft:air", "...but only once a day");
api.setDay(3);
api.run(201);
check(api.typeAt(...spots[0]) === "blaze:lucky_block", "...and again the next morning");

console.log("Blaze and Ruby");
for (const e of [...api.entities]) e.remove();
const bhome = v3(WORLD.places["blaze_house.blaze_home"]);
const rhome = v3(WORLD.places["ruby_house.ruby_home"]);
pl.location = { x: (bhome.x + rhome.x) / 2, y: bhome.y, z: bhome.z + 4 };        // between their houses
api.run(101);
const blaze = api.entities.find((e) => e.typeId === "blaze:blaze");
const ruby = api.entities.find((e) => e.typeId === "blaze:ruby");
check(blaze && blaze.nameTag === "Blaze" && Math.hypot(blaze.location.x - bhome.x, blaze.location.z - bhome.z) < 1, "Blaze is at home when you come by");
check(!!ruby && ruby.nameTag === "Ruby", "Ruby too, at her house next door");
api.run(300);
check(api.entities.filter((e) => e.typeId === "blaze:blaze").length === 1, "only one Blaze");
const tap = (npc, answer) => { api.formAnswers.push(answer); const ev = { player: pl, target: npc, cancel: false }; api.fire("interact", ev); api.run(2); return ev; };
const ev = tap(blaze, 0);
const form = api.forms[api.forms.length - 1];
check(ev.cancel && form.t === "Blaze" && form.buttons.length === 4, "tapping Blaze opens his menu");
check(blaze.tamedBy === "Havana" && blaze.events.includes("blaze:follow"), "Follow me!");
tap(blaze, 1);
check(blaze.events[blaze.events.length - 1] === "blaze:stay" || blaze.events.includes("blaze:stay"), "Stay here");
const parts = api.particles.length;
tap(ruby, 2);
api.run(20);
check(api.particles.slice(parts).filter((p) => p.id === "minecraft:villager_happy").length > 10 && pl.bars.some((b) => b.includes("sparkles")),
  "Show me a secret: a sparkle trail");
const count = () => pl.slots.filter((s) => s?.typeId === "blaze:lucky_block").length;
tap(ruby, 3);
check(count() === 1, "Lucky block, please: one lucky block");
tap(blaze, 3);
check(count() === 1 && pl.bars.some((b) => b.includes("tomorrow")), "...only one a day");
api.setDay(4);
tap(blaze, 3);
check(count() === 2, "...and another tomorrow");

console.log("Visits");
for (const e of [...api.entities]) e.remove();
pl.location = { x: WORLD.lands.desert.center[0], y: WORLD.ground + 1, z: WORLD.lands.desert.center[1] + 40 };
const t0 = api.tick;
let visited;
for (let i = 0; i < 40 && !visited; i++) { api.run(1200); visited = api.entities.find((e) => e.typeId.startsWith("blaze:")); }
check(!!visited && Math.hypot(visited.location.x - pl.location.x, visited.location.z - pl.location.z) < 9 && visited.tamedBy === "Havana",
  "out in the lands, Blaze or Ruby pops up and follows you");
for (const e of [...api.entities]) e.remove();
pl.location = { ...town };
let inTown = false;
for (let i = 0; i < 20; i++) { api.run(1200); if (api.entities.some((e) => e.typeId.startsWith("blaze:") && Math.hypot(e.location.x - town.x, e.location.z - town.z) < 10)) inTown = true; }
check(!inTown, "no surprise visits in town (they live there)");
api.fire("scriptEvent", { id: "blaze:visit", sourceEntity: pl });
check(api.entities.some((e) => e.typeId.startsWith("blaze:")), "/scriptevent blaze:visit brings one right away");

console.log("Ores");
api.setGroundType("minecraft:stone");
for (const e of [...api.entities]) e.remove();
pl.location = { x: 1000.5, y: 20, z: 1000.5 };
api.run(3 * 60);
const ores = [...api.blocks.entries()].filter(([, t]) => t.endsWith("_ore"));
const kinds = new Set(ores.map(([, t]) => t));
check(ores.length > 300, `ore veins appear in the stone around you (${ores.length} ore blocks)`);
check(["coal", "iron", "copper"].every((k) => kinds.has(`minecraft:${k}_ore`)), "coal, iron and copper");
check(ores.every(([k, t]) => { const y = +k.split(",")[1]; return y <= WORLD.ground - 4 && y >= -63; }), "only underground, below the surface");
const deep = ores.filter(([, t]) => t === "minecraft:diamond_ore").map(([k]) => +k.split(",")[1]);
check(deep.every((y) => y <= -34), "diamonds only deep down");
check(api.dyn.get("bw:ore:62,62") === true, "each chunk is done once");
api.blocks.set(api.K(62 * 16 + 5, 10, 62 * 16 + 5), "minecraft:oak_planks");
const before = api.blocks.size;
api.run(60);
check(api.blocks.size === before, "chunks already done aren't touched again (so mined tunnels stay as they are)");
api.setGroundType("minecraft:grass_block");

check(!pl.titles, "no big titles");
done();
