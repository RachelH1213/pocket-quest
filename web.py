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
import threading
import urllib.error
import urllib.request

import screen

HOST, PORT = "127.0.0.1", 8013
MARK = "pocket-quest"  # how one run recognises another on the same port

PAGE = """<!doctype html>
<meta charset="utf-8">
<title>Pocket Quest</title>
<style>
  :root { --ink: #e8e4d9; --dim: #6c6558; --bg: #11100e; --hot: #d8603c; }
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh; background: var(--bg); color: var(--ink);
    font: 16px/1.45 "SF Mono", "DejaVu Sans Mono", Menlo, monospace;
    display: flex; align-items: center; justify-content: center; padding: 24px;
  }
  main { width: min(680px, 100%); }
  pre { margin: 0; white-space: pre; font: inherit; letter-spacing: .02em; }
  .field { margin-top: 22px; border: 1px solid var(--dim); padding: 12px 14px; }
  .label { color: var(--hot); letter-spacing: .12em; }
  .hint, .said { color: var(--dim); }
  .said { margin-top: 14px; }
  input {
    width: 100%; margin-top: 6px; background: none; border: 0; outline: 0;
    color: var(--ink); font: inherit; caret-color: var(--hot);
  }
  .keys { margin-top: 20px; display: flex; flex-wrap: wrap; gap: 10px; }
  button {
    background: none; color: var(--ink); border: 1px solid var(--dim);
    font: inherit; padding: 7px 13px; cursor: pointer; text-align: left;
  }
  button:hover { border-color: var(--hot); color: var(--hot); }
  .gone { color: var(--dim); text-align: center; padding: 40px 0; }
</style>
<main>
  <pre id="screen"></pre>
  <div id="below"></div>
</main>
<script>
let shown = -1;
async function tick() {
  let state;
  try { state = await (await fetch("/state")).json(); }
  catch (e) { document.getElementById("below").innerHTML =
      '<p class="gone">the game is not running.</p>'; return; }
  document.getElementById("screen").textContent = state.screen.join("\\n");
  if (state.stamp === shown) return;
  shown = state.stamp;
  const below = document.getElementById("below");
  below.innerHTML = "";
  if (state.said) {
    const p = document.createElement("p");
    p.className = "said"; p.textContent = state.said; below.append(p);
  }
  if (state.mode === "ask") {
    const box = document.createElement("div");
    box.className = "field";
    box.innerHTML = '<div class="label"></div><div class="hint"></div>'
                  + '<input autocomplete="off" spellcheck="false">';
    box.querySelector(".label").textContent = state.field.label;
    box.querySelector(".hint").textContent = state.field.hint || "";
    const input = box.querySelector("input");
    input.addEventListener("keydown", e => {
      if (e.key !== "Enter" || !input.value.trim()) return;
      send({ text: input.value });
      input.value = ""; input.disabled = true;
    });
    below.append(box);
    input.focus();
  } else if (state.mode === "choose") {
    const keys = document.createElement("div");
    keys.className = "keys";
    state.labels.forEach((label, i) => {
      const b = document.createElement("button");
      b.textContent = "[" + "ABCDEFGH"[i] + "] " + label;
      b.onclick = () => send({ pick: i });
      keys.append(b);
    });
    below.append(keys);
  }
}
function send(body) {
  fetch("/key", { method: "POST", body: JSON.stringify(body) });
}
addEventListener("keydown", e => {
  if (document.activeElement.tagName === "INPUT") return;
  const i = "ABCDEFGH".indexOf(e.key.toUpperCase());
  if (i >= 0) send({ pick: i });
});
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
        if input("  take it over? [Y/n] > ").strip().lower() in ("", "y", "yes"):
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


class Browser:
    """The screen and the keyboard, both of them in a page."""

    def __init__(self):
        self._state = {"screen": [], "mode": None, "said": "", "stamp": 0}
        self._typed = queue.Queue()
        self._lock = threading.Lock()
        page, state, typed, lock = PAGE, self._state, self._typed, self._lock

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
        self._server = http.server.ThreadingHTTPServer((HOST, self.port), Handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        print(f"  the screen is at http://{HOST}:{self.port}")

    # -------------------------------------------------- what the game calls

    def _put(self, **changes):
        with self._lock:
            self._state.update(changes)
            self._state["stamp"] += 1

    def show(self, player, places, current, labels=()):
        # The panel without the choices written into it: the page puts those in
        # buttons of its own. The terminal has to write them in, having nowhere
        # else to put them.
        self._put(screen=screen.frame(player, places, current, clear=False)[1:],
                  said="")

    def said(self, message):
        self._put(said=message)

    def choose(self, labels):
        self._put(mode="choose", labels=list(labels))
        while True:
            sent = self._typed.get()
            if "pick" in sent and 0 <= sent["pick"] < len(labels):
                self._put(mode=None)
                return sent["pick"]

    def ask(self, label, hint=None, limit=20):
        self._put(mode="ask", field={"label": label, "hint": hint})
        while True:
            sent = self._typed.get()
            text = str(sent.get("text", "")).strip().upper()
            if text:
                self._put(mode=None)
                return text[:limit]

    def close(self):
        self._server.shutdown()
