"""Stage A's rule (plan.md, "Stage A: may `hold` go on to training?"), fixed before the run."""

from __future__ import annotations

from scoring import rules

WEAK = "the test is too weak"
REJECTED = "rejected"
ASK = "ask"
PASSED = "passed"
PLAIN_BAR = 0.75

NEXT = {
    WEAK: "Stop, and back to the user.",
    REJECTED: "No training. Back to the user.",
    ASK: "The user decides, on the stops or fights listed below.",
    PASSED: "The user is asked whether stage B starts.",
}


def stage_a(*, rank, known_bad, stretched, plain_stretched, made_stops, rest_elsewhere, wins, wins_marked, losses, losses_marked):
    """(outcome, [why]): the first match of plan.md's table. ``rank``: the ranking rule's outcome for
    the candidate; ``known_bad``: {reward known to be bad: its outcome there}. If none of them is rejected, A1 is
    no information, and plan.md stops there ("If that run reports its rule as too weak, this one
    stops"), though its table has no line for it. A share without a single pair is None: it can't pass, and it rejects nothing."""
    why = []
    if plain_stretched is not None and plain_stretched >= PLAIN_BAR:
        why.append("A2: the version without a limit has %.3f, not under %.2f" % (plain_stretched, PLAIN_BAR))
    if rules.too_weak(known_bad, tuple(known_bad)):
        why.append("A1: the ranking rule rejects none of the rewards known to be bad")
    if why:
        return WEAK, why
    if rank in (rules.WRONG, rules.DELAY, rules.BLIND):
        why.append("A1: %s" % rank)
    if stretched is not None and stretched < 1:
        why.append("A2: %.3f, not 1" % stretched)
    if why:
        return REJECTED, why
    if rank != rules.PASSED:
        why.append("A1: %s" % rank)
    if stretched is None or plain_stretched is None:
        why.append("A2: no pair of a win and a loss")
    if made_stops:
        why.append("A3: %d long stops after a bomb or a lost ship" % made_stops)
    if rest_elsewhere:
        why.append("A4: the rest was paid %d times away from a stage clear" % rest_elsewhere)
    if wins_marked < wins or losses_marked or not wins or not losses:
        why.append("A5: %d of %d wins and %d of %d losses have the kill's points" % (wins_marked, wins, losses_marked, losses))
    return (ASK, why) if why else (PASSED, [])
