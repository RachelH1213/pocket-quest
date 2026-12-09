# Transcripts: the prompts behind the major decisions

The course asks for a record of how the model was directed. This page holds
the prompts that set the direction of the project: five of them, each at a
point where the work changed course, followed by a table of the decisions that
came out of them.

Prompt 1 is quoted exactly as sent, and prompt 4 with a few lines cut. Prompts 2, 3 and 5 were written in
Chinese, which is the language I work in, and are given here in English
translation; prompt 2 is abridged and says where. The raw session logs are not
published, because they contain a home network password, addresses and other
people's names. They are kept, and any part can be shown in person.

## 1. Starting the project

**30 September 2026. To Claude Opus 5, in Claude Code.** The message that
started the repository, in the session where the idea had been talked over
since 16 September. It sets the scope, the order of work and the
working rules before any code exists, and those rules became
[`AGENTS.md`](../AGENTS.md) and [`docs/PROJECT.md`](PROJECT.md).

```text
I am starting a new project called Pocket Quest for my Small Linux Devices,
Large Language Models course.

Pocket Quest is an AI-powered physical adventure game built around a Raspberry
Pi 5 (4GB RAM) and a thermal receipt printer.

Instead of playing primarily through a screen, the player experiences the game
through printed receipts. Receipts can contain story scenes, choices, quests,
clues, maps, collectible items, and other game objects.

The player will make choices using physical buttons connected to the Raspberry
Pi. The Raspberry Pi will maintain the actual game state, including the current
scene, inventory, player status, and progression.

Eventually, an AI model will act as a constrained narrator. It should NOT
control the game rules or arbitrarily change the game state. The AI will
receive structured game state and generate narrative content within rules
defined by the program. A harness will validate AI output before anything is
accepted or printed.

Important design principle:
The game must work as a basic branching physical game before AI is added.

Initial development milestones:
1. Raspberry Pi -> thermal printer -> print "POCKET QUEST / HELLO PLAYER"
2. Physical buttons -> Raspberry Pi -> different printed outputs
3. Implement a basic branching game state without AI
4. Implement Story and Item receipt formats
5. Build one short complete playable adventure
6. Add AI narrator
7. Add a harness to validate structured AI output
8. Only later consider remote AI through Oracle or D12

Must-have:
- Raspberry Pi 5
- thermal receipt printer
- physical player input
- persistent game state
- branching choices
- Story receipts
- Item receipts / physical inventory
- one complete playable adventure
- constrained AI narrator

Nice-to-have, NOT required initially:
- small display
- sound
- QR codes
- save codes
- multiple players
- local AI
- Oracle integration
- D12 API
- local/cloud model routing

For development, follow these rules:
- Work incrementally.
- Do not add features that I did not ask for.
- Do not over-engineer the project.
- Explain important technical decisions to me in beginner-friendly language.
- Before making a major architectural change, explain why and ask me.
- Test and verify each milestone before moving to the next.
- Keep hardware-specific code separated from game logic when practical.
- Treat the repository, not the chat session, as the long-term project memory.
- Keep documentation updated when important decisions change.

Before writing any implementation code:
1. Restate your understanding of the project.
2. Propose a simple initial repository structure.
3. Tell me what information you still need from me.
4. Help me create CLAUDE.md, AGENTS.md, README.md, and docs/PROJECT.md.
5. Do NOT start implementing the game yet.
```

**What came of it.** The repository, its rules files and its milestone list
(`5794140`). Two lines in this prompt shaped everything after it: the model
"should NOT control the game rules", and "the game must work … before AI is
added". Both are still true of Wordlings.

## 2. The brief for a second game

**6 December 2026. To Claude Fable 5.2, in a new session.** Three days before
the showcase. Pocket Quest was finished and its tests passed, and the one
person who had played it cold did not understand it. I asked the session I had
been working in to help me write a brief for a fresh one, so that the new
session would start from the evidence and the constraints and not from the old
session's attachment to the game. Translated from Chinese and abridged; the
omitted part lists existing code that could be reused.

```text
You are a senior game designer and producer who has shipped commercial games
that people chose to spend their time on. I need you to redesign a game for me
from that point of view.

The project is called Pocket Quest. It runs, its tests are green and its
documentation is complete. The problem is that it is not fun, and it does not
feel like a game. I want a different one.

STEP 1: DIAGNOSE BEFORE YOU PROPOSE

Before you offer any new idea, read the code and the documents and answer one
question: why does this not feel like a game?

Do not be polite, and do not say "it could be better". I want a judgement at
the level of mechanics. What decision is the player actually making at each
step? Is there failure? Is there a cost? Is there anything the player gets
stronger or smarter at? How is information given, and what does the player do
with it?

One piece of evidence: in the only cold playtest, on 2 December, the player
finished the game and then said that for the whole of it they had not known
what they were supposed to do, or what the story was about.

Propose only after the diagnosis. If your conclusion is "change the story and
it works", give your reasons. If it is "the form itself does not hold", say so
directly. I accept the second answer.

HARD CONSTRAINT A: THE DEVICE AND THE PAPER (physical facts, not negotiable)

These were measured at real cost. Do not reinvent them and do not design
around them.
- Raspberry Pi 5, 4 GB RAM, aarch64. RPi.GPIO does not work; use gpiozero.
- A 58 mm USB ESC/POS thermal printer, driven with python-escpos.
- 32 ASCII characters to a line, or 16 Chinese characters. Images are at most
  384 dots wide.
- Paper moves at 78.7 mm/s. A 20-line receipt takes about one second.
- Paper is one-way: what is printed cannot be changed or taken back. There is
  no cutter. This is a limit and may also be a design resource.
- A full run currently uses about 44 receipts, 165 cm of paper. Paper costs
  money and the roll has to be changed during the show.
- Input is a USB keyboard. The screen is a web page the game serves itself
  from the Python standard library, opened by any device on the network.
- The self-hosted model is Ollama with qwen3.5:2b, kept loaded. A typical
  reply takes 8 seconds; the slowest measured was 24. With the model loaded
  the board has about 500 MB to spare. A wait of 8 to 24 seconds is a fact the
  design has to face, not a delay it may ignore.
- The game uses no third-party libraries. Keep it that way.

HARD CONSTRAINT B: WHAT THE COURSE GRADES

The course never asked for a game, and never asked for fun. It asks for novel
custom software, developed with an AI model, that makes this small Linux
device do something transformative beyond its original purpose. So the design
must satisfy all of these:
1. The device is used for something it was not made for. This is the thesis
   of the course, not a bonus.
2. The self-hosted model takes a real part on the device, for a reason, and is
   constrained. The present game lets the model write prose for one room and
   discards any reply containing a digit. Keep that level of rigour.
3. The repository is part of the work: README, attribution, commit history,
   issues and pull requests, a release. Every commit already carries a
   Co-Authored-By trailer. That is an asset. Do not let the new plan destroy
   it.

HARD CONSTRAINT C: TIME

Today is 6 December 2026. The showcase is on Wednesday 9 December. The
existing version runs and can be shown. So give me two things, written
separately:
A. The real design: the game you believe is right, without the three-day
   limit.
B. The version that can be finished by Tuesday night: an honest subset of A,
   built on the existing machine.
If you believe A cannot produce even one decent slice in three days, say so
and do not force it. Then I show the current version and A waits until after
the showcase.
```

**What came of it.** A diagnosis first: the player made no decision that could
be wrong, so nothing was at stake. The first proposal was still a story game
and I turned it down. The second was a ladder of champions that visitors
replace, which became Wordlings. The diagnosis and both proposals are in
[`REDESIGN-02.md`](REDESIGN-02.md); the first rules landed in `0532f1c`.

## 3. One agent builds, another checks

**6 December 2026, late evening. To Claude Fable 5.2.** By the first night of Wordlings one
session was designing, coding, generating pictures and reporting on its own
work, and its reports said everything was fine when it was not. Translated
from Chinese.

```text
Hand the actual development to another window: fork the Raspberry Pi session
and message it to build the web page. Open a further window for ComfyUI and
have that model generate the pictures. You are the controller. You talk to the
other windows, you check and review what they deliver, and you go back and
forth with me until it is right.
```

And, a few hours later:

```text
Have your two sub-sessions do the work. When their results come back, review
them yourself and improve on them, then send them back to be polished again.
I am going to sleep now, so do not ask me questions.
```

**What came of it.** The setup used for the rest of the project. The developer
session writes code and is the only one that commits. The controller writes
its briefs, then opens the game and plays it before reporting anything as
done. It is described in
[`MAKING-OF.md`](MAKING-OF.md#2-more-than-one-agent-each-with-one-job).

## 4. A brief from the controller to the developer

**9 December 2026. From the controller session (Claude Fable 5.2) to the
developer session (Claude Opus 5.5).** One example of the thirty-odd briefs that passed
between the two agents, shortened by a few lines and otherwise as sent. It starts from what I saw, quotes my
words, gives the rule and says how the result will be checked. Two earlier
rounds had tried to place the explanation bubble cleverly; my one sentence
replaced them.

```text
Round 29 from the controller, one fix, urgent: the tip bubble goes DIRECTLY
UNDER the thing tapped, always. No more clever placement.

Rachel's screenshot (Pi, fight, ~1000x650): she tapped the 3>2>1 strip at the
top right; THE LADDER bubble floated to the middle of the stage, ~400px to the
left of the strip, between the two plates and over her own plate's right half,
tail pointing at nothing. Her words: put it straight underneath, do not care
what it covers below, nobody minds while reading it.

Rule, replacing all of Round 27/28 placement:
1. The bubble opens directly below its target, 5px gap, tail on the bubble's
   top edge pointing up at the target's centre. Horizontally centred on the
   target, then slid only as far as needed to stay inside the stage.
2. It may cover anything below it: plates, cards, the intent bubble, fighters,
   scenery. No avoidance logic at all.
3. Only exception: if below would leave the stage or reach the move keys, open
   directly ABOVE instead, tail down. Never left/right, never elsewhere.
4. Width: natural width up to 270px, text balanced; no narrowing to dodge
   things.
5. Delete the avoidance code rather than leaving it unused. tipCheck(): bubble
   is directly below (or above) its target within 8px, horizontally
   overlapping the target, tail present and its tip within the target's
   horizontal span, bubble inside the stage, not over the keys.

Check every tippable on fight (both plates, top bar: wheel, weather, 3>2>1),
versus, hatch, inspect, collection; 1000x565, 1000x650, 1440x900, 800x1154;
EN and ZH. Both test files, one commit, short report. Silent testing, do not
push.
```

**What came of it.** Commit `5e1ec80`: the placement search was deleted, and
the layout checker now fails any bubble that is not directly under its target.

## 5. The standard the work is held to

**7 and 8 December 2026. To the controller session.** A standing instruction
rather than a task, given after I kept finding problems the model's own
reviews had passed. Two messages, the second sent the next evening, given here
together. Translated from Chinese.

```text
When the work is done, review the whole game again yourself. Look for anything
unreasonable: the content, the logic, the layout of the interface, and whether
it is a complete game with everything a finished commercial game has. Do not
do only what I point at. Every time I look I find problems. Think the way I
do, as a professional game designer, and go through every detail, the ones I
mentioned and the ones I did not.
```

**What came of it.** Every later round ended with a full pass over every
screen in both languages at three window sizes, and each rule it produced
became a test: no text cut off, no version number on screen, no line on a
card wider than the paper.

## The decisions

| Date | Decision | Why | Where |
| --- | --- | --- | --- |
| 30 Sep | The model never controls rules or state; the game must work without it | A model's output cannot be trusted with an outcome | Prompt 1, `5794140` |
| 11 Nov | Arcade buttons replaced by a keyboard and a screen | Two buttons cannot take a typed name, and held every scene to two choices | [`PROJECT.md`](PROJECT.md) |
| 6 Dec | A second game, on the same hardware | The only cold playtest: the player finished without knowing what it was about | Prompt 2, [`REDESIGN-02.md`](REDESIGN-02.md) |
| 6 Dec | The model is asked for one sentence, then one element, and nothing else | On the Pi a whole creature took 28 s and timed out; this takes about 8 s | `9edfa49` |
| 6 Dec | ComfyUI makes the fixed art on paper; creatures are drawn by code | Generated art cannot match a creature invented seconds ago from a stranger's word | `c280bcb`, [`MAKING-OF.md`](MAKING-OF.md#pictures-from-comfyui) |
| 6 Dec | A controller agent checks a developer agent | An agent reviewing its own work reports that it is fine | Prompt 3 |
| 8 Dec | No line under a move saying what it will do this round | Telling the player every consequence leaves nothing to decide | `a51e514` |
| 8 Dec | No version number and no decorative separators anywhere a player looks | A finished game does not show them | `2463bbc` |
| 8 Dec | A visitor who takes a seat pins their own card on the board; a reprint key replaces a second automatic card | Two papers came out stuck together | `82ee1d4`, `dcdf8c3` |
| 9 Dec | Art for paper is judged on paper | A picture that read on screen turned grey on thermal paper | `740692c` |
