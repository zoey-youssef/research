"""Tries the two pause buttons on the training itself, then puts that start aside (plan.md, "Method"): a pause begins new games, so the runs that count begin without one.

`buttons.py <the runs' folder> <pause.cmd> <go-on.cmd> <the training's command ...>`; a command as a JSON list stands for a button in the check. It starts the training, waits until both runs train, presses
pause, sees them off the card and still off after a while, presses go on, sees both load exactly and train, and ends them as the plan's early stop does. Then `state` becomes `state-buttons-tried-<time>`; nothing
is deleted. Exit 0 only if all of that was seen.

- When the PC gets used meanwhile, or its watcher is silent, the runs pause by themselves. This start is thrown away anyway: the trial waits, and presses both buttons again.
- However it ends, nothing that it started is left when it ends: `Trial.end`.

Run with the experiment's own Python, for psutil."""

import json
import os
import subprocess
import sys
import time
import uuid

import psutil

TRIED, TOKEN = "buttons-tried", "BUTTONS_TRIAL"
"""``TOKEN``: a variable in the environment of all that the trial starts, with a value of its own. Windows' bash breaks the line from parent to child, which this survives."""
FEW, HOLD_S, START_S, PRESS_S, LEAVE_S = 5, 15.0, 900.0, 150.0, 240.0
"""Iterations that count as training; how long the pause must hold; the longest that a start, a button and the end may take."""
OWN, USER = ("pc-in-use", "pc-watcher-silent"), "user"
"""`boss.control`'s reasons: the pauses that come and go by themselves, and a button's."""
READ_S, GRACE_S = 10.0, 30.0


def rows(path):
    """The whole lines of a log. Windows may refuse a file for a moment while another process has it: it is looked at again."""
    end = time.time() + READ_S
    while True:
        try:
            with open(path, encoding="utf-8") as f:
                return [json.loads(x) for x in f.read().split("\n")[:-1]]
        except FileNotFoundError:
            return []
        except (PermissionError, ValueError):
            if time.time() > end:
                raise
            time.sleep(0.2)


NAMES, ARMS, FROM = ("let-go-seed1", "let-go-seed2"), ("let-go", "kept"), 4883
"""The runs that train first; the pairs that are told to end; the iteration of the stored states, whose logs lie there before anything has trained (`boss.settings`, compared by check_buttons)."""


class Failed(Exception):
    pass


class Used(Exception):
    """The PC was used, or its watcher silent, in the middle: what was seen says nothing about the buttons."""


def need(ok, what):
    if not ok:
        raise Failed(what)


class Trial:
    def __init__(self, runs, pause, go_on, train):
        self.state, self.pause, self.go_on = os.path.join(runs, "state"), pause, go_on
        self.names, self.seen, self.known = NAMES, {"tries": 0}, {}
        need(not os.path.exists(self.state), "there is a training in %s already" % self.state)
        self.token = uuid.uuid4().hex
        self.env = {**os.environ, TOKEN: self.token}
        self.child = subprocess.Popen(train, env=self.env)
        self.mine()

    # What it started.

    def mine(self):
        """The processes that this trial started, directly or not, and that still live: those with its token, and all below them and below the first. One is known by its number and its start time."""
        found = []
        for p in psutil.process_iter():
            try:
                if p.pid != os.getpid() and p.environ().get(TOKEN) == self.token:
                    found.append(p)
            except (psutil.Error, OSError):  # not ours to read, or gone
                pass
        try:
            found += [psutil.Process(self.child.pid)] if self.child.poll() is None else []
        except psutil.Error:
            pass
        for p in [*found, *self.known.values()]:
            try:
                found += p.children(recursive=True)
            except psutil.Error:
                pass
        for p in found:
            try:
                self.known[p.pid, p.create_time()] = p
            except psutil.Error:
                pass
        self.known = {k: p for k, p in self.known.items() if self.lives(p)}
        return list(self.known.values())

    @staticmethod
    def lives(p):
        try:
            return p.is_running() and p.status() != psutil.STATUS_ZOMBIE  # is_running compares the start time too
        except psutil.NoSuchProcess:
            return False
        except psutil.Error:
            return True

    def end(self):
        """The training's exit code if it left by itself as after the plan's early stop, else None. In any case it returns only once nothing lives that the trial started: what doesn't leave is killed."""
        code = None
        try:
            if os.path.isdir(self.state):  # else there is nobody yet who would read it
                os.makedirs(os.path.join(self.state, "drops"), exist_ok=True)
                for arm in reversed(ARMS):  # the pair that waits first: else it would get the places of the one that leaves
                    path = os.path.join(self.state, "drops", arm + ".json")
                    with open(path + ".tmp", "w", encoding="utf-8") as f:
                        json.dump({"arm": arm, "stop": True, "mark": "the buttons' trial", "why": "the buttons have been tried"}, f)
                    os.replace(path + ".tmp", path)
                code = self.child.wait(LEAVE_S)
        except (OSError, subprocess.TimeoutExpired) as e:
            print("the training doesn't leave by itself (%s)" % e, flush=True)
        if code is not None:  # it has ended: a helper of it may take a moment longer
            psutil.wait_procs(self.mine(), timeout=GRACE_S)
        said = 0.0
        while True:
            left = self.mine()
            if not left:
                return code
            if time.time() - said > 60:
                said = time.time()
                print("ending what is left of the trial by force: %s" % sorted(p.pid for p in left), flush=True)
            for p in left:
                try:
                    p.kill()
                except psutil.Error:
                    pass
            self.child.poll()
            psutil.wait_procs(left, timeout=5)

    # What it sees.

    def of(self, file):
        return [rows(os.path.join(self.state, "runs", n, file)) for n in self.names]

    def at(self):
        return [max(FROM, r[-1]["iteration"] if r else 0) for r in self.of("curve.jsonl")]

    def pauses(self):
        return [(r["what"], r["why"]) for r in rows(os.path.join(self.state, "pauses.jsonl"))]

    def why(self):
        """The reason of the pause that is on, or None."""
        path = os.path.join(self.state, "PAUSE")
        if not os.path.exists(path):
            return None
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)["why"]
        except FileNotFoundError:
            return None
        except (OSError, ValueError, KeyError):
            return "unreadable"

    def free(self):
        return os.path.exists(os.path.join(self.state, "CARD-FREE"))

    def until(self, what, seen, most_s, *, waits=(), since=None):
        """``waits``: reasons of a pause during which the clock stands. ``since``: raises `Used` once a pause of `OWN` came after so many lines of the record."""
        left, last = most_s, time.time()
        while not seen():
            need(self.child.poll() is None, "%s: the training ended by itself (%s)" % (what, self.child.poll()))
            if since is not None and self.used(since):
                raise Used
            why, now = self.why(), time.time()
            left, last = left - (0 if why in waits else now - last), now
            need(left > 0, "%s: not within %.0f s (paused: %s)" % (what, most_s, why))
            time.sleep(0.5)

    def used(self, since):
        return any(why in OWN for _, why in self.pauses()[since:])

    def press(self, what, command):
        print("%s  pressing: %s" % (time.strftime("%H:%M:%S"), what), flush=True)
        t = time.time()
        p = subprocess.run(command, stdin=subprocess.DEVNULL, timeout=PRESS_S, env=self.env)
        need(p.returncode == 0, "the button \"%s\" says %d" % (what, p.returncode))
        self.seen[what + "_s"] = round(time.time() - t, 1)

    def run(self):
        while True:
            from_ = self.at()

            def training():
                """Both have trained a few iterations since the last pause."""
                nonlocal from_
                if self.why():
                    from_ = self.at()
                    return False
                return all(a >= b + FEW for a, b in zip(self.at(), from_))

            self.until("both runs train", training, START_S, waits=(*OWN, USER))
            since = len(self.pauses())
            self.seen["tries"] += 1
            try:
                return self.once(since)
            except (Failed, Used, subprocess.TimeoutExpired):
                if not self.used(since):
                    raise
            print("the PC was used, or its watcher silent, in the middle of it: the trial waits, and tries again", flush=True)
            if self.why() == USER:
                self.press("go on", self.go_on)

    def once(self, since):
        before = [len(r) for r in self.of("resumes.jsonl")]
        self.press("pause", self.pause)
        need(self.free(), "the button says that it is paused, and the card isn't free")
        was = self.at()
        time.sleep(HOLD_S)
        need(self.free() and self.at() == was, "the pause didn't hold")
        self.press("go on", self.go_on)
        self.until("both runs go on", lambda: all(a >= b + FEW for a, b in zip(self.at(), was)), START_S, since=since)
        back = [r[n:] for r, n in zip(self.of("resumes.jsonl"), before)]
        need(all(len(r) == 1 and r[0]["exact"] is True and r[0]["cause"] == "pause" and r[0]["iteration"] == b for r, b in zip(back, was)), "they didn't go on from what was saved: %s" % back)
        said = self.pauses()[since:]
        need(said == [("pause", USER), ("go on", USER)], "the record of the pauses: %s" % said)
        self.seen["paused_at_iterations"] = was


def button(x):
    return json.loads(x) if x.startswith("[") else ["cmd.exe", "/d", "/c", x, "without-a-key"]


def main(runs, pause, go_on, *train):
    if os.path.exists(os.path.join(runs, TRIED + ".json")):
        print("the buttons have been tried already")
        return 0
    trial, why, code = Trial(runs, button(pause), button(go_on), list(train)), "it was interrupted", None
    try:
        trial.run()
        why = None
    except Exception as e:  # noqa: BLE001  whatever it is, the training must end
        why = "%s: %s" % (type(e).__name__, e)
    finally:
        code = trial.end()
    if code != 0:
        why = "%s; the training didn't end cleanly: %s" % (why or "the buttons work", code)
    if why:
        print("THE BUTTONS' TRIAL FAILED: %s. Nothing of it is on the card" % why, flush=True)
        return 1
    aside = "state-%s-%s" % (TRIED, time.strftime("%m%dT%H%M%S"))
    os.rename(trial.state, os.path.join(runs, aside))
    with open(os.path.join(runs, TRIED + ".json"), "w", encoding="utf-8") as f:
        json.dump({"t": time.time(), "folder": aside, **trial.seen}, f)
    print("both buttons work on this training: %s. Its folder is now %s" % (trial.seen, aside), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
