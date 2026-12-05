# Redesign proposals — a designer's read of Chapter 01

Written 2026-12-02 by an outside designer session, after reading
`BRIEF-FOR-A-DESIGNER.md`, `AGENTS.md`, `PROJECT.md`, `DESIGN-016.md`, both
reviews, all of `pocketquest.py`, `records.py`, `receipts.py`, and the test
suite — and after playing it. No `.py` file was changed. 151 tests passed
before and after.

This is a design document. Nothing in it is built.

## The short version

The premise is the best thing here and should not be touched: a printer that
does not report but decides, and a signature that makes a false record true.
That is a real idea, it belongs to this hardware and no other, and most
student projects never find one.

The chapter plays like a student project for one structural reason, and it is
not the one the brief names:

> **The game never asks the question it is about.** The one deduction — the
> same minute on two kinds of sheet — is never typed, never stated, never
> submitted. The only thing the player hands the machine is its *conclusion*,
> a bay number out of three, which a guess produces just as well. So there is
> no moment at which the game *could* acknowledge the deduction, and nothing
> it could pay for.

Everything else follows from that, including the guessing problem. The fix is
small and additive: give the deduction its own input and its own piece of
paper, and let that paper follow the player to the ending. It moves no times,
no routes and no menu letters. It is proposal **B1** and it is the only new
mechanic I would build before the showcase.

The most valuable thing to do before 12/9 is not in this document's list of
changes at all. It is to **stop changing the chapter and have three people
play it.** Forty-three commits landed on 12/2 and nobody has played the
result. That is proposal **B0** and it is ranked first.

---

## How I played it

Piped keypresses into the game with pacing zeroed, the way the tests do, and
read the paper roll afterwards. Seven routes. Each row is one run.

| Route | What I did | Found 016 | Ended | Sheets printed | Ending |
| --- | --- | --- | --- | --- | --- |
| Reader | both sheets, straight to `BAY 2`, dispute | 02:14 | 02:21 | 20 | together |
| Guesser | no sheets, keypad `1`, `3`, `2`, dispute | 02:18 | 02:25 | 20 | together |
| Everything | every room, every document | 02:20 | 02:28 | 28 | together |
| Blind signer | hub, terminal, sign, walk out | never | 02:15 | 15 | alone |
| Regret | sign, take it back, `GO DOWN FOR 016` | 02:16 | 02:23 | 24 | together |
| Idle | walk between shelter and gate | never | 02:40 | — | filed |
| Reprint | sign, withdraw, reprint the witness slip | — | — | — | (bug hunt) |

To reproduce any of them: the choices are the labels in `SCENES`; the reader
route is `OPENING + TO_THE_GRILLE + DISPUTE` from `test_chapter.py`.

### Three corrections to the brief, all measured

**1. Guessing does not beat reasoning on the clock. The brief compares two
different events.** `02:18` is when a guesser *finds 016*. `02:21` is when a
reader *finishes the chapter*. Like for like:

|  | finds 016 | walks out |
| --- | --- | --- |
| Reader | 02:14 | 02:21 |
| Guesser (`1`, `3`, `2`) | 02:18 | 02:25 |

The reader is four minutes ahead, as the clock was designed to make them. The
same wrong comparison is in the 12/2 decision log ("a guesser was three
minutes ahead of a reader"). It should be corrected there, because the next
person will design against a fault that does not exist.

The fault that does exist is worse, and it has three parts:

- **Four minutes buy nothing.** The reader has nineteen minutes to spare, the
  guesser fifteen. Nobody is near 02:40.
- **In real time the guesser is far ahead.** Three keypresses against reading
  two sheets and comparing them.
- **The wrong doors are the best rooms.** `BAY 1` holds the night schedule and
  the old manifest — the document every ending echoes. `BAY 3` holds the gear,
  which pays off the sound from act one. A reader who solves it goes straight
  to `BAY 2` and has no reason ever to open the others. I finished the reader
  route holding five papers and was handed a `TRANSFER MANIFEST` whose twin I
  had never seen. **The chapter pays its content to the wrong answer.**

**2. The deduction can be skipped with zero guesses.** Sign, press `TAKE IT
BACK` (it asks for `017` and `02:08`, both copied), then press `GO DOWN FOR
016`. The game walks the player into `BAY 2`, having never asked which bay.
Out together at 02:23 without touching the keypad or the junction. It also
skips the reunion: this player's first sight of 016 is `release_empty`, not
*"Did you get my note?"*. No test covers this route.

**3. The fastest way through the chapter is the worst ending, and it is on
the hub menu from the first visit.** Seven walks: shelter, bench, gate,
through, red light, terminal, sign. Outside at 02:15, having seen no junction,
no bay and no 016. At a showcase table this will be a common run.

### Two bugs found while playing

- **The station contradicts itself the moment you sign.** Sign at 02:13 and
  the `YOU SIGN` scene ("a door comes down… the main exit is open") is
  followed immediately by the 02:14 announcement: `STATUS AWAITING WITNESS /
  NO DOOR HAS MOVED.` Then the witness slip. Three sheets, the middle one
  false. This is on the blind-signer route, so showcase visitors will hit it.
- **A reprinted `WITNESS` slip changes its own signed time.** `records.witness`
  reads the clock at print time. Signed at 02:14, reprinted at 02:20, the copy
  says `SIGNED 02:20`. "Numbers belong to the station" — this one drifts.

---

## Diagnosis: why it plays like a student project

### D1. The deduction has no input, so it cannot be acknowledged

Every thing the player types, in order:

| Typed | Where | What kind of act |
| --- | --- | --- |
| `GK-194` | glass gate | copying |
| `1` / `2` / `3` | junction keypad | one of three |
| `02:08` | dispute | copying — the hint names the sheet |
| `H-27` | dispute | copying — the hint names the sheet |
| `017` | withdrawal | copying |

`02:09` — the only time on both sheets, the entire deduction — appears
nowhere in that table. I typed it at `WHEN DID 016 COME IN` to see what would
happen. The reply was `the station does not have that.` **The one place a
player can offer what they worked out, the game refuses it**, and asks instead
for `02:08`, a number that plays no part in the reasoning.

`DESIGN-016.md` says the finale "asks them to state their evidence". It asks
them to copy two numbers. The evidence is `02:09` and nobody asks.

So the brief's open problem 1 ("nothing acknowledges the player working it
out") understates it. It is not that the acknowledgement is missing. There is
no event to attach one to.

### D2. The puzzle is attached to navigation, where guessing is correct play

A three-way door choice with free retries is not a lock. Any player will try
doors, and they are right to: opening doors is how you see a game. The design
treats this as cheating ("the exact habit the scene must not teach") and has
spent two weeks trying to price it. It cannot be priced without hurting the
player who could not read the sheets, which the author correctly refused.

The way out is to stop defending the keypad. Let the doors be doors. Move the
deduction somewhere it is a *statement* rather than a *destination*.

### D3. The chapter's choice is not a choice

`DISPUTE THE RECORD` says it costs "your own way out". What it costs in play
is two keypresses — `GO, BOTH OF YOU`, `OPEN IT` — with fifteen minutes to
spare. `DESIGN-016.md` promises that here "the clock on the screen is the
thing in the way" and that the two of them "move at half the speed". Neither
is built: a walk with 016 costs one minute like any other.

So disputing is free, and everybody who has found 016 disputes. Signing is
what a player does when they have not been downstairs. **The endings sort
players by whether they explored, not by what they chose.** The terminal's
stated cost is a bluff, and a second-time player knows it.

### D4. The paper is collected, not used

A full run prints 28 sheets. The machine asks for something off three of
them, and all three are transcription. The project's founding loop — "the
paper has to come back to the machine" — happens three times in twenty
minutes. The rest of the time this is a letter-menu adventure with a very
good printer attached. The player never chooses *which* sheet to present,
never lays two together because the game needs them to, never does anything
to a piece of paper.

The same goes for coins. Three coins buy reprints. Nobody loses a receipt on
a desk in twenty minutes. It is an economy with nothing to buy.

### D5. The puzzle was annotated until it became a lookup

After 12/2 the junction sheet is five lines of data and nine lines of
explanation. Between them the sheets and the screen now say: `ORDERS, NOT
EVENTS.` — `EVERY LINE ON THIS SHEET HAPPENED.` — `ITEM 016 CANNOT HAVE GONE
TO BOTH.` — `NOT ALL OF IT HAPPENED.` — `FIND A TIME ON BOTH SHEETS`.

Each line was added for a real reason on a day two players did not
understand. I would have made the same call a week from a showcase:
comprehension first. But be clear about what it cost. What remains is "find
the number that is on both", which is a matching task, not a deduction. **Do
not try to win the difficulty back before 12/9.** It means the reward for
solving cannot be "you were clever". It has to be "what you said became
true", which is this chapter's own subject and is what B1 does.

### D6. The station speaks in two voices

The junction sheet ends: `IT FILES PEOPLE AS ITEMS: 016 IS A PERSON, AND SO
ARE YOU. YOU ARE 017.` That is not a machine that "cannot tell the two
apart". That is the author leaning over the player's shoulder. The whole
fiction rests on the station being unable to explain itself, and its most
important document explains itself, kindly, in the second person.

It works as a tutorial. It is the single most "student project" sentence in
the chapter, because a finished game finds somebody inside the fiction to say
it. (There is a candidate: see A3.)

### D7. A hidden checkbox decides act three

`TELL THEM YOU WILL BE BACK` looks like a line of dialogue. It is a flag, and
without it the release fails and the player walks a four-move loop. It is
offered *before* the player has read the terminal, so they are promising to
come back from a plan they have not heard of. Nobody decides to press it;
they press it because it is there, or they do not. The intent in the design —
"the one thing the player cannot do alone" — is right and deserves a real
beat. What is built is a talk-to-everyone gate.

### D8. The best reader finds a hole and the chapter has no answer

`ONE WENT OUT. THE WITNESS DID NOT.` So 015 signed and never left. But the
alone ending lets 017 sign and walk out. Either signing frees the witness or
it does not. REVIEW-01 found this ("where is 015… the sharpest question the
paper asks") and it is still open. Leave it alone before 12/9 — but the
author should have an answer ready when a visitor asks, because the visitor
who asks is the one who understood.

### What works, and must survive any redesign

- `THIS NEEDS A WITNESS BEFORE IT CAN HAPPEN.` Five words that are the game.
- The player's own line on the junction sheet. Being filed wrongly, firsthand.
- The two typographies. 016's note is a different object at a glance.
- `LEFT ALONE`. Still the best two words in it.
- The cancelled plan carrying `CONFIRMED` and `WITHDRAWN` on one sheet.
- An accident worth knowing about: on the reader's route the 02:14 slip —
  `ITEM 016 WAS DUE OUT BY THE MAIN EXIT… NO DOOR HAS MOVED` — prints while
  the player is standing at the grille looking at 016. It is the strongest
  juxtaposition in the chapter and nobody wrote it. It only happens to a
  player who wastes no minute.

---

## BEFORE DEC 9

Five items. Everything here is additive: no time moves, no route changes, no
existing menu letter shifts, no scripted test route is rewritten. That is the
rule I sorted by. Anything that failed it went to AFTER however good it was.

### B0. Freeze, and play it — ranked first

**What.** No new design work until one outside person has played the build
as it stands tonight, on the real printer. Then two more after B1–B3.

**Why.** The welcome card was cut from forty lines to eleven on 12/2 and
"nobody has played the result". Neither has anybody played the junction sheet
as sentences, the five-choice hub, or the plain-words terminal. The project's
central finding is that it reads better than it plays, and it is currently
being improved by reading.

**Ask each player afterwards, and write the answers down before explaining
anything:**

1. What were you trying to do at the junction?
2. Which line on which sheet told you where 016 was?
3. What did you do at the terminal, and what else could you have done?
4. What does the last sheet say you did?

Question 2 is `DESIGN-016.md`'s own test. Question 4 is new and is the test
for B2.

**Cost.** Three sittings of half an hour. No code.
**Tests broken.** None.

### B1. Reconcile: give the deduction an input, a sheet, and a consequence

**What changes.**

At the junction, one new choice, **appended last on the menu**:

    TELL THE JUNCTION WHICH ORDER HAPPENED

It asks one free question, with the existing `asks` form:

    WHICH ORDER HAPPENED
    the time on it. a door saw it too.

The answer is `02:09`. Wrong answers cost nothing, as everywhere. A right
answer prints a new record — the twelfth kind of paper — in the player's own
number. Typeset with the project's own `receipts.record` to check it fits:

    ================================
         JUNCTION / RECONCILED
    ================================

    ITEM 017 SAYS WHICH OF THESE
    ORDERS HAPPENED.

      ITEM 016  TO BAY 1,  AT 01:55
       NO DOOR SAW THIS.
      ITEM 017  TO BAY 3,  AT 01:58
       NO DOOR SAW THIS.
      ITEM 016  TO BAY 2,  AT 02:09
       THE LENS SAW THIS.

      WITNESS  017

    THIS IS WHAT WAS ARRANGED, AND
    ONE LINE OF IT HAPPENED. THE
    STATION COULD NOT TELL THEM
    APART. A WITNESS DID.

    ================================

The room needs two lines of prose so the label is grounded (the author's to
write; a placeholder: *Under that, smaller: CORRECTIONS NEED A WITNESS.*).

The keypad stays exactly as it is. A player who cannot read the sheets still
opens doors, still finds 016, still reaches every ending.

**Why this is the acknowledgement.** The junction sheet tells the player the
station "cannot tell the two apart". A test in the suite says a sheet that
claimed to be both kinds "would be the one thing the station cannot print".
This is that sheet. The station cannot print it — until a witness says so.
The moment the player solves the chapter, the printer runs, and what comes
out has their number in the witness box. Nothing else in the game is signed
by them unless they sign the lie upstairs.

**Why this is "knowing pays" and not "not-knowing hurts".**

- The guesser loses nothing they have today.
- The reader gets a keepable object, and (through B2) a different last sheet.
  In a game whose currency is paper, that is payment in the right coin.
- It fixes the structure. Act two is about *reconciling*; act three is about
  *witnessing*; today they are unconnected. Now the first thing the player
  witnesses is true, and the second thing they are asked to witness is false.
  The terminal's question lands differently on someone who has already signed
  one honest record that night.

**What it does not do, said plainly.** It is guessable in three tries: there
are three orders on the sheet. I recommend accepting that. With B1b below,
the wrong tries explain the method, so a player who gets there on the third
has been walked through the reasoning rather than past it.

**B1b (optional, three lines of engine).** Let a question carry replies for
particular wrong answers, falling back to `the station does not have that.`
For this question: an order no door saw → `no door saw that one.` A time off
a door's own sheet → `that is a door talking, not an order.` This is the
hint system, and it is the only one the chapter needs: it teaches orders
against events at the moment the player is wrong about them.

**B1c (optional, one sentence, the author's).** A `text_if` on
`ending_together` for a player holding the sheet, giving 016 one line about
it. One human acknowledgement is worth three from the machine. No numbers.

**Cost.** Half a day with the assistant. One record function, one `PAPERS`
entry, one choice, two lines of prose, an entry in `records.ALL`. Because
`asks` and `take` already work on one choice, the core needs **no engine
change**. I checked the loop: `asks` runs, then `take` prints.

One engine fact to know: a scene's menu is settled on the way in. So the new
choice cannot be gated on holding the junction sheet, or it would not appear
until the player left and came back. It is shown to everyone. Appending it
last is deliberate: on a first visit the menu is `A` tear, `B` keypad, `C`
back, `D` new; on a return, `A` keypad, `B` back, `C` new. **No existing
letter moves, so no scripted route changes.** It breaks the habit of putting
the way back last. Move it up after the showcase, when rewriting routes is
affordable.

**Tests it breaks.**

- `TypedAnswers.test_every_answer_the_chapter_asks_for_is_printed_somewhere`
  — until `PRINTED_ON` gains `"02:09": "junction_sheet"`.
- `EveryReceiptFitsThePaper.test_every_record_also_prints_on_its_own` — only
  if the new record is left out of `records.ALL`.
- Nothing else that I can find. Checked specifically: the sheet's name must
  equal its heading (`EverySheetIsCalledWhatIsPrintedOnIt`) — it does; the
  reprint desk gets a thirteenth line against fourteen letters; the junction
  has four choices against a limit of six; `ITEM` is on every line that names
  a person; `WITNESS 017` is not the `PLAYER 017 NAME` signature that
  `test_no_station_record_signs_itself_with_the_player` forbids.

**Tests it must arrive with.**

- The sheet is printed only by a right answer, and only at the junction.
- The sheet names all three orders and marks exactly one as seen.
- The sheet says both `ARRANGED` and `HAPPENED`, and is the only record that
  does. (Update the docstring of `test_the_pair_…_does_not_say_both`, which
  currently says no sheet may. This is a rule being changed on purpose.)
- A run that never uses the new choice reaches all three endings unchanged.
- One played end to end: reader route plus the new choice, sheet on the roll.

**Rule being bent, on purpose.** `DESIGN-016.md`: "Act two ends with a
hypothesis and a reason to go and look, not with a proof." After B1 the
station confirms which order was seen. It still does not say 016 is in
`BAY 2`; the player still has to open the door. But the hypothesis is now
countersigned. I think that is right, and the design document should say so.

### B2. The last sheet says what you did — and what you did not

**What changes.** Three small edits to the three ending manifests.

1. **Print last shift above this shift, on every ending.** Today only a
   player who opened `BAY 1` and took the paper under the schedule can read
   the ending as an echo. The reader's route never goes there.
2. **Three form rows, the same on every ending, with different answers.** A
   form shows the boxes that were not ticked. That is how a piece of
   paperwork tells somebody that other outcomes existed.
3. **If the player holds the B1 sheet, the manifest says so.**

Walking out alone, having reconciled the junction first:

    ================================
           TRANSFER MANIFEST
    ================================

    LAST SHIFT.

      ITEM 014      LEFT ALONE
      WITNESSED BY  ITEM 015

    THIS SHIFT.

      ITEM 016      LEFT ALONE
      WITNESSED BY  017

      DEPARTURE WITNESSED  YES
      DEPARTURE DISPUTED   NO
      RECORD CORRECTED     YES

    ITEM 017 CORRECTED ONE RECORD
    AND SIGNED ANOTHER.

    ITEM 017 WENT OUT AT 02:15.

    ================================

That sentence is the alone ending finally meaning something: you knew, it is
on file that you knew, and you signed. A guesser who walks out alone gets
`RECORD CORRECTED NO` and no sentence. Out together reads `WITNESSED NO /
DISPUTED YES`, and `WITNESSED WITHDRAWN` for a player who signed first.

Also: the ending footer says `PAPERS 06`. Make it `PAPERS 06 OF 12`. Four
characters that tell a player there was more to find.

**Why.** Brief problem 3. It costs no new state — every row is read from
flags and papers the player already has — and it stays inside the rule that
the ending is a document and not prose.

**Cost.** Two hours. Three record functions and one line in
`receipts.ending`.

**Tests it breaks.**

- `PlayedEndToEnd.test_walking_out_alone_hands_over_the_shift_manifest` —
  it asserts `LAST SHIFT.` is *not* on the roll. That assertion is the old
  design; replace it with one that says it is.
- Possibly the exact-spacing assertions in the same test (`"  WITNESSED BY
  017"`): keep last shift and this shift in separate blocks so the column
  widths do not change. Run it and see.
- `DESIGN-016.md`'s table of last receipts goes out of date. Update it in the
  same commit.

**Tests it must arrive with.** Each ending prints both shifts; the three form
rows are on all three manifests; `RECORD CORRECTED YES` appears only for a
player holding the reconciled sheet; every line fits 32.

### B3. Three repairs

Small, safe, each with a test. Do these first as a warm-up.

**a. Do not print `AWAITING WITNESS` to somebody who has just signed.** Skip
the 02:14 announcement once the player has `signed` or `released`.
*Cost:* one condition. *Breaks:* nothing;
`test_the_departure_desk_prints_by_itself…` uses a route that has not signed.
*New test:* sign at 02:13, assert `NO DOOR HAS MOVED` is not on the roll
after `YOU SIGN`.

**b. Close the zero-guess bypass.** Set a flag when the player first stands
at the grille (`bay2_01`). In `disputed_01`, offer `GO DOWN FOR 016` only to
a player with that flag; anyone else gets `GO DOWN AND FIND 016`, which leads
to the junction. They then open doors like anybody else, and they get the
reunion scene they currently miss.
*Cost:* one flag, one extra choice entry. *Breaks:* nothing expected —
`test_signing_and_then_taking_it_back` visits the grille first, and
`ARunCanAlwaysStillBeFinished` should still pass because the junction always
leads to `BAY 2`. *New test:* sign, withdraw, never been below: the next room
is the junction, not `BAY 2`.

**c. A reprint of the witness slip keeps its time.** Store the minute of
signing on the player when `signed` is set; print that.
*Cost:* two lines, plus the attribute on `records.Nobody`. *Breaks:* nothing.
*New test:* sign, walk, reprint, one `SIGNED` time on the roll.

### B4. Dress the table

Not design, but it decides whether the design is seen. From the project's own
notes, these are still open one week out:

- **Print timing has never been measured against the printer.** The game
  holds the menu back for a calculated number of seconds. If the guess is
  short, choices appear while paper is still moving; if long, the game feels
  broken. Time one long receipt. Ten minutes.
- **The Pi must be taught the school network at home.** `SHOWCASE.md` says
  so. This cannot be done on the day.
- **Bring a finished run, laid out.** A full run is twenty minutes and most
  visitors will give it four. Pin one complete run to a board in order, last
  sheet face down. The object is the pitch; let people read it without
  queueing. No code.
- **Paper.** A reader's run is about 450 printed lines, a thorough one about
  610. Budget seven runs to a roll and practise changing one.
- **Have the 015 answer ready** (D8).
- **The narrator stays off**, as `SHOWCASE.md` already says.

### Explicitly not before Dec 9

Each of these is a good idea or a tempting one. Each rewrites routes, moves
times, or needs a playtest cycle there is no room for.

| Do not | Because |
| --- | --- |
| Touch the clock, or the cost of a walk | The author already ruled on it, and it invalidates every timing in the design doc |
| Re-evaluate menus after a `take` | Correct now that paper carries no menu — but every scripted route changes |
| Make the dispute cost something (A2) | New scenes, new timings, needs playtests |
| Rewrite the junction sheet's note (A3) | Four test classes pin its wording, and it is the tutorial |
| Rename `CHAPTER 01` | Strings asserted in tests; decide what to *say* instead (see Q2) |
| Carry outcomes between runs (A4) | The best showcase feature on this list. Still no |
| Any narrator work | One scene of twenty-one, nothing depends on it |
| Take explanation back off the sheets | Comprehension is not yet proven once |

---

## AFTER DEC 9

In the order I would do them. This is where "sellable" lives.

### A1. Make the paper the controller

**What.** Every receipt carries a short code — a barcode, with a cheap USB
scanner, which is a keyboard as far as the game is concerned, so replay stays
deterministic. The machine stops asking for numbers and starts asking for
*documents*: `PRESENT YOUR EVIDENCE`. The player chooses which sheet off
their desk to hand back. The judgement is which paper, not which digits.

Then typeset for the desk: put the time column at the same character offset
on the gate slip and the junction sheet, so that laying one beside the other
physically lines `02:09` up with `02:09`. At 32 fixed-width characters this
is free, and it is a puzzle no screen game can have.

**Why.** D4. This is the product's one unfair advantage and the chapter uses
it three times. B1 becomes "scan the two sheets that agree".
**Cost.** A week. Touches every prompt. **Tests broken:** `TypedAnswers`,
`PRINTED_ON`, every scripted route that types an answer. Adds a hardware
dependency that must stay optional (typed codes as the fallback).

### A2. Make the dispute cost what the terminal says it costs

**What.** Build the corridor the design document describes. After the plan
is cancelled, walks with 016 cost two minutes, the corridor is four or five
rooms long, and the 02:35 notice is tuned to print while the two of them are
in it. Replace the `told_016` checkbox (D7) with an actual two-person beat at
the door.

**Why.** D3. Today the right choice is free. A choice with no price is a
comprehension check. This is also what finally makes a reader's saved
minutes worth something — at the end, where it is dramatic, instead of at
the junction, where it punished the wrong player.
**Cost.** Three or four days and a full playtest cycle. This overturns the
12/2 decision "the clock was left alone", so it needs the author's say.
**Tests broken:** both shortest-route tests, every route through
`release_01` and `walk_01`, `ARunCanAlwaysStillBeFinished` needs the clock
modelled.

### A3. Give the explaining to 015

**What.** The station's sheets go back to saying only what a machine would
say. The explanation — orders against events, people as items, *you are
017* — moves into pencilled notes in the `hand` typography, left on the
station's own paper by last shift's witness, who signed and never got out.

**Why.** D6 and D8 at once. The tutorial becomes the second layer of the
story, the station gets its one voice back, and the sharpest question the
paper asks gets an answer the player finds rather than is told.
**Cost.** Mostly writing, and it is the author's writing to do. Two days.
**Tests broken:** `ThePlayerIsToldTheirOwnNumber`,
`EachSheetSaysWhichKindOfPaperItIs`, `WhoThePeopleOnThePaperAre`,
`ATableSaysWhatItsColumnsAre` — rewritten against the new home of each
sentence, not deleted.

### A4. Last shift is the last player

**What.** The old manifest in `BAY 1` stops being fixed text. It is the
previous run's real ending. Somebody who walks out alone leaves `LEFT ALONE /
WITNESSED BY` for the next visitor to find. Two people out leaves `NO
DEPARTURE WAS WITNESSED`, and the next player learns it can be done.

**Why.** It is the premise turned on the audience: every player becomes the
precedent. At an exhibition it makes strangers part of each other's game. It
is also the honest form of the `[graft] The number carries across runs` note
already in the design.
**Cost.** A day, plus a decision about determinism: a pinned default when
there is no history, so tests and first runs are stable.
**Tests broken:** `test_the_old_manifest_places_014_and_015_in_time`, and the
`LEFT ALONE` echo needs rethinking because the old manifest now varies.

### A5. Coins buy explanation, not copies

**What.** The plain-words notes come off the sheets and go behind the desk:
`ASK WHAT KIND OF SHEET THIS IS (1 COIN)`. Reprints become free.

**Why.** D5 and the dead economy in D4. It restores the puzzle for players
who want one, keeps the rescue for those who do not, and nobody is punished:
the help is asked for rather than imposed. Do this only after A3, and only
once playtests show the base chapter is understood.
**Cost.** A day. **Tests broken:** everything under
`EachSheetSaysWhichKindOfPaperItIs`, the reprint and coin tests.

### A6. Open on the station, not the shelter

**What.** The first sheet out of the printer, before any card, is the
station's own: a departure, dated later than the clock, waiting for a
witness. The shelter and the note come after.

**Why.** The hook is at walk five, about four minutes in. Three rooms and a
copied key code come first. A stranger at a table decides in thirty seconds.
**Cost.** A restructure of act one; two days and new routes throughout.
**Tests broken:** `OPENING` and everything built on it, the welcome-card
tests.

### A7. Decide what the product is

My view, as opinion: this is an **installation piece**, not a download. The
printer is the game. Its realistic path is exhibition first — festivals and
venues that show alternative-controller work, galleries, escape-room and
museum commissions — and a small-batch kit second. A screen-only port would
sell the one thing that makes it worth buying.

That shapes the content. The unit is a twenty-minute sitting that leaves the
player holding a strip of paper they keep. A full work is five or six of
those in one station — "shifts", each built on a different pair of documents
that disagree — joined by A4's chain of witnesses. One complete shift is the
right thing to have built first.

It also settles the narrator. Keep it as coursework, where the measured
findings are genuinely good. Do not ship it. The repo's own numbers say that
on the one scene where nothing depends on it, it mostly paraphrases the
author.

---

## Ranked order

By value, before the showcase:

1. **B0** — play it. Nothing else on this list is known to be needed until
   somebody has.
2. **B1** — reconcile. The one new mechanic. Fixes the fault the chapter is
   organised around.
3. **B2** — the last sheet. Makes B1 pay, and answers "what did I do".
4. **B3** — the three repairs. Lowest value, lowest risk; build them first.
5. **B4** — the table.

If only one thing gets built, build B1 without its options. If B1 is not
passing its tests by Friday night, drop it and ship B2 and B3 alone; B2 works
without it (the `RECORD CORRECTED` row simply waits).

A calendar that leaves room to be wrong:

| Day | Do |
| --- | --- |
| Thu 12/3 | B0, first sitting, on the real printer. Time the printer. Teach the Pi the school network |
| Thu 12/3 – Fri 12/4 | B3, then B1, then B2. Tests green after each |
| Sat 12/5 | B0 again: two outside players on the new build |
| Sun 12/6 | Fix only what those two broke. **Freeze at night. Tag it** |
| Mon 12/7 | Full rehearsal: Pi, printer, a phone as the screen. Print and pin the display run |
| Tue 12/8 | Paper rolls and cables. No code |
| Wed 12/9 | Showcase |

After: A1, A2, A3, A4, A5, A6, in that order, with A7 decided before A1
starts because it changes what A1 is for.

---

## Rules this document proposes to break, said out loud

| Rule | Where | What I propose |
| --- | --- | --- |
| No sheet says both `ARRANGED` and `HAPPENED` | docstring in `EachSheetSaysWhichKindOfPaperItIs` | B1 prints the one sheet that does, and only a witness can cause it |
| Act two ends with a hypothesis, not a proof | `DESIGN-016.md`, `records.gate_log` comment | B1 lets the station countersign the hypothesis. It still does not say where 016 is |
| `LAST SHIFT.` is only on the desk of a player who went to `BAY 1` | `test_walking_out_alone_…` | B2 prints it on every ending |
| The way back is the last thing on a menu | convention, not tested | B1 appends below it until routes can be rewritten |
| The clock was left alone | decision log, 12/2 | A2 reopens it, after the showcase, with the author's agreement |

The three load-bearing constraints in the brief are all kept by everything in
BEFORE. No story reaches the screen: B1's label and prompt are menu, its
reply is one line of `said`, and what happened is on paper. Every number on a
new sheet comes from `records.py`. Every proposal names its tests.

---

## Questions only the owner can answer

1. **Is it acceptable that B1 can be guessed in three tries?** I think yes,
   with B1b. If no, the alternative is to ask for two things at once, which
   starts to hurt the player who cannot read the sheets.
2. **What do you say when someone asks if there is a Chapter 02?** My
   suggestion: "This is a complete short piece, and the first of a format."
   Leave the strings alone until after.
3. **Where is 015?** Not to build. To know.
4. **Do you want A2?** It is the proposal that most changes what the chapter
   is — from a place to wander into a place with an ending you can fail at
   the last door. I think a finished game needs it. You ruled against its
   cousin on 12/2 for a good reason, and that reason still holds until the
   chapter has been understood by somebody at least once.

---

## 2026-12-02, later — decisions after review

The owner handed the four questions above to the designer session and the
coordinating session to settle between them. This section records what was
decided and what changed. **Where it disagrees with the text above, this
section wins.** The text above is left as written so the disagreement stays
visible.

Nothing here is built. The owner sees these decisions first, and B0 comes
before B1 regardless.

### What was checked and corrected since the document was written

- The correction to the brief's `02:18` against `02:21` was replayed
  independently and stands. The brief and the 12/2 decision row are corrected,
  with the error recorded rather than deleted.
- **B3a and B3c are fixed and committed** (151 tests to 154). The 02:14
  announcement is no longer printed to somebody who has signed, and the
  witness slip dates itself from the minute of signing.
- The witness-slip bug was **live, not latent**. The route from a signature
  back to the reprint desk goes through the empty release: `signed_01` →
  `TAKE IT BACK` → `disputed_01` → `GO DOWN FOR 016` → `release_empty` →
  `TELL THEM THE PLAN` → `bay2_01` → `GO BACK UP` → `junction_01` → `desk_01`
  → `reprint_01`. Before the fix it printed `SIGNED 02:14` and then
  `SIGNED 02:20`; replayed after the fix, both copies say 02:14.

### The four decisions

| | Decision | What was argued, and why it fell this way |
| --- | --- | --- |
| **Q1** | Build B1. It can be guessed in three tries and that is accepted. Tries are unlimited, free and unrecorded. One record prints, on the right answer. | Proposed and rejected: the record carrying a count of tries, or one record per attempt. The player with three tries on their souvenir is not the guesser — the guesser uses the keypad and never touches this choice. It is the reader who struggled. It would also charge for a typo, against the standing rule that reading is free. Wrong tries may teach on the screen and vanish (B1b). |
| **Q2** | Drop the number, keep the title: `THE LOST SIGNAL`, and an ending line in the station's word, `END OF THE SHIFT` (wording the author's). Said aloud: *"It is one shift. The station has had others. The next one is not built."* Change the strings **last**, after B1 and B2 are green. | "Chapter one is shift one" was proposed. The shift framing is right, but there was a last shift, so this is not the first; and if the paper says `CHAPTER 01` above a manifest headed `THIS SHIFT.`, the paper contradicts her out loud. A player checks that once and stops trusting. |
| **Q3** | 015 signed last shift, 014 really left, and 015 was still inside at the handover. **015 is the Filed ending.** Nothing new is written. The existing sentence — `ONE WENT OUT. THE WITNESS DID NOT.` — travels to every ending through B2. | "The player is becoming 015 by signing" was proposed. The alone ending refutes it: 017 signs and walks out, so signing is not what trapped 015. `NOTHING INSIDE.` is the station's claim about 015 and about a filed player in the same words. No line may have the station say 015 is inside; it cannot know that. |
| **Q4** | No A2 before 12/9. Afterwards, only once a playtest has produced one player who can say what the chapter was about. | Agreed by both without argument. |

### What the designer changed their mind about

- **B3b, the bypass, is withdrawn.** It was called a hole. It is not:
  `PLAN CANCELLED` prints `BAY 2 RELEASED`, so the station tells a repentant
  signer which door, on paper. That is a legitimate second road. What it
  really costs is the reunion scene, which is a writing matter for later.
  Under B2 that player's manifest reads `WITNESSED WITHDRAWN` and
  `RECORD CORRECTED NO`, which is an accurate account of their night.
- **Renaming `CHAPTER 01`** moves from "not before 12/9" to before, last in
  the queue. B2 puts the mismatch on the last two sheets of every run.
- **`PAPERS 06 OF 12`, B1b and B1c** are demoted to "only if there is time
  after the 12/5 playtest".
- **The code freeze is the night of 12/6**, as in the calendar above. 12/7
  and 12/8 are hardware: print timing is uncalibrated and the Pi has never
  been on the school network.

### B0, as something to do tomorrow evening

One evening, one person, the build as it stands tonight, the real printer.

- **Who.** Somebody who has not read the repository, not seen it played, and
  is not in the course. Not the author, and not the first outside player.
- **What they are told.** One sentence and no more: *"It prints the story;
  the screen is the map. Play until it ends."* Then sit behind them and say
  nothing — not when they are stuck, not when they ask. Write down every
  question they ask out loud and the time on the game clock when they ask it.
- **Afterwards, before explaining anything,** ask the four questions under B0
  above and write the answers down in their words.
- **It passes if** they can answer two of them without help: *which line on
  which sheet told you where 016 was*, and *what did you do at the terminal
  and what else could you have done*. An answer that points at paper is a
  pass even if it is the wrong paper. "I just tried the doors" is not a
  failure of the player; it is the measurement B1 exists to change.
- **Whatever happens, do not fix anything that evening.** Write what they
  said into `docs/` and build B1 the next day as planned. One player decides
  nothing by themselves; the two on 12/5 play the build with B1 and B2 in it,
  and the three runs are read together.

### The minimal build, as agreed

Order of work: B1, then B2, then the Q2 strings. Tests green after each.

**B1 — about three hours with tests. No engine change.**

| File | Change |
| --- | --- |
| `records.py` | New `reconciled(player)`, as typeset under B1 above. No timestamp on it, so a reprint cannot drift. One entry in `records.ALL` |
| `pocketquest.py` | `PAPERS["reconciled"]`, named `JUNCTION / RECONCILED` to match its heading. Two lines of prose in `junction_01` grounding the label. One choice **appended last**: `asks` for `02:09`, `take: "reconciled"`, `unless: "reconciled"` |
| `test_chapter.py` | `"02:09": "junction_sheet"` in `PRINTED_ON`, or `test_every_answer_the_chapter_asks_for_is_printed_somewhere` fails. Reword the docstring of `test_the_pair_the_chapter_is_read_from_does_not_say_both`. New tests: only a right answer prints it; it marks exactly one order as seen; it is the only record saying both kinds; a run that ignores it reaches all three endings; one run end to end |

No scripted route changes, because no existing letter moves. Not in the
minimal build: wrong-answer replies, 016's line, any terminal variant, any
count of tries.

**B2 — about two hours.**

| File | Change |
| --- | --- |
| `records.py` | One helper for last shift's rows **and its sentence**, used by `old_manifest`, `out_alone`, `out_together` and `filed`, so there is one copy. Three form rows on each ending, read from flags that already exist. `CORRECTED ONE RECORD AND SIGNED ANOTHER` on the alone ending for a holder of the B1 sheet. The widest row, `DEPARTURE WITNESSED  WITHDRAWN`, is exactly 32 with its indent |
| `test_chapter.py` | `test_walking_out_alone_hands_over_the_shift_manifest` asserts `LAST SHIFT.` is absent: invert it, and check its exact-spacing assertions. New tests: both shifts on every ending; the three rows on all three manifests; `RECORD CORRECTED YES` only with the sheet |
| `docs/DESIGN-016.md` | The table of last receipts |

**Q2 strings — fifteen minutes, last.** The title, the ending line, and the
assertions that quote `END OF CHAPTER 01`. No routes.

**Does it fit.** One working day for all three.

| Day | Do |
| --- | --- |
| Thu 12/3 | B0, evening. Time the printer; teach the Pi the school network |
| Thu 12/3 – Fri 12/4 | B1, B2, strings |
| Sat 12/5 | Two outside players on the new build |
| Sun 12/6 | Fix only what they broke. **Freeze at night. Tag it** |
| Mon 12/7 – Tue 12/8 | Hardware and rehearsal only. No code |

If B1 is not green by the night of 12/4, ship B2 alone. It stands without
B1: the `RECORD CORRECTED` row reads `NO` for everybody and waits.
