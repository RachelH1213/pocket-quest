// Contact sheets of the arena's effects (development only; the game never loads it).
// Load it into the page during a fight, then `await fxSheet(name)` for one of the names in FX_RECIPES:
// the effect plays, every frame it shows is photographed (the stage copied, its pictures with it), and the
// frames are laid side by side on a white sheet over the page. `fxSheetClear()` takes the sheet away.
// The effects run as the fight would run them; nothing here changes what the game decides.

(() => {
  const SHEET_W = 2000;
  // a copy of the stage as it is this moment: its canvases' pixels, and the poses animations are holding
  function still() {
    const copy = stageEl.cloneNode(true), from = [...stageEl.querySelectorAll("canvas")], to = [...copy.querySelectorAll("canvas")];
    from.forEach((c, i) => { const t = to[i]; t.width = c.width; t.height = c.height; t.getContext("2d").drawImage(c, 0, 0); });
    const walk = n => [n, ...n.querySelectorAll("*")], a = walk(stageEl), b = walk(copy), moving = new Set(stageEl.getAnimations({ subtree: true }).map(x => x.effect.target));
    a.forEach((n, i) => { if (moving.has(n)) { const s = getComputedStyle(n); b[i].style.transform = s.transform; b[i].style.opacity = s.opacity; b[i].style.filter = s.filter; } });
    copy.style.width = stageEl.clientWidth + "px"; copy.style.height = stageEl.clientHeight + "px"; copy.style.flex = "none";
    return copy;
  }
  let frames = [], due = false;
  const snap = () => { if (due) return; due = true; setTimeout(() => { due = false; frames.push(still()); }, 0); };

  // crop: [x, y, w, h] of the stage, in its own pixels; s: screen pixels to one of its pixels
  function lay(title, crop, s) {
    const [x, y, w, h] = crop, cols = Math.max(1, Math.floor(SHEET_W / (w * s + 12)));
    const sheet = document.createElement("div"); sheet.id = "fxsheet";
    sheet.style.cssText = `position:absolute;left:0;top:0;z-index:99999;background:#fff;padding:10px;display:grid;width:${cols * (w * s + 12)}px;gap:12px 12px;grid-template-columns:repeat(${cols}, ${w * s}px);font:16px monospace;color:#222;text-shadow:none`;
    const head = document.createElement("div"); head.textContent = `${title} -- ${frames.length} frames`; head.style.gridColumn = "1 / -1"; sheet.appendChild(head);
    frames.forEach((f, i) => {
      const cell = document.createElement("div"), win = document.createElement("div"), lab = document.createElement("div");
      win.style.cssText = `position:relative;width:${w * s}px;height:${h * s}px;overflow:hidden;outline:1px solid #ccc`;
      f.style.position = "absolute"; f.style.left = -x * s + "px"; f.style.top = -y * s + "px"; f.style.transformOrigin = "0 0";
      f.style.transform = `scale(${s})`; f.style.margin = "0";
      win.appendChild(f); lab.textContent = i + 1; cell.append(win, lab); sheet.appendChild(cell);
    });
    document.body.appendChild(sheet);
    return fxSheetRect();
  }
  window.fxSheetRect = () => { const r = document.getElementById("fxsheet").getBoundingClientRect(); return { x: r.left, y: r.top, width: Math.ceil(r.width), height: Math.ceil(r.height) }; };
  window.fxSheetClear = () => document.getElementById("fxsheet")?.remove();
  window.fxSheet = async (name) => {
    const r = FX_RECIPES[name]; fxSheetClear(); frames = [];
    if (r.before) await r.before();
    FXSNAP = snap; let tick = 0;
    if (r.every) tick = setInterval(snap, r.every);
    try { await r.run(); } finally { FXSNAP = null; clearInterval(tick); }
    await new Promise(done => setTimeout(done, 20));
    if (r.after) await r.after();
    // a fight's sheet shows the whole stage: the words over the fighters stand up over their plates' lower edge
    return lay(name, r.crop || [0, 0, stageEl.clientWidth, stageEl.clientHeight], r.s || 2);
  };

  // ------------------------------------------------------------ the effects, one recipe each
  const A = arena, keep = { me: { ...A.state.me }, foe: { ...A.state.foe } };
  const reset = async () => {
    hidePanel(); fx.querySelectorAll(".fxp, .fxpix").forEach(n => n.remove()); A.slots = { me: [], foe: [] }; A.bubble.hidden = true;   // a round hides the bubble
    for (const [side, p] of Object.entries(A.parts)) { clearInterval(p.shield.dome?.alive); A.brace(side, false); p.shield.classList.remove("on", "mirror"); p.shield.replaceChildren(); p.shield.dome = null;
      for (const n of [p.actor, p.body, p.shield]) { n.style.transform = ""; n.style.filter = ""; n.style.opacity = ""; } }
    A.sync({ ...keep.me, qi: 1, poisoned: false }, { ...keep.foe, qi: 1, poisoned: false });
  };
  const qi = (me, foe) => ({ me, foe });
  const el1 = () => A.parts.me.element;
  const special = (special, more = {}) => ({ who: "me", kind: "special", special, label: special.toUpperCase(), shout: special.toUpperCase(), qi: qi(0, 1), ...more });
  // what each special does, as the rules' steps say it (arena_rules.resolve); the numbers are samples
  window.FX_RECIPES = {
    charge: { before: reset, run: () => A.charge("me", { qi: qi(2, 1) }) },
    strike: { before: reset, run: () => A.lunge("me", () => A.hurt("foe", 2, { by: el1() })) },
    "strike-advantage": { before: reset, run: () => A.lunge("me", () => A.hurt("foe", 3, { by: el1(), edge: true })) },
    "guard-raise": { before: reset, every: 140, run: () => { A.raise("foe", false); return new Promise(d => setTimeout(d, 700)); } },
    "guard-lower": { before: async () => { await reset(); A.raise("foe", false); await new Promise(d => setTimeout(d, 400)); }, run: () => A.lower("foe") },
    "guard-lower-me": { before: async () => { await reset(); A.raise("me", false); await new Promise(d => setTimeout(d, 400)); }, run: () => A.lower("me") },
    "mirror-pop": { before: async () => { await reset(); A.raise("me", true); await new Promise(d => setTimeout(d, 400)); }, run: () => A.lower("me") },
    "guard-clang": { before: async () => { await reset(); A.raise("foe", false); await new Promise(d => setTimeout(d, 300)); },
      run: () => A.play({ who: "me", kind: "strike", blocked: true, gain: true, back: 1, dmg: 0, qi: qi(1, 2) }) },
    "guard-raise-me": { before: reset, every: 140, run: () => { A.raise("me", false); return new Promise(d => setTimeout(d, 700)); } },
    "guard-clang-me": { before: async () => { await reset(); A.raise("me", false); await new Promise(d => setTimeout(d, 300)); },
      run: () => A.play({ who: "foe", kind: "strike", blocked: true, gain: true, back: 1, dmg: 0, qi: qi(2, 1) }) },
    "guard-crack": { before: async () => { await reset(); A.raise("foe", false); await new Promise(d => setTimeout(d, 300)); },
      run: () => A.play(special("pierce", { guarded: true, dmg: 3 })) },
    burst: { before: reset, run: () => A.play(special("burst", { dmg: 4 })) },
    drain: { before: reset, run: () => A.play(special("drain", { dmg: 3, heal: 2 })) },
    pierce: { before: reset, run: () => A.play(special("pierce", { dmg: 3 })) },
    venom: { before: reset, run: () => A.play(special("venom", { poison: "foe" })) },
    "poison-tick": { before: reset, run: () => A.play({ who: "foe", kind: "poison", dmg: 1, qi: qi(1, 1) }) },
    heal: { before: reset, run: () => A.play(special("heal", { heal: 3 })) },
    mirror: { before: async () => { await reset(); A.raise("foe", true); await new Promise(d => setTimeout(d, 300)); },
      run: () => A.play({ ...special("burst", { dmg: 3, mirrored: true }), who: "me" }) },
    "mirror-raise": { before: reset, run: () => A.play({ ...special("mirror", { wasted: true }), who: "me" }) },
    clash: { before: reset, run: () => A.clash({ who: "me", dmg: 2, qi: qi(1, 1) }, { who: "foe", dmg: 2, qi: qi(1, 1) }) },
    ko: { before: reset, run: () => A.finish({ me: { ...keep.me, qi: 1, poisoned: false }, foe: { ...keep.foe, hp: 0, qi: 1, poisoned: false }, won: true, banner: "YOU WIN" }) },
    confetti: { before: () => fx.querySelectorAll(".fxp").forEach(n => n.remove()), run: () => confetti(26) },
    "reward-pick": { before: () => showPanel(panelNode({ kind: "note", title: "YOU BEAT THIRD", lines: [{ text: "Rested" }], portrait: A.parts.me.view })),
      run: async () => { rewardPicked(); await new Promise(d => setTimeout(d, 700)); }, after: () => {} },
    "egg-wait": { before: () => { hidePanel(); eggScene(); }, every: 300, run: () => new Promise(d => setTimeout(d, 7200)), crop: [165, 20, 160, 132], s: 4 },
    hatch: { run: () => handlers.hatched({ card: window.FX_CARD || A.parts.me.view, panel: { kind: "note", title: "", lines: [] } }), crop: [165, 0, 160, 152], s: 4 },
    "seat-and-crown": { before: () => { hidePanel(); }, run: async () => { drawLobby(Object.assign({ next: null, drop: 0 }, window.FX_LOBBY)); await new Promise(d => setTimeout(d, 2200)); }, crop: [150, 0, 190, 152], s: 3 },
  };
})();
