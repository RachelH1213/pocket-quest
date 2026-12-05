# Chapter 01 — outside playtest and review

The central puzzle works, but not by the route the design builds for it: the one
receipt that is supposed to turn `BAY 2` from a surviving line into an observed
event does not say what the design says it says, and I picked the right door by
elimination — the exact habit `docs/DESIGN-016.md` says the scene must not teach.

Played blind on 2026-12-01 with `POCKETQUEST_PAPER` writing to a file,
narrator off, on the local repo at `b158aba`. Both endings reached. I opened no
design document, no `records.py` and no scene data until phase 1 was finished.

---

## Phase 1

### The door question (written before sending the answer; not revised)

**I am choosing BAY 2.**

The lines I am choosing it from. From the junction sheet the departure desk
printed at the red light:

    WHERE THIS DOOR SENDS THINGS.

      01:55  ITEM 016  BAY 1
      02:09  ITEM 016  BAY 2
      02:10  ITEM 017  BAY 3

From the gate slip:

      ITEM 016  CAME IN  02:08
      ITEM 017  CAME IN  02:11

    THE LENS PAST THIS DOOR SAW
    SOMETHING GO BY.

      02:09
      02:12

From the scene receipt in front of me:

    All three are shut. You have
    not been through any of them.

My reasoning, as it stood at the time: 016 came in the gate at 02:08, passed
the lens at 02:09, and the junction sent 016 to BAY 2 at 02:09. Two
independent records agree on 02:09, so BAY 2 is 016's live trail and the most
recent place the station put 016.

BAY 3 I rejected because that line carries my own number at 02:10 — a minute
when I was still at the glass gate — and the receipt says I have not been
through any of these doors. So that line is not a record of me; it is the
station's plan for me. Opening it would be doing what I am told.

BAY 1 I rejected as a destination but noted as the thing that does not fit:
01:55 is thirteen minutes before 016 came in through the gate, and the gate
"prints what goes through it". Either there were two things called 016, or
016 was already inside before 016 arrived. That contradiction, not the bay
number, is what I think the chapter is actually about.

### The run, in order

Shelter: read the note, searched, took the key, followed the footprints.
Gate: typed `GK-194`, tore off the slip, went on. Red light: tore off the
departure slip, answered `02:08` at the desk and got the junction sheet, then
went down and opened `BAY 2`, found 016, asked what happened, told them I would
be back. Then `BAY 1` (schedule and manifest), `BAY 3` (the turning gear and the
dust), the main exit (the out-log), and back to the terminal. Disputed. Typed
`02:08` and `H-27`. Took the cancelled plan, went down for 016, walked out
through the service corridor. Second run: straight to the terminal, signed,
took the witness slip, walked out alone.

### What I concluded, before reading anything

That the station's departure record is a fiction and the witness signature is
what makes it true — and, separately, that signing would not get me out either.
The second half came from two receipts nobody made me take:

- `TRANSFER MANIFEST`: `LAST SHIFT. / ITEM 014 LEFT ALONE / WITNESSED BY 015`
- `MAIN EXIT`: `ITEM 014 WENT OUT 01:12` / `NOTHING SINCE.`

015 witnessed 014 out, and the main exit has printed nothing since. So last
shift's witness never left by the door they signed for. The terminal's
`CONFIRM 016 HAS LEFT: opens your exit` is the same offer 015 took, and the exit
log is the receipt for how that went. That is what made me dispute. It is also,
as far as I can tell, not what the chapter believes — see the questions at the
end.

The thing I never resolved: where 015 is. Nothing in the chapter answers it,
and it is the sharpest question the paper asks.

### 2. Where I did not know what I was being asked

- **`OPEN WHICH BAY` / `bay 1, bay 2 or bay 3`.** I did not know whether to type
  `2`, `BAY 2`, or `bay two`. I guessed `2`. Both work, but nothing said so.
- **`ASK THE DESK WHERE 016 WENT`** reads like a conversation and is a lookup
  form. I expected an answer about 016 and got a prompt about the gate.
- **`ASK WHAT HAPPENED`** at the grille. I asked a person a question and the
  machine answered with a lock specification. 016 never says anything.
- **`COINS 03`** sat on the screen and on every receipt for the whole first half
  with nothing to spend on. `REPRINT SOMETHING (1 COIN)` appeared at the red
  light only on my fourth visit. Until then I assumed coins were a scoring
  number.
- **`PAPERS 02`** on the screen while five slips were on my desk. The counter
  means something other than paper and never says what.

### 3. Where I had to guess, or the game assumed something it had not told me

- The handover at 02:40 is on two receipts as a deadline. Nothing ever told me
  whether minutes were running out, and it turned out nothing was at stake —
  see broken #4. I played the middle of the chapter in a hurry for no reason.
- `TRAVELER 016`, `ITEM 016` and `PLAYER 017` all appear. I had to decide for
  myself that they were one kind of thing.
- At the terminal on my second run, the receipt in my hand described
  `DISPUTE THE RECORD` and the screen offered only `SIGN IT` and `GO BACK`.
  I assumed I had hit a bug. See broken #2.
- Nothing printed at 02:14. The departure slip said 016 leaves at 02:14 and
  needs a witness; the clock went past 02:14 while I was in `BAY 1` and no paper
  and no screen said anything had or had not happened.

### 4. Typed and rejected or ignored

- `GK194` (no hyphen) → `not that code.` `XX-999` → same. `gk-194` lowercase was
  accepted. Code entry says something when it refuses, which is good.
- A letter not on the menu — I sent `X` at the red light — is swallowed with no
  message at all; the same prompt comes back. Over two long runs I lost well
  over a hundred inputs this way without a word from the game.
- Pressing a one-shot choice again gives `you already took that one.` but the
  choice stays on the menu, so the receipt in my hand lists actions that are
  used up.
- Leaving a prompt with a bare Enter gives `left it.` and costs nothing. That is
  good and I used it.

### 5. Where I could not go forward

No hard lock in either completed run. One soft lock I walked into deliberately
on the second: having skipped `TEAR OFF THE SLIP` at the gate, I signed, then
tried `TAKE IT BACK`, and was asked `WHEN DID 016 COME IN / the gate printed
it`. The gate slip was never printed, there is no choice anywhere that walks
back to the gate, and the reprint desk only copies paper you already hold. The
run could only end alone. See broken #3.

### 6. Paper

The complete run printed **33 pieces of paper**, about 770 lines — call it two
and a half metres of a fifty-foot roll, one sixth of a roll for one chapter. The
short run printed 10.

I would have kept 10 of the 33: the welcome card, 016's note, the glass key, the
gate slip, the departure slip, the junction sheet, the service door receipt, the
schedule, the manifest, the exit log, and the two endings. That is 12 by that
list, and the welcome card and the cancelled plan are the two I would have
hesitated over.

The rest were scene receipts, and **ten of them were duplicates** —
`THE JUNCTION` came out four times, `UNDER THE RED LIGHT` four times,
`THE WITNESS TERMINAL` and `BAY 2` twice each. In a loop between the shelter and
the gate I printed eight identical copies of `UNDER THE BENCH`.

---

## What works

- **The player's own line catching the machine out.** `02:10 ITEM 017 BAY 3`
  against `All three are shut. You have not been through any of them.` landed
  exactly as designed. I caught it firsthand, with nothing taken on trust, and
  it is the reason I distrusted the rest of the sheet. Keep the junction scene's
  last line word for word.
- **`THIS NEEDS A WITNESS BEFORE IT CAN HAPPEN`** on the second receipt. Five
  words, and I understood the chapter's rule from them before I understood the
  plot.
- **`LEFT ALONE`** on the old manifest. Two readings, both true, neither stated.
  The best line in the chapter, and the fact that it is in an optional room
  under another sheet is right.
- **`BAY 3`.** A room with nothing in it but a turning gear and undisturbed
  dust, which is the only physical confirmation that the main exit's traffic is
  fictional. It earns its place and it is the quietest scene in the chapter.
- **Two kinds of typography.** 016's note in mixed case with an indent came out
  of the same printer as the boxed tables and read as a different object
  instantly. No explanation needed.
- **The terminal states its own costs in plain words**, and both costs are real:
  a certain exit alone, or an unproven one with somebody else. The menu at the
  climax is a judgment, not a lookup. That part of broken #2 is right.
- **`left it.`** Walking away from any prompt costs nothing and returns you to
  the room. The promise that a slow reader never loses holds.
- **The spare key.** Arriving at the gate without the key gives a scene with one
  exit and a tag telling you where the spare is. The obvious act-one dead end is
  closed properly.

---

## What is broken

### 1. The lens reading does not corroborate `BAY 2`, so the central inference is only available by elimination

**What it is.** `records.gate_log` in `records.py` prints:

    THE LENS PAST THIS DOOR SAW
    SOMETHING GO BY.

      02:09
      02:12

The design (`docs/DESIGN-016.md`, act two, scene 04) specifies:

    THE SENSOR PAST THIS DOOR SAW
    SOMETHING CROSS THE JUNCTION
    AT 02:09.

and explains why: *"Something physically crossed the junction at 02:09, and
02:09 appears once. That makes `BAY 2` an event rather than a survivor."*

Two things were lost. The word **junction** is gone, so the reading is attached
to a lens the player has just watched blink three feet past the gate — it
corroborates that 016 walked down a corridor, which nobody doubted. And the
build adds a **second** reading, `clock(player.came_in + 1)`, so 02:09 does not
appear once. It appears in a pair with my own 02:12.

**Why it matters.** I read the pair as a one-minute lag: 016 in at 02:08, past
the lens at 02:09; me in at 02:11, past the lens at 02:12. A rhythm, not a
contradiction. Nothing in it pointed at a bay. So I chose `BAY 2` because it was
016's surviving line — *"the most recent place the station put 016"* — which is
precisely the habit the design says this scene exists to prevent: *"Ruling out
`BAY 1` and taking `BAY 2` by elimination would teach the player to trust
whichever printed line survives — the exact habit act three needs them not to
have."* I then walked into act three distrusting the departure slip anyway, but
for a different reason I found two rooms later, on paper the chapter does not
require me to pick up.

**Fix.** In `records.gate_log`, drop the `clock(player.came_in + 1)` row, and
name what the lens watches:

    THE LENS PAST THIS DOOR SAW
    SOMETHING CROSS THE SPLIT
    BELOW, AND NOTHING ELSE
    TONIGHT.

      02:09

One reading, one time, and `AND NOTHING ELSE TONIGHT` doing a second job: 016
went down once and has not come back up. For the vocabulary rule, `gate_02`'s
prose has to show the split first — see Prose below.

### 2. The paper offers a judgment the screen withholds

**What it is.** `desk_02`'s scene text describes both roads in full, including
`DISPUTE THE RECORD: cancels the plan. Your exit is written on the same plan and
goes with it.` The `DISPUTE IT` choice carries `"requires": "lock_receipt"`. A
player who has not been to `BAY 2` gets a receipt describing a choice and a
screen offering `SIGN IT` and `GO BACK`.

I hit this on my second run and assumed the game was broken.

**Why it matters.** The comment directly above that scene says *"The
consequences are in the scene, not on a slip the player might not have taken: a
condition that can change while they are standing here cannot gate a choice,
because the letters were printed on the receipt in their hand."* The scene then
does the thing the comment forbids, and it does it at the one moment where paper
and screen disagreeing is most expensive. It also means the chapter's judgment
is invisible to exactly the player who has read least — the one who most needs
to be told there is a second road.

**Fix.** Keep the gate, but make it a signpost instead of a contradiction. Give
`desk_02` a second text for the ungated case (the scene already supports
conditional choices; this needs conditional prose, or a separate scene id
reached when `lock_receipt` is absent):

    The cursor has not moved
    since you got here.

    CONFIRM 016 HAS LEFT:
    opens your exit, and shuts
    every service door.

    TO DISPUTE A RECORD THE DESK
    WANTS THE NUMBER OFF THE
    DOOR IT IS HOLDING SHUT.

Then the receipt in the player's hand sends them somewhere instead of lying to
them.

### 3. The gate slip cannot be recovered, and two later prompts need it

**What it is.** `gate_02` offers `TEAR OFF THE SLIP` or `GO ON TO THE RED
LIGHT`. Taking the slip is optional. Once the player is at `desk_01` there is no
route back: `PLACES["gate"]["links"]` is `["desk"]` and `desk_01`'s choices are
the two slips, the main exit, the junction, the terminal and the reprint desk.
Nothing walks back to the gate.

Three prompts then ask for `02:08`, hinted `the gate printed it`:
`ASK THE DESK WHERE 016 WENT`, the `DISPUTE IT` pair, and the `TAKE IT BACK`
pair. The reprint desk builds its menu from `player.inventory`, so it can only
copy paper you already hold — it cannot print a slip you never took. And the
reprint desk itself carries `"requires": "desk_slip"`, so a player who skipped
both slips cannot even reach the safety net.

**Why it matters.** The design says plainly: *"a player who has lost the gate
receipt can walk back for it, or pay a coin for a reprint."* Neither is true in
the build. A player who walks past one optional choice in act one loses the
junction lookup, the dispute and the withdrawal, and can only finish alone —
with no message explaining why. I reproduced it.

**Fix.** Three small ones, any of which closes it; I would do all three.
Add `{"label": "BACK THROUGH THE GLASS GATE", "goto": "gate_02"}` to `desk_01`.
Drop `"requires": "desk_slip"` from the reprint choice. And let the reprint desk
offer anything the station has *printed* this run, not only what is in the
inventory — the fiction is a station reprinting its own records, not a
photocopier.

### 4. The clock is cosmetic — nothing in the game ever reads it

**What it is.** `records.HANDOVER = 160` is printed on the service door receipt
and the schedule, and `LEAVES_016 = 134` on the departure slip. Neither is ever
compared to anything. In `pocketquest.py`, `player.minute` is incremented at one
line (957) and rendered by `screen.py` and `web.py`. There is no other reader.
`grep -rn HANDOVER --include='*.py'` finds four print sites and no test.

**Why it matters.** Three separate pieces of the design are load-bearing on it.

- *"Walking to a wrong bay and back costs two minutes. **This is the reason the
  clock exists** — guessing `BAY 1`, `BAY 2`, `BAY 3` in turn now costs more
  than reading the two receipts."* I opened all three bays at no cost. Brute
  force is free, which removes the price from the one piece of reasoning in the
  chapter.
- *"At 02:40 the service door locks and the player is in **Out alone**."* There
  is no such transition. I walked a loop until well past the designed budget and
  nothing happened.
- *"In the last scene the clock stops being an accountant and becomes the
  antagonist."* In the build, `release_01` → `walk_01` → `ending_together` are
  three consecutive one-option scenes with no deadline behind them. The last act
  is a cutscene printed on paper.

Nothing in the chapter can be lost. That is why the ending choice, which is
otherwise good, costs nothing to get wrong.

**Fix.** One check, at the top of the scene loop in `play()`: if
`player.minute >= records.HANDOVER` and the player is not already on an ending,
route to the handover outcome. Then decide the outcome — see #5 and the
questions. Separately, print something at `LEAVES_016`: the desk should hand
over one slip when the clock passes 02:14 saying the departure is still
`AWAITING WITNESS`. That beat is the design's own payoff for the opening
mystery (*"the time on the paper has gone by and the world has not caught up"*)
and at the moment it happens silently or not at all.

### 5. The two endings mean different things on paper, but neither can be failed — and `Filed together` is what fixes that

**What it is.** The endings do differ, and the difference is well chosen.
`ending_alone` prints the station's verdict:

       017 / OUT
       016 / DEPARTED ALONE

which is `ITEM 014 LEFT ALONE / WITNESSED BY 015` happening again with the
player's number in the witness column. That is the chapter's thesis landing on
paper. `ending_together` prints no paperwork at all — only prose, and the
handover bell "for a station with nobody in it".

**Why it matters.** The choice at the terminal is between two guaranteed
successes. Disputing costs your exit in the fiction and costs nothing in play:
you still walk out, two scenes later, with no risk in between. So the terminal's
stated price is a claim the game does not collect.

**On the cut third ending.** `Filed together` is worth building, but not as a
fourth ending — as the consequence of #4. Once the handover is a real deadline,
`Filed together` is the only thing that makes `DISPUTE` a gamble, and it is the
cheapest possible use of the work: one scene and one record. Without it, wiring
the clock up has nowhere to send a slow player except the ending they were
trying not to take, which is the design's current answer and is weaker — being
slow should not hand you the other ending's receipt. Build the clock check and
`Filed together` together, or neither.

**Fix.** Make both endings print the station's paperwork as a record rather than
as prose inside a story receipt. `ending_together` gets `017 / OUT` and
`016 / OUT` with the same time on both, which the design already specifies and
the build does not do. That also moves three-digit numbers out of prose, which
the project's own rule requires.

Also: `signed_01` sets `"flag": "signed"` and nothing ever reads it. The
withdrawal routes to `disputed_01`, the same scene as a straight dispute, and
prints the same `PLAN CANCELLED`. The design's *"Signed, then came back"* —
*"One receipt holding both `DEPARTURE CONFIRMED` and `WITNESS WITHDRAWN`"* —
does not exist. The design's ending table claims three built endings; two are
built. Either build the third receipt (it is one `records.record` call, gated on
a flag that is already being set) or cut it from the table.

### 6. Every scene receipt reprints on re-entry

**What it is.** `play()` calls `receipts.story(...)` once per loop iteration, so
re-entering a place reprints its scene, choices and all. Ten of my 33 slips were
duplicates. Looping between two rooms printed eight identical copies of
`UNDER THE BENCH`.

**Why it matters.** The design's test is *"Would the player still want to be
holding this ten minutes from now?"* A second copy of a room fails it by
definition, and the cost is not only paper — each one is several seconds of
standing and watching, which is the scarcest thing in a fifteen-minute chapter.
The hub at `desk_01` is where it concentrates: four passes, four copies of a
five-line scene that has nothing new in it after the first.

**Fix.** Print the scene receipt the first time a scene is entered. On re-entry,
print nothing and let the screen carry the menu — the choices are already on the
screen, and the first copy is still on the desk. If a re-entered scene's menu
has changed (which happens in ten scenes), print a short slip with just the new
choices rather than the whole scene again.

Two smaller cases of the same thing. `shelter_02`'s `TAKE ANOTHER COPY` prints a
full glass-key receipt, free, with no limit — I printed eight — while the
reprint desk charges a coin for the identical service, and the receipt itself
says `DO NOT LOSE THIS.` Charge a coin, or cap it. And the item number is
`len(player.inventory)`, so the same key prints as `ITEM 01` or `ITEM 02`
depending on whether you read the note first; two copies of one object disagree
about what it is.

### 7. 016 never answers the question the player asks them

**What it is.** `bay2_01`'s `ASK WHAT HAPPENED` only does
`"take": "lock_receipt"`. The receipt is a door specification. 016 says nothing
beyond `"Did you get my note?"`. Their explanation — *"016 says the station
printed a number and they went where it said"* — exists only in `walk_01`, which
only happens in the together ending.

**Why it matters.** In the alone ending the player never learns why 016 is
behind a grille. The design's scene 05 has 016 explaining themselves at the
grille, and calls the exchange *"load-bearing, not flavour"*. Worse: `walk_01`
carries `"narrate": True`, and `harness.NUMBERS` rejects any model reply
containing `\b\d{3}\b` — which matches `016`. So the one scene where 016
explains themselves is the one scene the narrator may rewrite, and the harness
forbids the narrator from naming 016 in it. With the narrator on, a reply that
passes is a reply with 016 removed from their own explanation.

**Fix.** Move the explanation to the grille, where the player asked for it. A
short `bay2_02` scene whose prose is 016 answering, with `lock_receipt` taken
there. Draft in Prose below. And take `"narrate": True` off `walk_01` — by the
design's own test (*"whether anything later points back at it"*) that scene is
pointed at by the strap, the split sole and 016's account, so it does not
qualify. `bay3_01` does, and should keep it.

### 8. Dead ends beyond the known one

Four, in order of how likely a player is to meet them.

- **The gate slip, #3 above.** The only one that can end a run's options
  outright.
- **A wasted release leaves `BAY 2` a one-door room.** Dispute without having
  told 016 and you get `release_empty`, whose single choice `TELL THEM THE PLAN`
  routes to `bay2_01`. There, `ASK WHAT HAPPENED` is hidden (`unless
  lock_receipt`, which you must hold to have disputed) and `TELL THEM YOU WILL
  BE BACK` is hidden (`unless told_016`, just set), so the only choice left is
  `GO BACK UP`. I reproduced this. Recovery exists only by accident: walk to the
  terminal and **dispute the already-cancelled plan a second time**, retyping
  `02:08` and `H-27`, which reprints `PLAN CANCELLED` and `ITEM 016 DID NOT
  LEAVE AT 02:14` for a plan that was cancelled five minutes ago. The design
  says *"It costs no coin to try again — the walk back to the grille to say so
  is the whole price"*, which describes a route that is not built.
  **Fix:** give `release_empty`'s `TELL THEM THE PLAN` a `goto` straight back to
  a second release scene, and add `"unless": "released"` to `desk_02`'s
  `DISPUTE IT` so the terminal cannot cancel the same plan twice.
- **`bay2_01` reprints its own scene after the door has come down on 016.** The
  receipt says 016 is `standing` behind a grille and asks `"Did you get my
  note?"` again, immediately after `It comes down again while you are still
  walking.` Not a lock, but the fiction breaks.
- **The reprint desk is gated on an unrelated slip** (`requires: desk_slip`), so
  the mechanism whose entire job is to stop a lost page ending a run can itself
  be missed. Covered in #3's fix.

### 9. Somebody drags a foot behind the glass gate when 016 is already two rooms away

**What it is.** `gate_01`: `On the other side, somebody / drags a foot across
the / floor and stops.` But `CROSSED_016 = 129` — 016 crossed the junction into
`BAY 2` at 02:09. The fastest a player can reach `gate_01` is 02:10 (search,
take the key, follow), and the slowest route puts it later still. By the time
the player is at the glass door, 016 is past the red light, past the junction,
and behind a grille the departure desk is holding shut.

**Why it matters.** It is the one sound in act one, and the design calls it
*"the reason to turn around"* — so it is doing work. It cannot be 016, and a
player who later reconstructs the timeline (which is the whole skill the chapter
teaches) will notice. The chapter's own evidence contradicts its atmosphere.

**Fix.** Make the sound the thing that is actually running: the exit gear in
`BAY 3`, turning with nothing to move. That plants `BAY 3`'s payoff in act one
and the sound becomes true. Draft in Prose below.

### 10. Three names for one thing

`records.departure_desk` says `TRAVELER 016`. Every other record says
`ITEM 016`. The screen and every receipt footer say `PLAYER 017`. The design's
rule is *"The machine always uses the same words... Stable wording is what makes
reasoning off paper possible."*

Being called `ITEM` is the quiet horror of the chapter and `TRAVELER` spends it
at the one moment the machine is making an offer. If that is deliberate it needs
to be the only exception and worth the inconsistency; if not, it is one word.
Either way `PLAYER` on the footer is a fourth vocabulary and should probably be
the player's own word, not the station's.

### 11. Pacing

Fifteen minutes is about right, and act one is the best-paced stretch in the
chapter: five receipts, four of them documents, one real decision. The sag is in
one named place and one named stretch.

- **`desk_01` is a six-option hub with no content of its own after the first
  visit**, and the chapter routes through it four times. Every pass reprints
  `UNDER THE RED LIGHT`, which is five lines of "there is a terminal here". Fix
  with #6, and consider folding `exit_01` into the hub's first visit — the exit
  log is one record and the room exists to hand it over plus one notice.
- **Act three is three one-option scenes in a row** (`release_01`, `walk_01`,
  `ending_together`) and a fourth if you count `disputed_01`'s take-the-plan
  step. Nothing is decided after the terminal. With #4 wired up this becomes the
  tense stretch the design describes; without it, cut `walk_01` into
  `ending_together` and save the paper, as the design's own cut list says.
- **The middle has no beat at 02:14.** The clock crosses the one time the
  chapter has been building towards and nothing comes out of the printer.

---

## Prose

Thirty-two characters a line, and no time, code, three-digit number or door
number in prose. The draft breaks that rule once outright and twice arguably.

### `bay1_01` — states a time, and spends the receipt's own reveal

Current:

    It was printed at ten to two,
    before any of tonight
    happened.

`ten to two` is a time in prose, and the schedule's `WRITTEN AT 01:50` is the
designed punch — the room says it first, in words, so the receipt lands on a
player who already knows. Proposed:

    It was written before any of
    tonight happened. The sheet
    says so at the top.

Same information about *kind*, no figure, and it sends the player to the paper
for the figure.

### `gate_02` — has to show the split before the slip names it

Current:

    A lens the size of a coin is
    set into the wall. It blinks
    once as you pass it, and
    something further down the
    corridor starts printing.

Proposed, so that broken #1's slip can say `THE SPLIT BELOW` without using a
word the player has not met:

    A lens the size of a coin is
    set into the wall. It blinks
    once as you pass it.

    Below, where the corridor
    splits, something starts
    printing.

### `gate_01` — the sound cannot be 016

Current:

    On the other side, somebody
    drags a foot across the
    floor and stops.

Proposed:

    On the other side something
    heavy turns over, and keeps
    turning.

Then `bay3_01`'s `The gear that works the main exit, still turning, with nothing
to move` is the answer to a sound the player heard an act earlier, and act one
stops contradicting the timeline. If the drag has to stay for 016's limp, put it
on the footprints at the shelter, which already carry it.

### `bay2_01` — 016 should answer the question

`ASK WHAT HAPPENED` currently prints a lock specification. Proposed new scene,
reached by that choice, with `lock_receipt` taken here:

    "It read out a number and a
    door and a time. I thought
    it was telling me the way
    out."

    They are not looking at the
    grille. They are looking at
    the strap under it.

No number, and it is the sentence the whole chapter rests on, said by the person
it happened to, in the room where the player asked.

### `desk_02` — see broken #2 for the ungated variant

### The endings' paperwork

`ending_alone` prints the station's verdict as prose inside a story receipt:

       017 / OUT
       016 / DEPARTED ALONE

Those are three-digit numbers in prose, which the rule forbids, and they belong
to the station. Make both endings hand over a record — `records.record("TRANSFER
MANIFEST", ...)` with `THIS SHIFT.` where the old one says `LAST SHIFT.` — so
the echo of `ITEM 014 LEFT ALONE / WITNESSED BY 015` is the same object in the
player's hands, printed in the same shape, one shift later. `ending_together`
gets the same record with both numbers out and the same time on both, which it
currently does not print at all.

### Smaller

- `desk_01`'s `ASK THE DESK WHERE 016 WENT` promises a conversation and opens a
  form. `LOOK UP WHERE 016 WENT` would set the expectation right.
- `bay2_01`'s `ASK WHAT HAPPENED` is fine once it actually gets answered.
- `junction_01`'s `BAY 1. BAY 2. BAY 3.` is door numbers in prose. The design
  requires the room to show three numbered doors, so the rule needs an
  exemption for naming a door the player is standing in front of — see the
  questions.
- `ending_alone`'s `takes nine steps` is good and breaks nothing. Keep it.

---

## Questions for the author

1. **Where is 015?** The exit log says `ITEM 014 WENT OUT 01:12 / NOTHING
   SINCE`, and the manifest says 015 witnessed it. So last shift's witness did
   not leave by the main exit. I built my entire decision on that, concluded
   that signing is a trap for the signer, and then the game let me walk out
   alone with no trouble at all. Is the reading wrong, or is it right and
   unpaid? It is stronger than the designed inference and it is sitting on two
   receipts already in the build. If it is wrong, the exit log needs a line that
   closes it.

2. **At the climax, is `02:08` really the fact the player reasoned with?** The
   design says the dispute asks for *"the fact they reasoned with"* rather than
   *"a serial number they copied"*. But `02:08` is the same answer the desk
   lookup already asked for in act two, and `H-27` is a lock code off a slip —
   both are copies. The facts I actually reasoned from were "016 is standing
   behind a grille" and "nothing has gone out the main exit since last night".
   Would the dispute be stronger asking `WHICH DOOR DID 016 GO THROUGH` and
   `WHO WITNESSED THE LAST DEPARTURE`? The second would make the old manifest
   load-bearing instead of optional, and it is the best receipt in the chapter.

3. **Does the handover kill a run, or hand it the alone ending?** #4 has to be
   decided before it can be built. The design says the latter. I think that is
   wrong — being slow should not give you the other ending's receipt, it should
   give you `Filed together`. Which also answers whether to build it.

4. **Is `TRAVELER 016` deliberate?** If the departure desk is the one place the
   machine is polite, say so somewhere in `records.py` so it survives the next
   edit. If not, it is one word.

5. **Does the prose rule have an exemption for a number the player is looking
   at?** `junction_01` has to say `BAY 1. BAY 2. BAY 3.` — the design mandates
   it and the vocabulary rule requires it. As written, the rule forbids it. The
   rule I think you want is *no number that is evidence*: a door you are
   standing in front of is furniture, a door on a log is evidence.

6. **Should the coins be told what they are for?** The reprint desk only appears
   at the red light after both of that room's one-shot choices are used up, by
   which time a player has walked past the coin number on a dozen receipts. The
   design's kill condition is *"if playtesters never spend a coin, COINS comes
   off the receipt."* I never needed one. But I also never knew they existed as
   a mechanism until the fourth visit to one room, so that is not a fair test of
   the kill condition yet.

7. **`PAPERS` on the screen counts something other than paper.** Five slips on
   the desk, `PAPERS 02` on the screen. Is it meant to be the evidence count? If
   so it wants a different word, and if it is meant to be paper it is wrong.
