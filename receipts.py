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

WIDTH = 32  # characters per line on 58mm paper

# The footer is "PLAYER 017 " and then whatever the player typed, and it is on
# the bottom of every receipt in the run. What is left over after the number is
# all the name there is room for.
NAME_WIDTH = WIDTH - len("PLAYER 000 ")

# The letters printed beside the choices. They are what the player types, so
# they have to agree with hardware.Keyboard.LETTERS. Kept here as well, so that
# this file still has no idea a keyboard exists.
#
# There have to be more of these than the longest menu in the game. The longest
# one is not written in the chapter at all: the reprint desk builds its menu
# out of whatever the player is holding, plus a way out, so it is as long as
# the number of things there are to hold. Eight letters ran out at eight pieces
# of paper and the way out was the entry that fell off the end, which left the
# reprint desk a room a well-read player could not leave.
LETTERS = "ABCDEFGHIJKLMN"

HEAVY = "="
LIGHT = "-"
HEART = "*"


def wrap(lines):
    """Fit lines to the paper, breaking on words.

    How text meets paper is this file's job, not the narrator's. A model asked
    to count characters gets it wrong — 33, 34, 35 against a 32 character
    width — while a blank line the author left for spacing is kept as it is.
    """
    out = []
    for line in lines:
        if not line.strip():
            out.append("")
        else:
            out.extend(textwrap.wrap(line, width=WIDTH) or [""])
    return out


def centre(text):
    return text.center(WIDTH).rstrip()


def rule(char=HEAVY):
    return char * WIDTH


def signature(player):
    """Who this run belongs to. The number is the machine's, the name is theirs.

    Cut to the paper. Somebody will type a sentence into the name field, and a
    footer that overflows wraps onto a second line under a rule, on every
    receipt, for the whole run.
    """
    return f"PLAYER {player.number} {player.name[:NAME_WIDTH]}".rstrip()


def story(scene, player, choices):
    """A STORY receipt: a scene, the player's state, and what they can do."""
    lines = [rule(), centre("POCKET QUEST"), rule(), ""]
    lines.extend(scene["title"].split("\n"))
    lines.append("")
    lines.extend(wrap(scene["text"]))

    if choices:
        lines.extend(["", "WHAT DO YOU DO?", ""])
        for position, choice in enumerate(choices):
            # The choice knows its own letter; falling back on position is for
            # the handful of menus built on the spot, like the welcome card.
            letter = choice.get("letter") or LETTERS[position]
            lines.append(f"[{letter}] {choice['label']}")

    lines.extend(["", rule(LIGHT), signature(player), rule()])
    return lines


def again(scene, player, choices):
    """A short slip for a room the player has walked back into.

    The room's own receipt is already on their desk, and paper does not
    update: a second copy of a scene nobody has changed fails the test the
    whole chapter is typeset against — *would the player still want to be
    holding this ten minutes from now?*

    What can change is what they can do. So when that changes they get the new
    menu and nothing else, under light rules rather than heavy ones, so that a
    slip is visibly not a page.
    """
    lines = [rule(LIGHT), scene["title"].split("\n")[-1], "", "WHAT YOU CAN DO NOW", ""]
    for position, choice in enumerate(choices):
        letter = choice.get("letter") or LETTERS[position]
        lines.append(f"[{letter}] {choice['label']}")
    lines.extend(["", signature(player), rule(LIGHT)])
    return lines


DEFAULT_ART = ["/\\", "/  \\", "/____\\"]


def item(item_data, number):
    """An ITEM receipt. This piece of paper is the object."""
    lines = [
        rule(),
        centre(f"ITEM {number:02d}"),
        rule(),
        "",
    ]
    lines.extend(centre(row) for row in item_data.get("art", DEFAULT_ART))
    lines.extend([
        "",
        centre(item_data["name"]),
        centre(item_data["rarity"]),
        "",
        centre("DO NOT LOSE THIS."),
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
    if note:
        lines.extend([""] + wrap([note]))
    lines.extend(["", rule()])
    return lines


def ending(scene, player):
    """The last receipt of a run."""
    lines = [rule(), centre("POCKET QUEST"), rule(), ""]
    lines.extend(scene["title"].split("\n"))
    lines.append("")
    lines.extend(wrap(scene["text"]))
    lines.extend(["", rule(LIGHT), signature(player)])
    lines.append(f"PAPERS   {len(player.inventory):02d}")
    lines.extend([rule()])
    return lines
