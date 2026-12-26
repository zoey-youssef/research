"""The critic's score against the rewards that really came (`boss.truth`)."""

import numpy as np

KIND = "reference, hand-worked"
WHAT = "the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts"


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

    rows = []
    r, d, v, whole = games(1, 3, 240, 0.9)
    there = np.random.default_rng(2).random(r.shape) < 0.3
    t = truth.Truth(3, 0.9)
    for a in range(0, 240, 16):
        rows.append(t.add(r[a : a + 16], v[a : a + 16], d[a : a + 16], there[a : a + 16]))
    # Every finished game again, each step beside whether it was on covered ground.
    ends = {k: np.flatnonzero(d[:, k]) for k in range(3)}
    flags = [there[a:b, k] for k in range(3) for a, b in zip(ends[k], ends[k][1:])]
    for what, pick in (("truth", lambda c: np.ones(len(c), bool)), ("truth_covered", lambda c: c)):
        y, x = (np.concatenate([g[at][pick(c)] for g, c in zip(whole, flags, strict=True)]) for at in (1, 2))
        got = truth.score([z[what] for z in rows])
        assert got["n"] == len(y) and np.isclose(got["explained"], 1 - np.var(y - x) / np.var(y)) and np.isclose(got["bias"], np.mean(y - x)) and np.isclose(got["spread"], y.std()), what
    y = np.zeros((240, 3))
    after = np.zeros(3)
    for i in range(239, -1, -1):
        y[i] = r[i] + 0.9 * after
        after = np.where(d[i] > 0, 0, y[i])
    for values, explained, bias in ((y, 1.0, 0.0), (y - 2.5, 1.0, 2.5), (np.zeros_like(y), 0.0, None)):
        got = truth.score([truth.Truth(3, 0.9).add(r, values, d)["truth"]])
        assert np.isclose(got["explained"], explained) and (bias is None or np.isclose(got["bias"], bias)), got
    assert truth.score([]) is None and truth.score([truth.Truth(1, 0.9).add(np.ones((9, 1)), np.ones((9, 1)), np.eye(9)[:, :1])["truth"]]) is None

    # The learner's rollouts: its made-up games never end, so none is scored.
    seen = []
    tr = device.make(torch.device("cpu"), 2, seen.append)
    tr.train(until_step=2 * device.ENVS * device.STEPS)
    assert len(seen) == 2 and all(s["truth"] == [0] * 5 for s in seen), [s["truth"] for s in seen]

    # Whether an observation is of covered ground comes with the step before it: every rollout has the last one's word first.
    game, said, got = device._Game, [], []

    class Told(game):
        def step_wait(self):
            obs, reward, terminated, truncated, _ = super().step_wait()
            now = self.rng.random(self.num_envs) < 0.5
            said.append(now)
            return obs, reward, terminated, truncated, {"covered": now.astype(int)}

    device._Game = Told
    try:
        tr = device.make(torch.device("cpu"), 2, lambda row: got.append(tr.covered.copy()))
        tr.train(until_step=2 * device.ENVS * device.STEPS)
    finally:
        device._Game = game
    halves = [np.array(said[k::2]) for k in range(2)]  # the two groups take turns
    want = np.concatenate([np.zeros((1, device.ENVS), bool), np.concatenate(halves, 1)])
    got = np.concatenate(got)
    assert got.any() and np.array_equal(got, want[: len(got)]), "the steps on covered ground are other ones"
    return "%d games in 15 rollouts" % len(whole)
