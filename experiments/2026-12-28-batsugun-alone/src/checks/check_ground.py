"""The reward's rule for a game that sets a ship back (`boss.ground`): the steps of training against the whole game, and made-up lost ships worked out by hand."""

import numpy as np

KIND = "reference, hand-worked, planted fault"
WHAT = "whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed"


PLACE_AGAIN = "in place"
"""A try that begins where the last one ended, as after a lost ship that comes back in place."""


def one_game(e, choose, seed, most):
    """One game, ``choose()`` giving a button for every 4 frames; ``e`` keeps it."""
    from boss import settings

    e.reset(seed=seed)
    over = False
    while len(e.rows) <= most and not over:
        a = int(choose())
        for _ in range(settings.UNIT // (e.held * settings.PIECE)):
            if not over:
                _, _, terminated, truncated, _ = e.step(a)
                over = terminated or truncated


def tries(about, table, scored):
    """[(what a stop paid over all its tries, the scoring steps of its best try)] of a game, worked out from the rows alone: a stop is a place where the stage stands, a try ends when the ship is set back.
    ``scored``: the scoring steps paid. Only fights: elsewhere the rule about a stop's first and last frames would have to be written a second time."""
    from scoring import game

    rose, fight = np.concatenate([[False], np.diff(table["score"]) > 0]), (table["boss"] > 0) & (table["playing"] > 0)
    place, out, begun, was = table[game.PLACE], {}, 0, False
    for t in range(1, len(table)):
        if fight[t]:
            at = out.setdefault(int(place[t]), {"paid": 0, "tries": {}})
            begun += not was
            at["paid"] += int(scored[t - 1])
            at["tries"][begun] = at["tries"].get(begun, 0) + int(rose[t])
        was = bool(fight[t])
    return [(x["paid"], max(x["tries"].values())) for x in out.values()]


def nothing_twice(about, rows, took, counts):
    """{"steps", "covered": steps on covered ground, "paid_there": those of them that paid, "different": steps paid otherwise than `ground.paid` says of the whole game, "stops", "over": stops that paid
    more than their best try scored, or than a stop's limit, "most": the most one paid}."""
    from boss import ground
    from hold import reward
    from scoring import game, steps

    table = steps.Table(about.columns, rows, took, [0] * len(rows), rows[0])
    new, scored, _ = ground.paid(table, about.fps)
    mine, again = (np.array([c[k] for c in counts]) for k in ("scroll", "scored-steps"))
    seen = np.where(table["playing"] > 0, table[game.PLACE], 0)
    covered = (table["playing"][1:] > 0) & (table[game.PLACE][1:] < np.maximum.accumulate(seen)[:-1])  # written out here, not taken from the rule's own code
    stops = tries(about, table, again)
    return {
        "steps": len(counts), "covered": int(covered.sum()), "paid_there": int((covered & ((mine > 0) | (again > 0))).sum()), "different": int(((mine != new) | (again != scored)).sum()), "stops": len(stops),
        "over": sum(p > min(best, reward.SCORED_MOST) for p, best in stops), "most": max([p for p, _ in stops], default=0),
    }


def added(xs):
    return {k: (max if k == "most" else sum)(x[k] for x in xs) for k in xs[0]}


def pays(script):
    """(the rows, {count: [per step]}) of a game of several ships: [[(for how many units, the pixels the stage moves in each, whether it scores, whether the fight is on)]], each ship from place 0 on."""
    from boss import pay, reward
    from scoring import game as G

    about, lives, score, place, rows = G.TOY_BACK, 3, 0, 0, []
    for parts in script:
        if parts[0] == PLACE_AGAIN:
            parts = parts[1:]
        else:
            place = 0
        for n, moves, scores, boss in parts:
            for _ in range(n):
                place, score = place + moves, score + 100 * scores
                now = {"lives": lives, "playing": 1, "state": 17, "place": 1_000_000 + place, "score": score, "boss": boss}
                rows.append([now.get(k, 0) for k in about.columns])
        lives -= 1
    c = reward.Counter(about, pay.BEFORE)
    c.begin(rows[0], 0)
    counts = [c.step(r, 0, 4) for r in rows[1:]]
    return rows, {k: [x[k] for x in counts] for k in counts[0]}


def made_up():
    from scoring import game as G

    way, back = (31, 4, 0, 0), (11, 4, 0, 0)  # the first row is the start: 30 steps of new ground, and 10
    fight = lambda n: (n, 0, 1, 1)  # noqa: E731
    cases = {  # {name: (the tries, frames of new ground, scoring steps paid)}
        "lost on the way": ([[back], [back], [way]], 30 * 4, 0),
        "lost half-way in the mini-boss": ([[way, fight(20)], [way, fight(12)], [way, fight(35)]], 30 * 4, 35),
        "at its end, the same try again": ([[way, fight(46)], [way, fight(46)]], 30 * 4, 46),
        "after it": ([[way, fight(40), (5, 4, 0, 0)], [way, fight(40), (9, 4, 0, 0)]], 39 * 4, 40),
        "a long fight": ([[way, fight(130)], [way, fight(150)]], 30 * 4, 100),
        "in place": ([[way, fight(20)], [PLACE_AGAIN, fight(15)]], 30 * 4, 35),
    }
    for name, (script, ground, scored) in cases.items():
        rows, got = pays(script)
        assert (sum(got["scroll"]), sum(got["scored-steps"])) == (ground, scored), (name, sum(got["scroll"]), sum(got["scored-steps"]))
        twice = nothing_twice(G.TOY_BACK, rows, [0] + [4] * (len(rows) - 1), [dict(zip(got, x)) for x in zip(*got.values())])
        assert not twice["different"] and not twice["paid_there"] and not twice["over"], (name, twice)
    return len(cases)


def games(arm, seeds, planted=False):
    from boss import env, ground, look, settings

    spec, out = env.Spec.of("toy-back", settings.TOY_PROTOCOL), []
    e, was, step = look.kept(spec, arm), ground.Ground.look, None

    def told(action):
        """What a step says of the ground it ends on, which the critic's error is logged by."""
        out = step(action)
        far = [r[at] if r[on] else 0 for r in e.rows]
        assert planted or out[4]["covered"] == int(bool(e.rows[-1][on]) and far[-1] < max(far)), (e.rows[-1], out[4]["covered"])
        return out

    at, on = spec.about.columns.index("place"), spec.about.columns.index("playing")
    step, e.step = e.step, told
    if planted:  # as if the furthest point were forgotten with every lost ship
        def look_again(self, row, moving):
            self.best = min(self.best, row["place"]) if row["playing"] else self.best
            return was(self, row, moving)

        ground.Ground.look = look_again
    try:
        for seed in seeds:
            rng = np.random.default_rng(seed)
            one_game(e, lambda rng=rng: rng.integers(8) | (rng.random() < 0.7), seed, 2000)
            out.append(nothing_twice(spec.about, e.rows, e.took, e.counts))
    finally:
        ground.Ground.look = was
        e.close()
    return added(out)


def run(smoke):
    n = made_up()
    found = [games(arm, range(6 if smoke else 20)) for arm in ("four", "two")]
    for x in found:
        assert not x["paid_there"] and not x["different"] and not x["over"] and x["covered"] > 100 and x["stops"] >= 3, x
    planted = games("four", range(3), planted=True)
    assert planted["paid_there"] and planted["different"], planted
    return "%d made-up cases, %d steps of whole games, %d of them on covered ground, %d stops" % (n, *(sum(x[k] for x in found) for k in ("steps", "covered", "stops")))
