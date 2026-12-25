"""The read-outs of `bullets.readout`."""

import numpy as np

KIND = "reference, planted signal, shuffled labels, hand-worked"
WHAT = "the read-out through the frames' products is the ridge regression through the numbers themselves; the scores by hand, with ties and weights; a signal planted in both stages is found across them, one that has another form in the second stage is found only after refitting, and shuffled labels find nothing; no game is both fitted on and tested; the weights of `alike` bring back a spread that was changed; every reading of the plan comes out for numbers made for it"


def run(smoke):
    from bullets import readout as R

    rng = np.random.default_rng(0)
    x = rng.normal(size=(300, 40)).astype(np.float16)
    y, fit, ask = (x[:, 0] > 0).astype(float), np.arange(200), np.arange(200, 300)
    X = x.astype(float)
    m = X[fit].mean(0)
    A = X[fit] - m
    for s, got in zip((1e-3, 1.0), R.predicted(R.products(x, 64), y, fit, ask, (1e-3, 1.0))):
        w = np.linalg.solve(A.T @ A + s * (A**2).sum() / len(A) * np.eye(40), A.T @ (y[fit] - y[fit].mean()))
        assert np.abs(got - (y[fit].mean() + (X[ask] - m) @ w)).max() < 1e-3
    said = np.array([3.0, 1, 1, 0])
    assert R.score([1, 0, 1, 0], said) == (1 + 1 + 0.5 + 1) / 4
    twice = R.score([1, 0, 1, 0], said, np.array([[1, 1, 1, 1], [1, 2, 0, 1]]))
    assert twice.tolist() == [0.875, 1.0] and R.score([1, 0, 0], np.array([1.0, 2, 0]), np.array([1, 3, 1])) == 0.25
    assert R.pair_score(np.array([1.0, 2, 3]), np.array([0.0, 2, 4]), np.array([1, 1, 2])) == 1.5 / 4

    # Two stages of 30 games: "same" has the signal in the same numbers in both, "other" in other numbers in the second.
    n_games, each, pairs = 30, 24, 8
    games = np.concatenate([np.repeat(np.arange(n_games), each)] * 2 + [np.repeat(np.arange(n_games), 2 * pairs)] * 2)
    stage = np.repeat([0, 1, 0, 1], [n_games * each] * 2 + [2 * n_games * pairs] * 2)
    painted = np.arange(len(games)) >= 2 * n_games * each
    y = np.where(painted, (np.arange(len(games)) + 1) % 2, rng.random(len(games)) < 0.3).astype(float)
    look = R.Look(games, stage, y, painted, np.ones(len(games)), np.ones(len(games)))
    for f in range(3):
        for p in (False, True):
            fits = look.fits(p, f)
            assert len(fits[0]) == len(fits[1]) and not {g for v in fits.values() for g in games[v]} & {g for s in (0, 1) for g in games[look.frames(p, s, f, False)]}
    found = {}
    for form in ("same", "other"):
        x = rng.normal(size=(len(games), 60))
        x[np.arange(len(x)), np.where((stage == 1) & (form == "other"), 1, 0)] += 4 * y
        K = R.products(x.astype(np.float32))
        found[form], lost = look.ask(K)[0], look.ask(K, np.random.default_rng(1))[0]
        assert all(0.35 < v[0] < 0.65 for v in lost.values()), {k: v[0] for k, v in lost.items()}
    for kind in ("own", "painted"):
        same, other = ({w: found[f][kind, w, False][0] for w in ("1 to 1", "1 to 2", "2 to 2")} for f in ("same", "other"))
        assert min(same.values()) > 0.95 and other["1 to 1"] > 0.95 and other["2 to 2"] > 0.95 and other["1 to 2"] < 0.65, (same, other)

    a, b = rng.normal(0, 1, (4000, 1)), rng.normal(0.7, 1.2, (4000, 1))
    there = np.repeat([True, False], 4000)
    w = R.alike(np.concatenate([a, b]), there)[~there]
    assert abs(np.average(b[:, 0], weights=w) - a.mean()) < 0.1 and abs(b.mean() - a.mean()) > 0.5

    tight = lambda v: np.r_[v, v + np.linspace(-0.01, 0.01, 200)]  # noqa: E731
    wide = lambda v: np.r_[v, v + np.linspace(-0.1, 0.1, 200)]  # noqa: E731
    low = {"1 to 1": tight(0.7), "1 to 2": tight(0.7), "2 to 2": tight(0.7)}
    made = lambda a, b, c: {"1 to 1": np.r_[a, np.full(200, a)], "1 to 2": b, "2 to 2": c}  # noqa: E731
    got = [R.reading(made(0.9, *v), low) for v in ((tight(0.88), tight(0.9)), (tight(0.7), tight(0.88)), (tight(0.6), tight(0.75)), (wide(0.87), tight(0.9)))]
    assert got == [R.CARRIED, R.OTHER, R.POORLY, R.UNCLEAR], got
    return "a planted signal scores %.2f across stages, %.2f when its form differs and %.2f after refitting" % (found["same"]["own", "1 to 2", False][0], found["other"]["own", "1 to 2", False][0], found["other"]["own", "2 to 2", False][0])
