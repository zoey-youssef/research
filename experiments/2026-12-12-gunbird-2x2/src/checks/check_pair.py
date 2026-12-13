"""plan.md: two runs at once give the same weights as each alone (CPU, test core). On a GPU the smoke
compares phase 1 alone, within `TOLERANCE`: its kernels don't repeat bit for bit (P7), and PPO's
sampled actions turn a last-digit difference into other games."""

import os
import tempfile
import types

import games
import settings

KIND = "assertion"
TOLERANCE = 5e-5
"""For weights after the smoke's two updates of phase 1. The same run alone and beside another
differed by 2e-6 on TheaterPC; one that learned from other recordings differs by some 1e-3, and is
planted on every device (`other_data`)."""
WHAT = "the measure stage's throwaway runs, through the scheduler and its trainer processes: every weight and the optimizer's state of a run trained beside another equal the same run's trained alone; one weight moved by one step of its precision is found (the smoke compares its own measure stage's kickstarted runs, instead of training them again here)"


def differences(a, b):
    """The names of what differs between two runs' last checkpoints."""
    import torch
    from gthrun import resume

    a, b = (resume.load_ckpt(os.path.join(rd, "checkpoint.pt")) for rd in (a, b))

    def flat(x, at=""):
        if isinstance(x, dict):
            return {k: v for key, sub in x.items() for k, v in flat(sub, "%s.%s" % (at, key)).items()}
        return {at: x} if torch.is_tensor(x) else {}

    a, b = ({**flat(c["policy"], "policy"), **flat(c["optimizer"], "optimizer")} for c in (a, b))
    assert a and a.keys() == b.keys(), "the checkpoints hold different tensors"
    return [k for k in a if not torch.equal(a[k], b[k])]


def phase1_gap(a, b):
    """The largest difference between two runs' weights at the end of phase 1."""
    from gthrun import resume

    a, b = (resume.load_ckpt(os.path.join(rd, "imitation.pt"))["policy"] for rd in (a, b))
    return max(float((a[k].float() - b[k].float()).abs().max()) for k in a)


def other_data(ctx, cell, out):
    """Phase 1 of ``cell``'s throwaway run once more, on the CPU, learning from another recording:
    what a mix-up of two runs' data would do."""
    import psutil
    import trainer

    class Mixed(trainer.Run):
        def demo_steps(self):
            train, pick, judge, counts = super().demo_steps()
            return pick, train, judge, counts

        def file(self, *p):
            return os.path.join(out, *p)

    ctx = types.SimpleNamespace(**{**vars(ctx), "d": dict(ctx.d, device="cpu")}, run_dir=ctx.run_dir, fire=ctx.fire)
    job = {"name": "other-data", "cell": cell, "seed": 0, "throwaway": True, "pretrain_steps": ctx.scale.measure_pretrain_steps, "stop_steps": ctx.scale.measure_steps, "phase1_only": True, "scheduler": [os.getpid(), psutil.Process().create_time()]}
    Mixed(ctx, job, lambda line: None).go()


def compare(ctx, cells):
    """``ctx``: the context whose measure stage ran each of ``cells`` alone, then all at once."""
    import shutil

    import torch
    from gthrun import resume

    runs, kick = ctx.path("runs"), [c for c in cells if settings.CELLS[c]["kick"]]
    names = sorted((d for d in os.listdir(runs) if d.startswith("measure-")), key=lambda d: int(d.split("-")[1]))
    pairs = {cell: [os.path.join(runs, d) for d in names if d.split("-", 2)[2] == cell] for cell in cells}
    said = ""
    if kick:
        worst, least = max(phase1_gap(*pairs[c]) for c in kick), float("inf")
        assert worst < TOLERANCE, "phase 1 beside another run differs from itself alone by %.3g" % worst
        for c in kick:
            with tempfile.TemporaryDirectory() as out:
                other_data(ctx, c, out)
                least = min([least] + [phase1_gap(p, out) for p in pairs[c]])
        assert least > TOLERANCE, "phase 1 on another recording differs by only %.3g, which wouldn't be found" % least
        said = "phase 1 of %s beside another run within %.1g of itself alone, one on other data found at %.1g" % (" and ".join(kick), worst, least)
    if ctx.d["device"] != "cpu":
        return said
    for cell in cells:
        alone, beside = pairs[cell]
        got = differences(alone, beside)
        assert got == [], "%s beside another run differs from itself alone in %s" % (cell, got[:5])
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(os.path.join(alone, "checkpoint.pt"), d)
        ck = resume.load_ckpt(os.path.join(d, "checkpoint.pt"))
        name = next(k for k, v in ck["policy"].items() if v.is_floating_point())
        w = ck["policy"][name].view(-1)
        w[0] = torch.nextafter(w[0], torch.tensor(float("inf")))
        resume.save_ckpt(os.path.join(d, "checkpoint.pt"), ck)
        assert differences(alone, d) == ["policy." + name], "a moved weight wasn't found"
    return "; ".join(["%s the same beside another run as alone; a moved weight found" % " and ".join(cells)] + [said] * bool(said))


def run(smoke):
    if smoke:
        return "compared after the smoke's measure stage"
    from gthrun import memguard

    import context
    from scheduler import Scheduler

    core = os.environ.get("GUNBIRD_2X2_TESTCORE")
    assert core, "GUNBIRD_2X2_TESTCORE is unset (run.sh sets it)"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ctx = context.Context({
            "id": "check", "commit": "", "scale": "smoke", "spec": dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=core), "state": os.path.join(tmp, "state"), "progress": os.path.join(tmp, "progress"),
            "device": "cpu", "budget_min": 60, "silence_s": 120.0, "baselines": {}, "hooks": {}, "hold": [], "lstm_norm": "no", "release": [], "accept_projection": False, "phase1_slack": 0.0,
        })
        ctx.log = lambda line: None
        guard = memguard.MemoryGuard(10**12, ctx.log, device="cpu").start()
        s = Scheduler(ctx, guard, wall_fn=lambda: 0.0, beat_fn=lambda: None)
        s.keep_busy = lambda: None
        s.make_pool(1)
        cells = ["stack", "lstm"]
        try:
            for group in (["stack"], ["lstm"], cells):
                failed, _ = s.throwaway(group)
                assert failed is None, failed
        finally:
            s.pool.close()
            guard.stop()
        return compare(ctx, cells)
