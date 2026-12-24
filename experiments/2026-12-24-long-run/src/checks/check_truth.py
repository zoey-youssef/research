"""The critic's score against the rewards that really came (`boss.truth`)."""

import numpy as np

KIND = "reference, hand-worked"
WHAT = "the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, late and full ones apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts"


def games(seed, n, steps, gamma):
    """(rewards, dones, values) [T, N], and [(environment, returns, values)] of the finished games."""
    rng = np.random.default_rng(seed)
    r, d, v, whole = rng.normal(size=(steps, n)), np.zeros((steps, n)), rng.normal(size=(steps, n)), []
    for k in range(n):
        starts = [0]
        while starts[-1] < steps:
            starts.append(starts[-1] + int(rng.integers(1, 40)))
        starts = [s for s in starts if s < steps]
        d[starts, k] = 1
        for a, b in zip(starts, starts[1:]):
            whole.append((k, np.array([sum(gamma ** (j - i) * r[j, k] for j in range(i, b)) for i in range(a, b)]), v[a:b, k]))
    return r, d, v, whole


def run(smoke):
    import torch
    from boss import device, truth

    late, rows = [True, False, True], []
    r, d, v, whole = games(1, 3, 240, 0.9)
    t = truth.Truth(3, 0.9, late)
    for a in range(0, 240, 16):
        rows.append(t.add(r[a : a + 16], v[a : a + 16], d[a : a + 16]))
    for kinds in (("full",), ("late",), ("full", "late")):
        mine = [(y, x) for k, y, x in whole if ("late" if late[k] else "full") in kinds]
        y, x = (np.concatenate(z) for z in zip(*mine))
        got = truth.score(rows, kinds)
        assert got["n"] == len(y) and np.isclose(got["explained"], 1 - np.var(y - x) / np.var(y)) and np.isclose(got["bias"], np.mean(y - x)) and np.isclose(got["spread"], y.std())
    low, high = truth.chance(rows)
    assert low < truth.score(rows)["explained"] < high and truth.chance(rows[:3]) is None, (low, high)
    same = [{"full": rows[0]["full"], "late": rows[0]["late"]} for rows in [[r for r in rows if r["full"][0] > 9]] for _ in range(9)]
    assert np.allclose(truth.chance(same, ("full",)), truth.score(same, ("full",))["explained"]), "nine equal rows have a range"
    y = np.zeros((240, 3))
    after = np.zeros(3)
    for i in range(239, -1, -1):
        y[i] = r[i] + 0.9 * after
        after = np.where(d[i] > 0, 0, y[i])
    for values, explained, bias in ((y, 1.0, 0.0), (y - 2.5, 1.0, 2.5), (np.zeros_like(y), 0.0, None)):
        got = truth.score([truth.Truth(3, 0.9, late).add(r, values, d)])
        assert np.isclose(got["explained"], explained) and (bias is None or np.isclose(got["bias"], bias)), got
    assert truth.score([]) is None and truth.score([truth.Truth(1, 0.9, [False]).add(np.ones((9, 1)), np.ones((9, 1)), np.eye(9)[:, :1])]) is None

    # The learner's rollouts: its made-up games never end, so none is scored.
    seen = []
    tr = device.make(torch.device("cpu"), 2, seen.append)
    tr.train(until_step=2 * device.ENVS * device.STEPS)
    assert all(sum(s["truth"][k][0] for k in ("full", "late")) == 0 for s in seen), [s["truth"] for s in seen]
    return "%d games in 15 rollouts" % len(whole)
