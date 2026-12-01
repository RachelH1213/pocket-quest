# Pocket Quest

**An adventure game that prints on receipt paper.** A thermal printer hands you
the story one receipt at a time. A screen holds only the map, the clock and what
you can do. The puzzle is solved by putting two pieces of paper side by side.

<!-- PHOTO: the whole thing running — Pi, printer, laptop screen, and a run's
     worth of receipts spread out on the desk. -->

You are 017. You walked into an abandoned transfer station looking for 016, who
went in ahead of you and left a note. The station has already filed them as
having left alone, and it is waiting for a witness to confirm it. The witness it
has in mind is you.

```
================================
          POCKET QUEST
================================

THE JUNCTION

The corridor opens out and
three doors face you, each
with a number painted on it.

BAY 1. BAY 2. BAY 3.

All three are shut. You have
not been through any of them.

A keypad, and one line of
type above it: OPEN WHICH?

WHAT DO YOU DO?

[A] TYPE A BAY NUMBER
[B] GO BACK UP TO THE RED LIGHT

--------------------------------
PLAYER 017 RACHEL
================================
```

## The puzzle is two receipts

The station prints two kinds of document and does not distinguish between them.
One records what happened. One records what was *arranged* to happen. Both look
the same.

```
GLASS GATE                        THE JUNCTION

THIS DOOR PRINTS WHAT GOES        WHERE THIS DOOR SENDS THINGS.
THROUGH IT.
                                    01:55  ITEM 016  BAY 1
  ITEM 016  CAME IN  02:08          02:09  ITEM 016  BAY 2
  ITEM 017  CAME IN  02:11          02:10  ITEM 017  BAY 3

THE LENS PAST THIS DOOR SAW
SOMETHING GO BY.

  02:09
  02:12
```

Which bay is 016 in? The last line of the junction sheet says the station sent
**you** down BAY 3, a minute before you came in, and you have not been down any
bay — you are standing at the doors reading it. So that sheet prints things that
did not happen. 01:55 is the same impossibility: 016 was not inside yet. 02:09
is the one the lens also saw.

That is the whole chapter in miniature. Nothing is taken on trust, and none of
it requires knowing what the station is.

## Paper and screen do different jobs

**Paper** carries everything that happens once: scenes, 016's note, every
record, the endings. It comes out, it is yours, it does not update.

**Screen** carries only what has to be watched: the map, the station clock, what
is in your pockets, and what you can do. Not one word of the story.

<!-- PHOTO: the screen and a hand holding a receipt, in the same shot. -->

A printed code is how paper gets back into the game — you read `GK-194` off an
item receipt and type it. Lose a receipt and the reprint desk will sell you
another for one coin, because **nothing in the chapter may be made unwinnable by
losing a piece of paper.**

## The AI is a narrator and nothing else

The program owns the rules. The model gets one field, `SCENE`, and writes two or
three sentences of prose. The choices are the author's, the routing is the
program's, and the numbers belong to the station.

A harness checks every reply before a character reaches the printer, and throws
away whole any reply that carries a time, a code, a three-digit number or a bay
number:

```
[narrator] attempt 1: rejected — the scene writes '02:11'; numbers are the station's
[narrator] attempt 2: rejected — the scene writes 'BAY 2'; numbers are the station's
[narrator] attempt 3: accepted
```

Three failures and the game prints what the author wrote instead, so the model
can never stop the game. Two scenes are open to it — the ones nothing else
points back at.

**The game is fully playable with the AI switched off**, which is how it was
built: milestones 1–5 contain no model calls at all.

## Running it

Python 3 and no dependencies for the game itself. `python-escpos` and `pyusb`
only if a printer is attached, `gpiozero` only on a Pi.

```bash
python3 pocketquest.py                  # terminal, keyboard, no printer needed
```

The real arrangement is a browser for the screen and the printer beside it:

```bash
POCKETQUEST_SCREEN=web python3 pocketquest.py
```

and open <http://127.0.0.1:8013>. Without a printer attached, send the paper to
a file and watch it in another window:

```bash
POCKETQUEST_SCREEN=web POCKETQUEST_PAPER=/tmp/paper.txt python3 pocketquest.py
tail -F /tmp/paper.txt
```

With the narrator, against any Ollama:

```bash
POCKETQUEST_NARRATOR=on POCKETQUEST_OLLAMA=http://127.0.0.1:11434 \
POCKETQUEST_SCREEN=web python3 pocketquest.py
```

| Variable | What it does |
| --- | --- |
| `POCKETQUEST_SCREEN=web` | Serve the screen as a page instead of the terminal |
| `POCKETQUEST_PAPER=<file>` | Send receipts to a file when there is no printer |
| `POCKETQUEST_NARRATOR=on` | Let the model write the prose of two scenes |
| `POCKETQUEST_OLLAMA=<url>` | Where Ollama is. Default `http://127.0.0.1:11434` |
| `POCKETQUEST_MODEL=<name>` | Which model. Default `qwen3.5:9b` |

## On the Pi

```bash
ssh rachel@pocketquest.local
cd ~/pocket-quest && git pull
POCKETQUEST_SCREEN=web ~/pocketquest-venv/bin/python pocketquest.py
```

The printer is a Symcode MJ-5890K on USB. Two things cost an afternoon each and
are worth knowing: **its bulk OUT endpoint is `0x03`, not the `0x01`
python-escpos assumes**, and **ESC/POS settings live in the printer**, so one
run that turned on double-width left every later receipt wrapping at 16
characters until something sent `INIT`. Both are handled in
[`hardware.py`](hardware.py) and written up in [`docs/PROJECT.md`](docs/PROJECT.md).

## How it is put together

| File | What it is |
| --- | --- |
| [`pocketquest.py`](pocketquest.py) | The game loop, and the chapter as data — places, scenes, paper |
| [`receipts.py`](receipts.py) | Everything that becomes paper, typeset to 32 characters |
| [`records.py`](records.py) | The station's own documents, printed from the run's clock |
| [`screen.py`](screen.py) | The map and the panel, and the fog rules both screens share |
| [`web.py`](web.py) | The screen as a page, served by the game itself |
| [`hardware.py`](hardware.py) | The only file that touches a printer or a GPIO pin |
| [`narrator.py`](narrator.py) | One HTTP request to Ollama, standard library only |
| [`harness.py`](harness.py) | What the model is not allowed to have written |

About 2,600 lines, 51 commits, 30 September to now.

## Status

Chapter 01 plays end to end — three acts, three endings, eleven kinds of paper.

- [x] 1. Pi → printer → `POCKET QUEST / HELLO PLAYER`
- [x] 2. Input → different printed output
- [x] 3. Branching game state, no AI
- [x] 4. Story and Item receipt formats
- [x] 5. One short complete playable adventure
- [x] 6. AI narrator
- [x] 7. Harness validating the narrator
- [ ] 8. The Pi reaching the model host on its own

Known rough: the prose is a first draft, the chapter has had no playtesting by
anyone who did not write it, and the arcade buttons were dropped in favour of a
keyboard because two buttons cannot take a typed name.

## Licence, and why this one

Everything here — the code, the chapter, the receipt typography — is under
[**CC BY-NC-SA 4.0**](LICENSE). Use it, change it, teach from it. Three
conditions: credit the original, **don't sell it or anything made from it**, and
release your changes under the same terms.

A permissive software licence like MIT was the obvious default and is the wrong
shape for this. Pocket Quest is not a library somebody links against; the code
and the writing are one object, and the part worth protecting is the chapter.
MIT would let someone put the station on a shelf for money, and `NC` is the
clause that says no. `SA` is there because the natural thing to do with this is
fork it and write your own chapter — which is welcome, and should stay open when
you do.

The honest objection is that Creative Commons [advises against using CC licences
for software](https://creativecommons.org/faq/#can-i-apply-a-creative-commons-license-to-software),
because they say nothing about source versus binary distribution or about patent
grants. Neither applies here: there is no binary, no patent, and the source *is*
the work. Splitting the repo — MIT for the code, CC BY-NC-SA for the writing —
was the alternative, and was rejected because the line between the two does not
exist in this project: [`records.py`](records.py) is simultaneously a program and
a piece of the story.

Contributions are welcome under the [Contributor Covenant
2.1](CODE_OF_CONDUCT.md).

## More

[`docs/PROJECT.md`](docs/PROJECT.md) — definition, hardware notes, decisions, open
questions · [`docs/DESIGN-016.md`](docs/DESIGN-016.md) — the chapter's design, and
why each rule in it exists · [`AGENTS.md`](AGENTS.md) — how AI assistants work on
this repo

---

Course project for PSAM 5600 B: Small Linux Devices, Large Language Models —
Parsons School of Design, Fall 2026.

© 2026 Rachel H. ([@RachelH1213](https://github.com/RachelH1213)), under
CC BY-NC-SA 4.0.

Written with **Claude Opus 5** as a co-author: every commit carries a
`Co-Authored-By:` trailer, and the commit messages are the record of what was
decided and why.
