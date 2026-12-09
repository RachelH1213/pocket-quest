"""Tests for chapter 01. Standard library only, like the game.

    python3 test_chapter.py            # all of it, about a second
    python3 test_chapter.py -v         # with the name of every test

Three kinds of test, in this order:

**The chapter as data.** Every `goto` lands somewhere, every `take` names a
piece of paper that exists, every `requires` names something that can actually
be had. These catch the mistakes that come from the chapter being a dictionary
rather than code: a typo in a scene id is not a syntax error, it is a room the
player walks into and never comes out of.

**Paper.** Every receipt the game can print, printed, and every line measured
against the 32 characters a 58mm roll holds. A line that overflows is not an
exception anywhere — it is a receipt that comes out wrong, three weeks later,
on the real printer.

**Whole runs.** The game played end to end through its own front door, with a
script on stdin, checking what came out of the printer. Nothing is stubbed out
except the seconds spent waiting for paper.

The one thing these cannot do is play the chapter. They check that it works,
not that it is any good.
"""

import contextlib
import io
import os
import queue
import re
import socket
import sys
import tempfile
import threading
import unittest
import urllib.request
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hardware
import harness
import pocketquest as pq
import language
import receipts
import records
import screen


# The answers the chapter asks the player to type, and the piece of paper each
# one is printed on. The game does not check that the player is holding it —
# somebody who wrote the number on their hand may type it — but a player who
# never saw the paper cannot know the number, so for the purpose of asking
# whether a run can still be finished, this is the same as needing the paper.
#
# Kept here rather than in the game because it is a fact about the puzzle, and
# the test is the only thing that has to reason about it.
PRINTED_ON = {
    "02:08": "gate_slip",
    # On the junction's own sheet, as the one order a door also saw. Which is
    # the whole of the reconcile question: the time is printed twice, on an
    # order and on an event, and nowhere else in the station do two sheets
    # agree on a minute.
    "02:09": "junction_sheet",
    "H-27": "lock_receipt",
    "GK-194": "glass_key",
    "017": None,  # the player's own number, on every receipt they own
    "BAY 1": None,  # painted on the door in front of them
    "BAY 2": None,
    "BAY 3": None,
    "1": None,
    "2": None,
    "3": None,
}

# Prose may not state a number the puzzle turns on: a time, a code, or a bay.
# The rule and its reason are in docs/DESIGN-016.md.
#
# This is **narrower than the rule the narrator is held to**, and deliberately
# so. `harness.NUMBERS` also forbids any three-digit number, which is how
# people are named in this chapter — 016 is in the prose of seven of the
# author's own scenes, and `CONFIRM 016 HAS LEFT` is the terminal's offer. The
# rule the author is held to is therefore *no number that is evidence*: a
# person is not evidence, a time on a log is. Question 5 in
# `docs/REVIEW-01.md` asks the author to settle the wording; this is the
# reading the chapter already uses.
PROSE_NUMBERS = re.compile(
    r"\b\d{1,2}:\d{2}\b|\b[A-Z]{1,3}-\d{1,4}\b|\bBAY\s*\d\b", re.IGNORECASE
)

# Two places the author's prose says a number on purpose. A door the player is
# standing in front of is furniture; a door on a log is evidence.
PROSE_EXEMPT = {
    # The junction has to show three numbered doors — the design mandates it,
    # and the scene's last line is the proof the player catches the machine
    # with. See question 5 in docs/REVIEW-01.md.
    ("junction_01", "BAY 1. BAY 2. BAY 3."),
}


@contextlib.contextmanager
def mock_stdin(*lines):
    """Stand in for the keyboard for the length of a `with`."""
    was, sys.stdin = sys.stdin, io.StringIO("\n".join(lines) + "\n")
    try:
        yield
    finally:
        sys.stdin = was


# Every run gets its own number off a counter now, so the suite pins one:
# `017` is what the chapter was written against and what these tests assert.
# `setdefault`, so a run of the suite can still be pointed at another number.
os.environ.setdefault("POCKETQUEST_NUMBER", "017")


def a_player(*held):
    """A player holding the named paper and flags, and nothing else."""
    player = pq.Player()
    player.name = "TESTER"
    player.came_in = pq.START_MINUTE + 3
    for thing in held:
        if thing in pq.PAPERS:
            player.inventory.append(thing)
        else:
            player.flags.add(thing)
    return player


def has_a_menu(scene):
    """Scenes `available_choices` may be asked about."""
    return not scene.get("ending")


def named_by(condition):
    """A condition as a list, whether it was written as one or not."""
    if condition is None:
        return []
    return [condition] if isinstance(condition, str) else list(condition)


def variants(scene):
    """A scene's conditional texts, however many it has."""
    swap = scene.get("text_if") or []
    return [swap] if isinstance(swap, dict) else list(swap)


def flags_read_in_code():
    """Flags that `records.py` and the game loop read directly.

    A flag does not have to be read by a `requires` to be doing work: the
    cancelled plan carries two more rows for a player who signed first, and it
    asks `player.has` for that itself.
    """
    found = set()
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("records.py", "pocketquest.py", "receipts.py"):
        with open(os.path.join(here, name)) as source:
            found.update(re.findall(r'\.has\(\s*"([a-z_0-9]+)"', source.read()))
    return found


def everything_printed():
    """Every line of the chapter a player can end up reading, with where.

    Scene titles and prose, the conditional variants, the menu labels, the
    welcome card, and all twelve of the station's own sheets.

    Written for Q2 -- *does the paper ever say `CHAPTER`* -- which is a
    question about the whole chapter and could not be asked before, because
    nothing enumerated it. It is the same enumeration the 2026-12-02 word
    counts were done by hand.
    """
    for scene_id, scene in pq.SCENES.items():
        yield scene_id, scene["title"]
        for line in scene["text"]:
            yield scene_id, line
        for variant in variants(scene):
            for line in variant["text"]:
                yield scene_id, line
        for choice in scene.get("choices", []):
            yield scene_id, choice["label"]
    for line in receipts.card(
        language.SAYS["pocket quest card"]["en"],
        language.SAYS["what the card says"]["en"],
    ):
        yield "the welcome card", line
    player = a_player()
    for _, build in records.ALL:
        for line in build(player):
            yield build.__name__, line


def every_choice():
    """Every choice in the chapter, with the scene it is in."""
    for scene_id, scene in pq.SCENES.items():
        for choice in scene.get("choices", []):
            yield scene_id, choice


def settable():
    """Everything a player can end up having: paper, and flags somebody sets."""
    things = set(pq.PAPERS)
    for scene_id, scene in pq.SCENES.items():
        if "flag" in scene:
            things.add(scene["flag"])
    for scene_id, choice in every_choice():
        if "flag" in choice:
            things.add(choice["flag"])
        if "take" in choice:
            things.add(choice["take"])
    return things


# --------------------------------------------------------- the chapter as data


class TheChapterIsWellFormed(unittest.TestCase):
    def test_every_goto_lands_somewhere(self):
        for scene_id, choice in every_choice():
            if "goto" in choice:
                self.assertIn(
                    choice["goto"], pq.SCENES, f"{scene_id}: {choice['label']}"
                )

    def test_every_typed_route_lands_somewhere(self):
        for scene_id, choice in every_choice():
            for answer, target in (choice.get("routes") or {}).items():
                self.assertIn(target, pq.SCENES, f"{scene_id}: {answer!r}")

    def test_every_scene_is_in_a_place_on_the_map(self):
        for scene_id, scene in pq.SCENES.items():
            self.assertIn(scene["place"], pq.PLACES, scene_id)

    def test_every_place_on_the_map_has_a_scene_in_it(self):
        used = {scene["place"] for scene in pq.SCENES.values()}
        self.assertEqual(set(pq.PLACES), used)

    def test_every_take_names_a_piece_of_paper(self):
        for scene_id, choice in every_choice():
            if "take" in choice:
                self.assertIn(choice["take"], pq.PAPERS, scene_id)

    def test_every_take_is_guarded_so_no_copy_is_free(self):
        """Taking something twice must not print it twice.

        A room is only printed once, but its choices stay on the menu for as
        long as they are offered. If a `take` is not hidden once the player has
        the thing, walking back in and pressing it again hands over another
        copy for nothing — which is the reprint desk's job, and the reprint
        desk charges a coin.
        """
        for scene_id, choice in every_choice():
            if "take" not in choice:
                continue
            self.assertIn(
                choice["take"],
                named_by(choice.get("unless")),
                f"{scene_id}: {choice['label']} can be taken twice",
            )

    def test_every_reprint_names_a_piece_of_paper(self):
        for scene_id, choice in every_choice():
            if "reprint" in choice:
                self.assertIn(choice["reprint"], pq.PAPERS, scene_id)

    def test_every_code_prompt_names_paper_with_a_code_on_it(self):
        for scene_id, choice in every_choice():
            if "ask" in choice:
                sheet = pq.PAPERS[choice["ask"]]
                self.assertIn("code", sheet, scene_id)

    def test_every_condition_names_something_a_player_can_have(self):
        things = settable()
        for scene_id, choice in every_choice():
            for key in ("requires", "unless"):
                for thing in named_by(choice.get(key)):
                    self.assertIn(thing, things, f"{scene_id}: {key}={thing!r}")
        for scene_id, scene in pq.SCENES.items():
            for variant in variants(scene):
                for thing in named_by(variant["requires"]):
                    self.assertIn(thing, things, scene_id)

    def test_every_flag_that_is_set_is_read_by_something(self):
        """A flag nothing reads is either dead code or a feature left half-built."""
        read = flags_read_in_code()
        for scene_id, choice in every_choice():
            for key in ("requires", "unless"):
                read.update(named_by(choice.get(key)))
        for scene in pq.SCENES.values():
            for variant in variants(scene):
                read.update(named_by(variant["requires"]))
        set_somewhere = set()
        for scene_id, scene in pq.SCENES.items():
            if "flag" in scene:
                set_somewhere.add(scene["flag"])
        for scene_id, choice in every_choice():
            if "flag" in choice:
                set_somewhere.add(choice["flag"])
        self.assertEqual(
            set_somewhere - read,
            set(),
            "flags set and never read",
        )

    def test_every_ending_scene_ends_and_every_other_one_does_not(self):
        for scene_id, scene in pq.SCENES.items():
            if scene.get("ending"):
                self.assertNotIn("choices", scene, scene_id)
            else:
                self.assertTrue(
                    scene.get("choices") or scene.get("choices_from"), scene_id
                )

    def test_every_ending_record_exists(self):
        for scene_id, scene in pq.SCENES.items():
            if "record" in scene:
                self.assertTrue(
                    callable(getattr(records, scene["record"], None)), scene_id
                )

    def test_every_ending_hands_over_the_stations_own_paperwork(self):
        """The last thing in a run is a document, not a sentence about one.

        All three are the manifest from BAY 1 one shift later, so the chapter
        ends with the player holding the object they found under a schedule in
        an optional room, with their own number in it.
        """
        for scene_id, scene in pq.SCENES.items():
            if scene.get("ending"):
                self.assertIn("record", scene, scene_id)

    def test_every_scene_is_reachable_from_the_start(self):
        seen, queue = {pq.START}, [pq.START]
        while queue:
            scene = pq.SCENES[queue.pop()]
            for choice in scene.get("choices", []):
                targets = list((choice.get("routes") or {}).values())
                if "goto" in choice:
                    targets.append(choice["goto"])
                for target in targets:
                    if target not in seen:
                        seen.add(target)
                        queue.append(target)
        # The handover ending is the one scene nothing routes to on purpose:
        # the clock routes to it, from anywhere, in `play()`.
        seen.add("ending_filed")
        self.assertEqual(set(pq.SCENES) - seen, set(), "scenes nothing routes to")

    def test_the_narrator_is_only_offered_scenes_nothing_points_back_at(self):
        """The design's test for a narrated scene, as a test.

        A scene may be rewritten by the model only if nothing printed later
        refers to anything in it. The harness also forbids the model a
        three-digit number, which includes `016` — so a scene where 016 has to
        be named is a scene the narrator cannot write.
        """
        for scene_id, scene in pq.SCENES.items():
            if not scene.get("narrate"):
                continue
            prose = " ".join(scene["text"])
            self.assertIsNone(
                harness.NUMBERS.search(prose),
                f"{scene_id} is offered to the narrator but its own prose "
                f"contains a number the harness would reject",
            )


class TheLettersHaveNoHoles(unittest.TestCase):
    """A menu is A, B, C, with nothing missing.

    Letters used to belong to a choice's place in the scene's whole list, so a
    hidden choice took its letter away and left a gap. The reason was good for
    as long as it was true: the letter was printed on a receipt the player
    kept, and a letter that slid up would leave them holding two receipts for
    one room disagreeing about what `[A]` meant.

    The receipts stopped carrying letters on 2026-12-02 — the screen had
    always had the live menu, which is the one that is always right — and that
    took the reason with it, leaving seventeen menus with holes in them,
    nearly one per room, and four lines on the welcome card explaining a quirk
    that need not exist. Letters are handed to what is showing now, in order.

    What follows is that a letter depends on what the player is holding: the
    red light's terminal is `E` on a first visit and `D` on a second, once the
    departure slip is off the machine. That is fine, and only because the one
    place a letter is written is the panel.
    """

    def test_every_menu_runs_from_the_front_of_the_alphabet(self):
        everything = sorted(settable())
        for scene_id, scene in pq.SCENES.items():
            if not has_a_menu(scene):
                continue
            for held in ([], everything, everything[:3], everything[3:]):
                letters = [
                    choice["letter"]
                    for choice in pq.available_choices(scene, a_player(*held))
                ]
                self.assertEqual(
                    letters,
                    list(screen.LETTERS[: len(letters)]),
                    f"{scene_id}: a hole in the menu",
                )

    def test_no_scene_offers_two_of_the_same_letter(self):
        everything = sorted(settable())
        for scene_id, scene in pq.SCENES.items():
            if not has_a_menu(scene):
                continue
            for held in ([], everything):
                letters = [
                    c["letter"] for c in pq.available_choices(scene, a_player(*held))
                ]
                self.assertEqual(
                    len(letters), len(set(letters)), f"{scene_id} {held and 'full'}"
                )

    def test_no_scene_has_more_choices_than_there_are_letters(self):
        for scene_id, scene in pq.SCENES.items():
            self.assertLessEqual(
                len(scene.get("choices", [])), len(screen.LETTERS), scene_id
            )

    def test_an_empty_answer_is_not_a_choice(self):
        """Enter at a menu must not select the first option.

        `letters` used to be a string, and `'' in 'ABC'` is True while
        `'ABC'.index('')` is 0, so a stray Enter silently did whatever [A] was.
        """
        for scene_id, scene in pq.SCENES.items():
            if not scene.get("choices"):
                continue
            letters = [c["letter"] for c in pq.available_choices(scene, a_player())]
            self.assertNotIn("", letters, scene_id)
            self.assertIsInstance(letters, list, scene_id)


class TheReprintDesk(unittest.TestCase):
    """The one menu in the game the chapter does not write.

    It is built out of whatever the player is holding, so it is the only place
    where the number of choices is not known in advance — and the only place
    where running out of letters is possible.
    """

    def test_it_can_always_be_left_whatever_the_player_is_holding(self):
        for how_many in range(len(pq.PAPERS) + 1):
            player = a_player(*list(pq.PAPERS)[:how_many])
            choices = pq.available_choices(pq.SCENES["reprint_01"], player)
            self.assertTrue(
                any("goto" in choice for choice in choices),
                f"no way out holding {how_many} pieces of paper",
            )
            self.assertEqual(choices[-1]["label"], "NOTHING", how_many)

    def test_it_is_not_itself_behind_a_condition(self):
        """The thing that stops a lost page ending a run may not be missable."""
        reprint = next(
            choice
            for _, choice in every_choice()
            if choice.get("goto") == "reprint_01"
        )
        self.assertNotIn("requires", reprint)

    def test_there_are_more_letters_than_the_longest_possible_menu(self):
        self.assertGreater(len(screen.LETTERS), len(pq.PAPERS))

    def test_one_alphabet_everywhere(self):
        """Defined in `screen.py`, which is the only place a letter is
        written, and read from there by the thing it is typed on."""
        self.assertEqual(screen.LETTERS, hardware.Keyboard.LETTERS)
        self.assertFalse(hasattr(receipts, "LETTERS"), "the paper has no menu")


class ItemNumbers(unittest.TestCase):
    def test_one_object_always_prints_as_the_same_number(self):
        early = a_player("glass_key")
        late = a_player("note_016", "glass_key", "gate_slip")
        self.assertEqual(
            pq.paper("glass_key", early), pq.paper("glass_key", late)
        )

    def test_a_copy_of_the_key_costs_what_a_copy_costs_anywhere_else(self):
        copy = next(
            choice
            for _, choice in every_choice()
            if choice["label"].startswith("TAKE ANOTHER COPY")
        )
        self.assertEqual(copy.get("reprint"), "glass_key")
        self.assertIn("1 COIN", copy["label"])


class NothingActOneNeedsIsBehindAOneWayDoor(unittest.TestCase):
    """016's note is the only writing by a person in the chapter.

    It is under the cup in `shelter_01` and nowhere else, it is what gives
    act one a goal -- *meet me at the red light* -- and `SEARCH THE SHELTER`
    used to be a one-way door away from it: the bench room offered the key, a
    copy of the key, and the way out. A player who looked under the bench
    first played the whole chapter without it, and the screen's goal line
    fell back to `FIND 016`, which is a sentence about a stranger.

    The rule is about the room and not the sheet, because the sheet is not
    the only thing that could end up behind that door.
    """

    def reachable_from(self, start):
        """Every scene a player starting here can get to, ignoring conditions.

        Conditions can only make this smaller, and a way back that exists for
        nobody is not a way back, so the loose version is the strict test.
        """
        seen, edge = set(), [start]
        while edge:
            scene_id = edge.pop()
            if scene_id in seen:
                continue
            seen.add(scene_id)
            for choice in pq.SCENES[scene_id].get("choices", []):
                if choice.get("goto"):
                    edge.append(choice["goto"])
        return seen

    def test_the_note_is_taken_in_exactly_one_room(self):
        rooms = [
            scene_id
            for scene_id, choice in every_choice()
            if choice.get("take") == "note_016"
        ]
        self.assertEqual(rooms, ["shelter_01"])

    def test_every_room_in_the_shelter_can_get_back_to_the_cup(self):
        shelter = [
            scene_id
            for scene_id, scene in pq.SCENES.items()
            if scene["place"] == "shelter"
        ]
        self.assertIn("shelter_02", shelter, "the bench room is in the shelter")
        for scene_id in shelter:
            self.assertIn(
                "shelter_01",
                self.reachable_from(scene_id),
                f"{scene_id} cannot get back to the note",
            )


class TheReprintDeskPromisesWhatItHas(unittest.TestCase):
    """It said it would print *anything the station has already given you*.

    What it prints is `PAPERS`, which is the station's twelve sheets. The
    story receipt for each room is not one of them and cannot be reprinted,
    and a player who threw one away walked to this desk on the strength of
    that sentence and found it was not there.
    """

    def test_a_room_is_not_a_sheet_the_desk_can_print(self):
        for scene_id in pq.SCENES:
            self.assertNotIn(scene_id, pq.PAPERS, scene_id)

    def test_it_does_not_promise_everything(self):
        said = " ".join(pq.SCENES["reprint_01"]["text"])
        self.assertNotIn("ANYTHING", said.upper())
        self.assertIn("FILED", said.upper())


class TheTwoScreensAreInterchangeable(unittest.TestCase):
    """The game is written against one screen and runs on two.

    `screen.Terminal` is what the tests and the laptop use and `web.Browser`
    is what the showcase uses, and nothing in the suite plays through the
    second one -- so a keyword added to one and not the other is invisible
    until a person is standing at the printer. That happened the same day
    this was written: `over=True` went onto the terminal's `show` and the
    browser's would have raised `TypeError` at the end of every run.
    """

    SPOKEN = (
        "show", "titled", "said", "printing", "working", "choose", "ask",
        "close",
    )

    def test_both_take_the_same_calls(self):
        import inspect
        import web

        for name in self.SPOKEN:
            terminal = inspect.signature(getattr(screen.Terminal, name))
            browser = inspect.signature(getattr(web.Browser, name))
            self.assertEqual(
                list(terminal.parameters), list(browser.parameters), name
            )
            for parameter, other in zip(
                terminal.parameters.values(), browser.parameters.values()
            ):
                self.assertEqual(parameter.default, other.default, f"{name}.{parameter.name}")

    def test_the_game_asks_for_nothing_else(self):
        """Every method the game calls on a screen, against the two that have
        to answer. A new one has to be added to both, and this is what says
        so before a showcase does."""
        import web

        asked = set()
        source = open(
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "pocketquest.py")
        ).read()
        for name in re.findall(r"ui\.([a-z_]+)\(", source):
            asked.add(name)
        for name in sorted(asked):
            self.assertTrue(hasattr(screen.Terminal, name), f"Terminal.{name}")
            self.assertTrue(hasattr(web.Browser, name), f"Browser.{name}")


class TheGameHasAFrontDoor(unittest.TestCase):
    """The title screen, which is the first thing anybody at the stand sees.

    Without it the page between two players sat on the last traveller's map
    with the last traveller's receipt beside it, and nothing on it said the
    thing was waiting to be started. It is also the only place a language can
    be picked: once the welcome card is out, paper has been spent.
    """

    def setUp(self):
        was = language.chosen
        self.addCleanup(language.choose, was)

    def opening(self, *picks):
        """Drive the title screen. Returns the blocks it drew."""
        drawn, answers = [], list(picks)

        class Fake:
            def titled(self, lines):
                drawn.append(list(lines))

            def choose(self, labels, letters=None):
                drawn.append(list(labels))
                return answers.pop(0)

        pq.opening(Fake())
        self.assertEqual(answers, [], "the title screen asked fewer times")
        return drawn

    def test_it_offers_every_language_there_is_in_order(self):
        """So a third language is a row in `language.NAMES`, not an edit here."""
        drawn = self.opening(0, 0)
        self.assertEqual(
            drawn[1], [language.NAMES[code] for code in language.LANGUAGES]
        )

    def test_the_language_is_picked_before_anything_is_said_in_one(self):
        self.opening(1, 0)
        self.assertEqual(language.chosen, "zh")
        language.choose("en")
        self.opening(0, 0)
        self.assertEqual(language.chosen, "en")

    def test_the_second_frame_is_in_the_language_just_picked(self):
        chinese = " ".join(line for line in self.opening(1, 0)[2])
        self.assertIn("故事从打印机里出来。", chinese)
        language.choose("en")
        english = " ".join(line for line in self.opening(0, 0)[2])
        self.assertIn("THE STORY COMES OUT OF THE", english)

    def test_a_chinese_player_is_told_the_paper_is_still_english(self):
        """Told here, not found out at the printer."""
        note = language.SAYS["paper is english for now"]["zh"]
        self.assertIn(note, self.opening(1, 0)[2])
        language.choose("en")
        english = self.opening(0, 0)[2]
        self.assertNotIn(note, english)
        self.assertTrue(
            english[-1].strip(),
            "an English run gets no blank line where the note would have been",
        )

    def test_nothing_is_printed_before_the_language_is_picked(self):
        """Paper is the one thing in this game that cannot be taken back."""
        log = []

        class Stop(Exception):
            pass

        class FakePrinter:
            is_paper = True

            def paper_out(self):
                return False

            def print_lines(self, lines, code=None):
                log.append("printed")
                return 0

        class FakeTerminal:  # no address, so `play` prints no card of its own
            def titled(self, lines):
                log.append("titled")

            def printing(self, label, seconds):
                pass

            def choose(self, labels, letters=None, say=None):
                log.append("chose")
                if log.count("chose") <= 2:
                    return 0
                raise Stop

        was = pq.hardware.get_hardware, pq.get_screen
        try:
            pq.hardware.get_hardware = lambda: (FakePrinter(), None)
            pq.get_screen = lambda keys, clear: FakeTerminal()
            with self.assertRaises(Stop):
                pq.play()
        finally:
            pq.hardware.get_hardware, pq.get_screen = was

        self.assertEqual(
            log[:4], ["titled", "chose", "titled", "chose"],
            "the title screen is not the first thing that happens",
        )
        self.assertEqual(log[4], "printed", "the welcome card comes next")

    def test_the_title_block_fits_the_panel(self):
        """Centred by column count, so a Chinese line is not pushed off the
        right edge by being counted as half as wide as it prints."""
        for code in language.LANGUAGES:
            language.choose(code)
            for block in self.opening(language.LANGUAGES.index(code), 0):
                for line in screen.title(block, clear=False)[1:]:
                    self.assertLessEqual(
                        receipts.columns(line), screen.WIDTH, (code, line)
                    )

    def test_the_page_is_handed_sentences_and_not_a_picture(self):
        """The terminal centres; the stylesheet centres. Neither does it twice."""
        import web

        page = web.Browser.__new__(web.Browser)
        page._lock = threading.Lock()
        page._state = {"stamp": 0}
        page.titled(["THE LOST SIGNAL"])
        self.assertEqual(page._state["titled"], ["THE LOST SIGNAL"])
        self.assertEqual(
            page._state["words"]["pocketQuest"], language.say("pocket quest"),
            "the words travel with it, or the title is drawn in English",
        )

    def test_the_panel_replaces_the_title_the_moment_there_is_a_room(self):
        import web

        page = web.Browser.__new__(web.Browser)
        page._lock = threading.Lock()
        page._state = {"stamp": 0}
        page.titled(["THE LOST SIGNAL"])
        page.show(a_player(), pq.PLACES, "shelter")
        self.assertEqual(page._state["titled"], [])


class EveryLineTheGameSpeaksHasBothLanguages(unittest.TestCase):
    """The furniture is in `language.py`; the chapter is not, yet.

    The plumbing is the short half and the translation is the long one, and
    this is what makes the long half data entry: a key with one language is a
    panel that falls back to English mid-sentence.
    """

    # The one line that is Chinese only, and deliberately: it tells a Chinese
    # player that the paper is still English, which an English player does not
    # need to be told.
    CHINESE_ONLY = {"paper is english for now"}

    def test_every_key_has_every_language(self):
        for key, said in language.SAYS.items():
            self.assertEqual(set(said), set(language.LANGUAGES), key)

    def test_nothing_is_blank_except_the_line_about_the_paper(self):
        for key, said in language.SAYS.items():
            for code, words in said.items():
                if key in self.CHINESE_ONLY and code == "en":
                    self.assertEqual(words, "", key)
                    continue
                self.assertTrue(words, f"{key} is blank in {code}")

    def test_the_same_fields_are_filled_in_in_both(self):
        """`{name}` in one language and `{player}` in the other is a crash in
        whichever one nobody ran."""
        for key, said in language.SAYS.items():
            fields = {
                code: set(re.findall(r"\{(\w+)\}", str(words)))
                for code, words in said.items()
                if words
            }
            self.assertEqual(len(set(map(frozenset, fields.values()))), 1, key)

    def test_choosing_a_language_changes_the_panel(self):
        was = language.chosen
        try:
            player = a_player()
            player.seen = {"desk"}
            language.choose("en")
            english = "\n".join(screen.frame(player, pq.PLACES, "desk", clear=False))
            language.choose("zh")
            chinese = "\n".join(screen.frame(player, pq.PLACES, "desk", clear=False))
            self.assertIn("YOU ARE IN", english)
            self.assertNotIn("YOU ARE IN", chinese)
            self.assertIn(language.SAYS["you are in"]["zh"], chinese)
        finally:
            language.choose(was)

    def test_an_unknown_language_changes_nothing(self):
        was = language.chosen
        try:
            language.choose("en")
            self.assertEqual(language.choose("klingon"), "en")
        finally:
            language.choose(was)

    def test_chinese_does_not_push_the_panel_past_its_width(self):
        """The status line is right-aligned, so it is the one that `len` gets
        wrong: a Chinese character is two columns in every monospaced font
        this is read in."""
        was = language.chosen
        try:
            language.choose("zh")
            player = a_player()
            player.seen = {"desk"}
            for line in screen.status(player, pq.PLACES, "desk"):
                self.assertLessEqual(receipts.columns(line), screen.WIDTH, line)
        finally:
            language.choose(was)

    def test_the_page_is_handed_every_word_it_draws(self):
        for code in language.LANGUAGES:
            was = language.chosen
            try:
                language.choose(code)
                words = language.for_the_page()
            finally:
                language.choose(was)
            for field, said in words.items():
                self.assertTrue(said, f"{code}: {field} is blank")


class EveryRunIsItsOwnTraveller(unittest.TestCase):
    """`self.number = "017"` with a comment saying *placeholder*.

    The reason to finish it is the table rather than the code: with a queue
    at the printer everybody's souvenir said `PLAYER 017`, so no receipt was
    anybody's in particular and two people comparing their paper were
    comparing the same number.
    """

    def setUp(self):
        self.counter = tempfile.NamedTemporaryFile("w+", delete=False)
        self.counter.close()
        os.unlink(self.counter.name)  # start with no file at all
        self.was_file, self.was_pin = pq.NUMBERS_FILE, os.environ.pop(
            "POCKETQUEST_NUMBER", None
        )
        pq.NUMBERS_FILE = self.counter.name

    def tearDown(self):
        pq.NUMBERS_FILE = self.was_file
        if self.was_pin is not None:
            os.environ["POCKETQUEST_NUMBER"] = self.was_pin
        if os.path.exists(self.counter.name):
            os.unlink(self.counter.name)

    def test_the_first_traveller_of_all_is_017(self):
        """Which is the number the chapter was written against: 016 came in
        ahead of the player, so the player is the next one filed."""
        self.assertEqual(pq.next_number(), "017")

    def test_the_next_one_is_018(self):
        self.assertEqual(
            [pq.next_number() for _ in range(4)], ["017", "018", "019", "020"]
        )

    def test_it_is_three_digits_so_the_footer_does_not_move(self):
        with open(self.counter.name, "w") as counter:
            counter.write("41")
        number = pq.next_number()
        self.assertEqual(number, "042")
        player = a_player()
        player.number = number
        self.assertLessEqual(
            receipts.columns(receipts.signature(player)), receipts.WIDTH
        )

    def test_a_pin_wins_and_writes_nothing(self):
        """How the stand goes back to 017 for a photograph, and how this
        suite avoids depending on a counter in somebody's home directory."""
        os.environ["POCKETQUEST_NUMBER"] = "017"
        try:
            self.assertEqual(pq.next_number(), "017")
            self.assertEqual(pq.next_number(), "017")
            self.assertFalse(os.path.exists(self.counter.name))
        finally:
            del os.environ["POCKETQUEST_NUMBER"]

    def test_a_counter_it_cannot_read_is_not_a_reason_to_stop(self):
        """A visitor standing at the printer must not be shown a stack trace
        because a file in a home directory held the wrong thing."""
        with open(self.counter.name, "w") as counter:
            counter.write("not a number")
        self.assertEqual(pq.next_number(), "017")

    def test_a_counter_it_cannot_write_is_not_either(self):
        pq.NUMBERS_FILE = os.path.join(self.counter.name, "no", "such", "dir")
        self.assertEqual(pq.next_number(), "017")


class ThePaperCanHoldAChineseName(unittest.TestCase):
    """The printer has its own Chinese font ROM, measured 2026-12-05.

    Which makes the name field the first place Chinese lands on paper, and
    the footer of every receipt in the run the first place the counting has
    to be right: a Chinese character is 24 dots wide where an ASCII one is
    12, so it is two of the paper's 32 columns, and `len` says one.
    """

    NAMES = (
        "TESTER",
        "\u9ec4\u6b46\u7396",
        "\u9ec4\u6b46\u7396" * 10,
        "A VERY LONG SENTENCE TYPED INTO THE NAME FIELD",
        "RACHEL \u9ec4",
    )

    def test_a_wide_character_is_two_columns(self):
        self.assertEqual(receipts.columns("PLAYER 017"), 10)
        self.assertEqual(receipts.columns("\u9ec4\u6b46\u7396"), 6)
        self.assertEqual(receipts.columns(""), 0)

    def test_cutting_to_fit_counts_columns_and_keeps_characters_whole(self):
        for name in self.NAMES:
            cut = receipts.cut_to(name, receipts.NAME_WIDTH)
            self.assertLessEqual(receipts.columns(cut), receipts.NAME_WIDTH, name)
            self.assertTrue(name.startswith(cut), name)

    def test_no_name_can_push_the_footer_onto_a_second_line(self):
        """`name[:21]` was right for ASCII and wrong for anything wide, and
        the footer is on the bottom of every receipt in the run -- so a
        wrapped one is a rule and a signature in the wrong order, 24 times."""
        for name in self.NAMES:
            player = a_player()
            player.name = name
            self.assertLessEqual(
                receipts.columns(receipts.signature(player)),
                receipts.WIDTH,
                name,
            )


class ThePrinterHasTwoAlphabets(unittest.TestCase):
    """Chinese is not a codepage, so it does not go through the library.

    `text()` hands a string to `MagicEncode`, which looks for one of its 69
    single-byte codepages holding every character and has no Chinese one.
    The glyphs are behind `FS &` instead, in GBK, out of the printer's own
    ROM.
    """

    class Device:
        def __init__(self):
            self.written = []

        def hw(self, *a):
            pass

        def set(self, **kw):
            pass

        def text(self, t):
            self.written.append(("text", t))

        def _raw(self, b):
            self.written.append(("raw", b))

        def qr(self, *a, **kw):
            pass

    def printed(self, *lines):
        printer = hardware.ThermalPrinter.__new__(hardware.ThermalPrinter)
        printer._device = self.Device()
        printer.print_lines(list(lines))
        return printer._device.written

    def test_an_ascii_line_still_goes_through_the_library(self):
        written = self.printed("PLAYER 017 TESTER")
        self.assertIn(("text", "PLAYER 017 TESTER\n"), written)

    def test_a_chinese_line_goes_under_it_in_gbk(self):
        name = "\u9ec4\u6b46\u7396"
        raw = [b for kind, b in self.printed(f"PLAYER 017 {name}") if kind == "raw"]
        self.assertEqual(len(raw), 1)
        self.assertIn(name.encode("gbk"), raw[0])
        self.assertIn(b"PLAYER 017 ", raw[0], "a mixed line needs no splitting")

    def test_chinese_mode_is_turned_off_on_the_line_that_turned_it_on(self):
        """ESC/POS settings live in the printer and not in this process. One
        run that left double-width on wrapped every later receipt at 16
        characters; this is the same trap with the other alphabet."""
        for line in ("\u9ec4\u6b46\u7396", f"MIXED \u540d\u5b57"):
            raw = [b for kind, b in self.printed(line) if kind == "raw"][0]
            self.assertIn(hardware.CHINESE_ON, raw)
            self.assertTrue(
                raw.endswith(hardware.CHINESE_OFF + b"\n"),
                f"{line}: mode left on",
            )

    def test_a_character_gbk_does_not_have_becomes_a_question_mark(self):
        """Somebody pasting an emoji into the name field gets a receipt with
        a question mark on it, not no receipt."""
        raw = [b for kind, b in self.printed("NAME \U0001f600") if kind == "raw"][0]
        self.assertIn(b"?", raw)

    def test_the_feed_is_still_one_and_still_ascii(self):
        written = self.printed("\u9ec4\u6b46\u7396")
        self.assertEqual(written[-1], ("text", "\n" * hardware.TEAR_FEED))


class TheWitnessTerminal(unittest.TestCase):
    def menu(self, *held):
        return [
            choice["label"]
            for choice in pq.available_choices(pq.SCENES["desk_02"], a_player(*held))
        ]

    def test_a_cancelled_plan_cannot_be_cancelled_again(self):
        self.assertNotIn("DISPUTE IT", self.menu("lock_receipt", "released"))

    def test_there_is_nothing_left_to_sign_once_the_plan_is_gone(self):
        self.assertNotIn("SIGN IT: 016 HAS LEFT", self.menu("released"))

    def test_the_door_can_be_released_again_after_a_wasted_release(self):
        self.assertIn(
            "RELEASE THE SERVICE DOOR", self.menu("released", "found_016")
        )
        self.assertIn(
            "RELEASE THE SERVICE DOOR",
            self.menu("released", "found_016", "told_016"),
        )

    def test_the_terminal_does_not_release_a_door_for_somebody_who_has_never_been_below(self):
        """B3b, at the second of the two places it had to hold.

        `release_empty` goes on to `bay2_01`, so a release pressed by a player
        who has never been down is a lift from the terminal to 016's door, and
        the junction -- where the chapter is actually solved -- is walked past.
        One player did exactly that: signed, took it back, came back up here,
        and arrived at the door without ever having read a bay number.
        """
        stranger = self.menu("released")
        self.assertNotIn("RELEASE THE SERVICE DOOR", stranger)
        self.assertIn("GO DOWN AND FIND 016", stranger)
        self.assertEqual(
            [
                choice["goto"]
                for choice in pq.available_choices(
                    pq.SCENES["desk_02"], a_player("released")
                )
                if choice["label"] == "GO DOWN AND FIND 016"
            ],
            ["junction_01"],
            "and it goes where the bay numbers are",
        )

    def test_releasing_again_goes_to_whoever_is_or_is_not_waiting(self):
        for held, expected in (
            (("released", "found_016", "told_016"), "release_01"),
            (("released", "found_016"), "release_empty"),
        ):
            where = [
                choice["goto"]
                for choice in pq.available_choices(
                    pq.SCENES["desk_02"], a_player(*held)
                )
                if choice["label"] == "RELEASE THE SERVICE DOOR"
            ]
            self.assertEqual(where, [expected], held)

    def test_the_receipt_never_describes_a_button_that_is_not_on_the_menu(self):
        """The paper is the menu, so the two may not disagree.

        Each of the terminal's words for a thing it can do, against whether
        that thing is actually on offer to the player reading it.
        """
        buttons = {
            "CONFIRM 016 HAS LEFT": "SIGN IT: 016 HAS LEFT",
            "DISPUTE THE RECORD": "DISPUTE IT",
            "RELEASE THE SERVICE DOOR": "RELEASE THE SERVICE DOOR",
        }
        everything = sorted(settable())
        for held in ([], ["lock_receipt"], ["released"],
                     ["released", "found_016"],
                     ["released", "found_016", "told_016"],
                     everything):
            player = a_player(*held)
            printed = " ".join(
                pq.scene_text("desk_02", pq.SCENES["desk_02"], player)
            )
            offered = self.menu(*held)
            for described, label in buttons.items():
                if described in printed:
                    self.assertIn(described and label, offered, f"{held}: {label}")

    def test_the_cancelled_plan_carries_the_withdrawal_for_whoever_signed(self):
        plain = records.cancelled(a_player())
        after_signing = records.cancelled(a_player("signed"))
        self.assertNotIn("  WITNESS    WITHDRAWN", plain)
        self.assertIn("  DEPARTURE  CONFIRMED", after_signing)
        self.assertIn("  WITNESS    WITHDRAWN", after_signing)


class TypedAnswers(unittest.TestCase):
    def test_punctuation_and_case_are_forgiven(self):
        for typed in ("GK-194", "gk194", "gk-194", " GK 194 ", "Gk.194"):
            self.assertEqual(pq.as_printed(typed), pq.as_printed("GK-194"), typed)

    def test_a_time_is_the_same_time_without_its_leading_zero(self):
        """`02:09` is how the paper writes it and `2:09` is how a person says
        it. Both are the answer to the junction's one question, and only the
        first of them was, which charged a reader for reading."""
        for typed in ("02:09", "2:09", "0209", "209", " 2:09 "):
            self.assertEqual(pq.as_printed(typed), pq.as_printed("02:09"), typed)
        for typed in ("016", "16"):
            self.assertEqual(pq.as_printed(typed), pq.as_printed("016"), typed)
        # The word is not forgiven, only the zero. `ITEM 016` is the station's
        # phrase for a person and not the code it asked for.
        self.assertNotEqual(pq.as_printed("ITEM 016"), pq.as_printed("016"))

    def test_a_different_code_is_still_a_different_code(self):
        self.assertNotEqual(pq.as_printed("GK-195"), pq.as_printed("GK-194"))
        self.assertNotEqual(pq.as_printed("02:09"), pq.as_printed("02:08"))

    def test_nothing_typed_matches_nothing(self):
        self.assertEqual(pq.as_printed(""), "")
        self.assertEqual(pq.as_printed(None), "")
        self.assertNotEqual(pq.as_printed(""), pq.as_printed("02:08"))

    def test_every_answer_the_chapter_asks_for_is_printed_somewhere(self):
        for scene_id, choice in every_choice():
            answers = list((choice.get("routes") or {}))
            if choice.get("answer"):
                answers.append(choice["answer"])
            for question in choice.get("asks", []):
                # Through `wanted`, the same way the game reads it: one answer
                # in the chapter is the player's own number and is a template
                # now that every run has its own.
                answers.append(pq.wanted(question, a_player()))
            for answer in answers:
                self.assertIn(answer, PRINTED_ON, f"{scene_id}: {answer!r}")

    def test_the_only_answer_that_is_not_a_constant_is_the_players_own_number(self):
        """`02:08`, `H-27`, `GK-194` are numbers the station printed and are
        the same for everybody. The witness number is the player's, and was
        `017` written out -- which was the only number a player could be
        until runs started being numbered, and would have told the second
        visitor at a showcase that the station did not have their own."""
        templates = [
            (scene_id, question["answer"])
            for scene_id, choice in every_choice()
            for question in choice.get("asks", [])
            if "{" in question["answer"]
        ]
        self.assertEqual(templates, [("signed_01", "{number}")])
        for number in ("017", "018", "142"):
            player = a_player()
            player.number = number
            question = {"answer": "{number}"}
            self.assertEqual(pq.wanted(question, player), number)
        self.assertEqual(
            pq.wanted({"answer": "02:08"}, a_player()),
            "02:08",
            "an answer with no brace is handed back untouched",
        )


class ARunCanAlwaysStillBeFinished(unittest.TestCase):
    """The promise in the design: no piece of paper walked past may end a run.

    This walks every state the player can reach — where they are standing and
    what they are holding — and asks whether an ending they chose is still
    reachable from it. The handover is not counted: being filed is an ending,
    but it is the one the chapter hands out when the player has run out of
    time, not a way of finishing.
    """

    CHOSEN = {"ending_together", "ending_alone"}

    def moves(self, scene_id, held):
        """Everywhere this state can go, as (scene_id, held) pairs."""
        scene = pq.SCENES[scene_id]
        if not has_a_menu(scene):
            return []
        player = a_player(*held)
        out = []
        for choice in pq.available_choices(scene, player):
            # A question can only be answered by somebody who has seen the
            # paper the answer is printed on.
            needed = [
                PRINTED_ON[q["answer"]]
                for q in choice.get("asks", [])
                if PRINTED_ON.get(q["answer"])
            ]
            if choice.get("ask"):
                needed.append(choice["ask"])
            if any(paper not in held for paper in needed):
                continue
            if "take" in choice:
                out.append((scene_id, held | {choice["take"]}))
            if "flag" in choice and "goto" not in choice:
                out.append((scene_id, held | {choice["flag"]}))
            after = held | {choice["flag"]} if "flag" in choice else held
            targets = list((choice.get("routes") or {}).values())
            if "goto" in choice:
                targets.append(choice["goto"])
            for target in targets:
                entered = pq.SCENES[target]
                if "flag" in entered:
                    out.append((target, after | {entered["flag"]}))
                else:
                    out.append((target, after))
        return out

    def test_no_reachable_state_can_only_be_filed(self):
        start = (pq.START, frozenset())
        seen, queue, edges = {start}, [start], {}
        while queue:
            state = queue.pop()
            edges[state] = self.moves(*state)
            for nxt in edges[state]:
                nxt = (nxt[0], frozenset(nxt[1]))
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)

        # Work backwards from the endings the player chooses.
        good = {s for s in seen if s[0] in self.CHOSEN}
        changed = True
        while changed:
            changed = False
            for state, out in edges.items():
                if state in good:
                    continue
                if any((n[0], frozenset(n[1])) in good for n in out):
                    good.add(state)
                    changed = True
        stuck = sorted(
            (s[0], tuple(sorted(s[1]))) for s in seen if s not in good
        )
        self.assertEqual(stuck, [], f"{len(stuck)} states that can only be filed")


# ----------------------------------------------------------------------- paper


class EveryReceiptFitsThePaper(unittest.TestCase):
    def assertFits(self, lines, what):
        for line in lines:
            self.assertLessEqual(
                len(line), receipts.WIDTH, f"{what}: {len(line)} chars: {line!r}"
            )

    def test_the_welcome_card(self):
        for code in language.LANGUAGES:
            self.assertFits(
                receipts.card(
                    language.SAYS["pocket quest card"][code],
                    language.SAYS["what the card says"][code],
                ),
                f"the welcome card in {code}",
            )

    def test_every_piece_of_paper_the_player_can_hold(self):
        player = a_player(*pq.PAPERS)
        for paper_id in pq.PAPERS:
            self.assertFits(pq.paper(paper_id, player), paper_id)

    def test_every_record_the_station_prints_by_itself(self):
        player = a_player(*pq.PAPERS)
        for what, build in records.ALL:
            self.assertFits(build(player), what)

    def test_every_record_also_prints_on_its_own(self):
        """`python3 records.py` puts the station's paper on the printer.

        It is how the records were read on real paper before a line of the
        story existed, and it is still the quickest way to look at a sheet. It
        runs against a stand-in rather than a run, so a record that starts
        asking the player for something new breaks it — which it did, silently,
        until this test existed.
        """
        for what, build in records.ALL:
            self.assertFits(build(records.Nobody()), what)

    def test_every_scene_receipt(self):
        everything = sorted(settable())
        for scene_id, scene in pq.SCENES.items():
            for held in ([], everything):
                player = a_player(*held)
                text = pq.scene_text(scene_id, scene, player)
                if scene.get("ending"):
                    self.assertFits(
                        receipts.ending(dict(scene, text=text), player), scene_id
                    )
                    continue
                choices = pq.available_choices(scene, player)
                lines = receipts.story(dict(scene, text=text), player)
                self.assertFits(lines, scene_id)

    def test_a_long_player_name_does_not_overflow_the_footer(self):
        player = a_player()
        player.name = "A" * 60
        lines = receipts.story(pq.SCENES[pq.START], player)
        self.assertFits(lines, "a very long name")

    def test_a_record_with_a_wide_row_is_cut_rather_than_wrapped(self):
        lines = receipts.record("X", [("A" * 20, "B" * 20, "C" * 20)])
        self.assertFits(lines, "a deliberately too-wide row")


class TheStationsNumbersAreNotInTheProse(unittest.TestCase):
    """The chapter's own rule: a number in prose is a number nobody can check.

    Times, codes, three-digit numbers and bay numbers are evidence, and
    evidence belongs on a record where it can be held up against another one.
    The narrator is held to this by `harness.py`; the author is held to it
    here.
    """

    def test_no_scene_states_one_of_the_stations_numbers(self):
        offences = []
        for scene_id, scene in pq.SCENES.items():
            texts = [scene["text"]] + [v["text"] for v in variants(scene)]
            for text in texts:
                for line in text:
                    found = PROSE_NUMBERS.search(line)
                    if found and (scene_id, line.strip()) not in PROSE_EXEMPT:
                        offences.append(f"{scene_id}: {line.strip()!r}")
        self.assertEqual(offences, [], "\n".join(offences))

    def test_no_choice_label_states_one_either(self):
        offences = []
        for scene_id, choice in every_choice():
            found = PROSE_NUMBERS.search(choice["label"])
            if found and not re.fullmatch(r"\D*BAY \d\D*", choice["label"]):
                offences.append(f"{scene_id}: {choice['label']!r}")
        self.assertEqual(offences, [], "\n".join(offences))


class TheGateSlipTimesOneCrossing(unittest.TestCase):
    """Act two turns on one minute appearing on two kinds of document.

    The junction sheet orders 016 into `BAY 2` at 02:09 and the lens records
    something crossing at 02:09. That is corroboration — an order and an event
    agreeing — and it only works while 02:09 is a thing that happened once.

    The slip used to carry a second reading, the player's own crossing a minute
    after their stamp, and a pair of times reads as a rhythm. The reading was
    then available by elimination: `BAY 1` is ruled out, so take `BAY 2`
    because it is the line that survived, which is the habit act three needs
    the player not to have.
    """

    def test_the_lens_prints_one_time_and_it_is_016s(self):
        player = a_player()
        player.came_in = records.IN_016 + 3
        lines = records.gate_log(player)
        start = lines.index("TONIGHT.")
        after = [line.strip() for line in lines[start:] if ":" in line]
        self.assertEqual(after, [records.clock(records.CROSSED_016)])

    def test_the_players_own_crossing_is_not_on_it(self):
        player = a_player()
        player.came_in = records.IN_016 + 3
        printed = "\n".join(records.gate_log(player))
        self.assertIn(records.clock(player.came_in), printed, "their stamp is")
        self.assertNotIn(records.clock(player.came_in + 1), printed)

    def test_the_room_shows_the_split_before_the_paper_names_it(self):
        """`records.py`'s rule: a record may not name what the player has not
        seen. The slip says THE SPLIT BELOW, so the room the slip comes out of
        has to put a corridor splitting in front of them first, in prose."""
        said = " ".join(pq.SCENES["gate_02"]["text"]).lower()
        self.assertIn("splits", said)
        self.assertIn("SPLIT", "\n".join(records.gate_log(a_player())))

    def test_the_junction_says_it_is_the_split(self):
        """Act two's one piece of corroboration is 02:09 on two sheets: the
        lens saw something cross `THE SPLIT BELOW`, and the junction sheet
        sent 016 to BAY 2. Four names were in play for this one place — the
        junction, the split below, where the corridor splits, and three
        numbered doors — and nothing said any two of them were the same, so
        the two 02:09s did not connect for a first reader."""
        said = " ".join(pq.SCENES["junction_01"]["text"]).lower()
        self.assertIn("split", said)
        self.assertIn("SPLIT", "\n".join(records.gate_log(a_player())))

    def test_the_room_shows_the_lens_watching_and_not_only_blinking(self):
        """The slip calls the lens as a witness to a crossing. A blink says
        there is a machine in the wall; it does not say the machine is aimed
        at anything, and the reader was left to supply the one fact the slip
        then leans on."""
        said = " ".join(pq.SCENES["gate_02"]["text"]).lower()
        self.assertIn("lens", said)
        self.assertIn("watching", said)
        self.assertIn("LENS", "\n".join(records.gate_log(a_player())))


class OneDocumentCallsThemAPerson(unittest.TestCase):
    """`TRAVELER 016` once, `ITEM 016` everywhere else, on purpose.

    The only piece of paper in the station about somebody leaving is the only
    piece of paper in the station that calls them a person. Both halves are
    load-bearing: drift either way and the difference stops being readable.
    """

    def test_the_departure_desk_is_the_one_that_says_traveler(self):
        player = a_player(*pq.PAPERS)
        saying = {
            what: "\n".join(build(player))
            for what, build in records.ALL
            if "016" in "\n".join(build(player))
        }
        traveler = sorted(w for w, text in saying.items() if "TRAVELER 016" in text)
        self.assertEqual(traveler, ["the departure desk"])

    def test_every_other_record_files_them_like_a_till_roll(self):
        player = a_player(*pq.PAPERS)
        for what, build in records.ALL:
            if what == "the departure desk":
                continue
            text = "\n".join(build(player))
            if "016" in text:
                self.assertNotIn("TRAVELER", text, what)


class TheHarnessHoldsTheNarratorToIt(unittest.TestCase):
    def reply(self, *lines):
        return harness.check(
            {"SCENE": list(lines)}, {}, ["desk_01"], list(pq.PAPERS)
        )

    def test_a_good_reply_passes(self):
        self.assertEqual(self.reply("The lights come on a section at a time."), [])

    def test_an_empty_reply_fails(self):
        self.assertIn("the scene is empty", self.reply())

    def test_a_time_fails(self):
        self.assertTrue(any("02:11" in p for p in self.reply("It is 02:11.")))

    def test_a_code_fails(self):
        self.assertTrue(any("H-27" in p for p in self.reply("The lock is H-27.")))

    def test_a_bay_number_fails(self):
        self.assertTrue(any("BAY 2" in p for p in self.reply("Go to BAY 2.")))

    def test_too_much_prose_fails(self):
        problems = self.reply("word " * 200)
        self.assertTrue(any("characters" in p for p in problems))

    def test_naming_a_scene_id_fails(self):
        self.assertTrue(any("desk_01" in p for p in self.reply("You are in desk_01.")))

    def test_the_rule_against_three_digit_numbers_also_forbids_naming_016(self):
        """Known and deliberate: the narrator may not name a person.

        People in this chapter are three-digit numbers, so the rule that keeps
        the model away from the evidence also keeps it away from 016. Any scene
        where somebody has to be named is therefore a scene the author writes.
        """
        self.assertTrue(self.reply("016 is behind the grille."))


class TheModelIsNotToldWhatThePlayerHolds(unittest.TestCase):
    """The prompt carries the room, and not the pockets.

    The inventory was in there for a reason that has since gone: the model used
    to write the choices too, and offered to take a key the player already had.
    One field later, that is impossible — and the fact, left with no job, got
    used anyway. `BAY 3` came back saying *You hold the glass key, gate slip,
    and departure slip*, which is the program's state read back to the player,
    on paper that is wrong the moment they pick anything else up.
    """

    def test_the_prompt_is_the_room(self):
        import narrator

        prompt = narrator.build_prompt({"here": "A grille across the corridor."})
        self.assertIn("A grille across the corridor.", prompt)

    def test_the_prompt_names_nothing_the_player_is_carrying(self):
        import narrator

        prompt = narrator.build_prompt({"here": "A gear turns."}).lower()
        for paper in pq.PAPERS.values():
            self.assertNotIn(paper["name"].lower(), prompt, paper["name"])

    def test_a_scene_is_offered_without_one(self):
        """`tell` must not be sending a key the prompt no longer formats."""
        import narrator

        sent = {}

        def catch(state, problems=()):
            sent.update(state)
            raise narrator.NarratorError("not asking a model in a test")

        was_on, was_narrate = pq.NARRATOR_ON, narrator.narrate
        pq.NARRATOR_ON, narrator.narrate = True, catch
        try:
            text = pq.tell(
                pq.SCENES["bay3_01"], a_player(), lambda m: None, Waiting()
            )
        finally:
            pq.NARRATOR_ON, narrator.narrate = was_on, was_narrate

        self.assertEqual(text, pq.SCENES["bay3_01"]["text"], "it has to fall back")
        self.assertEqual(set(sent), {"here"}, f"sent more than the room: {set(sent)}")


class Waiting:
    """A screen that remembers only what it was told to wait for.

    `tell` is the one place in the game that asks a screen to wait for
    something with no length to it, and `working` is all of a screen it
    touches.
    """

    def __init__(self):
        self.told = []

    def working(self, message):
        self.told.append(message)


class TheNarratorCannotStopARun(unittest.TestCase):
    """The README's claim, as a test.

    The model writes the prose of one scene. Everything about that scene has
    to survive the model being wrong, slow, or not there at all. Since
    milestone 8 the model is on the Pi, so "not there" is no longer somebody
    else's wifi -- it is the model service stopped, or the device out of
    memory, and it costs seconds rather than a run.
    """

    def setUp(self):
        import narrator

        self.narrator = narrator
        self.screen = Waiting()
        self.scene = dict(pq.SCENES["bay3_01"])
        self.assertTrue(self.scene.get("narrate"), "bay3_01 should be narrated")
        self.was_on, pq.NARRATOR_ON = pq.NARRATOR_ON, True
        self.was_asking = narrator.narrate

    def tearDown(self):
        pq.NARRATOR_ON = self.was_on
        self.narrator.narrate = self.was_asking

    def tell(self):
        said = []
        text = pq.tell(self.scene, a_player(), said.append, self.screen)
        return text, said

    def test_an_unreachable_model_prints_the_author_s_scene(self):
        def nothing_there(state, problems=()):
            raise self.narrator.NarratorError("nothing listening")

        self.narrator.narrate = nothing_there
        text, said = self.tell()
        self.assertEqual(text, pq.SCENES["bay3_01"]["text"])
        self.assertTrue(any("falling back" in line for line in said))

    def test_a_model_that_keeps_writing_numbers_prints_the_author_s_scene(self):
        self.narrator.narrate = (
            lambda state, problems=(): {"SCENE": ["It is 02:11 here."]}
        )
        text, said = self.tell()
        self.assertEqual(text, pq.SCENES["bay3_01"]["text"])
        self.assertEqual(
            len([l for l in said if "rejected" in l]), pq.NARRATOR_ATTEMPTS
        )

    def test_a_reply_that_passes_is_used(self):
        self.narrator.narrate = (
            lambda state, problems=(): {"SCENE": ["Dust, and nothing in it."]}
        )
        text, said = self.tell()
        self.assertEqual(text, ["Dust, and nothing in it."])
        self.assertTrue(any("accepted" in line for line in said))

    def test_the_screen_is_told_to_wait_before_the_model_is_asked(self):
        """Before, not after. The line exists to cover the wait, and a line
        put up once the answer is in covers nothing."""
        def answer(state, problems=()):
            self.assertEqual(
                self.screen.told, [language.say("the station is writing")],
                "the model was asked before anything said so",
            )
            return {"SCENE": ["Dust, and nothing in it."]}

        self.narrator.narrate = answer
        self.tell()

    def test_the_wait_is_taken_down_when_the_model_answers(self):
        self.narrator.narrate = (
            lambda state, problems=(): {"SCENE": ["Dust, and nothing in it."]}
        )
        self.tell()
        self.assertFalse(self.screen.told[-1], "the line was left up")

    def test_the_wait_is_taken_down_when_the_model_does_not(self):
        """The fallback path, which is the one a showcase is likely to take."""
        def nothing_there(state, problems=()):
            raise self.narrator.NarratorError("nothing listening")

        self.narrator.narrate = nothing_there
        self.tell()
        self.assertFalse(self.screen.told[-1], "the line was left up")

    def test_a_chinese_player_is_told_to_wait_in_chinese(self):
        was = language.chosen
        self.addCleanup(language.choose, was)
        language.choose("zh")
        self.narrator.narrate = (
            lambda state, problems=(): {"SCENE": ["Dust, and nothing in it."]}
        )
        self.tell()
        self.assertEqual(
            self.screen.told[0],
            language.SAYS["the station is writing"]["zh"],
        )

    def test_a_scene_nobody_narrates_never_mentions_a_wait(self):
        """Twenty of the twenty-one scenes answer instantly, and a line about
        the station writing would be a lie on every one of them."""
        self.narrator.narrate = (
            lambda state, problems=(): {"SCENE": ["x"]}
        )
        pq.tell(
            dict(pq.SCENES["shelter_01"]), a_player(), lambda m: None,
            self.screen,
        )
        self.assertEqual(self.screen.told, [])

    def test_a_scene_nobody_narrates_never_asks(self):
        asked = []
        self.narrator.narrate = (
            lambda state, problems=(): asked.append(state) or {"SCENE": ["x"]}
        )
        pq.tell(
            dict(pq.SCENES["shelter_01"]), a_player(), lambda m: None,
            self.screen,
        )
        self.assertEqual(asked, [])

    def test_a_dead_host_is_given_up_on_in_seconds_not_minutes(self):
        """Port 1 on this machine: refused at once, and no network touched."""
        import time

        was, self.narrator.ENDPOINT = self.narrator.ENDPOINT, "http://127.0.0.1:1"
        try:
            started = time.time()
            with self.assertRaises(self.narrator.NarratorError):
                self.narrator.ask_model("anything")
            self.assertLess(time.time() - started, self.narrator.CONNECT_TIMEOUT + 1)
        finally:
            self.narrator.ENDPOINT = was

    def test_the_reply_is_read_loosely_and_checked_strictly(self):
        self.assertEqual(
            self.narrator.parse("SCENE:\nOne.\nTwo.")["SCENE"], ["One.", "Two."]
        )
        self.assertEqual(self.narrator.parse("One.\nTwo.")["SCENE"], ["One.", "Two."])
        with self.assertRaises(self.narrator.NarratorError):
            self.narrator.parse("   ")


class TheWayOutIsShutUntilItIsSigned(unittest.TestCase):
    """The main exit is the door act three is a bargain about.

    `desk_02` offers to open it, `signed_01` announces it open, `disputed_01`
    rolls it shut again, and the night's schedule has it opening at 02:14 —
    which is the minute the departure desk prints NO DOOR HAS MOVED. `exit_01`
    described it standing open, two moves into act two, against all four. That
    made the signature open a door that was already open, and it left a player
    at a wide open door with no reason they could not walk through it.
    """

    def test_the_room_does_not_say_the_main_exit_is_open(self):
        said = " ".join(pq.SCENES["exit_01"]["text"]).lower()
        self.assertIn("shut", said)
        self.assertNotIn("open", said)

    def test_the_terminal_is_the_thing_that_opens_it(self):
        self.assertIn("way out opens", " ".join(pq.SCENES["desk_02"]["text"]))

    def test_the_main_exit_is_a_room_to_read_and_not_a_way_out(self):
        for choice in pq.SCENES["exit_01"]["choices"]:
            self.assertNotIn(
                choice.get("goto"), ("ending_alone", "ending_together")
            )


class ThePlayerIsToldTheirOwnNumber(unittest.TestCase):
    """The chapter's one unargued deduction needs a word the player has met.

    They catch the junction sheet being wrong about `ITEM 017`, and nothing on
    the station's own paper says 017 is them: `receipts.record` has no footer,
    and it must not get one, because a `PLAYER 017` line on a station document
    would blur the difference between the station's file and the player's run.
    So the welcome card says it, being the only sheet in the game that talks to
    the player rather than to the file.
    """

    def test_the_sheet_that_files_them_says_the_number_is_theirs(self):
        """On the sheet, not on the card. It is the first station document
        with the player's number on it, so it is the first place the sentence
        is about something the reader is looking at."""
        said = " ".join(str(row) for row in records.junction_log(a_player()))
        self.assertIn("017", said)
        self.assertIn("YOU ARE", said)

    def test_no_station_record_signs_itself_with_the_player(self):
        player = a_player(*pq.PAPERS)
        for what, build in records.ALL:
            self.assertNotIn(
                receipts.signature(player), "\n".join(build(player)), what
            )


class TheDoorAndThePersonAreAskedSeparately(unittest.TestCase):
    """Two questions at the grille, answered by two different things.

    One prints the service door's own receipt and one is 016 talking, and the
    chapter is the difference between those. REVIEW-01 read the first label
    exactly as it was written: *I asked a person a question and the machine
    answered with a lock specification.* So the label that gets the machine
    says which machine, and the label 016 answers names nobody.
    """

    def test_the_question_that_prints_a_receipt_names_the_door(self):
        for choice in pq.SCENES["bay2_01"]["choices"]:
            if choice.get("take") == "lock_receipt":
                self.assertIn("DOOR", choice["label"])
                return
        self.fail("the lock receipt is not offered at the grille")

    def test_the_question_016_answers_does_not(self):
        for choice in pq.SCENES["bay2_01"]["choices"]:
            if choice.get("goto") == "bay2_02":
                self.assertNotIn("DOOR", choice["label"])
                return
        self.fail("016's own account is not offered at the grille")


class TheJunctionSheetIsReadWhereItCanBeChecked(unittest.TestCase):
    """The chapter's one unargued deduction, and the order it needs.

    `DESIGN-016.md`: *an action first, then the paper to check it against.*
    The player reaches the junction, the room says three doors and that they
    have not been through any of them, and **then** the sheet says the station
    sent them down `BAY 3` a minute before they came in. That order is the
    whole of it.

    The sheet was handed over at the red light, two rooms earlier, in exchange
    for the minute off the gate slip — so the first player to read it cold
    read the lie at a desk, with nothing in front of them to check it against,
    and never saw it. By the time they stood at the doors it was five pieces of
    paper down the pile. They finished the chapter not knowing what it was
    about. Moved 2026-12-02.
    """

    def test_the_junction_is_the_only_room_that_hands_it_over(self):
        for scene_id, scene in pq.SCENES.items():
            for choice in scene.get("choices", []):
                if choice.get("take") == "junction_sheet":
                    self.assertEqual(scene["place"], "junction", scene_id)

    def test_the_junction_does_hand_it_over(self):
        offered = [
            choice for choice in pq.SCENES["junction_01"]["choices"]
            if choice.get("take") == "junction_sheet"
        ]
        self.assertEqual(len(offered), 1)

    def test_the_room_says_what_the_sheet_is_about_to_deny(self):
        """The load-bearing line. The sheet claims a bay; this is the sentence
        that makes the claim checkable, and it is in the same words."""
        said = " ".join(pq.SCENES["junction_01"]["text"])
        self.assertIn("not been through any of them", said)
        self.assertIn("BAY 3", "\n".join(records.junction_log(a_player())))

    def test_the_desk_does_not_hand_it_over_any_more(self):
        """It did, in exchange for the minute off the gate slip, and that was
        the bug. The lookup itself went on 2026-12-02 too — see
        `TheRedLightIsARoomAndNotAForm`."""
        for choice in pq.SCENES["desk_01"]["choices"]:
            self.assertNotEqual(choice.get("take"), "junction_sheet")


class TheRedLightIsARoomAndNotAForm(unittest.TestCase):
    """The busiest menu in the chapter, and it was a list of seven.

    The first player to read the chapter cold got that far and said, of six or
    more options at once, that it plainly would not do. Two of the seven were
    `ASK THE DESK WHERE 016 WENT` and `STEP UP TO THE TERMINAL`, which are two
    doors to one machine: the room's own prose has a terminal in it and
    nothing else. The lookup had also stopped handing anything over when the
    junction took its sheet back, so what it gave for a correct answer was one
    line of text. It is gone. The lesson it taught — type what you read off a
    receipt — is taught better by the keypad at the junction, which wants a
    bay worked out from two sheets held side by side.

    `BACK UP TO THE GLASS GATE` is now only shown to a player who has not got
    the gate slip, which is the only player it was ever for: there is nothing
    else up there. The trade is that somebody holding the slip has no way back
    to a room the map still draws.
    """

    def test_the_terminal_has_one_door(self):
        going = [
            choice["label"] for choice in pq.SCENES["desk_01"]["choices"]
            if choice.get("goto") == "desk_02"
        ]
        self.assertEqual(len(going), 1)
        asking = [
            choice for choice in pq.SCENES["desk_01"]["choices"]
            if "prompt" in choice or "answer" in choice
        ]
        self.assertEqual(asking, [])

    def test_a_player_who_took_the_slips_is_offered_at_most_four_things(self):
        held = ["gate_slip", "desk_slip"]
        offered = pq.available_choices(pq.SCENES["desk_01"], a_player(*held))
        self.assertLessEqual(len(offered), 4, [c["label"] for c in offered])

    def test_no_room_in_the_chapter_offers_more_than_six(self):
        """Six happens in one place and for one player: the red light, before
        either slip has been torn off, by somebody who walked past the gate's.
        They are offered the departure slip, three ways to walk, the reprint
        desk, and the walk back for the slip they skipped — and the first
        thing any of them does is tear the slip, which makes it five.

        The reprint desk is excluded on purpose: its menu is the player's own
        inventory, one line per piece of paper, which is a list to pick from
        rather than a room to read.
        """
        for scene_id, scene in pq.SCENES.items():
            if not has_a_menu(scene) or scene.get("choices_from") == "inventory":
                continue
            for held in ([], ["glass_key"], sorted(settable())):
                offered = pq.available_choices(scene, a_player(*held))
                self.assertLessEqual(
                    len(offered), 6,
                    f"{scene_id}: {[c['label'] for c in offered]}",
                )

    def test_every_menu_line_fits_the_panel(self):
        """`[D] TELL THE JUNCTION WHICH ORDER HAPPENED` is 42 characters in a
        44-character panel, which is the longest label in the chapter by a
        dozen characters and the reason this test exists. Nothing checked it
        before, so the next long label would have wrapped in front of an
        audience rather than failed here.
        """
        for scene_id, scene in pq.SCENES.items():
            if not has_a_menu(scene):
                continue
            for held in ([], ["glass_key"], sorted(settable())):
                for choice in pq.available_choices(scene, a_player(*held)):
                    line = f"[{choice['letter']}] {choice['label']}"
                    self.assertLessEqual(
                        len(line), screen.WIDTH, f"{scene_id}: {line!r}"
                    )

    def test_the_walk_back_is_there_for_whoever_skipped_the_slip(self):
        without = [
            choice["label"]
            for choice in pq.available_choices(pq.SCENES["desk_01"], a_player())
        ]
        self.assertIn("BACK UP TO THE GLASS GATE", without)
        with_it = [
            choice["label"] for choice in pq.available_choices(
                pq.SCENES["desk_01"], a_player("gate_slip")
            )
        ]
        self.assertNotIn("BACK UP TO THE GLASS GATE", with_it)


class EachSheetSaysWhichKindOfPaperItIs(unittest.TestCase):
    """The premise, in plain words, on the paper it is about.

    It used to live entirely in the difference between two sentences five
    receipts apart — `THIS DOOR PRINTS WHAT GOES THROUGH IT` against
    `WHERE THIS DOOR SENDS THINGS` — which is a difference of grammar. Of the
    words that would have said it outright, counted over everything a player
    can read, `arranged` appeared nought times, `actually` nought, `did not`
    nought, against `witness` twelve: the mechanism everywhere and the reason
    for it nowhere. The first player to read the chapter cold finished it not
    knowing what it was about. Said outright 2026-12-02.

    What is given away is the kind of document, which is vocabulary. Which
    line is false is still the player's, off their own line first and then the
    lens.
    """

    HAPPENED = "EVERY LINE ON THIS SHEET HAPPENED."
    ARRANGED = "THIS IS WHAT WAS ARRANGED."

    def said(self, build):
        return " ".join(line.strip() for line in build(a_player()) if line.strip())

    def test_the_doors_that_write_down_what_passed_say_so(self):
        for build in (records.gate_log, records.exit_log):
            self.assertIn(self.HAPPENED, self.said(build))

    def test_the_sheets_that_were_written_in_advance_say_so(self):
        for build in (records.junction_log, records.door_schedule):
            self.assertIn(self.ARRANGED, self.said(build))

    def blocks(self, build):
        """The sheet's paragraphs, the rules and blank lines taken out."""
        out, current = [], []
        for line in build(a_player()):
            if set(line.strip()) in ({"-"}, {"="}):
                continue
            if line.strip():
                current.append(line.strip())
            elif current:
                out.append(" ".join(current))
                current = []
        if current:
            out.append(" ".join(current))
        return out

    def test_the_mark_is_at_the_bottom_where_the_sheet_says_it_is(self):
        """The junction's sheet tells the reader where to look for this, so
        where it is has to be a rule and not a habit. `THE LAST LINE` was the
        first wording and it was false of the night schedule, whose mark is
        followed by a sentence of its own — which is the kind of thing a
        player checks once, finds wrong, and stops trusting."""
        for build in (records.gate_log, records.exit_log,
                      records.junction_log, records.door_schedule,
                      records.junction_reconciled):
            blocks = self.blocks(build)
            self.assertTrue(blocks, build.__name__)
            last = blocks[-1]
            self.assertTrue(
                last.startswith(self.HAPPENED) or last.startswith(self.ARRANGED),
                f"{build.__name__}: the bottom of the sheet is {last!r}",
            )

    def test_the_pair_the_chapter_is_read_from_does_not_say_both(self):
        """One of each, and never both on **these two**: a sheet that claimed
        to be both kinds would be the one thing the station cannot print.

        It used to say no sheet may, full stop. That rule was changed on
        purpose on 2026-12-05, and `records.junction_reconciled` is the
        change: the sheet the station cannot print is exactly what the player
        gets for solving the chapter, and it only exists because a witness
        said so. The pair the chapter is *read* from is untouched, which is
        what this test is for -- if either of these two ever went soft, the
        reconciled sheet would stop being remarkable.
        """
        for build in (records.gate_log, records.junction_log):
            said = self.said(build)
            self.assertNotEqual(
                self.HAPPENED in said, self.ARRANGED in said, said
            )

    def test_the_card_says_why_there_are_two_kinds_before_either_is_seen(self):
        """Three things, in this order, and the third is the one that was
        missing longest: that there are two kinds, how to tell them apart,
        and **why a station would keep both.** The author asked all three in
        turn, which is the order a player needs them in.

        The answer to the third is ordinary and that is the point: every
        system that moves things keeps a plan written in advance and a log
        written as things pass. This one has nobody left to reconcile them.
        """
        said = " ".join(str(row) for row in records.junction_log(a_player()))
        self.assertIn("WAS ARRANGED", said)       # the plan, written first
        self.assertIn("WHAT DID HAPPEN", said)    # the log, written after
        self.assertIn("CANNOT TELL", said)        # why that is a problem
        self.assertIn("THE BOTTOM OF A SHEET", said)  # how to tell them apart

    def test_the_desk_says_why_anybody_has_to_sign(self):
        """The fourth half of it, and it is said where it is asked for.

        A player reads this while looking at the button that does it, which
        is the one place the sentence is a decision rather than a fact."""
        scene = pq.SCENES["desk_02"]
        said = " ".join(scene["text"])
        for variant in scene.get("text_if", ()):
            said += " " + " ".join(variant["text"])
        self.assertIn("signs for it", said)
        self.assertIn("only other person", said)

    def test_the_card_says_what_the_player_came_in_to_do(self):
        for code in language.LANGUAGES:
            self.assertIn(
                "016", "\n".join(language.SAYS["what the card says"][code]), code
            )


class ThePaperInYourHandSaysWhereTheCoinsCameFrom(unittest.TestCase):
    """Three coins, in the player's pocket since the first commit, unexplained.

    `COINS 03` sat in the panel for a whole run with nothing anywhere saying
    where they came from or what they buy — REVIEW-01 said so, and the author
    asked the same question on 2026-12-02. The card says it now, including the
    part a first player most needs: losing a page cannot end a run.

    Worth knowing while reading this: coins are on the screen and on no
    receipt at all. A player watching the paper rather than the panel sees a
    coin spent and nothing change, which is what happened.
    """

    def test_the_first_thing_you_pocket_says_how_many_and_what_for(self):
        """On the receipt for the object, which is the first moment a player
        is holding something they could lose, and two scenes before the first
        REPRINT is offered. On the card it was rule seven of ten."""
        printed = "\n".join(pq.paper("glass_key", a_player()))
        self.assertIn("ONE COIN", printed)
        self.assertIn("YOU HAVE 3", printed)
        self.assertIn("KEEP IT", printed)

    def test_the_card_is_telling_the_truth_about_how_many(self):
        self.assertEqual(pq.Player().coins, 3)


class TheCardDoesNotGrowBackIntoAManual(unittest.TestCase):
    """It reached forty lines once and that is how it happens.

    Each line was added for a real reason, on an afternoon when two players
    in a row did not know what they were doing. None of them was wrong. The
    sum of them was a manual in front of a ten-line first scene, which is the
    one shape a game cannot teach from: nobody holds ten rules before the
    first thing happens.

    So the limit is a test and not an intention. A rule that wants to go on
    this card has somewhere else it belongs, and finding that place is the
    work. The card is for what has to be true before the first scene, which
    is four things: where the story comes out, what the screen is, what the
    player came in to do, and to take the paper.
    """

    def test_the_card_is_shorter_than_the_first_scene_is_long(self):
        card = [
            line for line in language.SAYS["what the card says"]["en"] if line
        ]
        first = [line for line in pq.SCENES["shelter_01"]["text"] if line]
        self.assertLessEqual(
            len(card), len(first) + 2,
            "the card is turning back into a manual: "
            f"{len(card)} lines of rules before a {len(first)}-line scene",
        )

    def test_the_card_still_says_the_four_things(self):
        card = "\n".join(language.SAYS["what the card says"]["en"])
        self.assertIn("PRINTS HERE", card)        # where the story comes out
        self.assertIn("THE SCREEN IS", card)      # what the screen is for
        self.assertIn("LOOKING FOR 016", card)    # what you came in to do
        self.assertIn("TAKE EVERY PIECE", card)   # the one habit to have


class TheGlassGateIsNotADeadEnd(unittest.TestCase):
    """A room with one option in it, two moves into a first run.

    A player who follows the footprints before searching the bench arrives at
    the glass gate with no key, and the whole page used to say: go back. The
    tag on the wall does tell them where the spare is, so the information was
    never missing — what was missing was anything to do, and a full page with
    one letter on it reads as a dead end rather than as a direction.
    """

    def test_there_is_something_to_do_without_the_key(self):
        offered = pq.available_choices(pq.SCENES["gate_01"], a_player())
        self.assertGreater(len(offered), 1, "one option is a dead end")

    def test_what_it_says_points_at_the_shape(self):
        said = [
            choice["says"] for choice in pq.SCENES["gate_01"]["choices"]
            if "says" in choice
        ]
        self.assertEqual(len(said), 1)
        self.assertIn("shape", said[0])
        self.assertIn("triangular", " ".join(pq.SCENES["gate_01"]["text"]))

    def test_it_is_gone_once_the_key_is_in_hand(self):
        offered = pq.available_choices(
            pq.SCENES["gate_01"], a_player("glass_key")
        )
        self.assertNotIn(
            "TRY THE OPENING", [choice["label"] for choice in offered]
        )


class TheChapterCanBeStartedOverWithoutLeaving(unittest.TestCase):
    """`!` from anywhere, and `START AGAIN` at an ending.

    Both are handled by whatever is reading the keyboard, which raises
    `hardware.Restart`, and caught by `play`, which keeps the printer and the
    screen it already made. That is the point rather than a convenience: with
    the browser screen a new run in a new process takes a new port and the
    page the player is looking at goes dead.

    The roll is not rewound. A real printer cannot, so a second run prints
    under the first.
    """

    def test_the_key_is_not_a_letter_and_is_on_no_menu(self):
        key = hardware.Keyboard.RESTART_KEY
        self.assertFalse(key.isalnum())
        self.assertNotIn(key, screen.LETTERS)
        for scene in pq.SCENES.values():
            for choice in scene.get("choices", []):
                self.assertNotIn(key, choice["label"])

    def test_a_menu_takes_it(self):
        keys = hardware.Keyboard()
        with mock_stdin(hardware.Keyboard.RESTART_KEY):
            with self.assertRaises(hardware.Restart):
                keys.wait_for_choice(["ONLY"], ["A"])

    def test_a_typed_answer_takes_it_too(self):
        """Nothing in this game is a room with one door, the name field
        included: a run can be abandoned from inside a question."""
        keys = hardware.Keyboard()
        with mock_stdin(hardware.Keyboard.RESTART_KEY):
            with self.assertRaises(hardware.Restart):
                keys.prompt("> ")


class EverySheetIsCalledWhatIsPrintedOnIt(unittest.TestCase):
    """A sheet's name is the words across the top of it, and nothing else.

    The name is what the screen announces while the thing comes out and what
    the reprint desk lists, so a player who has lost a page looks down a menu
    and finds the words they were reading an hour ago.

    All eleven disagreed until 2026-12-02 — `NIGHT SHIFT / DOORS` was listed
    as `THE NIGHT'S DOOR SCHEDULE`, `GLASS GATE` as `THE GATE SLIP`,
    `PLAN CANCELLED` as `THE CANCELLED PLAN` — so the one room in the chapter
    whose whole job is to replace a lost page asked the player to translate
    every line of its own menu. The headings could not move: `GLASS GATE` and
    `DEPARTURE DESK` are the machine saying which door or desk spoke, and that
    is most of what a record is for.
    """

    def heading(self, paper_id):
        lines = pq.paper(paper_id, a_player(*pq.PAPERS))
        return next(
            line.strip() for line in lines[1:5]
            if line.strip() and set(line.strip()) != {"="}
        )

    def test_a_record_is_called_by_its_own_heading(self):
        for paper_id, sheet in pq.PAPERS.items():
            if sheet["form"] != "record":
                continue
            self.assertEqual(sheet["name"], self.heading(paper_id), paper_id)

    def test_an_item_is_called_by_the_name_in_its_box(self):
        """An ITEM receipt is headed `ITEM 01`, which belongs to the object
        rather than to the sheet, and carries the name under the picture."""
        for paper_id, sheet in pq.PAPERS.items():
            if sheet["form"] != "item":
                continue
            printed = "\n".join(pq.paper(paper_id, a_player()))
            self.assertIn(sheet["name"], printed, paper_id)

    def test_the_one_exception_is_the_handwritten_one(self):
        """016's note has no heading, because a person wrote it. It is the
        only sheet in the run in mixed case and the only one with a signature
        on it, which is how it is told from the rest across a desk."""
        odd = [
            paper_id for paper_id, sheet in pq.PAPERS.items()
            if sheet["name"] not in "\n".join(pq.paper(paper_id, a_player()))
        ]
        self.assertEqual(odd, ["note_016"])
        self.assertEqual(pq.PAPERS["note_016"]["form"], "hand")

    def test_the_reprint_desk_lists_them_by_those_names(self):
        player = a_player(*pq.PAPERS)
        offered = [
            choice["label"]
            for choice in pq.available_choices(pq.SCENES["reprint_01"], player)
        ]
        for sheet in pq.PAPERS.values():
            self.assertIn(sheet["name"], offered)
        self.assertEqual(offered[-1], "NOTHING")


class TheStrapIsExplainedBeforeAnythingLeansOnIt(unittest.TestCase):
    """Four rooms lean on the strap, and nothing said what it was for.

    `DESIGN-016.md` has had it since the first draft — 016's sole split and
    the player strapped it shut with their own yellow strap — and no sentence
    a player could read said so. What they got instead was *I'm still wearing
    your strap*, then a thin line dragged across the shelter floor, then the
    strap flat under a service door, then `release_01` telling them the sole
    of that shoe is **still** split, about a fact they had never been told.

    The note says it now. It is the only place it can be said: the strap is
    off the player's own kit and onto somebody else's shoe before the chapter
    starts, so the only witness is 016, writing.
    """

    def test_the_note_says_what_the_strap_is_holding(self):
        said = " ".join(pq.PAPERS["note_016"]["lines"]).lower()
        self.assertIn("strap", said)
        self.assertIn("shoe", said)

    def test_the_four_rooms_that_lean_on_it(self):
        def said(scene_id):
            return " ".join(pq.SCENES[scene_id]["text"]).lower()

        self.assertIn("thin line", said("shelter_01"))
        self.assertIn("strap", said("bay2_01"))
        self.assertIn("strap", said("release_01"))
        self.assertIn("sole", said("release_01"))
        self.assertIn("strap", said("ending_together"))


class TheHarnessSaysWhyNotAndNotJustNo(unittest.TestCase):
    """Three tries against an identical prompt is three rolls of a die.

    The first live run after the length rule was tightened came back 189, 167
    and 194 characters against a limit of 160, three times, and was never told
    so — so the game printed the author's scene every time and the narrator
    was, in practice, switched off. The complaints go back into the next
    prompt now, in the harness's own words. Four live runs after: four
    accepted on the first attempt.
    """

    def test_the_first_attempt_is_asked_with_nothing(self):
        seen = []

        def narrate(state, problems=()):
            seen.append(list(problems))
            return {"SCENE": ["Dust, and nothing in it."]}

        harness.validated({"here": "x"}, [], [], narrate)
        self.assertEqual(seen, [[]])

    def test_a_rejected_attempt_is_quoted_back_to_the_model(self):
        seen = []

        def narrate(state, problems=()):
            seen.append(list(problems))
            return {"SCENE": ["It is 02:11 here."]}

        with self.assertRaises(harness.HarnessFailure):
            harness.validated({"here": "x"}, [], [], narrate, attempts=3)
        self.assertEqual(len(seen), 3)
        self.assertEqual(seen[0], [])
        for asked in seen[1:]:
            self.assertTrue(asked, "the retry was asked with nothing")
            self.assertIn("02:11", asked[0])

    def test_the_prompt_carries_them_where_the_model_will_read_them(self):
        import narrator

        plain = narrator.build_prompt({"here": "A gear turns."})
        again = narrator.build_prompt(
            {"here": "A gear turns."},
            ["the scene is 189 characters, the limit is 160"],
        )
        self.assertNotIn("THROWN AWAY", plain)
        self.assertIn("THROWN AWAY", again)
        self.assertIn("189 characters", again)
        self.assertTrue(again.startswith(plain), "the room has to come first")


class ATableSaysWhatItsColumnsAre(unittest.TestCase):
    """Two of the station's records are tables, and neither was labelled.

    The junction sheet is three rows of `01:55  ITEM 016  BAY 1` with nothing
    saying which column is which, and the chapter's whole deduction is read
    off it. The night's schedule is the same shape. Real paper labels its
    columns; these were asking the player to work out the document's shape
    before they could start on what it said. Labelled 2026-12-02, after the
    author played her own chapter and reported that she could not tell what
    any of the nouns meant.
    """

    def test_the_junction_sheet_is_sentences_rather_than_a_table(self):
        """It had a labelled table for an afternoon and that was not enough.
        A reader's first reading of *016 to BAY 1, 016 to BAY 2* is that 016
        went to one and then the other, which makes the puzzle invisible — so
        the sheet says outright that 016 cannot have gone to both."""
        printed = records.junction_log(a_player())
        said = " ".join(printed)
        self.assertIn("CANNOT HAVE GONE TO", said)
        self.assertNotIn("SENT TO", said, "the table came back")
        for line in printed:
            self.assertNotIn("TIME", line, "the table came back")

    def test_the_schedule_names_its_columns(self):
        printed = records.door_schedule(a_player())
        self.assertTrue(
            any("TIME" in line and "DOOR" in line for line in printed), printed
        )

    def test_a_heading_sits_above_its_own_rows(self):
        """`receipts.record` aligns columns inside a block, so the heading has
        to be part of the same block as the rows it describes."""
        printed = records.door_schedule(a_player())
        head = next(i for i, line in enumerate(printed) if "DOES" in line)
        self.assertIn("BAY 1", printed[head + 1])
        self.assertEqual(
            printed[head].index("TIME"), printed[head + 1].index("01:55")
        )


class WhoThePeopleOnThePaperAre(unittest.TestCase):
    """`ITEM 016` is on nine of the eleven sheets and meant nothing.

    It is the chapter's conceit — a machine that files people the way it files
    stock — and the word was explained nowhere. 014 and 015 arrived in an
    optional room as two numbers out of nowhere, and the thing they are there
    to say, *this has happened before and the witness is the one who stayed*,
    needed this sheet, the main exit's log in another optional room, and the
    player noticing that `NOTHING SINCE` means 015 never left.
    """

    def test_the_sheet_says_what_an_item_is(self):
        """Where both numbers on the page are people and one of them is the
        reader, which is the only place the sentence proves itself."""
        said = " ".join(str(row) for row in records.junction_log(a_player()))
        self.assertIn("FILES PEOPLE AS ITEMS", said)
        self.assertIn("PERSON", said)

    def test_nothing_you_carry_is_called_an_item(self):
        """The word belongs to the station and to people it files. The glass
        key was headed `ITEM 01`, which taught the wrong meaning two scenes
        before the right one and cost the card three lines to undo."""
        for paper_id, sheet in pq.PAPERS.items():
            if sheet["form"] != "item":
                continue
            printed = "\n".join(pq.paper(paper_id, a_player()))
            self.assertNotIn("ITEM", printed, paper_id)

    def test_the_old_manifest_places_014_and_015_in_time(self):
        said = " ".join(records.old_manifest(a_player()))
        self.assertIn("BEFORE YOU DID", said)
        self.assertIn("THE WITNESS DID NOT", said)

    def test_everybody_on_the_stations_paper_is_an_item(self):
        """The witness column was the one place a person was a bare number.

        One document is allowed the exception and it is the whole of
        `OneDocumentCallsThemAPerson`: the departure desk says `TRAVELER 016`,
        being the only piece of paper in the station about somebody leaving
        and the only one that calls them a person.
        """
        player = a_player(*pq.PAPERS)
        for what, build in records.ALL:
            if what == "the departure desk":
                continue
            for line in build(player):
                for number in ("014", "015", "016"):
                    if number in str(line):
                        self.assertIn(
                            "ITEM", str(line),
                            f"{what}: {line!r} names somebody without ITEM",
                        )
                        break


class TheScreenSaysHowAndNotJustWhat(unittest.TestCase):
    """The goal line walks the player into the one inference in the chapter.

    It said `WORK OUT WHICH BAY 016 IS IN`, which names the question and
    leaves them holding ten pieces of paper with no idea which two answer it.
    The answer is one time printed on two different kinds of sheet, and that
    can be said in five words. The author played her own chapter and said she
    could not tell what the paper meant; this is the method, on the screen,
    at the moment both sheets are in hand.
    """

    def test_it_names_the_sheet_that_is_missing(self):
        self.assertIn(
            "JUNCTION", pq.what_they_want(a_player("gate_slip"))
        )
        self.assertIn(
            "GATE SLIP", pq.what_they_want(a_player("junction_sheet"))
        )

    def test_with_both_in_hand_it_says_the_method(self):
        said = pq.what_they_want(a_player("gate_slip", "junction_sheet"))
        self.assertIn("BOTH SHEETS", said)

    def test_decide_is_only_said_when_there_are_two_roads(self):
        """`DECIDE AT THE TERMINAL` over a menu of one button.

        A player who told 016 they would be back, and never asked the door
        what happened, walks up to `SIGN IT: 016 HAS LEFT` and `GO BACK` --
        and was told to decide, which reads as a second option they cannot
        find. The lock receipt is what puts `DISPUTE IT` on that menu, so it
        is what the goal asks for now. What they get instead is the thing
        they just promised, which leans on them in neither direction: the
        three endings are meant to be equally available and the screen does
        not get a preference.
        """
        promised = a_player("told_016")
        self.assertEqual(pq.what_they_want(promised), "GET 016 OUT")
        self.assertEqual(
            len(pq.available_choices(pq.SCENES["desk_02"], promised)), 2
        )
        holding = a_player("told_016", "lock_receipt")
        self.assertEqual(pq.what_they_want(holding), "DECIDE AT THE TERMINAL")
        self.assertEqual(
            len(pq.available_choices(pq.SCENES["desk_02"], holding)), 3
        )

    def test_the_method_line_goes_away_once_the_method_is_done(self):
        """`FIND A TIME ON BOTH SHEETS` is the one goal in this chapter that
        can be finished without moving, and telling the junction which order
        happened finishes it. The screen went on asking for it anyway, which
        reads as the correction not having counted."""
        done = pq.what_they_want(
            a_player("gate_slip", "junction_sheet", "reconciled")
        )
        self.assertNotIn("BOTH SHEETS", done)
        self.assertIn("BAY", done)
        for number in ("1", "2", "3"):
            self.assertNotIn(number, done, "the screen does not name the bay")

    def test_and_the_method_is_true(self):
        """One time, on two kinds of sheet: an order on the junction's, and an
        event on the gate's. There is exactly one, and it is the answer."""
        player = a_player()
        gate = "\n".join(records.gate_log(player))
        junction = "\n".join(records.junction_log(player))
        shared = [
            records.clock(m) for m in range(records.WRITTEN, records.HANDOVER)
            if records.clock(m) in gate and records.clock(m) in junction
        ]
        self.assertEqual(shared, [records.clock(records.CROSSED_016)])

    def test_the_goal_fits_the_panel(self):
        for held in ([], ["gate_slip"], ["junction_sheet"],
                     ["gate_slip", "junction_sheet"], sorted(settable())):
            line = f"YOU WANT TO {pq.what_they_want(a_player(*held))}"
            self.assertLessEqual(len(line), screen.WIDTH, line)


# ------------------------------------------------------------------ whole runs


class PlayedEndToEnd(unittest.TestCase):
    """The game through its own front door: a script on stdin, paper out.

    Nothing is stubbed except the seconds the screen spends waiting for the
    printer, because waiting for 0.07 seconds a line is most of a run.
    """

    @classmethod
    def setUpClass(cls):
        cls._pacing = (hardware.SECONDS_PER_LINE, hardware.SECONDS_OF_LATENCY)
        hardware.SECONDS_PER_LINE = hardware.SECONDS_OF_LATENCY = 0.0

    @classmethod
    def tearDownClass(cls):
        hardware.SECONDS_PER_LINE, hardware.SECONDS_OF_LATENCY = cls._pacing

    # The title screen comes first and takes two keys: a language, then BEGIN.
    # No route in this file is about either, so they go on the front of every
    # script here -- which keeps the routes below the letters a player types
    # once the chapter has started, and keeps the slices taken out of them
    # pointing at the same moves they always did.
    TITLE = ("A", "A")

    def run_with(self, *answers, title=None):
        """Play one run. Returns (what the printer printed, what the screen said)."""
        roll = tempfile.NamedTemporaryFile("r+", suffix=".txt", delete=False)
        roll.close()
        stdin, env = sys.stdin, os.environ.get("POCKETQUEST_PAPER")
        os.environ["POCKETQUEST_PAPER"] = roll.name
        sys.stdin = io.StringIO(
            "\n".join((*(self.TITLE if title is None else title), *answers)) + "\n"
        )
        shown = io.StringIO()
        try:
            with redirect_stdout(shown):
                pq.play()
        finally:
            sys.stdin = stdin
            if env is None:
                os.environ.pop("POCKETQUEST_PAPER", None)
            else:
                os.environ["POCKETQUEST_PAPER"] = env
        with open(roll.name) as paper:
            printed = paper.read()
        os.unlink(roll.name)
        return printed, shown.getvalue()

    # The three routes, as the letters and words a player would type. Every
    # walk is a minute, so the length of these is also the clock.
    OPENING = ("A", "TESTER", "A", "B", "A", "B", "A", "GK-194", "A", "B", "A")
    # Down to the junction, tear off the sheet the junction now prints for
    # itself, then the keypad. At the grille: ask the door, tell 016 you will
    # be back, walk up. The exit is D there — `ASK WHY THEY CAME DOWN HERE`
    # sits above it, which is 016's own account and the one thing a player can
    # leave this room without.
    TO_THE_GRILLE = ("C", "A", "B", "2", "A", "B", "D", "B")
    # The terminal is `D` on a second visit to the red light, not `E`: the
    # departure slip is in hand by then, `TEAR OFF WHAT IT PRINTED` is not
    # showing, and letters close up behind it. Letters depend on what the
    # player is holding now — which is fine, because the only place they are
    # written is the panel, and the panel is live.
    DISPUTE = ("C", "B", "02:08", "H-27", "A", "B", "A", "A")

    def test_the_room_is_printed_before_the_sheet_that_contradicts_it(self):
        """The order, on the paper itself, which is where it has to be true."""
        printed, _ = self.run_with(
            *self.OPENING, *self.TO_THE_GRILLE, *self.DISPUTE
        )
        self.assertLess(
            printed.index("not been through any of them"),
            printed.index("ORDERS, NOT EVENTS."),
            "the sheet came out before the room it contradicts",
        )

    def test_two_copies_at_the_bench_cost_two_coins(self):
        """Nothing may be made unwinnable by losing a page, and the reprint
        desk is how that is true. It charges, which is also what bounds it,
        and until 2026-12-02 no test anywhere checked that a coin is taken."""
        _, said = self.run_with(
            "A", "TESTER", "A", "B", "A", "B",   # take the key, walk to the gate
            "B", "A", "A",                       # back to the bench, two copies
            "B", "A", "GK-194", "B",             # on through the door
            "D", "A", "A", "C",                  # sign, take the slip, walk out
        )
        self.assertIn("COINS 01", said)

    def test_the_desk_charges_until_there_is_nothing_left(self):
        _, said = self.run_with(
            *self.OPENING,
            "E", "A", "A", "A", "A", "D",        # four copies against three coins
            "C", "A", "A", "C",
        )
        self.assertIn("COINS 00", said)
        self.assertIn("no coins left.", said)

    def test_the_together_ending(self):
        printed, _ = self.run_with(*self.OPENING, *self.TO_THE_GRILLE, *self.DISPUTE)
        self.assertIn("OUTSIDE", printed)
        self.assertIn("END OF THE SHIFT", printed)

    def test_the_alone_ending(self):
        printed, _ = self.run_with(*self.OPENING, "D", "A", "A", "C")
        self.assertIn("YOU WALK OUT", printed)
        self.assertIn("END OF THE SHIFT", printed)

    def test_the_handover_files_a_player_who_runs_out_of_time(self):
        printed, _ = self.run_with(
            "A", "TESTER", "A", "B", "A", "B", *(("B", "B") * 15)
        )
        self.assertIn("THE HANDOVER", printed)
        self.assertIn("TRANSFER MANIFEST", printed)
        self.assertIn("NOTHING INSIDE.", printed)

    def test_the_handover_is_announced_before_it_arrives(self):
        printed, _ = self.run_with(
            "A", "TESTER", "A", "B", "A", "B", *(("B", "B") * 15)
        )
        self.assertLess(
            printed.index("FIVE MINUTES"),
            printed.index("THE HANDOVER"),
            "the warning has to come out before the bell",
        )

    def test_the_departure_desk_prints_by_itself_when_its_own_time_goes_by(self):
        printed, _ = self.run_with(*self.OPENING, *self.TO_THE_GRILLE, *self.DISPUTE)
        self.assertIn("AWAITING WITNESS", printed)

    def test_a_typed_code_without_its_punctuation_is_accepted(self):
        printed, _ = self.run_with(
            "A", "TESTER", "A", "B", "A", "B", "A", "gk194", "A", "B", "A",
            "D", "A", "A", "C",
        )
        self.assertIn("YOU WALK OUT", printed)

    def test_a_letter_that_is_not_on_the_menu_is_refused_out_loud(self):
        _, said = self.run_with(
            "A", "TESTER", "A", "Z", "B", "A", "B", "A", "GK-194", "A", "B", "A",
            "D", "A", "A", "C",
        )
        self.assertIn("no Z here", said)

    def test_pressing_enter_at_a_menu_refuses_instead_of_choosing(self):
        _, said = self.run_with(
            "A", "TESTER", "A", "", "B", "A", "B", "A", "GK-194", "A", "B", "A",
            "D", "A", "A", "C",
        )
        self.assertIn("a letter", said)

    def test_walking_away_from_a_question_costs_nothing(self):
        printed, said = self.run_with(
            "A", "TESTER", "A", "B", "A", "B", "A", "", "A", "GK-194", "A", "B",
            "A", "D", "A", "A", "C",
        )
        self.assertIn("left it.", said)
        self.assertIn("YOU WALK OUT", printed)

    def test_signing_and_then_taking_it_back(self):
        printed, _ = self.run_with(
            *self.OPENING, *self.TO_THE_GRILLE,
            "C", "A", "A", "B", "017", "02:08", "A", "B", "A", "A",
        )
        self.assertIn("DEPARTURE  CONFIRMED", printed)
        self.assertIn("WITNESS    WITHDRAWN", printed)
        self.assertIn("OUTSIDE", printed)

    def test_a_release_spent_on_an_empty_corridor_can_be_walked_back(self):
        """The design's promise: the walk back to the grille is the whole price.

        Disputing without having told 016 spends the release on nobody. The
        way back is to say so and release the door again, not — as it was — to
        cancel the same plan a second time at the terminal.
        """
        printed, said = self.run_with(
            *self.OPENING,
            "C", "A", "B", "2", "A", "D", "B",     # the sheet, the lock receipt
            "C", "B", "02:08", "H-27", "A", "B",   # dispute, go down to nobody
            "A", "B", "B",                         # tell them, and walk back up
            "C", "A", "A", "A",                    # release it again, and go
        )
        self.assertIn("OUTSIDE", printed)
        # The record's own heading, not the words — the terminal's readout
        # says `PLAN CANCELLED.` too, which is the machine using one word for
        # one thing and is the point.
        self.assertEqual(
            printed.count(receipts.centre("PLAN CANCELLED")), 1, "cancelled twice"
        )

    def test_016_explains_themselves_to_a_player_who_walks_out_alone(self):
        """The one exchange the design calls load-bearing rather than flavour.

        016's account of what the station did to them used to live in
        `walk_01`, which only happens in the together ending — so the player
        who walks out alone, the one who most needs to have heard it, never
        did. It is at the grille now, where they asked.
        """
        printed, _ = self.run_with(
            *self.OPENING,
            "C", "A", "B", "2", "C", "B", "B",  # the sheet, the grille, ask, up
            "C", "A", "A", "C",                 # sign, take the plan, walk out
        )
        self.assertIn("YOU WALK OUT", printed)
        self.assertIn("it was telling me the way", printed)

    def test_hearing_them_out_does_not_cost_the_walk_back_to_say_so(self):
        """Act three needs `told_016`, and it may be said in either room."""
        printed, _ = self.run_with(
            *self.OPENING,
            "C", "A", "B", "2", "A", "C", "A", "B", "B",  # spec, account, said
            *self.DISPUTE,
        )
        self.assertIn("OUTSIDE", printed)

    def test_a_room_is_printed_once_however_often_it_is_walked_through(self):
        printed, _ = self.run_with(
            "A", "TESTER", "A", "B", "A", "B", *(("B", "B") * 6), "A", "GK-194",
            "A", "B", "A", "D", "A", "A", "C",
        )
        # Counted by the rooms' own prose: a menu slip carries the room's
        # title so the player knows which receipt it belongs with, so titles
        # are not the thing to count.
        self.assertEqual(
            printed.count("Dry socks, folded."), 1, "the shelter printed twice"
        )
        self.assertEqual(
            printed.count("a small triangular opening."), 1, "the gate printed twice"
        )
        self.assertIn("YOU WALK OUT", printed)

    def test_a_room_whose_menu_has_changed_prints_nothing(self):
        """The menu is not on the paper, so a menu that changes costs nothing.

        It used to hand over a `WHAT YOU CAN DO NOW` slip with the new letters
        on it, which existed only because every story receipt carried a copy
        of the menu that went out of date. The panel has always had the live
        one.
        """
        printed, _ = self.run_with(
            *self.OPENING,                      # takes the departure slip
            "C", "C",                           # down to the junction and back
            "C", "A", "A", "C",                 # sign, take the slip, walk out
        )
        self.assertNotIn("WHAT YOU CAN DO NOW", printed)
        self.assertNotIn("WHAT DO YOU DO?", printed)
        self.assertNotIn("[A]", printed, "a letter reached the paper")

    def test_a_room_whose_prose_has_changed_is_printed_again_in_full(self):
        """The terminal, before and after the player can act on both roads."""
        printed, _ = self.run_with(
            *self.OPENING,
            "D", "B",                           # look at the terminal, go back
            # `TO_THE_GRILLE` starts from the first visit to the red light,
            # where the departure slip is still on the machine. This is a
            # second visit: the slip is in hand, so the letters have closed up
            # behind it and the junction is `C`.
            "B", "A", "B", "2", "A", "B", "D", "B",
            *self.DISPUTE,
        )
        self.assertEqual(
            printed.count("DISPUTE THE RECORD"),
            1,
            "the terminal's second road has to be printed once it exists",
        )
        self.assertEqual(printed.count("THE WITNESS TERMINAL"), 2)
        self.assertIn("OUTSIDE", printed)

    def test_walking_out_alone_hands_over_the_shift_manifest(self):
        printed, _ = self.run_with(*self.OPENING, "D", "A", "A", "C")
        self.assertIn("THIS SHIFT.", printed)
        self.assertIn("  ITEM 016      LEFT ALONE", printed)
        self.assertIn("  WITNESSED BY  017", printed)
        # It used to assert `LAST SHIFT.` was *not* here, because the only
        # copy of it was the sheet under the schedule in BAY 1 and this run
        # never goes there. That was the fault: the one line in the chapter
        # saying this has happened before was readable only on an optional
        # detour the reader's route does not take. Every ending carries both
        # shifts now, so the echo is on the last sheet of every run.
        self.assertIn("LAST SHIFT.", printed)
        self.assertLess(
            printed.index("LAST SHIFT."),
            printed.rindex("THIS SHIFT."),
            "last shift has to be above this shift to read as an echo",
        )


    # ---- B1, through the front door ------------------------------------
    #
    # The junction's menu on a first visit: A tear, B keypad, C back, D this.
    # Letters are settled on the way into a room, so `A` then `D` is one
    # visit: tear the sheet, then tell the machine about it.
    RECONCILE_THEN_GRILLE = ("C", "A", "D", "02:09", "B", "2", "A", "B", "D", "B")

    def test_the_reconciled_sheet_comes_out_after_the_one_it_answers(self):
        printed, _ = self.run_with(
            *self.OPENING, *self.RECONCILE_THEN_GRILLE, *self.DISPUTE
        )
        self.assertIn("JUNCTION / RECONCILED", printed)
        self.assertLess(
            printed.index("ORDERS, NOT EVENTS."),
            printed.index("JUNCTION / RECONCILED"),
            "the answer came off the roll before the question",
        )
        self.assertIn("  WITNESS  017", printed)
        self.assertIn("  RECORD CORRECTED     YES", printed)

    # Sign, take the witness slip, take the signature back (two answers off
    # that slip), take the cancelled plan, go down, and out together. The one
    # route that holds `signed` and `released` at the same time, which is why
    # the last sheet kept getting it wrong.
    # The witness number is typed off the slip, and the slip says whatever
    # this run is numbered -- so it comes from the same place the game gets
    # it, not from a literal `017` that quietly depended on the pin.
    SIGN_THEN_TAKE_IT_BACK = ("C", "A", "A", "B", a_player().number, "02:08",
                              "A", "B", "A", "A")

    def test_the_manifest_of_somebody_who_signed_and_then_did_not(self):
        printed, _ = self.run_with(
            *self.OPENING, *self.RECONCILE_THEN_GRILLE,
            *self.SIGN_THEN_TAKE_IT_BACK,
        )
        self.assertIn("  DEPARTURE WITNESSED  WITHDRAWN", printed)
        self.assertIn("  DEPARTURE DISPUTED   NO", printed)
        self.assertIn("SIGNED ANOTHER, AND TOOK IT", printed)
        self.assertNotIn("WOULD NOT SIGN", printed)

    # Eight moves spent bouncing between the cup and the bench, so the clock
    # is past 02:14 before the player has been anywhere near the red light.
    DAWDLE = ("B", "C") * 4

    def test_the_status_sheet_waits_for_the_plan_it_reports(self):
        """02:14 fires six moves into a run and the plan it reports is three
        rooms away, so the common reading was a status update for a departure
        the player had never been told about. It waits for the room now --
        not marked spent like a stale announcement, because early and stale
        want opposite treatment."""
        printed, _ = self.run_with(
            *self.OPENING[:3], *self.DAWDLE, *self.OPENING[3:],
            *self.TO_THE_GRILLE, *self.DISPUTE,
        )
        self.assertIn("WAS DUE OUT", printed, "it still prints")
        self.assertLess(
            printed.index("UNDER THE BENCH"),
            printed.index("WAS DUE OUT"),
            "the clock went past 02:14 while the player was in the shelter",
        )
        self.assertLess(
            printed.index("UNDER THE RED LIGHT"),
            printed.index("WAS DUE OUT"),
            "the status came out before the plan it is about",
        )

    def test_a_wrong_order_prints_nothing_and_costs_nothing(self):
        """Every other question in this chapter is free to get wrong, and this
        is the least affordable place to break that: it is the question a
        player reaches after doing the reading."""
        printed, said = self.run_with(
            *self.OPENING,
            "C", "A", "D", "01:55", "02:09",   # the plan's line, then the real one
            "B", "2", "A", "B", "D", "B",
            *self.DISPUTE,
        )
        self.assertIn("the station does not have that.", said)
        self.assertEqual(printed.count("JUNCTION / RECONCILED"), 1)
        self.assertIn("TRANSFER MANIFEST", printed, "the run did not end")

    def test_a_run_that_never_reconciles_is_unchanged(self):
        """The new choice is shown to everybody, including the player who has
        no idea what it is for. It may not cost them anything."""
        printed, _ = self.run_with(
            *self.OPENING, *self.TO_THE_GRILLE, *self.DISPUTE
        )
        self.assertNotIn("JUNCTION / RECONCILED", printed)
        self.assertIn("TRANSFER MANIFEST", printed)
        self.assertIn("  RECORD CORRECTED     NO", printed)

    # ---- B2 -------------------------------------------------------------

    def test_the_last_sheet_says_how_many_there_were(self):
        printed, _ = self.run_with(*self.OPENING, "D", "A", "A", "C")
        self.assertRegex(printed, r"PAPERS   \d\d OF 12")

    def test_the_boxes_say_what_the_player_did_not_do(self):
        """A form shows the boxes that were not ticked. That is how a piece of
        paperwork tells somebody other outcomes existed, and it is the whole
        answer to a playtester finishing the chapter and asking what they had
        just done."""
        printed, _ = self.run_with(*self.OPENING, "D", "A", "A", "C")
        self.assertIn("  DEPARTURE WITNESSED  YES", printed)
        self.assertIn("  DEPARTURE DISPUTED   NO", printed)

    # ---- B3b: the zero-guess bypass ------------------------------------
    #
    # Signing and then withdrawing was a way down to 016 for somebody who had
    # never been below. The route is long enough to be worth naming: step up
    # to the terminal, sign, take it back -- which wants the player's own
    # number and the gate's time, so it is not free -- and then walk down.
    BYPASS = ("D", "A", "B", a_player().number, "02:08")
    # From the junction, the way everybody else does it: open BAY 2, tell 016
    # to wait, walk up, cancel-release the door, go.
    THE_LONG_WAY = ("B", "2", "B", "D", "C", "C", "A", "A", "A")

    def test_the_bypass_now_goes_through_the_junction(self):
        """The fault, in one route. Before this the same keys reached 016 with
        the junction's sheet never torn off, the gate's slip never held against
        it, and no door opened -- and the chapter ended all the same.

        It does not shut anything. The junction always leads to BAY 2, and
        this run reaches the same ending it always did; it just has to open
        the door itself.
        """
        printed, said = self.run_with(
            *self.OPENING, *self.BYPASS, "B", *self.THE_LONG_WAY
        )
        self.assertIn("GO DOWN AND FIND 016", said)
        self.assertNotIn("GO DOWN FOR 016", said)
        self.assertIn(
            "not been through any of them.", printed,
            "the junction's own room is what the bypass used to skip",
        )
        # And not the sheet. This route never presses TEAR OFF THE SHEET, and
        # `ORDERS, NOT EVENTS.` is correctly absent: B3b puts the player in
        # the room and makes them open a door, which is as far as it should
        # go. Reading is not compulsory anywhere in this chapter and must not
        # become compulsory here -- what was wrong was not that they could
        # skip the reading, it was that they could skip the *room*.
        self.assertNotIn("ORDERS, NOT EVENTS.", printed)
        self.assertNotIn(
            "Nobody is", printed,
            "release_empty is the teleport; this player opened the door",
        )
        self.assertIn("TRANSFER MANIFEST", printed, "the run has to still end")

    def test_a_player_who_has_been_below_still_goes_straight_down(self):
        """The fix may not cost anybody a walk they have earned."""
        printed, said = self.run_with(
            *self.OPENING, *self.TO_THE_GRILLE, *self.DISPUTE
        )
        self.assertIn("GO DOWN FOR 016", said)
        self.assertNotIn("GO DOWN AND FIND 016", said)
        self.assertIn("TRANSFER MANIFEST", printed)

    def test_walking_out_together_hands_over_one_too(self):
        printed, _ = self.run_with(*self.OPENING, *self.TO_THE_GRILLE, *self.DISPUTE)
        self.assertIn("NO DEPARTURE WAS WITNESSED.", printed)
        out = [l for l in printed.splitlines() if l.strip().endswith(("OUT",))]
        self.assertEqual(
            printed.count("  ITEM 016  OUT  "), 1, "016 has to be recorded out"
        )

    def test_the_last_receipt_is_the_same_document_as_the_one_in_bay_one(self):
        player = a_player()
        player.minute = pq.START_MINUTE + 13
        for build in (records.old_manifest, records.out_alone,
                      records.out_together, records.filed):
            self.assertIn(receipts.centre("TRANSFER MANIFEST"), build(player))

    def test_the_shortest_route_to_the_together_ending_is_well_inside_the_clock(self):
        walks = 13  # counted in docs/DESIGN-016.md
        self.assertLess(
            pq.START_MINUTE + walks,
            records.HANDOVER,
            "the best ending has to be reachable",
        )

    def test_a_run_that_takes_every_document_is_also_inside_the_clock(self):
        walks = 19  # the first outside playtest's own route
        self.assertLess(
            pq.START_MINUTE + walks,
            records.HANDOVER,
            "reading everything must not cost the chapter",
        )


class TheScreenAndThePaperAgreeAboutWhereYouAre(unittest.TestCase):
    """The paper is the authority, so a disagreement is the screen's fault.

    The together ending happened in `exit`, so the panel read `YOU ARE IN THE
    MAIN EXIT` beside a receipt about wet grass and the back of the station --
    the one place in the chapter where the two interfaces contradicted each
    other outright.
    """

    def ending(self, scene_id):
        return pq.SCENES[scene_id]

    def test_the_together_ending_is_not_in_the_main_exit(self):
        scene = self.ending("ending_together")
        self.assertNotEqual(scene["place"], "exit")
        said = " ".join(scene["text"]).lower()
        self.assertIn("back of the", said, "the paper says which door")

    def test_the_sign_ending_pays_off_the_first_sheet_of_the_run(self):
        """A player who signs without ever going below has no idea 016 is
        still inside: the paper carried the sting and they never read it.

        What the ending observes is the opening receipt and not 016's note --
        `shelter_01` tells everybody about the footprints and the one that
        drags a thin line, and the note only explains it. So the phrase has
        to be in prose every player gets, which is what this holds.
        """
        payoff = "drags a thin"
        self.assertIn(payoff, " ".join(pq.SCENES["ending_alone"]["text"]))
        opening = pq.SCENES["shelter_01"]
        self.assertIn(
            payoff,
            " ".join(opening["text"]),
            "the words it pays off are in the first receipt of the run",
        )
        self.assertFalse(
            opening.get("text_if"),
            "and in its only version, so every player has them",
        )
        note = "\n".join(pq.paper("note_016", a_player("note_016")))
        self.assertNotIn(payoff, note, "the note explains it, it does not say it")

    def test_the_alone_ending_is_in_the_main_exit_because_its_paper_says_so(self):
        scene = self.ending("ending_alone")
        self.assertEqual(scene["place"], "exit")
        self.assertIn("main exit", " ".join(scene["text"]).lower())

    def test_the_way_out_of_bay_2_is_on_the_map(self):
        """Linked on purpose: a `? ? ?` under `BAY 2` says that door leads
        somewhere, while the player is still standing where they can act on
        it. It does not say the door opens, or who has to be under it."""
        self.assertIn("outside", pq.PLACES["bay2"]["links"])
        player = a_player()
        player.seen = {"shelter", "gate", "desk", "junction", "bay2"}
        drawn = "\n".join(screen.frame(player, pq.PLACES, "bay2", clear=False))
        self.assertIn("? ? ?", drawn)
        self.assertNotIn(
            pq.PLACES["outside"]["name"], drawn, "and it is not named early"
        )

    def test_a_finished_run_stops_claiming_a_goal(self):
        """A goal is state, like the clock and the pockets, and a run that is
        over has none. The panel went on showing the last one it had --
        `GET BOTH OF YOU OUT BY 02:40`, beside the receipt saying they got
        out."""
        player = a_player()
        running = screen.status(player, pq.PLACES, "outside")
        over = screen.status(player, pq.PLACES, "outside", over=True)
        self.assertTrue(any(line.startswith("YOU WANT TO") for line in running))
        self.assertFalse(any(line.startswith("YOU WANT TO") for line in over))
        self.assertTrue(any(line.startswith("YOU ARE IN") for line in over))

    def test_every_ending_scene_is_marked_as_one(self):
        """`over` is passed off `scene["ending"]`, so a fourth ending that
        forgot the key would quietly get a goal line back."""
        endings = {
            scene_id
            for scene_id, scene in pq.SCENES.items()
            if not scene.get("choices") and not scene.get("choices_from")
        }
        for scene_id in endings:
            self.assertTrue(pq.SCENES[scene_id].get("ending"), scene_id)


class TheScreen(unittest.TestCase):
    def test_the_map_draws_only_places_the_player_has_been(self):
        player = a_player()
        player.seen = {"shelter"}
        drawn = "\n".join(
            screen.frame(player, pq.PLACES, "shelter", clear=False)
        )
        self.assertIn("THE SHELTER", drawn)
        self.assertNotIn("BAY 1", drawn)

    def test_the_clock_is_on_the_screen(self):
        player = a_player()
        drawn = "\n".join(screen.frame(player, pq.PLACES, "shelter", clear=False))
        self.assertIn(records.clock(player.minute), drawn)

    def test_a_place_that_opens_onto_several_draws_them_all(self):
        player = a_player()
        player.seen = {"junction", "bay1", "bay2", "bay3"}
        drawn = "\n".join(
            screen.frame(player, pq.PLACES, "junction", clear=False)
        )
        for name in ("BAY 1", "BAY 2", "BAY 3"):
            self.assertIn(name, drawn)

    def test_a_place_next_to_one_you_have_seen_is_drawn_as_unknown(self):
        player = a_player()
        player.seen = {"junction"}
        drawn = "\n".join(
            screen.frame(player, pq.PLACES, "junction", clear=False)
        )
        self.assertIn(screen.UNSEEN, drawn)
        self.assertNotIn("BAY 1", drawn)

    def test_the_player_is_marked_where_they_are(self):
        player = a_player()
        player.seen = {"shelter", "gate"}
        drawn = "\n".join(screen.frame(player, pq.PLACES, "gate", clear=False))
        self.assertIn(">THE GLASS GATE<", drawn)

    def test_the_story_is_not_on_the_screen(self):
        player = a_player()
        drawn = "\n".join(screen.frame(player, pq.PLACES, "shelter", clear=False))
        for line in pq.SCENES[pq.START]["text"]:
            if line.strip():
                self.assertNotIn(line.strip(), drawn)


class ThePaperDoesNotContradictWhatJustHappened(unittest.TestCase):
    """Two faults found by a design pass that replayed the routes instead of
    reading them, 2026-12-02. One of them a player can walk into.

    The station's two announcements are written in advance and fire on the
    clock, so one can come due after the thing it reports has been settled.
    Signing at the terminal brings a door down and opens the main exit, and
    both of those are on the receipt in the player's hand; the departure desk
    then printed AWAITING WITNESS and NO DOOR HAS MOVED one minute later.
    Nothing was wrong with either sheet. What was missing was the question of
    whether the first one was still true when its minute came.
    """

    @classmethod
    def setUpClass(cls):
        cls._pacing = hardware.SECONDS_PER_LINE, hardware.SECONDS_OF_LATENCY
        hardware.SECONDS_PER_LINE = hardware.SECONDS_OF_LATENCY = 0

    @classmethod
    def tearDownClass(cls):
        hardware.SECONDS_PER_LINE, hardware.SECONDS_OF_LATENCY = cls._pacing

    run_with = PlayedEndToEnd.run_with
    TITLE = PlayedEndToEnd.TITLE

    def test_the_desk_stops_asking_for_a_witness_once_one_has_signed(self):
        """Sign at the terminal and walk out, which crosses 02:14 signed."""
        printed, _ = self.run_with(
            *PlayedEndToEnd.OPENING, "D", "A", "A", "C",
        )
        self.assertIn("YOU SIGN", printed)
        self.assertNotIn("AWAITING WITNESS", printed)
        self.assertNotIn("NO DOOR HAS MOVED", printed)

    def test_it_still_asks_of_a_player_who_has_signed_nothing(self):
        """The other half, and what keeps the fix from being a deletion: the
        announcement is the proof that the clock is live — a time goes past
        and paper comes out with nobody having touched anything — so a player
        who walks past the terminal has to still get it."""
        printed, _ = self.run_with(
            *PlayedEndToEnd.OPENING,
            *PlayedEndToEnd.TO_THE_GRILLE,
            *PlayedEndToEnd.DISPUTE,
        )
        self.assertIn("AWAITING WITNESS", printed)

    def test_a_witness_slip_says_the_minute_it_was_signed(self):
        """Reachable in play, by a route that was missed when this was first
        written down as latent.

        Signing looked like a one-way door, because `signed_01` leads only to
        `disputed_01` or an ending. It is not: `disputed_01` goes down for
        016, and a player who has not yet told 016 anything arrives at
        `release_empty`, which opens into `BAY 2`, which goes back up to the
        junction and from there to the reprint desk. Signed at 02:14, bought
        again at 02:20, the slip came back saying 02:20.

        The record read the clock at the moment it was typeset rather than
        the moment it reports, and a document that describes an act and dates
        it *now* is the one kind of paper this chapter cannot afford, the
        whole of it being a disagreement between two dated sheets. The minute
        an act happened is kept on the player now, against every later sheet
        that has to report one.
        """
        player = a_player("signed")
        player.when["signed"] = records.LEAVES_016        # signed then
        player.minute = records.LEAVES_016 + 6            # asked for now
        printed = " ".join(str(line) for line in records.witness(player))
        self.assertIn(records.clock(records.LEAVES_016), printed)
        self.assertNotIn(records.clock(player.minute), printed)


class TheGameStartsWithNobodyAtTheKeyboard(unittest.TestCase):
    """On the Pi the game is started by the machine, not by a person.

    Nothing in a browser-driven run reads the keyboard: the choices come back
    through the screen's own queue. One line did. Finding the port already
    held, the program stopped to ask whether to take it over, and asked it of
    a keyboard that, under systemd, is not there - so it raised EOFError and
    died before the screen was ever served. The failure only appears on the
    machine nobody is sitting at, which is the machine the piece runs on.
    """

    def setUp(self):
        import web
        self.web = web

    @contextlib.contextmanager
    def _a_held_port(self, stdin):
        """The port is held by another run of this same game."""
        web = self.web
        was = web._taken, web._answers, sys.stdin, urllib.request.urlopen
        freed = []                                # taking it over frees it
        web._taken = lambda port: not freed
        web._answers = lambda port: True
        web.sys.stdin = stdin
        urllib.request.urlopen = lambda *a, **k: freed.append(True) or io.BytesIO(b"")
        try:
            yield
        finally:
            web._taken, web._answers, web.sys.stdin = was[0], was[1], was[2]
            urllib.request.urlopen = was[3]

    def test_a_held_port_is_taken_over_when_no_one_can_be_asked(self):
        """Started by the machine: take it, and keep the usual port.

        Stepping aside to the next port up would be worse than it sounds.
        The address is printed on the wall beside the printer and encoded in
        the code visitors scan; a run that quietly moves to 8014 leaves every
        copy of that address wrong, with nothing on the screen to say so.
        """
        with self._a_held_port(stdin=None):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(self.web._free_port(), self.web.PORT)

    def test_a_closed_pipe_counts_as_nobody_too(self):
        """systemd gives the service a stdin that is real but not a terminal."""
        with self._a_held_port(stdin=io.StringIO("")):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(self.web._free_port(), self.web.PORT)

    def test_a_person_at_a_terminal_is_still_asked(self):
        """The question was worth asking when there is someone to ask.

        Answering no still leaves the running game alone, which is the whole
        point of having asked.
        """
        said_no = io.StringIO("n\n")
        said_no.isatty = lambda: True
        with self._a_held_port(stdin=said_no):
            with redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit):
                    self.web._free_port()


class PaperInAFileMeansNotTheRealPrinter(unittest.TestCase):
    """Beside an attached printer, the tests must still not drive it.

    ThermalPrinter does not fail where get_hardware can catch it. Building one
    succeeds, and the USB interface is claimed at the first write -- inside a
    run, outside the try. With the service holding the printer that surfaced
    on the Pi as twenty-three end-to-end tests erroring on Resource busy,
    having passed on a laptop with nothing plugged in.
    """

    def test_the_real_printer_is_not_even_tried(self):
        tried = []

        class WouldWork:
            is_paper = True

            def __init__(self):
                tried.append(True)

        was = hardware.ThermalPrinter, os.environ.get("POCKETQUEST_PAPER")
        try:
            hardware.ThermalPrinter = WouldWork
            os.environ["POCKETQUEST_PAPER"] = "/dev/null"
            printer, _ = hardware.get_hardware()
        finally:
            hardware.ThermalPrinter = was[0]
            if was[1] is None:
                os.environ.pop("POCKETQUEST_PAPER", None)
            else:
                os.environ["POCKETQUEST_PAPER"] = was[1]

        self.assertEqual(tried, [], "the real printer was constructed anyway")
        self.assertIsInstance(printer, hardware.TerminalPrinter)

    def test_without_it_the_real_printer_is_still_preferred(self):
        class WouldWork:
            is_paper = True

        was = hardware.ThermalPrinter, os.environ.get("POCKETQUEST_PAPER")
        try:
            hardware.ThermalPrinter = WouldWork
            os.environ.pop("POCKETQUEST_PAPER", None)
            printer, _ = hardware.get_hardware()
        finally:
            hardware.ThermalPrinter = was[0]
            if was[1] is not None:
                os.environ["POCKETQUEST_PAPER"] = was[1]

        self.assertIsInstance(
            printer, WouldWork, "a printer on the desk is still the point"
        )


def _a_port_nobody_is_on():
    """A free port, found by letting the OS pick one and giving it back.

    Tests must never go near 8013. web._free_port() treats an answer there as
    a game to take over, and with no tty it does so without asking -- so a
    test suite run on the Pi stops the Pi. That happened once, from
    setup-pi.sh, which runs the tests at the end of every install.
    """
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class WhereToLookIsOnPaper(unittest.TestCase):
    """The address of the screen has to survive having no terminal.

    Started by systemd there is no tty, python buffers stdout, and the two
    print() lines that announce the address reach nobody -- not even the
    journal. Reading it back would need ssh, which needs the address. The
    printer is the way out of that circle, and it is also the only part of
    the machine certain to be in the room.
    """

    def test_the_address_is_on_the_card_unbroken(self):
        address = "http://192.168.1.161:8013"
        lines = receipts.screen_card(address)
        self.assertIn(
            address,
            lines,
            "the address has to be one whole line: a player types it into a "
            "phone, and a URL broken across two lines cannot be typed",
        )

    def test_a_long_address_still_fits_the_paper(self):
        # School networks hand out longer addresses than a home router does,
        # and 58mm paper is 32 characters wide whatever is on it.
        address = "http://10.243.157.201:8013"
        for line in receipts.screen_card(address):
            self.assertLessEqual(
                len(line),
                receipts.WIDTH,
                f"{line!r} is wider than the paper",
            )

    def test_the_browser_keeps_the_address_it_announced(self):
        import web

        was = web.BIND, web._lan_address
        browser = None
        try:
            web.BIND = "0.0.0.0"
            web._lan_address = lambda: "10.0.0.7"
            web._free_port = lambda: _a_port_nobody_is_on()
            with redirect_stdout(io.StringIO()):
                browser = web.Browser()
            self.assertEqual(browser.address, f"http://10.0.0.7:{browser.port}")
        finally:
            if browser is not None:
                browser._server.shutdown()
                browser._server.server_close()
            web.BIND, web._lan_address = was

    def test_a_browser_on_the_loopback_alone_has_no_address(self):
        # Without POCKETQUEST_SCREEN_HOST the page is reachable only from the
        # Pi itself. There is no address for anyone else to type, and putting
        # 127.0.0.1 on paper would be worse than printing nothing.
        import web

        was = web.BIND
        browser = None
        try:
            web.BIND = web.HOST
            web._free_port = lambda: _a_port_nobody_is_on()
            with redirect_stdout(io.StringIO()):
                browser = web.Browser()
            self.assertIsNone(browser.address)
        finally:
            if browser is not None:
                browser._server.shutdown()
                browser._server.server_close()
            web.BIND = was

    def setUp(self):
        # Patched here rather than in each test so that no route out of a
        # test -- including an assertion failing early -- can leave the real
        # _free_port in place for the next one.
        import web

        self.web = web
        self._saved = (web.BIND, web._lan_address, web._free_port)
        web._free_port = _a_port_nobody_is_on

    def tearDown(self):
        self.web.BIND, self.web._lan_address, self.web._free_port = self._saved

    def test_the_card_names_the_wifi_to_join_first(self):
        """When the Pi is the network, joining it comes before opening it.

        A phone that opens the address before joining POCKETQUEST gets
        nothing, so the order on the paper is the order of the actions.
        """
        lines = receipts.screen_card("http://10.42.0.1:8013", "POCKETQUEST")
        text = [l for l in lines if l.strip()]
        where_wifi = next(i for i, l in enumerate(text) if "POCKETQUEST" in l)
        where_addr = next(i for i, l in enumerate(text) if "10.42.0.1" in l)
        self.assertLess(
            where_wifi,
            where_addr,
            "the network to join has to be above the address to open",
        )
        for line in lines:
            self.assertLessEqual(len(line), receipts.WIDTH, repr(line))

    def test_an_explicit_address_overrides_the_guess(self):
        """In access-point mode there is no route to guess from."""
        import web

        was = web.BIND, web._lan_address, os.environ.get(
            "POCKETQUEST_SCREEN_ADDRESS"
        )
        browser = None
        try:
            web.BIND = "0.0.0.0"
            web._lan_address = lambda: None  # the route trick finds nothing
            web._free_port = lambda: _a_port_nobody_is_on()
            os.environ["POCKETQUEST_SCREEN_ADDRESS"] = "http://10.42.0.1:8013"
            with redirect_stdout(io.StringIO()):
                browser = web.Browser()
            self.assertEqual(browser.address, "http://10.42.0.1:8013")
        finally:
            if browser is not None:
                browser._server.shutdown()
                browser._server.server_close()
            web.BIND, web._lan_address = was[0], was[1]
            if was[2] is None:
                os.environ.pop("POCKETQUEST_SCREEN_ADDRESS", None)
            else:
                os.environ["POCKETQUEST_SCREEN_ADDRESS"] = was[2]

    def test_a_machine_with_no_network_says_so_on_paper(self):
        lines = receipts.screen_card(None)
        joined = " ".join(lines)
        self.assertIn("NO NETWORK", joined)
        self.assertNotIn(
            "http",
            joined.lower(),
            "there is no address, so nothing may look like one",
        )
        for line in lines:
            self.assertLessEqual(len(line), receipts.WIDTH, repr(line))

    def test_play_prints_the_no_network_card_rather_than_nothing(self):
        """The silent version of this failure is the expensive one.

        Without a network the game still comes up and still prints the
        welcome card. The only symptom is a page nobody can find, which at a
        showcase reads as the whole project not working.
        """
        printed = []
        codes = []

        class Stop(Exception):
            pass

        # The title screen asks twice -- a language, then BEGIN -- before the
        # chapter starts, so the fake answers those two and stops on the next.
        asked = []

        class FakePrinter:
            is_paper = True

            def paper_out(self):
                return False

            def print_lines(self, lines, code=None):
                printed.append(lines)
                codes.append(code)
                return 0

        class FakeBrowser:
            address = None  # opened to the network, but on none

            def printing(self, label, seconds):
                pass

            def titled(self, lines):
                pass

            def choose(self, labels, letters=None, say=None):
                asked.append(labels)
                if len(asked) <= 2:
                    return 0
                raise Stop

        was = pq.hardware.get_hardware, pq.get_screen
        try:
            pq.hardware.get_hardware = lambda: (FakePrinter(), None)
            pq.get_screen = lambda keys, clear: FakeBrowser()
            with self.assertRaises(Stop):
                pq.play()
        finally:
            pq.hardware.get_hardware, pq.get_screen = was

        self.assertIn("NO NETWORK", " ".join(printed[0]))
        self.assertIsNone(
            codes[0],
            "there is no address, so there is nothing to put in a square",
        )

    def test_paper_in_a_file_writes_the_code_out_in_words(self):
        """A laptop run has to show what the square would have held."""
        roll = tempfile.NamedTemporaryFile("r+", suffix=".txt", delete=False)
        roll.close()
        was = os.environ.get("POCKETQUEST_PAPER")
        try:
            os.environ["POCKETQUEST_PAPER"] = roll.name
            printer = hardware.TerminalPrinter()
            printer.print_lines(["SOME CARD"], code="http://10.0.0.7:8013")
            with open(roll.name) as paper:
                written = paper.read()
        finally:
            if was is None:
                os.environ.pop("POCKETQUEST_PAPER", None)
            else:
                os.environ["POCKETQUEST_PAPER"] = was
            os.unlink(roll.name)
        self.assertIn("http://10.0.0.7:8013", written)

    def test_a_printer_that_cannot_draw_one_still_finishes_the_receipt(self):
        """The square is a convenience; the address above it is the point."""

        class NoQr:
            def __init__(self):
                self.written = []

            def hw(self, _):
                pass

            def set(self, **kw):
                pass

            def text(self, t):
                self.written.append(t)

            def qr(self, *a, **kw):
                raise RuntimeError("this unit has no idea what that is")

            def cut(self):
                pass

        printer = hardware.ThermalPrinter.__new__(hardware.ThermalPrinter)
        printer._device = NoQr()
        printer.print_lines(["WHERE TO LOOK"], code="http://10.0.0.7:8013")
        self.assertIn(
            "WHERE TO LOOK\n",
            printer._device.written,
            "a printer with no QR support must not take the receipt with it",
        )

    def test_a_terminal_screen_prints_no_card_at_all(self):
        """A terminal has no address attribute, and nothing to say about one."""
        printed = []
        codes = []

        class Stop(Exception):
            pass

        # The title screen asks twice -- a language, then BEGIN -- before the
        # chapter starts, so the fake answers those two and stops on the next.
        asked = []

        class FakePrinter:
            is_paper = True

            def paper_out(self):
                return False

            def print_lines(self, lines, code=None):
                printed.append(lines)
                codes.append(code)
                return 0

        class FakeTerminal:  # deliberately no address attribute
            def printing(self, label, seconds):
                pass

            def titled(self, lines):
                pass

            def choose(self, labels, letters=None, say=None):
                asked.append(labels)
                if len(asked) <= 2:
                    return 0
                raise Stop

        was = pq.hardware.get_hardware, pq.get_screen
        try:
            pq.hardware.get_hardware = lambda: (FakePrinter(), None)
            pq.get_screen = lambda keys, clear: FakeTerminal()
            with self.assertRaises(Stop):
                pq.play()
        finally:
            pq.hardware.get_hardware, pq.get_screen = was

        # The welcome card itself contains the words THE SCREEN, so the test
        # is that the first thing off the roll IS the welcome card -- nothing
        # was printed in front of it.
        self.assertIn("POCKET QUEST", " ".join(printed[0]))
        self.assertNotIn("NO NETWORK", " ".join(printed[0]))

    def test_play_prints_where_to_look_before_the_story(self):
        """The order is the point: the address is useless after the fact."""
        printed = []
        codes = []

        class Stop(Exception):
            pass

        # The title screen asks twice -- a language, then BEGIN -- before the
        # chapter starts, so the fake answers those two and stops on the next.
        asked = []

        class FakePrinter:
            is_paper = True

            def paper_out(self):
                return False

            def print_lines(self, lines, code=None):
                printed.append(lines)
                codes.append(code)
                return 0

        class FakeBrowser:
            address = "http://10.0.0.7:8013"

            def printing(self, label, seconds):
                pass

            def titled(self, lines):
                pass

            def choose(self, labels, letters=None, say=None):
                asked.append(labels)
                if len(asked) <= 2:
                    return 0
                raise Stop  # stop the run once the first card is out

        was = pq.hardware.get_hardware, pq.get_screen
        try:
            pq.hardware.get_hardware = lambda: (FakePrinter(), None)
            pq.get_screen = lambda keys, clear: FakeBrowser()
            with self.assertRaises(Stop):
                pq.play()
        finally:
            pq.hardware.get_hardware, pq.get_screen = was

        self.assertGreaterEqual(len(printed), 2, "nothing was printed first")
        self.assertIn(
            "http://10.0.0.7:8013",
            printed[0],
            "the first thing off the roll has to be where to look; the "
            "welcome card tells a player to read paper they cannot act on "
            "until they have found the screen",
        )
        self.assertEqual(
            codes[0],
            "http://10.0.0.7:8013",
            "the address is the one thing that changes with the room, so it "
            "is the one worth not making a visitor type",
        )


class ThePaperSpentOnEachSheetIsMeasured(unittest.TestCase):
    """What comes out after the last line, and why it is one number.

    The rule here, in prose, is: *the printer is fed once per sheet, by the
    distance to the tear bar, and nothing else.* That was true of the old code
    only by accident -- it fed three lines and then called `cut()`, which feeds
    six more of its own before sending a cut command this unit cannot obey. The
    waste was invisible because it was inside somebody else's function, so it
    gets a test rather than a comment.
    """

    class Device:
        """A printer that records what it was told and has no cutter."""

        def __init__(self):
            self.written = []

        def hw(self, _):
            pass

        def set(self, **kw):
            pass

        def text(self, t):
            self.written.append(t)

        def qr(self, *a, **kw):
            pass

        def cut(self, *a, **kw):
            raise AssertionError(
                "cut() feeds six lines before a cut this unit cannot make; "
                "the paper it spends is a fifth of the roll"
            )

    def a_printer(self):
        printer = hardware.ThermalPrinter.__new__(hardware.ThermalPrinter)
        printer._device = self.Device()
        return printer

    def test_the_wait_counts_the_feed_from_the_constant_that_prints_it(self):
        """`SECONDS_OF_FEED = 0.8` stood for the end of a receipt, and the end
        of a receipt is now `TEAR_FEED` lines. Two numbers for one quantity is
        how 0.8 came to be waiting for 0.14 seconds of paper: nothing made
        them move together. This is what makes them move together."""
        was = hardware.TEAR_FEED
        try:
            hardware.TEAR_FEED = 3
            short = hardware.seconds_for(["ONE"] * 10)
            hardware.TEAR_FEED = 13
            longer = hardware.seconds_for(["ONE"] * 10)
        finally:
            hardware.TEAR_FEED = was
        self.assertAlmostEqual(
            longer - short, 10 * hardware.SECONDS_PER_LINE, places=6,
            msg="ten more lines of feed have to cost ten lines of waiting",
        )

    def test_the_wait_is_the_lines_plus_the_feed_plus_the_latency(self):
        self.assertAlmostEqual(
            hardware.seconds_for(["ONE"] * 20),
            hardware.SECONDS_OF_LATENCY
            + hardware.SECONDS_PER_LINE * (20 + hardware.TEAR_FEED),
            places=6,
        )

    def test_a_receipts_wait_is_under_a_second_and_a_half(self):
        """The showcase test, and the reason the measurement was worth doing.
        A typical receipt is about twenty lines; a player standing there is
        being asked to wait this long before the menu comes back, and the
        guessed numbers made it 2.2 seconds."""
        self.assertLess(hardware.seconds_for(["ONE"] * 20), 1.5)

    def test_the_feed_after_a_receipt_is_exactly_the_tear_distance(self):
        # The last write, not the end of the joined string: a receipt's own
        # last line ends in a newline too, and counting that as feed is how
        # the first draft of this test talked itself into an off-by-one.
        printer = self.a_printer()
        printer.print_lines(["ONE LINE"])
        self.assertEqual(
            printer._device.written[-1],
            "\n" * hardware.TEAR_FEED,
            "a sheet should feed by the measured head-to-tear-bar distance "
            "and not a line more; every extra line is paid once per sheet",
        )

    def test_the_feed_is_the_same_when_there_is_a_code(self):
        """The QR is an image, and an image does not change where the bar is."""
        printer = self.a_printer()
        printer.print_lines(["ONE LINE"], code="http://10.0.0.7:8013")
        self.assertEqual(
            printer._device.written[-1], "\n" * hardware.TEAR_FEED
        )

    def test_a_receipt_feeds_once_and_once_only(self):
        """Two feeds in a row is how 3 + 6 hid: each looked reasonable alone."""
        printer = self.a_printer()
        printer.print_lines(["ONE LINE"])
        blank_only = [w for w in printer._device.written if not w.strip()]
        self.assertEqual(
            len(blank_only),
            1,
            f"fed more than once: {blank_only!r}",
        )

    def test_the_tear_distance_can_be_set_without_editing_the_code(self):
        """It is a property of the housing, so it belongs in the environment.

        A second printer, or this one in a different case, needs a different
        number, and the person holding it is not always the person who can
        edit a file.
        """
        import importlib

        was = os.environ.get("POCKETQUEST_TEAR_FEED")
        try:
            os.environ["POCKETQUEST_TEAR_FEED"] = "4"
            importlib.reload(hardware)
            self.assertEqual(hardware.TEAR_FEED, 4)
        finally:
            if was is None:
                os.environ.pop("POCKETQUEST_TEAR_FEED", None)
            else:
                os.environ["POCKETQUEST_TEAR_FEED"] = was
            importlib.reload(hardware)


class TellingTheJunctionWhichOrderHappened(unittest.TestCase):
    """B1. The deduction gets an input, a sheet, and a consequence.

    Act two is about reconciling two sheets; act three is about witnessing.
    Until this existed the two were unconnected: a player worked out which
    order happened and the only thing that changed was which door they
    guessed. The reasoning had nowhere to go.

    Now it has somewhere to go, and what comes out is the first thing in the
    chapter the player signs -- and it is true. The second thing they are
    asked to sign, upstairs, is not. That the honest one comes first is the
    whole reason this sheet is worth printing.

    Guessable in three tries, and that is accepted: the player taking three
    tries is not the guesser, who uses the keypad and never presses this. It
    is the reader who struggled.
    """

    def the_choice(self):
        for choice in pq.SCENES["junction_01"]["choices"]:
            if choice.get("take") == "reconciled":
                return choice
        self.fail("the junction does not offer it")

    def sheet(self, player=None):
        return records.junction_reconciled(player or a_player())

    def said(self, lines):
        return " ".join(line.strip() for line in lines if line.strip())

    def test_it_is_offered_at_the_junction_and_nowhere_else(self):
        rooms = [
            scene_id
            for scene_id, scene in pq.SCENES.items()
            for choice in scene.get("choices", ())
            if choice.get("take") == "reconciled"
        ]
        self.assertEqual(rooms, ["junction_01"])

    def test_it_is_offered_to_everybody_and_is_last_on_the_menu(self):
        """Both halves are engine facts, not taste.

        A scene's menu is settled on the way in, so gating this on holding
        the junction sheet would hide it until the player had left and come
        back. And appending it means no existing letter moves, so every
        scripted route in this file still plays.
        """
        for held in ([], ["junction_sheet"]):
            offered = pq.available_choices(pq.SCENES["junction_01"], a_player(*held))
            self.assertEqual(
                offered[-1]["label"],
                "TELL THE JUNCTION WHICH ORDER HAPPENED",
                [c["label"] for c in offered],
            )

    def test_it_goes_away_once_the_station_has_been_told(self):
        """Like every other `take` in the chapter: the sheet exists, so the
        offer to make it does not. It is the one condition this choice may
        carry, because it cannot come true while the player is standing here
        -- pressing it is what makes it true, and that ends the visit."""
        offered = [
            choice["label"] for choice in pq.available_choices(
                pq.SCENES["junction_01"], a_player("reconciled")
            )
        ]
        self.assertNotIn("TELL THE JUNCTION WHICH ORDER HAPPENED", offered)

    def test_the_answer_is_the_one_minute_two_sheets_agree_on(self):
        """Not a literal. The whole of act two is that one minute is printed
        twice -- once as an order and once as an event -- and this question
        asks for exactly that minute, so if the chapter's times ever move the
        question moves with them."""
        asks = self.the_choice()["asks"]
        self.assertEqual(len(asks), 1)
        self.assertEqual(asks[0]["answer"], records.clock(records.CROSSED_016))

    def test_the_sheet_repeats_all_three_orders_in_the_same_words(self):
        """The player should be able to lay this beside the junction's own
        sheet and see that only the bottom is new. A reworded line would make
        it a second document to compare rather than the first one answered."""
        orders = [
            line for line in records.junction_log(a_player())
            if "TO BAY" in line
        ]
        self.assertEqual(len(orders), 3)
        for order in orders:
            self.assertIn(order, self.sheet())

    def test_exactly_one_order_is_marked_as_seen_and_it_is_the_answer(self):
        said = self.said(self.sheet())
        seen = records.clock(records.CROSSED_016)
        self.assertIn(f"A DOOR SAW {seen}.", said)
        self.assertIn("NO DOOR SAW THE OTHER TWO.", said)
        for other in (records.PLAN_016, records.PLAN_017):
            self.assertNotIn(
                f"A DOOR SAW {records.clock(other)}", said,
                "two lines marked as seen is no deduction at all",
            )

    def test_the_witness_box_is_filled_in_with_the_players_number(self):
        """And it is the only box in the station that is.

        The departure desk prints `WITNESS  ____` and waits for a signature
        on something that did not happen. This prints `WITNESS  017` on
        something that did. The two rows are the chapter, and a player who
        has filled the honest one in reads the blank one differently.
        """
        player = a_player()
        row = f"  WITNESS  {player.number}"
        self.assertIn(row, self.sheet(player))
        elsewhere = [
            build.__name__
            for _, build in records.ALL
            if build is not records.junction_reconciled
            and row in build(player)
        ]
        self.assertEqual(elsewhere, [])

    def test_the_bottom_of_the_sheet_still_says_which_kind_it_is(self):
        """It carries the arranged mark unchanged, because every line on it is
        still an order. What it adds is that *one* of them happened -- which
        is not the happened mark, and must not be: that mark claims every line
        on a sheet did, and here it would be false of two lines out of three.
        """
        marks = EachSheetSaysWhichKindOfPaperItIs
        blocks = marks().blocks(records.junction_reconciled)
        self.assertTrue(blocks[-1].startswith(marks.ARRANGED), blocks[-1])
        self.assertIn("ONE LINE OF IT HAPPENED.", blocks[-1])
        self.assertNotIn(marks.HAPPENED, blocks[-1])

    def test_it_does_not_sign_itself_with_the_run(self):
        """`WITNESS 017` is the station naming who told it something. The
        `PLAYER 017 NAME` footer is the run's own signature and no station
        record may carry it."""
        player = a_player()
        self.assertNotIn(
            receipts.signature(player), self.said(self.sheet(player))
        )


class TheLastSheetSaysWhatYouDid(unittest.TestCase):
    """B2. The ending is a document, and a document has boxes.

    The fault it fixes is the one two playtesters in a row walked away with:
    they finished the chapter and could not say what they had just done. The
    last receipt said what happened and never what it was instead of.

    No new state. Every box is read off a flag or a piece of paper already in
    the player's hands, which is also why it cannot drift out of step with the
    run: there is nothing to keep in step.
    """

    ENDINGS = (records.out_alone, records.out_together, records.filed)

    def a_run(self, *flags, papers=()):
        player = a_player(*papers)
        player.flags.update(flags)
        player.minute = pq.START_MINUTE + 13
        return player

    def said(self, lines):
        return " ".join(line.strip() for line in lines if line.strip())

    def test_every_ending_carries_both_shifts(self):
        """`LAST SHIFT.` was readable only under the schedule in BAY 1, which
        the reader's route never visits, so the one line in the chapter saying
        this has happened before was optional."""
        for build in self.ENDINGS:
            lines = build(self.a_run())
            self.assertIn("LAST SHIFT.", lines, build.__name__)
            self.assertIn("THIS SHIFT.", lines, build.__name__)
            self.assertLess(
                lines.index("LAST SHIFT."),
                lines.index("THIS SHIFT."),
                f"{build.__name__}: the echo reads the wrong way round",
            )

    def test_last_shift_is_word_for_word_the_sheet_in_bay_one(self):
        """It is the same document, so it may not be a retelling of it. A
        player who took the old manifest should be able to hold the two side
        by side and see one row changed."""
        old = records.old_manifest(self.a_run())
        for row in ("  ITEM 014      LEFT ALONE", "  WITNESSED BY  ITEM 015"):
            self.assertIn(row, old)
            for build in self.ENDINGS:
                self.assertIn(row, build(self.a_run()), build.__name__)

    def test_last_shift_says_the_witness_stayed(self):
        """Q3, on the sheet rather than in a design document.

        The two rows sit directly above the player's own, in the same
        columns, and the parallel is the whole danger: read as a table alone
        it says *015 did what you are doing*, and what 015 did was not leave.
        The sentence is the BAY 1 sheet's, word for word, because a player
        may be holding both.
        """
        bay1 = " ".join(records.old_manifest(self.a_run()))
        self.assertIn("ONE WENT OUT. THE WITNESS DID NOT.", bay1)
        for build in self.ENDINGS:
            said = self.said(build(self.a_run()))
            self.assertIn(
                "ONE WENT OUT. THE WITNESS DID NOT.", said, build.__name__
            )
            self.assertLess(
                said.index("ONE WENT OUT."),
                said.index("THIS SHIFT."),
                f"{build.__name__}: it belongs to last shift, not this one",
            )

    def test_the_three_boxes_are_on_all_three_endings(self):
        for build in self.ENDINGS:
            said = self.said(build(self.a_run()))
            for box in ("DEPARTURE WITNESSED", "DEPARTURE DISPUTED",
                        "RECORD CORRECTED"):
                self.assertIn(box, said, build.__name__)

    def test_the_boxes_answer_off_the_run(self):
        cases = [
            # flags,                           papers,  witnessed,   disputed
            ((),                               (),      "NO",        "NO"),
            (("signed",),                      (),      "YES",       "NO"),
            # Pressed DISPUTE IT, off the gate slip and the lock receipt.
            (("released", "disputed"),         (),      "NO",        "YES"),
            # Signed, then came back and took it back. The station has a word
            # for that and it is not a second NO -- and it is not disputing
            # the record either: that box was YES here until 2026-12-05, for
            # a player who had never pressed the button it names.
            (("signed", "released"),           (),      "WITHDRAWN",  "NO"),
        ]
        for flags, papers, witnessed, disputed in cases:
            said = self.said(records.out_alone(self.a_run(*flags, papers=papers)))
            self.assertIn(f"DEPARTURE WITNESSED  {witnessed}", said, flags)
            self.assertIn(f"DEPARTURE DISPUTED   {disputed}", said, flags)

    def test_the_together_sheet_does_not_say_you_refused_to_sign_if_you_signed(self):
        """The take-back route, which the sentence was written without.

        `WOULD NOT SIGN ANOTHER` was printed for every reader who came out
        together, and one of them signed first: the witness slip in their
        hand says CONFIRMED and WITHDRAWN, and this sheet called them
        somebody who would not sign.
        """
        refused = self.said(records.out_together(self.a_run(papers=["reconciled"])))
        self.assertIn("WOULD NOT SIGN ANOTHER", refused)

        withdrew = self.said(
            records.out_together(
                self.a_run("signed", "released", papers=["reconciled"])
            )
        )
        self.assertNotIn("WOULD NOT SIGN", withdrew)
        self.assertIn("SIGNED ANOTHER, AND TOOK IT BACK", withdrew)

    def test_record_corrected_is_yes_only_for_somebody_holding_the_sheet(self):
        """The one box B1 can tick, and the only place in the chapter where
        having done the reading is written down."""
        for build in self.ENDINGS:
            without = self.said(build(self.a_run()))
            self.assertIn("RECORD CORRECTED     NO", without, build.__name__)
            with_it = self.said(build(self.a_run(papers=["reconciled"])))
            self.assertIn("RECORD CORRECTED     YES", with_it, build.__name__)

    def test_the_sentence_is_only_for_a_player_who_corrected_something(self):
        """A guesser gets the boxes and no sentence, which is right: there is
        nothing to say to somebody the station never heard from."""
        signed = ("signed",)
        self.assertNotIn(
            "CORRECTED ONE RECORD",
            self.said(records.out_alone(self.a_run(*signed))),
        )
        self.assertIn(
            "CORRECTED ONE RECORD AND SIGNED ANOTHER.",
            self.said(records.out_alone(self.a_run(*signed, papers=["reconciled"]))),
        )
        self.assertIn(
            "CORRECTED ONE RECORD AND WOULD NOT SIGN ANOTHER.",
            self.said(records.out_together(
                self.a_run("released", papers=["reconciled"])
            )),
        )

    def test_the_filed_ending_adds_no_sentence_of_its_own(self):
        """`NOTHING INSIDE.` is the sting of that ending and the boxes above
        already say what was and was not done. A line between the two reads as
        the station commenting, and this is the one ending it has nothing to
        say about."""
        said = self.said(records.filed(self.a_run(papers=["reconciled"])))
        self.assertIn("RECORD CORRECTED     YES", said)
        self.assertNotIn("CORRECTED ONE RECORD", said)
        self.assertTrue(said.rstrip("= ").endswith("NOTHING INSIDE."), said)

    def test_the_boxes_did_not_disturb_the_columns_above_them(self):
        """`DEPARTURE WITNESSED` is seven characters wider than anything that
        was in that block before, and `receipts.record` lines columns up
        within a block. A blank line between them is the whole mechanism, and
        the exact spacing of these rows is asserted character for character by
        the end-to-end tests, so it gets its own test here rather than failing
        a hundred lines away as a mystery."""
        player = self.a_run()
        player.minute = records.HANDOVER
        self.assertIn("  WITNESSED BY  017", records.out_alone(player))
        self.assertIn("  ITEM 016  OUT  02:40", records.out_together(player))
        self.assertIn("  WITNESSED BY        ____", records.filed(player))

    def test_every_line_of_every_ending_still_fits_the_paper(self):
        """`WITHDRAWN` is the longest answer and lands on the longest row:
        `  DEPARTURE WITNESSED  WITHDRAWN` is exactly 32 characters."""
        for build in self.ENDINGS:
            for flags in ((), ("signed",), ("released",), ("signed", "released")):
                for papers in ((), ("reconciled",)):
                    player = self.a_run(*flags, papers=papers)
                    for line in build(player):
                        self.assertLessEqual(
                            len(line), receipts.WIDTH,
                            f"{build.__name__} {flags} {papers}: {line!r}",
                        )

    def test_the_souvenir_count_says_how_many_there_were(self):
        player = self.a_run(papers=["reconciled"])
        footer = [
            line for line in receipts.ending(
                pq.SCENES["ending_alone"], player, of=len(pq.PAPERS)
            )
            if line.startswith("PAPERS")
        ]
        self.assertEqual(footer, [f"PAPERS   01 OF {len(pq.PAPERS):02d}"])


class TheRunIsAShiftAndNotAChapterNumber(unittest.TestCase):
    """Q2. The number is gone from the paper; the title stays.

    `CHAPTER 01` was doing two wrong things at once. It promised a chapter 02
    that does not exist and is not planned. And it sat on the first sheet of
    the run, above a manifest headed `THIS SHIFT.` with `LAST SHIFT.` printed
    directly above *that* -- so the paper called this the first and then said
    it was not. A player checks that once, finds it wrong, and stops trusting
    the paper, which in this game is the whole interface.

    Said aloud: it is one shift, the station has had others, and the next one
    is not built. `END OF THE SHIFT` is the station's own unit, and the one
    the last sheet of every run already counts in.

    "Chapter one is shift one" was the other proposal. The shift framing is
    right and the arithmetic is not: there was a last shift, so this is not
    the first.
    """

    def test_nothing_a_player_reads_says_chapter(self):
        said = [
            (where, line)
            for where, line in everything_printed()
            if "CHAPTER" in line.upper()
        ]
        self.assertEqual(said, [])

    def test_the_first_sheet_is_the_title_and_nothing_above_it(self):
        self.assertEqual(pq.SCENES[pq.START]["title"], "THE LOST SIGNAL")

    def test_every_ending_closes_the_shift_in_the_stations_own_word(self):
        """Three endings and one conditional variant, and the line has to be
        on all of them: it is the only thing in the game that says the run is
        over, and a run that just stops is a run a player thinks crashed."""
        for scene_id, scene in pq.SCENES.items():
            if not scene.get("ending"):
                continue
            for text in [scene["text"]] + [v["text"] for v in variants(scene)]:
                self.assertEqual(
                    text[-1].strip(), "END OF THE SHIFT", scene_id
                )

    def test_the_readme_and_the_last_sheet_agree_on_how_many_there_are(self):
        """The README said sixteen and the paper said twelve, and neither
        could be checked. `PAPERS 06 OF 12` on the last sheet of every run is
        `len(PAPERS)`, so the README now says the same number for the same
        reason, and this is what stops them drifting apart again.

        Written as words because the README is prose: a reader counting
        documents wants a sentence, not a figure, and the figure is on the
        paper already.
        """
        words = {
            11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
            15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen",
        }
        said = words.get(len(pq.PAPERS))
        self.assertIsNotNone(
            said, f"{len(pq.PAPERS)} kinds of paper and no word for it here"
        )
        here = os.path.dirname(os.path.abspath(__file__))
        # the chapter's README moved to docs/CHAPTER.md when Wordlings took the front page
        for name in (os.path.join("docs", "CHAPTER.md"), os.path.join("docs", "RELEASE-v1.0.0.md")):
            with open(os.path.join(here, name)) as doc:
                # Line breaks are the markdown's business, not the claim's:
                # both files wrap this sentence, and in different places.
                prose = " ".join(doc.read().split())
            self.assertIn(
                f"{said} kinds of paper the player keeps", prose, name
            )

    def test_the_last_sheet_counts_in_shifts_too(self):
        """Which is the reason this wording and not another: the unit was
        already on the paper, at the bottom of every run, before the first
        sheet started using it."""
        said = " ".join(records.out_alone(a_player()))
        self.assertIn("LAST SHIFT.", said)
        self.assertIn("THIS SHIFT.", said)


class TheDesignDocumentAgreesWithTheClock(unittest.TestCase):
    """`DESIGN-016.md` priced the handover, and then the price moved.

    It said the clock starts at 02:11 and the handover is twenty-nine moves
    away, which was the section confusing the start of the run with the
    player's own arrival: 02:11 is when the gate stamps somebody who has
    wasted nothing, three moves past the real start. Both numbers were wrong
    from whenever `START_MINUTE` became 02:08, and nothing noticed, because
    the only place either figure was written down was prose.

    Unlike the README's test count these two constants almost never move, so
    a test over them is a guard and not a tax on every commit.
    """

    def prose(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "docs", "DESIGN-016.md")) as doc:
            return " ".join(doc.read().split())

    def test_it_says_the_minute_a_run_starts_at(self):
        self.assertIn(
            f"The clock starts at {records.clock(pq.START_MINUTE)}",
            self.prose(),
        )

    def test_it_says_how_many_moves_that_buys(self):
        words = {
            29: "twenty-nine", 30: "thirty", 31: "thirty-one",
            32: "thirty-two", 33: "thirty-three", 34: "thirty-four",
        }
        moves = records.HANDOVER - pq.START_MINUTE
        said = words.get(moves)
        self.assertIsNotNone(said, f"{moves} moves and no word for it here")
        self.assertIn(f"{said} moves", self.prose())

    def test_the_shortest_path_that_solves_the_chapter_is_about_ten(self):
        """The other figure in that sentence, which is the one the budget is
        about. There is a shorter route -- to the terminal and a signature,
        having read nothing and found nobody -- and the clock is not priced
        against it."""
        adjacent = {}
        for scene_id, scene in pq.SCENES.items():
            out = set()
            for choice in scene.get("choices", []):
                if choice.get("goto"):
                    out.add(choice["goto"])
                out.update((choice.get("routes") or {}).values())
            adjacent[scene_id] = out

        def moves_from(start):
            edge, distance = [start], {start: 0}
            while edge:
                scene_id = edge.pop(0)
                for other in adjacent.get(scene_id, ()):
                    if other not in distance:
                        distance[other] = distance[scene_id] + 1
                        edge.append(other)
            return distance

        from_shelter, from_016 = moves_from("shelter_01"), moves_from("bay2_01")
        endings = [
            scene_id
            for scene_id, scene in pq.SCENES.items()
            if scene.get("ending") and scene_id in from_016
        ]
        shortest = min(
            from_shelter["bay2_01"] + from_016[scene_id] for scene_id in endings
        )
        self.assertIn("shortest path of about ten", self.prose())
        self.assertLessEqual(abs(shortest - 10), 1, f"it is {shortest} moves")
        self.assertLess(
            pq.START_MINUTE + shortest,
            records.HANDOVER,
            "and it has to fit inside the shift",
        )


class TheWayDownIsOfferedToWhoeverHasBeenDown(unittest.TestCase):
    """B3b, at the level of the one menu it is about.

    `GO DOWN FOR 016` presupposes knowing which of three doors 016 is behind.
    `SIGN IT` and `TAKE IT BACK` carry no condition between them, so the
    terminal offered it to people who had never been below -- and the whole of
    act two, which is the whole of the chapter, was skippable that way.

    `found_016` is set by walking into `bay2_01`, which is the only way to
    learn where they are. `told_016` is not the condition to use: it is also
    set in the room behind the grille and by `release_empty`, and it means
    *they are expecting you*, not *you know where they are*.
    """

    def menu(self, *flags):
        player = a_player()
        player.flags.update(flags)
        return [
            (choice["letter"], choice["label"], choice.get("goto"))
            for choice in pq.available_choices(pq.SCENES["disputed_01"], player)
        ]

    def test_somebody_who_has_never_been_below_is_sent_to_the_junction(self):
        self.assertEqual(
            self.menu("released")[-1],
            ("B", "GO DOWN AND FIND 016", "junction_01"),
        )

    def test_somebody_who_told_016_to_wait_goes_to_the_held_door(self):
        self.assertEqual(
            self.menu("released", "found_016", "told_016")[-1],
            ("B", "GO DOWN FOR 016", "release_01"),
        )

    def test_somebody_who_found_them_but_said_nothing_goes_to_the_empty_one(self):
        """The door comes down again because nobody was told to hold it, which
        is the cost of not having said the one thing act three needs."""
        self.assertEqual(
            self.menu("released", "found_016")[-1],
            ("B", "GO DOWN FOR 016", "release_empty"),
        )

    def test_the_three_menus_are_the_same_length_so_no_letter_moves(self):
        """Appending the new choice is what keeps every scripted route in this
        file playing: a player sees either the two old entries or the new one,
        never both, so `B` means *go down* to all three of them."""
        lengths = {
            len(self.menu(*flags))
            for flags in (
                ("released",),
                ("released", "found_016"),
                ("released", "found_016", "told_016"),
            )
        }
        self.assertEqual(lengths, {2})

    def test_standing_at_the_grille_is_what_sets_it(self):
        self.assertEqual(pq.SCENES["bay2_01"].get("flag"), "found_016")


class TheStandSurvivesABreak(unittest.TestCase):
    """Two things that happen at a table and never once in a test run.

    The roll ends in the middle of a sheet, and a visitor walks off in the
    middle of a run. Neither is a mistake in the chapter, and either one ends
    a stand's afternoon if nothing handles it.
    """

    class Roll:
        """A printer with a known number of sheets left in it."""

        is_paper = True

        def __init__(self, ends_after=None):
            self.printed = 0
            self.ends_after = ends_after
            self.out = False

        def paper_out(self):
            return self.out

        def print_lines(self, lines, code=None):
            self.printed += 1
            if self.printed == self.ends_after:
                self.out = True
            return 0

    class Table:
        """The screen, and the person at the table who loads a new roll."""

        def __init__(self, roll):
            self.roll = roll
            self.lines = []

        def said(self, message):
            self.lines.append(message)

        def printing(self, label, seconds):
            pass

        def choose(self, labels, letters=None):
            self.roll.out = False
            return 0

    # ------------------------------------------------------------ the roll

    def test_a_roll_that_holds_prints_the_sheet_once(self):
        roll = self.Roll()
        table = self.Table(roll)
        pq.hand_over(roll, table, ["A SHEET"], "A SHEET")
        self.assertEqual(roll.printed, 1)
        self.assertEqual(table.lines, [], "nothing to say about a roll that held")

    def test_a_roll_that_is_already_out_is_waited_for(self):
        roll = self.Roll()
        roll.out = True
        table = self.Table(roll)
        pq.hand_over(roll, table, ["A SHEET"], "A SHEET")
        self.assertEqual(table.lines, [language.say("out of paper")])
        self.assertEqual(roll.printed, 1, "printed after the roll was loaded")

    def test_a_roll_that_ends_mid_sheet_prints_that_sheet_again(self):
        """The failure the printer never reports.

        The paper was there when the sheet was started and gone before it
        finished, so the rest of the job went into a machine with no paper in
        it. The choices are on that sheet: half of one is a stuck player.
        """
        roll = self.Roll(ends_after=1)
        table = self.Table(roll)
        pq.hand_over(roll, table, ["A SHEET"], "A SHEET")
        self.assertEqual(roll.printed, 2, "half a sheet was handed over")
        self.assertEqual(table.lines, [language.say("half a sheet")])

    def test_the_half_sheet_is_said_once_and_not_on_every_round(self):
        """Told there is paper when there is not, the station says the plain
        thing rather than repeating a sheet that is no longer the problem."""

        class Stubborn(TheStandSurvivesABreak.Table):
            def choose(self, labels, letters=None):
                # Says yes twice before actually loading anything.
                self.tries = getattr(self, "tries", 0) + 1
                if self.tries > 2:
                    self.roll.out = False
                return 0

        roll = self.Roll(ends_after=1)
        table = Stubborn(roll)
        pq.hand_over(roll, table, ["A SHEET"], "A SHEET")
        self.assertEqual(
            table.lines,
            [language.say("half a sheet")] + [language.say("out of paper")] * 2,
        )

    # ------------------------------------------------- the visitor who left

    def page(self):
        import web

        page = web.Browser.__new__(web.Browser)
        page._lock = threading.Lock()
        page._state = {"stamp": 0}
        page._typed = queue.Queue()
        return page

    def test_a_run_can_be_abandoned_at_a_question(self):
        """`docs/SHOWCASE.md` has promised this since it was written, and on
        the screen the showcase uses it was true at a menu only. The first
        thing a run asks for is a name, so a visitor walking away at the very
        first question left a stand with nothing on the page to reset it."""
        page = self.page()
        page._typed.put({"text": "!"})
        with self.assertRaises(hardware.Restart):
            page.ask(language.say("your name"))

    def test_the_terminal_abandons_a_run_at_a_question_too(self):
        """The same rule on the other screen, which is where it came from."""
        import builtins

        was = builtins.input
        builtins.input = lambda *rest: "!"
        self.addCleanup(setattr, builtins, "input", was)
        with self.assertRaises(hardware.Restart):
            hardware.Keyboard().prompt("> ")

    def test_an_answer_is_still_an_answer(self):
        page = self.page()
        page._typed.put({"text": "  rachel "})
        self.assertEqual(page.ask(language.say("your name")), "RACHEL")

    def test_the_title_screen_carries_nothing_from_the_run_before_it(self):
        """What the title screen is for, applied to itself.

        A run abandoned at a question goes straight back to the title, and
        the strip under it was still showing the last player's receipt.
        """
        page = self.page()
        page._state.update({"printed": "A CARD, FROM THE PRINTER", "said": "x"})
        page.titled(["LANGUAGE / 语言"])
        self.assertEqual(page._state["printed"], "")
        self.assertEqual(page._state["said"], "")

    def test_the_title_screen_carries_no_run_at_all(self):
        """START AGAIN at an ending, and the traveller who just finished was
        still on the panel: their map under the new title, their clock, their
        pockets, YOU ARE IN THE MAIN EXIT. `show` is what fills those in and
        the title screen comes before the first `show` of a run."""
        page = self.page()
        page._state.update({
            "player": {"number": "017", "name": "某人", "coins": "01",
                       "papers": "06"},
            "map": {"nodes": [], "links": []},
            "here": "THE MAIN EXIT",
            "goal": "",
            "clock": "02:23",
        })
        page.titled(["LANGUAGE / 语言"])
        self.assertIsNone(page._state["player"])
        self.assertIsNone(page._state["map"])
        self.assertEqual(page._state["here"], "")
        self.assertEqual(page._state["clock"], "")

    def test_an_empty_answer_is_still_walking_away_from_the_question(self):
        page = self.page()
        page._typed.put({"text": ""})
        self.assertIsNone(page.ask(language.say("your name")))

class ThePaperCanBeFoldedInChinese(unittest.TestCase):
    """Before a word of the chapter is translated, the typography.

    `wrap` counted characters, so a Chinese line would have been folded at 32
    of them -- sixty-four columns, twice the width of the roll -- and
    `textwrap` would not have folded it at all, because Chinese has no spaces
    to fold at. `centre` had the same fault and put a centred Chinese line
    half a line right of the middle.
    """

    CHINESE = "雨下了一整夜，现在停了。你旁边的睡袋是空的，而且凉了。"
    MIXED = "你走进 BAY 2。闸门还在转，底下没有东西要运。"

    def test_a_chinese_line_is_folded_to_the_width_of_the_paper(self):
        for line in receipts.wrap([self.CHINESE]):
            self.assertLessEqual(receipts.columns(line), receipts.WIDTH, line)

    def test_a_closing_mark_never_starts_a_line(self):
        """The one rule of Chinese line breaking a reader notices broken."""
        folded = receipts.wrap([self.CHINESE, self.MIXED])
        for line in folded:
            if line:
                self.assertNotIn(
                    line[0], receipts.NEVER_STARTS_A_LINE, folded
                )

    def test_an_opening_mark_never_ends_a_line(self):
        folded = receipts.wrap(["他说：「" + "字" * 40 + "」"])
        for line in folded:
            if line:
                self.assertNotIn(line[-1], receipts.NEVER_ENDS_A_LINE, folded)

    def test_the_folded_line_is_the_line_again(self):
        """Folding may move the breaks and may eat a space it broke on. It
        may not lose a character of what the author wrote."""
        folded = "".join(receipts.wrap([self.MIXED]))
        self.assertEqual(folded.replace(" ", ""), self.MIXED.replace(" ", ""))

    def test_centring_counts_columns(self):
        middle = receipts.centre("失联的信号")
        room = receipts.WIDTH - receipts.columns("失联的信号")
        self.assertEqual(len(middle) - len("失联的信号"), room // 2)

    def test_english_is_folded_exactly_as_it_always_was(self):
        """Three hundred lines of English prose are already laid out against
        this function. A fold that agreed with `textwrap` nearly everywhere
        would redraw receipts nobody asked to change."""
        import textwrap

        for scene_id, scene in pq.SCENES.items():
            for line in scene["text"]:
                if not line.strip():
                    continue
                self.assertEqual(
                    receipts.wrap([line]),
                    textwrap.wrap(line, width=receipts.WIDTH) or [""],
                    scene_id,
                )

    def test_centring_english_is_what_it_always_was(self):
        for text in ("POCKET QUEST", "FOUND 01", "THE GLASS KEY", ""):
            self.assertEqual(
                receipts.centre(text), text.center(receipts.WIDTH).rstrip()
            )


class TheChapterHasBothLanguages(unittest.TestCase):
    """`chapter_zh.py` against the chapter, id by id.

    A missing id is not a crash -- the lookup falls back to what the author
    wrote -- so without this it is an English line on a Chinese receipt, found
    by a player and not by the suite.
    """

    def setUp(self):
        import chapter_zh

        self.zh = chapter_zh
        was = language.chosen
        self.addCleanup(language.choose, was)

    def test_every_scene_has_a_title_and_prose(self):
        for scene_id in pq.SCENES:
            self.assertIn(scene_id, self.zh.TITLES, scene_id)
            self.assertIn(scene_id, self.zh.TEXT, scene_id)

    def test_every_variant_has_one(self):
        for scene_id, scene in pq.SCENES.items():
            swap = scene.get("text_if") or []
            if isinstance(swap, dict):
                swap = [swap]
            for position in range(len(swap)):
                self.assertIn((scene_id, position), self.zh.TEXT_IF, scene_id)

    def test_every_choice_the_player_can_read_has_one(self):
        for scene_id, scene in pq.SCENES.items():
            for choice in scene.get("choices", []):
                self.assertIn(choice["label"], self.zh.LABELS, scene_id)
                if choice.get("prompt"):
                    self.assertIn(choice["prompt"], self.zh.PROMPTS, scene_id)

    def test_nothing_is_translated_that_the_chapter_does_not_have(self):
        """The other direction: a key left behind by a rewritten scene is a
        translation of something nobody can reach."""
        for scene_id in self.zh.TEXT:
            self.assertIn(scene_id, pq.SCENES, scene_id)
        labels = {
            choice["label"]
            for scene in pq.SCENES.values()
            for choice in scene.get("choices", [])
        }
        for label in self.zh.LABELS:
            self.assertIn(label, labels, label)

    def test_the_handwritten_note_is_the_one_paper_translated(self):
        """The station prints English forms. A person does not."""
        hands = [p for p, s in pq.PAPERS.items() if s["form"] == "hand"]
        self.assertEqual(sorted(self.zh.PAPERS), sorted(hands))

    # ------------------------------------------------------- what it must keep

    TOKENS = re.compile(r"BAY \d|ITEM \d{3}|\d{2}:\d{2}")

    def test_the_puzzle_s_evidence_survives_translation(self):
        """`BAY 2` in the prose and `BAY 2` on the sheet are the same two
        words or the chapter has no middle act. A bay number translated into
        Chinese is a puzzle with its answer taken out."""
        for scene_id, scene in pq.SCENES.items():
            written = " ".join(scene["text"])
            translated = " ".join(self.zh.TEXT[scene_id])
            for token in set(self.TOKENS.findall(written)):
                self.assertIn(token, translated, f"{scene_id}: {token}")

    def test_the_station_s_own_documents_are_still_english(self):
        """Deliberate, and the thing most likely to be 'fixed' by accident."""
        language.choose("zh")
        player = a_player(*sorted(settable()))
        for paper_id, sheet in pq.PAPERS.items():
            if sheet["form"] == "hand":
                continue
            printed = "".join(pq.paper(paper_id, player))
            self.assertEqual(
                receipts.columns(printed), len(printed),
                f"{paper_id} has Chinese on it",
            )

    def test_every_chinese_scene_receipt_fits_the_paper(self):
        """The whole chapter printed again, in the other language. A Chinese
        line is 16 characters where an ASCII one is 32, so this is the test
        that would have caught the translation being written to the wrong
        width."""
        language.choose("zh")
        everything = sorted(settable())
        for scene_id, scene in pq.SCENES.items():
            for held in ([], everything):
                player = a_player(*held)
                text = pq.scene_text(scene_id, scene, player)
                sheet = dict(scene, text=text, title=pq.titled(scene_id, scene))
                lines = (
                    receipts.ending(sheet, player, of=len(pq.PAPERS))
                    if scene.get("ending")
                    else receipts.story(sheet, player)
                )
                for line in lines:
                    self.assertLessEqual(
                        receipts.columns(line), receipts.WIDTH,
                        f"{scene_id}: {line}",
                    )

    def test_the_note_fits_the_paper_in_chinese(self):
        language.choose("zh")
        for line in pq.paper("note_016", a_player()):
            self.assertLessEqual(
                receipts.columns(line), receipts.WIDTH, line
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
