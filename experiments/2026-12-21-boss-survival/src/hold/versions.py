"""The rewards stage A scores (plan.md, "Stage A: steps", 2) as weights on what each step counts."""

from __future__ import annotations

from scoring import candidates

from . import reward, stops

HOLDS = {
    "hold": {}, "hold-60": {"limit_s": 60.0}, "hold-180": {"limit_s": 180.0}, "hold-half": {}, "hold-quarter": {},
    "hold-norest": {"rest": False}, "hold-plain": {"limit_s": None, "rest": False},
}
RATES = {"hold-half": 0.5, "hold-quarter": 0.25}
CONTROL, CANDIDATE, PLAIN = candidates.BASE, "hold+scored", "hold-plain"
WITHOUT = "hold"
"""The candidate without its pay for scoring steps."""
OTHER_ARM = "out+scored"
"""The reward of stage B's arm without `hold`."""
SMALL = "hold+scored-0.001"
SCORED = "scored-steps"
"""The count of the scoring steps that are paid."""


def make(name, fps):
    return reward.Hold.of(fps, **HOLDS[name])


def weights():
    """{version: {count: weight}}, in the plan's order."""
    old = candidates.weights()
    holds = {}
    for name in HOLDS:
        rate = RATES.get(name, 1.0) / reward.UNIT
        holds[name] = {**old[CONTROL], name + ":still": rate, **({name + ":rest": rate} if make(name, 60.0).rest else {})}
    first = {
        CANDIDATE: {**holds["hold"], SCORED: reward.SCORED}, "hold": holds["hold"], SMALL: {**holds["hold"], SCORED: 0.001}, OTHER_ARM: {**old[CONTROL], SCORED: reward.SCORED}, CONTROL: old[CONTROL],
    }
    return {**first, **holds, **{n: old[n] for n in candidates.KNOWN_BAD}}


def counts(table, credit, clocks, fps):
    """`candidates.counts`, every version's paid frames, and the scoring steps that are paid."""
    out = candidates.counts(table, credit, clocks)
    for name in HOLDS:
        out[name + ":still"], out[name + ":rest"], scored, _ = stops.pay(table, credit, clocks, make(name, fps), fps)
        if name == "hold":  # a version's limit moves no stop, so they are the same for all
            out[SCORED] = scored
    return out
