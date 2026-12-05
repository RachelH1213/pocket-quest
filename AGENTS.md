# Working rules for AI assistants on Pocket Quest

Read this before doing anything in this repository. `docs/PROJECT.md` holds the
full project definition; this file is about *how to work here*.

## What this project is

A physical adventure game. A Raspberry Pi 5 holds the game state, a thermal
receipt printer is the output, and the player types on a keyboard with a screen
beside the printer holding the map, the clock, what they are carrying and what
they can do — and not one word of the story. The arcade buttons in the original
plan were dropped on 2026-11-11: two buttons cannot take a typed name, and they
capped every scene at two choices. An AI model writes the prose of one scene,
tightly constrained.

## Non-negotiable design rules

1. **The program owns the rules and the state.** The AI narrator never decides
   what happens, never edits the game state, never invents items or exits. It
   receives structured state and returns prose.
2. **The game works without AI.** Milestones 1-5 contain no model calls at all.
   If the AI is unreachable, the game must still be playable.
3. **All AI output is validated before use.** Nothing reaches the printer until
   the harness has checked it against the expected structure.
4. **Hardware code stays separate from game logic** wherever it is practical, so
   the game can be developed and tested without a printer attached.

## How to work here

- **Work incrementally.** One milestone at a time, in the order in
  `docs/PROJECT.md`. Verify each one before starting the next.
- **Do not add features that were not asked for.** Not "while I was in there",
  not "you'll probably want". If something seems missing, say so and wait.
- **Do not over-engineer.** Prefer the plain, obvious version. This is a course
  project built by someone learning; clever is worse than clear.
- **Explain technical decisions in beginner-friendly language.** The author is
  new to the terminal, git, and Linux. Say what a command does before running it,
  and how to check it worked.
- **Ask before any major architectural change.** Explain why it is needed first.
- **The repository is the project's memory, not the chat.** Decisions,
  constraints and progress belong in `docs/PROJECT.md` and in commit messages —
  not in a conversation that will be closed.
- **Keep documentation current.** When an important decision changes, update
  `docs/PROJECT.md` in the same change.
- **Run the tests before committing.** `python3 test_chapter.py` — standard
  library, about half a second, no printer and no model needed. If a change
  makes a test fail, the test is usually right: each one is there because
  something went wrong once. If it is genuinely the test that is wrong, change
  the test in the same commit and say so in the message.
- **A new rule about the chapter goes in the tests, not only in prose.** The
  letters not moving, the paper never describing a button that is not on the
  menu, no number that is evidence in prose: these are design rules that a
  later edit would otherwise quietly break.

## Attribution

Course policy: every commit gets a `Co-Authored-By:` trailer naming the specific
model that helped write it.
