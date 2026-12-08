"""How fair the ladder is: every kind of creature up against the station's three, many times over.

    python3 tools/balance.py            # the rules as they are now
    python3 tools/balance.py --before   # without the weather and without THORNS and LEECH
    python3 tools/balance.py --runs 40  # runs for each of the 162 kinds of creature (default 60)

It plays the rules themselves (arena_rules), the way arena.fight does, with no screen and no words, and
counts a run's title the way the game does (count_round, count_win, title_with). Two players:

    careful  guards a strike or a special it can see coming, uses its special when it can, strikes into a
             charge, and otherwise charges; a mirror only against something coming, a heal only when down 4;
             after a win it goes on, unless it is down to half its blood or (one time in seven) feels done
    button   presses any button it may, at random, and always goes on

The rates (first win, champion) are the careful player's with "always go on", so a stop does not hide a
weak creature. The titles come from a room of both: seven careful players to every three button-pressers.
"""

import argparse
import collections
import itertools
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import arena_rules as rules  # noqa: E402


def careful(me, foe, theirs, secret, rng):
    can, special = me.can(), me.card["special"]
    coming = not secret and theirs in ("strike", "special")
    if "special" in can and special == "mirror" and coming:
        return "special"                    # a mirror is for something coming at it
    if coming:
        if theirs == "special" and foe.card["special"] == "pierce" and "strike" in can:
            return "strike"
        return "guard"
    if "special" in can and (special not in ("mirror", "heal") or (special == "heal" and me.max_hp - me.hp >= 4)):
        return "special"
    if not secret and theirs == "charge" and "strike" in can:
        return "strike"
    return "charge"


def button(me, foe, theirs, secret, rng):
    return rng.choice(me.can())


def fight(me, foe, stats, rng, policy):
    """One fight, as arena.fight plays it. True if `me` won."""
    for round_number in range(1, 40):
        theirs = rules.champion_move(foe, me, rng)
        mine = policy(me, foe, theirs, rules.hidden(foe, round_number), rng)
        steps = rules.resolve(me, foe, mine, theirs)
        rules.count_round(stats, me, foe, mine, theirs, steps)
        if round_number >= rules.SUDDEN and me.hp > 0 and foe.hp > 0:
            me.hp -= rules.SQUEEZE
            foe.hp -= rules.SQUEEZE
            stats["sudden"] = True
        if me.hp <= 0 or foe.hp <= 0:
            won = foe.hp <= 0 and me.hp > 0     # both down: the seat holder keeps it
            if won:
                rules.count_win(stats, me, foe, round_number)
            return won
    rules.count_win(stats, me, foe, 40)
    return True


def run(card, rng, policy, before, stop_low):
    """One run up the ladder. Returns (first fight won, seat or None, title)."""
    ladder = rules.default_thrones()
    me, stats = rules.Fighter(card), rules.fresh_stats(card)
    seat, first = None, None
    for k in (2, 1, 0):
        foe = rules.Fighter(ladder[k], k)
        me.ready()
        foe.ready()
        rules.set_weather("clear" if before else rules.pick_weather(rng), me, foe)
        won = fight(me, foe, stats, rng, policy)
        first = won if first is None else first
        if not won:
            seat = None
            break
        seat = k
        if k == 0:
            break
        me.hp = min(me.max_hp, me.hp + rules.REST)
        offered = [r for r in rules.rewards_for(me, rng) if not (before and r[0] in ("thorns", "leech"))]
        if not offered:
            offered = [r for r in rules.REWARDS if r[0] == "sharpen"]
        rng.choice(offered)[2](me)
        if stop_low and (me.hp * 2 <= me.max_hp or rng.random() < 0.15):
            break
    return first, seat, rules.title_of(stats, seat)


def kinds():
    for element, size, temper, special in itertools.product(rules.ELEMENTS, rules.SIZES, rules.TEMPERS, rules.SPECIALS):
        yield {"element": element, "size": size, "temper": temper, "special": special}


def simulate(runs=60, seed=20, before=False):
    """The numbers: first-win and champion rates, champion rate by each part of a card, and the titles' shares."""
    rng = random.Random(seed)
    by = {key: collections.Counter() for key in ("element", "size", "temper", "special")}
    tries = {key: collections.Counter() for key in by}
    firsts = champs = total = 0
    titles = collections.Counter()
    for n, picks in enumerate(kinds()):
        for i in range(runs):
            card = rules.new_card(f"sim{n}-{i}", picks)
            first, seat, _ = run(card, rng, careful, before, stop_low=False)
            total += 1
            firsts += first
            champs += seat == 0
            for key in by:
                tries[key][picks[key]] += 1
                by[key][picks[key]] += seat == 0
            # the room: luck of the word as the game has it, then seven careful players to every three others
            card = dict(card, shiny=rng.random() < 1 / rules.SHINY_ODDS)
            card["secret"] = rng.random() < 0.01
            card["shiny"] = card["shiny"] or card["secret"]
            careful_one = rng.random() < 0.7
            titles[run(card, rng, careful if careful_one else button, before, stop_low=careful_one)[2]] += 1
    room = sum(titles.values())
    return {"runs": total, "first": firsts / total, "champion": champs / total,
            "by": {key: {value: by[key][value] / tries[key][value] for value in tries[key]} for key in by},
            "titles": {key: titles[key] / room for key in rules.TITLE_IDS}}


def main(argv=None):
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("--before", action="store_true", help="no weather, no THORNS or LEECH")
    ask.add_argument("--runs", type=int, default=60)
    ask.add_argument("--seed", type=int, default=20)
    args = ask.parse_args(argv)
    got = simulate(args.runs, args.seed, args.before)
    print(f"{'before' if args.before else 'now'}: {got['runs']} runs, {args.runs} for each of 162 kinds of creature")
    print(f"  first fight won  {got['first']:6.1%}")
    print(f"  champion         {got['champion']:6.1%}")
    for key, rates in got["by"].items():
        print(f"  champion by {key:8}" + "  ".join(f"{value} {rate:.0%}" for value, rate in rates.items()))
    print("  titles (a room of careful and button-pressing players):")
    for key, share in got["titles"].items():
        print(f"    {key:12} {share:6.1%}")
    missing = [key for key, share in got["titles"].items() if not share]
    print("  every title turned up" if not missing else f"  never: {', '.join(missing)}")


if __name__ == "__main__":
    main()
