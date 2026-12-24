"""plan.md, "Success criteria": whether an arm works, what its bomb presses say, whether the two changes are coupled, and the look at 1M
steps. On whole numbers of games, so that no boundary depends on rounding."""

from __future__ import annotations

from fractions import Fraction

from . import settings

WORKS, UNSETTLED, NOT_SHOWN = "works", "not settled", "not shown"
HELP, LOSSES, HINDER, UNSEEN, UNSAID = "they help each other", "the losses don't add up", "they get in each other's way", "no coupling was seen", "can't be said"
STOPPED_USING, STAYED_RARE, CLIMBED = "stopped using it", "stayed rare", "climbed back"

MEANING = {
    (True, False, False): "Practice was in the wrong place, and the bomb change costs more than it gives. Keep `whole`.",
    (False, True, False): "The constant pressing was the obstacle, and the whole fight spreads practice too thin. Keep `bomb`.",
    (False, False, True): "Neither change is enough alone. Keep `both`, a second seed first.",
    (True, False, True): "Practice was the obstacle. Keep the one of the two with the higher reach.",
    (False, True, True): "The constant pressing was the obstacle. Keep the one of the two with the higher reach.",
    (True, True, False): "Each works and the two together don't: a second seed before believing it.",
    (True, True, True): "Either change is enough. Keep the arm with the higher reach.",
    (False, False, False): "Not shown at 2M steps. The runs may train on once, to 4M. If they still miss, the next step is a teacher from recorded wins.",
}
"""{(`whole` works, `bomb` works, `both` works): plan.md's words}."""


def reach_bar(run, start, stored):
    """Whether an agent reaches the last form often enough. Each argument: (games that reached it, games)."""
    return Fraction(*run) - max(Fraction(*start), Fraction(*stored)) >= Fraction(*settings.REACH_BY)


def presses(pressed, steps):
    """What became of the presses, from how many of an agent's steps in the fight had the bomb pressed."""
    share = Fraction(pressed, steps) if steps else Fraction(0)
    return STOPPED_USING if share < Fraction(*settings.LEAST_PRESSES) else CLIMBED if share >= Fraction(*settings.CLIMBED) else STAYED_RARE


def agent(arm, name, *, reach, start, stored, kills, pressed, steps, stopped):
    """One trained agent against the bars: {"reach", "kills", "presses" (a bomb arm's, else None), "passes"}. ``stopped``: why the look at 1M steps ended it, or None."""
    out = {"reach": reach_bar(reach, start, stored), "kills": kills >= settings.LEAST_KILLS[name], "presses": presses(pressed, steps) if settings.ARMS[arm].bomb else None}
    return {**out, "passes": out["reach"] and out["kills"] and out["presses"] != STOPPED_USING and not stopped}


def arm(passes):
    """An arm's result from its two agents' passes."""
    return WORKS if len(passes) == 2 and all(passes) else UNSETTLED if any(passes) else NOT_SHOWN


def keep(arms, reached):
    """The arm that the next test builds on: of those that work the one with the higher reach over both agents, a tie to the first; None if none works.
    ``arms``: {arm: its result}, the simpler first; ``reached``: {arm: [(reached, games) per agent]}."""
    good = [a for a, r in arms.items() if r == WORKS]
    return max(good, key=lambda a: sum(Fraction(*x) for x in reached[a])) if good else None


def coupled(shares, stopped=False):
    """(the result, [each agent's difference]). ``shares``: per agent {arm: (reached, games)} of all four cells. ``stopped``: a run in them ended at 1M steps.

    A difference above 0 is help only where `both` is the best of an agent's four cells. Otherwise two harms that overlap would look like it."""
    x = settings
    each = [(Fraction(*s[x.BOTH]) - Fraction(*s[x.WHOLE])) - (Fraction(*s[x.BOMB]) - Fraction(*s[x.NEITHER])) for s in shares]
    mean, bar = sum(each) / len(each), Fraction(*x.COUPLED_BY)
    best = all(Fraction(*s[x.BOTH]) > max(Fraction(*s[a]) for a in (x.NEITHER, x.WHOLE, x.BOMB)) for s in shares)
    if stopped:
        return UNSAID, each
    return (HELP if best else LOSSES) if min(each) > 0 and mean >= bar else HINDER if max(each) < 0 and mean <= -bar else UNSEEN, each


def early(arm, episodes, rows, scale):
    """Why a run of the second pair stops at `Scale.early_at`, or None. ``episodes`` and ``rows``: its logs up to there."""
    if settings.ARMS[arm].whole:
        low, high = (round(10 * s) for s in settings.NEAR_S)
        near = [e["terms"]["first_kill"] for e in episodes if e["terms"].get("late") and low <= e["terms"]["late_ds"] <= high and e["global_step"] > scale.early_kills_from]
        if len(near) >= settings.EARLY_LEAST and Fraction(sum(near), len(near)) < Fraction(*settings.EARLY_KILLS):
            return "%d kills in %d practice games begun %g to %g s before the clear" % (sum(near), len(near), *settings.NEAR_S)
    if settings.ARMS[arm].bomb:
        shares = [r["bomb_share"] for r in rows if r["global_step"] > scale.early_presses_from]
        if shares and sum(shares) / len(shares) < Fraction(*settings.LEAST_PRESSES):
            return "the bomb was pressed on %.2f%% of steps" % (100 * sum(shares) / len(shares))
    return None
