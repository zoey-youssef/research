"""plan.md, "The imitation set": the recordings, the warm-up rule, the held-out pair and the exported set's hash."""

import copy
import json
import os
import re
import tempfile

KIND = "assertion"
WHAT = "the recordings kept and left out are those of plan.md's table, session by session; the warm-up rule, applied to each attempt's opening, leaves out what the table says it does; the held-out pair is the last two; a set with a recording more, fewer, not exported or in another order, or whose manifest has another hash, is refused before anything trains"


def table(path):
    """{session: (kept, left out)} of plan.md's table, as the numbers in the file names."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    rows = text[text.index("| Session | Kept, in order | Left out |") :].split("\n\n")[0].splitlines()[2:]
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    return {c[0]: ([n for n in c[1].split(", ")], re.findall(r"\b\d{4,5}\b", c[2])) for c in cells}


def run(smoke):
    import demo_set
    import progress

    number = lambda r: r.rsplit("-", 1)[1]  # noqa: E731
    plan = table(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plan.md"))
    ours = {s: ([number(r) for r in rs if r not in demo_set.LEFT_OUT], sorted(number(r) for r in rs if r in demo_set.LEFT_OUT)) for s, rs in demo_set.SESSIONS.items()}
    assert ours == {s: (k, sorted(o)) for s, (k, o) in plan.items()}, (ours, plan)
    kept = demo_set.kept()
    every = [r for rs in demo_set.SESSIONS.values() for r in rs]
    assert len(kept) == 16 and every == sorted(every) and set(demo_set.LEFT_OUT) <= set(every)
    assert demo_set.warm_up() == [r for r, why in demo_set.LEFT_OUT.items() if why == "before the warm-up"], demo_set.warm_up()
    for r, end in zip(kept[-2:], (demo_set.HELD_OUT["pick"], demo_set.HELD_OUT["judge"])):
        assert [x for x in kept if demo_set.rec_id(x).endswith(end)] == [r], (r, end)
    assert re.fullmatch("[0-9a-f]{64}", demo_set.SHA256), demo_set.SHA256

    good = {"recordings": [{"id": demo_set.rec_id(r), "exported": True, "reason": None, "seconds": 1.0, "steps": 1} for r in kept]}
    record = demo_set.record(good)
    assert len(record["kept"]) == 16 and len(record["left_out"]) == len(every) - 16 and record["held_out"]["judge"].endswith("-5263-0000")
    bad = [copy.deepcopy(good) for _ in range(4)]
    bad[0]["recordings"].pop()
    bad[1]["recordings"].append(dict(good["recordings"][0], id=demo_set.rec_id("20261218T015824Z-4803")))
    bad[2]["recordings"][3].update(exported=False, reason="x")
    bad[3]["recordings"].reverse()
    with tempfile.TemporaryDirectory() as tmp:
        def refused(manifest, sha=None):
            path = os.path.join(tmp, "manifest.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(manifest, f)
            try:
                demo_set.verify(tmp, sha or progress.sha256(path))
            except ValueError:
                return True
            return False

        assert not refused(good) and all(refused(m) for m in bad) and refused(good, "0" * 64)
    return "16 recordings kept and %d left out as in plan.md; 5 wrong sets refused" % (len(every) - 16)
