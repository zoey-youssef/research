"""Whether the user is using the PC, and when a run must leave the card for that and may come back. Standard library only.

A watcher on TheaterPC (claude-skills, winpc-watcher.ps1) writes a small status file every few seconds: "busy" while a game runs or something fills the screen, else "idle". `Watch` reads it on a run's
own beat and says what to do. How the run pauses and keeps its pauses is its own affair (README.md, "Leaving the card while the user uses the PC").

    python pcuse.py [status file]     prints what it says now"""

from __future__ import annotations

import sys
import time

STATUS = r"C:\ProgramData\winpc\status.txt"
IDLE_S, EVERY_S = 300.0, 5.0
"""Going on takes so many seconds of "idle" without a break. The file is read at most every so many."""
QUIET_S, LOST_S = 60.0, 300.0
"""For so long without a usable report, what was last said still counts: Windows refuses a read while the file is being replaced. After so long nobody knows when the user is done: `alarm`."""
AHEAD_S = 120.0
"""A report from further ahead than this isn't trusted."""
BUSY, IDLE = "busy", "idle"
PAUSE, GO_ON = "pause", "go on"
REASON = "pc-in-use"
"""What a run may call the pauses that come from here, to tell them from all others."""


def report(path=STATUS, now=None):
    """(state, when it was written, what it says): `BUSY`, `IDLE`, or None for a missing, old, odd or unsure report. Old is what `winpc` calls stale: over 3 intervals and 30 s."""
    now = time.time() if now is None else now
    try:
        with open(path, encoding="utf-8-sig") as f:
            got = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line)
        at, every = int(got["epoch"]), int(got["interval"])
    except (OSError, ValueError, KeyError) as e:
        return None, None, "no readable report (%s)" % type(e).__name__
    if not -AHEAD_S <= now - at <= 3 * every + 30:
        return None, at, "an old report" if now > at else "a report from the future"
    state, why = got.get("state"), got.get("reason") or "no reason given"
    return (state, at, why) if state in (BUSY, IDLE) else (None, at, "it says %s: %s" % (state, why))


class Watch:
    """``path``: the status file, or None: then nothing ever happens. ``log``: gets a line when there has been no usable report for ``quiet_s``, and when there is one again. ``alarm``: gets one when that
    lasts ``lost_s`` in a pause for the user, which nobody would end then. ``now``: the clock."""

    def __init__(self, path=STATUS, *, log, alarm, idle_s=IDLE_S, every_s=EVERY_S, quiet_s=QUIET_S, lost_s=LOST_S, now=time.time):
        self.path, self.log, self.alarm, self.now = path, log, alarm, now
        self.idle_s, self.every_s, self.quiet_s, self.lost_s = idle_s, every_s, quiet_s, lost_s
        self.looked, self.heard, self.idle_since, self.unsure, self.told = None, now(), None, False, False

    def look(self, ours):
        """What to do now: (`PAUSE`, why), (`GO_ON`, why) or None. ``ours``: whether the run is in a pause that came from here. `PAUSE` comes at every look while the user is there; `GO_ON` only with
        ``ours``, so a pause made by hand or by a fault is never ended. An unusable report changes nothing; after ``quiet_s`` of them the idle time counts anew."""
        now = self.now()
        if self.path is None or self.looked is not None and 0 <= now - self.looked < self.every_s:
            return None
        self.looked = now
        state, at, why = report(self.path, now)
        if state is None:
            silent = now - self.heard
            if silent >= self.quiet_s and not self.unsure:
                self.log("the PC's watcher, for %.0f s: %s. Nothing changes for it" % (silent, why))
                self.idle_since, self.unsure = None, True
            if ours and silent >= self.lost_s and not self.told:
                self.alarm("paused while the PC is used, and its watcher can't say when that ends (%s): somebody must look" % why)
                self.told = True
            return None
        self.heard = now
        if self.unsure:
            self.log("the PC's watcher is back: %s" % state)
        self.unsure = self.told = False
        if state == BUSY:
            self.idle_since = None
            return PAUSE, why
        if self.idle_since is None:
            self.idle_since = at
        return (GO_ON, "idle for %.0f s" % (at - self.idle_since)) if ours and at - self.idle_since >= self.idle_s else None


def main(argv):
    state, at, why = report(*argv[:1])
    print("%s (%s)%s" % (state or "unknown", why, "" if at is None else ", written %.0f s ago" % (time.time() - at)))
    return 0 if state else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
