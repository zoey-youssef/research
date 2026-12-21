from bosshealth.rule import outcome, usable
from gunbird import BARS

KIND = "table"
WHAT = "each row of plan.md's two rules, and the values either side of each bar"

MET = {"kills_sooner": 13, "falls_without_shots": 0.02, "falls_with_shots": 0.5, "wins_emptied": 7, "losses_not_emptied": 3, "leaving_counted": 0}
JUST_UNDER = {"kills_sooner": (12, "not found"), "falls_without_shots": (0.0201, "not found"), "falls_with_shots": (0.4999, "partly"), "wins_emptied": (6, "partly"), "losses_not_emptied": (2, "partly"), "leaving_counted": (1, "partly")}
SEEN = {"pixel_rate_without_shots": 0.2, "pixel_losses_below": 3, "pixel_longest_flat_s": 15.0}
SEEN_UNDER = {"pixel_rate_without_shots": 0.201, "pixel_losses_below": 2, "pixel_longest_flat_s": 15.1}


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
    return "%d cases" % n
