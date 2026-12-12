"""plan.md's `check_continue`, on the test core: a run saved part-way and resumed through this
experiment's start path (`pipeline.install_pilot`, then `pipeline.RunTrainer`) is the saved run.
Runs on the CPU and, where there is one, on the CUDA device the full run uses."""

import os
import tempfile

KIND = "assertion"
WHAT = "on the test core, a run saved part-way and resumed through install_pilot and RunTrainer has the saved run's iteration, step, weights, Adam state, settings, random states and next learning rate, and on the CPU its next two iterations are bit-identical; a wrong hash, a missing file, no checkpoint, another seed, schedule or setting are refused; the source files are unchanged; a later checkpoint isn't overwritten; every kind of start-check difference is reported; a non-finite loss or weight is seen"


def _tree_equal(a, b):
    import numpy as np
    import torch

    if isinstance(a, torch.Tensor):
        return isinstance(b, torch.Tensor) and a.dtype == b.dtype and torch.equal(a.cpu(), b.cpu())
    if isinstance(a, np.ndarray):
        return isinstance(b, np.ndarray) and np.array_equal(a, b)
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(_tree_equal(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return type(a) is type(b) and len(a) == len(b) and all(_tree_equal(x, y) for x, y in zip(a, b))
    return a == b


def _refused(fn, error, text, what):
    try:
        fn()
    except error as e:
        assert text in str(e), "%s: refused with %r, which lacks %r" % (what, str(e), text)
        return
    raise AssertionError("%s was accepted" % what)


def _continue(core, device):
    import dataclasses
    import shutil

    import torch
    from gthrl import device as devices
    from gthrun import resume

    import pipeline
    import progress
    import testpilot

    quiet = lambda msg: None  # noqa: E731
    with tempfile.TemporaryDirectory() as d:
        ctx = lambda name, **kw: pipeline.Ctx(testpilot.ctx_dict(core=core, state=os.path.join(d, name, "state"), progress_dir=os.path.join(d, name, "progress"), device=device, **kw), quiet, lambda: 0.0, lambda: None)  # noqa: E731
        pilot = ctx("pilot")
        sc = pilot.scale
        envs = pipeline.make_envs(pilot)
        try:
            saved = testpilot.train(pilot, envs)
            for f in ("gate.json", "random.json"):
                progress.write_json(pilot.path(f), {"stand-in": f, "summary": {"score_mean": 0.0, "stage_mean": 0.0, "frames_mean": 0.0}})
            src = os.path.join(d, "src")
            want = testpilot.publish(pilot, src)
            kw = dict(pilot_dir=src, pilot_sha256=want)
            before = {rel: (progress.sha256(p), os.stat(p).st_mtime_ns) for rel in want for p in [os.path.join(src, *rel.split("/"))]}

            c = ctx("run", **kw)
            assert pipeline.install_pilot(c) is True
            c.d["obs_hwc"] = pilot.d["obs_hwc"]
            pipeline.make_probe(c)
            got = pipeline.RunTrainer(c, envs, testpilot.NoEvaluator(), *pipeline.RUN, None)
            # The random states (CUDA's included) belong to the process, so they are compared
            # with the file, not with the other trainer.
            file = resume.load_ckpt(os.path.join(src, *pipeline.run_name(*pipeline.RUN).split("/"), "checkpoint.pt"))
            a, b = saved.trainer, got.trainer
            assert (b.iteration, b.global_step) == (a.iteration, a.global_step) == (file["iteration"], file["global_step"]) == (2, sc.start_steps), (b.iteration, b.global_step)
            assert _tree_equal(a.policy.state_dict(), b.policy.state_dict()), "the weights differ"
            assert _tree_equal(a.optimizer.state_dict(), b.optimizer.state_dict()), "Adam's state differs"
            assert len(b.optimizer.state_dict()["state"]) == len(list(b.policy.parameters())), "Adam's state is missing parameters"
            assert all(p.device.type == device for p in b.policy.parameters())
            assert dataclasses.asdict(a.cfg) == dataclasses.asdict(b.cfg) == file["config"] and (a.seed, a.total_steps, a.num_iterations) == (b.seed, b.total_steps, b.num_iterations)
            assert _tree_equal(resume.rng_state(), file["rng"]) and _tree_equal(devices.rng_state(b.device), file["device_rng"]), "the random states weren't restored"
            assert device != "cuda" or len(file["rng"]["cuda"]) > 0, "the checkpoint has no CUDA random state"
            assert got.pending == sorted(pipeline.boundaries(sc)), got.pending

            # The next two iterations of each, the second with a snapshot, from the checkpoint's random states.
            def step(rt):
                resume.set_rng_state(file["rng"])
                devices.set_rng_state(rt.trainer.device, file["device_rng"])
                rt.train(until_step=2 * sc.start_steps)
                return progress.read_jsonl(rt.curve_path)[2:]

            (ra, ra2), (rb, rb2) = step(saved), step(got)
            lr = a.cfg.learning_rate * (1 - 2 / a.num_iterations)
            assert ra["iteration"] == rb["iteration"] == 3 and ra["lr"] == rb["lr"] and abs(rb["lr"] - lr) < 1e-15, (ra["lr"], rb["lr"], lr)
            if device == "cpu":
                assert _tree_equal(a.policy.state_dict(), b.policy.state_dict()) and _tree_equal(a.optimizer.state_dict(), b.optimizer.state_dict()), "the next iterations differ"
                assert all(x[k] == y[k] for x, y in ((ra, rb), (ra2, rb2)) for k in ("pg_loss", "v_loss", "entropy", "approx_kl", "reward_terms", "shot_steps"))
            assert [j["kind"] for j in got.ev.jobs] == ["eval5", "clip"] and len(progress.read_jsonl(got.curve_path)) == 4

            # A checkpoint of the run's own is never replaced by the pilot's, and is resumed.
            assert pipeline.install_pilot(c) is False
            again = pipeline.RunTrainer(c, envs, testpilot.NoEvaluator(), *pipeline.RUN, None)
            assert again.trainer.iteration == 4 and _tree_equal(again.trainer.policy.state_dict(), b.policy.state_dict())

            # Refusals.
            rel = "impala-stack4-seed1/checkpoint.pt"
            x = ctx("hash", pilot_dir=src, pilot_sha256=dict(want, **{rel: "0" * 64}))
            _refused(lambda: pipeline.install_pilot(x), pipeline.StartCheckFailed, "not first-loop's", "a wrong hash")
            assert not os.path.exists(x.path("pilot")) and not os.listdir(x.path("runs")), "a refused start copied files"
            part = os.path.join(d, "part")
            shutil.copytree(src, part)
            os.remove(os.path.join(part, "random.json"))
            _refused(lambda: pipeline.install_pilot(ctx("missing", pilot_dir=part, pilot_sha256=want)), pipeline.StartCheckFailed, "has no random.json", "a missing file")
            none = ctx("none")
            none.d["obs_hwc"] = pilot.d["obs_hwc"]
            _refused(lambda: pipeline.RunTrainer(none, envs, testpilot.NoEvaluator(), *pipeline.RUN, None), pipeline.StartCheckFailed, "no checkpoint", "a run without a checkpoint")
            path = os.path.join(src, *rel.split("/"))
            cfg = pipeline.ppo_config(sc, pipeline.RUN[0])
            for what, over in (("seed", dict(seed=2)), ("total_steps", dict(total_steps=2 * sc.total_steps)), ("config", dict(cfg=dataclasses.replace(cfg, update_epochs=2)))):
                o = {"seed": 1, "total_steps": sc.total_steps, "cfg": cfg, **over}
                t = pipeline.make_trainer(c, envs, pipeline.build_policy(c, *pipeline.RUN), o["cfg"], total_steps=o["total_steps"], seed=o["seed"], log=None)
                _refused(lambda: t.load(path), ValueError, what, "another %s" % what)
            after = {r: (progress.sha256(p), os.stat(p).st_mtime_ns) for r in want for p in [os.path.join(src, *r.split("/"))]}
            assert after == before, "the source files changed"

            # A non-finite loss or weight is seen; a NaN explained variance isn't one.
            row = {"pg_loss": 0.0, "v_loss": 0.0, "entropy": 1.0, "explained_variance": float("nan")}
            assert pipeline.nonfinite(row, b.policy) == []
            assert pipeline.nonfinite(dict(row, v_loss=float("inf")), b.policy) == ["v_loss"]
            with torch.no_grad():
                list(b.policy.parameters())[-1].view(-1)[0] = float("nan")
            assert pipeline.nonfinite(row, b.policy) == ["a weight"]
        finally:
            envs.close()


def _differences():
    import copy

    import pipeline

    rnd = {"games": 2, "random_frames_mean": 1.5, "random_score_mean": 2.5, "random_score_sd": 0.5}
    g = [{"seed": s, "score": 10 * s, "frames": 100 + s, "return": -2.5, "terms": {"life_loss": 3}} for s in (1, 2)]
    assert pipeline.start_differences(rnd, dict(rnd), g, copy.deepcopy(g)[::-1]) == []
    for k in rnd:
        assert len(pipeline.start_differences(dict(rnd, **{k: rnd[k] + 1}), rnd, g, g)) == 1, k
    for k, v in (("score", 11), ("frames", 1), ("return", -2.5000001), ("terms", {"life_loss": 2})):
        h = copy.deepcopy(g)
        h[1][k] = v
        d = pipeline.start_differences(rnd, rnd, h, g)
        assert len(d) == 1 and "seed 2" in d[0] and k in d[0], d
    assert len(pipeline.start_differences(rnd, rnd, g[:1], g)) == 1


def run(smoke):
    import torch

    core = os.environ.get("FIRST_LOOP_TESTCORE")
    assert core, "FIRST_LOOP_TESTCORE is unset (run.sh sets it)"
    devices = ["cpu"] + (["cuda"] if torch.cuda.is_available() else [])
    for device in devices:
        _continue(core, device)
    _differences()
    return "resumed exactly on %s (next two iterations bit-identical on the CPU); 6 refusals; source unchanged; each start-check difference and non-finite value seen" % ", ".join(devices)
