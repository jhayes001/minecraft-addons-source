// Runs the Toy Box script against a fake Minecraft and checks every toy: the Toy Box (given once, picks any toy),
// squishies squish and spring back, the pop-it pops and resets, the cube gets solved, the spinner spins and stops,
// bubbles and confetti, the hula hoop / jump rope / yo-yo play for a while and follow you, the kite and balloon
// stay while held (the balloon makes you float), the bouncy ball bounces and can be picked up, foam darts fly and
// tidy themselves away, the RC car drives where you look and goes back in its remote, the skateboard and plushies
// go down and pick up, trampolines bounce, and leftover toys are tidied. Also: every toy has an item and an icon.
// Usage: node tests/toybox_test.cjs
const fs = require("fs");
const path = require("path");
const { load, check, done } = require("./fake_mc.cjs");
const base = path.join(__dirname, "..", "addons");
const { api, exports: T } = load(path.join(base, "ToyBox_BP", "scripts", "main.js"));
const pl = api.makePlayer("Havana", 0.5, 64, 0.5);
const hold = (id) => { pl.slots[0] = new api.ItemStack(id, 1); pl.selectedSlotIndex = 0; };
const held = () => pl.slots[pl.selectedSlotIndex]?.typeId;
const use = (id) => { api.run(5); api.fire("itemUse", { source: pl, itemStack: { typeId: id } }); };
const ents = (t) => api.entities.filter((e) => e.typeId === t && e.valid);

console.log("Every toy is real");
for (const [id] of T.TOY_LIST) {
  const key = id.replace("toy:", "");
  const isBlock = key === "trampoline";
  const file = isBlock ? path.join(base, "ToyBox_BP", "blocks", "trampoline.json") : path.join(base, "ToyBox_BP", "items", `${key}.json`);
  const icon = path.join(base, "ToyBox_RP", "textures", isBlock ? "blocks" : "items", isBlock ? "toy_trampoline_top.png" : `toy_${key}.png`);
  check(fs.existsSync(file) && fs.existsSync(icon), `${id}: item and picture`);
}

console.log("Toy Box");
api.fire("spawn", { player: pl, initialSpawn: true });
api.run(41);
check(pl.slots.some((s) => s?.typeId === "toy:toy_box"), "a Toy Box on first join");
api.fire("spawn", { player: pl, initialSpawn: true });
api.run(41);
check(pl.slots.filter((s) => s?.typeId === "toy:toy_box").length === 1, "...only once");
api.formAnswers.push(T.TOY_LIST.findIndex(([id]) => id === "toy:kite"));
use("toy:toy_box");
const form = api.forms[api.forms.length - 1];
check(form.buttons.length === T.TOY_LIST.length && form.buttons.every((b) => b.icon.startsWith("textures/")), "the menu shows every toy with a picture");
check(pl.slots.some((s) => s?.typeId === "toy:kite"), "picking the kite gives a kite");

console.log("Hand toys");
hold("toy:squishy_cat"); use("toy:squishy_cat");
check(held() === "toy:squishy_cat_squished", "squishy cat: squish!");
api.run(14);
check(held() === "toy:squishy_cat", "...and it springs back");
hold("toy:pop_it");
const pops = [];
for (let i = 0; i < 5; i++) { use(held()); pops.push(held()); }
check(pops.join() === "toy:pop_it_1,toy:pop_it_2,toy:pop_it_3,toy:pop_it_4,toy:pop_it", "pop-it pops row by row, then resets");
hold("toy:cube_puzzle");
for (let i = 0; i < 3; i++) use(held());
check(held() === "toy:cube_puzzle_solved" && api.particles.some((p) => p.id === "toy:confetti"), "puzzle cube: three twists and it's solved!");
use(held());
check(held() === "toy:cube_puzzle", "...one more twist mixes it up again");
hold("toy:fidget_spinner"); use("toy:fidget_spinner");
const seen = new Set();
for (let i = 0; i < 20; i++) { api.run(1); seen.add(held()); }
check(seen.has("toy:fidget_spinner_spin") && seen.has("toy:fidget_spinner"), "fidget spinner spins");
api.run(70);
check(held() === "toy:fidget_spinner", "...and stops");
hold("toy:slime_putty"); use("toy:slime_putty");
check(held() === "toy:slime_putty_stretched", "slime putty stretches");
api.run(14);
check(held() === "toy:slime_putty", "...and squishes back");
let n = api.particles.length;
hold("toy:bubble_wand"); use("toy:bubble_wand"); api.run(20);
check(api.particles.slice(n).filter((p) => p.id === "toy:bubbles").length >= 3, "bubble wand blows bubbles");
hold("toy:confetti_popper"); use("toy:confetti_popper");
check(api.particles.some((p) => p.id === "toy:confetti") && api.sounds.some((s) => s.id === "firework.blast"), "confetti popper: pop!");

console.log("Toys that follow you");
hold("toy:hula_hoop"); use("toy:hula_hoop");
let hoop = ents("toy:hoop")[0];
pl.location = { x: 5.5, y: 64, z: 0.5 };
api.run(2);
check(hoop && Math.abs(hoop.location.x - 5.5) < 0.01 && Math.abs(hoop.location.y - 64.95) < 0.01, "hula hoop goes round your waist and comes with you");
api.run(200);
check(!hoop.valid, "...and stops after a while");
use("toy:hula_hoop"); use("toy:hula_hoop");
check(ents("toy:hoop").length === 0, "tap again to stop early");
hold("toy:jump_rope"); use("toy:jump_rope");
const k0 = pl.knock.length;
api.run(40);
check(ents("toy:rope").length === 1 && pl.knock.length > k0, "jump rope: the rope turns and you hop");
api.run(200);
hold("toy:yoyo"); use("toy:yoyo");
check(ents("toy:yoyo").length === 1, "yo-yo");
api.run(101);
check(ents("toy:yoyo").length === 0, "...put away after a bit");
hold("toy:kite"); use("toy:kite");
api.run(100);
const kite = ents("toy:kite")[0];
check(kite && kite.location.y > pl.location.y + 5, "kite flies high above while you hold it");
hold("minecraft:dirt"); api.run(2);
check(!kite.valid, "...and comes down when you put it away");
hold("toy:balloon"); use("toy:balloon");
const e0 = pl.effects.length;
api.run(30);
check(ents("toy:balloon").length === 1 && pl.effects.slice(e0).some((e) => e.id === "slow_falling"), "balloon floats above you and you float down slowly");
hold("minecraft:dirt"); api.run(2);
check(ents("toy:balloon").length === 0, "...gone when you let go");
const leftover = api.dim.spawnEntity("toy:hoop", { x: 1, y: 64, z: 1 });
api.run(101);
check(!leftover.valid, "a hula hoop left over from before gets tidied away");

console.log("Bouncy ball, foam blaster");
pl.slots[0] = new api.ItemStack("toy:bouncy_ball", 2);
use("toy:bouncy_ball");
const ball = ents("toy:ball")[0];
check(ball && ball.impulses === 1 && pl.slots[0].amount === 1, "throw the ball (one fewer in your hand)");
ball.vel = { x: 0, y: -0.6, z: 0 }; api.run(1);
ball.vel = { x: 0, y: 0, z: 0 }; api.run(1);
check(ball.impulses === 2 && ball.vel.y > 0.4, "it bounces when it lands");
const tap = (t, sneak) => { pl.isSneaking = !!sneak; const ev = { player: pl, target: t, cancel: false }; api.fire("interact", ev); api.run(2); pl.isSneaking = false; return ev; };
tap(ball);
check(!ball.valid && pl.slots.filter((s) => s?.typeId === "toy:bouncy_ball").reduce((a, s) => a + s.amount, 0) === 2, "tap it to pick it up");
hold("toy:foam_blaster"); use("toy:foam_blaster");
const dart = ents("toy:dart")[0];
check(dart && dart.shot && dart.shot.z > 1, "foam blaster shoots a dart");
api.run(121);
check(!dart.valid, "...darts tidy themselves away");

console.log("RC car");
hold("toy:rc_remote");
pl.lookAt = { x: 0, y: 63, z: 4 };
use("toy:rc_remote");
const car = ents("toy:rc_car")[0];
check(car && Math.abs(car.location.z - 4.5) < 0.01, "tap the remote: the car goes down where you look");
pl.lookAt = { x: 12, y: 63, z: 4 };
api.run(20);
check(car.location.x > 4 && car.location.x < 12.6, "hold the remote: it drives where you look");
api.blocks.set(api.K(Math.floor(car.location.x) + 1, 64, 4), "minecraft:oak_planks");
const before = car.location.y;
api.run(6);
check(car.location.y >= before, "it drives up a step instead of through it");
pl.isSneaking = true; use("toy:rc_remote"); pl.isSneaking = false;
check(!car.valid, "crouch and tap: the car goes back in the remote");

console.log("Putting things down");
hold("toy:skateboard"); pl.lookAt = { x: 0, y: 63, z: 3 };
use("toy:skateboard");
const sk = ents("toy:skateboard")[0];
check(sk && !pl.slots[0], "skateboard goes down");
check(!tap(sk).cancel, "tap it to ride (Minecraft does the riding)");
tap(sk, true);
check(!sk.valid && pl.slots.some((s) => s?.typeId === "toy:skateboard"), "crouch and tap to pick it up");
hold("toy:plush_puppy"); use("toy:plush_puppy");
const pup = ents("toy:plush_puppy")[0];
n = api.particles.length;
tap(pup);
check(pup.valid && api.particles.slice(n).some((p) => p.id === "minecraft:heart_particle"), "tap a plushie for a hug");
tap(pup, true);
check(!pup.valid && pl.slots.some((s) => s?.typeId === "toy:plush_puppy"), "crouch and tap to pick it up");

console.log("Trampoline");
api.blocks.set(api.K(0, 63, 0), "toy:trampoline");
pl.location = { x: 0.5, y: 64, z: 0.5 };
const kb = pl.knock.length;
api.run(4);
check(pl.knock.length > kb && pl.knock[pl.knock.length - 1] > 1, "boing!");

check(!pl.titles, "no big titles");
done();
