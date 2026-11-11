# Proposal: what the player wants

**Status: a proposal, not adopted.** Nothing in the code depends on it. Once it
is accepted the parts that survive move into `PROJECT.md` and this file goes
away; if it is rejected it goes away too, and the next proposal takes its place.

It answers the open question in `PROJECT.md` — the chapter has no goal, no
obstacle and no way to lose — and it tries to answer it without rewriting the
five endings already written.


## The one line

**You are 017. Sixteen people came before you, and the only record of what
happened to them is paper. You read it to find out what is coming for you.**


## The fiction it rests on

A printer was given one job: print the story of whoever is in front of it. Nobody
ever told it to stop. Each person who comes through is a draft.

016 was the draft before yours, and their page was never finished. That is why
the old machine in the signal room is printing *your* name: you are not a new
story. **You are the continuation of theirs.**

This is already on the paper the player holds. `room_01` says "One machine,
older than the others, still warm... It is printing your name." `page_01` says
the page "describes someone waking in a forest beside a machine... It stops at
the line where you are standing." Neither line has to change.

It also explains the corridor — a corridor of machines, all of them printing.
Each one is finishing someone.


## What ends a run: the page fills

The machine is writing your page as you go. **Every choice the player makes adds
one line to it. When the page is full, the run is filed.**

- One choice, one line. No exceptions, no special cases, nothing to explain.
- The budget is printed on every receipt: `PAGE 017   11 / 18`.
- 18 lines against a shortest path of about 6 choices, so roughly twelve moves
  of looking around, going back, and spending coins. A number to tune by
  playing, not by arguing.

Why this and not hit points: there is no combat in this game and there never
was, so HP was measuring nothing. A page that fills measures the only thing the
player actually spends, which is moves. It makes walking back a real decision —
two lines to return to the clearing and check something — and it makes a coin
cost more than a coin.

An earlier version of this proposal killed the player for making the same
choices as 016. It was dropped: it punished the player for using the only
information the game offers, the rule had no cause inside the fiction, and the
player could not see the counter, so losing felt arbitrary. All three are gone
here.

HP either retires or stays for scenes that genuinely hurt — `turn_01` and
`silence_01` already take a point. Retiring it is cleaner; keeping it is
defensible. Not decided.


## 016's page: the thing being collected

016's page is **eight numbered lines**. The player collects them.

- Some are found: a place can be searched, and searching is a choice, so it
  costs a line.
- Some are bought: the corridor machines take coins. **One coin, one more line
  of 016's page.** Three coins, more gaps than coins.

A CLUE receipt prints what the player has, in order, with the gaps shown as
damage — word lengths kept, words gone:

```
================================
         THE PAGE OF 016
================================

01  I WOKE BESIDE THE MACHINE
02  ##### ### ##### ## ###
03  THERE WAS A KEY IN THE
    LEAVES AND I TOOK IT
04  ### ##### ####### ##
05  IT ASKED ME NOTHING
06  ## #### ## ## ##### ###
07  ######## ### #### ####
08  I AM STILL HERE

          04 OF 08 LINES
================================
```

Keeping the word shapes is deliberate: a player can count what is missing. A
line blanked to `[ILLEGIBLE]` tells them nothing and reads as a locked door.

Line 08 should be the last one they can get, and it should be the one that
reframes everything before it.


## The quotation, which is atmosphere and not a rule

When the player makes a choice 016 also made, the machine does not print a new
sentence on their page. **It quotes 016's line instead, typos and all.**

It costs nothing, it kills nobody, it is not scored. The player reads a sentence
in their own story that somebody else wrote. They will start avoiding it on
their own, which is better than a rule making them.


## The endings already written

None of them change. This is the test of whether the proposal fits the game that
exists, and it passes:

| Ending | What it now means |
| --- | --- |
| `ending_off` — pull the cord | The page stops mid-sentence. 016's story never ends, and neither does yours |
| `ending_page` — feed it the page | You hand it the piece it was missing. "This time it prints what you are going to do next" — you have finished 016's draft with yourself |
| `ending_wait` — sit down and wait | "None of it is about you." You are not the subject any more. Something else is being drafted |
| `ending_knock` — knock, with no key | Something knocks back, a moment too late. The player can decide whether that is 016 |
| `ending_away` — walk away | You leave. Your page stays open, and the machine keeps printing |

One new ending is needed: **filed**. The page fills while the player is still in
the corridor. The machine prints their page with the name struck through, and
`018` written beside it.


## The items already written

- **The glass key** was 016's, found where they dropped it. `GK-194` is theirs,
  not yours. Whether 194 is a date, a line number or a room is open.
- **The page** is the one thing the machine is missing. That is why feeding it
  back is an ending and not a step.


## The chapter has to grow a middle

This is the real cost. The corridor is two scenes and there is nowhere in it to
find anything. The spine stays; the middle needs rooms with something in them.

Proposed places, extending the five that exist:

```
   THE FOREST ----- THE CLEARING
        |
  THE GLASS DOOR
        |
   THE CORRIDOR --- THE SIGNAL ROOM
        |
   THE SORTING ROOM --- THE SHELF
```

- **The sorting room**: finished pages, boxed. Someone's job, abandoned.
- **The shelf**: where filed drafts go. 001 to 015 are here. This is where the
  player understands what filed means, and it should be reachable early enough
  to be a warning rather than a reveal.

Each new place needs: one scene, one line of 016's page findable in it, and a
way back. That is the minimum. Scenes can offer three or more choices now, so
"GO BACK" finally fits on the paper.


## Receipt types under this proposal

| Type | Job | Build |
| --- | --- | --- |
| STORY | As now | Built |
| ITEM | As now | Built |
| CLUE | 016's page, as far as it has been recovered | **Needed** |
| CHARACTER | 016 themselves — reprinted as the picture fills in | Later |
| QUEST | What 016's page says to do next | Later |
| ACHIEVEMENT | Later | Later |
| SECRET | Later | Later |
| MAP | **Cut.** The map is on the screen now, and a printed one cannot update | — |

Cutting MAP is a consequence of the 2026-11-11 decision and should be recorded
whatever happens to this proposal.


## The number carries across runs

The number is printed on every receipt, so it can be the save code. Filed as 018
once, and the next run starts as 018 — the paper remembers, because paper is the
only thing here that does. This is what the physical inventory loop was always
for, and it needs no code entry at all beyond reading a number off a receipt.


## The narrator's job here

Writing your page: the few lines the machine prints about the run that actually
happened. The content is bounded by events the program already knows, which is
exactly the shape the harness was built for.

New things the harness has to check, on top of the limits it already enforces:

- the line is about something that happened — no room, item or person the run
  has not contained
- it does not write 016's lines; quotation is the program's job, not the
  model's, because the program is the only one that knows what 016 did
- it fits one line of 016's page format when it has to sit beside them

Not the clue text. Damaged lines have to be authored, because what is missing
from them is the puzzle, and a model asked to damage a line cannot be trusted to
hide the right half.


## Build order

Smallest playable version first. Each step leaves the game working.

1. **The page as a clock.** A counter on the player, one line per choice, printed
   on every receipt, and the filed ending. No new places, no clues. The game
   becomes losable in about thirty lines of code.
2. **016's page and the CLUE receipt.** Eight lines, three findable in places
   that already exist, the rest bought with coins. Coins finally leave the
   player's hand.
3. **The quotation.** 016's choices as data, and the one-line substitution.
4. **The middle.** The sorting room and the shelf, with a way back from each.
5. Everything in the "later" column, if there is time.

Step 1 is playable on its own and answers the open question. Steps 1 to 3 are a
week. Step 4 is content, and content is the part only the author can write.


## Still open

- Which of the three answers to "what is 016": a stack of paper, the machine
  itself, or someone who got out. This proposal is written for **the
  continuation reading** — 016's draft was never finished and you are finishing
  it — which sits between the first two.
- Does HP retire?
- What is on line 08.
- Does the map steer or only show. Unchanged by this proposal; walking back is
  still a scene offering it.
