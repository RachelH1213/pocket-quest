"""The station's own paper.

Step one of the chapter in `docs/DESIGN-016.md`: the records, before any scene
exists to hand them out. The puzzle in act two is read off two of these, so they
get printed and read on real paper before a line of the story is written.

    python3 records.py      # to the terminal, or to the printer if one is there

The first draft of these was unreadable — four separate code schemes, no prose
anywhere, and the whole puzzle resting on 02:07 against 02:09, which in a
monospace font is almost the same shape. Three rules came out of that:

1. **Every receipt says at least one thing in plain words.** A real receipt tells
   you what it is. A page of codes does not.
2. **One code scheme, not four.** The passage numbers are gone. People are 016
   and 017, places are BAY 1 to BAY 3, and the only code left is the lock, H-27,
   which has to be typed.
3. **The difference the puzzle turns on has to be visible from across a room.**
   The plan now says 01:55 where 016 actually crossed at 02:09. Different hour,
   different digits, impossible to mistake for each other.

The two sentences that carry the whole chapter are the ledes on the two receipts
the player compares. The gate prints what passed through it. The junction prints
where it sends things. One is a record and one is an order, and the player can
read which is which.

Times:

    01:50  the night's doors are written down, before the night happens
    01:55  the plan sends 016 to BAY 1
    02:08  016 actually comes in
    02:09  016 actually crosses the junction, into BAY 2, off the plan
    02:11  the player comes in; the gate prints
    02:14  the plan has 016 leaving by the main exit, and the service doors shut
    02:40  the handover. Every service door locks for good
"""

import hardware
import receipts

# ITEM, not TRAVELER. Every machine in the station but one still uses the word
# it was built with; the departure desk is the only terminal that faces people
# and the only one anyone relabelled. Noticing that two receipts disagree about
# what you are is how a player reaches the bottom of this story without being
# told it.
GATE_LOG = receipts.record(
    "GLASS GATE",
    [
        "THIS DOOR PRINTS WHAT GOES",
        "THROUGH IT.",
        "",
        ("ITEM 016", "CAME IN", "02:08"),
        ("ITEM 017", "CAME IN", "02:11"),
        "",
        "THE SENSOR PAST THIS DOOR SAW",
        "SOMETHING CROSS THE JUNCTION",
        "AT 02:09.",
    ],
)

# The lede is the whole trick. This machine does not say what went down which
# bay; it says where it *sends* things. Both lines below are orders, and one of
# them was given thirteen minutes before 016 was even inside.
JUNCTION_LOG = receipts.record(
    "THE JUNCTION",
    [
        "WHERE THIS DOOR SENDS THINGS.",
        "",
        ("01:55", "ITEM 016", "BAY 1"),
        ("02:09", "ITEM 016", "BAY 2"),
        ("02:10", "ITEM 017", "BAY 3"),
    ],
)

# Future tense, and it says so. "BEFORE IT CAN HAPPEN" is the thesis of the
# chapter printed in five words: the paper is not describing the world, it is
# waiting for permission to change it.
DEPARTURE_DESK = receipts.record(
    "DEPARTURE DESK",
    [
        "TRAVELER 016 LEAVES BY THE",
        "MAIN EXIT AT 02:14.",
        "",
        "THIS NEEDS A WITNESS BEFORE",
        "IT CAN HAPPEN.",
        "",
        ("WITNESS", "____"),
    ],
)

SERVICE_LOCK = receipts.record(
    "SERVICE DOOR / BAY 2",
    [
        "THIS DOOR IS HELD SHUT FROM",
        "THE DEPARTURE DESK.",
        "",
        ("LOCK", "H-27"),
    ],
    note="EVERY SERVICE DOOR LOCKS AT THE HANDOVER, 02:40.",
)

# On the wall in BAY 1, which is where the plan sent 016 and where a player who
# believed the plan ends up. "WRITTEN AT 01:50" is the whole fiction in three
# words: the doors of the night were decided before the night.
DOOR_SCHEDULE = receipts.record(
    "NIGHT SHIFT / DOORS",
    [
        "WRITTEN AT 01:50.",
        "",
        ("01:55", "BAY 1", "OPEN"),
        ("02:14", "MAIN EXIT", "OPEN"),
        ("02:14", "SERVICE", "SHUT"),
        ("02:40", "EVERYTHING", "SHUT"),
    ],
    note="NOTHING CHANGES WITHOUT A WITNESS.",
)

# Under the schedule, in BAY 1. Three lines, and the only place in the chapter
# that says this has happened before — and that the witness was whoever came in
# next.
OLD_MANIFEST = receipts.record(
    "TRANSFER MANIFEST",
    [
        "LAST SHIFT.",
        "",
        ("ITEM 014", "LEFT ALONE"),
        ("WITNESSED BY", "015"),
    ],
)

ALL = [
    ("the glass gate, as you come in", GATE_LOG),
    ("the departure desk", DEPARTURE_DESK),
    ("the junction", JUNCTION_LOG),
    ("the service door in BAY 2", SERVICE_LOCK),
    ("the schedule on the wall in BAY 1", DOOR_SCHEDULE),
    ("an old manifest, under it", OLD_MANIFEST),
]


if __name__ == "__main__":
    printer, _ = hardware.get_hardware()
    for name, lines in ALL:
        print(f"  [{name}]")
        printer.print_lines(lines)
