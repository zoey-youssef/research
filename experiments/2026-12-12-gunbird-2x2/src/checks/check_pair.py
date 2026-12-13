"""plan.md: two runs at once give the same weights as each alone (CPU, test core). On a GPU the smoke
compares phase 1 alone, within `GPU_TOLERANCE`: its kernels don't repeat bit for bit (P7), and PPO's
sampled actions turn a last-digit difference into other games."""

import os
import tempfile

import games

KIND = "assertion"
GPU_TOLERANCE = 1e-3
"""The smoke's two updates of phase 1 move a weight by up to 5e-4; a run that read the other's data
or seed would differ by the spread of the initial weights, 1e-2 and more."""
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


def compare(runs, cells, device):
    """``runs``: the folder of the measure stage's runs, each of ``cells`` alone, then all at once."""
    import shutil

    import torch
    from gthrun import resume

    names = sorted((d for d in os.listdir(runs) if d.startswith("measure-")), key=lambda d: int(d.split("-")[1]))
    if device != "cpu":
        pairs = {cell: [os.path.join(runs, d) for d in names if d.split("-", 2)[2] == cell] for cell in cells}
        worst = max(phase1_gap(*p) for p in pairs.values())
        assert worst < GPU_TOLERANCE, "phase 1 beside another run differs from itself alone by %.3g" % worst
        return "phase 1 of %s the same within %.1g beside another run as alone" % (" and ".join(cells), worst)
    for cell in cells:
        alone, beside = [os.path.join(runs, d) for d in names if d.split("-", 2)[2] == cell]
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
    return "%s the same beside another run as alone; a moved weight found" % " and ".join(cells)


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
            "device": "cpu", "budget_min": 60, "silence_s": 120.0, "baselines": {}, "hooks": {}, "release": [], "accept_projection": False, "phase1_slack": 0.0,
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
        return compare(ctx.path("runs"), cells, "cpu")
