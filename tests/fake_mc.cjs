// A small fake Minecraft for running add-on scripts in Node: blocks, entities, players with inventories,
// events, timers, dynamic properties and ActionFormData with scripted answers.
// load(scriptPath, extraSource) returns { api, exports } where exports is the script's _test object.
const fs = require("fs");

function makeFake() {
  let tick = 0, day = 1, nextId = 1;
  const timers = [];
  const handlers = {};
  const sub = (name) => ({ subscribe: (fn) => { (handlers[name] ??= []).push(fn); return fn; } });
  const fire = (name, ev) => (handlers[name] ?? []).forEach((fn) => fn(ev));
  const dyn = new Map();
  const blocks = new Map(), states = new Map();
  const K = (x, y, z) => `${Math.floor(x)},${Math.floor(y)},${Math.floor(z)}`;
  let ground = 63;                       // solid at y <= ground
  const typeAt = (x, y, z) => blocks.get(K(x, y, z)) ?? (Math.floor(y) <= ground ? "minecraft:grass_block" : "minecraft:air");
  const sounds = [], particles = [], items = [], entities = [];
  const familiesOf = {};                 // entity type -> families, for getEntities({ families })
  const system = {
    get currentTick() { return tick; },
    runInterval: (fn, n) => { const id = nextId++; timers.push({ id, fn, every: n || 1, at: tick + (n || 1) }); return id; },
    runTimeout: (fn, n) => { const id = nextId++; timers.push({ id, fn, once: true, at: tick + (n || 1) }); return id; },
    run: (fn) => system.runTimeout(fn, 1),
    clearRun: (id) => { const i = timers.findIndex((t) => t.id === id); if (i >= 0) timers.splice(i, 1); },
    afterEvents: { scriptEventReceive: sub("scriptEvent") },
  };
  class ItemStack {
    constructor(typeId, amount = 1) { if (!typeId.includes(":")) throw new Error("bad item " + typeId); this.typeId = typeId; this.amount = amount; this.dur = { damage: 0 }; }
    getComponent(c) { return c === "minecraft:durability" ? this.dur : undefined; }
  }
  function block(x, y, z) {
    x = Math.floor(x); y = Math.floor(y); z = Math.floor(z);
    return {
      typeId: typeAt(x, y, z), location: { x, y, z },
      setType(id) { blocks.set(K(x, y, z), id.includes(":") ? id : "minecraft:" + id); states.delete(K(x, y, z)); },
      permutation: { getState: (k) => (states.get(K(x, y, z)) ?? {})[k], type: { id: typeAt(x, y, z) } },
    };
  }
  function makeEntity(type, loc) {
    const e = {
      typeId: type, id: `e${nextId++}`, location: { ...loc }, dimension: dim, valid: true, nameTag: "", events: [], props: new Map(),
      vel: { x: 0, y: 0, z: 0 }, tamedBy: null, riders: [], isOnGround: true,
      teleport(p, o) { this.location = { ...p }; this.lastTeleport = o; },
      triggerEvent(ev) { this.events.push(ev); },
      isValid() { return this.valid; },
      applyDamage(n) { this.damage = (this.damage ?? 0) + n; return true; },
      applyKnockback() { this.knocked = (this.knocked ?? 0) + 1; },
      remove() { this.valid = false; const i = entities.indexOf(this); if (i >= 0) entities.splice(i, 1); },
      getDynamicProperty(k) { return this.props.get(k); },
      setDynamicProperty(k, v) { this.props.set(k, v); },
      applyImpulse(v) { this.vel = { x: this.vel.x + v.x, y: this.vel.y + v.y, z: this.vel.z + v.z }; this.impulses = (this.impulses ?? 0) + 1; },
      getVelocity() { return { ...this.vel }; },
      getComponent(c) {
        if (c === "minecraft:tameable") return { tame: (p) => (e.tamedBy = p.name) };
        if (c === "minecraft:rideable") return { getRiders: () => e.riders };
        if (c === "minecraft:projectile") return { shoot: (v) => (e.shot = v), owner: undefined };
        return undefined;
      },
    };
    return e;
  }
  const dim = {
    id: "minecraft:overworld",
    getBlock: (l) => block(l.x, l.y, l.z),
    spawnEntity(type, loc) { const e = makeEntity(type.split("<")[0], loc); entities.push(e); return e; },
    getEntities(q = {}) {
      return entities.filter((e) => e.valid && (!q.type || e.typeId === q.type)
        && (!q.families || q.families.some((f) => (familiesOf[e.typeId] ?? []).includes(f) || (f === "toy_fx" && ["toy:hoop", "toy:rope", "toy:yoyo", "toy:kite", "toy:balloon"].includes(e.typeId))))
        && (!q.location || Math.hypot(e.location.x - q.location.x, e.location.y - q.location.y, e.location.z - q.location.z) <= q.maxDistance));
    },
    spawnParticle(id, loc) { particles.push({ id, loc, tick }); },
    spawnItem(it, loc) { items.push({ id: it.typeId, amount: it.amount, loc }); },
    playSound(id, loc, o) { sounds.push({ id, loc, tick, pitch: o?.pitch }); },
  };
  const players = [];
  function makePlayer(name, x, y, z) {
    const slots = new Array(36).fill(undefined);
    const container = {
      size: 36,
      getItem: (i) => slots[i],
      setItem: (i, it) => { slots[i] = it; },
      addItem(it) { const i = slots.findIndex((s) => !s); if (i < 0) return it; slots[i] = it; return undefined; },
    };
    const p = {
      name, id: name, typeId: "minecraft:player", location: { x, y, z }, dimension: dim, isSneaking: false, selectedSlotIndex: 0,
      slots, effects: [], bars: [], messages: [], props: new Map(), knock: [], vel: { x: 0, y: 0, z: 0 }, isOnGround: true, valid: true,
      view: { x: 0, y: -0.3, z: 1 }, lookAt: null, mode: "survival",
      isValid() { return this.valid; },
      teleport(l) { this.location = { ...l }; this.teleports = (this.teleports ?? 0) + 1; },
      getComponent: (c) => (c === "minecraft:inventory" ? { container }
        : c === "minecraft:equippable" ? { getEquipment: (slot) => p.worn[slot], setEquipment: (slot, it) => { p.worn[slot] = it; return true; } }
        : undefined),
      worn: {},
      getViewDirection() { return this.view; },
      getHeadLocation() { return { x: this.location.x, y: this.location.y + 1.6, z: this.location.z }; },
      getRotation() { return { x: 0, y: 0 }; },
      getVelocity() { return { ...this.vel }; },
      getGameMode() { return this.mode; },
      addEffect(id, d, o) { this.effects.push({ id, d, tick }); },
      applyKnockback(a, b, h, v) { this.knock.push(v); },
      getBlockFromViewDirection() { const l = this.lookAt ?? { x: this.location.x, y: ground, z: this.location.z + 3 }; return { block: block(l.x, l.y, l.z) }; },
      onScreenDisplay: { setActionBar(t) { p.bars.push(t); }, setTitle(t) { p.titles = (p.titles ?? []).concat(t); } },
      sendMessage(m) { this.messages.push(m); },
      getDynamicProperty(k) { return this.props.get(k); },
      setDynamicProperty(k, v) { this.props.set(k, v); },
    };
    players.push(p);
    return p;
  }
  const world = {
    getDimension: () => dim,
    getPlayers: () => players.filter((p) => p.valid),
    getDynamicProperty: (k) => dyn.get(k),
    setDynamicProperty: (k, v) => dyn.set(k, v),
    getDay: () => day,
    afterEvents: { buttonPush: sub("buttonPush"), leverAction: sub("leverAction"), pressurePlatePush: sub("plate"),
      playerBreakBlock: sub("break"), itemUse: sub("itemUse"), playerSpawn: sub("spawn"),
      projectileHitEntity: sub("projectileHitEntity"), entityHitEntity: sub("entityHitEntity"), entityDie: sub("entityDie"),
      playerInteractWithBlock: sub("playerInteractWithBlock") },
    beforeEvents: { playerInteractWithEntity: sub("interact") },
  };
  const formAnswers = [];
  const forms = [];
  class ActionFormData {
    constructor() { this.buttons = []; forms.push(this); }
    title(t) { this.t = t; return this; }
    body(b) { this.b = b; return this; }
    button(text, icon) { this.buttons.push({ text, icon }); return this; }
    show() { const sel = formAnswers.shift(); return { then: (fn) => { fn(sel === undefined ? { canceled: true } : { canceled: false, selection: sel }); return { catch() {} }; } }; }
  }
  function run(n = 1) {
    for (let k = 0; k < n; k++) {
      tick++;
      for (const t of [...timers]) {
        if (t.at <= tick && timers.includes(t)) {
          if (t.once) timers.splice(timers.indexOf(t), 1); else t.at = tick + t.every;
          t.fn();
        }
      }
    }
  }
  return { world, system, ItemStack, ActionFormData, dim, blocks, states, K, typeAt, block, makePlayer, players, entities, sounds,
    particles, items, fire, run, familiesOf, formAnswers, forms, dyn, setDay: (d) => (day = d), setGround: (g) => (ground = g), get tick() { return tick; } };
}

function load(scriptPath, prelude = "") {
  const api = makeFake();
  let src = fs.readFileSync(scriptPath, "utf8").replace(/^import .*$/gm, "").replace(/^export const /gm, "const ");
  src = prelude.replace(/^export const /gm, "const ") + "\n" + src + "\nreturn _test;";
  const fn = new Function("world", "system", "ItemStack", "ActionFormData", src);
  const exports = fn(api.world, api.system, api.ItemStack, api.ActionFormData);
  return { api, exports };
}

let failures = 0;
function check(ok, msg) {
  console.log((ok ? "  ok  " : "  FAIL") + "  " + msg);
  if (!ok) failures++;
}
function done() {
  console.log(failures ? `\n${failures} FAILED` : "\nAll good.");
  process.exit(failures ? 1 : 0);
}
module.exports = { load, check, done };
