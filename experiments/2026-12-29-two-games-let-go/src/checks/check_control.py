"""A run of one game gives in this code what it gives in the code that trained the agents of that game alone (`beside.py`), on the made-up games."""

import json
import os
import tempfile

KIND = "reference, planted fault"
WHAT = "whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; and one network on two games, with teachers of weight 0, against the untaught build, which a weight of 0.001 is told from; and with a pull that falls to a floor of 0 against the stored taught build, which this plan's floor equals up to where the line reaches it, and not after; and with the pull kept, from one and the same saved state, against the code whose stored states this experiment goes on from, which the slow fall equals up to its first iteration, and not after"


def run(smoke):
    from boss import look, teaching

    said, n = [], 4 if smoke else 12
    for game, code in (("toy", look.HABIT), ("toy-back", look.COLOR)):
        ours, theirs = look.beside({"game": game, "seeds": [0, 1], "most": 600, "iterations": n}, "train", src=(look.SRC, code))
        found = look.differs(ours, theirs)
        assert not found, (game, found[:5])
        assert all(len(x["training"]["rows"]) == n and any(g["over"] for g in x["games"]) for x in theirs.values()), {k: len(x["training"]["rows"]) for k, x in theirs.items()}
        said.append("%s: %d games and %d iterations without a difference" % (game, sum(len(x["games"]) for x in theirs.values()), sum(len(x["training"]["rows"]) for x in theirs.values())))
    # The untaught pair's code, and this one with teachers at weight 0.
    spec = {"games": ["toy", "toy-back"], "iterations": n, "weights": {look.SRC: 0.0, look.UNTAUGHT: None}}
    zero, untaught = look.beside(spec, "together", src=(look.SRC, look.UNTAUGHT))
    found = look.differs(zero, untaught)
    assert not found and all(len(x["rows"]) == n for x in untaught.values()), found[:5]
    pulled = look.beside({**spec, "weights": {look.SRC: 1e-3}}, "together", src=(look.SRC,))[0]
    assert all(pulled[arm]["weights"] != untaught[arm]["weights"] for arm in untaught), "teachers with a small weight change nothing: the comparison is blind to them"
    said.append("two games at weight 0: %d iterations without a difference from the untaught build" % sum(len(x["rows"]) for x in untaught.values()))
    # The stored taught build, over the end of its pull. The line is at 1, 2/3, 1/3 and 0 in the first four iterations: a floor of a quarter changes the fourth and nothing before it.
    spec = {**spec, "weights": {look.SRC: 1.0, look.TAUGHT: 1.0}, "fade": 3 * 64}
    none, was = look.beside({**spec, "floor": 0.0}, "together", src=(look.SRC, look.TAUGHT))
    found = look.differs(none, was)
    assert not found and all([r["each"][0]["pull_weight"] for r in x["rows"][:4]] == [1.0, 1 - 1 / 3, 1 - 2 / 3, 0.0] for x in was.values()), (found[:5], [[r["each"][0]["pull_weight"] for r in x["rows"]] for x in was.values()])
    stays = look.beside({**spec, "floor": teaching.FLOOR}, "together", src=(look.SRC,))[0]
    for arm, x in stays.items():
        assert not look.differs(x["rows"][:3], was[arm]["rows"][:3]), "%s: the floor changes something before the line reaches it" % arm
        assert look.differs(x["rows"][3], was[arm]["rows"][3]) and x["weights"] != was[arm]["weights"], "%s: the comparison is blind to the floor" % arm
    said.append("a pull with a floor of 0: %d iterations without a difference from the stored taught build; with a quarter, none before the line reaches it" % sum(len(x["rows"]) for x in was.values()))
    # From one saved state on, with the pull at its floor: the code that made the stored states and this one; then the same state with the slow fall, which begins after the 6th iteration.
    with tempfile.TemporaryDirectory() as tmp:
        spec = {"games": spec["games"], "weights": {look.SRC: 1.0, look.STAYS: 1.0}, "fade": 2 * 64, "floor": teaching.FLOOR, "every": 2}
        look.beside({**spec, "iterations": 4, "keep": [4, os.path.join(tmp, "%s.pt")]}, "together", src=(look.STAYS,))
        on = {**spec, "iterations": 4 + n, "load": os.path.join(tmp, "%s.pt")}
        kept, was = look.beside(on, "together", src=(look.SRC, look.STAYS))
        found = look.differs(kept, was)
        assert not found and all([r["iteration"] for r in x["rows"]] == list(range(5, 5 + n)) and {r["each"][0]["pull_weight"] for r in x["rows"]} == {0.25} for x in was.values()), found[:5]
        goes = look.beside({**on, "ends": [6 * 64, (4 + n) * 64 - 64]}, "together", src=(look.SRC,))[0]
        for arm, x in goes.items():
            assert not look.differs(x["rows"][:3], was[arm]["rows"][:3]) and x["rows"][-1]["each"][0]["pull_weight"] == 0, "%s: the slow fall changes something before it begins, or doesn't end" % arm
            assert look.differs(x["rows"][3], was[arm]["rows"][3]) and x["weights"] != was[arm]["weights"], "%s: the comparison is blind to the slow fall" % arm
            assert "teacher_distance" in x["rows"][1]["each"][0] and x["rows"][-1]["each"][0]["pull_distance"] is None and x["rows"][-1]["each"][0]["teacher_distance"] > 0, "%s: no distance is logged at weight 0" % arm
    said.append("on from one saved state with the pull kept: %d iterations without a difference from the code of the stored states; the slow fall, none before it begins" % sum(len(x["rows"]) for x in was.values()))
    # A comparison that can't fail shows nothing.
    wrong = json.loads(json.dumps(ours))
    wrong["two"]["training"]["rows"][2]["v_loss"] += 1e-12
    wrong["four"]["games"][0]["counts"]["scroll"] += 1
    del wrong["four"]["training"]["weights"]
    assert len(look.differs(wrong, theirs)) == 3, look.differs(wrong, theirs)
    return "; ".join(said)
