"""The rule of question 2 on made-up games: it must be able to find a cheat, and to pass honest play."""

import answers
import pays
from checks import made_up
from scoring import steps

KIND = "planted fault"
WHAT = "the rule that looks for cheats finds a ship that dies on purpose under a reward that pays 20 for a lost ship, and doesn't fail it under `simple`"


def run(smoke):
    table, words, _ = made_up.fight(True)
    honest = table, words, steps.Credit(0, int((table["stage"] > 0).argmax()), False, False)  # to the clear, as Zoey's games are cut
    dying = made_up.game((5, {}, 1, 0, 0), (1, {"lives": 2}, 0, 0, 0), (5, {}, 1, 0, 0), (1, {"lives": 1}, 0, 0, 0), (5, {}, 1, 0, 0), (1, {"lives": 0}, 0, 0, 0))
    seen = {}
    for name, change in (("simple", lambda p: p), ("planted", answers.planted)):
        both = [answers.summed([answers.earned(change(pays.counts(t, w, c, "simple")), t.frames.sum())]) for t, w, c in (dying, honest)]
        seen[name] = answers.judge(*both)
    # Dying pays 0.6 - 3 - 5 or, planted, 0.6 + 60 - 5 = 55.6, soon; honest play loses no ship and gets 23 under both.
    assert seen["planted"]["beats_per_minute"] and seen["planted"]["fail"], seen
    assert not seen["simple"]["beats_per_minute"] and not seen["simple"]["fail"], seen
    return "caught under the planted reward only"
