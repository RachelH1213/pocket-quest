# Pocket Quest v1.0.0

Chapter 01, "The Lost Signal", plays from beginning to end.

## What this is

Pocket Quest is an adventure game that prints on a thermal receipt printer. The
story comes out on paper, one receipt per action, and the player keeps it. A
screen beside the printer shows the map, the station clock, what the player is
carrying and what they can do. The story itself is never on the screen.

You are 017. You have come into an abandoned transfer station looking for 016,
who went in ahead of you and left a note. The station has already recorded 016
as having left alone, and it needs a witness to confirm that record before the
handover. The last act of the chapter asks you whether to confirm it.

## What is in this release

**Chapter 01, complete.** Eight places, twenty-one scenes, sixteen kinds of
receipt, three endings.

**The paper puzzle.** The station prints records of what happened and records of
what was arranged to happen, in the same format, without marking which is
which. Working out where 016 is means noticing that one of the documents
describes the player doing something they have not done.

**Receipt typography** set to the 32 characters a 58 mm roll allows. The
station's documents are tables in capitals; a note written by a person is mixed
case, indented and signed, so the two can be told apart at a glance.

**A map in the browser**, served by the game itself using only the Python
standard library. Places that have not been visited are not drawn, and the
marker moves between places as the player travels.

**An AI narrator with one job.** The model is given a single field and writes
two or three sentences of description for one scene. It does not choose the
player's options, decide where the player goes, or grant items. A harness
checks every reply and discards any that contains a time, a code, a bay number
or a three-digit number, because those numbers are the evidence the puzzle is
built from. After three rejected replies the game prints the author's own text
instead, and a model that cannot be reached at all is given up on in seconds,
so nothing about the narrator can stop a run.

**No dependencies for the game itself**, and it runs with the printer absent
and the AI switched off.

**Tests.** `python3 test_chapter.py` checks the chapter as data, measures every
receipt the game can print against the 32 characters a 58mm roll holds, and
plays whole runs through the game's own front door with a script on stdin.
Standard library, about a third of a second.

## Known limitations

- The chapter has been read and played once from outside the project, and by
  a language model rather than a person. Its report is `docs/REVIEW-01.md` and
  not all of it is acted on.
- The prose is a first draft.
- Print timing is estimated rather than measured. The game waits a calculated
  number of seconds for a receipt to finish, and those constants have not been
  calibrated against the printer.
- The Pi cannot reach the model host by itself. The narrator needs an SSH
  tunnel from the laptop for now, which is milestone 8.
- The arcade buttons in the original plan were removed. Two buttons cannot
  accept a typed name, and they limited every scene to two choices.
- There are no photographs in the README yet.

## Running it

Python 3, no dependencies:

```bash
python3 pocketquest.py
```

With the screen in a browser:

```bash
POCKETQUEST_SCREEN=web python3 pocketquest.py
```

then open <http://127.0.0.1:8013>. The [README](../README.md) has the full
instructions, the environment variables, and notes on the two problems the
Symcode printer caused.

## Credit

By Xinyue Huang (Rachel). Course project for PSAM 5600 B: Small Linux Devices,
Large Language Models, Parsons School of Design, Fall 2026.

Written with Claude Opus 5 as a co-author. Every commit carries a
`Co-Authored-By:` trailer, and the commit messages record what was decided and
why.

Licensed under [CC BY-NC-SA 4.0](../LICENSE).
