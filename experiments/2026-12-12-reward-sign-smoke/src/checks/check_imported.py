"""The continuation's checks of the code this run imports from it (`shared`), run as they are:
its action mask, protocol, overlapped rollout and evaluator. They import `games`, `evaljob` and
`progress`, so they check this experiment's versions of those."""

import importlib
import os

import shared

KIND = "the continuation's checks"
NAMES = ("check_actions", "check_protocol", "check_overlap", "check_evaluator")
WHAT = "its %s, run on this experiment's games.py, evaljob.py and progress.py" % ", ".join(NAMES)


def run(smoke):
    import evaljob
    import games
    import pipeline
    import progress

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for m, d in ((games, here), (evaljob, here), (progress, here), (pipeline, shared.SRC)):
        assert os.path.samefile(os.path.dirname(m.__file__), d), "%s comes from %s" % (m.__name__, m.__file__)
    out = []
    for name in NAMES:
        mod = importlib.import_module("checks." + name)
        assert os.path.samefile(os.path.dirname(mod.__file__), os.path.join(shared.SRC, "checks")), mod.__file__
        out.append("%s: %s" % (name, mod.run(smoke=smoke)))
    return "; ".join(out)
