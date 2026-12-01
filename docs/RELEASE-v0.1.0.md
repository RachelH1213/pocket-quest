# v0.1.0 — "The Lost Signal"

*Draft release notes. Not published yet.*

The first chapter of Pocket Quest plays from beginning to end.

It is an adventure game that comes out of a thermal printer. You read the story
off receipts, you keep them, and in the last act you solve the chapter by
putting two of them side by side and noticing that one of them is lying. A
screen beside the printer holds the map, the clock and what you can do — and
not one word of the story.

## What is in this release

**A complete chapter.** Eight places, nineteen scenes, three endings. You are
017, looking for 016 in a transfer station that has already filed them as
having left alone, and is waiting for a witness to sign it off. You can find
them, you can fail to, and you can walk out and leave the record standing.

**A puzzle made of paper.** The station prints what happened and what was
*arranged* to happen in the same typeface and does not tell you which is which.
Working out which door 016 is behind means catching the station describing you
walking down a corridor you are not in.

**Eleven kinds of receipt**, typeset to the 32 characters a 58 mm roll gives
you. The station's documents are boxed tables in capitals; a person's note is
mixed case, indented and signed, so you can tell at a glance whether a machine
or a human wrote it.

**A live map on a web page**, served by the game itself with no dependencies.
Places you have not been to are not drawn. The marker walks between them.

**An AI narrator that cannot damage the game.** The model gets one field and
writes two or three sentences of prose. It never chooses your options, never
routes you anywhere and never hands you an item. A harness throws away any
reply containing a time, a code, a bay number or a three-digit number, because
those belong to the station and are the evidence the puzzle is made of. Three
rejections and the game prints the author's own text instead.

**The whole thing plays with the AI switched off**, and with no printer
attached.

## Known rough edges

- **Nobody outside the project has played it.** The chapter has not been
  playtested by anyone who did not write it, which is exactly the wrong way
  round for a puzzle about noticing something.
- **The prose is a first draft.** It is clear, not good.
- **Print timing is estimated, not measured.** The game waits a calculated
  number of seconds for paper to finish coming out. Those constants have not
  been calibrated against the real printer.
- **The Pi cannot reach the model host on its own yet** — the narrator needs an
  SSH tunnel from the laptop. This is milestone 8.
- **The arcade buttons are gone.** Two buttons cannot take a typed name, and
  they capped every scene at two choices. A keyboard replaced them.
- **No photographs in the README yet.**

## Running it

Python 3, no dependencies:

```bash
python3 pocketquest.py
```

The real arrangement — a browser for the screen, a printer beside it:

```bash
POCKETQUEST_SCREEN=web python3 pocketquest.py
```

Then open <http://127.0.0.1:8013>. Without a printer, send the paper to a file
and watch it in another window. Full instructions, every environment variable
and the two Symcode printer traps are in the [README](../README.md).

## Credit

Built for PSAM 5600 B: Small Linux Devices, Large Language Models — Parsons
School of Design, Fall 2026.

Written with **Claude Opus 5** as a co-author. All 53 commits carry a
`Co-Authored-By:` trailer, and the commit messages are the record of what was
decided and why — including the decisions that were wrong and got reversed.

Licensed [CC BY-NC-SA 4.0](../LICENSE). Fork it and write your own chapter.
