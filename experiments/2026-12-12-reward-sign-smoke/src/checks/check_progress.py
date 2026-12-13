"""Copied from 2026-12-12-first-loop-continue, with this reward's terms.

Progress-page writes are best-effort (review 1, M4), and reward-term shares read the
per-game counts `Trainer` logs (review 1, M1)."""

import os
import tempfile

import progress

KIND = "assertion"
WHAT = "a rename that keeps failing (as Windows does onto a file another process has open) is logged and skipped, a transient one retried; state writes still raise; the shares come from {game: {term: count}} rows"


def run(smoke):
    lines = []
    real, waits = progress._replace, progress.REPLACE_TRIES
    progress.REPLACE_TRIES = (0.0, 0.0)
    try:
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "progress", "status.json")
            fails = [10]

            def flaky(a, b):
                if fails[0]:
                    fails[0] -= 1
                    raise PermissionError(13, "in use", b)
                return real(a, b)

            progress._replace = flaky
            assert progress.publish_json(p, {"a": 1}, lines.append) is False
            assert not os.path.exists(p) and not os.path.exists(p + ".tmp")
            assert any("skipped writing" in m for m in lines), lines
            fails[0] = 1
            assert progress.publish_json(p, {"a": 2}, lines.append) is True
            assert os.path.exists(p)
            fails[0] = 10
            try:
                progress.write_json(os.path.join(d, "gate.json"), {})
            except PermissionError:
                pass
            else:
                raise AssertionError("a state write swallowed its error")
    finally:
        progress._replace, progress.REPLACE_TRIES = real, waits
    rows = [{"reward_terms": {"0": {"stage_clear": 0, "life_loss": 2, "score": 50_000, "score_rise": 5, "stage_bonus": 0}}}, {"reward_terms": {"0": {"life_loss": 1}}}]
    w = {"stage_clear": 0.0, "life_loss": -1.0, "score": 0.0, "score_rise": 1.0, "stage_bonus": 1.0}
    terms, shares = progress.weighted_terms(rows, w)
    assert terms["stage_clear"] == 0.0 and terms["life_loss"] == -3.0 and terms["score"] == 0.0 and terms["score_rise"] == 5.0, terms
    assert abs(shares["life_loss"] - 3 / 8) < 1e-12 and shares["score"] == 0.0, shares
    old = {"stage_clear": 1.0, "life_loss": -1.0, "score": 0.00001}  # the pilot's log and weights
    assert abs(progress.weighted_terms([{"reward_terms": {"0": {"life_loss": 3, "score": 50_000}}}], old)[1]["life_loss"] - 3 / 3.5) < 1e-12
    assert progress.weighted_terms([{}], w)[1] == {t: None for t in progress.TERMS}
    return "persistent and transient rename failures, a strict state write, nested reward terms"
