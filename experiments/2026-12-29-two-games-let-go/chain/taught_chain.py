#!/usr/bin/env python3
"""What runs on the Mac while the pair whose pull stays trains on TheaterPC: the untaught run's chain (`2026-12-27-two-games/chain/chain.py`, whose docstring has the config and the commands), with this run's own
settings, files, watches and one more alarm. `taught_chain.py <config.json> start | stop | tick | ...`. Standard library only, Python 3.9.

- `trial <a state folder on the PC>`: before the training. It copies that folder's logs and sends the alarms in them, as those of the training would come: the speed test's folder has one, as a trainer is
  killed in it on purpose. `start` refuses until a trial has sent one; that it arrived is for a person to say.

Its config has no "slug", so there is no page, and no "along", so the test games are started by hand."""

import os
import shutil
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
from boss import control, progress, reading, settings, shared, teaching  # noqa: E402, F401  before the chain's own import of them: it gets these, not the untaught run's

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "2026-12-27-two-games", "chain"))
import chain  # noqa: E402

assert chain.settings is settings, "the chain took the untaught run's settings"
chain.__file__ = os.path.abspath(__file__)  # what the chain starts for its jobs and its watches: this file
chain.TASK = "research-exp-two-games-pull-stays"
chain.TRAINS = chain.re.compile(r"\d{8}T\d{6}Z-two-games-pull-stays-train-")
chain.OF_RUN += ("job.json", teaching.FOUND, shared.SAME)  # which agents taught, the early look, and whether the network at 10M is the stored run's
chain.LEAST_GB = 3.5
TRIAL_LASTS = 12 * 60 * chain.MIN
STOPPED = "halted-early-look"
"""An alarm whose name begins so is sent again every half hour: the card stands idle, and nothing brings the runs back by itself."""


class Taught(chain.Chain):
    def wrong(self):
        out, paused = super().wrong(), self.status().get("paused")
        if paused and paused["why"] == control.BLIND and "paused" in out:
            out["paused"] = "The runs have stood still for over an hour: %s. They go on by themselves once it reports again." % paused["text"]
        if paused and paused["why"] == teaching.WHY:
            out.pop("paused", None)
            looks = [chain.read(self.at("trained", "runs", r, teaching.FOUND)) for r in self.runs]
            out[STOPPED] = "The early look has stopped both runs: %s. %s. They wait for a person: chain/pc/go-on.cmd lets them train on." % (paused["text"], "; ".join("%s: %s" % (r, x["text"]) for r, x in zip(self.runs, looks) if x) or "Its numbers haven't come yet")
        return out

    def trial(self, remote):
        """How many of the PC's alarms were sent; raises when it can't copy."""
        one = Taught(self.config)
        one.c = {**self.c, "dir": self.at("trial"), "remote": remote}
        shutil.rmtree(one.at(), ignore_errors=True)
        os.makedirs(one.at())
        one.wrong = lambda: {}  # what the speed test's folder lacks isn't wrong
        one.copy()
        one.alarms()
        sent = chain.read(one.at("told.json"), 0)
        if sent:
            chain.write(self.at("trial.json"), {"t": self.now(), "remote": remote, "sent": sent})
        return sent

    def start(self):
        if self.now() - chain.read(self.at("trial.json"), {"t": 0})["t"] > TRIAL_LASTS:
            raise SystemExit("no alarm has been tried in the last 12 hours: taught_chain.py <config.json> trial <the speed test's state folder on the PC>")
        return super().start()


chain.Chain = Taught


def main(argv):
    if argv[1:2] == ["trial"] and len(argv) == 3:
        sent = Taught(argv[0]).trial(argv[2])
        print("%d alarms were sent: the training may start once they have arrived" % sent if sent else "that folder has no alarm, so nothing was tried")
        return 0 if sent else 1
    return chain.main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
