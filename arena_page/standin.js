// How the page sets the game's words. Two things the page does to what the game sends:
//  1. sentences in sentence case: the game's own capitalised words (FIRE, 3RD PLACE,
//     DRAIN ...) are written as words inside a sentence, and an element is shown in its
//     own colour instead of in capitals. A creature's name (OLD SHELL, RASPBERRY PI) stays
//     as its card shows it, in capitals, wherever it is;
//  2. the note under a move button cut to a few words, so it fits a toy key.
// The second one is wording, and wording belongs in arena_words.py: when the game
// sends the short notes itself, that half of this file goes. (Still to do.)
"use strict";
const STANDIN = (() => {
  const ELEMENTS = { FIRE: "fire", WATER: "water", GRASS: "grass" };
  const NAMES = ["SMALL", "MEDIUM", "LARGE", "HOT-HEADED", "STEADY", "SLY", "BURST", "DRAIN", "PIERCE", "VENOM", "HEAL", "MIRROR"];
  const title = w => w.toLowerCase().replace(/(^|[\s-])([a-z])/g, (m, a, b) => a + b.toUpperCase());
  const pattern = new RegExp("\\b(" + ["[123](?:ST|ND|RD) PLACE", ...Object.keys(ELEMENTS), ...NAMES.map(n => n.replace("-", "\\-"))].join("|") + ")\\b", "g");
  // A sentence as nodes: plain text, with each element name in a coloured span. Creatures' names are left alone:
  // a sentence writes them as their cards do ("OLD SHELL will guard", "RASPBERRY PI charges").
  const mine = () => {};
  function sentence(text) {
    const out = document.createDocumentFragment();
    if (!text) return out;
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
    [/^needs (\d) energy$/, "needs $1"], [/^costs (\d) energy$/, "-$1 energy"], [/^blocks a strike$/, "blocks"],
    [/^a hit no guard stops$/, "unblockable"], [/^send damage back$/, "send it back"],
  ];
  const place = t => t.replace(/\b[123](?:ST|ND|RD) PLACE\b/g, m => m.toLowerCase());
  const note = text => { for (const [from, to] of SHORT) if (from.test(text)) return place(text.replace(from, to)); return place(text); };
  return { sentence, note, mine };
})();
