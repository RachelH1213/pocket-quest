"""The screen's half of the game.

`receipts.py` builds paper: things that happen once and come out in your hand.
This file builds the screen: the one thing paper cannot do, which is change.

What belongs here is only what has to be looked at continuously — the map, and
the player's state beside it. Scenes do not go on the screen. A scene on the
screen is a scene that did not need the printer.

Unlike the paper, this is not 32 characters wide. A screen is a screen.
"""

import language
import receipts

CELL = 18  # characters per map column; the widest place name has to fit
UNSEEN = "? ? ?"

# The letters beside the choices. One alphabet, defined here, because this is
# the only place in the game a letter is written: the receipts stopped carrying
# them on 2026-12-02 and it had always been the panel that was live and right.
# `hardware.Keyboard` reads them from here, being the thing they are typed on.
#
# There have to be more of them than the longest menu in the game, and the
# longest one is not written in the chapter at all: the reprint desk builds its
# menu out of whatever the player is holding, plus a way out, so it is as long
# as the number of things there are to hold. Eight letters ran out at eight
# pieces of paper and the way out was the entry that fell off the end, which
# left the reprint desk a room a well-read player could not leave.
LETTERS = "ABCDEFGHIJKLMN"


def _neighbours(places):
    """Links, both ways. The data writes each one once; walking works either way."""
    pairs = {}
    for place_id, place in places.items():
        for other in place.get("links", []):
            pairs.setdefault(place_id, set()).add(other)
            pairs.setdefault(other, set()).add(place_id)
    return pairs


def _label(place_id, places, seen, current, near):
    """What a place is called on the map, if it is called anything yet.

    Somewhere the player has stood gets its name. Somewhere they have only
    heard of — one step from a place they have stood — gets a question mark,
    because knowing there is a way you have not taken is the thing that sends
    you back. Anything further off is not on the map at all.
    """
    if place_id == current:
        return f">{places[place_id]['name']}<"
    if place_id in seen:
        return places[place_id]["name"]
    return UNSEEN if place_id in near else ""


def _span(label):
    """Where a label sits inside its column: first and last character."""
    start = (CELL - len(label)) // 2
    return start, start + len(label) - 1


def _row(places, by_col, seen, current, near, columns):
    """One row of the map: the place names, and the links that run across."""
    labels = {
        col: _label(by_col[col], places, seen, current, near)
        for col in by_col
    }
    line = list(
        "".join(labels.get(col, "").center(CELL) for col in range(columns))
    )

    for col in range(columns - 1):
        here, there = by_col.get(col), by_col.get(col + 1)
        if not (here and there and there in _neighbours(places).get(here, ())):
            continue
        if here not in seen and there not in seen:
            continue  # a link between two unknowns would draw the map for them
        left = col * CELL + _span(labels[col])[1]
        right = (col + 1) * CELL + _span(labels[col + 1])[0]
        for x in range(left + 2, right - 1):  # a space either side of the name
            line[x] = "-"
    return "".join(line).rstrip()


def _riser(places, by_col, below, seen, columns):
    """The links down to the next row.

    One line when everything below sits in the same column it came from, which
    is a corridor. Two when a place opens onto several at once, which is a
    junction: a stem down from it, and a bar across the doors it opens onto.
    """
    centre = lambda col: col * CELL + CELL // 2
    links = []
    for col in range(columns):
        here = by_col.get(col)
        for col_below in range(columns):
            there = below.get(col_below)
            if not (here and there):
                continue
            if there not in _neighbours(places).get(here, ()):
                continue
            if here not in seen and there not in seen:
                continue  # a link between two unknowns would draw the map free
            links.append((col, col_below))
    if not links:
        return []

    stem = [" "] * (columns * CELL)
    for col, _ in links:
        stem[centre(col)] = "|"
    if all(above == below_col for above, below_col in links):
        return ["".join(stem).rstrip()]

    bar = [" "] * (columns * CELL)
    for above, below_col in links:
        low, high = sorted((centre(above), centre(below_col)))
        for x in range(low, high + 1):
            bar[x] = "-"
    for above, below_col in links:
        bar[centre(above)] = "+"
        bar[centre(below_col)] = "+"
    return ["".join(stem).rstrip(), "".join(bar).rstrip()]


def map_data(places, seen, current):
    """The map as facts, for something that can actually draw.

    The fog rules live here and nowhere else — stood in it, one step from it,
    or not on the map at all — so the terminal's dashes and the browser's boxes
    are two drawings of one map, not two maps.
    """
    near = {
        other
        for place_id in seen
        for other in _neighbours(places).get(place_id, ())
    }
    nodes = []
    for place_id, place in places.items():
        if place_id == current:
            state = "here"
        elif place_id in seen:
            state = "seen"
        elif place_id in near:
            state = "near"
        else:
            continue  # not on the map yet
        col, row = place["at"]
        nodes.append(
            {
                "id": place_id,
                "name": place["name"] if state != "near" else "",
                "col": col,
                "row": row,
                "state": state,
            }
        )

    shown = {node["id"] for node in nodes}
    links, done = [], set()
    for place_id, others in _neighbours(places).items():
        for other in others:
            pair = tuple(sorted((place_id, other)))
            if pair in done or not shown.issuperset(pair):
                continue
            done.add(pair)
            if seen.isdisjoint(pair):
                continue  # a link between two unknowns would draw the map free
            links.append(list(pair))
    return {"nodes": nodes, "links": links}


def map_lines(places, seen, current):
    """The map, as far as the player has uncovered it."""
    near = {
        other
        for place_id in seen
        for other in _neighbours(places).get(place_id, ())
    }
    by_row = {}
    for place_id, place in places.items():
        col, row = place["at"]
        by_row.setdefault(row, {})[col] = place_id
    columns = max(place["at"][0] for place in places.values()) + 1

    out = []
    for row in sorted(by_row):
        drawn = _row(places, by_row[row], seen, current, near, columns)
        if not drawn:
            continue  # a row with nothing known on it is not a blank line
        out.append(drawn)
        out.extend(_riser(places, by_row[row], by_row.get(row + 1, {}), seen, columns))
    return out


WIDTH = 44  # the screen is not paper; it is as wide as it likes


def pad(left, right):
    """`left`, then `right` pushed to the right edge of the panel.

    `rjust` counts characters, and a Chinese character is two columns wide in
    every monospaced font this will be read in -- so `len` is right for
    `PLAYER` and wrong for `玩家`, and the panel's one right-aligned line is
    the status line, which carries a name somebody may have typed in either.
    `receipts.columns` is the counting that knows the difference; it lives
    there because the paper needed it first.
    """
    gap = max(WIDTH - receipts.columns(left) - receipts.columns(right), 1)
    return left + " " * gap + right


def middle(line):
    """`line` centred in the panel, counting columns rather than characters."""
    return " " * max((WIDTH - receipts.columns(line)) // 2, 0) + line


def title(lines, clear):
    """The title block: the game's name, and whatever is said under it.

    This is the one thing drawn before there is a player, so it cannot go
    through `frame` -- there is no clock, no map and no pockets yet. Same
    width and same rules, so the title and the panel read as one screen.

    `lines` are plain sentences, not a picture: this centres them for a
    terminal, and the browser screen centres the same lines with a stylesheet.
    Nothing is laid out twice.
    """
    out = ["\033[2J\033[H"] if clear else [""]
    out.append("=" * WIDTH)
    out.append(middle(language.say("pocket quest")))
    out.append("=" * WIDTH)
    out.append("")
    out.extend(middle(line) if line else "" for line in lines)
    out.append("")
    out.append("-" * WIDTH)
    return out


def status(player, places, current, over=False):
    who = f"{language.say('player')} {player.number} {player.name}".rstrip()
    held = (
        f"{language.say('coins')} {player.coins:02d}   "
        f"{language.say('papers')} {len(player.inventory):02d}"
    )
    lines = [
        pad(who, held),
        f"{language.say('you are in')} {places[current]['name']}",
    ]
    # Where they are, and what they are trying to do. Both are state, both
    # are answered by the run rather than by anything that just happened,
    # and the second one was missing — which is most of why the first
    # player to read the chapter cold never knew what she was doing.
    #
    # `over` is the end of the run, where there is no third line. A goal is
    # state like the clock and the pockets, and a finished run has none; the
    # panel went on showing the last one it had, next to a receipt saying
    # that it had been met.
    if not over:
        lines.append(f"{language.say('you want to')} {player.goal}")
    return lines


def frame(player, places, current, clear, labels=(), letters=None, over=False):
    """Everything the screen shows, and it is the same every turn.

    Header, map, status, choices. No prose: **the story is on the paper**, all
    of it. A screen that narrates turns this into a screen game with a printer
    attached to it, which is the opposite of the thing being built.

    `clear` only when the paper is somewhere else. With the terminal standing
    in for the printer the story is in this same scrollback, and wiping it
    would throw the game away.
    """
    import records  # the station's own way of writing a time

    lines = ["\033[2J\033[H"] if clear else [""]
    lines.append(pad(language.say("pocket quest"), records.clock(player.minute)))
    lines.append("=" * WIDTH)
    lines.extend(map_lines(places, seen=player.seen, current=current))
    lines.append("")
    lines.extend(status(player, places, current, over))
    lines.append("-" * WIDTH)
    if labels:
        lines.append("")
        for letter, label in zip(letters or LETTERS, labels):
            lines.append(f"[{letter}] {label}")
    return lines


def ask(label, read, hint=None):
    """A box for something typed.

    The screen says which field this is, what has been typed into it, and how
    to send it. The box stays open at the bottom while they type and closes
    when they press enter, which is as close to a field as a terminal gets
    without taking the keyboard away from them.

    `read` is whatever is doing the reading — the game hands in its keyboard,
    so this file still has no idea how input arrives.
    """
    print()
    print("  +" + "-" * (WIDTH - 4) + "+")
    print(f"  | {label}")
    if hint:
        print(f"  | {hint}")
    print(f"  | {language.say('leave it')}")
    answer = read("  | > ")
    print("  +" + "-" * (WIDTH - 4) + "+")
    return answer or None


def said(message):
    """One line back from the machine, under the panel."""
    print(f"  {message}")


class Terminal:
    """The screen, in the terminal it was written for.

    The same five calls the browser answers, so the game does not know or care
    which one it is talking to. The keyboard is handed in, because reading
    input is hardware's business and drawing is this file's.
    """

    def __init__(self, keys, clear):
        self._keys = keys
        self._clear = clear
        self._on_screen = ()

    def show(self, player, places, current, labels=(), letters=None, over=False):
        print("\n".join(
            frame(player, places, current, self._clear, labels, letters, over)
        ))
        self._on_screen = tuple(zip(letters or LETTERS, labels))

    def titled(self, lines):
        print("\n".join(title(lines, self._clear)))
        # Nothing is on the menu yet, so `choose` has to list what it offers.
        self._on_screen = ()

    def said(self, message):
        said(message)

    def printing(self, what, seconds):
        import time

        said(language.say("printing", what=what))
        time.sleep(seconds)

    def working(self, message):
        """The station is busy with something that has no length to it.

        `printing` knows how long the paper takes and says so. This is for the
        wait nothing can predict -- the narrator writing a scene, which on the
        Pi is about eight seconds and has been twenty-four. An unchanged screen
        for twenty-four seconds is indistinguishable from a crash, and nobody
        standing at a stand gives it that long before deciding the thing is
        broken.

        A falsy `message` means the wait is over. A terminal cannot take a line
        back once it is printed, so clearing is nothing here; the page, where
        this matters, removes it -- see `web.Browser.working`.
        """
        if message:
            said(message)

    def choose(self, labels, letters=None):
        # The panel lists whatever it was last drawn with. Anything else — the
        # question about the name, before there is a panel at all — has to say
        # what the letters mean.
        letters = list(letters or LETTERS[: len(labels)])
        if tuple(zip(letters, labels)) != self._on_screen:
            for letter, label in zip(letters, labels):
                print(f"  [{letter}] {label}")
        return self._keys.wait_for_choice(labels, letters, say=said)

    def ask(self, label, hint=None, limit=20):
        return ask(label, self._keys.prompt, hint)

    def close(self):
        pass
