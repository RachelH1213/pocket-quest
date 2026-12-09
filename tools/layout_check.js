// Layout check for the arena page (development only; the game never loads it).
// Paste into the browser console on a screen of the game, then run layoutCheck().
// It measures, in the page's own pixels (1 = one game pixel, whatever the window size):
//   rows      - each row of chips: every piece's top and height, and whether they are level
//   panels    - each panel: the gap from its 1px frame to its contents on four sides, its centre's offset
//               from the centre of the stage, and how many kinds of writing it holds (size + weight)
//   portraits - each creature in a box: its drawn pixels (white edge left out) as a share of the box,
//               how far its middle is from the box's middle, and how high its feet are over the box's bottom
// The rules it reports against: rows level, padding equal, panels centred, at most three kinds of writing,
// creature about 85% of its box, centred, feet about 10% up, a NEW burst whole, on top and clear of the name's ribbon, plates and tile ribbons inside their card, every "…" unsmeared, the keys painted, each key's corner tab inside its button and clear of its words, PRESS START's words showing at every moment, a title after a run the same as the first, and no words cut by their box. floatCheck() (async, on a fight) checks the floating words against the plates. tipCheck() (async) opens every tap-to-explain bubble on the screen and checks each is named, inside the stage, and clear of the intent bubble, the keys, the plates (of the other plate, when a plate's chip was tapped, its name and life rows) and the fighters' faces.
function layoutCheck() {
  const stage = document.getElementById("stage");
  const k = stage.getBoundingClientRect().width / stage.clientWidth;
  const box = e => { const r = e.getBoundingClientRect(); return { x: r.left / k, y: r.top / k, w: r.width / k, h: r.height / k }; };
  const n = v => Math.round(v * 10) / 10;
  const shown = e => e.getClientRects().length && getComputedStyle(e).visibility !== "hidden";
  const label = e => ((e.className.baseVal ?? e.className).toString().split(" ")[0] || e.tagName.toLowerCase()) + (e.textContent.trim() ? " '" + e.textContent.trim().slice(0, 10) + "'" : "");
  const report = { screen: document.body.dataset.screen || "", rows: [], panels: [], portraits: [] };

  // the rows of chips: pieces laid side by side in one container
  const ROWS = ".cchead, .ccstats, .crow, .brow, .r1, .r3, .nmline, .htags, .plate, .tags, .vhead, .row";
  for (const row of document.querySelectorAll(ROWS)) {
    if (!shown(row)) continue;
    const kids = [...row.children].filter(c => shown(c) && getComputedStyle(c).position !== "absolute");
    if (kids.length < 2) continue;
    const parts = kids.map(c => ({ what: label(c), top: n(box(c).y), h: n(box(c).h) }));
    const tops = new Set(parts.map(p => p.top)), hs = new Set(parts.map(p => p.h));
    report.rows.push({ row: label(row), level: tops.size === 1 && hs.size === 1, parts });
  }
  // the ability grid: every tag the same width and height, every description starting on one x
  for (const grid of document.querySelectorAll(".ccabil")) {
    const tags = [...grid.querySelectorAll(".cctag")].map(box), words = [...grid.querySelectorAll(".ccdesc")].map(box);
    report.rows.push({ row: "ccabil", level: new Set(tags.map(t => n(t.w) + "x" + n(t.h))).size === 1 && new Set(words.map(w => n(w.x))).size === 1,
      tags: tags.map(t => n(t.w) + "x" + n(t.h)), wordsX: words.map(w => n(w.x)), wordsH: words.map(w => n(w.h)) });
  }

  // the panels: frame to contents on each side, centre against the stage's, kinds of writing
  const S = box(stage);
  const PANELS = ".card, .vcard, .tcard, .skybanner, .hudbox";
  for (const p of document.querySelectorAll(PANELS)) {
    if (!shown(p) || p.closest(".ccbody")) continue;
    const b = box(p), kids = [...p.children].filter(c => shown(c) && getComputedStyle(c).position !== "absolute");
    if (!kids.length) continue;
    const r = kids.map(box), L = Math.min(...r.map(q => q.x)), T = Math.min(...r.map(q => q.y));
    const R = Math.max(...r.map(q => q.x + q.w)), B = Math.max(...r.map(q => q.y + q.h));
    const kinds = new Set();
    const walk = node => { for (const c of node.childNodes) {
      if (c.nodeType === 3 && c.textContent.trim()) { const host = c.parentElement.classList.contains("cjk") ? c.parentElement.parentElement : c.parentElement;   // Chinese is drawn single-stroke inside its own span
        const s = getComputedStyle(host); kinds.add(s.fontSize + (s.textShadow === "none" ? " thin" : " thick")); }
      else if (c.nodeType === 1 && shown(c)) walk(c); } };
    walk(p);
    report.panels.push({ panel: label(p), size: n(b.w) + "x" + n(b.h),
      pad: { top: n(T - b.y - 1), right: n(b.x + b.w - 1 - R), bottom: n(b.y + b.h - 1 - B), left: n(L - b.x - 1) },
      centre: { dx: n(b.x + b.w / 2 - (S.x + S.w / 2)), dy: n(b.y + b.h / 2 - (S.y + S.h / 2)) },
      writing: [...kinds].sort() });
  }

  // the portraits: the creature's own pixels against its box
  for (const pic of document.querySelectorAll(".ccpic, .tcart, .card .pic, .vcard .pic, .vpic")) {
    const cv = pic.querySelector("canvas"); if (!cv || !shown(pic)) continue;
    const g = cv.getContext("2d").getImageData(0, 0, cv.width, cv.height).data;
    let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
    for (let y = 0; y < cv.height; y++) for (let x = 0; x < cv.width; x++) {
      const i = (y * cv.width + x) * 4;
      if (g[i + 3] && !(g[i] === 255 && g[i + 1] === 253 && g[i + 2] === 246)) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    }
    if (x1 < 0) continue;
    const c = box(cv), bx = box(pic), sx = c.w / cv.width, sy = c.h / cv.height;
    const inner = { x: bx.x + 1, y: bx.y + 1, w: bx.w - 2, h: bx.h - 2 };
    const ink = { x: c.x + x0 * sx, y: c.y + y0 * sy, w: (x1 - x0 + 1) * sx, h: (y1 - y0 + 1) * sy };
    report.portraits.push({ portrait: label(pic), box: n(inner.w) + "x" + n(inner.h), creature: n(ink.w) + "x" + n(ink.h),
      longer: Math.round(100 * Math.max(ink.w / inner.w, ink.h / inner.h)) + "%",
      dx: n(ink.x + ink.w / 2 - (inner.x + inner.w / 2)),
      feet: Math.round(100 * (inner.y + inner.h - (ink.y + ink.h)) / inner.h) + "%",
      clipped: ink.x < inner.x - .1 || ink.y < inner.y - .1 || ink.x + ink.w > inner.x + inner.w + .1 || ink.y + ink.h > inner.y + inner.h + .1 });
  }
  // the buttons: the key's corner tab clear of the words, the words centred in the button, nothing cut off
  report.keys = [...document.querySelectorAll("#keys .key, .stillcard .key")].filter(shown).map(b => {
    const cap = b.querySelector(".keycap"), bb = box(b), words = [...b.querySelectorAll(":scope > b, :scope > small")].filter(shown);
    const cut = [...b.querySelectorAll("span, small")].some(e => e.scrollWidth > e.clientWidth + 1);
    // the corner tab clear of the words by 1px at least, across or down (it sits above-left of them)
    const clearOf = w => { const c = box(cap), r = box(w); return Math.max(r.x - (c.x + c.w), r.y - (c.y + c.h)); };
    const gap = cap ? Math.min(...words.map(clearOf)) : null;
    const dx = words.length ? n(words.map(w => box(w).x + box(w).w / 2).reduce((a, c) => a + c, 0) / words.length - (bb.x + bb.w / 2)) : 0;
    // inside the button's outline, and in the button's own colour darkened, never a white fill
    const inside = !cap || (box(cap).x >= bb.x + .9 && box(cap).y >= bb.y + .9);
    const fill = cap ? getComputedStyle(cap).backgroundColor : "", white = /rgba?\((2[45]\d), (2[45]\d), (2[45]\d)/.test(fill);
    return { key: label(b), cap: cap ? cap.dataset.key : "", gap: gap == null ? null : n(gap), inside, dx, cut, ok: (!cap || (gap >= 1 && inside && !white)) && !cut && Math.abs(dx) <= 1 };
  });
  // the NEW burst on a fresh card: whole inside the stage (nothing cuts it) and drawn over everything under it
  // (the frame, the ribbon), so each of its corners and its middle are the burst itself when looked at from above
  report.bursts = [...document.querySelectorAll(".tcnew")].filter(shown).map(b => {
    const r = b.getBoundingClientRect(), bb = box(b), on = (x, y) => b.contains(document.elementFromPoint(x, y));
    const whole = bb.x >= S.x - .1 && bb.y >= S.y - .1 && bb.x + bb.w <= S.x + S.w + .1 && bb.y + bb.h <= S.y + S.h + .1;
    const top = [[.5, .5], [.3, .3], [.7, .3], [.3, .7], [.7, .7]].every(([fx, fy]) => on(r.left + fx * r.width, r.top + fy * r.height));
    const over = (a, c) => a.x < c.x + c.w && c.x < a.x + a.w && a.y < c.y + c.h && c.y < a.y + a.h;
    const clear = ![...b.parentElement.querySelectorAll(".tcname")].some(nm => over(bb, box(nm)));   // never over the name's ribbon
    return { burst: n(bb.x) + "," + n(bb.y) + " " + n(bb.w) + "x" + n(bb.h), whole, top, clear, ok: whole && top && clear };
  });
  // the number plate and a tile's name ribbon: inside their own card's outline
  report.inside = [...document.querySelectorAll(".tcno, .ctile .tcname")].filter(shown).map(e => {
    const c = box(e.closest(".tcard")), b = box(e);
    return { what: label(e), ok: b.x >= c.x - .1 && b.y >= c.y - .1 && b.x + b.w <= c.x + c.w + .1 && b.y + b.h <= c.y + c.h + .1 };
  });
  // the keys painted: each one's fill (its ::before) is not its own navy, and its words are not the fill's colour.
  // On the title, the keys as a whole are compared with the first title this tab saw (kept in sessionStorage): a title
  // reached after a run must look the same as a fresh one. PRESS START's blink is left out (it is meant to go off).
  const keySig = b => { const f = getComputedStyle(b, "::before"), w = b.querySelector(":scope > b");
    return [b.className.replace(/\bpicked\b/, "").trim(), b.disabled, f.backgroundColor, f.content, getComputedStyle(b).isolation, w ? getComputedStyle(w).color : "", b.textContent.trim()].join("|"); };
  report.keysPainted = [...document.querySelectorAll("#keys button")].filter(shown).map(b => {
    const fill = getComputedStyle(b, "::before").backgroundColor, w = b.querySelector(":scope > b");
    return { key: label(b), ok: fill !== getComputedStyle(b).backgroundColor && fill !== "rgba(0, 0, 0, 0)" && (!w || getComputedStyle(w).color !== fill) };
  });
  if (stage.classList.contains("titled")) {
    const now = [document.getElementById("keys").className, ...[...document.querySelectorAll("#keys button")].map(keySig)].join("\n");
    const first = sessionStorage.getItem("layoutCheck.title");
    if (!first) sessionStorage.setItem("layoutCheck.title", now);
    report.title = { ok: !first || first === now, first: !first, ...(first && first !== now ? { was: first, now } : {}) };
  }
  // PRESS START's words never vanish: no animation on them or round them takes them to nothing at any moment of
  // its cycle (every keyframe looked at, so both halves of a blink are sampled), and they are showing now
  report.startLabel = [...document.querySelectorAll("#keys .key.start")].filter(shown).map(b => {
    const words = b.querySelector("b span"), chain = []; for (let e = words; e && e !== document.body; e = e.parentElement) chain.push(e);
    const fades = chain.flatMap(e => e.getAnimations()).filter(a => a.effect?.getKeyframes().some(k => k.opacity === "0" || k.opacity === 0 || k.visibility === "hidden"));
    const now = chain.every(e => getComputedStyle(e).opacity !== "0" && getComputedStyle(e).visibility !== "hidden");
    return { key: label(b), now, fades: fades.map(a => a.animationName || "animation"), ok: now && !fades.length };
  });
  // every "…" on the page drawn without the 1px shadow (with it, the dots smear into dashes)
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), smeared = [];
  while (walk.nextNode()) { const t = walk.currentNode;
    if (t.nodeValue.includes("…") && t.parentElement && shown(t.parentElement) && getComputedStyle(t.parentElement).textShadow !== "none") smeared.push(label(t.parentElement)); }
  report.ellipses = { ok: !smeared.length, smeared };
  // no words cut by their box: every shown element that holds words of its own is as wide as its words (scrollWidth
  // within clientWidth), and the words lie inside every box round them that clips (overflow other than visible, or a clip-path). An
  // element whose rule is to end in "…" (text-overflow: ellipsis) is listed apart, as meant, not as cut.
  // the header's tools (language, gear, sound) end at the header's right edge on every screen, the title's too
  { const top = document.querySelector("#top"), tools = document.querySelector("#tools");
    if (top && tools) { const t = top.getBoundingClientRect(), r = tools.getBoundingClientRect();
      report.tools = { ok: Math.abs(t.right - r.right) < 1, right: Math.round(r.right), edge: Math.round(t.right) }; } }
  // the title has no header band: nothing over the frame but the cabinet's padding (2px, and the frame's 1px margin);
  // its buttons are inside the stage, clear of the bunting and the big name
  if (document.querySelector("#app.ontitle")) {
    const A = document.querySelector("#app").getBoundingClientRect(), B = document.querySelector(".bezel").getBoundingClientRect();
    const k = A.width / document.querySelector("#app").offsetWidth, St = document.querySelector("#stage").getBoundingClientRect();
    const T = document.querySelector("#tools").getBoundingClientRect(), hit = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
    const bunt = document.querySelector(".bunting")?.getBoundingClientRect(), logo = document.querySelector(".bigword.logo .title")?.getBoundingClientRect();
    const band = Math.round((B.top - A.top) / k), inside = T.left >= St.left && T.right <= St.right && T.top >= St.top && T.bottom <= St.bottom;
    report.titlehead = { ok: band <= 3 && inside && !(bunt && hit(T, bunt)) && !(logo && hit(T, logo)), band, inside,
      bunting: !!(bunt && hit(T, bunt)), logo: !!(logo && hit(T, logo)) };
  }
  report.cut = [];
  report.ellipsised = [];
  for (const e of document.querySelectorAll("#app *")) {
    if (!shown(e) || e.closest("svg") || ![...e.childNodes].some(t => t.nodeType === 3 && t.nodeValue.trim())) continue;
    const st = getComputedStyle(e);
    if (st.textOverflow === "ellipsis" && e.scrollWidth > e.clientWidth + 1) { report.ellipsised.push(label(e)); continue; }
    const rg = document.createRange(); rg.selectNodeContents(e); const t = rg.getBoundingClientRect();
    if (!t.width) continue;
    let why = st.overflowX !== "visible" && e.scrollWidth > e.clientWidth + 1 ? "wider than its box" : "";
    for (let a = e; !why && a && a.id !== "app"; a = a.parentElement) {
      const s = getComputedStyle(a); if (s.overflowX === "visible" && s.overflowY === "visible" && s.clipPath === "none") continue;
      // across to the half pixel; up and down, the letters themselves (a font's box is taller than its letters: they
      // stand about one font size tall round the middle of each line of it, less a pixel each end)
      const r = a.getBoundingClientRect(), fs = parseFloat(st.fontSize) * r.height / Math.max(1, a.offsetHeight || r.height);
      const lines = [...rg.getClientRects()].filter(q => q.width), off = q => { const m = (q.top + q.bottom) / 2; return m - fs / 2 + 1 < r.top - .5 || m + fs / 2 - 1 > r.bottom + .5; };
      if (t.left < r.left - .5 || t.right > r.right + .5 || lines.some(off)) why = "outside " + label(a);
    }
    // and inside the panel, card, plate or key it is written on, even one that does not clip (its words would run
    // over its edge or out of it)
    const host = !why && !e.closest(".tcnew") && e.closest(".sheet, .tcard, .card, .hudbox, .key, .vcard, .coll");   // the NEW sticker hangs over its corner on purpose
    if (host) { const r = host.getBoundingClientRect(); if (t.left < r.left - .5 || t.right > r.right + .5) why = "past the edge of " + label(host); }
    if (why) report.cut.push({ what: label(e), text: e.textContent.trim().slice(0, 30), why });
  }
  return report;
}

// The words that float over a fighter (+1 ENERGY, -5, BLOCKED!, POISONED...) never cover a plate. On a fight, run
// `await floatCheck()`: it floats the usual ones over both fighters at once, two deep, and looks at each of them all
// through its life (it pops in at twice its size) against both plates. A float must stay in the band under the plates.
// The title's creatures stand on their pads at every frame: pop the cast in again and watch each one through its
// growing and two breaths. A creature's feet (the lowest row it draws) must never be above the top of its pad.
async function castCheck() {
  const row = document.querySelector(".cast"); if (!row) return { ok: true, none: true };
  castOf([...row.children].map(a => a.view), true);
  const hits = [], until = performance.now() + 3400; let frames = 0;
  while (performance.now() < until) {
    await new Promise(r => requestAnimationFrame(r)); frames++;
    for (const a of row.children) {
      const c = a.querySelector(".body canvas").getBoundingClientRect(), pad = a.querySelector(".pad").getBoundingClientRect();
      const feet = c.top + a.spanBot * c.height;
      if (feet < pad.top - .5) hits.push({ who: a.view.name, above: Math.round(pad.top - feet) });
    }
  }
  return { ok: !hits.length, frames, hits: hits.slice(0, 6) };
}
async function floatCheck() {
  if (typeof arena === "undefined" || !arena.parts || !document.querySelector(".hudbox")) return { ok: true, skipped: "no fight" };
  const plates = [...document.querySelectorAll(".hudbox")].map(e => e.getBoundingClientRect());
  const over = (a, c) => a.left < c.right && c.left < a.right && a.top < c.bottom && c.top < a.bottom;
  const hits = new Set(), seen = new Set();
  const runs = [arena.say("me", W.float_qi, "qi"), arena.number("foe", "-5", "R", 3), arena.say("foe", W.float_blocked, "note"),
    arena.say("me", W.float_poisoned, "note"), arena.number("me", "-2", "V", 2), arena.say("foe", W.float_halved, "note")];
  let done = false; Promise.all(runs).then(() => done = true);
  while (!done) {
    for (const c of document.querySelectorAll("#fx canvas.float")) { const r = c.getBoundingClientRect(); seen.add(c);
      if (plates.some(p => over(r, p))) hits.add(Math.round(r.left) + "," + Math.round(r.top) + " " + Math.round(r.width) + "x" + Math.round(r.height)); }
    await new Promise(d => requestAnimationFrame(d));
  }
  return { ok: !hits.size, floats: seen.size, hits: [...hits] };
}

// Round 26, tap to explain: click every explainable thing on the screen in turn and check its bubble: there, with a
// name; whole inside the stage; not over the champion's intent bubble or the move keys; not cut. Closes each after.
async function tipCheck() {
  const stage = document.getElementById("stage"), sr = stage.getBoundingClientRect(), keysBox = document.getElementById("keys").getBoundingClientRect();
  const intent = document.querySelector(".bubble:not([hidden])"), ib = intent && intent.isConnected && intent.offsetParent ? intent.getBoundingClientRect() : null;
  const over = (a, b) => b && a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
  const seen = [], bad = [];
  const nodes = [...document.querySelectorAll(".tippable")].filter(n => n.offsetParent && n.getBoundingClientRect().width && !n.closest("[hidden]"));
  for (const n of nodes) {
    n.click(); await new Promise(d => requestAnimationFrame(d));
    const tip = document.querySelector(".tip"), what = (n.className.baseVal ?? n.className).split(" ")[0] + (n.id ? "#" + n.id : "");
    if (!tip) { bad.push({ what, why: "no bubble" }); continue; }
    // where it stands, not where its pop-in scale has it this frame
    const zk = sr.width / stage.offsetWidth, x0 = sr.left + stage.clientLeft * zk, y0 = sr.top + stage.clientTop * zk;
    const r = { left: x0 + tip.offsetLeft * zk, top: y0 + tip.offsetTop * zk }; r.right = r.left + tip.offsetWidth * zk; r.bottom = r.top + tip.offsetHeight * zk;
    const name = tip.querySelector("b")?.textContent || "";
    const why = [];
    // Round 27: never over a plate (of the other plate, when a plate's own chip was tapped, its name and life rows),
    // nor over a fighter's face (the top half of its drawn picture)
    if (!stage.classList.contains("carded")) {
      const own = n.closest(".hudbox");
      for (const p of document.querySelectorAll("#hud .hudbox")) {
        let pr = p.getBoundingClientRect(); const low = p.querySelector(".r3");
        if (own && p !== own && low) pr = { left: pr.left, right: pr.right, top: pr.top, bottom: low.getBoundingClientRect().top };
        if (over(r, pr)) why.push("over a plate" + (p === own ? " (its own)" : ""));
      }
      for (const a of document.querySelectorAll("#scene .actor")) {
        if (!a.offsetParent || getComputedStyle(a).visibility === "hidden") continue;
        const ar = a.getBoundingClientRect(), s = ar.width / (a.offsetWidth || 96), v = k => parseFloat(a.style.getPropertyValue(k)) || 0;
        const top = ar.top + v("--topx") * s, bot = ar.top + (v("--botx") || a.offsetHeight) * s;
        const px = zk, face = { left: ar.left + v("--lx") * s + px, right: ar.left + (v("--rx") || a.offsetWidth) * s - px, top: top + px, bottom: top + (bot - top) * .55 - px };   // a pixel of give: touching is not covering
        if (over(r, face)) why.push("over a fighter's face");
      }
    }
    if (!name) why.push("no name");
    // inside the stage, or (when the stage has no free room) over the say box, risen into the stage's floor at most
    const say = document.getElementById("say").getBoundingClientRect(), app = document.getElementById("app");
    if (tip.classList.contains("oversay")) {
      const ak = app.getBoundingClientRect().width / app.offsetWidth, ax = app.getBoundingClientRect().left, ay = app.getBoundingClientRect().top;
      Object.assign(r, { left: ax + tip.offsetLeft * ak, top: ay + tip.offsetTop * ak }); r.right = r.left + tip.offsetWidth * ak; r.bottom = r.top + tip.offsetHeight * ak;
      if (r.left < say.left - .5 || r.right > say.right + .5 || r.bottom > say.bottom + .5 || r.top < sr.top) why.push("over the say box, but outside it");
    } else if (r.left < sr.left - .5 || r.right > sr.right + .5 || r.top < sr.top - .5 || r.bottom > sr.bottom + .5) why.push("outside the stage");
    if (over(r, ib)) why.push("over the intent bubble " + [r, ib].map(q => [q.left, q.top, q.width, q.height].map(Math.round).join(",")).join(" / "));
    if (over(r, keysBox)) why.push("over the keys");
    for (const part of tip.children) if (part.scrollWidth > part.clientWidth + 1) why.push("cut: " + part.textContent);
    seen.push(name);
    if (why.length) bad.push({ what, name, why });
    document.body.click(); await new Promise(d => requestAnimationFrame(d));
  }
  return { ok: !bad.length, tips: seen.length, names: seen, bad };
}
