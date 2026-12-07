// The arena's music. There are no sound files: every tune is written out
// below as notes and played by the browser, the way a handheld game's sound
// chip would, so the stand needs no network and nothing here has a licence
// to keep track of.
//
// It follows what a game usually does with music:
//
//   lobby     the title screen and the podium, while a word is thought of
//   hatch     the egg, for as long as the word is being read: quiet and tense
//   born      a short flourish as the creature comes out            (once)
//   calm      looking at a card, reading a result, the paper printing
//   battle    a fight for third or second place
//   boss      the fight for first place: faster, lower, in another key
//   (hurry)   any fight once the ring starts to close: the same tune, faster
//   victory   a fanfare for a fight won                             (once)
//   defeat    a short fall for a fight lost                         (once)
//   champion  the long fanfare for taking first place               (once)
//   parade    what plays after it: the lobby's tune, brighter and quicker
//
// A tune is a few voices. Each voice is a line of bars split by "|"; a bar is
// split evenly between however many things are written in it. A thing is a
// note (C5, G#4, Bb2), "-" to hold the note before it, or "." for silence.
// The drums use k (kick), s (snare) and h (hat).
//
// The page decides nothing here either: which tune plays is only a matter of
// which command the game has just sent. See the calls in game.js.
const music = (() => {
  const TUNES = {
    lobby: { bpm: 108, loop: true,
      lead: "E5 G5 C6 G5 E5 G5 A5 G5 | E5 A5 C6 A5 E5 A5 B5 A5 | F5 A5 C6 A5 F5 A5 C6 D6 | D6 B5 G5 B5 D6 - . . |" +
            "E6 - D6 C6 G5 - E5 G5 | A5 - C6 A5 E5 - C5 E5 | F5 A5 C6 A5 G5 B5 D6 B5 | C6 - - . G5 C6 . .",
      back: "C4 E4 G4 E4 C4 E4 G4 E4 | A3 C4 E4 C4 A3 C4 E4 C4 | F3 A3 C4 A3 F3 A3 C4 A3 | G3 B3 D4 B3 G3 B3 D4 B3 |" +
            "C4 E4 G4 E4 C4 E4 G4 E4 | A3 C4 E4 C4 A3 C4 E4 C4 | F3 A3 C4 A3 G3 B3 D4 B3 | C4 E4 G4 E4 C4 . . .",
      bass: "C3 G3 C3 G3 | A2 E3 A2 E3 | F2 C3 F2 C3 | G2 D3 G2 D3 | C3 G3 C3 G3 | A2 E3 A2 E3 | F2 C3 G2 D3 | C3 G2 C3 .",
      drum: "k h s h k h s h | k h s h k h s h | k h s h k h s h | k h s h k s s s |" +
            "k h s h k h s h | k h s h k h s h | k h s h k h s h | k h s h k . s ." },
    hatch: { bpm: 126, loop: true,
      lead: ". | . | B5 - - - . . . . | C6 - - - D6 - - -",
      back: "E4 B4 E5 B4 E4 B4 E5 B4 | F4 C5 F5 C5 F4 C5 F5 C5 | E4 B4 E5 B4 E4 B4 E5 B4 | F4 C5 F5 C5 G4 D5 G5 D5",
      bass: "E2 . E2 . E2 . E2 . | F2 . F2 . F2 . F2 . | E2 . E2 . E2 . E2 . | F2 . F2 . G2 . G2 .",
      drum: "h . h . h . h . | h . h . h . h . | h . h . h . h . | h . h . s s s s" },
    calm: { bpm: 92, loop: true,
      lead: "A5 - C6 - F6 - C6 - | G5 - C6 - E6 - C6 - | F5 - A5 - D6 - A5 - | G5 - B5 - D6 - - -",
      back: "F4 A4 C5 A4 F4 A4 C5 A4 | E4 G4 C5 G4 E4 G4 C5 G4 | D4 F4 A4 F4 D4 F4 A4 F4 | D4 G4 B4 G4 D4 G4 B4 G4",
      bass: "F2 C3 | C3 G2 | D3 A2 | G2 D3",
      drum: "k . . h . . h . | k . . h . . h . | k . . h . . h . | k . . h . h h ." },
    battle: { bpm: 150, loop: true,
      lead: "A5 C6 E6 C6 A5 C6 E6 A6 | G6 E6 C6 E6 G6 - E6 - | F6 C6 A5 C6 F6 A6 F6 C6 | G6 D6 B5 D6 G6 - B6 - |" +
            "A6 - E6 - C6 E6 A5 - | C6 D6 E6 - D6 C6 B5 - | A5 C6 F6 - E6 D6 C6 - | B5 - G#5 - E5 G#5 B5 E6",
      back: "A4 C5 E5 C5 A4 C5 E5 C5 | A4 C5 E5 C5 A4 C5 E5 C5 | F4 A4 C5 A4 F4 A4 C5 A4 | G4 B4 D5 B4 G4 B4 D5 B4 |" +
            "A4 C5 E5 C5 A4 C5 E5 C5 | A4 C5 E5 C5 A4 C5 E5 C5 | F4 A4 C5 A4 F4 A4 C5 A4 | E4 G#4 B4 G#4 E4 G#4 B4 G#4",
      bass: "A2 A2 A3 A2 A2 A3 A2 A3 | A2 A2 A3 A2 A2 A3 A2 A3 | F2 F2 F3 F2 F2 F3 F2 F3 | G2 G2 G3 G2 G2 G3 G2 G3 |" +
            "A2 A2 A3 A2 A2 A3 A2 A3 | A2 A2 A3 A2 A2 A3 A2 A3 | F2 F2 F3 F2 F2 F3 F2 F3 | E2 E2 E3 E2 E2 E3 E3 E3",
      drum: "k h s h k k s h | k h s h k k s h | k h s h k k s h | k h s h k s s s |" +
            "k h s h k k s h | k h s h k k s h | k h s h k k s h | k s k s s s s s" },
    boss: { bpm: 164, loop: true,
      lead: "D6 - - A5 D6 - F6 - | F6 - - D6 Bb5 - D6 - | E6 - - C6 G5 - C6 E6 | D6 - A5 - D6 F6 A6 - |" +
            "A6 - - F6 D6 - F6 A6 | Bb6 - - F6 D6 - F6 - | G6 - E6 - C6 - E6 G6 | A6 - E6 - C#6 E6 A6 -",
      back: "D5 F5 A5 F5 D5 F5 A5 F5 D5 F5 A5 F5 D5 F5 A5 F5 | Bb4 D5 F5 D5 Bb4 D5 F5 D5 Bb4 D5 F5 D5 Bb4 D5 F5 D5 |" +
            "C5 E5 G5 E5 C5 E5 G5 E5 C5 E5 G5 E5 C5 E5 G5 E5 | D5 F5 A5 F5 D5 F5 A5 F5 D5 F5 A5 F5 D5 F5 A5 F5 |" +
            "D5 F5 A5 F5 D5 F5 A5 F5 D5 F5 A5 F5 D5 F5 A5 F5 | Bb4 D5 F5 D5 Bb4 D5 F5 D5 Bb4 D5 F5 D5 Bb4 D5 F5 D5 |" +
            "C5 E5 G5 E5 C5 E5 G5 E5 C5 E5 G5 E5 C5 E5 G5 E5 | A4 C#5 E5 C#5 A4 C#5 E5 C#5 A4 C#5 E5 C#5 A4 C#5 E5 C#5",
      bass: "D2 D2 D3 D2 D2 D3 D2 D3 | Bb2 Bb2 Bb3 Bb2 Bb2 Bb3 Bb2 Bb3 | C3 C3 C4 C3 C3 C4 C3 C4 | D2 D2 D3 D2 D2 D3 D2 D3 |" +
            "D2 D2 D3 D2 D2 D3 D2 D3 | Bb2 Bb2 Bb3 Bb2 Bb2 Bb3 Bb2 Bb3 | C3 C3 C4 C3 C3 C4 C3 C4 | A2 A2 A3 A2 A2 A3 A3 A3",
      drum: "k . h . s . h k k . h k s . h h | k . h . s . h k k . h k s . h h | k . h . s . h k k . h k s . h h | k . h . s . h k k . s . s s s s |" +
            "k . h . s . h k k . h k s . h h | k . h . s . h k k . h k s . h h | k . h . s . h k k . h k s . h h | k . s . k . s . s s s s s s s s" },
    born: { bpm: 160, then: "calm",
      lead: "C5 E5 G5 C6 E6 - G6 - | - - . .",
      back: "E4 G4 C5 E5 G5 - C6 - | - - . .",
      bass: "C3 - - - C3 - C4 - | - - . .",
      drum: "s s s s k . k . | . . . ." },
    victory: { bpm: 150, then: "calm",
      lead: "G5 C6 E6 G6 - E6 G6 - | - - - - . . . .",
      back: "E5 G5 C6 E6 - C6 E6 - | - - - - . . . .",
      bass: "C3 C3 C3 C3 - G3 C4 - | - - - - . . . .",
      drum: "s s s k . s k . | k . . . . . . ." },
    defeat: { bpm: 96, then: "calm",
      lead: "E5 - D5 - C5 - B4 - | A4 - - - - - . .",
      back: "C5 - B4 - A4 - G#4 - | E4 - - - - - . .",
      bass: "A2 - - - E2 - - - | A2 - - - - - . .",
      drum: ". | ." },
    champion: { bpm: 138, then: "parade",
      lead: "G4 - C5 - E5 - G5 - | A5 - F5 - C5 - F5 - | G5 - D5 - G5 - A5 B5 | C6 - - - - - . .",
      back: "E4 - G4 - C5 - E5 - | F5 - C5 - A4 - C5 - | D5 - B4 - D5 - F5 G5 | E5 - - - - - . .",
      bass: "C3 - C3 - C3 - C3 - | F2 - F2 - F3 - F3 - | G2 - G2 - G3 - G3 G3 | C3 - - - - - . .",
      drum: "k . s . k k s . | k . s . k k s . | k . s . s s s s | k . . . . . . ." },
  };
  TUNES.parade = Object.assign({}, TUNES.lobby, { bpm: 126, up: 2 });   // the same tune a tone higher and quicker

  const SEMITONE = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  // How loud each voice is, and the sound it is made of.
  const VOICE = { lead: ["pulse", .05], back: ["square", .018], bass: ["triangle", .095] };
  const HURRY = 1.18, AHEAD = .16;

  function pitch(name, up) {
    const m = /^([A-G])([#b]?)(\d)$/.exec(name);
    if (!m) throw new Error("not a note: " + name);
    const n = SEMITONE[m[1]] + (m[2] === "#" ? 1 : m[2] === "b" ? -1 : 0) + 12 * (+m[3] + 1) + (up || 0);
    return 440 * Math.pow(2, (n - 69) / 12);
  }
  // A tune as a list of things to play, each at a beat: notes carry how long
  // they last, drum hits do not.
  function read(tune) {
    const events = [];
    let bars = 0;
    for (const voice of ["lead", "back", "bass", "drum"]) {
      const lines = (tune[voice] || "").split("|").map(bar => bar.trim().split(/\s+/).filter(Boolean));
      bars = Math.max(bars, lines.length);
      let held = null;
      lines.forEach((things, bar) => {
        const each = 4 / things.length;
        things.forEach((thing, i) => {
          const at = bar * 4 + i * each;
          if (thing === "-") { if (held) held.beats += each; return; }
          held = null;
          if (thing === ".") return;
          if (voice === "drum") { for (const hit of thing) events.push({ at, hit }); return; }
          held = { at, voice, hz: pitch(thing, tune.up), beats: each };
          events.push(held);
        });
      });
    }
    events.sort((a, b) => a.at - b.at);
    return { events, beats: bars * 4, bpm: tune.bpm, loop: !!tune.loop, then: tune.then };
  }

  let ctx = null, master = null, bus = null, noise = null, pulse = null;
  let on = true, fast = false, name = null, playing = null, next = 0, beat = 0, clock = 0, timer = null;

  function ready() {
    if (ctx) return true;
    const Audio = window.AudioContext || window.webkitAudioContext;
    if (!Audio) return false;
    ctx = new Audio();
    master = ctx.createGain(); master.gain.value = on ? 1 : 0;
    const squash = ctx.createDynamicsCompressor();
    master.connect(squash); squash.connect(ctx.destination);
    // One second of hiss, which the drums are cut out of.
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const data = noise.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    // A narrow pulse: the thin, bright lead of an old handheld.
    const real = new Float32Array(24), imag = new Float32Array(24);
    for (let n = 1; n < 24; n++) real[n] = 2 / (n * Math.PI) * Math.sin(n * Math.PI * .25);
    pulse = ctx.createPeriodicWave(real, imag);
    return true;
  }
  function note(e, when, seconds) {
    const [wave, loud] = VOICE[e.voice], o = ctx.createOscillator(), g = ctx.createGain();
    if (wave === "pulse") o.setPeriodicWave(pulse); else o.type = wave;
    o.frequency.value = e.hz;
    const end = when + Math.max(.05, seconds * (e.voice === "bass" ? .9 : .82));
    g.gain.setValueAtTime(0, when);
    g.gain.linearRampToValueAtTime(loud, when + .008);
    g.gain.setValueAtTime(loud, Math.max(when + .01, end - .03));
    g.gain.linearRampToValueAtTime(0, end);
    o.connect(g); g.connect(bus);
    o.start(when); o.stop(end + .02);
  }
  function drum(hit, when) {
    const g = ctx.createGain(); g.connect(bus);
    if (hit === "k") {
      const o = ctx.createOscillator();
      o.frequency.setValueAtTime(160, when); o.frequency.exponentialRampToValueAtTime(45, when + .09);
      g.gain.setValueAtTime(.16, when); g.gain.exponentialRampToValueAtTime(.001, when + .11);
      o.connect(g); o.start(when); o.stop(when + .13);
      return;
    }
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), long = hit === "s" ? .1 : .03;
    s.buffer = noise; f.type = "highpass"; f.frequency.value = hit === "s" ? 1800 : 7000;
    g.gain.setValueAtTime(hit === "s" ? .07 : .028, when); g.gain.exponentialRampToValueAtTime(.001, when + long);
    s.connect(f); f.connect(g); s.start(when, Math.random() * .5, long + .02);
  }
  // Called many times a second: hands the sound card whatever falls in the
  // next moment, and no further, so a change of tune or speed is heard at once.
  function pump() {
    if (!playing || ctx.state !== "running") return;
    const horizon = ctx.currentTime + AHEAD;
    for (;;) {
      const spb = 60 / (playing.bpm * (fast && playing.loop ? HURRY : 1));
      const e = playing.events[next], at = e ? e.at : playing.beats, when = clock + (at - beat) * spb;
      if (when > horizon) return;
      clock = when; beat = at;
      if (e) {
        if (when >= ctx.currentTime - .05) { if (e.hit) drum(e.hit, when); else note(e, when, e.beats * spb); }
        next++;
        continue;
      }
      if (playing.loop) { next = 0; beat = 0; continue; }
      const after = playing.then;
      playing = null; name = null;
      if (after) begin(after, when);
      return;
    }
  }
  // Let the tune that was playing fall away quickly, not cut dead.
  function fade() {
    if (!bus) return;
    const old = bus;
    old.gain.setValueAtTime(old.gain.value, ctx.currentTime);
    old.gain.linearRampToValueAtTime(0, ctx.currentTime + .18);
    setTimeout(() => old.disconnect(), 400);
    bus = null; playing = null; name = null;
  }
  function begin(which, when) {
    fade();
    bus = ctx.createGain(); bus.connect(master);
    name = which; playing = read(TUNES[which]); next = 0; beat = 0;
    clock = Math.max(when || 0, ctx.currentTime + .06);
    timer = timer || setInterval(pump, 30);
    pump();
  }

  return {
    names: Object.keys(TUNES),
    get playing() { return name; },
    // Change to a tune. Asking for the one already playing changes nothing.
    play(which) {
      if (!TUNES[which] || !ready()) return;
      if (which === name) return;
      begin(which, 0);
    },
    stop() { if (ctx) fade(); },
    hurry(yes) { fast = !!yes; },
    set(yes) { on = !!yes; if (master) master.gain.setTargetAtTime(on ? 1 : 0, ctx.currentTime, .03); },
    // A browser keeps a page silent until somebody has touched it.
    wake() { if (ready() && ctx.state === "suspended") ctx.resume(); },
    // For the tests of the page: every tune reads, and every bar is whole.
    check() { return Object.keys(TUNES).map(k => { const t = read(TUNES[k]); return [k, t.beats, t.events.length]; }); },
  };
})();
for (const kind of ["pointerdown", "keydown"]) window.addEventListener(kind, () => music.wake(), { capture: true });
