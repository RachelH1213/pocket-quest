"""The arena: type a word, get a creature, climb the ladder.

    python3 arena.py
    POCKETQUEST_SCREEN=web python3 arena.py

A second game on the same machine as the chapter, and built out of the same
parts: `hardware.py` for the printer and the keyboard, `receipts.py` for how
text meets paper, `narrator.py`'s way of reaching the model. The chapter is
untouched and so are its tests.

**What each part of the machine is for.**

- The **model** reads the word and decides what kind of creature it is. Once,
  when the creature is made. See `summoner.py`.
- The **program** owns every number and every outcome. See `arena_rules.py`.
- The **screen** shows the fight, because a fight is something that moves.
- The **paper** is what is left afterwards: the creature's card, printed the
  moment it hatches, and a slip saying how the run ended. Paper cannot be
  updated, so it is given the two things in a run that do not change.
- The **Pi** remembers who is on the ladder. The creature a visitor leaves on
  a seat is what the next visitor has to beat, which is the reason this is a
  machine standing in a room and not a web page.

This file is the run itself and knows nothing about how it is shown. It talks
to a *stage* -- `arena_stage.Terminal` or `arena_web.Browser`, which take the
same calls -- and to a printer.
"""

import datetime
import json
import os
import random
import sys
import threading
import unicodedata

import arena_rules as rules
import arena_stage
import arena_words as words
import creature
import hardware
import language
import receipts
import summoner
from arena_words import name, name_of, rank, say

COLLECTION_FILE = os.path.expanduser(os.environ.get("POCKETQUEST_COLLECTION") or "~/.pocketquest-collection.json")
COLLECTION_CAP = 200     # the oldest go first
LADDER_FILE = os.path.expanduser(
    os.environ.get("POCKETQUEST_LADDER") or "~/.pocketquest-ladder.json"
)
WORD_COLUMNS = 16  # a name has to fit across the paper, and half of it in Chinese
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arena_page", "art")


# What a stage raises when the visitor asks for the other language. It lives
# with the stages, because they are what raise it.
Switch = arena_stage.Switch

# The frame round a visit, as a game at a showcase has one: a title that
# plays to the room, how to play, and a goodbye. Every clock in it is here,
# in the game; a stage only keeps the time it is given.
IDLE_AFTER = int(os.environ.get("POCKETQUEST_IDLE") or 90)   # nobody touches anything for this long...
STILL_FOR = 10        # ...and "still there?" counts down this long before the visit is given up
ATTRACT_EVERY = 4     # the title shows other creatures this often while nobody is there
THANKS_FOR = 20       # the goodbye goes back to the title by itself after this long
ON_THE_TITLE = 4      # how many creatures stand on the title
# each reward's own icon on its button: the thing it raises (no plus: the name already says +1)
REWARD_ICON = {"mend": "heart", "sharpen": "strike", "toughen": "maxhp", "focus": "energy", "thorns": "thorns", "leech": "leech"}


class Abandoned(hardware.Restart):
    """Nobody was there: back to the title, as a fresh start is.

    Raised in the middle of a question, so nothing after it happens: no
    paper is printed and the ladder is not touched.
    """


class Attended:
    """A stage with somebody expected in front of it.

    Each question is asked with the game's own clock. When nobody answers in
    time, the stage asks whether anybody is still there; an answer asks the
    question again, and silence ends the visit. Everything else is the stage's.
    """

    def __init__(self, stage, after=IDLE_AFTER, grace=STILL_FOR):
        self.stage, self.after, self.grace = stage, after, grace

    def __getattr__(self, name):
        return getattr(self.stage, name)

    def _asked(self, question, *args):
        while True:
            try:
                return question(*args, wait=self.after)
            except arena_stage.Idle:
                if not self.stage.still_there(still_spec(self.grace), wait=self.grace):
                    raise Abandoned()

    def ask_word(self, placeholder, button, refusal="", back=""):
        return self._asked(self.stage.ask_word, placeholder, button, refusal, back)

    def choose(self, options):
        return self._asked(self.stage.choose, options)

    def turn(self, bubble, message, options):
        return self._asked(self.stage.turn, bubble, message, options)

    def howto(self, spec):
        return self._asked(self.stage.howto, spec)

    def collection(self, spec):
        return self._asked(self.stage.collection, spec)


# ------------------------------------------------------------------ the ladder

class Collection:
    """Every creature hatched on this stand, newest last, kept between runs; and the day's running number.

    Like the ladder it never takes a run down: a file that cannot be read starts empty, and one that cannot
    be written is kept in memory. `path` None keeps it in memory only.
    """

    def __init__(self, path=COLLECTION_FILE):
        self.path, self.day, self.today, self.cards, self.titles = path, "", 0, [], {}
        if path:
            try:
                with open(path, encoding="utf-8") as file:
                    saved = json.load(file)
                self.day, self.today = str(saved["day"]), int(saved["today"])
                self.cards = [card for card in saved["cards"] if Ladder._sound(card)][-COLLECTION_CAP:]
                self.titles = {key: dict(found) for key, found in saved.get("titles", {}).items()
                               if key in rules.TITLE_IDS and isinstance(found, dict)}
            except Exception:
                pass

    def save(self):
        if not self.path:
            return
        try:
            scratch = self.path + ".new"
            with open(scratch, "w", encoding="utf-8") as file:
                json.dump({"day": self.day, "today": self.today, "cards": self.cards, "titles": self.titles}, file, ensure_ascii=False, indent=1)
            os.replace(scratch, self.path)
        except Exception:
            pass

    def stamp(self, card, now):
        """Give a new creature the day's next number and the time it hatched, and keep a copy of it."""
        day = now.strftime("%Y-%m-%d")
        if day != self.day:
            self.day, self.today = day, 0
        self.today += 1
        card.update(no=self.today, day=day, at=now.strftime("%H:%M"))
        self.cards.append(dict(card))
        del self.cards[:-COLLECTION_CAP]
        self.save()

    def entitle(self, card, key, fill):
        """The title a run earned, on its creature's copy and in the album. True the first time it is found."""
        for kept in reversed(self.cards):
            if kept.get("no") == card.get("no") and kept.get("day") == card.get("day") and kept["word"] == card["word"]:
                kept.update(title=key, title_fill=fill)
                break
        new = key not in self.titles
        if new:
            self.titles[key] = {"fill": fill, "no": card.get("no"), "word": card["word"], "day": card.get("day", "")}
        self.save()
        return new

    def newest_first(self):
        return list(reversed(self.cards))


class Ladder:
    """The three seats, and the file that remembers them between runs.

    It never takes a run down. A ladder that cannot be read starts over with
    the station's own three, and one that cannot be written is kept in memory:
    a visitor standing at the printer must not meet a stack trace because a
    file in a home directory was not writable.
    """

    def __init__(self, path=LADDER_FILE):
        self.path = path
        self.cards = rules.default_thrones()
        try:
            with open(path, encoding="utf-8") as file:
                saved = json.load(file)
            cards = saved["cards"]
            for card in cards:      # the station's three under their old names
                if card.get("station") and card.get("word") in rules.RENAMED:
                    card["word"] = card["name"] = rules.RENAMED[card["word"]]
            if len(cards) == 3 and all(self._sound(card) for card in cards):
                self.cards = cards
        except Exception:
            pass

    @staticmethod
    def _sound(card):
        """Whether a saved card is one this version of the game can still use."""
        try:
            return (
                all(card[key] in options for key, options in rules.CHOICES.items()
                    if key not in rules.LOOK)
                and creature.knows(card["look"])
                and isinstance(card["word"], str)
                and isinstance(card["name"], str)
            )
        except Exception:
            return False

    def save(self):
        try:
            scratch = self.path + ".new"
            with open(scratch, "w", encoding="utf-8") as file:
                json.dump({"cards": self.cards}, file, ensure_ascii=False, indent=1)
            os.replace(scratch, self.path)  # whole, or not at all
        except Exception:
            pass

    def taken(self, word):
        return any(card["word"].lower() == word.lower() for card in self.cards)

    def take(self, seat, card):
        """Put a card on a seat. Everything below moves down and the last one
        leaves; that one is handed back."""
        if seat == 0:
            card["crowned"] = True
        self.cards.insert(seat, card)
        out = self.cards.pop()
        self.save()
        return out


# ------------------------------------------------- what a stage is handed

def card_view(card):
    """A card as a stage needs it: every word already written, and the
    drawing as labelled pixels."""
    drawing = creature.draw(card)
    return {
        "name": name_of(card),
        "element": card["element"],
        "element_name": name(card["element"]),
        "beats_name": name(rules.BEATS[card["element"]]),
        "size_name": name(card["size"]),
        "temper_name": name(card["temper"]),
        "special_name": name(card["special"]),
        "shiny": card["shiny"],
        "defended": card["defended"],
        "number": number_of(card), "rarity": rarity_of(card), "rare": rare_kind(card),
        "pixels": drawing.pixels(),
        "blink": drawing.pixels(blink=True),
        "hue": drawing.hue,
        "palette": drawing.palette,
        "character": drawing.character,
        "span": drawing.span,
        "faces": drawing.faces,
    }


def number_of(card):
    """The day's running number, "No.027", for a creature hatched since numbers began; else nothing."""
    return say("number", n=f"{card['no']:03d}") if card.get("no") else ""


def origin_of(card, full=False):
    """Whose creature it is, never a person's name: the house's own, or a visitor's and when it hatched."""
    if card.get("station"):
        return say("origin house full" if full else "origin house")
    if card.get("at"):
        return say("origin visitor full" if full else "origin visitor", at=card["at"])
    return say("origin someone")


def rare_kind(card):
    return "secret" if card.get("secret") else "shiny" if card.get("shiny") else ""


def rarity_of(card):
    """Nothing for an ordinary creature; ★ SHINY, or ★★ SECRET for a secret word."""
    kind = rare_kind(card)
    return say(f"rarity {kind}") if kind else ""


def perks_of(fighter):
    """The rewards a fighter carries that change how a round goes, for the icons on its plate."""
    return [{"key": key, "name": say(f"reward {key}"), "text": say(f"reward {key} note short", a=count - 1, b=count)}
            for key, count in (("thorns", fighter.thorns), ("leech", fighter.leech)) if count]


def fighter_view(fighter):
    card = fighter.card
    return {
        "name": name_of(card),
        "hp": fighter.hp,
        "max": fighter.max_hp,
        "qi": fighter.qi,
        "poisoned": fighter.poisoned,
        "traits": name(card['temper']) + words.SPLIT + f"{say('special')} {name(card['special'])}",
        "temper": card["temper"], "special": card["special"],     # which, for the tips the page shows on a tap
        "perks": perks_of(fighter),
        "card": card_view(card),
        # Its whole card, for a stage that lets the player look at one in the
        # middle of a fight.
        "panel": card_panel(card, fighter),
    }


def card_panel(card, fighter, lines=()):
    """The card as it is shown on a stage: the same facts the paper carries."""
    chips = [
        {"text": f"{name(card['element'])} {say('beats')} "
                 f"{name(rules.BEATS[card['element']])}", "element": card["element"]},
        {"text": f"{say('size')} {name(card['size'])}"},
    ]
    if card["shiny"]:
        chips.append({"text": say("shiny"), "kind": "gold"})
    if card["defended"]:
        chips.append({"text": say("held", n=card["defended"])})
    paras = [
        {"bold": f"{say('temper')} {name(card['temper'])}", "text": words.does(card["temper"])},
        {"bold": f"{say('special')} {name(card['special'])}", "text": words.does(card["special"])},
    ]
    paras += [{"text": line, "soft": True} for line in lines]
    if card["shiny"]:
        paras.append({"text": say("shiny does", n=rules.SHINY_HP), "soft": True})
    if fighter.seat_hp:
        paras.append({"text": say("seat does", n=fighter.seat_hp), "soft": True})
    blood = f"{max(0, fighter.hp)}/{fighter.max_hp}" if fighter.hp < fighter.max_hp else str(fighter.max_hp)
    # The same card for the page as one small collectible card:
    # portrait, name, what beats what, one row of numbers, then one tagged line each.
    tagged = [{"tag": name(card["temper"]), "text": say(f"{card['temper']} line"), "kind": card["temper"], "tip": ["temper", card["temper"]]},
              {"tag": name(card["special"]), "text": say(f"{card['special']} line"), "star": True, "tip": ["special", card["special"]]}]
    if fighter.seat_hp:
        tagged.append({"tag": say("seat tag"), "text": say("seat short", n=fighter.seat_hp, rank=rank(rules.SEAT_HP.index(fighter.seat_hp)))})
    collectible = {
        "portrait": card_view(card), "name": name_of(card), "element": card["element"],
        "beats": [card["element"], rules.BEATS[card["element"]]], "beats_word": say("beats"),
        "facts": [["hp", blood], ["atk", str(fighter.atk)], ["qi", str(fighter.open_qi)]],
        "labels": {"hp": say("stat hp"), "atk": say("stat strike"), "qi": say("energy")},
        "size": f"{say('size')} {name(card['size'])}", "size_parts": [say("size"), name(card["size"])],
        "shiny": say("shiny") if card["shiny"] else "",
        "held": card["defended"], "lines": tagged,
        # the place it holds, for the medal on its portrait when somebody looks at it
        "place": None if fighter.seat_hp == 0 else rules.SEAT_HP.index(fighter.seat_hp),
        "new_word": say("you tag"),
        "number": number_of(card), "rarity": rarity_of(card), "rare": rare_kind(card),
    }
    return {
        # the box under the stage explains what the card only names
        "kind": "card", "card": collectible, "say": " ".join([say(
            "card say", element=name(card["element"]), temper=name(card["temper"]), temper_line=say(f"{card['temper']} line"),
            special=name(card["special"]), special_line=say(f"{card['special']} line"))] + [t["text"] for t in tagged[2:]]),
        "portrait": card_view(card),
        "name": name_of(card),
        "chips": chips,
        "stats": [[blood, say("hp")], [str(fighter.atk), say("atk")],
                  [str(fighter.open_qi), say("open qi")]],
        "paras": paras,
    }


def seat_views(ladder):
    return [
        {"rank": rank(seat), "card": card_view(card),
         "sub": name(card["temper"]) + (
             # how many it turned away, on a player's creature only: the house's own count from games before means nothing
             words.SPLIT + say("held", n=card["defended"]) if card["defended"] and not card.get("station") else ""),
         "panel": seat_panel(card, seat)}
        for seat, card in enumerate(ladder.cards)
    ]


def seat_panel(card, seat):
    """A creature on the podium, looked at: its card with the seat on its strip, and the box under the
    stage saying what its temper and special do."""
    return dict(card_panel(card, rules.Fighter(card, seat)), over=say(f"seat role {seat}", rank=rank(seat)), origin=origin_of(card),
                say=origin_of(card, full=True) + " " + say(
        "inspect says", name=name_of(card), temper=name(card["temper"]), temper_does=words.does(card["temper"]),
        special=name(card["special"]), special_does=words.does(card["special"])))


def step_view(step, me):
    """One step of a round, for a stage: who did it, what it was, and the
    lines it is told in. `me` and `foe` instead of objects."""
    side = lambda fighter: "me" if fighter is me else "foe"
    view = {key: value for key, value in step.items() if key not in ("who", "foe", "poison")}
    view["who"] = side(step["who"])
    view["element"] = step["who"].card["element"]
    if "poison" in step:
        view["poison"] = side(step["poison"])
    if "special" in step:
        view["label"] = name(step["special"])
        view["shout"] = say("shout special", special=name(step["special"]))
    view["qi"] = {side(step["who"]): step["who_qi"], side(step["foe"]): step["foe_qi"]}
    view["lines"] = words.lines_for(step)
    return view


# ------------------------------------------------------------------ on paper

def header():
    """The banner at the top of a card, if somebody has made one.

    `docs/ART.md` says how. Without the file the card starts with the name
    of the game in plain type, which is what it did before there was art.
    """
    try:
        banner = [creature.Picture.from_pbm(os.path.join(ART, "print-header.pbm"))]
    except Exception:
        banner = []
    return banner + [receipts.centre(say("arena"))]


def trophy():
    try:
        return [creature.Picture.from_pbm(os.path.join(ART, "print-trophy.pbm"))]
    except Exception:
        return []


def lost_picture(card):
    """The losing slip's picture, in the trophy's place and about its size: the creature, plastered, ready again."""
    try:
        return [creature.Picture.plastered(card)]
    except Exception:
        return []


def on_paper(text):
    """A line as the printer can print it.

    The printer's Chinese font is GBK and its English one is a codepage, and
    neither has the star the screen uses for a shiny creature.
    """
    return text.replace("✦", "*").replace("★", "*")


def fact_lines(fact):
    """One fact about a creature, on as many lines as it needs.

    A fact that fits is one line. One that does not is broken after its
    colon, and what it does goes underneath and a little in. Folded
    wherever the paper ran out, "之后每回合对方掉 2 点血" left the last
    character on a line by itself.

    The two columns it is moved in are given up when they cost a line:
    "4 damage, and heals you as much" fits the paper and does not fit two
    columns in from its edge, and "much" alone is the same fault again.
    """
    if receipts.columns(fact) <= receipts.WIDTH:
        return [fact]
    for colon in ("：", ": "):
        head, found, rest = fact.partition(colon)
        if found:
            in_a_little = receipts.fold(rest.strip(), receipts.WIDTH - 2)
            at_the_edge = receipts.fold(rest.strip(), receipts.WIDTH)
            if len(at_the_edge) < len(in_a_little):
                return [head + colon.rstrip()] + at_the_edge
            return [head + colon.rstrip()] + ["  " + line for line in in_a_little]
    return receipts.wrap([fact])


def card_slip(card, fighter):
    """The creature's card. Printed once, when it hatches, and kept."""
    element = card["element"]
    lines = [receipts.rule()] + header() + [
        "",
        creature.Picture.of(card),
        receipts.centre(name_of(card) + (" *" if card["shiny"] else "")),
        *([receipts.centre("  ".join(part for part in (number_of(card), rarity_of(card)) if part))] if card.get("no") else []),
        receipts.centre(say("paper by model" if card["by"] == "model" else "paper by program")),
        receipts.rule(receipts.LIGHT),
    ]
    facts = [
        say("paper element", element=name(element), beats=name(rules.BEATS[element])),
        say("paper size", size=name(card["size"])),
        say("paper numbers", hp=fighter.max_hp, atk=fighter.atk, qi=fighter.open_qi),
        say("paper temper", temper=name(card["temper"]), does=words.does(card["temper"])),
        say("paper special", special=name(card["special"]), does=words.does(card["special"])),
    ]
    if card["shiny"]:
        facts.append(say("paper shiny", n=rules.SHINY_HP))
    for fact in facts:
        lines += fact_lines(fact)
    if card["line"]:
        lines += [receipts.rule(receipts.LIGHT)] + receipts.wrap([f"\"{card['line']}\""])
    lines.append(receipts.rule())
    return [on_paper(line) if isinstance(line, str) else line for line in lines]


def spaced(text):
    """A line in big plain letters, as far as the printer's one size goes: each letter apart, each word further."""
    return "  ".join(" ".join(word) for word in text.split())


def board_slip(card, seat):
    """The board card: the copy of a seated creature's card that stays on the stand, pinned on the ladder board.

    The hatch card is the visitor's to keep. This one says which seat it is pinned to, its numbers as the seat has
    them (what the next visitor fights), the title its run earned and when it took the seat, and that it is for the
    board. A house champion says so where a visitor's card says who made it. Never longer than the hatch card."""
    fighter = rules.Fighter(card, seat)
    made = say("paper house") if card.get("station") else say("paper by model" if card.get("by") == "model" else "paper by program")
    lines = [receipts.rule(), receipts.centre(spaced(rank(seat))), receipts.rule(), "",
             creature.Picture.of(card),
             receipts.centre(name_of(card) + (" *" if card["shiny"] else "")),
             *([receipts.centre("  ".join(part for part in (number_of(card), rarity_of(card)) if part))] if card.get("no") else []),
             receipts.centre(made),
             receipts.rule(receipts.LIGHT)]
    for fact in (say("paper numbers", hp=fighter.max_hp, atk=fighter.atk, qi=fighter.open_qi),
                 say("paper temper", temper=name(card["temper"]), does=words.does(card["temper"])),
                 say("paper special", special=name(card["special"]), does=words.does(card["special"]))):
        lines += fact_lines(fact)
    if card.get("title") in rules.TITLE_IDS or card.get("seated"):
        lines.append(receipts.rule(receipts.LIGHT))
        if card.get("title") in rules.TITLE_IDS:
            lines.append(receipts.centre(say("title", title=say(f"title {card['title']}"))))
        if card.get("seated"):
            lines.append(receipts.centre(say("paper seated at", at=card["seated"])))
    lines += [receipts.rule(), receipts.centre(say("paper for the board")), receipts.rule()]
    return [on_paper(line) if isinstance(line, str) else line for line in lines]


def print_board(printer=None, ladder=None):
    """`arena.py --print-board`: the three seats' board cards, first place first, for setting the stand up or after
    a jam. Prints and returns; starts no game."""
    if printer is None:
        printer, _ = hardware.get_hardware()
    ladder = ladder or Ladder()
    for seat in range(3):
        printer.print_lines(board_slip(ladder.cards[seat], seat))
    return printer


def result_slip(card, seat, title, out=None, lost=None, why=""):
    """How the run ended. The second and last thing a run prints."""
    lines = [receipts.rule(), receipts.centre(say("arena")), receipts.centre(say("paper result")), ""]
    if seat is not None:
        if seat == 0:
            lines += trophy()
        lines += [
            receipts.centre(name_of(card)),
            receipts.centre(say("paper took top") if seat == 0
                            else say("paper took rank", rank=rank(seat))),
            receipts.centre(say("title", title=title)),
            *[receipts.centre(line) for line in receipts.wrap([why] if why else [])],
            receipts.rule(receipts.LIGHT),
        ]
        # the visitor pins the card they already hold on the stand's board; it is not printed twice
        lines += receipts.wrap([say("paper next"), say("paper out", name=name_of(out)), "", say("paper pin yours", rank=rank(seat))])
    else:
        me, foe, tally, seat_lost = lost
        # where the winner's slip has the trophy, the visitor's own creature with a plaster and a brave face; it
        # brings its own margin, so it takes the blank line's place and the slip grows by less than the trophy
        picture = lost_picture(card)
        if picture:
            lines = lines[:-1] + picture + [receipts.centre(say("paper so close"))]
        lines += [
            receipts.centre(name_of(card)),
            receipts.centre(say("paper no seat")),
            receipts.centre(say("title", title=title)),
            *[receipts.centre(line) for line in receipts.wrap([why] if why else [])],
            receipts.rule(receipts.LIGHT),
        ]
        lines += receipts.wrap(
            [say("paper lost to", rank=rank(seat_lost), name=name_of(foe.card)), ""]
            + [f"- {reason}" for reason in words.explain(me, foe, tally)]
        )
    lines.append(receipts.rule())
    return [on_paper(line) if isinstance(line, str) else line for line in lines]


# ------------------------------------------------------------------ one fight

def tidy(typed):
    """What somebody typed, as a word the game can use.

    One line, no control characters, and cut to what fits across the paper
    under a creature. `receipts.cut_to` counts columns, so eight Chinese
    characters or sixteen letters.
    """
    kept = "".join(
        ch for ch in (typed or "") if not unicodedata.category(ch).startswith("C")
    )
    word = receipts.cut_to(" ".join(kept.split()), WORD_COLUMNS).strip()
    # Punctuation and spaces at either end are not part of the name ("；啊；啊；" is 啊；啊); a word that was
    # nothing else is no word, and is asked for again.
    edge = lambda ch: unicodedata.category(ch)[0] in "PZ"
    start, end = 0, len(word)
    while start < end and edge(word[start]):
        start += 1
    while end > start and edge(word[end - 1]):
        end -= 1
    return word[start:end]


def weather_view(weather):
    """The field's weather as a stage shows it: its name, what it does, and a line for the box."""
    # a clear sky is its name alone: there is nothing it does to say
    return {"key": weather, "name": say(f"weather {weather}"), "text": say(f"weather tag {weather}") if weather != "clear" else "",
            "line": say("weather line", weather=say(f"weather {weather}"), does=say(f"weather does {weather}"))}


def fight(stage, me, foe, seat, stats, rng, sky=None):
    """One fight on the ladder. Returns (won, tally): the tally is what the
    player did wrong, counted as it happened, for the slip if they lose."""
    tally = {"hits": 0, "lost": 0, "big": 0, "wasted": 0, "poisoned": False, "sudden": False, "rounds": 0}
    stage.open(fighter_view(me), fighter_view(foe), sky)
    won = None
    for round_number in range(1, 40):
        theirs = rules.champion_move(foe, me, rng)
        secret = rules.hidden(foe, round_number)
        short, long = words.intent(me, foe, theirs)
        if secret:
            short, long = say("hidden"), say("hidden long", name=name_of(foe.card))
        if round_number == rules.SUDDEN:
            long = words.then(long, say("warn sudden"))
        elif round_number > rules.SUDDEN:
            long = words.then(long, say("warn shrinking", n=rules.SQUEEZE))
        elif round_number == 1 and seat == 2:
            long = words.then(long, say("warn first"))
        can = me.can()
        options = []
        for act in rules.ACTS:
            label = name(act)
            if act == "special":
                label = name(me.card['special'])   # its key says which special; the star and the colour say it is one
            # a move that costs energy carries what it needs, and the energy it needs: a key that cannot be pressed
            # always says what it needs, on the page too while the round plays out and the energy changes under it
            cost = {"strike": 1, "special": rules.MAX_QI}.get(act, 0)
            needs = say(f"needs {cost}") if cost else ""
            hint = needs if act not in can else words.button_note(me, act)
            options.append({"act": act, "label": label, "note": hint, "off": act not in can, "cost": cost, "needs": needs})
        mine = rules.ACTS[stage.turn(short, long, options)]

        its = rules.hit(foe, me)
        steps = rules.resolve(me, foe, mine, theirs)

        big = next((s for s in steps if s["who"] is foe and s["kind"] == "special"), None)
        bounce = mine == "special" and me.card["special"] == "mirror"
        verdict, mood = "", ""
        if theirs == "strike" and mine == "guard":
            verdict, mood = say("you blocked"), "good"
        elif theirs == "strike" and bounce:
            verdict, mood = say("you bounced strike"), "good"
        elif theirs == "strike":
            # A trade is something the player chose with the numbers in front
            # of them, so it is not called a mistake. The blood is gone all
            # the same and is counted.
            if mine == "strike":
                verdict = say("you traded", its=its, mine=rules.hit(me, foe))
            else:
                verdict, mood = say("you were open", n=its), "bad"
            tally["hits"] += 1
            tally["lost"] += its
        elif big and big.get("mirrored"):
            verdict, mood = say("you bounced special"), "good"
        elif big and big.get("poison") is me:
            verdict, mood = say("you were poisoned", n=rules.VENOM), "bad"
            tally["poisoned"] = True
        elif big and big.get("dmg"):
            verdict, mood = say("you took special", n=big["dmg"]), "bad"
            tally["big"] += big["dmg"]
        elif mine == "strike" and theirs == "guard":
            verdict, mood = say("you were blocked"), "bad"
            tally["wasted"] += 1
        elif mine == "strike" and theirs == "charge":
            verdict, mood = say("you hit open"), "good"
        elif mine == "guard":
            verdict = say("you guarded nothing")
        rules.count_round(stats, me, foe, mine, theirs, steps)
        tally["rounds"] = round_number

        acts = {
            "me": {"act": mine, "label": options[rules.ACTS.index(mine)]["label"],
                   "mirror": mine == "special" and me.card["special"] == "mirror"},
            "foe": {"act": theirs,
                    "label": name(foe.card['special']) if theirs == "special" else name(theirs),
                    "mirror": theirs == "special" and foe.card["special"] == "mirror"},
        }
        stage.round(acts, [step_view(step, me) for step in steps],
                    fighter_view(me), fighter_view(foe), {"text": verdict, "mood": mood})

        if round_number >= rules.SUDDEN and me.hp > 0 and foe.hp > 0:
            me.hp -= rules.SQUEEZE
            foe.hp -= rules.SQUEEZE
            stage.squeeze(not tally["sudden"], rules.SQUEEZE, fighter_view(me), fighter_view(foe),
                          say("ring shrinks", n=rules.SQUEEZE), say("banner shrink"))
            tally["sudden"] = stats["sudden"] = True
        if me.hp <= 0 and foe.hp <= 0:
            won = False  # a tie goes to whoever was sitting there
            stage.finish(False, fighter_view(me), fighter_view(foe), say("banner lost"), say("both down"))
            break
        if me.hp <= 0 or foe.hp <= 0:
            won = foe.hp <= 0
            stage.finish(won, fighter_view(me), fighter_view(foe),
                         say("banner won" if won else "banner lost"), "")
            break
    if won is None:  # forty rounds cannot happen once the ring shrinks; if it does, be kind
        won = True
        stage.finish(True, fighter_view(me), fighter_view(foe), say("banner won"), "")
    return won, tally


# ------------------------------------------------------------------ one run

def one_run(printer, stage, ladder, summon=summoner.summon, rng=random, note=lambda message: None,
            book=None, clock=datetime.datetime.now):
    """One visitor: a word, a creature, as far up the ladder as it gets."""
    book = book if book is not None else Collection(None)
    stage.track(None)
    first = ladder.cards[2]
    want = rules.counter_of(first["element"])
    stage.lobby(seat_views(ladder), 2, None, say(
        "lobby hint", rank=rank(2), its=name(first["element"]), want=name(want),
        examples=say(f"examples {want}")))

    refusal = ""
    while True:
        word = tidy(stage.ask_word(say("type a word"), say("summon"), refusal, say("back to title")))
        if not word:
            refusal = say("no word")
        elif rules.blocked(word):        # before the model, the ladder, the log or the paper sees it
            refusal = say("word blocked")
        elif ladder.taken(word):
            refusal = say("word used", word=word)
        else:
            break

    stage.egg(word, say("hatching", word=word))
    card = summon(word, log=note)
    book.stamp(card, clock())       # its number, and a copy kept in the collection
    me = rules.Fighter(card)
    lines = [say("the model chose", word=word, element=name(card["element"]))
             if card["by"] == "model" else say("the program chose")]
    panel = dict(card_panel(card, me, lines), fresh=True)
    if card["line"]:     # the model's line is the card's flavour text; the bubble keeps the reading
        panel["card"] = dict(panel["card"], flavour='"' + card["line"] + '"')
    if card.get("secret"):   # a secret word's strip says so first, then the model's line if any
        tail = f' "{card["line"]}"' if card["line"] else ""
        panel["card"] = dict(panel["card"], flavour=say("secret word") + tail)
    running(stage, True)        # from here a run is under way: leaving it for the title is asked first
    stage.hatched(card_view(card), panel,
                  say("it is secret") if card.get("secret") else say("it is shiny") if card["shiny"] else "")
    on_the_printer(printer, stage, card_slip(card, me))
    stage.choose([{"label": say("go"), "note": say("go note", rank=rank(2)), "kind": "go", "icon": "play"}])
    stage.panel(None)

    stats = rules.fresh_stats(card)
    seat, lost = None, None
    for k in (2, 1, 0):
        foe = rules.Fighter(ladder.cards[k], k)
        me.ready()
        foe.ready()
        weather = rules.pick_weather(rng)      # new for every fight
        rules.set_weather(weather, me, foe)
        sky = weather_view(weather)
        stage.track(k)
        mine, its = name(me.card["element"]), name(foe.card["element"])
        if rules.edge(me, foe):
            matchup = say("you beat it", mine=mine, its=its, n=rules.EDGE)
        elif rules.edge(foe, me):
            matchup = say("it beats you", mine=mine, its=its, n=rules.EDGE)
        else:
            matchup = say("no edge", mine=mine, its=its)
        paras = [
            {"text": matchup},
            {"bold": name_of(foe.card), "text": say(
                "its numbers", hp=foe.max_hp, atk=foe.atk, temper=name(foe.card["temper"]),
                does=words.does(foe.card["temper"]))},
            {"bold": say("its special", special=name(foe.card["special"])),
             "text": words.does(foe.card["special"])},
        ]
        if foe.card["temper"] == "sly":
            paras.append({"text": say("it is sly"), "soft": True})
        # The same facts as two cards facing each other, and two short lines.
        def side(f, tag):
            return {"tag": tag, "name": name_of(f.card), "portrait": card_view(f.card), "element": f.card["element"],
                    # what it has now, out of its most, whenever the two differ: a card never shows full when it is not
                    "hp": f"{max(0, f.hp)}/{f.max_hp}" if f.hp < f.max_hp else str(f.max_hp), "atk": str(f.atk), "special": name(f.card["special"]),
                    "temper": name(f.card["temper"]),
                    "special_does": say(f'{f.card["special"]} card'), "temper_does": say(f'{f.card["temper"]} card'),
                    # the same card the hatch shows, drawn smaller: its numbers, temper and special
                    "card": card_panel(f.card, f)["card"],
                    # whose it is, on the champion's strip under its place
                    "origin": origin_of(f.card) if f is foe else ""}
        # who the elements favour, said once for the whole screen
        if rules.edge(me, foe):
            edge = {"who": "me", "text": say("edge yours", a=mine, b=its, n=rules.EDGE)}
        elif rules.edge(foe, me):
            edge = {"who": "foe", "text": say("edge theirs", a=its, b=mine, n=rules.EDGE)}
        else:
            edge = {"who": None, "text": say("edge none", a=mine, b=its)}
        if rules.edge(foe, me):
            first = {"beats": [foe.card["element"], me.card["element"]], "text": say("vs its hits", n=rules.EDGE)}
        elif rules.edge(me, foe):
            first = {"beats": [me.card["element"], foe.card["element"]], "text": say("vs your hits", n=rules.EDGE)}
        else:
            first = {"beats": [me.card["element"], foe.card["element"]], "even": True, "text": say("vs no edge")}
        temper = foe.card["temper"]
        second = {"tag": name(temper), "text": say("sly short") if temper == "sly" else say(f"{temper} line")}
        stage.panel({"title": say("challenge", rank=rank(k)),
                     "versus": [card_view(me.card), card_view(foe.card)], "paras": paras,
                     "kind": "versus", "sides": [side(me, say("you")), side(foe, rank(k))], "lines": [first, second],
                     "edge": edge, "labels": {key: say("stat " + key) for key in ("hp", "strike", "special", "temper")},
                     "weather": sky,
                     # the cards name the foe's special and temper; the box says what they do
                     "say": " ".join([say("you now short", hp=me.hp, max=me.max_hp, qi=me.open_qi), say(
                         "vs its tricks", name=name_of(foe.card).upper(), special=name(foe.card["special"]), temper=name(foe.card["temper"]),   # the name as its card writes it
                         special_does=say(f'{foe.card["special"]} card'), temper_does=say(f'{foe.card["temper"]} card'))])},
                    say("you now", hp=me.hp, max=me.max_hp, qi=me.open_qi))
        stage.choose([{"label": say("fight"), "kind": "go", "icon": "play"}])
        stage.panel(None)

        won, tally = fight(stage, me, foe, k, stats, rng, sky)
        if not won:
            ladder.cards[k]["defended"] += 1
            ladder.save()
            lost = (me, foe, tally, k)
            # Going on was a bet, and this is the other side of it: the seat
            # already won is gone as well. The button said so.
            seat = None
            break
        seat = k
        rules.count_win(stats, me, foe, tally["rounds"])
        if k == 0:
            break

        was = me.hp
        me.hp = min(me.max_hp, me.hp + rules.REST)
        # the real amount: nothing at full HP, and it says so
        rested = {"n": me.hp - was, "hp": me.hp, "max": me.max_hp}
        rest_key = "rested" if rested["n"] else "rested full"
        offered = rules.rewards_for(me, rng)
        notes = {
            "mend": (me.hp, min(me.max_hp, me.hp + 5)), "sharpen": (me.atk, me.atk + 1),
            "toughen": (me.max_hp, me.max_hp + 3), "focus": (me.open_qi, me.open_qi + 1),
            "thorns": (me.thorns, me.thorns + 1), "leech": (me.leech, me.leech + 1),
        }
        stage.panel({"title": say("you beat rank", rank=rank(k)), "paras": [
            {"text": say(rest_key, **rested)},
            {"text": say("pick a reward")}],
            "kind": "note", "portrait": card_view(me.card), "card": card_panel(me.card, me)["card"],
            "lines": [{"text": say(rest_key + " short", **rested)}] + [
                {"tag": perk["name"], "text": perk["text"], "perk": perk["key"]} for perk in perks_of(me)],
            "say": say("pick short"), "celebrate": 18})
        picked = offered[stage.choose([
            {"label": say(f"reward {key}"), "kind": "calm", "icon": REWARD_ICON[key], "reward": key,
             "note": say(f"reward {key} note short", a=notes[key][0], b=notes[key][1])}
            for key, _, _ in offered])]
        picked[2](me)

        above = rules.Fighter(ladder.cards[k - 1], k - 1)
        if rules.edge(me, above):
            odds = say("your element beats")
        elif rules.edge(above, me):
            odds = say("its element beats")
        else:
            odds = say("neither beats")
        stage.panel({
            "title": say("stop or go"),
            "portrait": card_view(above.card),
            "over": say("above is", rank=rank(k - 1)),
            "name": name_of(above.card),
            "chips": [
                {"text": name(above.card["element"]), "element": above.card["element"]},
                {"text": name(above.card["temper"])},
                {"text": f"{say('special')} {name(above.card['special'])}"},
                {"text": f"{say('hp')} {above.max_hp}"},
            ],
            "paras": [{"text": odds},
                      {"text": say("you have", hp=me.hp, max=me.max_hp, atk=me.atk)}],
            "kind": "card", "ribbon": say("stop or go"),
            "card": dict(card_panel(above.card, above)["card"], tag=rank(k - 1)),
            "say": say("stop or go short", odds=odds, hp=me.hp, max=me.max_hp, atk=me.atk),
        })
        stop = stage.choose([
            {"label": say("stop", rank=rank(k)), "note": say("stop note"), "kind": "calm", "icon": "stop"},
            {"label": say("go on", rank=rank(k - 1)), "note": say("go on note"), "kind": "go", "icon": "play"},
        ]) == 0
        stage.panel(None)
        if stop:
            break

    stage.track(None)
    key, fill = rules.title_with(stats, seat)
    title, why = say(f"title {key}"), say(f"why {key}", **fill)
    new = book.entitle(card, key, fill)
    card.update(title=key, title_fill=fill)   # its seat's copy carries the title too: the board card prints it
    found = say("titles found", n=len(book.titles), of=len(rules.TITLE_IDS))
    chips = [{"text": say("title", title=title), "kind": "gold"}]
    if seat is not None:
        card["seated"] = datetime.datetime.now().strftime("%H:%M")
        out = ladder.take(seat, card)
        seats = seat_views(ladder)
        if seat == 0:   # the page drops it in bare and lets the crown land on it
            bare = creature.draw(dict(card, crowned=False))
            seats[0]["card"]["bare"] = {"pixels": bare.pixels(), "blink": bare.pixels(blink=True), "span": bare.span}
        stage.lobby(seats, None, seat, "")
        paras = [{"text": say("on the stage now", name=name_of(card), out=name_of(out))}]
        if seat == 0:
            paras.append({"text": say("grew a crown"), "soft": True})
        stage.panel({"title": say("took the top") if seat == 0 else say("took rank", rank=rank(seat)),
                     "chips": chips, "paras": paras, "where": "top",
                     "celebrate": 70 if seat == 0 else 34,
                     "kind": "crowned", "badge": say("title", title=title), "seat": seat, "mark": say("you tag"),
                     "text": say("on the stage short", name=name_of(card), out=name_of(out)),
                     "say": say("after a seat")})
        slip = result_slip(card, seat, title, out=out, why=why)
    else:
        me, foe, tally, k = lost
        stage.panel({"title": say("lost to", rank=rank(k)), "chips": chips,
                     "paras": [{"bold": say("why"), "text": ""}],
                     "list": words.explain(me, foe, tally),
                     "kind": "lost", "portrait": card_view(card), "name": name_of(card), "badge": title,
                     "hp": f"{max(0, me.hp)}/{me.max_hp}", "hp_label": say("stat hp"),
                     "tips": words.tips(me, foe, tally), "say": say("after a loss")})
        slip = result_slip(card, None, title, lost=lost, why=why)
    on_the_printer(printer, stage, slip)
    # the end of a run: its one way on is also Esc's, so no screen after the last fight is a dead end
    stage.choose([{"label": say("next"), "kind": "go", "icon": "play", "esc": True}])
    stage.panel(None)
    # the title it earned, stamped on its own: why, and how many of them this stand has found
    stage.panel(title_spec_of(key, title, why, found, new, card))
    stage.choose([{"label": say("the end"), "kind": "go", "icon": "play", "esc": True}])
    stage.panel(None)
    return card


def title_spec_of(key, title, why, found, new, card):
    """The stamp at the end of a run."""
    return {"kind": "title", "key": key, "title": say("title earned"), "name": title, "why": why,
            "found": found, "new": say("title new") if new else "", "element": card["element"],
            "paras": [{"bold": title, "text": why}, {"text": found}],
            # the box under it does not repeat the stamp: it says there are more to find
            "say": say("title hook new" if new else "title hook", hook=say("title hook", of=len(rules.TITLE_IDS)), of=len(rules.TITLE_IDS))}


# ------------------------------------------------------------- round a visit

def still_spec(seconds):
    return {"title": say("still there"), "note": say("still note"),
            "button": say("still here"), "seconds": seconds}


# The title shows only these: a few of the cast and the common animals, each
# drawn the way it is meant to look (a cast word in its own element, never a
# random mix of parts), chosen by eye to stand well side by side.
TITLE_CAST = [("dragon", "fire"), ("cat", "fire"), ("lion", "fire"), ("fox", "fire"),
              ("duck", "water"), ("seal", "water"), ("penguin", "water"), ("turtle", "water"),
              ("bunny", "grass"), ("bird", "grass"), ("panda", "grass"), ("frog", "grass")]


def title_spec(rng=random):
    """The title: the name, the line under it, and a few creatures, a new few
    each time it is asked for, so the screen keeps moving for the room."""
    picked = rng.sample(TITLE_CAST, ON_THE_TITLE)
    cards = [dict(rules.new_card(word, {"element": element, "size": "medium"}), shiny=False) for word, element in picked]
    picked = [word for word, _ in picked]
    return {"logo": say("arena"), "tagline": say("tagline"), "start": say("press start"), "collection": say("collection"),
            "creatures": [card_view(card) for card in cards], "plain": picked}


def howto_specs(ladder):
    """How to play, in four panels of one idea each, each pictured with the
    game's own pieces: a real hatching and its card, the element ring, the
    three who are on the podium right now, and a fight's bubble and keys."""
    example = rules.new_card(say("howto example"), {"element": "fire"})
    drawing = creature.draw(example)
    a = "fire"
    b, c = rules.BEATS[a], rules.BEATS[rules.BEATS[a]]
    ring = {"a": name(a), "b": name(b), "c": name(c)}
    pages = [
        {"kind": "hatch", "text": say("howto hatch"), "card": card_view(example),
         "paper": "".join(str(bit) for bit in drawing.bits()), "plain": [say("howto plain hatch")]},
        {"kind": "ring", "text": say("howto ring", **ring), "ring": [a, b, c],
         "plain": [f"{name(a)} > {name(b)} > {name(c)} > {name(a)}"]},
        {"kind": "podium", "text": say("howto podium"),
         "seats": [card_view(card) for card in ladder.cards], "ranks": [rank(seat) for seat in range(3)],
         "plain": [f"{rank(seat)}  {name_of(card)}" for seat, card in enumerate(ladder.cards)]},
        # the fight as it looks: the champion it starts with, its bubble, and the four keys with their notes
        {"kind": "fight", "text": say("howto fight"), "energy": say("howto energy"), "card": card_view(ladder.cards[2]),
         "bubble": say("will strike", n=rules.Fighter(ladder.cards[2], 2).atk),
         "keys": [{"act": act, "label": name(act), "note": words.note(act)} for act in rules.ACTS],
         "plain": [say("howto plain fight"), "  ".join(name(act) for act in rules.ACTS), say("howto energy")]},
    ]
    for n, page in enumerate(pages, 1):
        page.update(title=say("how to play", n=n, of=len(pages)), step=n, of=len(pages),
                    next=say("lets go") if n == len(pages) else say("next"), skip=say("skip"),
                    back=say("back"), can_back=True)      # BACK on the first page is the way to the title
    return pages


NEXT, SKIP, BACK = 0, 1, 2      # what a how-to page can answer
PER_PAGE = 8                    # the collection's tiles on a page: four across, two down
TITLES_PER_PAGE = 6             # the titles album's rows on a page


def titles_spec(book, page=0):
    """The titles album: every title in its order, found ones with why, locked ones with how."""
    pages = -(-len(rules.TITLE_IDS) // TITLES_PER_PAGE)
    page = max(0, min(page, pages - 1))
    found = len(book.titles)
    entries = []
    for key in rules.TITLE_IDS[page * TITLES_PER_PAGE:(page + 1) * TITLES_PER_PAGE]:
        got = book.titles.get(key)
        entries.append({"key": key, "found": bool(got),
                        "name": say(f"title {key}") if got else say("title locked"),
                        "line": say(f"why {key}", **got["fill"]) if got else say(f"hint {key}")})
    return {"tab": "titles", "head": say("titles head", n=found, of=len(rules.TITLE_IDS)),
            "other": say("creatures tab", n=len(book.cards)), "page": page, "of": pages, "count": found,
            "titles": entries, "tiles": [], "empty": "",
            "prev": say("page prev"), "next": say("page next"), "back": say("collection back"),
            "plain": [f"{index + 1}. {entry['name']}  {entry['line']}" for index, entry in enumerate(entries)],
            "say": say("titles say")}


def is_mine(card, mine):
    """Whether a kept card is this run's creature (the book keeps a copy, so by its word and its stamp)."""
    return bool(mine) and all(card.get(k) == mine.get(k) for k in ("word", "no", "day", "at"))


def collection_spec(book, page=0, opened=None, tab="cards", mine=None):
    """The collection as a stage draws it: one page of tiles, newest first, or one card opened from it. `mine`, from
    the goodbye: this run's creature, marked YOU on its tile."""
    if tab == "titles":
        return titles_spec(book, page)
    cards = book.newest_first()
    pages = max(1, -(-len(cards) // PER_PAGE))
    page = max(0, min(page, pages - 1))
    shown = cards[page * PER_PAGE:(page + 1) * PER_PAGE]
    secret = sum(1 for card in cards if card.get("secret"))
    shiny = sum(1 for card in cards if card.get("shiny") and not card.get("secret"))
    spec = {
        "head": say("collection head", n=len(cards)), "tab": "cards",
        "chips": [{"kind": kind, "text": say(f"count {kind}", n=count)} for kind, count in (("shiny", shiny), ("secret", secret)) if count],
        "other": say("titles tab", n=len(book.titles), of=len(rules.TITLE_IDS)),
        "page": page, "of": pages, "count": len(cards),
        "tiles": [{"card": card_view(card), "name": name_of(card), "number": number_of(card),
                   "mark": say(f"mark {rare_kind(card)}") if rare_kind(card) else "", "rare": rare_kind(card),
                   "title": card.get("title") if card.get("title") in rules.TITLE_IDS else "",
                   "title_name": say(f"title {card['title']}") if card.get("title") in rules.TITLE_IDS else "",
                   "mine": say("you") if is_mine(card, mine) else ""}
                  for card in shown],
        "empty": say("collection empty") if not cards else "",
        "prev": say("page prev"), "next": say("page next"), "back": say("collection back"),
        "plain": [(f"{index + 1}. {name_of(card)}  {number_of(card)}  {rarity_of(card)}".rstrip()
                   + (f"  <- {say('you')}" if is_mine(card, mine) else "")) for index, card in enumerate(shown)],
    }
    if opened is not None and 0 <= opened < len(cards):
        card = cards[opened]
        spec["open"] = dict(card_panel(card, rules.Fighter(card)), over=origin_of(card))
        spec["say"] = spec["open"]["say"]
        if card.get("title") in rules.TITLE_IDS:     # the title its run earned, and why
            title = say(f"title {card['title']}")
            spec["open"]["title"] = {"key": card["title"], "name": title,
                                     "why": say(f"why {card['title']}", **card.get("title_fill", {}))}
    else:
        # an empty book's stage already says how to fill it: the box says what the book is for
        spec["say"] = say("collection kept") if spec["empty"] else say("collection say")
    return spec


def reprint_of(printed, again=False):
    """The button that prints a creature's card again: once each time its screen is shown, then PRINTED, greyed."""
    return {"label": say("printed") if printed else say("reprint card" if again else "print card"),
            "printed": bool(printed), "key": say("key p")}


PRINTER_TROUBLE_FOR = 4      # seconds the screen says the printer did not answer


def on_the_printer(printer, stage, lines):
    """Print, and say so on the screen for as long as the paper takes. A printer that is out of paper, runs out
    part-way, or fails (pulled out, jammed, switched off) does not end the run: the screen says so plainly and the
    game goes on. (The chapter waits for a new roll; a fight cannot hold a visitor at the stand that long.)"""
    out = getattr(printer, "paper_out", lambda: False)      # the printer's own answer; unknown reads as "there is paper"
    if out():
        stage.printing(PRINTER_TROUBLE_FOR, say("printer no paper"))
        return
    try:
        seconds = printer.print_lines(lines)
    except Exception as trouble:                      # whatever the USB stack raises; the stand must not stop
        print(f"printer: {trouble!r}", file=sys.stderr, flush=True)
        stage.printing(PRINTER_TROUBLE_FOR, say("printer trouble"))
        return
    stage.printing(seconds)
    if out():                                         # it ran out part-way: this sheet is short
        stage.printing(PRINTER_TROUBLE_FOR, say("printer ran out"))


def reprint(printer, stage, card):
    """A creature's hatch card printed again, exactly as it came out when it hatched. Only from the collection's
    card view and the goodbye, never in a fight: those are the only screens that ask for it."""
    on_the_printer(printer, stage, card_slip(card, rules.Fighter(card)))


def browse(stage, book, printer=None, mine=None):
    """The collection, from the title: page through it, open a card (and print it again), and back to the title.
    From the goodbye, `mine` is this run's creature: the book opens on its page, its tile marked YOU."""
    page, opened, tab, printed = 0, None, "cards", False
    at = next((i for i, card in enumerate(book.newest_first()) if is_mine(card, mine)), None)
    if at is not None:
        page = at // PER_PAGE
    while True:
        spec = collection_spec(book, page, opened, tab, mine)
        if "open" in spec and printer is not None:
            spec["open"]["reprint"] = reprint_of(printed)
        move = stage.collection(spec)
        if opened is not None:          # from an opened card, PRINT prints it once; anything else goes back to its page
            if move == "print" and printer is not None and "open" in spec:   # pressed again once PRINTED: nothing
                if not printed:
                    reprint(printer, stage, book.newest_first()[opened])
                printed = True
                continue
            opened, printed = None, False
            continue
        if move == "back":
            return
        if move == "tab":
            page, tab = 0, "titles" if tab == "cards" else "cards"
        elif move == "prev":
            page = max(0, page - 1)
        elif move == "next":
            last, per = (len(rules.TITLE_IDS), TITLES_PER_PAGE) if tab == "titles" else (len(book.cards), PER_PAGE)
            page = min(page + 1, max(0, (last - 1) // per))
        elif tab == "titles":
            continue
        elif isinstance(move, int) and 0 <= move < PER_PAGE and page * PER_PAGE + move < len(book.cards):
            opened = page * PER_PAGE + move


def thanks_spec(card, printed=False, reprinted=False):
    # where the paper is, only when there is a printer to go to; without one, a line that is true anyway
    return {"title": say("thanks"), "name": name_of(card), "card": card_view(card), "reprint": reprint_of(reprinted, again=True),
            "printer": say("at the printer" if printed else "no printer"), "line": say("goodbye"), "credits": words.credits(),
            "button": say("play again"), "note": say("back in", n=THANKS_FOR), "seconds": THANKS_FOR,
            "collection": say("collection"), "collection_key": say("key c")}


def _other_language():
    language.choose("en" if language.chosen == "zh" else "zh")


def one_visit(printer, stage, ladder, summon=summoner.summon, rng=random, note=lambda message: None, book=None):
    """One visitor, the whole way round: the title, how to play, a run, goodbye.

    Nobody there for long enough, anywhere after the title, and the visit is
    given up (`Abandoned`) and the next one starts at the title.
    """
    stage = Attended(stage)
    book = book if book is not None else Collection(None)
    while True:
        # While nobody presses start, the title asks again, with other creatures. The collection goes from it and back.
        while True:
            try:
                if stage.title(title_spec(rng), wait=ATTRACT_EVERY) == "collection":
                    browse(stage, book, printer)
                    continue
                break
            except arena_stage.Idle:
                continue
            except Switch:
                _other_language()
        # How to play: NEXT, SKIP the rest, or BACK a page; BACK from the first page is the title again.
        pages, at = howto_specs(ladder), 0
        while 0 <= at < len(pages):
            answer = stage.howto(pages[at])
            if answer == SKIP:
                break
            at = at - 1 if answer == BACK else at + 1
        if at < 0:
            continue
        try:
            card = None
            while True:
                try:
                    card = one_run(printer, stage, ladder, summon=summon, rng=rng, note=note, book=book)
                    break
                except Switch:
                    _other_language()
        except arena_stage.Home:     # BACK beside the word box: nothing hatched yet, so nothing to lose
            continue
        finally:
            running(stage, False)
        break
    # REPRINT CARD beside PLAY AGAIN: a second copy of this run's card, once; then the goodbye goes on as before.
    # COLLECTION: the stand's book, open on this run's creature; the run is over, so its BACK is the title (and
    # nobody there for long enough, the usual idle rule)
    reprinted = False
    while True:
        answer = stage.thanks(thanks_spec(card, printed=getattr(printer, "real", False), reprinted=reprinted), wait=THANKS_FOR)
        if answer == "print":
            if not reprinted:
                reprint(printer, stage, card)
            reprinted = True
            continue
        if answer == "collection":
            browse(stage, book, printer, mine=card)
        return


def running(stage, on):
    """Tell a stage whether a run is under way, if it keeps track (the page asks before leaving one)."""
    tell = getattr(stage, "running", None)
    if tell:
        tell(on)


def get_stage(keys):
    """A browser page if one was asked for, otherwise the terminal.

    The same switch the chapter uses, so a Pi set up for one is set up for
    the other.
    """
    if os.environ.get("POCKETQUEST_SCREEN") == "web":
        import arena_web

        return arena_web.Browser()
    return arena_stage.Terminal(keys)


def _to_the_log(message):
    # Not to the screen: with the terminal stage the screen is this terminal,
    # and "summoner: attempt 1: accepted" is not something a player is told.
    print(message, file=sys.stderr, flush=True)


def play(note=_to_the_log):
    """Run the arena until the program is stopped: one visitor after another."""
    printer, keys = hardware.get_hardware()
    stage = get_stage(keys)
    ladder, book = Ladder(), Collection()
    # The model takes half a minute to load on the Pi. Start that now, while
    # the lobby is waiting for somebody, and keep it loaded between visitors.
    threading.Thread(target=summoner.keep_warm, kwargs={"log": note}, daemon=True).start()
    while True:
        try:
            one_visit(printer, stage, ladder, note=note, book=book)
        except hardware.Restart:
            continue
        except Switch:
            language.choose("en" if language.chosen == "zh" else "zh")
        except (KeyboardInterrupt, EOFError):
            break
    stage.close()


if __name__ == "__main__":
    if "--print-board" in sys.argv[1:]:
        print_board()
    else:
        play()
