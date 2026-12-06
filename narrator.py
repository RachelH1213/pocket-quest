"""The AI narrator — milestone 6.

The program owns the rules. This file hands the model a description of the
situation and asks for one scene's worth of prose, in a shape the program can
read back. It does not decide anything: what the model sends is parsed here and
checked by the harness before any of it touches the game.

The model is never shown the names of the game's states, and is never asked
where the player should go next. The program knows the map and does the
routing. Measured over five runs each, being shown the state names made the
model write them into the player's choices eight times; not being shown them
made that impossible, and the acceptance rate went from one in five to four in
five at the same speed.

Talks to Ollama over its plain HTTP API, so there is no SDK to install.

**Where the model runs.** On the Pi, beside the game -- which is what week 11
asks for and what the course calls *self-host on the device*. There is no
node: the free Oracle instance was reclaimed for idleness on 2 December and
the capacity has to be won back, so nothing here may depend on a machine
somewhere else. The course's Plan C allows exactly this, and allows a laptop
as well for a student whose device is too small.

This Pi is the 4 GB one, so the model is small: `qwen3.5:2b`, 2.7 GB on disk,
pinned by `POCKETQUEST_MODEL` in the service file. `qwen3.5:9b` is what a
laptop runs and is still the default here, because a laptop is where this file
is developed and the Pi states its own answer. Measured on the Pi 2026-12-05,
eight scenes through the harness: 8 accepted, about 8 s each, 24 s at the
worst, and 54 s the first time while the model loads off the microSD -- which
is why the service sets `OLLAMA_KEEP_ALIVE=30m` and the model stays resident
for a whole afternoon of players.
"""

import json
import os
import socket
import urllib.error
import urllib.parse
import urllib.request

ENDPOINT = os.environ.get("POCKETQUEST_OLLAMA", "http://127.0.0.1:11434")
MODEL = os.environ.get("POCKETQUEST_MODEL", "qwen3.5:9b")
# Measured on the Pi 2026-12-05: a single scene takes 4-11 s, worst of five
# 11.2 s. 180 was sized for a CPU-only cloud node writing thousands of
# reasoning tokens before it answered, which `think: False` below put a stop
# to. Sixty is five times the worst measurement, and the point of a ceiling is
# that a pathological case costs a minute rather than three.
TIMEOUT = 60
# Whether anything is listening is a different question from how long a scene
# takes to write, and it has a different answer. A host that is simply not
# there — the model service stopped, or a laptop on somebody else's wifi —
# would spend
# the whole generation timeout finding out, which in front of people is three
# minutes of a game that looks broken. So the socket is tried first, briefly,
# and a dead narrator costs a few seconds and a line in the log.
CONNECT_TIMEOUT = 3

# One field. The model writes the prose for a scene and nothing else — not the
# choices, which are the author's, and not a number of any kind, which belong
# to the station. A protocol with no field for a thing is the cheapest way of
# making that thing impossible.
FIELDS = ("SCENE",)

# What is not in here is as considered as what is. There used to be a second
# sentence of world — *Somebody came in looking for the person who came in
# ahead of them* — and over eight live runs two of the eight wrote the player's
# purpose back out (*you stand here looking for someone who came before*) and
# two named a thing the room has not got, one of them a printer in a room that
# contains a gear. Without it: none wrote a purpose and all eight wrote about
# the gear and the dust.
#
# It is the same fault as the inventory, taken out of this prompt the same
# morning. **A fact in a prompt with no rule referring to it does not sit
# there; the model finds a use for it**, and the use it finds for a sentence of
# story is to tell the story. What the model needs to know is the register and
# what is in the room.
PROMPT = """\
You write one short paragraph for a game that prints on receipt paper.

The place: a transfer station nobody works at any more, still running, still
printing. Flat, plain sentences. No fantasy, no exclamation marks, nothing
addressed to the reader. Present tense, second person.

WHAT IS HERE
{here}

RULES
- Say the same thing in your own words. Everything in this room is listed under
  WHAT IS HERE. Do not add an object that is not in it, and do not take one
  away.
- **Two sentences, and no more.** Together they must come to under 150
  characters. The paper is 32 characters wide and a scene gets five lines of
  it, so a third sentence will not fit and the reply will be thrown away.
  Write sentences, not lines; the printer decides where they break.
- **No numbers of any kind.** No times, no codes, no door numbers, no
  identification numbers. The station prints those itself and it is wrong about
  them more often than not.
- Nobody speaks. No dialogue, no quotation marks.
- Do not mention what the player can do next. Those are printed separately.
- **Describe the room and nothing else.** Do not say who the player is, why
  they are here, or what they are looking for. The screen says that, in one
  line, and this is the one room in the chapter that is only a room. The
  world above is there so you know what kind of place this is, not to be
  written back out.

Reply with one field and nothing else:
SCENE:
<a sentence>
<a sentence>
"""


# Added to the prompt when the harness has already thrown a reply away. Three
# tries against an identical prompt is three rolls of a die: the first live run
# after the length rule was tightened came back 189, 167 and 194 characters
# against a limit of 160 and was never told so. A harness that only says no is
# a dice cup; this is what makes it a conversation.
RETRY = """

THE LAST TRY WAS THROWN AWAY
{problems}

Write it again. Everything in WHAT IS HERE and nothing else, and shorter.
"""


class NarratorError(RuntimeError):
    """The model could not be reached, or sent something unreadable."""


def build_prompt(state, problems=()):
    """Note what is absent: the map, and the player's pockets.

    The model is told what is in the room it is describing, not where the exits
    lead and not what the player is carrying.

    The inventory used to be in here, and it had a reason: back when the model
    wrote the choices as well, it offered to take a glass key the player was
    already holding. There are no choices now — one field, `SCENE` — so that
    cannot happen, and the fact was left with no job. A fact with no job in a
    prompt gets used anyway: asked for BAY 3 it wrote *You hold the glass key,
    gate slip, and departure slip*, which is the program's state read back to
    the player, on paper that will be wrong as soon as they pick anything else
    up. What the player is holding is already in their hand, in receipts.
    """
    prompt = PROMPT.format(here=state["here"])
    if problems:
        prompt += RETRY.format(
            problems="\n".join(f"- {problem}" for problem in problems)
        )
    return prompt


def listening():
    """Whether there is anything at the other end, settled in seconds."""
    where = urllib.parse.urlsplit(ENDPOINT)
    port = where.port or (443 if where.scheme == "https" else 80)
    try:
        socket.create_connection((where.hostname, port), CONNECT_TIMEOUT).close()
        return True
    except OSError:
        return False


def ask_model(prompt):
    """Send the prompt to Ollama and hand back the raw reply."""
    if not listening():
        raise NarratorError(f"nothing listening at {ENDPOINT}")
    body = json.dumps(
        {
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "think": False,  # qwen3.5 reasons by default and never reaches an answer
            # 220 is five times the harness's budget on purpose. Capping it
            # near the budget looks like the obvious saving and is the
            # opposite: measured on the Pi over eight scenes each, 220 took
            # 8.5 s at 1.25 attempts and 70 took 20.0 s at 2.00, because a
            # reply cut off mid-sentence is rejected and the whole generation
            # is paid again. Let it overrun and let the harness refuse it.
            "options": {"temperature": 0.8, "num_predict": 220},
        }
    ).encode()
    request = urllib.request.Request(
        f"{ENDPOINT}/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.load(response)["response"]
    except (urllib.error.URLError, TimeoutError, OSError) as problem:
        raise NarratorError(f"could not reach the model at {ENDPOINT}: {problem}")


def parse(reply):
    """Read the model's reply into a dict. Raises if the scene is missing."""
    found = {}
    scene = []
    # Anything before the first labelled field is the scene, whether or not the
    # model remembered to write "SCENE:" above it. Reading a reply loosely is
    # not the same as accepting it: the harness still checks every field.
    current = "SCENE"
    for line in reply.strip().splitlines():
        label, _, rest = line.partition(":")
        if label.strip() in FIELDS:
            current = label.strip()
            if current == "SCENE":
                if rest.strip():
                    scene.append(rest.strip())
            else:
                found[current] = rest.strip()
        elif current == "SCENE" and line.strip():
            scene.append(line.strip())

    found["SCENE"] = scene
    missing = [f for f in FIELDS if f not in found or found[f] in ("", [])]
    if missing:
        raise NarratorError(f"reply was missing {', '.join(missing)}:\n{reply}")
    return found


def narrate(state, problems=()):
    """One scene, as the model wrote it. Nothing here has been checked yet.

    `problems` is what the harness said about the last attempt, in its own
    words, and is empty on the first.
    """
    return parse(ask_model(build_prompt(state, problems)))
