#!/usr/bin/env python3
"""What runs on the Mac while the pair trains on TheaterPC: 2026-12-28-batsugun-alone's chain (its `chain/chain.py`, whose docstring has the config and the commands), with this run's own settings, names and
watches. `longer_chain.py <config.json> start | stop | tick | ...`. Standard library only, Python 3.9.

- `trial <a state folder on the PC>`: before the training. It copies that folder's logs and sends the alarms in them, as those of the training would come: the speed test's folder has one, as a trainer is
  killed in it on purpose. `start` refuses until a trial has sent one; that it arrived is for a person to say.
- `spent <commit>`: prints the whole minutes that every job of this experiment has taken on the PC, whatever its commit and however it ended, but for the training of that commit, whose folder has its own clock.

Its config has no "slug", so there is no page, and no "along", so the test games are started by hand. `trial`, `spent` and the time limit's alarm are from 2026-12-29-two-games-let-go."""

import calendar
import math
import os
import shutil
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
from boss import control, progress, settings  # noqa: E402, F401  before the chain's own import of them: it gets these, not the first run's

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "2026-12-28-batsugun-alone", "chain"))
import chain  # noqa: E402

assert chain.settings is settings, "the chain took the first run's settings"
chain.__file__ = os.path.abspath(__file__)  # what the chain starts for its jobs and its watches: this file
chain.TASK = "research-exp-batsugun-longer"
chain.TRAINS = r"\d{8}T\d{6}Z-batsugun-longer-train-"
chain.LEAST_GB = 3.5
TRIAL_LASTS = 12 * 60 * chain.MIN
JOBS = chain.re.compile(r"(\d{8}T\d{6})Z-batsugun-longer-(made-up|measure|train)-([0-9a-f]+)")
HOURS = "stopped (hours)"
"""The status's stage after `boss.scheduler.TIME_UP`: check_longer_chain compares them."""


class Longer(chain.Chain):
    def wrong(self):
        out = super().wrong()
        if self.status().get("stage") == HOURS:  # the plan's own end: nobody starts it again
            for k in [k for k in out if k in ("job", "no-data", "no-copy", "paused") or k.startswith("halted-")]:
                out.pop(k)
            out["hours"] = "The time limit has ended the training: %s. All is saved, and it isn't started again by itself." % ", ".join("%s at %.1fM frames" % (r["run"], (r["frames"] or 0) / 1e6) for r in self.status()["runs"])
        return out

    def trial(self, remote):
        """How many of the PC's alarms were sent; raises when it can't copy."""
        one = Longer(self.config)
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
            raise SystemExit("no alarm has been tried in the last 12 hours: longer_chain.py <config.json> trial <the speed test's state folder on the PC>")
        return super().start()


chain.Chain = Longer


def spent(jobs, commit, now):
    """The minutes of `launch.py status`'s ``jobs`` that count before the training of ``commit``. A job that was resumed counts from when it was queued, since the launcher gives only its last start; a pause isn't taken off. So it is rather
    too much than too little."""
    at, total = lambda text: calendar.timegm(time.strptime(text, "%Y-%m-%dT%H:%M:%SZ")), 0.0  # noqa: E731
    for j in jobs:
        m = JOBS.match(j["id"])
        if not m or m.group(2) == "train" and m.group(3) == commit or not j.get("started"):
            continue
        since = calendar.timegm(time.strptime(m.group(1), "%Y%m%dT%H%M%S")) if int(j.get("resumes") or 0) else at(j["started"])
        total += (at(j["ended"]) if j.get("ended") else now) - since
    return math.ceil(total / 60)


def main(argv):
    if argv[1:2] == ["trial"] and len(argv) == 3:
        sent = Longer(argv[0]).trial(argv[2])
        print("%d alarms were sent: the training may start once they have arrived" % sent if sent else "that folder has no alarm, so nothing was tried")
        return 0 if sent else 1
    if argv[1:2] == ["spent"] and len(argv) == 3:
        got = chain.json.loads(chain.subprocess.run(chain.read(argv[0])["launch"], capture_output=True, text=True, timeout=100, check=True).stdout)
        print(spent(got if isinstance(got, list) else got["jobs"], argv[2], time.time()))
        return 0
    return chain.main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
