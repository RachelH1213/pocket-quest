// The arena's page.
//
// It decides nothing. The game (arena.py) sends commands -- show the lobby,
// play this round, ask for a word -- and this file colours, moves and makes
// noise. Every word here arrived from the game in the player's language, every
// number was worked out by arena_rules.py, and every creature arrives already
// drawn, one letter to a pixel. See arena_web.py for how the two talk.
"use strict";

// ------------------------------------------------------------ small tools
const $ = id => document.getElementById(id);
const stageEl = $("stage"), scene = $("scene"), hud = $("hud"), fx = $("fx"), ticker = $("ticker"), panel = $("panel");
const sayBox = $("say"), keys = $("keys"), track = $("track");
const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches, tempo = calm ? .15 : 1;
const pause = ms => new Promise(done => setTimeout(done, ms));     // real time: paper, the network
const sleep = ms => pause(ms * tempo);                             // stage time: shorter for somebody who asked for less motion
const rand = (a, b) => a + Math.random() * (b - a);
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
// Carry on when the animation ends -- and carry on anyway if the page is in
// the background and animations are not running, so nothing can get stuck.
const anim = (node, frames, ms, more = {}) => {
  const span = Math.max(1, ms * tempo);
  const moving = node.animate(frames, Object.assign({ duration: span, easing: "ease-out" }, more)).finished.catch(() => {});
  return Promise.race([moving, new Promise(done => setTimeout(done, span + (more.delay || 0) + 80))]);
};
const boxOf = node => {
  const s = stageEl.getBoundingClientRect(), r = node.getBoundingClientRect();
  return { x: r.left - s.left + r.width / 2, y: r.top - s.top + r.height / 2, w: r.width, h: r.height };
};
const STAR = "polygon(" + Array.from({ length: 20 }, (_, i) => {
  const r = i % 2 ? 27 : 50, t = i * Math.PI / 10;
  return `${(50 + r * Math.sin(t)).toFixed(1)}% ${(50 - r * Math.cos(t)).toFixed(1)}%`;
}).join(",") + ")";

let W = { elements: {}, ranks: [] };      // the few words the page says on its own; the game sends them
let RUN = "", LAST = 0, ART = [];

// ------------------------------------------------------------ sound: a few synthesised beeps, no files
const sfx = (() => {
  let ctx = null, on = true;
  const tone = (from, to, ms, type = "square", vol = .08, delay = 0) => {
    if (!on) return;
    try {
      ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
      if (ctx.state === "suspended") ctx.resume();
      const t = ctx.currentTime + delay / 1000, o = ctx.createOscillator(), g = ctx.createGain();
      o.type = type;
      o.frequency.setValueAtTime(from, t);
      o.frequency.exponentialRampToValueAtTime(Math.max(20, to), t + ms / 1000);
      g.gain.setValueAtTime(vol, t);
      g.gain.exponentialRampToValueAtTime(.0001, t + ms / 1000);
      o.connect(g); g.connect(ctx.destination);
      o.start(t); o.stop(t + ms / 1000 + .02);
    } catch (e) { on = false; }
  };
  return {
    get on() { return on; },
    toggle() { on = !on; return on; },
    tick: () => tone(700, 900, 45, "square", .035),
    swing: () => tone(300, 760, 120, "triangle", .06),
    hit: () => { tone(190, 50, 160, "square", .11); tone(90, 40, 200, "sawtooth", .07); },
    block: () => { tone(1250, 950, 90, "triangle", .1); tone(1850, 1500, 130, "triangle", .06, 40); },
    charge: () => tone(260, 820, 360, "sine", .09),
    heal: () => { tone(520, 520, 90, "sine", .08); tone(780, 780, 140, "sine", .08, 90); },
    special: () => [330, 440, 554, 660, 880].forEach((f, i) => tone(f, f, 90, "sawtooth", .055, i * 65)),
    ko: () => tone(420, 40, 620, "sawtooth", .1),
    win: () => [523, 659, 784, 1047, 1319].forEach((f, i) => tone(f, f, 150, "square", .065, i * 110)),
    hatch: () => { tone(200, 1000, 300, "triangle", .08); tone(1200, 1600, 160, "sine", .06, 280); },
    crack: () => tone(900, 300, 60, "square", .05),
    pop: () => tone(500, 1100, 110, "sine", .08),
    alarm: () => [0, 180].forEach(d => tone(620, 480, 150, "square", .06, d)),
  };
})();

// ------------------------------------------------------------ a creature, coloured in
// The drawing is Python's (creature.py): one letter for every pixel of a
// 96-by-96 square, saying what that pixel is. The element picks the colours,
// and a pale edge goes round the outside so it reads as a sticker.
const SIDE = 96;
const TINT = { fire: ["#ffa07f", "#ec6a45", "#ffdccd"], water: ["#93d2f6", "#4f9fd8", "#d9effc"], grass: ["#a9df8c", "#5fb04a", "#def4d2"] };
const SHINY = { fire: ["#ffa3d3", "#e0559c", "#ffe2f1"], water: ["#bcaaff", "#7d63e0", "#e9e2ff"], grass: ["#84e5d2", "#2fae98", "#d5f8f0"] };
const rgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
const HALO = [255, 253, 246];
function spriteOf(view, blink) {
  const letters = blink ? view.blink : view.pixels;
  const [body, pattern, belly] = (view.shiny ? SHINY : TINT)[view.element].map(rgb);
  //              ink             gold             accent           white            blush
  const colour = { k: [43, 35, 32], g: [255, 201, 60], a: [255, 93, 143], w: [255, 255, 255], r: [255, 122, 150], p: pattern, l: belly, b: body };
  const c = document.createElement("canvas");
  c.width = SIDE; c.height = SIDE;
  const ctx = c.getContext("2d"), data = ctx.createImageData(SIDE, SIDE), d = data.data;
  for (let y = 0; y < SIDE; y++) for (let x = 0; x < SIDE; x++) {
    const i = y * SIDE + x;
    let col = colour[letters[i]];
    if (!col) {
      let near = false;
      for (let dy = -2; dy <= 2 && !near; dy++) for (let dx = -2; dx <= 2; dx++) {
        const xx = x + dx, yy = y + dy;
        if (dx * dx + dy * dy <= 5 && xx >= 0 && yy >= 0 && xx < SIDE && yy < SIDE && letters[yy * SIDE + xx] !== ".") { near = true; break; }
      }
      if (near) col = HALO;
    }
    if (col) { const k = i * 4; d[k] = col[0]; d[k + 1] = col[1]; d[k + 2] = col[2]; d[k + 3] = 255; }
  }
  ctx.putImageData(data, 0, 0);
  c.setAttribute("role", "img"); c.setAttribute("aria-label", view.name);
  return c;
}
function actorOf(view, cls) {
  const a = el("div", "actor " + cls), bob = el("div", "bob"), body = el("div", "body");
  const open = spriteOf(view, false), shut = spriteOf(view, true);
  shut.className = "shut"; shut.setAttribute("aria-hidden", "true"); shut.removeAttribute("role");
  shut.style.animationDelay = -rand(0, 4) + "s"; bob.style.animationDelay = -rand(0, 2) + "s";
  body.append(open, shut); bob.appendChild(body);
  a.append(el("div", "shadow"), el("div", "aura"), bob, el("div", "shield"), el("div", "badge"));
  if (view.shiny) a.classList.add("shiny");
  // Where the creature starts and stops inside its square. A bubble or a
  // floating number has to sit on its head, and a small one's head is low.
  a.spanTop = view.span[0]; a.spanBot = view.span[1];
  a.style.setProperty("--top", a.spanTop * 100 + "%");
  a.style.setProperty("--mid", (a.spanTop + a.spanBot) * 50 + "%");
  return a;
}
const elementChip = (element, text) => el("span", "el " + element, text == null ? W.elements[element] : text);

// ------------------------------------------------------------ the small things laid over the stage
function tick(text, cls = "") { ticker.appendChild(el("div", cls, text)); while (ticker.children.length > 3) ticker.firstChild.remove(); }
function say(text, hot) { sayBox.textContent = text || ""; sayBox.classList.toggle("hot", !!hot && !!text); }
function float(x, y, text, cls = "") {
  const n = el("div", "float " + cls, text);
  n.style.left = x + rand(-10, 10) + "px"; n.style.top = y + "px"; fx.appendChild(n);
  anim(n, [{ transform: "translate(-50%, 0) scale(.4)", opacity: 0 }, { transform: "translate(-50%, -18px) scale(1.3)", opacity: 1, offset: .22 },
    { transform: "translate(-50%, -30px) scale(1)", opacity: 1, offset: .72 }, { transform: "translate(-50%, -58px) scale(1)", opacity: 0 }], 1000).then(() => n.remove());
}
function burst(x, y, color = "#ff6b4a", scale = 1) {
  const n = el("div", "burst"), back = el("i"), front = el("b");
  back.style.clipPath = STAR; front.style.clipPath = STAR; front.style.background = color;
  n.append(back, front); n.style.left = x + "px"; n.style.top = y + "px"; fx.appendChild(n);
  anim(n, [{ transform: "scale(.2) rotate(-20deg)", opacity: 1 }, { transform: `scale(${1.15 * scale}) rotate(8deg)`, opacity: 1, offset: .45 },
    { transform: `scale(${1.3 * scale}) rotate(20deg)`, opacity: 0 }], 380).then(() => n.remove());
}
// A handful of small pieces. mode: "in" gathers them, "out" throws them, "up" floats them.
function bits(x, y, cls, count, mode, reach = 80) {
  for (let i = 0; i < count; i++) {
    const n = el("i", "bit " + cls, cls === "star" ? "✦" : null), t = i / count * Math.PI * 2 + rand(-.3, .3);
    const dx = Math.cos(t) * reach * rand(.7, 1.2), dy = Math.sin(t) * reach * rand(.7, 1.2), spin = rand(-200, 200);
    n.style.left = x + "px"; n.style.top = y + "px"; fx.appendChild(n);
    const frames = mode === "in"
      ? [{ transform: `translate(${dx}px, ${dy}px) rotate(0deg)`, opacity: 0 }, { opacity: 1, offset: .3 }, { transform: `translate(0, 0) rotate(${spin}deg) scale(.3)`, opacity: 0 }]
      : mode === "up"
        ? [{ transform: `translate(${dx * .6}px, 30px)`, opacity: 0 }, { opacity: 1, offset: .3 }, { transform: `translate(${dx * .6}px, ${-reach}px) rotate(${spin}deg)`, opacity: 0 }]
        : [{ transform: "translate(0, 0) scale(.6)", opacity: 1 }, { transform: `translate(${dx}px, ${dy - 20}px) rotate(${spin}deg)`, opacity: 1, offset: .6 }, { transform: `translate(${dx * 1.2}px, ${dy + 30}px) rotate(${spin * 1.4}deg)`, opacity: 0 }];
    anim(n, frames, 620, { delay: i * 25 * tempo }).then(() => n.remove());
  }
}
function confetti(count) {
  const colors = ["#ff6b4a", "#ffc93c", "#8fe0c0", "#b9a2ff", "#ff9ab5", "#93d2f6"];
  for (let i = 0; i < count; i++) {
    const n = el("i", "confetti");
    n.style.left = rand(2, 98) + "%"; n.style.background = colors[i % colors.length];
    fx.appendChild(n);
    anim(n, [{ transform: "translateY(0) rotate(0deg)" }, { transform: `translate(${rand(-60, 60)}px, ${stageEl.clientHeight + 40}px) rotate(${rand(300, 900)}deg)` }],
      rand(1400, 2600), { delay: rand(0, 700) * tempo, easing: "ease-in" }).then(() => n.remove());
  }
}
// The picture behind the stage, if somebody has made one (docs/ART.md).
function backdrop(which) {
  const name = ART.find(file => file.startsWith("stage-" + which + "."));
  stageEl.classList.toggle("art", !!name);
  stageEl.style.backgroundImage = name ? `url("art/${name}")` : "";
}
function clearStage() {
  scene.replaceChildren(); hud.replaceChildren(); fx.replaceChildren(); ticker.replaceChildren();
  stageEl.classList.remove("shrink", "lobby");
}

// ------------------------------------------------------------ buttons
// The four moves each have a picture eight pixels square, written out here
// one row to a string and drawn three screen pixels to a pixel, in the
// colour of the words beside it.
const ICON = {
  charge: ["...##...", "...##...", "..####..", "########", "########", "..####..", "...##...", "...##..."],
  guard: ["########", "#......#", "#..##..#", "#..##..#", "#......#", ".#....#.", "..#..#..", "...##..."],
  strike: [".....###", "....####", "...####.", "#.####..", "#####...", ".###....", "####....", "#..##..."],
  special: ["...##...", "...##...", "########", ".######.", "..####..", ".######.", ".##..##.", "##....##"],
};
function icon(name) {
  const dots = ICON[name].flatMap((row, y) => [...row].map((dot, x) => dot === "#" ? `<rect x="${x}" y="${y}" width="1" height="1"/>` : ""));
  const holder = el("span");
  holder.innerHTML = `<svg viewBox="0 0 8 8" shape-rendering="crispEdges" fill="currentColor" aria-hidden="true">${dots.join("")}</svg>`;
  return holder.firstChild;
}
const ACT_CLS = { charge: "charge", guard: "guard", strike: "attack", special: "special" };
function choose(options, layout = "") {
  return new Promise(done => {
    keys.className = layout; keys.replaceChildren();
    options.forEach((o, i) => {
      const b = el("button", "key " + (o.cls || "")), top = el("b");
      b.type = "button"; b.disabled = !!o.off;
      if (o.icon) top.appendChild(icon(o.icon));
      top.append(o.label); b.appendChild(top);
      if (o.note) b.appendChild(el("small", "", o.note));
      // A pressed button stays where it is and goes grey, so the stage above it does not jump.
      b.addEventListener("click", () => { closePeek(); sfx.tick(); for (const k of keys.children) k.disabled = true; b.classList.add("picked"); done({ pick: i }); });
      keys.appendChild(b);
    });
  });
}
function askWord(placeholder, button) {
  return new Promise(done => {
    keys.className = "ask"; keys.replaceChildren();
    const box = el("input"), b = el("button", "key go");
    box.id = "word"; box.type = "text"; box.maxLength = 16; box.autocomplete = "off"; box.spellcheck = false;
    box.placeholder = placeholder; box.setAttribute("aria-label", placeholder);
    b.type = "button"; b.appendChild(el("b", "", button));
    const go = () => { closePeek(); sfx.tick(); box.disabled = true; b.disabled = true; done({ text: box.value }); };
    b.addEventListener("click", go);
    // With a Chinese input method, Enter is choosing a character, not sending the word.
    box.addEventListener("keydown", e => { if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229) go(); });
    keys.append(box, b);
    box.focus({ preventScroll: true });
  });
}
// The stand has a keyboard and may have no mouse: 1 to 4 are the buttons,
// Enter is the button when there is only one, and ! starts over.
document.addEventListener("keydown", e => {
  const on = e.target && e.target.tagName;
  if (on === "INPUT") return;
  if (e.key === "!") { startOver(); return; }
  if (on === "BUTTON") return;                // Enter on a focused button is that button's
  const live = [...keys.querySelectorAll("button.key")];
  const n = "1234".indexOf(e.key);
  if (n >= 0 && live[n] && !live[n].disabled) { live[n].click(); return; }
  if (e.key === "Enter" && live.length === 1 && !live[0].disabled) { e.preventDefault(); live[0].click(); }
});

// ------------------------------------------------------------ cards and the panels that pop up
function showPanel(node, where = "") {
  panel.replaceChildren(node); panel.hidden = false; panel.onclick = null; panel.className = where; delete panel.dataset.peek;
  anim(node, [{ transform: "translateY(30px) scale(.9)", opacity: 0 }, { transform: "none", opacity: 1 }], 260, { easing: "cubic-bezier(.3, 1.5, .5, 1)" });
}
function hidePanel() { panel.hidden = true; panel.replaceChildren(); panel.onclick = null; delete panel.dataset.peek; }
function closePeek() { if (panel.dataset.peek) hidePanel(); }
// A panel is described by the game and built here: a title, two portraits
// facing each other, one portrait with a name and chips, numbers, paragraphs,
// a list. Any of them may be missing.
function panelNode(spec) {
  const c = el("div", "card");
  if (spec.title) c.appendChild(el("h2", "", spec.title));
  if (spec.versus) {
    const vs = el("div", "vs");
    spec.versus.forEach((view, i) => { if (i) vs.appendChild(el("h2", "", "VS")); const pic = el("div", "pic"); pic.appendChild(spriteOf(view, false)); vs.appendChild(pic); });
    c.appendChild(vs);
  }
  const chips = el("div", "chips");
  for (const chip of spec.chips || []) chips.appendChild(chip.element ? elementChip(chip.element, chip.text) : el("span", "chip " + (chip.kind || ""), chip.text));
  if (spec.portrait || spec.name) {
    const head = el("div", "head"), side = el("div");
    if (spec.portrait) { const pic = el("div", "pic"); pic.appendChild(spriteOf(spec.portrait, false)); head.appendChild(pic); }
    if (spec.over) side.appendChild(el("div", "soft", spec.over));
    if (spec.name) side.appendChild(el("div", "name", spec.name));
    if (chips.children.length) side.appendChild(chips);
    head.appendChild(side); c.appendChild(head);
  } else if (chips.children.length) { chips.classList.add("mid"); c.appendChild(chips); }
  if (spec.stats) {
    const stats = el("div", "stats");
    for (const [value, label] of spec.stats) { const d = el("div"); d.append(el("b", "", value), label); stats.appendChild(d); }
    c.appendChild(stats);
  }
  for (const para of spec.paras || []) {
    const p = el("p", para.soft ? "soft" : "");
    if (para.bold) p.append(el("b", "", para.bold));
    p.append(para.text || ""); c.appendChild(p);
  }
  if (spec.list && spec.list.length) { const list = el("ul"); for (const item of spec.list) list.appendChild(el("li", "", item)); c.appendChild(list); }
  return c;
}
// Looking at somebody's card: only when nothing else is in the way.
function inspect(spec) {
  if (!panel.hidden || !spec) return;
  const node = panelNode(spec), close = el("button", "mini close", W.close);
  close.type = "button"; node.prepend(close);
  showPanel(node); panel.dataset.peek = "1";
  close.addEventListener("click", hidePanel);
  panel.onclick = e => { if (e.target === panel) hidePanel(); };
}
function peekable(node, view) {
  node.tabIndex = 0; node.setAttribute("role", "button"); node.setAttribute("aria-label", `${W.look_at} ${view.name}`);
  node.addEventListener("click", () => inspect(view.panel));
  node.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); inspect(view.panel); } });
}

// The music is in music.js. If that file is missing the game is silent
// between its sound effects and otherwise the same.
const HAS_MUSIC = typeof music !== "undefined";
const tunes = HAS_MUSIC ? music : { play() {}, stop() {}, hurry() {}, set() {} };
// Which place is being fought for: 0 is first place, and has its own music.
let SEAT = null;

// ------------------------------------------------------------ the fight: two creatures facing each other
const MAX_QI = 3;
const arena = {
  parts: {}, state: {},
  open(me, foe, still) {
    clearStage(); backdrop("fight");
    tunes.hurry(false); tunes.play(SEAT === 0 ? "boss" : "battle");
    this.dimmer = el("div", "dim"); this.banner = el("div", "banner"); fx.append(this.dimmer, this.banner);
    const make = (view, side) => {
      const plate = el("div", "plate " + side), nm = el("div", "nm"), bar = el("div", "bar"), fill = el("i"), row = el("div", "row");
      const hp = el("span"), pips = el("span", "pips"), tag = el("span", "tag", W.poisoned);
      nm.append(el("span", "who", side === "me" ? W.you : W.champion), el("b", "", view.name), elementChip(view.card.element));
      bar.appendChild(fill); tag.hidden = true; row.append(hp, tag, pips);
      plate.append(nm, bar, row, el("div", "traits", view.traits));
      peekable(plate, view);
      hud.appendChild(plate);
      const actor = actorOf(view.card, side); scene.appendChild(actor);
      return { side, fill, hp, pips, tag, actor, body: actor.querySelector(".body"), shield: actor.querySelector(".shield"), badge: actor.querySelector(".badge"), dir: side === "me" ? 1 : -1, element: view.card.element };
    };
    this.parts = { me: make(me, "me"), foe: make(foe, "foe") };
    this.state = { me: {}, foe: {} };
    this.bubble = el("div", "bubble"); this.bubble.hidden = true;
    this.parts.foe.actor.appendChild(this.bubble);
    this.sync(me, foe);
    if (still) return Promise.resolve();
    return Promise.all(Object.values(this.parts).map(p =>
      anim(p.actor, [{ transform: `translateX(${-170 * p.dir}%)` }, { transform: "none" }], 460, { easing: "cubic-bezier(.3, 1.4, .5, 1)" })));
  },
  other: side => side === "me" ? "foe" : "me",
  head(side) { const a = this.parts[side].actor, b = boxOf(a); return [b.x, b.y - b.h / 2 + b.h * a.spanTop - 8]; },
  mid(side) { const a = this.parts[side].actor, b = boxOf(a); return [b.x, b.y - b.h / 2 + b.h * (a.spanTop + a.spanBot) / 2]; },
  paint(side) {
    const p = this.parts[side], s = this.state[side], hp = Math.max(0, s.hp), part = hp / s.max;
    p.fill.style.transform = `scaleX(${Math.min(1, part)})`;
    p.fill.className = part <= .35 ? "low" : part <= .65 ? "mid" : "";
    p.hp.textContent = `${W.hp} ${hp}/${s.max}`;
    p.pips.replaceChildren(...Array.from({ length: MAX_QI }, (_, i) => el("span", i < s.qi ? "on" : "")));
    p.tag.hidden = !s.poisoned;
    p.actor.classList.toggle("full", s.qi >= MAX_QI && hp > 0);
    p.actor.classList.toggle("low", part <= .35 && hp > 0);
    p.actor.classList.toggle("sick", s.poisoned && hp > 0);
  },
  // What the game says is true now. The steps of a round move the bars one at
  // a time and arrive at the same numbers; this is the game having the last word.
  sync(me, foe) {
    for (const [side, view] of [["me", me], ["foe", foe]]) {
      Object.assign(this.state[side], { hp: view.hp, max: view.max, qi: view.qi, poisoned: view.poisoned });
      this.paint(side);
    }
  },
  qi(side, step) { this.state[side].qi = step.qi[side]; this.paint(side); },
  intent(text) {
    this.bubble.textContent = text; this.bubble.hidden = !text;
    if (text) { sfx.pop(); anim(this.bubble, [{ transform: "translateX(-50%) scale(.4)" }, { transform: "translateX(-50%) scale(1.15)" }, { transform: "translateX(-50%) scale(1)" }], 280); }
  },
  say(side, text, cls) { const [x, y] = this.head(side); float(x, y, text, cls); },
  async hurt(side, dmg, o = {}) {
    const p = this.parts[side], [x, y] = this.mid(side), scale = o.scale || 1;
    this.state[side].hp -= dmg; this.paint(side);
    this.say(side, "-" + dmg);
    if (o.edge) setTimeout(() => this.say(side, W.float_edge, "note"), 160 * tempo);
    burst(x, y, o.color || "#ff6b4a", scale);
    if (o.by) bits(x, y, o.by, 7, "out");
    sfx.hit();
    if (scale >= 1) anim(stageEl, [{ transform: "none" }, { transform: `translate(${5 * scale}px, ${-3 * scale}px)` }, { transform: `translate(${-4 * scale}px, ${3 * scale}px)` }, { transform: "none" }], 220);
    const k = 7 * scale * -p.dir, white = "brightness(0) invert(1)";
    await anim(p.body, [{ transform: "none", filter: "none" }, { transform: `translateX(${k}%) rotate(${k}deg)`, filter: white }, { transform: `translateX(${-k * .6}%)`, filter: "none" },
      { transform: `translateX(${k * .4}%)`, filter: white }, { transform: "none", filter: "none" }], 380);
  },
  async mend(side, n) {
    const [x, y] = this.mid(side), s = this.state[side];
    s.hp = Math.min(s.max, s.hp + n); this.paint(side);
    this.say(side, "+" + n, "heal"); bits(x, y, "green", 7, "up"); sfx.heal();
    await anim(this.parts[side].body, [{ transform: "none" }, { transform: "translateY(-12%) scale(.96, 1.06)" }, { transform: "none" }], 460);
  },
  async block(side, word, step) {
    const p = this.parts[side], [x, y] = this.mid(side);
    this.say(side, word, "note"); sfx.block();
    await anim(p.shield, [{ transform: "scale(1)" }, { transform: "scale(1.25)" }, { transform: "scale(.95)" }, { transform: "scale(1)" }], 300);
    if (step && step.gain) { bits(x, y, "gold", 5, "in", 60); this.qi(side, step); this.say(side, W.float_qi, "qi"); sfx.pop(); }
  },
  // Run across, hand the moment of contact to `impact`, run back. `half`: both
  // are running, and they meet in the middle.
  async lunge(side, impact, half) {
    const p = this.parts[side], a = boxOf(p.actor), t = boxOf(this.parts[this.other(side)].actor);
    const d = half ? (t.x - a.x) / 2 - p.dir * a.w * .3 : t.x - a.x - p.dir * a.w * .6;
    p.actor.style.zIndex = 2;
    anim(p.body, [{ transform: "scale(1)" }, { transform: "scale(1.15, .85)", offset: .14 }, { transform: "scale(.9, 1.1)", offset: .4 }, { transform: "scale(1)" }], 640);
    const going = anim(p.actor, [{ transform: "none" }, { transform: `translateX(${-18 * p.dir}px)`, offset: .16 }, { transform: `translateX(${d}px)`, offset: .42 },
      { transform: `translateX(${d}px)`, offset: .56 }, { transform: "none" }], 640, { easing: "ease-in-out" });
    await sleep(640 * .42);
    await Promise.all([impact(), going]);
    p.actor.style.zIndex = "";
  },
  async charge(side, step) {
    const [x, y] = this.mid(side);
    sfx.charge(); bits(x, y, "gold", 8, "in");
    await anim(this.parts[side].body, [{ transform: "scale(1)" }, { transform: "scale(1.12, .9)" }, { transform: "scale(.94, 1.1)" }, { transform: "scale(1)" }], 560);
    this.qi(side, step); this.say(side, W.float_qi, "qi");
    anim(this.parts[side].pips, [{ transform: "scale(1.6)" }, { transform: "scale(1)" }], 260);
  },
  async shout(text, dim = true) {
    this.banner.textContent = text;
    if (dim) anim(this.dimmer, [{ opacity: 0 }, { opacity: 1, offset: .2 }, { opacity: 1, offset: .8 }, { opacity: 0 }], 820);
    await anim(this.banner, [{ opacity: 0, transform: "translateX(-40%) rotate(-3deg)" }, { opacity: 1, transform: "translateX(0) rotate(-3deg)", offset: .2 },
      { opacity: 1, transform: "translateX(0) rotate(-3deg)", offset: .8 }, { opacity: 0, transform: "translateX(40%) rotate(-3deg)" }], 820);
  },
  async beam(side) {                         // pierce: one line, from this end to that
    const p = this.parts[side], [x, y] = this.mid(side), [x2] = this.mid(this.other(side)), n = el("div", "beam");
    n.style.left = Math.min(x, x2) + "px"; n.style.top = y + "px"; n.style.width = Math.abs(x2 - x) + 30 + "px";
    n.style.transformOrigin = p.dir > 0 ? "left" : "right"; fx.appendChild(n);
    await anim(n, [{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], 170, { easing: "ease-in" });
    anim(n, [{ opacity: 1 }, { opacity: 0 }], 280).then(() => n.remove());
  },
  // One step of a round, as arena_rules.resolve wrote it down.
  async play(step) {
    const me = step.who, foe = this.other(me), kind = this.parts[me].element;
    if (step.kind === "guard") return sleep(160);
    if (step.kind === "charge") return this.charge(me, step);
    if (step.kind === "poison") { const [x, y] = this.mid(me); bits(x, y, "purple", 5, "up"); return this.hurt(me, step.dmg, { scale: .6, color: "#9a5be0" }); }
    if (step.kind === "strike") {
      sfx.swing();
      await this.lunge(me, async () => {
        if (step.blocked) { await this.block(foe, W.float_blocked, step); if (step.back) await this.hurt(me, step.back, { scale: .6 }); }
        else if (step.reflected) { await this.block(foe, W.float_bounced); await this.hurt(me, step.dmg, { by: kind }); }
        else await this.hurt(foe, step.dmg, { by: kind, edge: step.edge });
      });
      return this.qi(me, step);
    }
    this.qi(me, step); sfx.special();
    await this.shout(`【${step.label}】`);
    if (step.special === "mirror") { if (step.wasted) { this.say(me, W.float_no_target, "note"); await sleep(420); } return; }
    if (step.special === "heal") { if (step.heal) return this.mend(me, step.heal); this.say(me, W.float_full, "note"); return sleep(420); }
    if (step.special === "venom") {
      const victim = step.poison, [x, y] = this.mid(victim);
      if (step.mirrored) await this.block(foe, W.float_bounced);
      this.state[victim].poisoned = true;
      bits(x, y, "purple", 9, "up"); this.say(victim, W.float_poisoned, "note"); this.paint(victim);
      return sleep(520);
    }
    const target = step.mirrored ? me : foe;
    const land = async () => {
      if (step.mirrored) await this.block(foe, W.float_bounced);
      else if (step.guarded) await this.block(foe, step.special === "pierce" ? W.float_pierced : W.float_halved);
      await this.hurt(target, step.dmg, { scale: 1.5, by: kind, edge: step.edge && !step.mirrored });
    };
    if (step.special === "pierce") { sfx.swing(); await this.beam(me); await land(); }
    else if (step.special === "drain") {
      await land();
      if (step.heal) { const [x, y] = this.mid(me); bits(x, y, "red", 8, "in"); await this.mend(me, step.heal); }
    } else { sfx.swing(); await this.lunge(me, land); }
  },
  async clash(a, b) {                        // both struck: both run, and meet in the middle
    sfx.swing();
    await Promise.all([
      this.lunge(a.who, () => this.hurt(b.who, a.dmg, { by: this.parts[a.who].element, edge: a.edge }), true),
      this.lunge(b.who, () => this.hurt(a.who, b.dmg, { by: this.parts[b.who].element, edge: b.edge }), true),
    ]);
    this.qi(a.who, a); this.qi(b.who, b);
  },
  // Both moves are shown first, then the steps play in the order the rules settled them.
  async round(c) {
    this.intent("");
    for (const side of ["me", "foe"]) {
      const act = c.acts[side], p = this.parts[side];
      p.badge.textContent = act.label; p.badge.classList.add("on");
      if (act.act === "guard") p.shield.classList.add("on");
      if (act.mirror) p.shield.classList.add("on", "mirror");
    }
    sfx.tick(); await sleep(520);
    const show = step => step.lines.forEach(text => tick(text));
    const plain = c.steps.filter(step => step.kind === "strike" && !step.blocked && !step.reflected);
    if (plain.length === 2) { plain.forEach(show); await this.clash(plain[0], plain[1]); }
    for (const step of c.steps) {
      if (plain.length === 2 && plain.includes(step)) continue;
      show(step); await this.play(step); await sleep(140);
    }
    for (const p of Object.values(this.parts)) { p.badge.classList.remove("on"); p.shield.classList.remove("on", "mirror"); }
    this.sync(c.me, c.foe);
    if (c.verdict.text) tick(c.verdict.text, c.verdict.mood);
  },
  async squeeze(c) {
    if (c.first) { sfx.alarm(); await this.shout(c.banner, false); }
    stageEl.classList.add("shrink"); tunes.hurry(true);
    tick(c.line, "bad");
    await Promise.all(["me", "foe"].map(side => this.hurt(side, c.amount, { scale: .6 })));
    this.sync(c.me, c.foe);
  },
  async finish(c) {
    this.sync(c.me, c.foe);
    const down = ["me", "foe"].filter(side => this.state[side].hp <= 0), up = ["me", "foe"].find(side => this.state[side].hp > 0);
    this.intent(""); sfx.ko(); tunes.stop(); tunes.hurry(false);   // the music stops dead on the blow, as it should
    if (c.line) tick(c.line, "bad");
    await Promise.all(down.map(side => {
      const p = this.parts[side], [x, y] = this.head(side);
      p.actor.querySelector(".shadow").style.opacity = 0;      // the shadow does not fall over with it
      bits(x, y, "star", 5, "out", 50);
      return anim(p.actor, [{ transform: "none", opacity: 1 }, { transform: `translateY(-14%) rotate(${-40 * p.dir}deg)`, opacity: 1, offset: .3 },
        { transform: `translateY(10%) rotate(${-95 * p.dir}deg)`, opacity: 1, offset: .7 }, { transform: `translateY(10%) rotate(${-95 * p.dir}deg)`, opacity: .35 }], 760, { fill: "forwards" });
    }));
    if (up) anim(this.parts[up].actor, [{ transform: "none" }, { transform: "translateY(-22%)" }, { transform: "none" }, { transform: "translateY(-12%)" }, { transform: "none" }], 760);
    if (c.won) { confetti(26); if (!HAS_MUSIC) sfx.win(); }
    tunes.play(!c.won ? "defeat" : SEAT === 0 ? "champion" : "victory");
    await this.shout(c.banner, false);
    await sleep(350);
  },
};

// ------------------------------------------------------------ the ladder
function drawTrack(now) {
  track.replaceChildren();
  if (now == null) return;
  [2, 1, 0].forEach((k, i) => {
    if (i) track.appendChild(el("i", "", "›"));
    track.appendChild(el("span", k > now ? "done" : k === now ? "now" : "", (k > now ? "✓ " : "") + W.ranks[k]));
  });
}
// How many pixels wide the pictures of the towers are: see tools/art.py.
const TOWER_WIDE = 104;
// The podium: the three on the ladder standing on it. `next` is the one about
// to be fought, `drop` the one that has just climbed up.
function drawLobby(c, still) {
  clearStage(); stageEl.classList.add("lobby"); backdrop("lobby");
  scene.appendChild(el("div", "title", W.arena));
  const wheel = el("div", "wheel");
  ["fire", "grass", "water", "fire"].forEach((e, i) => { if (i) wheel.append(W.beats); wheel.appendChild(elementChip(e)); });
  scene.appendChild(wheel);
  const spots = [[50, "p1", .38], [19, "p2", .29], [81, "p3", .2]];
  c.seats.forEach((seat, i) => {
    const [left, cls, tall] = spots[i], p = el("div", `podium ${cls}` + (i === c.next ? " next" : "")), block = el("div", "block"), sub = el("div", "sub");
    const actor = actorOf(seat.card, ""), sign = el("div", "sign"), head = el("div", "head");
    // In whole pixels: a pixel font drawn between two pixels is a smudge.
    p.style.left = Math.round(stageEl.clientWidth * left / 100) + "px";
    sub.append(elementChip(seat.card.element), el("span", "", seat.sub));
    head.append(el("div", "rank", String(i + 1)), el("div", "nm", seat.card.name));
    sign.append(head, sub);
    // Each place stands on a tower if there is a picture of one (art/podium-1,
    // -2, -3: see docs/ART.md), and on a plain drawn block if there is not.
    const tower = ART.find(file => file.startsWith(`podium-${i + 1}.`));
    if (tower) {
      const picture = el("img"); picture.src = "art/" + tower; picture.alt = "";
      block.classList.add("tower"); block.appendChild(picture);
      // A tower is as tall as it is wide, more or less, so on a wide low
      // screen its width is held back by the height there is to stand in.
      // And it is drawn at a whole number of times its own size, so every
      // one of its pixels is the same size on the screen.
      const times = Math.max(1, Math.floor(Math.min(stageEl.clientWidth * .3, stageEl.clientHeight * .4) / TOWER_WIDE));
      const wide = TOWER_WIDE * times;
      p.style.width = wide + "px"; p.style.marginLeft = -wide / 2 + "px";
      // The ribbon hangs just under the battlements, on a whole pixel.
      sign.style.marginTop = Math.round(wide * .27 / 3) * 3 + "px";
      // Its feet go down between the battlements: a creature does not fill
      // its square, so the empty part under it is taken off.
      actor.style.marginBottom = `calc(var(--s) * ${-(1 - actor.spanBot + .045).toFixed(3)})`;
    } else block.style.minHeight = Math.max(78, stageEl.clientHeight * tall) + "px";
    block.appendChild(sign);
    p.append(actor, block);
    if (i === c.next) p.appendChild(el("div", "arrow", W.fight_it_first));
    peekable(p, { name: seat.card.name, panel: seat.panel });
    scene.appendChild(p);
    if (i === c.drop && !still) anim(actor, [{ transform: "translateY(-260%)" }, { transform: "translateY(0)", offset: .55 }, { transform: "translateY(-18%)", offset: .75 }, { transform: "none" }], 900, { easing: "ease-in" });
  });
}
// The egg is drawn the way the creatures are: a few big square pixels, an
// outline, three spots and a shadow down one side.
function eggPicture() {
  const across = 20, down = 26, middle = 15.5, c = document.createElement("canvas");
  c.width = across; c.height = down;
  const ctx = c.getContext("2d");
  const inside = (x, y) => {
    const dy = y + .5 - middle, t = dy / (dy < 0 ? middle - .5 : down - middle - .5);
    if (x < 0 || x >= across || Math.abs(t) > 1) return false;
    return Math.abs(x + .5 - across / 2) <= (across / 2 - .5) * Math.sqrt(1 - t * t) * (dy < 0 ? 1 - .28 * t * t : 1);
  };
  const spots = [[6.5, 9, 2.4, "#ff9ab5"], [13, 14.5, 2.9, "#8fdcc0"], [7.5, 20, 2.1, "#ffc93c"]];
  for (let y = 0; y < down; y++) for (let x = 0; x < across; x++) {
    if (!inside(x, y)) continue;
    const edge = !(inside(x - 1, y) && inside(x + 1, y) && inside(x, y - 1) && inside(x, y + 1));
    const spot = spots.find(([sx, sy, r]) => (x + .5 - sx) ** 2 + (y + .5 - sy) ** 2 <= r * r);
    ctx.fillStyle = edge ? "#2b2320" : spot ? spot[3] : !inside(x + 2, y + 1) || !inside(x + 1, y + 3) ? "#e4dccb" : x < 7 && y < 8 && inside(x - 2, y - 2) && !inside(x - 4, y - 3) ? "#fff" : "#fffdf6";
    ctx.fillRect(x, y, 1, 1);
  }
  return c;
}
function eggScene() {
  clearStage(); stageEl.classList.add("lobby"); backdrop("lobby");
  const egg = el("div", "egg wobble");
  egg.appendChild(eggPicture());
  scene.appendChild(egg);
  return egg;
}
function soloScene(card) {
  clearStage(); stageEl.classList.add("lobby"); backdrop("lobby");
  const actor = actorOf(card, "solo");
  scene.appendChild(actor);
  return actor;
}

// ------------------------------------------------------------ what the game can ask for
// One function for each command arena_web.py sends. Three of them are
// questions, and post back what the player chose.
const handlers = {
  track(c) { SEAT = c.seat; drawTrack(c.seat); },
  lobby(c) {
    if (c.words) applyWords(c.words);
    hidePanel(); keys.className = ""; keys.replaceChildren();
    drawLobby(c, false); say(c.hint);
    tunes.hurry(false); tunes.play("lobby");
  },
  async ask_word(c) {
    if (c.refusal) say(c.refusal, true);
    $("lang").hidden = false;
    await question(c, askWord(c.placeholder, c.button));
    $("lang").hidden = true;
  },
  egg(c) { hidePanel(); keys.replaceChildren(); eggScene(); say(c.message); sfx.crack(); tunes.play("hatch"); },
  // The egg has been wobbling for as long as the model took to read the word.
  async hatched(c) {
    const egg = scene.querySelector(".egg") || eggScene();
    egg.classList.remove("wobble");
    for (const [deg, ms] of [[11, 440], [18, 380]]) {
      sfx.crack();
      await anim(egg, [0, -deg, deg, -deg, deg, 0].map(d => ({ transform: `rotate(${d}deg)` })), ms, { easing: "ease-in-out" });
      await sleep(90);
    }
    const b = boxOf(egg);
    sfx.hatch(); tunes.play("born"); burst(b.x, b.y, "#fff", 1.6); bits(b.x, b.y, "star", 10, "out", 110);
    await anim(egg, [{ transform: "scale(1)", opacity: 1 }, { transform: "scale(1.5)", opacity: 0 }], 200);
    const actor = soloScene(c.card);
    await anim(actor.querySelector(".body"), [{ transform: "scale(.1)" }, { transform: "scale(1.25, .8)", offset: .55 }, { transform: "scale(.92, 1.1)", offset: .8 }, { transform: "scale(1)" }], 560);
    if (c.shiny) { confetti(30); sfx.win(); say(c.shiny, true); await sleep(1300); }
    else await sleep(650);
    say("");
    showPanel(panelNode(c.panel));
  },
  async panel(c) {
    if (!c.spec) { hidePanel(); say(c.message); return; }
    if (c.spec.celebrate) { sfx.win(); confetti(c.spec.celebrate); await sleep(900); }
    showPanel(panelNode(c.spec), c.spec.where || ""); say(c.message);
  },
  async printing(c) {
    // Said where the game says everything else, so it is never on top of a
    // panel, and what was being said comes back when the paper is out.
    const was = sayBox.textContent, hot = sayBox.classList.contains("hot");
    say(W.printing, true);
    await pause(c.seconds * 1000);
    say(was, hot);
  },
  async choose(c) {
    await question(c, choose(c.options.map(o => ({ label: o.label, note: o.note, cls: o.kind }))));
  },
  async open(c) { hidePanel(); keys.className = "four"; keys.replaceChildren(); say(""); await arena.open(c.me, c.foe, false); },
  async turn(c) {
    arena.intent(c.bubble); say(c.message, true);
    await question(c, choose(c.options.map(o => ({ label: o.label, note: o.note, off: o.off, icon: o.act, cls: ACT_CLS[o.act] })), "four"));
    say("");
  },
  round: c => arena.round(c),
  squeeze: c => arena.squeeze(c),
  finish: c => arena.finish(c),
};

// ------------------------------------------------------------ talking to the game
const inbox = [];
let wake = null;
// Resolves when there is a command waiting to be played.
const arrival = () => inbox.length ? Promise.resolve() : new Promise(done => { wake = done; });
const post = body => fetch("/answer", {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign({ run: RUN }, body)),
}).catch(() => {});
// A question waits for the player -- or for the game to move on without this
// page, which happens when the same question was answered on another screen
// or the run was started over. Then the next command is already in the inbox.
async function question(c, asking) {
  const typed = await Promise.race([asking, arrival().then(() => null)]);
  if (typed) await post(Object.assign({ id: c.id }, typed));
}
async function listen() {
  let quiet = 0;
  for (;;) {
    try {
      const reply = await (await fetch(`/next?run=${RUN}&after=${LAST}`)).json();
      if (quiet > 2) say("");
      quiet = 0;
      if (reply.reload) { location.reload(); return; }
      for (const c of reply.commands) { inbox.push(c); LAST = c.id; }
      if (inbox.length && wake) { const go = wake; wake = null; go(); }
    } catch (e) {
      quiet += 1;
      if (quiet > 2) say(W.waiting, true);     // the game was stopped, or the network went away
      await pause(1000);
    }
  }
}
async function perform() {
  for (;;) {
    await arrival();
    const c = inbox.shift(), handler = handlers[c.do];
    try { if (handler) await handler(c); } catch (e) { console.error(c.do, e); }
  }
}

function applyWords(words) {
  W = words;
  document.documentElement.lang = W.language;
  $("logo").textContent = W.arena;
  $("again").textContent = W.start_over;
  $("lang").textContent = W.other_language;
  $("mute").textContent = sfx.on ? W.sound_on : W.sound_off;
}
// Starting over is asked for twice: the button is small and at the top, and a
// stray press should not throw away somebody's fight.
let sure = 0;
function startOver() {
  const b = $("again");
  if (Date.now() - sure > 3000) {
    sure = Date.now(); b.textContent = W.sure; b.classList.add("sure");
    setTimeout(() => { if (Date.now() - sure >= 3000) { b.textContent = W.start_over; b.classList.remove("sure"); } }, 3100);
    return;
  }
  post({ restart: true }).then(() => setTimeout(() => location.reload(), 400));
}
$("again").addEventListener("click", startOver);
$("lang").addEventListener("click", () => post({ switch: true }).then(() => setTimeout(() => location.reload(), 400)));
$("mute").addEventListener("click", e => { const on = sfx.toggle(); tunes.set(on); e.currentTarget.textContent = on ? W.sound_on : W.sound_off; });

// A page that has just loaded is handed what is standing on the stage and
// draws it without moving anything, then joins the commands from there.
async function start() {
  let s = null;
  while (!s) { try { s = await (await fetch("/scene")).json(); } catch (e) { await pause(1000); } }
  RUN = s.run; LAST = s.last; ART = s.art || [];
  applyWords(s.words);
  SEAT = s.track; drawTrack(s.track);
  if (s.fight) {
    arena.open(s.fight.me, s.fight.foe, true);
    if (s.fight.shrink) stageEl.classList.add("shrink");
    for (const side of ["me", "foe"]) if (arena.state[side].hp <= 0) arena.parts[side].actor.classList.add("down");
    keys.className = "four";
  } else if (s.lobby) drawLobby(s.lobby, true);
  else if (s.egg) eggScene();
  else if (s.solo) soloScene(s.solo);
  else backdrop("lobby");
  if (!s.fight) tunes.play(s.egg ? "hatch" : s.lobby ? "lobby" : "calm");
  if (s.panel) showPanel(panelNode(s.panel.spec), s.panel.spec.where || "");
  say(s.say);
  if (s.pending) inbox.push(s.pending);
  listen(); perform();
}
start();
