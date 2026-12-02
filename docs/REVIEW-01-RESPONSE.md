# What was done about REVIEW-01

Written 2026-12-01, against [`REVIEW-01.md`](REVIEW-01.md) — the first reading
of chapter 01 by somebody outside the project.

Three columns of answer. **Done** means it is in the build and there is a test
holding it there. **Done differently** means the defect is closed but not the
way the review proposed, and says why. **Yours** means it is a decision about
the chapter rather than a defect in it, and nothing has been touched.

The rule used to sort them: anything that makes the game disagree with itself
was fixed; anything that changes what the chapter *is* was left alone.

---

## The eleven

| # | What | Status |
| --- | --- | --- |
| 1 | The lens reading does not corroborate `BAY 2` | **Done** |
| 2 | The paper offers a judgment the screen withholds | **Done** |
| 3 | The gate slip cannot be recovered | **Done differently** |
| 4 | The clock is cosmetic | **Done** |
| 5 | Neither ending can be failed; `Filed together` | **Done** |
| 6 | Every scene reprints on re-entry | **Done** |
| 7 | 016 never answers the question the player asks | **Done** |
| 8 | Dead ends beyond the known one | **Done**, and one more |
| 9 | Somebody drags a foot when 016 is two rooms away | **Done differently** |
| 10 | Three names for one thing | **Deliberate**, and now tested |
| 11 | Pacing | **Partly** |

### 1. The lens — done

Done the review's way, with one word changed. The second reading is gone, so
02:09 is a thing that happened once, and the lens says what it watched:

    THE LENS PAST THIS DOOR SAW
    SOMETHING CROSS THE SPLIT
    BELOW, AND NOTHING ELSE
    TONIGHT.

      02:09

`THE SPLIT BELOW`, not `THE JUNCTION`, because a record may not name what the
player has not seen and the junction is two rooms further on. So `gate_02`'s
prose shows them the corridor splitting on the way past the lens, which is the
review's own condition for the word, and a test holds the two together: if the
room stops saying `splits`, the test that reads the slip fails.

`AND NOTHING ELSE TONIGHT` is doing the second job the review wanted from it —
016 went down once and has not come back up.

### 2. The terminal — done

`desk_02` carries three texts now and the first match wins: one for a player
who can dispute, one for a player who cannot, and one for a player whose plan
is already cancelled. The receipt never describes a button that is not on the
menu, and a test checks all three against what is actually offered.

### 3. The gate slip — done differently

Two of the three fixes are in. `desk_01` has `[G] BACK UP TO THE GLASS GATE`,
added at the end so no letter above it moved, so everything upstream of the red
light stopped being one-way. And the reprint desk is no longer behind
`requires: desk_slip` — the thing whose whole job is to stop a lost page ending
a run may not itself be the page that was missed.

The third — *let the reprint desk offer anything the station has printed this
run, not only what is in the inventory* — is **not** done, because it does not
close its own case. The gate slip is printed by the player tearing it off. A
player who walked past that choice never had one printed, so a desk that
reprints what the station has printed would have nothing to give them either.
The walk back is the fix.

### 4. The clock — done

One check at the top of the scene loop. At 02:40 every door goes where the
schedule said it would, whoever is standing between them.

The station announces itself twice on the way, because a deadline nobody is
told about is a trap rather than a deadline: at 02:14 the departure desk prints
by itself to say the departure is still `AWAITING WITNESS` and the record
stands until the handover, and at 02:35 the doors print five minutes and what
being inside costs.

02:40 is thirty-two moves from 02:08, against thirteen for the shortest route
to the together ending and nineteen for a run that visits every room and takes
every document. Reading is still free. Walking is the minute.

### 5. The endings — done

`Filed together` is built, as the consequence of the clock rather than as a
fourth ending, which is what the review argued for. Being slow does not hand
the player `Out alone`: that is the ending beside it, and its receipt would say
they chose something they did not.

All three endings now hand over a `TRANSFER MANIFEST` — the document the player
found under a schedule in `BAY 1`, one shift later, with their own number in
it. That also took three-digit numbers out of the last receipt's prose.

`signed` is read now too. A player who confirmed and then withdrew gets the
cancelled plan with `DEPARTURE CONFIRMED` over `WITNESS WITHDRAWN` on it, which
is the design's "Signed, then came back" — not a fourth ending, but a run with
a different object at the end of it.

### 6. Duplicate receipts — done

A room is printed the first time the player is in it. Walking back in prints
nothing. If what the room *says* has changed the room is printed again in full;
if only what the player can *do* has changed, they get a slip with the new menu
and nothing else, under light rules so a slip is visibly not a page.

On the review's own route: twenty-one room pages become sixteen pages and one
slip, 479 lines of paper become 401. In a loop between two rooms the saving is
all of it.

The two smaller cases are done as well. A copy of the glass key costs a coin,
like every other copy in the station, which is also what bounds it. And the
number on an item receipt belongs to the object rather than to the order it was
picked up in, so one key is always `ITEM 01`.

### 7. 016 at the grille — done

Both halves now.

The contradiction was fixed first: the service corridor is no longer offered to
the narrator. Three things point back at that scene, and `harness.NUMBERS`
forbids the model any three-digit number — which is how everybody in this
station is named — so the one scene where 016 explains themselves was the one
scene the model could rewrite while being forbidden to name them in it.

The writing half is in as the review drew it, with one change of shape. The
explanation is its own scene, `bay2_02`, with the review's four lines kept
verbatim; it is reached by a second question at the grille,
`ASK WHY THEY CAME DOWN HERE`, rather than by `ASK THE DOOR WHAT HAPPENED`. So
the door answers one question and 016 answers the other, which is the
difference the whole chapter is about, and the player can hear them out
without giving up the specification `DISPUTE IT` needs.

`TELL THEM YOU WILL BE BACK` is in both rooms, so hearing them out does not
cost the walk back to say the one thing act three needs. One walk, one minute,
and only if the player asks.

Two tests hold it: a player who walks out **alone** hears the account, which is
what was broken — the account used to live in `walk_01`, which only happens in
the together ending, so the player who most needed it never got it.

The narrator is down to one scene, `BAY 3`.

### 8. Dead ends — done, and one the review did not find

A release spent on an empty corridor is recoverable the way the design says it
should be: tell 016 at the grille, walk back, and the terminal offers the door
again. The accidental route — cancelling the same plan a second time — is
closed, and so is signing after the plan is gone, which is what the witness
slip's `ONE WITHDRAWAL IS ALLOWED` has always claimed and nothing enforced.
`bay2_01` no longer reprints itself after the door has come down, because no
room does.

And one more, found by the tests rather than by playing: **the reprint desk was
a hard lock.** Its menu is built from what the player is holding plus `NOTHING`
to leave, zipped against an eight-letter alphabet, so at eight pieces of paper
the entry that fell off the end was the way out. Every player the chapter wants
— the one who takes the documents — would have walked in and not come out.
There are more letters now, the alphabet is defined once instead of four times
by hand, and the way out is given its letter before any copy gets one.

### 9. The sound behind the glass gate — done differently

The review's prose, not the review's reasoning, and the reasoning matters
because the slip changed under it.

With `AND NOTHING ELSE TONIGHT` on the gate slip the sound could have been a
third person: the slip speaks for the split, and the corridor between the gate
and the split is not in it, so somebody standing up there has crossed nothing.
That reading was tempting — it would have tied the sound to `015`, who is named
on the old manifest and never explained.

It does not survive the next thirty seconds of play. That corridor is the one
the player walks down immediately, past the lens, through the red light, to the
junction, and there is nobody in it. A vague contradiction would have become a
concrete one the player can check, which is worse.

So it is the machine, and it is the review's own line:

    On the other side something
    heavy turns over, and keeps
    turning.

Which is what they find in `BAY 3` in act three — *the gear that works the main
exit, still turning, with nothing to move.* Heard in act one, seen in act three,
and no third person in the station.

### 10. `TRAVELER 016` — deliberate, and now tested

Not a drift. `DESIGN-016.md` has said since the first draft that **every
machine in the station says `ITEM` except the departure desk, which says
`TRAVELER`**: the one document about somebody leaving is the one document that
calls them a person, and the desk is the only terminal that faces people.

Counted: nine `ITEM 016` and one `TRAVELER 016`. Kept as it is, with two
changes. `records.departure_desk` now says on the spot why it is the odd one,
because the review read it as an oversight and the next reader would too. And
`OneDocumentCallsThemAPerson` in `test_chapter.py` holds both halves — the
departure desk must say `TRAVELER`, and every other record must not — so the
clue cannot be tidied away by a later pass.

### 11. Pacing — partly

`desk_01` no longer reprints itself four times. The middle has its beat at
02:14. Act three has the clock behind it, which is the review's own condition
for leaving `walk_01` alone rather than folding it into the ending.

Folding `exit_01` into the hub is **not done**, and this is a decision rather
than a defect. `exit_01` is the only time the player stands at the main exit,
and the whole chapter is a bet on a plan that has somebody leaving by it at
02:14. Fold it into the hub and the main exit only ever exists on paper. It
costs one minute and, since a room is printed once, one page for the run.

---

## Prose

All of it is yours and none of it is touched, with one exception: the endings'
own numbers, which are now on a record instead of in prose, because
three-digit numbers in prose is the one rule the chapter holds the narrator to.

The test suite now enforces that rule on the author as well — see question 5.

---

## The seven questions

None of them are answered here. What follows is only what the build now says,
where that has changed since the review was written.

1. **Where is 015?** Nothing added, nothing closed off. Worth knowing that
   `Filed together` now exists, and that its manifest is the same document as
   the one naming 015 — which may be an answer, or may be a coincidence the
   chapter should not leave lying there.
2. **Is `02:08` the fact the player reasoned with?** Unchanged. Both answers
   are still things copied off paper.
3. **Does the handover kill a run or hand it the alone ending?** Built your
   way *as the review argued it*, not as the design had it: the handover has
   its own ending.
4. **Is `TRAVELER 016` deliberate?** **Yes** — answered 2026-12-02. One
   document about leaving, one document that calls them a person. Nine against
   one, and a test now holds the count.
5. **Does the prose rule exempt a number the player is looking at?** The tests
   had to assume a rule in order to run, and they assume the one the review
   suggests: *no number that is evidence*. A time, a code or a bay number in
   prose fails; naming a person does not, because 016 is in the prose of seven
   scenes and `CONFIRM 016 HAS LEFT` is the terminal's offer. `junction_01`'s
   three doors are exempt by name. If you want a different rule, it is
   `PROSE_NUMBERS` and `PROSE_EXEMPT` at the top of `test_chapter.py`.
6. **Should the coins be told what they are for?** The player meets them
   earlier now: the reprint desk is no longer gated, and a copy of the glass
   key costs one, which is a thing to spend a coin on in act one. The kill
   condition is still untested by a person.
7. **`PAPERS` counts something other than paper.** Unchanged. It counts what
   is in the inventory, which is what the station has handed over and not what
   is on the desk.

---

## One thing these changes broke, and the author fixed

`ending_together` used to end:

    Behind you the handover bell
    goes, for a station with
    nobody in it.

That was true when the clock was cosmetic. The handover is at 02:40 and a
player still inside at 02:40 is filed, so **the together ending can only ever
happen before the bell** — the shortest route reaches it at 02:21, and that
number is on the screen and on the manifest the ending hands over.

The author's call, 2026-12-02: stop the line naming the handover, so what the
player hears is a door rather than a bell they know has not rung.

    Behind you something closes,
    a long way in, and the
    station goes quiet.

---

## Found by the tests, not by the review

- The reprint desk was a hard lock at eight pieces of paper (above).
- A name longer than the paper broke the footer of every receipt in the run.
- `released` and `signed` were set and read by nothing.
- With the narrator on and the model host not there, the game would have waited
  the full three-minute generation timeout to find out.
- In the browser, a key that is not on the menu was still swallowed silently on
  the first card, because the line a refusal is written into did not exist
  until the game had said something.

`python3 test_chapter.py` — ninety-one of them, standard library, about half
a second.
