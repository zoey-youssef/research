"""Training rewards built on the harness's `GameReward`, for rewards a game's ``[reward]`` table
can't express. The harness still decides what counts as a stage cleared, a life lost and a point
gained (`gtharness.rewards`); a class here only combines those counts. Torch-free: environment
processes import it."""

from __future__ import annotations

from gtharness.rewards import GameReward


class ScoreRiseReward(GameReward):
    """A reward for scoring at all, whatever the points: ``life_loss`` on a step that loses a
    life, whatever else happens in it; on any other step ``score_rise`` when points were gained,
    plus ``stage_bonus`` per stage cleared.

    It adds two terms to the harness's, both 0 on a step that loses a life: ``score_rise`` (1
    when points were gained) and ``stage_bonus`` (the stages cleared). The harness's own
    ``stage_clear`` and ``score`` keep weight 0, so they are still counted and logged, and a
    step's reward stays the weighted sum of ``info["reward_terms"]``.

    ``config`` is the game's; the weights in its ``[reward]`` table (which `GameReward` needs to
    be there) aren't used.
    """

    def __init__(self, config, *, score_rise, life_loss, stage_bonus):
        super().__init__(config)
        missing = [t for t in ("stage_clear", "life_loss", "score") if t not in self._terms]
        if missing:
            raise ValueError("the game's RAM variables can't count %s" % ", ".join(missing))
        self.weights = {"stage_clear": 0.0, "life_loss": float(life_loss), "score": 0.0, "score_rise": float(score_rise), "stage_bonus": float(stage_bonus)}

    def terms(self, previous, current):
        """The harness's counts over the step, then ``score_rise`` and ``stage_bonus``."""
        t = super().terms(previous, current)
        alive = not t["life_loss"]
        return {**t, "score_rise": int(alive and t["score"] > 0), "stage_bonus": t["stage_clear"] if alive else 0}

    def __repr__(self):
        return "ScoreRiseReward(%s)" % self.weights
