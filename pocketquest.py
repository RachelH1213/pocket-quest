"""Pocket Quest — the game.

Milestone 3: a branching game state, no AI anywhere in it.

Nothing in this file knows whether it is talking to a thermal printer or a
terminal. It asks hardware.py for a printer and some buttons and gets on with
the game.

Chapter 01 is a draft. It extends the world set out in the concept document —
the machine that should not be running, the red light, the glass key, the glass
door — and it is the author's to rewrite.
"""

import os

import hardware
import language
import receipts
import records
import screen

# The narrator is opt-in. Off, the game is exactly the chapter as written and
# answers instantly; on, scenes marked `narrate` are offered to the model first.
#     POCKETQUEST_NARRATOR=on python3 pocketquest.py
NARRATOR_ON = os.environ.get("POCKETQUEST_NARRATOR") == "on"
NARRATOR_ATTEMPTS = 3

# ---------------------------------------------------------------- the world

# Everything the player can end up holding, in one dictionary, because to the
# player they are all the same kind of thing: paper. They differ in how they are
# typeset, which is what `form` picks.
#
#   item    a boxed receipt with a code on it, the station handing you an object
#   hand    mixed case, indented, signed — paper a person wrote
#   record  one of the station's own documents, from records.py
#
# **A sheet's `name` is the words printed across the top of it**, and nothing
# else. It is what the screen announces while the thing is coming out and what
# the reprint desk lists, so a player who has lost a page looks down a menu and
# finds the words they were reading an hour ago.
#
# All eleven disagreed until 2026-12-02. The sheet headed `NIGHT SHIFT / DOORS`
# was called `THE NIGHT'S DOOR SCHEDULE` in the menu, `GLASS GATE` was `THE
# GATE SLIP`, `PLAN CANCELLED` was `THE CANCELLED PLAN` — eleven out of eleven,
# so somebody at the reprint desk had to translate every line of it. The
# headings could not move: `GLASS GATE` and `DEPARTURE DESK` are the machine
# saying which door or desk spoke, which is most of what a record is for. So
# the names moved.
#
# `docs/DESIGN-016.md` still calls them the gate slip and the door schedule,
# which is what they are in English. This is what they are on paper.
PAPERS = {
    "note_016": {
        "form": "hand",
        "name": "016'S NOTE",
        "lines": [
            "You finally fell asleep.",
            "I left you the dry socks.",
            "",
            "I'll check the red light.",
            "Meet me there when you wake.",
            "",
            # `It squeaks.` was here, and it was a sound the station never
            # made. Its payoff used to be two rooms away — the glass gate's
            # own sound was *somebody drags a foot across the floor and
            # stops* — and `f5a9b86` made that the machine, for good reasons,
            # and left the setup standing with nothing to arrive. A planted
            # sound that never comes is worse than no sound: a first player
            # spends the chapter listening for it. Struck 2026-12-02.
            # What the strap is *for* was in the design and in no sentence a
            # player could read. Everything it does later leans on this: the
            # thin line dragged across the shelter floor, the strap flat under
            # the service door, the strap going in sideways and taking the
            # weight, and `release_01` saying the sole is still split — which
            # was a sentence about a fact the player had never been told.
            "Your strap is still holding",
            "my shoe together.",
        ],
        "signature": "016",
    },
    "glass_key": {
        "form": "item",
        "name": "THE GLASS KEY",
        "rarity": "016 LEFT IT FOR YOU",
        "code": "GK-194",
        # Triangular, like the opening in the door it opens.
        "art": ["/\\", "/ o \\", "/_____\\"],
    },
    "gate_slip": {"form": "record", "name": "GLASS GATE", "record": "gate_log"},
    "desk_slip": {
        "form": "record",
        "name": "DEPARTURE DESK",
        "record": "departure_desk",
    },
    "junction_sheet": {
        "form": "record",
        "name": "THE JUNCTION",
        "record": "junction_log",
    },
    # The only sheet in the chapter the player causes to exist, and the only
    # one with their number in a witness box. See `records.junction_reconciled`
    # for why the station can print it at all.
    "reconciled": {
        "form": "record",
        "name": "JUNCTION / RECONCILED",
        "record": "junction_reconciled",
    },
    "exit_log": {"form": "record", "name": "MAIN EXIT", "record": "exit_log"},
    "schedule": {
        "form": "record",
        "name": "NIGHT SHIFT / DOORS",
        "record": "door_schedule",
    },
    "manifest": {
        "form": "record",
        "name": "TRANSFER MANIFEST",
        "record": "old_manifest",
    },
    "witness_slip": {"form": "record", "name": "WITNESS", "record": "witness"},
    "cancelled": {
        "form": "record",
        "name": "PLAN CANCELLED",
        "record": "cancelled",
    },
    "lock_receipt": {
        "form": "record",
        "name": "SERVICE DOOR / BAY 2",
        "record": "service_lock",
    },
}

# The welcome card, printed before anything else. The screen says a card is
# coming; the card says the rest. Nobody is told how this works on the screen,
# because the lesson is that the paper is where you look.
#
# The card's own words moved to `language.py` on 2026-12-06, under `what the
# card says`. It is the game speaking in its own voice rather than the
# chapter speaking, which is that file's remit, and it has to exist in both
# languages -- it is the first paper of every run and a Chinese player was
# reading it in English. What stays here is the reasoning, which is about
# this chapter and would be read by nobody over there:
#
# Four things, and only four, because a player cannot hold ten. This card
# grew to forty lines over one afternoon: every time somebody did not
# understand something, the explanation was added here, where it is read
# before any of it means anything. Forty lines of rules in front of a
# ten-line first scene is a manual, and a game that needs a manual has moved
# its own work onto the player.
#
# Everything else now arrives where it is first true, and each of those
# places is a test:
#   coins, and keeping paper  -> the first object you pocket
#   two kinds of paper, which
#   kind a sheet is, ITEM,
#   and that 017 is you       -> the junction's sheet, which is the first
#                                time two sheets in hand disagree and the
#                                first time the station files the player
#   why somebody has to sign  -> the desk, which is where it is asked

PLACES = {
    "shelter": {"name": "THE SHELTER", "at": (0, 0), "links": ["gate"]},
    "gate": {"name": "THE GLASS GATE", "at": (1, 0), "links": ["desk"]},
    "desk": {"name": "THE RED LIGHT", "at": (1, 1), "links": ["exit", "junction"]},
    "exit": {"name": "THE MAIN EXIT", "at": (2, 1), "links": []},
    "junction": {"name": "THE JUNCTION", "at": (1, 2), "links": ["bay1", "bay2", "bay3"]},
    "bay1": {"name": "BAY 1", "at": (0, 3), "links": []},
    "bay2": {"name": "BAY 2", "at": (1, 3), "links": ["outside"]},
    "bay3": {"name": "BAY 3", "at": (2, 3), "links": []},
    # The far side of the service door. The together ending stood in `exit`
    # until 2026-12-05, so the screen said `YOU ARE IN THE MAIN EXIT` over a
    # receipt about wet grass and the back of the station -- and in this game
    # the paper is the authority, so it was the screen that was wrong.
    #
    # Linked rather than left loose, which is a design choice and not a
    # drawing one. The link makes a `? ? ?` hang under `BAY 2` from the
    # moment the player stands at the grille, so the map says *that door
    # leads somewhere* while they can still act on it. That is the method and
    # not the answer: it does not say the door opens, or who would have to be
    # under it, or how. Review 01's complaint was that a cold player did not
    # know what the chapter was for, and this is the cheapest honest answer
    # to it -- the station's own map, admitting there is an outside.
    # Named in the station's vocabulary and not the story's. `THE MAIN EXIT`
    # is the other way out, `RELEASE THE SERVICE DOOR` is the button, and the
    # sheet on the door is headed `SERVICE DOOR / BAY 2`, so this is what the
    # station would have called it -- and the two ways out now sit on the map
    # as a pair, the one that was planned and the one that was not. The scene
    # that happens here is still titled `OUTSIDE`: the panel is the station
    # talking and the paper is the story, and they do not have to agree about
    # what to call a place. `OUTSIDE` as the node's own name also made the
    # panel read `YOU ARE IN OUTSIDE`.
    "outside": {"name": "THE SERVICE EXIT", "at": (1, 4), "links": []},
}

SCENES = {
    "shelter_01": {
        "place": "shelter",
        # No number. It was `CHAPTER 01` over two lines until 2026-12-05, and
        # the number was doing two wrong things at once. It promised a
        # chapter 02 that does not exist and is not planned. And it sat, on
        # paper, above a manifest headed `THIS SHIFT.` with `LAST SHIFT.`
        # printed directly above that -- so the first sheet of the run called
        # this the first and the last sheet said it was not. A player checks
        # that kind of thing once, finds it wrong, and stops trusting the
        # paper, which in this game is the whole interface.
        #
        # What replaces it is the station's own unit. It is one shift. The
        # station has had others. The next one is not built.
        "title": "THE LOST SIGNAL",
        "text": [
            "Rain all night, and now it",
            "has stopped.",
            "",
            "The sleeping bag beside you",
            "is empty and cold. There are",
            "wet footprints at the way",
            "out, and one of them drags a",
            "thin line behind it.",
            "",
            "Paper under your cup.",
        ],
        "choices": [
            {
                "label": "READ THE PAPER",
                "take": "note_016",
                "unless": "note_016",
            },
            {"label": "SEARCH THE SHELTER", "goto": "shelter_02"},
            {"label": "FOLLOW THE FOOTPRINTS", "goto": "gate_01"},
        ],
    },
    "shelter_02": {
        "place": "shelter",
        "title": "UNDER THE BENCH",
        "text": [
            "Dry socks, folded. And",
            "behind them, pushed back",
            "against the wall where you",
            "would have to look for it,",
            "a key cut out of glass.",
            "",
            "It is the shape of a",
            "triangle.",
        ],
        "choices": [
            {
                "label": "TAKE THE KEY",
                "take": "glass_key",
                "unless": "glass_key",
            },
            {
                # The tag on the gate says SPARE KEY: SHELTER BENCH, so there
                # is one. A player who threw the first receipt away would
                # otherwise be standing at a door they cannot open and cannot
                # walk away from.
                #
                # A coin, like every other copy in the station. It was free
                # and unlimited, which printed a full item receipt every time
                # somebody walked back through the shelter — the first
                # playtest took eight — while the reprint desk charged for the
                # identical service on paper that says DO NOT LOSE THIS.
                "label": "TAKE ANOTHER COPY (1 COIN)",
                "reprint": "glass_key",
                "requires": "glass_key",
            },
            {"label": "FOLLOW THE FOOTPRINTS", "goto": "gate_01"},
            # The one thing in this chapter that could be lost for good. The
            # paper under the cup is 016's note, it is the only writing by a
            # person in the whole run, and it is what gives act one a goal --
            # *meet me at the red light*. Searching the bench before reading
            # it left no way back to it: the room's other two doors are the
            # key and the way out. A player who looked under the bench first
            # played the rest of the chapter with no idea why they were going
            # anywhere, and the screen's goal line quietly fell back to
            # `FIND 016`, which is a sentence about a stranger.
            #
            # Last on the menu even though it is a way back, which is not
            # this chapter's habit: appending moves no letter, so every
            # scripted route in the suite still plays. It costs the minute
            # that every other walk costs.
            {"label": "BACK TO THE CUP", "goto": "shelter_01"},
        ],
    },
    "gate_01": {
        "place": "gate",
        "title": "THE GLASS GATE",
        "text": [
            "The red light is behind the",
            "door, blinking, and the door",
            "has no handle. There is only",
            "a small triangular opening.",
            "",
            "A tag hangs beside it:",
            "SPARE KEY: SHELTER BENCH.",
            "",
            # Not a person. 016 is two rooms past this door by now and
            # nobody else is in the station, and the gate slip the player is
            # about to tear off says nothing else crossed the split tonight.
            # Letting it be somebody meant a third person standing in the one
            # stretch of corridor the player walks down thirty seconds later,
            # which turns a vague contradiction into one they can check.
            #
            # So it is the machine, and it is the same machine they find in
            # BAY 3 in act three: the gear that works the main exit, still
            # turning, with nothing to move. Heard in act one, seen in act
            # three, and it is the chapter's own sentence said as a sound.
            "On the other side something",
            "heavy turns over, and keeps",
            "turning.",
        ],
        "choices": [
            {
                "label": "USE THE GLASS KEY",
                "goto": "gate_02",
                "requires": "glass_key",
                # Typing the code is how the player learns that paper works
                # doors here. The answer is on the item receipt in their hand.
                "ask": "glass_key",
            },
            # Above the way back, because it is the thing to do and the way
            # back is the way back. Only for somebody who has not got the key
            # — the player who walked the footprints before searching the
            # bench, and who used to arrive at the third page of the chapter
            # in a full-page room with one option on it: go back. A page is a
            # lot of paper for a room nothing can be done in, and it read as a
            # dead end thirty seconds into a first run.
            #
            # It costs nothing and it teaches the one thing this room is for:
            # the hole is a shape, and something in the shelter is that shape.
            {
                "label": "TRY THE OPENING",
                "says": "nothing you have is that shape.",
                "unless": "glass_key",
            },
            {"label": "GO BACK TO THE SHELTER", "goto": "shelter_02"},
        ],
    },
    "gate_02": {
        "place": "gate",
        "title": "THROUGH THE DOOR",
        "text": [
            "The door swings and stays",
            "open behind you.",
            "",
            # `It blinks once as you pass it.` and no more, until 2026-12-02.
            # The slip two rooms later calls this thing as a witness — *the
            # lens past this door saw something cross the split below* — and
            # a blink is not a sentence about watching. The reader had to
            # supply that it is a sensor and that it is aimed down the
            # corridor, which is the one place it has to be aimed for the
            # slip to corroborate the junction sheet.
            #
            # It may not look as though it recorded the player: it blinked at
            # them, and what it reports is crossings of the split, which they
            # have not reached. One reading on that slip, 016's, is REVIEW-01
            # item 1.
            "A lens the size of a coin is",
            "set into the wall. It blinks",
            "once as you pass it, and goes",
            "on watching the way down.",
            "",
            # The slip the next choice tears off says THE SPLIT BELOW. A
            # record may not name anything the player has not seen, so the
            # room has to show them the corridor splitting first, in their own
            # words, before the paper is allowed the noun.
            "Below, where the corridor",
            "splits, something starts",
            "printing.",
        ],
        # The action first, then the paper: the slip's last entry is the player,
        # a moment ago, and that is the only reason to believe any of it. The
        # machine prints it; tearing it off is the player's own move.
        "gate": True,  # this is where the station stamps the player in
        "choices": [
            {
                "label": "TEAR OFF THE SLIP",
                "take": "gate_slip",
                "unless": "gate_slip",
            },
            {"label": "GO ON TO THE RED LIGHT", "goto": "desk_01"},
        ],
    },
    "desk_01": {
        "place": "desk",
        "title": "UNDER THE RED LIGHT",
        # The last two lines are new. This room offers `GO TO THE MAIN EXIT`
        # and `GO DOWN TO THE JUNCTION`, and said nothing about either of
        # them being there: seven letters under four lines of prose, five of
        # the letters going somewhere the room had not mentioned. The rule
        # `records.py` holds the station's paper to — nothing may name what
        # the player has not seen — applies to a menu as well.
        "text": [
            "A terminal, and the red light",
            "on top of it turning.",
            "",
            "It prints without being",
            "asked.",
            "",
            "Stairs go down from here.",
            "The main exit is along the",
            "wall to your right.",
        ],
        "choices": [
            # Not `TEAR OFF THE SLIP`: that is the gate's label, two rooms
            # back, and both receipts stay on the player's desk for the rest
            # of the run saying `[A] TEAR OFF THE SLIP` about different pieces
            # of paper. This one is grounded in the line above it — the
            # terminal prints without being asked — and it does not name the
            # departure before the player has read it.
            {
                "label": "TEAR OFF WHAT IT PRINTED",
                "take": "desk_slip",
                "unless": "desk_slip",
            },
            {"label": "GO TO THE MAIN EXIT", "goto": "exit_01"},
            {"label": "GO DOWN TO THE JUNCTION", "goto": "junction_01"},
            # Every other label in the chapter is something to do. This one
            # read as weather, and it is the door to act three: a player who
            # takes it for scene-setting never finds the only two endings they
            # can choose.
            {"label": "STEP UP TO THE TERMINAL", "goto": "desk_02"},
            # Not behind a condition. The whole job of this desk is to stop
            # a lost piece of paper ending a run, so it may not be the thing
            # that was missed: it used to want the departure slip, which a
            # player who had walked past both slips did not have.
            {"label": "REPRINT SOMETHING (1 COIN)", "goto": "reprint_01"},
            # Three later questions are answered off the gate slip, the slip
            # is optional, and until this existed everything upstream of the
            # red light was one way: a player who walked past it could not go
            # back for it, and the reprint desk only copies what you already
            # hold. Walking back costs a minute, like all walking.
            #
            # Only for a player who has not got the slip, which is the only
            # player it was ever for. There is nothing else up there. The
            # trade is that somebody holding the slip has no way back to a
            # room the map still draws, against one fewer thing to read at
            # the busiest menu in the chapter — and this was the busiest by a
            # long way: seven options, which is where the first player to
            # read it cold said it stopped being a room and became a form.
            {
                "label": "BACK UP TO THE GLASS GATE",
                "goto": "gate_02",
                "unless": "gate_slip",
            },
        ],
    },
    "desk_02": {
        "place": "desk",
        "title": "THE WITNESS TERMINAL",
        # The consequences are in the scene, not on a slip the player might
        # not have taken: a condition that can change while they are standing
        # here cannot gate a choice, because the letters were printed on the
        # receipt in their hand before any of it changed.
        # The receipt may not describe a button that is not on the menu: the
        # player keeps the paper, and the paper is the menu. DISPUTE needs the
        # lock number, so it is only on the sheet of someone holding it.
        # Rewritten in plain words 2026-12-02. This is the page the whole
        # chapter is decided on, and it used to say `opens your exit, and
        # shuts every service door` and leave the player to work out that one
        # of those doors is the one 016 is behind. The first player to read
        # the chapter cold signed, then took it back, which is what somebody
        # with no idea what either button does would do.
        #
        # What is said outright now: that the departure has not happened,
        # that the station will not write it down until somebody says it did,
        # that the player is the only candidate, and what each button costs.
        # What is still not said is which line on the junction sheet is the
        # false one. The prose carries no time, because the one rule this
        # chapter holds the narrator to it holds the author to as well.
        "text": [
            "The cursor has not moved",
            "since you got here.",
            "",
            "The station's plan says 016",
            "leaves by the main exit",
            "tonight. No door has moved.",
            "It does not count as having",
            "happened until somebody",
            "signs for it, and you are",
            "the only other person in",
            "here.",
            "",
            "CONFIRM 016 HAS LEFT:",
            "your way out opens, and",
            "every service door shuts",
            "for good. The door 016 is",
            "behind is one of them.",
            "",
            "Nothing in this station",
            "changes without a witness.",
        ],
        # Most specific first. Once the plan is cancelled there is nothing
        # on this screen left to witness, and what the terminal is for is the
        # door — which is the only way back for a player whose release was
        # spent on an empty corridor.
        "text_if": [
            {
                # `found_016` and not just `released`: this is the card that
                # describes the release button, and the release button is only
                # on the menu of somebody who has stood at that door. A player
                # who disputed the record without ever going below got this
                # page, read a button it had, pressed it, and was carried to
                # 016's door from the terminal -- which is the one thing B3b
                # exists to stop. The variant below is theirs.
                "requires": ["released", "found_016"],
                "text": [
                    "The cursor has not moved",
                    "since you got here.",
                    "",
                    "PLAN CANCELLED. There is",
                    "nothing on this screen",
                    "waiting for a witness now.",
                    "",
                    "RELEASE THE SERVICE DOOR:",
                    "it holds up for a moment",
                    "and no longer. Somebody has",
                    "to be under it on the other",
                    "side, or it comes down on an",
                    "empty corridor.",
                ],
            },
            {
                # Cancelled, and has never been below. Nothing on this page
                # names the release, because that player cannot press it: the
                # receipt is the menu, and a menu may not list a button that
                # is not there. What it does instead is say where the station
                # is still open, which is the only thing they need.
                "requires": "released",
                "text": [
                    "The cursor has not moved",
                    "since you got here.",
                    "",
                    "PLAN CANCELLED. There is",
                    "nothing on this screen",
                    "waiting for a witness now.",
                    "",
                    "Whatever is still open in",
                    "this station is below this",
                    "floor. The junction down",
                    "there lists the doors. You",
                    "have not been down to read",
                    "it.",
                ],
            },
            {
                "requires": "lock_receipt",
                "text": [
                    "The cursor has not moved",
                    "since you got here.",
                    "",
                    "The station's plan says 016",
                    "leaves by the main exit",
                    "tonight. No door has moved.",
                    "It does not count as having",
                    "happened until somebody",
                    "signs for it, and you are",
                    "the only other person in",
                    "here.",
                    "",
                    "CONFIRM 016 HAS LEFT:",
                    "your way out opens, and",
                    "every service door shuts",
                    "for good. The door 016 is",
                    "behind is one of them.",
                    "",
                    "DISPUTE THE RECORD:",
                    "the departure is cancelled.",
                    "Your own way out was",
                    "written on the same sheet,",
                    "so it goes with it, and the",
                    "only way left is the one",
                    "nobody has been down.",
                    "",
                    "Nothing in this station",
                    "changes without a witness.",
                ],
            },
        ],
        "choices": [
            {
                "label": "SIGN IT: 016 HAS LEFT",
                "goto": "signed_01",
                # There is nothing left to sign once the plan is gone, and
                # the witness slip says one withdrawal is allowed. This is
                # what makes that true.
                "unless": "released",
            },
            {
                # Two answers, off two separate pieces of paper, which is the
                # point: the chapter ends with the player stating the evidence
                # they reasoned from.
                "label": "DISPUTE IT",
                "requires": "lock_receipt",
                "asks": [
                    {
                        "prompt": "WHEN DID 016 COME IN",
                        "hint": "the gate slip printed it",
                        "answer": "02:08",
                    },
                    {
                        "prompt": "SERVICE LOCK NUMBER",
                        "hint": "the door in BAY 2 printed it",
                        "answer": "H-27",
                    },
                ],
                "goto": "disputed_01",
                # Its own flag, because `released` cannot tell these two
                # apart: `disputed_01` is also where `TAKE IT BACK` goes, and
                # the last sheet was printing DEPARTURE DISPUTED YES for a
                # player who never pressed this -- they signed and withdrew,
                # which the station has a different word for.
                "flag": "disputed",
                # A cancelled plan cannot be cancelled again. Without this the
                # terminal would reprint PLAN CANCELLED for a plan that went
                # five minutes ago — which was the only way back from a
                # wasted release, by accident.
                "unless": "released",
            },
            # Above `GO BACK`, because once the plan is cancelled this is the
            # only thing this terminal is still for, and a menu reading
            # `[A] GO BACK / [B] RELEASE THE SERVICE DOOR` puts the way out of
            # the room above the way out of the station. It used to be last so
            # that no letter above it moved, which stopped being a reason when
            # letters closed up.
            #
            # The release holds the door for a moment and no longer; if nobody
            # was under it, the walk back to say so is the whole price.
            # Both want `found_016`, like the same pair in `disputed_01`:
            # the release is a door held up for whoever is under it, and
            # standing at that door is how a player learns there is anybody
            # to hold it up for. Without it, `release_empty` was a lift from
            # the terminal straight down to 016, and the junction -- the whole
            # middle of the chapter -- could be walked past.
            {
                "label": "RELEASE THE SERVICE DOOR",
                "goto": "release_01",
                "requires": ["released", "found_016", "told_016"],
            },
            {
                "label": "RELEASE THE SERVICE DOOR",
                "goto": "release_empty",
                "requires": ["released", "found_016"],
                "unless": "told_016",
            },
            # And what is left for a player who cancelled the departure
            # without ever going down. `desk_01` has the stairs too, so this
            # saves a step rather than opening a way; it is here because the
            # page above now tells them the station is open below, and a page
            # that says go down over a menu that does not is the same fault
            # in the other direction.
            {
                "label": "GO DOWN AND FIND 016",
                "goto": "junction_01",
                "requires": "released",
                "unless": "found_016",
            },
            {"label": "GO BACK", "goto": "desk_01"},
        ],
    },
    "reprint_01": {
        "place": "desk",
        "title": "THE REPRINT DESK",
        "text": [
            "A slot, a coin tray, and a",
            "line of type:",
            "",
            "   ONE COIN, ONE COPY.",
            "",
            "It will print any sheet the",
            "station has filed.",
        ],
        "choices_from": "inventory",
    },
    "signed_01": {
        "place": "desk",
        "title": "YOU SIGN",
        "text": [
            "Somewhere below, a door",
            "comes down. You hear it a",
            "moment later.",
            "",
            "The main exit is open. It is",
            "the only thing in this",
            "station that is.",
        ],
        "flag": "signed",
        "choices": [
            {
                "label": "TAKE THE WITNESS SLIP",
                "take": "witness_slip",
                "unless": "witness_slip",
            },
            {
                "label": "TAKE IT BACK",
                "asks": [
                    {
                        "prompt": "WITNESS NUMBER",
                        "hint": "it is on the slip you just signed",
                        # `{number}` is filled in with the player's own, now
                        # that every run has its own. It was `017`, which was
                        # the only number a player could be; the second
                        # visitor at a showcase is 018 and would have been
                        # told the station did not know their own number.
                        "answer": "{number}",
                    },
                    {
                        "prompt": "WHEN DID 016 COME IN",
                        "hint": "the gate printed it",
                        "answer": "02:08",
                    },
                ],
                "goto": "disputed_01",
            },
            {"label": "WALK OUT", "goto": "ending_alone"},
        ],
    },
    "disputed_01": {
        "place": "desk",
        "title": "CANCELLED",
        "text": [
            "The terminal prints, stops,",
            "and prints again.",
            "",
            "Below you, one door lets go.",
            "Behind you, the main exit",
            "rolls shut.",
            "",
            "There is one way out of this",
            "station now and nobody has",
            "been down it.",
        ],
        "flag": "released",
        "choices": [
            {
                "label": "TAKE THE CANCELLED PLAN",
                "take": "cancelled",
                "unless": "cancelled",
            },
            # Both of these presuppose knowing which door to go down to, so
            # both now want `found_016`. `told_016` implies it -- the only
            # places it is set are the grille and the room behind it -- but
            # saying so is what makes the menu readable without tracing
            # flags backwards through three scenes.
            {
                "label": "GO DOWN FOR 016",
                "goto": "release_01",
                "requires": ["found_016", "told_016"],
            },
            {
                "label": "GO DOWN FOR 016",
                "goto": "release_empty",
                "requires": "found_016",
                "unless": "told_016",
            },
            # And this is the one for a player who cancelled the plan without
            # ever having been below. It does not shut anything: the junction
            # always leads to BAY 2. It only makes them open the door
            # themselves, like everybody who got here the other way.
            #
            # Last, so no letter above it moves and every scripted route in
            # the test suite still plays. A player who has been below never
            # sees this one, and a player who has not never sees the two
            # above, so the menu is the same length either way.
            {
                "label": "GO DOWN AND FIND 016",
                "goto": "junction_01",
                "unless": "found_016",
            },
        ],
    },
    "release_empty": {
        "place": "bay2",
        "title": "BAY 2",
        "text": [
            "The door is up. Nobody is",
            "holding it, because nobody",
            "was told to.",
            "",
            "It comes down again while",
            "you are still walking.",
            "",
            "016 is on the other side of",
            "it, saying your number.",
        ],
        "choices": [
            {"label": "TELL THEM THE PLAN", "flag": "told_016", "goto": "bay2_01"},
        ],
    },
    "release_01": {
        "place": "bay2",
        "title": "BAY 2",
        "text": [
            "The door is up a hand's",
            "width and 016 is under it,",
            "lifting.",
            "",
            "The yellow strap goes in",
            "sideways and takes the",
            "weight.",
            "",
            "They are slower than you.",
            "The sole of that shoe is",
            "still split.",
        ],
        # From the moment the strap takes the weight there are two people
        # walking, and the handover has to know that if it arrives.
        "flag": "together",
        "choices": [
            {"label": "GO, BOTH OF YOU", "goto": "walk_01"},
        ],
    },
    "walk_01": {
        "place": "bay2",
        # Not narrated, though it was. Two reasons, and either is enough.
        #
        # The design's test is whether anything later points back at a scene,
        # and three things point back at this one: the strap in the door, the
        # split sole, and 016's own account of why they went where the station
        # told them to.
        #
        # And `harness.NUMBERS` rejects any three-digit number, which is how
        # everybody in this station is named. So the one scene where 016
        # explains themselves was the one scene the model could rewrite, and
        # the harness forbade it from naming 016 while it did — any reply that
        # passed was a reply with 016 taken out of their own explanation.
        "title": "THE SERVICE CORRIDOR",
        "text": [
            # `as if something is keeping up` was here, and it asked the
            # reader to work out what was keeping up with what. The picture is
            # the point and the picture is plain: a pool of light that moves
            # with them and leaves nothing behind it.
            "Nobody has been down here",
            "tonight. The lights come on",
            "a section at a time, just",
            "ahead of you, and go out",
            "again behind.",
            "",
            "016 says the station printed",
            "a number and they went where",
            "it said. They say it like it",
            "was a stupid thing to do.",
            "",
            "There is a door at the end.",
        ],
        "choices": [
            {"label": "OPEN IT", "goto": "ending_together"},
        ],
    },
    "ending_together": {
        "place": "outside",
        "title": "OUTSIDE",
        "record": "out_together",
        "text": [
            "The door gives onto wet",
            "grass and the back of the",
            "station.",
            "",
            "016 sits down on the step",
            "and unties your strap and",
            "hands it back.",
            "",
            # Not the handover bell. The handover is 02:40 and a player
            # still inside at 02:40 is filed with the station, so this ending
            # can only ever happen before the bell — the shortest route
            # reaches it at 02:21, and that number is on the screen and on the
            # manifest this ending hands over.
            "Behind you something closes,",
            "far inside, and the station",
            "goes quiet.",
            "",
            "   END OF THE SHIFT",
        ],
        "ending": True,
    },
    "ending_alone": {
        "place": "exit",
        "title": "YOU WALK OUT",
        "record": "out_alone",
        "text": [
            "The main exit is wide and",
            "open, and nine steps long.",
            "",
            "The forest is where you left",
            "it.",
            "",
            # The one thing this ending did not say. A player who read the
            # chapter got the sting from the paper -- a service door came
            # down, 016 was behind it -- and a player who signed without ever
            # going below got `the station finishes its paperwork` and walked
            # out of a story they had not noticed they were in.
            #
            # What it observes is the first receipt of the run, not the note:
            # `shelter_01` tells everybody about the footprints and the one
            # that drags a thin line, and the note only explains it. So the
            # words come back here, and the reader who is holding sheet one
            # can hold them side by side. The narrator sees it; the station
            # claims nothing, which is the rule this chapter holds it to.
            #
            # The author's to reword. What it has to do is repeat that phrase
            # and say nothing about what it means.
            "One set of prints goes out",
            "across the wet ground. Yours.",
            "",
            "Nothing out here drags a thin",
            "line behind it.",
            "",
            "Behind you the station",
            "finishes its paperwork.",
            "",
            "   END OF THE SHIFT",
        ],
        "ending": True,
    },
    # The one ending nobody picks. The clock reaches the handover, every door
    # in the station goes where the schedule said it would at 02:40, and
    # whoever is standing between them is filed. It is reached from any scene
    # in the chapter, so it borrows the place it happens in rather than
    # declaring one — the marker on the map must not teleport at the bell.
    "ending_filed": {
        "place": "desk",
        "title": "THE HANDOVER",
        "record": "filed",
        "text": [
            "The bell goes somewhere above",
            "you, once.",
            "",
            "Every door in the station",
            "moves at the same time, and",
            "all of them move the same",
            "way. Then nothing moves at",
            "all.",
            "",
            "Somewhere behind you the",
            "printer starts, and it is a",
            "long one.",
            "",
            "   END OF THE SHIFT",
        ],
        # Said differently when there are two of you, because the whole price
        # of disputing the record is that it leaves somebody else in here too.
        "text_if": {
            "requires": "together",
            "text": [
                "The bell goes above you,",
                "once.",
                "",
                "016 has your arm. Every door",
                "in the station moves at the",
                "same time, and all of them",
                "move the same way.",
                "",
                "Then the printer starts,",
                "somewhere behind you both,",
                "and it is a long one.",
                "",
                "   END OF THE SHIFT",
            ],
        },
        "ending": True,
    },
    "exit_01": {
        "place": "exit",
        "title": "THE MAIN EXIT",
        # Shut, and it has to be. Four documents say so — the terminal offers
        # to open it, the witness slip is what opens it, `disputed_01` has it
        # roll shut again, and the night's schedule has it opening at 02:14,
        # which is the minute the departure desk prints NO DOOR HAS MOVED.
        # It stood open here for one room and that made the signature, which
        # is the whole of act three, open a door that was already open.
        #
        # No handle, like the glass gate: in this station a door is opened by
        # paperwork or not at all, which is the chapter's own argument said as
        # a piece of ironmongery. Written by the assistant, 2026-12-02, and
        # the author's to say again in her own words.
        "text": [
            "A wide door, shut, with the",
            "forest on the other side of",
            "it and no handle on this",
            "one.",
            "",
            "A printed notice is screwed",
            "to the frame:",
            "",
            "   SERVICE DOORS LOCK",
            "   AT THE HANDOVER",
            "",
            "The door keeps its own log.",
        ],
        "choices": [
            {"label": "TAKE THE LOG", "take": "exit_log", "unless": "exit_log"},
            {"label": "GO BACK TO THE RED LIGHT", "goto": "desk_01"},
        ],
    },
    "junction_01": {
        "place": "junction",
        "title": "THE JUNCTION",
        # The load-bearing line is the last one. The sheet is about to claim
        # the player went down BAY 3, and they will only catch it if they have
        # just been told, in those words, that they have not been down any of
        # them. The author should rewrite everything here except that.
        "text": [
            # `where it split` ties the two names for this place together, and
            # nothing did. The gate slip's lens reading says something crossed
            # `THE SPLIT BELOW` at 02:09 and this sheet says 016 was sent to
            # BAY 2 at 02:09 — an event and an order agreeing, which is the
            # whole of act two's corroboration. It only works if the player
            # knows the split and the junction are one place, and this room is
            # where they can be told: they have walked down from the split to
            # here, so both words are now theirs.
            "The corridor opens out where",
            "it split, and three doors",
            "face you, each with a number",
            "painted on it.",
            "",
            "BAY 1. BAY 2. BAY 3.",
            "",
            "All three are shut. You have",
            "not been through any of them.",
            "",
            "A keypad, and one line of",
            "type above it: OPEN WHICH?",
            "",
            # Grounds the new choice. Without a line in the room saying this
            # machine takes corrections, TELL THE JUNCTION WHICH ORDER
            # HAPPENED is a menu entry with nothing behind it, and the one
            # thing the chapter cannot afford is a button a player cannot see
            # the reason for. On the keypad itself and not on a second object:
            # the slot below is already spoken for by the sheet.
            #
            # The author's to rewrite. What it has to do is two things -- say
            # that the junction accepts a correction, and say that a
            # correction is signed -- because the second is what makes the
            # sheet that comes out mean anything.
            #
            # The cost, stated: it puts two more lines between *you have not
            # been through any of them* and the sheet that says otherwise.
            # They were never adjacent -- the keypad has always sat between
            # them -- and the alternative was putting this after the sheet,
            # which would take the chapter's load-bearing line off the bottom
            # of the room.
            "Smaller, under the keys:",
            "CORRECTIONS NEED A WITNESS.",
            "",
            # Last, and after the line above it, because the sheet hanging
            # here is about to claim the player went down BAY 3 and the only
            # thing that catches it is having just read that they have not
            # been through any of these doors.
            "Paper hangs out of the slot",
            "below it, already printed.",
        ],
        "choices": [
            # First, so it is the thing a player reaches for before they guess
            # a bay. This is step three of the chapter's own order: the room
            # says where they are standing, and *then* the sheet says
            # otherwise, in the same words, while they are standing there.
            {
                "label": "TEAR OFF THE SHEET",
                "take": "junction_sheet",
                "unless": "junction_sheet",
            },
            {
                "label": "TYPE A BAY NUMBER",
                "prompt": "OPEN WHICH BAY",
                "hint": "bay 1, bay 2 or bay 3",
                "routes": {
                    "BAY 1": "bay1_01", "1": "bay1_01",
                    "BAY 2": "bay2_01", "2": "bay2_01",
                    "BAY 3": "bay3_01", "3": "bay3_01",
                },
            },
            {"label": "GO BACK UP TO THE RED LIGHT", "goto": "desk_01"},
            # Last on the menu on purpose, which breaks this chapter's habit
            # of putting the way back last. A scene's menu is settled on the
            # way in, so this cannot be gated on holding the junction sheet --
            # it would not appear until the player had left and come back --
            # and it is therefore shown to everybody. Appending it means no
            # existing letter moves: a first visit reads A tear, B keypad,
            # C back, D this; a return reads A keypad, B back, C this. Move it
            # up after the showcase, when rewriting scripted routes is cheap.
            #
            # Guessable in three tries, since the sheet lists three orders,
            # and that is accepted: the player who needs three tries is not
            # the guesser -- the guesser uses the keypad and never presses
            # this -- it is the reader who struggled. Tries are free,
            # unlimited and unrecorded, like every other question here.
            {
                "label": "TELL THE JUNCTION WHICH ORDER HAPPENED",
                "asks": [
                    {
                        "prompt": "WHICH ORDER HAPPENED",
                        # Both halves of the method in one line: the orders are
                        # told apart by their times, and the way to know which
                        # one happened is that a door wrote it down too.
                        "hint": "the time on it. a door saw it too.",
                        "answer": "02:09",
                    },
                ],
                "take": "reconciled",
                "unless": "reconciled",
            },
        ],
    },
    "bay1_01": {
        "place": "bay1",
        "title": "BAY 1",
        "text": [
            # `till rolls` is what the trade calls them and not what a
            # player reading English as a second language calls them, in the
            # room that holds the most important document in the chapter.
            "A store room. Boxes of",
            "receipt paper, most of them",
            "empty.",
            "",
            "Taped to the wall, a sheet",
            "listing every door in the",
            "station and when it opens.",
            "",
            # The time was spelled out — `ten to two` — to keep digits out of
            # prose, and that left the player converting it to 01:50 to match
            # the sheet they are about to take. The sheet says `WRITTEN AT
            # 01:50` across the top of itself. The prose only has to say that
            # it came first.
            "It was printed before any of",
            "tonight happened.",
            "",
            "Something older is pinned",
            "under it.",
        ],
        "choices": [
            {
                "label": "TAKE THE SCHEDULE",
                "take": "schedule",
                "unless": "schedule",
            },
            {
                "label": "TAKE THE OLD ONE",
                "take": "manifest",
                "unless": "manifest",
            },
            {"label": "BACK TO THE JUNCTION", "goto": "junction_01"},
        ],
    },
    "bay3_01": {
        "place": "bay3",
        # Open to the narrator. Nothing later in the chapter points back at
        # this room, so there is nothing here the model can take away by
        # rewording it. That is the whole test for whether a scene may be
        # narrated: not how atmospheric it is, but whether anything depends on
        # it.
        "narrate": True,
        "title": "BAY 3",
        "text": [
            "The gear that works the main",
            "exit, still turning, with",
            "nothing to move.",
            "",
            "Nobody has walked down here",
            "tonight. The dust says so.",
        ],
        "choices": [
            {"label": "BACK TO THE JUNCTION", "goto": "junction_01"},
        ],
    },
    "bay2_01": {
        "place": "bay2",
        # Set by walking in, which is the only way to know which door 016 is
        # behind. `GO DOWN FOR 016` at the terminal presupposes exactly that,
        # and until 2026-12-05 it was offered to people who had never been
        # below: `SIGN IT` and `TAKE IT BACK` carry no condition between them,
        # so a player could sign, withdraw, press GO DOWN, and be standing in
        # front of 016 having never seen the junction, never torn off its
        # sheet, never held it against the gate's, and never opened a door.
        # The whole of act two -- which is the whole of the chapter -- was
        # skippable, and the ending printed all the same.
        #
        # `told_016` is the wrong condition for this. It is also set by
        # `release_empty`, and it means *they are expecting you*, not *you
        # know where they are*.
        "flag": "found_016",
        "title": "BAY 2",
        "text": [
            "A grille across the corridor,",
            "and behind it, standing, 016.",
            "",
            "\"Did you get my note?\"",
            "",
            "Your yellow strap is under",
            "the door, flattened. It did",
            "not stop it coming down.",
        ],
        "choices": [
            # `ASK WHAT HAPPENED` for as long as it was the only question
            # here, and REVIEW-01 read it exactly as it was written: *I asked
            # a person a question and the machine answered with a lock
            # specification.* The answer comes off the door — it printed a
            # receipt when 016 came through and it is still on this side of
            # the grille — so the label names the door, and the one below
            # that names nobody is 016 talking. Two questions, two sources,
            # and the difference between them is the chapter.
            {
                "label": "ASK THE DOOR WHAT HAPPENED",
                "take": "lock_receipt",
                "unless": "lock_receipt",
            },
            # The desk can only hold the lock open for a moment, so somebody
            # has to be on this side of the door when it goes. Saying so is
            # free, costs one line of dialogue, and decides act three.
            {
                "label": "TELL THEM YOU WILL BE BACK",
                "flag": "told_016",
                "unless": "told_016",
            },
            # The door answers the first question and 016 answers this one,
            # and that difference is the chapter. Below the door's question
            # because the door is what the room shows them first; ungated,
            # because the answer reads on its own and a player who presses it
            # first has still asked a person.
            #
            # It is here rather than in `walk_01` because `walk_01` only
            # happens in the together ending: 016's account of what the
            # station did to them was in the one scene a player who walks out
            # alone never sees, which made the chapter's load-bearing exchange
            # a reward for having already understood it.
            {"label": "ASK WHY THEY CAME DOWN HERE", "goto": "bay2_02"},
            {"label": "GO BACK UP", "goto": "junction_01"},
        ],
    },
    "bay2_02": {
        "place": "bay2",
        "title": "THROUGH THE GRILLE",
        # REVIEW-01's draft, kept as it was written. No number in it, and the
        # sentence the whole chapter rests on is said by the person it happened
        # to, in the room where the player asked for it.
        "text": [
            "\"It read out a number and a",
            "door and a time. I thought",
            "it was telling me the way",
            "out.\"",
            "",
            "They are not looking at the",
            "grille. They are looking at",
            "the strap under it.",
        ],
        "choices": [
            # Here as well as at the grille, so that hearing them out does not
            # cost the walk back to say the one thing act three needs.
            {
                "label": "TELL THEM YOU WILL BE BACK",
                "flag": "told_016",
                "unless": "told_016",
            },
            {"label": "GO BACK UP", "goto": "junction_01"},
        ],
    },
}

START = "shelter_01"

# 02:08, in minutes since midnight, which is also the minute 016 came in
# through the gate on the other side of the forest. Walking costs a minute, and
# the shortest way through act one is three of them — bench, footprints, door —
# so a player who wastes none is stamped in at 02:11, the time the chapter was
# designed around. Anyone slower shifts all of their
# own times with them, which is the whole reason these are printed from the
# clock instead of written down.
START_MINUTE = 128

# The two times the station announces by itself. The clock has been in the
# corner of the screen since the first move; these are the proof that it is
# live, because a printed time goes by and paper comes out of the machine
# without the player having touched anything.
#
# They are also what makes the handover a deadline instead of a trap. 02:14
# teaches that the clock crosses times on paper and the paper answers, and
# 02:35 says in plain words what being inside at 02:40 costs.
#
# The last item is what makes an announcement false. These are written in
# advance and fire on the clock, so one can arrive after the thing it reports
# has already been settled: signing at 02:13 brought a door down and opened
# the main exit, and then 02:14 printed AWAITING WITNESS, NO DOOR HAS MOVED,
# two receipts later. A station that contradicts itself within a minute is
# not an atmosphere, it is a bug, and it lands on the one sheet a player is
# most likely to be rereading.
#
# The last field is a place that has to have been stood in first. A run starts
# at 02:08 and this fires at 02:14, so it is six moves in, and the order it
# reports is printed at the red light -- which is three rooms away, and
# further than six moves for anybody who reads the note and finds the key. So
# the common reading was a *status update* for a departure the reader had
# never been told about: `ITEM 016 WAS DUE OUT BY THE MAIN EXIT AT 02:14`,
# about a plan they meet two rooms later. Unlike `stale_if`, a place that has
# not been seen does not mark the announcement spent -- it waits, and prints
# when the player walks into the room the plan is in, which is the first
# moment it can mean anything. Nothing is lost by waiting: the sheet says the
# record stands until the handover, and it still does.
ANNOUNCEMENTS = [
    (records.LEAVES_016, "pending", "THE DEPARTURE DESK PRINTS",
     ("signed", "released"), "desk"),
    (records.HANDOVER - 5, "handover_notice", "THE DOORS PRINT", (), None),
]


# ---------------------------------------------------------------- the player


# The station files travellers in the order they come in, and 016 came in
# ahead of the player, so the player is 017 -- which is what this was, hard
# coded, with a comment saying *placeholder until save codes exist*.
#
# It is a counter now, and the reason is the showcase rather than the code. On
# a table with a queue at it, everybody's receipts said `PLAYER 017`, so no
# souvenir was anybody's in particular, and two people comparing their paper
# were comparing the same number. Now the second visitor is 018.
#
# It also makes the room the fiction. The chapter is about a station that
# files people and keeps the witness: the old manifest has 014 going out with
# 015 witnessing, and 015 never left. A number that climbs says the same thing
# about the queue -- every player before you is still in there, and the gap
# between 016 and your own number is all of them. Nothing says so out loud,
# because the station never explains itself.
#
# Three ways it can go, in order:
#   POCKETQUEST_NUMBER   pins it. The tests set it, so a suite that asserts
#                        `017` does not depend on a file in somebody's home,
#                        and it is how to put the stand back to 017 for a
#                        photograph without finding the counter.
#   POCKETQUEST_NUMBERS  where the counter lives. Default below.
#   neither              `~/.pocketquest-numbers`, starting at 017.
#
# It never takes a run down. An unreadable or unwritable counter is a souvenir
# problem and not a game problem, so every failure here falls back to 017 and
# says nothing: a visitor standing at the printer must not be shown a stack
# trace because a file in a home directory was not writable.
FIRST_NUMBER = 17

NUMBERS_FILE = os.path.expanduser(
    os.environ.get("POCKETQUEST_NUMBERS") or "~/.pocketquest-numbers"
)


def next_number():
    """The number this run's traveller is filed under, as three digits."""
    pinned = os.environ.get("POCKETQUEST_NUMBER")
    if pinned:
        return pinned
    try:
        with open(NUMBERS_FILE) as counter:
            last = int(counter.read().strip())
    except Exception:
        last = FIRST_NUMBER - 1
    number = max(last + 1, FIRST_NUMBER)
    try:
        with open(NUMBERS_FILE, "w") as counter:
            counter.write(str(number))
    except Exception:
        pass  # see above: a souvenir problem, not a game problem
    # Past 999 the footer gains a column and the station carries on counting,
    # which is the right failure: 982 visitors is a good evening.
    return f"{number:03d}"


class Player:
    def __init__(self):
        self.coins = 3
        self.inventory = []
        # Flag -> the minute it was first set. Paper that reports an act is
        # typeset when it is asked for, which for a reprint is much later
        # than the act: the witness slip read the live clock, so a slip
        # signed at 02:14 and bought again at 02:20 came back saying 02:20.
        # A player pays a coin for the page they lost, not a different one.
        self.when = {}
        self.name = ""  # asked for at the start of a run
        self.minute = START_MINUTE
        self.came_in = None  # stamped by the gate when they go through it
        self.seen = set()  # places the map is allowed to name
        # Things that are true about this run but are not objects — that 016
        # has been told to expect you, that the plan has been cancelled.
        # `has` reads them the same way it reads paper, so `requires` and
        # `unless` work on both without knowing the difference.
        self.flags = set()
        # Announcements are not flags: a flag is something the player did, and
        # these are things the clock did while they were reading.
        self.announced = set()
        # The prose each room's receipt carried when it was last printed. A
        # room is printed again only when that has changed; the menu is not on
        # the paper, so a menu that changes prints nothing.
        self.printed = {}
        self.number = next_number()

    def has(self, thing):
        return thing in self.inventory or thing in self.flags

    @property
    def goal(self):
        """What this player is trying to do, in one line, right now.

        Read fresh every time the screen is drawn, so it is never stale.
        """
        return what_they_want(self)


# ---------------------------------------------------------------- the game


def what_they_want(player):
    """The one sentence about the story that is allowed on the screen.

    It is not prose and it is not narration: a goal is **state**, in exactly
    the way the clock and the pockets are, and it goes in the panel beside
    `YOU ARE IN THE JUNCTION` because it answers the same kind of question.
    The rule the screen is held to is that it carries nothing that happens —
    no scene, no dialogue, no event. This happens nowhere. It is a standing
    fact about the run, and it is redrawn from the run every time.

    It is here because the chapter did not have it, and the first player to
    read the chapter cold said, in these words, that she did not know what she
    was supposed to be doing — for the whole twenty minutes. 016's note gives
    act one a goal, *meet me at the red light*, and the moment the player
    reaches the red light the chapter stops saying what they want and never
    says it again.

    Most specific first, like every other condition in this file.
    """
    if player.has("together"):
        return "GET BOTH OF YOU OUT BY 02:40"
    if player.has("released"):
        return "GET 016 OUT BEFORE 02:40"
    if player.has("signed"):
        return "WALK OUT, OR TAKE IT BACK"
    # `lock_receipt` alone, not `told_016` as well. A decision needs two
    # roads, and the terminal only has two for somebody holding the lock
    # receipt: without it the menu is `SIGN IT` and `GO BACK`, and `DECIDE`
    # over one button reads as a second option the player cannot find.
    #
    # The player who told 016 they would be back falls through to `GET 016
    # OUT`, which is true -- it is what they just promised -- and does not
    # lean on them. `ASK THE DOOR WHAT HAPPENED` was the other candidate and
    # it is the game saying *do not sign yet*; the three endings are meant to
    # be equally available, and the screen does not get a preference.
    #
    # It falls through to `GET 016 OUT` below, which says `told_016` itself
    # rather than leaning on `bay2` being in `seen`. The two agree in play --
    # all three scenes that set the flag are in `bay2` -- but the flag is the
    # thing that is set, and a goal that depends on a set the flag does not
    # touch is a goal that can be right by accident.
    if player.has("lock_receipt"):
        return "DECIDE AT THE TERMINAL"
    # `seen` rather than anything they are holding: the moment they have been
    # in BAY 2 they have found 016, whether they took the door's receipt or
    # just stood there, and the goal stops being a question about which bay.
    # `told_016` says the same thing in the other vocabulary -- you have
    # spoken to them -- and is named here so this does not depend on the two
    # happening to agree.
    if player.has("told_016") or "bay2" in player.seen:
        return "GET 016 OUT"
    # The inference is done and on file. The method line below is the one
    # thing this player has finished, and the screen went on telling them to
    # do it -- the only goal in the chapter that can be satisfied without
    # moving, which is exactly why it was the one left behind. No bay number
    # here: the sheet in their hand says which, and the screen does not do
    # the last step for somebody who has earned it.
    if player.has("reconciled"):
        return "TYPE THE BAY AT THE JUNCTION"
    # The method, not the task. `WORK OUT WHICH BAY 016 IS IN` names the
    # question and leaves the player holding ten pieces of paper with no idea
    # which two of them are the ones that answer it — and the answer is one
    # time printed on two different kinds of sheet, which is a thing that can
    # be said in five words.
    if player.has("junction_sheet") and player.has("gate_slip"):
        return "FIND A TIME ON BOTH SHEETS"
    if player.has("junction_sheet"):
        return "GO BACK FOR THE GATE SLIP"
    if player.has("gate_slip"):
        return "GET THE JUNCTION'S OWN SHEET"
    return "FIND 016"


def tell(scene, player, note, ui):
    """The prose for this scene: the author's, or the model's if it earned it.

    The model writes prose and nothing else. The choices are the author's, the
    routing is the program's, and the numbers belong to the station — a reply
    that carries one is thrown away by the harness. A scene offered to the
    model still has the author's version underneath, so there is always
    something to print.
    """
    if not (NARRATOR_ON and scene.get("narrate")):
        return scene["text"]

    import harness
    import narrator

    situation = {
        # The author's own lines are what the room contains. Handing the model
        # only the title left it describing a door it had already walked
        # through and inventing a keypad that exists nowhere.
        "here": " ".join(line for line in scene["text"] if line),
    }
    # Said before the asking, not after: everything below this line can take
    # twenty-four seconds, and up to now the screen has sat on an unchanged
    # room with nothing coming out of the printer. The model being slow is the
    # cost of running it on the device, which is a thing to show rather than
    # hide -- but a player cannot tell slow from broken unless something says.
    ui.working(language.say("the station is writing"))
    try:
        reply = harness.validated(
            situation, list(SCENES), list(PAPERS), narrator.narrate,
            attempts=NARRATOR_ATTEMPTS, log=note,
        )
    except (harness.HarnessFailure, narrator.NarratorError) as refused:
        note(f"falling back to the written scene — {refused}")
        return scene["text"]
    finally:
        # Every way out of here, including the fallback: the next thing the
        # player sees is paper, and the wait is over either way.
        ui.working(None)

    return reply["SCENE"]


def holds_all(player, condition):
    """Whether the player has everything this condition names.

    A condition is one thing, or a list of things. Both `requires` and
    `unless` read it, so "you are carrying the gate slip" and "you have
    cancelled the plan and told 016 you were coming" are the same kind of
    sentence and are written the same way.
    """
    if condition is None:
        return True
    if isinstance(condition, str):
        condition = [condition]
    return all(player.has(thing) for thing in condition)


def holds_any(player, condition):
    """Whether the player has any of what this condition names."""
    if condition is None:
        return False
    if isinstance(condition, str):
        condition = [condition]
    return any(player.has(thing) for thing in condition)


def titled(scene_id, scene):
    """The heading on this scene's receipt.

    A title that names a door the station painted a number on -- `BAY 2`,
    `THE JUNCTION` -- keeps the station's own spelling in every language. It
    is how a player finds that sheet again in the pile on the table, and the
    pile has the station's sheets in it.
    """
    return language.of_the_chapter("TITLES", scene_id, scene["title"])


def scene_text(scene_id, scene, player):
    """What this scene says to this player, in the language they picked.

    A scene is printed, and the printing is the only menu there is, so it must
    not describe a button the player has not got. `text_if` lets a scene carry
    the fuller version for whoever can act on it. The condition is settled on
    the way in, like the choices, and for the same reason.
    """
    swap = scene.get("text_if") or []
    if isinstance(swap, dict):
        swap = [swap]
    # First match wins, so a scene lists its variants most specific first.
    for position, variant in enumerate(swap):
        if holds_all(player, variant["requires"]):
            return language.of_the_chapter(
                "TEXT_IF", (scene_id, position), variant["text"]
            )
    return language.of_the_chapter("TEXT", scene_id, scene["text"])


def wanted(question, player):
    """The answer this question is waiting for, from this player.

    Almost every answer in the chapter is a number the station printed and is
    the same for everybody: `02:08`, `H-27`, `GK-194`. One is the player's
    own, and it stopped being a constant when every run got its own number,
    so `{number}` in an answer is filled in here. Nothing else is
    interpolated, and a question with no brace is handed back untouched.
    """
    return question["answer"].format(number=player.number)


def as_printed(answer):
    """What a typed answer and a printed one have in common.

    A code is copied off a receipt by eye, and the hyphen in GK-194 or the
    colon in 02:08 is the first thing to go. The station is strict about which
    code; it has no business being strict about punctuation.

    The leading zero goes with the punctuation, and for the same reason. The
    paper prints `02:09` because that is how a station writes a time; a person
    who has read the sheet, worked out which of three orders happened, and
    typed `2:09` has answered it, and was being told the station did not know
    that one. It is stripped from the whole string rather than from each group
    of digits, so that `0209` -- the same answer with the colon left out,
    which has always been accepted -- still is.
    """
    kept = "".join(ch for ch in (answer or "") if ch.isalnum()).upper()
    return kept.lstrip("0")


def available_choices(scene, player):
    """Choices the player can actually take right now.

    `requires` shows a choice only to a player who has something. `unless`
    hides one from them — someone with the key is not going to knock. Both read
    paper and flags alike, so "you are carrying the gate slip" and "you told
    016 you were coming back" are the same kind of condition.

    **The condition must be settled before the scene is printed.** These are
    worked out once, on the way in, and the letters go onto the paper; a
    condition that can change while the player is standing here would leave
    the receipt in their hand describing a menu that no longer exists.

    A scene can also build its choices out of the run instead of listing them:
    the reprint desk offers whatever the station has already handed over, which
    is not knowable when the scene is written.
    """
    if scene.get("choices_from") == "inventory":
        # The way out is reserved a letter before any copy gets one. There are
        # more letters than there are things to hold, but if that ever stops
        # being true, what falls off the end has to be a copy the player can
        # come back for and not the door: at eight letters and eight pieces of
        # paper this was a room a well-read player could not leave.
        room = len(screen.LETTERS) - 1
        built = [
            {"label": PAPERS[held]["name"], "reprint": held}
            for held in player.inventory[:room]
        ] + [{"label": "NOTHING", "goto": "desk_01"}]
        return [dict(c, letter=L) for c, L in zip(built, screen.LETTERS)]

    # Letters are handed out to what is showing, in order, so a menu is always
    # A, B, C with nothing missing.
    #
    # They used to come from the choice's place in the scene's whole list, so
    # a hidden choice took its letter away and left a hole, and the reason was
    # good for as long as it was true: a letter that slid up would leave the
    # player holding two receipts for one room, both headed the same way,
    # disagreeing about what `[A]` meant, and paper does not update. The
    # receipts stopped carrying letters on 2026-12-02 — the screen had always
    # had the live menu — and that took the reason with it. What was left was
    # seventeen menus with holes in them, nearly one per room, and four lines
    # on the welcome card explaining a quirk that need not exist.
    showing = [
        choice
        for choice in scene["choices"]
        if holds_all(player, choice.get("requires"))
        and not holds_any(player, choice.get("unless"))
    ]
    return [
        dict(choice, letter=letter)
        for choice, letter in zip(showing, screen.LETTERS)
    ]


# The number across the top of an ITEM receipt belongs to the object, not to
# the order it was picked up in. It used to be `len(player.inventory)`, so the
# same glass key printed as ITEM 01 or ITEM 02 depending on whether the player
# read 016's note first — and two copies of one object that disagree about what
# it is are two objects to somebody reading them side by side.
ITEM_NUMBERS = {
    paper_id: position
    for position, paper_id in enumerate(
        (pid for pid, sheet in PAPERS.items() if sheet["form"] == "item"), start=1
    )
}


def paper(paper_id, player):
    """One piece of paper, typeset the way its kind of paper is typeset."""
    sheet = PAPERS[paper_id]
    if sheet["form"] == "hand":
        sheet = language.of_the_chapter("PAPERS", paper_id, sheet)
        return receipts.hand(sheet["lines"], sheet["signature"])
    if sheet["form"] == "record":
        return getattr(records, sheet["record"])(player)
    return receipts.item(sheet, ITEM_NUMBERS[paper_id], player.coins)


def get_screen(keys, clear):
    """The screen, wherever the player is looking at it.

    A terminal is enough to write the game against, but the thing this is for
    is a laptop beside the printer with one page open on it:

        POCKETQUEST_SCREEN=web python3 pocketquest.py
    """
    if os.environ.get("POCKETQUEST_SCREEN") == "web":
        import web

        return web.Browser()
    return screen.Terminal(keys, clear)


def hand_over(printer, ui, lines, label):
    """Print something, and wait for it the way the player has to.

    The paper is the only place the choices are written, so nothing may be
    asked while it is still coming out. And since the roll running out is the
    one failure the printer will actually report, this is where to ask about
    it — once, before committing anything to paper.
    """
    ruined = False
    while True:
        while printer.paper_out():
            ui.said(language.say("half a sheet" if ruined else "out of paper"))
            ui.choose([language.say("there is paper now")])
            # Said once. Round again means they told the station there was
            # paper and there is not, which is the plain out-of-paper line.
            ruined = False
        ui.printing(label, printer.print_lines(lines))
        # Asked again on the way out, because a roll can end in the middle of
        # a receipt and nothing reports that it did: the rest of the job goes
        # into a machine with no paper in it and is gone. The choices are on
        # that sheet, so half a sheet is a player who cannot go on.
        if not printer.paper_out():
            return
        # The whole receipt again, not the missing part. Nothing here knows
        # where the paper ran out, and a duplicate the player tears up is a
        # cheaper mistake than a sheet with its first half missing.
        ruined = True


def play(note=lambda message: None):
    """Play, and keep playing for as long as the player asks for another run.

    The printer and the screen are made once and handed to each run, which is
    the whole reason this is a loop rather than a program somebody restarts:
    with the browser screen a new process means a new port, and the page the
    player is looking at goes dead. `!` on the keyboard, or `START AGAIN` at
    an ending, and the same page starts the chapter over.
    """
    printer, keys = hardware.get_hardware()
    ui = get_screen(keys, clear=printer.is_paper)
    # Where to look, before anything to look at. Only the browser screen has
    # an address, and only when it was opened to the network; a terminal has
    # nowhere else to be read from and says nothing here.
    # hasattr, not the value: a browser screen always has an address attribute
    # and it is None when there is no network, which is the case worth saying
    # out loud. A terminal screen has no such attribute and says nothing.
    if hasattr(ui, "address"):
        printer.print_lines(
            receipts.screen_card(
                ui.address, os.environ.get("POCKETQUEST_SCREEN_NETWORK")
            ),
            # The address is the one thing on this machine that changes with
            # the room, so it is also the one thing worth not making anybody
            # type. Only when there is an address: there is nothing to encode
            # about not being on a network.
            code=ui.address,
        )
    while True:
        try:
            one_run(printer, ui, note)
        except hardware.Restart:
            continue
        return


def opening(ui):
    """The title screen: the game's name, what it is, and a language.

    A stand runs all afternoon and the screen is what people walk up to. With
    nothing here the page sat between players on a dead panel -- the last
    traveller's map, the last traveller's receipt, and no way to tell that it
    was waiting. Now it says what this is and waits to be started.

    It is also where the language is picked, which is why it comes before the
    welcome card rather than after: the card is the first thing printed, and
    nothing should be said in a language nobody has chosen yet.
    """
    ui.titled([language.say("pick a language")])
    language.choose(language.LANGUAGES[
        ui.choose([language.NAMES[code] for code in language.LANGUAGES])
    ])
    told = [language.say("the lost signal"), ""]
    told.extend(language.say("what this is"))
    # Said in Chinese only, and said here rather than left to be found out at
    # the printer: the panel is translated and the paper is not, yet.
    aside = language.say("paper is english for now")
    if aside:
        told.extend(["", aside])
    ui.titled(told)
    ui.choose([language.say("begin")])


def one_run(printer, ui, note):
    opening(ui)
    # The first thing that happens is paper coming out, and the first thing the
    # player does is go and pick it up. That is the whole game in one move, and
    # it is worth spending the first move teaching it.
    hand_over(
        printer,
        ui,
        receipts.card(
            language.say("pocket quest card"),
            language.say("what the card says"),
        ),
        language.say("a card from the printer"),
    )
    ui.choose([language.say("i have it")])
    player = Player()
    # It goes on the bottom of every receipt for the rest of the run, so it is
    # worth one question before it is printed forty times.
    while True:
        # Cut to what the footer holds before it is shown back, so that the
        # name the player confirms is the name that gets printed.
        typed = ui.ask(language.say("your name")) or language.say("somebody")
        player.name = (
            receipts.cut_to(typed.strip(), receipts.NAME_WIDTH)
            or language.say("somebody")
        )
        if ui.choose([
            language.say("that is right", name=player.name),
            language.say("type it again"),
        ]) == 0:
            break
    scene_id = START

    while True:
        scene = SCENES[scene_id]
        player.seen.add(scene["place"])
        if "flag" in scene:
            player.flags.add(scene["flag"])
            # When, and not only whether. A document that records an act has
            # to say the minute the act happened, and the only place that
            # minute exists is here. `setdefault`, because walking back into
            # a room does not sign anything twice.
            player.when.setdefault(scene["flag"], player.minute)
        if scene.get("gate") and player.came_in is None:
            player.came_in = player.minute

        # The clock is the only thing in this chapter that moves on its own,
        # and this is the one line where it moves something. The player arrives
        # in the room and the room becomes true first — including who is
        # standing in it — and then the bell goes: at the handover every door
        # goes where it was written down going, whoever is between them.
        #
        # This is the one ending that is not chosen, so it happens where the
        # player is and takes that room's place with it, rather than teleporting
        # the marker on the map at the bell.
        if player.minute >= records.HANDOVER and not scene.get("ending"):
            scene = dict(SCENES["ending_filed"], place=scene["place"])

        if scene.get("ending"):
            # `over`: the panel stops claiming a goal. It was still showing
            # the last one the run had -- `GET BOTH OF YOU OUT BY 02:40` on
            # the screen beside the receipt saying they got out -- and a goal
            # is state, so when there is nothing left to want the line has
            # nothing to say. Writing the outcome there instead was the other
            # option and it is the screen starting to narrate, which is the
            # one thing this screen does not do.
            ui.show(player, PLACES, scene["place"], over=True)
            hand_over(
                printer,
                ui,
                receipts.ending(
                    dict(
                        scene,
                        text=scene_text(scene_id, scene, player),
                        title=titled(scene_id, scene),
                    ),
                    player,
                    of=len(PAPERS),
                ),
                "THE END",
            )
            # An ending may also be a document. The station does its paperwork
            # after the player has stopped being able to argue with it.
            if "record" in scene:
                hand_over(
                    printer,
                    ui,
                    getattr(records, scene["record"])(player),
                    "THE STATION FILES THE SHIFT",
                )
            # Nothing is printed for this. It is not part of the chapter and
            # it must not come out on paper beside the manifest that closes
            # the shift — it is a thing to press, and the screen is where
            # things to press live.
            #
            # A scripted run — the tests, or a chapter piped in on stdin — has
            # nothing left to say here, and that is an answer: stop.
            try:
                again = ui.choose(
                    [language.say("start again"), language.say("stop")]
                )
            except EOFError:
                again = 1
            if again == 0:
                raise hardware.Restart()
            return

        choices = available_choices(scene, player)
        labels = [
            language.of_the_chapter("LABELS", choice["label"], choice["label"])
            for choice in choices
        ]
        letters = [choice["letter"] for choice in choices]
        said = scene_text(scene_id, scene, player)

        # Every scene is paper. The screen holds the things that stay put — the
        # map, the clock, what is in your pockets, what you can do — and not one
        # word of the story, because a screen that narrates turns this into a
        # screen game with a printer attached to it.
        ui.show(player, PLACES, scene["place"], labels, letters)

        # A room is printed the first time the player is in it, and again only
        # if what it *says* has changed — the terminal, once the player can
        # act on both of its roads. Walking back into an unchanged room prints
        # nothing: the receipt is already on their desk, paper does not
        # update, and a second copy of a room nobody has changed is several
        # seconds of standing and watching for a page they already have.
        #
        # What the player can *do* is not on the paper at all, so a menu that
        # changes while they stand here costs nothing and prints nothing. It
        # used to hand over a slip with the new letters on it, which existed
        # only because the paper carried a copy of the menu — see
        # `receipts.story`, and the panel, which has always had the live one.
        was = player.printed.get(scene_id)
        now = tuple(said)
        if was != now:
            text = tell(dict(scene, text=said), player, note, ui)
            title = titled(scene_id, scene)
            hand_over(
                printer,
                ui,
                receipts.story(dict(scene, text=text, title=title), player),
                title.split("\n")[-1],
            )
        player.printed[scene_id] = now

        # Whatever the clock has gone past since the player last looked up.
        # Printed after the room, because that is the order it happens in: you
        # walk in, the room prints, and then the station interrupts.
        for minute, builder, label, stale_if, after in ANNOUNCEMENTS:
            if player.minute < minute or builder in player.announced:
                continue
            # Not marked: it waits. An announcement about a plan the player
            # has not been shown is not stale, it is early, and the two want
            # opposite treatment.
            if after and after not in player.seen:
                continue
            # Marked either way. The minute has gone past, and an
            # announcement that was already untrue when it came due does not
            # become true again later.
            player.announced.add(builder)
            if any(player.has(flag) for flag in stale_if):
                continue
            hand_over(printer, ui, getattr(records, builder)(player), label)

        # Everything the player then does here prints one piece of paper, and
        # the scene is not printed again for it. The letters do not move while
        # they are standing here, because the receipt in their hand lists them
        # and that receipt is the only menu there is.
        taken = set()
        while True:
            picked = ui.choose(labels, letters)
            choice = choices[picked]

            if "take" in choice and choice["take"] in taken:
                ui.said(language.say("already took that"))
                continue

            # A choice may want something typed. Getting it wrong costs
            # nothing at all: the player is reading, and reading is free. Only
            # the walking in this chapter has a price.
            typed, left = None, False
            if "ask" in choice:
                # A code off a receipt, checked against the receipt.
                sheet = PAPERS[choice["ask"]]
                while True:
                    typed = ui.ask(
                        f"{sheet['name']} CODE",
                        hint="it is printed on the receipt",
                    )
                    if typed is None or as_printed(typed) == as_printed(sheet["code"]):
                        left = typed is None
                        break
                    ui.said(language.say("not that code"))
            elif "asks" in choice:
                # Several answers in a row, each off its own piece of paper.
                # This is how act three ends: not with a serial number copied
                # across, but with the player stating what they worked out.
                for question in choice["asks"]:
                    while True:
                        typed = ui.ask(question["prompt"], hint=question.get("hint"))
                        if typed is None or as_printed(typed) == as_printed(
                            wanted(question, player)
                        ):
                            left = typed is None
                            break
                        ui.said(language.say("does not have that"))
                    if left:
                        break
            elif "prompt" in choice:
                # Something the player worked out, and where each answer
                # goes. The only one in the chapter is the keypad at the
                # junction, which wants a bay read off two sheets held side by
                # side.
                #
                # There was a one-right-answer form as well, `answer`, for the
                # red light's lookup — *when did 016 come in* — which went on
                # 2026-12-02 along with the lookup. One line to bring back:
                # `choice.get("routes") or {choice.get("answer"): None}`.
                allowed = choice["routes"]
                # Typed punctuation is forgiven, but the game still routes on
                # the station's own spelling of the answer.
                canonical = {as_printed(key): key for key in allowed if key}
                while True:
                    typed = ui.ask(choice["prompt"], hint=choice.get("hint"))
                    if typed is None:
                        left = True
                        break
                    if as_printed(typed) in canonical:
                        typed = canonical[as_printed(typed)]
                        break
                    ui.said(language.say("does not know that"))

            # Walking away from a question puts the player back where they
            # were standing, having spent nothing. No question in this game is
            # a room with one door: the answer is on a piece of paper, and the
            # paper might be in the other room, or in the bin.
            if left:
                ui.said(language.say("left it"))
                continue

            if "reprint" in choice:
                if not player.coins:
                    ui.said(language.say("no coins left"))
                    continue
                player.coins -= 1
                ui.show(player, PLACES, scene["place"], labels, letters)
                hand_over(
                    printer,
                    ui,
                    paper(choice["reprint"], player),
                    PAPERS[choice["reprint"]]["name"] + " (AGAIN)",
                )
                continue

            # Some choices only answer. The station says one line back and
            # nothing is printed, nothing moves, and no minute is spent: the
            # player asked a question and got told where to look.
            if "says" in choice and "goto" not in choice:
                if "flag" in choice:
                    player.flags.add(choice["flag"])
                ui.said(choice["says"])
                continue

            if "flag" in choice:
                # Nothing is printed and nothing moves: some things a player
                # does are only true afterwards. The letters stay where they
                # are — the receipt in their hand still lists this one, so
                # pressing it again has to mean something polite.
                if choice["flag"] in player.flags and "goto" not in choice:
                    ui.said(language.say("already did that"))
                    continue
                player.flags.add(choice["flag"])
                if "goto" not in choice:
                    ui.said(language.say("they know to wait"))
                    continue

            if "take" in choice:
                taken.add(choice["take"])
                if choice["take"] not in player.inventory:
                    player.inventory.append(choice["take"])
                ui.show(player, PLACES, scene["place"], labels, letters)
                hand_over(
                    printer,
                    ui,
                    paper(choice["take"], player),
                    PAPERS[choice["take"]]["name"],
                )
                continue

            # Walking is the only thing in this chapter that costs anything.
            # Reading, typing, turning a receipt over: all free.
            player.minute += 1
            scene_id = (
                choice["routes"][typed] if "routes" in choice else choice["goto"]
            )
            break


if __name__ == "__main__":
    try:
        play(note=lambda message: print(f"  [narrator] {message}"))
    except (KeyboardInterrupt, EOFError):
        print()  # someone walked away mid-run; leave the prompt a clean line
