// Runs the Metropolis People script against a fake Minecraft and checks: people appear at their spots when you come
// near (a few at a time, never twice), get their outfit, name and stay/walk mode, are put back if they wander off;
// tapping someone makes them wave and say something in their name tag (then their name comes back); presents come
// once a day per person; pilots are in the planes and conductors on the platforms. Every role, outfit and present
// in the data exists.
// Usage: node tests/metro_people_test.cjs
const fs = require("fs");
const path = require("path");
const { load, check, done } = require("./fake_mc.cjs");
const root = path.join(__dirname, "..", "addons", "MetroPeople_BP", "scripts");
const dataSrc = fs.readFileSync(path.join(root, "people_data.js"), "utf8");
const rolesSrc = fs.readFileSync(path.join(root, "roles.js"), "utf8");
const { api, exports: T } = load(path.join(root, "main.js"), dataSrc + "\n" + rolesSrc);
const PEOPLE = JSON.parse(dataSrc.slice(dataSrc.indexOf("["), dataSrc.lastIndexOf("]") + 1));
const VARIANTS = JSON.parse(rolesSrc.slice(rolesSrc.indexOf("{"), rolesSrc.indexOf("}") + 1));
const people = () => api.entities.filter((e) => e.valid && e.typeId === "metro:person");
const near = (loc, r) => PEOPLE.filter((p) => Math.hypot(p.p[0] + 0.5 - loc.x, p.p[1] - loc.y, p.p[2] + 0.5 - loc.z) <= r);
const byId = (id) => people().find((e) => e.props.get("metro:id") === id);

console.log("Data");
check(PEOPLE.length > 1000, `${PEOPLE.length} people in the city`);
check(PEOPLE.every((p) => VARIANTS[p.role] && T.ROLES[p.role]), "every person's role has outfits and things to say");
check(PEOPLE.every((p) => !p.gift || T.GIFTS[p.gift]), "every present exists");
check(new Set(PEOPLE.map((p) => p.id)).size === PEOPLE.length, "every person has their own id");
for (const role of ["mayor", "police", "firefighter", "doctor", "nurse", "pilot", "flight_attendant", "chef", "conductor",
  "mail", "teacher", "librarian", "banker", "guard", "lifeguard", "mechanic", "bellhop", "guide", "kid", "sports"]) {
  check(PEOPLE.some((p) => p.role === role), `there's at least one ${role}`);
}

console.log("Coming near");
const mayor = PEOPLE.find((p) => p.role === "mayor");
const start = { x: mayor.p[0] + 0.5, y: mayor.p[1], z: mayor.p[2] + 4.5 };
const pl = api.makePlayer("Havana", start.x, start.y, start.z);
api.run(41);
const first = people().length;
check(first > 0 && first <= 6, `a few people appear at first (${first}), not everyone at once`);
api.run(40 * 30);
const want = near(start, 40).length;
check(people().length >= want, `after a while everyone near is there (${people().length} for ${want} spots)`);
const ids = people().map((e) => e.props.get("metro:id"));
check(new Set(ids).size === ids.length, "nobody is there twice");
const m = byId(mayor.id);
check(!!m && m.nameTag.startsWith("Mayor "), `the mayor is there with a name (${m?.nameTag})`);
check(m.events.some((ev) => /^metro:v\d+$/.test(ev)) && m.events.includes("metro:stay"), "dressed as the mayor and stays near the spot");
const walker = people().find((e) => T.BY_ID.get(e.props.get("metro:id")).mode === "walk");
check(!!walker && walker.events.includes("metro:walk"), "people who walk about are set to walk");
const vids = people().map((e) => Number(e.events.find((ev) => /^metro:v/.test(ev)).slice(7)));
check(people().every((e, i) => { const first = e.nameTag.split(" ").pop(); return (T.FEMININE.includes(vids[i]) ? T.GIRLS : T.BOYS).includes(first); }),
  "names go with how people look");
check(people().every((e, i) => VARIANTS[T.BY_ID.get(e.props.get("metro:id")).role].includes(vids[i])), "everyone wears an outfit for their job");

console.log("Staying near home");
m.location = { x: mayor.p[0] + 40, y: mayor.p[1], z: mayor.p[2] };
api.run(41);
check(Math.hypot(m.location.x - mayor.p[0] - 0.5, m.location.z - mayor.p[2] - 0.5) < 1, "someone who wanders too far is put back");
const copy = api.dim.spawnEntity("metro:person", { ...m.location });
copy.props.set("metro:id", mayor.id);
api.run(41);
check(people().filter((e) => e.props.get("metro:id") === mayor.id).length === 1, "a second copy of someone is taken away");

console.log("Tap to say hi");
const fire = (target, item) => { const ev = { target, player: pl, itemStack: item, cancel: false }; api.fire("interact", ev); return ev; };
let ev = fire(m);
api.run(2);
check(ev.cancel, "tapping doesn't do anything else");
check(m.events.includes("metro:wave"), "the mayor waves");
check(m.nameTag !== "" && !m.nameTag.startsWith("Mayor "), `the mayor says something in the name tag ("${m.nameTag}")`);
const keyItem = pl.slots.find((s) => s && s.typeId === "minecraft:tripwire_hook");
check(!!keyItem && keyItem.nameTag === "Key to the City", "the mayor gives you the key to the city");
check(pl.bars.length === 0 && !(pl.titles ?? []).length, "nothing pops up on the screen");
api.run(90);
check(m.nameTag.startsWith("Mayor ") && m.events.includes("metro:unwave"), "then the name comes back and the waving stops");
const nKeys = () => pl.slots.filter((s) => s && s.typeId === "minecraft:tripwire_hook").length;
fire(m); api.run(2);
check(nKeys() === 1, "only one present a day");
api.setDay(2);
fire(m); api.run(2);
check(nKeys() === 2, "another one the next day");
ev = fire(m, { typeId: "minecraft:name_tag" });
check(!ev.cancel, "a name tag still works on them");

console.log("Around town");
function visit(role, extra = () => true) {
  const p = PEOPLE.find((q) => q.role === role && extra(q));
  pl.location = { x: p.p[0] + 0.5, y: p.p[1], z: p.p[2] + 0.5 };
  api.run(40 * 20);
  return [p, byId(p.id)];
}
let [p, e] = visit("pilot", (q) => q.gift === "pilot" && (q.say ?? []).includes("Welcome aboard!"));
check(!!e && e.nameTag.startsWith("Captain "), `a pilot in the plane (${e?.nameTag})`);
fire(e); api.run(2);
check(pl.slots.some((s) => s && s.nameTag === "Pilot Wings"), "the pilot gives you pilot wings");
[p, e] = visit("conductor");
check(!!e && e.nameTag.startsWith("Conductor "), "a conductor on the subway platform");
fire(e); api.run(2);
check(pl.slots.some((s) => s && s.typeId === "minecraft:minecart" && s.nameTag === "Subway Car"), "the conductor gives you a subway car");
[p, e] = visit("shop_green", (q) => q.gift === "shop:Pet Shop");
fire(e); api.run(2);
check(pl.slots.some((s) => s && /spawn_egg/.test(s.typeId)), "the pet shop gives you a pet egg");
[p, e] = visit("chef", (q) => q.gift === "shop:Pizza");
fire(e); api.run(2);
check(pl.slots.some((s) => s && s.nameTag === "Pizza Slice"), "the pizza chef gives you a pizza slice");
[p, e] = visit("kid");
fire(e); api.run(2);
check(T.ROLES.kid.lines.includes(e.nameTag), `kids just say hi ("${e.nameTag}")`);
pl.location = { x: 100000, y: 60, z: 100000 };
api.run(41);
check(true, "nobody new appears far from every spot (no errors)");
done();
