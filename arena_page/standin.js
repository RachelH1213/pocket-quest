// How the page sets the game's words. Two things the page does to what the game sends:
//  1. sentences in sentence case: the game's own capitalised names (FIRE, 3RD PLACE,
//     OLD SHELL, DRAIN ...) are written as names inside a sentence, and an element
//     is shown in its own colour instead of in capitals;
//  2. the note under a move button cut to a few words, so it fits a toy key.
// The second one is wording, and wording belongs in arena_words.py: when the game
// sends the short notes itself, that half of this file goes. (Still to do.)
"use strict";
const STANDIN = (() => {
  const ELEMENTS = { FIRE: "fire", WATER: "water", GRASS: "grass" };
  const NAMES = ["SMALL", "MEDIUM", "LARGE", "HOT-HEADED", "STEADY", "SLY", "BURST", "DRAIN", "PIERCE", "VENOM", "HEAL", "MIRROR",
    "BLAZE", "OLD SHELL", "CLOVER"];
  const title = w => w.toLowerCase().replace(/(^|[\s-])([a-z])/g, (m, a, b) => a + b.toUpperCase());
  const pattern = new RegExp("\\b(" + ["[123](?:ST|ND|RD) PLACE", ...Object.keys(ELEMENTS), ...NAMES.map(n => n.replace("-", "\\-"))].join("|") + ")\\b", "g");
  // A sentence as nodes: plain text, with each element name in a coloured span.
  // The player's own creature is a name too: in a sentence it is written like the champions', first letters capital.
  const own = new Set();
  const mine = name => { if (/[A-Za-z]/.test(name || "") && !NAMES.includes(String(name).toUpperCase())) own.add(String(name)); };
  const esc = t => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  function sentence(text) {
    const out = document.createDocumentFragment();
    if (!text) return out;
    for (const name of own) text = text.replace(new RegExp("(^|[^A-Za-z])" + esc(name) + "(?![A-Za-z])", "g"), (m, a) => a + title(name));
    if (/[A-Z]/.test(text) && !/[a-z]/.test(text) && !/[㐀-鿿]/.test(text)) text = text[0] + text.slice(1).toLowerCase();   // a whole line in capitals
    let at = 0;
    text.replace(pattern, (word, _, i) => {
      out.append(text.slice(at, i)); at = i + word.length;
      if (ELEMENTS[word]) { const s = document.createElement("span"); s.className = "word " + ELEMENTS[word]; s.textContent = title(word); out.append(s); }
      else if (/PLACE$/.test(word)) out.append(word.toLowerCase());
      else out.append(title(word));
      return word;
    });
    out.append(text.slice(at));
    return out;
  }
  // The proposed short notes.
  const SHORT = [
    [/^trade: you -(\d+), it -(\d+)$/, "you -$1 it -$2"], [/^blocked, \+1 energy(, hits back 1)?$/, "block, +1"],
    [/^blocked, no damage(, hits back 1)?$/, "block, no harm"], [/^its special hits for (\d+)$/, "you take $1"],
    [/^halves its special$/, "halves it"], [/^blocked: 1 energy wasted.*$/, "blocked, -1"], [/^blocked \(sly: no cost\).*$/, "blocked, free"],
    [/^needs (\d) energy$/, "needs $1"], [/^costs (\d) energy$/, "-$1 energy"], [/^blocks a strike$/, "blocks"],
    [/^it will not hit: (\w+)$/, "$1"], [/^no guard: hits for (\d+)$/, "hits for $1"], [/^it guards: safe$/, "safe"],
    [/^both guard: nothing$/, "nothing"], [/^nothing to send back$/, "wasted"], [/^goes through its guard$/, "goes through"],
    [/^its guard halves it$/, "halved"], [/^a guard will not stop it$/, "can't block"], [/^sent back: you -(\d+)$/, "back: you -$1"],
    [/^sends its (strike|special) back$/, "sends it back"], [/^it will send it back$/, "sent back"],
    [/^(.+), and you take (\d+)$/, "you take $2"], [/^(.+), no guard$/, "$1"], [/^(.+), it cannot block$/, "$1"],
    [/^a hit no guard stops$/, "unblockable"], [/^send damage back$/, "send it back"],
    // and the Chinese ones that do not fit nine characters
    [/^对打：你 -(\d+)，它 -(\d+)$/, "你 -$1 它 -$2"], [/^会被挡住，白花 1 点气.*$/, "被挡，-1 气"], [/^会被挡住（你狡猾，不扣气）.*$/, "被挡，不扣气"],
    [/^会挨它的绝招 (\d+) 点$/, "会挨 $1 点"], [/^它的绝招伤害减半$/, "伤害减半"], [/^它不打你，安全攒气$/, "安全"], [/^它不打你，白(防|放)$/, "白$1"],
    [/^它没防，打中 (\d+) 点$/, "打中 $1 点"], [/^它在防，安全攒气$/, "安全"], [/^都在防，没事发生$/, "没事"], [/^.+，同时挨 (\d+) 点$/, "挨 $1 点"],
    [/^(.+)，它(没防|挡不了)$/, "$1"], [/^把它的(攻击|绝招)弹回去$/, "弹回去"], [/^弹回打向你的伤害$/, "弹回伤害"], [/^会被弹回来，你 -(\d+)$/, "弹回：你 -$1"],
    [/^挡住，(气 \+1|不掉血)，反震 1$/, "挡住，$1"],
  ];
  const place = t => t.replace(/\b[123](?:ST|ND|RD) PLACE\b/g, m => m.toLowerCase());
  const note = text => { for (const [from, to] of SHORT) if (from.test(text)) return place(text.replace(from, to)); return place(text); };
  return { sentence, note, mine };
})();
