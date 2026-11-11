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

# The letters printed beside the choices. They are what the player types, so
# they have to agree with hardware.Keyboard.LETTERS. Kept here as well, so that
# this file still has no idea a keyboard exists.
LETTERS = "ABCDEFGH"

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
    """Who this run belongs to. The number is the machine's, the name is theirs."""
    return f"PLAYER {player.number} {player.name}".rstrip()


def _status(player):
    return [
        f"HP       {(HEART + ' ') * player.hp}".rstrip(),
        f"COINS    {player.coins:02d}",
    ]


def story(scene, player, choices):
    """A STORY receipt: a scene, the player's state, and what they can do."""
    lines = [rule(), centre("POCKET QUEST"), rule(), ""]
    lines.extend(scene["title"].split("\n"))
    lines.append("")
    lines.extend(wrap(scene["text"]))
    lines.append("")
    lines.extend(_status(player))

    if choices:
        lines.extend(["", "WHAT DO YOU DO?", ""])
        for letter, choice in zip(LETTERS, choices):
            lines.append(f"[{letter}] {choice['label']}")

    lines.extend(["", rule(LIGHT), signature(player), rule()])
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


def ending(scene, player):
    """The last receipt of a run."""
    lines = [rule(), centre("POCKET QUEST"), rule(), ""]
    lines.extend(scene["title"].split("\n"))
    lines.append("")
    lines.extend(wrap(scene["text"]))
    lines.extend(["", rule(LIGHT), signature(player)])
    lines.append(f"ITEMS    {len(player.inventory):02d}")
    lines.extend([rule()])
    return lines
