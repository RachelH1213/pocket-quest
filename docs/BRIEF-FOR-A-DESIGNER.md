# Brief for a game designer coming to this cold

Written 2026-12-02 for a separate session asked to redesign this as a mature,
sellable game. Read this before reading the code. It is the ninety minutes of
findings that are not visible in the source, including three that were
measured and contradict what the source implies.

## What it is

A text adventure whose story prints on a 58mm thermal receipt printer attached
to a Raspberry Pi. The player keeps the paper. A browser page, served by the
game itself, holds the map, the clock, what is in the player's pockets, what
they want, and the menu. **No story text is ever on the screen.**

One chapter exists, start to finish: 21 scenes, 8 places, 11 kinds of paper,
3 endings, about 20 minutes. 5,756 lines of Python, 2,004 of them tests.
Standard library only, no dependencies, 151 tests in 0.15s.

The chapter: a transfer station still running with nobody working in it. It
prints a plan for the night in advance, and also logs what actually passes its
sensors. Nobody is left to reconcile the two. The player came looking for a
friend, 016. The station has already filed 016 as having left alone and needs
a witness to sign it. Sign, and the player walks out while the door 016 is
behind shuts for good. Refuse, and the plan is cancelled — including the
player's own way out, which was written on the same plan.

## Three things that are load-bearing

Change them if the design needs it, but say so out loud, because each one is
enforced by tests and each was decided against a specific failure.

1. **Paper carries anything that happens once; the screen carries only what
   must be looked at continuously.** Scenes, items and endings are paper. The
   map, clock, pockets, goal and menu are screen. Everything proposed for the
   screen has to pass the second test.
2. **Numbers belong to the station.** `01:55` against `02:08` is the only
   piece of reasoning in the chapter. The AI narrator is forbidden from
   writing any time, code, three-digit number or bay number, and the harness
   throws away whole replies that do, because one invented minute makes the
   puzzle unsolvable without the player ever knowing why.
3. **Tests are where rules live.** A new rule about the chapter goes into a
   test, not into prose, or it will be undone by the next change. This is why
   there are 151 of them. They are also the whole regression net — breaking
   them silently is the main way this project can be damaged.

## What was measured, and is not in the source

**Two players in a row finished without understanding it.** The first had read
nothing, played well — ten documents, found 016, signed and then withdrew,
reached the best ending — and afterwards could not say what she had been
trying to do at any point, or what the story was about. The second was the
author, who wrote it.

**Reading the sheets buys four minutes of a budget nothing can be spent on.**
An earlier version of this brief said guessing was *faster* than reasoning.
That was wrong, and it was wrong in a way worth recording: it compared the
minute a guesser finds 016 with the minute a reader finishes the chapter —
two different events. Re-measured by replay on 2026-12-02:

| route | reaches 016 |
| --- | --- |
| reads the sheet, opens `BAY 2` | 02:14 |
| guesses, wrong twice (1, 3, 2) | 02:18 |
| guesses, right first time (2) | 02:14 |

So reading is never slower, and a lucky guess ties it exactly. The fault is
not that guessing wins; it is that **winning buys nothing.** The deadline is
02:40, so the reader's four minutes are four out of roughly twenty-two of
slack, spent on nothing. The chapter's one deduction is unpriced.

Worse, and this was found by replay rather than by reading: the two wrong
doors hold the better rooms. `BAY 1` has the night schedule and the old
manifest that every ending echoes; `BAY 3` answers the sound heard through
the glass gate in act one. **A player who reasons correctly never sees
either.** Being right is currently the impoverished path.

This has not been fixed, because fixing it moves times and routes, and
nobody has had a safe week to do that.

**The game was handing out a manual.** As of this morning the welcome card had
grown to 40 lines of rules in front of a 10-line first scene. It has been cut
to four things, and every other rule moved to the first moment it is about
something the player is holding. This was done today and **nobody has played
the result.**

**The AI narrator never once worked, and nothing said so.** Three live runs
returned 189, 167 and 194 characters against a 160 limit, were rejected three
times each, and fell back to the author's text every time, silently. Fixed by
telling the model the real budget and handing rejections back as complaints.
A further finding worth knowing: adding a rule forbidding invention changed
nothing measurable; deleting one sentence of story from the prompt took
invented motives from 2/8 to 0/8. A fact in a prompt that no rule refers to
does not sit still — the model finds a use for it.

## The open design problems, in the order they are believed to matter

1. **Nothing acknowledges the player working it out.** The whole chapter turns
   on finding the same time on two sheets. When a player finds it, no line, no
   paper and no change on the screen says so. The one moment the game exists
   for is silent.
2. **Guessing beats reasoning** — above. Note: *punishing* guessing has been
   tried and rejected by the author, for a good reason. The player who guesses
   is usually a player who could not read the sheets. The direction to pursue
   is making knowing pay, not making not-knowing hurt.
3. **The ending does not tell the player what they did.** Three endings, and
   a player may not know a choice happened or that the others existed.
4. **One chapter, named CHAPTER 01.** The name promises a game; what exists is
   a complete short work. Either is defensible; the mismatch is not.

## The hard constraints

- **32 characters per line.** Every receipt is typeset to it and tests check.
- **Standard library only.** The browser page is served by the game.
- **Deterministic.** Scripted runs are driven through stdin with pacing zeroed;
  every route in the test suite is a literal list of keypresses, so a change to
  the menus rewrites those lists. Expect that cost on any structural change.
- **Hardware is isolated.** Game logic runs on a laptop with no printer. Keep
  it that way.
- **12 December 9 is a showcase**, and this is coursework before it is a
  product. A redesign that cannot be finished and played by 12/8 is worse than
  no redesign, because the version on the table would then be half of two
  designs. Propose freely, but sort every proposal into *before 12/9* and
  *after*, and be honest about which.

## How to hand work back

The repository is the shared medium, not chat. Write proposals into a file and
let the tests judge the code. Anything that changes a rule of the chapter
should arrive with the test that will keep it true, or it will not survive the
week.
