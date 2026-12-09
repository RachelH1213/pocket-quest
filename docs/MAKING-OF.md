# How Wordlings was made

I am a designer and not a programmer. I made this project by directing AI
coding models, and I did not write the code by hand. This page describes how
that worked: the workflow, the rules, where the models failed, and what
surprised me.

## In one paragraph

I decided what the game should be and judged every result by playing it. The
models wrote all the code. Between those two sat a set of written rules, a
test suite that grew every time something went wrong, and a habit of asking for
pictures before accepting anything visual. What helped most was playing the
game myself and saying exactly what felt wrong.

## The tools

| Tool | Used for |
| --- | --- |
| **Claude Code** (desktop app) with Claude Opus 5, Opus 5.5 and Fable 5.2 | All code, tests and documentation |
| **Ollama** with `qwen3.5:2b` (on the Pi) and `qwen3.5:9b` (on the laptop) | The model *inside* the game, reading each word |
| **ComfyUI** with Juggernaut XL | The banner and trophy printed on paper |
| **Git and GitHub** | Every change is a commit with a `Co-Authored-By:` trailer |
| **Raspberry Pi 5** and a 58 mm USB thermal printer | The device |

## The workflow

### 1. Rules the model reads before it does anything

Two files sit at the top of the repository and are loaded into every session.

- [`AGENTS.md`](../AGENTS.md) holds the working rules: explain things for a
  beginner, ask before a big structural change, do not add features nobody
  asked for, run the tests before committing, a new rule goes into the tests.
- [`CLAUDE.md`](../CLAUDE.md) adds the hardware facts that are easy to get
  wrong: this is a Pi 5, so `RPi.GPIO` does not work; the printer is 32
  characters wide; game logic must run on the laptop without the hardware.

[`docs/PROJECT.md`](PROJECT.md) is the project's memory: what is being built,
the milestones, the open questions, and a log of every decision with its
reason. A new session reads it and knows why things are the way they are.

### 2. More than one agent, each with one job

By the end there were three sessions running side by side.

- **A controller.** It never writes game code. It turns what I say into a
  precise written brief, sends it to the developer, then checks the result
  itself by opening the game and playing it, and only then reports to me.
- **A developer.** It writes the code and the tests, takes its own
  screenshots, and commits.
- **An art session**, used for the ComfyUI pictures.

I split the roles because an agent that writes code and then checks its own
work usually reports that everything is fine. A second agent that only checks
found problems the first one missed. Each session also had less to keep in
mind.

### 3. Tests are where rules live

Whenever something went wrong, the fix was not finished until a test would
catch it happening again. Examples that are now tests:

- The terminal screen and the web screen must accept exactly the same calls.
- No text may be cut off by its box, in either language.
- The note under a fight button must be the same whatever the opponent is
  about to do (so the game cannot give away the answer).
- Every creature must face its opponent.
- The start button's label must be visible at every moment of its animation.

The fight rules have a simulator, [`tools/balance.py`](../tools/balance.py),
that plays thousands of runs and reports the win rate for each element and how
often each title is earned. Balance changes were made against those numbers,
not by feel.

### 4. Pictures before decisions

For anything visual, the developer first makes one comparison sheet with three
or four options drawn on real game elements. I pick one. Only then is it
applied everywhere. This rule came from failure: the guard effect was built and
rejected three times from written descriptions before we switched to sheets,
and then it was right the first time.

### Pictures from ComfyUI

The creatures are drawn by code. The pictures *around* them were where an
image model could help, so I used **ComfyUI** (Comfy Desktop, ComfyUI 0.47.0)
on my Mac with the **Juggernaut XL** checkpoint: 28 steps, CFG 5, the
`dpmpp_2m` sampler with the `karras` scheduler, about two minutes a picture.

![A ComfyUI workflow for one of the pictures: checkpoint, prompt, negative prompt, sampler and save nodes](img/comfyui-workflow.jpg)

How it went:

1. **The coding model wrote the workflows.** I had not used ComfyUI before.
   Claude wrote one workflow file per picture, with the prompt, the size and
   the settings filled in. They are in [`comfyui/`](comfyui/), and can be
   dragged onto the ComfyUI canvas and run.
2. **Several candidates, each with a letter.** Each picture had three to six
   candidates, from different prompts or seeds. I was shown them side by side
   and answered with a letter.
3. **Three rules for every prompt:** no characters and no text in the picture
   (the program adds those); empty space where the game puts its bars and
   words; and pure black and white for anything going to the printer, because
   thermal paper cannot print grey.
4. **Down to one-bit pixels.** [`tools/art.py`](../tools/art.py) turns a
   generated picture into a 384-dot, one-bit image the printer can take.

What is in the game now:

| The banner on every card | The trophy on a first-place slip |
| --- | --- |
| ![A castle with flags, in black and white pixels](img/comfy-print-header.png) | ![A trophy with a star, in black and white pixels](img/comfy-print-trophy.png) |

What did not survive: I also generated two full-screen backgrounds and a
podium. They looked good alone and wrong behind the creatures, which are flat
pixel shapes: the styles did not match, and the screen read as a collage. The
backgrounds on screen are now drawn by the program in the same pixel style as
the creatures. The generated files and their workflows are still in the
repository as a record.

The lesson was where an image model belongs in this project: in fixed pieces
that are made once, chosen by a person and stored, not in anything that has to
match a creature invented from a stranger's word a few seconds ago. Prompts,
seeds and the checkpoint's terms are in [`ART.md`](ART.md).

### 5. Small commits that say why

Every commit does one thing and its message says what changed and why. Every
commit names the model that wrote it. The history is the attribution record.

### 6. Memory across sessions

A conversation with a model eventually fills up. Two things carry the work
across: a `HANDOFF.md` written before starting a fresh session, and a small
set of saved notes about how I like to work ("mute the sound when testing",
"show me pictures before big visual changes", "audit every screen yourself").

## How the AI is used inside the game

The game does not trust the model.

- It is asked for one sentence and one of three elements. Nothing else.
- It never touches a number or an outcome.
- Its answer is checked by code, and thrown away if it fails.
- The game works with no model at all.

This is the "harness": the code around the model that decides what the model
is allowed to have said. See the README and [`summoner.py`](../summoner.py).

## What was hard

**The first game failed its only real test.** Pocket Quest, an adventure
printed on receipts, was finished and had 299 passing tests. The first person
to play it without help reached the end and said she had not known what she
was supposed to be doing or what the story was about. Every test passed and
the game still did not work for a real player. I started Wordlings three days
before the showcase.

**The Pi's model is slow, and the fix was to ask for less.** The first version
asked the model for a whole creature. On the Pi that took 28 seconds and every
word timed out. Asking for half as much took 18 seconds and returned the same
answers whatever the word was. The version that works asks for one sentence
and one element, which takes about 8 seconds. Ordinary code does everything
else.

**A model cannot see or hear.** The models wrote a full visual interface and
music without being able to look at or listen to either. Layout is checked by
a script that measures every element. The guard effect went through three
rejected versions. The music is notes in a file that only a person can judge.

**The AI's reviews missed what a person finds in a minute.** I asked for full
audits several times and got clean reports. Then I played for sixty seconds
and found a button whose label blinked out of existence, a close button hidden
behind a card, and keyboard shortcuts that existed but were shown nowhere. The
audits improved when the controller was told to play the game by hand at my
window size instead of reading the code, and when each thing I found became a
test.

**A test file that silently ran two thirds of its tests.** One line in the
wrong place meant 103 of 155 tests ran and the rest were never defined. The
report said "OK". There is now a test that checks the test file itself.

**The hardware.** The printer's USB endpoint is not the one the library
assumes, and printer settings persist after the program exits. Each of those
cost an afternoon. `RPi.GPIO` does not work on a Pi 5. All three are written
down in `CLAUDE.md` so no session repeats them.

## What was surprising

- **Order matters to a small model.** Asked for the element first, the model
  called ice cream "fire" and then wrote a sentence about a hot fireball to
  justify it. Asked for the sentence first, it wrote "cold and sticky treat"
  and then chose water.
- **Small models lean on list position.** Given a list of options, the Pi's
  model picked the first few almost regardless of the word.
- **Telling the player too much removes the game.** An early version printed,
  under every button, exactly what pressing it would do this round. It was
  accurate and helpful, and it left nothing to think about. Removing it made
  the game better.
- **Short complaints worked better than long specifications.** "This looks
  stuck on" or "why are there two logos" led to better results than the
  detailed instructions I wrote.
- **How much one person can make this way.** Two complete games in two
  languages, a hardware device and its documentation, in about 320 commits
  between 30 September and 9 December.

## What I would do differently

- Put the game in front of a stranger in week three, not week nine.
- Start with the separate checking agent from the first day.
- Ask for comparison pictures from the beginning for anything visual.
- Decide what the model inside the game is for before writing any prompt.

## The record of the prompts

The key moments of the project, in the words I actually typed, with what
happened next and the commit for each: [`TRANSCRIPTS.md`](TRANSCRIPTS.md).

## Where to look

- [`AGENTS.md`](../AGENTS.md), [`CLAUDE.md`](../CLAUDE.md): the rules the models work under.
- [`docs/PROJECT.md`](PROJECT.md): every decision and its reason.
- [`docs/REDESIGN-02.md`](REDESIGN-02.md): why a second game was built.
- The commit history: `git log` reads as a diary of the project.
