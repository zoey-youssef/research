"""The gate before the card takes a live pause test that somebody put off, and nothing less. From 2026-12-27-gunhed-longer's checks/check_longer.py."""

import os
import tempfile

KIND = "planted fault"
WHAT = "the gate before the card takes a live pause test that somebody put off, says that it hasn't passed and keeps who and when for the records, never the words; without who, when, words or what was seen it is refused, as is a made-up test that was put off, is of other code or wasn't on the card"


def put_off():
    """The gate before the card: a live check that somebody put off lets the runs begin and says so; one without who, when, words or what was seen doesn't, nor one that isn't there, nor a made-up check that
    was put off or is of other code."""
    import contextlib
    import io

    from boss import pausing, progress, records, stage

    off = {"by": "somebody", "when": "a day", "words": "later", "seen": "half of it"}
    good, late = {"passed": True, "device": "cuda", "inputs": "this"}, {"passed": False, "watcher": "live", "put_off": off}
    with tempfile.TemporaryDirectory() as folder:
        def gate(made_up, live):
            for watcher, x in (("made-up", made_up), ("live", live)):
                path = os.path.join(folder, pausing.OUT % watcher)
                if os.path.exists(path):
                    os.remove(path)
                if x is not None:
                    progress.write_json(path, x)
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                try:
                    return stage.pauses(folder, "this"), said.getvalue()
                except SystemExit as e:
                    assert "nothing may go to the card yet" in str(e), e
                    return None, said.getvalue()

        got, said = gate(good, late)
        assert got == {"passed": False, "put_off": {"by": "somebody", "when": "a day"}} and "HASN'T PASSED" in said and "somebody" in said and "a day" in said and "later" not in said and "half of it" not in said and not records.private(got) and records.private({"speed": [late]}) == ["/speed/0/put_off/words", "/speed/0/put_off/seen"], (got, said)
        assert gate(good, {**good, "inputs": "other"}) == ({"passed": True}, "")
        bad = [None, {}, {"passed": False}, {**late, "put_off": None}, {**late, "put_off": {}}, {**late, "put_off": "Zoey"}, {**late, "watcher": "made-up"}, {k: v for k, v in late.items() if k != "passed"}]
        bad += [{**late, "put_off": {**off, k: v}} for k in off for v in ("", " ", None)]
        assert [gate(good, x) for x in bad] == [(None, "")] * len(bad)
        for x in (None, late, {**late, "watcher": "made-up"}, {**late, "device": "cuda", "inputs": "this"}, {**good, "inputs": "other"}, {**good, "device": "cpu"}):
            assert gate(x, late) == (None, "") and gate(x, good) == (None, ""), x


def run(smoke):
    put_off()
    return "a live test that was put off is taken and said; 20 others aren't"
