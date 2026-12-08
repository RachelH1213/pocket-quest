"""The arena's rules, and nothing else.

A player types a word, the word becomes a creature, and the creature climbs a
ladder of three champions. This file is the part of that a model is never
allowed near: how much blood a creature has, what a move does, who is still
standing. It prints nothing, draws nothing and speaks no language -- every
name in here is an identifier, and `arena_words.py` is what turns one into a
word a player reads.

The numbers were not guessed. They were played in a browser prototype and then
run through a simulation of several thousand ladders per setting, looking for
two things: a fight that lasts about six rounds, and a ladder that somebody
who reads the champion's next move wins about two times in three while
somebody pressing at random almost never does.
"""

import hashlib
import random

ELEMENTS = ("fire", "water", "grass")
BEATS = {"fire": "grass", "grass": "water", "water": "fire"}
SIZES = ("small", "medium", "large")
TEMPERS = ("hot", "steady", "sly")
SPECIALS = ("burst", "drain", "pierce", "venom", "heal", "mirror")
ACTS = ("charge", "guard", "strike", "special")

# What a creature is drawn from. `creature.py` knows how to draw each of
# these and a test holds the two lists together.
BODIES = ("round", "tall", "wide", "blob", "spiky", "ghost")
EYES = ("dots", "big", "one", "three", "sleepy", "angry")
TOPS = ("none", "horns", "ears", "antennae", "tuft")  # a crown is earned
LIMBS = ("feet", "wings", "arms", "tentacles", "fins")
COATS = ("plain", "spots", "stripes", "scales", "belly")
EXTRAS = ("none", "glasses", "whiskers", "bowtie")
LOOK = {
    "body": BODIES, "eyes": EYES, "top": TOPS,
    "limbs": LIMBS, "coat": COATS, "extra": EXTRAS,
}
# Every choice a card is made of, and the closed list each one comes from.
# This is the whole of what a model may decide.
CHOICES = dict(
    {"element": ELEMENTS, "size": SIZES, "temper": TEMPERS, "special": SPECIALS},
    **LOOK,
)

#                 blood, strike, qi at the start of a fight
SIZE_STATS = {"small": (8, 5, 2), "medium": (10, 5, 1), "large": (12, 4, 1)}
MAX_QI = 3
EDGE = 2          # extra damage when your element beats theirs
HURTS = {"burst": 8, "drain": 4, "pierce": 5}
HEAL = 6
VENOM = 2         # a round, for the rest of the fight
RECOIL = 1        # what a steady creature gives back when it blocks
SUDDEN = 7        # from this round on the ring shrinks
SQUEEZE = 2       # and takes this much from both, every round
SEAT_HP = (5, 3, 1)   # what sitting on the first, second, third seat is worth
REST = 4          # blood back after a win
# The field's weather, new for every fight: one element's strikes land a little harder under it.
WEATHERS = ("clear", "sunny", "rainy", "windy")
WEATHER_ODDS = (40, 20, 20, 20)
WEATHER_FAVOURS = {"sunny": "fire", "rainy": "water", "windy": "grass"}
BOOST = 1         # what the weather adds to a strike of the element it favours
SHINY_HP = 2
SHINY_ODDS = 8    # about one word in this many


def _number(text):
    """A whole number that depends on nothing but the text."""
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


# The program's own guess at what a word is like, for when no model answers.
# It is a short table on purpose: this is the fallback, and what it cannot
# recognise it settles by the word's own digits rather than by pretending.
HINT_CHARS = {
    "fire": "火炎烧烤辣热阳日灯电雷爆炸烟岩熔龙红怒暖焰炉煮炒烫光夏椒锅",
    "water": "水雨海河湖冰雪雾云泪汗奶酒汤洗浪潮鱼虾蟹鲸船蓝冷冬泳湿露泉溪风饮",
    "grass": "草树木花叶林森果菜瓜豆米麦茶竹藤苗芽根春绿菇蘑仙掌田园桃莓",
}
HINT_WORDS = {
    "fire": ("fire", "sun", "hot", "lava", "volcano", "spic", "flame", "burn",
             "pepper", "chili", "dragon", "lamp", "toast", "coffee"),
    "water": ("water", "rain", "sea", "ocean", "ice", "snow", "typhoon", "fish",
              "milk", "wave", "river", "soup", "whale", "tea", "cloud", "tear"),
    "grass": ("grass", "tree", "leaf", "flower", "cactus", "plant", "matcha",
              "bagel", "wood", "forest", "melon", "bean", "moss", "salad"),
}


def guess_element(word):
    """Which element the word resembles, or None when the table has no idea."""
    low, best, top = word.lower(), None, 0
    for element in ELEMENTS:
        score = sum(ch in HINT_CHARS[element] for ch in word)
        score += 2 * sum(hint in low for hint in HINT_WORDS[element])
        if score > top:
            best, top = element, score
    return best


# The words the game itself suggests ("type a word that feels like Grass: cactus, melon, bamboo") are held to the
# element it promised, whatever the model reads into them: a player who takes the hint gets the advantage. Every
# example in arena_words is here, in both languages (a test walks them).
PINNED = {
    "fire": ("hotpot", "sun", "chili", "火锅", "太阳", "辣椒"),
    "water": ("typhoon", "ice", "whale", "台风", "冰块", "鲸鱼"),
    "grass": ("cactus", "melon", "bamboo", "仙人掌", "西瓜", "竹子"),
}
PINNED_WORD = {word: element for element, words in PINNED.items() for word in words}


# Words that are not hatched: see `blocked`.
BLOCKED = (
    "*fuck", "nigger", "*nigga", "*faggot", "*motherfucker", "*cocksucker",
    "fuk", "fck", "fucker", "shit", "shite", "shithead", "bullshit", "dipshit", "bitch", "bitchy",
    "cunt", "dick", "dickhead", "cock", "pussy", "ass", "arse", "asshole", "arsehole", "asshat",
    "dumbass", "jackass", "bastard", "whore", "slut", "twat", "wanker", "prick", "bollocks", "dildo",
    "porn", "porno", "rape", "rapist", "retard", "retarded", "fag", "fags", "dyke", "tranny",
    "chink", "gook", "spic", "kike", "coon", "wetback", "paki", "nazi", "hitler", "kys",
    "*傻逼", "*傻屄", "*煞笔", "*操你", "*肏", "*屄", "*草泥马", "*鸡巴", "*他妈的", "*婊子", "*支那", "*黑鬼",
    "傻b", "sb", "沙比", "妈的", "你妈", "尼玛", "操", "草你", "艹", "日你", "屌", "逼", "去死", "贱人",
    "贱货", "狗日的", "王八蛋", "混蛋", "滚蛋", "弱智", "智障", "脑残", "废物", "人渣", "鸡奸",
    "傻B", "傻逼們", "幹你娘", "*干你娘", "*操你媽", "*他媽的", "媽的",
)
_LEET = str.maketrans("0134578@$!|", "oieastbasii")


def blocked(word):
    """Whether a word is too rude to hatch, after `arena.tidy` has had it.

    Each entry in BLOCKED is matched against the whole word and against each
    of its words, case folded, with look-alike digits read as letters and a
    plural s or es let off; an entry with a star in front is the worst kind
    and is matched inside a longer word too, so it is kept to long ones that
    no ordinary word contains. A blocked word is refused before anything else
    sees it: the model, the ladder, the log and the paper.
    """
    import re
    import unicodedata
    text = unicodedata.normalize("NFKC", word or "").casefold().translate(_LEET)
    tokens = [t for t in re.split(r"[^\w]+|_", text) if t]
    whole = "".join(tokens)
    candidates = set(tokens) | {whole}
    candidates |= {t[:-2] for t in candidates if t.endswith("es")} | {t[:-1] for t in candidates if t.endswith("s")}
    for entry in BLOCKED:
        entry = entry.casefold()
        if entry.startswith("*"):
            if entry[1:] in whole:
                return True
        elif entry in candidates:
            return True
    return False


def counter_of(element):
    """The element that beats this one."""
    return next(e for e in ELEMENTS if BEATS[e] == element)


def picks_for(word):
    """A full set of choices for a word, with no model involved.

    The same word always gives the same creature. This is what the game runs
    on when the model is switched off, unreachable, or has had its reply
    thrown away, and it is why the game is playable before any AI exists.
    """
    picks = {
        name: options[_number(f"{name}:{word}") % len(options)]
        for name, options in CHOICES.items()
    }
    picks["element"] = guess_element(word) or picks["element"]
    return picks


# Words that always hatch shiny, in either language. Add or take away freely.
SECRET_WORDS = (
    "wordlings", "rachel", "parsons", "raspberry pi", "showcase",
    "词兽", "黄新钥", "帕森斯", "树莓派", "展览",
)


def is_secret(word):
    """A secret word, however it was spaced or capitalised: "Raspberry Pi", "raspberrypi"."""
    plain = "".join((word or "").casefold().split())
    return any(plain == "".join(secret.casefold().split()) for secret in SECRET_WORDS)


def is_shiny(word):
    return is_secret(word) or _number("shiny:" + word) % SHINY_ODDS == 0


def new_card(word, picks=None, line="", by="program", station=False):
    """A creature, as the plain record that is saved, sent and printed.

    `picks` is one value for every key of CHOICES; anything missing is filled
    in from the word. `by` says who chose them, and is printed on the card.
    A station's own creature is never shiny: that is the players' luck.
    """
    chosen = picks_for(word)
    chosen.update(picks or {})
    chosen["element"] = PINNED_WORD.get(word.strip().lower(), chosen["element"])
    for name, options in CHOICES.items():
        if chosen[name] not in options:
            raise ValueError(f"{name} cannot be {chosen[name]!r}")
    return {
        "word": word,
        "name": word,
        "element": chosen["element"],
        "size": chosen["size"],
        "temper": chosen["temper"],
        "special": chosen["special"],
        "look": {name: chosen[name] for name in LOOK},
        "line": line,
        "by": by,
        "shiny": (not station) and is_shiny(word),
        "secret": (not station) and is_secret(word),
        "station": station,
        "crowned": False,   # has stood on the first seat
        "defended": 0,      # challengers turned away while on a seat
    }


class Fighter:
    """A card in one run: its blood, its qi, and what it has won so far.

    Rewards live here and not on the card. A creature that takes a seat keeps
    its word, its looks and its temper, and leaves its winnings behind, so
    the next challenger meets the creature and not somebody's lucky streak.
    """

    def __init__(self, card, seat=None):
        blood, strike, qi = SIZE_STATS[card["size"]]
        self.card = card
        self.seat_hp = 0 if seat is None else SEAT_HP[seat]
        self.max_hp = blood + (SHINY_HP if card["shiny"] else 0) + self.seat_hp
        self.hp = self.max_hp
        self.atk = strike + (1 if card["temper"] == "hot" else 0)
        self.base_qi = qi
        self.bonus_qi = 0
        self.qi = qi
        self.poisoned = False
        self.boost = 0      # what this fight's weather adds to its strikes
        self.thorns = 0     # a reward: what a strike it blocks costs the striker
        self.leech = 0      # a reward: the blood each strike it lands brings back

    @property
    def open_qi(self):
        return min(MAX_QI, self.base_qi + self.bonus_qi)

    def ready(self):
        """The start of a fight: qi back to its opening, any poison gone."""
        self.qi = self.open_qi
        self.poisoned = False

    def can(self):
        acts = ["charge", "guard"]
        if self.qi >= 1:
            acts.append("strike")
        if self.qi >= MAX_QI:
            acts.append("special")
        return acts


def pick_weather(rng=random):
    """The weather for one fight: clear most often, each of the others a fifth of the time."""
    roll = rng.random() * sum(WEATHER_ODDS)
    for weather, odds in zip(WEATHERS, WEATHER_ODDS):
        roll -= odds
        if roll < 0:
            return weather
    return WEATHERS[0]


def set_weather(weather, *fighters):
    """Each fighter's strikes under this weather: +1 for the element it favours."""
    for fighter in fighters:
        fighter.boost = BOOST if WEATHER_FAVOURS.get(weather) == fighter.card["element"] else 0


def hit(a, b):
    """What a plain strike from `a` takes off `b`: its strike, the element's edge, the weather's boost."""
    return a.atk + edge(a, b) + a.boost


def edge(a, b):
    """The extra damage `a` does to `b` for having the element that beats it."""
    return EDGE if BEATS[a.card["element"]] == b.card["element"] else 0


def _speed(fighter, act):
    special = fighter.card["special"]
    if act == "guard" or (act == "special" and special == "mirror"):
        return 0
    if act == "charge":
        return 1
    if act == "special":
        return 2 if special == "heal" else 3
    return 4


def resolve(a, b, act_a, act_b):
    """One round. Both moves were chosen before either was seen.

    The round is settled in a fixed order -- guards and mirrors, charging,
    healing, the specials that hurt, plain strikes, then poison -- and blood
    changes one step at a time in that order. What comes back is the list of
    those steps. Anything showing the round plays them in the order given, so
    a blood bar on a screen is right at every moment and not only at the end.
    Nobody falls until the whole round is counted.

    This order is a rule and not a convenience. An earlier version added up
    all the healing and all the damage and applied them at the end, and a
    creature that drained while being struck showed nine on the screen and
    then five.
    """
    steps = []

    def hurt(fighter, amount):
        fighter.hp -= amount

    def mend(fighter, amount):
        got = max(0, min(amount, fighter.max_hp - fighter.hp))
        fighter.hp += got
        return got

    def move(me, foe, mine, theirs):
        special, extra = me.card["special"], edge(me, foe)
        if mine == "charge":
            me.qi = min(MAX_QI, me.qi + 1)
            steps.append({"kind": "charge", "who": me, "foe": foe})
        elif mine == "guard":
            steps.append({"kind": "guard", "who": me, "foe": foe})
        elif mine == "strike":
            damage = me.atk + extra + me.boost
            if theirs == "guard":
                if me.card["temper"] != "sly":
                    me.qi -= 1
                back = (RECOIL if foe.card["temper"] == "steady" else 0) + foe.thorns
                gain = 1 if foe.qi < MAX_QI else 0
                foe.qi += gain          # blocking a strike is worth a qi
                hurt(me, back)
                steps.append({"kind": "strike", "who": me, "foe": foe, "blocked": True,
                              "back": back, "gain": gain})
            elif theirs == "special" and foe.card["special"] == "mirror":
                me.qi -= 1
                hurt(me, damage)
                steps.append({"kind": "strike", "who": me, "foe": foe, "reflected": True,
                              "dmg": damage})
            else:
                me.qi -= 1
                hurt(foe, damage)
                steps.append({"kind": "strike", "who": me, "foe": foe, "dmg": damage,
                              "edge": extra, "boost": me.boost, "heal": mend(me, me.leech)})
        elif mine == "special":
            me.qi = 0
            mirrored = theirs == "special" and foe.card["special"] == "mirror"
            step = {"kind": "special", "who": me, "foe": foe, "special": special}
            if special == "heal":
                step["heal"] = mend(me, HEAL)
            elif special == "mirror":
                step["wasted"] = not (
                    theirs == "strike"
                    or (theirs == "special"
                        and foe.card["special"] in ("burst", "drain", "pierce", "venom"))
                )
            elif special == "venom":
                victim = me if mirrored else foe
                victim.poisoned = True
                step.update(poison=victim, mirrored=mirrored)
            else:
                damage = HURTS[special] + extra
                guarded = theirs == "guard"
                if guarded and special != "pierce":
                    damage //= 2
                hurt(me if mirrored else foe, damage)
                got = mend(me, damage) if special == "drain" and not mirrored else 0
                step.update(dmg=damage, mirrored=mirrored, guarded=guarded,
                            heal=got, edge=extra)
            steps.append(step)

    turns = sorted(
        [(a, b, act_a, act_b), (b, a, act_b, act_a)],
        key=lambda turn: _speed(turn[0], turn[2]),
    )
    for turn in turns:
        move(*turn)
    for fighter, other in ((a, b), (b, a)):
        if fighter.poisoned:
            hurt(fighter, VENOM)
            steps.append({"kind": "poison", "who": fighter, "foe": other, "dmg": VENOM})
    # Qi does not change one step at a time the way blood does: a move spends
    # or earns it once. Each step carries what both have when the round is
    # over, which is what a display should settle on as the step plays.
    for step in steps:
        step["who_qi"], step["foe_qi"] = step["who"].qi, step["foe"].qi
    return steps


def champion_move(me, foe, rng=random):
    """What a champion does next: its temper, both qi counts, and some chance.

    This is not a model and is not meant to be. A champion that thought for
    eight seconds a round would cost two minutes a ladder, and a small model
    choosing moves is hard to tell from chance. What a model does decide is
    the temper, once, when the creature is made -- so a word somebody typed
    this afternoon fights tonight's challenger the way the model read it.
    """
    temper, foe_can_hit, weights = me.card["temper"], foe.qi >= 1, {}
    if me.qi >= MAX_QI:
        special, want = me.card["special"], 6.0
        if special == "heal" and me.hp > me.max_hp - 4:
            want = 0 if me.hp >= me.max_hp else 0.5     # never at full: it would read as a mistake
        if special == "mirror" and not foe_can_hit:
            want = 0
        if special == "venom" and foe.poisoned:
            want = 0
        weights["special"] = want
    if me.qi >= 1:
        weights["strike"] = {"hot": 5, "steady": 2, "sly": 3}[temper]
        if foe.hp <= hit(me, foe):
            weights["strike"] += 3
    if me.qi < MAX_QI:
        weights["charge"] = {"hot": 2, "steady": 2, "sly": 3}[temper] + (
            0 if foe_can_hit else 4
        )
    if foe_can_hit:
        weights["guard"] = {"hot": 1.5, "steady": 4, "sly": 2.5}[temper] + (
            2 if foe.qi >= MAX_QI else 0
        )
    acts = [act for act in ACTS if weights.get(act, 0) > 0]
    if not acts:
        return "charge"
    roll = rng.random() * sum(weights[act] for act in acts)
    for act in acts:
        roll -= weights[act]
        if roll <= 0:
            return act
    return acts[-1]


def hidden(foe, round_number):
    """A sly champion shows its move on odd rounds only."""
    return foe.card["temper"] == "sly" and round_number % 2 == 0


# What a win can be spent on. Each is (id, may it be offered, what it does).
REWARDS = (
    ("mend", lambda f: f.max_hp - f.hp >= 3,
     lambda f: setattr(f, "hp", min(f.max_hp, f.hp + 5))),
    ("sharpen", lambda f: True,
     lambda f: setattr(f, "atk", f.atk + 1)),
    ("toughen", lambda f: True,
     lambda f: (setattr(f, "max_hp", f.max_hp + 3), setattr(f, "hp", f.hp + 3))),
    ("thorns", lambda f: f.thorns == 0,
     lambda f: setattr(f, "thorns", f.thorns + 1)),
    ("leech", lambda f: f.leech == 0,
     lambda f: setattr(f, "leech", f.leech + 1)),
    ("focus", lambda f: f.open_qi < MAX_QI,
     lambda f: setattr(f, "bonus_qi", f.bonus_qi + 1)),
)


def rewards_for(fighter, rng=random):
    """Two rewards to choose between, never one that would do nothing."""
    offered = [reward for reward in REWARDS if reward[1](fighter)]
    rng.shuffle(offered)
    return offered[:2]


def fresh_stats(card=None):
    """What a run counts as it goes, for the title at its end."""
    return {"wins": 0, "blocks": 0, "hits_taken": 0, "specials": 0, "guards": 0, "rounds": 0,
            "charges": 0, "strikes": 0, "poisons": 0, "sudden": False,
            "low": None,        # the least blood a won fight ended with
            "quick": None,      # the fewest rounds a won fight took
            "underdog": 0,      # fights won against an element that beats yours
            "shiny": bool(card and card.get("shiny")), "secret": bool(card and card.get("secret"))}


def count_round(stats, me, foe, mine, theirs, steps):
    """One round into the run's counts. The page and a simulation count the same way."""
    big = next((step for step in steps if step["who"] is foe and step["kind"] == "special"), None)
    if theirs == "strike" and mine == "guard":
        stats["blocks"] += 1
    elif theirs == "strike":
        stats["hits_taken"] += not (mine == "special" and me.card["special"] == "mirror")
    elif big and not big.get("mirrored") and (big.get("poison") is me or big.get("dmg")):
        stats["hits_taken"] += 1
    stats["guards"] += mine == "guard"
    stats["specials"] += mine == "special"
    stats["charges"] += mine == "charge"
    stats["strikes"] += mine == "strike"
    stats["rounds"] += 1
    stats["poisons"] += any(step["kind"] == "special" and step["who"] is me and step.get("poison") is foe
                            for step in steps)


def count_win(stats, me, foe, rounds):
    """A fight won: how close, how quick, and whether the elements were against it."""
    stats["wins"] += 1
    stats["low"] = me.hp if stats["low"] is None else min(stats["low"], me.hp)
    stats["quick"] = rounds if stats["quick"] is None else min(stats["quick"], rounds)
    stats["underdog"] += bool(edge(foe, me))


# Every title a run can earn, the first that fits in this order, and the numbers its line is made from.
# The order is the point: a rare thing done is named before a common one.
TITLES = (
    ("champion", lambda s, seat: seat == 0, lambda s: {"n": s["wins"]}),
    ("untouched", lambda s, seat: s["wins"] >= 1 and s["hits_taken"] == 0, lambda s: {"n": s["wins"]}),
    ("comeback", lambda s, seat: s["low"] is not None and s["low"] <= 2, lambda s: {"n": s["low"]}),
    ("lightning", lambda s, seat: s["quick"] is not None and s["quick"] <= 3, lambda s: {"n": s["quick"]}),
    ("underdog", lambda s, seat: s["underdog"] >= 1, lambda s: {"n": s["underdog"]}),
    ("poisoner", lambda s, seat: s["poisons"] >= 1, lambda s: {"n": s["poisons"]}),
    ("wall", lambda s, seat: s["blocks"] >= 4, lambda s: {"n": s["blocks"]}),
    ("showoff", lambda s, seat: s["specials"] >= 3, lambda s: {"n": s["specials"]}),
    ("reckless", lambda s, seat: s["guards"] == 0 and s["rounds"] >= 3 and s["strikes"] + s["specials"] >= 2,
     lambda s: {"n": s["rounds"]}),
    ("hoarder", lambda s, seat: s["charges"] >= 6, lambda s: {"n": s["charges"]}),
    ("marathon", lambda s, seat: s["sudden"], lambda s: {"n": s["rounds"]}),
    ("lucky", lambda s, seat: s["shiny"] and not s["secret"], lambda s: {}),
    ("codebreaker", lambda s, seat: s["secret"], lambda s: {}),
    ("pacifist", lambda s, seat: seat is None and s["strikes"] == 0 and s["specials"] == 0, lambda s: {"n": s["rounds"]}),
    # Quitting while ahead is what stopping is; a player who went on and lost went for it.
    ("enough", lambda s, seat: seat is not None, lambda s: {"n": s["wins"]}),
    ("went for it", lambda s, seat: s["wins"] >= 1, lambda s: {"n": s["wins"]}),
    ("one round", lambda s, seat: True, lambda s: {}),
)
TITLE_IDS = tuple(key for key, _, _ in TITLES)


def title_with(stats, seat):
    """The title a run earned and the numbers that say why."""
    counts = dict(fresh_stats(), **stats)
    for key, fits, fill in TITLES:
        if fits(counts, seat):
            return key, fill(counts)


def title_of(stats, seat):
    """What kind of run that was, from what the player actually did."""
    return title_with(stats, seat)[0]


# The station's three were once called these; a ladder saved then still loads,
# each renamed to the one that now holds its seat.
RENAMED = {"last train": "blaze", "night guard": "old shell", "training dummy": "clover"}


def default_thrones():
    """The three creatures the station keeps until somebody takes a seat: a
    fire dragon, a water turtle and a grass bunny, each a word that draws as
    exactly that creature, never a mix of parts."""
    def station(word, **picks):
        return new_card(word, picks, station=True, by="station")

    return [
        station("blaze", element="fire", size="large", temper="hot",
                special="burst", body="wide", eyes="angry", top="horns",
                limbs="feet", coat="stripes", extra="none"),
        station("old shell", element="water", size="medium", temper="sly",
                special="pierce", body="tall", eyes="sleepy", top="antennae",
                limbs="arms", coat="belly", extra="none"),
        station("clover", element="grass", size="small", temper="steady",
                special="heal", body="round", eyes="dots", top="tuft",
                limbs="feet", coat="plain", extra="none"),
    ]
