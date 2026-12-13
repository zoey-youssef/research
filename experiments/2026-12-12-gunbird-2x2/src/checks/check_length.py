"""plan.md, "Plan changes": lstm-kick's phase 1 became longer after nine runs and three failed phase 1s
of the first length were on disk. None of those three may pass for the new one."""

import os
import tempfile
import types

KIND = "assertion"
WHAT = "a finished phase 1 recorded by the earlier code, or at another length or rate, stops the run before anything trains if its cell has other settings now, and not if they are the same, the cell is held or its folder is gone; a scheduler that doesn't look goes on with it"


def run(smoke):
    from gthrun import memguard

    import context
    import games
    import progress
    import scheduler
    import settings

    core = os.environ.get("GUNBIRD_2X2_TESTCORE")
    assert core, "GUNBIRD_2X2_TESTCORE is unset (run.sh sets it)"
    long, usual = {"steps": 1_499_136, "learning_rate": 1.25e-4}, {"steps": 499_712, "learning_rate": 2.5e-4}

    class Blind(scheduler.Scheduler):
        def check_lengths(self, runs):
            pass

    def ends(lstm, *, stack=None, hold=(), cls=scheduler.Scheduler):
        """What the phase 1 stage comes to with these `length`s on disk (None: not recorded)."""
        with tempfile.TemporaryDirectory() as tmp:
            ctx = context.Context({
                "id": "check", "commit": "", "scale": "full", "spec": dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=core), "state": tmp, "progress": tmp, "device": "cpu",
                "hold": list(hold), "release": [], "lstm_norm": "yes", "accept_projection": False, "budget_min": 5760, "silence_s": 60.0,
            })
            ctx.log = lambda line: None
            s = cls(ctx, memguard.MemoryGuard(10**12, ctx.log), wall_fn=lambda: 0.0, beat_fn=lambda: None)
            s.tick = lambda: None
            started = []
            s.trainers = types.SimpleNamespace(poll=lambda: [], running={}, start=lambda job: started.append(job["name"]) or 1 / 0)
            progress.write_json(ctx.path("parallel.json"), {"parallel": 1})
            for cell, length in (("stack-kick", stack), ("lstm-kick", lstm)):
                for seed in (1, 2, 3):
                    if length != "gone":
                        progress.write_json(os.path.join(ctx.run_dir(settings.run_name(cell, seed)), "phase1.json"), {"passed": True, **({"length": length} if length else {})})
            try:
                s.imitate()
            except scheduler.Stop as e:
                assert not started, started
                return e.code
            except ZeroDivisionError:
                return started[0]
            return "goes on"

    wrong = settings.PHASE1_LENGTH_EXIT
    got = [ends(None), ends(usual), ends({**long, "learning_rate": 2.5e-4}), ends(long), ends(long, stack=usual), ends(long, stack=long), ends(None, hold=["lstm-kick"]), ends("gone"), ends(None, cls=Blind)]
    assert got == [wrong, wrong, wrong, "goes on", "goes on", wrong, "goes on", "lstm-kick-seed1", "goes on"], got
    return "8 cases; a scheduler that doesn't look takes the earlier phase 1 for the new one"
