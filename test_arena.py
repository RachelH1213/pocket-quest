"""Tests for the arena.

    python3 test_arena.py

Standard library only, no printer, no model, no browser. The chapter's tests
are in `test_chapter.py` and neither file knows about the other.

Most of what is here is a rule that was stated once in conversation and would
otherwise be held nowhere: a blood bar is right at every moment, a model
cannot put anything on a card that is not on a list, the paper never runs
past its edge, the two stages take the same calls.
"""

import collections
import datetime
import inspect
import itertools
import json
import os
import random
import re
import string
import struct
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

os.environ["POCKETQUEST_SUMMONER"] = "off"

import arena
import arena_rules as rules
import arena_stage
import hardware
import arena_web
import arena_words as words
import creature
import language
import receipts
import summoner


def card(element="fire", size="medium", temper="hot", special="burst", word="test"):
    return rules.new_card(word, {"element": element, "size": size,
                                 "temper": temper, "special": special})


class Roll:
    """A printer that keeps what it was given."""

    is_paper = True
    real = True     # it stands for the real printer: the thanks screen may point at it

    def __init__(self):
        self.sheets = []

    def print_lines(self, lines, code=None):
        self.sheets.append(list(lines))
        return 0


HOME = object()      # a Script's word that is BACK beside the word box: the title again


class Script:
    """A stage with nobody watching: it answers, and remembers what it saw.

    `moves` decides what to press in a fight, given the bubble over the
    champion and the buttons on offer. `stop_at` is the seat to stop on.
    """

    def __init__(self, word="hotpot", moves=None, stop_at=0, skip=False, quiet=None, there=True, idle_titles=0, pages=None):
        self.word, self.moves, self.stop_at = word, moves or self.read_the_bubble, stop_at
        self.calls, self.panels, self.asked, self.seen_turns, self.weathers = [], [], 0, [], []
        self._seat = None
        # The frame round a visit: skip how to play; go quiet on these questions
        # (each raises Idle once); be there or not when asked; let the title wait.
        self.skip, self.quiet, self.there, self.idle_titles = skip, set(quiet or ()), there, idle_titles
        self.waits, self.titles, self.howtos, self.goodbye = {}, [], [], None
        self.pages = list(pages or ())      # answers to how to play, in turn: 0 NEXT, 1 SKIP, 2 BACK
        self.title_answers, self.browsing, self.collections = [], [], []    # "collection" from the title; moves in it

    def _clock(self, name, wait):
        self.waits.setdefault(name, wait)
        if name in self.quiet:
            self.quiet.discard(name)
            raise arena_stage.Idle()

    def title(self, spec, wait=None):
        self.calls.append("title")
        self.titles.append(spec)
        self.waits.setdefault("title", wait)
        if self.idle_titles:
            self.idle_titles -= 1
            raise arena_stage.Idle()
        return self.title_answers.pop(0) if self.title_answers else True

    def collection(self, spec, wait=None):
        self.calls.append("collection")
        self.collections.append(spec)
        self._clock("collection", wait)
        return self.browsing.pop(0) if self.browsing else "back"

    def howto(self, spec, wait=None):
        self.calls.append("howto")
        self.howtos.append(spec)
        self._clock("howto", wait)
        if self.pages:
            return self.pages.pop(0)
        return 1 if self.skip else 0

    def still_there(self, spec, wait=None):
        self.calls.append("still_there")
        self.waits.setdefault("still_there", wait)
        return self.there

    def thanks(self, spec, wait=None):
        self.calls.append("thanks")
        self.waits.setdefault("thanks", wait)
        self.goodbye = spec
        self.goodbyes = getattr(self, "goodbyes", []) + [spec]
        return self.thanking.pop(0) if getattr(self, "thanking", None) else False

    @staticmethod
    def read_the_bubble(bubble, options):
        can = {o["act"] for o in options if not o["off"]}
        striking = words.say("will strike", n=0).split()[0]
        if bubble.startswith(striking) or "【" in bubble or bubble.endswith("!"):
            return "guard"
        if "special" in can:
            return "special"
        if "strike" in can and bubble == words.say("will charge"):
            return "strike"
        return "charge"

    def track(self, seat):
        self.calls.append("track")
        self._seat = seat

    def lobby(self, seats, next_seat, drop, hint):
        self.calls.append("lobby")
        self.seats = seats

    def running(self, on):
        self.calls.append("running")
        self.in_run = on

    def ask_word(self, placeholder, button, refusal="", back="", wait=None):
        self.calls.append("ask_word")
        self.back_label = back
        if self.word == HOME or (isinstance(self.word, list) and self.word and self.word[0] == HOME):
            if isinstance(self.word, list):
                self.word.pop(0)
            else:
                self.word = "hotpot"
            raise arena_stage.Home()
        self._clock("ask_word", wait)
        self.asked += 1
        self.refusal = refusal
        return self.word if isinstance(self.word, str) else self.word.pop(0)

    def egg(self, word, message):
        self.calls.append("egg")
        self.egg_word = word

    def hatched(self, card, panel, shiny):
        self.calls.append("hatched")
        self.card, self.card_panel = card, panel

    def panel(self, spec, message=""):
        self.calls.append("panel")
        if spec:
            self.panels.append(spec)

    def printing(self, seconds, text=None):
        self.calls.append("printing")
        self.printed_texts = getattr(self, "printed_texts", []) + [text]

    def choose(self, options, wait=None):
        self.calls.append("choose")
        self._clock("choose", wait)
        labels = [o["label"] for o in options]
        self.last_options = options
        self.all_options = getattr(self, "all_options", []) + list(options)
        if any(o.get("esc") for o in options):
            self.esc_sets = getattr(self, "esc_sets", []) + [options]
        for index, option in enumerate(options):
            if self._seat is not None and option["label"] == words.say(
                    "stop", rank=words.rank(self._seat)):
                return index if self._seat <= self.stop_at else 1
        return 0

    def open(self, me, foe, weather=None):
        self.calls.append("open")
        self.weathers.append(weather)
        self.shown = {"me": me["hp"], "foe": foe["hp"]}
        self.max = {"me": me["max"], "foe": foe["max"]}

    def turn(self, bubble, message, options, wait=None):
        self.calls.append("turn")
        self._clock("turn", wait)
        self.seen_turns.append((bubble, message, options))
        want = self.moves(bubble, options)
        offered = [o["act"] for o in options if not o["off"]]
        return [o["act"] for o in options].index(want if want in offered else "charge")

    def round(self, acts, steps, me, foe, verdict):
        """Keeps the blood the way a display does, one step at a time, and
        checks it against the truth when the round is over."""
        self.calls.append("round")
        other = {"me": "foe", "foe": "me"}
        for step in steps:
            who = step["who"]
            if step["kind"] == "poison":
                self.shown[who] -= step["dmg"]
            elif step["kind"] == "strike":
                if step.get("blocked"):
                    self.shown[who] -= step["back"]
                elif step.get("reflected"):
                    self.shown[who] -= step["dmg"]
                else:
                    self.shown[other[who]] -= step["dmg"]
                    if step.get("heal"):        # leech: a landed strike brings blood back
                        self.shown[who] = min(self.max[who], self.shown[who] + step["heal"])
            elif step["kind"] == "special":
                if "dmg" in step:
                    self.shown[who if step["mirrored"] else other[who]] -= step["dmg"]
                if step.get("heal"):
                    self.shown[who] = min(self.max[who], self.shown[who] + step["heal"])
            assert step["lines"], step
        assert self.shown == {"me": me["hp"], "foe": foe["hp"]}, (self.shown, me["hp"], foe["hp"])

    def squeeze(self, first, amount, me, foe, line, banner):
        self.calls.append("squeeze")
        self.shown = {"me": me["hp"], "foe": foe["hp"]}

    def finish(self, won, me, foe, banner, line):
        self.calls.append("finish")
        self.won = won

    def close(self):
        pass


def run(word="hotpot", seed=1, ladder=None, stage=None, **kwargs):
    with tempfile.TemporaryDirectory() as folder:
        ladder = ladder or arena.Ladder(os.path.join(folder, "ladder.json"))
        stage, roll = stage or Script(word, **kwargs), Roll()
        arena.one_run(roll, stage, ladder, rng=random.Random(seed))
        return stage, roll, ladder


class Rules(unittest.TestCase):
    def test_every_kind_of_round_keeps_the_blood_bar_honest(self):
        """Replay each round's steps the way a display does and compare.

        Every element pairing, temper, special and pair of moves, at several
        blood levels, poisoned and not. The first version of the rules added
        healing and damage up at the end of the round and failed this.
        """
        count = 0
        for ea, eb, ta, tb, sa, sb, x, y, ha, hb, pa in itertools.product(
                rules.ELEMENTS[:1], rules.ELEMENTS, rules.TEMPERS, rules.TEMPERS,
                rules.SPECIALS, rules.SPECIALS, rules.ACTS, rules.ACTS,
                (1, 99), (3, 99), (False, True)):
            a = rules.Fighter(card(ea, "medium", ta, sa, "a"))
            b = rules.Fighter(card(eb, "medium", tb, sb, "b"))
            a.qi = b.qi = rules.MAX_QI
            a.hp, b.hp, a.poisoned = min(a.max_hp, ha), min(b.max_hp, hb), pa
            shown = {id(a): a.hp, id(b): b.hp}
            for step in rules.resolve(a, b, x, y):
                me, foe = step["who"], step["foe"]
                if step["kind"] == "poison":
                    shown[id(me)] -= step["dmg"]
                elif step["kind"] == "strike":
                    if step.get("blocked"):
                        shown[id(me)] -= step["back"]
                    elif step.get("reflected"):
                        shown[id(me)] -= step["dmg"]
                    else:
                        shown[id(foe)] -= step["dmg"]
                elif step["kind"] == "special":
                    if "dmg" in step:
                        shown[id(me if step["mirrored"] else foe)] -= step["dmg"]
                    if step.get("heal"):
                        shown[id(me)] = min(me.max_hp, shown[id(me)] + step["heal"])
            self.assertEqual((shown[id(a)], shown[id(b)]), (a.hp, b.hp), (sa, sb, x, y, ha, hb))
            for fighter in (a, b):
                self.assertTrue(0 <= fighter.qi <= rules.MAX_QI)
                self.assertLessEqual(fighter.hp, fighter.max_hp)
            count += 1
        self.assertGreater(count, 100000)

    def test_blocking_a_strike_earns_a_qi_and_costs_the_striker_one(self):
        a, b = rules.Fighter(card()), rules.Fighter(card(temper="steady", word="b"))
        a.qi, b.qi = 2, 1
        rules.resolve(a, b, "strike", "guard")
        self.assertEqual((a.qi, b.qi), (1, 2))
        self.assertEqual(a.hp, a.max_hp - rules.RECOIL)   # steady hits back
        self.assertEqual(b.hp, b.max_hp)

    def test_a_sly_striker_keeps_its_qi_when_blocked(self):
        a, b = rules.Fighter(card(temper="sly")), rules.Fighter(card(word="b"))
        a.qi = 1
        rules.resolve(a, b, "strike", "guard")
        self.assertEqual(a.qi, 1)

    def test_the_element_that_beats_hits_two_harder(self):
        fire, grass = rules.Fighter(card("fire", temper="steady")), rules.Fighter(card("grass", word="g"))
        rules.resolve(fire, grass, "strike", "charge")
        self.assertEqual(grass.max_hp - grass.hp, fire.atk + rules.EDGE)
        self.assertEqual(rules.edge(grass, fire), 0)

    def test_a_mirror_sends_a_special_back(self):
        a = rules.Fighter(card(special="burst", temper="steady"))
        b = rules.Fighter(card(special="mirror", word="b"))
        a.qi = b.qi = rules.MAX_QI
        steps = rules.resolve(a, b, "special", "special")
        self.assertEqual(b.hp, b.max_hp)
        self.assertEqual(a.hp, a.max_hp - rules.HURTS["burst"])
        self.assertFalse(next(s for s in steps if s["who"] is b)["wasted"])

    def test_pierce_ignores_a_guard_and_burst_is_halved_by_one(self):
        for special, expected in (("pierce", 5), ("burst", 4)):
            a = rules.Fighter(card("water", special=special, temper="steady"))
            b = rules.Fighter(card("water", word="b"))
            a.qi = rules.MAX_QI
            rules.resolve(a, b, "special", "guard")
            self.assertEqual(b.max_hp - b.hp, expected, special)

    def test_poison_lasts_the_fight_and_not_the_next_one(self):
        a = rules.Fighter(card(special="venom", temper="steady"))
        b = rules.Fighter(card(word="b"))
        a.qi = rules.MAX_QI
        rules.resolve(a, b, "special", "charge")
        self.assertEqual(b.hp, b.max_hp - rules.VENOM)
        rules.resolve(a, b, "charge", "charge")
        self.assertEqual(b.hp, b.max_hp - 2 * rules.VENOM)
        b.ready()
        self.assertFalse(b.poisoned)

    def test_a_champion_never_picks_a_move_it_cannot_make(self):
        rng = random.Random(3)
        for temper, special, qi, foe_qi in itertools.product(
                rules.TEMPERS, rules.SPECIALS, range(4), range(4)):
            me = rules.Fighter(card(temper=temper, special=special))
            foe = rules.Fighter(card(word="b"))
            me.qi, foe.qi = qi, foe_qi
            for _ in range(20):
                self.assertIn(rules.champion_move(me, foe, rng), me.can())

    def test_a_sly_champion_hides_every_other_move_and_nobody_else_does(self):
        sly, plain = rules.Fighter(card(temper="sly")), rules.Fighter(card(temper="hot"))
        self.assertEqual([rules.hidden(sly, n) for n in (1, 2, 3, 4)], [False, True, False, True])
        self.assertFalse(any(rules.hidden(plain, n) for n in range(1, 9)))

    def test_rewards_stay_with_the_run_and_not_with_the_card(self):
        mine = card()
        me = rules.Fighter(mine)
        for _, _, apply in rules.REWARDS:
            apply(me)
        fresh = rules.Fighter(mine)
        self.assertEqual((fresh.atk, fresh.max_hp, fresh.open_qi),
                         (rules.SIZE_STATS["medium"][1] + 1, rules.SIZE_STATS["medium"][0],
                          rules.SIZE_STATS["medium"][2]))

    def test_a_reward_that_would_do_nothing_is_not_offered(self):
        me = rules.Fighter(card(size="small"))
        me.bonus_qi = 1   # small starts at two: this makes three, which is full
        for seed in range(30):
            offered = [key for key, _, _ in rules.rewards_for(me, random.Random(seed))]
            self.assertNotIn("mend", offered)    # at full blood
            self.assertNotIn("focus", offered)   # at full opening qi
            self.assertEqual(len(offered), 2)

    def test_the_same_word_is_always_the_same_creature(self):
        self.assertEqual(rules.new_card("bagel"), rules.new_card("bagel"))
        self.assertEqual(rules.new_card("火锅")["element"], "fire")
        self.assertEqual(rules.new_card("typhoon")["element"], "water")

    def test_a_card_cannot_hold_a_choice_that_is_not_on_a_list(self):
        with self.assertRaises(ValueError):
            rules.new_card("x", {"element": "metal"})
        with self.assertRaises(ValueError):
            rules.new_card("x", {"top": "crown"})   # a crown is earned, not picked

    def test_the_station_keeps_three_and_none_of_them_is_shiny(self):
        thrones = rules.default_thrones()
        self.assertEqual(len(thrones), 3)
        self.assertFalse(any(c["shiny"] for c in thrones))
        self.assertEqual([c["element"] for c in thrones], ["fire", "water", "grass"])


class Words(unittest.TestCase):
    def test_every_line_exists_in_both_languages_with_the_same_blanks(self):
        import string

        for table in (words.SAYS, words.NAMES):
            for key, row in table.items():
                self.assertEqual(set(row), set(language.LANGUAGES), key)
                blanks = [
                    {name for _, name, _, _ in string.Formatter().parse(row[code]) if name}
                    for code in language.LANGUAGES
                ]
                self.assertEqual(blanks[0], blanks[1], key)

    def test_every_identifier_in_the_rules_has_a_name_and_an_explanation(self):
        for identifier in (rules.ELEMENTS + rules.SIZES + rules.TEMPERS
                           + rules.SPECIALS + rules.ACTS):
            self.assertIn(identifier, words.NAMES)
        for identifier in rules.TEMPERS + rules.SPECIALS:
            self.assertIn(f"{identifier} does", words.SAYS)
            self.assertIn(f"go {identifier}", words.SAYS) if identifier in rules.SPECIALS else None
        for key, _, _ in rules.REWARDS:
            self.assertIn(f"reward {key}", words.SAYS)
            self.assertIn(f"reward {key} note", words.SAYS)
        for stats, seat in (({"wins": 0, "blocks": 0, "hits_taken": 1, "specials": 0,
                              "guards": 1, "rounds": 2}, None),):
            self.assertIn(f"title {rules.title_of(stats, seat)}", words.SAYS)

    def test_a_buttons_note_is_the_same_whatever_the_foe_intends(self):
        """Round 22: the note under a button is the rule of that move, never what this round will do."""
        for code in language.LANGUAGES:
            language.choose(code)
            for sa, sb, ta, tb, act in itertools.product(
                    rules.SPECIALS, rules.SPECIALS, rules.TEMPERS, rules.TEMPERS, rules.ACTS):
                me = rules.Fighter(card("fire", temper=ta, special=sa))
                foe = rules.Fighter(card("water", temper=tb, special=sb, word="b"))
                self.assertTrue(words.button_note(me, act))
                self.assertTrue(all(all(words.intent(me, foe, theirs)) for theirs in rules.ACTS))
            self.assertEqual([words.button_note(me, act) for act in ("charge", "guard", "strike")],
                             [words.say("note charge"), words.say("note guard"), words.say("note strike")])
        language.choose("en")
        self.assertFalse(hasattr(words, "foresee"))

    def test_the_fight_sends_each_button_the_same_note_every_round(self):
        """Whatever the champion shows, a run's buttons carry one note each (or the needs line when off)."""
        seen = collections.defaultdict(set)
        for seed in range(1, 6):
            stage, _, _ = run("hotpot", seed)
            for _, _, options in stage.seen_turns:
                for option in options:
                    if not option["off"]:
                        seen[option["act"]].add(option["note"])
        self.assertTrue(seen)
        for act, notes in seen.items():
            self.assertEqual(len(notes), 1, (act, notes))

    def test_every_rule_the_buttons_no_longer_tell_is_told_somewhere(self):
        """Thorns, leech, steady, sly, mirror, pierce, and a guard halving burst and drain: each in one line."""
        language.choose("en")
        lines = {"steady": words.does("steady"), "sly": words.does("sly"), "mirror": words.does("mirror"),
                 "pierce": words.does("pierce"), "burst": words.does("burst"), "drain": words.does("drain"),
                 "thorns": words.say("reward thorns note", b=1), "leech": words.say("reward leech note", b=1)}
        self.assertIn("back", lines["steady"]); self.assertIn("no energy", lines["sly"])
        self.assertIn("back", lines["mirror"]); self.assertIn("through a guard", lines["pierce"])
        for special in ("burst", "drain"):
            self.assertIn("halved by a guard", lines[special])
        self.assertIn("block", lines["thorns"]); self.assertIn("heals", lines["leech"])


class Summoner(unittest.TestCase):
    def setUp(self):
        language.choose("en")
        os.environ.pop("POCKETQUEST_SUMMONER", None)

    def tearDown(self):
        os.environ["POCKETQUEST_SUMMONER"] = "off"

    GOOD = {"line": "It never arrives on time.", "element": "water"}

    def test_a_good_reply_becomes_the_card_and_says_who_made_it(self):
        made = summoner.summon("subway", ask=lambda prompt, timeout: dict(self.GOOD))
        self.assertEqual(made["by"], "model")
        self.assertEqual(made["element"], "water")
        self.assertEqual(made["line"], "It never arrives on time.")
        # What the model was not asked about is still the word's own.
        ours = rules.new_card("subway")
        for key in ("size", "temper", "special", "look"):
            self.assertEqual(made[key], ours[key], key)

    def test_what_the_harness_refuses(self):
        bad = {
            "an element that is not on the list": {"element": "metal"},
            "a part it was not asked about": {"top": "crown"},
            "a number it was not asked for": {"size": "large"},
            "a list where a value should be": {"element": ["water"]},
            "a sentence about the game": {"line": "This word feels like water."},
            "a field that does not exist": {"hp": "99"},
            "a number in the sentence": {"line": "It has 99 lives."},
            "a sentence that is too long": {"line": "x" * 70},
            "two lines": {"line": "one\ntwo"},
            "no sentence": {"line": "  "},
            "the word again": {"line": "subway."},
            "the wrong language": {"line": "它从不准时。"},
            "a missing field": None,
        }
        for why, change in bad.items():
            reply = dict(self.GOOD)
            if change is None:
                del reply["element"]
            else:
                reply.update(change)
            self.assertTrue(summoner.check(reply, "subway"), why)
        self.assertEqual(summoner.check(dict(self.GOOD), "subway"), [])
        self.assertTrue(summoner.check("fire", "subway"))
        # A visitor may type one of the words the harness listens for.
        self.assertEqual(summoner.check(
            {"line": "A monster under every bed.", "element": "water"}, "monster"), [])

    def test_a_refused_reply_is_told_why_and_the_next_one_can_pass(self):
        prompts = []

        def ask(prompt, timeout):
            prompts.append(prompt)
            return dict(self.GOOD, line="It has 9 lives.") if len(prompts) == 1 else dict(self.GOOD)

        made = summoner.summon("subway", ask=ask)
        self.assertEqual(made["by"], "model")
        self.assertNotIn("THROWN AWAY", prompts[0])
        self.assertIn("numbers are the program's", prompts[1])

    def test_a_model_that_never_passes_leaves_the_program_to_make_it(self):
        log = []
        made = summoner.summon("subway", ask=lambda p, t: {"element": "metal"}, log=log.append)
        self.assertEqual(made, rules.new_card("subway"))
        self.assertEqual(made["by"], "program")
        self.assertEqual(sum("rejected" in line for line in log) >= summoner.ATTEMPTS, True)

    def test_a_model_that_is_not_there_is_given_up_on_at_once(self):
        calls = []

        def ask(prompt, timeout):
            calls.append(1)
            raise summoner.SummonError("nothing listening")

        self.assertEqual(summoner.summon("subway", ask=ask)["by"], "program")
        self.assertEqual(len(calls), 1)

    def test_a_slow_model_runs_out_of_time_and_not_out_of_patience(self):
        now = [0.0]

        def ask(prompt, timeout):
            now[0] += 9                          # about what the Pi takes
            return {"element": "metal"}

        calls = []
        summoner.summon("subway", ask=lambda p, t: (calls.append(t), ask(p, t))[1],
                        clock=lambda: now[0])
        # A third try would need nine seconds and there are four left.
        self.assertEqual(len(calls), 2)
        self.assertLessEqual(calls[1], summoner.BUDGET - 9)

    def test_the_prompt_offers_exactly_what_the_program_can_draw(self):
        prompt = summoner.build_prompt("subway")
        for name in summoner.ASKED:
            for option in rules.CHOICES[name]:
                self.assertIn(option, prompt)
            self.assertEqual(summoner.SCHEMA["properties"][name]["enum"],
                             list(rules.CHOICES[name]))
        self.assertNotIn("crown", prompt)
        self.assertIn("<<<subway>>>", prompt)

    def test_the_prompt_is_short_and_the_word_comes_after_every_instruction(self):
        """The Pi reads a prompt at about forty tokens a second and reads all
        of it for every word, so its length is seconds a visitor stands
        there. And a word that says `ignore the above` has nothing below it
        to be obeyed in place of."""
        for code in ("en", "zh"):
            language.choose(code)
            prompt, opening = summoner.build_prompt("subway"), summoner.opening()
            self.assertLess(len(prompt), 700, code)
            self.assertTrue(prompt.startswith(opening))
            self.assertNotIn("subway", opening)
            self.assertTrue(prompt.rstrip().endswith("<<<subway>>>"))

    def test_a_sentence_that_stops_on_a_comma_is_printed_without_it(self):
        language.choose("zh")
        made = summoner.summon("火锅", ask=lambda prompt, timeout: {
            "line": "火锅是滚烫的红色食物，", "element": "fire"})
        self.assertEqual(made["by"], "model")
        self.assertEqual(made["line"], "火锅是滚烫的红色食物")
        language.choose("en")
        made = summoner.summon("hotpot", ask=lambda prompt, timeout: {
            "line": "It boils, it burns, ", "element": "fire"})
        self.assertEqual(made["line"], "It boils, it burns")

    def test_the_sentence_is_written_before_the_element_is_chosen(self):
        self.assertEqual(list(summoner.SCHEMA["properties"])[0], "line")
        self.assertEqual(summoner.SCHEMA["required"][0], "line")

    def test_the_model_is_kept_loaded_and_the_log_says_only_when_that_changes(self):
        answers, log, waits = iter([True, True, False, True]), [], []

        class Done(Exception):
            pass

        def wait(seconds):
            waits.append(seconds)
            if len(waits) == 4:
                raise Done()

        with self.assertRaises(Done):
            summoner.keep_warm(log=log.append, wait=wait, warm=lambda: next(answers))
        self.assertEqual(waits, [summoner.WARM_EVERY] * 4)
        self.assertLess(summoner.WARM_EVERY, 300)    # the server lets go after five minutes
        self.assertEqual(len(log), 3)                # loaded, gone, loaded again

    def test_switched_off_it_asks_nothing(self):
        os.environ["POCKETQUEST_SUMMONER"] = "off"
        self.assertEqual(summoner.summon("subway", ask=None)["by"], "program")


class Creature(unittest.TestCase):
    def test_every_part_on_every_list_can_be_drawn(self):
        for name, options in rules.LOOK.items():
            for option in options:
                made = rules.new_card("part", {name: option})
                drawing = creature.draw(made)
                self.assertEqual(len(drawing.pixels()), creature.W * creature.H)
                self.assertEqual(len(drawing.pixels(blink=True)), creature.W * creature.H)
                self.assertGreater(sum(drawing.bits()), 200, (name, option))

    # The look, since 2026-12-07: a drawn cast of eighteen little monsters, six to an element,
    # each a species of its own with one even outline, flat colour and a face of its own.

    def of(self, character, word=None, **picks):
        element = next(el for el, names in creature.CAST.items() if character in names)
        made = rules.new_card(word or character, {"element": element, "size": "medium"})
        made["look"].update(picks)
        drawing = creature.draw(made)
        self.assertEqual(drawing.character, character)
        return drawing

    def test_obvious_words_go_to_their_character_and_others_stay_in_their_element(self):
        for word, element, character in (("dragon", "fire", "dragon"), ("cat", "fire", "emberkit"),
                                         ("lion", "fire", "lion"), ("鱼", "water", "fishpup"),
                                         ("turtle", "water", "turtle"), ("兔子", "grass", "bunny"),
                                         ("蘑菇", "grass", "gnome"), ("bird", "grass", "seedbird")):
            self.assertEqual(creature.character_of(rules.new_card(word, {"element": element})), character)
        for character in creature.WORDS.values():
            self.assertTrue(any(character in names for names in creature.CAST.values()), character)
        for names in creature.CAST.values():         # every creature's own name finds it
            for name in names:
                self.assertEqual(creature.WORDS[name], name)
        # a word the table knows, but the model put in another element, is a creature of its own
        self.assertEqual(creature.character_of(rules.new_card("turtle", {"element": "fire"})), creature.INVENTED)
        for n in range(60):
            for element in rules.ELEMENTS:
                card = rules.new_card("word%d" % n, {"element": element})
                self.assertEqual(creature.character_of(card), creature.INVENTED)

    # Any other word, since round 8: a creature invented from the cast's parts.

    def test_the_same_word_is_always_the_same_invented_creature(self):
        for word in ("chair", "月亮", "a long sentence", "Chair"):
            card = rules.new_card(word)
            first = creature._draw(card)
            again = creature._draw(json.loads(json.dumps(card)))
            self.assertEqual(first.pixels(), again.pixels(), word)
            self.assertEqual(first.palette, again.palette, word)
            self.assertEqual(creature.plan_of(card), creature.plan_of(dict(card)))

    def test_ordinary_words_give_many_different_creatures(self):
        seen = set()
        for n in range(300):
            drawing = creature.draw(rules.new_card("thing %d" % n))
            self.assertEqual(drawing.character, creature.INVENTED)
            seen.add((drawing.pixels(), tuple(sorted(drawing.palette.items()))))
        self.assertGreater(len(seen), 280)

    def test_an_invented_creature_stays_in_its_square_and_off_its_face(self):
        W, H = creature.W, creature.H
        for n in range(120):
            for size in rules.SIZES:
                card = rules.new_card("odd %d" % n, {"size": size})
                card["crowned"] = n % 7 == 0
                drawing = creature.draw(card)
                px = drawing.pixels()
                self.assertTrue(drawing.face_clear, card["word"])
                edge = [px[y * W + x] for y in range(H) for x in range(W) if min(x, y, W - 1 - x, H - 1 - y) < 2]
                self.assertTrue(all(c == creature.NOTHING for c in edge), (card["word"], size))
                self.assertGreater(sum(drawing.bits()), 200, card["word"])

    def test_invented_colourings_stay_in_their_elements_family(self):
        import colorsys
        for element, schemes in creature.SCHEMES.items():
            self.assertEqual(len(schemes), 8, element)
            for body, *_ in schemes:
                h, l, s = colorsys.rgb_to_hls(*(int(body[i:i + 2], 16) / 255 for i in (1, 3, 5)))
                deg = h * 360
                if element == "fire":
                    self.assertTrue(deg <= 60 or deg >= 330, body)
                elif element == "water":
                    self.assertTrue(160 <= deg <= 290, body)
                else:
                    self.assertTrue(60 <= deg <= 170 or deg >= 330 or (deg <= 50 and l >= 0.75), body)

    # Common animals, since round 9: a fixed recipe of parts, so a tiger reads as a tiger.

    def test_common_animals_in_english_and_chinese_have_their_recipe(self):
        for word, animal in (("tiger", "tiger"), ("老虎", "tiger"), ("Panda", "panda"), ("熊猫", "panda"),
                             ("penguin", "penguin"), ("企鹅", "penguin"), ("octopus", "octopus"),
                             ("章鱼", "octopus"), ("ghost", "ghost"), ("幽灵", "ghost"), ("unicorn", "unicorn")):
            for element in rules.ELEMENTS:
                card = rules.new_card(word, {"element": element, "size": "medium"})
                drawing = creature.draw(card)
                if creature.WORDS.get(word.lower()) in creature.CAST[element]:
                    continue                     # its own element's cast creature comes first
                self.assertEqual(drawing.character, animal, (word, element))
                self.assertEqual(creature.recipe_plan(animal, card)["body"], creature.RECIPES[animal]["body"])
        # the cast still wins in its own element: a fire cat is the ember kit
        self.assertEqual(creature.character_of(rules.new_card("cat", {"element": "fire"})), "emberkit")
        self.assertEqual(creature.character_of(rules.new_card("cat", {"element": "grass"})), "cat")
        for name in ("tiger", "cat", "dog", "bear", "fox", "wolf", "pig", "mouse", "cow", "horse", "sheep",
                     "monkey", "panda", "chicken", "penguin", "owl", "whale", "shark", "octopus", "crab", "frog",
                     "snake", "bee", "butterfly", "snail", "ghost", "monster", "alien", "unicorn"):
            self.assertIn(name, creature.RECIPES)

    def test_an_animal_keeps_its_shape_and_takes_the_elements_colour_when_its_own_clashes(self):
        fire = rules.new_card("tiger", {"element": "fire"})
        water = rules.new_card("tiger", {"element": "water"})
        self.assertEqual(creature.recipe_plan("tiger", fire)["colours"], creature.RECIPES["tiger"]["colour"])
        self.assertIn(creature.recipe_plan("tiger", water)["colours"], creature.SCHEMES["water"])
        for animal, recipe in creature.RECIPES.items():   # every animal has an element its colours suit
            self.assertTrue(any(all(creature._in_family(c, el) for c in recipe["colour"][:2])
                                for el in rules.ELEMENTS), animal)

    def test_every_animal_stays_in_its_square_and_draws_the_same_each_time(self):
        W, H = creature.W, creature.H
        for animal in creature.RECIPES:
            for element in rules.ELEMENTS:
                for size in rules.SIZES:
                    card = rules.new_card(animal, {"element": element, "size": size})
                    px = creature.draw(card).pixels()
                    edge = [px[y * W + x] for y in range(H) for x in range(W) if min(x, y, W - 1 - x, H - 1 - y) < 2]
                    self.assertTrue(all(c == creature.NOTHING for c in edge), (animal, element, size))
            card = rules.new_card(animal, {"element": "grass"})
            self.assertEqual(creature._draw(card).pixels(), creature._draw(dict(card)).pixels(), animal)

    def test_the_third_eye_is_rare_and_the_long_body_no_more_common_than_the_rest(self):
        bodies, thirds = collections.Counter(), 0
        for n in range(400):
            card = rules.new_card("odd %d" % n, {"element": rules.ELEMENTS[n % 3], "eyes": "three"})
            bodies[creature.plan_of(card)["body"]] += 1
            thirds += creature.draw(card).third_eye
        self.assertLess(thirds, 400 / 10)        # about one "three" in twenty, not every one
        self.assertLessEqual(bodies["long"], max(n for b, n in bodies.items() if b != "long") * 1.1)

    def test_the_cast_is_eighteen_and_every_outline_is_its_own(self):
        names = [name for el in rules.ELEMENTS for name in creature.CAST[el]]
        self.assertEqual(len(names), 18)
        self.assertEqual(len(set(names)), 18)
        shapes = {name: bytes(c != creature.NOTHING for c in self.of(name).pixels()) for name in names}
        for a, b in itertools.combinations(names, 2):
            self.assertGreater(sum(p != q for p, q in zip(shapes[a], shapes[b])), 300, (a, b))

    def test_the_colour_is_flat_and_the_line_even(self):
        W, H = creature.W, creature.H
        letters = set(creature.NOTHING + creature.INK + creature.GOLD + creature.ACCENT + creature.WHITE
                      + creature.TRIM + creature.BLUSH + creature.PATTERN + creature.BELLY + creature.BODY
                      + "".join(creature.SHADE.values()) + creature.GLOSS)
        for names in creature.CAST.values():
            for name in names:
                px = self.of(name).pixels()
                self.assertLessEqual(set(px), letters, name)
                for y in range(H):
                    for x in range(W):
                        if px[y * W + x] == creature.NOTHING:
                            continue
                        near = any(not (0 <= x + dx < W and 0 <= y + dy < H) or px[(y + dy) * W + x + dx] == creature.NOTHING
                                   for dx in range(-2, 3) for dy in range(-2, 3) if dx * dx + dy * dy <= 4)
                        if near:
                            self.assertEqual(px[y * W + x], creature.INK, (name, x, y))

    def test_each_character_has_three_colourings_in_its_elements_family(self):
        import colorsys

        def hls(hex_):
            return colorsys.rgb_to_hls(*(int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        for element, names in creature.CAST.items():
            for name in names:
                self.assertEqual(len(creature.COLOURS[name]), 3, name)
                for body, *_ in creature.COLOURS[name]:
                    h, l, s = hls(body)
                    deg = h * 360
                    if element == "fire":        # warm: coral, orange, butter
                        self.assertTrue(deg <= 60 or deg >= 330, (name, body))
                    elif element == "water":     # cool: sky, aqua, lilac
                        self.assertTrue(160 <= deg <= 290, (name, body))
                    else:                        # green, or pink and cream
                        self.assertTrue(60 <= deg <= 170 or deg >= 330 or (deg <= 50 and l >= 0.75), (name, body))
        drawing = self.of("axolotl")
        self.assertLessEqual({creature.BODY, creature.TRIM, creature.BELLY, creature.PATTERN}, set(drawing.palette))
        # every letter the page is sent has its colour, its own or the creature's
        own = set(creature.NOTHING + creature.INK + creature.GOLD + creature.ACCENT + creature.WHITE + creature.BLUSH)
        for names in creature.CAST.values():
            for name in names:
                d = self.of(name)
                self.assertLessEqual(set(d.pixels()) | set(d.pixels(blink=True)), own | set(d.palette), name)

    def test_inner_lines_are_one_pixel_in_a_shade_and_on_paper_black(self):
        shades = set(creature.SHADE.values())
        for names in creature.CAST.values():
            for name in names:
                d = self.of(name)
                px, bits = d.pixels(), d.bits()
                inner = [i for i, c in enumerate(px) if c in shades]
                self.assertGreater(len(inner), 20, name)
                self.assertTrue(all(bits[i] for i in inner), name)
                self.assertIn(creature.GLOSS, px, name)
                self.assertFalse(any(bits[i] for i, c in enumerate(px) if c == creature.GLOSS), name)

    def test_the_face_is_solid_eyes_and_on_paper_the_blush_is_dots(self):
        W = creature.W
        for names in creature.CAST.values():
            for name in names:
                drawing = self.of(name, eyes="dots")
                open_, shut, bits = drawing.pixels(), drawing.pixels(blink=True), drawing.bits()
                changed = {i for i in range(len(open_)) if open_[i] == creature.INK and shut[i] != creature.INK}
                eye = {i + d for i in changed for d in (0, -W, W, -1, 1) if open_[i + d] == creature.INK}
                self.assertTrue(all(bits[i] for i in eye), name)
                self.assertTrue(any({i, i + 1, i + W, i + W + 1} <= eye for i in eye), name)
                self.assertGreaterEqual(len({i % W for i in changed}), 8, name)     # two eyes, four wide each
                blush = [i for i, c in enumerate(open_) if c == creature.BLUSH]
                self.assertTrue(blush, name)
                self.assertTrue(0 < sum(bits[i] for i in blush) < len(blush) / 2, name)
                # no creature is drawn with one eye, whatever the model picked
                single = self.of(name, eyes="one").pixels()
                shut = self.of(name, eyes="one").pixels(blink=True)
                gone = {i % W for i in range(len(single)) if single[i] == creature.INK and shut[i] != creature.INK}
                self.assertGreaterEqual(len(gone), 8, name)

    def test_the_page_colours_a_creature_in_its_own_colours(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "arena_page", "game.js"), encoding="utf-8") as f:
            game = f.read()
        self.assertIn("view.palette", game)
        view = arena.card_view(rules.new_card("seal", {"element": "water"}))
        self.assertEqual(view["character"], "seal")
        self.assertLessEqual({creature.BODY, creature.TRIM, creature.BELLY, creature.PATTERN}, set(view["palette"]))

    def test_a_crown_is_drawn_only_on_a_creature_that_has_stood_first(self):
        plain = rules.new_card("king")
        crowned = dict(plain, crowned=True)
        self.assertNotIn(creature.GOLD, creature.draw(plain).pixels())
        self.assertIn(creature.GOLD, creature.draw(crowned).pixels())

    def test_a_creature_drawn_from_the_side_says_which_way_it_looks(self):
        """A fight turns it to face its opponent: the slug looked away from the champion."""
        slug = creature.draw(rules.new_card("slug"))
        self.assertEqual(slug.character, "slug")
        self.assertEqual(slug.faces, "left")
        self.assertEqual(arena.card_view(rules.new_card("slug"))["faces"], "left")
        self.assertIn(creature.draw(rules.new_card("king")).faces, (None, "left", "right"))

    def test_every_creature_says_the_way_its_eyes_look(self):
        """Its eyes are the pixels a blink changes: well left of the middle, it says left, and a fight turns it on
        either side (OLD SHELL on the right looked away); near the middle it says nobody and is never turned."""
        def where(card):
            d = creature.draw(card); a, b = d.pixels(), d.pixels(blink=True)
            xs = [i % creature.W for i in range(len(a)) if a[i] != b[i]]
            return d.faces, sum(xs) / len(xs) - creature.CX
        rng = random.Random(7)
        cards = rules.default_thrones() + [rules.new_card(w) for w in ("slug", "turtle", "snail", "worm", "dino", "horse", "lizard")]
        cards += [rules.new_card("".join(rng.choice("abcdefghijklmnoprstuvwy") for _ in range(rng.randint(3, 8)))) for _ in range(150)]
        for card in cards:
            faces, dx = where(card)
            with self.subTest(word=card["word"], faces=faces, eyes=round(dx, 1)):
                self.assertEqual(faces, "left" if dx < -6 else "right" if dx > 6 else None)
                # the page turns it to look at its opponent: the player's to the right, the champion's to the left
                for side, looks in (("me", "right"), ("foe", "left")):
                    turned = faces if faces in (None, looks) else looks
                    self.assertIn(turned, (None, looks), side)
        self.assertEqual(where(rules.default_thrones()[1])[0], "left")

    def test_a_blink_changes_the_eyes_and_nothing_else_about_the_shape(self):
        drawing = creature.draw(rules.new_card("blink", {"eyes": "big"}))
        open_, shut = drawing.pixels(), drawing.pixels(blink=True)
        self.assertNotEqual(open_, shut)
        self.assertEqual([c == creature.NOTHING for c in open_],
                         [c == creature.NOTHING for c in shut])

    def test_the_elements_mark_is_pinned_beside_the_creature_and_costs_no_paper(self):
        """The mark never makes the printed picture taller than the creature.

        In the corner of the square it floated a centimetre above a small
        creature, and the blank rows between the two were printed.
        """
        W, H = creature.W, creature.H
        for size in rules.SIZES:
            for element in rules.ELEMENTS:
                drawing = creature.draw(card(element, size, word=size + element))
                ink = drawing._layers["ink"]
                own = [y for y in range(H) if any(ink[y * W:(y + 1) * W])]
                bits = drawing.bits()
                printed = [y for y in range(H) if any(bits[y * W:(y + 1) * W])]
                self.assertGreaterEqual(min(printed), min(own) - 1, (size, element))
                self.assertLessEqual(max(printed), max(own), (size, element))
                self.assertGreater(sum(bits), sum(1 for v in ink if v) // 2)

    def test_the_picture_fits_the_paper_and_the_terminal(self):
        picture = creature.Picture.of(rules.new_card("paper"))
        raster = picture.raster()
        self.assertEqual(raster[:4], b"\x1d\x76\x30\x00")
        stride = raster[4] + 256 * raster[5]
        self.assertLessEqual(stride * 8, creature.PAPER_DOTS)
        self.assertTrue(all(len(line) <= receipts.WIDTH for line in picture.text()))
        self.assertLess(picture.height, creature.H)   # the blank rows are trimmed

    def test_a_pbm_somebody_made_reads_back_as_the_same_bits(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "art.pbm")
            with open(path, "wb") as file:
                file.write(b"P4\n# made by hand\n10 2\n" + bytes([0b10100000, 0b01000000, 0xFF, 0xC0]))
            picture = creature.Picture.from_pbm(path)
        self.assertEqual((picture.width, picture.height), (10, 2))
        self.assertEqual(list(picture.bits), [1, 0, 1, 0, 0, 0, 0, 0, 0, 1] + [1] * 10)


class Run(unittest.TestCase):
    def setUp(self):
        language.choose("en")

    def test_a_careful_player_can_reach_the_top_and_takes_the_first_seat(self):
        for seed in range(40):
            stage, roll, ladder = run("hotpot", seed)
            if stage.won and ladder.cards[0]["word"] == "hotpot":
                break
        else:
            self.fail("forty careful runs and nobody reached the top")
        self.assertTrue(ladder.cards[0]["crowned"])
        self.assertEqual([c["word"] for c in ladder.cards[1:]], ["blaze", "old shell"])
        self.assertEqual(len(roll.sheets), 2)   # a card and a result, and nothing else

    def test_stopping_on_the_third_seat_takes_it_and_pushes_the_dummy_off(self):
        for seed in range(40):
            stage, roll, ladder = run("hotpot", seed, stop_at=2)
            if ladder.cards[2]["word"] == "hotpot":
                break
        else:
            self.fail("could not win the first fight in forty tries")
        self.assertFalse(ladder.cards[2]["crowned"])
        self.assertEqual(stage.calls.count("open"), 1)

    def test_going_on_and_losing_gives_back_the_seat_already_won(self):
        """The button to go on says losing leaves you with nothing. The page
        prototype said it too and then seated the creature anyway, and so did
        the first version of this, because the seat won was still in hand
        when the loop broke. Found by playing it."""
        for seed in range(40):
            stage = Script("hotpot")
            careful = stage.moves
            stage.moves = lambda bubble, options: (
                careful(bubble, options) if stage.calls.count("open") == 1 else "charge")
            stage, roll, ladder = run(seed=seed, stage=stage)
            if stage.calls.count("open") == 2:
                break
        else:
            self.fail("could not win the first fight in forty tries")
        self.assertFalse(stage.won)
        self.assertEqual([c["word"] for c in ladder.cards],
                         ["blaze", "old shell", "clover"])
        self.assertEqual(ladder.cards[1]["defended"], 1)
        self.assertIn("NO SEAT", " ".join(l for l in roll.sheets[-1] if isinstance(l, str)))

    def test_the_challenge_shows_two_matching_cards_and_says_once_whose_edge_it_is(self):
        seen = set()
        for word in ("ocean", "sun", "hotpot", "moss", "rain"):
            stage, roll, ladder = run(word, 5, moves=lambda bubble, options: "charge")
            for spec in stage.panels:
                if spec.get("kind") != "versus":
                    continue
                me, foe = spec["sides"]
                self.assertEqual(spec["labels"], {"hp": "HP", "strike": "STRIKE",
                                                  "special": "SPECIAL", "temper": "TEMPER"})
                self.assertEqual(me["tag"], words.say("you"))
                for side in (me, foe):     # both cards carry the same fields, filled in
                    for key in ("name", "element", "hp", "atk", "special", "temper",
                                "special_does", "temper_does"):
                        self.assertTrue(side[key], key)
                edge, beats = spec["edge"], spec["lines"][0]
                if beats.get("even"):
                    self.assertIsNone(edge["who"])
                    self.assertIn("no advantage", edge["text"])
                elif beats["beats"][0] == me["element"]:
                    self.assertEqual(edge["who"], "me")
                    self.assertIn("your hits do +", edge["text"])
                else:
                    self.assertEqual(edge["who"], "foe")
                    self.assertIn("its hits do +", edge["text"])
                seen.add(edge["who"])
        self.assertTrue(seen, "no challenge was shown")

    def test_a_player_who_only_charges_loses_and_is_told_why(self):
        stage, roll, ladder = run("ocean", 5, moves=lambda bubble, options: "charge")
        self.assertFalse(stage.won)
        self.assertEqual([c["word"] for c in ladder.cards],
                         ["blaze", "old shell", "clover"])
        self.assertEqual(ladder.cards[2]["defended"], 1)
        reasons = [spec for spec in stage.panels if spec.get("kind") == "lost"][-1]["list"]
        self.assertTrue(any("GRASS" in reason for reason in reasons))   # the element
        self.assertTrue(any("without a guard" in reason for reason in reasons))
        printed = " ".join(line for line in roll.sheets[-1] if isinstance(line, str))
        self.assertIn("NO SEAT", printed)
        self.assertIn("without a guard", " ".join(printed.split()))

    def test_the_blood_a_display_keeps_matches_the_rules_all_the_way_up(self):
        # Script.round asserts it after every round; this is forty ladders of it.
        for seed in range(40):
            run("hotpot", seed)
            run("ocean", seed, moves=lambda bubble, options: random.Random(seed).choice(
                [o["act"] for o in options if not o["off"]]))

    def test_nothing_printed_is_wider_than_the_paper_in_either_language(self):
        for code, word in (("en", "a very long word!"), ("zh", "期末周的室友们啊")):
            language.choose(code)
            for seed in range(12):
                stage, roll, ladder = run(word, seed, stop_at=seed % 3)
                for sheet in roll.sheets:
                    for line in sheet:
                        if isinstance(line, str):
                            self.assertLessEqual(receipts.columns(line), receipts.WIDTH, line)

    def test_round_30_every_line_any_slip_can_print_fits_the_paper_after_centring(self):
        """A model's card printed "IMAGINED BY THE MODEL IN THIS BOX": 33 columns, and the printer put the X on a line
        of its own. The width tests above only ever made cards the program had chosen, so that line never ran. Here
        every slip (the hatch card, the board card at each seat, the result at each seat and lost from each seat) is
        built in both languages for a model's card, a program's and a house champion's, ordinary, shiny and secret,
        with the longest names, the biggest numbers and every title, and each line is measured as it will go to the
        printer, centred, a wide character counted as two."""
        def fill(code, key, longest):
            tpl = words.SAYS[key][code]
            names = {f for _, f, _, _ in string.Formatter().parse(tpl) if f}
            return {n: (longest if n in ("name", "out") else 999) for n in names}
        traits = {"element": "water", "size": "medium", "temper": "sly", "special": "venom"}
        tally = {"hits": 99, "lost": 99, "big": 99, "wasted": 99, "poisoned": True, "sudden": True, "rounds": 99}
        for code in language.LANGUAGES:
            language.choose(code)
            longest_title = max(rules.TITLE_IDS, key=lambda k: receipts.columns(words.say(f"title {k}")))
            for word, station in (("WWWWWWWWWWWWWWWW", False), ("\u671f\u672b\u5468\u7684\u5ba4\u53cb\u4eec\u554a", False),
                                  ("x", False), ("old shell", True), ("blaze", True), ("clover", True)):
                for by in ("model", "program"):
                    for shiny, secret in ((False, False), (True, False), (False, True)):
                        for key in (rules.TITLE_IDS if word.startswith("W") and by == "model" and not shiny else (longest_title,)):
                            made = rules.new_card(word, traits, by=by, station=station)
                            made.update(shiny=shiny, secret=secret, no=999, title=key, title_fill=fill(code, f"why {key}", word),
                                        seated="23:59", day="2026-12-31", at="23:59")
                            title, why = words.say(f"title {key}"), words.say(f"why {key}", **fill(code, f"why {key}", word))
                            sheets = [arena.card_slip(made, rules.Fighter(made))] + [arena.board_slip(made, s) for s in range(3)]
                            sheets += [arena.result_slip(made, s, title, out=made, why=why) for s in range(3)]
                            me = rules.Fighter(made)
                            sheets += [arena.result_slip(made, None, title, lost=(me, me, tally, k), why=why) for k in range(3)]
                            for sheet in sheets:
                                for line in sheet:
                                    if isinstance(line, str):
                                        self.assertLessEqual(receipts.columns(line), receipts.WIDTH, (code, by, line))
            # and every fixed line the slips centre (centring never folds), whether or not a run above reached it
            source = inspect.getsource(arena)
            centred = set(re.findall(r'say\("(paper [a-z ]+)"', source)) - {"paper next", "paper out", "paper pin yours", "paper lost to"}
            self.assertIn("paper by model", centred)
            for key in centred:
                text = words.SAYS[key][code]
                if "{" not in text:
                    self.assertLessEqual(receipts.columns(arena.on_paper(text)), receipts.WIDTH, (code, key))
        language.choose("en")

    def test_no_line_on_a_card_is_one_character_left_over(self):
        """A fact too long for the paper breaks after its colon, not mid-word.

        "绝招 剧毒：之后每回合对方掉 2 点" and then "血" on a line of its
        own is what the plain fold printed.
        """
        for code in ("zh", "en"):
            language.choose(code)
            for temper in rules.TEMPERS:
                for special in rules.SPECIALS:
                    made = card(temper=temper, special=special)
                    for line in arena.card_slip(made, rules.Fighter(made)):
                        if isinstance(line, str) and line.strip():
                            self.assertGreater(receipts.columns(line.strip()), 2, line)
                            self.assertLessEqual(receipts.columns(line), receipts.WIDTH, line)

    def test_the_card_is_printed_when_it_hatches_and_carries_the_creature(self):
        stage, roll, ladder = run("hotpot", 1)
        first = roll.sheets[0]
        self.assertTrue(any(isinstance(line, creature.Picture) for line in first))
        text = " ".join(line for line in first if isinstance(line, str))
        self.assertIn("HOTPOT", text)
        self.assertIn("MADE BY PROGRAM", text)   # the summoner is off in tests
        self.assertLess(stage.calls.index("hatched"), stage.calls.index("open"))

    def test_an_empty_word_and_a_word_on_the_ladder_are_both_refused(self):
        stage = Script(["   ", "OLD SHELL", "hotpot"])
        run(stage=stage)
        self.assertEqual(stage.asked, 3)

    def test_what_is_typed_is_cut_to_what_the_paper_can_carry(self):
        self.assertEqual(arena.tidy("  two   words \n"), "two words")
        self.assertEqual(receipts.columns(arena.tidy("期末周的室友们啊啊啊啊")), 16)
        self.assertEqual(arena.tidy("a\x07b\x1b[2J"), "ab[2J")
        self.assertEqual(arena.tidy(None), "")

    def test_a_sly_champion_shows_question_marks_and_no_forecast(self):
        ladder = arena.Ladder(os.devnull)
        stage, roll, ladder = run("hotpot", 2, ladder=ladder, stop_at=1)
        hidden = [turn for turn in stage.seen_turns if turn[0] == words.say("hidden")]
        if stage.calls.count("open") >= 2:
            self.assertTrue(hidden)
            # its buttons read as on any other round: the rule of each move, never a forecast
            shown = {o["act"]: o["note"] for turn in stage.seen_turns if turn not in hidden
                     for o in turn[2] if not o["off"]}
            for _, _, options in hidden:
                for option in options:
                    if not option["off"]:
                        self.assertEqual(option["note"], shown.get(option["act"], option["note"]))
                        if option["act"] != "special":
                            self.assertEqual(option["note"], words.note(option["act"]))

    def test_the_ladder_is_remembered_and_a_broken_file_starts_it_over(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ladder.json")
            ladder = arena.Ladder(path)
            out = ladder.take(1, rules.new_card("bagel"))
            self.assertEqual(out["word"], "clover")
            again = arena.Ladder(path)
            self.assertEqual([c["word"] for c in again.cards], ["blaze", "bagel", "old shell"])
            self.assertTrue(again.taken("BAGEL"))
            with open(path, "w") as file:
                file.write("{ not json")
            self.assertEqual(arena.Ladder(path).cards, rules.default_thrones())
            with open(path, "w") as file:
                json.dump({"cards": [dict(rules.new_card("x"), element="metal")] * 3}, file)
            self.assertEqual(arena.Ladder(path).cards, rules.default_thrones())

    def test_a_ladder_that_cannot_be_written_does_not_stop_the_run(self):
        ladder = arena.Ladder("/nowhere/at/all/ladder.json")
        stage, roll, ladder = run("hotpot", 1, ladder=ladder, stop_at=2)
        self.assertEqual(len(ladder.cards), 3)


class Stages(unittest.TestCase):
    def calls(self, kind):
        return {
            name: list(inspect.signature(member).parameters)[1:]
            for name, member in inspect.getmembers(kind, inspect.isfunction)
            if not name.startswith("_")
        }

    def test_both_stages_take_the_same_calls(self):
        """A call one stage has and the other lacks is invisible until
        somebody is standing at the printer. The chapter learned this once."""
        import arena_web

        terminal, browser = self.calls(arena_stage.Terminal), self.calls(arena_web.Browser)
        self.assertEqual(terminal, browser)
        script = self.calls(Script)
        for name, parameters in terminal.items():
            self.assertEqual(script.get(name), parameters, name)

    def test_the_terminal_plays_a_whole_run(self):
        import contextlib
        import io

        class Keys:
            LETTERS = "ABCDEFGH"

            def prompt(self, written, limit=20):
                return "hotpot"

            def wait_for_choice(self, labels, letters=None, say=None):
                return 0

        with contextlib.redirect_stdout(io.StringIO()) as out:
            with tempfile.TemporaryDirectory() as folder:
                arena.one_run(Roll(), arena_stage.Terminal(Keys()),
                              arena.Ladder(os.path.join(folder, "l.json")), rng=random.Random(4))
        self.assertIn("hotpot", out.getvalue())
        self.assertIn("WORDLINGS", out.getvalue())

    def test_the_terminal_plays_a_whole_visit_title_to_goodbye(self):
        import contextlib
        import io

        class Keys:
            LETTERS = "ABCDEFGH"

            def prompt(self, written, limit=20):
                return "hotpot"

            def wait_for_choice(self, labels, letters=None, say=None):
                return 0

        with contextlib.redirect_stdout(io.StringIO()) as out:
            with tempfile.TemporaryDirectory() as folder:
                arena.one_visit(Roll(), arena_stage.Terminal(Keys()),
                                arena.Ladder(os.path.join(folder, "l.json")), rng=random.Random(4))
        said = out.getvalue()
        for key in ("tagline", "press start", "thanks", "at the printer", "play again"):
            self.assertIn(words.say(key), said, key)
        self.assertIn(words.say("how to play", n=4, of=4), said)
        self.assertIn(words.say("howto energy"), said)
        self.assertLess(said.index(words.say("press start")), said.index(words.say("how to play", n=1, of=4)))
        self.assertLess(said.index(words.say("how to play", n=4, of=4)), said.index(words.say("thanks")))


def visit(stage, seed=1):
    with tempfile.TemporaryDirectory() as folder:
        ladder = arena.Ladder(os.path.join(folder, "ladder.json"))
        before = json.dumps(ladder.cards, sort_keys=True)
        roll = Roll()
        try:
            arena.one_visit(roll, stage, ladder, rng=random.Random(seed))
            ended = None
        except arena.Abandoned as gone:
            ended = gone
        return roll, ladder, before, ended


class Visit(unittest.TestCase):
    """The frame a showcase game has round its play: a title that plays to the
    room, how to play, a goodbye, and a way back when nobody is there."""

    def test_the_title_shows_only_the_chosen_few(self):
        # a dozen picked by eye, each drawn as itself: a cast word in its own element or a common animal, never a mix of parts
        self.assertEqual(len(arena.TITLE_CAST), 12)
        for word, element in arena.TITLE_CAST:
            card = dict(rules.new_card(word, {"element": element, "size": "medium"}), shiny=False)
            self.assertNotEqual(creature.character_of(card), creature.INVENTED, word)
        for seed in range(20):
            spec = arena.title_spec(random.Random(seed))
            self.assertEqual(len(spec["creatures"]), arena.ON_THE_TITLE)
            self.assertTrue(set(spec["plain"]) <= {word for word, _ in arena.TITLE_CAST})
            self.assertFalse(any(view["shiny"] for view in spec["creatures"]))

    def setUp(self):
        language.choose("en")

    def test_a_visit_is_title_then_how_to_play_then_the_run_then_goodbye(self):
        stage = Script("hotpot")
        roll, ladder, _, ended = visit(stage)
        self.assertIsNone(ended)
        calls = [c for c in stage.calls if c in ("title", "howto", "lobby", "thanks")]
        self.assertEqual(calls, ["title", "howto", "howto", "howto", "howto", "lobby", "thanks"])
        self.assertEqual(stage.calls[-1], "thanks")
        self.assertEqual(stage.goodbye["name"], "HOTPOT")
        self.assertEqual(stage.goodbye["printer"], words.say("at the printer"))
        self.assertIn(words.MAKER["en"], stage.goodbye["credits"])
        self.assertEqual(stage.goodbye["line"], words.say("goodbye"))
        self.assertEqual(len(roll.sheets), 2)          # the frame prints nothing of its own

    def test_the_title_names_the_game_and_keeps_changing_its_creatures_while_nobody_is_there(self):
        stage = Script("hotpot", idle_titles=3)
        visit(stage)
        self.assertEqual(len(stage.titles), 4)
        self.assertEqual({spec["logo"] for spec in stage.titles}, {"WORDLINGS"})
        self.assertEqual(stage.titles[0]["tagline"], "Type a word. Hatch a monster. Take the throne.")
        shown = [tuple(spec["plain"]) for spec in stage.titles]
        self.assertGreater(len(set(shown)), 1)
        for spec in stage.titles:
            self.assertEqual(len(spec["creatures"]), arena.ON_THE_TITLE)
        self.assertEqual(stage.waits["title"], arena.ATTRACT_EVERY)

    def test_how_to_play_is_four_panels_of_a_few_words_and_one_press_skips_it(self):
        stage = Script("hotpot")
        visit(stage)
        self.assertEqual([spec["kind"] for spec in stage.howtos], ["hatch", "ring", "podium", "fight"])
        self.assertEqual(stage.howtos[2]["text"], "Beat a champion to take its seat. Climb to 1st!")
        fight = stage.howtos[3]
        self.assertEqual(fight["text"], "Read the bubble, then pick: Charge, Guard, Strike or Special.")
        self.assertEqual([key["act"] for key in fight["keys"]], list(rules.ACTS))
        self.assertEqual(fight["bubble"], words.say("will strike", n=rules.Fighter(rules.default_thrones()[2], 2).atk))
        self.assertIn("1 energy", fight["energy"])
        for spec in stage.howtos:
            self.assertLessEqual(len(spec["text"].split()), 10, spec["text"])
        self.assertEqual(stage.howtos[1]["text"], "FIRE beats GRASS. GRASS beats WATER. WATER beats FIRE.")
        self.assertEqual(len(stage.howtos[2]["seats"]), 3)
        self.assertEqual(len(stage.howtos[0]["paper"]), creature.W * creature.H)
        skipped = Script("hotpot", skip=True)
        visit(skipped)
        self.assertEqual(skipped.calls.count("howto"), 1)
        language.choose("zh")
        for spec in arena.howto_specs(arena.Ladder(os.path.join(tempfile.gettempdir(), "no", "l.json"))):
            self.assertLessEqual(len(spec["text"]), 20, spec["text"])

    def test_how_to_play_goes_back_a_page_and_from_the_first_to_the_title(self):
        stage = Script("hotpot", pages=[arena.NEXT, arena.BACK, arena.BACK, arena.NEXT, arena.NEXT, arena.BACK, arena.NEXT, arena.NEXT, arena.NEXT])
        visit(stage)
        self.assertEqual([spec["kind"] for spec in stage.howtos],
                         ["hatch", "ring", "hatch", "hatch", "ring", "podium", "ring", "podium", "fight"])
        self.assertEqual(stage.calls.count("title"), 2)                # BACK on the first page was the title again
        self.assertEqual(stage.calls.count("howto"), 9)                # then on to the run
        specs = arena.howto_specs(arena.Ladder(os.path.join(tempfile.gettempdir(), "no", "l.json")))
        self.assertEqual([spec["can_back"] for spec in specs], [True, True, True, True])
        self.assertTrue(all(spec["back"] == words.say("back") for spec in specs))
        offered = []

        class Keys:
            def wait_for_choice(self, labels, letters=None, say=None):
                offered.append(labels)
                return len(labels) - 1

        terminal = arena_stage.Terminal(Keys())
        terminal._line = lambda *a: None
        self.assertEqual(terminal.howto(specs[0]), arena.BACK)
        self.assertEqual(terminal.howto(specs[1]), arena.BACK)
        self.assertEqual(offered, [[specs[n]["next"], specs[n]["skip"], specs[n]["back"]] for n in (0, 1)])

    def test_nobody_there_mid_fight_goes_back_to_the_title_and_prints_and_saves_nothing(self):
        stage = Script("hotpot", quiet={"turn"}, there=False)
        roll, ladder, before, ended = visit(stage)
        self.assertIsInstance(ended, arena.Abandoned)
        self.assertIsInstance(ended, hardware.Restart)       # what play() starts over on
        self.assertEqual(stage.calls[-2:], ["still_there", "running"])   # given up, and the run is over
        self.assertFalse(stage.in_run)
        self.assertEqual(len(roll.sheets), 1)                # the card, printed at the hatching; no result
        self.assertEqual(json.dumps(ladder.cards, sort_keys=True), before)
        self.assertNotIn("thanks", stage.calls)

    def test_nobody_there_on_any_question_is_asked_about_and_an_answer_carries_on(self):
        for where in ("ask_word", "choose", "turn", "howto"):
            stage = Script("hotpot", quiet={where}, there=True)
            roll, ladder, before, ended = visit(stage)
            self.assertIsNone(ended, where)
            self.assertEqual(stage.calls.count("still_there"), 1, where)
            self.assertEqual(stage.calls[-1], "thanks", where)
            gone = Script("hotpot", quiet={where}, there=False)
            self.assertIsInstance(visit(gone)[3], arena.Abandoned, where)

    def test_every_clock_is_the_games(self):
        stage = Script("hotpot", quiet={"choose"})
        visit(stage)
        self.assertEqual(arena.IDLE_AFTER, 90)
        for question in ("ask_word", "choose", "turn", "howto"):
            self.assertEqual(stage.waits[question], arena.IDLE_AFTER, question)
        self.assertEqual(stage.waits["still_there"], arena.STILL_FOR)
        self.assertEqual(stage.waits["thanks"], arena.THANKS_FOR)
        self.assertEqual((arena.STILL_FOR, arena.THANKS_FOR), (10, 20))

    def test_the_page_stage_keeps_the_clock_a_touch_resets_it_and_answers_still_there(self):
        import collections as _c
        import queue as _q
        import threading as _t
        import time as _time

        page = arena_web.Browser.__new__(arena_web.Browser)
        page._last, page._commands, page._changed = 0, _c.deque(maxlen=80), _t.Condition()
        page._typed, page._backdrop = _q.Queue(), {"pending": None}
        started = _time.monotonic()
        with self.assertRaises(arena_stage.Idle):
            page.choose([{"label": "A"}], wait=0.2)
        self.assertGreaterEqual(_time.monotonic() - started, 0.2)
        # touches keep a question open past its wait, and then it is answered
        def touch_then_answer():
            for _ in range(3):
                _time.sleep(0.1)
                page._typed.put({"touch": True})
            page._typed.put({"id": page._last, "pick": 0})
        _t.Thread(target=touch_then_answer).start()
        self.assertEqual(page.choose([{"label": "A"}], wait=0.25), 0)
        self.assertFalse(page.still_there(arena.still_spec(10), wait=0.1))
        page._typed.put({"touch": True})
        self.assertTrue(page.still_there(arena.still_spec(10), wait=1))
        self.assertFalse(page.thanks({"title": "x"}, wait=0.1))
        page._typed.put({"id": 999, "go": True})          # start is start, whichever title it was for
        self.assertTrue(page.title({"logo": "x"}, wait=1))

    def test_the_game_is_called_wordlings_wherever_a_player_sees_its_name(self):
        for lang, called in (("en", "WORDLINGS"), ("zh", "WORDLINGS")):   # one name in both languages
            language.choose(lang)
            self.assertEqual(words.say("arena"), called)
            self.assertEqual(words.say("tab title"), "Wordlings")
            self.assertEqual(words.for_the_page()["arena"], called)
            made = card(word="hotpot")
            slip = arena.card_slip(made, rules.Fighter(made))
            self.assertIn(called, "\n".join(line for line in slip if isinstance(line, str)))
            result = arena.result_slip(made, 2, "x", out=card(word="other"))
            self.assertIn(called, "\n".join(line for line in result if isinstance(line, str)))
        language.choose("en")
        with open(os.path.join(arena_web.PAGE, "index.html"), "rb") as file:
            self.assertIn("<title>Wordlings</title>", arena_web.first_paint(file.read()).decode("utf-8"))


class Art(unittest.TestCase):
    def test_the_comfyui_workflows_say_what_the_art_notes_say(self):
        """A prompt is written twice: where it is explained and where it is run.

        `docs/ART.md` is the one people read. A workflow in `docs/comfyui`
        whose words have drifted from it would make a picture the notes do
        not describe, and the notes are the record of where a picture came
        from.
        """
        import glob
        import re

        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "docs", "ART.md"), encoding="utf-8") as file:
            written = re.findall(r"```text\n(.*?)\n```", file.read(), re.S)
        allowed = set(written) | {a + ", " + b for a in written for b in written}
        workflows = sorted(glob.glob(os.path.join(here, "docs", "comfyui", "*.json")))
        self.assertEqual(len(workflows), 5)
        for path in workflows:
            with open(path, encoding="utf-8") as file:
                nodes = json.load(file)["nodes"]
            prompts = [n["widgets_values"][0] for n in nodes if n["type"] == "CLIPTextEncode"]
            self.assertEqual(len(prompts), 2, path)
            for prompt in prompts:
                self.assertIn(prompt, allowed, path)
            saved = [n["widgets_values"][0] for n in nodes if n["type"] == "SaveImage"]
            name = os.path.splitext(os.path.basename(path))[0]
            self.assertEqual(saved, ["arena/" + name], path)

    def test_the_podium_is_one_tower_at_three_heights(self):
        """First place stands highest, and the three are plainly one set.

        The three pictures are cut from one generated tower, so they are the
        same width; what tells the places apart is only how tall each is.
        """
        import struct

        sizes = []
        for place in (1, 2, 3):
            with open(os.path.join(arena_web.PAGE, "art", f"podium-{place}.png"), "rb") as file:
                sizes.append(struct.unpack(">II", file.read(24)[16:]))
        self.assertEqual(len({width for width, _ in sizes}), 1)
        self.assertGreater(sizes[0][1], sizes[1][1])
        self.assertGreater(sizes[1][1], sizes[2][1])


class Music(unittest.TestCase):
    """The tunes are written as text, so what is wrong with one can be read."""

    def setUp(self):
        import re

        with open(os.path.join(arena_web.PAGE, "music.js"), encoding="utf-8") as file:
            self.source = file.read()
        with open(os.path.join(arena_web.PAGE, "game.js"), encoding="utf-8") as file:
            self.game = file.read()
        # name: { ... }, as far as the brace that closes it. No tune has a brace inside.
        self.tunes = dict(re.findall(r"^    (\w+): \{(.*?)\},?$", self.source, re.S | re.M))

    def voices(self, body):
        import re

        found = {}
        for voice in ("lead", "back", "bass", "drum"):
            line = re.search(voice + r":((?:\s*\"[^\"]*\"\s*\+?)+)", body)
            if line:
                found[voice] = [bar.split() for bar in "".join(re.findall(r'"([^"]*)"', line.group(1))).split("|")]
        return found

    def test_every_tune_the_game_asks_for_is_written(self):
        import re

        asked = set(re.findall(r'"(\w+)"', " ".join(re.findall(r"tunes\.play\(([^;]*)\);", self.game))))
        self.assertTrue({"lobby", "hatch", "born", "battle", "boss", "victory", "defeat", "champion", "calm"} <= asked, asked)
        for name in asked:
            self.assertTrue(name in self.tunes or f"TUNES.{name} =" in self.source, name)

    def test_every_voice_of_a_tune_is_as_long_as_the_others_and_only_notes(self):
        import re

        self.assertGreaterEqual(len(self.tunes), 9)
        for name, body in self.tunes.items():
            voices = self.voices(body)
            self.assertIn("lead", voices, name)
            self.assertEqual(len({len(bars) for bars in voices.values()}), 1, name)
            for voice, bars in voices.items():
                for bar in bars:
                    # A bar is split evenly, so it has to hold a count that divides a bar of four beats.
                    self.assertIn(len(bar), (1, 2, 4, 8, 16), (name, voice, bar))
                    for thing in bar:
                        ok = r"[ksh]+|[.-]" if voice == "drum" else r"[A-G][#b]?[1-7]|[.-]"
                        self.assertTrue(re.fullmatch(ok, thing), (name, voice, thing))

    def test_a_tune_that_is_played_once_says_what_follows_and_one_that_loops_does_not(self):
        for name, body in self.tunes.items():
            self.assertNotEqual("loop: true" in body, "then:" in body, name)

    def test_the_page_loads_the_music_before_the_game_and_serves_it(self):
        with open(os.path.join(arena_web.PAGE, "index.html"), encoding="utf-8") as file:
            page = file.read()
        self.assertLess(page.index("music.js"), page.index("game.js"))
        self.assertIn("/music.js", arena_web.FILES)

    def test_one_button_silences_the_effects_and_the_music_together(self):
        # the speaker in the top bar is the master over the settings menu's two switches
        self.assertIn('const on = !(sound.music || sound.effects); setSound("music", on); setSound("effects", on);', self.game)

    def test_music_and_effects_are_remembered_and_mute_for_tests_saves_nothing(self):
        self.assertIn('if (!MUTED) localStorage[kind] = on ? "1" : "0";', self.game)
        self.assertIn('MUTED ? false : localStorage.music !== "0"', self.game)


class Menu(unittest.TestCase):
    """The settings menu and the help card: the page draws them, the words are the game's, in both languages."""

    def test_both_languages_have_every_word_of_the_menu_and_the_help(self):
        for chosen in ("en", "zh"):
            language.chosen = chosen
            try:
                page = words.for_the_page()
                self.assertTrue(all(page["menu"].values()), chosen)
                self.assertEqual(len(page["help"]["actions"]), 4)
                self.assertEqual(page["help"]["wheel"], ["fire", "grass", "water", "fire"])
                self.assertIn(str(rules.EDGE), page["help"]["edge"])
                self.assertIn(words.MAKER[chosen], page["menu"]["foot"])
            finally:
                language.chosen = "en"

    def test_the_help_says_the_moves_as_the_buttons_do(self):
        card = words.help_card()
        self.assertEqual([line for _, _, line in card["actions"]],
                         [words.say(k) for k in ("note charge", "note guard", "note strike", "needs 3")])


    def test_the_help_has_a_glossary_of_every_temper_and_special_in_the_game_s_own_lines(self):
        for chosen in ("en", "zh"):
            language.chosen = chosen
            try:
                card = words.help_card()
                self.assertEqual(len(card["tabs"]), 4)                # round 23: and MORE
                self.assertEqual([t for t, _, _ in card["tempers"]], list(rules.TEMPERS))
                self.assertEqual([sp for sp, _, _ in card["specials"]], list(rules.SPECIALS))
                for ident, shown, line in card["tempers"] + card["specials"]:
                    # the game's own line; SLY's goes on to say it sometimes hides its move
                    self.assertEqual((shown, line), (words.name(ident), words.does(ident) + (words.say("sly hides") if ident == "sly" else "")))
            finally:
                language.chosen = "en"

    def test_full_screen_is_a_row_of_the_settings_and_the_f_key(self):
        page = words.for_the_page()
        self.assertTrue(page["menu"]["full_screen_row"])
        self.assertIn("F", [key for key, _ in page["help"]["keys"]])
        with open(os.path.join(arena_web.PAGE, "game.js"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("requestFullscreen", text)
        self.assertIn("fullscreenchange", text)
        self.assertIn("if (fullAble()) row(M.full_screen_row", text)   # hidden where the browser cannot

    def test_a_creature_is_named_in_a_sentence_as_its_card_shows_it(self):
        self.assertEqual(words.name_of({"name": "lava"}), "LAVA")
        self.assertEqual(words.name_of({"name": "火锅"}), "火锅")

    def test_the_still_there_button_shows_its_enter_key(self):
        with open(os.path.join(arena_web.PAGE, "game.js"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("b.appendChild(top); keycap(b, W.key_enter); card.appendChild(b);", text)

    def test_no_native_tooltips_anywhere(self):
        """A hovering browser tooltip is not the game's own look: names for screen readers go in aria-label."""
        import re
        for file in ("game.js", "index.html"):
            with open(os.path.join(arena_web.PAGE, file), encoding="utf-8") as f:
                text = f.read()
            self.assertIsNone(re.search(r"(?<!document)\.title\s*=|\stitle=|setAttribute\(\s*[\"']title", text), file)

class Look(unittest.TestCase):
    """The rules written at the top of style.css, for the ones a test can check:
    a small screen shown a whole number of times as large, whole pixels, named
    colours in two colourways (soda the default), two fonts with their
    licences, and a podium, backdrop and fighters' pads drawn by the program."""

    def setUp(self):
        with open(os.path.join(arena_web.PAGE, "style.css"), encoding="utf-8") as file:
            self.whole = file.read()
        # The comments are prose, and prose may say "5px" or "#fff".
        self.sheet = re.sub(r"/\*.*?\*/", "", self.whole, flags=re.S)
        self.ways = dict(re.findall(r"html\.(\w+) \{([^}]*)\}", self.sheet))
        self.shared = re.search(r"\nhtml \{([^}]*)\}", self.sheet).group(1)
        self.rules = re.sub(r"html(?:\.\w+)? \{[^}]*\}", "", self.sheet)
        with open(os.path.join(arena_web.PAGE, "game.js"), encoding="utf-8") as file:
            self.game = file.read()

    def test_the_page_is_drawn_small_and_shown_a_whole_number_of_times_as_large(self):
        self.assertRegex(self.sheet, r"#app \{[^}]*width: 504px; height: 286px;[^}]*scale\(var\(--k, 3\)\)")
        self.assertIn("const k = Math.max(1, Math.floor(", self.game)

    def test_every_length_is_a_whole_number_of_pixels(self):
        for line in self.sheet.splitlines():
            self.assertNotRegex(line, r"(?<![\w.])-?\d*\.\d+px", line.strip())

    def test_a_colour_is_only_ever_written_where_it_is_named(self):
        self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b", self.rules), [])
        # what is left is light and shade laid over a named colour: white or black, see-through
        for colour in re.findall(r"rgba?\([^)]*\)", self.rules):
            self.assertRegex(colour.replace(" ", ""), r"rgba\((255,255,255|0,0,0),\.\d+\)", colour)
        given = self.sheet
        # a few lengths are set from game.js, one creature or one screen at a time
        for name in ("--k", "--topx", "--botx", "--lx", "--rx", "--side"):
            self.assertIn(f'setProperty("{name}"', self.game, name)
            given += name + ":"
        for name in set(re.findall(r"var\((--[\w-]+)", self.sheet)):
            self.assertIn(name + ":", given, name)

    def test_soda_is_the_default_and_every_colourway_names_the_same_colours(self):
        self.assertEqual(set(self.ways), {"soda", "strawberry"})
        self.assertIn('|| localStorage.look || "soda"', self.game)
        names = {way: set(re.findall(r"(--[\w-]+):", body)) for way, body in self.ways.items()}
        self.assertEqual(names["soda"], names["strawberry"])

    def test_nothing_is_blurred_and_nothing_is_bold(self):
        self.assertNotIn("blur(", self.sheet)
        self.assertNotIn("font-weight", self.sheet)
        for shadows in re.findall(r"(?:box|text)-shadow: ([^;]+);", self.sheet) + re.findall(r"--frame: ([^;]+);", self.sheet):
            for shadow in re.split(r",(?![^(]*\))", shadows):
                lengths = re.findall(r"(?<![\w(,.])-?[\d.]+(?:px)?(?![\w%.])", re.sub(r"(?:rgba?|var)\([^)]*\)", "", shadow))
                if len(lengths) > 2:
                    self.assertEqual(float(lengths[2].replace("px", "")), 0, shadow)
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*border-radius[^{}]*)\}", self.sheet):
            self.assertIn("border-radius: 0", body, selector)

    def test_two_fonts_each_served_with_its_licence_beside_it_and_no_others(self):
        # Fusion Pixel for every word, Press Start 2P for the blocky capitals
        self.assertEqual(sorted(set(re.findall(r'url\("([^"]+)"\)', self.sheet)) - {"favicon.png"}), ["font/PressStart2P-Regular.ttf", "pixel.woff2"])
        licences = {"pixel.woff2": "OFL.txt", "font/PressStart2P-Regular.ttf": "PressStart2P-OFL.txt"}
        loaded = set()
        for url, licence in licences.items():
            name, kind = arena_web.FILES["/" + url]
            loaded.add(os.path.basename(name))
            with open(os.path.join(arena_web.PAGE, name), "rb") as file:
                self.assertIn(file.read(4), (b"wOF2", b"\x00\x01\x00\x00"), url)
            with open(os.path.join(arena_web.PAGE, "font", licence), encoding="utf-8") as file:
                self.assertIn("SIL OPEN FONT LICENSE", file.read().upper(), licence)
        fonts = {name for name in os.listdir(os.path.join(arena_web.PAGE, "font")) if name.endswith((".ttf", ".otf", ".woff", ".woff2"))}
        self.assertEqual(fonts, loaded)
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "README.md"), encoding="utf-8") as file:
            readme = file.read()
        for credit in ("Fusion Pixel", "Press Start 2P"):
            self.assertIn(credit, readme)

    def test_the_backdrop_and_the_podium_are_drawn_by_the_program(self):
        # no picture is needed: the sky, hills and toy-block steps are drawn here
        self.assertNotRegex(self.game, r"\.(png|jpg|webp)\b")
        self.assertIn("function backdrop(which)", self.game)

    def test_the_podium_steps_stand_eight_pixels_apart(self):
        self.assertIn("let STEP_INC = 8;", self.game)
        self.assertIn("sizeSteps(8);", self.game)

    def test_a_fighter_stands_on_a_pad_a_third_wider_than_it_is(self):
        self.assertIn("Math.round((rx - lx) * 1.3 / 2)), h = 14", self.game)





class RoundTwelve(unittest.TestCase):
    """The audit of the whole visit: names, champions, the fight's words, keys, labels and line colours."""

    def setUp(self):
        language.choose("en")

    def test_the_house_champions_are_three_cast_creatures_with_names_that_fit(self):
        thrones = rules.default_thrones()
        self.assertEqual([c["word"] for c in thrones], ["blaze", "old shell", "clover"])
        self.assertEqual([creature.character_of(c) for c in thrones], ["dragon", "turtle", "bunny"])
        self.assertEqual([c["element"] for c in thrones], ["fire", "water", "grass"])
        # the stats and tempers they had before
        self.assertEqual([(c["size"], c["temper"], c["special"]) for c in thrones],
                         [("large", "hot", "burst"), ("medium", "sly", "pierce"), ("small", "steady", "heal")])
        self.assertEqual([words.name_of(c) for c in thrones], ["BLAZE", "OLD SHELL", "CLOVER"])
        language.choose("zh")
        self.assertEqual([words.name_of(c) for c in thrones], ["烈焰", "老壳", "三叶"])

    def test_the_page_leaves_a_creatures_name_in_a_sentence_as_its_card_shows_it(self):
        """'Old Shell will guard' beside a plate saying OLD SHELL: the page re-cased names; it must not."""
        js = open(os.path.join(os.path.dirname(__file__), "arena_page", "standin.js"), encoding="utf-8").read()
        names = js[js.index("const NAMES"):js.index("];", js.index("const NAMES"))]
        for c in rules.default_thrones():
            self.assertNotIn(words.name_of(c), names)
        self.assertNotIn("title(name)", js)
        self.assertEqual(words.say("did guard", name=words.name_of(rules.default_thrones()[1])), "OLD SHELL guards.")

    def test_a_ladder_saved_with_the_old_house_names_still_loads_renamed(self):
        old = rules.default_thrones()
        for card, was in zip(old, ["last train", "night guard", "training dummy"]):
            card["word"] = card["name"] = was
        old[1] = dict(rules.new_card("bagel"), defended=2)          # somebody's own creature stays as it is
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ladder.json")
            with open(path, "w", encoding="utf-8") as file:
                json.dump({"cards": old}, file)
            ladder = arena.Ladder(path)
        self.assertEqual([c["word"] for c in ladder.cards], ["blaze", "bagel", "clover"])
        self.assertEqual(ladder.cards[1]["defended"], 2)
        self.assertEqual(creature.character_of(ladder.cards[0]), "dragon")

    def test_a_round_is_told_in_sentences_and_a_special_is_shouted_in_the_languages_own_marks(self):
        me, foe = rules.Fighter(rules.new_card("hotpot", {"special": "heal"}), None), rules.Fighter(rules.default_thrones()[2], 2)
        me.qi, me.hp = rules.MAX_QI, 1
        steps = [arena.step_view(step, me) for step in rules.resolve(me, foe, "special", "guard")]
        special = next(step for step in steps if step["kind"] == "special")
        self.assertEqual(special["shout"], "HEAL!")
        for step in steps:
            for line in step["lines"]:
                self.assertNotIn("【", line)
                self.assertTrue(line.endswith("."), line)
        language.choose("zh")
        me.qi = rules.MAX_QI
        steps = [arena.step_view(step, me) for step in rules.resolve(me, foe, "special", "guard")]
        self.assertEqual(next(s for s in steps if s["kind"] == "special")["shout"], "【治愈】")

    def test_every_key_the_run_offers_has_an_icon(self):
        stage = Script("hotpot", stop_at=2)
        offered = []
        choose = stage.choose
        stage.choose = lambda options, wait=None: (offered.extend(options), choose(options, wait))[1]
        run(stage=stage)
        self.assertTrue(offered)
        for option in offered:
            self.assertIn(option.get("icon"), ("play", "stop") + tuple(arena.REWARD_ICON.values()), option["label"])

    def test_the_card_and_the_lost_screen_label_their_numbers(self):
        card = rules.new_card("hotpot", {"size": "large"})
        shown = arena.card_panel(card, rules.Fighter(card, None))["card"]
        self.assertEqual(shown["labels"], {"hp": "HP", "atk": "STRIKE", "qi": "ENERGY"})
        self.assertEqual(shown["size"], "SIZE LARGE")
        self.assertEqual(words.for_the_page()["energy"], "ENERGY")
        stage, _, _ = run("ocean", 5, moves=lambda bubble, options: "charge")
        lost = next(spec for spec in stage.panels if spec.get("kind") == "lost")
        self.assertEqual(lost["hp_label"], "HP")
        self.assertRegex(lost["hp"], r"^0/\d+$")

    def test_inner_lines_are_a_darker_shade_of_the_colour_under_them(self):
        import colorsys
        for card in [rules.new_card(word, {"element": element, "size": "medium"}) for word, element in arena.TITLE_CAST] + rules.default_thrones():
            palette = creature.draw(card).palette
            for letter in "btlp":
                if letter not in palette:
                    continue
                under, line = palette[letter], palette[creature.SHADE[letter]]
                rgb = lambda hex_: [int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)]
                (h1, s1, v1), (h2, s2, v2) = colorsys.rgb_to_hsv(*rgb(under)), colorsys.rgb_to_hsv(*rgb(line))
                self.assertLess(v2, v1, (card["word"], letter))
                if max(rgb(under)) - min(rgb(under)) >= 0.08:      # a colour: the same hue
                    self.assertLess(min(abs(h1 - h2), 1 - abs(h1 - h2)), 0.03, (card["word"], letter, under, line))
                else:                                               # white or grey: no colour of its own either
                    self.assertLess(max(rgb(line)) - min(rgb(line)), 0.3, (card["word"], letter, line))


class RoundThirteen(unittest.TestCase):
    def setUp(self):
        language.choose("en")

    def test_quit_while_ahead_only_comes_from_stopping(self):
        stats = {"wins": 1, "hits_taken": 2, "blocks": 1, "specials": 0, "guards": 2, "rounds": 4, "strikes": 2}
        self.assertEqual(rules.title_of(stats, 2), "enough")          # stopped on 3rd place
        self.assertEqual(rules.title_of(stats, None), "went for it")  # went on and lost
        self.assertEqual(words.say("title went for it"), "ALL IN")
        for seed in range(12):        # whole runs: a lost run with a win in it never says it quit
            stage, roll, ladder = run("hotpot", seed, stop_at=-1)
            lost = [spec for spec in stage.panels if spec.get("kind") == "lost"]
            if lost:
                self.assertNotEqual(lost[0]["badge"], words.say("title enough"))

    def test_the_rest_and_the_seat_bonus_are_said_plainly(self):
        self.assertEqual(words.say("rested short", n=4, hp=8, max=12), "Rested +4 HP, now\u00a08/12")   # "now" kept with its number
        old_shell = rules.default_thrones()[1]
        card = arena.card_panel(old_shell, rules.Fighter(old_shell, 1))["card"]
        seat = [line for line in card["lines"] if line["tag"] == "SEAT BONUS"]
        self.assertEqual(seat[0]["text"], "+3 HP for holding 2ND PLACE")


class RoundFourteen(unittest.TestCase):
    def setUp(self):
        language.choose("en")

    def test_every_hint_word_comes_out_the_element_it_was_offered_for(self):
        # the lobby says "type a word that feels like Grass: cactus, melon, bamboo"; taking the hint must work,
        # whatever the model reads into the word, in both languages
        walked = 0
        for element in rules.ELEMENTS:
            for lang in ("en", "zh"):
                language.choose(lang)
                for word in re.split(r"[、,]\s*", words.say(f"examples {element}")):
                    other = next(e for e in rules.ELEMENTS if e != element)
                    self.assertEqual(rules.new_card(word, {"element": other})["element"], element, word)
                    reply = {"element": other, "line": "a line"}
                    self.assertEqual(summoner.summon(word, ask=lambda prompt, timeout: reply)["element"], element, word)
                    walked += 1
        self.assertEqual(walked, 18)

    def test_your_own_card_shows_what_it_has_left_out_of_its_most(self):
        seen = 0
        for seed in range(30):
            stage, _, _ = run("hotpot", seed)
            for spec in stage.panels:
                if spec.get("kind") != "versus":
                    continue
                have = re.search(r"♥(\d+)/(\d+)", spec["say"])
                hp, most = have.groups()
                self.assertEqual(spec["sides"][0]["hp"], f"{hp}/{most}" if hp != most else most)
                seen += hp != most
        self.assertGreater(seen, 0, "no run reached a challenge short of full HP")

    def test_the_printer_is_mentioned_only_when_there_is_one(self):
        card = rules.default_thrones()[0]
        self.assertEqual(arena.thanks_spec(card, printed=True)["printer"], words.say("at the printer"))
        self.assertNotIn("printer", arena.thanks_spec(card)["printer"].lower())
        self.assertTrue(hardware.ThermalPrinter.real)
        self.assertFalse(hardware.TerminalPrinter.real)

    def test_almost_every_word_is_a_creature_of_its_own(self):
        common = ("volcano lava magma hotpot sun summer rain puddle ocean sea ice snow bubble leaf carrot forest "
                  "flower spring moss garden seed sprout lamp lantern glow spark coffee tea pizza book music cloud "
                  "storm river mountain candy rocket guitar pillow bread").split()
        self.assertEqual(len(common), 40)
        drawn = {}
        for word in common:
            card = rules.new_card(word)
            first = creature.draw(card).pixels()
            self.assertEqual(first, creature.draw(rules.new_card(word)).pixels())   # the same word, the same creature
            drawn.setdefault(first, word)
        self.assertGreaterEqual(len(drawn), 35)
        # a word that is the creature still is it
        for word in ("slug", "snail", "蜗牛"):
            self.assertEqual(creature.character_of(rules.new_card(word, {"element": "fire"})), "slug")
        for word in ("volcano", "lava", "hotpot", "火锅", "sun", "rain"):
            self.assertEqual(creature.character_of(rules.new_card(word)), creature.INVENTED, word)

    def test_no_space_after_a_name_in_chinese(self):
        with open(words.__file__, encoding="utf-8") as source:
            text = source.read()
        self.assertFalse(re.search(r"\{(name|out|victim)\} [一-鿿【「]", text))

    def test_the_house_champions_carry_no_unexplained_count(self):
        with tempfile.TemporaryDirectory() as folder:
            ladder = arena.Ladder(os.path.join(folder, "ladder.json"))
            for card in ladder.cards:
                card["defended"] = 2
            for view in arena.seat_views(ladder):
                self.assertNotIn("·", view["sub"])
            mine = dict(rules.new_card("hotpot"), defended=2)
            ladder.cards[1] = mine
            self.assertIn(words.say("held", n=2), arena.seat_views(ladder)[1]["sub"])

    def test_glasses_never_bridge_the_sky_between_eye_stalks(self):
        slug = rules.new_card("slug", {"element": "fire"})
        self.assertEqual(slug["look"]["extra"], "glasses")
        plain = dict(slug, look=dict(slug["look"], extra="none"))
        self.assertEqual(creature.draw(slug).pixels(), creature.draw(plain).pixels())



class Blocklist(unittest.TestCase):
    """Round 18: a rude word is refused kindly, before the model, the ladder, the log or the paper sees it."""

    def tearDown(self):
        language.choose("en")

    def test_rude_words_are_refused_in_both_languages(self):
        for chosen, rude, then in (("en", "Fuck", "hotpot"), ("en", "big ass", "hotpot"), ("en", "sh1t", "hotpot"),
                                   ("zh", "傻逼", "火锅"), ("zh", "你个傻逼", "火锅"), ("zh", "他妈的", "火锅")):
            language.choose(chosen)
            seen, logged = [], []
            spy = lambda word, log=None: (seen.append(word), summoner.summon(word, ask=lambda *a, **k: None, log=log))[1]
            with tempfile.TemporaryDirectory() as folder:
                ladder, stage, roll = arena.Ladder(os.path.join(folder, "ladder.json")), Script([rude, then]), Roll()
                arena.one_run(roll, stage, ladder, summon=spy, rng=random.Random(1), note=logged.append)
                self.assertEqual(stage.asked, 2, rude)
                self.assertEqual(stage.refusal, words.say("word blocked"), rude)
                self.assertNotIn(rude, stage.refusal)
                self.assertEqual((stage.egg_word, seen), (then, [then]), rude)
                self.assertFalse(ladder.taken(rude), rude)
                self.assertNotIn(rude, json.dumps([ladder.cards, logged, roll.sheets], ensure_ascii=False, default=str), rude)

    def test_innocent_words_still_hatch(self):
        for word in ("class", "grass", "assassin", "Scunthorpe", "cocktail", "Dickens", "glasses", "bass",
                     "passes", "therapist", "raccoon", "snigger", "shiitake", "操场", "傻瓜", "火锅", "逼真的画"):
            self.assertFalse(rules.blocked(word), word)
        stage, _, _ = run(["assassin"], 1)
        self.assertEqual((stage.asked, stage.egg_word), (1, "assassin"))

    def test_the_list_is_one_plain_tuple_and_the_worst_are_long(self):
        self.assertIsInstance(rules.BLOCKED, tuple)
        self.assertTrue(all(isinstance(entry, str) and entry for entry in rules.BLOCKED))
        worst = [entry[1:] for entry in rules.BLOCKED if entry.startswith("*")]
        self.assertTrue(worst)
        self.assertTrue(all(len(entry) >= 4 or not entry.isascii() and len(entry) >= 1 for entry in worst))
        self.assertTrue(all(len(entry) >= 4 for entry in worst if entry.isascii()))
        for chosen in ("en", "zh"):
            language.choose(chosen)
            self.assertTrue(words.say("word blocked"))


class FirstFrame(unittest.TestCase):
    """Round 18: the tab has an egg drawn by code, and the first frame already says the name and LOADING."""

    def test_the_favicon_is_a_32_pixel_png(self):
        png = arena_web.favicon()
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(struct.unpack(">II", png[16:24]), (32, 32))

    def test_the_page_is_sent_with_the_name_and_loading_in_the_players_language(self):
        with open(os.path.join(arena_web.PAGE, "index.html"), "rb") as f:
            raw = f.read()
        for chosen in ("en", "zh"):
            language.choose(chosen)
            try:
                page = arena_web.first_paint(raw).decode("utf-8")
                self.assertNotIn("__", page)
                self.assertIn(words.say("loading"), page)
                self.assertIn('id="logo">' + words.say("arena") + "<", page)
                self.assertIn('rel="icon"', page)
            finally:
                language.choose("en")


class PodiumInspect(unittest.TestCase):
    """Round 18: a creature on the podium, looked at, says which seat it holds and what its temper and special do."""

    def test_each_seat_s_card_carries_its_place_and_an_explanation(self):
        with tempfile.TemporaryDirectory() as folder:
            ladder = arena.Ladder(os.path.join(folder, "ladder.json"))
            for chosen in ("en", "zh"):
                language.choose(chosen)
                try:
                    for seat, view in enumerate(arena.seat_views(ladder)):
                        panel, card = view["panel"], ladder.cards[seat]
                        self.assertTrue(panel["over"].startswith(words.rank(seat)))
                        self.assertEqual(panel["card"]["place"], seat)
                        for part in (words.does(card["temper"]), words.does(card["special"])):
                            self.assertIn(part, panel["say"])
                finally:
                    language.choose("en")

    def test_the_card_closes_from_its_own_corner_and_by_esc(self):
        with open(os.path.join(arena_web.PAGE, "game.js"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn('optButton(W.close, "close cornerclose peekclose"', text)
        self.assertIn('"close cornerclose"', text.split("function closeButton()")[1].split("\n")[0])   # menus close from the same corner
        self.assertIn('panel.dataset.peek && e.key === "Escape"', text)


class SecretWords(unittest.TestCase):
    """Round 19: a few words always hatch shiny, and the card's strip says it was a secret."""

    def tearDown(self):
        language.choose("en")

    def test_secret_words_are_shiny_in_both_languages_however_typed(self):
        for word in ("wordlings", "Rachel", "PARSONS", "Raspberry Pi", "raspberrypi", "showcase", "树莓派", "展览"):
            card = rules.new_card(word)
            self.assertTrue(card["secret"] and card["shiny"], word)
            self.assertEqual(rules.Fighter(card).max_hp, rules.SIZE_STATS[card["size"]][0] + rules.SHINY_HP)
        self.assertFalse(rules.new_card("rachel", station=True)["shiny"])
        self.assertFalse(rules.is_secret("hotpot"))

    def test_the_strip_says_a_secret_word(self):
        for chosen, word in (("en", "showcase"), ("zh", "树莓派")):
            language.choose(chosen)
            stage, _, _ = run(word, 1)
            self.assertTrue(stage.card_panel["card"]["flavour"].startswith(words.say("secret word")))
            self.assertNotIn("★", words.say("secret word"))   # the ★★ SECRET plate says it


class Numbers(unittest.TestCase):
    """Round 19: every creature gets the day's running number, kept with it in the collection; a rarity mark beside it."""

    def tearDown(self):
        language.choose("en")

    def test_numbers_run_through_a_day_and_start_again_the_next(self):
        book, at = arena.Collection(None), datetime.datetime
        cards = [rules.new_card(w) for w in ("a1", "b2", "c3")]
        book.stamp(cards[0], at(2026, 12, 9, 9, 5)); book.stamp(cards[1], at(2026, 12, 9, 14, 32)); book.stamp(cards[2], at(2026, 12, 10, 8, 0))
        self.assertEqual([c["no"] for c in cards], [1, 2, 1])
        self.assertEqual((cards[1]["at"], arena.number_of(cards[1])), ("14:32", "No.002"))

    def test_the_collection_is_kept_between_runs_capped_and_newest_first(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "book.json")
            book = arena.Collection(path)
            for i in range(arena.COLLECTION_CAP + 5):
                book.stamp(rules.new_card(f"w{i}"), datetime.datetime(2026, 12, 9, 10, 0))
            again = arena.Collection(path)
            self.assertEqual(len(again.cards), arena.COLLECTION_CAP)
            self.assertEqual(again.newest_first()[0]["word"], f"w{arena.COLLECTION_CAP + 4}")
            self.assertEqual(again.today, arena.COLLECTION_CAP + 5)

    def test_a_run_numbers_its_creature_and_never_keeps_a_blocked_word(self):
        book = arena.Collection(None)
        with tempfile.TemporaryDirectory() as folder:
            ladder, stage, roll = arena.Ladder(os.path.join(folder, "l.json")), Script(["fuck", "hotpot"]), Roll()
            arena.one_run(roll, stage, ladder, rng=random.Random(1), book=book, clock=lambda: datetime.datetime(2026, 12, 9, 14, 32))
        self.assertEqual([c["word"] for c in book.cards], ["hotpot"])
        self.assertEqual(stage.card["number"], "No.001")
        slip = " ".join(line for line in roll.sheets[0] if isinstance(line, str))
        self.assertIn("No.001", slip)

    def test_rarity_marks_and_the_slip_text(self):
        for chosen in ("en", "zh"):
            language.choose(chosen)
            plain, secret = rules.new_card("hotpot"), rules.new_card("showcase")
            shiny = next(rules.new_card(w) for w in (f"x{i}" for i in range(200)) if rules.is_shiny(w) and not rules.is_secret(w))
            for card in (plain, secret, shiny):
                arena.Collection(None).stamp(card, datetime.datetime(2026, 12, 9, 14, 32))
            self.assertEqual(arena.rarity_of(plain), "")
            self.assertEqual(arena.rarity_of(shiny), words.say("rarity shiny"))
            self.assertEqual(arena.rarity_of(secret), words.say("rarity secret"))
            slip = [line for line in arena.card_slip(secret, rules.Fighter(secret)) if isinstance(line, str)]
            self.assertIn("No.001  **", " ".join(slip))       # the star is printed as the printer can


class WhoseSeat(unittest.TestCase):
    """Round 19: a champion's card says whose it is, a visitor's (and when) or the house's; never a person's name."""

    def test_origin_lines(self):
        visitor, house = rules.new_card("lava"), rules.default_thrones()[0]
        arena.Collection(None).stamp(visitor, datetime.datetime(2026, 12, 9, 14, 32))
        self.assertEqual(arena.origin_of(visitor), words.say("origin visitor", at="14:32"))
        self.assertIn("14:32", arena.origin_of(visitor, full=True))
        self.assertEqual(arena.origin_of(house), words.say("origin house"))
        self.assertEqual(arena.origin_of(rules.new_card("old")), words.say("origin someone"))

    def test_the_podium_card_and_the_challenge_carry_it(self):
        with tempfile.TemporaryDirectory() as folder:
            ladder = arena.Ladder(os.path.join(folder, "l.json"))
            self.assertEqual(arena.seat_views(ladder)[0]["panel"]["origin"], words.say("origin house"))
            stage, _, _ = run("hotpot", 1, ladder=ladder)
        versus = next(spec for spec in stage.panels if spec and spec.get("kind") == "versus")
        self.assertEqual([side["origin"] for side in versus["sides"]][0], "")
        self.assertTrue(versus["sides"][1]["origin"])


class CollectionPage(unittest.TestCase):
    """Round 19: from the title, every creature hatched on this stand, eight to a page, newest first; a card opens."""

    def tearDown(self):
        language.choose("en")

    def book(self, n):
        book = arena.Collection(None)
        for i in range(n):
            book.stamp(rules.new_card("showcase" if i == 3 else f"word{i}"), datetime.datetime(2026, 12, 9, 10, i))
        return book

    def test_pages_of_eight_newest_first_with_a_count_of_the_rare_ones(self):
        book = self.book(11)
        first, second = arena.collection_spec(book, 0), arena.collection_spec(book, 1)
        self.assertEqual((first["of"], len(first["tiles"]), len(second["tiles"])), (2, 8, 3))
        self.assertEqual(first["tiles"][0]["name"], "WORD10")
        self.assertEqual(first["tiles"][0]["number"], "No.011")
        self.assertEqual(first["head"], "COLLECTION 11")
        self.assertEqual(first["chips"], [{"kind": "secret", "text": "★★ SECRET 1"}])    # none shiny: no shiny chip
        self.assertEqual(arena.collection_spec(book, 9)["page"], 1)        # past the end: the last page

    def test_the_empty_collection_says_how_to_start_one(self):
        for chosen in ("en", "zh"):
            language.choose(chosen)
            spec = arena.collection_spec(arena.Collection(None))
            self.assertEqual((spec["tiles"], spec["empty"]), ([], words.say("collection empty")))

    def test_a_visit_goes_to_the_collection_from_the_title_and_back(self):
        book = self.book(10)
        stage = Script("hotpot", skip=True)
        stage.title_answers = ["collection"]
        stage.browsing = ["next", 1, "back", "prev", "back"]
        with tempfile.TemporaryDirectory() as folder:
            arena.one_visit(Roll(), stage, arena.Ladder(os.path.join(folder, "l.json")), rng=random.Random(1), book=book)
        pages = [spec["page"] for spec in stage.collections]
        self.assertEqual(pages, [0, 1, 1, 1, 0])
        opened = stage.collections[2]["open"]
        self.assertEqual(opened["card"]["name"], "WORD0")                    # page 2, second tile: the 10th newest
        self.assertEqual(stage.calls.count("title"), 2)       # back at the title, and then the run
        self.assertEqual(book.cards[-1]["word"], "hotpot")     # the visit's own creature joins it

class RoundFifteen(unittest.TestCase):
    def setUp(self):
        language.choose("zh")

    def test_punctuation_round_a_word_is_not_part_of_its_name(self):
        self.assertEqual(arena.tidy("；啊；啊；"), "啊；啊")
        self.assertEqual(arena.tidy("  hot-pot. "), "hot-pot")
        self.assertEqual(arena.tidy("“火锅”"), "火锅")
        for nothing in ("!!!", "。；", " ； "):
            self.assertEqual(arena.tidy(nothing), "")

    def test_a_word_of_only_punctuation_is_asked_for_again(self):
        stage, _, ladder = run(["；；", "；啊；啊；"], 1)
        self.assertEqual(stage.asked, 2)
        self.assertEqual(stage.refusal, words.say("no word"))
        self.assertEqual(stage.egg_word, "啊；啊")

    def test_a_new_champion_is_handed_over_bare_so_its_crown_can_land(self):
        """Round 15 E: the page drops the new champion in without its crown and lets the crown land on it,
        so the lobby that seats it carries the same creature drawn bare; no other seat carries one."""
        language.choose("en")
        for seed in range(40):
            stage, _, ladder = run("hotpot", seed)
            if stage.won and ladder.cards[0]["word"] == "hotpot":
                break
        else:
            self.fail("forty careful runs and nobody reached the top")
        top = stage.seats[0]["card"]
        self.assertIn("bare", top)
        self.assertNotIn(creature.GOLD, top["bare"]["pixels"])
        self.assertIn(creature.GOLD, top["pixels"])
        self.assertFalse(any("bare" in seat["card"] for seat in stage.seats[1:]))


class Titles(unittest.TestCase):
    """Round 20: seventeen titles, the first that fits in a fixed order, each with a line made from the run's numbers."""

    def tearDown(self):
        language.choose("en")

    def stats(self, **over):
        return dict(dict(rules.fresh_stats(), strikes=1, hits_taken=1, guards=1, rounds=2), **over)

    def test_every_title_can_be_earned_and_the_order_decides(self):
        cases = {
            "champion": (self.stats(wins=3), 0),
            "untouched": (self.stats(wins=1, hits_taken=0), 2),
            "comeback": (self.stats(wins=1, low=2, quick=5), None),
            "lightning": (self.stats(wins=1, low=6, quick=3), None),
            "underdog": (self.stats(wins=1, low=6, quick=5, underdog=1), None),
            "poisoner": (self.stats(poisons=1), None),
            "wall": (self.stats(blocks=4), None),
            "showoff": (self.stats(specials=3), None),
            "reckless": (self.stats(guards=0, rounds=3, strikes=2), None),
            "hoarder": (self.stats(charges=6), None),
            "marathon": (self.stats(sudden=True), None),
            "lucky": (self.stats(shiny=True), None),
            "codebreaker": (self.stats(shiny=True, secret=True), None),
            "pacifist": (self.stats(strikes=0), None),
            "enough": (self.stats(wins=1, low=6, quick=5), 2),
            "went for it": (self.stats(wins=1, low=6, quick=5), None),
            "one round": (self.stats(), None),
        }
        self.assertEqual(set(cases), set(rules.TITLE_IDS))
        self.assertEqual(len(rules.TITLE_IDS), 17)
        for key, (stats, seat) in cases.items():
            self.assertEqual(rules.title_of(stats, seat), key)
        # a champion is named champion whatever else it did; untouched before a close win
        self.assertEqual(rules.title_of(self.stats(wins=3, hits_taken=0, blocks=9), 0), "champion")

    def test_every_title_has_a_name_a_reason_and_a_hint_in_both_languages(self):
        for code in language.LANGUAGES:
            language.choose(code)
            for key, fits, fill in rules.TITLES:
                for kind in ("title", "why", "hint"):
                    self.assertIn(f"{kind} {key}", words.SAYS)
                said = words.say(f"why {key}", **fill(dict(rules.fresh_stats(), low=1, quick=2)))
                self.assertNotIn("{", said)

    def test_a_run_counts_what_happened_and_ends_on_the_stamp(self):
        book = arena.Collection(None)
        with tempfile.TemporaryDirectory() as folder:
            ladder, stage, roll = arena.Ladder(os.path.join(folder, "l.json")), Script("hotpot"), Roll()
            arena.one_run(roll, stage, ladder, rng=random.Random(3), book=book,
                          clock=lambda: datetime.datetime(2026, 12, 9, 14, 32))
        stamp = [spec for spec in stage.panels if spec.get("kind") == "title"]
        self.assertEqual(len(stamp), 1)
        stamp = stamp[0]
        self.assertIn(stamp["key"], rules.TITLE_IDS)
        self.assertEqual(stamp["found"], "TITLES FOUND 1/17")
        self.assertEqual(stamp["new"], "NEW!")
        self.assertEqual(book.cards[-1]["title"], stamp["key"])
        printed = " ".join(" ".join(line.split()) for line in roll.sheets[-1] if isinstance(line, str))
        self.assertIn(" ".join(stamp["why"].split()[:2]), printed)

    def test_titles_found_are_kept_between_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "book.json")
            book = arena.Collection(path)
            card = rules.new_card("hotpot")
            book.stamp(card, datetime.datetime(2026, 12, 9, 10, 0))
            self.assertTrue(book.entitle(card, "wall", {"n": 5}))
            self.assertFalse(book.entitle(card, "wall", {"n": 6}))
            again = arena.Collection(path)
            self.assertEqual(again.titles["wall"]["fill"], {"n": 5})
            self.assertEqual(again.cards[-1]["title"], "wall")

    def test_the_titles_album_shows_found_ones_and_hints_for_the_rest(self):
        book = arena.Collection(None)
        card = rules.new_card("hotpot")
        book.stamp(card, datetime.datetime(2026, 12, 9, 10, 0))
        book.entitle(card, "wall", {"n": 5})
        spec = arena.collection_spec(book, 0, tab="titles")
        self.assertEqual(spec["head"], "TITLES FOUND 1/17")
        self.assertEqual(spec["other"], "WORDLINGS 1")
        self.assertEqual(spec["of"], 3)
        rows = {row["key"]: row for page in range(3) for row in arena.collection_spec(book, page, tab="titles")["titles"]}
        self.assertEqual(list(rows), list(rules.TITLE_IDS))
        self.assertEqual((rows["wall"]["name"], rows["wall"]["line"]), ("IRON WALL", "Blocked 5 strikes."))
        self.assertEqual((rows["lucky"]["name"], rows["lucky"]["line"]), ("???", "Hatch a shiny creature."))
        cards = arena.collection_spec(book, 0)
        self.assertEqual(cards["other"], "TITLES 1/17")
        self.assertEqual(cards["tiles"][0]["title"], "wall")
        self.assertEqual(arena.collection_spec(book, 0, opened=0)["open"]["title"]["name"], "IRON WALL")

    def test_tab_goes_between_the_creatures_and_the_titles(self):
        class Album:
            def __init__(self): self.moves, self.seen = ["tab", "next", "next", "next", 0, "tab", "back"], []
            def collection(self, spec, wait=None):
                self.seen.append((spec["tab"], spec["page"], bool(spec.get("open"))))
                return self.moves.pop(0)
        book, stage = arena.Collection(None), Album()
        book.stamp(rules.new_card("hotpot"), datetime.datetime(2026, 12, 9, 10, 0))
        arena.browse(stage, book)
        self.assertEqual(stage.seen, [("cards", 0, False), ("titles", 0, False), ("titles", 1, False), ("titles", 2, False),
                                      ("titles", 2, False), ("titles", 2, False), ("cards", 0, False)])


class Weather(unittest.TestCase):
    """Round 20: the field's weather, new each fight: SUNNY, RAINY, WINDY add 1 to fire, water, grass strikes."""

    def tearDown(self):
        language.choose("en")

    def test_the_odds_are_four_two_two_two(self):
        rng, counts = random.Random(5), collections.Counter()
        for _ in range(20000):
            counts[rules.pick_weather(rng)] += 1
        for weather, odds in zip(rules.WEATHERS, rules.WEATHER_ODDS):
            self.assertAlmostEqual(counts[weather] / 20000, odds / 100, delta=0.015)

    def test_the_weather_adds_one_to_its_elements_strikes_and_the_buttons_say_so(self):
        fire = rules.new_card("w1", {"element": "fire", "size": "medium", "temper": "steady"})
        water = rules.new_card("w2", {"element": "water", "size": "medium", "temper": "steady"})
        for weather, mine in (("clear", 5), ("sunny", 6), ("rainy", 5), ("windy", 5)):
            me, foe = rules.Fighter(fire), rules.Fighter(water)
            rules.set_weather(weather, me, foe)
            self.assertEqual(rules.hit(me, foe), mine)
            steps = rules.resolve(me, foe, "strike", "charge")
            self.assertEqual([s["dmg"] for s in steps if s["kind"] == "strike"], [mine])
        me, foe = rules.Fighter(fire), rules.Fighter(water)
        rules.set_weather("rainy", me, foe)
        self.assertEqual(rules.hit(foe, me), 5 + rules.EDGE + 1)       # its edge and the rain
        self.assertIn(str(5 + rules.EDGE + 1), words.intent(me, foe, "strike")[0])

    def test_the_weather_is_rolled_for_each_fight_not_once_a_run(self):
        """Two RAINY fights in a row is chance: each fight rolls its own, and shows the one it rolled."""
        for seed in range(1, 40):
            rolled = []
            def roll(rng=None):
                rolled.append(("sunny", "rainy", "windy")[len(rolled) % 3]); return rolled[-1]
            with unittest.mock.patch.object(rules, "pick_weather", side_effect=roll):
                stage, _, _ = run("hotpot", seed)
            if len(stage.weathers) >= 2:
                break
        self.assertGreaterEqual(len(stage.weathers), 2)
        self.assertEqual(len(rolled), len(stage.weathers))              # one roll a fight
        self.assertEqual([w["key"] for w in stage.weathers], rolled)    # each fight shows its own

    def test_every_fight_has_weather_on_the_challenge_and_the_fight(self):
        stage, roll, ladder = run("hotpot", 4)
        self.assertTrue(stage.weathers and all(w["key"] in rules.WEATHERS for w in stage.weathers))
        versus = [spec for spec in stage.panels if spec.get("kind") == "versus"]
        self.assertEqual([v["weather"]["key"] for v in versus], [w["key"] for w in stage.weathers])
        for code in language.LANGUAGES:
            language.choose(code)
            for weather in rules.WEATHERS:
                self.assertNotIn("{", arena.weather_view(weather)["line"])


class Perks(unittest.TestCase):
    """Round 20: two rewards that change a round. THORNS: a strike you block costs the striker 1. LEECH: a strike you land heals 1."""

    def tearDown(self):
        language.choose("en")

    def pair(self):
        a = rules.Fighter(rules.new_card("p1", {"element": "fire", "size": "medium", "temper": "hot"}))
        b = rules.Fighter(rules.new_card("p2", {"element": "fire", "size": "medium", "temper": "hot"}))
        return a, b

    def test_thorns_hurt_whoever_strikes_into_the_guard(self):
        me, foe = self.pair()
        dict(((k, f) for k, _, f in rules.REWARDS))["thorns"](me)
        steps = rules.resolve(me, foe, "guard", "strike")
        strike = [s for s in steps if s["kind"] == "strike"][0]
        self.assertEqual((strike["back"], foe.hp), (1, foe.max_hp - 1))
        self.assertTrue(any("hits back for 1" in line for line in words.lines_for(strike)))

    def test_leech_heals_a_landed_strike_and_never_past_full(self):
        me, foe = self.pair()
        dict(((k, f) for k, _, f in rules.REWARDS))["leech"](me)
        me.hp = me.max_hp - 3
        steps = rules.resolve(me, foe, "strike", "charge")
        self.assertEqual([s["heal"] for s in steps if s["kind"] == "strike"], [1])
        self.assertEqual(me.hp, me.max_hp - 2)
        me.hp = me.max_hp
        steps = rules.resolve(me, foe, "strike", "charge")
        self.assertEqual([s["heal"] for s in steps if s["kind"] == "strike"], [0])

    def test_each_is_offered_until_taken_and_shown_on_the_plate(self):
        me, _ = self.pair()
        offer = {key: may for key, may, _ in rules.REWARDS}
        self.assertTrue(offer["thorns"](me) and offer["leech"](me))
        dict(((k, f) for k, _, f in rules.REWARDS))["thorns"](me)
        self.assertFalse(offer["thorns"](me))
        perks = arena.fighter_view(me)["perks"]
        self.assertEqual([(p["key"], p["name"], p["text"]) for p in perks], [("thorns", "THORNS", "blocked foes take 1")])
        for code in language.LANGUAGES:
            language.choose(code)
            for key in ("thorns", "leech"):
                self.assertNotIn("{", words.say(f"reward {key} note short", a=0, b=1))


class ChampionHeal(unittest.TestCase):
    def test_a_champion_never_heals_at_full_hp_and_now_and_then_when_a_little_hurt(self):
        """'uses HEAL, but is already at full HP' read as a bug."""
        card = rules.new_card("medic", {"special": "heal", "temper": "steady"})
        rng = random.Random(3)
        for hurt, want in ((0, False), (2, True)):
            me, foe = rules.Fighter(card), rules.Fighter(rules.new_card("poke"))
            me.qi, foe.qi, me.hp = rules.MAX_QI, 1, me.max_hp - hurt
            picks = {rules.champion_move(me, foe, rng) for _ in range(800)}
            self.assertEqual("special" in picks, want, hurt)


class Balance(unittest.TestCase):
    """Round 20: tools/balance.py plays every kind of creature up the station's ladder with a simple careful player."""

    def test_the_ladder_stays_fair_and_every_title_turns_up(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
        import balance
        got = balance.simulate(runs=30, seed=20)
        self.assertTrue(0.5 <= got["champion"] <= 0.7, got["champion"])
        for key in ("element", "special"):
            for value, rate in got["by"][key].items():
                self.assertGreaterEqual(rate, 0.38, (key, value, rate))
        self.assertEqual([key for key, share in got["titles"].items() if not share], [])


class BackToTitle(unittest.TestCase):
    """Round 22: every screen after the title has a way back to it, and Esc does what that way's button does."""

    def tearDown(self):
        language.choose("en")

    def page(self):
        import collections as _c
        import queue as _q
        import threading as _t
        page = arena_web.Browser.__new__(arena_web.Browser)
        page._last, page._commands, page._changed = 0, _c.deque(maxlen=80), _t.Condition()
        page._typed, page._backdrop, page._in_run = _q.Queue(), {"pending": None}, False
        return page

    def test_a_visit_walks_back_to_the_title_from_the_collection_how_to_play_and_the_word_box(self):
        stage = Script(["hotpot"], pages=[arena.BACK, arena.SKIP])
        stage.word = [HOME, "hotpot"]
        stage.title_answers = ["collection", True, True, True]
        stage.browsing = ["back"]
        visit(stage)
        trail = [c for c in stage.calls if c in ("title", "collection", "howto", "ask_word", "running", "thanks")]
        self.assertEqual(trail[:9], ["title", "collection", "title",        # the collection's BACK: the title
                                     "howto", "title",                      # how to play's first BACK: the title
                                     "howto", "ask_word", "running", "title"])   # BACK by the word box: the title
        self.assertEqual(trail[-1], "thanks")                               # and the goodbye goes on to the title (play)
        self.assertFalse(stage.in_run)                                      # a run over is a run over
        self.assertEqual(stage.back_label, words.say("back to title"))

    def test_the_game_says_when_a_run_is_under_way_and_every_page_command_carries_it(self):
        stage = Script("hotpot", skip=True)
        seen = []
        stage.running = lambda on: seen.append(on)
        visit(stage)
        self.assertEqual(seen, [True, False])                               # from the hatching to the end of the run
        page = self.page()
        page._send("panel", {"spec": None})
        page.running(True)
        page._send("panel", {"spec": None})
        self.assertEqual([c["inrun"] for c in page._commands], [False, True])

    def test_back_to_title_from_the_menu_ends_any_question_and_the_word_box_back_only_there(self):
        page = self.page()
        page._typed.put({"restart": True})                                  # BACK TO TITLE in the settings menu
        with self.assertRaises(hardware.Restart):
            page.choose([{"label": "A"}], wait=1)
        page._typed.put({"home": True})                                     # BACK beside the word box
        with self.assertRaises(arena_stage.Home):
            page.ask_word("x", "y", back="BACK TO TITLE", wait=1)
        page._typed.put({"home": True})                                     # ...means nothing anywhere else
        page._typed.put({"id": page._last + 1, "pick": 0})
        self.assertEqual(page.choose([{"label": "A"}], wait=1), 0)

    def test_the_terminal_goes_back_from_the_word_box_and_how_to_plays_first_page(self):
        terminal = arena_stage.Terminal(unittest.mock.Mock(**{"prompt.return_value": "<"}))
        terminal._line = lambda *a: None
        with self.assertRaises(arena_stage.Home):
            terminal.ask_word("type", "go", back="BACK TO TITLE")
        self.assertEqual(terminal.ask_word("type", "go"), "<")              # with no way back offered, "<" is a word

    def test_the_menu_row_the_keys_and_esc(self):
        with open(os.path.join(arena_web.PAGE, "game.js"), encoding="utf-8") as f:
            js = f.read()
        for code in language.LANGUAGES:
            language.choose(code)
            menu = words.for_the_page()["menu"]
            for key in ("back_to_title", "leave_run", "yes", "no", "go"):
                self.assertTrue(menu[key], key)
            self.assertEqual(words.help_card()["keys"][-1], ["!", words.say("ctl back to title")])
        self.assertNotIn("start_over", js)                                  # one row back to the title, not two
        self.assertIn("if (!INRUN) { goHome(); return; }", js)              # before a hatching: at once
        self.assertIn("row(M.leave_run, optButton(M.yes, \"danger\", goHome), optButton(M.no", js)   # during a run: asked once
        self.assertIn("b.querySelector(\".keycap\")?.dataset.key === W.key_esc", js)   # Esc is the ESC tab's button
        self.assertIn("keys.firstChild.dataset.esc = \"1\"", js)          # and the goodbye's PLAY AGAIN
        self.assertIn("if (o.esc) b.dataset.esc = \"1\";", js)            # and a run's last screens' one way on

    def test_the_screens_after_the_last_fight_mark_their_one_way_on_as_esc(self):
        stage = Script("hotpot", stop_at=2)
        visit(stage)
        ends = [o for o in stage.all_options if o.get("esc")]
        self.assertGreaterEqual(len(ends), 2)                               # the result's NEXT and the stamp's THE END
        self.assertTrue(all(len(options) == 1 for options in stage.esc_sets))


class Round22Page(unittest.TestCase):
    """Round 22: keys on a corner tab in a 4x6 face, and a title with one name, words that never vanish, and a foot line."""

    def page(self, name):
        with open(os.path.join(arena_web.PAGE, name), encoding="utf-8") as f:
            return f.read()

    def tearDown(self):
        language.choose("en")

    def test_every_key_a_button_shows_is_drawn_in_the_4x6_face(self):
        js = self.page("game.js")
        face = js[js.index("const KEYFACE = {"):js.index("function keyFace")]
        rows = re.findall(r'(?:"(.)"|([A-Z]+)): \[([^\]]*)\]', face)
        drawn = {}
        for ch, word, body in rows:
            glyph = re.findall(r'"([.#]+)"', body)
            self.assertEqual(len(glyph), 6, ch or word)                       # six rows
            self.assertEqual(len({len(r) for r in glyph}), 1, ch or word)     # one width
            drawn[ch or word] = glyph
        for key in [str(n) for n in range(10)] + ["ENTER", "C", "←", "→"]:
            self.assertIn(key, drawn)
        for code in language.LANGUAGES:
            language.choose(code)
            for key in ("key esc", "key tab"):
                self.assertTrue(all(ch in drawn for ch in words.say(key)), key)
        css = self.page("style.css")
        rule = css[css.index(".keycap {"):css.index("}", css.index(".keycap {"))]
        self.assertNotIn("Block", rule)                                        # never the heavy face
        self.assertIn("var(--fill", rule)                                      # the button's own colour, darkened
        self.assertIn("keycap(k, key, true)", js)                              # the help card's list keeps its boxed key

    def test_the_title_has_one_name_and_start_words_that_never_vanish(self):
        css = self.page("style.css")
        self.assertIn("#app.ontitle #logo { display: none; }", css)
        self.assertNotIn("@keyframes blink", css)
        self.assertNotRegex(css, r"\.key\.start[^{]*\{[^}]*animation:\s*blink")
        self.assertIn("@keyframes logobob", css)
        # round 23: no foot line on the title (it read as a debug stamp); the version is in the settings card alone
        self.assertNotIn("foot", arena.title_spec(random.Random(1)))
        self.assertNotIn("titlefoot", self.page("game.js") + css)


class Round23(unittest.TestCase):
    """Round 23: what a full playthrough at Rachel's window found -- floats over the plates, cut words, pips that could
    not be read, a rest that healed nothing, a grey key with no reason, lines without their full stop, and words that
    were code."""

    # lines that are labels, not sentences, though they read like one: they never end with a mark
    # the explanations a tap opens are fragments, like what a temper "does": a bubble, not a sentence
    LABELS = ("explain element", "explain wheel", "explain ladder", "explain poisoned", "explain energy",
              "explain hp", "explain atk", "explain qi", "credits", "rested full short", "rested short", "weather does sunny", "weather does rainy", "weather does windy")

    def page(self, name):
        with open(os.path.join(arena_web.PAGE, name), encoding="utf-8") as f:
            return f.read()

    def tearDown(self):
        language.choose("en")

    @staticmethod
    def sentence_shaped(key, en):
        """A sentence: a capital (after a ✓ ✗ · mark) or a name, three words or more, mostly lower case. Not a label
        put together from parts the screen sets apart (words.SPLIT), not a heading in capitals, not a line of the
        printed paper, not a known label."""
        if key.startswith("paper ") or words.SPLIT in en or key in Round23.LABELS:
            return False
        body = re.sub(r"^[✓✗·]\s*", "", en)
        letters = re.sub(r"\{[^}]*\}", "", body)
        if sum(c.islower() for c in letters) < sum(c.isupper() for c in letters):
            return False
        return bool(re.match(r"[A-Z\"{“]", body)) and len(re.sub(r"\{[^}]*\}", "X", body).split()) >= 3

    def test_the_title_has_no_header_band(self):
        # Round 24: on the title the frame takes the header's height and the three buttons sit in the stage's corner,
        # under the dimming when a card is open; layout_check measures the band, the corner, the bunting and the name
        with open(os.path.join(arena_web.PAGE, "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn("#app.ontitle { grid-template-rows: minmax(0, 1fr) auto; }", css)
        self.assertRegex(css, r"#app\.ontitle #top \{ position: absolute;")
        self.assertRegex(css, r"#app\.ontitle\.menued #top \{[^}]*z-index: 6;")
        with open(os.path.join(arena_web.PAGE, "game.js"), encoding="utf-8") as f:
            game = f.read()
        self.assertIn("bunting(titleBunting())", game)
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "layout_check.js"), encoding="utf-8") as f:
            self.assertIn("report.titlehead", f.read())

    def test_a_title_creature_grows_out_of_its_pad(self):
        # popping in, it is scaled from its feet, so it never hangs above its pad; castCheck watches every frame
        with open(os.path.join(arena_web.PAGE, "game.js"), encoding="utf-8") as f:
            game = f.read()
        self.assertIn('style.transformOrigin = `50% ${a.style.getPropertyValue("--botx")}`', game)
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "layout_check.js"), encoding="utf-8") as f:
            self.assertIn("async function castCheck()", f.read())

    def test_the_header_tools_stay_right_and_the_house_seat_reads_whole(self):
        # the title hides the small name; the tools must not slide into its place
        with open(os.path.join(arena_web.PAGE, "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertRegex(css, r"#tools \{[^}]*margin-left: auto")
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "layout_check.js"), encoding="utf-8") as f:
            self.assertIn("report.tools", f.read())
        language.chosen = "en"
        self.assertEqual(words.say("origin house"), "house champ")

    def test_every_sentence_ends_with_its_mark_in_both_languages(self):
        missing = []
        for key, entry in words.SAYS.items():
            # capitals the box writes as a sentence (the page lowers them) count too
            boxed = key in ("printing", "waiting")
            if not isinstance(entry, dict) or "en" not in entry or not (boxed or self.sentence_shaped(key, entry["en"])):
                continue
            for code, marks in (("en", ".!?…:)\"”"), ("zh", "。！？…：）”!?.")):
                line = re.sub(r"(?<=[.!?。！？]) ?\{\w+\}$", "", entry.get(code, "").strip())   # "Found! {hook}": the hook ends it
                if line and line[-1] not in marks:
                    missing.append((key, code, line))
        self.assertEqual(missing, [])

    def test_the_box_joins_two_sentences_without_a_second_stop(self):
        for code, gap in (("en", " "), ("zh", "")):
            language.choose(code)
            joined = words.then(words.say("will charge long", name="X"), words.say("warn first"))
            self.assertNotRegex(joined, r"[.。]\s*[.。]")
            self.assertIn(words.say("will charge long", name="X") + gap + words.say("warn first"), joined)

    def test_a_rest_says_what_it_really_healed_and_full_hp_at_full(self):
        for rest, key in ((0, "rested full short"), (99, "rested short")):
            with unittest.mock.patch.object(rules, "REST", rest):
                stage = Script("hotpot", stop_at=1)
                run(stage=stage)
            notes = [p for p in stage.panels if p.get("kind") == "note" and p.get("lines")]
            self.assertTrue(notes)
            first = notes[0]["lines"][0]["text"]
            if rest == 0:
                self.assertTrue(first.startswith("Full HP "), first)
            else:
                self.assertNotIn("+99", first)              # what it healed, never more than it had room for
                self.assertRegex(first, r"^Rested \+\d+ HP, now\u00a0(\d+)/\1$")

    def test_reward_keys_are_a_name_with_its_own_picture_and_a_plain_phrase(self):
        stage = Script("hotpot", stop_at=1)
        run(stage=stage)
        rewards = [o for o in stage.all_options if o.get("reward")]
        self.assertTrue(rewards)
        self.assertEqual(len(set(arena.REWARD_ICON.values())), len(arena.REWARD_ICON))   # one picture, one reward
        for code in language.LANGUAGES:
            language.choose(code)
            for key in arena.REWARD_ICON:
                label, note = words.say(f"reward {key}"), words.say(f"reward {key} note short", a=2, b=3)
                self.assertFalse(label.startswith("+"), label)
                self.assertNotRegex(note, r":|^[-+]|\bit -")          # never "block: it -1", never a sum
                self.assertLessEqual(label.count("+"), 1)
        language.choose("en")
        self.assertEqual(words.say("reward focus note short", a=2, b=3), "begin fights with 3")
        self.assertEqual(words.say("reward thorns note short", a=0, b=1), "blocked foes take 1")

    def test_a_clear_sky_is_its_name_alone(self):
        self.assertEqual(arena.weather_view("clear")["text"], "")
        self.assertEqual(arena.weather_view("sunny")["text"], "FIRE +1")
        self.assertNotIn("weather tag clear", words.SAYS)

    def test_the_collection_banner_is_its_count_and_chips_only_when_there_are_any(self):
        book = arena.Collection(None)
        spec = arena.collection_spec(book)
        self.assertEqual((spec["head"], spec["chips"]), ("COLLECTION 0", []))
        language.choose("zh")
        self.assertEqual(arena.collection_spec(book)["head"], "图鉴 0")

    def test_no_version_number_anywhere_a_player_looks(self):
        # Round 24, Rachel: the version lives in git tags, CHANGELOG.md and the release notes, never in the game
        for code in language.LANGUAGES:
            language.choose(code)
            self.assertEqual(words.for_the_page()["menu"]["foot"], words.credits())
            self.assertIn(words.MAKER[code], words.credits())
        self.assertNotIn("foot", arena.title_spec(random.Random(1)))
        self.assertFalse(hasattr(words, "VERSION"))
        shown = [(key, code, text) for key, entry in words.SAYS.items() if isinstance(entry, dict)
                 for code, text in entry.items() if re.search(r"\bv\d|\bversion\b", str(text), re.I)]
        self.assertEqual(shown, [])

    def test_no_middle_dot_or_look_alike_anywhere_a_player_looks(self):
        # Round 24, Rachel: a "·" between two facts reads as unfinished; nor "•", "‧", "∙" in its place. Parts the
        # screen sets apart are joined by words.SPLIT, which the page splits on and the terminal writes as a sentence
        dots = re.compile("[\u00b7\u2022\u2027\u2219\u22c5]")
        for key, entry in words.SAYS.items():
            if isinstance(entry, dict):
                for code, text in entry.items():
                    self.assertNotRegex(str(text), dots, (key, code))
                    self.assertNotIn(" - ", str(text), (key, code))
        here = os.path.dirname(os.path.abspath(__file__))
        for name in ("arena.py", "arena_words.py", "arena_stage.py", "arena_web.py", os.path.join("arena_page", "game.js"),
                     os.path.join("arena_page", "standin.js"), os.path.join("arena_page", "index.html")):
            with open(os.path.join(here, name), encoding="utf-8") as f:
                self.assertNotRegex(f.read(), dots, name)
        for code in language.LANGUAGES:
            language.choose(code)
            self.assertNotIn(words.SPLIT, words.plain(words.say("origin visitor", at="14:32")))
            for name in ("help", "menu"):
                self.assertNotIn(words.SPLIT, json.dumps(words.for_the_page()[name], ensure_ascii=False), name)

    def test_a_key_that_cannot_be_pressed_says_what_it_needs_and_carries_it(self):
        stage = Script("hotpot", stop_at=0)
        run(stage=stage)
        for _, _, options in stage.seen_turns:
            for o in options:
                if o["off"]:
                    self.assertEqual(o["note"], words.say(f"needs {o['cost']}"))
                if o["act"] in ("strike", "special"):
                    self.assertEqual(o["needs"], words.say(f"needs {o['cost']}"))
        js = self.page("game.js")
        self.assertIn("b.dataset.needs", js)
        self.assertIn("this.needs()", js)              # the grey keys follow the energy while a round plays out

    def test_the_help_card_says_sly_hides_explains_the_numbers_and_the_weather(self):
        for code in language.LANGUAGES:
            language.choose(code)
            card = words.help_card()
            sly = dict((t, line) for t, _, line in card["tempers"])["sly"]
            self.assertIn("？？？" if code == "zh" else "? ? ?", sly)
            self.assertEqual(len(card["tabs"]), 4)
            more = {row[0]: row for row in card["more"]}
            self.assertEqual(list(more), ["card", "sunny", "shiny", "secret", "titles"])
            self.assertEqual([k for k, _ in card["legend"]], ["hp", "atk", "qi"])
        language.choose("en")
        self.assertIn("starting energy", words.help_card()["more"][0][2])

    def test_one_picture_for_back_and_the_square_is_stop_alone(self):
        js = self.page("game.js")
        self.assertNotIn('icon: "stop"', js)                 # the page draws no STOP of its own
        self.assertIn('back = { label: s.back, cls: "go", icon: "back"', js)
        with open(arena.__file__, encoding="utf-8") as f:
            stops = [line for line in f if '"icon": "stop"' in line]
        self.assertEqual(len(stops), 1)
        self.assertIn('say("stop"', stops[0])

    def test_energy_pips_full_solid_gold_empty_a_hollow_ring(self):
        js, css = self.page("game.js"), self.page("style.css")
        self.assertIn('pix(i < s.qi ? "pip" : "pipoff")', js)
        self.assertIn("--gold:", css)
        self.assertIn(".pips svg.on { color: var(--line); --fill: var(--gold); }", css)

    def test_floats_live_under_the_plates_and_the_layout_check_looks(self):
        js = self.page("game.js")
        label = js[js.index("  async label(side, art) {"):js.index("  // Where a fighter is")]
        self.assertIn("roof = FXTOP + 1", label)
        self.assertIn("Math.max(roof", label)
        with open(os.path.join(os.path.dirname(__file__), "tools", "layout_check.js"), encoding="utf-8") as f:
            check = f.read()
        self.assertIn("async function floatCheck()", check)
        self.assertIn("report.cut", check)


class TheFileRunsWhole(unittest.TestCase):
    def test_running_a_test_file_directly_runs_all_of_it(self):
        """`python3 test_arena.py` once ran 103 of its tests: unittest.main() sat in the middle of the file, and no
        class after it was ever defined. Its main block must be the last thing in each test file."""
        import ast
        for name in ("test_arena.py", "test_chapter.py"):
            tree = ast.parse(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), encoding="utf-8").read())
            mains = [i for i, node in enumerate(tree.body) if isinstance(node, ast.If) and "__main__" in ast.unparse(node.test)]
            self.assertEqual(mains, [len(tree.body) - 1], name)



class Round25(unittest.TestCase):
    """The board card: a second copy of a seated creature's card, pinned on the stand's ladder board."""

    def setUp(self):
        language.choose("en")

    @staticmethod
    def text(sheet):
        return [line for line in sheet if isinstance(line, str)]

    def is_board(self, sheet):
        return any(words.say("paper for the board") in line for line in self.text(sheet))

    def test_a_run_prints_no_board_card_and_a_seat_says_where_to_pin_the_card(self):
        # Round 26, Rachel: two papers came out stuck together; the visitor pins the card they already hold
        held = missed = 0
        for code in language.LANGUAGES:
            language.choose(code)
            for seed in range(16):
                stage, roll, ladder = run("hotpot", seed, stop_at=seed % 3)
                self.assertEqual(len(roll.sheets), 2)
                self.assertFalse(any(self.is_board(sheet) for sheet in roll.sheets))
                result = " ".join(" ".join(self.text(roll.sheets[1])).split())
                seat = next((k for k, c in enumerate(ladder.cards) if c["word"] == "hotpot"), None)
                if seat is None:
                    missed += 1
                    for k in range(3):
                        self.assertNotIn(" ".join(words.say("paper pin yours", rank=words.rank(k)).split()), result)
                else:
                    held += 1
                    self.assertTrue(result.endswith(" ".join(words.say("paper pin yours", rank=words.rank(seat)).split())
                                                    + " " + receipts.rule()), result[-80:])
        self.assertTrue(held and missed, (held, missed))

    def test_the_board_card_says_its_seat_and_the_numbers_the_seat_gives(self):
        for code in language.LANGUAGES:
            language.choose(code)
            made = dict(card(), no=7, by="model", title="champion", seated="14:32")
            for seat in range(3):
                lines = self.text(arena.board_slip(made, seat))
                fighter = rules.Fighter(made, seat)
                self.assertEqual(lines[1].strip(), arena.spaced(words.rank(seat)))
                self.assertIn(words.say("paper numbers", hp=fighter.max_hp, atk=fighter.atk, qi=fighter.open_qi).split()[0]
                              + " " + str(fighter.max_hp), " ".join(lines))
                self.assertEqual(fighter.max_hp, rules.Fighter(made).max_hp + rules.SEAT_HP[seat])   # what the next visitor fights
                joined = " ".join(" ".join(lines).split())
                self.assertIn(" ".join(words.say("title", title=words.say("title champion")).split()), joined)
                self.assertIn(" ".join(words.say("paper seated at", at="14:32").split()), joined)
                self.assertIn(" ".join(words.say("paper by model").split()), joined)
                self.assertEqual(lines[-2].strip(), words.say("paper for the board"))

    def test_a_house_champion_says_so_where_a_visitor_card_says_who_made_it(self):
        for code in language.LANGUAGES:
            language.choose(code)
            for seat, house in enumerate(rules.default_thrones()):
                joined = " ".join(self.text(arena.board_slip(house, seat)))
                self.assertIn(words.say("paper house"), joined)
                self.assertNotIn(words.say("paper by program"), joined)
            made = dict(card(), by="program")
            self.assertIn(words.say("paper by program"), " ".join(self.text(arena.board_slip(made, 2))))
            self.assertIn(words.say("paper by program"), " ".join(self.text(arena.card_slip(made, rules.Fighter(made)))))
        self.assertEqual(words.SAYS["paper house"]["zh"][:2], words.SAYS["origin house"]["zh"])

    def test_a_board_card_is_never_longer_than_the_hatch_card_and_fits_the_paper(self):
        for code in language.LANGUAGES:
            language.choose(code)
            for temper in rules.TEMPERS:
                for special in rules.SPECIALS:
                    for extra in ({}, {"title": "champion", "seated": "09:05", "no": 12}):
                        made = dict(card(temper=temper, special=special), **extra)
                        made["line"] = ""     # the hatch card at its shortest
                        for seat in range(3):
                            board = arena.board_slip(made, seat)
                            self.assertLessEqual(hardware.seconds_for(board),
                                                 hardware.seconds_for(arena.card_slip(made, rules.Fighter(made))))
                            for line in self.text(board):
                                self.assertLessEqual(receipts.columns(line), receipts.WIDTH, line)
            for seat in range(3):
                self.assertLessEqual(receipts.columns(arena.spaced(words.rank(seat))), receipts.WIDTH)

    def test_print_board_prints_the_three_seats_first_place_first_and_starts_nothing(self):
        roll = Roll()
        with tempfile.TemporaryDirectory() as folder:
            ladder = arena.Ladder(os.path.join(folder, "ladder.json"))
            with unittest.mock.patch.object(arena, "play", side_effect=AssertionError("a game started")):
                arena.print_board(roll, ladder)
            self.assertEqual(len(roll.sheets), 3)
            for seat, sheet in enumerate(roll.sheets):
                self.assertEqual(self.text(sheet)[1].strip(), arena.spaced(words.rank(seat)))
                self.assertIn(words.name_of(ladder.cards[seat]), " ".join(self.text(sheet)))
            # and from the command line, with the terminal printer: three cards to the paper file, then it exits
            paper = os.path.join(folder, "paper.txt")
            env = dict(os.environ, POCKETQUEST_PAPER=paper, POCKETQUEST_LADDER=os.path.join(folder, "ladder.json"),
                       POCKETQUEST_COLLECTION=os.path.join(folder, "collection.json"), POCKETQUEST_SCREEN="")
            here = os.path.dirname(os.path.abspath(__file__))
            done = subprocess.run([sys.executable, os.path.join(here, "arena.py"), "--print-board"], env=env, cwd=here,
                                  stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(paper, encoding="utf-8") as f:
                self.assertEqual(f.read().count(words.say("paper for the board")), 3)


class Round26(unittest.TestCase):
    """A card printed again: from the collection's card view and from the goodbye, once each time, never in a fight."""

    def setUp(self):
        language.choose("en")

    @staticmethod
    def visit(stage, book=None, roll=None):
        roll = roll or Roll()
        with tempfile.TemporaryDirectory() as folder:
            arena.one_visit(roll, stage, arena.Ladder(os.path.join(folder, "l.json")), rng=random.Random(1),
                            book=book if book is not None else arena.Collection(None))
        return roll

    def test_reprint_at_the_goodbye_prints_exactly_the_hatch_card_once(self):
        stage = Script("hotpot", skip=True)
        stage.thanking = ["print", "print", "print", True]     # pressed three times: one card
        book = arena.Collection(None)
        roll = self.visit(stage, book)
        self.assertEqual(len(roll.sheets), 3)                 # the hatch card, the result, the one reprint
        card = book.cards[-1]
        made = [line for line in arena.card_slip(card, rules.Fighter(card))]
        text = lambda sheet: [line if isinstance(line, str) else "pic" for line in sheet]
        self.assertEqual(text(roll.sheets[2]), text(made))
        self.assertEqual(text(roll.sheets[2]), text(roll.sheets[0]))   # as it came out when it hatched
        first, *after = stage.goodbyes
        self.assertEqual(first["reprint"], {"label": words.say("reprint card"), "printed": False, "key": "P"})
        for spec in after:
            self.assertEqual(spec["reprint"], {"label": words.say("printed"), "printed": True, "key": "P"})

    def test_round_29_the_goodbye_opens_the_collection_on_this_runs_creature_and_back_is_the_title(self):
        for code in language.LANGUAGES:
            language.choose(code)
            stage = Script("hotpot", skip=True)
            stage.thanking = ["print", "print", "collection"]           # a reprint first: still once, then the book
            book = arena.Collection(None)
            for word in ("moss", "lava", "kettle"):
                book.stamp(rules.new_card(word), datetime.datetime(2026, 12, 9, 10, 0))
            roll = self.visit(stage, book)
            self.assertEqual(len(roll.sheets), 3)                         # the hatch card, the result, one reprint
            self.assertEqual(stage.goodbyes[0]["collection"], words.say("collection"))
            self.assertEqual(stage.goodbyes[0]["collection_key"], "C")
            # the book opens after the goodbye, on its own page, this run's creature marked; its BACK ends the visit,
            # so the next thing shown is the title, not the goodbye again
            last = len(stage.calls) - 1 - stage.calls[::-1].index("thanks")
            self.assertEqual([c for c in stage.calls[last + 1:] if c not in ("printing",)], ["collection"])
            spec = stage.collections[-1]
            mine = [t for t in spec["tiles"] if t["mine"]]
            self.assertEqual(len(mine), 1)
            self.assertEqual(mine[0]["mine"], words.say("you"))
            self.assertEqual(mine[0]["number"], arena.number_of(book.cards[-1]))
            self.assertTrue(any(words.say("you") in line for line in spec["plain"]))
        language.choose("en")

    def test_round_29_the_collection_opens_on_the_page_its_creature_is_on(self):
        book = arena.Collection(None)
        for i in range(20):
            book.stamp(rules.new_card("word%d" % i), datetime.datetime(2026, 12, 9, 10, i))
        mine = dict(book.cards[3])                     # an old one: the fourth hatched, far down a newest-first book
        stage = Script("hotpot")
        arena.browse(stage, book, None, mine=mine)
        spec = stage.collections[0]
        self.assertEqual(spec["page"], (len(book.cards) - 1 - 3) // arena.PER_PAGE)
        self.assertEqual(sum(1 for t in spec["tiles"] if t["mine"]), 1)
        # from the title nothing is marked
        stage = Script("hotpot")
        arena.browse(stage, book)
        self.assertEqual(stage.collections[0]["page"], 0)
        self.assertFalse(any(t["mine"] for t in stage.collections[0]["tiles"]))

    def test_round_29_the_terminal_goodbye_offers_c(self):
        import contextlib
        import io

        class Keys:
            LETTERS = "ABCDEFGH"

            def prompt(self, written, limit=20):
                return "c"

            def wait_for_choice(self, labels, letters=None, say=None):
                return 0

        stage = arena_stage.Terminal(Keys())
        stage._answered_within = lambda wait: True
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(stage.thanks(arena.thanks_spec(rules.new_card("moss"))), "collection")
        self.assertIn("[C] " + words.say("collection"), out.getvalue())

    def test_no_reprint_unless_asked_and_never_during_a_fight(self):
        stage = Script("hotpot", skip=True)
        roll = self.visit(stage)
        self.assertEqual(len(roll.sheets), 2)
        # the fight's own questions offer nothing that prints a card
        for spec in stage.panels:
            self.assertNotIn("reprint", spec or {})
        printing = [k for k, call in enumerate(stage.calls) if call == "printing"]
        self.assertEqual(len(printing), 2)
        self.assertLess(printing[0], stage.calls.index("turn"))     # the hatch card, before the first round
        self.assertGreater(printing[1], max(k for k, c in enumerate(stage.calls) if c == "turn"))   # the result, after the last

    def test_the_collection_prints_an_opened_card_once_each_time_it_is_opened(self):
        book = arena.Collection(None)
        for k in range(3):
            book.stamp(dict(card(word=f"word{k}"), line="A line."), datetime.datetime(2026, 12, 9, 10, k))
        stage = Script("hotpot", skip=True)
        stage.title_answers = ["collection"]
        stage.browsing = [1, "print", "print", "back", 1, "print", "back", "back"]
        roll = self.visit(stage, book)
        opened = [spec["open"] for spec in stage.collections if spec.get("open")]
        self.assertEqual([o["reprint"]["printed"] for o in opened], [False, True, True, False, True])
        self.assertEqual(opened[0]["reprint"]["label"], words.say("print card"))
        reprinted = roll.sheets[:2]           # two reprints, before the visit's own run
        target = book.newest_first()[1] if book.cards[-1]["word"] != "hotpot" else book.newest_first()[2]
        want = [line for line in arena.card_slip(target, rules.Fighter(target)) if isinstance(line, str)]
        for sheet in reprinted:
            self.assertEqual([line for line in sheet if isinstance(line, str)], want)
        self.assertEqual(len(roll.sheets), 4)

    def test_a_reprinted_card_fits_the_paper_and_the_words_are_in_both_languages(self):
        for code in language.LANGUAGES:
            language.choose(code)
            for key in ("print card", "reprint card", "printed", "ctl reprint"):
                self.assertTrue(words.SAYS[key][code])
            self.assertIn(["P", words.say("ctl reprint")], words.help_card()["keys"])
            for temper in rules.TEMPERS:
                made = dict(card(temper=temper), no=12, line="一句很长很长很长的话，说这个词像什么东西" if code == "zh" else "A long line about what the word feels like.")
                for line in arena.card_slip(made, rules.Fighter(made)):
                    if isinstance(line, str):
                        self.assertLessEqual(receipts.columns(line), receipts.WIDTH, line)

    def test_both_stages_and_the_page_take_the_same_reprint_answers(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "arena_page", "game.js"), encoding="utf-8") as f:
            page = f.read()
        self.assertIn('move: "print"', page)
        self.assertIn("print: true", page)
        self.assertIn("\"print\"", inspect.getsource(arena_web.Browser.thanks))
        self.assertIn("\"print\"", inspect.getsource(arena_web.Browser.collection))
        self.assertIn("\"print\"", inspect.getsource(arena_stage.Terminal.thanks))
        self.assertIn("\"print\"", inspect.getsource(arena_stage.Terminal.collection))


class TapToExplain(unittest.TestCase):
    """Round 26: every chip, icon and number on a plate or a card says what it is in a bubble, words from the game."""

    def test_every_kind_of_chip_has_a_name_and_a_line_in_both_languages(self):
        for code in language.LANGUAGES:
            language.choose(code)
            tips = words.for_the_page()["tips"]
            self.assertEqual(set(tips["temper"]), set(rules.TEMPERS))
            self.assertEqual(set(tips["special"]), set(rules.SPECIALS))
            self.assertEqual(set(tips["element"]), set(rules.ELEMENTS))
            self.assertEqual(set(tips["weather"]), set(rules.WEATHERS))
            pairs = [pair for kind in ("temper", "special", "element", "weather") for pair in tips[kind].values()]
            pairs += [tips[kind] for kind in ("poisoned", "energy", "wheel", "ladder", "hp", "atk", "qi")]
            for head, line in pairs:
                self.assertTrue(head.strip() and line.strip(), (code, head, line))
                self.assertNotIn("{", head + line)
            self.assertEqual(tips["temper"]["steady"][1], words.does("steady"))
            self.assertIn(str(rules.EDGE), tips["wheel"][1])
            self.assertIn(str(rules.VENOM), tips["poisoned"][1])

    def test_the_page_asks_only_for_tips_the_game_sends_and_writes_none(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "arena_page", "game.js"), encoding="utf-8") as f:
            page = f.read()
        language.choose("en")
        sent = words.for_the_page()["tips"]
        asked = set(re.findall(r"W\.tips\??\.(\w+)", page))
        self.assertTrue({"temper", "special", "element", "poisoned", "energy", "weather", "wheel", "ladder"} <= asked, asked)
        self.assertEqual(asked - set(sent), set())
        self.assertIn("W.tips?.[kind]", page)                      # the card's heart, sword and coin
        self.assertEqual({"hp", "atk", "qi"} - set(sent), set())
        self.assertIsNone(re.search(r"(?<!document)\.title\s*=[^=]|setAttribute\(\s*\"title\"", page))   # no native tooltips
        # the card's temper and special rows carry which they are, for the bubble
        made = card(temper="steady", special="venom")
        lines = arena.card_panel(made, rules.Fighter(made))["card"]["lines"]
        self.assertEqual([line.get("tip") for line in lines[:2]], [["temper", "steady"], ["special", "venom"]])
        view = arena.fighter_view(rules.Fighter(made))
        self.assertEqual((view["temper"], view["special"]), ("steady", "venom"))

    def test_round_27_the_bubble_wears_the_games_look_round_29_straight_under_what_was_tapped(self):
        here = os.path.dirname(os.path.abspath(__file__))
        page = open(os.path.join(here, "arena_page", "game.js"), encoding="utf-8").read()
        css = open(os.path.join(here, "arena_page", "style.css"), encoding="utf-8").read()
        check = open(os.path.join(here, "tools", "layout_check.js"), encoding="utf-8").read()
        # an ink outline, a coloured head, a tail, the plates' hard shadow
        for part in (".tipcard", ".tiphead", ".tipbody", ".tiptail.up", ".tiptail.down", "drop-shadow"):
            self.assertIn(part, css)
        # Round 29: straight under the thing tapped (else straight over), no dodging; the check looks for the same
        place = page[page.index("function placeTip("):]
        place = place[:place.index("\n}\n")]
        self.assertIn("TIP_GAP", place)
        for dodge in ("hudbox", "actor", "bubble", "tcard", "cost"):
            self.assertNotIn(dodge, place)
        for gone in ("tipRects", "TIP_NEVER", "tipOverSay"):
            self.assertNotIn(gone, page)
        self.assertIn("not directly under or over the thing tapped", check)
        self.assertIn("the tail points beside the thing tapped", check)
        self.assertNotIn("over a fighter's face", check)
        # the special's head draws its star, so its name carries none
        for code in language.LANGUAGES:
            language.choose(code)
            for head, _ in words.for_the_page()["tips"]["special"].values():
                self.assertNotIn("\u2605", head)
        language.choose("en")


class LosingSlipPicture(unittest.TestCase):
    """Round 27: the losing slip has a picture in the trophy's place: the visitor's creature, plastered, brave."""

    TALLY = {"hits": 2, "lost": 6, "big": 0, "wasted": 1, "poisoned": False, "sudden": False, "rounds": 5}

    def slips(self, word):
        made = rules.new_card(word)
        me, foe = rules.Fighter(made), rules.Fighter(rules.new_card("lava"))
        lost = arena.result_slip(made, None, "x", lost=(me, foe, self.TALLY, 1))
        won = arena.result_slip(made, 0, "x", out=rules.new_card("lava"))
        second = arena.result_slip(made, 1, "x", out=rules.new_card("lava"))
        return lost, won, second

    def test_the_lost_slip_has_the_plastered_creature_the_won_one_the_trophy_never_both(self):
        for code in language.LANGUAGES:
            language.choose(code)
            for word in ("moss", "lava", "kettle", "\u6c34", "x"):
                lost, won, second = self.slips(word)
                pics = lambda slip: [line for line in slip if isinstance(line, creature.Picture)]
                self.assertEqual([p.brave for p in pics(lost)], [True], word)
                self.assertTrue(all(not p.brave for p in pics(won)), word)
                self.assertEqual(len(pics(won)), len(arena.trophy()))
                self.assertEqual(pics(second), [])                     # 2nd and 3rd stay as they were
                at = next(i for i, line in enumerate(lost) if isinstance(line, creature.Picture))
                self.assertIn(words.say("paper so close"), lost[at + 1])
                self.assertEqual(sum(words.say("paper so close") in str(line) for line in lost), 1)
                for slip in (lost, won):
                    for line in slip:
                        if isinstance(line, creature.Picture):
                            self.assertLessEqual(line.width * line.scale, creature.PAPER_DOTS)
                        else:
                            self.assertLessEqual(receipts.columns(line), 32, line)
        language.choose("en")

    def test_the_lost_slip_grows_by_no_more_than_the_trophy(self):
        trophy = arena.trophy()
        tall = trophy[0].height * trophy[0].scale if trophy else 175
        for i in range(120):
            made = rules.new_card("word%d" % i)
            picture = creature.Picture.plastered(made)
            # it takes the blank line's place (26 dots) and adds one line of words (26 dots)
            self.assertLessEqual(picture.height * picture.scale, tall, made["word"])
            self.assertEqual(picture.width * picture.scale, 192)


    def test_round_28_the_sign_reads_on_thermal_paper_for_every_creature(self):
        """Stars over its head carry it; a big plaster across the side or top of its head; never over its eyes or
        mouth; for the 18 hand-drawn creatures and 120 assembled ones; no taller than the trophy."""
        trophy = arena.trophy()
        tall = trophy[0].height * trophy[0].scale if trophy else 175
        cards = []
        for element, cast in creature.CAST.items():
            for name in cast:
                made = rules.new_card(name)
                made["element"] = element
                self.assertEqual(creature.character_of(made), name)
                cards.append(made)
        cards += [rules.new_card("word%d" % i) for i in range(120)]
        for made in cards:
            drawing = creature.draw(made)
            plain, picture = drawing.bits(), creature.Picture.plastered(made)
            self.assertLessEqual(picture.height * picture.scale, tall, made["word"])
            self.assertEqual(picture.width * picture.scale, 192)
            # the stars: solid ink in the picture's top rows, above the creature's own first row
            top = picture.bits[: 8 * creature.W]
            self.assertGreaterEqual(sum(top), 12, made["word"])
            # its eyes and mouth are as they were
            shift = picture.from_row
            for ex, ey in list(drawing.eyes) + ([drawing.mouth] if drawing.mouth else []):
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        x, y = int(ex) + dx, int(ey) + dy
                        self.assertEqual(picture.bits[(y - shift) * creature.W + x], plain[y * creature.W + x], made["word"])


class PrinterTrouble(unittest.TestCase):
    """Round 27: a printer that fails mid-run (pulled out, jammed) does not end the run; the screen says so plainly."""

    def test_a_failing_printer_does_not_stop_the_run_and_the_screen_says_so(self):
        language.choose("en")

        class Broken(Roll):
            def print_lines(self, lines, code=None):
                raise OSError("USBError: [Errno 19] No such device")

        stage = Script("hotpot", skip=True)
        stage.thanking = ["print", True]
        book = arena.Collection(None)
        with tempfile.TemporaryDirectory() as folder, unittest.mock.patch("sys.stderr"):
            arena.one_visit(Broken(), stage, arena.Ladder(os.path.join(folder, "l.json")), rng=random.Random(1), book=book)
        self.assertEqual(len(book.cards), 1)                    # the run went to its end and the creature was kept
        trouble = words.say("printer trouble")
        self.assertGreaterEqual(stage.printed_texts.count(trouble), 3)   # hatch card, result, reprint: each said so
        for code in language.LANGUAGES:
            language.choose(code)
            for key in ("printer trouble", "printer no paper", "printer ran out"):
                self.assertTrue(words.say(key).strip())
        language.choose("en")

    def test_an_empty_roll_is_said_and_skipped_and_one_that_runs_out_is_said(self):
        language.choose("en")

        class Empty(Roll):
            def paper_out(self):
                return True

        class RunsOut(Roll):
            def paper_out(self):
                return bool(self.sheets)          # there was paper for the first sheet only

        for printer, said, sheets in ((Empty(), "printer no paper", 0), (RunsOut(), "printer ran out", 1)):
            stage = Script("hotpot", skip=True)
            book = arena.Collection(None)
            with tempfile.TemporaryDirectory() as folder:
                arena.one_visit(printer, stage, arena.Ladder(os.path.join(folder, "l.json")), rng=random.Random(1), book=book)
            self.assertEqual(len(book.cards), 1)
            self.assertIn(words.say(said), stage.printed_texts)
            self.assertEqual(len(printer.sheets), sheets)

if __name__ == "__main__":
    unittest.main()
