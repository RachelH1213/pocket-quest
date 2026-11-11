"""The station's own paper.

Step one of the chapter in `docs/DESIGN-016.md`: the records, before any scene
exists to hand them out. The puzzle in act two is read off two of these, so they
are worth printing and reading on real paper before a line of the story is
written.

    python3 records.py            # to the terminal, or to the printer if one is there

Times, and the reason they are these times:

    01:50  the night's door schedule is issued — before the night happens
    02:07  planned: S-1 opens. 016 is planned down it, towards the main exit
    02:08  016 actually comes in through the glass gate
    02:09  016 actually crosses the junction, into S-2, off the plan
    02:11  the player comes in; the gate prints its local log
    02:14  planned: main exit opens, service locks. 016's slot
    02:40  handover: the shift ends and the service doors lock for good

By the time the player reaches the desk it is past 02:14 and the machine is
still `AWAITING WITNESS`. The time on the paper has gone by and the world has
not caught up, because the paper is the cause and nobody has authorised it yet.
"""

import hardware
import receipts

# The gate's own log. It prints when the second sensor behind the door trips,
# so both readings on it have already happened: this is the only piece of paper
# in the chapter that records events rather than intentions.
#
# 02:07 in the junction log is before 016 was even inside, so it cannot have
# happened. That rules S-1 out. But "not impossible" is not "occurred" — the
# 02:14 departure is also later than 02:08 and is still only a plan. The sensor
# line is what makes S-2 an event: something crossed the junction at 02:09, and
# 02:09 appears once.
GATE_LOG = receipts.record(
    "GLASS GATE / LOCAL LOG",
    [
        ("G-083", "02:08", "016", "IN"),
        ("G-084", "02:11", "017", "IN"),
        "",
        "JUNCTION SENSOR",
        ("02:09", "CROSSED"),
    ],
)

# What the machine asks the player to witness. Printed at 02:11, dated 02:14.
DEPARTURE_DESK = receipts.record(
    "DEPARTURE DESK",
    [
        ("TRAVELER", "016"),
        ("GATE LOG", "G-083"),
        ("LEFT VIA", "GLASS GATE"),
        ("TIME", "02:14"),
        "",
        ("STATUS", "AWAITING WITNESS"),
    ],
)

# Two of these lines are 016, in the same typeface, because to the machine a
# corridor it planned and a corridor somebody walked down are the same kind of
# fact. G-084 is the player's own passage, which is the other way to get this
# wrong.
JUNCTION_LOG = receipts.record(
    "JUNCTION LOG",
    [
        ("02:07", "G-083", "S-1"),
        ("02:09", "G-083", "S-2"),
        ("02:10", "G-084", "S-3"),
    ],
)

SERVICE_LOCK = receipts.record(
    "SERVICE DOOR",
    [
        ("BAY", "S-2"),
        ("LOCK", "H-27"),
        ("HELD BY", "DEPARTURE DESK"),
    ],
    note="RELEASE AT DEPARTURE DESK",
)

# On the wall in S-1, which is the bay a player reaches by believing the plan.
# ISSUED 01:50 is the whole fiction in one line: the doors were decided before
# the night they belong to.
DOOR_SCHEDULE = receipts.record(
    "NIGHT SHIFT / DOOR SCHEDULE",
    [
        ("02:07", "S-1", "OPEN"),
        ("02:14", "MAIN EXIT", "OPEN"),
        ("02:14", "SERVICE", "LOCK"),
        ("02:40", "HANDOVER", "ALL LOCK"),
    ],
    issued="01:50",
    note="CHANGES REQUIRE A WITNESS",
)

ALL = [
    ("the gate's local log", GATE_LOG),
    ("the departure desk slip", DEPARTURE_DESK),
    ("the junction log", JUNCTION_LOG),
    ("the service door receipt", SERVICE_LOCK),
    ("the night's door schedule", DOOR_SCHEDULE),
]


if __name__ == "__main__":
    printer, _ = hardware.get_hardware()
    for name, lines in ALL:
        print(f"  [{name}]")
        printer.print_lines(lines)
