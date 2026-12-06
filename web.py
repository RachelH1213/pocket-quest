"""The screen, as a web page.

The terminal was always a stand-in. The thing this is for is a laptop beside
the printer with one page open and nothing else on it, so the screen half of
the game lives in a browser and the game serves it.

Nothing here knows how to draw a map. `screen.py` still builds every line, the
same lines the terminal gets, and this file puts them on a page and takes the
keystrokes back. One implementation of the map, two ways of looking at it.

    POCKETQUEST_SCREEN=web python3 pocketquest.py

Standard library only, like the narrator's HTTP client: no server to install,
nothing to keep running between sessions, and the whole thing dies with the
game.
"""

import http.server
import json
import os
import queue
import socket
import sys
import threading
import urllib.error
import urllib.request

import hardware
import screen

HOST, PORT = "127.0.0.1", 8013
# The screen is served to this machine and nothing else, because a game on a
# laptop has no business on the network. On the Pi the screen is a *different*
# device — a tablet, a touchscreen, the author's laptop across the room — so
# the address the server listens on is the one thing that has to be settable
# from outside. `POCKETQUEST_SCREEN_HOST=0.0.0.0` opens it to the network the
# Pi is on, and nothing else about the program changes.
BIND = os.environ.get("POCKETQUEST_SCREEN_HOST", HOST)
MARK = "pocket-quest"  # how one run recognises another on the same port

PAGE = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pocket Quest</title>
<style>
  :root {
    --bg: #0d0c0b; --panel: #15130f; --rule: #2e2a24;
    --ink: #efe9dc; --dim: #857d6e; --hot: #e2673d;
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; }
  body {
    margin: 0; background: var(--bg); color: var(--ink);
    font: 15px/1.4 "SF Mono", "DejaVu Sans Mono", Menlo, monospace;
    letter-spacing: .06em; display: flex; flex-direction: column;
  }

  header {
    display: flex; align-items: baseline; justify-content: space-between;
    padding: 18px 28px; border-bottom: 1px solid var(--rule);
  }
  header b { font-weight: 600; letter-spacing: .3em; font-size: 13px; }
  .clock { font-size: 34px; letter-spacing: .08em; font-variant-numeric: tabular-nums; }

  #map { flex: 1; position: relative; min-height: 240px; }
  #wires, #marks { position: absolute; inset: 0; width: 100%; height: 100%; }
  /* The links go under the boxes so they stop at the edges. What is walking
     goes over them, or it disappears the moment it arrives. */
  #marks { pointer-events: none; }
  #grid {
    position: relative; height: 100%; padding: 36px 28px;
    display: grid; justify-content: center; align-content: center;
    gap: 30px 60px; justify-items: center;
  }
  .node {
    position: relative; padding: 11px 16px; border: 1px solid var(--rule);
    background: var(--bg); white-space: nowrap; font-size: 13px;
  }
  .node.seen { color: var(--ink); }
  .node.near { color: var(--dim); border-style: dashed; letter-spacing: .3em; }
  .node.here {
    color: var(--hot); border-color: var(--hot);
    box-shadow: 0 0 0 4px rgba(226,103,61,.09);
  }

  /* The marker that stands where the player stands, and walks when they do. */
  .token { fill: var(--hot); filter: drop-shadow(0 0 7px rgba(226,103,61,.85)); }
  .trail {
    stroke: var(--hot); stroke-width: 1.5; stroke-dasharray: 3 5;
    opacity: .75; animation: walk var(--walk) linear forwards;
  }
  @keyframes walk { from { stroke-dashoffset: var(--far); } to { stroke-dashoffset: 0; } }

  /* The title screen. It stands in the map's space because at that point in
     the run there is no map: nothing has been seen yet. */
  .titled {
    position: absolute; inset: 0; display: none; padding: 28px;
    flex-direction: column; align-items: center; justify-content: center;
    gap: 13px; text-align: center;
  }
  .titled.on { display: flex; }
  .titled h1 {
    margin: 0; font-size: 15px; font-weight: 600; letter-spacing: .42em;
  }
  .titled .rule { width: 190px; border-top: 1px solid var(--hot); }
  .titled p {
    margin: 0; color: var(--dim); font-size: 13px; letter-spacing: .1em;
  }

  .stats {
    display: flex; gap: 34px; flex-wrap: wrap;
    padding: 14px 28px; border-top: 1px solid var(--rule); color: var(--dim);
    font-size: 12px;
  }
  .stats span { color: var(--ink); letter-spacing: .12em; }
  .stats .who { margin-right: auto; }

  footer { padding: 20px 28px 28px; border-top: 1px solid var(--rule); }
  .keys { display: flex; flex-wrap: wrap; gap: 12px; }
  button {
    flex: 1 1 220px; text-align: left; background: var(--panel);
    color: var(--ink); border: 1px solid var(--rule); font: inherit;
    letter-spacing: .06em; padding: 15px 17px; cursor: pointer;
  }
  button:hover { border-color: var(--hot); color: var(--hot); }
  button i { color: var(--dim); font-style: normal; margin-right: 12px; }
  button:hover i { color: var(--hot); }

  .field { border: 1px solid var(--hot); background: var(--panel); padding: 15px 17px; }
  .field .label { color: var(--hot); font-size: 12px; letter-spacing: .22em; }
  .field .hint { color: var(--dim); font-size: 12px; margin-top: 3px; }
  .field .out {
    margin-top: 12px; background: none; border: 1px solid var(--rule);
    color: var(--dim); font: inherit; font-size: 12px; letter-spacing: .14em;
    padding: 7px 12px; cursor: pointer; flex: none;
  }
  .field .out:hover { border-color: var(--hot); color: var(--hot); }
  input {
    width: 100%; margin-top: 10px; background: none; border: 0; outline: 0;
    color: var(--ink); font: inherit; font-size: 19px; letter-spacing: .14em;
    caret-color: var(--hot);
  }
  .said { color: var(--hot); font-size: 12px; margin-bottom: 12px; letter-spacing: .12em; }
  .printed {
    display: flex; align-items: center; gap: 14px; margin-bottom: 16px;
    color: var(--hot); font-size: 12px; letter-spacing: .18em;
  }
  .printed em { color: var(--ink); font-style: normal; letter-spacing: .1em; }

  /* The slot, and a sheet coming out of it. The sheet's travel is the length
     of the print, so the animation ends when the paper does. */
  .slot {
    position: relative; width: 54px; height: 40px; flex: none;
    overflow: hidden;
  }
  .slot::before {
    content: ""; position: absolute; left: 0; right: 0; top: 7px; height: 3px;
    background: var(--hot);
  }
  .sheet {
    position: absolute; left: 8px; right: 8px; top: 10px; height: 30px;
    background: repeating-linear-gradient(
      to bottom, var(--rule) 0 1px, transparent 1px 5px);
    border: 1px solid var(--dim); border-top: 0;
    transform: translateY(-30px); animation: feed linear forwards;
  }
  @keyframes feed { to { transform: translateY(0); } }
  /* Lit like the printing line, because it is the same kind of statement:
     the station is busy and the player is not being asked for anything. */
  .working {
    color: var(--hot); font-size: 12px; letter-spacing: .18em;
    margin-bottom: 16px;
  }
  .dots::after { content: ""; animation: dots steps(4, end) 1.2s infinite; }
  @keyframes dots { to { content: "...."; } }
  .gone { color: var(--dim); text-align: center; }
</style>

<header>
  <b>POCKET QUEST</b>
  <div class="clock" id="clock">--:--</div>
</header>

<div id="map"><svg id="wires"></svg><div id="grid"></div><svg id="marks"></svg>
  <div class="titled" id="titled"></div></div>

<div class="stats" id="stats"></div>

<footer><div id="below"></div></footer>

<script>
let shown = -1;
let standingAt = null;          // where the marker is, which lags the state
const SVG = "http://www.w3.org/2000/svg";
const WALK = 0.75;              // seconds to cross one link

function drawMap(map) {
  const grid = document.getElementById("grid");
  const wires = document.getElementById("wires");
  grid.innerHTML = "";

  const here = map.nodes.find(n => n.state === "here");
  // Walking only reads as walking if it starts somewhere. The first draw of a
  // run, and anything the player cannot have walked from, simply appears.
  const walking = here && standingAt && standingAt !== here.id
                  && map.nodes.some(n => n.id === standingAt);

  const at = {};
  for (const node of map.nodes) {
    const box = document.createElement("div");
    // The destination does not light up until the marker gets there.
    box.className = "node " + (walking && node.state === "here" ? "seen" : node.state);
    box.textContent = node.name || "? ? ?";
    box.style.gridColumn = node.col + 1;
    box.style.gridRow = node.row + 1;
    grid.append(box);
    at[node.id] = box;
  }

  requestAnimationFrame(() => {
    const base = wires.getBoundingClientRect();
    wires.setAttribute("viewBox", `0 0 ${base.width} ${base.height}`);
    const middle = id => {
      const box = at[id].getBoundingClientRect();
      return [box.left + box.width / 2 - base.left,
              box.top + box.height / 2 - base.top];
    };

    wires.innerHTML = map.links.map(([a, b]) => {
      if (!at[a] || !at[b]) return "";
      const [x1, y1] = middle(a), [x2, y2] = middle(b);
      return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"
               stroke="#6b6054" stroke-width="1.5"/>`;
    }).join("");

    const marks = document.getElementById("marks");
    marks.setAttribute("viewBox", `0 0 ${base.width} ${base.height}`);
    marks.innerHTML = "";
    if (!here) return;

    // Standing still needs no marker: the lit box is the marker. Only the
    // walk gets drawn, and it is gone the moment the player arrives.
    if (walking) {
      const [x1, y1] = middle(standingAt), [x2, y2] = middle(here.id);
      const trail = document.createElementNS(SVG, "line");
      trail.setAttribute("class", "trail");
      trail.setAttribute("x1", x1); trail.setAttribute("y1", y1);
      trail.setAttribute("x2", x2); trail.setAttribute("y2", y2);
      trail.style.setProperty("--far", Math.hypot(x2 - x1, y2 - y1));
      trail.style.setProperty("--walk", WALK + "s");
      marks.append(trail);

      const token = document.createElementNS(SVG, "circle");
      token.setAttribute("class", "token");
      token.setAttribute("r", 5);
      token.style.transform = `translate(${x1}px, ${y1}px)`;
      marks.append(token);

      const arrive = at[here.id];
      requestAnimationFrame(() => {
        token.style.transition = `transform ${WALK}s cubic-bezier(.45,0,.2,1)`;
        token.style.transform = `translate(${x2}px, ${y2}px)`;
      });
      setTimeout(() => {
        arrive.className = "node here";
        marks.innerHTML = "";
      }, WALK * 1000 + 40);
    }
    standingAt = here.id;
  });
}

// The words the panel draws, cached from the last state that carried them:
// `said` and `printing` updates do not, and the labels must not blink back
// to English between a question and its answer. English until the first
// state arrives, which is the language the game comes up in.
let WORDS = {
  player: "PLAYER", coins: "COINS", papers: "PAPERS",
  youAreIn: "YOU ARE IN", youWantTo: "YOU WANT TO",
  printing: "PRINTING", paper: "PAPER", leaveIt: "LEAVE IT",
  notRunning: "the game is not running.",
  pocketQuest: "POCKET QUEST",
};

// The title block. Plain lines come over the wire and the stylesheet centres
// them, which is why the terminal's own centring is not sent to the page.
function drawTitled(lines) {
  const box = document.getElementById("titled");
  box.innerHTML = "";
  if (!lines || !lines.length) { box.className = "titled"; return; }
  box.className = "titled on";
  const name = document.createElement("h1");
  name.textContent = WORDS.pocketQuest;
  const rule = document.createElement("div");
  rule.className = "rule";
  box.append(name, rule);
  for (const line of lines) {
    const p = document.createElement("p");
    // A blank line is a paragraph break and has to keep its height.
    p.textContent = line || "\u00a0";
    box.append(p);
  }
}

function drawStats(p, here, goal) {
  let html =
      `<div class="who">${WORDS.player} <span>${p.number}</span> <span>${p.name}</span></div>`
    + `<div>${WORDS.coins} <span>${p.coins}</span></div>`
    + `<div>${WORDS.papers} <span>${p.papers}</span></div>`
    + `<div>${WORDS.youAreIn} <span>${here}</span></div>`;
  // No goal line at an ending. The run is over and there is nothing left to
  // want; it used to show the last goal it had, beside the receipt saying
  // that goal had been met.
  if (goal) {
    html += `<div>${WORDS.youWantTo} <span>${goal}</span></div>`;
  }
  document.getElementById("stats").innerHTML = html;
}

async function tick() {
  let s;
  try { s = await (await fetch("/state")).json(); }
  catch (e) {
    document.getElementById("below").innerHTML =
      `<p class="gone">${WORDS.notRunning}</p>`;
    return;
  }
  // The words first, before anything draws with them: they are state like
  // the clock, and a panel drawn with last state's language is wrong for a
  // whole turn.
  if (s.words) { WORDS = s.words; }
  document.querySelector("header b").textContent = WORDS.pocketQuest;
  // Before the first scene there is no player yet — the game is still asking
  // for a name — so each part draws only once it has something to draw. An
  // earlier version waited for all of it and left the page blank at the one
  // moment it had a question on it.
  if (s.player) {
    document.getElementById("clock").textContent = s.clock;
    drawStats(s.player, s.here, s.goal);
  } else {
    // Drawing only when there is something to draw was half of it. A page
    // that has had a run in it is never empty again, so the traveller who
    // finished sat under the next traveller's title screen: their clock,
    // their pockets, YOU ARE IN THE MAIN EXIT. A run that has ended and a
    // run that has not started own none of this, and they look the same
    // from here.
    document.getElementById("clock").textContent = "--:--";
    document.getElementById("stats").innerHTML = "";
  }
  // Kept where the key handler can read it: a keypress has to know which
  // letters are on the menu right now, and the menu is not always A, B, C.
  document.body.dataset.state = JSON.stringify(
    { mode: s.mode, labels: s.labels || [], letters: s.letters || [] });
  if (s.stamp === shown) return;
  shown = s.stamp;
  if (s.map) {
    drawMap(s.map);
  } else {
    document.getElementById("grid").innerHTML = "";
    document.getElementById("wires").innerHTML = "";
    document.getElementById("marks").innerHTML = "";
    // Or the first room of the next run is walked to from a room in the last
    // one, across a map that is no longer there.
    standingAt = null;
  }

  const below = document.getElementById("below");
  below.innerHTML = "";
  drawTitled(s.titled);
  if (s.printed) {
    const p = document.createElement("p");
    p.className = "printed";
    const feeding = s.mode === "printing";
    p.innerHTML = feeding
      ? '<span class="slot"><span class="sheet"></span></span>'
        + `<span>${WORDS.printing}<span class="dots"></span></span> <em></em>`
      : '<span class="slot"><span class="sheet" style="transform:none;'
        + `animation:none"></span></span>${WORDS.paper} <em></em>`;
    p.querySelector("em").textContent = s.printed;
    if (feeding) {
      p.querySelector(".sheet").style.animationDuration = s.seconds + "s";
    }
    below.append(p);
  }
  if (s.working) {
    const p = document.createElement("p");
    p.className = "working";
    p.innerHTML = '<span></span><span class="dots"></span>';
    p.querySelector("span").textContent = s.working;
    below.append(p);
  }
  if (s.said) {
    const p = document.createElement("p");
    p.className = "said"; p.textContent = s.said; below.append(p);
  }
  if (s.mode === "ask") {
    const box = document.createElement("div");
    box.className = "field";
    box.innerHTML = '<div class="label"></div><div class="hint"></div>'
                  + '<input autocomplete="off" spellcheck="false">'
                  + `<button class="out">${WORDS.leaveIt}</button>`;
    box.querySelector(".label").textContent = s.field.label;
    box.querySelector(".hint").textContent = s.field.hint || "";
    const input = box.querySelector("input");
    const done = value => { send({ text: value }); input.disabled = true; };
    input.addEventListener("keydown", e => {
      // Enter on an empty field walks away from the question, the same as
      // the button. Nothing here may be a room with one door.
      if (e.key === "Enter") done(input.value);
    });
    box.querySelector(".out").onclick = () => done("");
    below.append(box);
    input.focus();
  } else if (s.mode === "choose") {
    const keys = document.createElement("div");
    keys.className = "keys";
    s.labels.forEach((label, i) => {
      const b = document.createElement("button");
      b.innerHTML = "<i>" + letterAt(s, i) + "</i>";
      b.append(document.createTextNode(label));
      b.onclick = () => send({ pick: i });
      keys.append(b);
    });
    below.append(keys);
  }
}

const LETTERS = "__LETTERS__";
function send(body) {
  fetch("/key", { method: "POST", body: JSON.stringify(body) });
}
// A choice owns its letter for the whole run, so the letters showing are not
// always A, B, C in a row and the page must be told which ones they are.
function letterAt(s, i) {
  return (s.letters && s.letters[i]) || LETTERS[i];
}
addEventListener("keydown", e => {
  if (document.activeElement.tagName === "INPUT") return;
  const last = JSON.parse(document.body.dataset.state || "{}");
  if (last.mode !== "choose") return;
  // Not a letter and on no menu, so it cannot be the answer to anything:
  // start the run again, in this same page, without reloading it.
  if (e.key === "!") { send({ restart: true }); return; }
  const key = e.key.toUpperCase();
  if (key.length !== 1 || key < "A" || key > "Z") return;
  const letters = (last.labels || []).map((_, i) => letterAt(last, i));
  const i = letters.indexOf(key);
  if (i >= 0) { send({ pick: i }); return; }
  // Swallowing a key that is not on the menu looks exactly like a freeze. The
  // line this writes into is only in the page once the game has said
  // something, so if there is not one yet, there is one now: before the first
  // scene — on the card the printer hands over — there never was, which is
  // the first menu anybody ever presses a wrong key at.
  let said = document.querySelector(".said");
  if (!said) {
    said = document.createElement("p");
    said.className = "said";
    const keys = document.querySelector(".keys");
    if (keys) keys.before(said); else document.getElementById("below").append(said);
  }
  said.textContent = letters.length
    ? "no " + key + " here. " + letters.join(" or ") + "."
    : "not that one.";
});
addEventListener("resize", () => { shown = -1; });
tick(); setInterval(tick, 200);
</script>
"""


def _answers(port):
    """Whether what is on this port is another run of this game."""
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/state", timeout=1) as r:
            return json.load(r).get("game") == MARK
    except (urllib.error.URLError, OSError, ValueError):
        return False


def _taken(port):
    with socket.socket() as probe:
        return probe.connect_ex((HOST, port)) == 0


def _free_port():
    """The usual port, unless something is already sitting on it.

    Restarting between every change is most of what anyone does to this during
    a chapter, and leaving a run behind is the normal way to do it. So: if the
    thing on the port is another run of this game, offer to take it over, since
    a game has nothing worth saving. If it is somebody else's server, step
    aside and use the next port up rather than arguing about it.
    """
    if not _taken(PORT):
        return PORT

    if _answers(PORT):
        print(f"  a game is already running on {PORT}.")
        if sys.stdin is None or not sys.stdin.isatty():
            # Started by systemd on the Pi there is nobody at a keyboard, and
            # the question would raise EOFError before the screen ever came up.
            # Take it over without asking. The port is not ours to move: the
            # address is on the wall beside the printer, and a game in progress
            # has nothing worth saving.
            print("  nobody is at a keyboard; taking it over.")
            answer = "y"
        else:
            answer = input("  take it over? [Y/n] > ").strip().lower()
        if answer in ("", "y", "yes"):
            try:
                urllib.request.urlopen(
                    urllib.request.Request(
                        f"http://{HOST}:{PORT}/stop", data=b"{}"
                    ),
                    timeout=2,
                )
            except (urllib.error.URLError, OSError):
                pass
            for _ in range(30):
                if not _taken(PORT):
                    return PORT
                threading.Event().wait(0.1)
            raise SystemExit("  it will not let go of the port. Stop it yourself.")
        raise SystemExit("  leaving it alone.")

    for port in range(PORT + 1, PORT + 20):
        if not _taken(port):
            print(f"  something else is on {PORT}; using {port} instead.")
            return port
    raise SystemExit(f"  no free port anywhere near {PORT}.")


def _lan_address():
    """This machine's address on the network it is on, or None.

    Nothing is sent and nothing is contacted: connecting a UDP socket only
    chooses a route, and the local address that route picks is the one another
    device on that network would have to type.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 1))  # reserved for documentation
            return probe.getsockname()[0]
        except OSError:
            return None


class Browser:
    """The screen and the keyboard, both of them in a page."""

    def __init__(self):
        self._state = {
            "player": None, "mode": None, "said": "", "printed": "",
            "titled": [], "working": "", "stamp": 0
        }
        self._typed = queue.Queue()
        self._lock = threading.Lock()
        # The page carries the same alphabet as the paper and the terminal,
        # written in at serve time rather than typed out again in JavaScript.
        page = PAGE.replace("__LETTERS__", screen.LETTERS)
        state, typed, lock = self._state, self._typed, self._lock

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass  # the game is using this terminal

            def _send(self, body, kind):
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self.path.startswith("/state"):
                    with lock:
                        body = json.dumps(dict(state, game=MARK)).encode()
                    self._send(body, "application/json")
                else:
                    self._send(page.encode(), "text/html; charset=utf-8")

            def do_POST(self):
                if self.path.startswith("/stop"):
                    # A newer run is taking the port. There is nothing here
                    # worth saving, so answer and then go.
                    self._send(b"{}", "application/json")
                    threading.Thread(target=os._exit, args=(0,)).start()
                    return
                length = int(self.headers.get("Content-Length", 0))
                sent = json.loads(self.rfile.read(length) or "{}")
                typed.put(sent)
                self._send(b"{}", "application/json")

        self.port = _free_port()
        self._server = http.server.ThreadingHTTPServer((BIND, self.port), Handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        print(f"  the screen is at http://{HOST}:{self.port}")
        # The address another device has to type, kept rather than only
        # printed. Under systemd there is no terminal to print it to, and
        # python buffers stdout when it is not a tty, so these lines do not
        # even reach the journal -- which leaves the address knowable only by
        # sshing in, which needs the address. The game puts it on paper
        # instead; see play(). None when there is nowhere else to look from.
        # In access-point mode there is no default route, so the route trick
        # below finds nothing and would report no network while the Pi is
        # itself the network. Whatever put it in that state knows the answer
        # and says so here.
        self.address = os.environ.get("POCKETQUEST_SCREEN_ADDRESS") or None
        if self.address:
            print(f"  and from another device at {self.address}")
        elif BIND != HOST:
            where = _lan_address()
            if where:
                self.address = f"http://{where}:{self.port}"
                print(f"  and from another device at {self.address}")
            else:
                print(
                    "  it is open to the network, but this machine has no "
                    "address on one."
                )

    # -------------------------------------------------- what the game calls

    def _put(self, **changes):
        with self._lock:
            self._state.update(changes)
            self._state["stamp"] += 1

    def titled(self, lines):
        import language

        # The words travel with it: the title screen is where the language is
        # picked, so it is the one frame drawn before any `show` has sent them.
        #
        # And the last run's last line goes, the way it goes when a room is
        # drawn. The title screen exists because the page used to sit between
        # players on the traveller before them; a run abandoned at a question
        # left `A CARD, FROM THE PRINTER` sitting under the new player's
        # title, which is the same fault in a smaller place. Nothing is lost
        # at the first title screen of the day: the card that says where to
        # look is printed by `play` without going through the screen.
        self._put(
            titled=list(lines),
            words=language.for_the_page(),
            printed="",
            said="",
            working="",
            # The run before this one, in full. `show` is what fills these in
            # and the title screen comes before the first `show` of a run, so
            # between an ending and the next room they would otherwise still
            # hold the last traveller -- their map under the title, their
            # number and their pockets along the bottom.
            player=None,
            map=None,
            here="",
            goal="",
            clock="",
        )

    def show(self, player, places, current, labels=(), letters=None, over=False):
        # State, not a picture. The terminal gets dashes and pipes out of
        # screen.py because dashes are what a terminal has; the page gets the
        # facts and draws them with boxes and lines. The fog rules are decided
        # once, in screen.map_data, so the two are drawings of one map.
        import records

        import language

        self._put(
            clock=records.clock(player.minute),
            here=places[current]["name"],
            # `over` is the end of a run, where there is no goal: a goal is
            # state and a finished run has none. The page leaves the line out
            # when this is empty rather than drawing an empty one.
            goal="" if over else player.goal,
            words=language.for_the_page(),
            player={
                "number": player.number,
                "name": player.name,
                "coins": f"{player.coins:02d}",
                "papers": f"{len(player.inventory):02d}",
            },
            map=screen.map_data(places, player.seen, current),
            labels=list(labels),
            letters=list(letters or screen.LETTERS[: len(labels)]),
            said="",
            printed="",
            working="",
            # The title screen is over as soon as there is a room to draw.
            titled=[],
        )

    def said(self, message):
        self._put(said=message)

    def printing(self, what, seconds):
        """Hold everything back until the paper is out.

        Nothing can be asked of the player while a receipt is still coming:
        the choices are printed on it. ESC/POS will not say when a job has
        finished, so this is the length of the print worked out from the number
        of lines — see hardware.seconds_for, and calibrate it against the unit.
        """
        self._put(printed=what, seconds=round(seconds, 2), mode="printing")
        threading.Event().wait(seconds)

    def working(self, message):
        """A wait with no length to it, and no paper coming yet.

        Deliberately not the printing line: that one draws a sheet travelling
        out of a slot in the time the print takes, and during this wait no
        paper is on its way and no length is known. The dots carry the only
        honest claim, which is that something is still happening.

        A falsy `message` clears it, and whatever was being waited for draws
        over the top of it.
        """
        self._put(working=message or "")

    def choose(self, labels, letters=None):
        self._put(
            mode="choose",
            labels=list(labels),
            letters=list(letters or screen.LETTERS[: len(labels)]),
        )
        while True:
            sent = self._typed.get()
            if sent.get("restart"):
                raise hardware.Restart()
            if "pick" in sent and 0 <= sent["pick"] < len(labels):
                self._put(mode=None)
                return sent["pick"]

    def ask(self, label, hint=None, limit=20):
        self._put(mode="ask", field={"label": label, "hint": hint})
        while True:
            sent = self._typed.get()
            if sent.get("restart"):
                raise hardware.Restart()
            if "text" not in sent:
                continue
            typed = str(sent["text"]).strip().upper()
            # The rule `hardware.Keyboard.prompt` has had all along: a line
            # that is only the restart key abandons the run, at a question as
            # well as at a menu. The page cannot catch the key itself here --
            # the question owns a focused input and the key handler stands
            # back for it -- so the rule lives at this end, where it is the
            # same rule for both screens rather than a copy of one.
            #
            # Without it a stand was one walked-away visitor from stuck: the
            # first thing a run asks for is a name, and a run abandoned at
            # that question could be restarted from nothing the page draws.
            # `docs/SHOWCASE.md` has promised `!` mid-run since it was
            # written, and on the screen the showcase actually uses it was
            # true at a menu only.
            if typed == hardware.Keyboard.RESTART_KEY:
                raise hardware.Restart()
            self._put(mode=None)
            return typed[:limit] or None

    def close(self):
        self._server.shutdown()
