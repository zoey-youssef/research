"""plan.md, "The recorded game of each run": on the test core, with runs that are already trained."""

import os
import tempfile
import time

import games

KIND = "assertion"
WHAT = "with two finished runs waiting, each recorded game is played before any final game, is copied, replays to the same score and is in index.jsonl before the final games end; killed workers, a scheduler stopped after the first delivery and started again, and an unfinished copy give one line a run; a changed copy is refused"


def run(smoke):
    import json
    import shutil
    import uuid

    import numpy as np
    import torch
    from gthrun import memguard

    import context
    import deliver
    import jobs
    import model
    import progress
    import settings
    from scheduler import Scheduler

    core = os.environ.get("GUNBIRD_2X2_TESTCORE")
    assert core, "GUNBIRD_2X2_TESTCORE is unset (run.sh sets it)"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        hook = "worker-dies-stack-seed1-record-7"
        d = {
            "id": "check", "commit": "", "scale": "smoke", "spec": dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=core), "state": os.path.join(tmp, "state"), "progress": os.path.join(tmp, "progress"),
            "games_dir": os.path.join(tmp, "games"), "device": "cpu", "budget_min": settings.BUDGET_MIN, "silence_s": 60.0, "baselines": {}, "hooks": {hook: 1}, "hold": [], "lstm_norm": "no", "release": [], "accept_projection": False,
        }
        lines = []

        def scheduler():
            ctx = context.Context(d)
            ctx.log = lines.append
            ctx.runs = [("stack", 1), ("lstm", 1)]
            guard = memguard.MemoryGuard(10**12, lines.append)
            s = Scheduler(ctx, guard, wall_fn=lambda: 0.0, beat_fn=lambda: None)
            return s, ctx

        sched, ctx = scheduler()
        sc = ctx.scale
        np.save(ctx.path("probe.npy"), games.probe_frames(ctx.spec, ctx.mask, n=sc.probe_n, frame_stack_max=4, seed=1))
        progress.write_json(ctx.path("parallel.json"), {"parallel": 1, "t": 0.0})
        progress.write_json(ctx.path("measure.json"), {"parallel": 1, "sps": {"stack": 1.0, "lstm": 1.0}, "alone": {}})
        for i, (cell, seed) in enumerate(ctx.runs):
            rd, sid = ctx.run_dir(settings.run_name(cell, seed)), uuid.uuid4().hex
            torch.manual_seed(i)
            jobs.save_snapshot(os.path.join(rd, "snapshots", "end.pt"), model.make_policy(cell, ctx.obs_hwc, ctx.mask, ctx.spec.game), cell, ctx, snapshot_id=sid, step=sc.total, nominal=sc.stop_steps, device="cpu")
            progress.write_json(os.path.join(rd, "snapshots", "%d.json" % sc.stop_steps), {"file": "end.pt", "snapshot_id": sid, "step": sc.total, "nominal": sc.stop_steps})
            progress.write_json(os.path.join(rd, "done.json"), {"step": sc.total})

        played = []

        class Enough(Exception):
            pass

        def watch(s, stop_after=None):
            s.make_pool = lambda n, torch_free=False, real=s.make_pool: real(1, torch_free=torch_free)
            s.missing = lambda runs: []  # only the last snapshots exist here
            real = s.collect

            def collect(key, how, value):
                real(key, how, value)
                played.append((key[0], key[2], how, len(deliver.index(d["games_dir"]))))
                if stop_after and len(deliver.index(d["games_dir"])) == stop_after:
                    raise Enough

            s.collect = collect
            try:
                s.train()
            except Enough:
                pass
            finally:
                s.pool.close()

        sc_burst = sched.ctx.scale
        import dataclasses

        one = dataclasses.replace(sc_burst, burst=1)
        sched.ctx.scale = one
        t0 = time.time()
        watch(sched, stop_after=1)
        first = deliver.index(d["games_dir"])
        assert len(first) == 1
        # As if it had been killed in the middle of the second copy.
        half = os.path.join(d["games_dir"], "%s-%d.gthrec" % ({"stack-seed1": "lstm-seed1", "lstm-seed1": "stack-seed1"}[first[0]["run"]], sc.stop_steps))
        os.makedirs(half)
        with open(os.path.join(half, "meta.toml"), "w") as f:
            f.write("half")
        again, ctx2 = scheduler()
        ctx2.scale = one
        watch(again)
        kinds = [k for _, k, _, _ in played]
        assert kinds == ["record"] * 2 + ["final"] * 2 * len(sc.final_seeds), kinds
        assert all(how == "done" for _, _, how, _ in played) and played[2][3] == 2, "the index wasn't complete before the final games: %s" % played
        deaths = progress.read_jsonl(ctx.path("evaluator", "deaths.jsonl"))
        assert [x["task"][2:4] for x in deaths] == [["record", 7]], deaths
        index = deliver.index(d["games_dir"])
        assert sorted(e["run"] for e in index) == ["lstm-seed1", "stack-seed1"] and all(e["game_seed"] == 7 for e in index), index
        for e in index:
            assert deliver.hashes(e["path"]) == e["sha256"], "%s isn't its source" % e["path"]
            assert replayed(ctx, e["path"]) == e["score"], "%s replays to %s points, not %s" % (e["path"], replayed(ctx, e["path"]), e["score"])
        third, _ = scheduler()
        third.redo_delivery("stack-seed1")
        assert len(deliver.index(d["games_dir"])) == 2, "a delivered game was delivered again"
        # A copy that isn't its source: a file the source lacks.
        src = index[0]["path"]
        dst = os.path.join(tmp, "copy")
        shutil.copytree(src, dst)
        open(os.path.join(dst, "extra"), "w").close()
        try:
            deliver.copy(src, dst)
        except RuntimeError:
            pass
        else:
            raise AssertionError("a copy with another file passed")
        json.dumps(index)
        return "2 runs' games, one of them after its worker died, in the index before %d final games; replayed to %s points (%.0f s)" % (2 * len(sc.final_seeds), " and ".join(str(e["score"]) for e in index), time.time() - t0)


def replayed(ctx, recording):
    """The score at the end of the recording, played back by the harness with its desync checks."""
    from gtharness.dump import open_replay

    replay, _ = open_replay(recording, os.path.dirname(ctx.spec.core_path), core_path=ctx.spec.core_path)
    try:
        _, ram, _ = replay.run_until_terminated(replay.game, replay.frames)
        return ram["score"]
    finally:
        replay.close()
