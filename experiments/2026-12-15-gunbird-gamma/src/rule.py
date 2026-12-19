"""plan.md's rule, its interim read and the claims' criteria, as pure functions of the runs' numbers. Standard
library only.

``runs``: {arm: [a run's {measure: value}, seed by seed]}, with the measures of `MEASURES`."""

from __future__ import annotations

import itertools
import math

CONTROL = "C"
MEASURES = {"distance": 50.0, "boss_points": 2000.0}
"""The deciding measures and their margins: distance at 10M (frames), boss points at 20M."""
P_WIN = 0.025
EPS = 1e-9
CONTRASTS = {
    "lambda": {"LR": 1, "R": -1},
    "rollout": {"R": 0.5, "LR": 0.5, "C": -0.5, "L": -0.5},
    "gamma": {"GLR": 1, "LR": -1},
    "vclip": {"V": 1, "C": -1},
    "lambda_both": {"L": 0.5, "LR": 0.5, "C": -0.5, "R": -0.5},
    "lambda_128": {"L": 1, "C": -1},
    "interaction": {"LR": 1, "R": -1, "L": -1, "C": 1},
}
"""plan.md, "What each setting does on its own". The first four are the claims'."""


def mean(xs):
    return sum(xs) / len(xs)


def spread(xs):
    """The standard deviation over seeds (n - 1), or None for one."""
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) if len(xs) > 1 else None


def permutation_p(a, b):
    """One-sided exact p that ``a`` is higher: of all the ways to split the runs, the share whose difference of means
    is at least the one seen."""
    both, n = [*a, *b], len(a)
    seen, total = sum(a), 0
    scale = EPS * (1 + max(abs(x) for x in both))
    splits = list(itertools.combinations(both, n))
    for s in splits:
        total += sum(s) >= seen - scale  # at fixed sizes the sum orders the splits as the difference does
    return total / len(splits)


def against(runs, arm):
    """``arm`` against the control: per measure {"lead", "p", "passes", "above" (every run above every control's),
    "standardised" (lead / the control's spread)}, and whether the arm "wins" and "separates" (the interim read)."""
    out = {}
    for k, margin in MEASURES.items():
        a, c = [r[k] for r in runs[arm]], [r[k] for r in runs[CONTROL]]
        lead, s = mean(a) - mean(c), spread(c)
        p = permutation_p(a, c)
        out[k] = {"lead": lead, "p": p, "passes": lead >= margin and p <= P_WIN + EPS, "above": min(a) > max(c), "standardised": lead / s if s else None}
    others = {k: next(o for o in MEASURES if o != k) for k in MEASURES}
    not_behind = {k: out[others[k]]["lead"] >= -MEASURES[others[k]] for k in MEASURES}
    out["wins"] = [k for k in MEASURES if out[k]["passes"] and not_behind[k]]
    out["separates"] = [k for k in MEASURES if out[k]["above"] and out[k]["lead"] >= MEASURES[k] and not_behind[k]]
    return out


def apply(runs):
    """{"arms": {arm: `against`}, "winner": the arm with the largest standardised lead on a measure it won by, or None}."""
    arms = {a: against(runs, a) for a in runs if a != CONTROL}
    won = {a: max(math.inf if v[k]["standardised"] is None else v[k]["standardised"] for k in v["wins"]) for a, v in arms.items() if v["wins"]}
    return {"arms": arms, "winner": max(won, key=won.get) if won else None}


def t_quantile(df, p=0.975):
    """Student's t quantile, by bisection over Simpson's rule on its density."""
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)

    def below(t, n=2000):
        f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)  # noqa: E731
        h = t / n
        return 0.5 + h / 3 * (f(0) + f(t) + sum((4 if i % 2 else 2) * f(i * h) for i in range(1, n)))

    lo, hi = 0.0, 1.0
    while below(hi) < p:
        hi *= 2
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if below(mid) < p else (lo, mid)
    return (lo + hi) / 2


def effects(values):
    """Every contrast of ``values`` ({arm: [a value per seed]}) with its 95% t interval, the runs unpaired (the spread
    pooled over the arms) and paired (the seed as a block), and the within-seed correlation.

    Returns {"spread", "df", "paired_spread", "paired_df", "seed_correlation", "contrasts": {name: {"estimate", "lo", "hi",
    "paired_lo", "paired_hi"}}}."""
    arms, n = list(values), len(next(iter(values.values())))
    if any(len(v) != n for v in values.values()) or n < 2:
        raise ValueError("the effects need the same seeds, two or more, of every arm")
    k = len(arms)
    means = {a: mean(values[a]) for a in arms}
    off = {a: [x - means[a] for x in values[a]] for a in arms}
    seeds = [mean([off[a][i] for a in arms]) for i in range(n)]
    within = sum(x * x for a in arms for x in off[a])
    between = k * sum(s * s for s in seeds)
    df, paired_df = k * (n - 1), (k - 1) * (n - 1)
    s, rest = math.sqrt(within / df), max(0.0, within - between) / paired_df
    ms_seed = between / (n - 1)
    out = {
        "spread": s, "df": df, "paired_spread": math.sqrt(rest), "paired_df": paired_df,
        "seed_correlation": (ms_seed - rest) / (ms_seed + (k - 1) * rest) if ms_seed + rest > 0 else 0.0, "contrasts": {},
    }
    t, paired_t = t_quantile(df), t_quantile(paired_df)
    for name, w in CONTRASTS.items():
        e = sum(c * means[a] for a, c in w.items())
        root = math.sqrt(sum(c * c for c in w.values()) / n)
        half, paired = t * s * root, paired_t * out["paired_spread"] * root
        out["contrasts"][name] = {"estimate": e, "lo": e - half, "hi": e + half, "paired_lo": e - paired, "paired_hi": e + paired}
    return out


def claim_metrics(found):
    """The criteria's metrics from `effects` on distance at 10M."""
    out = {}
    for name in ("lambda", "rollout", "gamma", "vclip"):
        c = found["contrasts"][name]
        out[name + "_lo"], out[name + "_hi"] = c["lo"], c["hi"]
        out[name + "_clear"] = abs(c["estimate"]) if c["lo"] > 0 or c["hi"] < 0 else 0.0
        out[name + "_reach"] = max(abs(c["lo"]), abs(c["hi"]))
    return out


CLAIMS = {
    "andrychowicz2021matters#C15": (("lambda_reach", "lambda_clear"), lambda m: m["lambda_reach"] < 75, lambda m: m["lambda_clear"] >= 75, "supports if lambda_reach < 75; contradicts if lambda_clear >= 75"),
    "andrychowicz2021matters#C16": (("vclip_lo", "vclip_hi"), lambda m: m["vclip_lo"] > 0, lambda m: m["vclip_hi"] < 0, "supports if vclip_lo > 0; contradicts if vclip_hi < 0"),
    "andrychowicz2021matters#C18": (("rollout_lo", "rollout_hi"), lambda m: m["rollout_lo"] > 0, lambda m: m["rollout_hi"] < 0, "supports if rollout_lo > 0; contradicts if rollout_hi < 0"),
    "andrychowicz2021matters#C21": (("gamma_clear", "gamma_reach"), lambda m: m["gamma_clear"] >= 50, lambda m: m["gamma_reach"] < 75, "supports if gamma_clear >= 50; contradicts if gamma_reach < 75"),
}
"""plan.md's criteria: (the metrics, supports, contradicts, the criterion's words)."""
C18_NOTE = "; the iteration grows four times with the rollout here, so this can't be pinned on the fragments' length"


def verdicts(m):
    """{claim: {"verdict", "evidence"}} by the criteria, in order: supports, contradicts, inconclusive."""
    out = {}
    for claim, (names, supports, contradicts, words) in CLAIMS.items():
        verdict = "supports" if supports(m) else "contradicts" if contradicts(m) else "inconclusive"
        evidence = "%s, criterion: %s; otherwise inconclusive" % (", ".join("%s %.1f" % (n, m[n]) for n in names), words)
        out[claim] = {"verdict": verdict, "evidence": evidence + (C18_NOTE if claim.endswith("#C18") else "")}
    return out
