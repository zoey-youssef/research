"""plan.md's "Success criteria" as a pure function of the final evaluation's summary
(`gthrl.evaluate.summarize`). Standard library only; check_rule tests it."""

from __future__ import annotations

PAST_STAGE1_BAR = 0.05
SCORE_BAR = 26_058
FRAMES_BAR = 4_438
DROP_SCORE = 20_846
DROP_FRAMES = 3_994
"""plan.md's numbers, from random play's 100 games (score 20,846, frames 4,438): 1.25 times its
score, its frames, its score, and 90% of its frames."""

RULE = "carry: past_stage1_rate >= 0.05, or score_mean >= 26,058 and frames_mean >= 4,438; drop: score_mean < 20,846 or frames_mean < 3,994; unclear: otherwise"
FOLLOWS = {
    "carry": "Propose the 2x2 with this reward",
    "drop": "Don't use this reward; rethink it with the user",
    "unclear": "The user decides. The suggestion is to train this run on to 10M (about 3.7 h more)",
}


def outcome(summary):
    """plan.md's rule, first match wins."""
    frames, score, past = float(summary["frames_mean"]), float(summary["score_mean"]), float(summary["past_stage1_rate"])
    if past >= PAST_STAGE1_BAR or (score >= SCORE_BAR and frames >= FRAMES_BAR):
        return "carry"
    if score < DROP_SCORE or frames < DROP_FRAMES:
        return "drop"
    return "unclear"
