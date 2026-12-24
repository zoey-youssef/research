"""The scheduler's judging of the trial (`Scheduler.trial`): whatever goes wrong in it, the runs go on and a message says so."""

import copy
import os
import tempfile
import types

from checks import check_marks

KIND = "hand-worked"
WHAT = "two runs past the trial's last step are judged once; an error in the judging is written down and sent, and doesn't end the scheduler; a run that stopped before that step means one message that nothing can be judged, and the trial is judged after all when it goes on"


def scheduler(d, logs, sc):
    """A `Scheduler` over made-up logs, with only what `trial` needs."""
    from boss import progress, scheduler

    for name, files in logs["runs"].items():
        os.makedirs(os.path.join(d, "runs", name))
        for f, rows in files.items():
            progress.append(os.path.join(d, "runs", name, f + ".jsonl"), *rows)
    for f, rows in logs["shared"].items():
        progress.append(os.path.join(d, f + ".jsonl"), *rows)
    s = object.__new__(scheduler.Scheduler)
    s.ctx = types.SimpleNamespace(scale=types.SimpleNamespace(**{**vars(sc), "status_every_s": 0.0}), d={"device": "cuda"}, runs={"a": 1, "b": 2}, path=lambda *p: os.path.join(d, *p), run_dir=lambda n: os.path.join(d, "runs", n))
    s.log, s.judged, s.last_trial = lambda _: None, False, 0.0
    return s


def run(smoke):
    from boss import progress, settings

    sc = settings.SMOKE
    good = check_marks.made_up(sc)
    for spoil, passed, words in ((lambda x: None, True, "every mark is met"), (lambda x: x["runs"]["a"]["curve"][9].pop("sps_recent"), False, "KeyError"), (lambda x: x["runs"]["a"]["resumes"][0].pop("cause"), False, "KeyError")):
        logs = copy.deepcopy(good)
        spoil(logs)
        with tempfile.TemporaryDirectory() as d:
            s = scheduler(d, logs, sc)
            for _ in range(3):
                s.trial()
            s.judged = False  # as after a restart
            s.trial()
            found, sent = progress.read_json(s.ctx.path("trial.json")), progress.read_jsonl(s.ctx.path("alarms.jsonl"))
            assert found["passed"] == passed and len(sent) == 1 and words in sent[0]["text"], (found, sent)
    logs = copy.deepcopy(good)
    late = [r for r in logs["runs"]["b"]["curve"] if r["step"] > 0.5 * sc.trial_steps]
    logs["runs"]["b"]["curve"] = logs["runs"]["b"]["curve"][: -len(late)]
    with tempfile.TemporaryDirectory() as d:
        s = scheduler(d, logs, sc)
        s.trial()
        assert not os.path.exists(s.ctx.path("trial.json"))
        stopped = s.file("b", "halted.json")
        progress.write_json(stopped, {"t": 0, "why": "not finite", "text": ""})
        for _ in range(3):
            s.trial()
        found, sent = progress.read_json(s.ctx.path("trial.json")), progress.read_jsonl(s.ctx.path("alarms.jsonl"))
        assert not found["passed"] and len(sent) == 1 and "b stopped before the trial's last step" in sent[0]["text"], (found, sent)
        os.remove(stopped)
        s.trial()
        progress.append(s.file("b", "curve.jsonl"), *late)
        s.trial()
        found, sent = progress.read_json(s.ctx.path("trial.json")), progress.read_jsonl(s.ctx.path("alarms.jsonl"))
        assert found["passed"] and len(sent) == 2, (found, sent)
    return "judged once; 2 errors and a stopped run said, and none ends the scheduler"
