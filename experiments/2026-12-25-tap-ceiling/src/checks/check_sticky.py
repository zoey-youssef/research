KIND, WHAT = "statistics", "stickiness keeps the button of the frame before at the rate it should, changes the presses, and an arm without it is left alone"


def run(smoke):
    import firing
    import numpy as np

    n = 40_000
    out = []
    for every, turn in ((4, 1), (1, 1)):
        wanted = np.repeat(np.arange(n // every) // turn % 2 == 0, every).astype(np.int8)
        seen = firing.stick(wanted, np.random.default_rng(5))
        before = np.concatenate([[0], seen[:-1]])
        differs = wanted != before
        kept = float((seen[differs] == before[differs]).mean())
        if abs(kept - firing.STICKY) > 0.02 or (seen[~differs] != wanted[~differs]).any():
            raise ValueError("a change is held back in %.3f of the frames, not %.2f" % (kept, firing.STICKY))
        if firing.rises(seen) >= firing.rises(wanted):
            raise ValueError("stickiness loses no press")
        out.append("%d frames a decision: a change held back in %.3f, presses %d of %d" % (every, kept, firing.rises(seen), firing.rises(wanted)))
    a, b = (firing.make(arm, 0, 0, {}) for arm in ("turns15", "turns15-clean"))
    if (a["chosen"] != b["chosen"]).any() or (a["shots"] == b["shots"]).all() or (b["shots"] != np.repeat(b["chosen"], b["every"])).any():
        raise ValueError("the arms with and without stickiness are wrong")
    return "; ".join(out)
