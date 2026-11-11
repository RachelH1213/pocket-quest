# Chapter 01 · The Lost Signal — design

**Status: agreed in outline on 2026-11-11. None of it is built.**

The three-act spine, the witness scene, the numbered records and the endings are
the author's own design. What was merged into it from the earlier proposal is
four parts, each marked **[graft]** below, each one patching a hole rather than
adding an idea: a job for the coins, a price for a move, the number carrying
across runs, and a harness rule.

What the earlier proposal lost: 016 as a stack of paper, the quotation
mechanic, damaged text as the central puzzle, and the page that fills up and
kills you. Records beat damaged text, because two records can be held side by
side and compared, and a smudge can only be guessed at. 016 as a person beats
016 as an archive, and no mechanism closes that gap.


## The one line

**You are 017. 016 walked in ahead of you and the station has already filed
them as having left alone. Find them, and get the record undone before the
handover closes the service door for good.**

The goal moves twice, which is why it holds for fifteen minutes: keep an
appointment, then find a person, then undo a piece of paperwork.


## What actually happened

016 and the player walked into the forest together. The rain was too heavy, so
they spent the night under a shelter outside an abandoned transfer station.
016's sole had split and the player strapped it shut with the yellow strap off
their own pack. Near dawn 016 woke first, followed the red light to look for the
way out, and left a note.

The station still runs an automatic departure system. Before every handover it
**plans in advance who leaves by which door**, and opens and closes the doors to
match that plan. 016 was planned through the ordinary exit and in fact turned
into a service corridor looking for a way through. The system then asks the next
traveller — the player — to check and confirm 016's departure record. **Confirm
it and the system closes the service corridor, because 016 has left.**

The machine is not an oracle. It is a clerk that has mistaken a plan for a
record. That is why a receipt printer is the right object to tell this story
with: the horror is administrative.

| Thread | Why the player touches it |
| --- | --- |
| **Find 016** | True from the first receipt to the last. The first half is finding them, the second is getting them out |
| **Check the record for the machine** | The machine knows the station's corridor numbers. Taking the errand is how the player gets to look up where 016 went |
| **Falsify the prediction** | The machine is treating a planned route as a sighting. Only the original gate ticket can undo the record and change what the doors do |


## Act one · keeping the appointment

### 01 The shelter — what did 016 leave you?

The player wakes under the shelter. The sleeping bag beside them is empty. There
are wet footprints at the entrance, one of them dragging a thin line. The paper
is under the player's cup, on the bench.

016's note is printed first, so the player meets a person before they meet a
number:

```
You finally fell asleep.
I left you the dry socks.

I'll check the red light.
Meet me there when you wake.

I'm still wearing your strap.
It squeaks.

016
```

- **SEARCH THE SHELTER** → under the bench, the glass key 016 left. Its own
  ITEM receipt, carrying this run's key code. Then the footprints, to the light.
- **FOLLOW THE FOOTPRINTS** → straight to the glass gate. The return tag beside
  it reads `SPARE KEY: SHELTER BENCH`, so the player knows where to go back to.
  Whoever arrives here first can still hear someone dragging a foot on the other
  side, which is the reason to turn around.

### 02 The glass gate — the first time paper is used

The triangular opening matches the shape on the key receipt. The player chooses
`A` to use the key, the screen asks `Enter glass key code`, and they type what
is printed in their hand — `GK-194` — and press Enter.

A typo can simply be fixed. **This scene teaches the player how an item works;
the difficulty is saved for the investigation.**

The gate prints its last two passages. The second line is the player:

```
GLASS GATE / LOCAL LOG

G-083   02:08   016   IN
G-084   02:11   017   IN
```

And the terminal under the red light prints:

```
DEPARTURE DESK

TRAVELER  016
GATE LOG  G-083
LEFT VIA  GLASS GATE
TIME      02:14

STATUS    AWAITING WITNESS
```

The wall clock says **02:11**. Two things are wrong and the player can see both:
the departure is in the future, and the same number is on a receipt that says
016 came in.


## Act two · where 016 actually went

### 03 The departure desk — which receipt do you believe?

The terminal asks the player to witness, and offers two ways in.

- **REVIEW THE GATE LOG** → the lookup asks for the original gate ticket number.
  `G-083` prints 016's junction record. If the original is still lying at the
  gate, the player can walk back for it.
- **FOLLOW THE MARKED EXIT** → the exit door carries the station's own out-log,
  whose last entry is somebody else, last night. Beside it a service notice:
  `SERVICE DOORS LOCK AT HANDOVER`. The player comes back knowing the deadline.

These change **what the player learns first**, not what is reachable. Taking the
exit first teaches the deadline; taking the lookup first gets closer to 016.

### 04 The junction record — three numbers, one of them is 016

```
JUNCTION LOG

02:09  G-082  S-1
02:09  G-083  S-2
02:10  G-084  S-3
```

The gate receipt says 016 is `G-083`. The junction says `G-083` went to `S-2`.
The service desk asks for a bay: `Enter service bay`. The answer exists only in
the relation between two pieces of paper.

`G-084` is the player's own passage. **Mistaking your own number for 016's is
the most likely wrong answer, and it is the right wrong answer to have** — the
whole story is about a machine that cannot tell one traveller from another.

- `S-2` → the service door, and 016's voice.
- another valid bay → the player actually walks there. One is an empty store
  room; the other looks onto the out-door gear, still turning. Each gives a way
  back, and a first wrong guess gets a short scene, so the player can see which
  column they crossed.
- a malformed number → the screen says so. Nothing moves, nothing is spent.

What playtesting has to confirm is that the three kinds of number read as three
different things on paper: `016` is a person, `G-083` is one passage through a
door, `S-2` is a place.

### 05 The service door — you find them

Behind the grille in `S-2` is 016. Their first line is **"Did you get my
note?"** Then the player sees the yellow strap, caught under the door.

016 says they heard the machine read out a departure number and took it for an
instruction to go to the exit. Once they were in the service corridor the door
behind them came down. The inside handle turns; the lock is held by the
departure desk.

- **ASK WHAT HAPPENED** → the service door printed a receipt when 016 came
  through, and it is still on this side of the grille, within reach. It carries
  the bay number and the lock record `H-27`.
- **TRY THE DOOR** → it lifts an inch and drops. The small printer beside the
  lock prints the same `H-27` and `RELEASE AT DEPARTURE DESK`.

Both roads hand over the number the last act needs. Asking also buys the reason
016 walked in there, and the chance to say you are coming back.


## Act three · before the handover

### 06 The desk — which record will you sign?

```
016 / DEPARTURE PENDING

CONFIRM:
Open your exit.
Lock service bay S-2.

DISPUTE:
Submit the gate log
and the service lock number.
```

- **DISPUTE THE RECORD** → the screen asks for the `Gate log number` and the
  `Service lock number`, one at a time. The player submits `G-083` and `H-27`
  off two separate pieces of paper. The system prints the record it is about to
  cancel, for the player to confirm last. `S-2` releases.
- **CONFIRM DEPARTURE** → the terminal asks for an explicit confirmation, opens
  a single exit, and locks `S-2`. The next receipt prints `WITNESS: 017`, and
  that witness number is what the player can use to withdraw what they just did.

**The pressure starts here.** Confirming starts the handover. There is one
withdrawal, and the screen says so plainly. Withdrawing asks for the witness
receipt and the original gate ticket; a player who has lost the original can
walk back for it. Submitting a record that is valid but belongs to somebody else
fails the withdrawal and locks the bay for this run. Typos, re-reading and
turning paper over cost nothing — **a slow reader must never lose this.**

### 07 The exit

The chapter ends after the player has walked out, not when the door opens.

| Ending | What happens | The last receipt |
| --- | --- | --- |
| **Out together** | The record is cancelled, the player goes back for 016. On the steps out, 016 unties the strap and hands it back. Outside the trees it is already light | `017 / OUT` and `016 / OUT`, the same time on both |
| **Signed, then came back** | The player confirms, hears the service door lock from the exit, and withdraws their own signature. 016 asks where they went. The player can say they signed, or only that they found the exit | One receipt holding both `DEPARTURE CONFIRMED` and `WITNESS WITHDRAWN` |
| **Out alone** | The player takes the single exit, or spends the withdrawal and still does not release the bay, or the handover arrives first. They can push 016's note under the duty window or keep it. The handover bell goes off behind them | `017 / OUT`, and under it `016 / DEPARTED ALONE` — the machine finally prints the conclusion it had planned all along |


## [graft] The station clock

The author's design has the handover as a deadline but does not price it, so
nothing in the chapter costs anything and `S-2` can be brute-forced by walking
to every bay.

**One action, one minute.** The clock starts at 02:11 and the handover is at
02:40, which is twenty-nine moves against a shortest path of about ten.

- Reading, turning paper over, re-reading a receipt and fixing a typo cost
  nothing. This is the author's rule and it stands: nobody loses for reading
  slowly.
- Walking to a wrong bay and back costs two minutes. **This is the reason the
  clock exists** — guessing `S-1`, `S-2`, `S-3` in turn now costs more than
  reading the two receipts.
- Running out is not a game over. At 02:40 the service door locks and the player
  is in **Out alone**, an ending that is already written. Being slow closes the
  best ending; it does not take the chapter away.

The clock is on the screen, next to the map, because the screen is for what has
to be watched continuously. The paper prints the time only when a record carries
one.


## [graft] Coins are reprints

The player has to physically keep four pieces of paper — the key receipt,
`G-083`, `H-27`, and the witness receipt — and the last act asks for two of them
at once. Real paper gets crumpled, left behind, or thrown out between sessions.

**A reprint desk beside the departure desk: one coin, one receipt reprinted.**
Three coins, so three mistakes. It is not a convenience, it is what stops a lost
piece of paper from ending a run, and it gives the coins printed on every
receipt their first job in the project's history.

Because the desk is in one place, a reprint also costs the walk, and the walk
costs minutes. The margin for error has a price, which is the right shape for
one.

HP retires. There is no combat here and there never was, and the clock now
measures what the player actually spends.


## [graft] The number carries across runs

The number is printed on every receipt, so it is the save code, and no code entry
is needed for it at all — the player reads it off paper.

Walk out alone, and the next run starts as 018. **The note is then signed 017.**
Whoever leaves becomes whoever is left behind. Optional; nothing is restructured
for it.


## [graft] A harness rule: the model never writes a number

The author's rule is that 016's lines, the evidence fields, the numbers, the
options and the outcomes are fixed by the author and the program, and the model
may vary environmental detail in the narration.

That has to be enforced in code, not asked for in a prompt. **`harness.py`
rejects any model output containing a token shaped like a record number** —
`G-0..`, `S-.`, `H-..`, or a bare three-digit number. One wrong digit breaks the
only puzzle in the chapter, so a machine has to catch it, not a sentence in a
prompt.

The limits already enforced stay as they are.


## Screen, paper, and what the model may touch

Unchanged from the 2026-11-11 decision, and this chapter is what it was for:

- **Paper**: 016's note, every record, the options and their consequences. It
  happens once and it is yours.
- **Screen**: the map, the station clock, and the input prompt — field name,
  what has been typed, how to submit or go back.

The machine always uses the same words. `GATE LOG` is always a passage,
`SERVICE BAY` is always a corridor, `WITNESS` is always the person who confirms
a departure. The contradictions come from `IN` against `OUT` and from the
planned time against the actual one. Stable wording is what makes reasoning off
paper possible.

The narration is second person, present tense, and only ever says what the
player could notice — `You hear the latch drop.` One change per story receipt,
and the actions available at the end.


## What this costs in code

Most of the engine stands. What is new:

| Work | Notes |
| --- | --- |
| `receipts.record(title, rows)` | **One** function covers GATE LOG, DEPARTURE DESK, JUNCTION LOG, the lock receipt and the witness receipt. Not five |
| Code entry | `keys.prompt` exists. What is new is three distinct answers: malformed (free), valid but wrong (costs the walk), valid but somebody else's (spends the withdrawal) |
| The clock | A counter, a minute per action, printed on the screen beside the map |
| Reprints | A list of what the player has been handed, and a coin to print one again |
| Places and scenes | The chapter's content: nine places, about a dozen scenes |
| The map renderer | The junction has three bays beside it, and `screen.py` currently draws links only between orthogonal neighbours. Either the bays go in one column or the renderer learns to fan out |
| Harness | The number rule above |

The chapter replaces the forest draft. What survives is every noun in it: the
glass key, `GK-194`, the triangular opening, the red light, the forest, the
glass gate. They stop being atmosphere and start having jobs.


## Build order, against 12/9

1. **The records.** `receipts.record`, and the five records above as data. Nothing
   plays yet, but the paper is the deliverable and it can be printed and read on
   its own.
2. **Act one.** Shelter, note, key, the gate, the first code entry. Playable
   end to end in five minutes.
3. **Act two.** Desk, marked exit, junction, the three bays, the service door.
   This is where the chapter becomes a game, because this is where the puzzle is.
4. **The clock and the reprints.** Both small, and both only matter once act two
   exists.
5. **Act three.** The witness choice, the withdrawal, the three endings.
6. **The narrator**, back on, limited to environmental detail, with the number
   rule in the harness.

Steps 1 and 2 are a week. Step 3 is the week after and is mostly writing. That
leaves the last fortnight for 4, 5, 6 and for playtesting, which is the only
thing that can tell whether twenty-nine minutes and three bays are the right
numbers.


## Open questions

- What is actually in the two wrong bays. Named here, not written.
- Does 016 have more than the lines above. A second exchange at the grille is
  where the player would decide they care.
- 02:40 and twenty-nine moves are a guess until somebody plays it.
- Does the map steer, or only show. Still only shows, and walking back is still
  a scene offering it.
- Whether `194` in `GK-194` means anything.
