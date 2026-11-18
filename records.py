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

Nothing on a record may refer to anything the player has not already seen with
their own eyes. The lens is on the wall and it blinks as they pass it; the bays
are three doors with numbers painted on them. A receipt can only talk about
things the room has already shown.

And every rule the player has to learn is taught on their own line first,
because what happened to them is the only evidence they cannot be misled about.
The gate slip is believable because its last entry is them, a moment ago. The
junction sheet is caught lying because it claims to have sent *them* down a bay
they have never been in.

Times:

    01:50  the night's doors are written down, before the night happens
    01:55  the plan sends 016 to BAY 1 — before 016 is even inside
    02:08  016 actually comes in
    02:09  016 actually crosses the junction, into BAY 2, off the plan
    02:10  the plan sends 017 to BAY 3 — before 017 is inside either
    02:11  the player actually comes in
    02:12  the player passes the lens; the gate slip prints
    02:14  the plan has 016 leaving by the main exit, and the service doors shut
    02:40  the handover. Every service door locks for good
"""

import hardware
import receipts


def clock(minute):
    """Minutes since midnight, as the station writes them."""
    return f"{minute // 60:02d}:{minute % 60:02d}"


# History. These happened before the player arrived and they never move: the
# whole chapter turns on 01:55 having been written before 016 was inside.
PLAN_016 = 115        # 01:55  the plan sends 016 down BAY 1
IN_016 = 128          # 02:08  016 actually comes in
CROSSED_016 = 129     # 02:09  016 actually crosses the junction, into BAY 2
LEAVES_016 = 134      # 02:14  the plan has 016 leaving by the main exit
HANDOVER = 160        # 02:40  every service door locks for good
WRITTEN = 110         # 01:50  the night's doors are written down


# This slip prints when the player walks past the lens, not when the door
# opens, so that the last line on it is them, a moment ago. That is what makes
# it worth reading: the player checks it against the one thing they cannot be
# lied to about, which is what just happened to them — and against the clock on
# their own screen, which is why these two times are taken from the run and not
# written here.
#
# It establishes what kind of document this is, and no more than that. The lens
# timed a crossing at 02:09; it did not say who crossed. Act two ends with a
# hypothesis and a reason to go and look, not with a proof.
def gate_log(player):
    return receipts.record(
        "GLASS GATE",
        [
            "THIS DOOR PRINTS WHAT GOES",
            "THROUGH IT.",
            "",
            ("ITEM 016", "CAME IN", clock(IN_016)),
            (f"ITEM {player.number}", "CAME IN", clock(player.came_in)),
            "",
            "THE LENS PAST THIS DOOR SAW",
            "SOMETHING GO BY.",
            "",
            (clock(CROSSED_016),),
            (clock(player.came_in + 1),),
        ],
    )


# Future tense, and it says so. "BEFORE IT CAN HAPPEN" is the thesis of the
# chapter printed in five words: the paper is not describing the world, it is
# waiting for permission to change it.
def departure_desk(player):
    return receipts.record(
        "DEPARTURE DESK",
        [
            "TRAVELER 016 LEAVES BY THE",
            f"MAIN EXIT AT {clock(LEAVES_016)}.",
            "",
            "THIS NEEDS A WITNESS BEFORE",
            "IT CAN HAPPEN.",
            "",
            ("WITNESS", "____"),
        ],
    )


# The lede is the trick, and the last line is the proof.
#
# The player's own line says the junction sent them down BAY 3 a minute before
# they came in through the gate, and they have not been down any bay at all;
# they are standing here reading this. **The player catches the machine being
# wrong about them**, firsthand, with no backstory and nothing taken on trust.
#
# Only then are 016's two lines sortable. 01:55 was written before 016 was
# inside, the same impossibility the player just found on their own line. 02:09
# is the one the lens also saw.
#
# This sheet prints *after* the beat that says the player is standing at three
# doors and has not gone through any of them. An action first, then the paper to
# check it against; the other order and the lie goes unnoticed.
def junction_log(player):
    return receipts.record(
        "THE JUNCTION",
        [
            "WHERE THIS DOOR SENDS THINGS.",
            "",
            (clock(PLAN_016), "ITEM 016", "BAY 1"),
            (clock(CROSSED_016), "ITEM 016", "BAY 2"),
            (clock(player.came_in - 1), f"ITEM {player.number}", "BAY 3"),
        ],
    )


# On the door the plan would have sent everybody out through. The last line is
# somebody else, last night — nobody has left this way since.
def exit_log(player):
    return receipts.record(
        "MAIN EXIT",
        [
            "THIS DOOR PRINTS WHAT GOES",
            "THROUGH IT.",
            "",
            ("ITEM 014", "WENT OUT", "01:12"),
            "",
            "NOTHING SINCE.",
        ],
    )


# Printed the moment the player signs. The number on it is their own, and it is
# what a withdrawal has to be made in the name of.
def witness(player):
    return receipts.record(
        "WITNESS",
        [
            f"ITEM {player.number} SAYS ITEM 016",
            f"LEFT BY THE MAIN EXIT AT",
            f"{clock(LEAVES_016)}.",
            "",
            ("WITNESS", player.number),
            ("SIGNED", clock(player.minute)),
        ],
        note="ONE WITHDRAWAL IS ALLOWED.",
    )


# What the station prints when it gives up a plan. The last line is the one
# that costs: cancelling one departure cancels the document it was written on.
def cancelled(player):
    return receipts.record(
        "PLAN CANCELLED",
        [
            f"ITEM 016 DID NOT LEAVE AT",
            f"{clock(LEAVES_016)}.",
            "",
            ("BAY 2", "RELEASED"),
            ("MAIN EXIT", "SHUT"),
            "",
            f"HANDOVER AT {clock(HANDOVER)} STANDS.",
        ],
    )


def service_lock(player):
    return receipts.record(
        "SERVICE DOOR / BAY 2",
        [
            "THIS DOOR IS HELD SHUT FROM",
            "THE DEPARTURE DESK.",
            "",
            ("LOCK", "H-27"),
        ],
        note=f"EVERY SERVICE DOOR LOCKS AT THE HANDOVER, {clock(HANDOVER)}.",
    )


# On the wall in BAY 1, which is where the plan sent 016 and where a player who
# believed the plan ends up. The time it was written is the whole fiction in
# three words: the doors of the night were decided before the night.
def door_schedule(player):
    return receipts.record(
        "NIGHT SHIFT / DOORS",
        [
            f"WRITTEN AT {clock(WRITTEN)}.",
            "",
            (clock(PLAN_016), "BAY 1", "OPEN"),
            (clock(LEAVES_016), "MAIN EXIT", "OPEN"),
            (clock(LEAVES_016), "SERVICE", "SHUT"),
            (clock(HANDOVER), "EVERYTHING", "SHUT"),
        ],
        note="NOTHING CHANGES WITHOUT A WITNESS.",
    )


# Under the schedule, in BAY 1. Three lines, and the only place in the chapter
# that says this has happened before — and that the witness was whoever came in
# next.
def old_manifest(player):
    return receipts.record(
        "TRANSFER MANIFEST",
        [
            "LAST SHIFT.",
            "",
            ("ITEM 014", "LEFT ALONE"),
            ("WITNESSED BY", "015"),
        ],
    )


ALL = [
    ("the glass gate, as you come in", gate_log),
    ("the departure desk", departure_desk),
    ("the junction", junction_log),
    ("the main exit's log", exit_log),
    ("the service door in BAY 2", service_lock),
    ("the schedule on the wall in BAY 1", door_schedule),
    ("an old manifest, under it", old_manifest),
]


if __name__ == "__main__":
    # A stand-in run, so the sheets can be printed and read on their own.
    sample = type("Sample", (), {"number": "017", "came_in": 131})()
    printer, _ = hardware.get_hardware()
    for name, build in ALL:
        print(f"  [{name}]")
        printer.print_lines(build(sample))
