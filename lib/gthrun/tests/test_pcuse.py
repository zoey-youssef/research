"""gthrun.pcuse with a made-up status file and clock."""

import pytest

from gthrun import pcuse

T = 1_800_000_000


class Pc:
    """The run's side: a clock, the watcher's file, and the pause that a run would keep."""

    def __init__(self, path):
        self.path, self.t, self.logs, self.alarms, self.pause = str(path), T, [], [], None
        self.watch = pcuse.Watch(self.path, log=self.logs.append, alarm=self.alarms.append, now=lambda: self.t)

    def write(self, state, at=None, interval=15, reason="r=1"):
        with open(self.path, "w", encoding="utf-8", newline="\n") as f:
            f.write("state=%s\nreason=%s\nupdated=x\nepoch=%d\ninterval=%d\n" % (state, reason, self.t if at is None else at, interval))

    def beat(self):
        got = self.watch.look(self.pause == pcuse.REASON)
        if got and got[0] == pcuse.PAUSE and self.pause is None:
            self.pause = pcuse.REASON
        elif got and got[0] == pcuse.GO_ON:
            assert self.pause == pcuse.REASON
            self.pause = None
        return got

    def play(self, state, seconds):
        """The watcher writes ``state`` every 15 s for so long; the run looks every 5."""
        for k in range(0, seconds, 5):
            if k % 15 == 0 and state:
                self.write(state)
            self.beat()
            self.t += 5


@pytest.fixture
def pc(tmp_path):
    return Pc(tmp_path / "status.txt")


def test_a_film_with_a_short_break(pc):
    pc.play("idle", 60)
    assert pc.pause is None
    pc.play("busy", 15)
    assert pc.pause == pcuse.REASON
    pc.play("busy", 600)
    pc.play("idle", 120)
    pc.play("busy", 15)
    pc.play("idle", 285)
    assert pc.pause == pcuse.REASON, "the idle time didn't begin anew after the break"
    pc.play("idle", 30)
    assert pc.pause is None and not pc.logs and not pc.alarms


@pytest.mark.parametrize("why", ["user", "memory"])
def test_other_pauses_are_never_ended(pc, why):
    pc.play("busy", 60)
    pc.pause = why  # by hand, or by a fault, while the PC is used
    pc.play("idle", 3600)
    assert pc.pause == why


def test_a_start_while_busy_says_pause_at_once(pc):
    pc.write("busy", reason="fullscreen: firefox")
    assert pc.watch.look(False) == (pcuse.PAUSE, "fullscreen: firefox")


def test_an_old_report_changes_nothing(pc):
    pc.play("idle", 30)
    pc.write("busy", at=pc.t - 76)
    pc.play(None, 400)
    assert pc.pause is None and len(pc.logs) == 1 and not pc.alarms
    pc.play("busy", 15)
    assert pc.pause == pcuse.REASON and len(pc.logs) == 2
    pc.play(None, 3600)  # the watcher dies during the film
    assert pc.pause == pcuse.REASON and len(pc.alarms) == 1 and len(pc.logs) == 3
    pc.play("idle", 330)
    assert pc.pause is None and len(pc.alarms) == 1


def test_idle_counts_anew_after_a_gap_in_the_reports(pc):
    pc.play("busy", 15)
    pc.play("idle", 240)
    pc.play("unknown", 75)
    pc.play("idle", 285)
    assert pc.pause == pcuse.REASON and len(pc.logs) == 2 and not pc.alarms
    pc.play("idle", 30)
    assert pc.pause is None


@pytest.mark.parametrize("fault", ["refused", "half", "unknown"])
def test_a_moment_without_a_report_is_no_news(pc, monkeypatch, fault):
    """Windows refuses a read while the watcher replaces the file; the five minutes go on, and nobody is told."""
    pc.play("busy", 15)
    pc.play("idle", 240)
    if fault == "refused":
        with monkeypatch.context() as m:
            m.setattr("builtins.open", lambda *a, **k: (_ for _ in ()).throw(PermissionError(13, "in use")))
            pc.play(None, 15)
    elif fault == "half":
        with open(pc.path, "w", encoding="utf-8") as f:
            f.write("state=id")
        pc.play(None, 15)
    else:
        pc.play("unknown", 15)
    assert pc.pause == pcuse.REASON
    pc.play("idle", 60)
    assert pc.pause is None and not pc.logs and not pc.alarms


def test_somebody_is_told_only_after_five_minutes(pc):
    pc.play("busy", 15)
    pc.play("unknown", 295)
    assert pc.pause == pcuse.REASON and not pc.alarms
    pc.play("unknown", 15)
    assert len(pc.alarms) == 1
    pc.play("unknown", 3600)
    assert pc.pause == pcuse.REASON and len(pc.alarms) == 1


def test_unusable_reports(pc):
    assert pcuse.report(pc.path, T)[:2] == (None, None)
    for text in ("", "state=busy\n", "state=busy\nepoch=x\ninterval=15\n", "\x00"):
        with open(pc.path, "w", encoding="utf-8") as f:
            f.write(text)
        assert pcuse.report(pc.path, T)[:2] == (None, None), text
    with open(pc.path, "wb") as f:
        f.write(b"\xff\xfe\x80")
    assert pcuse.report(pc.path, T)[:2] == (None, None)
    for state, age, want in (("busy", 75, "busy"), ("busy", 76, None), ("idle", -120, "idle"), ("idle", -121, None), ("unknown", 0, None), ("Busy", 0, None)):
        pc.write(state, at=T - age)
        assert pcuse.report(pc.path, T)[0] == want, (state, age)


def test_without_a_file_to_read_nothing_happens(pc):
    w = pcuse.Watch(None, log=pc.logs.append, alarm=pc.alarms.append)
    assert w.look(True) is None and w.look(False) is None and not pc.logs + pc.alarms


def test_it_looks_no_more_often_than_asked(pc):
    pc.write("busy")
    assert pc.watch.look(False) and pc.watch.look(False) is None
    pc.t += 5
    assert pc.watch.look(False)


def test_the_command(pc, capsys):
    assert pcuse.main([pc.path]) == 1 and "unknown" in capsys.readouterr().out
