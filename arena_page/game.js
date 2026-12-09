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
// Where a thing is on the stage, in the stage's own pixels (the page is drawn k times as large on the screen).
const boxOf = node => {
  const s = stageEl.getBoundingClientRect(), r = node.getBoundingClientRect(), k = s.width / stageEl.clientWidth || 1;
  return { x: (r.left - s.left + r.width / 2) / k, y: (r.top - s.top + r.height / 2) / k, w: r.width / k, h: r.height / k };
};

// The game is drawn on a small screen and shown a whole number of times as
// large, so one of its pixels is the same size everywhere on the page.
const app = $("app");
function fit() {
  const k = Math.max(1, Math.floor(Math.min(innerWidth / 480, innerHeight / 270)));
  app.style.setProperty("--k", k);
  app.style.width = Math.floor(innerWidth / k) + "px"; app.style.height = Math.floor(innerHeight / k) + "px";
  document.querySelectorAll(".ccpic, .tcart").forEach(pic => pic.redraw?.());
}
// A window that takes its size only after the first drawing (a browser starting full screen) gets the stage laid out
// again: the lobby's bubble and bunting, and the fighters against their plates, are placed by measuring.
let refit = 0;
fit(); addEventListener("resize", () => { fit(); cancelAnimationFrame(refit); refit = requestAnimationFrame(() => {
  if (LOBBY && stageEl.classList.contains("lobby")) drawLobby(LOBBY, true);
  else if (stageEl.classList.contains("titled")) {
    // the sky and the bunting are drawn to the stage's size: a window that changes shape gets them drawn again
    backdrop(stageEl.dataset.bg || "lobby"); scene.querySelector(".bunting")?.replaceWith(bunting(titleBunting())); logoRoom(); }
  else if (arena.parts && hud.childElementCount) arena.fitPlates(); }); });
document.documentElement.className = new URLSearchParams(location.search).get("look") || localStorage.look || "soda";
const themed = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
// Something centred on a point has to be an even number of pixels wide, or it sits half a pixel off.
const even = node => { if (node.offsetWidth % 2) node.style.paddingRight = parseFloat(getComputedStyle(node).paddingRight) + 1 + "px"; return node; };
// Something centred in a box: the room left over has to be an even number of pixels.
const centred = node => { if ((node.parentElement.clientWidth - node.offsetWidth) % 2) node.style.paddingRight = parseFloat(getComputedStyle(node).paddingRight) + 1 + "px"; return node; };
// Small drawings, one letter to a pixel: # is the outline, o the filling, w a white glint.
const BITS = {
  fire: ["...#....", "..##....", "..###.#.", ".####.##", ".#######", "########", ".######.", "..####.."],
  water: ["...#....", "...##...", "..###...", "..####..", ".######.", ".######.", ".######.", "..####.."],
  grass: [".....###", "...#####", "..######", ".######.", ".#####..", ".####...", "#.#.....", "#......."],
  heart: [".##...##.", "#oo#.#oo#", "#owo#ooo#", "#ooooooo#", ".#ooooo#.", "..#ooo#..", "...#o#...", "....#...."],
  // more HP to hold: the heart under a higher ceiling
  maxhp: ["#########", ".........", ".##...##.", "#oo#.#oo#", "#owo#ooo#", ".#ooooo#.", "..#ooo#..", "...#o#..."],
  star: ["....#....", "...#o#...", "####o####", "#ooooooo#", ".#ooooo#.", "..#ooo#..", ".#oo#oo#.", ".#o#.#o#.", ".##...##."],
  crown: ["#..#..#", "#.###.#", "#######", "#######"],
  again: ["..####.#", ".#....##", "#....###", "#.......", "#.......", "#......#", ".#....#.", "..####.."],
  sound: ["...#..#.", "..##...#", "####.#.#", "####.#.#", "####.#.#", "####.#.#", "..##...#", "...#..#."],
  size: ["...#...", "..###..", ".#####.", "...#...", "...#...", ".#####.", "..###..", "...#..."],
  // the three tempers, for the card's line of each
  hot: ["...#...", "..##...", "..###..", ".#####.", ".##o##.", ".#ooo#.", "..###.."],
  steady: [".#####.", "#######", "##ooo##", "##ooo##", ".#ooo#.", "..#o#..", "...#..."],
  sly: ["..###..", ".##....", "##.....", "##..#..", "##.....", ".##....", "..###.."],
  energy: ["..###..", ".#ooo#.", "#oowoo#", "#ooooo#", "#ooooo#", ".#ooo#.", "..###.."],
  // a pip of energy on a fighter's plate, full and empty (a hollow ring)
  // a drop of venom, for the POISONED tag's bubble
  drop: ["...#...", "..#o#..", ".#ooo#.", "#oowoo#", "#owooo#", "#ooooo#", ".#####."],
  pip: ["..#####..", ".#ooooo#.", "#oowoooo#", "#owooooo#", "#ooooooo#", "#ooooooo#", "#ooooooo#", ".#ooooo#.", "..#####.."],
  pipoff: ["..#####..", ".#.....#.", "#.......#", "#.......#", "#.......#", "#.......#", "#.......#", ".#.....#.", "..#####.."],
  // the three places, as pictures so a medal stays twelve pixels and holds no writing
  d1: ["..##..", ".###..", "..##..", "..##..", "..##..", "..##..", "..##..", ".####."],
  d2: [".####.", "##..##", "....##", "...##.", "..##..", ".##...", "##....", "######"],
  d3: [".####.", "##..##", "....##", "..###.", "....##", "....##", "##..##", ".####."],
  d4: ["...##.", "..###.", ".####.", "##.##.", "######", "...##.", "...##.", "...##."],
  d5: ["######", "##....", "#####.", "....##", "....##", "....##", "##..##", ".####."],
  d6: [".####.", "##....", "##....", "#####.", "##..##", "##..##", "##..##", ".####."],
  d7: ["######", "....##", "...##.", "...##.", "..##..", "..##..", ".##...", ".##..."],
  d8: [".####.", "##..##", "##..##", ".####.", "##..##", "##..##", "##..##", ".####."],
  d9: [".####.", "##..##", "##..##", "##..##", ".#####", "....##", "....##", ".####."],
  // times a creature turned a challenger away from its seat: a shield, a times sign and the number
  heldshield: ["#######", "#ooooo#", "#ooooo#", "#ooooo#", ".#ooo#.", ".#ooo#.", "..#o#..", "...#..."],
  times: ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
  gear: ["#..##..#", ".######.", ".##..##.", "###..###", "###..###", ".##..##.", ".######.", "#..##..#"],
  // the rewards that change a round: a spiked shield, a drop of blood drunk back
  thorns: ["#.#.#.#", "#######", "#ooooo#", "#ooooo#", ".#ooo#.", "..#o#..", "...#..."],
  leech: ["...#...", "..#o#..", ".#ooo#.", "#ooooo#", "#owooo#", ".#ooo#.", "..###.."],
  // the field's weather, for its badge
  sunny: ["#..#..#.", ".#.#.#..", "..###...", "###o###.", "..###...", ".#.#.#..", "#..#..#.", "........"],
  rainy: ["..###...", ".#ooo##.", "#oooooo#", "########", "........", ".#..#..#", "#..#..#.", "........"],
  windy: ["......#.", "######.#", "......#.", "..#.....", "#######.", "........", ".####...", ".....#.."],
  clear: ["........", "...##...", "..#oo##.", ".#ooooo#", "########", "........", "........", "........"],
  mute: ["...#....", "..##....", "####.#.#", "####..#.", "####..#.", "####.#.#", "..##....", "...#...."],
};
function pix(name) {
  const rows = BITS[name], paint = { "#": "currentColor", o: "var(--fill, #fff)", w: "#fff" };
  const dots = rows.flatMap((row, y) => [...row].map((dot, x) => paint[dot] ? `<rect x="${x}" y="${y}" width="1" height="1" fill="${paint[dot]}"/>` : ""));
  const holder = el("span");
  holder.innerHTML = `<svg class="pix ${name}" viewBox="0 0 ${rows[0].length} ${rows.length}" width="${rows[0].length}" height="${rows.length}" shape-rendering="crispEdges" aria-hidden="true">${dots.join("")}</svg>`;
  return holder.firstChild;
}
const crown = () => pix("crown");
// A place medal: a gold, silver or bronze disc with its number, hung on two ribbon tails. Drawn pixel by pixel.
function medalPic(place) {
  const face = ["#ffd54a", "#dfe6f0", "#f2b07a"][place - 1], rim = ["#f0a91e", "#aab7c9", "#d9844a"][place - 1], shine = "#ffffff";
  const ink = "var(--line)", W2 = 18, H2 = 23, dots = [], put = (x, y, c) => dots.push(`<rect x="${x}" y="${y}" width="1" height="1" fill="${c}"/>`);
  // the tails first, under the disc: pink on the left, sky on the right, each cut in a V at the bottom
  for (const [x0, c] of [[3, "#ff7fa8"], [10, "#7cc8f0"]]) for (let y = 12; y < H2; y++) for (let x = x0; x < x0 + 5; x++) {
    if (y === H2 - 1 && x > x0 && x < x0 + 4) continue;          // the V cut
    if (y === H2 - 2 && x === x0 + 2) { put(x, y, ink); continue; }
    put(x, y, x === x0 || x === x0 + 4 || y === H2 - 1 || (y === H2 - 2 && (x === x0 + 1 || x === x0 + 3) && false) ? ink : c);
  }
  const cx = 8.5, cy = 8.5;
  for (let y = 0; y < 17; y++) for (let x = 0; x < W2; x++) {
    const d = Math.hypot(x + .5 - cx, y + .5 - cy);
    if (d > 8.4) continue;
    put(x, y, d > 7.1 ? ink : d > 5.9 ? rim : face);
  }
  put(4, 4, shine); put(5, 3, shine); put(4, 5, shine);
  BITS["d" + place].forEach((row, y) => [...row].forEach((c, x) => { if (c === "#") put(6 + x, 5 + y, ink); }));
  const holder = el("span", "medalpic");
  holder.innerHTML = `<svg viewBox="0 0 ${W2} ${H2}" width="${W2}" height="${H2}" shape-rendering="crispEdges" aria-hidden="true">${dots.join("")}</svg>`;
  return holder;
}
// Bunting across the top of the lobby: a string that dips between pins, and small flags in the palette.
function bunting(width, skip = []) {
  const c = document.createElement("canvas"), h = 12; c.width = width; c.height = h; c.className = "bunting";
  const g = c.getContext("2d"), css = getComputedStyle(document.documentElement), ink = css.getPropertyValue("--line").trim() || "#263f8c";
  const colours = ["#ff8fb3", "#ffe07a", "#9fe3c4", "#9fd6f5"], span = 62, sag = 4;
  const yAt = x => { const t = (x % span) / span; return 1 + Math.round(sag * 4 * t * (1 - t)); };
  for (let x = 0; x < width; x++) { g.fillStyle = ink; g.fillRect(x, yAt(x), 1, 1); }
  let n = 0;
  for (let x0 = 8; x0 + 7 < width; x0 += 14, n++) {
    if (x0 % span < 4 || x0 % span > span - 10 || skip.some(([a, b]) => x0 + 7 + 3 > a && x0 - 3 < b)) continue;
    const top = yAt(x0 + 3) + 1;
    for (let y = 0; y < 7; y++) { const half = Math.floor((7 - y) * 3.5 / 7); for (let x = 3 - half; x <= 3 + half; x++) {
      const edge = x === 3 - half || x === 3 + half || y === 0; g.fillStyle = edge ? ink : colours[n % 4]; g.fillRect(x0 + x, top + y, 1, 1); } }
  }
  c.style.width = width + "px"; c.style.height = h + "px"; c.setAttribute("aria-hidden", "true");
  return c;
}

let W = { elements: {}, ranks: [] };      // the few words the page says on its own; the game sends them
let RUN = "", LAST = 0, ART = [], INRUN = false;   // INRUN: the game says a run is under way (leaving it is asked first)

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
    // a rubber stamp: a low thud and the snap of it lifting
    stamp: () => { tone(150, 45, 180, "square", .13); tone(90, 40, 220, "sawtooth", .07); tone(2400, 1300, 45, "square", .04, 150); },
  };
})();

// ------------------------------------------------------------ a creature, coloured in
// The drawing is Python's (creature.py): one letter for every pixel of a
// 96-by-96 square, saying what that pixel is. The element picks the colours,
// and a pale edge goes round the outside so it reads as a sticker.
const SIDE = 96;
// Each character comes with its own colours (creature.py picks one of three colourings by the word):
// view.palette gives body, trim, tummy, pattern, the shade of each that inner lines are drawn in, and the
// lighter patch on the head; the outer line, white, gold, pink and blush are the page's.
const rgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
const HALO = [255, 253, 246];
function spriteOf(view, blink) {
  const letters = blink ? view.blink : view.pixels;
  //              ink             gold             accent           white            blush
  const colour = { k: rgb(themed("--creature-ink") || "#2b2320"), g: [255, 201, 60], a: [255, 93, 143], w: [255, 255, 255], r: [255, 150, 172] };
  for (const [letter, hex] of Object.entries(view.palette || {})) colour[letter] = rgb(hex);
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
// A creature's letters with its eyes screwed shut, "> <" (the brace of a guarding creature), or null when its eyes
// are not the two small islands of outline inside its face that most are.
function squeezedEyes(view) {
  const L = [...view.pixels], seen = new Array(L.length).fill(-1), comps = [];
  for (let i = 0; i < L.length; i++) if (L[i] === "k" && seen[i] < 0) {
    const q = [i], c = []; seen[i] = comps.length;
    while (q.length) { const j = q.pop(); c.push(j); const x = j % SIDE, y = (j / SIDE) | 0;
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const xx = x + dx, yy = y + dy, k = yy * SIDE + xx;
        if (xx >= 0 && yy >= 0 && xx < SIDE && yy < SIDE && L[k] === "k" && seen[k] < 0) { seen[k] = comps.length; q.push(k); } } }
    comps.push(c); }
  comps.sort((a, b) => b.length - a.length);
  const rows = L.map((ch, i) => ch !== "." ? (i / SIDE) | 0 : -1).filter(r => r >= 0), top = Math.min(...rows), bot = Math.max(...rows);
  const eyes = comps.slice(1).filter(c => c.length >= 6 && c.length <= 60).map(c => { const xs = c.map(j => j % SIDE), ys = c.map(j => (j / SIDE) | 0);
    return { c, x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) }; })
    .filter(e => (e.y0 + e.y1) / 2 < top + (bot - top) * .6 && e.x1 - e.x0 >= 2 && e.x1 - e.x0 <= 12 && e.y1 - e.y0 <= 10).sort((a, b) => b.c.length - a.c.length).slice(0, 2).sort((a, b) => a.x0 - b.x0);
  if (eyes.length !== 2) return null;
  eyes.forEach((e, n) => {
    const count = {}; for (const j of e.c) for (const d of [-1, 1, -SIDE, SIDE]) { const ch = L[j + d]; if (ch && ch !== "k" && ch !== ".") count[ch] = (count[ch] || 0) + 1; }
    const fill = (Object.entries(count).sort((a, b) => b[1] - a[1])[0] || ["k"])[0];
    for (const j of e.c) L[j] = fill;
    const Hc = Math.max(5, e.y1 - e.y0 + 2) | 1, Wc = Math.max(4, Math.min(6, e.x1 - e.x0 + 1)), my = Math.round((e.y0 + e.y1) / 2), mx = Math.round((e.x0 + e.x1) / 2), x0 = mx - (Wc >> 1);
    for (let r = 0; r < Hc; r++) { const t = Math.abs(r - (Hc - 1) / 2) / ((Hc - 1) / 2), off = Math.round((1 - t) * (Wc - 2)), y = my - (Hc >> 1) + r;
      const xa = n === 0 ? x0 + off : x0 + Wc - 2 - off;
      if (y >= 0 && y < SIDE) { L[y * SIDE + xa] = "k"; L[y * SIDE + xa + 1] = "k"; } } });
  return L;
}
// What a fighter stands on: one solid pastel oval, about a third wider than the creature, a navy edge all round
// and a lighter band along its top. The feet rest on its middle.
function padOf(cls, lx, rx) {
  const w = Math.max(40, 2 * Math.round((rx - lx) * 1.3 / 2)), h = 14, cx = w / 2, cy = h / 2;
  const c = document.createElement("canvas"); c.width = w; c.height = h; c.className = "shadow pad";
  c.style.width = w + "px"; c.style.height = h + "px"; c.style.left = Math.round((lx + rx) / 2 - w / 2) + "px";
  const g = c.getContext("2d"), css = getComputedStyle(document.documentElement);
  const fill = cls === "foe" ? "#ddd0ff" : "#ffd0e2", band = cls === "foe" ? "#efe8ff" : "#ffe8f1", ink = css.getPropertyValue("--line").trim() || "#263f8c";
  const inside = (x, y) => x >= 0 && y >= 0 && x < w && y < h && ((x + .5 - cx) / cx) ** 2 + ((y + .5 - cy) / cy) ** 2 <= 1;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    if (!inside(x, y)) continue;
    const edge = !inside(x - 1, y) || !inside(x + 1, y) || !inside(x, y - 1) || !inside(x, y + 1);
    g.fillStyle = edge ? ink : !inside(x, y - 2) || y < cy - 2 ? band : fill; g.fillRect(x, y, 1, 1);
  }
  c.setAttribute("aria-hidden", "true");
  return c;
}
function actorOf(view, cls, S = 1) {
  const a = el("div", "actor " + cls), bob = el("div", "bob"), body = el("div", "body");
  a.style.setProperty("--side", SIDE * S + "px");
  const open = spriteOf(view, false), shut = spriteOf(view, true);
  shut.className = "shut"; shut.setAttribute("aria-hidden", "true"); shut.removeAttribute("role");
  shut.style.animationDelay = -rand(0, 4) + "s"; bob.style.animationDelay = -rand(0, 2) + "s";
  body.append(open, shut); bob.appendChild(body);
  a.append(el("div", "aura"), bob, el("div", "shield"), el("div", "badge"));
  if (view.shiny) a.classList.add("shiny");
  // Where the creature starts and stops inside its square. A bubble or a
  // floating number has to sit on its head, and a small one's head is low.
  a.spanTop = view.span[0]; a.spanBot = view.span[1];
  a.style.setProperty("--top", a.spanTop * 100 + "%");
  a.style.setProperty("--mid", (a.spanTop + a.spanBot) * 50 + "%");
  a.style.setProperty("--topx", Math.round(a.spanTop * SIDE * S) + "px"); a.style.setProperty("--botx", Math.round(a.spanBot * SIDE * S) + "px");
  // and from side to side: the first and last column with a pixel in it
  let lx = SIDE, rx = 0;
  for (let x = 0; x < SIDE; x++) for (let y = 0; y < SIDE; y++) if (view.pixels[y * SIDE + x] !== ".") { lx = Math.min(lx, x); rx = Math.max(rx, x + 1); break; }
  a.style.setProperty("--lx", Math.round(lx * S) + "px"); a.style.setProperty("--rx", Math.round(rx * S) + "px");
  a.prepend(padOf(cls, Math.round(lx * S), Math.round(rx * S)));   // first, so it is drawn behind the creature
  return a;
}
const elementChip = (element, text) => { const chip = el("span", "el " + element); chip.appendChild(pix(element)); chip.setAttribute("aria-label", text == null ? W.elements[element] : text); return chip; };

// ------------------------------------------------------------ the small things laid over the stage
function tick(text, cls = "") { ticker.appendChild(el("div", cls, text)); while (ticker.children.length > 3) ticker.firstChild.remove(); }
// A sentence with its pictures: element names in colour, "♥" as the pixel heart, "→" as the pixel arrow.
function rich(text) {
  const out = STANDIN.sentence(text || ""), walk = document.createTreeWalker(out, NodeFilter.SHOW_TEXT), found = [];
  while (walk.nextNode()) if (/[♥→…]/.test(walk.currentNode.nodeValue)) found.push(walk.currentNode);
  // a "…" is drawn without the letters' 1px shadow, which would smear its dots into dashes
  for (const t of found) {
    const parts = t.nodeValue.split(/([♥→…])/).map(part => part === "♥" ? inlinePix("heart") : part === "→" ? el("i", "to inline") : part === "…" ? el("i", "ell", "…") : document.createTextNode(part));
    t.replaceWith(...parts);
  }
  return out;
}
// Every "…" on the page, however it got there (a word set straight into a button, a cut), is drawn the same way:
// the font's own dots in a span without the 1px shadow. One watcher on the whole page, so no part can forget.
function unsmear(root) {
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), found = [];
  while (walk.nextNode()) { const t = walk.currentNode; if (t.nodeValue.includes("…") && !t.parentElement?.classList.contains("ell")) found.push(t); }
  for (const t of found) t.replaceWith(...t.nodeValue.split(/(…)/).filter(Boolean).map(part => part === "…" ? el("i", "ell", "…") : document.createTextNode(part)));
}
new MutationObserver(changes => { for (const c of changes) unsmear(c.type === "characterData" ? c.target.parentNode || document.body : c.target); })
  .observe(document.body, { childList: true, subtree: true, characterData: true });
function inlinePix(name) { const holder = el("span", "inpix"); holder.appendChild(pix(name)); return holder; }
let sayBanner = null;
function say(text, hot) { const lines = el("span", "lines"); lines.append(rich(text)); sayBox.replaceChildren(lines);
  sayBox.classList.toggle("held", !!sayBanner); if (sayBanner) { sayBox.prepend(sayBanner); sayBanner = null; }
  // One line in a box for two sits in the middle; an odd leftover goes below it so the line stays on whole pixels.
  if ((sayBox.clientHeight - lines.offsetHeight) % 2) lines.style.marginBottom = "1px"; sayBox.dataset.text = text || ""; sayBox.classList.toggle("hot", !!hot && !!text); }
// Confetti: small paper pieces, each outlined, tumbling down in steps -- never over the plates.
function confetti(count) {
  const cols = ["R", "Y", "m", "v", "p", "b"], wide = stageEl.clientWidth, tall = stageEl.clientHeight;
  const paper = (c, flat) => { const p = new Px(flat ? 6 : 4, flat ? 4 : 6); p.fill((x, y) => x > 1 && y > 1 && x < p.w - 1 && y < p.h - 1, c); return p.ink(1); };
  const arts = cols.flatMap(c => [paper(c, true), paper(c, false)]);
  const bits = Array.from({ length: count }, (_, i) => ({ x: rand(6, wide - 6), y: FXTOP - rand(0, 60), vx: rand(-1.5, 1.5), vy: rand(7, 11), c: i % cols.length, t: i % 2 }));
  const frames = Array.from({ length: 18 }, (_, f) => bits.map(b => { const y = b.y + b.vy * f; if (y < FXTOP + 2 || y > tall) return null;
    return [arts[b.c * 2 + ((b.t + f) % 2)], b.x + b.vx * f + Math.sin(f + b.c) * 2, y]; }));
  return flick(frames, 90);
}
// ------------------------------------------------------------ effects, drawn a pixel at a time
// Every effect is pixel art the program draws: flat candy colours, a two-pixel outline in the creatures' ink round
// anything with a shape (one pixel round thin things), a white sticker edge outside that. An effect is four to eight
// frames shown one after another for a fixed time each, never eased or blurred; for somebody who asked for less motion
// the frames are shorter, never left out.
const FXCOL = { w: "#ffffff", y: "#ffe27a", Y: "#ffc93c", o: "#ffb347", r: "#ff9a8f", R: "#ff5a4a", p: "#ff8fb8", P: "#ff5d8f",
  b: "#9cc9ff", B: "#5b9cf0", c: "#d6f1ff", m: "#a6edcf", g: "#5cc98a", G: "#2f9a5e", l: "#d3c8ff", v: "#a77be8", V: "#7a4fc4",
  n: "#fffdf6", s: "#e4dccb", u: "#cfe9ff" };
// the colours an element's pieces come in: its body colour, its deep colour, its spark
const ELCOL = { fire: ["r", "R", "o"], water: ["b", "B", "c"], grass: ["m", "G", "g"] };
const inPoly = (pts, x, y) => { let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside; }
  return inside; };
class Px {
  constructor(w, h) { this.w = Math.max(1, Math.ceil(w)); this.h = Math.max(1, Math.ceil(h)); this.a = new Array(this.w * this.h).fill(""); }
  set(x, y, c) { x = Math.floor(x); y = Math.floor(y); if (x >= 0 && y >= 0 && x < this.w && y < this.h) this.a[y * this.w + x] = c; return this; }
  at(x, y) { return x >= 0 && y >= 0 && x < this.w && y < this.h ? this.a[y * this.w + x] : ""; }
  fill(test, c) { for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) if (test(x + .5, y + .5)) this.a[y * this.w + x] = c; return this; }
  disc(cx, cy, r, c) { return this.fill((x, y) => (x - cx) ** 2 + (y - cy) ** 2 <= r * r, c); }
  ring(cx, cy, r, t, c) { return this.fill((x, y) => { const d = Math.hypot(x - cx, y - cy); return d <= r && d > r - t; }, c); }
  poly(pts, c) { return this.fill((x, y) => inPoly(pts, x, y), c); }
  line(x0, y0, x1, y1, c, t = 1) {
    const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 2));
    for (let i = 0; i <= n; i++) { const x = x0 + (x1 - x0) * i / n, y = y0 + (y1 - y0) * i / n;
      for (let a = 0; a < t; a++) for (let b = 0; b < t; b++) this.set(x - t / 2 + a + .5, y - t / 2 + b + .5, c); }
    return this; }
  // an outline `t` pixels thick in the ink round everything drawn so far
  ink(t = 2) { return this.around(t, "k"); }
  // the white sticker edge, one pixel, round everything
  edge() { return this.around(1, "h"); }
  around(t, c) {
    const was = this.a.slice(), w = this.w, h = this.h;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      if (was[y * w + x]) continue;
      search: for (let dy = -t; dy <= t; dy++) for (let dx = -t; dx <= t; dx++) {
        if (Math.abs(dx) + Math.abs(dy) > t + (t > 1 ? 1 : 0)) continue;
        const xx = x + dx, yy = y + dy;
        if (xx >= 0 && yy >= 0 && xx < w && yy < h && was[yy * w + xx]) { this.a[y * w + x] = c; break search; }
      }
    }
    return this; }
  // turned about its middle, a pixel at a time
  turn(deg) {
    const t = deg * Math.PI / 180, cs = Math.cos(t), sn = Math.sin(t), out = new Px(this.w, this.h), cx = this.w / 2, cy = this.h / 2;
    for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) {
      const dx = x + .5 - cx, dy = y + .5 - cy, sx = cs * dx + sn * dy + cx, sy = -sn * dx + cs * dy + cy;
      out.a[y * this.w + x] = this.at(Math.floor(sx), Math.floor(sy)); }
    return out; }
  canvas() {
    const c = document.createElement("canvas"); c.width = this.w; c.height = this.h;
    const g = c.getContext("2d"), ink = themed("--creature-ink") || "#2b2320", halo = `rgb(${HALO.join(",")})`;
    for (let i = 0; i < this.a.length; i++) { const k = this.a[i]; if (!k) continue;
      g.fillStyle = k === "k" ? ink : k === "h" ? halo : FXCOL[k] || k; g.fillRect(i % this.w, Math.floor(i / this.w), 1, 1); }
    c.className = "fxpix"; return c; }
}
// The shapes. Each comes as its own small picture, drawn round its middle, with room for its outline and edge.
const FXART = {
  // a sparkle: a plus with a bright middle, or a four-pointed star once it is big enough to have an outline
  sparkle(R, c = "w") {
    if (R <= 3) { const p = new Px(2 * R + 3, 2 * R + 3), m = R + 1; for (let i = -R; i <= R; i++) { p.set(m + i, m, c); p.set(m, m + i, c); } p.set(m, m, "w"); return p.edge(); }
    const S = 2 * R + 7, p = new Px(S, S), m = S / 2, q = R * .32;
    p.poly([[m, m - R], [m + q, m - q], [m + R, m], [m + q, m + q], [m, m + R], [m - q, m + q], [m - R, m], [m - q, m - q]], c);
    p.disc(m, m, Math.max(1, R * .22), "w");
    return p.ink(R >= 7 ? 2 : 1).edge(); },
  // an impact star: `n` points, a white heart in a coloured star
  star(R, c = "y", n = 8) {
    const S = 2 * R + 7, p = new Px(S, S), m = S / 2, pts = [];
    for (let i = 0; i < 2 * n; i++) { const r = i % 2 ? R * .5 : R, t = i * Math.PI / n - Math.PI / 2; pts.push([m + r * Math.cos(t), m + r * Math.sin(t)]); }
    p.poly(pts, c); p.disc(m, m, R * .32, "w");
    return p.ink(R >= 6 ? 2 : 1).edge(); },
  // a small diamond of energy
  mote(r = 2, c = "y") { const S = 2 * r + 5, p = new Px(S, S), m = S / 2; p.poly([[m, m - r - .5], [m + r + .5, m], [m, m + r + .5], [m - r - .5, m]], c); p.set(m - .5, m - .5, "w"); return p.ink(1).edge(); },
  ring(R, c = "y", t = 3) { const S = 2 * R + 7, p = new Px(S, S); p.ring(S / 2, S / 2, R, t, c); return p.ink(R >= 14 ? 2 : 1).edge(); },
  heart(s = 1, c = "p") { const p = new Px(9 * s + 6, 8 * s + 6), o = 3;
    p.disc(o + 2.5 * s, o + 2.5 * s, 2.5 * s, c); p.disc(o + 6.5 * s, o + 2.5 * s, 2.5 * s, c); p.poly([[o, o + 3 * s], [o + 9 * s, o + 3 * s], [o + 4.5 * s, o + 8 * s]], c);
    p.set(o + 2 * s, o + 2 * s, "w"); return p.ink(s > 1 ? 2 : 1).edge(); },
  leaf(L = 7, c = "g", deg = 0) { const p = new Px(L + 8, L + 8), m = (L + 8) / 2;
    p.fill((x, y) => { const u = (x - m) / (L / 2), v = (y - m) / (L / 4); return u * u + v * v <= 1; }, c); p.line(m - L / 2 + 1, m, m + L / 2 - 1, m, "G");
    return p.turn(deg).ink(L >= 12 ? 2 : 1).edge(); },
  drop(s = 6, c = "b") { const p = new Px(s + 8, s * 1.5 + 8), m = (s + 6) / 2, cy = 3 + s; p.disc(m, cy, s / 2, c); p.poly([[m - s / 2 + .5, cy], [m + s / 2 - .5, cy], [m, 3]], c);
    p.set(m - 1, cy - 1, "w"); return p.ink(s >= 8 ? 2 : 1).edge(); },
  flame(s = 6, c = "o") { const p = new Px(s + 8, s * 1.6 + 8), m = (s + 6) / 2, cy = 3 + s * 1.1; p.disc(m, cy, s / 2, c); p.poly([[m - s / 2, cy], [m + s / 2, cy], [m + s * .15, 3]], c);
    p.disc(m, cy + 1, s / 4, "y"); return p.ink(s >= 8 ? 2 : 1).edge(); },
  bubble(r = 3, c = "v") { const S = 2 * r + 7, p = new Px(S, S), m = S / 2; p.disc(m, m, r, c); p.disc(m - r * .4, m - r * .4, Math.max(.5, r * .2), "w"); return p.ink(r >= 5 ? 2 : 1).edge(); },
  shard(s = 5, c = "n", deg = 0) { const p = new Px(s + 6, s + 6), m = (s + 6) / 2; p.poly([[m - s / 2, m + s / 3], [m + s / 2, m + s / 2], [m + s / 6, m - s / 2]], c); return p.turn(deg).ink(1).edge(); },
  // a slash: a crescent opening toward `dir`, swept from top to bottom
  slash(R, dir, c = "w") { const S = 2 * R + 7, p = new Px(S, S), m = S / 2;
    p.fill((x, y) => Math.hypot(x - m, y - m) <= R && Math.hypot(x - m + dir * R * .45, y - m) > R * .85, c);
    p.fill((x, y) => Math.hypot(x - m, y - m) <= R - 2 && Math.hypot(x - m + dir * R * .45, y - m) > R * .85 + 2 && y < m, "w");   // a bright edge to the cut
    return p.ink(2).edge(); },
  // a lance, pointing toward `dir`
  lance(L, dir, c = "y") { const p = new Px(L + 8, 23), m = 11.5, tip = dir > 0 ? L + 4 : 4, tail = dir > 0 ? 4 : L + 4, neck = tip - dir * 14;
    p.poly([[tail, m - 3], [neck, m - 3], [neck, m - 8], [tip, m], [neck, m + 8], [neck, m + 3], [tail, m + 3]], c);
    p.line(tail + dir * 3, m - 1.5, neck, m - 1.5, "w", 2); p.line(neck, m - 5, tip - dir * 4, m - 1, "w"); return p.ink(2).edge(); },
  // The guard: a wall of the creature's own element that rises from the ground in front of it, drawn like the element
  // icons on the cards. Fire: one chubby flame (three side by side make the wall); `flash`: all white, the frame a blow lands.
  wallFlame(fw, fh, flash, phase = 0) {
    const p = new Px(fw + 8, fh + 8), m = (fw + 8) / 2, foot = fh + 4, tip = 4 + (phase ? 1 : 0), r = fw / 2, cyd = foot - r, W_ = c => flash ? "w" : c;
    const body = (x, y, k) => { const top = tip + (fh - (phase ? 1 : 0)) * (1 - k); if (y > foot - (foot - cyd) * (1 - k) || y < top) return false;
      if (y >= cyd) return (x - m) ** 2 + (y - cyd) ** 2 <= (r * k) ** 2;
      const t = (y - top) / (cyd - top); return Math.abs(x - m - (1 - t) * r * (phase ? -.2 : .25)) <= r * k * Math.pow(t, .75); };
    p.fill((x, y) => body(x, y, 1), W_("r")); p.fill((x, y) => body(x, y + fh * .12, .62), W_("o")); p.fill((x, y) => body(x, y + fh * .05, .3), W_("y"));
    p.disc(m - r * .45, cyd - r * .2, Math.max(1, r * .14), "w"); return p.ink(2).edge(); },
  // Grass: a broad leaf standing on its stem, light on one side of its rib and deeper on the other, turned `deg`
  leaf2(L, deg, flash) {
    const S = Math.ceil(L * 1.25) + 8, p = new Px(S, S), m = S / 2, a = L / 2, b = L / 3.1, inLeaf = (x, y) => ((x - m) / b) ** 2 + ((y - m) / a) ** 2 <= 1;
    p.fill((x, y) => inLeaf(x, y) && x < m, flash ? "w" : "m"); p.fill((x, y) => inLeaf(x, y) && x >= m, flash ? "w" : "g");
    if (!flash) { p.line(m, m + a - 1, m, m - a * .6, "G", 2); for (const k of [-.15, .2]) { p.line(m, m + k * a, m - b * .55, m + k * a - a * .3, "G"); p.line(m + 1, m + k * a, m + b * .55, m + k * a - a * .3, "G"); } }
    p.disc(m - b * .45, m - a * .35, Math.max(1, L * .05), "w");
    return p.turn(-deg).ink(2).edge(); },
  // Water: a wave rising and curling over toward `dir`, foam on its lip
  wave(H, dir, flash) {
    const Wd = Math.round(H * .85), p = new Px(Wd + 8, H + 8), o = 4, u = x => dir > 0 ? x - o : Wd + o - x, v = y => y - o;
    const crest = (x, y) => (u(x) - .52 * Wd) ** 2 + (v(y) - .36 * H) ** 2 <= (.34 * H) ** 2;
    const hollow = (x, y) => (u(x) - .66 * Wd) ** 2 + (v(y) - .46 * H) ** 2 <= (.15 * H) ** 2 || (u(x) > .66 * Wd && v(y) > .46 * H && v(y) < .66 * H);
    const base = (x, y) => v(y) > .62 * H && v(y) <= H && ((u(x) - .5 * Wd) / (.5 * Wd)) ** 2 + ((v(y) - H) / (.38 * H)) ** 2 <= 1;
    const back = (x, y) => inPoly([[0, H], [.04 * Wd, .62 * H], [.22 * Wd, .25 * H], [.5 * Wd, .4 * H], [.5 * Wd, H]], u(x), v(y));
    p.fill((x, y) => ((crest(x, y) || back(x, y)) && !hollow(x, y)) || base(x, y), flash ? "w" : "b");
    if (!flash) { p.fill((x, y) => !hollow(x, y) && crest(x, y) && (u(x) - .66 * Wd) ** 2 + (v(y) - .46 * H) ** 2 <= (.15 * H + 2.5) ** 2, "B");
      p.fill((x, y) => base(x, y) && v(y) > .86 * H, "B"); }
    for (const [a, b, r] of [[.8, .14, .06], [.9, .26, .05], [.62, .06, .05]]) p.fill((x, y) => (u(x) - a * Wd) ** 2 + (v(y) - b * H) ** 2 <= (r * H) ** 2 && (crest(x, y) || base(x, y)), "w");
    p.fill((x, y) => (u(x) - .32 * Wd) ** 2 + (v(y) - .3 * H) ** 2 <= (.045 * H) ** 2, "w");
    return p.ink(2).edge(); },
  // The mirror: a round bubble round the whole creature, lilac, with a strong shine: a two-pixel rim, a faint tint inside
  // (drawn on its own, see-through), two curved shines upper left and a small one lower right. `flash`: the rim white.
  bubble2(rx, ry, flash) {
    const S = [2 * rx + 9, 2 * ry + 9], mx = S[0] / 2, my = S[1] / 2, ins = (x, y, a, b) => ((x - mx) / a) ** 2 + ((y - my) / b) ** 2 <= 1;
    const tint = new Px(...S).fill((x, y) => ins(x, y, rx, ry), flash ? "w" : "l"), rim = new Px(...S);
    rim.fill((x, y) => ins(x, y, rx + 1, ry + 1) && !ins(x, y, rx, ry), "k");
    rim.fill((x, y) => ins(x, y, rx, ry) && !ins(x, y, rx - 2, ry - 2), flash ? "w" : "v");
    const arc = (d0, d1, a0, a1) => rim.fill((x, y) => { const u = (x - mx) / rx, v = (y - my) / ry, d = Math.hypot(u, v), a = Math.atan2(v, u) * 180 / Math.PI; return d > d0 && d < d1 && a > a0 && a < a1; }, "w");
    arc(.7, .84, -168, -108); arc(.56, .64, -150, -128);
    rim.disc(mx + rx * .5, my + ry * .52, Math.max(1.5, rx * .08), "w"); rim.disc(mx + rx * .64, my + ry * .3, 1, "w");
    return { tint, rim }; },
  // little stars going round a dazed head, as wide as the head (`w`) and each a fifth of `w` across
  daze(t, w = 48) { const R0 = Math.max(3, Math.round(w * .1)), H = Math.round(w * .45) + 2 * R0 + 6, p = new Px(w + 2 * R0 + 6, H), cx = p.w / 2, cy = H / 2;
    for (let i = 0; i < 3; i++) { const a = t + i * 2.1, x = cx + Math.cos(a) * w * .38, y = cy + Math.sin(a) * w * .14, R = Math.sin(a) > 0 ? R0 : Math.round(R0 * .7), pts = [];
      for (let k = 0; k < 10; k++) { const r = k % 2 ? R * .45 : R, q = k * Math.PI / 5 - Math.PI / 2; pts.push([x + r * Math.cos(q), y + r * Math.sin(q)]); }
      p.poly(pts, "Y"); p.disc(x, y, Math.max(.5, R * .22), "w"); }
    return p.ink(2).edge(); },
  crown(c = "Y") { const p = new Px(28, 20), o = 3; p.poly([[o, o + 15], [o + 22, o + 15], [o + 22, o + 3], [o + 16.5, o + 9], [o + 11, o + 1], [o + 5.5, o + 9], [o, o + 3]], c);
    p.line(o + 1, o + 12, o + 21, o + 12, "w"); p.set(o + 11, o + 6, "p"); p.set(o + 12, o + 6, "p"); return p.ink(2).edge(); },
};
// Numbers drawn on a three-by-five grid, `s` pixels a cell, outlined and edged: damage, healing, energy.
const DIGITS = { 0: "111101101101111", 1: "010110010010111", 2: "111001111100111", 3: "111001111001111", 4: "101101111001001",
  5: "111100111001111", 6: "111100111101111", 7: "111001010010010", 8: "111101111101111", 9: "111101111001111", "+": "000010111010000", "-": "000000111000000", "/": "001001010100100" };
function numberArt(text, c = "R", s = 2) {
  const chars = [...String(text)].filter(ch => DIGITS[ch]), p = new Px(chars.length * 4 * s - s + 8, 5 * s + 8);
  chars.forEach((ch, i) => { for (let k = 0; k < 15; k++) if (DIGITS[ch][k] === "1")
    for (let a = 0; a < s; a++) for (let b = 0; b < s; b++) p.set(4 + i * 4 * s + (k % 3) * s + a, 4 + Math.floor(k / 3) * s + b, c); });
  return p.ink(2).edge();
}
// Words as pixel letters: the page's own pixel font, each stroke doubled so the letters are chunky, in colour `c`,
// with a two-pixel outline in the creatures' ink and the white sticker edge.
function textArt(text, c = "w") {
  // two pixels between letters, so the doubled strokes of one never touch the next
  const m = document.createElement("canvas").getContext("2d"); m.font = '12px "Fusion"'; m.letterSpacing = "2px";
  const w = Math.ceil(m.measureText(text).width) + 2, h = 15, t = document.createElement("canvas"); t.width = w; t.height = h;
  const g = t.getContext("2d"); g.font = '12px "Fusion"'; g.letterSpacing = "2px"; g.textBaseline = "top"; g.fillStyle = "#000"; g.fillText(text, 0, 1);
  const a = g.getImageData(0, 0, w, h).data, p = new Px(w + 7, h + 6);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (a[(y * w + x) * 4 + 3] > 110) { p.set(x + 3, y + 3, c); p.set(x + 4, y + 3, c); }
  return p.ink(2).edge();   // a two-pixel outline: the words stand over the plates' lower edge and must read on white
}
// Shows `frames` one after another, `ms` each. A frame is a list of [art, x, y, alpha] -- art placed by its middle at
// stage pixel x, y -- and may carry `then`, run as it shows. Nothing is drawn above `FXTOP` (the fight's plates).
let FXTOP = 0;
let FXSNAP = null;   // development only: tools/fx_sheet.js listens here to photograph each frame
const FRAME = ms => calm ? Math.max(30, ms * .4) : ms;
async function flick(frames, ms = 80, layer = fx) {
  const holder = el("div", "fxp"); layer.appendChild(holder);
  for (const f of frames) {
    holder.replaceChildren(...f.filter(Boolean).map(([art, x, y, alpha]) => { const c = art.canvas();
      c.style.left = Math.round(x - art.w / 2) + "px"; c.style.top = Math.max(FXTOP, Math.round(y - art.h / 2)) + "px";
      if (alpha != null && alpha < 1) c.style.opacity = alpha; return c; }));
    if (f.then) f.then();
    FXSNAP?.();
    await pause(FRAME(ms));
  }
  holder.remove();
}
// A node through a few poses, `ms` each, held exactly, then back as it was: {t: transform, f: filter, o: opacity}.
async function pose(node, poses, ms = 70, keep = false) {
  for (const p of poses) { node.style.transform = p.t || ""; node.style.filter = p.f || ""; node.style.opacity = p.o == null ? "" : p.o; FXSNAP?.(); await pause(FRAME(p.ms || ms)); }
  if (!keep) { node.style.transform = ""; node.style.filter = ""; node.style.opacity = ""; }
}
const FLASH = "brightness(0) invert(1)";
const lerp = (a, b, t) => a + (b - a) * t;

// The picture behind the stage, if somebody has made one (docs/ART.md).
function backdrop(which) {
  stageEl.dataset.bg = which;
  let c = $("sky");
  if (!c) { c = document.createElement("canvas"); c.id = "sky"; stageEl.prepend(c); }
  const w = stageEl.clientWidth, h = stageEl.clientHeight, x = c.getContext("2d");
  c.width = w; c.height = h;
  const band = (y0, y1, colour) => { x.fillStyle = colour; x.fillRect(0, y0, w, y1 - y0); };
  // Where two bands meet, four rows in which the lower colour thins out upwards.
  const edge = (y, lower, upper) => {
    for (let i = 0; i < w; i++) {
      x.fillStyle = lower; if (i % 4 === 0) x.fillRect(i, y - 2, 1, 1); if (i % 2 === 0) x.fillRect(i, y - 1, 1, 1);
      x.fillStyle = upper; if (i % 2 === 1) x.fillRect(i, y, 1, 1); if (i % 4 === 2) x.fillRect(i, y + 1, 1, 1);
    }
  };
  const cloud = (cx, cy, k) => { x.fillStyle = themed("--cloud"); [[6, 0, 12, 3], [16, 2, 10, 3], [2, 3, 28, 3], [0, 6, 34, 4], [3, 10, 28, 1]].forEach(([a, b, cw, ch]) => x.fillRect(cx + a * k, cy + b * k, cw * k, ch * k)); };
  const spark = (sx, sy, big, colour) => { x.fillStyle = colour; const r = big ? 3 : 1; x.fillRect(sx - r, sy, 2 * r + 1, 1); x.fillRect(sx, sy - r, 1, 2 * r + 1); if (big) x.fillRect(sx - 1, sy - 1, 3, 3); };
  const ground = h - (which === "fight" ? 38 : 30), mid = Math.round(ground * .45);
  band(0, mid, themed("--sky1")); band(mid, ground, themed("--sky2"));
  // clouds of three sizes: the usual puff, a small one and a long low one
  const puff = (cx, cy) => { x.fillStyle = themed("--cloud"); [[3, 0, 6, 2], [1, 2, 12, 2], [0, 4, 17, 2]].forEach(([a, b, cw, ch]) => x.fillRect(cx + a, cy + b, cw, ch)); };
  const long = (cx, cy) => { x.fillStyle = themed("--cloud"); [[10, 0, 14, 2], [30, 1, 10, 2], [4, 2, 44, 2], [0, 4, 56, 3]].forEach(([a, b, cw, ch]) => x.fillRect(cx + a, cy + b, cw, ch)); };
  cloud(34, 18, 1); cloud(w - 96, 30, 1); cloud(Math.round(w * .52), 10, 1); if (which === "fight") cloud(150, 52, 1);
  puff(Math.round(w * .34), 36); puff(w - 30, 8); long(Math.round(w * .7), 48 + (which === "fight" ? 8 : 0));
  // Two soft hills behind a fight: a column of the hill colour for each pixel across, tall in the middle of each hill.
  x.fillStyle = themed("--hill");
  for (const [cx, rx, ry] of which === "fight" ? [[Math.round(w * .22), 150, 44], [Math.round(w * .8), 170, 58]] : [[Math.round(w * .5), 260, 34]])
    for (let i = -rx; i <= rx; i++) { const t = Math.round(ry * Math.sqrt(1 - (i * i) / (rx * rx))); x.fillRect(cx + i, ground - t, 1, t); }
  band(ground, h, themed("--ground")); band(h - 10, h, themed("--ground2"));
  // the horizon: a navy line under the open stage, a soft one where the fight's hills meet the ground
  x.fillStyle = themed(which === "fight" ? "--ground2" : "--line"); x.fillRect(0, ground, w, 1);
  // tufts and tiny flowers on the ground, in the colours already there
  const tuft = (tx, ty) => { x.fillStyle = themed("--ground2"); x.fillRect(tx, ty, 1, 2); x.fillRect(tx + 2, ty - 1, 1, 3); x.fillRect(tx + 4, ty, 1, 2); };
  const bloom = (fx2, fy, colour) => { x.fillStyle = colour; x.fillRect(fx2 - 1, fy, 3, 1); x.fillRect(fx2, fy - 1, 1, 3); x.fillStyle = themed("--yellow"); x.fillRect(fx2, fy, 1, 1); };
  const gy = ground + 5;
  [[12, 0], [96, 4], [Math.round(w * .45), 2], [w - 70, 5], [w - 18, 1]].forEach(([tx, dy]) => tuft(tx, gy + dy));
  [[40, 6, "--rose"], [Math.round(w * .3), 3, "--white"], [Math.round(w * .62), 7, "--rose"], [w - 44, 2, "--white"]].forEach(([fx2, dy, c]) => bloom(fx2, gy + dy, themed(c)));
  [[70, 58, 1], [w - 150, 16, 1], [200, 30, 0], [w - 40, 74, 0], [118, 20, 0], [Math.round(w * .64), 52, 1], [18, 80, 0], [w - 210, 64, 0]].forEach(([sx, sy, big], i) => spark(sx, sy, big, themed(i % 2 ? "--yellow" : "--white")));
}
function clearStage() {
  closeTip();
  scene.replaceChildren(); hud.replaceChildren(); fx.replaceChildren(); ticker.replaceChildren();
  FXTOP = 0;
  stageEl.classList.remove("shrink", "lobby", "titled", "framed", "howto", "thanked");
  setWeather(null);
}
// The field's weather in a fight: its badge on the strip over the stage, and a light touch of it on the sky.
const WX_FILL = { sunny: "var(--yellow)", rainy: "var(--blue)", windy: "var(--mint)", clear: "var(--card-white)" };
function weatherBadge(w, cls) {
  const b = el("span", "wxbadge " + w.key + (cls ? " " + cls : "")); b.append(pix(w.key), el("b", "", w.name)); if (w.text) b.append(el("span", "", w.text));
  b.setAttribute("aria-label", w.line || w.name); tipOn(b, () => W.tips?.weather[w.key], { fill: WX_FILL[w.key], cls: w.key }); return b;
}
function setWeather(w) {
  document.querySelector("#legend .wxbadge")?.remove(); stageEl.querySelector(".wxlayer")?.remove();
  delete stageEl.dataset.wx;
  if (!w) return;
  $("legend").insertBefore(weatherBadge(w), track);
  if (w.key === "clear") return;
  stageEl.dataset.wx = w.key;
  const layer = el("div", "wxlayer " + w.key), W2 = 64, H2 = 64, c = document.createElement("canvas"); c.width = W2; c.height = H2;
  const g = c.getContext("2d"), dot = (x, y, col) => { g.fillStyle = col; g.fillRect(x, y, 1, 1); };
  if (w.key === "rainy") for (const [x, y] of [[4, 2], [22, 14], [40, 6], [56, 26], [12, 34], [30, 44], [48, 52], [6, 56], [60, 4]]) for (let i = 0; i < 4; i++) dot((x - i + W2) % W2, (y + i * 2) % H2, "rgba(80,140,220,.45)");
  if (w.key === "windy") {
    for (const [x, y, n] of [[2, 8, 14], [30, 22, 10], [8, 40, 12], [40, 52, 16]]) for (let i = 0; i < n; i++) dot((x + i) % W2, y, "rgba(255,255,255,.9)");
    for (const [x, y] of [[50, 12], [20, 30], [56, 44], [26, 58]]) { dot(x, y, "rgba(80,180,110,.85)"); dot(x + 1, y, "rgba(80,180,110,.85)"); dot(x + 1, y - 1, "rgba(80,180,110,.85)"); } }
  if (w.key === "sunny") { layer.appendChild(sunPic()); }
  else layer.style.backgroundImage = `url(${c.toDataURL()})`;
  stageEl.insertBefore(layer, $("hud"));
}
// A sun in the corner of the sky, its rays turning a step at a time.
function sunPic() {
  const p = new Px(41, 41), m = 20.5;
  for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; p.line(m + Math.cos(a) * 12, m + Math.sin(a) * 12, m + Math.cos(a) * 18, m + Math.sin(a) * 18, "o", 2); }
  p.disc(m, m, 9, "Y"); p.disc(m - 2, m - 2, 3, "y");
  const c = p.edge().canvas(); c.classList.add("wxsun"); return c;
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
  // go on: a play triangle; skip: two of them
  play: [".#......", ".##.....", ".###....", ".####...", ".####...", ".###....", ".##.....", ".#......"],
  back: ["......#.", ".....##.", "....###.", "...####.", "...####.", "....###.", ".....##.", "......#."],
  stop: ["........", ".######.", ".######.", ".######.", ".######.", ".######.", ".######.", "........"],
  rarrow: ["........", ".....#..", ".....##.", ".#######", ".....##.", ".....#..", "........", "........"],
  book: ["........", "###.###.", "#.#.#.#.", "#.#.#.#.", "#.#.#.#.", "###.###.", "........", "........"],
  look: [".####...", "#....#..", "#....#..", "#....#..", "#....#..", ".####...", ".....##.", "......##"],
  larrow: ["........", "..#.....", ".##.....", "#######.", ".##.....", "..#.....", "........", "........"],
  plus: ["...##...", "...##...", "...##...", "########", "########", "...##...", "...##...", "...##..."],
  skip: ["#...#...", "##..##..", "###.###.", "########", "########", "###.###.", "##..##..", "#...#..."],
  // a card printed again: a printer with paper coming out of it
  print: ["..####..", "..#..#..", "########", "#......#", "#.####.#", "########", "..#..#..", "..####.."],
};
function icon(name) {
  const dots = ICON[name].flatMap((row, y) => [...row].map((dot, x) => dot === "#" ? `<rect x="${x}" y="${y}" width="1" height="1"/>` : ""));
  const holder = el("span");
  holder.innerHTML = `<svg viewBox="0 0 8 8" shape-rendering="crispEdges" fill="currentColor" aria-hidden="true">${dots.join("")}</svg>`;
  return holder.firstChild;
}
// The key that presses a button, on a small tab in its top-left corner: the button's own colour darkened, the key
// in cream, drawn in a 4x6 pixel face like the arrow icons (a digit on a row of choices, the return arrow for ENTER,
// the arrow and ESC on how-to's BACK and SKIP). Outside the flow, so the words stay centred in the button. The help
// card's list of keys draws each key the same way, larger, as a key: there the key is the subject.
const KEYFACE = {
  "0": [".##.", "#..#", "#..#", "#..#", "#..#", ".##."], "1": ["..#.", ".##.", "..#.", "..#.", "..#.", ".###"],
  "2": [".##.", "#..#", "...#", "..#.", ".#..", "####"], "3": ["###.", "...#", ".##.", "...#", "...#", "###."],
  "4": ["#..#", "#..#", "####", "...#", "...#", "...#"], "5": ["####", "#...", "###.", "...#", "...#", "###."],
  "6": [".##.", "#...", "###.", "#..#", "#..#", ".##."], "7": ["####", "...#", "..#.", ".#..", ".#..", ".#.."],
  "8": [".##.", "#..#", ".##.", "#..#", "#..#", ".##."], "9": [".##.", "#..#", "#..#", ".###", "...#", ".##."],
  A: [".##.", "#..#", "#..#", "####", "#..#", "#..#"], B: ["###.", "#..#", "###.", "#..#", "#..#", "###."],
  C: [".###", "#...", "#...", "#...", "#...", ".###"], E: ["####", "#...", "###.", "#...", "#...", "####"],
  S: [".###", "#...", ".##.", "...#", "...#", "###."], T: ["###", ".#.", ".#.", ".#.", ".#.", ".#."],
  ENTER: [".....#", "..#..#", ".##..#", "######", ".##...", "..#..."],
  F: ["####", "#...", "###.", "#...", "#...", "#..."], P: ["###.", "#..#", "#..#", "###.", "#...", "#..."], "?": [".##.", "#..#", "...#", "..#.", "....", "..#."], "!": ["#", "#", "#", "#", ".", "#"],
  "-": ["...", "...", "###", "...", "...", "..."],
  "←": ["......", "..#...", ".##...", "######", ".##...", "..#..."], "→": ["......", "...#..", "...##.", "######", "...##.", "...#.."],
};
function keyFace(text) {
  const rows = KEYFACE[text] ? [...KEYFACE[text]] : ["", "", "", "", "", ""];
  if (!KEYFACE[text]) { if (![...text].every(ch => KEYFACE[ch])) return null; [...text].forEach((ch, i) => KEYFACE[ch].forEach((r, y) => rows[y] += (i ? "." : "") + r)); }
  const w = rows[0].length, h = rows.length, dots = [];
  rows.forEach((r, y) => [...r].forEach((c, x) => { if (c === "#") dots.push(`<rect x="${x}" y="${y}" width="1" height="1"/>`); }));
  const holder = el("span");
  holder.innerHTML = `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" shape-rendering="crispEdges" fill="currentColor" aria-hidden="true">${dots.join("")}</svg>`;
  const svg = holder.firstChild; svg.style.width = w + "px"; svg.style.height = h + "px"; return svg;
}
function keycap(b, text, boxed = false) {
  if (!text) return;
  const k = el("span", boxed ? "keycap boxed" : "keycap"), face = keyFace(text); k.setAttribute("aria-hidden", "true"); k.dataset.key = text;
  k.appendChild(face || (text === "←" ? icon("larrow") : text === "→" ? icon("rarrow") : el("i", "", text))); b.appendChild(k);
}
const ROLE_KEY = { back: "key_back", next: "key_enter", skip: "key_esc", prev: "key_back", fwd: "key_next", print: "key_p" };
const ACT_CLS = { charge: "charge", guard: "guard", strike: "attack", special: "special" };
function choose(options, layout = "") {
  return new Promise(done => {
    keys.className = layout; keys.replaceChildren(); delete keys.dataset.enter;
    options.forEach((o, i) => {
      const b = el("button", "key pill " + (o.cls || "")), top = el("b");
      b.type = "button"; b.disabled = !!o.off;
      if (o.icon) top.appendChild(ICON[o.icon] ? icon(o.icon) : pix(o.icon));   // a reward shows its own picture
      // A special's key says which special; the star and the colour already say it is the special.
      top.appendChild(el("span", "", o.label)); b.appendChild(top);
      const note = o.note ? STANDIN.note(o.note) : "";
      if (note) { const small = el("small"); small.append(rich(note)); b.appendChild(small); } else b.classList.add("solo");
      b.setAttribute("aria-label", [o.label, o.note].filter(Boolean).join(": "));   // the whole of both, if either has to be cut
      // A pressed button stays where it is and goes grey, so the stage above it does not jump.
      if (o.role) b.dataset.role = o.role;
      if (o.esc) b.dataset.esc = "1";     // the game marks a screen's one way on as Esc's too
      if (o.cost) { b.dataset.cost = o.cost; b.dataset.needs = STANDIN.note(o.needs); b.dataset.can = STANDIN.note(o.note); }
      b.addEventListener("click", () => { closePeek(); sfx.tick(); for (const k of keys.children) k.disabled = true; b.classList.add("picked"); if (o.reward) rewardPicked(); done({ pick: o.pick ?? i }); });
      keys.appendChild(b);
    });
    // Centred once all the keys are in, when each has its final width; the keycaps after, outside that.
    for (const b of keys.children) for (const part of b.children) centred(part);
    [...keys.children].forEach((b, i) => keycap(b, b.dataset.role ? W[ROLE_KEY[b.dataset.role]] : options.length === 1 ? W.key_enter : String(i + 1)));
  });
}
// A reward picked: the creature on the card bobs, and small plus signs and sparkles rise round it.
function rewardPicked() {
  const pic = panel.querySelector(".tnote .tcart"); if (!pic) return;
  const g = boxOf(pic); sfx.heal();
  pose(pic, [{ t: "translateY(-3px) scale(1.04)" }, { t: "translateY(-4px)" }, { t: "translateY(-1px)" }], 80);
  const plus = c => { const p = new Px(9, 9); for (let k = 2; k < 7; k++) { p.set(k, 4, c); p.set(4, k, c); } return p.ink(1).edge(); };
  flick([0, 1, 2, 3, 4, 5].map(i => [[-.6, 0], [.6, .2], [-.3, .5], [.35, .7]].map(([fx_, d], k) => { const t = (i - k * .7) / 3.5; if (t < 0 || t > 1) return null;
    return [k % 2 ? FXART.sparkle(2, "y") : plus("g"), g.x + fx_ * g.w * .7, g.y + g.h * (.45 - t * .8) + d, t > .8 ? .5 : 1]; })), 80, panel);
}
function askWord(placeholder, button, back) {
  return new Promise(done => {
    keys.className = back ? "ask back" : "ask"; keys.replaceChildren();
    const field = el("label", "field pill"), box = el("input"), b = el("button", "key pill go solo");
    box.id = "word"; box.type = "text"; box.maxLength = 16; box.autocomplete = "off"; box.spellcheck = false;
    box.placeholder = placeholder; box.setAttribute("aria-label", placeholder); thinBox(box);
    b.type = "button"; const top = el("b"); top.append(icon("play"), el("span", "", button)); b.appendChild(top); field.appendChild(box);
    const go = () => { closePeek(); sfx.tick(); box.disabled = true; b.disabled = true; done({ text: box.value }); };
    b.addEventListener("click", go);
    // With a Chinese input method, Enter is choosing a character, not sending the word.
    box.addEventListener("keydown", e => { if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229) go(); });
    keys.append(field, b); centred(b.firstChild); keycap(b, W.key_enter);
    // BACK beside the box goes to the title (nothing is hatched yet); Esc in the box is the same
    if (back) {
      const home = el("button", "key pill calm solo home"), top = el("b"); home.type = "button"; top.append(icon("back"), el("span", "", back)); home.appendChild(top);
      home.addEventListener("click", () => { closePeek(); sfx.tick(); box.disabled = true; b.disabled = true; home.disabled = true; post({ home: true }); });
      box.addEventListener("keydown", e => { if (e.key === "Escape" && !e.isComposing && !panel.dataset.peek) { e.preventDefault(); home.click(); } });
      keys.prepend(home); centred(top); keycap(home, W.key_esc);
    }
    box.focus({ preventScroll: true });
  });
}
function waitKey() {
  const k = el("button", "key pill wait solo"), dots = el("b", "dots"); k.type = "button"; k.disabled = true;
  for (let i = 0; i < 3; i++) dots.appendChild(el("i"));
  k.appendChild(dots); return k;
}
// The player's new step: a pink NEW beside its name plate.
function markNew(spec) {
  const step = scene.querySelector(`.podium.p${spec.seat + 1} .plate`);
  if (step && !step.querySelector(".newtag")) { step.prepend(el("span", "newtag pill", spec.mark)); sizeSteps(); fitBanner();
    document.fonts.ready.then(() => { sizeSteps(); fitBanner(); }); }   // again once the letters are in, since they set the plates' heights
}
// A few pieces of confetti that stay: pink and yellow squares on whole pixels, around the card.
function sprinkle(kind) {
  const spots = kind === "crowned" ? [[14, 40], [60, 70], [430, 30], [470, 64], [250, 58], [120, 28], [380, 76], [172, 36], [330, 40], [190, 84], [312, 88], [10, 96], [28, 14], [470, 14]] : [[16, 18], [40, 120], [452, 22], [470, 110], [30, 70], [462, 70]];
  const flakes = spots.map(([x, y], i) => { const b = el("i", "flake " + (i % 3 === 2 ? "y" : "p")); b.style.left = x + "px"; b.style.top = y + "px"; b.style.visibility = "hidden"; panel.appendChild(b); return b; });
  // a piece that would land on a creature, a plate, the banner or a card is left out: confetti is never on a face or a
  // panel. They show only once the letters have loaded and the card has popped in, since the card can widen before.
  const tidy = () => {
    const busy = [...stageEl.querySelectorAll(".actor .body canvas, .actor .pad, .podium .block, .skybanner")].map(n => n.getBoundingClientRect());
    // the card where it stands in the layout, which its pop-in animation leaves alone
    const pr = panel.getBoundingClientRect(), zk = pr.width / panel.offsetWidth;
    for (const card of panel.querySelectorAll(":scope > .card, :scope > .tvs, :scope > .tcwrap")) busy.push({ left: pr.left + card.offsetLeft * zk, top: pr.top + card.offsetTop * zk,
      right: pr.left + (card.offsetLeft + card.offsetWidth) * zk, bottom: pr.top + (card.offsetTop + card.offsetHeight) * zk });
    for (const b of flakes) { if (!b.isConnected) continue; const r = b.getBoundingClientRect(), m = 6 * zk;
      if (busy.some(q => r.right + m > q.left && r.left - m < q.right && r.bottom + m > q.top && r.top - m < q.bottom)) b.remove(); }
  };
  Promise.all([document.fonts.ready, sleep(450)]).then(() => { tidy(); flakes.forEach(b => b.style.visibility = ""); });
}
// Chinese is drawn at the font's own one-pixel strokes; Latin letters and digits are drawn thick.
// Decided by script for each run of text, whatever language the page is in, as the page writes it.
const HAN = /[\u3000-\u9fff\uff00-\uffef]+/;
function thin(root) {
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), found = [];
  while (walk.nextNode()) { const t = walk.currentNode; if (HAN.test(t.nodeValue) && !t.parentElement.closest(".cjk, .title, script")) found.push(t); }
  for (const t of found) t.replaceWith(...t.nodeValue.split(/([\u3000-\u9fff\uff00-\uffef]+)/).filter(Boolean).map(part => HAN.test(part) ? el("span", "cjk", part) : document.createTextNode(part)));
}
const watcher = new MutationObserver(() => { watcher.disconnect(); thin(app); watcher.observe(app, { childList: true, subtree: true, characterData: true }); });
watcher.observe(app, { childList: true, subtree: true, characterData: true });
// a box is drawn thin when what shows in it, its word or else its hint, is Chinese
const thinBox = i => i.classList.toggle("cjk", HAN.test(i.value || i.placeholder));
document.addEventListener("input", e => { if (e.target.tagName === "INPUT") thinBox(e.target); });
// The stand has a keyboard and may have no mouse: 1 to 4 are the buttons,
// Enter is the button when there is only one, and ! starts over.
document.addEventListener("keydown", e => {
  const on = e.target && e.target.tagName;
  if (on === "INPUT") return;
  if (e.key === "!") { backToTitle(); return; }
  // Enter and Space on a focused button are that button's; every other key (Esc to skip, the left arrow, a digit)
  // still works, so a header button left focused by a click cannot swallow them
  if (on === "BUTTON" && (e.key === "Enter" || e.key === " ")) return;
  const live = [...keys.querySelectorAll("button.key")];
  // Esc is the button that shows ESC on its tab, or the one way out a screen marks as Esc's (PLAY AGAIN on the goodbye)
  if (e.key === "Escape" && !keys.dataset.enter) {
    const out = live.find(b => !b.disabled && (b.dataset.esc || b.querySelector(".keycap")?.dataset.key === W.key_esc));
    if (out) { e.preventDefault(); out.click(); return; }
  }
  // P prints a card again, where a screen offers it (the collection's card, the goodbye)
  if (e.key === "p" || e.key === "P") { const b = keys.querySelector("button.key[data-role=print]"); if (b && !b.disabled) { e.preventDefault(); b.click(); } return; }
  const n = "1234".indexOf(e.key);
  if (n >= 0 && live[n] && !live[n].disabled) { live[n].click(); return; }
  // how to play: Enter goes on, Esc skips, the left arrow goes back a page
  const role = keys.dataset.enter && { Enter: "next", Escape: "skip", ArrowLeft: "back" }[e.key];
  if (role) { const b = keys.querySelector(`button.key[data-role=${role}]`); if (b && !b.disabled) { e.preventDefault(); b.click(); } return; }
  if (e.key === "Enter" && live.length === 1 && !live[0].disabled) { e.preventDefault(); live[0].click(); }
});
// A header button (language, start over, sound) lets go of the focus once clicked: the keys are the game's.
$("top").addEventListener("click", e => { const b = e.target.closest("button"); if (b) b.blur(); });
// Any key or click tells the game somebody is there; it keeps the clock (arena.py, IDLE_AFTER).
let touched = 0;
const touch = () => { if (RUN && Date.now() - touched > 3000) { touched = Date.now(); post({ touch: true }); } };
addEventListener("pointerdown", touch, true); addEventListener("keydown", touch, true);

// ------------------------------------------------------------ cards and the panels that pop up
function showPanel(node, where = "", pop = true) {
  panel.replaceChildren(node); panel.hidden = false; panel.onclick = null; panel.className = where; delete panel.dataset.peek;
  node.fitText?.(); document.fonts.ready.then(() => node.fitText?.());     // the card's name and quote, measured once they are on the page
  // While a card is up the stage behind it is either whole or not drawn: the creatures and plates go, the sky stays.
  stageEl.classList.toggle("carded", where !== "sky");
  // The end screen's banner goes in the box under the screen: the sky above a real staircase has no room for it.
  if (where === "sky") { panel.replaceChildren(); scene.querySelector(".steps")?.classList.remove("tight"); sayBanner = node; return; }
  // The two sides of a challenge are one even width, so they mirror and VS sits on a whole pixel.
  const cols = [...node.querySelectorAll(".duel > .fcol")];
  if (cols.length) { const k = node.getBoundingClientRect().width / node.offsetWidth;
    let w = Math.ceil(Math.max(...cols.map(c => c.getBoundingClientRect().width / k)) - .01); w += w % 2; cols.forEach(c => c.style.width = w + "px"); }
  // the words beside a creature sit in the middle of its height, on a whole pixel
  for (const col of node.querySelectorAll(".card.note .field2 > .fcol")) if ((col.parentElement.clientHeight - col.offsetHeight) % 2) col.style.paddingTop = "1px";
  // Centred top to bottom: the room left over has to be an even number of pixels. An odd one gets a pixel of margin
  // below (or to the right), outside the frame, so the card lands on whole pixels and keeps the same padding all round.
  node.style.marginBottom = ""; if ((panel.clientHeight - 8 - node.offsetHeight) % 2) node.style.marginBottom = "1px";
  node.style.marginRight = ""; if ((panel.clientWidth - 12 - node.offsetWidth) % 2) node.style.marginRight = "1px";
  // Then whatever is centred inside the card leaves an even number of pixels in its box.
  const inner = n => { const st = getComputedStyle(n); return n.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight); };
  for (const part of node.querySelectorAll(".ribbon, .card > .lines, .mid > .duel, .mid > .lines, .lines:not(.left) > .tline"))
    if ((inner(part.parentElement) - part.offsetWidth) % 2) part.style.marginRight = "1px";
  if (pop) anim(node, [{ transform: "translateY(30px) scale(.9)", opacity: 0 }, { transform: "none", opacity: 1 }], 260, { easing: "cubic-bezier(.3, 1.5, .5, 1)" });
}
function hidePanel() { closeTip(); panel.hidden = true; panel.replaceChildren(); panel.onclick = null; delete panel.dataset.peek; stageEl.classList.remove("carded"); }
function closePeek() {
  closeTip();     // the next move closes an open explanation too
  if (!panel.dataset.peek) return;
  hidePanel(); if (peekSaid) { say(...peekSaid); peekSaid = null; }
  keys.querySelector("input:not(:disabled)")?.focus({ preventScroll: true });
}
// A panel is described by the game and built here: a title, two portraits
// facing each other, one portrait with a name and chips, numbers, paragraphs,
// a list. Any of them may be missing.
// A creature on a card is drawn at the one pixel size like everywhere else: no frame, its feet on the card's bottom edge.
// A long name with no space breaks, if it must, at its middle: two even halves, never one letter left alone.
function nameParts(text) {
  const out = document.createDocumentFragment();
  String(text).split(/( )/).forEach(w => { if (w.length > 8) out.append(w.slice(0, Math.ceil(w.length / 2)), document.createElement("wbr"), w.slice(Math.ceil(w.length / 2))); else out.append(w); });
  return out;
}
// The Chinese title: the pixel font with each of its pixels drawn two by two, a white face, and the English title's pink
// ring and darker drop, but only around the outside of each character, so the gaps inside its strokes stay open.
// OPEN LOOK QUESTION: the English ring fills the two-pixel gaps inside Chinese strokes (they open to the outside), so with
// RING_ZH the title reads as blobs. Until it is decided, the Chinese title is the 2x font in plain pink, no ring.
const RING_ZH = true;
function drawTitle(host, text) {
  const pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  pen.font = "12px Fusion"; const w1 = Math.ceil(pen.measureText(text).width), h1 = RING_ZH ? 12 : 11;
  pen.canvas.width = w1; pen.canvas.height = h1; pen.font = "12px Fusion"; pen.textBaseline = "alphabetic"; pen.fillText(text, 0, 10);
  const src = pen.getImageData(0, 0, w1, h1).data, P = RING_ZH ? 2 : 0, D = RING_ZH ? 4 : 0, W2 = w1 * 2 + 2 * P, H2 = h1 * 2 + P + D;
  const ink = new Uint8Array(W2 * H2), out = new Uint8Array(W2 * H2), at = (x, y) => y * W2 + x;
  for (let y = 0; y < h1; y++) for (let x = 0; x < w1; x++) if (src[(y * w1 + x) * 4 + 3] > 127)
    for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) ink[at(P + x * 2 + i, P + y * 2 + j)] = 1;
  // The character closed up: its strokes grown by one pixel and shrunk back, so the gaps inside it count as inside.
  const grow = (from, r, val) => { const to = new Uint8Array(W2 * H2);
    for (let y = 0; y < H2; y++) for (let x = 0; x < W2; x++) { let any = !val;
      for (let dy = -r; dy <= r && any !== val; dy++) for (let dx = -r; dx <= r; dx++) { const u = x + dx, v = y + dy;
        const on = u >= 0 && v >= 0 && u < W2 && v < H2 ? from[at(u, v)] : 0; if (!!on === val) { any = val; break; } }
      to[at(x, y)] = any ? 1 : 0; }
    return to; };
  const shut = RING_ZH ? grow(grow(ink, 1, true), 1, false) : ink;
  const todo = [0]; out[0] = 1;                       // the outside: every empty pixel reached from the corner
  while (todo.length) { const n = todo.pop(), x = n % W2, y = (n - x) / W2;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const u = x + dx, v = y + dy, m = at(u, v);
      if (u >= 0 && v >= 0 && u < W2 && v < H2 && !shut[m] && !out[m]) { out[m] = 1; todo.push(m); } } }
  const css = getComputedStyle(document.documentElement), col = v => css.getPropertyValue(v).trim();
  const c = document.createElement("canvas"); c.width = W2; c.height = H2; c.className = "titlepix";
  const g = c.getContext("2d"), paint = (x, y, colour) => { g.fillStyle = colour; g.fillRect(x, y, 1, 1); };
  const edge = new Uint8Array(W2 * H2);
  for (let y = 0; y < H2; y++) for (let x = 0; x < W2; x++) if (ink[at(x, y)])
    for (let dy = -2; dy <= 4; dy++) for (let dx = -2; dx <= 2; dx++) { const u = x + dx, v = y + dy, m = at(u, v);
      if (u >= 0 && v >= 0 && u < W2 && v < H2 && out[m] && !shut[m]) edge[m] = Math.max(edge[m], dy > 2 ? (RING_ZH ? 0 : 1) : 2); }
  // the drop: two rows straight under the ringed shape
  if (RING_ZH) for (let y = H2 - 1; y >= 0; y--) for (let x = 0; x < W2; x++) { const m = at(x, y);
    if (out[m] && !edge[m] && [1, 2].some(d => y - d >= 0 && (edge[at(x, y - d)] === 2 || shut[at(x, y - d)]))) edge[m] = 1; }
  for (let y = 0; y < H2; y++) for (let x = 0; x < W2; x++) { const m = at(x, y);
    if (ink[m]) paint(x, y, RING_ZH ? col("--white") : col("--logo-edge"));
    else if (RING_ZH && !out[m]) paint(x, y, col("--logo-gap"));   /* a gap inside the character: a paler pink than its ring */ else if (RING_ZH && edge[m] === 2) paint(x, y, col("--logo-edge")); else if (RING_ZH && edge[m] === 1) paint(x, y, col("--logo-drop")); }
  c.style.width = W2 + "px"; c.style.height = H2 + "px"; c.setAttribute("role", "img"); c.setAttribute("aria-label", text);
  host.replaceChildren(c);
}
function stander(view) {
  // cut to the rows it fills (the empty rows would reach outside the card), still one pixel to one pixel
  const s = el("div", "stander"), big = spriteOf(view, false);
  const top = Math.max(0, Math.round(SIDE * view.span[0]) - 2), bot = Math.min(SIDE, Math.round(SIDE * view.span[1]) + 1);
  const c = document.createElement("canvas"); c.width = SIDE; c.height = bot - top;
  c.getContext("2d").drawImage(big, 0, top, SIDE, bot - top, 0, 0, SIDE, bot - top);
  c.style.width = SIDE + "px"; c.style.height = (bot - top) + "px";
  s.appendChild(c); return s;
}
// The game joins the parts of a line the screen sets apart with "|", which is never shown: each part is its own element.
const partsOf = text => String(text || "").split("|").map(part => part.trim()).filter(Boolean);
const chip = (cls, text) => el("span", "chip " + cls, text);    // a tag keeps its capitals
const ribbon = text => { const r = el("h2", "ribbon"); r.append(rich(text)); return r; };
function beats(pair, word) { const row = el("span", "beats"); const to = el("i", "to"); to.setAttribute("aria-label", word || ""); row.append(elementChip(pair[0]), to, elementChip(pair[1])); return row; }
function tline(line) {
  const row = el("div", "tline");
  if (line.beats) row.appendChild(beats(line.beats));
  else if (line.icon) { const i = el("span", "ticon"); i.appendChild(line.icon === "heart" ? pix("heart") : icon(line.icon)); row.appendChild(i); }
  if (line.tag) { const t = el("span", "chip tag" + (line.perk ? " perk " + line.perk : "")); if (line.star) t.appendChild(icon("special")); if (line.perk) t.appendChild(pix(line.perk)); t.append(line.tag); row.appendChild(t); }
  const words = el("span", "t"); words.append(rich(line.text)); row.appendChild(words);
  return row;
}
const fact = (kind, value, label) => { const f = el("span", "fact " + kind); if (label) f.appendChild(el("span", "flabel", label));
  f.append(kind === "hp" ? pix("heart") : kind === "qi" ? pix("energy") : icon(kind === "atk" ? "strike" : "special"), el("b", "", value)); return f; };
// ------------------------------------------------------------ the collectible card (round 16b)
// A card standing on the stage, the one that prints, lying on its side: on the left a square picture window with a
// little scene of its element and the creature standing in it, as large as the window lets it; on the right the card's
// cream paper with the name on a ribbon that reaches over the window's edge, three numbers as gem badges, the temper
// and the special by name, and the model's line on a darker strip. A pixel frame in the element's colour with gold
// studs, the element on a medallion at one corner, NEW on a star at the other. All of it drawn here on whole game pixels.
// A card's measures: `W` by `H`, the frame `F` thick, a square window as tall as the inside, its ground line, where the paper starts.
const tcDims = (W, H, F = 6) => { const WIN = H - 2 * F; return { W, H, F, WIN, FLOOR: Math.round(WIN * 114 / 128), PAPER: F + WIN + 1 }; };
const TC = tcDims(250, 140);
const TC_INK = "#24305e";
const TC_TONES = {
  //        band base, light, dark,   sky three tones,                     far shapes, their edge, ground, ground deep
  fire:  { band: ["#ff7d5e", "#ffb59c", "#d94b36"], sky: ["#fff1d9", "#ffdcb4", "#ffc493"], far: ["#ff9a6b", "#e8653f"], ground: ["#e0563a", "#b8402c"], bits: ["#ffe27a", "#ffb347"], ray: ["#fff6e6", "#ffe8cc"] },
  water: { band: ["#5b9cf0", "#a3cdff", "#3b6fc4"], sky: ["#eefaff", "#d3efff", "#b4e1ff"], far: ["#7fc2f4", "#4f97de"], ground: ["#4a8fdc", "#336cb8"], bits: ["#ffffff", "#d6f1ff"], ray: ["#f6fcff", "#dff2ff"] },
  grass: { band: ["#4fbf7f", "#9fe6bf", "#2f8f57"], sky: ["#f2fbe7", "#dcf4cf", "#c2eabb"], far: ["#97dc9f", "#62bd78"], ground: ["#55b36d", "#3c8f52"], bits: ["#7fd49a", "#c4f0a8"], ray: ["#f8fff2", "#e4f7d8"] },
  gold:  { band: ["#ffc93c", "#ffe597", "#d9962a"], sheen: ["#fff6cc", "#fff6cc"] },
  pearl: { band: ["#e4ddf4", "#ffffff", "#a99cd0"], sheen: ["#ffd6ec", "#cdeeff"] },
};
// A card's finish: gold for a secret word, pearl for a shiny one, otherwise its element's colour. `true` is gold (the banners).
const finishOf = d => d && d.rare === "secret" ? "gold" : d && d.rare === "shiny" ? "pearl" : "";
const tcTone = (element, finish) => TC_TONES[finish === true ? "gold" : finish] || TC_TONES[element] || TC_TONES.fire;
// a canvas you paint with whole pixels
function pxCanvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d");
  return { c, g, dot(x, y, col) { g.fillStyle = col; g.fillRect(x, y, 1, 1); }, rect(x, y, w, h, col) { g.fillStyle = col; g.fillRect(x, y, w, h); } }; }
// The element's scene, `w` by `h`, its ground line at `floor`: a sky in three tones dithered into each other, lava hills,
// a sea or green hills far off, the ground in two tones, and things in the air: sparks, bubbles, leaves.
function tcScene(element, w, h, floor) {
  const t = TC_TONES[element] || TC_TONES.fire, p = pxCanvas(w, h);
  for (let y = 0; y < floor; y++) for (let x = 0; x < w; x++) { const v = y / floor * 2.999 + (BAYER[y % 4][x % 4] / 16 - .5) * .9;
    p.dot(x, y, t.sky[Math.max(0, Math.min(2, Math.floor(v)))]); }
  const A = h / 8;
  const top = x => element === "water" ? floor - Math.round(A * .9) + Math.round(Math.sin(x / 5) * 2) : floor - Math.round(A * .8) - Math.round(Math.abs(Math.sin(x / (w / 5) + 1)) * A * 1.3);
  for (let x = 0; x < w; x++) { const y0 = top(x); for (let y = y0; y < floor; y++) p.dot(x, y, y <= y0 + 1 ? t.far[1] : t.far[0]); }
  if (element === "water") for (let x = 0; x < w; x++) { if (x % 10 < 4) p.dot(x, top(x) + 2, "#ffffff"); if ((x + 5) % 14 < 3) p.dot(x, top(x) + 6, "#ffffff"); }
  if (element === "fire") for (let x = 6; x < w; x += 17) { const y = top(x) + 3; p.rect(x, y, 3, 2, t.bits[0]); p.dot(x + 1, y - 1, t.bits[0]); }      // lava glowing in the hills
  for (let y = floor; y < h; y++) for (let x = 0; x < w; x++) p.dot(x, y, y === floor ? t.far[0] : (y - floor) * 3 > BAYER[y % 4][x % 4] * (h - floor) / 5 + 4 ? t.ground[1] : t.ground[0]);
  if (element === "grass") for (let x = 4; x < w; x += 11) { p.dot(x, floor - 1, t.ground[0]); p.dot(x + 2, floor - 1, t.ground[0]); p.dot(x + 1, floor - 2, t.ground[0]); p.dot(x + 1, floor - 1, t.ground[1]); }
  const spots = [[.1, .12], [.86, .08], [.92, .3], [.06, .38], [.7, .2], [.3, .06], [.5, .3]];
  spots.forEach(([fx_, fy], i) => { const x = Math.round(fx_ * w), y = Math.round(fy * floor), c = t.bits[i % 2];
    if (element === "water") { p.dot(x, y - 2, c); p.dot(x - 1, y - 1, c); p.dot(x + 1, y - 1, c); p.dot(x - 2, y, c); p.dot(x + 2, y, c); p.dot(x - 1, y + 1, c); p.dot(x + 1, y + 1, c); p.dot(x, y + 2, c); }
    else if (element === "grass") { p.rect(x, y, 3, 2, c); p.rect(x + 1, y - 1, 3, 1, c); p.dot(x, y + 2, t.far[1]); }
    else { p.rect(x - 1, y, 3, 1, c); p.rect(x, y - 1, 1, 3, c); p.dot(x, y, "#ffffff"); } });
  return p.c;
}
// The frame, the paper, the strip, the window and its picture: one canvas the size of the card and two pixels more for its shadow.
function tcBody(element, finish, strip, D = TC) {
  const { W, H, F, WIN, FLOOR, PAPER } = D, tone = tcTone(element, finish), band = tone.band, p = pxCanvas(W + 2, H + 2);
  p.rect(2, 2, W, H, TC_INK);
  p.rect(0, 0, W, H, TC_INK);
  p.rect(2, 2, W - 4, H - 4, band[0]);
  // a rare card's frame catches the light: a gold glint, or pearl's pink and blue, scattered along the band
  if (tone.sheen) for (let y = 3; y < H - 3; y++) for (let x = 3; x < W - 3; x++) { if (x > F - 2 && x < W - F + 1 && y > F - 2 && y < H - F + 1) continue;
    const k = (x + y * 3) % 9; if (k === 0) p.dot(x, y, tone.sheen[0]); else if (k === 5) p.dot(x, y, tone.sheen[1]); }
  p.rect(2, 2, W - 4, 1, band[1]); p.rect(2, 2, 1, H - 4, band[1]);
  p.rect(2, H - 3, W - 4, 1, band[2]); p.rect(W - 3, 2, 1, H - 4, band[2]);
  p.rect(F - 1, F - 1, W - 2 * F + 2, H - 2 * F + 2, TC_INK);
  for (let y = F; y < H - F; y++) for (let x = PAPER; x < W - F; x++) {
    const s = y >= strip; p.dot(x, y, s ? ((x + y) % 4 ? "#f6e6c5" : "#efdcb6") : ((x * 3 + y) % 7 ? "#fff8e8" : "#f8edd6"));
  }
  p.rect(PAPER, strip, W - F - PAPER, 1, "#e6cf9f");
  for (const [x, y] of [[1, 1], [W - 5, 1], [1, H - 5], [W - 5, H - 5]]) { p.rect(x, y, 4, 4, TC_INK); p.rect(x + 1, y + 1, 2, 2, "#ffc93c"); p.dot(x + 1, y + 1, "#fff2b8"); }
  p.g.drawImage(tcScene(element, WIN, WIN, FLOOR), F, F);
  p.rect(F + WIN, F, 1, WIN, TC_INK);                                      // the window's edge
  p.c.className = "tcbody"; return p.c;
}
// The name's ribbon, `w` wide: a light band in the element's colour, outlined, its ends folded behind and notched.
function tcRibbon(element, finish, w, h = 17) {
  const band = tcTone(element, finish).band, p = pxCanvas(w, h + 3);
  for (const side of [0, 1]) { const x0 = side ? w - 12 : 0;
    p.rect(x0, 3, 12, h, TC_INK); p.rect(x0 + 1, 4, 10, h - 2, band[2]);
    for (let k = 0; k < 4; k++) { const x = side ? w - 1 - k : k; p.g.clearRect(x, 3 + Math.floor(h / 2) - (3 - k), 1, 2 * (3 - k) + 1); } }
  p.rect(6, 0, w - 12, h, TC_INK); p.rect(7, 1, w - 14, h - 2, band[1]); p.rect(7, 1, w - 14, 1, "#ffffff"); p.rect(7, h - 2, w - 14, 1, band[0]);
  p.c.className = "tcribbon"; return p.c;
}
function tcMedal(element) {
  const S = 21, m = S / 2, band = (TC_TONES[element] || TC_TONES.fire).band, p = pxCanvas(S, S);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const d = Math.hypot(x + .5 - m, y + .5 - m);
    if (d <= m) p.dot(x, y, d > m - 1.2 ? TC_INK : d > m - 3 ? (x + y < S - 2 ? "#ffe597" : "#ffc93c") : d > m - 4 ? TC_INK : band[0]); }
  const box = el("span", "tcmedal " + element); p.c.className = "tcdisc"; box.appendChild(p.c); box.appendChild(pix(element)); return box;
}
function tcNew(word) {
  const art = new Px(33, 27), m = [16.5, 13.5], pts = [];
  for (let i = 0; i < 24; i++) { const r = i % 2 ? 9.5 : 12.5, t = i * Math.PI / 12; pts.push([m[0] + r * 1.2 * Math.cos(t), m[1] + r * .95 * Math.sin(t)]); }
  art.poly(pts, "Y"); art.ink(1);
  const box = el("span", "tcnew"), c = art.canvas(); c.className = "tcstar"; box.append(c, el("b", "", word)); return box;
}
// digits two pixels to a cell, in ink, no outline: the card's numbers
function digitArt(text) { const chars = [...String(text)].filter(ch => DIGITS[ch]), p = new Px(Math.max(1, chars.length * 8 - 2), 10);
  chars.forEach((ch, i) => { for (let k = 0; k < 15; k++) if (DIGITS[ch][k] === "1") for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) p.set(i * 8 + (k % 3) * 2 + a, Math.floor(k / 3) * 2 + b, "k"); });
  const c = p.canvas(); c.className = "tcdigits"; c.setAttribute("role", "img"); c.setAttribute("aria-label", text); return c; }
function tcGem(kind, value, title) {
  const colour = { hp: "#ff6f9f", atk: "#ff8a3d", qi: "#f2b01e" }[kind], S = 15, p = pxCanvas(S, S);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const d = Math.hypot(x + .5 - S / 2, y + .5 - S / 2);
    if (d <= S / 2) p.dot(x, y, d > S / 2 - 1.1 ? TC_INK : (x - 4) ** 2 + (y - 4) ** 2 < 3 ? "#ffffff" : colour); }
  const g = el("span", "tcgem " + kind); g.setAttribute("aria-label", `${title || ""} ${value}`.trim()); const disc = el("span", "tcdisc2"); p.c.className = "tcdisc"; disc.appendChild(p.c);
  disc.appendChild(kind === "hp" ? pix("heart") : kind === "qi" ? pix("energy") : icon("strike"));
  g.append(disc, digitArt(value)); tipOn(g, () => W.tips?.[kind], { fill: { hp: "var(--pink-dk)", atk: "var(--peach)", qi: "var(--yellow)" }[kind], art: () => kind === "hp" ? pix("heart") : kind === "qi" ? pix("energy") : icon("strike") }); return g;
}
const TEMPER_PIX = { hot: "hot", steady: "steady", sly: "sly" };
// `head` and then the font's own "…", drawn without the letters' 1px shadow, which would smear its dots into dashes
function ellipsed(node, head) { node.textContent = head; node.appendChild(el("i", "ell", "…")); }
// A rare card twinkles: four slow sparkles over its picture window `w` pixels across, gold or pearl.
function tcTwinkle(win, w, finish) {
  if (!finish) return;
  const small = w < 80, cols = finish === "gold" ? ["Y", "y"] : ["l", "p"];
  [[.16, .16, 3], [.82, .12, 2], [.88, .56, 3], [.12, .62, 2]].forEach(([fx_, fy, R], i) => {
    const art = FXART.sparkle(small ? Math.max(2, R - 1) : R, cols[i % 2]), sp = art.canvas();
    sp.classList.add("tctwinkle"); sp.style.left = Math.round(fx_ * w - art.w / 2) + "px"; sp.style.top = Math.round(fy * w - art.h / 2) + "px";
    sp.style.animationDelay = (i * .9).toFixed(1) + "s"; win.appendChild(sp); });
}
// The day's number and how rare it is, on a small ink plate on the frame's bottom bar: No.027 ★ SHINY.
function tcNumber(d) {
  if (!d.number && !d.rarity) return [];
  const tag = el("div", "tcno" + (d.rare ? " " + d.rare : ""));
  if (d.number) tag.appendChild(el("b", "", d.number));
  if (d.rarity) tag.appendChild(el("span", "rar", d.rarity));
  return [tag];
}
// The card, and the burst of rays it stands in. `fresh`: it has just hatched.
function tradingCard(spec, fresh) {
  const d = spec.card, element = d.element, wrap = el("div", "tcwrap"), { W, F, WIN, PAPER } = TC;
  const rays = tcRays(element); wrap.appendChild(rays);
  const card = el("div", "tcard " + element); wrap.appendChild(card);
  const STRIP = 90;                                                         // the quote strip's top: three lines under it
  card.appendChild(tcBody(element, finishOf(d), STRIP));
  const win = el("div", "tcart"); card.appendChild(win);
  windowCreature(win, d.portrait, WIN, WIN, TC.FLOOR);
  card.appendChild(tcMedal(element));
  tcTwinkle(win, WIN, finishOf(d));
  const plate = tcNumber(d); card.append(...plate);
  const rib = tcNameRibbon(d.name, element, finishOf(d), TC, 12); card.appendChild(rib);
  if (fresh) card.appendChild(tcNew(d.new_word));      // after the ribbon: the burst is drawn over it, whole
  const stats = el("div", "tcstats"), labels = d.labels || {};
  for (const [kind, value] of d.facts) stats.appendChild(tcGem(kind, value, labels[kind]));
  card.appendChild(stats);
  const abil = el("div", "tcabil");
  for (const line of d.lines.slice(0, 2)) {
    const row = el("span", "tcline" + (line.star ? " star" : ""));
    row.appendChild(line.star ? icon("special") : pix(TEMPER_PIX[line.kind] || "hot")); row.appendChild(el("b", "", line.tag)); row.setAttribute("aria-label", line.text);
    tipLine(row, line); abil.appendChild(row);
  }
  card.appendChild(abil);
  // at stop-or-go the strip says which place this one holds, with its medal; otherwise it carries the model's line
  if (spec.over) card.appendChild(tcSeat(d.place, spec.over, TC, STRIP, spec.origin));
  else if (d.flavour) { const text = /[㐀-鿿]/.test(d.flavour) ? d.flavour.replace(/\s*"([^"]*)"$/, "「$1」") : d.flavour; const q = el("p", "tcquote"); q.setAttribute("aria-label", text); card.appendChild(q); wrap.quote = [q, text]; }
  // once it is on the page: the ribbon as long as the name, and the quote cut at a word if it is too long
  wrap.fitText = () => {
    rib.fit();
    // the number plate sits on the frame's bottom bar, centred under the picture window, inside the card's outline
    for (const tag of plate) { tag.style.left = Math.max(3, Math.min(W - 3 - tag.offsetWidth, Math.round(F + WIN / 2 - tag.offsetWidth / 2))) + "px"; tag.style.top = TC.H - tag.offsetHeight - 2 + "px"; }
    if (wrap.quote) { const [q, text] = wrap.quote, han = /[㐀-鿿]/.test(text), parts = han ? [...text] : text.split(" ");
      q.textContent = text;
      for (let n = parts.length; q.scrollHeight > q.clientHeight + 1 && n > 1; n--) ellipsed(q, parts.slice(0, n - 1).join(han ? "" : " ").replace(/[\s,.;:!?，。；：！？]+$/, "")); }
  };
  return wrap;
}
// The name's ribbon on card `D`, `top` pixels down: it reaches six pixels over the window and three past the frame, and
// grows left over the window as far as the name needs (never over the medallion). The letters are never squeezed:
// a name longer than that drops to the small letters, and only past that is it cut with "…" (whole in its aria-label).
// A tile's ribbon (`D.inside`) ends at its own frame, so it never reaches into the next tile.
function tcNameRibbon(text, element, finish, D, top) {
  const rib = el("div", "tcname" + (D.inside ? " inside" : "")), nm = el("b", "", text); nm.setAttribute("aria-label", text); rib.style.top = top + "px";
  const end = D.inside ? D.W : D.W + 3, base = end - (D.PAPER - 6), most = end - (D.inside ? 6 : 16);
  const draw = w => { rib.style.left = end - w + "px"; rib.style.width = w + "px"; rib.querySelector("canvas")?.remove(); rib.prepend(tcRibbon(element, finish, w, rib.classList.contains("two") ? 21 : 17)); };
  draw(base); rib.appendChild(nm);
  rib.fit = () => {
    nm.textContent = text; rib.classList.remove("small", "two"); draw(base);
    const room = most - 28; if (nm.scrollWidth <= room) { if (nm.scrollWidth + 28 > base) draw(nm.scrollWidth + 28); return; }
    if (/^[ -~]+$/.test(text)) {                                            // the 8px letters: Latin only, Chinese has no smaller face
      rib.classList.add("small"); if (nm.scrollWidth <= room) { draw(Math.max(base, nm.scrollWidth + 28)); return; }
      rib.classList.add("two"); draw(most);                                 // two lines of them, broken at a space, on a deeper ribbon
      if (nm.scrollWidth <= nm.clientWidth && nm.scrollHeight <= nm.clientHeight) return;
      rib.classList.remove("two"); draw(base); }
    for (let n = [...text].length; nm.scrollWidth > room && n > 1; n--) ellipsed(nm, [...text].slice(0, n - 1).join("").trimEnd());
    draw(Math.max(base, Math.min(most, nm.scrollWidth + 28)));
  };
  return rib;
}
// A ribbon on its own, as long as its words: the title over the challenge, the line under it, a badge.
function tcBanner(cls, element, shiny, ...content) {
  const b = el("div", "tcbanner " + cls), words = el("span", "tcbwords"); words.append(...content); b.appendChild(words);
  // its words' padding leaves room for the folded ends
  b.fit = () => { const w = Math.max(60, Math.ceil(words.scrollWidth)); b.style.width = w + "px"; b.querySelector("canvas")?.remove(); b.prepend(tcRibbon(element, shiny, w)); };
  return b;
}
// a gold disc with a place's number on it
function tcPlaceDisc(place) {
  const S = 15, p = pxCanvas(S, S);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const d = Math.hypot(x + .5 - S / 2, y + .5 - S / 2);
    if (d <= S / 2) p.dot(x, y, d > S / 2 - 1.1 ? TC_INK : x + y < S - 3 ? "#ffe597" : "#ffc93c"); }
  const disc = el("span", "tcdisc2 tcplace"); p.c.className = "tcdisc"; disc.append(p.c, pix("d" + (place + 1))); return disc;
}
// The strip at the foot of the paper saying which place a card holds: its medal and its line.
function tcSeat(place, text, D, strip, origin) {
  const row = el("div", "tcseat"); row.style.left = D.PAPER + 8 + "px"; row.style.right = D.F + 6 + "px"; row.style.top = strip + 4 + "px";
  if (place != null) row.appendChild(tcPlaceDisc(place));
  // one line if it fits; otherwise it breaks only between its parts, each whole, one under the other
  const words = el("b"); partsOf(text).forEach(part => words.appendChild(el("span", "", part)));
  // whose creature it is, a line of its own under the place
  if (origin) { const o = el("span", "origin"); partsOf(origin).forEach(part => o.appendChild(el("i", "", part))); words.appendChild(o); row.classList.add("three"); }
  row.appendChild(words); return row;
}
// The frame, paper, window, creature and medallion of a card `D`, its strip from `strip` down.
function tcShell(view, finish, D, strip, cls = "") {
  const card = el("div", "tcard " + view.element + (cls ? " " + cls : "") + (finish ? " " + finish : "")); card.style.width = D.W + "px"; card.style.height = D.H + "px";
  card.appendChild(tcBody(view.element, finish, strip, D));
  const win = el("div", "tcart"); win.style.left = win.style.top = D.F + "px"; card.appendChild(win);
  windowCreature(win, view, D.WIN, D.WIN, D.FLOOR);
  tcTwinkle(win, D.WIN, finish);
  card.appendChild(tcMedal(view.element));
  return { card, win };
}
// something on the paper of card `D`: from eight pixels after the window to six before the frame, `top` down
function onPaper(node, D, top) { node.style.left = D.PAPER + 8 + "px"; node.style.right = D.F + 6 + "px"; node.style.top = top + "px"; return node; }
function tcGems(facts, labels, D, top) { const row = onPaper(el("div", "tcstats"), D, top); for (const [kind, value] of facts) row.appendChild(tcGem(kind, value, labels[kind])); return row; }
function tcLines(lines, D, top) {
  const abil = onPaper(el("div", "tcabil"), D, top);
  for (const line of lines.slice(0, 2)) {
    const row = el("span", "tcline" + (line.star ? " star" : ""));
    row.appendChild(line.star ? icon("special") : pix(TEMPER_PIX[line.kind] || "hot")); row.appendChild(el("b", "", line.tag)); row.setAttribute("aria-label", line.text);
    tipLine(row, line); abil.appendChild(row);
  }
  return abil;
}
// The challenge: the two cards, yours and the champion's, smaller, VS on a gold disc between them, the title on a
// ribbon over them and who the elements favour on a ribbon under them.
const TV = tcDims(232, 104);
function versusCards(spec) {
  const box = el("div", "tvs"), row = el("div", "tvrow"), fits = [];
  const title = tcBanner("tvtitle", null, true, (spec.title || "").toUpperCase()); fits.push(title);
  spec.sides.forEach((s, i) => {
    if (i) { const vs = el("span", "tvdisc"); const S = 25, p = pxCanvas(S, S);
      for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const d = Math.hypot(x + .5 - S / 2, y + .5 - S / 2);
        if (d <= S / 2) p.dot(x, y, d > S / 2 - 1.2 ? TC_INK : d > S / 2 - 3 ? (x + y < S - 2 ? "#ffe597" : "#ffc93c") : d > S / 2 - 4 ? TC_INK : "#ff5d8f"); }
      p.c.className = "tcdisc"; vs.append(p.c, el("b", "", "VS")); row.appendChild(vs); }
    const d = s.card, STRIP = 80, { card } = tcShell(d.portrait, finishOf(d), TV, STRIP, i ? "foe" : "me");
    const rib = tcNameRibbon(d.name, d.element, finishOf(d), TV, 9); card.appendChild(rib); fits.push(rib);
    card.appendChild(tcGems(d.facts, d.labels || {}, TV, 32));
    card.appendChild(tcLines(d.lines, TV, 52));
    card.appendChild(tcSeat(d.place, s.origin || s.tag, TV, STRIP));   // the place is on the title ribbon: the champion's strip says whose it is
    row.appendChild(card);
  });
  const edge = spec.edge || { text: "" }, words = el("span", "");
  words.append(rich(edge.text));
  const helped = edge.who === "me" ? spec.sides[0].element : edge.who === "foe" ? spec.sides[1].element : null;
  const under = tcBanner("tvedge " + (edge.who || "even"), helped, !helped, ...(edge.who ? [beats(edge.who === "me" ? [spec.sides[0].element, spec.sides[1].element] : [spec.sides[1].element, spec.sides[0].element])] : []), words);
  fits.push(under);
  box.append(title, row, under);
  const sky = spec.weather ? weatherBadge(spec.weather, "tvsky") : null;   // this fight's weather, beside the title
  if (sky) box.appendChild(sky);
  box.fitText = () => { fits.forEach(f => f.fit()); if (sky) sky.style.left = Math.max(28, title.offsetLeft - sky.offsetWidth - 10) + "px"; };
  return box;
}
// A wide card for a lost fight: the creature in its window, its name on the ribbon, a headline, and room for the tips.
const TW = tcDims(400, 140);
// The reward: you won. The card as the hatch drew it, the headline where the temper and special were, its numbers as
// they are now, how much it rested on the strip, sparkles in its window, in the rays.
const TR = tcDims(290, 140);   // a little wider than the hatch card, so the numbers as they are now fit in one row
function rewardCard(spec) {
  const d = spec.card, view = d.portrait, wrap = el("div", "tcwrap mid tnote"), STRIP = 84;
  wrap.appendChild(tcRays(view.element));
  const { card, win } = tcShell(view, finishOf(d), TR, STRIP); wrap.appendChild(card);
  for (const [x, y, R, c] of [[14, 16, 3, "y"], [110, 20, 4, "w"], [18, 66, 2, "w"], [112, 62, 3, "y"], [62, 10, 2, "y"]]) {
    const art = FXART.sparkle(R, c), sp = art.canvas(); sp.classList.add("tcspark"); sp.style.left = x - art.w / 2 + "px"; sp.style.top = y - art.h / 2 + "px"; win.appendChild(sp); }
  const rib = tcNameRibbon(d.name, view.element, finishOf(d), TR, 12); card.appendChild(rib);
  card.appendChild(onPaper(el("div", "tchead", spec.title || ""), TR, 35));
  card.appendChild(tcGems(d.facts, d.labels || {}, TR, 64));
  // the rest's line, then the rewards it carries as one row of tags (what each does is on its key and its plate;
  // written out here, two of them ran past the card's foot)
  const lines = onPaper(el("div", "tclines"), TR, STRIP + 4), perks = spec.lines.filter(l => l.perk);
  lines.append(...spec.lines.filter(l => !l.perk).map(tline));
  if (perks.length) { const row = el("div", "tline perks"); for (const l of perks) { const t = el("span", "chip tag perk " + l.perk); t.append(pix(l.perk), l.tag); t.setAttribute("aria-label", `${l.tag}: ${l.text}`); row.appendChild(t); } lines.appendChild(row); }
  card.appendChild(lines);
  wrap.fitText = () => rib.fit();
  return wrap;
}
// Lost: the headline, the title it earned on a gold ribbon, the blood it had left, and what to try next time.
function lostCard(spec) {
  const view = spec.portrait, wrap = el("div", "tcwrap wide tlost"), STRIP = 74;
  const { card } = tcShell(view, false, TW, STRIP, "lost"); wrap.appendChild(card);
  const rib = tcNameRibbon(spec.name, view.element, false, TW, 12); card.appendChild(rib);
  card.appendChild(onPaper(el("div", "tchead", spec.title || ""), TW, 34));
  const row = onPaper(el("div", "tcrow"), TW, 50), badge = tcBanner("tcbadge", null, true, spec.badge || "");
  row.append(badge, tcGem("hp", spec.hp || "0", spec.hp_label)); card.appendChild(row);
  const lines = onPaper(el("div", "tclines"), TW, STRIP + 4); lines.append(...spec.tips.map(tline)); card.appendChild(lines);
  wrap.fitText = () => { rib.fit(); badge.fit(); };
  return wrap;
}
// ------------------------------------------------------------ titles
// Each title's own picture, twelve pixels square: # the ink, o its colour, w a glint. Drawn at two to a pixel in the
// middle of a rosette, so a title is known by its shape before its words are read.
const TITLE_PIX = {
  "champion": ["............", "#....##....#", "##..#oo#..##", "#o#.#oo#.#o#", "#oo##oo##oo#", "#oooooooooo#", "#oowoooowoo#", "#oooooooooo#", "############", "#oooooooooo#", "############", "............"],
  "untouched": [".##########.", "#oooooooooo#", "#oooowoooo#.", "#oooowoooo#.", "#owwwwwwwo#.", "#oooowoooo#.", ".#ooowooo#..", ".#oooooo#...", "..#ooooo#...", "...#ooo#....", "....###.....", "............"],
  "comeback": ["............", ".###....###.", "#...#..#...#", "#....##....#", "#..........#", "#..........#", ".#oooooooo#.", "..#oooooo#..", "...#oooo#...", "....#oo#....", ".....##.....", "............"],
  "lightning": ["......####..", ".....#oo#...", "....#oo#....", "...#oo#.....", "..#oooo####.", ".#######oo#.", ".....#oo#...", "....#oo#....", "...#oo#.....", "..#o#.......", "..##........", "............"],
  "underdog": [".....##.....", "....#oo#....", "...#oooo#...", "..#oooooo#..", ".#oooooooo#.", "####oooo####", "...#oooo#...", "...#oooo#...", "...#oooo#...", "...#oooo#...", "...######...", "............"],
  "poisoner": ["....####....", "....#..#....", "....#..#....", "...#....#...", "..#......#..", ".#oooooooo#.", "#oowoooowoo#", "#ooooowoooo#", "#owoooooowo#", ".#oooooooo#.", "..########..", "............"],
  "wall": ["############", "#ooo#ooo#oo#", "#ooo#ooo#oo#", "############", "#o#ooo#ooo##", "#o#ooo#ooo##", "############", "#ooo#ooo#oo#", "#ooo#ooo#oo#", "############", "............", "............"],
  "showoff": [".....##.....", ".....##.....", "..#..##..#..", "...#oooo#...", "...#owwo#...", "####owwo####", "####owwo####", "...#owwo#...", "...#oooo#...", "..#..##..#..", ".....##.....", ".....##....."],
  "reckless": ["#.........#.", ".#.......#..", "..#.....#...", "...#...#....", "....#.#.....", ".....#......", "....#.#.....", "...#...#....", "..##...##...", ".#oo...oo#..", "#oo.....oo#.", "............"],
  "hoarder": ["............", "..########..", ".#oooooooo#.", "#oooooooooo#", "############", "#ooo#ww#ooo#", "#ooo#ww#ooo#", "#oooo##oooo#", "#oooooooooo#", "############", "............", "............"],
  "marathon": ["..########..", "..#......#..", "...#oooo#...", "....#oo#....", ".....##.....", ".....##.....", "....#..#....", "...#....#...", "..#..oo..#..", "..#oooooo#..", "..########..", "............"],
  "lucky": [".....##.....", "....#oo#....", "....#oo#....", "#####ow#####", "#oooooooooo#", ".#oooooooo#.", "..#oooooo#..", "..#oo##oo#..", ".#oo#..#oo#.", ".###....###.", "............", "............"],
  "codebreaker": [".####.......", "#oooo#......", "#o..o#......", "#o..o#######", "#oooo#oooooo", ".####.##.#.#", "........#.#.", "............", "............", "............", "............", "............"],
  "pacifist": ["....####....", "...#oooo#...", ".###oooo###.", "#ooo#oo#ooo#", "#oooowwoooo#", ".###owwo###.", "#ooo#oo#ooo#", ".###oooo###.", "...#oooo#...", "....####....", ".....#......", ".....#......"],
  "enough": ["....####....", "..##oooo##..", ".#oooooooo#.", ".#ooooooo#o#", "#oooooooo#o#", "#o#oooooo#o#", "#oo#oooo#oo#", "#ooo#oo#ooo#", ".#ooo##ooo#.", ".#oooooooo#.", "..##oooo##..", "....####...."],
  "went for it": ["..########..", ".#oooooooo#.", ".#o##oo##o#.", ".#o##oo##o#.", ".#oooooooo#.", ".#oooooooo#.", ".#o##oo##o#.", ".#o##oo##o#.", ".#oooooooo#.", "..########..", "............", "............"],
  "one round": ["............", ".###....###.", "#ooo#..#ooo#", "#oooo##oooo#", ".#ooo##ooo#.", "..###.#.###.", ".....##.....", ".....##.....", ".....##.....", "..########..", ".#oooooooo#.", "..########.."]
};
// A rosette: a ring of scallops round a gold disc, two ribbon tails under it, the title's picture in the middle.
function rosette(key, element, locked) {
  const [lt, dk] = (ELCOL[element] || ELCOL.fire), W2 = 64, H2 = 78, p = new Px(W2, H2), cx = 32, cy = 31;
  const gold = locked ? "s" : "Y", face = locked ? "n" : "y", tail = locked ? "s" : lt;
  if (!locked) for (const [x0, lean] of [[16, -1], [36, 1]]) p.poly([[x0, 46], [x0 + 12, 46], [x0 + 12 + lean * 4, 74], [x0 + 6 + lean * 4, 68], [x0 + lean * 4, 74]], tail);
  for (let i = 0; i < 14; i++) { const a = i * Math.PI * 2 / 14; p.disc(cx + Math.cos(a) * 23, cy + Math.sin(a) * 23, 6.5, gold); }
  p.disc(cx, cy, 23, gold); p.disc(cx, cy, 19, face); if (!locked) p.ring(cx, cy, 19, 2, "o");
  const art = TITLE_PIX[key] || TITLE_PIX["one round"];
  art.forEach((row, y) => [...row].forEach((dot, x) => { if (dot === ".") return;
    const c = locked ? (dot === "#" ? "s" : "s") : dot === "#" ? "k" : dot === "w" ? "w" : dk;
    for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) p.set(cx - 12 + x * 2 + a, cy - 12 + y * 2 + b, c); }));
  const c = p.ink(2).edge().canvas(); c.classList.add("rosette"); return c;
}
// A title's small mark: its picture on a gold disc, twenty pixels across, for a tile, a card and the album.
function titleMark(key, element, locked, bare) {
  const n = bare ? 14 : 20, o = (n - 12) / 2, p = new Px(n, n), [, dk] = ELCOL[element] || ELCOL.fire;
  if (!bare) { p.disc(10, 10, 9.5, locked ? "s" : "Y"); p.disc(10, 10, 8, locked ? "n" : "y"); }
  (TITLE_PIX[key] || []).forEach((row, y) => [...row].forEach((dot, x) => { if (dot !== ".") p.set(o + x, o + y, locked ? "s" : dot === "#" ? "k" : dot === "w" ? "w" : bare ? "Y" : dk); }));
  const c = (bare ? p.edge() : p.ink(1)).canvas(); c.classList.add("tmark"); return c;
}
// The end of a run: the title it earned slammed on like a rubber stamp, why on the line under it, and how many of the
// titles this stand has found.
function titleStamp(spec) {
  const card = sheet("tstamp", 400, 126, spec.title || "");
  const slam = el("div", "tslam " + (spec.element || "fire"));
  const medal = rosette(spec.key, spec.element), name = el("div", "tname", spec.name || "");
  slam.append(medal, name); card.appendChild(slam);
  const why = el("div", "twhy", spec.why || ""), foot = el("div", "tfoot");
  foot.appendChild(el("span", "tfound", spec.found || ""));
  if (spec.new) foot.appendChild(el("span", "tnew", spec.new));
  card.append(why, foot);
  const fit = card.fitText; card.fitText = () => { fit(); for (let px = 24; px > 12 && name.scrollWidth > name.clientWidth; px -= 2) name.style.fontSize = px + "px"; };
  return card;
}
// It lands: dropped from above the screen, squashed flat on the paper, a ring of stars thrown out, a thud.
async function stampDown(node) {
  const slam = node.querySelector(".tslam"); if (!slam) return;
  const after = node.querySelectorAll(".twhy, .tfoot"); after.forEach(n => n.style.visibility = "hidden");
  await anim(slam, [{ transform: "rotate(-4deg) scale(2.6)", opacity: 0 }, { transform: "rotate(-4deg) scale(1)", opacity: 1, offset: .55 },
    { transform: "rotate(-4deg) scale(1.12, .84)", offset: .72 }, { transform: "rotate(-4deg) scale(.97, 1.04)", offset: .86 }, { transform: "rotate(-4deg)" }], 420, { easing: "ease-in" });
  sfx.stamp();
  const medal = slam.querySelector(".rosette"), box = node.getBoundingClientRect(), m = medal.getBoundingClientRect(), k = box.width / node.offsetWidth;
  const cx = (m.left - box.left + m.width / 2) / k, cy = (m.top - box.top + m.height * .4) / k;
  for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5, art = FXART.star(4, i % 2 ? "y" : "p", 5).canvas(); art.classList.add("tstar");
    art.style.left = Math.round(cx - art.width / 2) + "px"; art.style.top = Math.round(cy - art.height / 2) + "px"; node.appendChild(art);
    anim(art, [{ transform: "translate(0,0)", opacity: 1 }, { transform: `translate(${Math.round(Math.cos(a) * 58)}px, ${Math.round(Math.sin(a) * 44)}px)`, opacity: 1, offset: .7 },
      { transform: `translate(${Math.round(Math.cos(a) * 66)}px, ${Math.round(Math.sin(a) * 50)}px)`, opacity: 0 }], 620).then(() => art.remove()); }
  after.forEach(n => n.style.visibility = "");
  const tag = node.querySelector(".tnew"); if (tag) anim(tag, [{ transform: "scale(0)" }, { transform: "scale(1.3)", offset: .6 }, { transform: "none" }], 260, { delay: 120, fill: "backwards" });
}
// A burst of light behind the card: rays all round in two light tones, turning a step at a time, sparkles over them.
function tcRays(element) {
  const w = 490, h = 152, cx = w / 2, cy = h / 2, tones = (TC_TONES[element] || TC_TONES.fire).ray.map(rgb), N = 14;
  const c = document.createElement("canvas"); c.width = w; c.height = h; c.className = "tcrays"; const g = c.getContext("2d"), img = g.createImageData(w, h);
  let step = 0;
  const draw = () => {
    const turn = step * Math.PI / N / 3;      // a third of a ray each step
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const a = Math.atan2((y + .5 - cy) * 1.6, x + .5 - cx) + Math.PI + turn, k = Math.floor(a / (Math.PI * 2 / N)) % N, o = (y * w + x) * 4;
      const inRay = (a / (Math.PI * 2 / N)) % 1 < .5;
      if (!inRay) { img.data[o + 3] = 0; continue; }
      const col = tones[k % 2]; img.data[o] = col[0]; img.data[o + 1] = col[1]; img.data[o + 2] = col[2]; img.data[o + 3] = 255; }
    g.putImageData(img, 0, 0);
  };
  draw();
  const box = el("div", "tcburst"); box.appendChild(c);
  for (const [x, y, R, col] of [[60, 28, 4, "w"], [430, 34, 5, "y"], [96, 124, 3, "y"], [400, 120, 4, "w"], [26, 80, 3, "w"], [466, 86, 3, "y"], [180, 14, 2, "w"], [318, 140, 2, "y"]]) {
    const art = FXART.sparkle(R, col), s = art.canvas(); s.style.left = Math.round(x - art.w / 2) + "px"; s.style.top = Math.round(y - art.h / 2) + "px"; box.appendChild(s); }
  const turn = () => { if (!c.isConnected && step) return; step++; draw(); setTimeout(turn, calm ? 1200 : 400); };
  setTimeout(turn, 400);
  return box;
}
// A creature standing in a window `w` by `h`, feet on `floor`: cropped to its pixels and its white edge, as large as the
// window lets it stand, each of its pixels whole screen pixels (redrawn a little smaller to land on them).
function windowCreature(win, view, w, h, floor) {
  win.style.width = w + "px"; win.style.height = h + "px";
  const draw = () => {
    const zk = parseFloat(app.style.getPropertyValue("--k")) || 1;
    if (win.dataset.k === String(zk)) return; win.dataset.k = zk;
    const bounds = (canvas, ink) => { const g = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
      let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
      for (let y = 0; y < canvas.height; y++) for (let x = 0; x < canvas.width; x++) {
        const i = (y * canvas.width + x) * 4; if (!g[i + 3] || (ink && g[i] === HALO[0] && g[i + 1] === HALO[1] && g[i + 2] === HALO[2])) continue;
        x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
      return { x0, y0, w: x1 - x0 + 1, h: y1 - y0 + 1 }; };
    const cut = (canvas, b) => { const c = document.createElement("canvas"); c.width = b.w; c.height = b.h;
      c.getContext("2d").drawImage(canvas, b.x0, b.y0, b.w, b.h, 0, 0, b.w, b.h); return c; };
    const full = spriteOf(view, false), ink = bounds(full, true); if (ink.w < 1) return;
    const roomH = floor - 3, roomW = w - 4, want = Math.min(roomH / ink.h, roomW / ink.w);
    const p = want >= 1 ? Math.ceil(want * zk - 0.05) : zk, u = p / zk;
    let f = Math.min(1, want * zk / p), sprite, edge;
    for (;; f -= 0.01) { const whole = f > 0.985, src = whole ? full : smallSprite(view, f);
      sprite = cut(src, bounds(src, false)); edge = whole ? 2 : 1;
      if (((sprite.height - 2 * edge) * u <= roomH && (sprite.width - 2 * edge) * u <= roomW) || f < 0.3) break; }
    const snap = v => Math.round(v * zk) / zk;
    sprite.className = "tcsprite"; sprite.style.width = sprite.width * u + "px"; sprite.style.height = sprite.height * u + "px";
    sprite.style.left = snap((w - sprite.width * u) / 2) + "px"; sprite.style.top = snap(floor + 1 - (sprite.height - edge) * u) + "px";
    win.querySelector(".tcsprite")?.remove(); win.appendChild(sprite);
  };
  win.redraw = draw; draw();
}
// A square portrait as tall as `beside`, redrawn whenever that changes size: the creature filling it (fillPortrait)
// on its element's sky and floor, a few sparkles behind it.
// `beside` may instead be a number: the portrait's own fixed side.
function squarePortrait(view, beside) {
  const pic = el("div", "ccpic " + view.element);
  for (const [x, y] of [[10, 14], [80, 10], [86, 46], [8, 52]]) { const s = el("i", "spark"); s.style.left = x + "%"; s.style.top = y + "%"; pic.appendChild(s); }
  if (typeof beside === "number") fillPortrait(pic, view, beside);
  else new ResizeObserver(() => fillPortrait(pic, view, beside.offsetHeight)).observe(beside);
  return pic;
}
// A creature filling a square portrait `side` pixels high: cropped to its own pixels and the white edge round them,
// its longer side about 85% of the box, centred across, its feet on a ground line a tenth of the box above the bottom.
// Each of its pixels is a whole number of screen pixels: at a page pixel or more a pixel, the smallest whole number
// that reaches the size, the creature redrawn a little smaller (smallSprite) to land on it; under that, one page pixel
// to each of the redrawn creature's, as the portraits always were.
function fillPortrait(pic, view, side) {
  const zk = parseFloat(app.style.getPropertyValue("--k")) || 1;        // screen pixels to one of the page's
  if (!side || pic.dataset.side === side + "/" + zk) return;
  pic.dataset.side = side + "/" + zk; pic.style.width = pic.style.height = side + "px";
  pic.redraw = () => fillPortrait(pic, view, side);     // again when the page is shown at another size
  const inner = side - 2, ground = Math.round(inner * 0.9);
  const bounds = (canvas, ink) => { const g = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
    let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
    for (let y = 0; y < canvas.height; y++) for (let x = 0; x < canvas.width; x++) {
      const i = (y * canvas.width + x) * 4; if (!g[i + 3] || (ink && g[i] === HALO[0] && g[i + 1] === HALO[1] && g[i + 2] === HALO[2])) continue;
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    return { x0, y0, w: x1 - x0 + 1, h: y1 - y0 + 1 }; };
  const cut = (canvas, b) => { const c = document.createElement("canvas"); c.width = b.w; c.height = b.h;
    c.getContext("2d").drawImage(canvas, b.x0, b.y0, b.w, b.h, 0, 0, b.w, b.h); return c; };
  const full = spriteOf(view, false), ink = bounds(full, true);
  if (ink.w < 1) return;
  const want = 0.85 * inner / Math.max(ink.w, ink.h);       // page pixels to one of the creature's
  // p: screen pixels to each drawn pixel; f: the creature's own size, redrawn (1 = as it is)
  const p = want >= 1 ? Math.ceil(want * zk - 0.05) : zk;
  let f = Math.min(1, want * zk / p), sprite, edge, u = p / zk;
  for (;; f -= 0.02) {
    const whole = f > 0.97, src = whole ? full : smallSprite(view, f);
    sprite = cut(src, bounds(src, false)); edge = whole ? 2 : 1;
    if (((sprite.height - 2 * edge) * u <= ground - 2 && sprite.width * u <= inner) || f < 0.3) break;
  }
  const snap = v => Math.round(v * zk) / zk;
  sprite.className = "ccsprite";
  sprite.style.width = sprite.width * u + "px"; sprite.style.height = sprite.height * u + "px";
  sprite.style.left = snap((inner - sprite.width * u) / 2) + "px";
  sprite.style.top = snap(ground - (sprite.height - edge) * u) + "px";
  pic.style.setProperty("--floor-at", ground + "px");
  pic.querySelector(".ccsprite")?.remove(); pic.appendChild(sprite);
}
// A creature at a smaller size for a portrait (`f` of its own, under 1): each new pixel covers one or two of the old
// ones each way; the outline wins wherever it touches, so the shape stays closed, otherwise the colour it has most of.
function smallSprite(view, f) {
  const H = Math.round(SIDE * f), out = [], from = i => Math.floor(i / f), to = i => Math.max(from(i) + 1, Math.floor((i + 1) / f));
  for (let y = 0; y < H; y++) for (let x = 0; x < H; x++) {
    const block = [];
    for (let v = from(y); v < Math.min(SIDE, to(y)); v++) for (let u = from(x); u < Math.min(SIDE, to(x)); u++) block.push(view.pixels[v * SIDE + u]);
    if (block.includes("k")) { out.push("k"); continue; }
    const counts = {}; for (const ch of block) if (ch !== ".") counts[ch] = (counts[ch] || 0) + 1;
    const best = Object.entries(counts).sort((p, q) => q[1] - p[1])[0];
    out.push(best && best[1] * 2 >= block.length ? best[0] : ".");
  }
  const colour = { k: rgb(themed("--creature-ink") || "#2b2320"), g: [255, 201, 60], a: [255, 93, 143], w: [255, 255, 255], r: [255, 150, 172] };
  for (const [letter, hex] of Object.entries(view.palette || {})) colour[letter] = rgb(hex);
  const top = Math.max(0, Math.floor(H * view.span[0]) - 1), bot = Math.min(H, Math.ceil(H * view.span[1]) + 1);
  const c = document.createElement("canvas"); c.width = H; c.height = bot - top;
  const g = c.getContext("2d");
  for (let y = top; y < bot; y++) for (let x = 0; x < H; x++) {
    let col = colour[out[y * H + x]];
    if (!col && [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => { const xx = x + dx, yy = y + dy; return xx >= 0 && yy >= 0 && xx < H && yy < H && out[yy * H + xx] !== "."; })) col = HALO;
    if (col) { g.fillStyle = `rgb(${col.join(",")})`; g.fillRect(x, y - top, 1, 1); }
  }
  c.style.width = H + "px"; c.style.height = (bot - top) + "px"; c.setAttribute("role", "img"); c.setAttribute("aria-label", view.name);
  return c;
}
// The largest of three quarters and two thirds at which the creature stands whole in a box `room` pixels high.
const portraitOf = (view, room) => { for (const f of [3 / 4, 2 / 3, 1 / 2]) if (Math.ceil(SIDE * f * view.span[1]) - Math.floor(SIDE * f * view.span[0]) + 2 <= room) return smallSprite(view, f); return smallSprite(view, 1 / 2); };
// A creature in a panel: drawn exactly as on the stage, one of its pixels to one of the stage's, with its white
// sticker edge, standing on the card picture's own sky and floor in its element's colours, with a few sparkles.
function portraitBox(view, width = 98, cls = "", height = 0) {
  const pic = el("div", "pic " + view.element + (cls ? " " + cls : "")), c = spriteOf(view, false);
  pic.style.width = width + "px"; c.style.left = Math.round((width - 2 - SIDE) / 2) + "px"; pic.appendChild(c);
  // a short box: the feet six pixels above its floor's bottom edge, whatever the creature's height
  if (height) { pic.style.height = height + "px"; c.style.top = Math.round(height - 2 - 6 - SIDE * view.span[1]) + "px"; }
  for (const [x, y] of [[8, 70], [width - 14, 30], [width - 20, 80], [14, 22]]) { const sp = el("i", "spark"); sp.style.left = x + "px"; sp.style.top = y + "px"; pic.appendChild(sp); }
  return pic;
}
// The end of a run that took a step: the podium whole, and the words on a banner in the sky above it.
function bannerNode(spec) {
  const b = el("div", "skybanner"), row = el("div", "brow");
  row.append(ribbon(spec.title), chip("gold", spec.badge)); b.appendChild(row);
  return b;
}
function placeBanner(node) {
  scene.querySelectorAll(".bunting").forEach(n => n.remove());   // the banner takes the sky
  // as high as the stage allows, and the creatures' highest pixel must stay two pixels clear below it
  node.style.top = "2px";
  fitBanner();
}
// With the banner up, the steps come closer in height until every creature's highest pixel is two pixels below it.
function fitBanner() {
  const banner = panel.querySelector(".skybanner"); if (!banner) return;
  const zk = stageEl.getBoundingClientRect().width / stageEl.clientWidth;
  const clear = () => { const b = banner.getBoundingClientRect().bottom;
    return [...scene.querySelectorAll(".actor")].every(a => { const c = a.querySelector(".body canvas").getBoundingClientRect(), r = a.getBoundingClientRect();
      const top = c.top + (parseFloat(a.style.getPropertyValue("--topx")) || 0) * zk;
      return r.right < banner.getBoundingClientRect().left || r.left > banner.getBoundingClientRect().right || top >= b + 2 * zk - .5; }); };
  const steps = scene.querySelector(".steps"); steps.classList.remove("tight");
  for (let inc = 8; inc >= 0; inc -= 2) { sizeSteps(inc); if (clear()) return; }
  steps.classList.add("tight"); sizeSteps(0);   // last: the plates a little higher on their steps, the feet a little deeper
}
// Where a panel goes: the end screen's banner in the sky, the challenge across the whole stage, the rest centred.
const panelPlace = spec => spec.kind === "crowned" ? "sky" : spec.kind === "versus" ? "vs" : spec.where || "";
function panelNode(spec) {
  if (spec.kind === "card") return tradingCard(spec, spec.fresh);
  if (spec.kind === "versus") return versusCards(spec);
  if (spec.kind === "note") return rewardCard(spec);
  if (spec.kind === "lost") return lostCard(spec);
  if (spec.kind === "title") return titleStamp(spec);
  if (spec.kind === "crowned") return bannerNode(spec);
  const c = el("div", "card pill");
  if (spec.title) c.appendChild(el("h2", "", spec.title));
  if (spec.versus) {
    const vs = el("div", "vs");
    spec.versus.forEach((view, i) => { if (i) vs.appendChild(el("h2", "", "VS")); const pic = el("div", "pic"); pic.appendChild(spriteOf(view, false)); vs.appendChild(pic); });
    c.appendChild(vs);
  }
  const chips = el("div", "chips");
  // On a card an element chip says what it means as well as showing it.
  for (const chip of spec.chips || []) {
    if (!chip.element) { chips.appendChild(el("span", "chip " + (chip.kind || ""), chip.text)); continue; }
    const c2 = el("span", "elchip " + chip.element); c2.append(pix(chip.element), el("span", "", "")); c2.lastChild.append(STANDIN.sentence(chip.text || W.elements[chip.element])); chips.appendChild(c2);
  }
  if (spec.portrait || spec.name) {
    const head = el("div", "head"), side = el("div");
    if (spec.portrait) { const pic = el("div", "pic"); pic.appendChild(spriteOf(spec.portrait, false)); head.appendChild(pic); }
    if (spec.over) { const o = el("div", "soft parts"); partsOf(spec.over).forEach(part => o.appendChild(el("span", "", part))); side.appendChild(o); }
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
    const p = el("p", (para.soft ? "soft" : "") + (para.bold && !para.text ? " heading" : ""));
    if (para.bold) p.append(el("b", "", para.bold));
    p.append(STANDIN.sentence(para.text || "")); c.appendChild(p);
  }
  if (spec.list && spec.list.length) { const list = el("ul"); for (const item of spec.list) { const li = el("li"); li.append(STANDIN.sentence(item)); list.appendChild(li); } c.appendChild(list); }
  return c;
}
// Looking at somebody's card: only when nothing else is in the way. One CLOSE on the card's top-right corner,
// above every layer of the scene; Esc or a click off the card closes it too. The word box keeps its focus, so
// typing goes on, and the box under the stage says what the creature's temper and special do until it closes.
let peekSaid = null;
function inspect(spec) {
  if (!panel.hidden || !spec) return;
  const node = panelNode(spec), shut = optButton(W.close, "close cornerclose peekclose", () => closePeek());
  keycap(shut, W.key_esc); shut.prepend(shut.lastChild);
  (node.querySelector(".tcard") || node).appendChild(shut);
  peekSaid = [sayBox.dataset.text || "", sayBox.classList.contains("hot")];
  showPanel(node); panel.dataset.peek = "1"; sfx.tick();
  if (spec.say) say(spec.say);
  panel.onclick = e => { if (!e.target.closest(".tcard")) closePeek(); };
  keys.querySelector("input:not(:disabled)")?.focus({ preventScroll: true });
}
function peekable(node, view) {
  node.tabIndex = 0; node.setAttribute("role", "button"); node.setAttribute("aria-label", `${W.look_at} ${view.name}`);
  node.addEventListener("click", () => inspect(view.panel));
  node.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); inspect(view.panel); } });
}

// ------------------------------------------------------------ tap to explain
// A chip, an icon or a number with no words on it says what it is in a small bubble: a click or a tap on it, or a
// mouse resting on it a moment. `what` hands back [name, line], words the game sent (W.tips); the page writes none.
// `look` dresses the bubble's head: `fill` is the colour of the thing explained, `art` its picture (by default a copy
// of the thing's own icon), `cls` a class for the picture's colours. One bubble at a time, inside the stage; it goes
// on a click anywhere, Esc, the next move, or after four seconds.
const TIP_FOR = 4000, TIP_HOVER = 450;
let tipBox = null, tipAt = null, tipTimer = 0, hoverTimer = 0;
function tipOn(node, what, look = {}) { node._tip = what; node._look = look; node.classList.add("tippable"); }
// a temper or special row on a card: its name and what it does, in the temper's blue or the special's lilac; another
// row (the seat's bonus) says its own line on gold
function tipLine(row, line) {
  const fill = line.star ? "var(--lilac)" : line.tip?.[0] === "temper" ? "var(--blue)" : "var(--yellow)";
  tipOn(row, () => (line.tip && W.tips?.[line.tip[0]]?.[line.tip[1]]) || [line.tag, line.text], { fill });
}
// A copy of a picture on the page, canvases and all, to stand in a bubble's head.
function artOf(node) {
  if (!node) return null;
  const copy = node.cloneNode(true), from = [node, ...node.querySelectorAll("canvas")].filter(n => n.tagName === "CANVAS");
  const to = [copy, ...copy.querySelectorAll("canvas")].filter(n => n.tagName === "CANVAS");
  from.forEach((c, i) => { to[i].width = c.width; to[i].height = c.height; to[i].getContext("2d").drawImage(c, 0, 0); });
  for (const n of [copy, ...copy.querySelectorAll("*")]) { n.removeAttribute?.("id"); n.classList?.remove("tippable", "now"); n.removeAttribute?.("aria-label"); }
  copy.setAttribute("aria-hidden", "true"); return copy;
}
function closeTip() { clearTimeout(tipTimer); tipBox?.remove(); tipBox = tipAt = null; }
// the numbers in a line (+2, 4, 3/3) in the accent colour; the words stay ink
function tipWords(line) {
  const body = el("span", "tipbody");
  String(line).split(/([+\-\u2212]?\d+(?:\/\d+)?%?)(?![A-Za-z])/).forEach((part, i) => { if (part) body.appendChild(i % 2 ? el("em", "", part) : document.createTextNode(part)); });
  return body;
}
function showTip(node, hovered = false) {
  const said = node._tip && node._tip(); if (!said || !said[0]) return;
  closeTip();
  const look = node._look || {}, [name, line] = said;
  const box = el("div", "tip" + (hovered ? " hovered" : "")), card = el("div", "tipcard"), head = el("div", "tiphead" + (look.cls ? " " + look.cls : ""));
  if (look.fill) head.style.setProperty("--tip-fill", look.fill);
  const art = look.art ? look.art() : artOf(node.matches("svg, canvas") ? node : node.querySelector("svg, canvas"));
  if (art) { const holder = el("span", "tipart"); holder.appendChild(art); head.appendChild(holder); }
  head.appendChild(el("b", "", name)); card.appendChild(head);
  if (line) card.appendChild(tipWords(line));
  box.append(card, el("i", "tiptail"));
  box.setAttribute("role", "tooltip"); stageEl.appendChild(box); tipBox = box; tipAt = node;
  placeTip(box, node);
  // in: three steps of a small scale, from the tail, as the champion's bubble does; none for less motion
  if (!calm) box.animate([{ transform: "scale(.5)" }, { transform: "scale(1.08)" }, { transform: "none" }], { duration: 150, easing: "steps(3, end)" });
  tipTimer = setTimeout(closeTip, TIP_FOR);
}
// Where a bubble goes, in stage pixels. Nearness first: it touches the thing tapped, a few pixels off, under it if it
// can, else over it, else to its right, else its left, with its tail pointing at it; narrower before it goes further.
// It may cover the rest of the same card or plate, scenery, the edge of the other card; never the thing tapped, the
// champion's intent bubble or (in a fight) a fighter's face; and of the touching spots, the one that hides least.
// Only the top bar's wheel, weather and ladder, above the stage in a fight, drop into the nearest free sky below the
// plates, tail up toward them.
const TIP_NEVER = Infinity, TIP_OTHER = 40, TIP_OWN = 3, TIP_BODY = 1, TIP_GAP = 5;
function tipRects(node) {
  const sr = stageEl.getBoundingClientRect(), zk = sr.width / stageEl.clientWidth || 1;
  const R = n => { const r = n.getBoundingClientRect(); return { x: (r.left - sr.left) / zk, y: (r.top - sr.top) / zk, w: r.width / zk, h: r.height / zk }; };
  const seen = n => n && n.isConnected && !n.hidden && n.getClientRects().length && getComputedStyle(n).visibility !== "hidden";
  const rects = [], fight = !stageEl.classList.contains("carded"), up = !stageEl.contains(node);
  if (seen(arena.bubble)) rects.push({ ...R(arena.bubble), cost: TIP_NEVER, what: "intent" });
  // a card: its own rows may be covered, a little; another card's, more; never its picture's top half
  const own = node.closest(".tcard");
  for (const c of panel.querySelectorAll(".tcard")) if (seen(c) && !panel.hidden) {
    rects.push({ ...R(c), cost: c === own ? TIP_OWN : TIP_OTHER / 4, what: "card" });
    for (const w of c.querySelectorAll(".tcart, .tcnew")) if (seen(w)) { const r = R(w); rects.push({ ...r, h: r.h / 2, cost: 30, what: "picture" }); }
  }
  if (fight) {
    const plate = node.closest(".hudbox");
    // a plate: its own rows may be covered a little; the other plate's empty corners a little more; the other
    // plate's words and bars (or any plate's, for the top bar's items) much more
    for (const p of hud.querySelectorAll(".hudbox")) if (seen(p)) {
      rects.push({ ...R(p), cost: p === plate ? TIP_OWN : TIP_OWN * 2, what: "plate" });
      if (p !== plate) for (const row of p.querySelectorAll(".r1, .r2")) for (const part of row.children) if (seen(part)) rects.push({ ...R(part), cost: TIP_OTHER * 2, what: "plate words" });
    }
    for (const a of stageEl.querySelectorAll("#scene .actor")) if (seen(a)) {
      const r = R(a), s = r.w / (a.offsetWidth || 96), v = k => parseFloat(a.style.getPropertyValue(k)) || 0;
      const top = r.y + v("--topx") * s, bot = r.y + (v("--botx") || a.offsetHeight) * s, lx = r.x + (v("--lx") || 0) * s, rx = r.x + (v("--rx") || a.offsetWidth) * s, face = (bot - top) * .55;
      rects.push({ x: lx, y: top, w: rx - lx, h: face, cost: TIP_NEVER, what: "face" }, { x: lx, y: top + face, w: rx - lx, h: bot - top - face, cost: TIP_BODY, what: "body" });
    }
  }
  return { R, rects, up };
}
function placeTip(box, node) {
  const SW = stageEl.clientWidth, SH = stageEl.clientHeight, EDGE = 1;
  const { R, rects, up } = tipRects(node), t = R(node);
  const over = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
  const tx = t.x + t.w / 2, ty = t.y + t.h / 2, inX = x => x >= EDGE && x <= SW - EDGE, inY = y => y >= EDGE && y <= SH - EDGE;
  const costOf = at => { if (over(at, t)) return TIP_NEVER; let c = 0; for (const r of rects) { const o = over(at, r); if (o) c += r.cost * o; } return c; };
  let best = null;
  if (!up) {
    // the four sides in order; along each side, every spot from which the tail can reach the thing
    const SIDES = [["down", 0], ["up", 400], ["right", 800], ["left", 1200]];
    for (const width of [190, 160, 136, 118, 230, 100]) {
      if (width > SW - 2 * EDGE) continue;
      box.style.maxWidth = width + "px"; box.style.left = "0px"; box.style.top = "0px";
      const w = box.offsetWidth, h = box.offsetHeight;
      for (const [side, order] of SIDES) {
        const spots = [];
        if (side === "down" || side === "up") {
          const y = side === "down" ? t.y + t.h + TIP_GAP : t.y - TIP_GAP - h;
          if (!inY(y) || !inY(y + h)) continue;
          for (let x = Math.max(EDGE, t.x - w + 14); x <= Math.min(SW - w - EDGE, t.x + t.w - 14); x += 2) spots.push([x, y]);
          if (!spots.length) { const x = Math.max(EDGE, Math.min(SW - w - EDGE, tx - w / 2)); if (tx - x >= 6 && x + w - tx >= 6) spots.push([x, y]); }
        } else {
          const x = side === "right" ? t.x + t.w + TIP_GAP : t.x - TIP_GAP - w;
          if (!inX(x) || !inX(x + w)) continue;
          for (let y = Math.max(EDGE, t.y - h + 12); y <= Math.min(SH - h - EDGE, t.y + t.h - 12); y += 2) spots.push([x, y]);
          if (!spots.length) { const y = Math.max(EDGE, Math.min(SH - h - EDGE, ty - h / 2)); if (ty - y >= 5 && y + h - ty >= 5) spots.push([x, y]); }
        }
        for (const [x, y] of spots) {
          const hidden = costOf({ x, y, w, h }); if (hidden === TIP_NEVER) continue;
          // what it hides first, then the side's order, then centred on the thing, then the width it wanted
          const cost = hidden + order + Math.abs((side === "down" || side === "up" ? x + w / 2 - tx : y + h / 2 - ty)) + Math.abs(width - 190) * 2;
          if (!best || cost < best.cost) best = { cost, x, y, width, side };
        }
      }
      if (best && best.cost < 1500) break;     // touching, hiding little: no need to squeeze the words
    }
  }
  if (!best) {
    // the top bar's items (and, if nothing touching was possible, anything): the nearest spot that covers no plate,
    // face or intent bubble, tail toward the thing
    for (const width of [190, 230, 160, 136, 270, 118]) {
      if (width > SW - 2 * EDGE) continue;
      box.style.maxWidth = width + "px"; box.style.left = "0px"; box.style.top = "0px";
      const w = box.offsetWidth, h = box.offsetHeight;
      for (let y = EDGE; y <= SH - h - EDGE; y += 1) for (let x = EDGE; x <= SW - w - EDGE; x += 2) {
        if (over({ x: x - TIP_GAP, y: y - TIP_GAP, w: w + 2 * TIP_GAP, h: h + 2 * TIP_GAP }, t)) continue;
        const hidden = costOf({ x, y, w, h }); if (hidden === TIP_NEVER) continue;
        const cx = Math.max(x, Math.min(x + w, tx)), cy = Math.max(y, Math.min(y + h, ty));
        const cost = hidden * 20 + Math.hypot(cx - tx, cy - ty) * 2 + Math.abs(width - 190);
        if (!best || cost < best.cost) best = { cost, x, y, width };
      }
      if (best && best.cost < 1500) break;
    }
  }
  if (!best) best = { x: EDGE, y: EDGE, width: Math.min(190, SW - 2 * EDGE) };
  box.style.maxWidth = best.width + "px"; box.style.left = best.x + "px"; box.style.top = best.y + "px";
  // the tail: always, on the side that faces the thing tapped, as near its middle as the bubble's corners allow
  const tail = box.querySelector(".tiptail"), w = box.offsetWidth, h = box.offsetHeight;
  const side = best.side || (t.y + t.h <= best.y ? "down" : t.y >= best.y + h ? "up" : t.x + t.w <= best.x ? "right" : "left");
  const edge = { down: "up", up: "down", right: "left", left: "right" }[side];   // the bubble's edge the tail leaves from
  tail.className = "tiptail " + edge; tail.hidden = false;
  if (edge === "up" || edge === "down") tail.style.left = Math.round(Math.max(5, Math.min(w - 13, tx - best.x - 4))) + "px";
  else tail.style.top = Math.round(Math.max(4, Math.min(h - 12, ty - best.y - 4))) + "px";
  box.style.transformOrigin = edge === "up" ? `${tx - best.x}px 0` : edge === "down" ? `${tx - best.x}px 100%` : edge === "left" ? `0 ${ty - best.y}px` : `100% ${ty - best.y}px`;
}
// a click on an explainable thing explains it and does nothing else (a plate's own click opens its card); anywhere
// else, it closes the bubble
addEventListener("click", e => {
  const node = e.target.closest?.(".tippable");
  if (node && stageEl.closest("#app")?.contains(node) && !node.closest("button")) {
    e.preventDefault(); e.stopPropagation();
    if (tipAt === node && tipBox && !tipBox.classList.contains("hovered")) closeTip(); else showTip(node);
    return;
  }
  closeTip();
}, true);
addEventListener("keydown", e => { if (e.key === "Escape" && tipBox) { e.preventDefault(); e.stopImmediatePropagation(); closeTip(); } }, true);
// a mouse resting on one: after a moment, the same bubble, gone when the mouse leaves
addEventListener("pointerover", e => {
  if (e.pointerType !== "mouse") return;
  const node = e.target.closest?.(".tippable"); clearTimeout(hoverTimer);
  if (!node || node === tipAt || node.closest("button")) return;
  hoverTimer = setTimeout(() => { if (node.isConnected && node.matches(":hover")) showTip(node, true); }, TIP_HOVER);
});
addEventListener("pointerout", e => {
  if (e.pointerType !== "mouse") return;
  const node = e.target.closest?.(".tippable"); if (!node || (e.relatedTarget && node.contains(e.relatedTarget))) return;
  clearTimeout(hoverTimer); if (tipAt === node && tipBox?.classList.contains("hovered")) closeTip();
});

// The music is in music.js. If that file is missing the game is silent
// between its sound effects and otherwise the same.
const HAS_MUSIC = typeof music !== "undefined";
const tunes = HAS_MUSIC ? music : { play() {}, stop() {}, hurry() {}, set() {} };
// For testing only: ?mute=1 starts the page silent (the speaker key still turns it back on). A player's page is never muted.
// Music and effects are remembered on this browser (the settings menu); ?mute=1 starts both off, for testing, and
// saves nothing, so a player's page keeps its own choice.
const MUTED = new URLSearchParams(location.search).has("mute");
const sound = { music: MUTED ? false : localStorage.music !== "0", effects: MUTED ? false : localStorage.effects !== "0" };
if (!sound.effects) sfx.toggle();
tunes.set(sound.music);
function setSound(kind, on) {
  sound[kind] = on;
  if (kind === "effects" && sfx.on !== on) sfx.toggle();
  if (kind === "music") tunes.set(on);
  if (!MUTED) localStorage[kind] = on ? "1" : "0";
  speaker();
}
// The speaker in the top bar is the master: lit while either plays; pressed, it silences both, or brings both back.
function speaker() { const on = sound.music || sound.effects, b = $("mute"); b.replaceChildren(pix(on ? "sound" : "mute")); b.setAttribute("aria-label", on ? W.sound_on : W.sound_off); }
// Which place is being fought for: 0 is first place, and has its own music.
let SEAT = null;

// ------------------------------------------------------------ the fight: two creatures facing each other
const MAX_QI = 3;
const arena = {
  parts: {}, state: {},
  open(me, foe, still) {
    clearStage(); backdrop("fight"); STANDIN.mine(me.name);
    tunes.hurry(false); tunes.play(SEAT === 0 ? "boss" : "battle");
    this.dimmer = el("div", "dim"); this.banner = el("div", "banner"); fx.append(this.dimmer, this.banner);
    // A creature drawn from the side is turned to look at its opponent: the champion on the right looks left, the player's
    // looks right. Its letters are mirrored, so everything measured from them (its front, a shield) agrees.
    const turned = (card, side) => {
      if (!card.faces || card.faces === (side === "me" ? "right" : "left")) return card;
      const flip = s => s && Array.from({ length: SIDE }, (_, y) => [...s.slice(y * SIDE, y * SIDE + SIDE)].reverse().join("")).join("");
      return Object.assign({}, card, { pixels: flip(card.pixels), blink: flip(card.blink), faces: side === "me" ? "right" : "left" });
    };
    const make = (view, side) => {
      view = Object.assign({}, view, { card: turned(view.card, side) });
      // One plate: who and what it is; its life; its energy, temper and special. Nothing is written on the sky.
      const box = el("div", "hudbox pill " + side), r1 = el("div", "r r1"), life = el("div", "r r2 life"), segs = el("span", "segs"), r3 = el("div", "r r3");
      const hp = el("span", "hp"), pips = el("span", "pips"), tag = el("span", "tag", W.poisoned);
      // The name and its element chip are one run of words: a long name breaks into two even lines and the chip rides on the last.
      const line = el("span", "nmline"); const nm = el("span", "nm pill hudname"); const nb = el("b", "name2"); nb.append(nameParts(view.name)); nm.appendChild(nb);
      const elc = elementChip(view.card.element); tipOn(elc, () => W.tips?.element[view.card.element], { fill: `var(--${view.card.element})`, art: () => artOf(elc) }); line.append(nm, elc);
      r1.append(el("span", "tagchip" + (side === "me" ? " mine" : ""), side === "me" ? W.you : W.champion), line);
      // the rewards that change a round, as small icons after the name: THORNS, LEECH
      for (const perk of view.perks || []) { const p = el("span", "perk " + perk.key); p.appendChild(pix(perk.key)); p.setAttribute("aria-label", `${perk.name}: ${perk.text}`); tipOn(p, () => [perk.name, perk.text], { fill: perk.key === "leech" ? "var(--coral)" : "var(--mint)" }); line.appendChild(p); }
      const [temper, special] = partsOf(view.traits);
      life.append(pix("heart"), segs, hp, tag); tag.hidden = true; tipOn(tag, () => W.tips?.poisoned, { fill: "var(--lilac)", art: () => pix("drop"), cls: "venom" });
      // The special by its name and the star; the word "special" is what the star says.
      // energy and its pips on the left; the temper and the special as two small tags on the right
      const energy = el("span", "energy"); energy.append(el("span", "elabel", W.energy || ""), pips);
      // ENERGY 2/3 as it stands when it is tapped
      tipOn(energy, () => W.tips && [`${W.tips.energy[0]} ${this.state[side]?.qi ?? 0}/${MAX_QI}`, W.tips.energy[1]], { fill: "var(--yellow)", art: () => artOf(pips) });
      const tags = el("span", "htags"), tt = el("span", "htag temper", temper); tags.appendChild(tt); tipOn(tt, () => W.tips?.temper[view.temper], { fill: "var(--blue)", art: () => pix(TEMPER_PIX[view.temper] || "hot") });
      if (special) { const sp = el("span", "htag sp"); sp.append(icon("special"), el("span", "", special.replace(/^(SPECIAL|绝招)\s*/, ""))); tags.appendChild(sp); tipOn(sp, () => W.tips?.special[view.special], { fill: "var(--lilac)" }); }
      r3.append(energy, tags);
      box.append(r1, life, r3);
      peekable(box, view);
      hud.appendChild(box);
      // A fighter is drawn a third larger (four screen pixels to each of its own) when it then still stands clear of
      // its plate, feet on the pad; a tall one that would not stays at its usual size.
      const room = stageEl.clientHeight - 9 + 8 - (box.offsetTop + box.offsetHeight + 6), tall = (view.card.span[1] - view.card.span[0]) * SIDE * 4 / 3;
      const scale = tall + 2 <= room ? 4 / 3 : 1, actor = actorOf(view.card, side, scale); scene.appendChild(actor);
      return { view: view.card, scale, side, box, life, r3, segs, hp, pips, tag, actor, body: actor.querySelector(".body"), shield: actor.querySelector(".shield"), badge: actor.querySelector(".badge"), dir: side === "me" ? 1 : -1, element: view.card.element };
    };
    this.parts = { me: make(me, "me"), foe: make(foe, "foe") };
    this.state = { me: {}, foe: {} };
    this.bubble = el("div", "bubble"); this.bubble.hidden = true;
    this.parts.foe.actor.appendChild(this.bubble);
    this.sync(me, foe);
    this.fitPlates(); document.fonts.ready.then(() => this.fitPlates());
    if (still) return Promise.resolve();
    return Promise.all(Object.values(this.parts).map(p =>
      anim(p.actor, [{ transform: `translateX(${-170 * p.dir}%)` }, { transform: "none" }], 460, { easing: "cubic-bezier(.3, 1.4, .5, 1)" })));
  },
  // A plate stays three rows high: a name too long for one line gives its element chip to the life row.
  // A creature never comes within six pixels of its plate. One that would steps in toward the middle, but
  // stays forty pixels short of it, room for a bubble between the two; if that is still not enough it stands
  // lower, down to a pixel over the floor, and its pad moves up to stay whole. Run again whenever the plates change, and once the
  // letters have loaded, since the plates widen with them.
  fitPlates() {
    const zk = stageEl.getBoundingClientRect().width / stageEl.clientWidth, RAISE = 9, LEAST = 1;
    // Whether this creature, stepped in and lowered as far as it may go, stands clear of its plate.
    const fit = p => {
      const a = p.actor, me = p.side === "me", at = me ? "left" : "right", pad = a.querySelector(".pad");
      a.style[at] = ""; a.style.bottom = ""; pad.style.top = "";
      const v = n => parseFloat(a.style.getPropertyValue(n)), W = a.offsetParent.clientWidth;
      // where it stands, not where its entrance or bob has carried it this moment, in stage pixels
      const hb = p.box.getBoundingClientRect(), o = a.offsetParent.getBoundingClientRect();
      const hud = { left: (hb.left - o.left) / zk, right: (hb.right - o.left) / zk, bottom: (hb.bottom - o.top) / zk };
      const shows = () => ({ top: a.offsetTop + v("--topx") - 2, left: a.offsetLeft + v("--lx") - 2, right: a.offsetLeft + v("--rx") + 2 });
      const clear = c => c.top >= hud.bottom + 6 || (me ? c.left >= hud.right + 6 : c.right <= hud.left - 6);
      let c = shows();
      if (clear(c)) return true;
      const need = Math.ceil(me ? hud.right + 6 - c.left : c.right - (hud.left - 6)), base = 56;
      const room = Math.floor(me ? W / 2 - 40 - (a.offsetLeft + v("--rx") + 2) : (a.offsetLeft + v("--lx") - 2) - (W / 2 + 40));
      a.style[at] = base + Math.max(0, Math.min(need, room)) + "px";
      if (need <= room) return true;
      c = shows();
      const lower = Math.min(RAISE - LEAST, Math.ceil(hud.bottom + 6 - c.top));
      if (lower > 0) {
        a.style.bottom = `calc(var(--botx) - var(--side) + ${RAISE - lower}px)`;
        pad.style.top = `calc(var(--botx) + ${Math.min(-7, RAISE - lower - 15)}px)`;   // its lowest row a pixel over the floor
      }
      return clear(shows());
    };
    // One that still reaches its plate is drawn a size smaller -- four thirds, one, two thirds: always whole screen
    // pixels -- until it does not. Nothing of a fighter is ever behind a plate.
    for (const p of Object.values(this.parts))
      while (!fit(p) && p.scale > 2 / 3 + .01) this.rescale(p, p.scale > 1 ? 1 : 2 / 3);
    FXTOP = Math.max(...Object.values(this.parts).map(p => p.box.offsetTop + p.box.offsetHeight)) + 2;   // effects stay under the plates
  },
  rescale(p, S) {
    const old = p.actor, a = actorOf(p.view, p.side, S);
    a.className = old.className; old.replaceWith(a);
    if (this.bubble && old.contains(this.bubble)) a.appendChild(this.bubble);
    Object.assign(p, { actor: a, scale: S, body: a.querySelector(".body"), shield: a.querySelector(".shield"), badge: a.querySelector(".badge") });
  },
  other: side => side === "me" ? "foe" : "me",
  head(side) { const a = this.parts[side].actor, b = boxOf(a); return [b.x, b.y - b.h / 2 + b.h * a.spanTop - 8]; },
  mid(side) { const a = this.parts[side].actor, b = boxOf(a); return [b.x, b.y - b.h / 2 + b.h * (a.spanTop + a.spanBot) / 2]; },
  paint(side) {
    const p = this.parts[side], s = this.state[side], hp = Math.max(0, s.hp), part = hp / s.max;
    if (p.segs.children.length !== s.max) p.segs.replaceChildren(...Array.from({ length: s.max }, () => el("i")));
    [...p.segs.children].forEach((piece, i) => { piece.className = i < hp ? (part <= .35 ? "on low" : "on") : ""; });
    p.hp.textContent = `${hp}/${s.max}`;
    p.pips.replaceChildren(...Array.from({ length: MAX_QI }, (_, i) => { const dot = pix(i < s.qi ? "pip" : "pipoff"); if (i < s.qi) dot.classList.add("on"); return dot; }));
    if (p.tag.hidden !== !s.poisoned) { p.tag.hidden = !s.poisoned; this.fitPlates(); }   // the tag can give the plate another row
    // Nothing on the plate is cut: a status that does not fit after the special goes up to the end of the life row.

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
  qi(side, step) { this.state[side].qi = step.qi[side]; this.paint(side); if (side === "me") this.needs(); },
  // While a round plays out every key is grey; one that costs more energy than is left says what it needs, the
  // moment the energy is spent (the game sent each key's cost and both its lines with it)
  needs() { const qi = this.state.me.qi;
    for (const b of keys.querySelectorAll("button.key[data-cost]")) { const small = b.querySelector("small"), say = qi < +b.dataset.cost ? b.dataset.needs : b.dataset.can;
      if (small && small.textContent !== say) small.replaceChildren(rich(say)); } },
  intent(text) {
    this.bubble.textContent = text; this.bubble.hidden = !text;
    if (text) { sfx.pop(); anim(this.bubble, [{ transform: "scale(.4)" }, { transform: "scale(1.15)" }, { transform: "scale(1)" }], 280); }
  },
  // Words over a fighter are drawn as chunky outlined pixel letters (textArt), standing just above its head, clear of
  // it; two at once stand one above the other.
  say(side, text, cls) { const c = { note: "w", qi: "Y", heal: "g" }[cls] || "R"; return this.label(side, textArt(text, c)); },
  slots: { me: [], foe: [] },
  async label(side, art) {
    const g = this.where(side), slots = this.slots[side], i = (() => { let k = 0; while (slots[k]) k++; return k; })(); slots[i] = true;
    // It lives in the band under the fight's plates and over the ground, centred on the creature, at least EDGE pixels
    // from each side of the stage. Its foot two pixels over the creature's head when there is room for it there at
    // twice its size (it pops in at twice its size, growing up from its foot); when there is not, it hangs from the
    // plates' floor, over the creature, growing down, and a second one hangs under the first.
    const EDGE = 6, wide = stageEl.clientWidth, W2 = 2 * art.w, roof = FXTOP + 1, ground = stageEl.clientHeight - EDGE;
    let top = Math.round(g.top - 2 - art.h - i * (art.h - 3)), down = false;
    if (top - art.h < roof) { top = Math.max(roof + i * (art.h + 1), Math.min(top, ground - art.h)); down = true; }
    top = Math.max(roof, Math.min(top, ground - art.h));
    const L = Math.round(Math.max(EDGE, Math.min(wide - EDGE - art.w, g.x - art.w / 2)));
    const f = Math.max(0, Math.min(1, Math.max((L + W2 - wide + EDGE) / art.w, Math.min((L - EDGE) / art.w, .5))));
    const c = art.canvas(); c.classList.add("float"); c.style.left = L + "px"; c.style.top = top + "px"; c.style.zIndex = 9; c.style.transformOrigin = `${Math.round(f * 100)}% ${down ? 0 : 100}%`; fx.appendChild(c);
    // pops in at twice its size, settles, holds, rises a pixel or two and goes
    await pose(c, [{ t: "scale(2)", ms: 60 }, { t: "scale(1)" }, {}, {}, {}, { t: "translateY(-1px)" }, { t: "translateY(-2px)", o: .5 }], 100, true);
    c.remove(); slots[i] = false;
  },
  // Where a fighter is, in stage pixels: across its middle, the top and bottom of its body, its front edge.
  where(side) {
    const p = this.parts[side], a = p.actor, b = boxOf(a), v = n => parseFloat(a.style.getPropertyValue(n));
    const left = b.x - b.w / 2 + (v("--lx") || 0), right = b.x - b.w / 2 + (v("--rx") || b.w);
    const top = b.y - b.h / 2 + b.h * a.spanTop, bot = b.y - b.h / 2 + b.h * a.spanBot;
    return { x: (left + right) / 2, top, bot, mid: (top + bot) / 2, w: right - left, h: bot - top, front: p.dir > 0 ? right : left, dir: p.dir, el: p.element };
  },
  // A number beside a head: the same place and queue as words. Hits the element is good against: bigger, in its colour.
  number(side, text, c, s = 2) { return this.label(side, numberArt(text, c, s)); },
  // the pieces an element throws off a hit: sparks, drops or leaves
  piece(element, i, s = 10) { return element === "fire" ? FXART.flame(s, i % 2 ? "o" : "R") : element === "water" ? FXART.drop(s, i % 2 ? "b" : "B") : element === "grass" ? FXART.leaf(s + 4, i % 2 ? "g" : "m", i * 50) : FXART.mote(Math.round(s / 3), "Y"); },
  async hurt(side, dmg, o = {}) {
    const p = this.parts[side], g = this.where(side), scale = o.scale || 1, big = scale > 1, small = scale < 1;
    this.state[side].hp -= dmg; this.paint(side); sfx.hit();
    if (o.edge) setTimeout(() => this.say(side, W.float_edge, "note"), 160 * tempo);
    const ix = lerp(g.x, g.front, .7), iy = g.mid, col = o.by && ELCOL[o.by], hue = col ? col[0] : "y";
    const frames = [];
    if (small) [1, 2, 3, 2].forEach((R, i) => frames.push([[FXART.sparkle(R, o.color || "v"), ix, iy - i * 2]]));
    else {
      // at their largest the slash is about the creature's height, the star two thirds of it, the pieces a fifth
      const H = g.h * (big ? 1.15 : 1), S = Math.round(H * .2), spread = [.3, .5, .65, .75].map(f => f * H);
      frames.push([[FXART.slash(Math.round(H * .48), -g.dir, "Y"), ix, iy]]);
      frames.push([[FXART.star(Math.round(H * .22), hue === "y" ? "Y" : hue), ix, iy]]);
      frames.push([[FXART.star(Math.round(H * .34), "w"), ix, iy], [FXART.star(Math.round(H * .14), hue === "y" ? "Y" : hue, 4), ix, iy]]);
      for (let i = 0; i < 4; i++) {
        const f = i < 2 ? [[FXART.sparkle(i ? 4 : 7, "y"), ix, iy]] : [];
        for (let k = 0; k < (big ? 7 : 5); k++) { const t = k / (big ? 7 : 5) * Math.PI * 2 + .4;
          f.push([this.piece(o.by, k, S), ix + Math.cos(t) * spread[i], iy + Math.sin(t) * spread[i] * .7 + i * i, i === 3 ? .5 : 1]); }
        frames.push(f);
      }
    }
    const k = Math.round((small ? 2 : big ? 6 : 4) * -g.dir);
    // two short white flashes, then it shakes back to its place
    const flinch = pose(p.body, [{ t: `translateX(${k}px)`, f: FLASH, ms: 40 }, { t: `translateX(${k * 1.5}px)` }, { t: `translateX(${k}px)`, f: FLASH, ms: 40 }, { t: `translateX(${k / 2}px)` }], 70);
    if (scale >= 1) pose(stageEl, [{ t: `translate(${2 * scale}px, -1px)` }, { t: `translate(${-2 * scale}px, 1px)` }, { t: "translate(1px, 0)" }], 40);
    const n = this.number(side, "-" + dmg, o.edge && col ? col[1] : small ? "V" : "R", o.edge || big ? 3 : 2);
    await Promise.all([flick(frames, 60), flinch, n]);
  },
  async mend(side, n, leaves) {
    const g = this.where(side); sfx.heal();
    const frames = [0, 1, 2, 3, 4, 5].map(i => { const f = [];
      for (let k = 0; k < 4; k++) { const t = (i - k * .7) / 4; if (t < 0 || t > 1) continue;
        const x = g.x + (k % 2 ? 1 : -1) * g.w * (.25 + .1 * k), y = lerp(g.bot - 4, g.top, t);
        f.push([leaves && k % 2 ? FXART.leaf(12, "g", 30 + i * 25) : FXART.heart(2, "p"), x + Math.sin(i + k) * 2, y, t > .8 ? .5 : 1]); }
      return f; });
    await Promise.all([flick(frames, 80), this.number(side, "+" + n, "g", 2),
      pose(this.parts[side].body, [{ t: "translateY(-3px) scale(.96, 1.06)" }, { t: "translateY(-5px) scale(.97, 1.04)" }, { t: "translateY(-2px)" }], 80)]);
    const s = this.state[side]; s.hp = Math.min(s.max, s.hp + n); this.paint(side);
  },
  // The brace: a guarding creature squashes two pixels and screws its eyes shut, "> <". Its eyes are the two small
  // islands of outline inside its face; a creature whose eyes cannot be found that way only squashes.
  brace(side, on) {
    const p = this.parts[side], a = p.actor, v = n => parseFloat(a.style.getPropertyValue(n)), open = p.body.querySelector("canvas:not(.shut):not(.squeezed)");
    p.body.querySelector(".squeezed")?.remove(); if (open) open.style.display = "";
    if (!on) { p.body.style.transform = ""; return; }
    const letters = squeezedEyes(p.view);
    if (letters && open) { const c = spriteOf({ ...p.view, pixels: letters }, false); c.classList.add("squeezed"); c.removeAttribute("role"); p.body.insertBefore(c, open); open.style.display = "none"; }
    const h = v("--botx") - v("--topx");
    p.body.style.transformOrigin = `50% ${v("--botx")}px`; pose(p.body, [{ t: `scale(1.04, ${((h - 3) / h).toFixed(3)})` }, { t: `scale(1.03, ${((h - 2) / h).toFixed(3)})` }], 60, true);
  },
  // Guard: the wall of its element rises in front of it, about its height, never taller than the room under the plates
  // and never reaching the other creature; it grows up with a small overshoot and stays alive (two frames) while it
  // guards. Mirror: the lilac bubble round it instead.
  raise(side, mirror) {
    const p = this.parts[side], a = p.actor, v = n => parseFloat(a.style.getPropertyValue(n)), b = boxOf(a), ax = b.x - b.w / 2, ay = b.y - b.h / 2;
    const top = v("--topx"), bot = v("--botx"), lx = v("--lx"), rx = v("--rx"), h = bot - top, roof = FXTOP - ay + 2;
    this.brace(side, true);
    const hold = el("div", "guardart"); hold.style.cssText = "position:absolute;inset:0"; p.shield.replaceChildren(hold); p.shield.classList.add("on");
    const put = (px, x, y, z) => { const c = px.canvas(); Object.assign(c.style, { left: Math.round(x - px.w / 2) + "px", top: Math.round(y - px.h / 2) + "px", zIndex: z || 2 }); hold.appendChild(c); return c; };
    if (mirror) {
      p.shield.classList.add("mirror");
      const brx = Math.round((rx - lx) / 2 + 7), room = Math.floor((bot + 4 - roof) / 2), bry = Math.max(12, Math.min(Math.round(h / 2 + 7), room));
      const cx = (lx + rx) / 2, cy = bot + 4 - bry, draw = flash => { hold.replaceChildren(); const { tint, rim } = FXART.bubble2(brx, bry, flash);
        put(tint, cx, cy).style.opacity = flash ? .55 : .22; put(rim, cx, cy); };
      draw(false); hold.style.transformOrigin = `${cx}px ${cy}px`;
      p.shield.dome = { kind: "bubble", hold, draw, cx, cy, rx: brx, ry: bry };
      pose(hold, [{ t: "scale(.3)" }, { t: "scale(.75)" }, { t: "scale(1.1)" }, { t: "scale(.97)" }, {}], 50, true);
      return;
    }
    // the room: its height under the plates, and its width up to a few pixels short of the other creature
    const o = this.where(this.other(side)), foe = o.front - ax, foot = bot + 2;
    let front = p.dir > 0 ? 0 : SIDE; const px = p.view.pixels, S = p.scale;
    for (let y = Math.floor(top / S); y < Math.min(SIDE, Math.ceil(bot / S)); y++) for (let x = 0; x < SIDE; x++) if (px[y * SIDE + x] !== ".") front = p.dir > 0 ? Math.max(front, x + 1) : Math.min(front, x);
    front *= S;
    let H = Math.max(14, Math.min(Math.round(h * .95), foot - roof - 2));
    const reach = k => (p.element === "water" ? .85 : p.element === "grass" ? 1.3 : 1.05) * k;       // the wall's width for a height
    H = Math.max(14, Math.min(H, Math.floor((Math.abs(foe - front) - 6) / reach(1))));
    const wcx = front + p.dir * reach(H) / 2, el_ = p.element;
    const draw = (flash, phase = 0) => { hold.replaceChildren();
      if (el_ === "grass") for (const [deg, k] of [[-26, .78], [26, .78], [0, 1]]) { const L = Math.round(H * k), turn = deg + (phase ? 3 : -2), t = turn * Math.PI / 180; put(FXART.leaf2(L, turn, flash), wcx + Math.sin(t) * L / 2 + Math.sign(deg) * H * .14, foot - Math.cos(t) * L / 2); }
      else if (el_ === "water") { const w = FXART.wave(H, p.dir, flash); put(w, wcx, foot - H / 2 - (phase ? 1 : 0)); }
      else for (const [dx, k, ph] of [[-.27, .74, 1], [.27, .74, 1], [0, 1, 0]]) { const fw = Math.round(H * .5 * k), fh = Math.round(H * k); put(FXART.wallFlame(fw, fh, flash, phase ^ ph), wcx + dx * H, foot - fh / 2); } };
    draw(false); hold.style.transformOrigin = `${wcx}px ${foot}px`;
    const dome = { kind: "wall", hold, draw, phase: 0, x: wcx, foot, H };
    dome.alive = setInterval(() => { if (dome.busy || !hold.isConnected) return; dome.phase ^= 1; draw(false, dome.phase); }, 280);
    p.shield.dome = dome;
    pose(hold, [{ t: "scale(1, .2)" }, { t: "scale(1, .6)" }, { t: "scale(.96, 1.12)" }, { t: "scale(1.02, .96)" }, {}], 55, true);
  },
  // The guard ends: the wall sinks back into the ground; the bubble pops into droplets.
  async lower(side) {
    const p = this.parts[side], d = p.shield.dome; if (!d) return;
    p.shield.dome = null; clearInterval(d.alive); this.brace(side, false);
    if (d.kind === "bubble") {
      const b = boxOf(d.hold.lastChild || d.hold), g = this.where(side); d.hold.remove();
      await flick([0, 1, 2, 3].map(i => [...Array(7)].map((_, k) => { const t = k / 7 * Math.PI * 2 + .3, r = (b.w / 2) * (.85 + i * .12);
        return [FXART.drop(i ? 4 : 5, k % 2 ? "l" : "v"), b.x + Math.cos(t) * r, Math.min(g.bot, b.y + Math.sin(t) * (b.h / 2) * (.85 + i * .1) + i * i * 2), i === 3 ? .4 : 1]; })), 60);
    } else await pose(d.hold, [{ t: "scale(1.04, .7)" }, { t: "scale(1.06, .4)", o: .8 }, { t: "scale(1.08, .15)", o: .5 }], 60, true);
    if (!p.shield.dome) { p.shield.classList.remove("on", "mirror"); p.shield.replaceChildren(); }
  },
  // A blow on the guard: one white frame, the wall flattens (the bubble dents on the side it was hit), and bits of the
  // element (stars on the bubble) fly off toward the attacker from where it landed.
  async clang(side) {
    const p = this.parts[side], g = this.where(side), d = p.shield.dome; sfx.block();
    if (!d) return flick([[[FXART.star(6, "y", 5), g.front + g.dir * 8, g.mid]]], 60);
    d.busy = true; d.draw(true);
    const b = boxOf(d.hold.lastChild), out = p.dir;
    if (d.kind === "bubble") {
      const x = g.x + out * (b.w / 2) * .92, y = b.y - b.h * .1;
      d.hold.style.transformOrigin = `${d.cx - out * d.rx}px ${d.cy}px`;
      const ring = r => [...Array(6)].map((_, k) => { const t = k * Math.PI / 3 + .3; return [k % 2 ? FXART.sparkle(2, "y") : FXART.star(3, k % 4 ? "l" : "y", 5), x + Math.cos(t) * r, y + Math.sin(t) * r]; });
      await Promise.all([flick([[[FXART.sparkle(5, "w"), x, y]], Object.assign(ring(9), { then: () => d.draw(false) }), ring(13), ring(17).map(f => [...f, .5])], 60),
        pose(d.hold, [{ t: "scale(.9, 1.05)" }, { t: "scale(.95, 1.02)" }, {}], 60, true)]);
    } else {
      const top = b.y - b.h / 2, sx = b.x + out * b.w * .25, sy = top + b.h * .35;
      const bits = r => [[.5, -.8], [1, -.3], [.8, .25], [.2, -1.1], [1.3, -.7]].map(([u, w], k) => [this.piece(p.element, k, 7), sx + out * u * r, sy + w * r * .8]);
      await Promise.all([flick([[[FXART.sparkle(4, "w"), sx, sy]], Object.assign(bits(10), { then: () => d.draw(false, d.phase) }), bits(16), bits(22).map(f => [...f, .5])], 60),
        pose(d.hold, [{ t: "scale(1.08, .86)" }, { t: "scale(1.04, .94)" }, {}], 60, true)]);
    }
    d.busy = false;
  },
  // A special through the guard: the wall (or bubble) bursts into pieces that fall, and is gone.
  async crack(side) {
    const p = this.parts[side], d = p.shield.dome; if (!d) return;
    p.shield.dome = null; clearInterval(d.alive); d.draw(true);
    sfx.crack(); await pause(FRAME(120));
    const g = this.where(side), b = boxOf(d.hold.lastChild), x = b.x, y = b.y;
    p.shield.classList.remove("on", "mirror"); p.shield.replaceChildren(); this.brace(side, false);
    await flick([0, 1, 2, 3, 4].map(i => [-.35, -.1, .15, .4].map((f, k) => [d.kind === "bubble" ? FXART.drop(4, "l") : this.piece(p.element, k + i, 7), x + g.dir * (i * (k + 1)) + (k - 1.5) * b.w * .2, Math.min(g.bot, y + f * b.h + i * i * 1.5), i === 4 ? .4 : 1])), 70);
  },
  async block(side, word, step) {
    const g = this.where(side), p = this.parts[side];
    this.say(side, word, "note");
    await this.clang(side);
    this.lower(side);
    if (step && step.gain) {
      await flick([0, 1, 2, 3].map(i => [0, 1, 2].map(k => [FXART.mote(i > 2 ? 1 : 2, "y"), lerp(g.front + g.dir * 14 + k * 4, g.x, i / 3), lerp(g.mid - 10 + k * 10, g.mid, i / 3)])), 60);
      this.qi(side, step); this.say(side, W.float_qi, "qi"); this.popPip(side); sfx.pop();
    }
  },
  popPip(side) { const p = this.parts[side], dot = p.pips.children[Math.max(0, this.state[side].qi - 1)];
    if (dot) pose(dot, [{ t: "scale(2)" }, { t: "scale(1.5)" }, { t: "scale(1.2)" }, {}], 60); },
  // Run across, hand the moment of contact to `impact`, run back -- in steps. `half`: both are running, and they meet in the middle.
  async lunge(side, impact, half) {
    const p = this.parts[side], a = boxOf(p.actor), t = boxOf(this.parts[this.other(side)].actor);
    const d = half ? (t.x - a.x) / 2 - p.dir * a.w * .3 : t.x - a.x - p.dir * a.w * .6, go = x => ({ t: `translateX(${Math.round(x)}px)` });
    p.actor.style.zIndex = 2;
    pose(p.body, [{ t: "scale(1.12, .88)" }, { t: "scale(1.12, .88)" }, { t: "scale(.9, 1.1)" }, { t: "scale(.95, 1.05)" }], 60);
    await pose(p.actor, [go(-p.dir * 4), go(-p.dir * 8), go(d * .5), go(d)], 60, true);
    await Promise.all([impact(), pose(p.actor, [go(d), go(d), go(d * .6), go(d * .25)], 80)]);
    p.actor.style.zIndex = "";
  },
  // Charge: motes rise from the ground into it, a ring goes out from it, and the new pip pops on its plate.
  async charge(side, step) {
    const g = this.where(side), p = this.parts[side]; sfx.charge();
    const motes = [-.4, -.12, .16, .38, -.26, .27];
    const frames = [0, 1, 2, 3, 4, 5, 6].map(i => { const f = [];
      motes.forEach((m, j) => { const t = (i - j * .45) / 3.5; if (t < 0 || t > 1) return;
        const r = Math.max(2, Math.round(g.h * (t > .75 ? .05 : .08)));
        f.push([FXART.mote(r, j % 2 ? "w" : "Y"), lerp(g.x + m * g.w * 1.3, g.x, t * t), lerp(g.bot + 2, g.mid, t)]); });
      // the ring goes out from half the creature's height to its full height
      if (i >= 4) f.push([FXART.ring(Math.round(g.h * [.25, .38, .5][i - 4]), "Y", 4), g.x, g.mid, i === 6 ? .5 : 1]);
      return f; });
    frames[4].then = () => pose(p.body, [{ t: "scale(1.1, .9)" }, { t: "scale(.94, 1.08)" }, {}], 60);
    await flick(frames, 70);
    this.qi(side, step); this.say(side, W.float_qi, "qi"); this.popPip(side);
  },
  async shout(text, dim = true) {
    this.banner.textContent = text;
    if (dim) anim(this.dimmer, [{ opacity: 0 }, { opacity: 1, offset: .2 }, { opacity: 1, offset: .8 }, { opacity: 0 }], 820, { easing: "steps(4)" });
    await anim(this.banner, [{ opacity: 0, transform: "translateX(-40%) rotate(-3deg)" }, { opacity: 1, transform: "translateX(0) rotate(-3deg)", offset: .2 },
      { opacity: 1, transform: "translateX(0) rotate(-3deg)", offset: .8 }, { opacity: 0, transform: "translateX(40%) rotate(-3deg)" }], 820, { easing: "steps(8)" });
  },
  // Pierce: a lance from this one's front, straight through to the other.
  async lance(side) {
    const g = this.where(side), t = this.where(this.other(side)), art = FXART.lance(Math.round(Math.max(40, g.h)), g.dir), y = g.mid, x0 = g.front, x1 = t.x + g.dir * 10;
    await flick([0, 1, 2, 3].map(i => { const x = lerp(x0, x1, i / 3), f = [[art, x, y]];
      for (let k = 1; k <= 2; k++) f.push([FXART.sparkle(2, "w"), x - g.dir * (art.w / 2 + k * 8), y + (k % 2 ? -6 : 6)]);
      return f; }), 55);
  },
  // Burst: a blast of the element going out from the one hit.
  async blast(side, element) {
    const g = this.where(side), col = ELCOL[element] || ELCOL.fire;
    await flick([0, 1, 2, 3, 4, 5].map(i => { const f = [];
      if (i < 4) f.push([FXART.star([6, 10, 14, 12][i], i % 2 ? "w" : col[0], 8), g.x, g.mid]);
      if (i >= 1) for (let k = 0; k < 8; k++) { const a = k / 8 * Math.PI * 2, r = 6 + i * 6; f.push([this.piece(element, k + i), g.x + Math.cos(a) * r, g.mid + Math.sin(a) * r * .7, i === 5 ? .5 : 1]); }
      if (i >= 2) f.push([FXART.ring(10 + i * 5, col[0], 2), g.x, g.mid, i >= 4 ? .5 : 1]);
      return f; }), 70);
  },
  // Drain: hearts drawn out of the one hit, in an arc back to the drainer.
  async drain(from, to) {
    const a = this.where(from), b = this.where(to);
    await flick([0, 1, 2, 3, 4, 5].map(i => [0, 1, 2, 3].map(k => { const t = (i - k * .6) / 3.5; if (t < 0 || t > 1) return null;
      // hearts drawn out of it, growing as they go, the last as large as half the drainer
      return [k % 2 ? FXART.mote(3, "p") : FXART.heart(t > .6 ? 3 : 2, "P"), lerp(a.x, b.x, t), lerp(a.mid, b.mid, t) - Math.sin(t * Math.PI) * 22 + (k - 1.5) * 4]; })), 70);
  },
  // Venom: bubbles over the one poisoned, rising and popping, a drop running down.
  async venom(side, n = 6) {
    const g = this.where(side);
    await flick([0, 1, 2, 3, 4, 5].slice(0, n).map(i => { const f = [];
      for (let k = 0; k < 4; k++) { const t = (i - k * .8) / 3; if (t < 0 || t > 1) continue;
        const r = Math.max(3, Math.round(g.h * (k % 2 ? .09 : .13)));   // the bubbles together are about the creature's height
        f.push([t > .85 ? FXART.sparkle(Math.max(2, Math.round(r * .7)), "v") : FXART.bubble(r, k % 2 ? "l" : "v"), g.x + (k - 1.5) * g.w * .28, Math.max(FXTOP + r + 3, lerp(g.mid + g.h * .2, g.top - r, t))]); }
      return f; }), 80);
  },
  // Mirror: a glint runs down the raised mirror.
  async glint(side) {
    const g = this.where(side), x = g.front + g.dir * 6;
    await flick([0, 1, 2, 3].map(i => [[FXART.sparkle(i === 1 ? 5 : 3, "w"), x, g.top + 4 + i * g.h / 4]]), 70);
  },
  // One step of a round, as arena_rules.resolve wrote it down.
  async play(step) {
    const me = step.who, foe = this.other(me), kind = this.parts[me].element;
    if (step.kind === "guard") return sleep(160);
    if (step.kind === "charge") return this.charge(me, step);
    if (step.kind === "poison") { await this.venom(me, 3); return this.hurt(me, step.dmg, { scale: .6, color: "v" }); }
    if (step.kind === "strike") {
      sfx.swing();
      await this.lunge(me, async () => {
        if (step.blocked) { await this.block(foe, W.float_blocked, step); if (step.back) await this.hurt(me, step.back, { scale: .6, color: "w" }); }
        else if (step.reflected) { await this.block(foe, W.float_bounced); await this.hurt(me, step.dmg, { by: kind }); }
        else { await this.hurt(foe, step.dmg, { by: kind, edge: step.edge }); if (step.heal) await this.mend(me, step.heal); }   // leech
      });
      return this.qi(me, step);
    }
    this.qi(me, step); sfx.special();
    await this.shout(step.shout || step.label);
    if (step.special === "mirror") { await this.glint(me); if (step.wasted) { this.say(me, W.float_no_target, "note"); await sleep(300); } return; }
    if (step.special === "heal") { if (step.heal) return this.mend(me, step.heal, true); this.say(me, W.float_full, "note"); await this.glint(me); return; }
    if (step.special === "venom") {
      const victim = step.poison;
      if (step.mirrored) await this.block(foe, W.float_bounced);
      this.state[victim].poisoned = true;
      this.say(victim, W.float_poisoned, "note"); this.paint(victim);
      return this.venom(victim);
    }
    const target = step.mirrored ? me : foe;
    const land = async () => {
      if (step.mirrored) await this.block(foe, W.float_bounced);
      else if (step.guarded) { if (step.special === "pierce") { this.say(foe, W.float_pierced, "note"); await this.crack(foe); } else await this.block(foe, W.float_halved); }
      if (step.special === "burst") await this.blast(target, kind);
      await this.hurt(target, step.dmg, { scale: 1.5, by: kind, edge: step.edge && !step.mirrored });
    };
    if (step.special === "pierce") { sfx.swing(); await this.lance(me); await land(); }
    else if (step.special === "drain") {
      await land();
      if (step.heal) { await this.drain(target, me); await this.mend(me, step.heal); }
    } else { sfx.swing(); await this.lunge(me, land); }
  },
  async clash(a, b) {                        // both struck: both run, and meet in the middle
    sfx.swing();
    await Promise.all([
      this.lunge(a.who, () => this.hurt(b.who, a.dmg, { by: this.parts[a.who].element, edge: a.edge }), true),
      this.lunge(b.who, () => this.hurt(a.who, b.dmg, { by: this.parts[b.who].element, edge: b.edge }), true),
    ]);
    this.qi(a.who, a); this.qi(b.who, b);
    for (const s of [a, b]) if (s.heal) await this.mend(s.who, s.heal);   // leech
  },
  // Both moves are shown first, then the steps play in the order the rules settled them.
  async round(c) {
    this.intent("");
    for (const side of ["me", "foe"]) {
      const act = c.acts[side], p = this.parts[side];
      p.badge.textContent = act.label; p.badge.classList.add("on");
      if (act.act === "guard" || act.mirror) this.raise(side, !!act.mirror);
    }
    sfx.tick(); await sleep(520);
    // What happened, said in the box under the stage, each step long enough to read.
    let shown = 0;
    const show = step => { step.lines.forEach(text => tick(text)); say(step.lines.join(" ")); shown = Date.now(); };
    const held = async () => { const left = 1300 * tempo - (Date.now() - shown); if (left > 0) await pause(left); };
    const plain = c.steps.filter(step => step.kind === "strike" && !step.blocked && !step.reflected);
    if (plain.length === 2) { say(plain.map(step => step.lines.join(" ")).join(" ")); shown = Date.now(); plain.forEach(step => step.lines.forEach(text => tick(text))); await this.clash(plain[0], plain[1]); await held(); }
    for (const step of c.steps) {
      if (plain.length === 2 && plain.includes(step)) continue;
      show(step); await this.play(step); await held(); await sleep(140);
    }
    for (const [side, p] of Object.entries(this.parts)) { p.badge.classList.remove("on"); if (p.shield.dome) this.lower(side); else { p.shield.classList.remove("on", "mirror"); p.shield.replaceChildren(); this.brace(side, false); } }
    this.sync(c.me, c.foe);
    if (c.verdict.text) { tick(c.verdict.text, c.verdict.mood); say(c.verdict.text, c.verdict.mood === "bad"); shown = Date.now(); await held(); }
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
    // The one knocked out squashes, sees stars, tips over and fades, a step at a time; the one standing hops.
    await Promise.all(down.map(async side => {
      const p = this.parts[side], g = this.where(side), d = -p.dir;
      p.actor.querySelector(".shadow").style.opacity = 0;      // the shadow does not fall over with it
      await pose(p.body, [{ t: "scale(1.2, .75)", f: FLASH }, { t: "scale(1.25, .7)" }, { t: "scale(.9, 1.1)" }], 70);
      const dw = Math.round(Math.max(40, Math.min(g.w * .9, g.h * 1.1))), daze = flick([0, 1, 2, 3, 4, 5].map(i => [[FXART.daze(i * .9, dw), g.x, Math.max(FXTOP + dw * .3, g.top + 2)]]), 90);   // round its head, under the plate
      await pose(p.actor, [{ t: `rotate(${8 * d}deg)` }, { t: `rotate(${-6 * d}deg)` }, { t: `rotate(${10 * d}deg)` }, { t: `rotate(${30 * d}deg) translateY(4%)` },
        { t: `rotate(${60 * d}deg) translateY(8%)` }, { t: `rotate(${90 * d}deg) translateY(10%)` }], 80, true);
      await daze;
      await pose(p.actor, [.75, .5, .35].map(o => ({ t: `rotate(${90 * d}deg) translateY(10%)`, o })), 90, true);
    }));
    if (up) { const b = this.parts[up].body, top = this.where(up).top, H = Math.max(3, Math.min(14, Math.floor(top - FXTOP - 2)));   // never up into its plate
      const at = (f, sx = 1, sy = 1) => ({ t: `translateY(${-Math.round(H * f)}px) scale(${sx}, ${sy})` });
      pose(b, [at(0, 1.1, .9), at(.6, .92, 1.08), at(1), at(.6), at(0, 1.1, .9), at(.5, .95, 1.05), at(.25), {}], 70); }
    if (c.won) { confetti(26); if (!HAS_MUSIC) sfx.win(); }
    tunes.play(!c.won ? "defeat" : SEAT === 0 ? "champion" : "victory");
    await this.shout(c.banner, false);
    await sleep(350);
  },
};

// ------------------------------------------------------------ the ladder
function drawTrack(now) {
  track.replaceChildren(); tipOn(track, () => W.tips?.ladder, { fill: "var(--yellow)", art: () => artOf(track) });
  if (now == null) return;
  [2, 1, 0].forEach((k, i) => {
    if (i) track.appendChild(el("i", "to"));
    const medal = el("span", `medal m${k + 1}` + (k > now ? " done" : k === now ? " now" : "")); medal.appendChild(pix("d" + (k + 1)));
    medal.setAttribute("aria-label", W.ranks[k]); track.appendChild(medal);
  });
}
// The podium: three toy blocks at three heights, each with the name of the one
// standing on it and a medal with its place. `next` is the one about to be fought.
// The lowest step is as tall as the tallest plate and tags need, and each place above it eight pixels more.
// Run again when a NEW tag joins a plate.
// A podium step as pixel art, one canvas pixel to one game pixel: a dark outline, a lighter top face with a
// strip of carpet for the feet, a front of bricks shaded darker toward the bottom by an ordered dither, a darker
// base course along the foot (a star in it for first place, a diamond for the others), two studs at the top
// corners, and a plate sunk into the stone where the medal hangs.
const BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]];
const STEP_TONES = ["gold", "lilac", "pink"];
function stepArt(w, h, place, plate, numeral) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; c.className = "stone";
  c.style.width = w + "px"; c.style.height = h + "px"; c.setAttribute("aria-hidden", "true");
  const g = c.getContext("2d"), tone = STEP_TONES[place - 1], ink = themed("--line");
  const face = themed(`--${tone}-step`), lt = themed(`--${tone}-lt`), dk = themed(`--${tone}-dk`), lip = themed(`--${tone}-lip`);
  const put = (x, y, col, ww = 1, hh = 1) => { g.fillStyle = col; g.fillRect(x, y, ww, hh); };
  const top = 7, base = Math.max(top + 6, h - (h < 40 ? 4 : 7)), mid = Math.floor(w / 2);
  put(0, 0, ink, w, h);
  // the top face, and a carpet along its middle with a fringe at each end
  put(1, 1, lt, w - 2, top - 2);
  const half = Math.min(36, Math.floor(w * .3)), cl = mid - half, cr = mid + half;
  put(cl, 1, "#ff8fb8", cr - cl, top - 2); put(cl, 1, "#ffc2d8", cr - cl, 1); put(cl, top - 2, "#e8679a", cr - cl, 1);
  for (let y = 1; y < top - 1; y += 2) { put(cl - 1, y, "#ffe27a"); put(cr, y, "#ffe27a"); }
  // the front: bricks eight pixels high, every other row offset by half a brick
  put(1, top, face, w - 2, base - top);
  put(1, top, lt, w - 2, 1);
  for (let y = top + 1; y < base; y++) {
    const row = Math.floor((y - top - 1) / 8), ry = (y - top - 1) % 8, off = row % 2 ? 10 : 0;
    for (let x = 1; x < w - 1; x++) {
      const bx = (x + off) % 20;
      // shading: none in the upper half, then more and more dark dots toward the foot
      const t = (y - top) / (base - top), dither = t > .5 && BAYER[y % 4][x % 4] < (t - .5) * 22;
      if (ry === 7 || bx === 0) put(x, y, dk);
      else if (ry === 0 && bx > 1) put(x, y, dither ? face : lt);
      else if (dither) put(x, y, dk);
    }
  }
  // the base course: a dark line, then the darker stone with joints, a star or a diamond in its middle
  put(1, base, ink, w - 2, 1); put(1, base + 1, lip, w - 2, h - base - 1);
  for (let x = 12; x < w - 4; x += 16) if (Math.abs(x - mid) > 6) put(x, base + 1, dk, 1, h - base - 1);
  const sy = base + 1 + Math.floor((h - base - 1 - 5) / 2);
  if (h - base - 1 >= 5) { const mark = place === 1 ? ["..#..", ".###.", "#####", ".###.", ".#.#."] : ["..#..", ".###.", "#####", ".###.", "..#.."];
  mark.forEach((row, y) => [...row].forEach((ch, x) => { if (ch === "#") put(mid - 2 + x, sy + y, place === 1 ? "#fff3c4" : lt); })); }
  // two studs at the foot of the front, one in each corner; on first place a glint in each top corner the plate leaves free
  if (base - top > 12) for (const sx of [4, w - 7]) { put(sx, base - 5, ink, 3, 3); put(sx + 1, base - 4, "#ffffff"); }
  const free = x => !plate || x + 3 < plate.x || x > plate.x + plate.ww;
  if (place === 1) for (const sx of [5, w - 8]) if (free(sx)) { put(sx + 1, top + 2, "#ffffff"); put(sx, top + 3, "#ffffff", 3, 1); put(sx + 1, top + 4, "#ffffff"); }
  // the medal's plate, sunk in: dark on its top and left, light on its bottom and right
  if (plate) { const { x, y, ww, hh } = plate;
    put(x, y, dk, ww, hh); put(x, y, lip, ww, 1); put(x, y, lip, 1, hh); put(x, y + hh - 1, lt, ww, 1); put(x + ww - 1, y, lt, 1, hh); }
  // small steps carry their place cut into the stone: a sunk plate with the numeral, or the bare numeral if no room
  if (numeral) { const digits = BITS["d" + place], room = base - top - 1, nx = mid - 3;
    let ny = top + 1 + Math.floor((room - 8) / 2);
    if (room >= 12) { const px = mid - 5, py = top + 1 + Math.floor((room - 12) / 2); ny = py + 2;
      put(px, py, dk, 10, 12); put(px, py, lip, 10, 1); put(px, py, lip, 1, 12); put(px, py + 11, lt, 10, 1); put(px + 9, py, lt, 1, 12); }
    digits.forEach((row, y) => [...row].forEach((ch, x) => { if (ch === "#") put(nx + x, ny + y, ink); })); }
  return c;
}
function paintStep(block, place) {
  block.querySelector(".stone")?.remove();
  const m = block.querySelector(".medalpic"), w = block.offsetWidth, h = block.offsetHeight;
  const plate = m ? { x: m.offsetLeft - 3, y: m.offsetTop - 3, ww: m.offsetWidth + 6, hh: m.offsetHeight + 5 } : null;
  block.prepend(stepArt(w, h, place, plate));
}
let STEP_INC = 8;
function sizeSteps(inc = STEP_INC) {
  STEP_INC = inc;
  const blocks = [1, 2, 3].map(p => scene.querySelector(`.podium.p${p} .block`)).filter(Boolean);
  blocks.forEach(b => { b.style.height = ""; });
  const need = Math.max(...blocks.map(b => b.offsetHeight));
  blocks.forEach((b, i) => { b.style.height = need + inc * (blocks.length - 1 - i) + "px"; for (const part of b.querySelector(".words").children) centred(part); });
  for (const b of blocks) { const band = b.querySelector(".band"), w = b.querySelector(".words");
    if (band && band.getBoundingClientRect().top - w.getBoundingClientRect().bottom < 9) band.remove(); }
  blocks.forEach((b, i) => paintStep(b, i + 1));
}
let LOBBY = null;
function drawLobby(c, still) {
  LOBBY = c; clearStage(); stageEl.classList.add("lobby"); backdrop("lobby");
  const steps = el("div", "steps"), made = [];
  c.seats.forEach((seat, i) => {
    // a new champion comes in bare, and its crown lands on it after
    const bare = i === c.drop && !still && seat.card.bare, p = el("div", `podium p${i + 1}` + (i === c.next ? " next" : "")), actor = actorOf(bare ? Object.assign({}, seat.card, seat.card.bare) : seat.card, "");
    // Its feet stand on the top edge of the step.
    actor.style.marginBottom = -(SIDE - Math.round(SIDE * actor.spanBot)) - 3 + "px";   // three pixels into the top face
    // A toy block: a light top face the creature stands on, a two-tone front with a trim line, a base lip,
    // the place medal on the front, the name plate and the tags beside it.
    const block = el("div", "block"), tags = el("div", "tags"), [temper, held] = partsOf(seat.sub);
    tags.append(elementChip(seat.card.element), el("span", "temper", temper));
    // The name plate; how many times a player's creature has held its seat is a small shield, times and number by its tags.
    const plate = el("div", "plate"), name = el("div", "nm pill"); name.appendChild(el("b", "name2", seat.card.name)); name.setAttribute("aria-label", seat.card.name); plate.appendChild(name);
    if (held) { const badge = el("span", "heldbadge"); badge.append(pix("heldshield"), pix("times"), pix("d" + Math.min(9, Math.max(1, +held.replace(/\D/g, "") || 1)))); badge.setAttribute("aria-label", held); tags.appendChild(badge); }   // in the tags row: a creature's feet stand on the plate's top
    const words = el("div", "words"); words.append(plate, tags);
    block.append(medalPic(i + 1), words);
    p.append(el("i", "groundshadow"), actor, block);
    peekable(p, { name: seat.card.name, panel: seat.panel });
    made[i] = { p, actor, block };
    if (i === c.next) { const [head, hint] = partsOf(W.fight_it_first), tag = el("div", "arrow" + (hint ? " two" : ""));
      tag.append(el("span", "", head), ...(hint ? [el("small", "", hint)] : [])); actor.appendChild(tag); }
    if (i === c.drop && !still) { actor.style.transform = "translateY(-260%)"; made[i].bare = bare; }
  });
  // Second, first, third from the left: the highest in the middle.
  for (const i of [1, 0, 2]) if (made[i]) steps.appendChild(made[i].p);
  scene.appendChild(steps);
  // The lowest step is as tall as the tallest plate and tags need, and each place above it eight pixels more.
  sizeSteps(8);
  for (const m of made) { const a = m.actor.querySelector(".arrow"); if (a) even(a); }
  // No room above the next one's head: the arrow stands beside it instead, level with its head, its tail
  // pointing at it, on the side toward the middle of the stage. The steps keep their heights.
  const arrow = scene.querySelector(".arrow");
  if (arrow) { const zk = stageEl.getBoundingClientRect().width / stageEl.clientWidth;
    // over a creature only if it stays below the bunting (12 pixels) with two to spare
    // measured from the layout, which a creature's entrance animation leaves alone
    const high = () => { let t = 0; for (let n = arrow; n && n !== stageEl; n = n.offsetParent) t += n.offsetTop + (n === arrow ? 0 : n.clientTop); return t < 14; };
    // beside it only if it then keeps six pixels off every other creature
    const free = () => { const r = arrow.getBoundingClientRect(), m = 6 * zk;
      return [...scene.querySelectorAll(".actor")].filter(a => !a.contains(arrow)).every(a => { const c = a.querySelector(".body canvas").getBoundingClientRect();
        const l = c.left + (parseFloat(a.style.getPropertyValue("--lx")) || 0) * zk, rr = c.left + (parseFloat(a.style.getPropertyValue("--rx")) || c.width / zk) * zk;
        return r.right + m <= l || r.left - m >= rr || r.bottom + m <= c.top + (parseFloat(a.style.getPropertyValue("--topx")) || 0) * zk; }); };
    if (high()) { arrow.classList.add("side", arrow.closest(".podium.p2") ? "right" : "left");
      // too wide there: the same words on two lines, the first word above the rest
      const words = arrow.classList.contains("two") ? [] : arrow.textContent.split(" ");
      if (arrow.classList.contains("two")) { arrow.classList.add("stack"); arrow.setAttribute("aria-label", partsOf(W.fight_it_first).join(", "));
        // too wide for its two lines: the hint becomes a magnifier beside the name for it
        if (!free()) { arrow.classList.remove("two", "stack"); arrow.querySelector("small").replaceWith(icon("look")); } }
      if (!free() && words.length > 1) { arrow.classList.add("stack"); arrow.replaceChildren(el("span", "", words[0]), el("span", "", words.slice(1).join(" "))); }
      if (!free() && words.length > 2) arrow.replaceChildren(...words.map(w => el("span", "", w)));   // and then a word a line
      if (arrow.classList.contains("stack")) { even(arrow);
        // each line centred on a whole pixel: a line whose leftover room is odd takes one pixel more on its right
        const inner = arrow.clientWidth - parseFloat(getComputedStyle(arrow).paddingLeft) - parseFloat(getComputedStyle(arrow).paddingRight);
        for (const line of arrow.children) if ((inner - line.offsetWidth) % 2) line.style.paddingRight = "1px";
        // a tall bubble keeps six pixels above any plate it stands over
        const r = arrow.getBoundingClientRect(), tops = [...scene.querySelectorAll(".block")].map(b => b.getBoundingClientRect()).filter(q => q.right > r.left && q.left < r.right).map(q => q.top);
        const over = tops.length ? Math.ceil((r.bottom + 6 * zk - Math.min(...tops)) / zk - .01) : 0;
        if (over > 0) arrow.style.top = `calc(var(--topx) + ${6 - over}px)`; }
      // Only names too long for the plates leave no room at either place: then the steps come closer in height.
      if (!free()) { arrow.classList.remove("side", "left", "right", "stack"); if (words.length) arrow.replaceChildren(words.join(" "));
        for (let inc = STEP_INC - 2; inc >= 0 && high(); inc -= 2) sizeSteps(inc);
        if (high()) arrow.classList.add("side", arrow.closest(".podium.p2") ? "right" : "left"); } } }
  // bunting over the top, and a few specks in the sky that keep off the creatures, plates and the arrow
  const sr = stageEl.getBoundingClientRect(), zk = sr.width / stageEl.clientWidth;
  // no flag over the arrow, nor over the middle of a creature's canvas where its head reaches up into the string
  const x = r => (r - sr.left) / zk, high = top => (top - sr.top) / zk < 18;
  const skip = [
    ...[...scene.querySelectorAll(".arrow")].map(n => n.getBoundingClientRect()).filter(r => high(r.top)).map(r => [x(r.left), x(r.right)]),
    ...[...scene.querySelectorAll(".actor")].map(a => ({ c: a.querySelector(".body canvas").getBoundingClientRect(), t: parseFloat(a.style.getPropertyValue("--topx")) || 0 }))
      .filter(h => high(h.c.top + h.t * zk)).map(h => [x(h.c.left) + 20, x(h.c.right) - 20]),
  ];
  scene.appendChild(bunting(stageEl.clientWidth, skip));
  const dropped = made[c.drop];
  if (dropped && !still) takeSeat(dropped, c.seats[c.drop].card);
  const busy = [...scene.querySelectorAll(".actor .body canvas, .actor .pad, .block, .arrow")].map(n => n.getBoundingClientRect());
  [[14, 30], [120, 24], [250, 20], [380, 26], [484, 34], [60, 60], [440, 64], [170, 48], [330, 50]].forEach(([x, y], k) => {
    const b = el("i", "speck " + (k % 3 === 0 ? "y" : k % 3 === 1 ? "p" : "w")); b.style.left = x + "px"; b.style.top = y + "px"; scene.appendChild(b);
    const r = b.getBoundingClientRect(), m = 6;
    if (busy.some(q => r.right + m > q.left && r.left - m < q.right && r.bottom + m > q.top && r.top - m < q.bottom)) b.remove();
  });
}
// Taking a seat: it falls onto its step in four frames, squashes, and a puff of dust and a star come off the step.
// A new champion then has its crown land on its head: the crown falls in steps, bounces once and the creature wears it.
async function takeSeat(m, card) {
  const { actor } = m, body = actor.querySelector(".body"), fall = [-260, -190, -125, -60, 0].map(y => ({ t: `translateY(${y}%)` }));
  await pose(actor, fall, 70);
  const g = boxOf(actor), feet = g.y - g.h / 2 + g.h * actor.spanBot, top = g.y - g.h / 2 + g.h * actor.spanTop;
  sfx.pop();
  await Promise.all([
    pose(body, [{ t: "scale(1.18, .82)" }, { t: "scale(1.1, .9)" }, { t: "scale(.95, 1.06)" }, {}], 70),
    flick([0, 1, 2, 3].map(i => { const f = [-1, 1].flatMap(s => [[FXART.bubble(i < 2 ? 3 : 2, "n"), g.x + s * (10 + i * 6), feet - 2 - i],
      [FXART.bubble(2, "s"), g.x + s * (18 + i * 7), feet - i * 2, i === 3 ? .5 : 1]]);
      if (i < 2) f.push([FXART.sparkle(i ? 2 : 3, "y"), g.x + 26, top - 2 - i * 3]); return f; }), 70),
  ]);
  if (!m.bare) return;
  const crown = FXART.crown(), head = top + 2;
  await flick([-60, -42, -26, -12, -4].map(dy => [[crown, g.x, head + dy]]), 60);
  const worn = actorOf(card, ""); worn.style.marginBottom = actor.style.marginBottom; worn.className = actor.className;
  [...actor.children].filter(n => n.classList.contains("arrow")).forEach(n => worn.appendChild(n));
  actor.replaceWith(worn); m.actor = worn; sfx.pop();
  await Promise.all([
    pose(worn.querySelector(".body"), [{ t: "scale(1.12, .88)" }, { t: "scale(.96, 1.05)" }, {}], 70),
    flick([0, 1, 2, 3].map(i => [[-1, 1].map(s => [FXART.sparkle(i === 1 ? 4 : 2, i % 2 ? "Y" : "w"), g.x + s * (14 + i * 3), head - 6 - i * 2]), [[FXART.star(5 + i, "Y", 4), g.x, head - 12, i === 3 ? .5 : 1]]].flat()), 70),
  ]);
}
// The egg is drawn the way the creatures are: a few big square pixels, an
// outline, three spots and a shadow down one side.
function eggPicture() {
  // Drawn at the stage's own pixel size, one canvas pixel to one game pixel, like everything else.
  const across = 60, down = 78, middle = 46.5, c = document.createElement("canvas");
  c.width = across; c.height = down;
  const ctx = c.getContext("2d");
  const inside = (x, y) => {
    const dy = y + .5 - middle, t = dy / (dy < 0 ? middle - .5 : down - middle - .5);
    if (x < 0 || x >= across || Math.abs(t) > 1) return false;
    return Math.abs(x + .5 - across / 2) <= (across / 2 - .5) * Math.sqrt(1 - t * t) * (dy < 0 ? 1 - .28 * t * t : 1);
  };
  const spots = [[19.5, 27, 7, "#ff9ab5"], [39, 43.5, 8.5, "#8fdcc0"], [22.5, 60, 6.5, "#ffc93c"]], ink = themed("--creature-ink") || "#2b2320";
  for (let y = 0; y < down; y++) for (let x = 0; x < across; x++) {
    if (!inside(x, y)) continue;
    // an outline two pixels thick, as thick as the creatures'
    const edge = [[-1, 0], [1, 0], [0, -1], [0, 1], [-2, 0], [2, 0], [0, -2], [0, 2], [-1, -1], [1, -1], [-1, 1], [1, 1]].some(([dx, dy]) => !inside(x + dx, y + dy));
    const spot = spots.find(([sx, sy, r]) => (x + .5 - sx) ** 2 + (y + .5 - sy) ** 2 <= r * r);
    ctx.fillStyle = edge ? ink : spot ? spot[3] : !inside(x + 5, y + 3) || !inside(x + 3, y + 8) ? "#e4dccb" : x < 21 && y < 24 && inside(x - 5, y - 5) && !inside(x - 9, y - 8) ? "#fff" : "#fffdf6";
    ctx.fillRect(x, y, 1, 1);
  }
  return c;
}
// A crack across the egg's shoulders, drawn in the outline's ink a pixel at a time: the first part, then the rest.
const CRACK = [[[13, 31], [18, 27], [22, 33], [27, 28]], [[27, 28], [32, 34], [37, 29], [42, 33], [47, 30]], [[32, 34], [30, 39], [33, 44]]];
// The egg in two along its crack: the lid above the line, the cup below, each cut edge inked.
function splitEgg(pic) {
  const pts = [...CRACK[0], ...CRACK[1].slice(1)], ink = themed("--creature-ink") || "#2b2320";
  const line = x => { if (x <= pts[0][0]) return pts[0][1];
    for (let i = 1; i < pts.length; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]; if (x <= x1) return Math.round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)); }
    return pts[pts.length - 1][1]; };
  const full = pic.getContext("2d").getImageData(0, 0, pic.width, pic.height).data;
  return [0, 1].map(half => { const c = document.createElement("canvas"); c.width = pic.width; c.height = pic.height;
    const g = c.getContext("2d"); g.drawImage(pic, 0, 0); g.fillStyle = ink;
    for (let x = 0; x < pic.width; x++) { const y = line(x);
      if (half === 0) g.clearRect(x, y + 1, 1, pic.height); else g.clearRect(x, 0, 1, y);
      if (full[(y * pic.width + x) * 4 + 3]) g.fillRect(x, y, 1, 1); }
    c.className = half ? "cup" : "lid"; return c; });
}
function crackEgg(canvas, part) {
  const g = canvas.getContext("2d"); g.fillStyle = themed("--creature-ink") || "#2b2320";
  const pts = CRACK[part];
  for (let i = 1; i < pts.length; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
    for (let k = 0; k <= n; k++) g.fillRect(Math.round(x0 + (x1 - x0) * k / n), Math.round(y0 + (y1 - y0) * k / n), 1, 1); }
}
// While the model reads the word the egg rocks in bursts that grow wider and come closer together, and cracks:
// a first crack after the second burst, the rest of it after the fourth, a branch down after the sixth. Something is plainly about to happen.
function eggScene() {
  clearStage(); stageEl.classList.add("lobby"); backdrop("lobby");
  const egg = el("div", "egg"), pic = eggPicture();
  egg.appendChild(pic);
  scene.appendChild(egg);
  let alive = true, n = 0; egg.stop = () => { alive = false; };
  (async () => {
    await sleep(300);
    while (alive && egg.isConnected) {
      const deg = Math.min(3 + n * 2.5, 15);
      await anim(egg, [0, -deg, deg, -deg * .6, deg * .6, 0].map(d => ({ transform: `rotate(${d}deg)` })), 560, { easing: "steps(6)" });
      if (!alive) break;
      n += 1; if (n % 2 === 0 && n <= 6) { crackEgg(pic, n / 2 - 1); sfx.crack(); }
      await sleep(Math.max(220, 950 - n * 150));
    }
  })();
  return egg;
}
function soloScene(card) {
  clearStage(); stageEl.classList.add("lobby"); backdrop("lobby");
  const actor = actorOf(card, "solo");
  scene.appendChild(actor);
  return actor;
}

// ------------------------------------------------------------ the frame round a visit
// The name, large: the title's capitals at twice their size, or the Chinese drawn by drawTitle, then doubled.
function bigWord(text, cls = "") {
  const box = el("div", "bigword " + cls), t = el("div", "title", text);
  box.appendChild(t);
  if (HAN.test(text)) document.fonts.load("12px Fusion").then(() => { drawTitle(t, text); logoRoom(); });
  return box;
}
function frameScene(cls) {
  hidePanel(); clearStage(); drawTrack(null); SEAT = null; backdrop("lobby");
  stageEl.classList.add("framed", cls);
}
// The keys a frame screen offers; resolves with what to post.
function frameKey(label, cls, answer, note, pic = "play") {
  keys.className = ""; delete keys.dataset.enter;
  const b = el("button", "key pill solo " + cls), top = el("b"); b.type = "button";
  // PRESS START: two small arrows either side of the word, nudging in towards it
  if (cls.includes("start")) { const l = icon("play"), r = icon("play"); l.classList.add("nudge", "l"); r.classList.add("nudge", "r"); top.append(l, el("span", "", label), r); }
  else { if (pic) top.appendChild(icon(pic)); top.appendChild(el("span", "", label)); }
  b.appendChild(top);
  if (note) { b.classList.remove("solo"); const small = el("small"); small.append(rich(note)); b.appendChild(small); }
  keys.replaceChildren(b); for (const part of b.children) centred(part); keycap(b, W.key_enter);
  return new Promise(done => b.addEventListener("click", () => { sfx.tick(); b.disabled = true; b.classList.add("picked"); done(answer); }));
}
// The goodbye's keys: PLAY AGAIN (Enter, and Esc too) and, beside it, REPRINT CARD (P), PRINTED once it has printed.
function thanksKeys(s) {
  if (!s.reprint) { const again = frameKey(s.button, "go", { go: true }, s.note); keys.firstChild.dataset.esc = "1"; return again; }
  const k = choose([{ label: s.button, note: s.note, cls: "go", icon: "play", esc: true, role: "next" },
    { label: s.reprint.label, cls: "calm", icon: "print", role: "print", off: s.reprint.printed }], "thanks");
  const enter = e => { if (e.key === "Enter" && !menuShown()) { const b = keys.querySelector("button.key[data-role=next]"); if (b && !b.disabled) { e.preventDefault(); b.click(); } } };
  addEventListener("keydown", enter);
  return k.then(({ pick }) => { removeEventListener("keydown", enter); return pick === 1 ? { print: true } : { go: true }; });
}
// The creatures on the title, a new few each time the game sends them, spread along the ground.
function castOf(views, pop) {
  const row = scene.querySelector(".cast") || scene.appendChild(el("div", "cast"));
  row.replaceChildren(); delete row.dataset.small;
  views.forEach((view, i) => {
    // by share of the stage, so a window that changes size keeps them spread out
    const a = actorOf(view, "solo");
    a.style.left = `calc(${((i + .5) * 100 / views.length).toFixed(3)}% - 48px)`; row.appendChild(a);
    a.view = view; a.slot = ((i + .5) * 100 / views.length).toFixed(3);
    // a new one grows out of its pad: scaled from its feet, so they stand on the pad in every frame, never above it
    if (pop) { a.querySelector(".body").style.transformOrigin = `50% ${a.style.getPropertyValue("--botx")}`; }
    if (pop) anim(a.querySelector(".body"), [{ transform: "scale(.1)" }, { transform: "scale(1.2, .85)", offset: .6 }, { transform: "scale(1)" }], 420, { delay: i * 90 * tempo });
  });
  logoRoom();
}
// When a creature on the title would reach up into the big name, or come within four pixels of it, the whole cast is
// drawn a size smaller (two thirds: still whole screen pixels), together so they stay one size. The name is never
// behind one.
// The name sits a fixed distance over the creatures' heads, not at the top of the stage, so a tall stage opens no hole
// between them: the sky above takes the slack. Never higher than under the bunting.
// On the title the three buttons sit in the stage's top-right corner: the bunting is strung up to 4px short of them, so
// no pennant hangs behind a button, and the big name keeps 4px below them wherever the two would meet.
const STAGE_PX = () => { const S = stageEl.getBoundingClientRect(); return { S, zk: S.width / stageEl.offsetWidth }; };
function toolsBox() {
  const t = $("tools").getBoundingClientRect(), { S, zk } = STAGE_PX();
  if (!app.classList.contains("ontitle") || !t.width) return null;
  return { left: (t.left - S.left) / zk - 1, bottom: (t.bottom - S.top) / zk - 1 };
}
function titleBunting() { const t = toolsBox(); return t ? Math.max(0, Math.floor(t.left) - 4) : stageEl.clientWidth; }
function placeLogo() {
  const box = scene.querySelector(".bigword.logo"), logo = box?.querySelector(".title"), row = scene.querySelector(".cast");
  if (!logo || !row || !row.children.length) return;
  const zk = stageEl.getBoundingClientRect().width / stageEl.clientWidth, S = scene.getBoundingClientRect();
  const heads = Math.min(...[...row.children].map(a => a.getBoundingClientRect().top + parseFloat(a.style.getPropertyValue("--topx")) * zk));
  const want = (heads - S.top) / zk - LOGO_GAP - logo.getBoundingClientRect().height / zk;
  const t = toolsBox(), L = logo.getBoundingClientRect(), right = (L.right - S.left) / zk;
  const floor = t && right + 4 > t.left ? Math.ceil(t.bottom) + 4 : LOGO_TOP;
  box.style.top = Math.max(floor, Math.round(want)) + "px";
}
const LOGO_TOP = 16, LOGO_GAP = 10;
function logoRoom() {
  placeLogo();
  const logo = scene.querySelector(".bigword.logo .title"), row = scene.querySelector(".cast");
  if (!logo || !row || row.dataset.small) return;
  const zk = stageEl.getBoundingClientRect().width / stageEl.clientWidth, L = logo.getBoundingClientRect(), m = 4 * zk;
  const reaches = a => { const r = a.getBoundingClientRect(), v = n => parseFloat(a.style.getPropertyValue(n)) * zk;
    const top = r.top + v("--topx"), left = r.left + v("--lx"), right = r.left + v("--rx");
    return top < L.bottom + m && right + m > L.left && left - m < L.right; };
  // all of them a size smaller together, so the four stay one size
  if (![...row.children].some(reaches)) return;
  row.dataset.small = "1";
  for (const a of [...row.children]) {
    const b = actorOf(a.view, "solo", 2 / 3); b.view = a.view; b.slot = a.slot;
    b.style.left = `calc(${a.slot}% - ${SIDE / 3}px)`; a.replaceWith(b);
  }
  placeLogo();
}
// How to play, pictured with the game's own pieces.
function paperOf(bits, view) {
  // the printed card: the line drawing in black on white paper, cut to the rows it fills
  const top = Math.max(0, Math.round(SIDE * view.span[0]) - 2), bot = Math.min(SIDE, Math.round(SIDE * view.span[1]) + 1);
  const c = document.createElement("canvas"); c.width = SIDE; c.height = bot - top;
  const g = c.getContext("2d"); g.fillStyle = themed("--white"); g.fillRect(0, 0, SIDE, bot - top); g.fillStyle = "#000";
  for (let y = top; y < bot; y++) for (let x = 0; x < SIDE; x++) if (bits[y * SIDE + x] === "1") g.fillRect(x, y - top, 1, 1);
  c.style.width = SIDE + "px"; c.style.height = (bot - top) + "px";
  const paper = el("div", "paper"); paper.append(c, el("b", "pname", view.name)); return paper;   // the name hangs under the paper
}
function ringOf(order) {
  // three discs in a ring, each with its element's picture three times as large, and an arrow along the ring from
  // each to the one it beats. Every piece is found pixel by pixel from whole-pixel centres, so the three arrows are
  // the same length and two pixels thick, and each name is centred under its disc (the top one inside the ring).
  const R = 33, r = 16, w = 2 * (R + r + 2), cx = w / 2, cy = r + 1 + R, h = Math.ceil(cy + R / 2) + r + 1, gap = 3;
  const c = document.createElement("canvas"); c.width = w; c.height = h; c.style.width = w + "px"; c.style.height = h + "px";
  const g = c.getContext("2d"), ink = themed("--line"), dot = (x, y, col) => { g.fillStyle = col; g.fillRect(x, y, 1, 1); };
  const at = i => { const t = -Math.PI / 2 + i * 2 * Math.PI / 3; return [Math.round(cx + R * Math.cos(t)), Math.round(cy + R * Math.sin(t)), t]; };
  const off = 2 * Math.asin((r + 1 + gap) / (2 * R)), head = 6;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const px = x + .5 - cx, py = y + .5 - cy, d = Math.hypot(px, py), t = Math.atan2(py, px);
    for (let i = 0; i < 3; i++) {
      const t0 = -Math.PI / 2 + i * 2 * Math.PI / 3 + off, t1 = t0 + 2 * Math.PI / 3 - 2 * off;
      let u = t - t0; while (u < 0) u += 2 * Math.PI; while (u >= 2 * Math.PI) u -= 2 * Math.PI;
      const along = u * R, len = (t1 - t0) * R;
      if (along > len) continue;
      const back = len - along;                       // how far from the tip
      if (Math.abs(d - R) < (back > head ? 1 : 1 + back * .6)) { dot(x, y, ink); break; }
    }
  }
  order.forEach((element, i) => {
    const [x0, y0] = at(i), fill = themed("--" + ({ fire: "coral", water: "blue", grass: "mint" })[element]);
    for (let y = -r - 1; y < r + 1; y++) for (let x = -r - 1; x < r + 1; x++) { const d = Math.hypot(x + .5, y + .5);
      if (d <= r + 1) dot(x0 + x, y0 + y, d > r - 1 ? ink : fill); }
    BITS[element].forEach((row, y) => [...row].forEach((ch, x) => { if (ch === "#") { g.fillStyle = ink; g.fillRect(x0 - 12 + x * 3, y0 - 12 + y * 3, 3, 3); } }));
  });
  const box = el("div", "ring"); box.style.width = w + "px"; box.style.height = (h + 17) + "px"; box.appendChild(c);
  order.forEach((element, i) => { const [x0, y0] = at(i), tag = el("span", "rname word " + element, W.elements[element]);
    tag.style.left = x0 + "px"; tag.style.top = (y0 + r + 3) + "px"; box.appendChild(tag); });
  return box;
}
function podiumOf(seats) {
  // the lobby's steps, small: the same stone, first the highest, each creature's feet on its carpet
  const row = el("div", "minipodium"), tall = [30, 24, 20];
  for (const i of [1, 0, 2]) {
    const col = el("div", "mcol p" + (i + 1)), block = el("div", "mblock"), feet = stander(seats[i]);
    block.style.height = tall[i] + "px"; block.appendChild(stepArt(80, tall[i], i + 1, null, true)); block.setAttribute("aria-label", W.ranks[i] || "");
    col.append(feet, block); row.appendChild(col);
  }
  return row;
}
function howtoPicture(s) {
  const arrow = () => el("i", "to big");
  // three cells of one size, each thing standing on the same line, the same arrow between each two
  const cell = (node, cls) => { const box = el("div", "hcell " + cls); box.appendChild(node); return box; };
  if (s.kind === "hatch") return [cell(eggPicture(), "c-egg"), arrow(), cell(stander(s.card), "c-born"), arrow(), cell(paperOf(s.paper, s.card), "c-printed")];
  if (s.kind === "ring") return [ringOf(s.ring)];
  if (s.kind === "fight") {
    // the champion the ladder starts with and its bubble saying what it will do, the four keys as a fight shows them,
    // and under both, what energy each costs or gives
    const champ = el("div", "hchamp"), bub = el("div", "hbub", s.bubble); champ.append(bub, portraitOf(s.card, 56));
    const pad = el("div", "hkeys");
    for (const k of s.keys) { const b = el("div", "key pill solo " + ACT_CLS[k.act]), top = el("b"); top.append(icon(k.act), el("span", "", k.label)); b.setAttribute("aria-label", k.note); b.appendChild(top); pad.appendChild(b); }
    const row = el("div", "hfrow"); row.append(champ, pad);
    const wrap = el("div", "hfight"); wrap.append(row, el("p", "henergy", s.energy || ""));
    return [wrap];
  }
  return [podiumOf(s.seats)];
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
    await question(c, askWord(c.placeholder, c.button, c.back));
    $("lang").hidden = true;
  },
  // The title: the name, a few creatures that change while nobody is there, and any key or click to start.
  async title(c) {
    const s = c.spec;
    const fresh = !stageEl.classList.contains("titled");
    if (fresh) {
      frameScene("titled");
      scene.appendChild(bunting(stageEl.clientWidth));
      scene.appendChild(bigWord(s.logo, "logo"));
      say(s.tagline); tunes.hurry(false); tunes.play("lobby");
    }
    $("lang").hidden = false;
    scene.querySelector(".bunting")?.replaceWith(bunting(titleBunting()));   // now the three buttons are in their corner
    castOf(s.creatures, !fresh);   // the first few simply stand there; the ones after pop in
    let off = () => {};
    const pressed = new Promise(done => {
      const go = e => { if (e.type === "keydown" && (e.key === "!" || e.metaKey || e.ctrlKey || e.altKey || e.key === "Tab")) return;
        sfx.tick(); done(e.type === "keydown" && (e.key === "c" || e.key === "C") && s.collection ? { collection: true } : { go: true }); };
      document.addEventListener("keydown", go); stageEl.addEventListener("pointerdown", go);
      off = () => { document.removeEventListener("keydown", go); stageEl.removeEventListener("pointerdown", go); };
    });
    const key = frameKey(s.start, "go start", { go: true });
    // the collection, beside PRESS START, on the C key
    let book = new Promise(() => {});
    if (s.collection) {
      keys.className = "titled";
      const b = el("button", "key pill solo calm"), top = el("b"); b.type = "button"; b.dataset.coll = "1"; top.append(icon("book"), el("span", "", s.collection)); b.appendChild(top);
      keys.appendChild(b); centred(top); keycap(b, "C");
      book = new Promise(done => b.addEventListener("click", e => { e.stopPropagation(); sfx.tick(); done({ collection: true }); }));
    }
    await question(c, Promise.race([pressed, key, book]));
    off();
  },
  // How to play: one idea a panel, with its picture; NEXT, or SKIP for the whole of it.
  async howto(c) {
    const s = c.spec, card = el("div", "card pill howto"), pic = el("div", "hpic"), dots = el("div", "hdots");
    if (!stageEl.classList.contains("howto")) { frameScene("howto"); tunes.play("calm"); }
    card.appendChild(el("h2", "ribbon", s.title)); pic.classList.add("k-" + s.kind); pic.append(...howtoPicture(s)); card.appendChild(pic);
    for (let i = 1; i <= s.of; i++) dots.appendChild(el("i", i <= s.step ? "on" : ""));
    card.appendChild(dots);
    showPanel(card, "", false); say(s.text, true);
    card.querySelectorAll(".rname").forEach(even);
    // three slots that never move: BACK (small, left; greyed on the first page), NEXT (large), SKIP (small, right)
    const asking = choose([{ label: s.back, cls: "calm", icon: "back", off: !s.can_back, pick: 2, role: "back" },
      { label: s.next, cls: "go", icon: "play", pick: 0, role: "next" }, { label: s.skip, cls: "calm", icon: "skip", pick: 1, role: "skip" }], "three");
    keys.dataset.enter = "1";
    await question(c, asking);
  },
  // The collection: a page of tiles, newest first, or one card opened from it. ← → turn the pages, 1-8 open a tile,
  // Esc goes back (to the page from a card, to the title from a page).
  async collection(c) {
    const s = c.spec;
    if (!stageEl.classList.contains("collected")) { frameScene("collected"); tunes.play("calm"); }
    let pick, picked = new Promise(done => pick = done);
    if (s.open) {
      const node = panelNode(Object.assign({}, s.open, { fresh: false }));
      if (s.open.title) { const t = el("div", "ctitle"); t.append(titleMark(s.open.title.key, s.open.card.portrait?.element), el("b", "", s.open.title.name)); t.setAttribute("aria-label", `${s.open.title.name}: ${s.open.title.why}`); (node.querySelector(".tcard") || node).appendChild(t); }
      showPanel(node); say(s.say);
      // PRINT CARD beside BACK (key P): the game says whether it is still on offer here, or PRINTED and greyed
      const r = s.open.reprint, opts = [{ label: s.back, cls: "calm", icon: "back", role: "skip" }];
      if (r) opts.push({ label: r.label, cls: "go", icon: "print", role: "print", off: r.printed });
      const k = choose(opts, "");
      k.then(({ pick: p }) => pick(opts[p].role === "print" ? { move: "print" } : { move: "back" }));
    } else {
      const box = el("div", "coll " + s.tab), head = tcBanner("collhead", "water", false, s.head), grid = el("div", s.tab === "titles" ? "albumgrid" : "collgrid");
      // the other tab beside it, dimmed, with its key: TAB goes between the creatures and the titles
      const other = el("button", "colltab"); other.type = "button"; other.appendChild(tcBanner("collhead off", "water", false, s.other)); keycap(other, W.key_tab);
      other.setAttribute("aria-label", s.other); other.addEventListener("click", () => { sfx.tick(); pick({ move: "tab" }); });
      // how many are shiny and how many secret: small labelled chips beside the banner, only when there are any
      const chips = el("span", "collchips"); for (const c of s.chips || []) chips.appendChild(el("span", "chip " + c.kind, c.text));
      box.append(head, chips, other);
      (s.titles || []).forEach(t => {
        const row = el("div", "atitle" + (t.found ? "" : " locked"));
        row.append(titleMark(t.key, "fire", !t.found, true), el("b", "", t.name), el("span", "", t.line));
        row.setAttribute("aria-label", `${t.name}: ${t.line}`); grid.appendChild(row);
      });
      if (s.empty) { const egg = el("div", "collempty"); const img = el("i", "eggpic"); egg.append(img, el("p", "", s.empty)); box.appendChild(egg); }
      s.tiles.forEach((t, i) => {
        const D = { ...tcDims(112, 56, 4), inside: true }, { card } = tcShell(t.card, finishOf(t.card), D, 56, "tile");
        card.querySelector(".tcmedal")?.remove();
        const rib = tcNameRibbon(t.name, t.card.element, finishOf(t.card), D, 4); card.appendChild(rib);
        const no = el("div", "tileno" + (t.rare ? " " + t.rare : "")); no.append(el("b", "", t.number), ...(t.mark ? [el("span", "rar", t.mark)] : [])); card.appendChild(no);
        if (t.title) { const m = titleMark(t.title, t.card.element, false, true); m.classList.add("tiletitle"); card.appendChild(m); }
        const tile = el("button", "ctile"); tile.type = "button"; tile.appendChild(card); keycap(tile, String(i + 1));
        tile.setAttribute("aria-label", [`${t.name} ${t.number}`, t.title_name].filter(Boolean).join(", "));
        tile.addEventListener("click", () => { sfx.tick(); pick({ tile: i }); });
        grid.appendChild(tile); tile.fit = rib.fit;
      });
      box.appendChild(grid);
      const dots = el("div", "hdots colldots"); if (s.of > 1) for (let i = 0; i < s.of; i++) dots.appendChild(el("i", i === s.page ? "on" : "")); box.appendChild(dots);
      box.fitText = () => { head.fit(); other.firstChild.fit();
        const cw = chips.childElementCount ? chips.offsetWidth + 4 : 0, both = head.offsetWidth + cw + 30 + other.offsetWidth, x = Math.round((box.offsetWidth - both) / 2);
        head.style.left = x + "px"; chips.style.left = x + head.offsetWidth + 4 + "px"; other.style.left = x + head.offsetWidth + cw + 30 + "px"; grid.querySelectorAll(".ctile").forEach(t => t.fit()); };
      showPanel(box, "", false); say(s.say);
      // PREV and NEXT only when there is another page to turn to; one page, or none, has BACK alone
      // BACK the back arrow every BACK has (the square is STOP's alone); the page turns the thin arrows of their keys
      const paged = s.of > 1, back = { label: s.back, cls: "go", icon: "back", role: "skip" };
      const k = paged ? choose([{ label: s.prev, cls: "calm", icon: "larrow", off: s.page === 0, role: "prev" }, back,
        { label: s.next, cls: "calm", icon: "rarrow", off: s.page >= s.of - 1, role: "fwd" }], "three") : choose([back]);
      k.then(({ pick: p }) => pick({ move: paged ? ["prev", "back", "next"][p] : "back" }));
    }
    // its own keys, ahead of the game's: the arrows, Esc, and 1-8
    const keyed = e => {
      if (menuShown() || (e.target && e.target.tagName === "INPUT")) return;
      const press = role => { const b = keys.querySelector(`button.key[data-role=${role}]`); if (b && !b.disabled) { e.preventDefault(); e.stopImmediatePropagation(); b.click(); } };
      if (e.key === "Escape" || e.key === "Backspace") press("skip");
      else if ((e.key === "Tab" || e.key === "t" || e.key === "T") && !s.open) { const b = panel.querySelector(".colltab"); if (b) { e.preventDefault(); e.stopImmediatePropagation(); b.click(); } }
      else if (e.key === "ArrowLeft" && !s.open) press("prev");
      else if (e.key === "ArrowRight" && !s.open) press("fwd");
      else if (!s.open && /^[1-8]$/.test(e.key)) { const t = panel.querySelectorAll(".ctile")[+e.key - 1]; if (t) { e.preventDefault(); e.stopImmediatePropagation(); t.click(); } }
    };
    addEventListener("keydown", keyed, true);
    try { await question(c, picked); } finally { removeEventListener("keydown", keyed, true); }
  },
  // Nobody has touched anything for a while: a countdown over whatever is on the screen.
  async still_there(c) {
    const s = c.spec, veil = el("div", "still"), card = el("div", "card pill stillcard"), count = bigWord(String(s.seconds), "count");
    card.append(ribbon(s.title), count, el("p", "", s.note));
    const b = el("button", "key pill go solo"), top = el("b"); b.type = "button"; top.append(icon("play"), el("span", "", s.button)); b.appendChild(top); keycap(b, W.key_enter); card.appendChild(b);
    veil.appendChild(card); app.appendChild(veil); centred(b.firstChild); sfx.alarm();
    const enter = e => { if (e.key === "Enter" && !menuShown()) { e.preventDefault(); b.click(); } }; addEventListener("keydown", enter);
    let left = s.seconds;
    const timer = setInterval(() => { left = Math.max(0, left - 1); count.firstChild.textContent = String(left); sfx.tick(); }, 1000);
    try { await question(c, new Promise(done => b.addEventListener("click", () => done({ here: true })))); }
    finally { clearInterval(timer); veil.remove(); removeEventListener("keydown", enter); }
  },
  // The goodbye: thanks, the player's creature waving, where the paper is, who made it, and the way back.
  async thanks(c) {
    const s = c.spec;
    // after REPRINT CARD the game asks again with the button PRINTED: only the keys change, the goodbye stays
    if (s.reprint?.printed && scene.querySelector(".thanksword")) return await question(c, thanksKeys(s));
    frameScene("thanked");
    scene.appendChild(bunting(stageEl.clientWidth));
    scene.appendChild(bigWord(s.title, "thanksword"));
    const actor = actorOf(s.card, "solo wave"); scene.appendChild(actor);
    const note = el("div", "atprinter pill"); note.append(rich(s.printer)); scene.appendChild(note);
    scene.appendChild(el("div", "credits", s.credits));   // who made it: one small dim line at the foot of the stage
    say(s.line);
    confetti(28); tunes.play("calm");
    await question(c, thanksKeys(s));
  },
  egg(c) { hidePanel(); keys.className = ""; keys.replaceChildren(waitKey()); eggScene(); say(c.message); sfx.crack(); tunes.play("hatch"); },
  // The egg has been wobbling for as long as the model took to read the word.
  async hatched(c) {
    STANDIN.mine(c.card.name);
    const egg = scene.querySelector(".egg") || eggScene();
    egg.stop?.(); egg.getAnimations().forEach(a => a.cancel());
    const pic = egg.querySelector("canvas"); CRACK.forEach((_, i) => crackEgg(pic, i));
    // two last shakes, harder; then the lid pops off, shell flies, a star goes off and the creature bounces up out of the cup
    for (const deg of [9, 15]) { sfx.crack(); await pose(egg, [-deg, deg, -deg, deg * .5, 0].map(d => ({ t: `rotate(${d}deg)` })), 55); await sleep(90); }
    const b = boxOf(egg), [lid, cup] = splitEgg(pic), cx = b.x, cy = b.y - b.h / 2 + 31;
    // the creature starts small inside the cup, behind its front, and climbs out over the rim
    const actor = actorOf(c.card, "solo"); actor.style.visibility = "hidden"; scene.insertBefore(actor, egg);
    egg.replaceChildren(lid, cup);
    sfx.hatch(); tunes.play("born");
    const shell = ["n", "s"], shards = flick([0, 1, 2, 3, 4, 5].map(i => [-150, -110, -70, -30, 20, 200, 160].map((a, k) => { const t = a * Math.PI / 180, r = 8 + i * 9;
      return [FXART.shard(k % 2 ? 6 : 8, shell[k % 2], k * 60 + i * 35), cx + Math.cos(t) * r, cy + Math.sin(t) * r * .8 + i * i * 1.5, i === 5 ? .5 : 1]; })), 70);
    // a star as wide as the egg
    const star = flick([[[FXART.star(12, "Y"), cx, cy]], [[FXART.star(24, "w"), cx, cy], [FXART.star(10, "Y", 4), cx, cy]], [[FXART.star(30, "Y"), cx, cy], [FXART.sparkle(5), cx - 36, cy - 8], [FXART.sparkle(5), cx + 36, cy - 6]],
      [[FXART.ring(32, "y", 3), cx, cy], [FXART.sparkle(3), cx - 42, cy - 14], [FXART.sparkle(3), cx + 42, cy - 12]], [[FXART.ring(36, "y", 2), cx, cy, .5]]], 70);
    // the lid flies off, turns over, falls to the ground, bounces once and fades
    const flip = (x, y, d, o) => ({ t: `translate(${x}px, ${y}px) rotate(${d}deg)`, o });
    const lidGoes = pose(lid, [flip(-2, -8, -8), flip(-6, -18, -18), flip(-12, -25, -32), flip(-18, -26, -50), flip(-24, -20, -70), flip(-29, -8, -95), flip(-33, 8, -120),
      flip(-36, 26, -150), flip(-38, 40, -172), flip(-39, 34, -174), flip(-40, 40, -176), flip(-40, 40, -176, .6), flip(-40, 40, -176, .3)], 70, true);
    const cupSits = pose(cup, [{ t: "scale(1.1, .88)" }, { t: "scale(.96, 1.05)" }, {}], 70);
    await pause(FRAME(140));
    const body = actor.querySelector(".body"); body.style.transformOrigin = `50% ${actor.spanBot * 100}%`;
    actor.style.visibility = "";
    const up = (y, sx = 1, sy = 1) => ({ t: `translateY(${-y}px) scale(${sx}, ${sy})` });
    const rises = (async () => {
      await pose(body, [up(0, .5, .5), up(12, .7, .74), up(34, .92, 1.08), up(50)], 75, true);
      scene.appendChild(actor);                                   // over the rim: now in front of the cup
      await pose(body, [up(46), up(30), up(10), up(0, 1.16, .84), up(0, .94, 1.06)], 75);
      body.style.transformOrigin = "";
    })();
    const g = boxOf(actor), top = g.y - g.h / 2 + g.h * actor.spanTop - 40, left = g.x - 30, right = g.x + 30;
    const glitter = flick([0, 1, 2, 3, 4, 5].map(i => [[left, top + 6], [right, top + 2], [left + 8, top - 6], [right - 6, top + 18]].map(([x, y], k) =>
      (i + k) % 3 === 2 ? null : [FXART.sparkle((i + k) % 3 ? 3 : 4, k % 2 ? "w" : "y"), x, y + i * 5])), 90);
    await Promise.all([shards, star, lidGoes, cupSits, rises, glitter]);
    await pose(egg, [{ o: .7 }, { o: .4 }, { o: .15 }], 80, true); egg.remove();
    if (c.shiny) { confetti(30); sfx.win(); say(c.shiny, true); await sleep(1300); }
    else await sleep(650);
    showPanel(panelNode(c.panel)); say(c.panel.say || "");
  },
  async panel(c) {
    if (!c.spec) { hidePanel(); say(c.message); return; }
    setWeather(null);       // the weather was the last fight's; the next challenge shows its own
    if (c.spec.celebrate) { sfx.win(); confetti(c.spec.celebrate); await sleep(900); }
    showPanel(panelNode(c.spec), panelPlace(c.spec), !/versus|title/.test(c.spec.kind || "")); say(c.spec.say || c.message);
    if (c.spec.kind === "title") stampDown(panel.firstChild);
    if (c.spec.kind === "crowned") markNew(c.spec);
    if (c.spec.kind === "note" || c.spec.kind === "crowned" || c.spec.kind === "lost") sprinkle(c.spec.kind);
  },
  async printing(c) {
    // Said where the game says everything else, so it is never on top of a
    // panel, and what was being said comes back when the paper is out.
    const was = sayBox.dataset.text || "", hot = sayBox.classList.contains("hot");
    say(c.text || W.printing, true);   // the board card says it is the board's
    await pause(c.seconds * 1000);
    say(was, hot);
  },
  async choose(c) {
    await question(c, choose(c.options.map(o => ({ label: o.label, note: o.note, cls: o.kind, icon: o.icon, esc: o.esc }))));
  },
  async open(c) { hidePanel(); keys.className = "four"; keys.replaceChildren(); say(""); await arena.open(c.me, c.foe, false); setWeather(c.weather); },
  async turn(c) {
    arena.intent(c.bubble); say(c.message, true);
    await question(c, choose(c.options.map(o => ({ label: o.label, note: o.note, off: o.off, icon: o.act, cls: ACT_CLS[o.act], cost: o.cost, needs: o.needs })), "four"));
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
    if (c.do !== "title" && c.do !== "ask_word" && c.do !== "still_there") $("lang").hidden = true;
    // Coming back to the title from elsewhere (nobody there, a run over), or asked whether anybody is still there:
    // nothing a last visitor left open (settings, help, a card's peek, a bubble) stays over it
    if ((c.do === "title" && !app.classList.contains("ontitle")) || c.do === "still_there") {
      closeTip(); if (panel.dataset.peek) closePeek();
      if (!veil.hidden) { menuFrom = null; closeMenu(); }
    }
    app.classList.toggle("ontitle", c.do === "title"); INRUN = !!c.inrun;   // the title shows the big name only: the header's small one steps aside
    try { if (handler) await handler(c); } catch (e) { console.error(c.do, e); }
  }
}

function applyWords(words) {
  W = words;
  document.documentElement.lang = W.language;
  $("logo").textContent = W.arena; document.title = W.tab_title;
  if (HAN.test(W.arena)) document.fonts.load("12px Fusion").then(() => drawTitle($("logo"), W.arena));
  $("gear").replaceChildren(pix("gear")); $("gear").setAttribute("aria-label", W.menu.settings);
  $("lang").replaceChildren(el("span", "", W.other_language));
  speaker();
  const wheel = $("wheel"); wheel.replaceChildren(); tipOn(wheel, () => W.tips?.wheel, { fill: "var(--bezel)", art: () => artOf(wheel) });
  ["fire", "grass", "water", "fire"].forEach((e, i) => { if (i) { const to = el("i", "to"); to.setAttribute("aria-label", W.beats); wheel.appendChild(to); } wheel.appendChild(elementChip(e)); });
}
// Back to the title, from the settings menu or the ! key, on every screen after the title. Before a creature is
// hatched it goes at once; during a run (the game says so: INRUN) the menu asks once, LEAVE THIS RUN? YES / NO.
let leaving = false;
const goHome = () => post({ restart: true }).then(() => setTimeout(() => location.reload(), 400));
function backToTitle() {
  if (app.classList.contains("ontitle")) return;
  if (!INRUN) { goHome(); return; }
  if (menuShown() !== "settings") openMenu("settings");
  leaving = true; menuSync();
}
$("gear").addEventListener("click", () => menuShown() === "settings" ? closeMenu() : openMenu("settings"));
$("lang").addEventListener("click", switchLanguage);
function switchLanguage() { post({ switch: true }).then(() => setTimeout(() => location.reload(), 400)); }
$("mute").addEventListener("click", () => { const on = !(sound.music || sound.effects); setSound("music", on); setSound("effects", on); menuSync(); });

// ------------------------------------------------------------ the settings menu and the help card
// Both the page's own: drawn over the stage with the card's material, the game dimmed behind and left exactly as it
// was. While one is open the game's keys do nothing; Esc closes it, ? or H opens the help.
const veil = el("div", "menuveil"); veil.hidden = true; app.appendChild(veil);
let menuFrom = null, alive = null;
const menuShown = () => veil.hidden ? null : veil.dataset.kind;
// A frame in the card's material, `w` by `h`: the ink line and its shadow, the band, a paper inside, gold corners.
function sheetBody(w, h, element = "water") {
  const band = TC_TONES[element].band, F = 7, p = pxCanvas(w + 2, h + 2);
  p.rect(2, 2, w, h, TC_INK); p.rect(0, 0, w, h, TC_INK); p.rect(2, 2, w - 4, h - 4, band[0]);
  p.rect(2, 2, w - 4, 1, band[1]); p.rect(2, 2, 1, h - 4, band[1]); p.rect(2, h - 3, w - 4, 1, band[2]); p.rect(w - 3, 2, 1, h - 4, band[2]);
  p.rect(F - 1, F - 1, w - 2 * F + 2, h - 2 * F + 2, TC_INK);
  for (let y = F; y < h - F; y++) for (let x = F; x < w - F; x++) p.dot(x, y, (x * 3 + y) % 7 ? "#fff8e8" : "#f8edd6");
  for (const [x, y] of [[1, 1], [w - 5, 1], [1, h - 5], [w - 5, h - 5]]) { p.rect(x, y, 4, 4, TC_INK); p.rect(x + 1, y + 1, 2, 2, "#ffc93c"); p.dot(x + 1, y + 1, "#fff2b8"); }
  p.c.className = "tcbody"; return p.c;
}
function sheet(kind, w, h, title) {
  const card = el("div", "sheet " + kind); card.style.width = w + "px"; card.style.height = h + "px";
  card.appendChild(sheetBody(w, h));
  const rib = tcBanner("sheettitle", "water", false, title); card.appendChild(rib);
  card.fitText = () => { rib.fit(); rib.style.left = Math.round((w - rib.offsetWidth) / 2) + "px"; };
  return card;
}
function optButton(text, cls, act) { const b = el("button", "opt pill " + (cls || "")); b.type = "button"; b.appendChild(el("span", "", text)); b.addEventListener("click", act); return b; }
function closeButton() { const b = optButton(W.help.close, "close cornerclose", () => closeMenu()); keycap(b, W.key_esc); b.prepend(b.lastChild); return b; }
// two choices side by side, the chosen one filled
function seg(choices, now, act, off) {
  const g = el("span", "seg");
  for (const [value, text] of choices) { const b = optButton(text, value === now ? "on" : "", () => act(value)); b.disabled = !!off; b.setAttribute("aria-pressed", value === now); g.appendChild(b); }
  return g;
}
function settingsCard() {
  const M = W.menu, card = sheet("settings", 296, 148, M.settings), rows = el("div", "sheetrows");
  const row = (label, ...control) => { rows.append(el("span", "slabel", label), (() => { const c = el("span", "sctl"); c.append(...control); return c; })()); };
  const onoff = kind => seg([[true, M.on], [false, M.off]], sound[kind], v => { setSound(kind, v); menuSync(); });
  row(M.music, onoff("music"));
  row(M.effects, onoff("effects"));
  const here = !$("lang").hidden, now = W.language;
  row(M.language_row, here ? seg([["en", M.english], ["zh", M.chinese]], now, v => { if (v !== now) switchLanguage(); }) : el("small", "snote", M.on_the_title));
  row(M.how_to_play_row, optButton(M.show, "go", () => openMenu("help", "settings")));
  // the collection opens from the title; anywhere else the row says so
  const shelf = keys.querySelector("button[data-coll]");
  row(M.collection, shelf ? optButton(M.show, "go", () => { closeMenu(); shelf.click(); }) : el("small", "snote", M.on_the_title));
  if (fullAble()) row(M.full_screen_row, seg([[true, M.on], [false, M.off]], fullNow(), v => setFull(v)));
  // back to the title, on every screen after it: at once before a creature is hatched, asked once during a run
  if (!app.classList.contains("ontitle")) {
    if (leaving && INRUN) row(M.leave_run, optButton(M.yes, "danger", goHome), optButton(M.no, "", () => { leaving = false; menuSync(); }));   // the question in the label's place
    else row(M.back_to_title, optButton(M.go, "go", () => { if (INRUN) { leaving = true; menuSync(); } else goHome(); }));
  }
  // as tall as its rows need, at the normal 16px a row and 4px between: it may cover more of the stage than the help
  const n = rows.children.length / 2, h = 22 + n * 16 + (n - 1) * 4 + 30;
  card.style.height = h + "px"; card.querySelector(".tcbody").replaceWith(sheetBody(296, h));
  card.appendChild(rows);
  const foot = el("div", "sheetfoot"); foot.append(el("small", "", M.foot)); card.append(foot, closeButton());
  return card;
}
// The help card has four pages on four tabs: how to play, the tempers, the specials, and more (← → or a click).
// 466 wide: inside the narrowest stage (480) with its frame showing on both sides.
let helpPage = 0;
function helpCard() {
  const H = W.help, card = sheet("help", 466, 148, H.tabs[helpPage]), cols = el("div", "helpcols p" + helpPage);
  const col = (head, ...items) => { const c = el("div", "hcol"); c.append(el("b", "hhead", head), ...items); cols.appendChild(c); };
  card.appendChild(closeButton());
  if (helpPage === 0) {
    col(H.elements, ...H.chain.map(([a, an, b, bn]) => { const r = el("span", "hrow chain"); r.append(elementChip(a), el("b", "", an), el("span", "", H.beats), elementChip(b), el("b", "", bn)); return r; }),
      el("span", "hline", H.edge));
    col(H.moves, ...H.actions.map(([act, name, line]) => { const r = el("span", "hrow " + ACT_CLS[act]); r.append(icon(act), el("b", "", name), el("span", "", line)); return r; }));
    col(H.controls, ...H.keys.filter(([key]) => key !== "F" || fullAble()).map(([key, what]) => { const r = el("span", "hrow keyrow"); const k = el("span", "kslot"); keycap(k, key, true); r.append(k, el("span", "", what)); return r; }));
  } else {
    const list = [null, H.tempers, H.specials, H.more][helpPage], rows = el("div", "glossary");
    const MORE_PIC = { sunny: () => pix("sunny"), shiny: () => icon("special"), secret: () => { const t = el("span", "two"); t.append(icon("special"), icon("special")); return t; }, titles: () => pix("crown") };
    // the three numbers on every card, each with the picture the cards draw it with
    const legend = () => { const t = el("span", "hlegend"); for (const [kind, text] of H.legend) t.append(kind === "hp" ? pix("heart") : kind === "qi" ? pix("energy") : icon("strike"), el("span", "", text)); return t; };
    for (const [id, name, line] of list) { const r = el("span", "hrow"); r.append(helpPage === 1 ? pix(TEMPER_PIX[id]) : helpPage === 3 ? (MORE_PIC[id] || (() => el("i")))() : icon("special"), el("b", "", name), id === "card" ? legend() : el("span", "", line)); rows.appendChild(r); }
    cols.append(rows);
  }
  card.appendChild(cols);
  // the tabs along the top edge, the page shown lit, with the keys that turn them at either end
  card.querySelector(".sheettitle").remove();
  const tabs = el("div", "helptabs left"), ribs = H.tabs.map((text, i) => {
    const r = tcBanner("helptab" + (i === helpPage ? " on" : ""), "water", false, text);
    r.setAttribute("role", "tab"); r.setAttribute("aria-selected", i === helpPage);
    r.addEventListener("click", () => { if (helpPage !== i) { helpPage = i; sfx.tick(); menuSync(); } });
    return r; });
  const end = text => { const k = el("span", "tabkey"); keycap(k, text); return k; };
  tabs.append(end(H.page_keys[0]), ...ribs, end(H.page_keys[1])); card.appendChild(tabs);
  card.fitText = () => ribs.forEach(r => r.fit());   // the tabs from the left corner, CLOSE on the right one
  return card;
}
// Full screen, where the browser offers it: the row and the F key both say what the document really is.
const fullAble = () => !!(document.fullscreenEnabled || document.webkitFullscreenEnabled);
const fullNow = () => !!(document.fullscreenElement || document.webkitFullscreenElement);
function setFull(on) {
  if (!fullAble() || on === fullNow()) return;
  const d = document, root = d.documentElement;
  const done = on ? (root.requestFullscreen || root.webkitRequestFullscreen).call(root) : (d.exitFullscreen || d.webkitExitFullscreen).call(d);
  if (done && done.catch) done.catch(() => menuSync());
}
for (const ev of ["fullscreenchange", "webkitfullscreenchange"]) document.addEventListener(ev, () => menuSync());
// Over the middle of the stage, on whole pixels.
function placeSheet(card) {
  const k = app.getBoundingClientRect().width / app.offsetWidth, a = app.getBoundingClientRect(), s = stageEl.getBoundingClientRect();
  const x = (s.left - a.left) / k + (s.width / k - card.offsetWidth) / 2, y = (s.top - a.top) / k + (s.height / k - card.offsetHeight) / 2;
  card.style.left = Math.round(x) + "px"; card.style.top = Math.round(y) + "px";
}
function openMenu(kind, from = null) {
  if (kind === "settings" && menuShown() !== "settings") leaving = false;
  if (kind === "help" && menuShown() !== "help") helpPage = 0;
  menuFrom = from; veil.dataset.kind = kind; veil.hidden = false; app.classList.add("menued");
  menuSync(true);
  // the menu is somebody there: the game's clock (arena.py, IDLE_AFTER) is told so while it stays open
  clearInterval(alive); alive = setInterval(() => { touched = 0; touch(); }, 20000); touched = 0; touch();
}
function menuSync(fresh) {
  if (veil.hidden) return;
  const card = veil.dataset.kind === "help" ? helpCard() : settingsCard();
  veil.replaceChildren(card); card.fitText(); document.fonts.ready.then(() => { card.fitText(); placeSheet(card); }); placeSheet(card);
  if (fresh) { sfx.tick(); anim(card, [{ transform: "translateY(12px) scale(.94)", opacity: 0 }, { transform: "none", opacity: 1 }], 200, { easing: "cubic-bezier(.3, 1.5, .5, 1)" }); }
}
function closeMenu() {
  if (menuFrom) { const back = menuFrom; menuFrom = null; veil.dataset.kind = back; menuSync(true); return; }
  veil.hidden = true; veil.replaceChildren(); app.classList.remove("menued"); clearInterval(alive); leaving = false; sfx.tick();
}
veil.addEventListener("pointerdown", e => { if (e.target === veil) closeMenu(); });
// Ahead of the game's own keys: while a menu is open they go to it alone; ? and H open the help from anywhere.
addEventListener("keydown", e => {
  const open = menuShown(), typing = e.target && e.target.tagName === "INPUT";
  if (!open && panel.dataset.peek && e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); closePeek(); return; }
  if (!open) {
    if (!typing && !e.metaKey && !e.ctrlKey && !e.altKey && (e.key === "?" || e.key === "h" || e.key === "H")) { e.preventDefault(); e.stopImmediatePropagation(); openMenu("help"); }
    else if (!typing && !e.metaKey && !e.ctrlKey && !e.altKey && (e.key === "f" || e.key === "F") && fullAble()) { e.preventDefault(); e.stopImmediatePropagation(); setFull(!fullNow()); }
    return;
  }
  e.stopImmediatePropagation();
  if (e.key === "Escape") { e.preventDefault(); closeMenu(); }
  else if (e.key === "?" || e.key === "h" || e.key === "H") { e.preventDefault(); if (open !== "help") openMenu("help", open); }
  else if (e.key === "!") { e.preventDefault(); backToTitle(); }
  else if (open === "help" && (e.key === "ArrowLeft" || e.key === "ArrowRight")) { e.preventDefault(); helpPage = (helpPage + (e.key === "ArrowLeft" ? W.help.tabs.length - 1 : 1)) % W.help.tabs.length; sfx.tick(); menuSync(); }
  else if ((e.key === "f" || e.key === "F") && !typing) { e.preventDefault(); setFull(!fullNow()); }
}, true);

// A page that has just loaded is handed what is standing on the stage and
// draws it without moving anything, then joins the commands from there.
async function start() {
  let s = null;
  while (!s) { try { s = await (await fetch("/scene")).json(); } catch (e) { await pause(1000); } }
  RUN = s.run; LAST = s.last; ART = s.art || [];
  // Nothing is measured or centred until the fonts are there: a word is a different width in the font that stands in.
  await Promise.all(['16px "Block"', '12px "Fusion"', '16px "Fusion Up"'].map(font => document.fonts.load(font, "Aa 字"))).catch(() => {});
  applyWords(s.words); sayBox.classList.remove("loading");
  SEAT = s.track; drawTrack(s.track);
  if (s.fight) {
    arena.open(s.fight.me, s.fight.foe, true); setWeather(s.fight.weather);
    if (s.fight.shrink) stageEl.classList.add("shrink");
    for (const side of ["me", "foe"]) if (arena.state[side].hp <= 0) arena.parts[side].actor.classList.add("down");
    keys.className = "four";
  } else if (s.lobby) drawLobby(s.lobby, true);
  else if (s.egg) eggScene();
  else if (s.solo) soloScene(s.solo);
  else backdrop("lobby");
  if (!s.fight) tunes.play(s.egg ? "hatch" : s.lobby ? "lobby" : "calm");
  if (s.panel) { setWeather(null); const sp = s.panel.spec; showPanel(panelNode(sp), panelPlace(sp), false); if (sp.kind === "crowned") markNew(sp); if (/note|crowned|lost/.test(sp.kind || "")) sprinkle(sp.kind); }
  say(s.panel && s.panel.spec.say || s.say);
  if (s.pending) inbox.push(s.pending);
  listen(); perform();
}
start();
