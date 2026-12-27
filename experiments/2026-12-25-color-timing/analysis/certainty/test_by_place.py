"""Made-up answers of a network, with the entropies worked out by hand."""

import math
import types

import by_place as B
import numpy as np

SHOT, BOMB, MOVE = np.array([0, 1, 0, 1, 0, 1], bool), np.array([0, 0, 0, 0, 1, 1], bool), np.array([0, 0, 1, 1, 0, 0])


def check(name, got, want):
    if not np.allclose(got, want, atol=1e-6):
        raise SystemExit("%s: %s, not %s" % (name, got, want))
    print("ok", name)


def of(*p):
    with np.errstate(divide="ignore"):
        return B.entropies(np.log(np.array([p])), SHOT, BOMB, MOVE)[0]


two = math.log(2)
check("all four alike, no bomb", of(0.25, 0.25, 0.25, 0.25, 0, 0), (2 * two, two, two, 0))
check("one action", of(0, 1, 0, 0, 0, 0), (0, 0, 0, 0))
check("only the move is open", of(0, 0.5, 0, 0.5, 0, 0), (two, two, 0, 0))
check("whether it bombs doesn't count", of(0.5, 0, 0, 0, 0.5, 0), (0, 0, 0, 0.5))
check("each side by its weight", of(0.125, 0.125, 0.125, 0.125, 0.25, 0.25), (0.5 * 2 * two + 0.5 * two, 0.5 * two, two, 0.5))
check("returns", B.returns([1, 0, 4], 0.5), (2, 2, 4))


def played(stages, boss, sure, lost=()):
    """Two rows a decision; sure: by decision, whether it knows its action."""
    n = 2 * len(stages)
    g = types.SimpleNamespace(n=n, stage=np.repeat(stages, 2), boss=np.repeat(boss, 2), steer=np.ones(n, bool), moves=np.full(n, 75), lost=list(lost))
    p = np.array([(1, 0, 0, 0, 0, 0) if s else (0.25, 0.25, 0.25, 0.25, 0, 0) for s in sure], float)
    with np.errstate(divide="ignore"):
        z = {"row": np.arange(0, n, 2), "logp": np.log(p), "actions": np.arange(6), "value": np.ones(len(stages)), "reward": np.zeros(len(stages))}
    return B.one(g, z, 0.99, (SHOT, BOMB, MOVE))


a = played([0, 0, 0, 1, 1], [0, 0, 1, 0, 0], [0, 0, 0, 1, 1], lost=[8, 9])
check("part", a[0], (0, 0, 1, 2, 2))
check("place, anew in a new stage", a[1], (0, 1, 2, 0, 1))
check("the critic's squared error", a[2][:, B.SQUARED], [1] * 5)
check("seconds in stage 2", a[3], (-1, -1, -1, 0, 4 / B.FPS))
check("ships and frames in stage 2", a[4], (2, 8))
other = played([0, 0], [0, 0], [1, 1])  # never reaches stage 2
s = B.summary([(False, a), (True, played([0, 1], [0, 0], [1, 0])), (False, other)])
check("a game played again counts in stage 2 only", (s[B.PARTS[0]]["move_shot"][0], s[B.PARTS[2]]["move_shot"][0]), (round(two, 3), round(2 * two / 3, 3)))
check("games", (s["games"], s["again"], s["stage 2"]["games"], s[B.PARTS[0]]["games"], s[B.PARTS[0]]["decisions"], s[B.PARTS[2]]["games"]), (3, 1, 2, 2, 4, 2))
d = s["stage 2 less stage 1, same games"]
check("stage 2 less stage 1, in the games that reached it", (d["all"]["move"][0], d["before the boss"]["move"][0], d["boss"]["move"][0]), (round(two / 3 - 3 * two / 4, 3), round(two / 3 - 2 * two / 3, 3), round(two / 3 - two, 3)))
check("by seconds", [(x["from"], x["games"], x["decisions"]) for x in s["stage 2 by seconds"]], [(0, 2, 3)])
print("all ok")
