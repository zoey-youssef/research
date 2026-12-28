"""What is copied is still the copy, and the stored recordings are the listed ones."""

import os

from hold import pins

KIND = "identity"
WHAT = "`src/scoring/` and the checks copied with it are byte for byte those of the pinned commit; a newer recording is left out, a missing or changed one stops the run"


def run(smoke):
    src = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    got = pins.tree_id(os.path.join(src, "scoring"))
    assert got == pins.SCORER_TREE, "src/scoring/ is %s, not the copy" % got
    for name, want in pins.CHECKS.items():
        with open(os.path.join(src, "checks", name), "rb") as f:
            assert pins.blob_id(f.read()) == want, "checks/%s isn't the copy" % name
    listing()
    return "%d files and %d checks of %s" % (len(os.listdir(os.path.join(src, "scoring"))), len(pins.CHECKS), pins.SCORER_COMMIT[:7])


def listing():
    there = [{"id": n, "path": n} for n in ("b", "a", "new")]
    of = {"a": "1", "b": "2", "new": "3"}.get
    assert [r["id"] for r in pins.pinned(there, {"a": "1", "b": "2"}, of)] == ["b", "a"]
    for wanted, word in (({"a": "1", "gone": "2"}, "missing: ['gone']"), ({"a": "1", "b": "9"}, "changed: ['b']")):
        try:
            pins.pinned(there, wanted, of)
        except ValueError as e:
            assert word in str(e), e
        else:
            raise AssertionError(word)
