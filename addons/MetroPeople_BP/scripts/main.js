// Metropolis People: the people who live and work in Metropolis.
//
//  - Everyone has a spot that fits the place (tellers behind the bank counter, a chef in each restaurant, pilots in the
//    planes, conductors on the subway platforms, kids in the playgrounds, neighbours in their front yards...). The spots
//    are in people_data.js, written by tools/make_metropolis_world.py.
//  - When you come near a spot, its person is there. People who "stay" keep close to their spot; people who "walk"
//    wander round it. Anyone who wanders too far is put back. When everyone goes far away, the game tidies them up,
//    and they're back next time you come.
//  - Tap someone: they wave and say something (in their name tag, so nothing pops up on the screen). Shopkeepers and
//    many workers give you a little present once a day (a pizza slice, a junior police badge, pilot wings...).
// Testing (cheats on): /scriptevent metro:count   says how many people are near you.
//                      /scriptevent metro:clear   takes everyone away (they come back when you move about).
import { world, system, ItemStack } from "@minecraft/server";
import { PEOPLE } from "./people_data.js";
import { VARIANTS, KIDS, FEMININE } from "./roles.js";

const TYPE = "metro:person";
const NEAR = 40;            // a person appears when a player comes this close to their spot
const LOOK = 72;            // how far round each player we look for people already there
const PER_PASS = 6;         // at most this many new people per player each time (keeps it smooth)
const dim = () => world.getDimension("overworld");

// ---------------------------------------------------------------- who they are
const GIRLS = ["Maya", "Ava", "Zoe", "Lily", "Rosa", "Nina", "Ivy", "Mia", "Ruby", "Luna", "Isla", "Emma", "Aria", "Chloe",
  "Hana", "Grace", "Sofia", "Lucy", "Ella", "Priya", "Jade", "Nora", "Iris", "Mei", "Lola", "June", "Tess", "Yuki", "Ada"];
const BOYS = ["Sam", "Leo", "Max", "Ben", "Omar", "Kai", "Theo", "Jack", "Eli", "Finn", "Hugo", "Ravi", "Noah", "Owen", "Luis",
  "Milo", "Jay", "Ezra", "Amir", "Toby", "Oscar", "Marco", "Felix", "Kofi", "Dan", "Ali", "Rex", "Gus", "Sol"];

const ROLES = {
  police: { title: "Officer", lines: ["I keep the city safe!", "Stay safe out there!", "Have you seen the police cars?", "Hi there, friend!"] },
  firefighter: { title: "Firefighter", lines: ["Want to see my fire truck?", "Slide down the pole!", "Fire trucks go nee-naw!", "Always be fire safe!"] },
  doctor: { title: "Dr.", lines: ["Time for a check-up!", "Eat your veggies!", "You look healthy!", "Don't forget to drink water!"] },
  nurse: { title: "Nurse", lines: ["How are you feeling?", "I help people get better.", "Say ahh!", "Have a great day!"] },
  pilot: { title: "Captain", lines: ["Ready for take-off!", "I fly the big planes!", "Buckle up!", "Next stop: the clouds!"] },
  flight_attendant: { lines: ["Welcome aboard!", "Please find your seat!", "Have a nice flight!", "Snacks are coming!"] },
  chef: { title: "Chef", lines: ["Something smells yummy!", "I'm cooking up a treat!", "Mmm, delicious!", "Hungry?"] },
  shop_green: { lines: ["Welcome to my shop!", "Have a look round!", "Thanks for coming!", "What would you like?"] },
  shop_red: { lines: ["Welcome! Want a treat?", "Yum yum!", "It's a sweet day!", "Come back soon!"] },
  mail: { lines: ["Special delivery!", "I bring everyone's letters!", "Got any mail for me?", "Rain or shine, I deliver!"] },
  teacher: { title: "Teacher", lines: ["Time to learn!", "Good job!", "Two plus two is four!", "Reading is fun!"] },
  mayor: { title: "Mayor", lines: ["Welcome to Metropolis!", "I take care of the city!", "Do you like our city?", "Have a lovely day!"] },
  banker: { lines: ["Welcome to Gold Bank!", "The vault is full of gold!", "Saving is smart!", "How can I help?"] },
  guard: { lines: ["Hello there!", "All is safe!", "I keep watch!", "Have a good day!"] },
  librarian: { lines: ["Shhh! This is a library.", "Books are magic!", "Find a good book!", "Happy reading!"] },
  office: { lines: ["Busy, busy, busy!", "I work up here!", "Nice view, right?", "Hi! Want a coffee?"] },
  conductor: { title: "Conductor", lines: ["All aboard!", "Tickets please! Just kidding!", "The train is fast!", "Choo choo!"] },
  kid: { lines: ["Hi! Want to play?", "Tag! You're it!", "I love this place!", "Race you!", "Let's be friends!"] },
  casual: { lines: ["Hi!", "Lovely day, isn't it?", "I love this city!", "Hello there!", "Have you been to the park?"] },
  lifeguard: { title: "Lifeguard", lines: ["Swim safe!", "The water's lovely!", "No running!", "I'm watching the water!"] },
  sports: { lines: ["Let's play ball!", "Goal!", "Go team!", "Want to join in?"] },
  bellhop: { lines: ["Welcome to the Grand Hotel!", "Can I take your bags?", "The pool is on the roof!", "Enjoy your stay!"] },
  mechanic: { lines: ["I can fix anything!", "Vroom vroom!", "All fixed!", "Hand me that wrench!"] },
  grandparent: { lines: ["Hello, dear!", "When I was young...", "What a lovely day!", "You've grown so tall!"] },
  tourist: { lines: ["Wow, what a big city!", "Say cheese!", "Where's the museum?", "I love it here!"] },
  guide: { title: "Guide", lines: ["That T. rex is my favourite!", "Look at the shiny gems!", "Welcome to the museum!"] },
};

// presents, once a day each (per person you tap)
const GIFTS = {
  police: { item: "minecraft:gold_nugget", name: "Junior Police Badge", line: "Here's your junior police badge!" },
  firefighter: { item: "minecraft:leather_helmet", name: "Junior Firefighter Helmet", line: "Here's a firefighter helmet!" },
  doctor: { item: "minecraft:cookie", name: "Lollipop", line: "Here's a lollipop for being brave!" },
  mail: { item: "minecraft:paper", name: "A Letter for You", line: "A letter for you!" },
  librarian: { item: "minecraft:book", name: "Library Book", line: "Here's a book to read!" },
  teacher: { item: "minecraft:yellow_dye", name: "Gold Star", line: "A gold star for you!" },
  mayor: { item: "minecraft:tripwire_hook", name: "Key to the City", line: "Here's the key to the city!" },
  banker: { item: "minecraft:gold_nugget", name: "Gold Coin", line: "A gold coin for you!" },
  chef: { item: "minecraft:mushroom_stew", name: "Spaghetti", line: "Here's some spaghetti!" },
  conductor: { item: "minecraft:minecart", name: "Subway Car", line: "Here's a subway car for you!" },
  pilot: { item: "minecraft:feather", name: "Pilot Wings", line: "Here are your pilot wings!" },
  flight: { item: "minecraft:cookie", name: "Snack Pack", line: "Here's a snack for the trip!" },
  guide: { item: "minecraft:bone", name: "Dinosaur Bone", line: "A real dinosaur bone! Well, almost!" },
  theater: { item: "minecraft:cookie", name: "Popcorn", line: "Here's your popcorn!" },
  grocery: { item: "minecraft:apple", name: "Fresh Apple", line: "Here's a fresh apple!" },
  "shop:Pizza": { item: "minecraft:bread", name: "Pizza Slice", line: "Here's a pizza slice!" },
  "shop:Ice Cream": { item: "minecraft:cookie", name: "Ice Cream Sandwich", line: "Here's an ice cream!" },
  "shop:Bakery": { item: "minecraft:cake", line: "Here's a cake, fresh from the oven!" },
  "shop:Toys": { item: "minecraft:firework_rocket", count: 3, name: "Rocket Toy", line: "Here are some rocket toys!" },
  "shop:Pet Shop": { items: ["minecraft:cat_spawn_egg", "minecraft:wolf_spawn_egg", "minecraft:rabbit_spawn_egg", "minecraft:parrot_spawn_egg"], line: "Here's a new pet friend!" },
  "shop:Flowers": { items: ["minecraft:poppy", "minecraft:cornflower", "minecraft:allium", "minecraft:pink_tulip"], count: 3, line: "Flowers for you!" },
  "shop:Books": { item: "minecraft:book", name: "Story Book", line: "Here's a story book!" },
  "shop:Cafe": { item: "minecraft:honey_bottle", name: "Hot Chocolate", line: "Here's a hot chocolate!" },
  "shop:Clothes": { items: ["minecraft:leather_chestplate", "minecraft:leather_boots", "minecraft:leather_helmet"], line: "This would look great on you!" },
  "shop:Candy": { item: "minecraft:sweet_berries", count: 4, name: "Gummy Bears", line: "Gummy bears for you!" },
  "shop:Arcade": { items: ["minecraft:music_disc_cat", "minecraft:music_disc_blocks", "minecraft:music_disc_chirp"], line: "Here's a game song!" },
  "shop:Sports": { item: "minecraft:snowball", count: 4, name: "Ball", line: "Here are some balls to throw!" },
};

// ---------------------------------------------------------------- helpers
const BY_ID = new Map(PEOPLE.map((p) => [p.id, p]));
function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
const pick = (a) => a[Math.floor(Math.random() * a.length)];
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const at = (p) => ({ x: p.p[0] + 0.5, y: p.p[1], z: p.p[2] + 0.5 });
function players() { try { return world.getPlayers(); } catch { return []; } }
function day() { try { return world.getDay(); } catch { return Math.floor(system.currentTick / 24000); } }
function sound(id, loc, pitch = 1) { try { dim().playSound(id, loc, { pitch, volume: 1 }); } catch {} }
function idOf(e) { try { return e.getDynamicProperty("metro:id"); } catch { return undefined; } }
function inOverworld(pl) { try { return pl.dimension.id === "minecraft:overworld"; } catch { return true; } }

function variantFor(p) {
  const vs = VARIANTS[p.role] ?? VARIANTS.casual;
  return vs[hash(p.id) % vs.length];
}
function nameFor(p) {
  const girl = FEMININE.includes(variantFor(p));
  const names = girl ? GIRLS : BOYS;
  const first = names[hash(p.id + "n") % names.length];
  if (p.role === "grandparent") return (girl ? "Grandma " : "Grandpa ") + first;
  const t = ROLES[p.role]?.title;
  return t ? `${t} ${first}` : first;
}

// spots by 16 x 16 area, so finding the ones near a player is quick
const GRID = new Map();
for (const p of PEOPLE) {
  const k = `${Math.floor(p.p[0] / 16)},${Math.floor(p.p[2] / 16)}`;
  if (!GRID.has(k)) GRID.set(k, []);
  GRID.get(k).push(p);
}
function spotsNear(loc, r) {
  const out = [];
  const c = Math.ceil(r / 16);
  const cx = Math.floor(loc.x / 16), cz = Math.floor(loc.z / 16);
  for (let a = -c; a <= c; a++) for (let b = -c; b <= c; b++) {
    for (const p of GRID.get(`${cx + a},${cz + b}`) ?? []) if (dist(at(p), loc) <= r) out.push(p);
  }
  return out;
}

// ---------------------------------------------------------------- bringing people out, and keeping them near home
const lastTry = new Map();       // spot id -> tick we last tried to bring them out
function spawnPerson(p) {
  let e;
  try { e = dim().spawnEntity(TYPE, at(p)); } catch { return undefined; }
  if (!e) return undefined;
  try {
    e.triggerEvent(`metro:v${variantFor(p)}`);
    e.triggerEvent(p.mode === "walk" ? "metro:walk" : "metro:stay");
    e.setDynamicProperty("metro:id", p.id);
    e.nameTag = nameFor(p);
  } catch {}
  return e;
}

function tick() {
  const now = system.currentTick;
  const seen = new Map();          // spot id -> entity
  for (const pl of players()) {
    if (!inOverworld(pl)) continue;
    let ents = [];
    try { ents = dim().getEntities({ type: TYPE, location: pl.location, maxDistance: LOOK }); } catch {}
    for (const e of ents) {
      const id = idOf(e);
      const p = id && BY_ID.get(id);
      if (!p) continue;
      const other = seen.get(id);
      if (other && other !== e) { try { e.remove(); } catch {} continue; }     // two of the same person: one goes
      seen.set(id, e);
      if (talking.has(id)) continue;
      if (dist(e.location, at(p)) > p.leash + 3) { try { e.teleport(at(p)); } catch {} }
    }
    let made = 0;
    for (const p of spotsNear(pl.location, NEAR)) {
      if (made >= PER_PASS) break;
      if (seen.has(p.id)) continue;
      if (now - (lastTry.get(p.id) ?? -9999) < 200) continue;
      lastTry.set(p.id, now);
      const e = spawnPerson(p);
      if (e) { seen.set(p.id, e); made++; }
    }
  }
}
system.runInterval(tick, 40);

// ---------------------------------------------------------------- tap to say hi
const talking = new Map();       // spot id -> timeout run id
function giftFor(pl, p) {
  if (!p.gift || !GIFTS[p.gift]) return undefined;
  let rec = {};
  try { rec = JSON.parse(pl.getDynamicProperty("metro:gifts") ?? "{}"); } catch {}
  if (rec.day !== day()) rec = { day: day(), ids: [] };
  if (rec.ids.includes(p.id)) return undefined;
  const g = GIFTS[p.gift];
  const id = g.items ? pick(g.items) : g.item;
  let stack;
  try { stack = new ItemStack(id, g.count ?? 1); if (g.name) stack.nameTag = g.name; } catch { return undefined; }
  try {
    const inv = pl.getComponent("minecraft:inventory").container;
    const left = inv.addItem(stack);
    if (left) dim().spawnItem(left, pl.location);
  } catch { return undefined; }
  rec.ids.push(p.id);
  try { pl.setDynamicProperty("metro:gifts", JSON.stringify(rec)); } catch {}
  return g.line;
}

function talk(pl, e) {
  const id = idOf(e);
  const p = id && BY_ID.get(id);
  if (!p) return;
  const present = giftFor(pl, p);
  const lines = (p.say ?? []).concat(ROLES[p.role]?.lines ?? ROLES.casual.lines);
  const line = present ?? (p.say && Math.random() < 0.5 ? pick(p.say) : pick(lines));
  try { e.nameTag = line; e.triggerEvent("metro:wave"); } catch {}
  sound(present ? "random.levelup" : "random.pop", e.location, present ? 1.6 : 1.2);
  if (present) { try { dim().spawnParticle("minecraft:heart_particle", { x: e.location.x, y: e.location.y + 2.1, z: e.location.z }); } catch {} }
  if (talking.has(id)) system.clearRun(talking.get(id));
  talking.set(id, system.runTimeout(() => {
    talking.delete(id);
    try { if (e.isValid()) { e.nameTag = nameFor(p); e.triggerEvent("metro:unwave"); } } catch {}
  }, 80));
}

world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const t = ev.target;
  if (!t || t.typeId !== TYPE) return;
  if (ev.itemStack?.typeId === "minecraft:name_tag") return;
  ev.cancel = true;
  const pl = ev.player;
  system.run(() => talk(pl, t));
});

// ---------------------------------------------------------------- testing commands
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  const pl = ev.sourceEntity;
  if (ev.id === "metro:count" && pl) {
    let n = 0;
    try { n = dim().getEntities({ type: TYPE, location: pl.location, maxDistance: LOOK }).length; } catch {}
    try { pl.sendMessage(`People near you: ${n} (spots within ${NEAR}: ${spotsNear(pl.location, NEAR).length})`); } catch {}
  } else if (ev.id === "metro:clear") {
    try { for (const e of dim().getEntities({ type: TYPE })) e.remove(); } catch {}
  }
});

// for the tests
export const _test = { GIRLS, BOYS, FEMININE, tick, talk, giftFor, nameFor, variantFor, spotsNear, BY_ID, GIFTS, ROLES };
