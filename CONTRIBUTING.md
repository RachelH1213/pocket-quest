# Contributing

Thanks for looking. This is a course project, and it is open so that other
people can learn from it or build on it.

## Before you start

- Read [`AGENTS.md`](AGENTS.md). It holds the project's working rules, and they
  apply to people and to AI assistants alike.
- Read [`docs/PROJECT.md`](docs/PROJECT.md) for what has already been decided
  and why.
- By taking part you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

## Setting up

Python 3.9 or newer. No packages are needed to run or test the game.

```bash
POCKETQUEST_SCREEN=web python3 arena.py
```

```bash
python3 test_arena.py
```

```bash
python3 test_chapter.py
```

## The rules that matter most

1. **The page decides nothing.** Every number and every outcome comes from
   `arena_rules.py`. The web page only draws what it is told.
2. **The terminal screen and the web screen take the same calls.** A test
   checks this.
3. **Standard library only.** `python-escpos` is allowed inside `hardware.py`
   and nowhere else.
4. **The game must work with no model and no printer.**
5. **Every line the game says lives in `arena_words.py`, in English and
   Chinese.**
6. **A new rule goes into the tests.** If you fix a bug, add the test that
   would have caught it.

## Sending a change

- Work on a branch and open a pull request. Do not push to `main`.
- Keep commits small. Each message says what changed and why.
- Run both test files before you commit.
- If an AI model helped write a commit, name it with a `Co-Authored-By:`
  trailer. This repository keeps an honest record of who wrote what.
- Pull requests are merged with a merge commit, never squashed, so the
  trailers survive.

## Never commit

WiFi names or passwords, network addresses, API keys, or anything personal.
This repository is public.

## Reporting a problem

Open an issue. Say what you did, what you expected, and what happened. A
screenshot helps. For a problem on the Pi, include the model name and the
output of `systemctl status pocketarena`.
