"""plan.md's "Success criteria", "Pilot and stop rule" and the measure stage's budget rule, as
pure functions of evaluation summaries (`gthrl.evaluate.summarize`). Standard library only;
check_rank and check_gate test them."""

from __future__ import annotations

import math
import statistics

ARMS = ("nature-stack4", "impala-stack4", "impala-lstm")

PLACEHOLDERS = {"depth_u": 4.5, "history_u": 4.5, "nature_learned": 0, "stack_learned": 0, "lstm_learned": 0}
"""A stopped run's criterion metrics: every pair a tie, no run learned (plan.md, "What these
criteria can and can't show"). Placeholders, not measurements."""


def key(summary):
    """A run's key: (clear_rate, stage_mean, score_mean), compared left to right."""
    return (float(summary["clear_rate"]), float(summary["stage_mean"]), float(summary["score_mean"]))


def u_count(a, b):
    """Over every pair of a run in ``a`` and a run in ``b`` (summaries), the number of pairs
    where a's key is higher; an equal pair counts 0.5."""
    total = 0.0
    for x in a:
        for y in b:
            kx, ky = key(x), key(y)
            total += 1.0 if kx > ky else 0.5 if kx == ky else 0.0
    return total


def random_stats(games):
    """``random_frames_mean``, ``random_score_mean`` and the score's sample standard deviation
    over the random policy's games."""
    scores = [float(g["score"]) for g in games]
    return {
        "random_frames_mean": statistics.fmean(float(g["frames"]) for g in games),
        "random_score_mean": statistics.fmean(scores),
        "random_score_sd": statistics.stdev(scores) if len(scores) > 1 else 0.0,
        "games": len(games),
    }


def learned(summary, rnd):
    """plan.md's bar: frames_mean and score_mean both at least twice random's, and score_mean
    above random's mean plus two standard deviations."""
    return (
        summary["frames_mean"] >= 2 * rnd["random_frames_mean"]
        and summary["score_mean"] >= 2 * rnd["random_score_mean"]
        and summary["score_mean"] > rnd["random_score_mean"] + 2 * rnd["random_score_sd"]
    )


def gate(summary, rnd):
    """The pilot's go (True) or stop (False), from its 30-game gate evaluation."""
    return learned(summary, rnd)


def criterion_metrics(finals, rnd):
    """``finals``: {arm: [final evaluation summary per seed]}. The five criterion metrics plus
    ``learned_runs``."""
    count = {arm: sum(bool(learned(s, rnd)) for s in finals.get(arm, [])) for arm in ARMS}
    return {
        "depth_u": u_count(finals["impala-stack4"], finals["nature-stack4"]),
        "history_u": u_count(finals["impala-lstm"], finals["impala-stack4"]),
        "nature_learned": count["nature-stack4"],
        "stack_learned": count["impala-stack4"],
        "lstm_learned": count["impala-lstm"],
        "learned_runs": sum(count.values()),
    }


def verdict_impala(m):
    """espeholt2018impala#C10: supports if depth_u >= 9 and stack_learned >= 2; contradicts if
    depth_u <= 0 and nature_learned >= 2; otherwise inconclusive."""
    if m["depth_u"] >= 9 and m["stack_learned"] >= 2:
        return "supports"
    if m["depth_u"] <= 0 and m["nature_learned"] >= 2:
        return "contradicts"
    return "inconclusive"


def verdict_drqn(m):
    """hausknecht2015deep#C4: supports if lstm_learned >= 2 and history_u >= 2 and
    history_u <= 7; contradicts if (history_u >= 9 and lstm_learned >= 2) or (history_u <= 0
    and stack_learned >= 2) or (lstm_learned <= 0 and stack_learned >= 2); otherwise
    inconclusive."""
    h, lstm, stack = m["history_u"], m["lstm_learned"], m["stack_learned"]
    if lstm >= 2 and 2 <= h <= 7:
        return "supports"
    if (h >= 9 and lstm >= 2) or (h <= 0 and stack >= 2) or (lstm <= 0 and stack >= 2):
        return "contradicts"
    return "inconclusive"


VERDICTS = {"espeholt2018impala#C10": verdict_impala, "hausknecht2015deep#C4": verdict_drqn}


def criterion_text(claim):
    return VERDICTS[claim].__doc__.split(": ", 1)[1].replace("\n   ", "").replace("    ", " ")


def budget_decision(projected_min, share_min, cap_min):
    """The measure stage's rule (plan.md, "Plan changes", 2026-12-10): over the cap the user
    set (8,460 min) stops before the pilot ("blocked"); between the run's share (4,100 min)
    and the cap goes on and is reported ("over"); else "ok". Before that change the cap was
    1.5 times the share."""
    if not math.isfinite(projected_min) or projected_min > cap_min:
        return "blocked"
    return "over" if projected_min > share_min else "ok"
