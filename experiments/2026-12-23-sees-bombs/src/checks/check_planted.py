"""The method finds a link that was planted, and says "no link" of an agent that can't see the icons."""

import fake
import looks
import measure
import numpy as np
import pictures as P

KIND = "planted effect"
WHAT = "an agent that counts the icons is a link in the right direction, one that doesn't is no link though it follows the ship, one that ignores everything can't be told"


def judged(d, v, agent):
    return measure.look1(d, looks.Groups(d["group"]), {k: agent(x) for k, x in v.items()})


def run(smoke):
    d = fake.states(60 if smoke else 200, seed=3)
    v = measure.versions(d)
    assert np.array_equal(v["bombs 3"][:, :, 150:158, 25:], v["as drawn"][:, :, 150:158, 25:])
    for k in P.COUNTS:
        same = d["n_bombs"] == k
        assert np.array_equal(v["bombs %d" % k][same], v["as drawn"][same])
    more = judged(d, v, fake.reader(0.3))
    assert (more["outcome"], more["direction"]) == ("link", "more sparing with fewer bombs"), more
    assert abs(more["bombs"]["0"]["size"][0] - 0.9) < 1e-6 and more["over_same_size"][1] > 0
    assert more["value_outcome"] == "link"
    less = judged(d, v, fake.reader(-0.3))
    assert (less["outcome"], less["direction"]) == ("link", "less sparing with fewer bombs")
    blind = judged(d, v, fake.reader(0.0))
    assert (blind["outcome"], blind["value_outcome"]) == ("no link", "no link")
    assert judged(d, v, fake.reader(0.02))["outcome"] == "no link"  # there, but under the smallest effect that matters
    assert judged(d, v, fake.reader(0.0, per_ship_pixel=0.0))["outcome"] == "can't tell"
    return "a planted 0.9 log-odds comes back as %.3f; %d made-up states" % (more["bombs"]["0"]["size"][0], len(d["base"]))
