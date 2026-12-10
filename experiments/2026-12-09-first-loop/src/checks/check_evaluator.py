"""The evaluator's paths that only a long run reaches (review 1, M3 and L5): the backlog skip,
a job that fails, the multi-game split, and a failed load check stopping the run. Driven
with threads and stub jobs (pipeline.Evaluator's ``executor`` and ``run_fn``)."""

import concurrent.futures as cf
import os
import tempfile
import threading
import types

KIND = "assertion"
WHAT = "a queued 5-game evaluation is skipped when a newer one waits and clip/final/gate jobs never are; a job failing once is retried, twice is recorded as failed and not valid; the last run's held final job waits for the drain, which splits it by seed and merges it in seed order; a perturbed reference logit fails the load check, and LoadCheckFailed escapes pump and drain; set_priority replaces the background process only once its job is done"

GAME = dict(stage=0, score=1, frames=10, cleared=0, lives_lost=3, truncated=0)


def run(smoke):
    import numpy as np
    import torch

    import model
    import pipeline

    with tempfile.TemporaryDirectory() as d:
        sc = types.SimpleNamespace(pool=3, eval_threads=1)
        lines = []
        ctx = types.SimpleNamespace(scale=sc, state=d, progress=os.path.join(d, "progress"), log=lines.append)
        ctx.path = lambda *p: os.path.join(d, *p)
        gate = threading.Event()
        calls, fail = [], {}

        def stub(job):
            gate.wait(5)
            calls.append((job["kind"], job["nominal_step"], tuple(job["seeds"])))
            if fail.get((job["kind"], job["nominal_step"])):
                fail[(job["kind"], job["nominal_step"])] -= 1
                raise fail.get("error", RuntimeError)("stub failure")
            games = [dict(GAME, seed=s, score=s) for s in job["seeds"]]
            return {"kind": job["kind"], "snapshot_id": job["snapshot_id"], "games": games, "summary": {"games": len(games)}, "load_gap": 0.0, "seconds": 0.0}

        def job(kind, step, seeds=(1,)):
            side = os.path.join(d, "runs", "r", "snapshots", "%d.json" % step)
            os.makedirs(os.path.dirname(side), exist_ok=True)
            with open(side, "w") as f:
                f.write('{"snapshot_id": "s%d"}' % step)
            return {"kind": kind, "run": "r", "nominal_step": step, "snapshot_id": "s%d" % step, "seeds": seeds}

        ev = pipeline.Evaluator(ctx, executor=lambda n, torch_free=False: cf.ThreadPoolExecutor(n), run_fn=stub, low_priority=True)
        try:
            # Backlog: 1 runs (held by the gate), then 2, 3 and 4 wait: 2 and 3 are stale.
            gate.clear()
            ev.submit(job("eval5", 1))
            for k, s in (("eval5", 2), ("clip", 2), ("eval5", 3), ("final", 3), ("gate", 3), ("eval5", 4)):
                ev.submit(job(k, s))
            gate.set()
            ev.drain()
            ran = {(k, s) for k, s, _ in calls}
            assert ("eval5", 2) not in ran and ("eval5", 3) not in ran, calls
            assert {("eval5", 1), ("clip", 2), ("final", 3), ("gate", 3), ("eval5", 4)} <= ran, calls
            for s in (2, 3):
                r = pipeline.valid_result(ctx, "r", s, "eval5")
                assert r is not None and r["skipped"], r
            assert sum("skipped the 5-game" in m for m in lines) == 2, lines
            # Split and merge: the last run's 5-seed final (held: the idle background process
            # must not start it whole), drained over 3 workers and merged back in seed order.
            calls.clear()
            ev.submit(dict(job("final", 5, seeds=(1000, 1001, 1002, 1003, 1004)), hold=True))
            assert ev.inflight is None and len(ev.pending) == 1, (ev.inflight, ev.pending)
            ev.drain()
            assert sorted(len(sd) for k, _, sd in calls if k == "final") == [1, 2, 2], calls
            r = pipeline.valid_result(ctx, "r", 5, "final")
            assert [g["seed"] for g in r["games"]] == [1000, 1001, 1002, 1003, 1004], r
            assert r["summary"]["games"] == 5 and r["summary"]["score_mean"] == 1002.0, r["summary"]
            # A failure once is retried; twice is recorded as failed, not valid, and logged.
            fail.update({("eval5", 6): 1, ("eval5", 7): 2})
            ev.submit(job("eval5", 6))
            ev.drain()
            ev.submit(job("eval5", 7))
            ev.drain()
            assert pipeline.valid_result(ctx, "r", 6, "eval5") is not None
            assert pipeline.valid_result(ctx, "r", 7, "eval5") is None
            assert any("failed twice" in m for m in lines), lines
            # A failed load check stops the run, from the background job and from a drain.
            fail.update({("clip", 8): 1, ("final", 9): 1, "error": model.LoadCheckFailed})
            for kind, step, how in (("clip", 8, "pump"), ("final", 9, "drain")):
                # The drain case is held, so it fails in the drain's pool (`drain`'s re-raise),
                # not in the background process `drain` collects first.
                ev.submit(dict(job(kind, step), hold=how == "drain"))
                if how == "drain":
                    assert ev.inflight is None, ev.inflight
                try:
                    if how == "pump":
                        cf.wait([ev.inflight[0]])
                        ev.pump()
                    else:
                        ev.drain()
                except model.LoadCheckFailed:
                    pass
                else:
                    raise AssertionError("LoadCheckFailed didn't escape %s" % how)
                ev.pending.clear()
                ev.inflight = None
        finally:
            gate.set()
            ev.close()

        # run_now hands torch_free to the executor (the random baseline's torch-free pool;
        # check_spawn checks that pool's workers); the background executor is the torch one.
        asked = []

        def rec(n, torch_free=False):
            asked.append(torch_free)
            return cf.ThreadPoolExecutor(n)

        ev = pipeline.Evaluator(ctx, executor=rec, run_fn=stub, low_priority=True)
        try:
            assert ev.run_now(lambda x: x + 1, [1, 2], torch_free=True) == [2, 3]
            assert ev.run_now(lambda x: x, [1]) == [1]
        finally:
            ev.close()
        assert asked == [False, True, False], "the executors' torch_free: %s" % asked

        # set_priority (the pilot's evaluator rule): the background process is replaced, at
        # the new priority, only once its running job is done; the backlog counts it.
        made = []

        def rec2(n, torch_free=False):
            made.append(ev2.low_priority if made else None)
            return cf.ThreadPoolExecutor(n)

        ev2 = None
        ev2 = pipeline.Evaluator(ctx, executor=rec2, run_fn=stub, low_priority=True)
        try:
            gate.clear()
            ev2.submit(job("eval5", 7))
            ev2.submit(job("clip", 7))
            assert ev2.backlog() == 2, "backlog %d with one job running and one queued" % ev2.backlog()
            ev2.set_priority(False)
            assert len(made) == 1, "the background process was replaced while its job ran"
            gate.set()
            ev2.inflight[0].result(5)
            ev2.pump()
            assert made == [None, False] and not ev2.low_priority, "after the job: executors made %s" % made
            ev2.set_priority(False)
            ev2.drain()
            assert made == [None, False], "an unchanged priority replaced the process: %s" % made
            assert ev2.backlog() == 0
            assert any("restarted at normal priority" in x for x in lines), lines[-3:]
        finally:
            gate.set()
            ev2.close()

    # The load check itself: a snapshot whose reference logits were perturbed fails it.
    torch.manual_seed(0)
    policy = model.make_policy("nature-stack4", (36, 48, 1), (True,) * 6, "first-loop-testcore")
    batch = model.probe_batch(np.zeros((8, 36, 48, 1), np.uint8) + np.arange(8, dtype=np.uint8)[:, None, None, None], 4, 4)
    ref = model.logits(policy, batch, torch.device("cpu"))
    assert model.load_check(policy, batch, ref) <= model.LOAD_TOL
    bad = ref.clone()
    bad[0, 0] += 1e-3  # ten times plan.md's tolerance, fixed so a loosened LOAD_TOL fails here
    try:
        model.load_check(policy, batch, bad)
    except model.LoadCheckFailed:
        pass
    else:
        raise AssertionError("a perturbed reference passed the load check")
    return "backlog skip, retry, failure record, held 5-seed final split over 3 workers, LoadCheckFailed from pump and drain, run_now's torch-free pool, priority switch after the running job, perturbed reference"
