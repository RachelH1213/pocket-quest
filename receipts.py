"""Turning game state into paper.

Every printed object has a type, and each type has its own layout. This file
builds the lines; it does not know how they get printed.

A note on characters: the mockups use box-drawing glyphs and hearts. Thermal
printers do not all carry those, and this one has not been tested yet, so
everything here stays inside plain ASCII, which every ESC/POS printer has. The
glyphs live in one place below — once milestone 1 proves what the Symcode can
actually render, change them there and nothing else moves.
"""

import textwrap
import unicodedata

WIDTH = 32  # columns per line on 58mm paper: 384 dots at 12 to an ASCII glyph

# The footer is "PLAYER 017 " and then whatever the player typed, and it is on
# the bottom of every receipt in the run. What is left over after the number is
# all the name there is room for.
NAME_WIDTH = WIDTH - len("PLAYER 000 ")

# The letters lived here, next to a comment saying they were *the letters
# printed beside the choices*. Nothing is printed beside a choice any more —
# see `story` — so they moved to `screen.py`, which is now the only place in
# the game a letter is ever written.

HEAVY = "="
LIGHT = "-"
HEART = "*"


def columns(text):
    """How many of the paper's 32 columns this string takes up.

    Not `len`. A Chinese character is 24 dots wide where an ASCII one is 12,
    so it is two columns, and the printer has its own font for them -- see
    `hardware.CHINESE_ON`. Everything on this paper that lines up is lined up
    by counting, so counting is the thing that has to learn Chinese first.

    `unicodedata` and not a range of code points, because the rule is not
    about Chinese: it is about every character the Unicode tables call wide or
    fullwidth, which is also Japanese, Korean, and the fullwidth Latin letters
    somebody will paste into the name field by accident.
    """
    return sum(
        2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text
    )


def cut_to(text, available):
    """As much of `text` as fits in `available` columns, whole characters.

    `text[:21]` is right for ASCII and wrong for anything wide: twenty-one
    Chinese characters are forty-two columns, which wraps the footer of every
    receipt in the run onto a second line under the rule.
    """
    out, used = [], 0
    for ch in text:
        width = 2 if unicodedata.east_asian_width(ch) in "WF" else 1
        if used + width > available:
            break
        out.append(ch)
        used += width
    return "".join(out)


# Chinese has no spaces, so a line of it breaks between characters rather than
# at them -- but not just anywhere. A closing mark never starts a line and an
# opening one never ends it, which is the one rule of Chinese line breaking
# that a reader notices being broken.
NEVER_STARTS_A_LINE = "。，、；：？！）〉》」』”’·…"
NEVER_ENDS_A_LINE = "（〈《「『“‘"


def may_break(left, right):
    """Whether the paper may be torn between these two characters."""
    if columns(left) == 1 and columns(right) == 1:
        return False  # inside an ASCII word, where the space is the break
    if right in NEVER_STARTS_A_LINE or left in NEVER_ENDS_A_LINE:
        return False
    return True


def fold(line, width):
    """One line of mixed text, folded to `width` columns.

    Greedy, like `textwrap`, and counting columns rather than characters. The
    author's own spaces inside a line are kept -- a space between Chinese and
    `BAY 2` is there on purpose -- and only the space a break lands on is
    eaten.
    """
    out = []
    while columns(line) > width:
        cut = None
        used = 0
        for i, ch in enumerate(line):
            used += columns(ch)
            if used > width:
                break
            if ch == " ":
                cut = (i, i + 1)
            elif i + 1 < len(line) and may_break(ch, line[i + 1]):
                cut = (i + 1, i + 1)
        if cut is None:
            break  # one unbreakable run, longer than the paper: let it be
        out.append(line[: cut[0]].rstrip())
        line = line[cut[1] :].lstrip()
    out.append(line)
    return out


def wrap(lines):
    """Fit lines to the paper, breaking on words.

    How text meets paper is this file's job, not the narrator's. A model asked
    to count characters gets it wrong — 33, 34, 35 against a 32 character
    width — while a blank line the author left for spacing is kept as it is.

    A line with nothing wide in it goes through `textwrap` exactly as it
    always has. That is not tidiness: three hundred lines of English prose are
    already laid out against this function, and a fold that agreed with
    `textwrap` *nearly* everywhere would redraw receipts nobody asked to
    change.
    """
    out = []
    for line in lines:
        if not line.strip():
            out.append("")
        elif columns(line) == len(line):
            out.extend(textwrap.wrap(line, width=WIDTH) or [""])
        else:
            out.extend(fold(line, WIDTH))
    return out


def centre(text):
    """`text` in the middle of the paper, by columns rather than characters.

    `str.center` counts characters, so a centred Chinese line sat half a line
    to the right of where it belonged. For anything ASCII this returns what
    `str.center(WIDTH).rstrip()` always did, to the character.
    """
    # `rstrip` for the same reason `str.center(...).rstrip()` had it: a line
    # that is nothing but padding is an empty line, not sixteen spaces.
    return (" " * (max(WIDTH - columns(text), 0) // 2) + text).rstrip()


def rule(char=HEAVY):
    return char * WIDTH


def signature(player):
    """Who this run belongs to. The number is the machine's, the name is theirs.

    Cut to the paper. Somebody will type a sentence into the name field, and a
    footer that overflows wraps onto a second line under a rule, on every
    receipt, for the whole run.
    """
    return f"PLAYER {player.number} {cut_to(player.name, NAME_WIDTH)}".rstrip()


def story(scene, player):
    """A STORY receipt: a scene, and whose run it belongs to.

    **No menu.** It carried one — `WHAT DO YOU DO?` and the letters under it —
    until 2026-12-02, and the design's reason for that was that *the receipt
    is the only menu there is*. It never was: `screen.frame` has printed the
    same letters in the panel since the first screen existed, live, and the
    panel is the one that is always right. So the paper was printing a second
    copy of the menu, out of date the moment anything changed, and the whole
    `WHAT YOU CAN DO NOW` slip existed only to patch up the copy.

    What the paper is for is the thing that happens once and is worth keeping.
    A menu is not that. It is the author's own test of this typography —
    *would the player still want to be holding this ten minutes from now* —
    and a list of letters fails it.
    """
    lines = [rule(), centre("POCKET QUEST"), rule(), ""]
    lines.extend(scene["title"].split("\n"))
    lines.append("")
    lines.extend(wrap(scene["text"]))
    lines.extend(["", rule(LIGHT), signature(player), rule()])
    return lines


DEFAULT_ART = ["/\\", "/  \\", "/____\\"]


def item(item_data, number, coins=None):
    """A receipt for something you are carrying. This paper *is* the object.

    Headed FOUND and not ITEM. `ITEM` is the station's word for the things it
    files, and the things it files include people: `ITEM 016` is a person.
    Heading the glass key `ITEM 01` taught every player the wrong meaning
    first, two scenes before the right one, and the card then had to spend
    three lines taking it back.

    This is also where a run first says what the coins are for, because it is
    the first moment a player is holding something they could lose.
    """
    lines = [
        rule(),
        centre(f"FOUND {number:02d}"),
        rule(),
        "",
    ]
    lines.extend(centre(row) for row in item_data.get("art", DEFAULT_ART))
    lines.extend([
        "",
        centre(item_data["name"]),
        centre(item_data["rarity"]),
        "",
        centre("KEEP IT. YOU WILL BE"),
        centre("ASKED FOR IT."),
    ])
    if coins is not None:
        lines.extend([
            "",
            centre("IF IT GOES MISSING THE"),
            centre("STATION SELLS ANOTHER"),
            centre(f"FOR ONE COIN. YOU HAVE {coins}."),
        ])
    lines.extend([
        "",
        "CODE",
        centre(item_data["code"]),
        "",
        rule(),
    ])
    return lines


COLUMN_GAP = 2


def card(title, lines):
    """The one piece of paper that is not in the story.

    Every machine that hands things to people has a label on it. This is that
    label: it says where the story comes out and what to do with it, and it
    says so **on paper**, because a player who reads this has already looked in
    the right place.
    """
    out = [rule(), centre(title), rule(), ""]
    for line in lines:
        out.extend(wrap([line]) if line else [""])
    out.extend(["", rule()])
    return out


def screen_card(address, network=None):
    """Where to look, on paper, because paper is the only place it can be.

    Started by hand there is a terminal and the address is printed into it.
    Started by systemd -- which is how it starts at a showcase -- there is no
    terminal, and python buffers stdout when it is not a tty, so the address
    does not even reach the journal. Reading it back would mean sshing in,
    which means already knowing the address.

    The printer is the one part of this machine guaranteed to be in the room
    with whoever needs to know. So it goes on the roll, before the story does.

    Nothing here explains what the screen is for. The welcome card comes out
    directly behind this one and says that; when both said it, the two sheets
    opened with near-identical lines and the first reader of them picked up
    the second one and thought it was this one. This card answers one
    question -- where -- and stops.
    """
    if address is None:
        # No address means no network, and the failure is otherwise silent:
        # the game comes up, the welcome card prints, and the only sign that
        # anything is wrong is a page nobody can find. Say so on the one
        # output that works without a network.
        return card(
            "NO NETWORK",
            [
                "THIS MACHINE DID NOT JOIN A",
                "NETWORK, SO THERE IS NO",
                "ADDRESS TO OPEN.",
                "",
                "THE GAME IS RUNNING. NOBODY",
                "CAN REACH IT.",
            ],
        )
    if network:
        # The Pi gave up on the room's wifi and made its own. A phone cannot
        # open the address until it has joined that, so the join comes first
        # on the paper as well as in the order of doing it.
        return card(
            "THE SCREEN",
            [
                "JOIN THIS WIFI ON A PHONE:",
                "",
                network,
                "",
                "THEN OPEN:",
                "",
                address,
            ],
        )
    return card(
        "THE SCREEN",
        [
            "OPEN THIS ON A PHONE OR A LAPTOP:",
            "",
            address,
        ],
    )


def hand(lines, signature):
    """Paper a person wrote.

    No rules across the top, no centred title, mixed case: everything the
    station prints is a boxed table in capitals, so a note has to look like it
    came from somewhere else. The only typography it gets is an indent and a
    name at the bottom.
    """
    out = [""]
    for line in lines:
        out.extend(
            textwrap.wrap(line, width=WIDTH, initial_indent="  ",
                          subsequent_indent="  ")
            if line.strip()
            else [""]
        )
    out.extend(["", signature.rjust(WIDTH - 2), ""])
    return out


def record(title, rows, note=None):
    """A record the station printed: a log, a desk slip, a schedule.

    One function for all of them. They differ in their words, not their shape.

    A row is either a tuple, laid out in columns aligned down the receipt, or a
    line of prose, wrapped to the paper. **Every one of these receipts needs at
    least one line of prose**, because a page of nothing but codes cannot be
    read by the person holding it. The first draft of this chapter printed
    tables with no sentence anywhere on them and nobody could tell what any of
    it was, which is a content problem and was not fixable by moving columns
    around.
    """
    # Columns line up within a block, not across the whole receipt. A string
    # row ends one block and starts the next, so a sensor reading under its own
    # heading does not stretch the columns of the log above it.
    blocks, current = [], []
    for row in rows:
        if isinstance(row, (tuple, list)):
            current.append(row)
        else:
            blocks.extend([current, [row]])
            current = []
    blocks.append(current)

    lines = [rule(), centre(title), rule(), ""]
    for block in blocks:
        widths = {}
        for row in block:
            if isinstance(row, (tuple, list)):
                for index, cell in enumerate(row):
                    widths[index] = max(widths.get(index, 0), len(str(cell)))
        for row in block:
            if not isinstance(row, (tuple, list)):
                lines.extend(wrap([row]) if row else [""])
                continue
            cells = [
                str(cell).ljust(widths[index])
                if index < len(row) - 1
                else str(cell)
                for index, cell in enumerate(row)
            ]
            lines.append(
                ("  " + (" " * COLUMN_GAP).join(cells)).rstrip()[:WIDTH]
            )
    # A note may be several paragraphs. The mark that says which kind of
    # paper this is has to be the last of them and standing on its own: the
    # junction's sheet tells the reader to look at the bottom for it, and a
    # mark wrapped into the middle of a paragraph is not at the bottom.
    if note:
        for paragraph in [note] if isinstance(note, str) else note:
            lines.extend([""] + wrap([paragraph]))
    lines.extend(["", rule()])
    return lines


def ending(scene, player, of=None):
    """The last receipt of a run.

    `of` is how many kinds of paper the chapter prints, and it turns the
    souvenir count from a score into a sentence: `PAPERS 06` says a player
    took six, `PAPERS 06 OF 12` says there were six they did not. Four
    characters, and the only thing on the last sheet that says the run could
    have gone differently.

    It is deliberately the whole count and not the most a single run can
    collect. The two are different -- signing and disputing are exclusive, so
    nobody reaches 12 -- and the honest-looking version is the wrong one: a
    reachable total reads as a score to complete, and these are twelve
    documents about one night, not a set.
    """
    lines = [rule(), centre("POCKET QUEST"), rule(), ""]
    lines.extend(scene["title"].split("\n"))
    lines.append("")
    lines.extend(wrap(scene["text"]))
    lines.extend(["", rule(LIGHT), signature(player)])
    footer = f"PAPERS   {len(player.inventory):02d}"
    if of:
        footer += f" OF {of:02d}"
    lines.append(footer)
    lines.extend([rule()])
    return lines
