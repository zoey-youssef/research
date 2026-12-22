"""The held-out prediction finds a planted effect and no other."""

import numpy as np

from checks.tables import GAME
from scoring import predict, rules

KIND = "planted effect"
WHAT = "the prediction finds a planted resource effect, none in shuffled data, and never fits and tests on one credit"


def made_up(rng, credits=30, effect=150.0):
    """Power adds ``effect`` frames a level; bombs and lives add nothing."""
    credit, place, held, to_come = [], [], [], []
    for c in range(credits):
        for b in range(20):
            h = rng.integers(0, 4, 3)
            credit.append(c)
            place.append((b // 10, b % 10))
            held.append(h)
            to_come.append(2000 - 100 * b + effect * h[0] + rng.normal(0, 200))
    return predict.Rows(np.array(credit), place, np.array(held, float), np.array(to_come))


def run(smoke):
    rng = np.random.default_rng(0)
    rows = made_up(rng)
    got = predict.added(rows, predict.folds(rows), GAME, np.random.default_rng(1))
    planted = got
    assert got["power"]["ci"][0] > 0.02 and abs(got["bombs"]["value"]) < 0.01 and abs(got["lives"]["value"]) < 0.01, got
    # The share is of the held-out variance: compare with the numbers that made the data.
    y = rows.to_come
    assert abs(got["power"]["value"] - (150**2 * 1.25) / y.var()) < 0.02
    unshuffled = predict.Rows(rows.credit, rows.place, rows.held, rows.to_come)
    false = 0
    for i in range(20):
        rows.held = rng.permutation(rows.held)
        got = predict.added(rows, predict.folds(rows), GAME, np.random.default_rng(i), n=300)
        false += sum(got[r]["ci"][0] > 0 for r in ("power", "bombs", "lives"))
    assert false <= 4, false
    for train, test in predict.folds(rows):
        assert not set(rows.credit[train]) & set(rows.credit[test])
    try:
        predict.added(rows, [(np.arange(30), np.arange(10, 40))], GAME, rng)
        raise AssertionError("a credit in both the fit and the test went through")
    except ValueError:
        pass

    # Without the rows at unknown places, a place only one credit reached changes nothing.
    whole = predict.added(rows, predict.folds(rows), GAME, np.random.default_rng(1), n=50)
    far = predict.Rows(np.append(rows.credit, 0), [*rows.place, (5, 0)], np.vstack([rows.held, [3, 3, 3]]), np.append(rows.to_come, 1e6))
    with_far = predict.added(far, [(tr, te) for tr, te in predict.folds(far) if 0 in far.credit[te]], GAME, np.random.default_rng(1), n=50, known_only=True)
    without = predict.added(rows, [(tr, te) for tr, te in predict.folds(rows) if 0 in rows.credit[te]], GAME, np.random.default_rng(1), n=50)
    assert with_far["rows"] == {"tested": 20, "left_out": 1} and with_far["power"]["value"] == without["power"]["value"]
    assert whole["rows"] == {"tested": 600, "left_out": 0}
    folds = [(tr, te) for tr, te in predict.folds(far) if 0 in far.credit[te]]
    every = predict.added(far, folds, GAME, np.random.default_rng(1), n=50)
    assert predict.added(far, predict.unknown(far, folds), GAME, rng, n=50, known_only=True) is None
    assert every["rows"] == {"tested": 21, "left_out": 0} and every["power"]["value"] != with_far["power"]["value"]
    ((_, out),) = predict.unknown(far, folds)
    assert out.tolist() == [600] and not predict.unknown(rows, predict.folds(rows))
    wrong = predict.errors(far, predict.unknown(far, folds), rng, n=50)
    assert wrong["rows"] == 1 and -1e6 < wrong["mean"]["value"] < -9.9e5 and np.isclose(wrong["typical"]["value"], -wrong["mean"]["value"])
    # On the places it knows, the model is off by the noise that was put in, and in neither direction.
    mean, typical = (predict.errors(unshuffled, predict.predictable(unshuffled, predict.folds(unshuffled)), np.random.default_rng(1))[k] for k in ("mean", "typical"))
    assert mean["ci"][0] < 0 < mean["ci"][1] and 190 < typical["value"] < 215, (mean, typical)

    # Effects: 100 pairs, and 104 in 13 groups that share their luck.
    base = rng.normal(0, 300, 100)
    e = predict.effect(base + 100 + rng.normal(0, 100, 100), base, np.arange(100), rng)
    assert e["ci"][0] > 0 and abs(e["value"] - 100) < 40
    start = np.repeat(np.arange(13), 8)
    shared = rng.normal(0, 100, 13)[start]
    grouped, alone = (predict.effect(shared, np.zeros(104), s, np.random.default_rng(3))["ci"] for s in (start, np.arange(104)))
    assert grouped[1] - grouped[0] > 2 * (alone[1] - alone[0])
    # The planted resource passes the rule with that effect; one that adds nothing doesn't.
    assert rules.resource(planted["power"], [e, e]) == rules.POTENTIAL
    assert rules.resource(planted["bombs"], [e, e]) == rules.NOTHING
    return "planted effect found; %d false findings in 60 shuffled tests" % false
