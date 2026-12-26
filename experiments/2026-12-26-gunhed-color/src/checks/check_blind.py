"""The players that don't look (`boss.blind`)."""

import itertools

import numpy as np

KIND = "reference, planted fault"
WHAT = "the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't"


def answers(seed, n):
    """The right button of every moment of a made-up game, which its picture shows."""
    return np.random.default_rng([7, seed]).integers(4, size=n)


def run(smoke):
    from boss import blind, reading

    rng = np.random.default_rng(0)
    own = {s: 10 * s + rng.choice(5, size=400 + 10 * s, p=(0.5, 0.2, 0.2, 0.1, 0.0)) for s in range(6)}  # the tens say from which game a button is
    every = np.concatenate(list(own.values()))
    got = np.array(list(itertools.islice(blind.player(blind.SHUFFLED, own, 3), 60_000)))
    for a in range(60):
        assert abs((got == a).mean() - (every == a).mean()) < 0.01, a
    got = list(itertools.islice(blind.player(blind.DISPLACED, own, 3), 20_000))
    assert {x // 10 for x in got} == {0, 1, 2, 4, 5}, "its own game, or not all the others"
    turns = [0, *(np.flatnonzero(np.diff(np.array(got) // 10)) + 1).tolist()]
    text = {s: ",%s," % ",".join(map(str, x)) for s, x in own.items()}
    pieces = [got[a:b] for a, b in zip(turns, turns[1:]) if b - a <= len(own[got[a] // 10])]
    assert len(pieces) > 20 and sum(",%s," % ",".join(map(str, x)) in text[x[0] // 10] for x in pieces) >= 0.6 * len(pieces), "not stretches of other games"  # the same game twice in a row looks like one stretch
    assert len({len(own[x[0] // 10]) - len(x) for x in pieces}) > 10, "they don't begin at a random moment"
    assert got[:50] != list(itertools.islice(blind.player(blind.DISPLACED, own, 4), 50)), "two games are given the same buttons"
    try:
        next(blind.player(blind.DISPLACED, {3: own[3]}, 3))
    except ValueError:
        pass
    else:
        raise AssertionError("a game was given its own buttons")

    # New ground: 20 frames for every right button, until 25 wrong ones.
    def far(seed, buttons):
        wrong = right = 0
        for want, a in zip(answers(seed, 4000), buttons):
            right, wrong = right + (a == want), wrong + (a != want)
            if wrong == 25:
                break
        return 20 * right, right + wrong

    n, found = 20 if smoke else 100, {}
    for name, sees in (("looks", 0.9), ("habit", 0.0)):
        # What it presses: the right button, or else its habit, mostly button 1.
        press = {s: np.where(np.random.default_rng([1, s]).random(4000) < sees, answers(s, 4000), np.random.default_rng([2, s]).choice(4, size=4000, p=(0.1, 0.7, 0.1, 0.1))) for s in range(n)}
        real = [far(s, press[s]) for s in range(n)]
        own = {s: press[s][: k] for s, (_, k) in enumerate(real)}
        x = {"games": n, "distance": np.mean([d for d, _ in real]), "past_mini": 0}
        others = [{"distance": np.mean([far(s, blind.player(how, own, s))[0] for s in range(n)])} for how in (blind.SHUFFLED, blind.DISPLACED)]
        found[name] = (reading.marks(x, others, 4)["sees"], round(x["distance"]), [round(o["distance"]) for o in others])
    assert found["looks"][0] and not found["habit"][0], found
    return "new ground with and without looking: %s and %s for the one that looks, %s and %s for the one that doesn't" % (*found["looks"][1:], *found["habit"][1:])
