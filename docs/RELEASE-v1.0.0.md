# Pocket Quest v1.0.0

"The Lost Signal" plays from beginning to end.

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

**The chapter, complete.** Eight places, twenty-one scenes, three endings, and
twelve kinds of paper the player keeps.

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

**A harness, and one scene for a model to write.** The interesting half is the
harness. The model is handed a single field and the room's own lines, and
asked to say the same thing in its own words; it does not choose the player's
options, decide where the player goes, or grant items. Every reply is checked
and any that contains a time, a code, a bay number or a three-digit number is
discarded whole, because those numbers are the evidence the puzzle is built
from. A rejected reply is not re-rolled: the harness hands its complaints back
and the next prompt carries them. After three rejections the game prints the
author's own text instead, and a model that cannot be reached at all is given
up on in seconds, so nothing about the narrator can stop a run.

**One scene is open to it, `BAY 3`, and it was chosen because nothing in the
chapter depends on it.** That is the honest description. What the model
actually contributes to this release is in the commit history rather than in
the game: a hundred and one commits, every one carrying a `Co-Authored-By:`
trailer, from 30 September to 2 December.

**No dependencies for the game itself**, and it runs with the printer absent
and the AI switched off.

**Tests.** `python3 test_chapter.py` checks the chapter as data, measures every
receipt the game can print against the 32 characters a 58mm roll holds, and
plays whole runs through the game's own front door with a script on stdin.
Standard library, about a third of a second.

## Known limitations

- **The chapter has been played once by somebody who had not read it, and she
  did not understand it.** 2 December. She played it well — ten documents, the
  grille, told 016 to wait, signed and withdrew, out together at 02:32 — and
  said afterwards that she had not known what she was supposed to be doing at
  any point, or what the story had been about. Most of what happened to the
  chapter that day came out of that: a goal line on the screen, each sheet
  saying in plain words whether it records what happened or what was arranged,
  the junction's sheet moved to the junction where it can be checked against
  the room, the witness terminal rewritten to say what each button costs, the
  red light cut from seven choices to five. It has not been played again by
  anyone since, so none of that is tested.
- It was also read once by a language model from outside the project. Its
  report is `docs/REVIEW-01.md`, the answer to all eleven of its findings is
  `docs/REVIEW-01-RESPONSE.md`, and four of its questions are still open.
- **The narrator is a demonstration, not a feature.** Measured on the laptop
  against `qwen3.5:9b`: as built it never once produced a usable reply, the
  prompt having asked for about 120 characters while the harness allowed 160
  and the model wrote 190. With the budget stated and the harness's complaints
  handed back it is accepted on the first attempt six or seven times in eight,
  and about half of those are near-paraphrases of the author's own sentences.
  A 9B model does not fit on the 4 GB Pi, so it runs on a laptop or a cloud
  node and not on the device.
- The prose is a first draft, and the plain-language pass over the sentences a
  first reader stumbled on was written by the assistant rather than the
  author.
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
