"""plan.md's "Success criteria" as pure functions of an evaluation's summary
(`gthrl.evaluate.summarize`), and random play's means. Standard library only; check_rule tests
the rule."""

from __future__ import annotations

import statistics

FRAMES_BAR = 8876
SCORE_BAR = 41692
PAST_STAGE1_BAR = 0.1
"""plan.md's numbers: twice random play's frames and score (4,438 and 20,846), and a stage
cleared in 3 of 30 games."""

RULE = "learned: frames_mean >= 8,876 and score_mean >= 41,692; progressing: not learned, and frames_mean >= 8,876 or past_stage1_rate >= 0.1; stalled: otherwise"
FOLLOWS = {
    "learned": "Propose the next step from this checkpoint: first-loop's other arms, or training on",
    "progressing": "Propose a longer continuation, with a new learning-rate schedule and a budget of its own",
    "stalled": "Stop training this setup; rethink the reward and the update size first",
}


def outcome(summary):
    """plan.md's rule on the final evaluation's summary, first match wins."""
    frames, score, past = float(summary["frames_mean"]), float(summary["score_mean"]), float(summary["past_stage1_rate"])
    if frames >= FRAMES_BAR and score >= SCORE_BAR:
        return "learned"
    if frames >= FRAMES_BAR or past >= PAST_STAGE1_BAR:
        return "progressing"
    return "stalled"


def random_stats(games):
    """``random_frames_mean``, ``random_score_mean`` and the score's sample standard deviation
    over the random policy's games (first-loop's function: the start check compares them)."""
    scores = [float(g["score"]) for g in games]
    return {
        "random_frames_mean": statistics.fmean(float(g["frames"]) for g in games),
        "random_score_mean": statistics.fmean(scores),
        "random_score_sd": statistics.stdev(scores) if len(scores) > 1 else 0.0,
        "games": len(games),
    }
