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
import records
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
        "rarity": "016 LEFT IT FOR YOU",
        "code": "GK-194",
        # Triangular, like the opening in the door it opens.
        "art": ["/\\", "/ o \\", "/_____\\"],
    },
}

# What 016 left on the bench. Mixed case and a signature, because everything
# the station prints is a table in capitals: a person's paper has to look like
# it came from somewhere else.
NOTE = (
    [
        "You finally fell asleep.",
        "I left you the dry socks.",
        "",
        "I'll check the red light.",
        "Meet me there when you wake.",
        "",
        "I'm still wearing your strap.",
        "It squeaks.",
    ],
    "016",
)

PLACES = {
    "shelter": {"name": "THE SHELTER", "at": (0, 0), "links": ["gate"]},
    "gate": {"name": "THE GLASS GATE", "at": (1, 0), "links": ["desk"]},
    "desk": {"name": "THE RED LIGHT", "at": (1, 1), "links": []},
}

SCENES = {
    "shelter_01": {
        "place": "shelter",
        "title": "CHAPTER 01\nTHE LOST SIGNAL",
        "text": [
            "Rain all night, and now it",
            "has stopped.",
            "",
            "The sleeping bag beside you",
            "is empty and cold. There are",
            "wet footprints at the way",
            "out, and one of them drags a",
            "thin line behind it.",
            "",
            "Paper under your cup.",
        ],
        "hand": NOTE,
        "choices": [
            {"label": "SEARCH THE SHELTER", "goto": "shelter_02"},
            {"label": "FOLLOW THE FOOTPRINTS", "goto": "gate_01"},
        ],
    },
    "shelter_02": {
        "place": "shelter",
        "title": "UNDER THE BENCH",
        "text": [
            "Dry socks, folded. And",
            "behind them, pushed back",
            "against the wall where you",
            "would have to look for it,",
            "a key cut out of glass.",
            "",
            "It is the shape of a",
            "triangle.",
        ],
        "give": "glass_key",
        "choices": [
            {"label": "FOLLOW THE FOOTPRINTS", "goto": "gate_01"},
        ],
    },
    "gate_01": {
        "place": "gate",
        "title": "THE GLASS GATE",
        "text": [
            "The red light is behind the",
            "door, blinking, and the door",
            "has no handle. There is only",
            "a small triangular opening.",
            "",
            "A tag hangs beside it:",
            "SPARE KEY: SHELTER BENCH.",
            "",
            "On the other side, somebody",
            "drags a foot across the",
            "floor and stops.",
        ],
        "choices": [
            {
                "label": "USE THE GLASS KEY",
                "goto": "gate_02",
                "requires": "glass_key",
                # Typing the code is how the player learns that paper works
                # doors here. The answer is on the item receipt in their hand.
                "ask": "glass_key",
            },
            {
                "label": "GO BACK FOR THE KEY",
                "goto": "shelter_02",
                "unless": "glass_key",
            },
        ],
    },
    "gate_02": {
        "place": "gate",
        "title": "THROUGH THE DOOR",
        "text": [
            "The door swings and stays",
            "open behind you.",
            "",
            "A lens the size of a coin is",
            "set into the wall. It blinks",
            "once as you pass it, and",
            "something further down the",
            "corridor starts printing.",
        ],
        # The action first, then the paper: the slip's last entry is the player,
        # a moment ago, and that is the only reason to believe any of it.
        "prints": ["GATE_LOG"],
        "choices": [
            {"label": "GO ON TO THE RED LIGHT", "goto": "desk_01"},
        ],
    },
    "desk_01": {
        "place": "desk",
        "title": "UNDER THE RED LIGHT",
        "text": [
            "A terminal, and the red light",
            "on top of it going round.",
            "",
            "The clock on the wall says",
            "02:11.",
            "",
            "It prints without being",
            "asked.",
        ],
        "prints": ["DEPARTURE_DESK"],
        # Act two is where the player goes looking. It is not built yet.
        "end_of_built": True,
    },
}

START = "shelter_01"
STARTING_HP = 3  # vestigial: no scene in this chapter touches it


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

        # `end_of_built` is a scaffold, not a scene: it stops the run where the
        # chapter stops being written, without printing an ending that does not
        # exist yet.
        run_is_over = (
            scene.get("ending") or scene.get("end_of_built") or player.hp <= 0
        )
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

        if "hand" in scene:
            printer.print_lines(receipts.hand(*scene["hand"]))

        if picked_up:
            printer.print_lines(
                receipts.item(ITEMS[picked_up], len(player.inventory))
            )

        for name in scene.get("prints", []):
            printer.print_lines(getattr(records, name))

        if scene.get("end_of_built"):
            print("\n  [act two is not built yet]")
            return

        if run_is_over or player.hp <= 0:
            if player.hp <= 0:
                printer.print_lines(
                    [receipts.rule(), receipts.centre("GAME OVER"), receipts.rule()]
                )
            return

        picked = keys.wait_for_choice(labels)
        choice = choices[picked]

        # A choice may want something typed off a piece of paper. Getting it
        # wrong costs nothing at all: the player is reading, and reading is
        # free. Only the walking in this chapter has a price.
        if "ask" in choice:
            wanted = ITEMS[choice["ask"]]["code"]
            while keys.prompt(f"{ITEMS[choice['ask']]['name']} CODE") != wanted:
                print("  not that code. it is on the receipt.")

        scene_id = choice["goto"]


if __name__ == "__main__":
    try:
        play(note=lambda message: print(f"  [narrator] {message}"))
    except (KeyboardInterrupt, EOFError):
        print()  # someone walked away mid-run; leave the prompt a clean line
