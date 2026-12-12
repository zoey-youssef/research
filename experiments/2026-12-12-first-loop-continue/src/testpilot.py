"""A small stand-in for first-loop's pilot, on the harness's test core: the files `pipeline`
starts from, in first-loop's layout, for the smoke and check_continue. The full run never
imports it."""

from __future__ import annotations

import os
import shutil

import pipeline
import progress


class NoEvaluator:
    """For a `RunTrainer` whose evaluations don't matter: takes every job and plays none."""

    def __init__(self):
        self.pending, self.jobs = [], []

    def submit(self, job):
        self.jobs.append(job)

    def pump(self):
        pass

    def backlog(self):
        return 0


def ctx_dict(*, core, state, progress_dir, device, ram_cap_gb=4.0, pilot_dir=None, pilot_sha256=None, share_min=580, wall_cap_min=1160, hooks=None, id="smoke", commit="0" * 40):
    """`pipeline.Ctx`'s settings for a run on the test core ``core`` at the smoke's scale."""
    import games

    return {
        "id": id, "commit": commit, "scale": "smoke", "spec": dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=os.path.abspath(core)),
        "state": state, "progress": progress_dir, "device": device, "ram_cap_gb": ram_cap_gb, "share_min": share_min, "wall_cap_min": wall_cap_min,
        "eval_pool": None, "pilot_dir": pilot_dir, "pilot_sha256": pilot_sha256, "hooks": hooks or {},
    }


def train(ctx, envs, guard=None):
    """Trains the pilot to ``start_steps`` under the whole run's schedule and takes its
    snapshot there. Returns its `pipeline.RunTrainer`, whose checkpoint is written."""
    probe_env = pipeline.games.make_env(ctx.spec)
    ctx.d["obs_hwc"] = list(probe_env.observation_space.shape)
    probe_env.close()
    pipeline.make_probe(ctx)
    rt = pipeline.RunTrainer(ctx, envs, NoEvaluator(), *pipeline.RUN, guard, fresh=True)
    rt.train(until_step=ctx.scale.start_steps)
    pipeline.take_snapshot(ctx, rt.trainer, *pipeline.RUN, ctx.scale.start_steps, 0)
    return rt


def play(ctx, ev):
    """The pilot's random.json and gate.json, made by the functions the start checks replay
    them with. As first-loop's did, random.json keeps only the means."""
    import criteria

    progress.write_json(ctx.path("random.json"), criteria.random_stats(pipeline.play_random(ctx, ev)))
    res = pipeline.play_gate(ctx, ev)
    progress.write_json(ctx.path("gate.json"), {"games": res["games"], "summary": res["summary"], "load_gap": res["load_gap"]})


def publish(ctx, out):
    """Copies the pilot's files to ``out`` in the layout of first-loop's archive; returns
    {path under ``out``: SHA-256}, the stand-in for `pipeline.PILOT_SHA256`."""
    name = pipeline.run_name(*pipeline.RUN)
    n = ctx.scale.start_steps
    rels = ["gate.json", "random.json"] + ["%s/%s" % (name, f) for f in ("curve.jsonl", "episodes.jsonl", "snapshots/%d.json" % n, "snapshots/%d.pt" % n, "checkpoint.pt")]
    want = {}
    for rel in rels:
        src = ctx.path("runs", *rel.split("/")) if "/" in rel else ctx.path(rel)
        dst = os.path.join(out, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        want[rel] = progress.sha256(dst)
    return want
