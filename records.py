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
    01:58  the plan sends 017 to BAY 3 — before anybody is inside at all
    02:11  the player actually comes in
    02:12  the player passes the lens; the gate slip prints
    02:14  the plan has 016 leaving by the main exit, and the service doors
           shut — and, since nothing has been witnessed, the desk prints by
           itself to say so and nothing moves
    02:35  five minutes out, the doors print what the handover is for
    02:40  the handover. Every service door locks for good, and whoever is
           still inside is filed with the station
"""

import hardware
import receipts


def clock(minute):
    """Minutes since midnight, as the station writes them."""
    return f"{minute // 60:02d}:{minute % 60:02d}"


# History. These happened before the player arrived and they never move: the
# whole chapter turns on 01:55 having been written before 016 was inside.
PLAN_016 = 115        # 01:55  the plan sends 016 down BAY 1
# 01:58, and it used to be a minute before the player came in — 02:10 against a
# stamp of 02:11. That minute was the chapter's load-bearing proof and it was
# invisible: four of the five times on these sheets sat inside 02:08 to 02:11
# and looked like each other. Moved out to its own hour so the sheet reads the
# way it is meant to: **two of its three lines were written before anybody was
# inside the building, and the third is the only one that could have happened.**
PLAN_017 = 118        # 01:58  the plan sends 017 down BAY 3 — before anyone is in
IN_016 = 128          # 02:08  016 actually comes in
CROSSED_016 = 129     # 02:09  016 actually crosses the junction, into BAY 2
LEAVES_016 = 134      # 02:14  the plan has 016 leaving by the main exit
HANDOVER = 160        # 02:40  every service door locks for good
WRITTEN = 110         # 01:50  the night's doors are written down


# This slip prints when the player walks past the lens, not when the door
# opens, so that the last line on it is them, a moment ago. That is what makes
# it worth reading: the player checks it against the one thing they cannot be
# lied to about, which is what just happened to them — and against the clock on
# their own screen, which is why their own time is taken from the run and not
# written here.
#
# The lens gets **one** reading, and it is 016's. A second reading — the
# player's own crossing, a minute behind their stamp — reads as a rhythm rather
# than as evidence, and a 02:09 sitting in a pair is no longer a thing that
# happened once. The whole weight of act two is that 02:09 appears on the
# junction sheet as an order and here as an event, and that two documents of
# different kinds agree about one minute.
#
# `THE SPLIT BELOW` is the junction, named the way the player saw it rather
# than the way the station numbers it — `gate_02`'s prose has to show the
# corridor splitting before this word is allowed on paper, which is the rule at
# the top of this file and there is a test holding it.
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
            "SOMETHING CROSS THE SPLIT",
            "BELOW, AND NOTHING ELSE",
            "TONIGHT.",
            "",
            (clock(CROSSED_016),),
        ],
        # Which kind of paper this is, said outright. It used to be carried by
        # the lede alone — *this door prints what goes through it* against the
        # junction's *where this door sends things* — and a first reader went
        # straight past the difference, because it is a difference of grammar
        # between two sentences five receipts apart.
        note="EVERY LINE ON THIS SHEET HAPPENED.",
    )


# Future tense, and it says so. "BEFORE IT CAN HAPPEN" is the thesis of the
# chapter printed in five words: the paper is not describing the world, it is
# waiting for permission to change it.
# `TRAVELER`, once, here, and `ITEM 016` on the other nine. It is not a slip.
# This is the only piece of paper in the station about somebody leaving, and it
# is the only piece of paper in the station that calls them a person. Every
# other document files them the way it files a till roll — the same way the
# player's own footer numbers them `PLAYER 017`. Keep both halves; a test holds
# them.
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


# Printed by itself, when the clock goes past the time on the departure slip.
#
# The first mystery of the chapter is a departure dated later than now. This is
# that mystery closing, and it closes by saying nothing happened: the time
# arrives, the station prints, and all it has to report is that it is still
# waiting. A time on paper is not a thing that happens.
#
# The note is also the only fair warning the player gets, so it names the
# handover and says what the handover is for.
def pending(player):
    return receipts.record(
        "DEPARTURE DESK",
        [
            "ITEM 016 WAS DUE OUT BY THE",
            f"MAIN EXIT AT {clock(LEAVES_016)}.",
            "",
            ("STATUS", "AWAITING WITNESS"),
            "",
            "NO DOOR HAS MOVED.",
        ],
        note=f"THIS RECORD STANDS UNTIL THE HANDOVER, {clock(HANDOVER)}.",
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
            "ORDERS, NOT EVENTS.",
            "",
            # Sentences rather than a table. It was three columns under a
            # heading, and a reader's first reading of *016 to BAY 1, 016 to
            # BAY 2* is that 016 went to one and then the other — which is a
            # perfectly good reading, and it makes the whole puzzle invisible,
            # because there is nothing left to work out.
            # In time order, so the two lines written before anybody was in
            # the building sit together and the late one stands out.
            ("ITEM 016", "TO BAY 1,", f"AT {clock(PLAN_016)}"),
            (f"ITEM {player.number}", "TO BAY 3,", f"AT {clock(PLAN_017)}"),
            ("ITEM 016", "TO BAY 2,", f"AT {clock(CROSSED_016)}"),
            "",
            # The sentence that turns a list into a question. It says there is
            # something wrong on this sheet and does not say what.
            "ITEM 016 CANNOT HAVE GONE TO",
            "BOTH.",
        ],
        # The other half of the pair, and the sentence the whole chapter rests
        # on. It says the kind and not the answer: which of these three lines
        # did not happen is still the player's to work out, off their own line
        # first and then the lens.
        # The sheet that has to carry the vocabulary, because it is the
        # first place every one of these words is true at once: the player is
        # holding a second sheet that contradicts this one, this one is the
        # first station document with their own number on it, and both of the
        # numbers on it are people. All of this used to be on the welcome
        # card, read before any of it could mean anything.
        note=(
            "THE STATION ALSO PRINTS SHEETS OF WHAT DID HAPPEN, AND IT "
            "CANNOT TELL THE TWO APART. IT FILES PEOPLE AS ITEMS: 016 IS A "
            f"PERSON, AND SO ARE YOU. YOU ARE {player.number}. "
            "THE BOTTOM OF A SHEET SAYS WHICH KIND IT IS.",
            "THIS IS WHAT WAS ARRANGED. NOT ALL OF IT HAPPENED.",
        ),
    )


# The twelfth kind of paper, and the only one the player causes to exist.
#
# Act two is about reconciling two sheets and act three is about witnessing,
# and until this sheet existed the two were unconnected: the player worked out
# which order happened, and the only thing that changed was which door they
# guessed. The deduction had no input, no output and no paper. Now the station
# can be told, and what comes out has the player's number in the witness box.
#
# Why the station can print this at all, when `junction_log` says in its own
# words that it cannot tell the two kinds of sheet apart: it still cannot. This
# is an *arranged* sheet -- it carries the arranged mark at the bottom like any
# other, and every line on it is still an order -- with one line marked as
# having been seen, and a witness named for the marking. The station did not
# work anything out. Somebody told it, and it wrote down who.
#
# It is the first thing in the chapter the player signs, and it is true. The
# second thing they are asked to sign, upstairs at the terminal, is not. That
# the honest one comes first is the whole reason this sheet is worth printing.
def junction_reconciled(player):
    return receipts.record(
        "JUNCTION / RECONCILED",
        [
            f"ITEM {player.number} SAYS WHICH OF THESE THREE ORDERS HAPPENED.",
            "",
            # The same three lines as `junction_log`, in the same order and
            # the same words. A sheet that reworded them would be a second
            # document to compare rather than the first one answered, and the
            # player is meant to be able to lay the two side by side and see
            # that only the bottom block is new.
            ("ITEM 016", "TO BAY 1,", f"AT {clock(PLAN_016)}"),
            (f"ITEM {player.number}", "TO BAY 3,", f"AT {clock(PLAN_017)}"),
            ("ITEM 016", "TO BAY 2,", f"AT {clock(CROSSED_016)}"),
            "",
            # Prose and not a fourth column: a column would have to read
            # `SEEN` against `NOT SEEN`, and `  ITEM 016  BAY 2  02:09  SEEN`
            # is 34 characters on 32 of paper even with `TO ` taken out. Said
            # in words it also names the minute the player typed, which is the
            # sheet repeating their own answer back to them.
            f"A DOOR SAW {clock(CROSSED_016)}.",
            "NO DOOR SAW THE OTHER TWO.",
            "",
            # Its own block, so its width does not stretch the columns above.
            # `WITNESS 017` and not the `PLAYER 017 NAME` footer: that footer
            # is the run's signature and a station record may never carry it.
            # This is the station naming who told it something.
            ("WITNESS", player.number),
        ],
        # The arranged mark, unchanged and still at the bottom, because that is
        # what this sheet is. What follows it is the one sentence no other sheet
        # in the station can say.
        note=(
            "THIS IS WHAT WAS ARRANGED. ONE LINE OF IT HAPPENED. THE "
            "STATION COULD NOT TELL WHICH. A WITNESS DID.",
        ),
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
        # The same mark as the gate slip, because it is the same kind of
        # machine: a door that writes down what went through it. Two sheets
        # saying it the same way is how the player learns to tell the kinds
        # apart by eye.
        note="EVERY LINE ON THIS SHEET HAPPENED.",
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
            ("SIGNED", clock(player.when.get("signed", player.minute))),
        ],
        note="ONE WITHDRAWAL IS ALLOWED.",
    )


# What the station prints when it gives up a plan. The last line is the one
# that costs: cancelling one departure cancels the document it was written on.
#
# A player who signed and then came back gets the same sheet with two more
# rows on it, because the station has to carry both: a departure it recorded as
# confirmed, and the witness for it gone. One piece of paper holding a thing
# and its own retraction is the chapter's argument in four words.
def cancelled(player):
    rows = ["ITEM 016 DID NOT LEAVE AT", f"{clock(LEAVES_016)}.", ""]
    if player.has("signed"):
        rows += [("DEPARTURE", "CONFIRMED"), ("WITNESS", "WITHDRAWN"), ""]
    rows += [
        ("BAY 2", "RELEASED"),
        ("MAIN EXIT", "SHUT"),
        "",
        f"HANDOVER AT {clock(HANDOVER)} STANDS.",
    ]
    return receipts.record("PLAN CANCELLED", rows)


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
            ("TIME", "DOOR", "DOES"),
            (clock(PLAN_016), "BAY 1", "OPEN"),
            (clock(LEAVES_016), "MAIN EXIT", "OPEN"),
            (clock(LEAVES_016), "SERVICE", "SHUT"),
            (clock(HANDOVER), "EVERYTHING", "SHUT"),
        ],
        # Both sentences. The first says which kind of paper this is — the
        # master plan, written before the night it plans — and the second is
        # what act three turns on.
        note=(
            "THIS IS WHAT WAS ARRANGED. "
            "NOTHING CHANGES WITHOUT A WITNESS."
        ),
    )


# Five minutes out, from the same machine that wrote the schedule, in the same
# words. The player has read 02:40 on four documents by now; this is the one
# that says what it means for somebody standing inside. A deadline nobody is
# told about is not a deadline, it is a trap.
def handover_notice(player):
    return receipts.record(
        "NIGHT SHIFT / DOORS",
        [
            "FIVE MINUTES TO THE",
            "HANDOVER.",
            "",
            (clock(HANDOVER), "EVERYTHING", "SHUT"),
            "",
            "WHATEVER IS INSIDE IS FILED",
            "WITH THE STATION.",
        ],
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
            ("WITNESSED BY", "ITEM 015"),
        ],
        # Two numbers out of nowhere, in an optional room, and the inference
        # they support — *you are 015* — needed this sheet, the main exit's
        # log in another optional room, and the player noticing that
        # `NOTHING SINCE` means 015 never left. Three pieces and a leap, for
        # the only place in the chapter that says this has happened before.
        #
        # So the sheet says it. `ITEM 015` rather than `015`, too: everybody
        # else on the station's paper is an `ITEM`, and the witness column was
        # the one place a person appeared as a bare number.
        note=(
            "THEY CAME IN BEFORE YOU DID. "
            "ONE WENT OUT. THE WITNESS DID NOT."
        ),
    )


# The two blocks and three boxes every ending manifest now carries.
#
# Brief problem 3: a player finished the chapter not knowing what they had
# just done. The ending said what happened and never what it was instead of.
# A form is the station's own answer to that -- paperwork tells somebody that
# other outcomes existed by showing the boxes that were not ticked -- and it
# costs no new state at all: every answer here is read off a flag or a piece
# of paper the player is already holding.
#
# `LAST SHIFT.` goes above it on all three. It was only ever readable by a
# player who went to BAY 1 and looked under the schedule, which the reader's
# route never does, so the one line in the chapter that says *this has
# happened before* was optional. It is the last sheet of every run now, which
# is the one place it is certain to be read.


def last_shift():
    """014 and 015, exactly as the sheet in BAY 1 has it.

    Its own block, so its column widths cannot stretch the rows underneath:
    `WITNESSED BY` is twelve characters against `ITEM 016`'s eight, and the
    spacing of `  WITNESSED BY  017` is asserted character for character in
    the test suite.

    The sentence comes with it, in the words the BAY 1 sheet uses. Without it
    these two rows sit directly above the player's own in the same columns,
    and the only reading left is the parallel one -- *015 did what you are
    doing* -- which is the reading Q3 settles against: 014 left, and 015, the
    witness, was still inside at the handover. The table alone cannot say
    that, and the station is the last thing that would volunteer it.

    It is the whole of what travels. `THEY CAME IN BEFORE YOU DID.` stays on
    the BAY 1 sheet, where it is the station telling a player about their own
    position; on the last sheet of a run it would be the station being
    wistful, which it does not do.
    """
    return [
        "LAST SHIFT.",
        "",
        ("ITEM 014", "LEFT ALONE"),
        ("WITNESSED BY", "ITEM 015"),
        "",
        # Two rows and not one sentence of 34 characters: wrapped, it breaks
        # as `THE WITNESS DID / NOT.`, which drops the whole point of the
        # line onto a line of its own in the middle of a clause. Broken at
        # the full stop instead, where it was going to be read anyway.
        "ONE WENT OUT.",
        "THE WITNESS DID NOT.",
        "",
    ]


def boxes(player):
    """The three boxes, answered off the run.

    `WITHDRAWN` is its own answer and not a second `NO`: a player who signed
    and then came back and took it back did something the station has a word
    for, and it is not the same thing as never having signed.
    """
    if player.has("signed"):
        witnessed = "WITHDRAWN" if player.has("released") else "YES"
    else:
        witnessed = "NO"
    return [
        "",
        ("DEPARTURE WITNESSED", witnessed),
        # `disputed` and not `released`: the flag on the scene is set by
        # both ways into it, and taking a signature back is not disputing
        # the record. The box above is where a withdrawal is reported.
        ("DEPARTURE DISPUTED", "YES" if player.has("disputed") else "NO"),
        # The one box B1 can tick. A guesser reaches every ending and reads
        # NO here, having lost nothing they had before: this is the reader
        # being paid, not the guesser being charged.
        ("RECORD CORRECTED", "YES" if player.has("reconciled") else "NO"),
    ]


# The same document as the one above, one shift later, with the player's own
# number in it. The shift has to close with nothing in the station, so the
# manifest closes it — and the manifest is the last and worst use in this
# chapter of a record that describes something that did not happen. Both of
# them left at the handover. Neither of them left.
#
# The witness line is blank on purpose. Everything in the chapter needs a
# witness before it can happen, except this.
def filed(player):
    return receipts.record(
        "TRANSFER MANIFEST",
        [
            *last_shift(),
            "THIS SHIFT.",
            "",
            ("ITEM 016", "LEFT", clock(HANDOVER)),
            (f"ITEM {player.number}", "LEFT", clock(HANDOVER)),
            ("WITNESSED BY", "", "____"),
            *boxes(player),
            "",
            # No sentence added here on purpose. `NOTHING INSIDE.` is the
            # sting of this ending and the boxes above already say what was
            # and was not done; a line between the two would get read as the
            # station commenting, and this is the one ending where it has
            # nothing to say.
            "NOTHING INSIDE.",
        ],
    )


# The other two ways a shift can close. All three are the same document as the
# one in BAY 1, one shift later, which is the point: the player ends the chapter
# holding the object they found under a schedule in an optional room, with their
# own number in it.
#
# These used to be prose inside the last story receipt, which put three-digit
# numbers in prose — the one rule the chapter holds the narrator to — and left
# the together ending with no paperwork at all, though the design specifies it.
def out_alone(player):
    """Signed, and walked out of the door the signature opened.

    The two rows are `ITEM 014 LEFT ALONE / WITNESSED BY 015` happening again
    with the player in the witness column. Nothing is said about it.
    """
    rows = [
        *last_shift(),
        "THIS SHIFT.",
        "",
        ("ITEM 016", "LEFT ALONE"),
        ("WITNESSED BY", player.number),
        *boxes(player),
    ]
    if player.has("reconciled"):
        # This ending finally meaning something. You knew, it is on file that
        # you knew, and you signed anyway. A guesser gets the boxes and no
        # sentence, which is right: there is nothing to say to somebody the
        # station never heard from.
        #
        # The author's to reword. What it has to do is put the two signatures
        # in one sentence, in that order.
        rows.extend([
            "",
            f"ITEM {player.number} CORRECTED ONE RECORD AND SIGNED ANOTHER.",
        ])
    return receipts.record(
        "TRANSFER MANIFEST",
        rows,
        note=f"ITEM {player.number} WENT OUT AT {clock(player.minute)}.",
    )


def out_together(player):
    """The plan cancelled, and both of them out by a door nobody planned.

    The same time on both lines, which no record in this chapter has managed
    before: every other one is a time something was arranged for.
    """
    rows = [
        *last_shift(),
        "THIS SHIFT.",
        "",
        ("ITEM 016", "OUT", clock(player.minute)),
        (f"ITEM {player.number}", "OUT", clock(player.minute)),
        *boxes(player),
        "",
        "NO DEPARTURE WAS WITNESSED.",
    ]
    if player.has("reconciled"):
        # The mirror of the sentence on the alone manifest, and the reason
        # both are worth printing: the same reader, the same reading, and the
        # chapter's two answers to what it is for. Also the author's to
        # reword.
        rows.append(
            # Two readings of the same route, and the sheet has to pick the
            # one that happened. `WOULD NOT SIGN` was printed for everybody,
            # including the player who signed, walked back, and took it back
            # -- who did sign, and whose own witness slip says so.
            f"ITEM {player.number} CORRECTED ONE RECORD, SIGNED ANOTHER, "
            "AND TOOK IT BACK."
            if player.has("signed")
            else f"ITEM {player.number} CORRECTED ONE RECORD AND WOULD NOT "
            "SIGN ANOTHER."
        )
    return receipts.record(
        "TRANSFER MANIFEST",
        rows,
    )


ALL = [
    ("the glass gate, as you come in", gate_log),
    ("the departure desk", departure_desk),
    ("the junction", junction_log),
    ("the junction, once somebody has told it", junction_reconciled),
    ("the main exit's log", exit_log),
    ("the service door in BAY 2", service_lock),
    ("the schedule on the wall in BAY 1", door_schedule),
    ("an old manifest, under it", old_manifest),
    ("the desk, when the departure's own time goes by", pending),
    ("the doors, five minutes out", handover_notice),
    ("the manifest the handover files", filed),
    ("the manifest after walking out alone", out_alone),
    ("the manifest after walking out together", out_together),
]


class Nobody:
    """A stand-in run, so the sheets can be printed and read on their own.

    Everything on this page that a record asks a player for. It is a class
    rather than four keyword arguments because the records are written against
    the game's `Player`, and this is the list of what that means — which is
    short, and is the point: a record may ask the run for a number or a time,
    and nothing else.
    """

    number = "017"
    came_in = 131      # 02:11, the minute a player who wastes none is stamped in
    minute = 149       # 02:29, somewhere in act three
    coins = 3
    inventory = ()

    def has(self, thing):
        return False


if __name__ == "__main__":
    printer, _ = hardware.get_hardware()
    for name, build in ALL:
        print(f"  [{name}]")
        printer.print_lines(build(Nobody()))
