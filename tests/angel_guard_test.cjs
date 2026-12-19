// Runs the Angel Guard script against a fake Minecraft with the real Heaven data and checks: the kit (once),
// the bow shoots light that hurts only the Gloom, the sword's holy light, waves (portal, imps, bats, the King on
// wave 4), "Heaven is safe!" when a wave is beaten, the Watchtower bell, falling off Heaven (caught at the last
// checkpoint or last safe spot; not when gliding), the light beams, and parkour checkpoints and finish.
// Every item, entity and texture the script uses is in the packs.
// Usage: node tests/angel_guard_test.cjs
const fs = require("fs");
const path = require("path");
const { load, check, done } = require("./fake_mc.cjs");
const base = path.join(__dirname, "..", "addons");
const script = path.join(base, "AngelGuard_BP", "scripts", "main.js");
const data = fs.readFileSync(path.join(base, "AngelGuard_BP", "scripts", "heaven_data.js"), "utf8");
const { api, exports: T } = load(script, data);
const HEAVEN = JSON.parse(data.match(/HEAVEN = (\{.*\});/)[1]);
for (const t of ["heaven:gloom_imp", "heaven:gloom_bat", "heaven:gloom_king"]) api.familiesOf[t] = ["gloom"];
api.setGround(HEAVEN.floorY - 1);

console.log("The packs have everything");
for (const f of ["items/halo.json", "items/angel_robe.json", "items/angel_sandals.json", "items/angel_sword.json", "items/angel_bow.json", "entities/gloom_imp.json", "entities/gloom_bat.json",
  "entities/gloom_king.json", "entities/light_bolt.json"]) check(fs.existsSync(path.join(base, "AngelGuard_BP", f)), f);
for (const f of ["attachables/halo.json", "attachables/angel_robe.json", "attachables/angel_sandals.json",
  "textures/models/armor/elytra.png", "textures/items/elytra.png", "textures/items/halo.png", "textures/items/angel_sword.png", "textures/items/angel_bow.png", "textures/entity/gloom_imp.png",
  "textures/entity/gloom_bat.png", "textures/entity/light_bolt.png", "particles/glimmer.json", "entity/gloom_king.entity.json"])
  check(fs.existsSync(path.join(base, "AngelGuard_RP", f)), f);

const [sx, sy, sz] = HEAVEN.spawn;
const pl = api.makePlayer("Havana", sx + 0.5, sy, sz + 0.5);

console.log("The angel kit");
api.fire("spawn", { player: pl, initialSpawn: true });
api.run(41);
check(pl.slots[0]?.typeId === "heaven:angel_sword" && pl.slots[1]?.typeId === "heaven:angel_bow", "sword in slot 1, bow in slot 2");
api.fire("spawn", { player: pl, initialSpawn: true });
api.run(41);
check(pl.slots.filter((s) => s?.typeId === "heaven:angel_sword").length === 1, "...only once");
check(pl.messages.length === 1 && !(pl.titles ?? []).length, "one chat line, no big title");
check(pl.worn.Head?.typeId === "heaven:halo" && pl.worn.Legs?.typeId === "heaven:angel_robe" &&
  pl.worn.Feet?.typeId === "heaven:angel_sandals" && pl.worn.Chest?.typeId === "minecraft:elytra" && pl.worn.Chest.nameTag === "Angel Wings",
  "dressed as an angel: halo, robe, golden sandals and Angel Wings");
pl.worn.Chest.dur.damage = 50;
api.run(101);
check(pl.worn.Chest.dur.damage === 0, "Angel Wings never wear out");
const p2 = api.makePlayer("Dad", sx + 2.5, sy, sz + 0.5);
p2.worn.Head = { typeId: "minecraft:diamond_helmet" };
api.fire("spawn", { player: p2, initialSpawn: true });
api.run(41);
check(p2.worn.Head.typeId === "minecraft:diamond_helmet" && p2.slots.some((s) => s?.typeId === "heaven:halo"),
  "already wearing a helmet? the halo goes in your bag instead");

console.log("Angel Bow");
pl.view = { x: 0, y: 0, z: -1 };
api.fire("itemUse", { source: pl, itemStack: { typeId: "heaven:angel_bow" } });
const bolt = api.entities.find((e) => e.typeId === "heaven:light_bolt");
check(bolt && bolt.shot && bolt.shot.z < -3, "shoots a bolt of light where you look");
api.fire("itemUse", { source: pl, itemStack: { typeId: "heaven:angel_bow" } });
check(api.entities.filter((e) => e.typeId === "heaven:light_bolt").length === 1, "a short wait between shots");
const imp = api.dim.spawnEntity("heaven:gloom_imp", { x: sx, y: sy, z: sz - 8 });
const cow = api.dim.spawnEntity("minecraft:cow", { x: sx, y: sy, z: sz - 9 });
api.fire("projectileHitEntity", { projectile: bolt, source: pl, dimension: api.dim, location: imp.location, getEntityHit: () => ({ entity: imp }) });
api.fire("projectileHitEntity", { projectile: bolt, source: pl, dimension: api.dim, location: cow.location, getEntityHit: () => ({ entity: cow }) });
check(imp.damage === 7 && !cow.damage, "light hurts the Gloom, not anyone else");

console.log("Angel Sword");
imp.location = { x: sx + 2, y: sy, z: sz };
cow.location = { x: sx - 2, y: sy, z: sz };
api.fire("itemUse", { source: pl, itemStack: { typeId: "heaven:angel_sword" } });
check(imp.damage === 13 && imp.knocked && !cow.damage, "holy light hurts and pushes back nearby Gloom only");
imp.remove(); cow.remove();

console.log("Invasions");
api.run(20 * 80);
const gloom = () => api.entities.filter((e) => e.typeId.startsWith("heaven:gloom") && e.valid);
check(T.waveNo === 1 && pl.bars.some((b) => b.includes("Gloom")), "about a minute in, the first wave comes (a short note)");
api.run(120);
check(gloom().length >= 3 && gloom().every((e) => Math.hypot(e.location.x - pl.location.x, e.location.z - pl.location.z) <= 27),
  `${gloom().length} Gloom climb out of a portal near you`);
check(api.sounds.some((s) => s.id === "raid.horn"), "with a horn");
for (const e of gloom()) { api.fire("entityDie", { deadEntity: e }); e.remove(); }
api.run(240);
check(!T.waveActive && pl.bars.some((b) => b.includes("safe")), "beat them all: Heaven is safe!");
for (let k = 2; k <= 4; k++) {
  T.nextWave = 0;
  api.run(200);
  if (k === 4) check(gloom().some((e) => e.typeId === "heaven:gloom_king"), "wave 4 brings the Gloom King");
  if (k === 2) check(gloom().some((e) => e.typeId === "heaven:gloom_bat"), "later waves bring Gloom Bats");
  for (const e of gloom()) e.remove();
  api.run(240);
}
const nw = T.nextWave;
api.fire("playerInteractWithBlock", { player: pl, block: { typeId: "minecraft:bell", location: { x: HEAVEN.bell[0], y: HEAVEN.bell[1], z: HEAVEN.bell[2] } } });
check(T.nextWave < nw, "ringing the Watchtower bell calls a wave right away");
api.run(200);
for (const e of gloom()) e.remove();
api.run(240);

console.log("Falling off Heaven");
pl.location = { x: sx + 0.5, y: sy, z: sz + 0.5 }; pl.isOnGround = true;
api.run(4);
pl.location = { x: sx + 40, y: HEAVEN.catchY - 3, z: sz + 30 }; pl.isOnGround = false; pl.vel = { x: 0, y: -1.5, z: 0 };
api.run(4);
check(Math.abs(pl.location.y - sy) < 0.01 && Math.abs(pl.location.x - (sx + 0.5)) < 0.01, "caught and put back where you last stood");
pl.location = { x: sx + 40, y: HEAVEN.catchY - 3, z: sz + 30 }; pl.isGliding = true;
api.run(4);
check(pl.location.y < HEAVEN.catchY, "not when gliding with wings");
pl.isGliding = false; pl.vel = { x: 0, y: 0, z: 0 };

console.log("Parkour");
const hop = HEAVEN.courses.find((c) => c.name === "Cloud Hop");
const stand = (p) => { pl.location = { x: p[0] + 0.5, y: p[1], z: p[2] + 0.5 }; pl.isOnGround = true; api.run(2); };
stand(hop.start);
stand(hop.checkpoints[1]);
pl.location = { x: hop.checkpoints[1][0] + 4, y: HEAVEN.catchY - 2, z: hop.checkpoints[1][2] }; pl.isOnGround = false; pl.vel = { x: 0, y: -1, z: 0 };
api.run(4);
check(Math.abs(pl.location.x - (hop.checkpoints[1][0] + 0.5)) < 0.01 && Math.abs(pl.location.z - (hop.checkpoints[1][2] + 0.5)) < 0.01,
  "fall during a course: back to your last checkpoint");
pl.vel = { x: 0, y: 0, z: 0 };
stand(hop.finish);
check(pl.bars.some((b) => b.includes("did it")), "reach the finish: a little 'You did it!'");

console.log("Flight School");
for (const f of HEAVEN.flights) {
  stand(f.deck);
  pl.isOnGround = false; pl.isGliding = true;
  let prev = { x: f.deck[0] + 0.5, y: f.deck[1], z: f.deck[2] + 0.5 };
  f.rings.forEach((r, k) => {              // glide through each ring (two steps per ring, fast)
    const miss = k === 2 ? 12 : 0;         // ...but swerve round one
    for (const t of [0.5, 1]) {
      pl.location = { x: prev.x + (r[0] + 0.5 - prev.x) * t, y: prev.y + (r[1] - 0.4 - prev.y) * t + miss, z: prev.z + (r[2] + 0.5 - prev.z) * t };
      api.run(2);
    }
    prev = { ...pl.location };
  });
  pl.isGliding = false;
  stand(f.landing);
  check(pl.bars.some((b) => b.includes(`${f.rings.length - 1} of ${f.rings.length} rings`)), `${f.name}: glide through the rings, land, and hear how many you got`);
}

console.log("Real flying");
pl.isOnGround = false; pl.isGliding = true; pl.worn.Chest = new api.ItemStack("minecraft:elytra");
pl.view = { x: 0, y: 0.6, z: -0.8 };
pl.knock.length = 0;
api.run(40);
check(pl.knock.length >= 30 && pl.knock.at(-1) > 0.3, "gliding with Angel Wings and looking up: the wings carry you up");
pl.view = { x: 0.8, y: 0, z: 0.6 }; pl.knock.length = 0; api.run(4);
check(pl.knock.length && Math.abs(pl.knock.at(-1) - 0.04) < 0.01, "looking level: level flight");
pl.view = { x: 0, y: -0.9, z: -0.4 }; pl.knock.length = 0; api.run(4);
check(pl.knock.at(-1) < -0.3, "looking down: dive");
pl.isGliding = false; pl.knock.length = 0; api.run(10);
check(pl.knock.length === 0, "not gliding: no push");
pl.isGliding = true; delete pl.worn.Chest; api.run(10);
check(pl.knock.length === 0, "no wings on: no push");
pl.isGliding = false; pl.isOnGround = true; pl.view = { x: 0, y: 0, z: -1 };

console.log("Light beams");
const up = HEAVEN.beams[0];
stand(up.pad);
api.run(50);
check(Math.abs(pl.location.y - up.to[1]) < 0.01, "stand on the beacon on Earth and ride the light up to Heaven");
const down = HEAVEN.beams[1];
api.run(80);
stand(down.pad);
api.run(50);
check(Math.abs(pl.location.y - down.to[1]) < 0.01, "and the golden pad in the plaza takes you down to Earth");
done();
