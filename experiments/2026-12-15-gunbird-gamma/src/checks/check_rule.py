"""plan.md's rule, interim read, effects and criteria, and what it says they can show."""

import itertools
import math

KIND = "table, simulation"
WHAT = "the permutation p against a count over all 924 (6 runs) and 20 (3 runs) splits; passing, winning and separating on and beside every boundary; no winner is possible at 3 seeds; the t quantiles, the pooled and paired intervals against numbers worked out apart; each criterion on and beside its thresholds; and by simulation the plan's figures for false winners, power and separation"


def counted(a, b):
    both, hits, n = a + b, 0, 0
    for idx in itertools.combinations(range(len(both)), len(a)):
        rest = [both[i] for i in range(len(both)) if i not in idx]
        hits += sum(both[i] for i in idx) / len(a) - sum(rest) / len(b) >= sum(a) / len(a) - sum(b) / len(b) - 1e-9
        n += 1
    return hits / n, n


def runs_of(distance, boss):
    return [{"distance": d, "boss_points": b} for d, b in zip(distance, boss)]


def run(smoke):
    import random

    import rule

    rng, splits = random.Random(0), set()
    for n in (3, 6):
        for i in range(20):
            a, b = ([rng.choice((rng.gauss(0, 1), float(rng.randint(-2, 2)))) for _ in range(n)] for _ in range(2))
            p, of = counted(a, b)
            splits.add(of)
            assert abs(rule.permutation_p(a, b) - p) < 1e-12, (a, b)
    assert splits == {20, 924}, splits

    c = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]
    flat = [x * 100 for x in c]
    up = lambda by, xs=c: [x + by for x in xs]  # noqa: E731
    look = lambda d, b, control=(c, flat): rule.against({"C": runs_of(*control), "L": runs_of(d, b)}, "L")  # noqa: E731
    assert look(up(50), flat)["wins"] == ["distance"] and look(up(49.99), flat)["wins"] == []
    assert look(c, up(2000, flat))["wins"] == ["boss_points"] and look(c, up(1999.9, flat))["wins"] == []
    assert look(up(50), up(-2000, flat))["wins"] == ["distance"] and look(up(50), up(-2000.1, flat))["wins"] == []
    assert look(up(-50), up(2000, flat))["wins"] == ["boss_points"] and look(up(-50.1), up(2000, flat))["wins"] == []
    assert look(up(60), up(3000, flat))["wins"] == ["distance", "boss_points"]
    # p on either side of 0.025 (23 and 24 of the 924 splits), far ahead of the margin.
    edge = {}
    for low in itertools.combinations(range(12), 6):
        ranks = [float(x) * 1000 for x in low], [float(x) * 1000 for x in range(12) if x not in low]
        edge.setdefault(round(rule.permutation_p(*ranks) * 924), ranks)
    under, over = max(k for k in edge if k <= 23.1), min(k for k in edge if k > 23.1)
    assert [bool(look(edge[k][0], flat, (edge[k][1], flat))["distance"]["passes"]) for k in (under, over)] == [True, False], (under, over)

    three = ([0.0, 1.0, 2.0], [0.0, 100.0, 200.0])
    far = rule.against({"C": runs_of(*three), "L": runs_of([1e6, 1e6, 1e6], [1e7] * 3)}, "L")
    assert far["wins"] == [] and far["separates"] == ["distance", "boss_points"] and abs(far["distance"]["p"] - 0.05) < 1e-12
    sep = lambda d, b, control=three: rule.against({"C": runs_of(*control), "L": runs_of(d, b)}, "L")["separates"]  # noqa: E731
    assert sep([50, 51, 52], three[1]) == ["distance"] and sep([49.9, 51, 52], three[1]) == []
    assert sep([2, 200, 200], three[1]) == [] and sep([2.1, 200, 200], three[1]) == ["distance"]
    assert sep([50, 51, 52], [-2000, -1900, -1800]) == ["distance"] and sep([50, 51, 52], [-2001, -1900, -1800]) == []
    won = rule.apply({"C": runs_of(c, flat), "L": runs_of(up(60), flat), "R": runs_of(up(90), flat), "V": runs_of(c, up(2000, flat))})
    assert won["winner"] == "R", won["winner"]  # 90 / 1.87 spreads, against 2,000 / 187
    assert rule.apply({"C": runs_of(*three), "L": runs_of([1e6] * 3, [1e7] * 3)})["winner"] is None

    for df, t in ((2, 4.3027), (10, 2.2281), (12, 2.1788), (25, 2.0595), (30, 2.0423)):
        assert abs(rule.t_quantile(df) - t) < 1e-4, (df, rule.t_quantile(df))
    effects(rule)
    claims(rule)
    return "%d boundary cases; %s" % (24, simulated(rule))


def effects(rule):
    import numpy as np

    g = np.random.default_rng(1)
    arms = ("C", "V", "L", "R", "LR", "GLR")
    x = g.normal(0, 40, (6, 3)) + g.normal(0, 60, 3) + np.arange(6)[:, None] * 25
    got = rule.effects({a: x[i].tolist() for i, a in enumerate(arms)})
    # Apart: least squares on arm columns, with and without seed columns.
    y, arm, seed = x.reshape(-1), np.repeat(np.eye(6), 3, 0), np.tile(np.eye(3), (6, 1))
    for design, df, s, lo in ((arm, 12, "spread", "lo"), (np.hstack([arm, seed[:, 1:] - 1 / 3]), 10, "paired_spread", "paired_lo")):
        beta, *_ = np.linalg.lstsq(design, y, rcond=None)
        sigma = math.sqrt(((y - design @ beta) ** 2).sum() / df)
        cov = np.linalg.inv(design.T @ design)
        assert abs(got[s] - sigma) < 1e-6 and got[s.replace("spread", "df")] == df, (s, got[s], sigma)
        for name, w in rule.CONTRASTS.items():
            v = np.zeros(design.shape[1])
            for a, k in w.items():
                v[arms.index(a)] = k
            half = rule.t_quantile(df) * sigma * math.sqrt(v @ cov @ v)
            est = v @ np.r_[x.mean(1), np.zeros(design.shape[1] - 6)]
            assert abs(got["contrasts"][name]["estimate"] - est) < 1e-6 and abs(got["contrasts"][name][lo] - (est - half)) < 1e-5, (name, lo)
    same = rule.effects({a: [0.0, 10.0, 20.0] for a in arms})
    assert abs(same["seed_correlation"] - 1) < 1e-9 and same["paired_spread"] < 1e-9 and same["spread"] > 9


def claims(rule):
    base = {n + s: 0.0 for n in ("lambda", "rollout", "gamma", "vclip") for s in ("_lo", "_hi", "_clear", "_reach")}
    read = lambda claim, **m: rule.verdicts({**base, **m})["andrychowicz2021matters#" + claim]["verdict"]  # noqa: E731
    s, c, i = "supports", "contradicts", "inconclusive"
    table = [
        ("C15", dict(lambda_reach=74.9), s), ("C15", dict(lambda_reach=75.0), i), ("C15", dict(lambda_reach=90.0, lambda_clear=75.0), c), ("C15", dict(lambda_reach=90.0, lambda_clear=74.9), i),
        ("C16", dict(vclip_lo=0.1, vclip_hi=9.0), s), ("C16", dict(vclip_lo=0.0, vclip_hi=9.0), i), ("C16", dict(vclip_lo=-9.0, vclip_hi=-0.1), c), ("C16", dict(vclip_lo=-9.0, vclip_hi=0.0), i),
        ("C18", dict(rollout_lo=0.1, rollout_hi=9.0), s), ("C18", dict(rollout_lo=0.0, rollout_hi=9.0), i), ("C18", dict(rollout_lo=-9.0, rollout_hi=-0.1), c), ("C18", dict(rollout_lo=-9.0, rollout_hi=0.0), i),
        ("C21", dict(gamma_clear=50.0, gamma_reach=90.0), s), ("C21", dict(gamma_clear=49.9, gamma_reach=90.0), i), ("C21", dict(gamma_clear=0.0, gamma_reach=74.9), c), ("C21", dict(gamma_clear=0.0, gamma_reach=75.0), i),
    ]
    for claim, m, want in table:
        assert read(claim, **m) == want, (claim, m)
    m = rule.claim_metrics({"contrasts": {n: {"estimate": -30.0, "lo": -50.0, "hi": h} for n, h in (("lambda", -10.0), ("rollout", 10.0), ("gamma", 0.0), ("vclip", -1.0))}})
    assert (m["lambda_clear"], m["lambda_reach"], m["rollout_clear"], m["gamma_clear"], m["vclip_hi"]) == (30.0, 50.0, 0.0, 0.0, -1.0), m


def simulated(rule):
    """The plan's figures, the runs drawn from normal seeds in units of the seed spread, with the rule written once more for
    arrays; `rule.apply` must agree with it on a sample of the draws."""
    import numpy as np

    g, half = np.random.default_rng(3), np.linalg.cholesky([[1, 0.5], [0.5, 1]])
    margin = np.array([50 / 68, 2000 / 2500])
    draw = lambda reps, arms, n, effect: g.standard_normal((reps, arms, n, 2)) @ half.T + np.asarray(effect)  # noqa: E731
    masks = np.array([[i in c for i in range(12)] for c in itertools.combinations(range(12), 6)], float)

    def p6(a, c):
        both = np.concatenate([a, np.broadcast_to(c, a.shape)], 2)  # reps, arms, 12, 2
        sums = np.einsum("sk,rakm->rasm", masks, both, optimize=True)
        return (sums >= a.sum(2)[:, :, None] - 1e-9).mean(2)

    def wins(a, c):
        lead = a.mean(2) - c.mean(2)
        passes = (p6(a, c) <= 0.025) & (lead >= margin)
        return passes & (lead[..., ::-1] >= -margin[::-1]), passes

    def separates(a, c):
        lead = a.mean(2) - c.mean(2)
        return (a.min(2) > c.max(2)) & (lead >= margin) & (lead[..., ::-1] >= -margin[::-1])

    reps = 4000
    a, c = draw(reps, 5, 6, (0, 0)), draw(reps, 1, 6, (0, 0))
    w, passes = wins(a, c)
    got = {"a false winner on one measure": (passes[..., 0].any(1).mean(), 0.09), "on either": (w.any((1, 2)).mean(), 0.15)}
    unit = dict(zip(rule.MEASURES, (68.0, 2500.0)))
    asruns = lambda x: [{k: float(v) * unit[k] for k, v in zip(rule.MEASURES, row)} for row in x]  # noqa: E731
    for i in range(25):
        v = rule.apply({"C": asruns(c[i, 0]), **{str(k): asruns(a[i, k]) for k in range(5)}})
        assert [[m in v["arms"][str(k)]["wins"] for m in rule.MEASURES] for k in range(5)] == w[i].tolist(), "the two ways to write the rule differ"
    for effect, want in ((1, 0.35), (1.5, 0.65), (2, 0.88), (2.5, 0.97)):
        x, y = draw(reps, 1, 6, (effect, 0)), draw(reps, 1, 6, (0, 0))
        got["power at %g" % effect] = (wins(x, y)[1][..., 0].mean(), want)
    reps = 40_000
    c = draw(reps, 1, 3, (0, 0))
    got["a false separation"] = (separates(draw(reps, 5, 3, (0, 0)), c).any((1, 2)).mean(), 0.245)
    for effect, one, both in ((1, 0.25, 0.39), (1.5, 0.40, 0.61), (2, 0.56, 0.80), (3, 0.77, 0.97)):
        for e, want in (((effect, 0), one), ((effect, effect), both)):
            got["separates at %s" % (e,)] = (separates(draw(reps, 1, 3, e), c).any((1, 2)).mean(), want)
    for name, (x, want) in got.items():
        assert abs(x - want) < 0.03, "%s: %.3f, the plan says %.2f" % (name, x, want)
    return "%d of the plan's simulated figures within 0.03" % len(got)
