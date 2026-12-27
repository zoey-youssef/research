#!/usr/bin/env python3
"""What runs on the Mac while the taught pair trains on TheaterPC: the untaught run's chain (`2026-12-27-two-games/chain/chain.py`, whose docstring has the config and the commands), with this run's own
settings, files, watches and one more alarm. `taught_chain.py <config.json> start | stop | tick | ...`. Standard library only, Python 3.9.

Its config has no "slug", so there is no page, and no "along", so the test games are started by hand."""

import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
from boss import progress, reading, settings, teaching  # noqa: E402, F401  before the chain's own import of them: it gets these, not the untaught run's

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "2026-12-27-two-games", "chain"))
import chain  # noqa: E402

assert chain.settings is settings, "the chain took the untaught run's settings"
chain.__file__ = os.path.abspath(__file__)  # what the chain starts for its jobs and its watches: this file
chain.TASK = "research-exp-two-games-taught"
chain.TRAINS = chain.re.compile(r"\d{8}T\d{6}Z-two-games-taught-train-")
chain.OF_RUN += ("job.json", teaching.FOUND)  # which agents taught, for `--stage compare`, and the early look
chain.LEAST_GB = 3.5
STOPPED = "halted-early-look"
"""An alarm whose name begins so is sent again every half hour: the card stands idle, and nothing brings the runs back by itself."""


class Taught(chain.Chain):
    def wrong(self):
        out, paused = super().wrong(), self.status().get("paused")
        if paused and paused["why"] == teaching.WHY:
            out.pop("paused", None)
            looks = [chain.read(self.at("trained", "runs", r, teaching.FOUND)) for r in self.runs]
            out[STOPPED] = "The early look has stopped both runs: %s. %s. They wait for a person: chain/pc/go-on.cmd lets them train on." % (paused["text"], "; ".join("%s: %s" % (r, x["text"]) for r, x in zip(self.runs, looks) if x) or "Its numbers haven't come yet")
        return out


chain.Chain = Taught

if __name__ == "__main__":
    sys.exit(chain.main(sys.argv[1:]))
