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
import queue
import threading

import screen

HOST, PORT = "127.0.0.1", 8013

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
                        body = json.dumps(state).encode()
                    self._send(body, "application/json")
                else:
                    self._send(page.encode(), "text/html; charset=utf-8")

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                sent = json.loads(self.rfile.read(length) or "{}")
                typed.put(sent)
                self._send(b"{}", "application/json")

        try:
            self._server = http.server.ThreadingHTTPServer((HOST, PORT), Handler)
        except OSError:
            raise SystemExit(
                f"  something is already on port {PORT} — another run of the "
                f"game, most likely. Stop it and start this one again."
            )
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        print(f"  the screen is at http://{HOST}:{PORT}")

    # -------------------------------------------------- what the game calls

    def _put(self, **changes):
        with self._lock:
            self._state.update(changes)
            self._state["stamp"] += 1

    def show(self, player, places, current, beat=None):
        self._put(
            screen=screen.frame(player, places, current, clear=False)[1:]
            + (beat or []),
            said="",
        )

    def scene(self, title, text, labels):
        # The labels are left off: the page puts the choices in buttons of its
        # own, and the terminal is the one that has to write them into the text
        # because it has nowhere else to put them.
        return screen.scene(title, text, [])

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
