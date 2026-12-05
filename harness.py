"""The harness — milestone 7.

Everything the model sends passes through here before the game believes any of
it. Nothing in this file talks to a model or to a printer: it is given a parsed
reply and the situation it was asked about, and it answers with a list of what
is wrong. An empty list means the reply may be used.

The checks are not hypothetical. The first real reply from the narrator broke
three of them, against a prompt that had spelled all three out.
"""

import re

import receipts

MAX_SCENE_CHARS = 160  # five lines of paper, once the program has wrapped it
MAX_SCENE_LINES = 5  # counted after wrapping, not as the model typed it

# Numbers are the station's and the chapter turns on them: 01:55 against 02:08
# is the only piece of reasoning in it, and a single invented minute breaks it.
# The prompt says so too, but a prompt is a request and this is not.
#
#   02:08 / 2:08     a time
#   H-27 / GK-194    a code
#   016 / 014        somebody
#   BAY 2            somewhere
NUMBERS = re.compile(
    r"\b\d{1,2}:\d{2}\b|\b[A-Z]{1,3}-\d{1,4}\b|\b\d{3}\b|\bBAY\s*\d\b",
    re.IGNORECASE,
)


class HarnessFailure(RuntimeError):
    """The model never produced a usable reply."""


def check(reply, state, known_states, known_items):
    """Everything wrong with this reply, as plain sentences. Empty means fine.

    The model writes prose and nothing else, so this is what is left to check:
    that there is some, that it fits the paper, and that it has not written a
    number.
    """
    problems = []

    scene = reply.get("SCENE") or []
    if not scene:
        problems.append("the scene is empty")

    # Line breaks are the program's job — receipts.py wraps to the paper. What
    # is checked here is length, which is a question about the writing and not
    # about typesetting: too much prose is too much however it is broken up.
    written = sum(len(line) for line in scene)
    if written > MAX_SCENE_CHARS:
        problems.append(
            f"the scene is {written} characters, the limit is {MAX_SCENE_CHARS}"
        )
    wrapped = receipts.wrap(scene)
    if len(wrapped) > MAX_SCENE_LINES:
        problems.append(
            f"the scene fills {len(wrapped)} lines of paper, "
            f"the limit is {MAX_SCENE_LINES}"
        )

    for line in scene:
        found = NUMBERS.search(line)
        if found:
            problems.append(
                f"the scene writes {found.group()!r}; numbers are the station's"
            )
            break

    named = [s for s in known_states if s.lower() in " ".join(scene).lower()]
    if named:
        problems.append(f"the scene names the game state {named[0]!r}")

    return problems


def validated(state, known_states, known_items, narrate, attempts=3, log=None):
    """A reply that passed every check, or HarnessFailure after enough tries.

    Rejected replies are thrown away whole. Nothing partially correct is kept,
    and nothing is quietly repaired: a reply either earns its way in or the
    game falls back on what the author wrote.

    **What is wrong is handed back.** `narrate` is asked again with the
    complaints about the last attempt, in these same words, because three
    tries against an identical prompt is three rolls of a die: the first live
    run after the length rule was tightened came back 189, 167 and 194
    characters against a limit of 160, and was never told so.
    """
    complaints, last = [], []
    for attempt in range(1, attempts + 1):
        reply = narrate(state, last)
        problems = check(reply, state, known_states, known_items)
        if not problems:
            if log:
                log(f"attempt {attempt}: accepted")
            return reply
        complaints.append((attempt, problems))
        last = problems
        if log:
            for problem in problems:
                log(f"attempt {attempt}: rejected — {problem}")
    raise HarnessFailure(
        f"{attempts} attempts, none usable: "
        + "; ".join(p for _, ps in complaints for p in ps)
    )
