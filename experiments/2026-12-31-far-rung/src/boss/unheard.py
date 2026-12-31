"""How long the PC's watcher has given no usable report (`gthrun.pcuse.report`), and what follows. Without one the automatic pause is off, and `pcuse.Watch` changes nothing for it."""

from __future__ import annotations

ALARM_S, LEAVE_S = 300.0, 900.0
"""After so long without a report somebody is told; after so long the runs leave the card until there is one again."""
STEP_S = 30.0
"""The most that one look adds: a PC that wakes from sleep has an old report, and its watcher gets the time to write a new one."""
TELL, LEAVE = "tell", "leave"


class Unheard:
    """``watch``: the `pcuse.Watch` whose reports count. Without a path nothing ever happens."""

    def __init__(self, watch, times=(ALARM_S, LEAVE_S)):
        self.watch, (self.alarm_s, self.leave_s) = watch, times
        self.heard, self.at, self.silent, self.told = None, None, 0.0, False

    def look(self):
        """`TELL`, once in a silence; `LEAVE`, at every look from ``leave_s`` on; or None. After the watch's own look."""
        now = self.watch.now()
        if self.watch.path is None:
            return None
        if self.heard != self.watch.heard:
            self.heard, self.silent, self.told = self.watch.heard, 0.0, False
        else:
            self.silent += min(max(now - self.at, 0.0), STEP_S)
        self.at = now
        if self.silent >= self.alarm_s and not self.told:
            self.told = True
            return TELL
        return LEAVE if self.silent >= self.leave_s else None
