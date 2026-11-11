"""Pocket Quest — the game.

Milestone 3: a branching game state, no AI anywhere in it.

Nothing in this file knows whether it is talking to a thermal printer or a
terminal. It asks hardware.py for a printer and some buttons and gets on with
the game.

Chapter 01 is a draft. It extends the world set out in the concept document —
the machine that should not be running, the red light, the glass key, the glass
door — and it is the author's to rewrite.
"""

import os

import hardware
import receipts
import screen

# The narrator is opt-in. Off, the game is exactly the chapter as written and
# answers instantly; on, scenes marked `narrate` are offered to the model first.
#     POCKETQUEST_NARRATOR=on python3 pocketquest.py
NARRATOR_ON = os.environ.get("POCKETQUEST_NARRATOR") == "on"
NARRATOR_ATTEMPTS = 3

# ---------------------------------------------------------------- the world

ITEMS = {
    "glass_key": {
        "name": "THE GLASS KEY",
        "rarity": "RARE ITEM",
        "code": "GK-194",
        "art": ["/\\", "/ o \\", "/_____\\"],
    },
    "the_page": {
        "name": "THE PAGE",
        "rarity": "EVIDENCE",
        "code": "PG-001",
        "art": ["+-------+", "| ~~~~~ |", "| ~~~~  |", "+-------+"],
    },
}

# Where the chapter happens. Several scenes share a place — the clearing holds
# both finding the key and turning around — so a place is not a scene, and the
# map is drawn from these, not from the story graph. `at` is (column, row), set
# by hand; `links` is what the map draws a line along.
PLACES = {
    "forest": {
        "name": "THE FOREST",
        "at": (0, 0),
        "links": ["clearing", "door"],
    },
    "clearing": {"name": "THE CLEARING", "at": (1, 0), "links": ["forest"]},
    "door": {"name": "THE GLASS DOOR", "at": (0, 1), "links": ["corridor"]},
    "corridor": {"name": "THE CORRIDOR", "at": (0, 2), "links": ["signal"]},
    "signal": {"name": "THE SIGNAL ROOM", "at": (1, 2), "links": []},
}

SCENES = {
    "forest_01": {
        "place": "forest",
        "title": "CHAPTER 01\nTHE LOST SIGNAL",
        "text": [
            "You wake beside a machine",
            "that should not be running.",
            "",
            "A red light is blinking",
            "inside the forest.",
        ],
        "choices": [
            {"label": "FOLLOW THE LIGHT", "goto": "door_01"},
            {"label": "STAY A MOMENT", "goto": "forest_02"},
        ],
    },
    "forest_02": {
        "place": "forest",
        "title": "YOU DO NOT MOVE",
        "text": [
            "The light keeps blinking.",
            "",
            "The machine beside you",
            "is still warm.",
        ],
        "choices": [
            {"label": "SEARCH THE AREA", "goto": "clearing_01"},
            {"label": "CALL FOR HELP", "goto": "silence_01"},
        ],
    },
    "clearing_01": {
        "place": "clearing",
        "title": "YOU SEARCH THE AREA",
        "text": [
            "Under a pile of leaves,",
            "you find a small glass key.",
            "",
            "Something moves behind you.",
        ],
        "give": "glass_key",
        "choices": [
            {"label": "TURN AROUND", "goto": "turn_01"},
            {"label": "RUN", "goto": "door_01"},
        ],
    },
    "turn_01": {
        "place": "clearing",
        "title": "YOU TURN AROUND",
        "text": [
            "Nothing is there.",
            "",
            "The red light is closer",
            "than it was.",
        ],
        "hp": -1,
        "choices": [
            {"label": "GO TO THE LIGHT", "goto": "door_01"},
        ],
    },
    "silence_01": {
        "place": "forest",
        "title": "YOU CALL FOR HELP",
        "text": [
            "Your voice goes nowhere.",
            "",
            "The machine beside you",
            "prints a single line:",
            "",
            "   NOBODY IS LISTENING",
        ],
        "hp": -1,
        "choices": [
            {"label": "WALK TO THE LIGHT", "goto": "door_01"},
        ],
    },
    "door_01": {
        "place": "door",
        "title": "THE GLASS DOOR",
        "text": [
            "The door has no handle.",
            "",
            "There is only a small",
            "triangular opening.",
        ],
        "choices": [
            {
                "label": "USE THE GLASS KEY",
                "goto": "corridor_01",
                "requires": "glass_key",
            },
            {"label": "KNOCK", "goto": "ending_knock", "unless": "glass_key"},
            {"label": "WALK AWAY", "goto": "ending_away"},
        ],
    },
    "corridor_01": {
        "place": "corridor",
        "title": "BEHIND THE DOOR",
        "narrate": True,  # the model may tell this one; the lines below are the fallback
        "text": [
            "A corridor of machines,",
            "all of them printing.",
            "",
            "The nearest one stops",
            "as you reach it.",
            "",
            "A page hangs from it,",
            "still warm.",
        ],
        "choices": [
            {"label": "READ THE PAGE", "goto": "page_01"},
            {"label": "WALK PAST", "goto": "room_01"},
        ],
    },
    "page_01": {
        "place": "corridor",
        "title": "THE PAGE",
        "text": [
            "It describes someone waking",
            "in a forest beside a machine.",
            "",
            "It describes the leaves,",
            "the key, the door.",
            "",
            "It stops at the line where",
            "you are standing.",
        ],
        "give": "the_page",
        "choices": [
            {"label": "GO ON", "goto": "room_01"},
        ],
    },
    "room_01": {
        "place": "signal",
        "title": "THE SIGNAL ROOM",
        "text": [
            "One machine, older than",
            "the others, still warm.",
            "",
            "This is where the red light",
            "was coming from.",
            "",
            "It is printing your name.",
        ],
        "choices": [
            {"label": "PULL THE CORD", "goto": "ending_off", "unless": "the_page"},
            {
                "label": "FEED IT THE PAGE",
                "goto": "ending_page",
                "requires": "the_page",
            },
            {"label": "SIT DOWN AND WAIT", "goto": "ending_wait"},
        ],
    },
    "ending_off": {
        "place": "signal",
        "title": "YOU PULL THE CORD",
        "text": [
            "The printing stops.",
            "The forest goes quiet.",
            "",
            "The receipts in your hand",
            "are still warm.",
            "",
            "   END OF CHAPTER 01",
        ],
        "ending": True,
    },
    "ending_page": {
        "place": "signal",
        "title": "YOU FEED IT THE PAGE",
        "text": [
            "The machine takes it back",
            "and starts again from the",
            "line where you stood.",
            "",
            "This time it prints what",
            "you are going to do next.",
            "",
            "   END OF CHAPTER 01",
        ],
        "ending": True,
    },
    "ending_wait": {
        "place": "signal",
        "title": "YOU SIT DOWN",
        "text": [
            "You let it work.",
            "",
            "It prints until morning.",
            "",
            "None of it is about you.",
            "",
            "   END OF CHAPTER 01",
        ],
        "ending": True,
    },
    "ending_knock": {
        "place": "door",
        "title": "YOU KNOCK",
        "text": [
            "Something on the other side",
            "knocks back, in the same",
            "rhythm, a moment too late.",
            "",
            "You do not knock again.",
            "",
            "   END OF CHAPTER 01",
        ],
        "ending": True,
    },
    "ending_away": {
        "place": "forest",
        "title": "YOU WALK AWAY",
        "text": [
            "The forest closes behind you.",
            "",
            "Somewhere back there the",
            "machine is still printing.",
            "",
            "   END OF CHAPTER 01",
        ],
        "ending": True,
    },
}

START = "forest_01"
STARTING_HP = 3


# ---------------------------------------------------------------- the player


class Player:
    def __init__(self):
        self.hp = STARTING_HP
        self.coins = 3
        self.inventory = []
        self.name = ""  # asked for at the start of a run
        self.seen = set()  # places the map is allowed to name
        self.number = "017"  # placeholder until save codes exist

    def has(self, item_id):
        return item_id in self.inventory


# ---------------------------------------------------------------- the game


def tell(scene, player, choices, note):
    """The prose and the choice labels for this scene.

    The author's, unless this scene is open to the narrator, the narrator is
    switched on, and what it sent survived the harness. A scene that is offered
    to the model still carries the author's version, so there is always
    something to print.
    """
    author = (scene["text"], [c["label"] for c in choices], 0, None)
    if not (NARRATOR_ON and scene.get("narrate") and len(choices) == 2):
        return author

    import harness
    import narrator

    situation = {
        # The author's own lines are what the room contains. Handing the model
        # only the title left it describing a door it had already walked
        # through and inventing a keypad that exists nowhere.
        "here": " ".join(line for line in scene["text"] if line),
        "hp": player.hp,
        "inventory": [ITEMS[i]["name"] for i in player.inventory],
        "allowed_next": [c["goto"] for c in choices],
        "items_allowed": [],
    }
    try:
        reply = harness.validated(
            situation, list(SCENES), list(ITEMS), narrator.narrate,
            attempts=NARRATOR_ATTEMPTS, log=note,
        )
    except (harness.HarnessFailure, narrator.NarratorError) as refused:
        note(f"falling back to the written scene — {refused}")
        return author

    return (
        reply["SCENE"],
        [reply["CHOICE_A"], reply["CHOICE_B"]],
        int(reply["HP_CHANGE"]),
        None if reply["ITEM_ADD"].lower() == "none" else reply["ITEM_ADD"],
    )


def available_choices(scene, player):
    """Choices the player can actually take right now.

    `requires` shows a choice only to a player holding something. `unless`
    hides one from them — someone with the key is not going to knock.
    """
    return [
        choice
        for choice in scene["choices"]
        if ("requires" not in choice or player.has(choice["requires"]))
        and ("unless" not in choice or not player.has(choice["unless"]))
    ]


def play(note=lambda message: None):
    printer, keys = hardware.get_hardware()
    player = Player()
    player.name = keys.prompt("your name")
    scene_id = START

    while True:
        scene = SCENES[scene_id]

        if "hp" in scene:
            player.hp = max(0, player.hp + scene["hp"])

        player.seen.add(scene["place"])
        screen.show(player, PLACES, scene["place"], clear=printer.is_paper)

        picked_up = None
        if "give" in scene and not player.has(scene["give"]):
            player.inventory.append(scene["give"])
            picked_up = scene["give"]

        run_is_over = scene.get("ending") or player.hp <= 0
        choices = [] if run_is_over else available_choices(scene, player)

        if scene.get("ending"):
            printer.print_lines(receipts.ending(scene, player))
        else:
            text, labels, hp_change, granted = tell(scene, player, choices, note)
            # Whatever the narrator was allowed to change, it has already been
            # through the harness; the routing underneath these labels is still
            # the program's.
            player.hp = max(0, player.hp + hp_change)
            if granted and not player.has(granted):
                player.inventory.append(granted)
                picked_up = granted
            spoken = dict(scene, text=text)
            shown = [dict(c, label=l) for c, l in zip(choices, labels)]
            printer.print_lines(receipts.story(spoken, player, shown))

        if picked_up:
            printer.print_lines(
                receipts.item(ITEMS[picked_up], len(player.inventory))
            )

        if run_is_over or player.hp <= 0:
            if player.hp <= 0:
                printer.print_lines(
                    [receipts.rule(), receipts.centre("GAME OVER"), receipts.rule()]
                )
            return

        picked = keys.wait_for_choice(labels)
        scene_id = choices[picked]["goto"]


if __name__ == "__main__":
    try:
        play(note=lambda message: print(f"  [narrator] {message}"))
    except (KeyboardInterrupt, EOFError):
        print()  # someone walked away mid-run; leave the prompt a clean line
