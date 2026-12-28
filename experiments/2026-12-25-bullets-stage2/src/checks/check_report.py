"""The averages over agents and the counts of `bullets.report`."""

import numpy as np

KIND = "hand-worked"
WHAT = "the averages over agents, the losses, those beyond the untrained network's and 80M less the start, for scores made by hand; a group without agents is left out; the counts of bullets and of frames by hand"


def run(smoke):
    from bullets import readout as R
    from bullets import report as T

    def network(*scores):
        """The three scores, the same in every kind and weighting but a tenth lower when balanced; two draws, 0.01 either side."""
        one = lambda v: np.array([v, v - 0.01, v + 0.01])  # noqa: E731
        return {layer: {(kind, way, w): one(v - 0.1 * (w == 2)) for kind in ("painted", "own") for way, v in zip(T.WAYS, scores) for w in (0, 1, 2)} for layer in R.LAYERS}

    agents = {"a start": network(0.8, 0.8, 0.8), "a 40M": network(0.7, 0.6, 0.7), "b 60M": network(0.9, 0.6, 0.7), "a 80M": network(0.8, 0.5, 0.7)}
    means = T.averages(agents, network(0.6, 0.55, 0.5))
    got = means["painted"]["agents at 40M and 60M"]
    want = {"1 to 1": 0.8, "1 to 2": 0.6, "2 to 2": 0.7, "loss 1 to 2": -0.2, "loss 1 to 2 beyond untrained": -0.15, "loss 2 to 2": -0.1, "loss 2 to 2 beyond untrained": 0.0, "1 to 1 above untrained": 0.2, "1 to 2 above untrained": 0.05, "2 to 2 above untrained": 0.2}
    assert set(got) == set(want) and all(abs(got[k][0] - v) < 1e-9 for k, v in want.items()), got
    assert "agents at 20M" not in means["painted"] and abs(means["own balanced"]["agents at 40M and 60M"]["1 to 1"][0] - 0.7) < 1e-9
    less = T.late_less_start(means)["painted"]
    assert np.allclose([v[0] for v in less.values()], [0, -0.3, -0.1, -0.3]) and T.late_less_start(T.averages({"a 40M": agents["a 40M"]}, network(0.6, 0.55, 0.5))) == {}

    # Per stage, 4 own frames (near, near, not, not) with 1, 3, 0 and 2 bullets, then one painted pair.
    about = np.zeros((12, 7))
    about[:8, 6] = [1, 3, 0, 2] * 2
    about[8:, 3], about[8:10, 1] = [100, 100, 60, 60], 1
    look = R.Look([0, 1, 2, 0] * 2 + [0, 0, 1, 1], [0] * 4 + [1] * 4 + [0, 0, 1, 1], [1, 1, 0, 0] * 2 + [1, 0] * 2, [False] * 8 + [True] * 4, np.ones(12), [1, 1, 3, 1] * 2 + [1] * 4)
    for stage, across, boss in (("stage 1", 100, 1), ("stage 2", 60, 0)):
        got = list(T.scenes(look, about)[stage].values())
        # Of the four pairs of frames, 1 > 0, 3 > 0 and 3 > 2; with one bullet less 0 = 0, 2 > 0 and 2 = 2; with any bullet 3 > 2 of two.
        assert np.allclose(got, [across, 0, boss, 0, 0.75, 0.5, 0.5, 0.5, 2, 16 / 10]), got
    return "averages of made-up agents and counts of 12 made-up frames"
