"""The trial's pass marks (`boss.marks`): each is met by a run that meets it, and missed by the same run with one thing wrong."""

import copy
import os
import tempfile
import types

KIND = "hand-worked"
WHAT = "a made-up trial that meets every mark passes; with one thing wrong at a time exactly that mark is missed: a pay that doesn't match, a bonus for outlasting, too few kills, randomness that doesn't fall, collapses or sticks to one action, a critic that explains too little of full or of late games, a lost or a repeated iteration, a load that isn't exact, too much lost in a pause or a kill, no kill or no pause, times missing, a slow run, memory over the limit or growing toward it. Steady memory passes with noise and with trainers that have just begun, and leaks are found; the kill's points and its sign apart are counted without cancelling"


def sums(y, v):
    """As `boss.truth.NAMES`."""
    return [len(y), float(y.sum()), float((y**2).sum()), float((y - v).sum()), float(((y - v) ** 2).sum())]


def made_up(sc):
    """The logs of two runs of the trial: {run: {file: rows}}, and the shared ones."""
    import numpy as np
    from boss import settings

    n, first = (sc.critic_steps + sc.trial_steps) // sc.batch + 5, sc.critic_steps // sc.batch
    rng = np.random.default_rng(0)
    y = rng.normal(size=200)

    parts = lambda noise: sums(y, y + noise * rng.normal(size=200))  # noqa: E731

    good = {"full": parts(0.2), "late": parts(0.7)}
    runs = {}
    for r in ("a", "b"):
        rows = [{"iteration": i, "global_step": i * sc.batch, "step": (i - first) * sc.batch, "t": 1000.0 + i, "critic_only": i <= first, "entropy_move_shot": 2.4 if i <= first else 2.4 - 0.2 * (i - first) / (n - first), "commonest_action": 0.2, "sps_recent": 900.0, "truth": good} for i in range(1, n + 1)]
        episodes = [{"global_step": 5 * sc.batch, "return": 10.0 - 1.0, "terms": {"stage": 1, "first_kill": 1, "lost": 1, "clears": 1, "kills": 1}} for _ in range(settings.KILLS_LEAST)] + [{"global_step": 6 * sc.batch, "return": -1.0, "terms": {"first_wait": 1, "lost": 1, "shut_scroll": 9, "points_alone": 0, "sign_alone": 1, "clears": 1, "kills": 0}} for _ in range(settings.OUTLASTED_LEAST)]
        runs[r] = {"curve": rows, "episodes": episodes, "times": [{"kind": "iteration", "iteration": i, "cpu": {"x": 1}, "gpu": {"x": 1}} for i in range(1, n + 1)], "resumes": [{"iteration": 9, "lost": 1, "exact": True, "cause": "pause"}, {"iteration": 20, "lost": 60, "exact": True, "cause": "kill"}, {"iteration": 30, "lost": 0, "exact": None, "cause": "left"}]}
    shared = {"pauses": [{"what": "pause"}, {"what": "go on"}], "memory": [{"t": 1000.0 + i, "private_gb": 12.0, "gpu_gb": 6.0, "running": ["a", "b"], "youngest_s": 1000.0} for i in range(1, n + 1)]}
    return {"runs": runs, "shared": shared}


def judge(logs, sc):
    from boss import marks, progress

    with tempfile.TemporaryDirectory() as d:
        for name, files in logs["runs"].items():
            os.makedirs(os.path.join(d, name))
            for f, rows in files.items():
                progress.append(os.path.join(d, name, f + ".jsonl"), *rows)
        for f, rows in logs["shared"].items():
            progress.append(os.path.join(d, f + ".jsonl"), *rows)
        ctx = types.SimpleNamespace(scale=sc, d={"device": "cuda"}, runs={"a": 1, "b": 2}, path=lambda *p: os.path.join(d, *p), run_dir=lambda n: os.path.join(d, n))
        found = marks.judge(ctx)
    assert found["passed"] == (not marks.missed(found))
    return marks.missed(found)


def memory(settings):
    """Growth on the full trial's scale: 60 looks a minute apart, two trainers killed on the way. Steady memory passes with every noise, and with the looks of trainers that have just
    begun; a leak is found. The limits hold for every look, those left out of the growth included."""
    import numpy as np
    from boss import marks

    sc, rng = settings.FULL, np.random.default_rng(0)

    def looks(noise, leak=0.0):
        out = []
        for i in range(80):
            young = 60.0 * (i - 40) if i >= 40 else 60.0 * (i + 1)
            filling = 40 <= i < 43  # one was killed and fills its memory again
            out.append({"t": i, "running": ["a"] if i == 40 else ["a", "b"], "youngest_s": young, "gb": 6.5 + leak * i / 20 + noise * rng.normal() - 3.0 * filling})
        return out

    at = lambda t: t * sc.trial_steps / 80  # noqa: E731
    leads = lambda *how: marks.grown(looks(*how), "gb", sc, at, 2)  # noqa: E731
    for noise in (0.0, 0.05, 0.1, 0.2):
        over = sum(leads(noise)[1] > settings.GPU_STOP_GB for _ in range(200))
        assert over <= 4, "steady memory with noise %g fails %d of 200 times" % (noise, over)
    for noise, leak in ((0.0, 0.02), (0.05, 0.1), (0.1, 0.2)):
        found = sum(leads(noise, leak)[1] > settings.GPU_STOP_GB for _ in range(200))
        assert found >= 180, "a leak of %g GB per 1M steps with noise %g is found %d of 200 times" % (leak, noise, found)
    high = looks(0.0)
    high[41]["gb"] = 9.1
    assert marks.grown(high, "gb", sc, at, 2)[0] == 9.1
    assert marks.grown(looks(0.0)[:40], "gb", sc, at, 2)[1] is None, "growth from too few looks"


def apart(settings):
    """The points without the sign and the outlasted boss without it are counted each by itself, and don't cancel."""
    from boss import marks

    game = lambda at, **terms: {"global_step": at, "return": 0.0, "terms": terms}  # noqa: E731
    got = marks.paid([game(1, points_alone=1), game(2, clears=1, first_wait=1), game(3, clears=1, first_wait=1, sign_alone=1), game(4, sign_alone=2)])
    assert [(got[k]["times"], got[k]["first_games_at_step"]) for k in ("points_without_sign", "outlasted_without_sign", "sign_without_points")] == [(1, [1]), (1, [2]), (2, [4])], got


def run(smoke):
    from boss import settings

    sc = settings.SMOKE
    good = made_up(sc)
    assert judge(good, sc) == [], judge(good, sc)
    a = lambda logs, f: logs["runs"]["a"][f]  # noqa: E731
    late = lambda logs: [r for r in a(logs, "curve") if r["step"] > sc.trial_steps * 3 / 4]  # noqa: E731
    policy = lambda logs: [r for r in a(logs, "curve") if not r["critic_only"]]  # noqa: E731

    def each(rows, **new):
        for r in rows:
            r.update(copy.deepcopy(new))

    noise = lambda logs, kind: [r.update(truth={**r["truth"], kind: spoilt}) for spoilt in [weak()] for r in late(logs)]  # noqa: E731

    def weak():
        import numpy as np

        rng = np.random.default_rng(1)
        return sums(rng.normal(size=200), rng.normal(size=200))

    wrong = (
        ("reward", lambda x: a(x, "episodes")[0].update({"return": 9.5})),
        ("reward", lambda x: a(x, "episodes")[-1].update({"return": 9.0, "terms": {"first_wait": 1, "lost": 1, "stage": 1, "clears": 1}})),
        ("reward", lambda x: a(x, "episodes")[0].update({"return": -1.0, "terms": {"first_kill": 1, "lost": 1}})),
        ("reward", lambda x: a(x, "episodes")[-1].update({"return": 1.84, "terms": {**a(x, "episodes")[-1]["terms"], "scroll": 284, "shut_paid": 21}})),  # it matches its own counts
        ("reward", lambda x: a(x, "episodes").pop(0)),
        ("reward", lambda x: a(x, "episodes").pop()),
        ("randomness falls", lambda x: each(policy(x), entropy_move_shot=2.38)),
        ("no collapse", lambda x: policy(x)[3].update(entropy_move_shot=0.99)),
        ("no collapse", lambda x: policy(x)[3].update(commonest_action=0.51)),
        ("critic", lambda x: noise(x, "full")),
        ("critic at the boss", lambda x: noise(x, "late")),
        ("pause and kill", lambda x: a(x, "curve").pop(7)),
        ("pause and kill", lambda x: a(x, "curve").insert(7, dict(a(x, "curve")[7]))),
        ("pause and kill", lambda x: a(x, "resumes")[0].update(exact=False)),
        ("pause and kill", lambda x: a(x, "resumes")[1].update(lost=101)),
        ("pause and kill", lambda x: a(x, "resumes").pop(1)),
        ("pause and kill", lambda x: a(x, "resumes")[0].update(lost=60)),  # the limit of a pause, also beside a kill
        ("pause and kill", lambda x: a(x, "resumes")[2].update(lost=2)),
        ("pause and kill", lambda x: a(x, "resumes").pop(0)),
        ("time log", lambda x: [t.update(gpu=None) for t in a(x, "times")[:3]]),
    )
    for want, spoil in wrong:
        logs = copy.deepcopy(good)
        spoil(logs)
        got = judge(logs, sc)
        assert got == ["a: " + want], (want, got)
    both = (
        ("speed", lambda x: [each(r["curve"], sps_recent=799.0) for r in x["runs"].values()]),
        ("memory", lambda x: x["shared"]["memory"][5].update(gpu_gb=9.1)),
        ("memory", lambda x: x["shared"]["memory"][5].update(private_gb=24.1)),
        ("memory", lambda x: [m.update(private_gb=12.0 + 0.4 * i) for i, m in enumerate(x["shared"]["memory"])] and x["shared"]["memory"]),
    )
    long = settings.dataclasses.replace(sc, length=100 * sc.length)
    for want, spoil in both:
        logs = copy.deepcopy(good)
        spoil(logs)
        assert judge(logs, long) == [want], (want, judge(logs, long))
    logs = copy.deepcopy(good)
    logs["shared"]["pauses"] = []
    assert judge(logs, sc) == ["a: pause and kill", "b: pause and kill"]
    # Never past the trial's last step: what comes later doesn't count.
    logs = copy.deepcopy(good)
    each([r for r in a(logs, "curve") if r["step"] > sc.trial_steps], entropy_move_shot=0.1)
    a(logs, "episodes").append({"global_step": 10**9, "return": 99.0, "terms": {}})
    assert judge(logs, sc) == []
    memory(settings)
    apart(settings)
    return "%d ways to miss a mark, each found" % (len(wrong) + len(both) + 1)
