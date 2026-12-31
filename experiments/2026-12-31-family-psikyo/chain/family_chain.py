#!/usr/bin/env python3
"""What runs on the Mac while the pairs train on TheaterPC: 2026-12-28-batsugun-alone's chain (its `chain/chain.py`, whose docstring has the commands), which follows one pair's state folder, turned to
whichever pair is training. `family_chain.py <config.json> start | stop | tick | stale | copy | go <end> | can-go <end> | trial <folder>`. Standard library only, Python 3.9.

- The work is steps, a pair's pass each: pairs 1 to 8 to 5M frames, the same to 10M, then, once Zoey has said so, to 20M or a later end (`go <end>`, with the job `on <end>` on the PC). The chain is at the
  first step whose pair's copied status isn't "done" at that frame with all its networks here. Each pair has a folder of its own under the config's "dir".
- What is decided at a pass's end is decided on the PC, by the job itself (`main.py --stage decide`, plan.md "Four chunks, and the look after the first"): it leaves `decided-<end>.json` in the runs
  folder, which the chain copies and tells: an early yes is a note and the job goes on; an early harm, agents from nothing that aren't learning, or a run that began otherwise stop it, the states stay; after
  10M comes the break for Zoey's decision, with the first question's reading and the advice.
- After such a stop, `go 10M` (with the job `on 10000000` on the PC, only on Zoey's word) takes the chain on to the break; the stop's message stays said. Not after "a run didn't begin as the plan has it": every later pass would stop the same way. `can-go <end>` says whether `go <end>` would be taken, and writes nothing.
- A pair that the time limit or a hung run has ended is one message, and no call to start it again: the job on the PC has ended with it, and more needs a new decision (plan.md, "What stops it").
- `trial <a state folder on the PC>`: before the training. It copies that folder's logs and sends the alarms in them, as those of the training would come: the speed test's folder has one, as a trainer is
  killed in it on purpose. `start` refuses until a trial has sent one in the last 12 hours; that it arrived is for a person to say.

The config, outside the repo: {"dir", "host", "runs": the experiment's runs folder on the PC, in which each pair's state folder is `state-<pair>`, "job", "launch", "watch", "notify"}; the first chain's
"remote" and "scale" are worked out for each step. No "slug", so there is no page, and no "along": no test games are played (plan.md)."""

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
chain.TASK = "research-exp-family-psikyo"
chain.WHAT = "the family test's training (Gunbird to Strikers 1945)"
chain.TRAINS = r"\d{8}T\d{6}Z-family-psikyo-(train|on)-"
chain.LEAST_GB = 4.0
chain.OF_RUN = (*chain.OF_RUN, "drift.jsonl", "started.json")  # for the page: how far each encoder moved, and what each run began from
TRIAL_LASTS = 12 * 60 * chain.MIN
ORDER = tuple(settings.PAIRS)
"""As chain/pc/job.sh.in trains them, in every pass."""
FIRST, BREAK, LAST = settings.PASSES
ENDED = {"stopped (hours)": "The time limit has ended the pair %s", "stopped (silence)": "A run that hung has ended the pair %s"}
"""The status's stages after `boss.scheduler.TIME_UP` and after a run that wrote nothing (the check compares them), and their messages' first words."""
DECIDED = "decided-%d.json"
"""In the runs folder on the PC, and copied beside the pairs' folders: what the job decided at a pass's end (`main.py --stage decide`)."""
BEGAN = "a run didn't begin as the plan has it"
"""The first words of the stop that going on doesn't get over (`boss.answer.BEGAN`; the check compares them): every later pass would end the same way."""
WENT_ON = "went-on.json"
"""The Mac's own: {the end of a pass at which the job stopped itself: the stop's words}, for the stops after which Zoey has decided that it goes on (`go 10M`)."""
END = "end.json"
"""The Mac's own: the frame that the chain follows the training to. `BREAK` until `go <end>`."""


def reach(frames):
    """The frame of the first iteration that is at ``frames`` or past it."""
    return -(-frames // settings.PER) * settings.PER


def passes(end):
    """The passes' ends up to ``end``, as the job has them: 5M, 10M, then the rest in one piece."""
    return tuple(e for e in (FIRST, BREAK) if e <= end) + ((end,) if end > BREAK else ())


class Pair(chain.Chain):
    """The first chain, on one pair's folders, for the pass to ``end``."""

    def __init__(self, path, pair, end):
        self.config, c = os.path.abspath(path), chain.read(path)
        if c is None:
            raise SystemExit("no config at %s" % path)
        name = settings.full(pair, end)
        self.c = {**c, "dir": os.path.join(c["dir"], pair), "remote": "%s/state-%s" % (c["runs"], pair), "scale": name}
        self.scale, self.pair, self.end, self.game = settings.SCALES[name], pair, end, settings.GAME
        self.runs, self.session, self.task = self.scale.names, chain.SESSION, chain.TASK
        self.now, self.page = time.time, "data-%s.json" % pair

    def wrong(self):
        out, stage = super().wrong(), self.status().get("stage")
        if stage in ENDED:  # the plan's own end: nobody starts it again
            for k in [k for k in out if k in ("job", "no-data", "no-copy", "paused") or k.startswith("halted-")]:
                out.pop(k)
            out["ended"] = "%s: %s. All is saved, the pairs after it don't train, and nothing is started again by itself." % (ENDED[stage] % self.pair, ", ".join("%s at %.1fM frames" % (r["run"], (r["frames"] or 0) / 1e6) for r in self.status()["runs"]))
        return out

    def whole(self):
        """Whether the pair is at this pass's end, or past it in a later pass, with its networks up to there here. At the end itself the PC must have said "done": its last rows are written then."""
        at, names = reach(self.end), [settings.mark_name(m) for m in self.scale.marks(0, self.end)]
        done = self.status().get("stage") == "done"
        return all((self.frames(r) > at or done and self.frames(r) == at) and all(self.sidecar(r, m) for m in names) for r in self.runs)


class Family(chain.Chain):
    """The watches, the Mac's own state, and the step that is due."""

    def __init__(self, path):
        self.config, self.c = os.path.abspath(path), chain.read(path)
        if self.c is None:
            raise SystemExit("no config at %s" % path)
        self.task, self.now = chain.TASK, time.time

    def of(self, pair, end=None):
        one = Pair(self.config, pair, end or self.end())
        one.now = self.now
        return one

    def end(self):
        return (chain.read(self.at(END)) or {"end": BREAK})["end"]

    def go(self, end, dry=False):
        """Zoey has decided: the chain follows the training on to ``end``, which the job `on <end>` on the PC trains to. ``dry``: only whether it could, with nothing written (`can-go`)."""
        stop = self.stopped()
        if stop and stop.startswith(BEGAN):
            raise SystemExit("the job stopped itself after the first pass (%s): no pass gets over that, so nothing goes on from there" % stop)
        if stop and end == self.end() == BREAK:  # on after a stop at the first pass's end: to the break, and no further by this word
            print("on after the stop: %s" % stop)
            if not dry:
                chain.write(self.at(WENT_ON), {**chain.read(self.at(WENT_ON), {}), str(FIRST): stop, "t": self.now()})
            return 0
        if stop:
            raise SystemExit("the job stopped itself after the first pass (%s): only `go 10M` goes on from there, on Zoey's word" % stop)
        if end <= self.end() or end % settings.MARK or end not in settings.SCALES[settings.full(ORDER[0], end)].marks(0, end):
            raise SystemExit("the chain is at %d frames: a later end is a multiple of 5M past it at which a state is kept" % self.end())
        if any(not self.of(p, self.end()).whole() for p in ORDER):
            raise SystemExit("not every pair is at %d frames with its networks here: nothing goes on before that" % self.end())
        if not dry:
            chain.write(self.at(END), {"end": end, "t": self.now()})
        return 0

    def steps(self):
        return [(e, p) for e in passes(self.end()) for p in ORDER]

    def decided(self, end):
        """What the job decided at the end of the pass to ``end``, once its file is here; None before."""
        return chain.read(self.at(DECIDED % end))

    def stopped(self):
        """Why the job stopped itself at a pass's end, or None."""
        over = chain.read(self.at(WENT_ON), {})
        return next((d["stop"] for e, d in ((e, self.decided(e)) for e in passes(self.end())) if d and d.get("stop") and str(e) not in over), None)

    def due_pair(self):
        """The pair of the step that the chain is at; None when every step is done, or the job has stopped itself."""
        if self.stopped():
            return None
        return next((self.of(p, e) for e, p in self.steps() if not self.of(p, e).whole()), None)

    def fetch_decided(self):
        """Brings the decisions of the passes whose pairs are all at their end."""
        for end in passes(self.end()):
            if self.decided(end) is None and all(self.of(p, end).whole() for p in ORDER):
                one = self.of(ORDER[0], end)
                one.c = {**one.c, "dir": self.at(), "remote": self.c["runs"]}
                try:
                    one.fetch([DECIDED % end], ".")
                except RuntimeError:  # the job hasn't decided yet
                    pass

    def once(self, key, text):
        """A message that goes out one time."""
        if not chain.read(self.at("said-%s.json" % key)) and self.send(key, text):
            chain.write(self.at("said-%s.json" % key), {"t": self.now()})

    def tell(self):
        """One message for each decision that is here."""
        m = lambda f: "%dM" % (f // settings.M)  # noqa: E731
        for end in passes(self.end()):
            d = self.decided(end)
            if d is None:
                continue
            if d.get("stop"):
                self.once("decided-%d" % end, "The job on the PC has stopped itself after the pass to %s frames: %s. Every state is kept, so it can go on later; nothing is started again by itself." % (m(end), d["stop"]))
            elif end == BREAK:
                self.once("decided-%d" % end, "Every pair is at %s frames, with its logs and networks on the Mac, and the job on the PC has ended: %s Zoey decides; `go <end>` here and the job `on <end>` there take every pair on." % (m(end), d.get("note") or "the break for Zoey's decision."))
            elif d.get("note"):
                self.once("decided-%d" % end, "After the pass to %s frames: %s. The job goes on." % (m(end), d["note"]))
            elif end > BREAK:
                self.once("decided-%d" % end, "Every pair is at %s frames, with its logs and networks on the Mac: the second question can be read (analysis/collect.py, then run.sh)." % m(end))

    def tick(self):
        self.awake()
        self.fetch_decided()
        self.tell()
        one = self.due_pair()
        if one is not None:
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
        code = one.copy() if one else 0
        self.fetch_decided()
        return code

    def trial(self, remote):
        """How many of the PC's alarms were sent; raises when it can't copy."""
        one = self.of(ORDER[0], FIRST)
        one.c = {**one.c, "dir": self.at("trial"), "remote": remote}
        one.scale = settings.SCALES["measure-" + ORDER[0]]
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
            raise SystemExit("no alarm has been tried in the last 12 hours: family_chain.py <config.json> trial <the speed test's state folder on the PC>")
        os.makedirs(self.at(), exist_ok=True)
        if self.free() < chain.LEAST_GB:
            raise SystemExit("%.1f GB of disk are free here and the chain asks for %.1f: it doesn't start" % (self.free(), chain.LEAST_GB))
        return super().start()


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    far, what, rest = Family(argv[0]), argv[1], argv[2:]
    if what == "trial" and len(rest) == 1:
        sent = far.trial(rest[0])
        print("%d alarms were sent: the training may start once they have arrived" % sent if sent else "that folder has no alarm, so nothing was tried")
        return 0 if sent else 1
    if what in ("go", "can-go") and len(rest) == 1:
        return far.go(int(rest[0][:-1]) * settings.M if rest[0].endswith("M") else int(rest[0]), dry=what == "can-go")
    if what == "run" and len(rest) == 1:
        return far.run(rest[0])
    if what not in ("start", "stop", "tick", "stale", "copy"):
        raise SystemExit("not a command: %s" % what)
    return getattr(far, what)() or 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
