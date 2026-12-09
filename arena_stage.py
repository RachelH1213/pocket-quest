"""The arena's stage, in a terminal.

The stand-in. A fight is something that moves and a terminal can only add
lines, so this is the arena with the animation taken out: the same run, the
same choices, told in text. It exists for the same reason the chapter has a
terminal screen -- so the game can be written, played and tested on a laptop
with nothing attached -- and it takes exactly the calls `arena_web.Browser`
takes. A test holds the two together.
"""

import select
import sys
import time

import arena_words as words
import hardware
from arena_words import say

BAR = 12


class Switch(Exception):
    """The visitor asked for the other language, from the lobby.

    Raised by a stage out of `ask_word` and caught by `arena.play`, which
    changes the language and starts the run again: every word on a stage was
    written by the program in the language of the moment, so the way to
    change them all is to say them all again.
    """


class Home(Exception):
    """The visitor asked for the title, before there was a creature to lose.

    Raised by a stage out of `ask_word` (BACK beside the word box, Esc, or
    "<" typed on the terminal) and caught by `arena.one_visit`, which shows
    the title again. During a run the way back is the settings menu's BACK TO
    TITLE, which asks first and starts the visit over.
    """


class Idle(Exception):
    """Nobody answered a question in the time the game gave it.

    Raised by a stage out of any question asked with `wait`, and caught by
    the game (`arena.Attended`), which decides what that means: the title
    shows other creatures, a run asks whether anybody is still there. The
    stage only keeps the clock the game set.
    """


def _bar(view):
    filled = max(0, round(BAR * max(0, view["hp"]) / view["max"]))
    return "#" * filled + "." * (BAR - filled)


def _status(tag, view):
    qi = "*" * view["qi"] + "-" * (3 - view["qi"])
    sick = f"  {say('poisoned')}" if view["poisoned"] else ""
    return (f"  {tag:<6}{view['name']}  [{_bar(view)}] {say('hp')} "
            f"{max(0, view['hp'])}/{view['max']}  [{qi}]{sick}")


class Terminal:
    def __init__(self, keys):
        self._keys = keys
        self._me = self._foe = None
        self._title = None
        self._helped = False

    def _answered_within(self, wait):
        """Whether a line was typed within `wait` seconds.

        Only a real terminal can be watched like this; anything else (a test,
        a pipe) is taken to answer at once, as it always has.
        """
        if not wait:
            return True
        try:
            if not sys.stdin.isatty():
                return True
            ready, _, _ = select.select([sys.stdin], [], [], wait)
            return bool(ready)
        except (OSError, ValueError, AttributeError):
            return True

    def _wait_or_idle(self, wait):
        if not self._answered_within(wait):
            raise Idle()

    def _line(self, text=""):
        print(text)

    # -------------------------------------------------- what the run calls

    def track(self, seat):
        pass  # the terminal says where you are in the panel before each fight

    def lobby(self, seats, next_seat, drop, hint):
        self._line()
        self._line("=" * 44)
        self._line(say("arena").center(44))
        self._line("=" * 44)
        for index, seat in enumerate(seats):
            card = seat["card"]
            mark = "  <- " + words.plain(say("fight it first")) if index == next_seat else ""
            new = "  *" if index == drop else ""
            self._line(f"  {seat['rank']}  {card['name']}  "
                       f"[{card['element_name']}] {words.plain(seat['sub'])}{mark}{new}")
        if hint:
            self._line()
            self._line("  " + hint)

    def title(self, spec, wait=None):
        # Said once: the creatures change every few seconds on a screen, and a
        # terminal that printed each change would scroll the title away.
        if self._title != spec["logo"]:
            self._title = spec["logo"]
            self._line()
            self._line("*" * 44)
            self._line(spec["logo"].center(44))
            self._line(spec["tagline"].center(44))
            self._line("*" * 44)
            self._line("  " + "  ".join(spec["plain"]))
            self._line()
            self._line(f"  {spec['start']}  (Enter)    {spec.get('collection', '')}  (c)")
        self._wait_or_idle(wait)
        self._title = None
        typed = self._keys.prompt("", limit=40).strip()
        if typed == "?":
            raise Switch()
        return "collection" if typed.lower() in ("c", "collection") else True

    def howto(self, spec, wait=None):
        self._line()
        self._line("  == " + spec["title"] + " ==")
        for line in spec["plain"]:
            self._line("    " + line)
        self._line("  " + spec["text"])
        # NEXT is 1, SKIP 2, and BACK 3 (the title, from the first page); the game reads 0, 1, 2
        options = [{"label": spec["next"]}, {"label": spec["skip"]}, {"label": spec["back"]}]
        return self.choose(options, wait)

    def collection(self, spec, wait=None):
        self._line()
        chips = "".join("  " + chip["text"] for chip in spec.get("chips", []))
        self._line("  == " + spec["head"] + chips + f"  ({spec['page'] + 1}/{spec['of']}) ==")
        if spec.get("open"):
            self.panel(spec["open"])
            self._wait_or_idle(wait)
            reprint = spec["open"].get("reprint")
            if reprint and not reprint["printed"]:
                typed = self._keys.prompt(f"  [P] {reprint['label']}   [Enter] {spec['back']} > ", limit=40)
                return "print" if typed.strip() in ("p", "P") else "back"
            self._keys.prompt(f"  [Enter] {spec['back']} > ", limit=40)
            return "back"
        for line in spec["plain"] or [spec["empty"]]:
            self._line("    " + line)
        self._wait_or_idle(wait)
        typed = self._keys.prompt(f"  1-{len(spec['plain']) or 1}   < {spec['prev']}   > {spec['next']}   t {spec['other']}   [Enter] {spec['back']} > ", limit=40).strip()
        if typed in ("t", "T"):
            return "tab"
        if typed in ("<", ",", "p"):
            return "prev"
        if typed in (">", ".", "n"):
            return "next"
        if typed.isdigit() and 1 <= int(typed) <= len(spec["plain"]):
            return int(typed) - 1
        return "back"

    def still_there(self, spec, wait=None):
        self._line()
        self._line("  ?? " + spec["title"] + "  " + spec["note"])
        self._line(f"  [Enter] {spec['button']}")
        if not self._answered_within(wait):
            return False
        self._keys.prompt("", limit=40)
        return True

    def thanks(self, spec, wait=None):
        self._line()
        self._line("=" * 44)
        self._line(spec["title"].center(44))
        self._line("=" * 44)
        self._line(f"  {spec['name']}  \\o/")
        self._line("  " + spec["printer"])
        self._line("  " + spec["line"])
        self._line("  " + spec["credits"])
        reprint = spec.get("reprint")
        offer = reprint and not reprint["printed"]
        shelf = spec.get("collection")
        self._line(f"  [Enter] {spec['button']}  ({spec['note']})" + (f"   [C] {shelf}" if shelf else "")
                   + (f"   [P] {reprint['label']}" if offer else ""))
        if not self._answered_within(wait):
            return False
        typed = self._keys.prompt("", limit=40).strip()
        if shelf and typed in ("c", "C"):
            return "collection"
        return "print" if offer and typed in ("p", "P") else True

    def ask_word(self, placeholder, button, refusal="", back="", wait=None):
        if refusal:
            self._line("  " + refusal)
        self._wait_or_idle(wait)
        typed = self._keys.prompt(f"  {placeholder}" + (f"  (< {back})" if back else "") + " > ", limit=40)
        if typed.strip() == "?":
            raise Switch()
        if back and typed.strip() == "<":
            raise Home()
        return typed

    def running(self, on):
        pass  # the terminal has no menu to leave a run from: Ctrl-C ends the program

    def egg(self, word, message):
        self._line()
        self._line("  " + message)

    def hatched(self, card, panel, shiny):
        if shiny:
            self._line("  " + shiny)
        self.panel(panel)

    def panel(self, spec, message=""):
        if not spec:
            return
        self._line()
        if spec.get("title"):
            self._line("  == " + spec["title"] + " ==")
        if spec.get("over"):
            self._line("  " + words.plain(spec["over"]))
        if spec.get("name"):
            self._line("  " + spec["name"])
        chips = [chip["text"] for chip in spec.get("chips", ())]
        if chips:
            self._line("  " + "  ".join(f"[{chip}]" for chip in chips))
        if spec.get("stats"):
            self._line("  " + "   ".join(f"{label} {value}" for value, label in spec["stats"]))
        for para in spec.get("paras", ()):
            bold = para.get("bold")
            self._line("  " + (f"{bold}: " if bold and para["text"] else bold or "") + para["text"])
        for item in spec.get("list", ()):
            self._line("  - " + item)
        if message:
            self._line("  " + message)

    def printing(self, seconds, text=None):
        if text:
            self._line("  " + text)
        if seconds:
            time.sleep(seconds)

    def choose(self, options, wait=None):
        letters = list(hardware.Keyboard.LETTERS[: len(options)])
        for letter, option in zip(letters, options):
            note = f"  ({option['note']})" if option.get("note") else ""
            self._line(f"  [{letter}] {option['label']}{note}")
        self._wait_or_idle(wait)
        return self._keys.wait_for_choice(
            [option["label"] for option in options], letters, say=lambda m: self._line("  " + m))

    def open(self, me, foe, weather=None):
        self._me, self._foe = me, foe
        if not self._helped:            # the page's help card (? or H), said once before the first fight
            self._helped = True
            card = words.help_card()
            self._line()
            self._line("  == " + card["title"] + " ==")
            self._line("  " + card["elements"] + ": " + " > ".join(words.name(e) for e in card["wheel"]) + "  (" + card["edge"] + ")")
            # a heading, then one line each: the parts of a list stand apart without a separator between them
            for tab, entries in ((card["moves"], card["actions"]), (card["tabs"][1], card["tempers"]), (card["tabs"][2], card["specials"]), (card["tabs"][3], card["more"])):
                self._line("  " + tab + ":")
                for _, name, line in entries:
                    self._line(f"    {name}  {line}")
        self._line()
        self._line("-" * 44)
        self._line(_status(say("you"), me))
        self._line(_status(say("champion"), foe))
        if weather:
            self._line("  " + weather["line"])

    def turn(self, bubble, message, options, wait=None):
        self._line()
        self._line("  " + message)
        offered = [option for option in options if not option["off"]]
        for option in options:
            if option["off"]:
                self._line(f"  [ ] {option['label']}  ({option['note']})")
        picked = self.choose(offered, wait)
        return options.index(offered[picked])

    def round(self, acts, steps, me, foe, verdict):
        for step in steps:
            for line in step["lines"]:
                self._line("    " + line)
        if verdict["text"]:
            self._line("  " + verdict["text"])
        self._line(_status(say("you"), me))
        self._line(_status(say("champion"), foe))

    def squeeze(self, first, amount, me, foe, line, banner):
        if first:
            self._line("  !! " + banner)
        self._line("    " + line)
        self._line(_status(say("you"), me))
        self._line(_status(say("champion"), foe))

    def finish(self, won, me, foe, banner, line):
        if line:
            self._line("    " + line)
        self._line()
        self._line("  *** " + banner + " ***")

    def close(self):
        pass
