"""Two runs at once give the same weights as each alone, on the test core. On a GPU phase 1 is compared
alone, within `TOLERANCE`: its kernels needn't repeat bit for bit, and PPO's sampled actions turn a last-digit
difference into other games."""

import json
import os
import tempfile

import games
import numpy as np
import settings

KIND = "assertion"
TOLERANCE = 5e-5
"""For weights after a short phase 1. In the 2x2 the same run alone and beside another differed by 2e-6 on
TheaterPC; one that learned from other recordings differs by some 1e-3, and is
planted on every device (`other_data`)."""
WHAT = "the shake-down's throwaway runs, through the scheduler and its trainer processes, taking turns at the updates: every weight and the optimizer's state of a run at 128 and of one at 512 steps trained side by side equal the same run's trained alone; one weight moved by one step of its precision is found; on CUDA, where there is one, two phase 1s beside each other are each the same as alone within a tolerance that finds one on other data"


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


def other_data(ctx, name, out):
    """The throwaway phase 1 ``name`` once more, learning from another recording: what a mix-up of two runs' data would do."""
    import psutil
    import trainer

    class Mixed(trainer.Run):
        def demo_steps(self):
            train, pick, judge, counts = super().demo_steps()
            return pick, train, judge, counts

        def file(self, *p):
            return os.path.join(out, *p)

    with open(os.path.join(ctx.run_dir(name), "job.json"), encoding="utf-8") as f:
        job = json.load(f)["job"]
    Mixed(ctx, dict(job, name="other-data", scheduler=[os.getpid(), psutil.Process().create_time()]), lambda line: None).go()


def run(smoke):
    import torch
    from gthrun import memguard, resume

    import context
    import smoke as made
    from scheduler import Scheduler

    core = os.environ.get("GUNBIRD_GAMMA_TESTCORE")
    assert core, "GUNBIRD_GAMMA_TESTCORE is unset (run.sh sets it)"
    said = []
    for device in ["cpu"] + ["cuda"] * torch.cuda.is_available():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            spec = dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=core)
            ctx = context.Context({
                "id": "check", "commit": "", "scale": "smoke", "spec": spec, "state": os.path.join(tmp, "state"), "progress": os.path.join(tmp, "progress"), "device": device, "budget_min": 60, "silence_s": 120.0, "baselines": {}, "hooks": {},
                "release": [], "accept_projection": False, "phase1_slack": 0.0, "demos": os.path.join(tmp, "demos", "set"), "demos_sha256": made.make_demos(spec, os.path.join(tmp, "demos"), jobs=2), "held_out": made.HELD_OUT,
            })
            ctx.log = lambda line: None
            os.makedirs(ctx.state, exist_ok=True)
            np.save(ctx.path("probe.npy"), games.probe_frames(ctx.spec, ctx.mask, n=ctx.scale.probe_n, frame_stack_max=4, seed=12345))
            guard = memguard.MemoryGuard(10**12, ctx.log, device="cpu").start()
            s = Scheduler(ctx, guard, wall_fn=lambda: 0.0, beat_fn=lambda: None)
            scheduler_gpu = s.sample_gpu
            s.sample_gpu = lambda: None if device == "cpu" else scheduler_gpu()
            try:
                steps = ctx.scale.shake_pretrain_steps
                for group in (["P995"], ["P999"], ["P995", "P999"]):
                    s.side_by_side([s.trainer_job("%s-%d" % (p, len(group)) if len(group) > 1 else "shake-" + p, p, 0, throwaway=True, pretrain_steps=steps) for p in group], games=0)
                gap = max(phase1_gap(ctx.run_dir("shake-" + p), ctx.run_dir(p + "-2")) for p in settings.PHASE1S)
                with tempfile.TemporaryDirectory() as out:
                    other_data(ctx, "shake-P995", out)
                    planted = phase1_gap(ctx.run_dir("shake-P995"), out)
                assert gap <= (0 if device == "cpu" else TOLERANCE) and planted > TOLERANCE, "%s: phase 1 beside another is off by %.3g, one on other data by %.3g" % (device, gap, planted)
                said.append("on %s phase 1 within %.1g, one on other data at %.1g" % (device, gap, planted))
                if device == "cpu":
                    for group in (["C"], ["LR"], ["C", "LR"]):
                        names = ["%s-%d" % (a, len(group)) for a in group]
                        s.side_by_side([s.trainer_job(n, a, 0, throwaway=True, stop_steps=ctx.scale.shake_steps, beside=names) for n, a in zip(names, group)], games=0)
                    for a in ("C", "LR"):
                        got = differences(ctx.run_dir(a + "-1"), ctx.run_dir(a + "-2"))
                        assert got == [], "%s beside another run differs from itself alone in %s" % (a, got[:5])
                    moved = os.path.join(tmp, "moved")
                    os.makedirs(moved)
                    ck = resume.load_ckpt(os.path.join(ctx.run_dir("C-1"), "checkpoint.pt"))
                    name = next(k for k, v in ck["policy"].items() if v.is_floating_point())
                    w = ck["policy"][name].view(-1)
                    w[0] = torch.nextafter(w[0], torch.tensor(float("inf")))
                    resume.save_ckpt(os.path.join(moved, "checkpoint.pt"), ck)
                    assert differences(ctx.run_dir("C-1"), moved) == ["policy." + name], "a moved weight wasn't found"
            finally:
                s.trainers.kill()
                if s.pool is not None:
                    s.pool.close()
                guard.stop()
    return "C and LR the same beside each other as alone; a moved weight found; " + "; ".join(said)
