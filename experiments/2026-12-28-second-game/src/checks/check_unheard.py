"""The PC's watcher gives no usable report: neither stage begins, and the scheduler says so after five minutes and leaves the card after fifteen, until it is back. With a made-up clock; the made-up pause check
(`boss.pausing`) does the same with real trainers."""

import os
import tempfile
import types

KIND = "planted fault"
WHAT = "a missing, an old and a broken report of the PC's watcher, each: no speed test and no training begins; an alarm at 5 min and no pause before 15; then a pause that ends 5 min after the watcher is back, and that a use of the PC or the button takes over; a short gap or a PC that slept does nothing; the speed test ends"

BAD = ("missing", "old", "broken")


def spoil(path, bad, now):
    if bad == "missing":
        os.path.exists(path) and os.remove(path)
    else:
        with open(path, "w", encoding="utf-8") as f:
            f.write("state=idle\nreason=none\nepoch=%d\ninterval=15\n" % (now - 3600) if bad == "old" else "state=idle\nepoch=soon\n")


class Case:
    """A scheduler with nothing but its watcher and its pauses, looked at every second of a made-up clock."""

    def __init__(self, folder, deadline=None):
        from boss import control, scheduler, unheard
        from gthrun import pcuse

        self.t, self.folder, self.path, self.said = 1_800_000_000.0, folder, os.path.join(folder, "watcher.txt"), []
        s = self.s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        s.ctx, s.log = types.SimpleNamespace(state=folder, d={"deadline": deadline}), lambda _: None
        s.alarm = lambda kind, text, run=None: self.said.append((kind, text))
        s.pc = pcuse.Watch(self.path, log=s.log, alarm=lambda text: s.why() == control.BLIND or s.alarm("watcher", text), now=lambda: self.t)
        s.unheard = unheard.Unheard(s.pc)

    def go(self, seconds, says=None):
        """``says``: the watcher's word all the time, or None: its file stays as it is."""
        for _ in range(int(seconds)):
            self.t += 1
            if says:
                with open(self.path, "w", encoding="utf-8") as f:
                    f.write("state=%s\nreason=made up\nepoch=%d\ninterval=15\n" % (says, self.t))
            self.s.in_use()
        return self.s.why()


def silences():
    from boss import control, scheduler, settings
    from gthrun import pcuse

    for bad in BAD:
        with tempfile.TemporaryDirectory() as folder:
            c = Case(folder)
            assert c.go(600, "idle") is None and not c.said
            spoil(c.path, bad, c.t)
            assert c.go(290) is None and not c.said, (bad, c.said)
            assert c.go(20) is None and [k for k, _ in c.said] == ["watcher"] and "no usable report for 5 min" in c.said[0][1], (bad, c.said)
            assert c.go(580) is None and len(c.said) == 1, (bad, c.said)
            assert c.go(20) == control.BLIND and len(c.said) == 2 and "the runs are paused" in c.said[1][1], (bad, c.said)
            assert c.go(7200) == control.BLIND and len(c.said) == 2, (bad, c.said)
            assert c.go(290, "idle") == control.BLIND and c.go(20, "idle") is None and len(c.said) == 2, (bad, "it didn't go on by itself")
            spoil(c.path, bad, c.t)
            assert c.go(920) == control.BLIND and len(c.said) == 4, "a second silence isn't told"
            assert c.go(10, "busy") == pcuse.REASON and c.go(200, "idle") == pcuse.REASON and c.go(120, "idle") is None, "a use of the PC doesn't take over"
            spoil(c.path, bad, c.t)
            assert c.go(920) == control.BLIND and control.pause(folder) and c.go(2000, "idle") == control.USER, "the button doesn't take over"
            control.go_on(folder)
            had = len(c.said)
            c.go(10, "idle")
            spoil(c.path, bad, c.t)
            c.go(200)
            c.t += 8 * 3600  # it slept
            assert c.go(60) is None and c.go(400, "idle") is None and len(c.said) == had, "a short gap, or a sleep, counts as a silence"
        with tempfile.TemporaryDirectory() as folder:  # in a pause for the PC's use its own message comes, once, and the reason stays
            c = Case(folder)
            c.go(60, "busy")
            spoil(c.path, bad, c.t)
            assert c.go(2000) == pcuse.REASON and len(c.said) == 1 and "somebody must look" in c.said[0][1], (bad, c.said)
        with tempfile.TemporaryDirectory() as folder:
            c = Case(folder, deadline=1)
            spoil(c.path, bad, c.t)
            try:
                c.go(400)
            except scheduler.Stop as e:
                assert (e.outcome, e.code) == (control.BLIND, settings.MEASURE_EXIT) and not c.said
            else:
                raise AssertionError("the speed test goes on without a watcher")


def refusals():
    import time

    from boss import stage
    from gthrun import pcuse

    was, wait = pcuse.STATUS, stage.WATCHER_S
    with tempfile.TemporaryDirectory() as folder:
        path = pcuse.STATUS = os.path.join(folder, "watcher.txt")
        stage.WATCHER_S = 0.2
        args = lambda resume=False: types.SimpleNamespace(device="cuda", gates_clear=True, resume=resume, pair="b", every=4, start=None)  # noqa: E731
        begin = (lambda: stage.measure(args(), folder, folder, {}), lambda: stage.refuse(args(), folder, folder, {}), lambda: stage.refuse(args(True), folder, folder, {}))

        def why(f):
            """What stops it. ``folder`` is no checkout: past the watcher something else does."""
            try:
                f()
            except SystemExit as e:
                return str(e)
            except Exception as e:  # noqa: BLE001
                return type(e).__name__
            raise AssertionError("it began")

        try:
            for bad in BAD:
                spoil(path, bad, time.time())
                assert all("no usable report" in why(f) for f in begin), (bad, [why(f) for f in begin])
            with open(path, "w", encoding="utf-8") as f:
                f.write("state=idle\nreason=none\nepoch=%d\ninterval=15\n" % time.time())
            assert not any("no usable report" in why(f) for f in begin), "a good report is refused"
        finally:
            pcuse.STATUS, stage.WATCHER_S = was, wait


def cut_off():
    """A resume of a job that was cut off before its first line begins anew; any other goes on, or is refused."""
    from boss import stage

    with tempfile.TemporaryDirectory() as folder:
        ledger, state = os.path.join(folder, "ledger"), os.path.join(folder, "state")
        assert stage.unbegun(ledger, state)
        os.makedirs(state)
        assert not stage.unbegun(ledger, state)
        open(ledger, "w").close()
        assert not stage.unbegun(ledger, state)
        os.rmdir(state)
        assert not stage.unbegun(ledger, state)


def run(smoke):
    silences()
    cut_off()
    refusals()
    return "3 kinds of silence in 3 places, 9 starts refused"
