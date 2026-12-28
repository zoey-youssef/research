"""Pausing and going on, through files in the state folder, and the clock that a pause stops. Standard library only: the PC's two buttons run this file by itself
(`python control.py pause|go-on|status <the experiment's folder of runs>`: every pair in it that isn't over), so it imports nothing of the package.

``PAUSE``: while it is there nothing trains, whatever restarts in the meantime; it holds who asked and why. ``CARD-FREE`` is there while a pause is on and no trainer lives.
``pauses.jsonl``: a line per beginning and end."""

from __future__ import annotations

import json
import os
import sys
import time

PAUSE, FREE, LOG = "PAUSE", "CARD-FREE", "pauses.jsonl"
USER, IN_USE = "user", "pc-in-use"
"""Who paused: the buttons, or `gthrun.pcuse` (its REASON) while Zoey uses the PC. Every other reason is a fault's."""
BLIND = "pc-watcher-silent"
"""The PC's watcher gives no report (`boss.unheard`), so nobody would pause the runs for Zoey. It ends by itself too."""
BLIND_MIN = 15.0
"""`boss.unheard`'s LEAVE_S, in minutes."""
OWN = (BLIND, IN_USE)
"""The pauses that end by themselves, the weaker first: a later one here, and every other reason, takes over from an earlier one."""


def _write(path, obj):
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj) + "\n")
    for wait in (0.05, 0.2, 0.5, 1.0, None):
        try:
            return os.replace(tmp, path)
        except PermissionError:  # Windows, while another process reads it
            if wait is None:
                raise
            time.sleep(wait)


def _remove(path):
    for wait in (0.05, 0.2, 0.5, 1.0, None):
        try:
            return os.remove(path)
        except FileNotFoundError:
            return None
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def _note(state, row):
    with open(os.path.join(state, LOG), "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"t": time.time(), **row}) + "\n")


def paused(state):
    """{"why", "text", "t"} of the pause that is on, or None. A file that can't be read is a pause: someone put it there."""
    path = os.path.join(state, PAUSE)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            got = json.load(f)
        return {"why": str(got["why"]), "text": str(got.get("text", "")), "t": float(got["t"])}
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError):
        return {"why": USER, "text": "an unreadable or empty %s" % PAUSE, "t": os.path.getmtime(path) if os.path.exists(path) else time.time()}


def pause(state, why=USER, text=""):
    """Whether this began a pause: one that is on keeps its reason, but a stronger one takes over from those that would end by themselves (`OWN`)."""
    was, rank = paused(state), lambda w: OWN.index(w) if w in OWN else len(OWN)
    if was and (rank(was["why"]) == len(OWN) or rank(why) <= rank(was["why"])):
        return False
    _write(os.path.join(state, PAUSE), {"why": why, "text": text, "t": time.time()})
    _note(state, {"what": "pause", "why": why, "text": text})
    return True


def _take(state, why):
    """Takes the pause's file away if ``why`` is its reason: whether it did. Somebody may press the button at this very moment, so it is looked at after it is taken, and put back if it says something else."""
    path = os.path.join(state, PAUSE)
    try:
        os.replace(path, path + ".ending")
    except OSError:  # gone, or being written: the next look decides
        return False
    try:
        with open(path + ".ending", encoding="utf-8") as f:
            same = json.load(f)["why"] == why
    except (OSError, ValueError, KeyError, TypeError):  # somebody's empty file, say
        same = False
    if not same:
        os.replace(path + ".ending", path)
        return False
    _remove(path + ".ending")
    return True


def becomes(state, was, why, text):
    """Gives the pause that is on for ``was`` another reason, so that it ends as one of that reason does. It stays one pause, with the time it began. Whether it did."""
    old = paused(state)
    if not old or old["why"] != was or not _take(state, was):
        return False
    if not paused(state):  # or the button has been pressed just now
        _write(os.path.join(state, PAUSE), {"why": why, "text": text, "t": old["t"]})
        _note(state, {"what": "becomes", "was": was, "why": why, "text": text})
    return True


def go_on(state, only=None):
    """Ends the pause; returns what it was, or None. ``only``: ends it only if this is its reason."""
    was, path = paused(state), os.path.join(state, PAUSE)
    if was and only not in (None, was["why"]):
        return None
    if was and only:
        if not _take(state, only):
            return None
    elif was:
        _remove(path)
    if was:
        _note(state, {"what": "go on", "why": was["why"], "paused_s": time.time() - was["t"]})
    return was


def card_free(state, free):
    path = os.path.join(state, FREE)
    if not free:
        _remove(path)
    elif not os.path.exists(path):
        _write(path, {"t": time.time()})


def is_free(state):
    return os.path.exists(os.path.join(state, FREE))


class Clock:
    """The seconds this run has worked, over every start, without the pauses. It is written down each `SAVE_S`, so a kill loses no more. ``allowed``: how many
    times the limit has been lifted by going on after it was reached."""

    SAVE_S = 10.0

    def __init__(self, path, now=time.monotonic):
        self.path, self.now = path, now
        self.worked, self.lifted = 0.0, 0
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                got = json.load(f)
            self.worked, self.lifted = got["worked_s"], got["lifted"]
        self.last, self.saved = now(), self.worked

    def tick(self, working):
        now = self.now()
        if working:
            self.worked += now - self.last
        self.last = now
        if self.worked - self.saved >= self.SAVE_S:
            self.save()

    def lift(self):
        self.lifted += 1
        self.save()

    def save(self):
        self.saved = self.worked
        _write(self.path, {"worked_s": self.worked, "lifted": self.lifted})


WAIT_S = 60.0
WORK = "AT-WORK.json"
"""In the folder of runs: what works on the card without a pair's state folder, the speed test or the pause's check. Those end at a pause by hand, and take the file away."""


def at_work(runs, what):
    """Says that ``what`` is about to go to the card, or with None that it has left it. A pause by hand is looked for after that: then the button sees this, or this sees the button."""
    path = os.path.join(runs, WORK)
    if what is None:
        _remove(path)
    else:
        import psutil

        _write(path, {"what": what, "t": time.time(), "pid": os.getpid(), "created": psutil.Process().create_time()})


def _working(runs):
    """What works there, or None: also when its process is gone, as after a power cut."""
    try:
        with open(os.path.join(runs, WORK), encoding="utf-8") as f:
            got = json.load(f)
        what, pid, created = str(got["what"]), int(got["pid"]), float(got["created"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    try:
        import psutil
    except ImportError:  # the Mac's own Python: it can't look, so it believes the file
        return what
    try:
        return what if abs(psutil.Process(pid).create_time() - created) < 1.0 else None
    except psutil.NoSuchProcess:
        return None
    except psutil.Error:
        return what


def button(what, state, wait_s=WAIT_S, say=print):
    """What the two buttons do, and `status`. The exit code: 0 when it is as asked for."""
    if not os.path.isdir(state):
        say("There is no run in %s." % state)
        return 2
    if what == "status":
        was = paused(state)
        say("Paused (%s) since %s; the card is %s." % (was["text"] or was["why"], time.strftime("%Y-%m-%d %H:%M", time.localtime(was["t"])), "free" if is_free(state) else "still in use") if was else "Not paused.")
        return 0
    if what == "go-on":
        was = go_on(state)
        if was and _unwatched(state, was):
            say("Your pause is lifted, but the runs wait: the program that sees whether the PC is in use has been silent for more than %.0f minutes. They go on by themselves once it reports again." % BLIND_MIN)
            return 0
        say("The training goes on. It takes about a minute to be back on the card." if was else "It wasn't paused.")
        return 0
    if what != "pause":
        say("pause, go-on or status, not %r" % what)
        return 2
    say("Saving both runs ..." if pause(state) else "It is paused already.")
    end = time.time() + wait_s
    while not is_free(state) and time.time() < end:
        time.sleep(0.2)
    if is_free(state):
        say("Paused: the graphics card is free. It stays paused, also after a restart, until you use \"go on\".")
        return 0
    say("The pause is noted, but the runs haven't said yet that they left the card. If none is running that is fine: they won't start before \"go on\".")
    return 1


def _unwatched(state, was):
    """Whether the scheduler will pause again at its next look, because the PC's watcher is silent."""
    try:
        with open(os.path.join(state, "status.json"), encoding="utf-8") as f:
            silent = json.load(f).get("unheard_min") or 0
    except (OSError, ValueError):
        silent = 0
    return was["why"] == BLIND or silent >= BLIND_MIN


def press(what, runs, wait_s=WAIT_S, say=print):
    """What the two buttons do for all pairs in the folder ``runs``: `button` for each (its ``state-*``) whose training isn't over, and a pause of the folder itself, which a pair that starts later takes over
    (`Scheduler.by_hand`) and "go on" lifts. The worst exit code."""
    if not os.path.isdir(runs):
        say("There are no runs in %s." % runs)
        return 2
    lifted = pause(runs, text="the button") if what == "pause" else go_on(runs) if what == "go-on" else None  # first: a pair that begins just now has its folder by then, or sees this
    states = [os.path.join(runs, n) for n in sorted(os.listdir(runs)) if n.startswith("state-")]
    going = [s for s in states if paused(s) or not over(s)]
    codes, work = [button(what, s, wait_s, say) for s in going], _working(runs)
    if what == "pause":
        if work:
            say("%s ends now. It has to be started again later, and so has a training that was queued behind it ..." % work)
            end = time.time() + wait_s
            while _working(runs) and time.time() < end:
                time.sleep(0.2)
            codes.append(1 if _working(runs) else 0)
            say("It hasn't said yet that it left the card." if codes[-1] else "It has left the graphics card.")
        if not codes:
            say("No training is on the graphics card now.")
        say("A pair that is queued or starts later waits too, until you use \"go on\".")
    elif not codes and what in ("go-on", "status"):
        say(("The pause is lifted: a pair that starts now trains at once." if lifted else "Nothing was paused.") if what == "go-on" else "Paused: a pair that starts later waits." if paused(runs) else "Not paused, and no training is going on.")
    elif not codes:
        return button(what, runs, wait_s, say)
    return max(codes, default=0)


def over(state):
    """Whether the training there has come to its end, as its last status says."""
    try:
        with open(os.path.join(state, "status.json"), encoding="utf-8") as f:
            return json.load(f)["stage"] == "done"
    except (OSError, ValueError, KeyError):  # nothing yet, or being written
        return False


if __name__ == "__main__":
    sys.exit(press(*sys.argv[1:3]) if len(sys.argv) == 3 else button("", "."))
