"""The read-outs of what each layer knows (`boss.probes`)."""

import numpy as np

KIND = "reference, planted signal, shuffled labels, hand-worked"
WHAT = "a read-out through the frames' products is the ridge regression through the numbers themselves, intercept included; a place and a yes planted in a layer are found on games no fit saw, noise and shuffled truths aren't; the pair score is counted out by hand, ties included; the network's layers come out as the network itself computes them; a sprite's middle, the nearest bullet and the boss's middle by hand, and nothing is looked for without a ship in play"


def by_hand():
    from boss import probes as P

    s = np.zeros(5, dtype=P.SPRITE)
    # A ball whose upright middle is (108, 68); the same shape in another palette; one off the picture; two boss parts, one half off it.
    s[0] = (0, 0, 32, 244, 100, 1, 1, 0, 0, 3600)
    s[1] = (0, 0, 80, 244, 100, 1, 1, 0, 0, 3600)
    s[2] = (0, 0, 32, 400, 100, 1, 1, 0, 0, 3600)
    s[3] = (0, 0, 416, 288, 0, 2, 2, 0, 0, 23449)
    s[4] = (0, 0, 400, 304, 32, 2, 2, 0, 0, 25608)
    at, seen = P.middles(s)
    assert at[0].tolist() == [108, 68] and seen.tolist() == [256, 256, 0, 32 * 32, 32 * 16]
    row = {"playing": 1, "lives": 2, "boss": 1}
    got = P.truth_of(row, np.array([108, 68 + P.NEAR - 1]), s)
    assert got["bullet is near"] == 1 and got["boss is there"] == 1 and np.isclose(got["boss across"], (16 * 1024 + 48 * 512) / 1536) and np.isclose(got["boss down"], (16 * 1024 + 8 * 512) / 1536), got
    assert P.truth_of(row, np.array([108, 68 + P.NEAR]), s)["bullet is near"] == 0
    assert P.truth_of(row, np.array([108, 100]), s[1:3])["bullet is near"] == 0 and np.isnan(P.truth_of(row, np.array([108, 100]), s[1:3])["boss across"])
    assert np.isnan(P.truth_of({**row, "boss": 0}, np.array([108, 100]), s)["boss across"])
    for off in ({**row, "playing": 0}, {**row, "lives": 0}):
        assert all(np.isnan(x) for x in P.truth_of(off, np.array([108, 100]), s).values())
    assert P.score("boss is there", np.array([1.0, 0, 1, 0]), np.array([3.0, 1, 1, 0])) == (1 + 1 + 0.5 + 1) / 4


def run(smoke):
    import torch
    from boss import model
    from boss import probes as P

    by_hand()
    rng, n = np.random.default_rng(0), 270
    games = np.repeat(np.arange(27), 10)
    x = rng.normal(size=(n, 400)).astype(np.float32)
    # Against the regression through the numbers.
    y, fit, ask = x[:, 0] + 0.1 * rng.normal(size=n) + 5, np.arange(180), np.arange(180, 270)
    K = P.gram([x[:100], x[100:130], x[130:]])
    X, m = x[fit].astype(float) - x[fit].mean(0), x[fit].astype(float).mean(0)
    for strict in (1e-3, 1.0):
        lam = strict * (X**2).sum() / len(fit)
        w = np.linalg.solve(X.T @ X + lam * np.eye(400), X.T @ (y[fit] - y[fit].mean()))
        assert np.abs(P.predicted(K, y, fit, ask, strict) - (y[fit].mean() + (x[ask] - m) @ w)).max() < 1e-3
    # Planted, noise, shuffled.
    truths = np.full((n, len(P.TARGETS)), np.nan)
    truths[:, 0], truths[:, 1], truths[:, 4], truths[:, 5] = 30 * x[:, :3].sum(1), rng.normal(size=n), x[:, 5] > 0.5, rng.random(n) > 0.5
    x[:, :6] *= 6
    K = P.gram([x])
    got, none = P.read(K, truths, games), P.read(K, truths, games, np.random.default_rng(1))
    assert got["ship across"]["score"] > 0.8 and got["ship down"]["score"] < 0.1 and got["boss is there"]["score"] > 0.9 and 0.3 < got["bullet is near"]["score"] < 0.7 and got["boss across"] is None, got
    assert none["ship across"]["score"] < 0.1 and 0.3 < none["boss is there"]["score"] < 0.7, none
    # The network's layers, and a signal in its input.
    torch.manual_seed(0)
    policy = model.make_policy((48, 36, 1), (True,) * 8, "toy").eval()
    stacks = rng.integers(0, 60, (n, 4, 48, 36), dtype=np.uint8)
    at = rng.integers(0, 30, n)
    for i, a in enumerate(at):
        stacks[i, :, 20:26, a : a + 6] = 255
    truths[:] = np.nan
    truths[:, 0] = at
    out = P.outputs(policy, stacks)
    assert np.allclose(np.concatenate(out["256 units"]), policy.encoder(torch.from_numpy(stacks)).detach().numpy(), atol=1e-5)
    assert np.allclose(np.concatenate(out["stage 3"]), policy.encoder.trunk(torch.from_numpy(stacks).float() / 255).detach().numpy(), atol=1e-5)
    found = {k: v["ship across"]["score"] for k, v in P.probe(policy, stacks, truths, games).items()}
    lost = {k: v["ship across"]["score"] for k, v in P.probe(policy, stacks, truths, games, shuffled=True).items()}
    assert min(found.values()) > 0.5 and max(lost.values()) < 0.1, (found, lost)
    return "a square's place is read from an untrained network's layers at %s, shuffled at most %.2f" % (", ".join("%.2f" % v for v in found.values()), max(lost.values()))
