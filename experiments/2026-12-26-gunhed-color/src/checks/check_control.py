"""The control's settings give in this code what they give in the code of power-habit (`beside.py`), on the made-up game."""

import json

KIND = "reference, planted fault"
WHAT = "whole random games and a short training of both frame rates, by this code and by theirs: the same pictures, pay, counts, losses and weights, bit for bit"


def run(smoke):
    from boss import look

    ours, theirs = look.beside({"game": "toy", "seeds": [0, 1], "most": 600, "iterations": 4 if smoke else 12}, "train")
    found = look.differs(ours, theirs)
    assert not found, found[:5]
    assert all(len(x["training"]["rows"]) == (4 if smoke else 12) and any(g["over"] for g in x["games"]) for x in theirs.values()), {k: len(x["training"]["rows"]) for k, x in theirs.items()}
    # A comparison that can't fail shows nothing.
    wrong = json.loads(json.dumps(ours))
    wrong["two"]["training"]["rows"][2]["v_loss"] += 1e-12
    wrong["four"]["games"][0]["counts"]["scroll"] += 1
    del wrong["four"]["training"]["weights"]
    assert len(look.differs(wrong, theirs)) == 3, look.differs(wrong, theirs)
    return "%d games and %d iterations without a difference" % (sum(len(x["games"]) for x in theirs.values()), sum(len(x["training"]["rows"]) for x in theirs.values()))
