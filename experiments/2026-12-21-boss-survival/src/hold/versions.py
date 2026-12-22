"""The rewards stage A scores (plan.md, "Stage A: steps", 2) as weights on what each step counts."""

from __future__ import annotations

from scoring import candidates

from . import reward, stops

HOLDS = {
    "hold": {}, "hold-60": {"limit_s": 60.0}, "hold-180": {"limit_s": 180.0}, "hold-half": {}, "hold-quarter": {},
    "hold-norest": {"rest": False}, "hold-plain": {"limit_s": None, "rest": False},
}
RATES = {"hold-half": 0.5, "hold-quarter": 0.25}
CONTROL, CANDIDATE, PLAIN = candidates.BASE, "hold", "hold-plain"


def make(name, fps):
    return reward.Hold.of(fps, **HOLDS[name])


def weights():
    """{version: {count: weight}}, in the plan's order."""
    old = candidates.weights()
    out = {CONTROL: old[CONTROL]}
    for name in HOLDS:
        rate = RATES.get(name, 1.0) / reward.UNIT
        out[name] = {**old[CONTROL], name + ":still": rate, **({name + ":rest": rate} if make(name, 60.0).rest else {})}
    return {**out, **{n: old[n] for n in candidates.KNOWN_BAD}}


def counts(table, credit, clocks, fps):
    """`candidates.counts`, and every version's paid frames."""
    out = candidates.counts(table, credit, clocks)
    for name in HOLDS:
        out[name + ":still"], out[name + ":rest"], _ = stops.pay(table, credit, clocks, make(name, fps), fps)
    return out
