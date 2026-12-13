"""A small stand-in for first-loop's pilot on the harness's test core, in the layout of its
archive, for the smoke. The full run never imports it."""

from __future__ import annotations

import csv
import os
import shutil

import pipeline
import progress
import stages

CSV_COLUMNS = ("policy_step", "evaluation", "seed", "frames", "agent_steps", "score", "stages_cleared", "lives_lost")


class NoEvaluator:
    """For a `RunTrainer` whose evaluations don't matter: takes every job and plays none."""

    def __init__(self):
        self.pending = []

    def submit(self, job):
        pass

    def pump(self):
        pass

    def backlog(self):
        return 0


def make(ctx, guard, out):
    """Trains the stand-in to ``stop_steps``, plays its 5-game evaluation and random play, and
    writes the files `stages` reads under ``out``. Returns (the stand-in for `PILOT_SHA256`,
    games.csv's path, its SHA-256)."""
    stages.set_obs_shape(ctx)
    pipeline.make_probe(ctx)
    envs = pipeline.make_envs(ctx)
    try:
        stages.RunTrainer(ctx, envs, NoEvaluator(), guard).train()
    finally:
        envs.close()
    n, name = ctx.scale.stop_steps, pipeline.run_name(*pipeline.RUN)
    ev = pipeline.Evaluator(ctx, low_priority=True)
    try:
        sid = pipeline._json(os.path.join(ctx.run_dir(*pipeline.RUN), "snapshots", "%d.json" % n))["snapshot_id"]
        pipeline.write_result(ctx, stages.make_job(ctx, n, "eval5", sid), ev.run_now(ev.run_fn, [stages.make_job(ctx, n, "eval5", sid)])[0])
        rnd = stages.play_random(ctx, ev)
    finally:
        ev.close()
    want = {}
    for rel in ("curve.jsonl", "episodes.jsonl", "evals/%d-eval5.json" % n, "snapshots/%d.json" % n, "snapshots/%d.pt" % n):
        dst = os.path.join(out, name, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(ctx.path("runs", name, *rel.split("/")), dst)
        want["%s/%s" % (name, rel)] = progress.sha256(dst)
    table = os.path.join(out, "games.csv")
    with open(table, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(CSV_COLUMNS)
        w.writerows(["random", "random", g["seed"], g["frames"], g["length"], g["score"], g["stage"], g["lives_lost"]] for g in rnd)
    return want, table, progress.sha256(table)
