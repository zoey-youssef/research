#!/usr/bin/env python3
"""What runs on the Mac while the pairs train on TheaterPC, one after the other in one job: 2026-12-28-batsugun-alone's chain (its `chain/chain.py`, whose docstring has the commands), which follows one pair's
state folder, turned to whichever pair is training. `far_chain.py <config.json> start | stop | tick | stale | copy | trial <folder>`. Standard library only, Python 3.9.

- The pairs come in `ORDER`; `AGAIN` follows only if the control found that the stored fresh agents don't count (`control.json`, which the control pair's copy brings). The chain is at the first pair whose
  copied status isn't "done" with all its networks here. Each pair has a folder of its own under the config's "dir", with the logs, networks and alarms that the first chain keeps.
- A pair that the time limit or a hung run has ended is one message, and no call to start it again: the job on the PC has ended with it, and more needs a new decision (plan.md, "What stops it").
- `trial <a state folder on the PC>`: before the training. It copies that folder's logs and sends the alarms in them, as those of the training would come: the speed test's folder has one, as a trainer is
  killed in it on purpose. `start` refuses until a trial has sent one in the last 12 hours; that it arrived is for a person to say.

The config, outside the repo: {"dir", "host", "runs": the experiment's runs folder on the PC, in which each pair's state folder is `state-<pair>`, "job", "launch", "watch", "notify"}; the first chain's
"remote" and "scale" are worked out for each pair. No "slug", so there is no page, and no "along": no test games are played (plan.md)."""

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
chain.TASK = "research-exp-far-rung"
chain.TRAINS = r"\d{8}T\d{6}Z-far-rung-train-"
chain.LEAST_GB = 3.5
chain.OF_RUN = (*chain.OF_RUN, "drift.jsonl", "started.json")  # for the page: how far each encoder moved, and what each run began from
TRIAL_LASTS = 12 * 60 * chain.MIN
ORDER, AGAIN = ("control", "taught", "untaught", "fresh"), "again"
"""As chain/pc/job.sh.in trains them."""
ENDED = {"stopped (hours)": "The time limit has ended the pair %s", "stopped (silence)": "A run that hung has ended the pair %s"}
"""The status's stages after `boss.scheduler.TIME_UP` and after a run that wrote nothing (check_far_chain compares them), and their messages' first words."""
CONTROL = "control.json"


class Pair(chain.Chain):
    """The first chain, on one pair's folders."""

    def __init__(self, path, pair):
        self.config, c = os.path.abspath(path), chain.read(path)
        if c is None:
            raise SystemExit("no config at %s" % path)
        self.c = {**c, "dir": os.path.join(c["dir"], pair), "remote": "%s/state-%s" % (c["runs"], pair), "scale": "full-" + pair}
        self.scale, self.pair, self.game = settings.SCALES["full-" + pair], pair, settings.GAME
        self.runs, self.session, self.task = self.scale.names, chain.SESSION, chain.TASK
        self.now, self.page = time.time, "data-%s.json" % pair

    def wrong(self):
        out, stage = super().wrong(), self.status().get("stage")
        if stage in ENDED:  # the plan's own end: nobody starts it again
            for k in [k for k in out if k in ("job", "no-data", "no-copy", "paused") or k.startswith("halted-")]:
                out.pop(k)
            out["ended"] = "%s: %s. All is saved, the pairs after it don't train, and nothing is started again by itself." % (ENDED[stage] % self.pair, ", ".join("%s at %.1fM frames" % (r["run"], (r["frames"] or 0) / 1e6) for r in self.status()["runs"]))
        return out

    def copy(self):
        code = super().copy()
        if self.pair == "control" and not os.path.exists(self.at(CONTROL)):
            was = self.c
            self.c = {**was, "remote": was["runs"]}
            try:
                self.fetch([CONTROL], ".")
            except RuntimeError:  # it isn't there before the control's end
                pass
            finally:
                self.c = was
        return code

    def whole(self):
        """Whether the pair is at its end with all its networks here."""
        return self.status().get("stage") == "done" and all(self.sidecar(r, m) for r in self.runs for m in self.passed(r))


class Far(chain.Chain):
    """The watches, the Mac's own state, and the pair that is due."""

    def __init__(self, path):
        self.config, self.c = os.path.abspath(path), chain.read(path)
        if self.c is None:
            raise SystemExit("no config at %s" % path)
        self.task, self.now = chain.TASK, time.time

    def of(self, pair):
        one = Pair(self.config, pair)
        one.now = self.now
        return one

    def counts(self):
        """Whether the stored fresh agents count, as the control said; None before its word is here."""
        got = chain.read(self.of("control").at(CONTROL))
        return got["counts"] if got else None

    def pairs(self):
        return ORDER + ((AGAIN,) if self.counts() is False else ())

    def due_pair(self):
        """The pair that the chain is at, or None when every pair is at its end."""
        return next((self.of(p) for p in self.pairs() if not self.of(p).whole()), None)

    def tick(self):
        self.awake()
        one = self.due_pair()
        if one is None:
            if not chain.read(self.at("over.json")) and self.send("over", "Every pair is at its end, with its logs and networks on the Mac: %s. The stored fresh agents %s." % (", ".join(self.pairs()), "count" if self.counts() else "don't count, so the pair \"again\" trained")):
                chain.write(self.at("over.json"), {"t": self.now()})
        else:
            os.makedirs(one.at(), exist_ok=True)
            if not os.path.exists(one.at("started.json")):
                chain.write(one.at("started.json"), {"t": self.now()})
            one.alarms()
            if one.free() >= chain.LEAST_GB and one.due("copy", chain.COPY_EVERY):
                one.spawn("copy")
        chain.write(self.at("tick.json"), {"t": self.now()})
        return 1

    def run(self, name):
        one = self.due_pair()
        return one.run(name) if one else 0

    def copy(self):
        one = self.due_pair()
        return one.copy() if one else 0

    def trial(self, remote):
        """How many of the PC's alarms were sent; raises when it can't copy."""
        one = self.of(ORDER[1])
        one.c = {**one.c, "dir": self.at("trial"), "remote": remote}
        one.scale = settings.SCALES["measure-" + ORDER[1]]
        shutil.rmtree(one.at(), ignore_errors=True)
        os.makedirs(one.at())
        one.wrong = lambda: {}  # what the speed test's folder lacks isn't wrong
        chain.Chain.copy(one)
        one.alarms()
        sent = chain.read(one.at("told.json"), 0)
        if sent:
            chain.write(self.at("trial.json"), {"t": self.now(), "remote": remote, "sent": sent})
        return sent

    def start(self):
        if self.now() - chain.read(self.at("trial.json"), {"t": 0})["t"] > TRIAL_LASTS:
            raise SystemExit("no alarm has been tried in the last 12 hours: far_chain.py <config.json> trial <the speed test's state folder on the PC>")
        os.makedirs(self.at(), exist_ok=True)
        return super().start()


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    far, what, rest = Far(argv[0]), argv[1], argv[2:]
    if what == "trial" and len(rest) == 1:
        sent = far.trial(rest[0])
        print("%d alarms were sent: the training may start once they have arrived" % sent if sent else "that folder has no alarm, so nothing was tried")
        return 0 if sent else 1
    if what == "run" and len(rest) == 1:
        return far.run(rest[0])
    if what not in ("start", "stop", "tick", "stale", "copy"):
        raise SystemExit("not a command: %s" % what)
    return getattr(far, what)() or 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
