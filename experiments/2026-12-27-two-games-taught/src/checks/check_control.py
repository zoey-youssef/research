"""A run of one game gives in this code what it gives in the code that trained the agents of that game alone (`beside.py`), on the made-up games."""

import json

KIND = "reference, planted fault"
WHAT = "whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; and one network on two games, with teachers of weight 0, against the untaught build, which a weight of 0.001 is told from"


def run(smoke):
    from boss import look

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
    # A comparison that can't fail shows nothing.
    wrong = json.loads(json.dumps(ours))
    wrong["two"]["training"]["rows"][2]["v_loss"] += 1e-12
    wrong["four"]["games"][0]["counts"]["scroll"] += 1
    del wrong["four"]["training"]["weights"]
    assert len(look.differs(wrong, theirs)) == 3, look.differs(wrong, theirs)
    return "; ".join(said)
