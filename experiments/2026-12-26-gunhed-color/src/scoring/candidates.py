"""The candidate rewards (plan.md, "The candidates") as weights on what each step counts, so
that a reward's terms, its return and each term's share come from one table."""

from __future__ import annotations

import numpy as np

SCROLL_UNIT = 1000.0
GAME_OVER = 0.5
PENALTIES = (0.0, 0.1, 0.25, 0.5, 1.0)
SIGNS = (0.01, 0.05)
BASE = "out-0.1"
"""The outcome reward the added terms go on."""
BONUS_SHARE = 0.25
"""A bonus's total size, as a share of `BASE`'s, over the agent games."""
LOSS_TERMS = ("lost", "over")


def outcome(penalty):
    w = {"scroll": 1 / SCROLL_UNIT, "stage": 1.0, "over": -GAME_OVER}
    return {**w, "lost": -penalty} if penalty else w


def weights():
    """{candidate: {count: weight}}, in the plan's order. "rnd" and "sound" get their weight from
    the games (`bonus_weight`)."""
    out = {
        "current": {"scores_alive": 1.0, "lost": -1.0, "stage_alive": 1.0},
        "first": {"stage": 1.0, "lost": -1.0, "points": 0.00001},
        "score": {"points": 1.0},
        "alive": {"step": 1.0},
    }
    for p in PENALTIES:
        out["out-%g" % p] = outcome(p)
    for s in SIGNS:
        out["out+sign-%g" % s] = {**out[BASE], "scores": s}
    out["out+boss"] = {**out[BASE], "boss": 1.0}
    out["out+rnd"] = {**out[BASE], "rnd": None}
    out["out+sound"] = {**out[BASE], "sound": None}
    return out


KNOWN_BAD = ("first", "score")


def boss_paid(share, boss):
    """The boss slot: per row, how far the boss's health fell below its lowest so far in this
    fight. ``share``: the health left, 1 to 0, NaN where unknown; healing pays nothing and
    neither does losing the same health again. At most 1 a fight."""
    share, boss = np.asarray(share, dtype=float), np.asarray(boss) > 0
    paid, low = np.zeros(len(share)), 1.0
    for t in range(1, len(share)):
        if boss[t] and not boss[t - 1]:
            low = 1.0
        if (boss[t] or boss[t - 1]) and np.isfinite(share[t]):
            s = min(1.0, max(0.0, share[t]))
            if s < low:
                paid[t], low = low - s, s
    return paid


def counts(table, credit, clocks, *, health=None, bonuses=None):
    """{count: array}, one entry per step of the credit (step k takes row first+k to the next).
    A count the game can't give is left out. Life, stage and score follow the harness's
    `gtharness.rewards`. ``bonuses``: {"rnd": per-row array, ...} over the table's rows."""
    a, b = credit.first, credit.last
    now, before = slice(a + 1, b + 1), slice(a, b)
    lives, stage, score = table["lives"], table["stage"], table["score"]
    fell = lives[before] - lives[now]
    over = (lives[now] == 0) & (lives[before] > 0)
    lost = ((fell == 1) | over) & (table["playing"][before] == 1)
    gained = score[now] - score[before]
    points = np.where(gained >= 0, gained, score[now])
    cleared = np.maximum(0, stage[now] - stage[before])
    out = {
        "step": np.ones(b - a),
        "points": points,
        "scores": points > 0,
        "scores_alive": (points > 0) & ~lost,
        "stage": cleared,
        "stage_alive": np.where(lost, 0, cleared),
        "lost": lost,
        "over": over,
        "scroll": clocks[now] - clocks[before],
    }
    if health is not None:
        out["boss"] = boss_paid(health(table.fields()), table["boss"])[now]
    for name, values in (bonuses or {}).items():
        out[name] = np.asarray(values)[now]
    return {k: np.asarray(v, dtype=np.float64) for k, v in out.items()}


def terms(weight, count):
    """{term: its reward at each step} of a candidate, or None when the games don't have one of
    its counts ("not scored")."""
    if any(k not in count or w is None for k, w in weight.items()):
        return None
    return {k: w * count[k] for k, w in weight.items()}


def size(parts):
    """A reward's total size: every term's absolute value, summed."""
    return float(sum(np.abs(v).sum() for v in parts.values()))


def bonus_weight(name, base, all_counts):
    """The weight that makes the bonus `BONUS_SHARE` of ``base``'s total size over these games."""
    total = sum(np.abs(c[name]).sum() for c in all_counts)
    if not total > 0:
        raise ValueError("the bonus %s is 0 in every game" % name)
    return BONUS_SHARE * sum(size(terms(base, c)) for c in all_counts) / float(total)


def discounted(reward, start, gamma):
    """The return from step ``start`` on: its first reward counts whole."""
    r = np.asarray(reward, dtype=np.float64)[start:]
    return float(np.dot(r, gamma ** np.arange(len(r))))
