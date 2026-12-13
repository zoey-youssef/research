"""The driver's word on GPU memory: a failed or slow nvidia-smi never ends a run, and none at all ends
the measure stage, which needs it."""

import sys

KIND = "assertion"
WHAT = "with stand-ins for nvidia-smi: its number is read; one that fails, is missing or says nothing gives no sample and raises nothing; training never asks; a measurement without a single sample is refused"


def run(smoke):
    import types

    import scheduler

    real = scheduler.NVIDIA_SMI
    say = lambda code: [sys.executable, "-I", "-S", "-c", code]  # noqa: E731
    try:
        scheduler.NVIDIA_SMI = say("print(1000)")
        assert abs(scheduler.gpu_used_gb() - 1.048576) < 1e-9
        for bad in (say("raise SystemExit(9)"), say("print()"), say("print('[N/A]')"), ["no-such-nvidia-smi"]):
            scheduler.NVIDIA_SMI = bad
            assert scheduler.gpu_used_gb() is None, bad

        s = types.SimpleNamespace(ctx=types.SimpleNamespace(d={"device": "cuda"}), gpu_peak=None, last_gpu=0.0)
        scheduler.Scheduler.sample_gpu(s)
        assert s.gpu_peak is None
        scheduler.NVIDIA_SMI, s.last_gpu = say("print(2000)"), 0.0
        scheduler.Scheduler.sample_gpu(s)
        assert abs(s.gpu_peak - 2.097152) < 1e-9
        s.last_gpu, scheduler.NVIDIA_SMI = 0.0, say("raise SystemExit(9)")
        scheduler.Scheduler.sample_gpu(s)
        assert abs(s.gpu_peak - 2.097152) < 1e-9, "a missed sample lost the peak"

        asked = []
        scheduler.gpu_used_gb, keep = (lambda: asked.append(1)), scheduler.gpu_used_gb
        try:
            s = types.SimpleNamespace(
                guard=types.SimpleNamespace(tripped=None), trainers=types.SimpleNamespace(running={}), ctx=types.SimpleNamespace(d={"device": "cuda", "budget_min": 1}, scale=types.SimpleNamespace(status_every_s=0.0)),
                wall_fn=lambda: 0.0, beat_fn=lambda: None, last_status=0.0, status=lambda: None, redeliver=lambda: None,
            )
            scheduler.Scheduler.tick(s)
            assert asked == [], "training asks nvidia-smi"
        finally:
            scheduler.gpu_used_gb = keep
        refused(scheduler)
    finally:
        scheduler.NVIDIA_SMI = real
    return "4 kinds of failure give no sample; a measurement with none is refused"


def refused(scheduler):
    """`Scheduler.throwaway` on CUDA whose one run ends well without a sample."""
    import types

    import settings

    s = types.SimpleNamespace(
        ctx=types.SimpleNamespace(d={"device": "cuda"}, scale=settings.SMOKE, path=lambda *p: "."), log=lambda line: None, pool=types.SimpleNamespace(pump=lambda wait_s: []),
        guard=types.SimpleNamespace(tripped=None, window_start=lambda: None, window_peak=lambda: (0, 0)), trainer_job=lambda *a, **k: None, tick=lambda: None, sample_gpu=lambda: None, keep_busy=lambda: None,
    )
    s.trainers = types.SimpleNamespace(running={}, start=lambda job: s.trainers.running.update(x=1), poll=lambda: [(s.trainers.running.popitem()[0], 0)])
    try:
        scheduler.Scheduler.throwaway(s, ["stack-kick"])
    except scheduler.Stop as e:
        assert e.outcome == "measure-failed", e.outcome
    else:
        raise AssertionError("a measurement without the GPU's memory was accepted")
