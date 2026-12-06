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

**The chapter, complete.** Nine places, twenty-one scenes, three endings, and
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

**A title screen, and a panel in two languages.** The game opens on its own
name, asks for English or Chinese, and says what this is before any paper is
spent — which is also the only moment a language can be picked, since the
next thing that happens is the welcome card printing. Everything the game says
in its own voice goes through one lookup: the panel's labels, the box a
question is typed into, and what comes back when a key is not on the menu. The
printer turned out to have its own Chinese font ROM, so a player can type a
Chinese name and have it printed on the bottom of every receipt in the run;
the paper's width arithmetic counts East Asian characters as the two columns
they occupy, and since 2026-12-06 so does the folding: a Chinese line breaks
between characters, never before a closing mark, and never after an opening
one. **The chapter is translated too** — the prose, the titles, the choices
and 016's handwritten note, in `chapter_zh.py`. The station's own forms are
not, on purpose. See the known limitations below.

**Everybody gets their own number.** The first player of the day is 017, the
next 018, and the counter is on disk, so a stand that runs all afternoon files
each visitor in order behind 016 — which is also the fiction: everyone before
you is still inside.

**Print timing measured against the unit**, not estimated. The mechanism runs
at 78.7 mm/s, measured by overflowing the printer's 6.4 KB buffer with a
raster and timing three jobs of known size; the wait before a menu appears is
derived from that and from the feed it is waiting for.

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
the game: a hundred and fifty-two commits, every one carrying a
`Co-Authored-By:` trailer, from 30 September to 5 December.

**No dependencies for the game itself**, and it runs with the printer absent
and the AI switched off.

**Tests.** `python3 test_chapter.py` checks the chapter as data, measures every
receipt the game can print against the 32 characters a 58 mm roll holds, and
plays whole runs through the game's own front door with a script on stdin.
Two hundred and ninety-eight of them, standard library, about two seconds.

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
  red light cut from seven choices to five. No other person has played it
  since, so none of that is tested.
- It was also read once by a language model from outside the project, which
  played a run cold before reading a word of the design. Its report is
  `docs/REVIEW-01.md` and the answer is `docs/REVIEW-01-RESPONSE.md`. Every
  finding has been answered since: five were faults and are fixed, six were
  design calls and were taken, and three are deliberately left as they are.
  Four of the five faults were a rule stated in a commit message and held
  nowhere, and three of those had a passing test asserting the broken
  behaviour, because the test and the bug were written in the same hour.
- **The narrator is a demonstration, not a feature.** Measured on the laptop
  against `qwen3.5:9b`: as built it never once produced a usable reply, the
  prompt having asked for about 120 characters while the harness allowed 160
  and the model wrote 190. With the budget stated and the harness's complaints
  handed back it is accepted on the first attempt six or seven times in eight,
  and about half of those are near-paraphrases of the author's own sentences.
  It writes one room, `BAY 3`, which nothing in the chapter depends on.
- The prose is a first draft, and the plain-language pass over the sentences a
  first reader stumbled on was written by the assistant rather than the
  author.
- The model is slow on the device, and that is the honest cost of running it
  there. Since 5 December it runs on the Pi itself: Ollama as a service bound
  to the Pi's own `127.0.0.1:11434`, `qwen3.5:2b` resident, no node, no tunnel
  and no open port. Measured that day, eight scenes through the harness: eight
  accepted, about 8 s each, 24 s at the worst, and 54 s the first time while
  2.7 GB of model loads off the microSD. With the model resident and the game
  running, about 500 MB of the Pi's 4 GB is left. A laptop does the same work
  in about 2 s — the course allows either — and the reason for choosing the
  slower one is that a demonstration of self-hosted AI that depends on a
  laptop being awake on the right network is not a demonstration of anything.
- The arcade buttons in the original plan were removed. Two buttons cannot
  accept a typed name, and they limited every scene to two choices.
- **The story is translated and the station's forms are not.** A player who
  picks 中文 gets the panel, the title screen, every prompt, the chapter's
  prose and 016's note in Chinese; the ten documents the station prints —
  the gate slip, the junction sheet, the manifest, the witness slip — stay in
  English, and so do `BAY 2`, `ITEM 016` and every time on the clock wherever
  they appear, including inside a Chinese sentence. That line is drawn on
  purpose and in two places at once. **The fiction:** the station is a machine
  that prints English forms, and the only Chinese in the room is the voice of
  somebody who is a person. **The arithmetic:** those documents are three
  columns packed into the paper's 32, the chapter's middle act is laying two
  of them side by side and seeing which single line differs, and a Chinese
  line on this printer is 16 characters rather than 32 — so translating them
  means redesigning them, and a bay number that reads one way in the prose
  and another on the sheet is a puzzle with its answer taken out. The title
  screen says which half is which, in Chinese, rather than letting a player
  find out at the printer. Whether the split reads as a position or as an
  unfinished job is still the open question in `docs/PROJECT.md`, and it now
  wants a Chinese reader who has played *this* version.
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
