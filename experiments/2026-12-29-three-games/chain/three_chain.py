#!/usr/bin/env python3
"""What runs on the Mac while the pair trains on TheaterPC: the untaught run's chain (`2026-12-27-two-games/chain/chain.py`, whose docstring has the config and the commands), with this run's own
settings, files, watches and two more alarms. `three_chain.py <config.json> start | stop | tick | ...`. Standard library only, Python 3.9.

- `trial <a state folder on the PC>`: before the training. It copies that folder's logs and sends the alarms in them, as those of the training would come: the speed test's folder has one, as a trainer is
  killed in it on purpose. `start` refuses until a trial has sent one; that it arrived is for a person to say.

- `spent <commit>`: prints the whole minutes that every job of this experiment has taken on the PC, whatever its commit and however it ended, but for the training of that commit, whose folder has its own clock.

Its config has no "slug", so there is no page, and no "along", so the test games are started by hand."""

import calendar
import contextlib
import io
import math
import os
import shutil
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
from boss import control, marks, progress, reading, settings, shared, teaching  # noqa: E402, F401  before the chain's own import of them: it gets these, not the untaught run's

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "2026-12-27-two-games", "chain"))
import chain  # noqa: E402

assert chain.settings is settings, "the chain took the untaught run's settings"
chain.__file__ = os.path.abspath(__file__)  # what the chain starts for its jobs and its watches: this file
chain.TASK = "research-exp-three-games"
chain.TRAINS = chain.re.compile(r"\d{8}T\d{6}Z-three-games-train-")
chain.OF_RUN += ("job.json", teaching.FOUND)  # which agents taught, and the early look at them
chain.SHARED += tuple("stop/%s-%s.json" % (settings.FOUR.name, settings.mark_name(m)) for m in settings.FULL.stops)  # what each early look found
chain.LEAST_GB = 3.5  # the logs and eight networks take a few MB; the test games stop sooner, at the plan's 5.5 (`boss.games`)
TRIAL_LASTS = 12 * 60 * chain.MIN
LATE = 15 * chain.MIN
"""So long after the training's end its last networks may take to come: one more copy, and some."""
JOBS = chain.re.compile(r"(\d{8}T\d{6})Z-three-games-(made-up|memory|measure|train)-([0-9a-f]+)")
STOPPED = "halted-early-look"
"""An alarm whose name begins so is sent again every half hour: the card stands idle, and nothing brings the runs back by itself."""


WAS, NAME = "two-game training", "three-game training"


class Named:
    """The older chain's `subprocess`, whose notes name this training."""

    def __getattr__(self, name):
        return getattr(REAL, name)

    def run(self, argv, **how):
        return REAL.run([a.replace(WAS, NAME) for a in argv], **how)


REAL, chain.subprocess = chain.subprocess, Named()


class Taught(chain.Chain):
    def stale(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = super().stale()
        print(said.getvalue().replace(WAS, "%s (%s)" % (NAME, chain.TASK)), end="")
        return code

    def passed(self, run):
        return [settings.mark_name(m) for m in self.scale.tests if m <= self.frames(run)]

    def lacks(self):
        """{key: text} while the training is over and a network that counts isn't here: nothing may be played or read before."""
        names = [settings.mark_name(m) for m in marks.last_marks(self.status(), self.scale) or ()]
        lack = ["%s-%s" % (r, m) for m in names for r in self.runs if not marks.whole_file(self.at("trained", "runs", r), m)]
        if not lack or self.now() - self.first_seen("over") <= LATE:
            return {}
        return {"last-networks": "The training is over, and these of its networks that count aren't here or aren't whole: %s. The test games and the reading wait for them; this is no early end." % ", ".join(lack)}

    def wrong(self):
        out, paused = {**super().wrong(), **self.lacks()}, self.status().get("paused")
        if self.status().get("stage") == marks.OVER[1]:  # the plan's own end: nobody starts it again
            for k in [k for k in out if k in ("job", "no-data", "no-copy", "paused") or k.startswith("halted-")]:
                out.pop(k)
            out["hours"] = "The time limit has ended the training: %s. All is saved, and it isn't started again; the plan reads the networks that both runs have." % ", ".join("%s at %.1fM frames" % (r["run"], (r["frames"] or 0) / 1e6) for r in self.status()["runs"])
            return out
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
            raise SystemExit("no alarm has been tried in the last 12 hours: three_chain.py <config.json> trial <the speed test's state folder on the PC>")
        return super().start()


chain.Chain = Taught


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
        sent = Taught(argv[0]).trial(argv[2])
        print("%d alarms were sent: the training may start once they have arrived" % sent if sent else "that folder has no alarm, so nothing was tried")
        return 0 if sent else 1
    if argv[1:2] == ["spent"] and len(argv) == 3:
        got = chain.json.loads(chain.subprocess.run(chain.read(argv[0])["launch"], capture_output=True, text=True, timeout=100, check=True).stdout)
        print(spent(got if isinstance(got, list) else got["jobs"], argv[2], time.time()))
        return 0
    return chain.main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
