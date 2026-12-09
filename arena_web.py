"""The arena's stage, as a web page.

    POCKETQUEST_SCREEN=web python3 arena.py

The fight is something that moves, and this is where it moves: the game
serves a page, and the page is two creatures facing each other, blood bars,
a row of four buttons. It takes exactly the calls `arena_stage.Terminal`
takes and a test holds the two together.

**The page decides nothing.** Every word it shows was written by the program
in the player's language, every number was worked out by `arena_rules.py`,
and every creature arrives already drawn, as one letter for each pixel. What
is left for the page is to colour, to move and to make noise. So there is
one set of rules, one drawing of a creature and one table of words, and they
are all in Python where the tests are.

**How the two talk.** The game sends *commands* -- "show the lobby", "play
this round", "ask for a word" -- each with a number. The page asks for
everything after the last number it has seen and waits for the answer, plays
the commands in order at its own pace, and posts back what the player chose.
The game does not wait for an animation to finish: it sends the round and
then the next question, and the question is answered when the page gets to
it.

**A page that was not there.** Somebody reloads the page, or opens it on a
second device, in the middle of a fight. Replaying every command since the
run began would mean watching the whole fight again, so the game also keeps
the *backdrop*: what is standing on the stage right now and which question is
open. A page that has just loaded is handed that, draws it without moving
anything, and joins the commands from there.

Standard library only, like `web.py`, whose port and whose way of finding
this machine's address it borrows: a Pi set up to show the chapter on a
screen is set up to show this.
"""

import collections
import http.server
import json
import os
import queue
import threading
import uuid
from urllib.parse import parse_qs, urlparse

import arena_words as words
import hardware
import language
import web
from arena_stage import Home, Idle, Switch

PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arena_page")
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/game.js": ("game.js", "text/javascript; charset=utf-8"),
    "/music.js": ("music.js", "text/javascript; charset=utf-8"),
    # The pixel font the page is set in: Fusion Pixel, under the Open Font
    # License that sits beside it. Without the file the page falls back to
    # whatever round font the device has.
    "/pixel.woff2": (os.path.join("font", "fusion-pixel-12px-proportional-zh_hans.otf.woff2"), "font/woff2"),
    # The blocky capitals of the names, keys and title: Press Start 2P, also
    # under the Open Font License (PressStart2P-OFL.txt beside it).
    "/font/PressStart2P-Regular.ttf": (os.path.join("font", "PressStart2P-Regular.ttf"), "font/ttf"),
    # How the page sets the game's words: names inside a sentence, elements
    # in their colour, the short note under a key.
    "/standin.js": ("standin.js", "text/javascript; charset=utf-8"),
}
def first_paint(page):
    """The page as it is sent: its first frame already says the name and LOADING…, in the game's words,
    so nothing shows empty or unstyled while the fonts and the scene arrive."""
    import html
    fill = {"__LANG__": "zh-Hans" if language.chosen == "zh" else "en",
            "__TAB__": words.say("tab title"), "__LOGO__": words.say("arena"), "__LOADING__": words.say("loading")}
    text = page.decode("utf-8")
    for mark, value in fill.items():
        text = text.replace(mark, html.escape(value))
    return text.encode("utf-8")


def favicon():
    """The tab's icon, drawn here: a 32 by 32 pixel egg with spots, in the page's colours, as a PNG."""
    import struct
    import zlib
    ink, shell, shade, shine = (0x24, 0x30, 0x5e), (0xff, 0xf8, 0xe8), (0xf0, 0xdf, 0xc0), (0xff, 0xff, 0xff)
    spots = {(11, 18): (0xa6, 0xed, 0xcf), (19, 12): (0xff, 0x9a, 0x8f), (18, 23): (0xa6, 0xed, 0xcf), (11, 25): (0xff, 0xc9, 0x3c)}
    cx, cy, a, b = 15.5, 17.0, 11.5, 14.5

    def inside(x, y, grow=0.0):
        t = (y + .5 - cy) / (b + grow)
        if abs(t) >= 1:
            return False
        half = (a + grow) * (1 - t * t) ** .5 * (1 + .14 * t)     # narrower at the top
        return abs(x + .5 - cx) < half

    rows = []
    for y in range(32):
        row = bytearray([0])
        for x in range(32):
            if inside(x, y):
                colour = shell
                if not inside(x + 3, y + 2):
                    colour = shade
                for (sx, sy), spot in spots.items():
                    if (x - sx) ** 2 + (y - sy) ** 2 <= 5:
                        colour = spot
                if (x - 9) ** 2 + (y - 9) ** 2 * 2 <= 4:
                    colour = shine
                if not inside(x - 1, y) or not inside(x + 1, y) or not inside(x, y - 1) or not inside(x, y + 1):
                    colour = ink
                row += bytes(colour) + b"\xff"
            else:
                row += b"\x00\x00\x00\x00"
        rows.append(bytes(row))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 32, 32, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


PICTURES = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp"}

# How many commands are kept for a page that is a little behind. A page that
# is further behind than this is told to load again and is handed the
# backdrop, which is the cheaper way to catch up anyway.
KEPT = 80
# How long a page's request for news is held open when there is none.
HELD = 20
# How long a question waits is the game's to say (the `wait` of each
# question, see `arena.Attended`); this file only keeps that clock. A touch
# on the page -- a key, a click -- starts it again, so somebody reading a
# card or typing slowly is somebody who is there.
CLEAR = {"lobby": None, "egg": None, "solo": None, "fight": None, "panel": None, "track": None, "say": ""}


def _state_of(view):
    """The part of a fighter that changes during a fight.

    A fighter's view carries its whole card, drawing included, and the
    drawing is eighteen thousand letters. The page was given it when the
    fight opened and does not need it again every round.
    """
    return {key: view[key] for key in ("hp", "max", "qi", "poisoned")}


class Browser:
    """The stage and the buttons, both of them in a page."""

    def __init__(self):
        self._run = uuid.uuid4().hex[:8]  # which run of the program a page is talking to
        self._last = 0
        self._in_run = False     # set by the game (`running`): a creature hatched and its run not over
        self._commands = collections.deque(maxlen=KEPT)
        self._changed = threading.Condition()
        self._typed = queue.Queue()
        self._backdrop = {
            "track": None, "lobby": None, "egg": None, "solo": None, "fight": None,
            "panel": None, "say": "", "pending": None,
        }
        stage = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass  # the game may be using this terminal

            def _send(self, body, kind, status=200):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def _json(self, value):
                self._send(json.dumps(value, ensure_ascii=False).encode(), "application/json")

            def do_GET(self):
                url = urlparse(self.path)
                asked = parse_qs(url.query)
                if url.path == "/state":
                    # What `web._free_port` asks a port to find out whether
                    # the thing on it is this game.
                    self._json({"game": web.MARK, "arena": True})
                elif url.path == "/scene":
                    self._json(stage._scene())
                elif url.path == "/next":
                    try:
                        after = int(asked.get("after", ["0"])[0])
                    except ValueError:
                        after = -1
                    self._json(stage._after(asked.get("run", [""])[0], after))
                elif url.path in ("/favicon.png", "/favicon.ico"):
                    self._send(favicon(), "image/png")
                elif url.path in FILES:
                    name, kind = FILES[url.path]
                    try:
                        with open(os.path.join(PAGE, name), "rb") as file:
                            body = file.read()
                        if name == "index.html":
                            body = first_paint(body)
                        self._send(body, kind)
                    except OSError:
                        self._send(b"", "text/plain", 404)
                elif url.path.startswith("/art/"):
                    # Only a file that is really in that folder, by its own
                    # name: the name is looked up in the listing and never
                    # joined to a path as it arrived.
                    name = url.path[len("/art/"):]
                    if name in stage._art():
                        with open(os.path.join(PAGE, "art", name), "rb") as file:
                            self._send(file.read(), PICTURES[os.path.splitext(name)[1]])
                    else:
                        self._send(b"", "text/plain", 404)
                else:
                    self._send(b"", "text/plain", 404)

            def do_POST(self):
                if self.path.startswith("/stop"):
                    # A newer run is taking the port. Answer, then go.
                    self._send(b"{}", "application/json")
                    threading.Thread(target=os._exit, args=(0,)).start()
                    return
                try:
                    length = int(self.headers.get("Content-Length", 0))
                    sent = json.loads(self.rfile.read(length) or "{}")
                except ValueError:
                    sent = None
                # An answer from a page that was talking to an earlier run of
                # the program is an answer to a question nobody is asking.
                if isinstance(sent, dict) and sent.get("run") == stage._run:
                    stage._typed.put(sent)
                self._send(b"{}", "application/json")

        self.port = web._free_port()
        self._server = http.server.ThreadingHTTPServer((web.BIND, self.port), Handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        print(f"  the arena is at http://{web.HOST}:{self.port}", flush=True)
        # The address another device has to type; see `web.Browser`, which
        # this is the same as.
        self.address = os.environ.get("POCKETQUEST_SCREEN_ADDRESS") or None
        if not self.address and web.BIND != web.HOST:
            where = web._lan_address()
            if where:
                self.address = f"http://{where}:{self.port}"
        if self.address:
            print(f"  and from another device at {self.address}", flush=True)

    # ------------------------------------------------------ talking to pages

    def _art(self):
        """The pictures somebody has put in `arena_page/art`, if any."""
        try:
            return sorted(
                name for name in os.listdir(os.path.join(PAGE, "art"))
                if os.path.splitext(name)[1] in PICTURES
            )
        except OSError:
            return []

    def _scene(self):
        with self._changed:
            return dict(self._backdrop, game=web.MARK, run=self._run, last=self._last,
                        words=words.for_the_page(), art=self._art())

    def _after(self, run, after):
        """Every command after this number, waiting a while if there is none."""
        with self._changed:
            if run != self._run or after > self._last or after < 0:
                return {"reload": True}
            self._changed.wait_for(lambda: self._last > after, timeout=HELD)
            if self._commands and after < self._commands[0]["id"] - 1:
                return {"reload": True}
            return {"commands": [c for c in self._commands if c["id"] > after]}

    def _send(self, do, args, question=False, **backdrop):
        """One command to every page, and what it leaves standing.

        The command and the backdrop change together, under one lock. A page
        that loads between the two would be told the question's number as
        the last thing that happened and never be shown the question.
        """
        with self._changed:
            self._last += 1
            command = dict(args, do=do, id=self._last, inrun=getattr(self, "_in_run", False))   # a run under way: leaving it is asked first
            self._commands.append(command)
            self._backdrop.update(backdrop)
            if question:
                self._backdrop["pending"] = command
            self._changed.notify_all()
        return command

    def _ask(self, do, args, read, switch=False, wait=None, touched=None, any_id=False, home=False, **backdrop):
        """A command that is a question: send it, and wait for its answer.

        `read` turns what the page posted into the answer, or into None when
        it is not one -- a number off the end of the menu, say -- and the
        wait goes on. Anything posted for an earlier question is dropped,
        unless `any_id`: pressing start means start, whichever set of
        creatures was on the title at the time.

        With `wait`, nothing posted for that many seconds raises `Idle`. A
        touch on the page starts the clock again, or, if `touched` is given,
        is the answer.
        """
        command = self._send(do, args, question=True, **backdrop)
        while True:
            try:
                sent = self._typed.get(timeout=wait or None)
            except queue.Empty:
                raise Idle()
            if sent.get("restart"):
                raise hardware.Restart()
            if sent.get("switch") and switch:
                raise Switch()
            if sent.get("home") and home:
                raise Home()
            if sent.get("touch"):
                if touched is not None:
                    with self._changed:
                        self._backdrop["pending"] = None
                    return touched
                continue
            if sent.get("id") != command["id"] and not any_id:
                continue
            answer = read(sent)
            if answer is not None:
                with self._changed:
                    self._backdrop["pending"] = None
                return answer

    @staticmethod
    def _pick(count, allowed=None):
        def read(sent):
            pick = sent.get("pick")
            if isinstance(pick, int) and not isinstance(pick, bool) and 0 <= pick < count:
                if allowed is None or pick in allowed:
                    return pick
            return None
        return read

    def _fight(self, me, foe, **more):
        """The fight on the backdrop, with both fighters as they are now."""
        fight = dict(self._backdrop["fight"] or {})
        if "me" in fight:
            fight["me"] = dict(fight["me"], **_state_of(me))
            fight["foe"] = dict(fight["foe"], **_state_of(foe))
        fight.update(more)
        return fight

    # -------------------------------------------------- what the run calls

    def track(self, seat):
        self._send("track", {"seat": seat}, track=seat)

    def lobby(self, seats, next_seat, drop, hint):
        # The words go with it. A run starts here, and a run that starts
        # because somebody asked for the other language has to say so.
        args = {"seats": seats, "next": next_seat, "drop": drop, "hint": hint}
        self._send("lobby", dict(args, words=words.for_the_page()),
                   lobby=args, egg=None, solo=None, fight=None, panel=None,
                   say=hint, pending=None)

    def title(self, spec, wait=None):
        return self._ask("title", {"spec": spec},
                         lambda sent: "collection" if sent.get("collection") else True if sent.get("go") else None,
                         switch=True, wait=wait, any_id=True, **CLEAR)

    def collection(self, spec, wait=None):
        # "prev", "next", "back", or the number of a tile on the page
        def read(sent):
            move = sent.get("move")
            if move in ("prev", "next", "back", "tab", "print"):
                return move
            tile = sent.get("tile")
            return tile if isinstance(tile, int) and not isinstance(tile, bool) and 0 <= tile < 8 else None
        return self._ask("collection", {"spec": spec}, read, wait=wait, **CLEAR)

    def howto(self, spec, wait=None):
        # NEXT 0, SKIP 1, BACK 2; no BACK on the first page
        return self._ask("howto", {"spec": spec}, self._pick(3, None if spec.get("can_back") else {0, 1}), wait=wait, **CLEAR)

    def running(self, on):
        """The game says whether a run is under way, so the page asks before leaving one for the title."""
        self._in_run = bool(on)

    def still_there(self, spec, wait=None):
        try:
            return self._ask("still_there", {"spec": spec}, lambda sent: True if sent.get("here") else None,
                             wait=wait, touched=True)
        except Idle:
            return False

    def thanks(self, spec, wait=None):
        try:
            return self._ask("thanks", {"spec": spec}, lambda sent: True if sent.get("go") else "print" if sent.get("print")
                             else "collection" if sent.get("collection") else None,
                             wait=wait, **CLEAR)
        except Idle:
            return False

    def ask_word(self, placeholder, button, refusal="", back="", wait=None):
        said = {"say": refusal} if refusal else {}
        return self._ask(
            "ask_word", {"placeholder": placeholder, "button": button, "refusal": refusal, "back": back},
            lambda sent: sent["text"] if isinstance(sent.get("text"), str) else None,
            switch=True, home=bool(back), wait=wait, **said)

    def egg(self, word, message):
        args = {"word": word, "message": message}
        self._send("egg", args, egg=args, lobby=None, say=message)

    def hatched(self, card, panel, shiny):
        self._send("hatched", {"card": card, "panel": panel, "shiny": shiny},
                   egg=None, solo=card, panel={"spec": panel, "message": ""}, say="")

    def panel(self, spec, message=""):
        self._send("panel", {"spec": spec, "message": message},
                   panel={"spec": spec, "message": message} if spec else None, say=message)

    def printing(self, seconds, text=None):
        """Say that paper is coming, for as long as it is.

        Unlike the chapter, nothing has to be held back: no choice in the
        arena is printed on the paper. The wait is only there so the screen
        does not ask for the next thing while the last one is still coming
        out of the slot.
        """
        if seconds:
            self._send("printing", {"seconds": round(seconds, 2), "text": text or ""})   # what is printing, if not the usual
            threading.Event().wait(seconds)

    def choose(self, options, wait=None):
        return self._ask("choose", {"options": options}, self._pick(len(options)), wait=wait)

    def open(self, me, foe, weather=None):
        self._send("open", {"me": me, "foe": foe, "weather": weather},
                   fight={"me": me, "foe": foe, "shrink": False, "weather": weather}, solo=None, lobby=None,
                   panel=None, say="")

    def turn(self, bubble, message, options, wait=None):
        allowed = {index for index, option in enumerate(options) if not option["off"]}
        return self._ask("turn", {"bubble": bubble, "message": message, "options": options},
                         self._pick(len(options), allowed), wait=wait, say=message)

    def round(self, acts, steps, me, foe, verdict):
        self._send("round", {"acts": acts, "steps": steps, "me": _state_of(me),
                             "foe": _state_of(foe), "verdict": verdict},
                   fight=self._fight(me, foe), say="")

    def squeeze(self, first, amount, me, foe, line, banner):
        self._send("squeeze", {"first": first, "amount": amount, "me": _state_of(me),
                               "foe": _state_of(foe), "line": line, "banner": banner},
                   fight=self._fight(me, foe, shrink=True))

    def finish(self, won, me, foe, banner, line):
        self._send("finish", {"won": won, "me": _state_of(me), "foe": _state_of(foe),
                              "banner": banner, "line": line},
                   fight=self._fight(me, foe))

    def close(self):
        self._server.shutdown()
