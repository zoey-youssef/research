from bosshealth.rule import outcome, usable
from extras import repeatable
from gunhed import BARS

KIND = "table"
WHAT = "each row of plan.md's three rules, and the values either side of each bar"

MET = {"kills_sooner": 13, "falls_without_shots": 0.02, "falls_with_shots": 0.5, "wins_emptied": 7, "losses_not_emptied": 8, "leaving_counted": 0}
JUST_UNDER = {"kills_sooner": (12, "not found"), "falls_without_shots": (0.0201, "not found"), "falls_with_shots": (0.4999, "partly"), "wins_emptied": (6, "partly"), "losses_not_emptied": (7, "partly"), "leaving_counted": (1, "partly")}
SEEN = {"pixel_rate_without_shots": 0.2, "pixel_losses_below": 8, "pixel_longest_flat_s": 15.0}
SEEN_UNDER = {"pixel_rate_without_shots": 0.201, "pixel_losses_below": 7, "pixel_longest_flat_s": 15.1}
REPEATABLE = {("found", False): "repeatable as it is", ("found", True): "repeatable with work", ("partly", False): "repeatable with work", ("partly", True): "repeatable with work", ("not found", False): "not shown", ("not found", True): "not shown"}


def run(smoke):
    bars, n = BARS, 0

    def expect(got, want, what):
        nonlocal n
        n += 1
        if got != want:
            raise AssertionError("%s: %r, not %r" % (what, got, want))

    expect(outcome(None, bars), "not found", "no readout")
    expect(outcome(MET, bars), "found", "all at the bar")
    for k, (v, want) in JUST_UNDER.items():
        expect(outcome({**MET, k: v}, bars), want, k)
        for other in JUST_UNDER:
            worst = "not found" if "not found" in (want, JUST_UNDER[other][1]) else "partly"
            expect(outcome({**MET, k: v, other: JUST_UNDER[other][0]}, bars), worst, "%s and %s" % (k, other))
    expect(outcome({**MET, "falls_without_shots": None, "falls_with_shots": None}, bars), "not found", "no windows")
    expect(usable(SEEN, bars), True, "picture, all at the bar")
    for k, v in SEEN_UNDER.items():
        expect(usable({**SEEN, k: v}, bars), False, k)
    expect(usable({**SEEN, "pixel_rate_without_shots": None}, bars), False, "picture, no rise")
    for (found, added), want in REPEATABLE.items():
        expect(repeatable(found, ("something",) if added else ()), want, "%s, added %s" % (found, added))
    return "%d cases" % n
