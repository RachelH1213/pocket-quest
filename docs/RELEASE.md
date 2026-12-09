# Wordlings

**Type a word. Hatch a monster. Take the throne.**

This is the showcase release, for the Final Showcase of *Small Linux Devices,
Large Language Models* on 9 December 2026.

## What it is

Wordlings is a two-minute arcade game that runs on a Raspberry Pi 5 with a
receipt printer. You type any word. A small language model on the Pi reads it
and decides what kind of creature it is. The creature hatches, its card is
printed, and it fights its way up a ladder of three champions. The creature you
leave on a seat is what the next visitor has to beat.

The screen is a web page the Pi serves to any device on the same network.
Nothing leaves the room: the model is local, and there are no accounts.

## What is in this release

- **A complete game loop**: title, how to play, hatch, card, fight, reward,
  stop-or-go, result, title, goodbye, and back to the start by itself.
- **Fights you read rather than guess**: the champion shows its next move,
  and you answer with charge, guard, strike or a special.
- **Three elements, three tempers, six specials, four kinds of weather.**
- **Eighteen hand-coded creatures** and a creature built from parts for every
  other word. The same word always hatches the same creature.
- **Shiny and secret creatures**, a numbered card for each visitor of the day.
- **Seventeen titles** to earn, and a collection book that keeps every
  creature hatched on the stand.
- **English and Chinese**, switchable on the title screen.
- **Music and sound effects** generated in the browser from code.
- **Settings, help and keyboard hints** on every screen.
- **Printed cards**: the creature when it hatches, and the result of the run,
  with a trophy for first place, or your own creature with stars round its
  head and a plaster on it for a run that keeps no seat. REPRINT CARD prints
  another copy to take home, and COLLECTION on the last screen opens the
  stand's book at the visitor's creature.
- **A ladder board for the stand**: a visitor who takes a seat pins their
  card over the champion they beat.
- **Tap to explain**: click or tap any chip, icon or number to see what it is.
- **Works without the model and without the printer.** The program makes the
  creature itself and prints to the terminal.

## How to run it

On any computer with Python 3.9 or newer:

```bash
git clone https://github.com/RachelH1213/pocket-quest.git
```

```bash
cd pocket-quest
```

```bash
POCKETQUEST_SCREEN=web python3 arena.py
```

Then open <http://127.0.0.1:8013>.

For the model, install [Ollama](https://ollama.com) and run
`ollama pull qwen3.5:9b` (laptop) or `ollama pull qwen3.5:2b` (Raspberry Pi).

The full instructions, including the Raspberry Pi and the printer, are in the
[README](../README.md).

## Known issues

- **Fire is the weakest element** against the three starting champions: about
  42% of sensible runs reach first place, against 62% for water and 76% for
  grass.
- **The second seat can be harder than the first.** Its champion hides some of
  its moves.
- **The Pi's model is slow and simple.** About eight seconds a word. When it
  fails the program makes the creature, and the card says so.
- **The Pi cannot show its own screen.** With the model loaded there is not
  enough memory left for a browser. Use a second device.
- **Made for a keyboard and a laptop-sized screen.** Every button can be
  clicked or tapped, but there is no phone layout and no gamepad.
- **One player at a time.**
- **The music has only been reviewed by its author.**
- **Paper trouble is said, not waited for.** An empty roll or a printer that
  stops answering does not stop a run; the screen says so and the sheet is not
  printed again later.
- **Played by only a handful of people so far.** A few people played it
  informally on the Pi on 8 and 9 December; no strangers have yet. The showcase
  is its first contact with them.

## Not in this release

Two-player fights, evolving creatures, and a touch layout are planned and not
started.

## Also in this repository

**Pocket Quest: The Lost Signal**, the adventure on receipt paper that this
project began as, is unchanged and still runs with `python3 pocketquest.py`.
Its release notes are in [`RELEASE-v1.0.0.md`](RELEASE-v1.0.0.md).

## Credits

Designed and directed by Xinyue Huang (Rachel). Code co-authored with Claude
Opus 5, Claude Opus 5.5 and Claude Fable 5.2; every commit names its model.
Words are read in the game by `qwen3.5` in Ollama. Fonts: Fusion Pixel Font and
Press Start 2P, SIL Open Font License 1.1. Licence: CC BY-NC-SA 4.0.
