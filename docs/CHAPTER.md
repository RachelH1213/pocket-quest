# Pocket Quest

**An adventure game that prints on receipt paper.** A thermal printer hands you
the story one receipt at a time. A screen holds only the map, the clock and what
you can do. The puzzle is solved by putting two pieces of paper side by side.

<!-- PHOTO: the whole thing running — Pi, printer, laptop screen, and paper
     coming out of the slot. One frame, so a stranger can see what it is. -->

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

Paper hangs out of the slot
below it, already printed.

--------------------------------
PLAYER 017 RACHEL
================================
```

No menu on it. The letters are on the screen, live, where they are always
right; a receipt carrying a second copy of them was out of date the moment
anything changed, and a list of letters is not a thing anybody wants to be
holding ten minutes later. **The paper gets what happens once.**

## The puzzle is two receipts

The station prints two kinds of document and does not distinguish between them.
One records what happened. One records what was *arranged* to happen. Both look
the same.

```
GLASS GATE                        THE JUNCTION

THIS DOOR PRINTS WHAT GOES        ORDERS, NOT EVENTS.
THROUGH IT.
                                    ITEM 016  TO BAY 1,  AT 01:55
  ITEM 016  CAME IN  02:08          ITEM 017  TO BAY 3,  AT 01:58
  ITEM 017  CAME IN  02:11          ITEM 016  TO BAY 2,  AT 02:09

THE LENS PAST THIS DOOR SAW       ITEM 016 CANNOT HAVE GONE TO
SOMETHING CROSS THE SPLIT         BOTH.
BELOW, AND NOTHING ELSE
TONIGHT.                          THIS IS WHAT WAS ARRANGED.
                                  NOT ALL OF IT HAPPENED.
  02:09

EVERY LINE ON THIS SHEET
HAPPENED.
```

Each sheet says which kind it is, in those words. It did not until
2026-12-02, and the difference lived entirely in the two ledes — *prints what
goes through it* against *where this door sends things* — which is a
difference of grammar, and the first player to read the chapter cold went
straight past it and finished not knowing what the chapter was about. What the
sheets say is the **kind** of document. Which line did not happen is still the
player's.

Which bay is 016 in? **Two of those three orders were written before anybody
was inside the building.** One of them is about you: the station sent you down
BAY 3 at 01:58, ten minutes before the gate stamped you in at 02:11, and you
have not been down any bay — you are standing at the doors reading it. So that
sheet prints things that did not happen, and 01:55 is the same impossibility:
016 was not inside yet either. That leaves 02:09, which is the one the lens
also saw.

That is how the whole chapter works. Nothing has to be taken on trust, and
none of it depends on knowing what the station is.

## Paper and screen do different jobs

**Paper** carries everything that happens once: scenes, 016's note, every
record, the endings. It comes out, it is yours, it does not update.

**Screen** carries everything that has to stay right: the map, the station
clock, what is in your pockets, **what you can do and which key does it**, and
one line saying what you are trying to do and how — `FIND 016`, then
`GET THE JUNCTION'S OWN SHEET`, then `FIND A TIME ON BOTH SHEETS`. Not one
word of the story. A goal is state, like the clock; it happens nowhere.

The clock is the number on it that costs something. Reading is free — typos,
re-reading, turning a receipt over — and walking is a minute. The handover is at
02:40 — printed on the service door receipt and on the night's door schedule,
and announced from the printer twice as it comes — and a player still inside
when it arrives is filed with everything else that was still inside.

<!-- PHOTO: the screen and a hand holding a receipt, in the same shot. -->

A printed code is how paper gets back into the game — you read `GK-194` off an
item receipt and type it. Lose a receipt and the reprint desk will sell you
another for one coin, because **nothing in the chapter may be made unwinnable by
losing a piece of paper.**

## What the AI does, and what stops it

The harness is the interesting half of this, not the narrator.

The model is handed one field, `SCENE`, and the room's own lines, and asked to
say the same thing in its own words. It does not write the player's choices,
decide where a choice leads, grant an item, or produce any of the station's
numbers. Everything it sends goes through [`harness.py`](../harness.py) first,
which throws away whole any reply carrying a time, a code, a three-digit number
or a bay number — those numbers are the evidence the puzzle is made of, and one
invented minute breaks it:

```
[narrator] attempt 1: rejected — the scene writes '02:11'; numbers are the station's
[narrator] attempt 2: accepted
```

A rejected reply is not re-rolled. The harness hands its complaints back, in
its own words, and the next prompt carries them under `THE LAST TRY WAS THROWN
AWAY` — because three tries against an identical prompt is three throws of the
same die.

**One scene is open to it**, `BAY 3`, and the test for which scenes qualify is
not how atmospheric a room is but whether anything later points back at it.
Which is also the admission, and it is worth making plainly: **BAY 3 was
chosen because nothing in the chapter depends on it.** It used to be two. The
service corridor was taken back because three things point at it — the strap in
the door, the split sole, and 016's own account of why they went where the
station told them to — and because the rule against three-digit numbers is also
the rule against naming anybody here, so the one scene where 016 explains
themselves was the one scene the model could rewrite while being forbidden to
name them in it.

### The experiment, and what it measured

Three states of the same prompt, asking for `BAY 3` on an M3 Pro against
`qwen3.5:9b`:

| | accepted first try | wrote the player's purpose | named a thing not in the room |
| --- | --- | --- | --- |
| as built | **0 of 3** | — | — |
| + the real length budget, + complaints handed back | 7 of 8 | 2 of 8 | 2 of 8 |
| + the sentence of story taken out of the prompt | 6 of 8 | **0 of 8** | 1 of 8 |

**As built, the narrator was switched off and nothing said so.** The prompt
asked for "about 120 characters", the harness allowed 160, the model wrote
190, and three identical retries later the game printed the author's scene —
every time.

The second fix is the one worth keeping. A rule had been added first,
forbidding the model in words to say why the player is here, and it changed
nothing measurable. What worked was deleting one sentence of the prompt —
*Somebody came in looking for the person who came in ahead of them* — because
**a fact in a prompt with no rule referring to it does not sit there. The
model finds a use for it**, and the use it finds for a sentence of story is to
tell the story. One run had put a printer in a room that contains a gear and
some dust.

What is still true: about half of the accepted replies are near-paraphrases of
the author's own two sentences, the last hit in that table is a figure of
speech my own word list counted as an object, and eight runs is eight runs.
A 9B model does not fit on the 4 GB Pi, so this is a laptop-or-node feature
and not a device feature.

**The game is fully playable with the AI switched off**, which is how it was
built: milestones 1–5 contain no model calls at all. The model's real place in
this project is the commit history — a hundred and one commits, every one of
them carrying a `Co-Authored-By:` trailer, from 30 September to now.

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

With the narrator, against any Ollama. Which machine the model is on is the
whole of `POCKETQUEST_OLLAMA` and nothing else in the program changes.

**On this laptop** — fast, and no network between the game and the model:

```bash
ollama pull qwen3.5:9b
```

```bash
POCKETQUEST_NARRATOR=on POCKETQUEST_OLLAMA=http://127.0.0.1:11434 \
POCKETQUEST_SCREEN=web python3 pocketquest.py
```

**On the cloud node**, through a tunnel from here, because Ollama on the node
listens on `127.0.0.1` only and should. Port 11435 because this laptop is
already running an Ollama on 11434:

```bash
ssh -N -L 11435:127.0.0.1:11434 mynode
```

```bash
POCKETQUEST_NARRATOR=on POCKETQUEST_OLLAMA=http://127.0.0.1:11435 \
POCKETQUEST_SCREEN=web python3 pocketquest.py
```

Measured on the same `qwen3.5:9b`: **24 tokens/sec** on an M3 Pro against
**5.6** on the node's Ampere cores, which is two or three seconds a scene
against twenty-two to thirty-six. Neither of them is required — with no model
anywhere, the game finds out in three seconds and prints the written scene.

| Variable | What it does |
| --- | --- |
| `POCKETQUEST_SCREEN=web` | Serve the screen as a page instead of the terminal |
| `POCKETQUEST_PAPER=<file>` | Send receipts to a file when there is no printer |
| `POCKETQUEST_NARRATOR=on` | Let the model write the prose of the one scene that is open to it |
| `POCKETQUEST_OLLAMA=<url>` | Where Ollama is. Default `http://127.0.0.1:11434` |
| `POCKETQUEST_MODEL=<name>` | Which model. Default `qwen3.5:9b` |

`!` starts the chapter over at any point, and an ending offers `START AGAIN`.
Both keep the same printer and the same page open — a new process would take a
new port and leave the browser looking at a dead screen. The roll is not
rewound: a second run prints under the first, the way a real one would.

## On the Pi

```bash
ssh rachel@pocketquest.local
cd ~/pocket-quest && git pull
POCKETQUEST_SCREEN=web ~/pocketquest-venv/bin/python pocketquest.py
```

The Pi has no model of its own — this one is the 4 GB board and a 9B model does
not fit on it — so the narrator has to be somewhere the Pi can reach. On a local
network that is this laptop, which has to be told to answer anything but itself:

```bash
OLLAMA_HOST=0.0.0.0 ollama serve
```

```bash
POCKETQUEST_NARRATOR=on POCKETQUEST_OLLAMA=http://<this laptop>:11434 \
POCKETQUEST_SCREEN=web ~/pocketquest-venv/bin/python pocketquest.py
```

Reaching the cloud node from the Pi is still open: the tunnel above is opened
from the laptop, and the Pi is not in it. A public network that keeps its
clients from seeing each other breaks the local path too, so whichever is used
on the night is worth trying in the room first.

The printer is a Symcode MJ-5890K on USB. Two details are worth knowing, each
having cost an afternoon: **its bulk OUT endpoint is `0x03`, not the `0x01`
python-escpos assumes**, and **ESC/POS settings are stored in the printer
itself**, so one run that turned on double-width left every later receipt
wrapping at 16 characters until something sent `INIT`. Both are handled in
[`hardware.py`](../hardware.py) and written up in [`docs/PROJECT.md`](PROJECT.md).

## How it is put together

| File | What it is |
| --- | --- |
| [`pocketquest.py`](../pocketquest.py) | The game loop, and the chapter as data — places, scenes, paper |
| [`receipts.py`](../receipts.py) | Everything that becomes paper, typeset to 32 characters |
| [`records.py`](../records.py) | The station's own documents, printed from the run's clock |
| [`screen.py`](../screen.py) | The map and the panel, and the fog rules both screens share |
| [`web.py`](../web.py) | The screen as a page, served by the game itself |
| [`language.py`](../language.py) | Every line the game speaks in its own voice, in English and Chinese |
| [`chapter_zh.py`](../chapter_zh.py) | The chapter in Chinese: the prose, the titles, the choices, 016's note. Not the station's forms — see the top of the file |
| [`hardware.py`](../hardware.py) | The only file that touches a printer or a GPIO pin |
| [`narrator.py`](../narrator.py) | One HTTP request to Ollama, standard library only |
| [`harness.py`](../harness.py) | What the model is not allowed to have written |
| [`test_chapter.py`](../test_chapter.py) | The chapter as data, every receipt measured, and whole runs played |

About 4,000 lines of Python, a fifth of it tests, written between 30 September
and 1 December 2026.

## Status

**The Lost Signal** plays end to end: three acts, three endings, and twelve
kinds of paper the player keeps. `python3 test_chapter.py` runs two hundred
and ninety-nine tests over it.

- [x] 1. Pi → printer → `POCKET QUEST / HELLO PLAYER`
- [x] 2. Input → different printed output
- [x] 3. Branching game state, no AI
- [x] 4. Story and Item receipt formats
- [x] 5. One short complete playable adventure
- [x] 6. AI narrator
- [x] 7. Harness validating the narrator
- [ ] 8. The Pi reaching the model host on its own

**On this branch there is a second game, The Arena.** A visitor types a word,
a model on the Pi reads it into a creature, the creature's card is printed,
and it fights its way up a ladder of creatures left by earlier visitors.
`python3 arena.py`, or `POCKETQUEST_SCREEN=web python3 arena.py` for the page;
`python3 test_arena.py` for its tests. It has run on the Pi and been played
through by the author; no visitor has played it yet. What it is, what was measured and what is not done are in
[`docs/PROJECT.md`](PROJECT.md), under *The arena*.

The banner and the trophy on the arena's paper were generated in ComfyUI with
the checkpoint Juggernaut XL (by KandooAI, the Ragnarok version) and chosen by
the author; `tools/art.py` then makes real pixel art of them. The prompts, the
settings, the seeds and what the checkpoint's terms say are in
[`docs/ART.md`](ART.md). Everything on the arena's page is drawn by the
program instead: the sky and hills behind the stage, the toy-block steps the
champions stand on, and every creature. The music is not a recording either: it is written
out as notes in `arena_page/music.js` and played by the browser.

The arena's page is set in [Fusion Pixel
Font](https://github.com/TakWolf/fusion-pixel-font), the 12-pixel proportional
face for simplified Chinese, by TakWolf, release 2026.11.10. It is not part of
this project and is not under this project's licence: it is used under the
SIL Open Font License 1.1, and its licence and those of the fonts it is built
from are beside it in [`arena_page/font/`](../arena_page/font/). The blocky
capitals of its names, keys and title are
[Press Start 2P](https://www.zone38.net/) by CodeMan38, also under the SIL Open
Font License 1.1, with its licence beside it as
`arena_page/font/PressStart2P-OFL.txt`. The page falls back to the system's
fonts if the files are missing.

Known rough: the prose is a first draft, and the arcade buttons were dropped in
favour of a keyboard because two buttons cannot take a typed name.

It has now been played once, on 2026-12-02, by somebody who had not read a line
of it. She played it well — ten documents, the grille, told 016 to wait, signed
and withdrew, out together at 02:32 — and said afterwards that she had not known
what she was supposed to be doing at any point, and did not know what the story
had been about. Everything above about the goal line on the screen, the two
sheets naming their own kind, and the terminal's wording is what came out of
that. It has not been played again by anyone since.

## Licence, and why this one

Everything here that was made for this project — the code, the chapter, the
receipt typography — is under [**CC BY-NC-SA 4.0**](../LICENSE). The one thing
here that was not is the two fonts in `arena_page/font/`, which keep their own
licences (above). Use it, change it, teach from it. Three
conditions: credit the original, **don't sell it or anything made from it**, and
release your changes under the same terms.

A permissive software licence such as MIT was the default choice and was not
the right one here. Pocket Quest is not a library that other programs link
against. The code and the writing are a single work, and the part that most
needs protecting is the chapter, which MIT would allow someone to sell. The
`NC` term prevents that. The `SA` term is there because forking the project to
write another chapter is a reasonable thing to want to do, and that work should
stay open as well.

Creative Commons [advises against using CC licences for
software](https://creativecommons.org/faq/#can-i-apply-a-creative-commons-license-to-software),
on the grounds that they do not address source and binary distribution or
patent grants. Neither concern applies to this project: there is no binary, no
patent, and the source is the work. The alternative was to license the code and
the writing separately, MIT for one and CC BY-NC-SA for the other, and that was
rejected because the two cannot be separated here. [`records.py`](../records.py)
is a program and a piece of the story at the same time.

Contributions are welcome under the [Contributor Covenant
2.1](../CODE_OF_CONDUCT.md).

## More

- [`docs/PROJECT.md`](PROJECT.md) — definition, hardware notes, decisions, open
  questions
- [`docs/DESIGN-016.md`](DESIGN-016.md) — the chapter's design, and why each
  rule in it exists
- [`docs/REVIEW-01.md`](REVIEW-01.md) — the first reading from outside the
  project, and [what was done about it](REVIEW-01-RESPONSE.md)
- [`AGENTS.md`](../AGENTS.md) — how AI assistants work on this repo

---

By **Xinyue Huang** (Rachel). Course project for PSAM 5600 B: Small Linux
Devices, Large Language Models — Parsons School of Design, Fall 2026.

© 2026 Xinyue Huang ([@RachelH1213](https://github.com/RachelH1213)), under
CC BY-NC-SA 4.0.

Written with **Claude Opus 5** as a co-author: every commit carries a
`Co-Authored-By:` trailer, and the commit messages are the record of what was
decided and why.
